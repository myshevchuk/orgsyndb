"""Every change of an item's quantity or a vessel's amount, and the
records that go with it.

Each booking runs in one transaction. A share of an item, which is the
containers of one batch or of unknown batch, and a vessel's amount change
by one conditional ``UPDATE`` of the row, which names the condition the
change needs, such as ``quantity >= n``, and is read back in the same
transaction; the value an instance passed in holds is never trusted. An
item's quantity changes by the same amount as the share, in the same
transaction, so that it is always the sum of the item's shares. Two
bookings prepared from the same share therefore never take more than it
holds. A booking that changes several rows locks orders first, then items,
then vessels, each in the order of their IDs, and does so before it reads
a share or a vessel, so that two bookings never wait for each other and
a booking reads what the booking before it stored. A booking that is
refused raises Refused and changes nothing; so does one that meets a
unique violation, such as a concurrent first booking into one share
would cause.

Recording a batch from an order stage and every booking on a flask lock the
row of the order and check in the booking's transaction that the order is
planned or running, so that a booking prepared while the order was open
and stored after it closed is refused. A closure of the order takes the
same lock.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date as Date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import F, OuterRef, QuerySet, Subquery
from django.db.models.functions import Round
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from inventory.figures import (BASE_PLACES, convert, proposed_amount,
                               quarter_of, to_base)
from inventory.models import (BASE_UNIT, Article, ArticleCategory, Batch,
                              BatchStock, DeliveryLine, DeliveryNote,
                              EnteredConsumption, Item, Movement, Recipient,
                              Source, StoragePlace, Supplier, Unit, Vessel,
                              VesselMovement, shown)
from orgsyndb_web import lock
from orgsyndb_web.lab_settings import get_setting
from registry.models import Substance
from tasks.closing import amounts
from tasks.models import OPEN_STATES, State, Order, Stage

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
    """Return the ID of the order whose stage made the batch of VESSEL
    when VESSEL is a flask, else None."""
    return Vessel.objects.filter(pk=vessel.pk, flask=True).values_list(
        "batch__stage__order_id", flat=True).first()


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


def _number(article_number: str | None) -> str | None:
    """Return ARTICLE_NUMBER stripped, or None for none or an empty
    one."""
    return (article_number or "").strip() or None


def _stored_number(article_id: int) -> str | None:
    """Return the article number the article ARTICLE_ID has in the
    database."""
    return Article.objects.filter(pk=article_id).values_list(
        "article_number", flat=True).get()


def number_taken(article: Article | None, article_number: str) -> bool:
    """Whether an article other than ARTICLE has ARTICLE_NUMBER; ARTICLE
    is None for one not yet created."""
    others = Article.objects.filter(article_number=article_number)
    if article is not None:
        others = others.exclude(pk=article.pk)
    return others.exists()


OTHER_SUBSTANCE = gettext_lazy("The batch is of another substance.")
NOTE_NUMBER_TAKEN = gettext_lazy("Another delivery note has this number.")
COLLIDED = gettext_lazy(
    "The stock changed while this was booked; check the counts and book "
    "again.")
TAKEN = gettext_lazy(
    "This article already has an item of this size and unit.")
NUMBER_TAKEN = gettext_lazy("Another article has this article number.")


def _numbered(user: Any, article: Article, number: str) -> None:
    """Give ARTICLE, which has no article number, NUMBER, recorded in its
    history as a change by USER; refuse a number another article has
    and an article that has one by now. The lock (``orgsyndb_web.lock``)
    is taken in the caller's transaction before anything is written."""
    lock.hold()
    if number_taken(article, number):
        raise Refused({"article_number": str(NUMBER_TAKEN)})
    if not Article.objects.filter(
            pk=article.pk, article_number__isnull=True).update(
                article_number=number):
        raise Refused({"article_number": _(
            "The article already has an article number.")})
    stored = Article.objects.get(pk=article.pk)
    _attributed(stored, user).save(update_fields=["article_number"])


def assign_article_number(user: Any, article: Article,
                          article_number: str) -> Article:
    """Give ARTICLE, which has no article number, ARTICLE_NUMBER,
    recorded in its history as a change by USER, and return the article
    as stored.

    Refuse an empty or too long ARTICLE_NUMBER, an article that already
    has one, and a number another article has.
    """
    number = _number(article_number)
    if number is None:
        raise Refused({"article_number": _("Enter an article number.")})
    _checked(Article(substance_id=article.pk, article_number=number))
    try:
        with transaction.atomic():
            _numbered(user, article, number)
    except IntegrityError as error:
        raise Refused({"article_number": str(NUMBER_TAKEN)}) from error
    return Article.objects.get(pk=article.pk)


