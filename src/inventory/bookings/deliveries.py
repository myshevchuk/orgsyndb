"""The bookings of deliveries: open deliveries, their collection on a
delivery note, past notes and their reversal."""

from collections import defaultdict
from collections.abc import Sequence
from datetime import date as Date
from typing import Any

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from inventory.bookings.common import (COLLIDED, OTHER_SUBSTANCE,
                                       RECIPIENT_REQUIRED, Refused,
                                       _attributed, _checked, _day, _held,
                                       _lock, _movement, _required, _shift)
from inventory.figures import quarter_of
from inventory.models import (Article, Batch, DeliveryLine, DeliveryNote,
                              EnteredConsumption, Item, Movement, Recipient)


NOTE_NUMBER_TAKEN = gettext_lazy("Another delivery note has this number.")


def book_historical_note(
        user: Any, *, date: Date,
        lines: Sequence[tuple[Item, Batch | None, int]],
        number: str | None = "", recipient: Recipient | None = None,
        note: str = "") -> DeliveryNote:
    """Record and return a historical delivery note made by USER.

    The note holds DATE, NUMBER, RECIPIENT, NOTE and a line for each of
    LINES, triples of an item, a batch of the item's substance and a
    count; it changes no quantity. An empty NUMBER is none. Refuse,
    with the position of the line concerned where there is one: a note
    without lines; an item whose article has no article number; a line
    without a batch or with a batch of another substance than the
    item's, at ``batch``; an item and batch twice, at ``batch``; a
    count of zero or less; an item with an entered consumption value
    for the quarter of DATE. Refuse too a DATE after today, a NUMBER
    another note has, and a value too long for its field. A refusal
    records nothing.
    """
    day = _day(date)
    if not lines:
        raise Refused(_("A delivery note needs at least one line."))
    lines = _delivery_rows(lines, _("The item and batch are already in "
                                    "the note."))
    record = _checked_note(user, day, number, recipient, note, True)
    try:
        with transaction.atomic():
            _lock([item for item, _batch, _count in lines])
            _check_quarters(lines, day)
            _attributed(record, user).save()
            for item, batch, count in lines:
                DeliveryLine.objects.create(delivery_note=record,
                                            item=item, batch=batch,
                                            count=count)
    except IntegrityError as error:
        raise _note_collision(record) from error
    return record


def book_open(user: Any, *, date: Date,
              lines: Sequence[tuple[Item, Batch | None, int]],
              recipient: Recipient | None = None, own_use: bool = False,
              note: str = "") -> list[Movement]:
    """Book deliveries dated DATE for USER and return them in row order.

    LINES contains one or more triples of item, batch and positive count.
    Supply exactly one of RECIPIENT or OWN_USE. NOTE is recorded on each
    delivery. A batch short of containers takes the difference from the
    share of unknown batch by an assignment. Refuse a future date, empty
    booking, item without an article number, missing or mismatched batch,
    duplicate item and batch, and a count the two shares cannot cover
    after the preceding rows. A refusal identifies the row where
    applicable and leaves stock unchanged.
    """
    day = _day(date)
    if (recipient is not None) == own_use:
        raise Refused({"recipient": str(RECIPIENT_REQUIRED)})
    if not lines:
        raise Refused(_("Enter at least one delivery."))
    rows = _delivery_rows(lines, _("The item and batch are already in "
                                   "the booking."))
    try:
        with transaction.atomic():
            _lock([item for item, _batch, _count in rows])
            return [_deliver(user, item, batch, count, day, position,
                             recipient=recipient, own_use=own_use, note=note)
                    for position, (item, batch, count) in enumerate(rows)]
    except IntegrityError as error:
        raise Refused(str(COLLIDED)) from error


def open_deliveries() -> QuerySet[Movement]:
    """Return unreversed, uncollected deliveries to recipients."""
    return Movement.objects.filter(
        kind=Movement.Kind.DELIVERY, delivery_note__isnull=True,
        reversal__isnull=True, own_use=False)


def collect_note(user: Any, *, recipient: Recipient | None,
                 deliveries: Sequence[Movement], date: Date,
                 number: str | None = "",
                 note: str = "") -> DeliveryNote:
    """Collect DELIVERIES in a current note for RECIPIENT and return it.

    The note belongs to USER and records DATE, NUMBER and NOTE.
    Its lines sum the chosen deliveries by item and batch. Collection
    sets their delivery note and leaves stock and movement dates intact.
    Refuse a missing recipient, an empty selection, a delivery that is
    no longer open for RECIPIENT, a DATE after today or before a chosen
    delivery, a duplicate NUMBER and metadata too long for its field.
    A refusal changes nothing.
    """
    day = _day(date)
    if not deliveries:
        raise Refused(_("Select at least one open delivery."))
    unavailable = _("Some selected deliveries are no longer open.")
    if not recipient:
        raise Refused(unavailable)
    ids = {movement.pk for movement in deliveries}
    record = _checked_note(user, day, number, recipient, note, False)
    available = open_deliveries().filter(pk__in=ids, recipient=recipient)
    try:
        with transaction.atomic():
            selected = list(available.select_related("item").order_by("pk"))
            if len(selected) != len(ids):
                raise Refused(unavailable)
            _lock([movement.item for movement in selected])
            if any(movement.date > day for movement in selected):
                raise Refused({"date": _(
                    "The note date may not be before a selected "
                    "delivery.")})
            _attributed(record, user).save()
            claimed = available.update(delivery_note=record)
            if claimed != len(ids):
                raise Refused(unavailable)
            counts: dict[tuple[int, int], int] = defaultdict(int)
            for movement in selected:
                key = movement.item_id, movement.batch_id
                counts[key] += movement.count
            DeliveryLine.objects.bulk_create([
                DeliveryLine(delivery_note=record, item_id=item_id,
                             batch_id=batch_id, count=count)
                for (item_id, batch_id), count in counts.items()
            ])
    except IntegrityError as error:
        raise _note_collision(record) from error
    return record


