"""The forms of a new order and of an order's changes."""

import math
from typing import Any

from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import ngettext
from django.utils.translation import gettext as _

from collection.models import Sequence, lock_entry_procedures, usable_sequences
from inventory.models import Article
from orgsyndb_web.dialogs import (FORM_TEMPLATE, fixes_choices, form_view,
                                  render_form, saved)
from planning.plan import Plan
from registry.models import Substance, substance_id
from tasks.forms import (ROUTE_SEQUENCE, ROUTE_STEPS, OrderBaseForm,
                         OrderEditForm, OrderForm)
from tasks.models import Order
from tasks.views.actions import closing_actions
from tasks.views.lists import ORDERS_URL




def _article_context_line(substance: Substance, plan: Plan) -> str:
    """Return the context line for SUBSTANCE when it has an article,
    including forecast runway and latest start when available."""
    article_obj = Article.objects.filter(substance_id=substance.pk).first()
    if article_obj is None:
        return ""
    if not article_obj.article_number:
        return substance.shown_name
    parts = [f"{article_obj.article_number} · {substance.shown_name}"]
    found = plan.forecast(article_obj.article_number)
    if found is not None:
        if found.runway is not None:
            count = math.floor(found.runway)
            runway_days = ngettext(
                "%(count)s day", "%(count)s days", count
            ) % {"count": count}
            parts.append(_("Runway %(days)s") % {"days": runway_days})
        if found.latest_start is not None:
            parts.append(_("Latest start %(date)s") % {
                "date": date_format(found.latest_start)})
    return " · ".join(parts)


def _new_order_context(
    query: Any,
    usable: list[Sequence],
    plan: Plan,
) -> tuple[dict[str, Any], str]:
    """Return initial form values and the heading context line from QUERY."""
    raw_substance = query.get("substance", "").strip()
    raw_sequence = query.get("sequence", "").strip()
    raw_start = query.get("start_step", "").strip()

    queried_substance = None
    if raw_substance:
        pk = substance_id(raw_substance)
        if pk is not None:
            queried_substance = Substance.objects.filter(pk=pk).first()

    usable_by_key = {seq.key: seq for seq in usable}
    candidate = usable_by_key.get(raw_sequence)
    if candidate is not None and (
        (queried_substance is not None
         and candidate.target_id == queried_substance.pk)
        or not raw_substance
    ):
        counted_sequence = candidate
    else:
        counted_sequence = None

    initial: dict[str, Any] = {}
    if queried_substance is not None:
        initial["substance"] = str(queried_substance.pk)
    elif raw_substance:
        initial["substance"] = raw_substance
    elif counted_sequence is not None:
        initial["substance"] = str(counted_sequence.target_id)

    if counted_sequence is not None:
        chosen_sequence = counted_sequence
        initial["route"] = ROUTE_SEQUENCE
    elif queried_substance is not None:
        matching = [seq for seq in usable
                    if seq.target_id == queried_substance.pk]
        if matching:
            chosen_sequence = matching[0]
            initial["route"] = ROUTE_SEQUENCE
        else:
            chosen_sequence = None
            initial["route"] = ROUTE_STEPS
    elif raw_substance:
        chosen_sequence = None
        initial["route"] = ROUTE_STEPS
    else:
        chosen_sequence = None
        initial["route"] = ROUTE_SEQUENCE

    if chosen_sequence is not None:
        initial["sequence"] = chosen_sequence.key
        initial["start_step"] = raw_start or None

    context_line = ""
    if queried_substance is not None:
        context_line = _article_context_line(queried_substance, plan)
    elif not raw_substance and counted_sequence is not None:
        context_line = f"{counted_sequence.key} · {counted_sequence.title}"
    return initial, context_line


def order_form(request: HttpRequest, form_class: type[OrderBaseForm],
               order: Order, title: str, initial: dict[str, Any] | None = None,
               *, context_line: str | None = None, width: str | None = None,
               form_kwargs: dict[str, Any] | None = None) -> HttpResponse:
    """Show FORM_CLASS for ORDER headed TITLE, with the INITIAL values
    given, or save the posted form and answer the save with a message
    (see ``saved``); a form with errors shows again.

    A posted form is checked and saved under locks on the existing order,
    its sequence and the procedures of the sequence's steps.
    """
    created = order.pk is None
    extra = dict(form_kwargs or {})
    context: dict[str, Any] = {
        "title": title,
        "context_line": ("" if created else order.number)
        if context_line is None else context_line,
        "cancel": ORDERS_URL if created
        else reverse("order", kwargs={"number": order.number}),
    }
    if width:
        context["width"] = width
    template = FORM_TEMPLATE if created else "tasks/edit_form.html"
    if request.method == "POST":
        with transaction.atomic():
            sequences = Sequence.objects.select_for_update()
            if not created:
                order = Order.objects.select_for_update().get(pk=order.pk)
                sequence = (sequences.get(pk=order.sequence_id)
                            if order.sequence_id else None)
            else:
                key = (extra.get("fixed", {}).get("sequence")
                       or request.POST.get("sequence", ""))
                sequence = sequences.filter(key=key).first() if key else None
            if sequence is not None:
                lock_entry_procedures(sequence=sequence)
            if created:
                extra["usable"] = usable_sequences()
            else:
                order.sequence = sequence
                context["closing_actions"] = closing_actions(order)
            form = form_class(request.POST, instance=order,
                              user=request.user, **extra)
            stored = None
            if form.is_valid():
                changed = set(form.changed_data) - {"show_all"}
                stored = form.save() if created or changed else order
        if stored is not None:
            return saved(request, _("Order %(number)s saved.")
                         % {"number": stored.number},
                         reverse("order", kwargs={"number": stored.number}),
                         stored, created=created)
    else:
        if not created:
            context["closing_actions"] = closing_actions(order)
        form = form_class(instance=order, initial=initial, user=request.user,
                          **extra)
    return render_form(request, form, context, template)


@form_view
def order_new(request: HttpRequest) -> HttpResponse:
    """Create an order, made by the signed-in user; ``substance``,
    ``sequence`` and ``start_step`` in the query prefill the form,
    choose its default route and start from stock, and name its context.
    With ``fixed=1`` the substance filled in, and the sequence when the
    query's counts, are fixed."""
    usable = usable_sequences()
    plan = Plan(timezone.localdate())
    initial, context_line = _new_order_context(request.GET, usable, plan)
    fixed = {}
    if fixes_choices(request):
        if "substance" in initial:
            fixed["substance"] = initial["substance"]
            named = Substance.objects.filter(
                pk=substance_id(initial["substance"])).first()
            if not context_line and named is not None:
                context_line = named.shown_name
        queried = request.GET.get("sequence", "").strip()
        if queried and initial.get("sequence") == queried:
            fixed["sequence"] = queried
    return order_form(
        request, OrderForm, Order(created_by=request.user), _("New order"),
        initial, context_line=context_line, width="wide",
        form_kwargs={
            "usable": usable,
            "plan": plan,
            "fixed": fixed,
        })


@form_view
def order_edit(request: HttpRequest, number: str) -> HttpResponse:
    """Change the order NUMBER; answer 404 for an unknown number."""
    order = get_object_or_404(Order.objects.select_related("sequence"),
                              number=number)
    context_line = (f"{order.number} · {order.sequence.key}"
                    if order.sequence_id else order.number)
    return order_form(request, OrderEditForm, order, _("Edit"),
                      context_line=context_line)