def set_category(user: Any, article: Article,
                 category: ArticleCategory | None) -> Article:
    """Set and return ARTICLE with CATEGORY, attributed to USER.

    An unchanged category leaves the history as it is. With USER None,
    history uses the signed-in user of the request. Raise
    Article.DoesNotExist if the article has been deleted, or Refused
    if CATEGORY no longer exists.
    """
    try:
        with transaction.atomic():
            lock.hold()
            stored = Article.objects.select_related("substance").get(
                pk=article.pk)
            if stored.category_id != (None if category is None
                                      else category.pk):
                stored.category = category
                _checked(stored)
                if user is not None:
                    _attributed(stored, user)
                stored.save(update_fields=["category"])
    except IntegrityError as error:
        if (category is not None
                and not ArticleCategory.objects.filter(
                    pk=category.pk).exists()):
            raise Refused({"category": _(
                "This category no longer exists.")}) from error
        raise
    return stored


def create_article(user: Any, *, substance: Substance,
                   article_number: str | None = None,
                   category: ArticleCategory | None = None) -> Article:
    """Create and return the article of SUBSTANCE, attributed to USER.

    A blank ARTICLE_NUMBER is stored as None. CATEGORY is optional.
    Refuse a substance that already has an article, a number another
    article has, a deleted category, or a value its field does not
    allow.
    """
    number = _number(article_number)
    article = Article(substance=substance, article_number=number,
                      category=category)
    try:
        with transaction.atomic():
            lock.hold()
            Substance.objects.select_for_update().filter(
                pk=substance.pk).first()
            if Article.objects.filter(pk=substance.pk).exists():
                raise Refused({"substance": _(
                    "This substance already has an article.")})
            if number is not None and number_taken(None, number):
                raise Refused({"article_number": str(NUMBER_TAKEN)})
            _checked(article)
            _attributed(article, user).save(force_insert=True)
    except IntegrityError as error:
        if (category is not None
                and not ArticleCategory.objects.filter(
                    pk=category.pk).exists()):
            raise Refused({"category": _(
                "This category no longer exists.")}) from error
        if number is not None and number_taken(None, number):
            raise Refused({"article_number": str(NUMBER_TAKEN)}) from error
        if Article.objects.filter(pk=substance.pk).exists():
            raise Refused({"substance": _(
                "This substance already has an article.")}) from error
        raise
    return article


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
        raise Refused({"size": taken}) from error
    return item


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


def _passed(amount: Decimal, unit: str, message: str) -> Decimal:
    """Return AMOUNT of UNIT in its base unit, rounded half up to six
    places; refuse with MESSAGE, at ``amount``, an AMOUNT that is zero or
    less, or that rounds to zero in six places of UNIT or of its base
    unit."""
    if amount.quantize(BASE_PLACES, ROUND_HALF_UP) <= 0 \
            or to_base(amount, unit) <= 0:
        raise Refused({"amount": message})
    return to_base(amount, unit)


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


def _field_checked(model: type[Any], **values: Any) -> None:
    """Refuse a value that the field of MODEL named by its keyword does
    not allow, such as a text that is too long or an unknown unit."""
    for name, value in values.items():
        try:
            model._meta.get_field(name).clean(value, None)
        except ValidationError as error:
            raise Refused({name: " ".join(error.messages)}) from error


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