def _delivery_rows(
        lines: Sequence[tuple[Item, Batch | None, int]], duplicate: str
        ) -> list[tuple[Item, Batch, int]]:
    """Return LINES with their batches checked.

    Refuse a row without a numbered item, a batch of its substance or
    a positive count. Refuse a repeated item and batch with DUPLICATE.
    """
    numbers = dict(Article.objects.filter(
        pk__in={item.article_id for item, _batch, _count in lines}
    ).order_by().values_list("pk", "article_number"))
    checked = []
    seen: set[tuple[int, int]] = set()
    for position, (item, batch, count) in enumerate(lines):
        if numbers.get(item.article_id) is None:
            raise Refused({"item": _(
                "Enter the item's article number before its first "
                "delivery.")}, line=position)
        if batch is None:
            raise Refused({"batch": _("Choose the batch.")}, line=position)
        if batch.substance_id != item.article_id:
            raise Refused({"batch": str(OTHER_SUBSTANCE)}, line=position)
        if (item.pk, batch.pk) in seen:
            raise Refused({"batch": duplicate}, line=position)
        seen.add((item.pk, batch.pk))
        if count <= 0:
            raise Refused({"count": _("The count must be above zero.")},
                          line=position)
        checked.append((item, batch, count))
    return checked


def _checked_note(user: Any, day: Date, number: str | None,
                  recipient: Recipient | None, note: str,
                  historical: bool) -> DeliveryNote:
    """Return an unsaved delivery note with validated fields.

    Refuse metadata that does not fit the note or a number in use.
    """
    record = DeliveryNote(number=number or None, date=day,
                          recipient=recipient, note=note,
                          historical=historical, created_by=user)
    _checked(record)
    if record.number and DeliveryNote.objects.filter(
            number=record.number).exists():
        raise Refused({"number": str(NOTE_NUMBER_TAKEN)})
    return record


def _note_collision(record: DeliveryNote) -> Refused:
    """Return a refusal for the conflicting booking of RECORD."""
    if record.number and DeliveryNote.objects.filter(
            number=record.number).exists():
        return Refused({"number": str(NOTE_NUMBER_TAKEN)})
    return Refused(str(COLLIDED))


def _deliver(user: Any, item: Item, batch: Batch, count: int, day: Date,
             position: int, *, recipient: Recipient | None,
             own_use: bool, note: str) -> Movement:
    """Book and return a delivery from the locked ITEM's share of BATCH.

    COUNT containers leave on DAY, to RECIPIENT or for OWN_USE, with NOTE.
    An assignment covers a shortage from unknown batch.
    Refuse at POSITION when the two shares hold fewer than COUNT.
    """
    lacking = max(count - _held(item, batch), 0)
    if lacking:
        after = _shift(item, None, -lacking)
        if after is None:
            raise Refused({"count": _(
                "Only %(quantity)s containers of %(item)s are left for "
                "the batch %(batch)s.") % {
                    "quantity": _held(item, batch) + _held(item, None),
                    "item": item, "batch": batch}}, line=position)
        after = _shift(item, batch, lacking)
        _movement(user, item, Movement.Kind.ASSIGNMENT, lacking, after, day,
                  batch=batch)
    after = _shift(item, batch, -count)
    return _movement(user, item, Movement.Kind.DELIVERY, count, after,
                     day, batch=batch,
                     recipient=recipient, own_use=own_use, note=note)


def _check_quarters(lines: Sequence[tuple[Item, Batch, int]],
                    day: Date) -> None:
    """Refuse a historical note dated DAY at the first row of LINES whose
    item has an entered consumption value for the quarter of DAY."""
    year, quarter = quarter_of(day)
    held = set(EnteredConsumption.objects.filter(
        item_id__in={item.pk for item, _batch, _count in lines},
        year=year, quarter=quarter
    ).order_by().values_list("item_id", flat=True))
    for position, (item, _batch, _count) in enumerate(lines):
        if item.pk in held:
            raise Refused({"count": _(
                "%(item)s has an entered consumption value for Q%(quarter)s "
                "%(year)s.") % {"item": item, "quarter": quarter,
                                "year": year}}, line=position)


def reverse_historical(user: Any, delivery_note: DeliveryNote, *,
                       note: str) -> DeliveryNote:
    """Mark the historical DELIVERY_NOTE reversed with NOTE, by USER, and
    return it as stored.

    Refuse an empty NOTE, a current note, whose lines are reversed
    through their movements, and a note already reversed.
    """
    text = _required(note)
    with transaction.atomic():
        if not DeliveryNote.objects.filter(
                pk=delivery_note.pk, historical=True, reversed=False
                ).update(reversed=True, reversal_note=text):
            stored = DeliveryNote.objects.get(pk=delivery_note.pk)
            if not stored.historical:
                raise Refused(_("A current delivery note is reversed line "
                                "by line, through its movements."))
            raise Refused(_("The delivery note is already reversed."))
        stored = DeliveryNote.objects.get(pk=delivery_note.pk)
        _attributed(stored, user).save(
            update_fields=["reversed", "reversal_note"])
    return stored
