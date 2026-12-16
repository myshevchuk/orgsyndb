"""The closure of an order's flasks: their rests, the confirmation the
closure asks for and the booking of the closure."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from django.utils.translation import gettext as _

from inventory.bookings.common import (_lock_orders, _vessel_change,
                                       _vessel_movement)
from inventory.models import Vessel, VesselMovement
from orgsyndb_web.lab_settings import get_setting
from tasks.closing import amounts
from tasks.models import State, Order


@dataclass(frozen=True)
class Rest:
    """A flask's remaining amount in base units and its classification."""

    vessel: Vessel
    amount: Decimal
    small: bool


class FlaskRestRefused(ValidationError):
    """A closure refused because of the named flask rests."""

    def __init__(self, message: str, rests: list[Rest]) -> None:
        super().__init__(message)
        self.rests = rests


def flask_rests(order: Order) -> list[Rest]:
    """Return the nonempty flasks of ORDER by ID with their classified rests.

    A rest is small up to the configured share of its opening movement.
    The caller holds the order lock when closing ORDER.
    """
    opening = VesselMovement.objects.filter(
        vessel_id=OuterRef("pk"), kind=VesselMovement.Kind.OPENING
    ).order_by("pk").values("amount")[:1]
    vessels = Vessel.objects.filter(
        flask=True, amount__gt=0, batch__run__order_id=order.pk
    ).select_related("batch").annotate(
        opening=Subquery(opening)).order_by("pk")
    share = Decimal(get_setting("flask_remainder_percent")) / 100
    return [Rest(v, v.amount, v.amount <= (v.opening or 0) * share)
            for v in vessels]


def confirmation(order: Order, state: str, rests: Iterable[Rest]) -> str:
    """Encode the order ID, outcome and visible flask amounts."""
    pairs = [f"{rest.vessel.pk}:{rest.amount:f}" for rest in rests]
    return "|".join([str(order.pk), state, *pairs])


def check_flask_closure(order: Order, state: str,
                        confirmed: str | None, *,
                        require_confirmation: bool = False) -> list[Rest]:
    """Return the rests approved for ORDER's closure to STATE.

    The caller holds the order lock. Raise FlaskRestRefused for a large
    rest on ending, or when CONFIRMED fails to match the rests on failure
    or cancellation. With REQUIRE_CONFIRMATION an empty list also needs
    a matching confirmation.
    """
    rests = flask_rests(order)
    if state == State.ENDED:
        large = [rest for rest in rests if not rest.small]
        if large:
            raise FlaskRestRefused(
                _("The order cannot end while these flasks hold large "
                  "rests: %(amounts)s.") % {"amounts": amounts(large)}, large)
    elif (rests or require_confirmation) and confirmed != confirmation(
            order, state, rests):
        message = (_("Confirm disposal of %(amounts)s before closing the "
                     "order.") % {"amounts": amounts(rests)} if rests else
                   _("Confirm the current details before closing the order."))
        raise FlaskRestRefused(message, rests)
    return rests


def book_flask_closure(user: Any, order: Order, state: str,
                       rests: list[Rest]) -> list[VesselMovement]:
    """Book approved RESTS for STATE and return today's movements.

    Approval and booking share a transaction that holds the ORDER lock.
    """
    day = timezone.localdate()
    kind, note = VesselMovement.Kind.REMAINDER, ""
    if state in (State.FAILED, State.CANCELLED):
        kind = VesselMovement.Kind.DISPOSAL
        note = (_("Order %(number)s failed") if state == State.FAILED
                else _("Order %(number)s cancelled")) % {
                    "number": order.number}
    return [
        _vessel_movement(
            user, rest.vessel, kind, rest.amount,
            _vessel_change(rest.vessel, -rest.amount), day, note)
        for rest in rests
    ]


@transaction.atomic
def close_flasks(user: Any, order: Order, state: str,
                 confirmed: str | None, *,
                 require_confirmation: bool = False) -> list[VesselMovement]:
    """Book the flask rests for ORDER's closure and return the movements.

    The caller holds the ORDER lock in the closing transaction. An end
    writes off small rests and refuses large ones. A failure or
    cancellation disposes of rests with matching CONFIRMED. With
    REQUIRE_CONFIRMATION, failure and cancellation also need a match
    when all flasks are empty. A refusal raises FlaskRestRefused and
    books nothing.
    """
    _lock_orders([order.pk])
    rests = check_flask_closure(
        order, state, confirmed, require_confirmation=require_confirmation)
    return book_flask_closure(user, order, state, rests)
