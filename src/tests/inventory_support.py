"""Fixtures and helpers shared by the inventory tests."""

import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

from django.test import TestCase

from . import (berlin, context_form, make_batch, make_item, make_recipient,
               make_user, make_vessel, sent_messages, substance_for, ticking)

NOW = berlin(2026, 11, 4, 8)
TODAY = date(2026, 11, 4)
MICRO = "µ"
LIST = "/inventory/end-products/"
ARTICLES = "/inventory/end-products/articles/"
BATCHES = "/inventory/batches/"
VESSELS = "/inventory/vessels/"
DELIVERIES = "/inventory/deliveries/"
NEW_ARTICLE = "/inventory/end-products/new-article/"
NEW_ITEM = "/inventory/end-products/new/"
NEW_NOTE = "/inventory/deliveries/new/"
HISTORICAL_NOTE = "/inventory/deliveries/historical/"
MAINTENANCE = "/maintenance/"
OPEN_DELIVERIES = "/inventory/deliveries/open/"
NEW_OPEN = "/inventory/deliveries/open/new/"
# The English label of the recipient of the open deliveries that the
# helpers book when a test names none.
RECIPIENT = "Production"
NEW_BATCH = "/inventory/batches/new/"
COMPOUND_PAGE = re.compile(r"/compounds/[^/]+/\Z")
SUBSTANCE_PAGE = re.compile(r"/registry/substances/\d+/\Z")
NOTE_PAGE = re.compile(r"/inventory/deliveries/\d+/\Z")
KINDS = {"opening": "Anfangsbestand", "delivery": "Abgabe",
         "assignment": "Zuordnung", "filling": "Abfüllung",
         "correction": "Korrektur", "reversal": "Storno"}
VESSEL_KINDS = {"opening": "Anfangsmenge", "filling": "Abfüllung",
                "withdrawal": "Entnahme",
                "transfer_out": "Umfüllung (Abgang)",
                "transfer_in": "Umfüllung (Zugang)",
                "correction": "Korrektur", "remainder": "Restausbuchung",
                "reversal": "Storno"}
LEVELS = {"out": "aufgebraucht", "critical": "kritisch", "low": "niedrig",
          "watch": "beobachten", "ok": "ausreichend",
          "undelivered": "noch nie abgegeben", "dormant": "ruhend"}


def visible_text(element: Any) -> str:
    """The text of ``element`` without that of its
    ``span.visually-hidden`` descendants."""
    from . import Element
    parts: list[str] = []

    def collect(node: Any) -> None:
        for child in node.children:
            if isinstance(child, Element):
                if child.tag == "span" and "visually-hidden" in child.classes:
                    continue
                collect(child)
            else:
                parts.append(str(child))

    collect(element)
    return "".join(parts).strip()


def item_url(item: Any, action: str = "") -> str:
    return f"/inventory/items/{item.pk}/" + (
        f"{action}/" if action else "")


def movement_url(movement: Any, action: str = "reverse") -> str:
    return (f"/inventory/items/{movement.item_id}/movements/"
            f"{movement.pk}/{action}/")


def batch_url(batch: Any, action: str = "") -> str:
    return f"/inventory/batches/{batch.pk}/" + (
        f"{action}/" if action else "")


def vessel_url(vessel: Any, action: str = "") -> str:
    return f"/inventory/vessels/{vessel.pk}/" + (
        f"{action}/" if action else "")


def vessel_movement_url(movement: Any, action: str = "reverse") -> str:
    return f"/inventory/vessels/movements/{movement.pk}/{action}/"


def note_url(note: Any, action: str = "") -> str:
    return f"/inventory/deliveries/{note.pk}/" + (
        f"{action}/" if action else "")


