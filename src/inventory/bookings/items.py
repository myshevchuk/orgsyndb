"""The bookings of an item's quantity: creating an item, filling,
correcting and reversing, and entering its consumption."""

from datetime import date as Date
from decimal import Decimal
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from inventory.bookings.articles import _stored_number
from inventory.bookings.common import (COLLIDED, OTHER_SUBSTANCE, TAKEN,
                                       Refused, _attributed, _checked,
                                       _constraint_name, _day, _held,
                                       _hold_flask, _lock, _movement, _passed,
                                       _required, _shift, _vessel_change,
                                       _vessel_movement)
from inventory.figures import proposed_amount, quarter_of
from inventory.models import (Article, Batch, BatchStock, DeliveryLine,
                              EnteredConsumption, Item, Movement, StoragePlace,
                              Vessel, VesselMovement)
from orgsyndb_web import lock


def create_item(user: Any, *, article: Article, size: Decimal, unit: str,
                quantity: int, batch: Batch | None = None,
                note: str = "",
                date: Date | None = None, stocked_on: Date | None = None,
                place: StoragePlace | None = None) -> Item:
    """Create and return an item of ARTICLE with QUANTITY containers.

    The opening count is attributed to USER and booked on DATE, today
    by default.

    The containers are of BATCH, a batch of the article's substance,
    or of unknown batch when BATCH is None. The item entered stock on
    STOCKED_ON, or on the opening count's date if STOCKED_ON is None
    and QUANTITY is above zero.

    Refuse an unavailable ARTICLE, a duplicate SIZE and UNIT for it,
    an unavailable BATCH or one of a different substance, or a value
    its field does not allow. A refusal changes nothing.
    """
    day = _day(date)
    if quantity < 0:
        raise Refused({"quantity": _("The count may not be negative.")})
    taken = str(TAKEN)
    try:
        with transaction.atomic():
            lock.hold()
            stored = Article.objects.select_for_update().filter(
                pk=article.pk).order_by("pk").first()
            if stored is None:
                raise Refused({"article": _("This article no longer exists.")})
            if batch is not None and batch.substance_id != stored.pk:
                raise Refused({"batch": str(OTHER_SUBSTANCE)})
            item = Item(article=stored, size=size, unit=unit,
                        quantity=quantity, note=note, place=place,
                        stocked_on=stocked_on or (day if quantity > 0
                                                  else None))
            _checked(item)
            if Item.objects.filter(article=stored, size=size,
                                   unit=unit).exists():
                raise Refused({"size": taken})
            _attributed(item, user).save()
            BatchStock.objects.create(
                item=item, quantity=0 if batch else quantity)
            if batch is not None:
                BatchStock.objects.create(item=item, batch=batch,
                                          quantity=quantity)
            _movement(user, item, Movement.Kind.OPENING, quantity, quantity,
                      day, batch=batch)
    except IntegrityError as error:
        if batch is not None and not Batch.objects.filter(
                pk=batch.pk).exists():
            raise Refused({"batch": _("The batch no longer exists.")}
                          ) from error
        if _constraint_name(error) == "inventory_item_identity":
            raise Refused({"size": taken}) from error
        raise
    return item


def fill(user: Any, item: Item, *, count: int, vessel: Vessel | None,
         date: Date | None = None, note: str = "",
         amount: Decimal | None = None) -> Movement:
    """Book COUNT containers filled into ITEM from VESSEL by USER, dated
    DATE, today by default, and return the item's movement, which names
    the vessel's and its batch; the containers go into the share of that
    batch.

    The filling takes AMOUNT, in the vessel's unit, from the vessel in
    the same transaction. An AMOUNT of None takes the proposed amount:
    COUNT times the item's size, converted into the vessel's base unit
    through the molar mass of the item's substance where the kinds
    differ. Refuse, at ``vessel``, a VESSEL of None, one of another
    substance than the item's, one that is used up and the flask of a
    order that is neither planned nor running; refuse a COUNT of zero or
    less, a DATE after today, an AMOUNT above the vessel's or one that
    rounds to zero in six places of its unit or of the base unit, and the
    proposal when there is no molar mass to convert with.
    """
    day = _day(date)
    if count <= 0:
        raise Refused({"count": _("The count must be above zero.")})
    if vessel is None:
        raise Refused({"vessel": _(
            "Choose the vessel the containers are filled from.")})
    if vessel.batch.substance_id != item.article_id:
        raise Refused({"vessel": _("The vessel holds another substance.")})
    try:
        with transaction.atomic():
            _hold_flask(vessel)
            _lock([item])
            after = _shift(item, vessel.batch, count)
            base = _taken(item, count, vessel, amount)
            taken = _vessel_movement(
                user, vessel, VesselMovement.Kind.FILLING, base,
                _vessel_change(vessel, -base), day, note)
            return _movement(user, item, Movement.Kind.FILLING, count,
                             after, day, note=note, vessel_movement=taken,
                             batch=vessel.batch)
    except IntegrityError as error:
        raise Refused(str(COLLIDED)) from error


def _taken(item: Item, count: int, vessel: Vessel, amount: Decimal | None
           ) -> Decimal:
    """Return the amount COUNT containers of ITEM take from VESSEL, in
    its base unit: AMOUNT, given in the vessel's unit, or the
    proposal."""
    if amount is not None:
        return _passed(amount, vessel.unit,
                       _("The amount taken must be above zero."))
    base = proposed_amount(item, count, vessel)
    if base is None:
        raise Refused({"amount": _(
            "Without a molar mass of the substance, enter the amount "
            "taken.")})
    if base <= 0:
        raise Refused({"amount": _(
            "The amount taken must be above zero.")})
    return base


