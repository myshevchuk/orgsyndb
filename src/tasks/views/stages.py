"""The composition of an order's stages on its page: adding,
moving and removing stages."""


from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from collection.models import lock_entry_procedures, scope_entry_id
from orgsyndb_web.dialogs import form_view, render_form
from tasks.composer import PROCEDURE, StageComposerForm, StageNameForm
from tasks.models import Order
from tasks.stages import append_stage, can_compose, change_stage_order
from tasks.task_kinds import editable
from tasks.views.outline import outline_response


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


@form_view
def stage_add(request: HttpRequest, number: str) -> HttpResponse:
    """Show or submit the stage composer for order NUMBER."""
    posted = request.method == "POST"
    with transaction.atomic():
        orders = Order.objects.select_for_update() if posted else Order.objects
        order = get_object_or_404(orders, number=number)
        if not can_compose(order):
            refusal = _("This order's stages cannot change.")
            if posted and not request.htmx:
                messages.error(request, refusal)
                return redirect("order", number=number)
            form = None
        elif posted:
            refusal = None
            if request.POST.get("mode") == PROCEDURE:
                entry_id = scope_entry_id(request.POST.get("entry", ""))
                if entry_id is not None:
                    lock_entry_procedures([entry_id])
            form = StageComposerForm(order, request.POST)
            if form.is_valid():
                stage = append_stage(order, request.user,
                                     entry=form.cleaned_data["entry"],
                                     name=form.cleaned_data["name"])
                if request.htmx:
                    return outline_response(request, order, dialog_saved=True,
                                            choose_stage=stage.pk)
                return redirect("order", number=number)
            if not request.htmx and "name" not in form.errors:
                messages.error(request, " ".join(dict.fromkeys(
                    error for errors in form.errors.values()
                    for error in errors)))
                return redirect("order", number=number)
        else:
            refusal = None
            form = StageComposerForm(order)
    return render_form(request, form, {
        "title": _("Add stage"), "context_line": order.number,
        "cancel": reverse("order", args=[number]), "refusal": refusal,
    }, "tasks/stage_composer.html")


@login_required
@require_POST
def stage_rename(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Rename a free stage of NUMBER, or show the refusal on its outline."""
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(),
                                  number=number)
        stage = get_object_or_404(order.stages, pk=pk)
        if stage.entry_id or not editable(order):
            messages.error(request, _("This stage cannot be renamed."))
        else:
            form = StageNameForm(request.POST, auto_id=f"stage-{pk}-%s")
            if not form.is_valid():
                return outline_response(request, order, choose_stage=pk,
                                        stage_name_form=(pk, form))
            if stage.name != form.cleaned_data["name"]:
                stage.name = form.cleaned_data["name"]
                stage._history_user = request.user
                stage.save(update_fields=["name"])
    if request.htmx:
        return outline_response(request, order)
    return redirect("order", number=number)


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
    if request.htmx:
        return outline_response(request, order)
    return redirect("order", number=number)