def record_batch(user: Any, *, substance: Substance,
                 source: str = Source.MADE, number: str = "",
                 journal_entry: Any = None, stage: Stage | None = None,
                 date: Date | None = None, supplier: Supplier | None = None,
                 supplier_article_number: str = "", supplier_batch: str = "",
                 note: str = "", amount: Decimal | None = None,
                 unit: str = "", location: StoragePlace | None = None
                 ) -> Batch:
    """Record a batch of SUBSTANCE, made in the lab or bought as SOURCE
    says, booked by USER, and return it.

    A made batch has a NUMBER and may name a JOURNAL_ENTRY, an entry of
    the lab journal; a bought one has the SUPPLIER and the supplier's
    article number and batch. DATE is the day it was made or received,
    or None.

    With an AMOUNT of UNIT the batch opens its first vessel in the same
    transaction, a stored vessel at LOCATION. A batch made by the order
    stage STAGE needs the AMOUNT, which is its yield: it opens the
    batch's flask when LOCATION is empty and a stored vessel there
    otherwise, and the batch names the stage's journal entry when the
    stage names one, whatever JOURNAL_ENTRY says. The row of the stage's
    order is locked and its state checked in the transaction.

    Refuse a SOURCE that is neither made nor bought; a made batch
    without a number, or with a supplier's field; a bought batch with a
    number, entry or stage; a NUMBER another made batch has regardless of
    case, naming that batch; a SUBSTANCE the stage does not make
    (``Stage.products``); a stage whose order is neither planned nor
    running; an AMOUNT below zero, or for a stage one that is not above
    zero or missing; an unknown UNIT; a DATE after today; and a value
    too long for its field. A refusal changes nothing.
    """
    if source not in Source.values:
        raise Refused({"source": _("The source is made or bought.")})
    made = source == Source.MADE
    number = (number or "").strip()
    if stage is not None:
        if not made:
            raise Refused({"source": _(
                "A batch made by a stage is made in the lab.")})
        if substance not in stage.products():
            raise Refused({"substance": _(
                "Stage %(position)s of order %(number)s does not make "
                "%(substance)s.") % {
                    "position": stage.position,
                    "number": stage.order.number,
                    "substance": substance}})
    base = _batch_amount(amount, unit, stage is not None)
    if base is not None:
        _field_checked(Vessel, amount=base)
    batch = Batch(
        substance=substance, source=source, number=number,
        journal_entry=journal_entry, stage=stage, date=date,
        yield_amount=base if stage is not None else None,
        yield_unit=unit if stage is not None else "",
        supplier=supplier, supplier_article_number=supplier_article_number,
        supplier_batch=supplier_batch, note=note)
    _checked(batch)
    try:
        with transaction.atomic():
            if stage is not None:
                order = _lock_orders([stage.order_id])[stage.order_id]
                if order.state not in OPEN_STATES:
                    raise Refused({"stage": _(
                        "Order %(number)s is neither planned nor "
                        "running.") % {"number": order.number}})
                stage.order = order
                if substance not in stage.products():
                    raise Refused({"substance": _(
                        "Stage %(position)s of order %(number)s does not "
                        "make %(substance)s.") % {
                            "position": stage.position,
                            "number": order.number,
                            "substance": substance}})
                entry = Stage.objects.filter(
                    pk=stage.pk).values_list(
                        "journal_entry_id", flat=True).first()
                if entry is not None:
                    batch.journal_entry_id = entry
            if made:
                holder = Batch.objects.filter(
                    source=Source.MADE, number_key=number.casefold()
                    ).first()
                if holder is not None:
                    raise Refused({"number": _taken_number(holder)})
            _attributed(batch, user).save(force_insert=True)
            if base is not None:
                _open(user, batch, unit, base, _day(None),
                      flask=stage is not None and location is None,
                      location=location)
    except IntegrityError as error:
        raise Refused({"number": _taken_number(None)}) from error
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
    with transaction.atomic():
        _hold_flask(vessel)
        Vessel.objects.filter(pk=vessel.pk).update(amount=base)
        return _vessel_movement(
            user, vessel, VesselMovement.Kind.CORRECTION, base,
            _amount(vessel.pk), day, text)


def withdraw(user: Any, vessel: Vessel, *, stage: Stage,
             amount: Decimal, date: Date | None = None, note: str = ""
             ) -> VesselMovement:
    """Book AMOUNT, in the vessel's unit, taken from VESSEL into the order
    stage STAGE by USER, dated DATE, today by default, and return the
    withdrawal.

    Refuse an AMOUNT that is not above zero or rounds to zero in six
    places of its unit or of the base unit, an AMOUNT above the
    vessel's, a vessel that is used up, a DATE after today, a stage whose
    order is neither planned nor running, and the flask of an order that is
    neither; the rows of
    the orders are locked while their states are checked.
    """
    day = _day(date)
    base = _passed(amount, vessel.unit,
                   _("The amount taken must be above zero."))
    with transaction.atomic():
        flask = _flask_order(vessel)
        orders = _lock_orders([stage.order_id,
                               *([] if flask is None else [flask])])
        order = orders[stage.order_id]
        if order.state not in OPEN_STATES:
            raise Refused({"stage": _(
                "Order %(number)s is neither planned nor running.")
                % {"number": order.number}})
        if flask is not None and orders[flask].state not in OPEN_STATES:
            raise _closed(orders[flask])
        return _vessel_movement(
            user, vessel, VesselMovement.Kind.WITHDRAWAL, base,
            _vessel_change(vessel, -base), day, note, stage=stage)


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
        flask=True, amount__gt=0, batch__stage__order_id=order.pk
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
                        confirmed: str | None) -> list[Rest]:
    """Return the rests of ORDER approved for its closure to STATE; the
    caller holds the order's lock in the closing transaction.

    Raise FlaskRestRefused for a large rest on ending or for unconfirmed
    rests on failing or cancelling.
    """
    rests = flask_rests(order)
    if state == State.ENDED:
        large = [rest for rest in rests if not rest.small]
        if large:
            raise FlaskRestRefused(
                _("The order cannot end while these flasks hold large "
                  "rests: %(amounts)s.") % {"amounts": amounts(large)}, large)
    elif rests and confirmed != confirmation(order, state, rests):
        raise FlaskRestRefused(
            _("Confirm disposal of %(amounts)s before closing the order.")
            % {"amounts": amounts(rests)}, rests)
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
                 confirmed: str | None) -> list[VesselMovement]:
    """Book the flask rests for ORDER's closure and return the movements.

    The caller holds the ORDER lock in the closing transaction. An end
    writes off small rests and refuses large ones. A failure or
    cancellation disposes of rests with matching CONFIRMED. A refusal
    raises FlaskRestRefused and books nothing.
    """
    _lock_orders([order.pk])
    rests = check_flask_closure(order, state, confirmed)
    return book_flask_closure(user, order, state, rests)