def num(shown: Any) -> Decimal | None:
    """The first number in a cell or a text, read with the decimal comma
    of a German page or the decimal point of an English one; None when
    there is none."""
    text = shown if isinstance(shown, str) else shown.text()
    found = re.search(r"-?\d[\d.,]*", text)
    if not found:
        return None
    token = found.group()
    if "," in token:
        token = token.replace(".", "").replace(",", ".")
    return Decimal(token.rstrip("."))


def has_number(text: str, shown: str) -> bool:
    """Whether ``shown`` stands in ``text`` as a number of its own."""
    return re.search(rf"(?<![\d,.]){re.escape(shown)}(?!\d|[,.]\d)",
                     text) is not None


def has_amount(text: str, number: str, unit: str) -> bool:
    """Whether ``text`` shows ``number`` and ``unit`` side by side,
    however they are spaced."""
    return re.search(
        rf"(?<![\d,.]){re.escape(number)}\s*{re.escape(unit)}(?!\w)",
        text) is not None


NUMBER = re.compile(r"(?<![\w.,])\d+(?![\w.,])")


def _follows(node: Any) -> Any:
    """The element after ``node`` among its siblings when it is a term
    or a cell, which its description or its neighbour completes."""
    from . import Element
    if node.tag not in ("dt", "td", "th") or node.parent is None:
        return None
    siblings = [c for c in node.parent.children if isinstance(c, Element)]
    later = siblings[siblings.index(node) + 1:]
    return later[0] if later else None


def count_after(text: str, label: str, others: list[str]) -> int | None:
    """The first whole number that ``text`` shows after ``label`` and
    before any of ``others``, None when there is none."""
    start = text.index(label) + len(label)
    stops = [i for i in (text.find(o, start) for o in others) if i >= 0]
    found = NUMBER.search(text[start:min(stops, default=len(text))])
    return int(found.group()) if found else None


def count_beside(node: Any, label: str, others: list[str],
                 skip: Callable[[Any], bool] | None = None
                 ) -> int | None:
    """The count a page shows with ``label``, found from the element
    ``node`` that shows it: the first whole number after the label, in
    the nearest element around ``node``, its neighbour cell or
    description included, that shows one before another of ``others``;
    the elements for which ``skip`` holds are left out of the texts."""
    while node is not None and node.tag not in ("main", "body", "#root"):
        after = _follows(node)
        text = " ".join(part for part in (
            node.text(skip), after.text(skip) if after is not None else "")
            if part)
        if label in text:
            found = count_after(text, label, others)
            if found is not None:
                return found
        node = node.parent
    return None


class _Model:
    """A model of ``inventory.models`` that is imported when a test
    first uses it, so that a module of tests that names it is collected
    where the model is missing, and its tests fail one by one."""

    def __init__(self, name: str) -> None:
        self.name = name

    def __getattr__(self, attribute: str) -> Any:
        from inventory import models
        return getattr(getattr(models, self.name), attribute)


BatchStock = _Model("BatchStock")


def snapshot() -> dict[str, Any]:
    """Everything the bookings change, to compare before and after a
    refusal."""
    from inventory.models import (Article, Batch, DeliveryLine,
                                  DeliveryNote, EnteredConsumption, Item,
                                  Movement, Vessel, VesselMovement)
    return {
        "articles": sorted(Article.objects.values_list(
            "pk", "article_number", "category")),
        "items": sorted(Item.objects.values_list(
            "pk", "quantity", "note")),
        "movements": sorted(Movement.objects.values_list("pk", "count")),
        "notes": sorted(DeliveryNote.objects.values_list(
            "pk", "number", "recipient_id", "note", "reversed")),
        "lines": sorted(DeliveryLine.objects.values_list("pk", "count")),
        "entered": sorted(EnteredConsumption.objects.values_list(
            "item_id", "year", "quarter", "count")),
        "batches": sorted(Batch.objects.values_list(
            "pk", "number", "journal_entry_id", "yield_amount", "note")),
        "vessels": sorted(Vessel.objects.values_list(
            "pk", "amount", "location_id", "note")),
        "vessel_movements": sorted(VesselMovement.objects.values_list(
            "pk", "kind", "amount")),
    }


