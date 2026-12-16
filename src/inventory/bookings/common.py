"""The refusal of a booking and the locks, reads and records that the
bookings share."""

from collections.abc import Iterable, Sequence
from datetime import date as Date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import F
from django.db.models.functions import Round
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from inventory.figures import BASE_PLACES, to_base
from inventory.models import (Batch, BatchStock, Item, Movement, Source, Unit,
                              Vessel, VesselMovement, shown)
from tasks.models import OPEN_STATES, Order


RECIPIENT_REQUIRED = gettext_lazy("Enter a recipient or select own use.")


class Refused(ValidationError):
    """A booking that was refused and changed nothing.

    The message is a text, or a dict that maps the names of the
    booking's arguments to texts, such as ``{"count": ...}``. LINE is
    the position, from zero, of the delivery row the refusal concerns,
    or None.
    """

    def __init__(self, message: str | dict[str, str],
                 line: int | None = None) -> None:
        super().__init__(message)
        self.line = line


def _day(day: Date | None) -> Date:
    """Return DAY, or today when it is None; refuse a day after today."""
    today = timezone.localdate()
    if day is None:
        return today
    if day > today:
        raise Refused({"date": _("The date may not lie in the future.")})
    return day


def _required(note: str) -> str:
    """Return NOTE stripped; refuse an empty one."""
    note = (note or "").strip()
    if not note:
        raise Refused({"note": _("A note is required.")})
    return note


def _constraint_name(error: IntegrityError) -> str | None:
    """Return the PostgreSQL constraint name of ERROR, or None."""
    diag = getattr(error.__cause__, "diag", None)
    return getattr(diag, "constraint_name", None)


def _checked(record: Any) -> None:
    """Refuse RECORD when a field holds a value its model does not
    allow, such as a text that is too long or an unknown unit."""
    try:
        record.full_clean(validate_unique=False,
                          validate_constraints=False)
    except ValidationError as error:
        raise Refused({name: " ".join(texts) for name, texts in
                       error.message_dict.items()}) from error


def _attributed(record: Any, user: Any) -> Any:
    """Return RECORD with USER as the author of the history record its
    next save writes."""
    record._history_user = user
    return record


def _lock(items: Sequence[Item]) -> None:
    """Lock the rows of ITEMS in the order of their IDs."""
    list(Item.objects.select_for_update().filter(
        pk__in=[item.pk for item in items]).order_by("pk").values_list(
            "pk", flat=True))


def _quantity(item_id: int) -> int:
    return Item.objects.filter(pk=item_id).values_list(
        "quantity", flat=True).get()


def _amount(vessel_id: int) -> Decimal:
    return Vessel.objects.filter(pk=vessel_id).values_list(
        "amount", flat=True).get()


def _held(item: Item, batch: Batch | None) -> int:
    """Return the containers of ITEM in the share of BATCH, the share of
    unknown batch for None; zero where the item has no such share."""
    return BatchStock.objects.filter(item=item.pk, batch=batch).values_list(
        "quantity", flat=True).first() or 0


def _shift(item: Item, batch: Batch | None, count: int) -> int | None:
    """Add COUNT containers, below zero for a take, to the share of BATCH
    of ITEM and to the item's quantity, and return the item's new
    quantity.

    BATCH is None for the share of unknown batch. A share that does not
    exist yet is created by an addition, also of zero. A take of more
    than the share holds returns None and changes nothing.
    """
    stocks = BatchStock.objects.filter(item=item.pk, batch=batch)
    if count >= 0:
        BatchStock.objects.get_or_create(item_id=item.pk, batch=batch)
        stocks.update(quantity=F("quantity") + count)
    elif not stocks.filter(quantity__gte=-count).update(
            quantity=F("quantity") + count):
        return None
    Item.objects.filter(pk=item.pk).update(
        quantity=F("quantity") + count)
    return _quantity(item.pk)


def _vessel_change(vessel: Vessel, amount: Decimal) -> Decimal:
    """Add AMOUNT, in the vessel's base unit and possibly negative, to
    VESSEL and return its new amount; refuse a change that would leave
    less than zero."""
    rows = Vessel.objects.filter(pk=vessel.pk)
    if amount < 0:
        rows = rows.filter(amount__gte=-amount)
    if not rows.update(amount=Round(F("amount") + amount, 6)):
        left = _amount(vessel.pk)
        if not left:
            raise Refused({"vessel": _("The vessel is used up.")})
        raise Refused({"amount": _(
            "The vessel holds only %(amount)s %(unit)s.") % {
                "amount": number_format(shown(left, vessel.unit)),
                "unit": Unit(vessel.unit).label}})
    return _amount(vessel.pk)


