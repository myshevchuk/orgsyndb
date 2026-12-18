"""The actions on a whole order, such as starting, ending, failing or
cancelling it, and their confirmation."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.forms import Form
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy, pgettext_lazy
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from inventory.bookings import (FlaskRestRefused, close_flasks, confirmation,
                                flask_rests)
from orgsyndb_web.dialogs import form_view, render_form, saved, show_refusal
from tasks.closing import amounts, disposal_warning
from tasks.forms import OrderEndForm
from tasks.models import OPEN_STATES, Order, State
from tasks.stages import finish_stages
from tasks.views.outline import outline_response




def _start(order: Order) -> str:
    order.started = timezone.localdate()
    return _("Order %(number)s started.")


def _end(order: Order) -> str:
    finish_stages(order, order.ended, getattr(order, "_history_user", None))
    return _("Order %(number)s ended.")


def _fail(order: Order) -> str:
    order.failed = True
    order.ended = timezone.localdate()
    return _("Order %(number)s failed.")


def _cancel(order: Order) -> str:
    """Cancel ORDER and return the success message pattern."""
    order.cancelled = True
    return _("Order %(number)s cancelled.")


@dataclass(frozen=True)
class Action:
    """A state change offered on the order page.

    LABEL names the action. APPLIES tests eligibility and REFUSAL
    explains ineligibility. CHANGE updates FIELDS and returns a success
    message pattern. CLOSURE gives the resulting state for flask booking.
    """

    label: Any
    applies: Callable[[Order], bool]
    change: Callable[[Order], str]
    refusal: Any
    fields: tuple[str, ...]
    closure: State | None = None


ACTIONS = {
    "start": Action(
        gettext_lazy("Start"),
        lambda t: t.state == State.PLANNED and t.stages.exists(), _start,
        gettext_lazy("Only a planned order can be started."), ("started",)),
    "end": Action(
        gettext_lazy("End"),
        lambda t: t.state == State.RUNNING and t.has_product_batch, _end,
        gettext_lazy("Only a running order with a product batch, a batch of "
                     "its substance made by a run that has not failed, can "
                     "be ended."), ("ended",), closure=State.ENDED),
    "fail": Action(
        gettext_lazy("Failed"),
        lambda t: t.state == State.RUNNING and not t.has_product_batch,
        _fail,
        gettext_lazy("Only a running order without a product batch can "
                     "fail."), ("failed", "ended"), closure=State.FAILED),
    "cancel": Action(
        pgettext_lazy("order action", "Cancel"),
        lambda t: t.state in OPEN_STATES, _cancel,
        gettext_lazy("Only a planned or running order can be cancelled."),
        ("cancelled",), closure=State.CANCELLED),
}


ORDER_CONFIRMATIONS = {
    "cancel": (
        gettext_lazy("Cancel order %(number)s?"),
        pgettext_lazy("order action", "Cancel"),
        gettext_lazy("Dispose and cancel"),
    ),
    "fail": (
        gettext_lazy("Mark order %(number)s failed?"),
        gettext_lazy("Mark failed"),
        gettext_lazy("Dispose and mark failed"),
    ),
}


def closing_actions(order: Order) -> list[tuple[str, Any]]:
    """Return confirmation links and labels for actions that apply to ORDER."""
    return [(reverse(f"order_{name}_confirm", args=[order.number]),
             ACTIONS[name].label)
            for name in ORDER_CONFIRMATIONS if ACTIONS[name].applies(order)]


def _apply_action(user: Any, order: Order, action: Action,
                  confirmed: str | None = None, *,
                  ended: date | None = None,
                  require_confirmation: bool = False) -> str:
    """Apply ACTION to the locked ORDER and return its success message.

    Raise FlaskRestRefused, changing nothing, when the closure ACTION
    makes is refused for the rests of the order's flasks. CONFIRMED is
    the posted token. ENDED is the validated date for an end action.
    REQUIRE_CONFIRMATION also checks the token for empty flasks.
    """
    movements = (close_flasks(
        user, order, action.closure, confirmed,
        require_confirmation=require_confirmation)
                 if action.closure is not None else [])
    order._history_user = user
    if ended is not None:
        order.ended = ended
    text = action.change(order)
    order.save(update_fields=action.fields)
    text = text % {"number": order.number}
    if movements:
        message = (_("Written off: %(amounts)s.")
                   if action.closure == State.ENDED
                   else _("Disposed: %(amounts)s."))
        text += " " + message % {"amounts": amounts(movements)}
    return text


@login_required
@require_POST
def order_action(request: HttpRequest, number: str, action: str
                ) -> HttpResponse:
    """Apply ACTION to the order NUMBER and return to its page with a
    message.

    The order is read, checked and saved in one transaction, locked on
    PostgreSQL, and only the fields the action sets are written, so
    actions on one order at once neither act on a stale state nor undo
    each other. A refusal of the action or closure changes nothing and
    leaves an error message.
    Answer 404 for an unknown order or action, and 405 for other methods.
    """
    if action not in ACTIONS or action == "end":
        raise Http404
    chosen = ACTIONS[action]
    try:
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(),
                                      number=number)
            if not chosen.applies(order):
                stageless = (action == "start"
                             and order.state == State.PLANNED)
                refusal = (_("An order without stages cannot start.")
                           if stageless else chosen.refusal)
                messages.error(request, refusal)
            else:
                text = _apply_action(request.user, order, chosen)
                messages.success(request, text)
    except FlaskRestRefused as refused:
        messages.error(request, " ".join(refused.messages))
    if request.htmx and action == "start":
        return outline_response(request, order)
    return redirect("order", number=number)


@form_view
def order_end(request: HttpRequest, number: str) -> HttpResponse:
    """Show or submit the end form for order NUMBER.

    An omitted date defaults to today. A refusal leaves the order and
    its stock unchanged. Successful dialog posts refresh the outline.
    """
    action = ACTIONS["end"]
    posted = request.method == "POST"
    text = None
    with transaction.atomic():
        orders = Order.objects.select_for_update() if posted else Order.objects
        order = get_object_or_404(orders, number=number)
        data = ({"ended": request.POST.get(
            "ended", timezone.localdate().isoformat())} if posted else None)
        form = OrderEndForm(order, data)
        refusal = None if action.applies(order) else action.refusal
        if posted and not refusal and form.is_valid():
            try:
                text = _apply_action(request.user, order, action,
                                     ended=form.cleaned_data["ended"])
            except FlaskRestRefused as refused:
                show_refusal(form, refused)
    if text is not None:
        messages.success(request, text)
        if request.htmx:
            return outline_response(request, order, dialog_saved=True)
        return redirect("order", number=number)
    if posted and not request.htmx and "ended" not in request.POST:
        messages.error(request, refusal or " ".join(
            error for errors in form.errors.values() for error in errors))
        return redirect("order", number=number)
    return render_form(request, form, {
        "title": _("End order %(number)s") % {"number": number},
        "submit": action.label,
        "cancel": reverse("order", args=[number]),
        "refusal": refusal,
    }, "tasks/end_form.html")


@form_view
def order_confirm(request: HttpRequest, number: str, action: str
                  ) -> HttpResponse:
    """Show or accept confirmation of ACTION for order NUMBER.

    A POST checks the action and current flask amounts under the order
    lock. A missing or stale token shows the current rests and a fresh
    token. An ineligible order shows the refusal without a submit button.
    """
    chosen = ACTIONS[action]
    question, submit, dispose = ORDER_CONFIRMATIONS[action]
    target = reverse("order", kwargs={"number": number})
    context = {
        "title": question % {"number": number},
        "cancel": target,
    }
    with transaction.atomic():
        posted = request.method == "POST"
        orders = Order.objects.select_for_update() if posted else Order.objects
        order = get_object_or_404(orders, number=number)
        if not chosen.applies(order):
            context["refusal"] = chosen.refusal
        else:
            if posted:
                try:
                    success = _apply_action(
                        request.user, order, chosen,
                        request.POST.get("confirm_flasks"),
                        require_confirmation=True)
                except FlaskRestRefused as refused:
                    rests = refused.rests
                    if not rests:
                        context["confirmation_error"] = refused.messages[0]
                else:
                    return saved(request, success, target, order)
            else:
                rests = flask_rests(order)
            context["confirm_flasks"] = confirmation(
                order, chosen.closure, rests)
            context["submit"] = dispose if rests else submit
            context["submit_class"] = "lab-button--danger"
            if rests:
                context["flask_warning"] = disposal_warning(
                    chosen.closure, rests)
    return render_form(request, Form(), context, "tasks/closing_form.html")