def fresh(record: Any) -> Any:
    return type(record).objects.get(pk=record.pk)


def share(item: Any, batch: Any = None) -> int:
    """The containers of ``item`` in the share of ``batch``, the share of
    unknown batch for None; zero where the item has no such row."""
    from inventory.models import BatchStock
    return sum(BatchStock.objects.filter(
        item=item, batch=batch).values_list("quantity", flat=True))


def shares(item: Any) -> dict[int | None, int]:
    """The shares of ``item`` that hold containers, by the id of their
    batch, None for the share of unknown batch."""
    from inventory.models import BatchStock
    return {stock.batch_id: stock.quantity for stock in
            BatchStock.objects.filter(item=item) if stock.quantity}


def expected(*pairs: tuple[Any, int]) -> dict[int | None, int]:
    """The shares ``shares`` returns for the PAIRS of a batch, None for
    unknown, and the containers it holds; a pair of zero holds none."""
    return {None if batch is None else batch.pk: count
            for batch, count in pairs if count}


def stock_snapshot() -> list[tuple[int, int | None, int]]:
    """Every share of every item: its item, its batch and its count."""
    from inventory.models import BatchStock
    return sorted(BatchStock.objects.values_list(
        "item_id", "batch_id", "quantity"),
        key=lambda row: (row[0], row[1] is not None, row[1] or 0))


def set_shares(item: Any, *pairs: tuple[Any, int]) -> None:
    """Give ``item`` the shares of PAIRS, each a batch, None for the
    share of unknown batch, and the containers it holds, and the
    quantity that is their sum; a share the item has and PAIRS leave out
    becomes zero. Nothing is booked."""
    from inventory.models import BatchStock, Item
    BatchStock.objects.filter(item=item).update(quantity=0)
    for batch, count in pairs:
        BatchStock.objects.update_or_create(
            item=item, batch=batch, defaults={"quantity": count})
    Item.objects.filter(pk=item.pk).update(
        quantity=sum(count for _, count in pairs))


def batch_for(item: Any, user: Any = None) -> Any:
    """The first batch of the substance of ``item``, or a made batch of
    it that is created when there is none."""
    from django.contrib.auth import get_user_model
    from inventory.models import Batch
    found = Batch.objects.filter(
        substance=item.article.substance).order_by("pk").first()
    if found is not None:
        return found
    from . import make_batch
    return make_batch(user or get_user_model().objects.order_by(
        "pk").first(), substance=item.article.substance)


def delivery_line(item: Any, count: int, batch: Any = None
                  ) -> tuple[Any, Any, int]:
    """The line of ``count`` containers of ``item`` from ``batch``, for
    an open delivery; when BATCH is None, the first batch whose share of
    the item holds ``count`` containers, else the first batch of the
    item's substance.

    The containers of unknown batch that the line takes beyond what the
    batch holds are first moved into the batch's share, as a stock
    count would have left them, so that the booking books no
    assignment; the move is left out when the item holds fewer than
    ``count`` altogether, and the booking is refused as before."""
    from django.db.models import F
    from inventory.models import Batch, BatchStock
    if batch is None:
        holding = BatchStock.objects.filter(
            item=item, batch__isnull=False, quantity__gte=count
        ).order_by("batch_id").values_list("batch_id", flat=True).first()
        batch = (Batch.objects.get(pk=holding) if holding is not None
                 else batch_for(item))
    needed = max(count - share(item, batch), 0)
    if 0 < needed <= share(item, None):
        BatchStock.objects.filter(item=item, batch=None).update(
            quantity=F("quantity") - needed)
        BatchStock.objects.get_or_create(
            item=item, batch=batch, defaults={"quantity": 0})
        BatchStock.objects.filter(item=item, batch=batch).update(
            quantity=F("quantity") + needed)
    return item, batch, count