def _lock_orders(order_ids: Iterable[int]) -> dict[int, Order]:
    """Lock the rows of the orders ORDER_IDS in the order of their IDs and
    return the orders as stored, by ID. The caller provides the
    transaction."""
    return {order.pk: order for order in Order.objects.select_for_update()
            .filter(pk__in=set(order_ids)).order_by("pk")}


def _flask_order(vessel: Vessel) -> int | None:
    """Return the ID of the order whose run made the batch of VESSEL
    when VESSEL is a flask, else None."""
    return Vessel.objects.filter(pk=vessel.pk, flask=True).values_list(
        "batch__run__order_id", flat=True).first()


def takes_bookings(vessel: Vessel) -> bool:
    """Tell whether VESSEL takes bookings: it is no flask, or the flask
    of an order that is planned or running."""
    order_id = _flask_order(vessel)
    return (order_id is None
            or Order.objects.get(pk=order_id).state in OPEN_STATES)


def _closed(order: Order) -> Refused:
    """Return the refusal of a booking on the flask of the closed ORDER."""
    return Refused({"vessel": _(
        "The flask belongs to order %(number)s, which is neither planned "
        "nor running; it takes no booking.") % {"number": order.number}})


def _hold_flask(vessel: Vessel) -> None:
    """Lock the order of VESSEL's batch when VESSEL is a flask and refuse
    unless the order is planned or running. The caller provides the
    transaction."""
    order_id = _flask_order(vessel)
    if order_id is not None:
        order = _lock_orders([order_id])[order_id]
        if order.state not in OPEN_STATES:
            raise _closed(order)


def _movement(user: Any, item: Item, kind: str, count: int, after: int,
              day: Date, **fields: Any) -> Movement:
    """Store the movement of ITEM, and when it leaves the item holding
    containers and the item has no stock entry date, give it DAY as that
    date, recorded in its history as a change by USER."""
    movement = Movement.objects.create(
        item=item, kind=kind, count=count, quantity_after=after, date=day,
        booked_at=timezone.now(), user=user, **fields)
    if after > 0 and Item.objects.filter(
            pk=item.pk, stocked_on__isnull=True).update(stocked_on=day):
        stored = Item.objects.get(pk=item.pk)
        _attributed(stored, user).save(update_fields=["stocked_on"])
    return movement


# The movements that take from a vessel and so open a sealed one.
_OPENING = (VesselMovement.Kind.FILLING, VesselMovement.Kind.WITHDRAWAL,
            VesselMovement.Kind.TRANSFER_OUT)


def _vessel_movement(user: Any, vessel: Vessel, kind: str,
                     amount: Decimal, after: Decimal, day: Date,
                     note: str = "", **fields: Any) -> VesselMovement:
    """Store the movement of KIND of VESSEL dated DAY and return it; a
    movement that takes from a sealed vessel of a bought batch opens it
    on DAY, attributed to USER. An opening movement requires the lock
    on VESSEL's row."""
    if kind in _OPENING:
        stored = Vessel.objects.filter(
            pk=vessel.pk, opened_on__isnull=True,
            batch__source=Source.BOUGHT).first()
        if stored is not None:
            stored.opened_on = day
            _attributed(stored, user).save(update_fields=["opened_on"])
    return VesselMovement.objects.create(
        vessel=vessel, kind=kind, amount=amount, amount_after=after,
        date=day, booked_at=timezone.now(), user=user, note=note, **fields)


OTHER_SUBSTANCE = gettext_lazy("The batch is of another substance.")


COLLIDED = gettext_lazy(
    "The stock changed while this was booked; check the counts and book "
    "again.")


TAKEN = gettext_lazy(
    "This article already has an item of this size and unit.")


def _passed(amount: Decimal, unit: str, message: str) -> Decimal:
    """Return AMOUNT of UNIT in its base unit, rounded half up to six
    places; refuse with MESSAGE, at ``amount``, an AMOUNT that is zero or
    less, or that rounds to zero in six places of UNIT or of its base
    unit."""
    if amount.quantize(BASE_PLACES, ROUND_HALF_UP) <= 0 \
            or to_base(amount, unit) <= 0:
        raise Refused({"amount": message})
    return to_base(amount, unit)


def _field_checked(model: type[Any], **values: Any) -> None:
    """Refuse a value that the field of MODEL named by its keyword does
    not allow, such as a text that is too long or an unknown unit."""
    for name, value in values.items():
        try:
            model._meta.get_field(name).clean(value, None)
        except ValidationError as error:
            raise Refused({name: " ".join(error.messages)}) from error
