"""The bookings of batches and vessels: recording a batch, opening a
vessel, correcting, withdrawing from, disposing of and transferring
between vessels."""

from datetime import date as Date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from inventory.bookings.common import (Refused, _amount, _attributed, _checked,
                                       _closed, _constraint_name, _day,
                                       _field_checked, _flask_order,
                                       _hold_flask, _lock_orders, _passed,
                                       _required, _vessel_change,
                                       _vessel_movement)
from inventory.figures import BASE_PLACES, convert, to_base
from inventory.models import (BASE_UNIT, Batch, Source, StoragePlace, Supplier,
                              Vessel, VesselMovement)
from registry.models import Substance
from tasks.models import OPEN_STATES, Order, Task, TaskKind


def _batch_amount(amount: Decimal | None, unit: str, required: bool
                  ) -> Decimal | None:
    """Return AMOUNT of UNIT in the base unit, rounded half up to six
    places, or None for an AMOUNT of None that is not REQUIRED; refuse
    an unknown or empty UNIT with an amount, an AMOUNT below zero, and
    for a REQUIRED amount one that is missing or not above zero."""
    if amount is None:
        if required:
            raise Refused({"amount": _("Enter the yield.")})
        return None
    _field_checked(Vessel, unit=unit)
    base = to_base(amount, unit)
    if base < 0 or (required and base <= 0):
        raise Refused({"amount": _(
            "The yield must be above zero.") if required else _(
            "The amount may not be negative.")})
    return base


def _booking_run(run: Task, order: Order) -> Task:
    """Return the stored RUN of the locked ORDER or refuse the booking."""
    if order.state not in OPEN_STATES:
        raise Refused({"run": _(
            "Order %(number)s is neither planned nor running.")
            % {"number": order.number}})
    stored = order.tasks.filter(pk=run.pk, kind=TaskKind.RUN).select_related(
        "stage__entry").first()
    if stored is None:
        raise Refused({"run": _("Choose a run.")})
    stored.order = order
    stored.stage.order = order
    return stored


def record_batch(user: Any, *, substance: Substance,
                 source: str = Source.MADE, number: str = "",
                 journal_entry: Any = None, run: Task | None = None,
                 date: Date | None = None, supplier: Supplier | None = None,
                 supplier_article_number: str = "", supplier_batch: str = "",
                 note: str = "", amount: Decimal | None = None,
                 unit: str = "", location: StoragePlace | None = None
                 ) -> Batch:
    """Record a made or bought batch and its optional opening vessel.

    A made batch needs a unique NUMBER and may name a JOURNAL_ENTRY.
    A batch from RUN must be made, use a product of the run's stage
    and give a positive yield as AMOUNT in UNIT. It copies the run's
    journal entry when present and opens a flask without a LOCATION.
    The run must belong to a planned or running order. A bought batch
    can name a supplier and its references. DATE is optional.

    Raise Refused for an invalid field, unavailable run, invalid amount
    or a duplicate made batch number. A refusal changes nothing.
    """
    if source not in Source.values:
        raise Refused({"source": _("The source is made or bought.")})
    made = source == Source.MADE
    if run is not None and not made:
        raise Refused({"source": _(
            "A batch made by a run is made in the lab.")})
    number = (number or "").strip()
    base = _batch_amount(amount, unit, run is not None)
    if base is not None:
        _field_checked(Vessel, amount=base)
    try:
        with transaction.atomic():
            if run is not None:
                order = _lock_orders([run.order_id])[run.order_id]
                run = _booking_run(run, order)
                if substance not in run.stage.products():
                    raise Refused({"substance": _(
                        "Stage %(position)s of order %(number)s does not "
                        "make %(substance)s.") % {
                            "position": run.stage.position,
                            "number": order.number,
                            "substance": substance}})
            batch = Batch(
                substance=substance, source=source, number=number,
                journal_entry=journal_entry, run=run, date=date,
                yield_amount=base if run is not None else None,
                yield_unit=unit if run is not None else "",
                supplier=supplier,
                supplier_article_number=supplier_article_number,
                supplier_batch=supplier_batch, note=note)
            if run is not None and run.journal_entry_id is not None:
                batch.journal_entry_id = run.journal_entry_id
            _checked(batch)
            if made:
                holder = Batch.objects.filter(
                    source=Source.MADE, number_key=number.casefold()
                    ).first()
                if holder is not None:
                    raise Refused({"number": _taken_number(holder)})
            _attributed(batch, user).save(force_insert=True)
            if base is not None:
                _open(user, batch, unit, base, _day(None),
                      flask=run is not None and location is None,
                      location=location)
    except IntegrityError as error:
        if _constraint_name(error) == "inventory_batch_number_once":
            raise Refused({"number": _taken_number(None)}) from error
        raise
    return batch