def historical_line(item: Any, count: int, batch: Any = None
                    ) -> tuple[Any, Any, int]:
    """The line of ``count`` containers of ``item`` from ``batch``, the
    first batch of its substance when it is None, for a historical
    note, which moves no stock."""
    return item, batch or batch_for(item), count


def newest_movement(item: Any) -> Any:
    return item.movements.order_by("-pk").first()


def ledger(root: Any) -> list[tuple[str, Any]]:
    """The body rows of an item page's movements table, ``#movements``,
    in page order, each with the kind its text names."""
    movements = root.find("table", id="movements")
    assert movements is not None, "the page has no table #movements"
    found = []
    for row in movements.find_all("tr"):
        if not row.find("td"):
            continue
        text = row.text()
        named = [(text.find(label), kind) for kind, label in KINDS.items()
                 if label in text]
        if named:
            found.append((min(named)[1], row))
    return found


def vessel_ledger(root: Any) -> list[tuple[str, Any]]:
    """The body rows of a vessel's page that show a movement, in page
    order, each with the kind its text names; the rows of the history
    widget, ``#history``, are left out."""
    found = []
    for row in root.find_all("tr"):
        if not row.find("td") or row.closest("details") is not None:
            continue
        text = row.text()
        named = [(text.find(label), kind)
                 for kind, label in VESSEL_KINDS.items() if label in text]
        if named:
            found.append((min(named)[1], row))
    return found


def cells(row: Any) -> list[Any]:
    from . import Element
    return [c for c in row.children
            if isinstance(c, Element) and c.tag in ("td", "th")]


def note_blocks(root: Any) -> list[tuple[Any, Any]]:
    """Each note a page links, in page order, with the link and the
    largest element that holds that note's link and no other note's."""
    links: dict[str, Any] = {}
    for link in root.find_all("a"):
        href = link.get("href", "")
        if NOTE_PAGE.match(href):
            links.setdefault(href, link)

    def inside(node: Any) -> set[str]:
        return {a.get("href") for a in node.find_all("a")
                if NOTE_PAGE.match(a.get("href", ""))}

    blocks = []
    for href, link in links.items():
        block, node = link, link.parent
        while node is not None and node.tag != "#root" \
                and inside(node) == {href}:
            block, node = node, node.parent
        blocks.append((link, block))
    return blocks


