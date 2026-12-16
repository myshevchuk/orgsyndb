"""The composition of an order's stages on its page: adding,
moving and removing stages."""


from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from collection.models import lock_entry_procedures, scope_entry_id
from tasks.composer import PROCEDURE, StageComposerForm
from tasks.models import Order
from tasks.stages import append_stage, can_compose, change_stage_order
from tasks.views.outline import outline_context




def _composition_response(request: HttpRequest, order: Order,
                          form: StageComposerForm | None = None
                          ) -> HttpResponse:
    """Return the outline on htmx, the page with field errors, or a
    redirect."""
    htmx = bool(request.htmx)
    if htmx or form is not None:
        context = outline_context(request, order, form,
                                  include_history=not htmx)
        context["outline_messages"] = htmx
        template = "tasks/page.html#outline" if htmx else "tasks/page.html"
        return render(request, template, context)
    return redirect("order", number=order.number)


@login_required
@require_GET
def stage_entries(request: HttpRequest, number: str) -> HttpResponse:
    """Return the entry field for order NUMBER's selected procedure.

    Answer 404 if NUMBER is unknown or its stages cannot be edited.
    """
    order = get_object_or_404(Order, number=number)
    if not can_compose(order):
        raise Http404
    form = StageComposerForm(order, procedure=request.GET.get("procedure"))
    return render(request, "tasks/stage_composer.html#entry", {"form": form})


@login_required
@require_POST
def stage_add(request: HttpRequest, number: str) -> HttpResponse:
    """Append a stage to order NUMBER or show why the request was refused."""
    form = None
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(),
                                  number=number)
        if not can_compose(order):
            messages.error(request, _("This order's stages cannot change."))
        else:
            if request.POST.get("mode") == PROCEDURE:
                entry_id = scope_entry_id(request.POST.get("entry", ""))
                if entry_id is not None:
                    lock_entry_procedures([entry_id])
            posted = StageComposerForm(order, request.POST)
            if posted.is_valid():
                append_stage(order, request.user,
                             entry=posted.cleaned_data["entry"],
                             name=posted.cleaned_data["name"])
                if request.htmx:
                    form = StageComposerForm(
                        order, mode=posted.cleaned_data["mode"])
            elif "name" in posted.errors:
                form = posted
            else:
                messages.error(request, " ".join(dict.fromkeys(
                    error for errors in posted.errors.values()
                    for error in errors)))
                if request.htmx:
                    form = posted
    return _composition_response(request, order, form)


@login_required
@require_POST
def stage_arrange(request: HttpRequest, number: str, pk: int, action: str
                  ) -> HttpResponse:
    """Apply a move or removal to an order's own stage, or report a refusal."""
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(),
                                  number=number)
        stages = list(order.stages.all())
        stage = next((stage for stage in stages if stage.pk == pk), None)
        if stage is None:
            raise Http404
        try:
            change_stage_order(order, stages, stage, action, request.user)
        except ValidationError as refused:
            messages.error(request, " ".join(refused.messages))
    return _composition_response(request, order)