def correct(user: Any, item: Item, *, count: int, note: str,
            batch: Batch | None = None, date: Date | None = None
            ) -> Movement:
    """Set the share of BATCH of ITEM, the share of unknown batch when
    BATCH is None, to COUNT, the containers counted, with NOTE, by USER,
    dated DATE, today by default; return the movement.

    The item's quantity changes by the difference between COUNT and what
    the share held once the item's row was locked. The movement names
    BATCH and holds COUNT. Refuse a COUNT below zero, an empty NOTE, a
    BATCH of another substance than the item's, and a DATE after today.
    """
    day = _day(date)
    text = _required(note)
    if count < 0:
        raise Refused({"count": _("The count may not be negative.")})
    if batch is not None and batch.substance_id != item.article_id:
        raise Refused({"batch": str(OTHER_SUBSTANCE)})
    try:
        with transaction.atomic():
            _lock([item])
            after = _shift(item, batch, count - _held(item, batch))
            return _movement(user, item, Movement.Kind.CORRECTION, count,
                             after, day, note=text, batch=batch)
    except IntegrityError as error:
        raise Refused(str(COLLIDED)) from error


def reverse(user: Any, movement: Movement, *, note: str) -> Movement:
    """Reverse the delivery or filling MOVEMENT with NOTE, by USER, dated
    today, and return the reversal.

    A delivery's count goes back into the share of its batch. A filling's
    count is taken back out of the share of its batch, and its amount
    returns to its vessel with a vessel reversal. The reversal names the
    batch of MOVEMENT. Refuse an empty NOTE, a movement of another kind
    (an assignment is reversed by no one), one already reversed, a
    filling whose batch's share holds fewer containers than it took in,
    and a filling from the flask of an order that is neither planned nor
    running.
    """
    text = _required(note)
    if not movement.reversible:
        raise Refused(_("Only a delivery or a filling can be reversed."))
    done = _("The movement is already reversed.")
    day = timezone.localdate()
    item = movement.item
    try:
        with transaction.atomic():
            taken = movement.vessel_movement
            if taken is not None:
                _hold_flask(taken.vessel)
            _lock([item])
            if Movement.objects.filter(reverses=movement).exists():
                raise Refused(done)
            returned = None
            if movement.kind == Movement.Kind.DELIVERY:
                after = _shift(item, movement.batch, movement.count)
            else:
                after = _shift(item, movement.batch, -movement.count)
                if after is None:
                    raise Refused(_("The containers of the filling are no "
                                    "longer there."))
                if taken is not None:
                    returned = _vessel_movement(
                        user, taken.vessel, VesselMovement.Kind.REVERSAL,
                        taken.amount,
                        _vessel_change(taken.vessel, taken.amount), day,
                        text)
            return _movement(user, item, Movement.Kind.REVERSAL,
                             movement.count, after, day, note=text,
                             reverses=movement, vessel_movement=returned,
                             batch=movement.batch)
    except IntegrityError as error:
        raise Refused(done) from error


def has_begun(year: int, quarter: int, today: Date) -> bool:
    """Tell whether the QUARTER of YEAR has begun by TODAY, the current
    quarter included."""
    return (year, quarter) <= quarter_of(today)


def held_quarters(item: Item, year: int | None = None
                  ) -> set[tuple[int, int]]:
    """Return the quarters, as pairs of year and quarter, in which ITEM
    has a line of a historical delivery note that is not reversed, and
    which therefore take no entered consumption value; only those of
    YEAR when it is given."""
    lines = DeliveryLine.objects.filter(
        item=item, delivery_note__historical=True,
        delivery_note__reversed=False)
    if year is not None:
        lines = lines.filter(delivery_note__date__year=year)
    return {quarter_of(line.delivery_note.date)
            for line in lines.select_related("delivery_note")}


def enter_consumption(user: Any, item: Item, *, year: int, quarter: int,
                      count: int | None) -> EnteredConsumption | None:
    """Set the entered consumption of ITEM in QUARTER of YEAR to COUNT
    containers, entered by USER, and return it; a COUNT of None removes
    the quarter's value and returns None.

    The change is recorded in the history of the entered consumption as
    made by USER, a removal included. Refuse an item whose article has
    no article number, a QUARTER outside 1 to 4, a YEAR below 1, a
    quarter that has not begun (``has_begun``), a COUNT below zero, and
    a value for a quarter in which the item has lines of a historical
    note that is not reversed (``held_quarters``).
    """
    if _stored_number(item.article_id) is None:
        raise Refused(_("An item without an article number has never "
                        "been delivered."))
    if not 1 <= quarter <= 4:
        raise Refused({"quarter": _("The quarter is 1, 2, 3 or 4.")})
    if year < 1:
        raise Refused({"year": _("The year must be above zero.")})
    if not has_begun(year, quarter, timezone.localdate()):
        raise Refused({"quarter": _("The quarter has not begun yet.")})
    if count is not None and count < 0:
        raise Refused({"count": _("The count may not be negative.")})
    with transaction.atomic():
        list(Item.objects.select_for_update().filter(pk=item.pk))
        record = EnteredConsumption.objects.filter(
            item=item, year=year, quarter=quarter).first()
        if count is None:
            if record is not None:
                _attributed(record, user).delete()
            return None
        if (year, quarter) in held_quarters(item, year):
            raise Refused({"quarter": _(
                "Historical delivery notes hold this quarter's consumption; "
                "reverse them before entering a value.")})
        if record is None:
            record = EnteredConsumption(item=item, year=year,
                                        quarter=quarter)
        record.count = count
        record.entered_by = user
        record.entered_at = timezone.now()
        _attributed(record, user).save()
        return record