class Refusals:
    """A mixin for test cases that book through ``inventory.bookings``."""

    @contextmanager
    def refusing(self, field: str | None = None, *, shares: bool = False
                 ) -> Iterator[Any]:
        """The block's booking raises ``Refused``, with an error at
        ``field`` when that is given, and changes nothing the
        ``snapshot`` holds, nor the shares of the items when SHARES is
        true. The refusal is the value of the block."""
        from inventory.bookings import Refused
        before = snapshot()
        held = stock_snapshot() if shares else None
        with self.assertRaises(Refused) as caught:
            yield caught
        if field is not None:
            self.assertIn(field, caught.exception.message_dict)
        self.assertEqual(snapshot(), before)
        if shares:
            self.assertEqual(stock_snapshot(), held)

    def refused(self, response: Any, field: str | None = None) -> None:
        """The form is shown again with errors."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(errors, "the form shows no error")
        if field is not None:
            self.assertIn(field, errors)

    def assertMessageNames(self, response: Any, *names: str) -> None:
        shown = sent_messages(response)
        self.assertTrue(shown, "no message was sent")
        self.assertTrue(any(name in shown[-1].message for name in names),
                        f"{shown[-1].message!r} names none of {names}")


class InventoryCase(Refusals, TestCase):
    """A test case with two accounts, the demo collection and a clock
    that stands at 2026-11-04 and ticks."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.ae = make_user("ae", "AE", "Anna", "Eisele")

    def setUp(self) -> None:
        self.enterContext(ticking(NOW))

    def item(self, article: str = "CH-0001", name: str | None = None,
             size: str = "10", unit: str = "umol", quantity: int = 5,
             **extra: Any) -> Any:
        """An item of the article ``article``, of the substance
        ``substance_for(article)`` (see ``make_item``); ``mw``,
        ``category`` and the other keywords of ``make_item`` pass
        on."""
        return make_item(self.kl, article, name, size, unit, quantity,
                         **extra)

    def batch(self, article: str = "CH-0001", **extra: Any) -> Any:
        """A batch of the substance ``substance_for(article)``, the
        substance of the item of that article number (see
        ``make_batch``)."""
        return make_batch(self.kl, article, **extra)

    def vessel(self, article: str = "CH-0001", unit: str = "mg",
               amount: str = "50", **extra: Any) -> Any:
        """A stored vessel of a new batch of the substance
        ``substance_for(article)``, the substance of the item of that
        article number (see ``make_vessel``); ``batch``, ``flask`` and
        the keywords of ``make_batch`` pass on."""
        return make_vessel(self.kl, unit=unit, amount=amount,
                           article=article, **extra)

    def filling(self, item: Any, count: int, day: date | None = None,
                note: str = "", **extra: Any) -> Any:
        """Book a filling of ``count`` containers of ``item`` from a new
        stored vessel of its substance, which holds twice what they
        take; return the item's movement."""
        from inventory.bookings import fill
        vessel = make_vessel(
            self.kl, unit=item.unit, amount=str(item.size * count * 2),
            substance=item.article.substance)
        return fill(self.kl, item, count=count, vessel=vessel, date=day,
                    note=note, **extra)

    def deliver(self, item: Any, count: int, day: date | None = None,
                user: Any = None, batch: Any = None, **extra: Any) -> Any:
        """Book a current note with one line of ``count`` containers of
        ``batch``, the first batch of the item's substance by default
        (see ``delivery_line``); return the note."""
        return book_collected_note(
            user or self.kl, date=day or TODAY,
            lines=[delivery_line(item, count, batch)], **extra)

    def open_delivery(self, item: Any, count: int,
                      day: date | None = None, user: Any = None,
                      batch: Any = None, **extra: Any) -> Any:
        """Book an open delivery of ``count`` containers of ``batch``,
        the first batch of the item's substance by default, dated
        ``day``, today by default, to ``RECIPIENT`` unless ``extra``
        names a ``recipient`` or ``own_use``; return its movement."""
        from inventory import bookings
        if not extra.get("own_use"):
            extra["recipient"] = recipient_record(
                extra.get("recipient", RECIPIENT))
        elif "recipient" in extra:
            extra["recipient"] = recipient_record(extra["recipient"])
        (movement,) = bookings.book_open(
            user or self.kl, date=day or TODAY,
            lines=[(item, batch or batch_for(item), count)], **extra)
        return movement

    def own_use(self, item: Any, count: int, day: date | None = None,
                user: Any = None, batch: Any = None, **extra: Any) -> Any:
        """Book a delivery of ``count`` containers for own use (see
        ``open_delivery``); return its movement."""
        return self.open_delivery(item, count, day, user, batch,
                                  own_use=True, **extra)

    def collect(self, deliveries: Any, day: date | None = None,
                user: Any = None, **extra: Any) -> Any:
        """Make a current delivery note of the open ``deliveries``,
        dated ``day``, today by default, to ``recipient`` or, when
        ``extra`` names none, to the recipient of the first delivery;
        return the note."""
        from inventory import bookings
        chosen = list(deliveries)
        if "recipient" not in extra:
            extra["recipient"] = (chosen[0].recipient if chosen
                                  else recipient_record(RECIPIENT))
        else:
            extra["recipient"] = recipient_record(extra["recipient"])
        return bookings.collect_note(
            user or self.kl, deliveries=chosen, date=day or TODAY, **extra)

    def deliver_movement(self, item: Any, count: int,
                         day: date | None = None) -> Any:
        self.deliver(item, count, day)
        return newest_movement(item)

    def enter(self, item: Any, year: int, quarter: int,
              count: int | None) -> None:
        from inventory.bookings import enter_consumption
        enter_consumption(self.kl, item, year=year, quarter=quarter,
                          count=count)

    def enter_year(self, item: Any, year: int, per_quarter: int) -> None:
        for quarter in range(1, 5):
            self.enter(item, year, quarter, per_quarter)

    def with_mean_quarter(self, item: Any, mean: int) -> Any:
        """Give ``item`` the mean per quarter ``mean`` on 2026-11-04 by
        an entered value for 2025."""
        self.enter(item, 2025, 1, 4 * mean)
        return item

    def means_item(self, article: str = "CH-0001", **extra: Any) -> Any:
        """The item of the scenario "Means and coverage": 3 containers,
        mean per year 18, mean per quarter 4.5, 13 so far this year."""
        item = self.item(article, quantity=6, **extra)
        self.enter_year(item, 2024, 4)
        self.enter_year(item, 2025, 5)
        self.enter(item, 2026, 1, 10)
        self.deliver(item, 3, date(2026, 10, 15))
        return item

    def consumption(self, item: Any, today: date = TODAY) -> Any:
        from inventory.figures import consumption
        return consumption(fresh(item), today)

    def assertUnchanged(self, before: dict[str, Any]) -> None:
        self.assertEqual(snapshot(), before)