def _taken_number(holder: Batch | None) -> str:
    """Return the refusal text of a batch number that the made batch
    HOLDER has regardless of case; HOLDER is None when it is not
    known."""
    if holder is None:
        return _("Another made batch has this number.")
    return _("Batch %(batch)s has this number.") % {"batch": holder}


def _open(user: Any, batch: Batch, unit: str, base: Decimal, day: Date, *,
          flask: bool = False, location: StoragePlace | None = None,
          kind: str = VesselMovement.Kind.OPENING, **fields: Any
          ) -> VesselMovement:
    """Store a vessel of BATCH in UNIT holding BASE, its base unit, at
    LOCATION, and its first movement of KIND dated DAY, which takes the
    keywords FIELDS; return the movement. A vessel of a bought batch
    that a transfer makes is opened on DAY."""
    vessel = Vessel(
        batch=batch, unit=unit, amount=base, flask=flask,
        location=location,
        opened_on=day if kind == VesselMovement.Kind.TRANSFER_IN
        and batch.source == Source.BOUGHT else None)
    _attributed(vessel, user).save(force_insert=True)
    return _vessel_movement(user, vessel, kind, base, base, day,
                            **fields)


def open_vessel(user: Any, batch: Batch, *, unit: str, amount: Decimal,
                location: StoragePlace | None = None, note: str = "",
                date: Date | None = None) -> Vessel:
    """Open a stored vessel of BATCH holding AMOUNT of UNIT at optional
    ``StoragePlace`` LOCATION, booked by USER with an opening movement
    dated DATE, today by default, and return it.

    The amount is kept in the base unit of UNIT, rounded half up to six
    places. Refuse an AMOUNT below zero, an unknown UNIT, and a DATE
    after today.
    """
    day = _day(date)
    base = _batch_amount(amount, unit, False)
    vessel = Vessel(batch=batch, unit=unit, amount=base, location=location,
                    note=note)
    _checked(vessel)
    with transaction.atomic():
        _attributed(vessel, user).save(force_insert=True)
        _vessel_movement(user, vessel, VesselMovement.Kind.OPENING, base,
                         base, day)
    return vessel


def correct_vessel(user: Any, vessel: Vessel, *, amount: Decimal, note: str,
                   date: Date | None = None) -> VesselMovement:
    """Set the amount of VESSEL to AMOUNT, weighed and given in the
    vessel's unit, with NOTE, by USER, dated DATE, today by default;
    return the vessel's movement.

    Refuse an AMOUNT below zero, an empty NOTE, a DATE after today, and
    the flask of an order that is neither planned nor running; the order's
    row is locked while its state is checked.
    """
    day = _day(date)
    text = _required(note)
    if amount < 0:
        raise Refused({"amount": _("The amount may not be negative.")})
    base = to_base(amount, vessel.unit)
    _field_checked(Vessel, amount=base)
    with transaction.atomic():
        _hold_flask(vessel)
        Vessel.objects.filter(pk=vessel.pk).update(amount=base)
        return _vessel_movement(
            user, vessel, VesselMovement.Kind.CORRECTION, base,
            _amount(vessel.pk), day, text)


def withdraw(user: Any, vessel: Vessel, *, run: Task,
             amount: Decimal, date: Date | None = None, note: str = ""
             ) -> VesselMovement:
    """Book a withdrawal of AMOUNT from VESSEL into RUN and return it.

    AMOUNT is in the vessel's unit and DATE defaults to today. Raise
    Refused for a nonpositive or excessive amount, a future date, or
    a run or source flask whose order is closed. A refusal changes
    nothing.
    """
    day = _day(date)
    base = _passed(amount, vessel.unit,
                   _("The amount taken must be above zero."))
    with transaction.atomic():
        flask = _flask_order(vessel)
        orders = _lock_orders([run.order_id,
                               *([] if flask is None else [flask])])
        run = _booking_run(run, orders[run.order_id])
        if flask is not None and orders[flask].state not in OPEN_STATES:
            raise _closed(orders[flask])
        return _vessel_movement(
            user, vessel, VesselMovement.Kind.WITHDRAWAL, base,
            _vessel_change(vessel, -base), day, note, run=run)