class FormCase(InventoryCase):
    """A test case with a signed-in user and the substance
    ``cinnamic-acid``, which ``item_data`` and ``batch_data`` name."""

    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.kl)
        self.cinnamic = substance_for("CH-0012")


def _cinnamic_id() -> str:
    """The ID (as text) of the substance of ``CH-0012``, created when
    absent, as ``FormCase`` finds it."""
    return str(substance_for("CH-0012").pk)


def item_data(**over: str) -> dict[str, str]:
    """The new-item form for an existing article of (E)-Cinnamic acid."""
    data = {"article": over.get("article") or _cinnamic_id(), "size": "10",
            "unit": "umol", "quantity": "12", "note": ""}
    data.update(over)
    return data


def note_data(*lines: tuple[Any, ...], **over: str) -> dict[str, str]:
    """The historical delivery note form with the lines ``(item, count)`` or
    ``(item, count, batch)`` in its first rows and the other rows empty.
    A line without a batch names the first batch of the item's substance."""
    data = {"number": "LS-001", "date": TODAY.isoformat(), "recipient": "",
            "note": ""}
    for index in range(10):
        data[f"item_{index}"] = ""
        data[f"batch_{index}"] = ""
        data[f"count_{index}"] = ""
    for index, (item, count, *chosen) in enumerate(lines):
        batch = (chosen[0] if chosen else None) or batch_for(item)
        data[f"item_{index}"] = str(item.pk)
        data[f"batch_{index}"] = str(batch.pk)
        data[f"count_{index}"] = str(count)
    data.update(over)
    return data


def recipient_record(recipient: Any = None) -> Any:
    """The ``Recipient`` record for ``recipient`` (a ``Recipient``, an
    English label, or None / empty string for none)."""
    if recipient is None or recipient == "":
        return None
    if isinstance(recipient, str):
        if recipient == RECIPIENT:
            return make_recipient(RECIPIENT, label_de="Produktion")
        return make_recipient(recipient)
    return recipient


def book_collected_note(user: Any, *, date: date, lines: Any,
                        recipient: Any = RECIPIENT, number: str | None = "",
                        note: str = "") -> Any:
    """Book open deliveries on the note's date, then collect them."""
    from inventory.bookings import book_open, collect_note
    recipient = recipient_record(recipient)
    deliveries = book_open(user, date=date, lines=lines, recipient=recipient)
    return collect_note(user, date=date, deliveries=deliveries,
                        recipient=recipient, number=number, note=note)