def dispose(user: Any, vessel: Vessel, amount: Decimal, day: Date | None,
            note: str) -> VesselMovement:
    """Book a disposal of AMOUNT in the flask's unit by USER and return it.

    The flask must take bookings and hold at least the positive AMOUNT.
    DAY defaults to today. Refuse a non-flask, an invalid amount or date,
    a closed order's flask, or a missing NOTE without changing stock.
    """
    day = _day(day)
    note = _required(note)
    if not vessel.flask:
        raise Refused(_("Disposal requires a flask."))
    base = _passed(amount, vessel.unit,
                   _("The amount taken must be above zero."))
    with transaction.atomic():
        _hold_flask(vessel)
        return _vessel_movement(
            user, vessel, VesselMovement.Kind.DISPOSAL, base,
            _vessel_change(vessel, -base), day, note)


def reverse_withdrawal(user: Any, movement: VesselMovement
                       ) -> VesselMovement:
    """Reverse the withdrawal MOVEMENT by USER, dated today: its amount
    returns to its vessel, and the reversal names it as ``reverses``.
    Return the reversal.

    Refuse a movement of another kind, a withdrawal already reversed,
    and a withdrawal from the flask of an order that is neither planned
    nor running.
    """
    if movement.kind != VesselMovement.Kind.WITHDRAWAL:
        raise Refused(_("Only a withdrawal can be reversed here."))
    done = _("The withdrawal is already reversed.")
    try:
        with transaction.atomic():
            vessel = movement.vessel
            _hold_flask(vessel)
            if VesselMovement.objects.filter(reverses=movement).exists():
                raise Refused(done)
            return _vessel_movement(
                user, vessel, VesselMovement.Kind.REVERSAL, movement.amount,
                _vessel_change(vessel, movement.amount),
                timezone.localdate(), reverses=movement)
    except IntegrityError as error:
        raise Refused(done) from error


def transfer(user: Any, source: Vessel, *, amount: Decimal,
             target: Vessel | None = None,
             location: StoragePlace | None = None,
             date: Date | None = None, note: str = ""
             ) -> tuple[VesselMovement, VesselMovement]:
    """Pass AMOUNT, in the unit of the vessel SOURCE, from SOURCE to
    another vessel of its batch, booked by USER, dated DATE, today by
    default, and return the ``transfer_out`` of SOURCE and the
    ``transfer_in`` that names it.

    The target is the stored vessel TARGET, or, when that is None, a new
    stored vessel at LOCATION in the unit of SOURCE, whose first
    movement is the ``transfer_in``. The ``transfer_in`` holds the
    amount converted into the target's base unit, through the molar
    mass of the substance across mass and amount of substance, rounded
    half up to six places.

    Refuse, at ``amount``, an AMOUNT that is not above zero or rounds to
    zero in six places of its unit or of the base unit, one above the
    source's, and one whose converted amount rounds
    to zero; at ``vessel``, a source that is used up; at ``target``, a
    TARGET of another batch, a flask or SOURCE itself, and one the
    amount does not convert into for want of a molar mass; and a DATE
    after today. A source that is the flask of an order that is neither
    planned nor running is refused too. A refusal changes nothing.
    """
    day = _day(date)
    base = _passed(amount, source.unit,
                   _("The amount passed must be above zero."))
    if target is None:
        converted = base
    else:
        if target.batch_id != source.batch_id or target.flask \
                or target.pk == source.pk:
            raise Refused({"target": _(
                "Choose another stored vessel of the same batch.")})
        converted = convert(base, BASE_UNIT[source.unit],
                            BASE_UNIT[target.unit],
                            source.batch.substance.mw)
        if converted is None:
            raise Refused({"target": _(
                "The substance has no molar mass to convert the amount "
                "into the unit of the target.")})
        converted = converted.quantize(BASE_PLACES, ROUND_HALF_UP)
        if converted <= 0:
            raise Refused({"amount": _(
                "The amount rounds to zero in the target's unit.")})
    with transaction.atomic():
        _hold_flask(source)
        list(Vessel.objects.select_for_update().filter(
            pk__in=[source.pk, *([] if target is None else [target.pk])]
            ).order_by("pk").values_list("pk", flat=True))
        out = _vessel_movement(
            user, source, VesselMovement.Kind.TRANSFER_OUT, base,
            _vessel_change(source, -base), day, note)
        if target is None:
            into = _open(user, source.batch, source.unit, converted, day,
                         location=location, note=note,
                         kind=VesselMovement.Kind.TRANSFER_IN,
                         transfer=out)
        else:
            into = _vessel_movement(
                user, target, VesselMovement.Kind.TRANSFER_IN, converted,
                _vessel_change(target, converted), day, note, transfer=out)
    return out, into