def historical_note(user: Any, **fields: Any) -> Any:
    """Record a historical note with the supplied booking fields."""
    from inventory.bookings import book_historical_note
    return book_historical_note(user, **fields)


def open_data(*lines: tuple[Any, ...], **over: str) -> dict[str, str]:
    """The open-delivery form with the rows ``(item, count)`` or
    ``(item, count, batch)`` in its first rows and the other rows empty.
    A row without a batch names the first batch of the item's substance;
    no containers are moved into its share beforehand, so that the
    booking assigns what the share lacks. The recipient is
    ``RECIPIENT`` and the check box ``own_use`` is unchecked, unless
    OVER says otherwise."""
    if "recipient" not in over:
        recipient = recipient_record(RECIPIENT)
        initial_recipient = str(recipient.pk)
    else:
        initial_recipient = ""
    data = {"date": TODAY.isoformat(), "recipient": initial_recipient,
            "note": ""}
    for index in range(10):
        data[f"item_{index}"] = ""
        data[f"batch_{index}"] = ""
        data[f"count_{index}"] = ""
    for index, (item, count, *chosen) in enumerate(lines):
        batch = (chosen[0] if chosen else None) or batch_for(item)
        data[f"item_{index}"] = str(item.pk)
        data[f"batch_{index}"] = str(batch.pk)
        data[f"count_{index}"] = str(count)
    data.update(over)
    return data


def collect_data(deliveries: Any, **over: Any) -> dict[str, Any]:
    """The collection form with the delivery movements ``deliveries``
    checked. It has no field for the recipient, which the address
    names (see ``collect_url``)."""
    data = {"number": "LS-001", "date": TODAY.isoformat(), "note": "",
            "delivery": [str(each.pk) for each in deliveries]}
    data.update(over)
    return data


def collect_url(recipient: Any = RECIPIENT) -> str:
    """The address of the collection form of ``recipient``, its ID
    encoded in the query."""
    if hasattr(recipient, "pk"):
        value = str(recipient.pk)
    elif recipient == RECIPIENT:
        value = str(recipient_record(RECIPIENT).pk)
    else:
        value = str(recipient)
    return f"{NEW_NOTE}?{urlencode({'recipient': value})}"


def collect_links(root: Any) -> list[Any]:
    """The links of ``root`` to a collection form, in page order."""
    return [a for a in root.find_all("a")
            if urlsplit(a.get("href", "")).path == NEW_NOTE
            and recipient_of(a) is not None]


def recipient_of(link: Any) -> str | None:
    """The recipient that the collection link ``link`` names in its
    query, decoded."""
    found = parse_qs(urlsplit(link.get("href", "")).query).get("recipient")
    return found[0] if found else None


def still_open() -> list[Any]:
    """The open deliveries: the delivery movements that name no
    delivery note, are not for own use and are not reversed, oldest
    booking first."""
    from inventory.models import Movement
    return list(Movement.objects.filter(
        kind="delivery", delivery_note__isnull=True, own_use=False,
        reversal__isnull=True).order_by("pk"))


def fill_data(**over: str) -> dict[str, str]:
    data = {"count": "5", "date": TODAY.isoformat(), "vessel": "",
            "amount": "", "note": ""}
    data.update(over)
    return data


def batch_data(**over: str) -> dict[str, str]:
    """The new-batch form with the substance ``(E)-Cinnamic acid`` and
    no amount: a made batch of the number ``KL0412``."""
    data = {"substance": over.get("substance") or _cinnamic_id(),
            "source": "made", "number": "KL0412", "journal_entry": "",
            "date": "", "supplier": "", "supplier_article_number": "",
            "supplier_batch": "", "note": "", "amount": "", "unit": "mg",
            "location": ""}
    data.update(over)
    return data
