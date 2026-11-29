"""Tests of the open deliveries and of the delivery note that collects
them (end-product-inventory: Open deliveries, with Item movements,
Delivery notes and Stock by batch).

An open delivery is a delivery movement that names no delivery note; a
current note made from open deliveries books no movement, and sets the
note on the deliveries it collects.
"""

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date
from typing import Any

from django.db import connection, transaction
from django.test import TransactionTestCase

from inventory import bookings
from inventory.bookings import Refused, reverse
from inventory.models import DeliveryLine, DeliveryNote, Item, Movement

from . import (Element, context_form, field_value, make_batch, make_item,
               make_user, page, sent_messages)
from .collection_support import accept
from .inventory_support import (COLLECT, NEW_NOTE, NEW_OPEN,
                                OPEN_DELIVERIES, TODAY, FormCase,
                                InventoryCase, batch_for, batch_url,
                                collect_data, fresh, has_amount, has_number,
                                historical_line, item_url, movement_url,
                                newest_movement, note_url, open_data,
                                set_shares, share, shares, snapshot,
                                still_open, stock_snapshot)
from .test_inventory_forms import form_names

MONDAY = date(2026, 10, 26)
WEDNESDAY = date(2026, 10, 28)
FRIDAY = date(2026, 10, 30)
LOGIN = "/lab/accounts/login/"


def block_around(node: Element, others: list[Element]) -> Element:
    """The largest element around NODE, within a row, list item or form
    group, that holds none of the other elements of OTHERS."""
    block = node
    while block.parent is not None and block.parent.tag not in (
            "#root", "main", "body", "table", "tbody", "ul", "ol", "form"):
        inside = list(block.parent.walk())
        if any(other is not node and any(other is each for each in inside)
               for other in others):
            break
        block = block.parent
    return block


def link_hrefs(root: Element) -> list[str]:
    return [a.get("href", "") for a in root.find_all("a")]


class OpenCase(InventoryCase):
    """Two items of two substances, each with batches, for bookings of
    open deliveries."""

    def setUp(self) -> None:
        super().setUp()
        self.a = self.batch("CH-0012", number="KL0412")
        self.b = self.batch("CH-0012", number="KL0413")
        self.c = self.batch("CH-0013", number="KL0420")

    def stocked(self, article: str, *pairs: Any, **extra: Any) -> Item:
        """An item of ARTICLE holding the shares of PAIRS, each a batch
        or None for unknown and its containers."""
        item = self.item(article, quantity=0, **extra)
        set_shares(item, *pairs)
        return item

    def book(self, *lines: Any, day: date = TODAY, **extra: Any
             ) -> list[Movement]:
        return bookings.book_open(extra.pop("user", self.kl), date=day,
                                  lines=list(lines), **extra)


class BookOpenTests(OpenCase):

    def test_an_open_delivery_lowers_the_stock(self) -> None:
        """Scenario: An open delivery lowers the stock."""
        item = self.stocked("CH-0012", (self.a, 5))
        moved = self.book((item, self.a, 2))
        self.assertEqual(fresh(item).quantity, 3)
        self.assertEqual(share(item, self.a), 3)
        movement = newest_movement(item)
        self.assertEqual(moved, [movement])
        self.assertEqual(
            (movement.kind, movement.count, movement.quantity_after,
             movement.date, movement.batch, movement.user),
            ("delivery", 2, 3, TODAY, self.a, self.kl))
        self.assertIsNone(movement.delivery_note)
        self.assertIsNone(movement.reverses)
        self.assertEqual(still_open(), [movement])
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(DeliveryLine.objects.count(), 0)

    def test_the_delivery_is_dated_as_the_booking_says(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        (movement,) = self.book((item, self.a, 2), day=WEDNESDAY,
                                user=self.ae)
        self.assertEqual((movement.date, movement.user),
                         (WEDNESDAY, self.ae))
        self.assertEqual(movement.booked_at, fresh(movement).booked_at)

    def test_the_note_is_kept_on_the_delivery(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        (movement,) = self.book((item, self.a, 2), note="Eilig")
        self.assertEqual(fresh(movement).note, "Eilig")

    def test_one_delivery_for_each_row_in_order(self) -> None:
        first = self.stocked("CH-0012", (self.a, 5))
        second = self.stocked("CH-0013", (self.c, 3))
        moved = self.book((first, self.a, 2), (second, self.c, 3))
        self.assertEqual([m.item_id for m in moved],
                         [first.pk, second.pk])
        self.assertEqual([m.count for m in moved], [2, 3])
        self.assertLess(moved[0].pk, moved[1].pk)
        self.assertEqual((fresh(first).quantity, fresh(second).quantity),
                         (3, 0))
        self.assertEqual(still_open(), moved)

    def test_an_assignment_precedes_the_delivery_and_names_no_note(
            self) -> None:
        """Scenario: An open delivery from containers of unknown batch."""
        item = self.stocked("CH-0012", (self.a, 1), (None, 5))
        self.book((item, self.a, 3), day=WEDNESDAY)
        self.assertEqual(fresh(item).quantity, 3)
        self.assertEqual(shares(item), {None: 3})
        delivery, assignment = item.movements.order_by("-pk")[:2]
        self.assertEqual(
            (delivery.kind, delivery.count, delivery.quantity_after,
             delivery.batch, delivery.date),
            ("delivery", 3, 3, self.a, WEDNESDAY))
        self.assertEqual(
            (assignment.kind, assignment.count, assignment.quantity_after,
             assignment.batch, assignment.date),
            ("assignment", 2, 6, self.a, WEDNESDAY))
        self.assertIsNone(delivery.delivery_note)
        self.assertIsNone(assignment.delivery_note)
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(still_open(), [delivery])

    def test_no_assignment_when_the_batch_holds_enough(self) -> None:
        item = self.stocked("CH-0012", (self.a, 3), (None, 5))
        self.book((item, self.a, 3))
        self.assertEqual(item.movements.filter(kind="assignment").count(),
                         0)
        self.assertEqual(shares(item), {None: 5})

    def test_two_batches_of_one_item(self) -> None:
        item = self.stocked("CH-0012", (self.a, 2), (self.b, 3))
        moved = self.book((item, self.a, 2), (item, self.b, 3))
        self.assertEqual([(m.batch, m.count) for m in moved],
                         [(self.a, 2), (self.b, 3)])
        self.assertEqual(fresh(item).quantity, 0)

    def test_an_item_and_batch_may_come_in_another_booking(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        self.book((item, self.a, 2))
        self.book((item, self.a, 1), day=WEDNESDAY)
        self.assertEqual(len(still_open()), 2)
        self.assertEqual(fresh(item).quantity, 2)

    def test_a_reversed_open_delivery_is_no_longer_open(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        (movement,) = self.book((item, self.a, 2))
        reverse(self.kl, movement, note="falsch gebucht")
        self.assertEqual(share(item, self.a), 5)
        self.assertEqual(fresh(item).quantity, 5)
        self.assertEqual(still_open(), [])


class BookOpenRefusalTests(OpenCase):

    def test_one_row_too_many_refuses_the_whole_booking(self) -> None:
        """Scenario: One row too many refuses the form."""
        first = self.stocked("CH-0012", (self.a, 5))
        second = self.stocked("CH-0013", (None, 3))
        with self.refusing("count", shares=True) as caught:
            self.book((first, self.a, 2), (second, self.c, 4))
        self.assertEqual(caught.exception.line, 1)
        self.assertEqual((fresh(first).quantity, fresh(second).quantity),
                         (5, 3))
        self.assertEqual(still_open(), [])

    def test_a_row_counts_after_the_rows_before_it(self) -> None:
        item = self.stocked("CH-0012", (self.a, 1), (None, 2))
        with self.refusing("count", shares=True) as caught:
            self.book((item, self.a, 2), (item, self.b, 2))
        self.assertEqual(caught.exception.line, 1)
        self.assertEqual(fresh(item).quantity, 3)

    def test_an_item_and_batch_twice_is_refused_at_the_second_row(
            self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        with self.refusing("batch", shares=True) as caught:
            self.book((item, self.a, 1), (item, self.a, 1))
        self.assertEqual(caught.exception.line, 1)

    def test_a_batch_of_another_substance_is_refused(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        with self.refusing("batch", shares=True) as caught:
            self.book((item, self.a, 1), (item, self.c, 1))
        self.assertEqual(caught.exception.line, 1)

    def test_a_row_without_a_batch_is_refused(self) -> None:
        item = self.stocked("CH-0012", (None, 5))
        with self.refusing("batch", shares=True) as caught:
            self.book((item, None, 1))
        self.assertEqual(caught.exception.line, 0)

    def test_a_count_of_zero_or_less_is_refused(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        for count in (0, -1):
            with self.subTest(count=count):
                with self.refusing("count", shares=True) as caught:
                    self.book((item, self.a, count))
                self.assertEqual(caught.exception.line, 0)

    def test_a_date_after_today_is_refused(self) -> None:
        """A date after today, one day after the clock."""
        item = self.stocked("CH-0012", (self.a, 5))
        with self.refusing("date", shares=True):
            self.book((item, self.a, 1), day=date(2026, 11, 5))

    def test_today_is_allowed(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        (movement,) = self.book((item, self.a, 1), day=TODAY)
        self.assertEqual(movement.date, TODAY)

    def test_a_booking_without_a_row_is_refused(self) -> None:
        with self.refusing(shares=True):
            self.book()

    def test_an_item_without_an_article_number_is_refused(self) -> None:
        item = self.item(None, "Neuverbindung 9", quantity=5)
        batch = batch_for(item)
        with self.refusing("item", shares=True) as caught:
            self.book((item, batch, 1))
        self.assertEqual(caught.exception.line, 0)
        self.assertEqual(fresh(item).quantity, 5)

    def test_the_refused_row_is_named_by_its_position(self) -> None:
        good = self.stocked("CH-0012", (self.a, 5))
        bare = self.item(None, "Neuverbindung 9", quantity=5)
        batch = batch_for(bare)
        with self.refusing("item", shares=True) as caught:
            self.book((good, self.a, 1), (bare, batch, 1))
        self.assertEqual(caught.exception.line, 1)

    def test_the_stock_a_stale_instance_holds_is_not_trusted(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        stale = Item.objects.get(pk=item.pk)
        self.book((item, self.a, 4))
        with self.refusing("count", shares=True):
            self.book((stale, self.a, 4))
        self.assertEqual(fresh(item).quantity, 1)


class CollectCase(OpenCase):
    """Three open deliveries of two items: 2 and 1 containers of
    ``KL0412`` of one item on a Monday and a Wednesday, and 3 of
    ``KL0420`` of another on the Wednesday."""

    def setUp(self) -> None:
        super().setUp()
        self.first = self.stocked("CH-0012", (self.a, 5), (self.b, 2))
        self.second = self.stocked("CH-0013", (self.c, 3))
        self.d1 = self.open_delivery(self.first, 2, MONDAY, batch=self.a)
        self.d2 = self.open_delivery(self.first, 1, WEDNESDAY, batch=self.a)
        self.d3 = self.open_delivery(self.second, 3, WEDNESDAY,
                                     batch=self.c)

    def lines_of(self, note: DeliveryNote) -> list[tuple[int, int, int]]:
        return sorted((line.item_id, line.batch_id, line.count)
                      for line in note.lines.all())

    def deliveries_of(self, note: DeliveryNote) -> list[Movement]:
        return list(Movement.objects.filter(
            delivery_note=note, kind="delivery").order_by("pk"))

    @contextmanager
    def refusing_unchanged(self, field: str | None = None
                           ) -> Iterator[Any]:
        """A refusal (see ``refusing``) that changes no delivery's note
        either."""
        noted = [(m.pk, m.delivery_note_id) for m in Movement.objects.all()]
        with self.refusing(field, shares=True) as caught:
            yield caught
        self.assertEqual([(m.pk, m.delivery_note_id)
                          for m in Movement.objects.all()], noted)


class CollectTests(CollectCase):

    def test_the_weeks_note(self) -> None:
        """Scenario: The week's note."""
        held = stock_snapshot()
        moved = Movement.objects.count()
        note = self.collect([self.d1, self.d2, self.d3], FRIDAY,
                            recipient="Produktion")
        note = DeliveryNote.objects.get(pk=note.pk)
        self.assertEqual((note.date, note.recipient, note.historical,
                          note.reversed, note.created_by),
                         (FRIDAY, "Produktion", False, False, self.kl))
        self.assertEqual(
            self.lines_of(note),
            sorted([(self.first.pk, self.a.pk, 3),
                    (self.second.pk, self.c.pk, 3)]))
        self.assertEqual(stock_snapshot(), held)
        self.assertEqual(Movement.objects.count(), moved)
        self.assertEqual(DeliveryNote.objects.count(), 1)
        for each in (self.d1, self.d2, self.d3):
            self.assertEqual(fresh(each).delivery_note, note)
        self.assertEqual([fresh(m).date for m in (self.d1, self.d2,
                                                   self.d3)],
                         [MONDAY, WEDNESDAY, WEDNESDAY])
        self.assertEqual(still_open(), [])

    def test_the_deliveries_keep_what_they_were(self) -> None:
        kept = [(m.pk, m.count, m.date, m.batch_id, m.user_id,
                 m.quantity_after, m.booked_at, m.note)
                for m in (self.d1, self.d2, self.d3)]
        self.collect([self.d1, self.d2, self.d3], FRIDAY, user=self.ae)
        now = [(m.pk, m.count, m.date, m.batch_id, m.user_id,
                m.quantity_after, m.booked_at, m.note)
               for m in (fresh(self.d1), fresh(self.d2), fresh(self.d3))]
        self.assertEqual(now, kept)

    def test_the_note_is_made_by_the_user_who_collects(self) -> None:
        note = self.collect([self.d1], FRIDAY, user=self.ae)
        self.assertEqual(note.created_by, self.ae)
        entry = note.history.get()
        self.assertEqual((entry.history_user, entry.history_type),
                         (self.ae, "+"))

    def test_number_and_note_are_kept(self) -> None:
        note = self.collect([self.d1], FRIDAY, number="LS-2026-117",
                            note="Wochenlieferschein")
        stored = DeliveryNote.objects.get(pk=note.pk)
        self.assertEqual((stored.number, stored.note),
                         ("LS-2026-117", "Wochenlieferschein"))

    def test_a_note_without_a_number_has_none(self) -> None:
        note = self.collect([self.d1], FRIDAY)
        self.assertIn(DeliveryNote.objects.get(pk=note.pk).number,
                      ("", None))
        other = self.collect([self.d2], FRIDAY)
        self.assertNotEqual(other.pk, note.pk)

    def test_a_delivery_left_for_the_next_note(self) -> None:
        """Scenario: A delivery left for the next note."""
        note = self.collect([self.d1, self.d3], FRIDAY)
        self.assertEqual(
            self.lines_of(note),
            sorted([(self.first.pk, self.a.pk, 2),
                    (self.second.pk, self.c.pk, 3)]))
        self.assertEqual(still_open(), [self.d2])
        self.assertIsNone(fresh(self.d2).delivery_note)

    def test_one_line_for_each_item_and_batch(self) -> None:
        extra = self.open_delivery(self.first, 2, WEDNESDAY, batch=self.b)
        note = self.collect([self.d1, self.d2, extra], FRIDAY)
        self.assertEqual(
            self.lines_of(note),
            sorted([(self.first.pk, self.a.pk, 3),
                    (self.first.pk, self.b.pk, 2)]))
        self.assertEqual(note.lines.count(), 2)

    def test_the_line_is_the_sum_of_its_deliveries(self) -> None:
        third = self.open_delivery(self.first, 2, WEDNESDAY, batch=self.a)
        note = self.collect([self.d1, self.d2, third], FRIDAY)
        (line,) = note.lines.all()
        self.assertEqual(line.count, 5)
        self.assertEqual(len(self.deliveries_of(note)), 3)

    def test_the_assignment_keeps_no_note(self) -> None:
        item = self.stocked("CH-0010", (None, 4))
        delivery = self.open_delivery(item, 3, WEDNESDAY)
        self.assertTrue(item.movements.filter(kind="assignment").exists())
        self.collect([delivery], FRIDAY)
        assignment = item.movements.get(kind="assignment")
        self.assertIsNone(assignment.delivery_note)
        self.assertEqual(fresh(delivery).delivery_note.lines.get().count, 3)

    def test_a_date_not_before_the_newest_delivery_is_allowed(self) -> None:
        note = self.collect([self.d1, self.d2], WEDNESDAY)
        self.assertEqual(note.date, WEDNESDAY)

    def test_only_the_checked_deliveries_limit_the_date(self) -> None:
        note = self.collect([self.d1], date(2026, 10, 27))
        self.assertEqual(note.date, date(2026, 10, 27))
        self.assertEqual(still_open(), [self.d2, self.d3])

    def test_a_collected_delivery_is_no_longer_open(self) -> None:
        self.collect([self.d1], FRIDAY)
        self.assertEqual(still_open(), [self.d2, self.d3])


class CollectRefusalTests(CollectCase):

    def test_no_delivery_is_refused(self) -> None:
        before = snapshot()
        with self.refusing_unchanged() as caught:
            self.collect([], FRIDAY)
        self.assertFalse(hasattr(caught.exception, "error_dict"))
        self.assertEqual(snapshot(), before)

    def test_a_date_after_today_is_refused(self) -> None:
        with self.refusing_unchanged("date"):
            self.collect([self.d1], date(2026, 11, 5))
        self.assertEqual(DeliveryNote.objects.count(), 0)

    def test_no_note_dated_before_its_deliveries(self) -> None:
        """Scenario: No note dated before its deliveries."""
        with self.refusing_unchanged("date"):
            self.collect([self.d1, self.d2], date(2026, 10, 27))
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(len(still_open()), 3)

    def test_a_number_another_note_has_is_refused(self) -> None:
        self.deliver(self.first, 1, number="LS-1")
        with self.refusing_unchanged("number"):
            self.collect([self.d1], FRIDAY, number="LS-1")
        self.assertEqual(DeliveryNote.objects.count(), 1)

    def test_a_number_of_a_historical_note_is_taken_too(self) -> None:
        bookings.book_note(self.kl, date=date(2025, 3, 12),
                           historical=True, number="ALT-1",
                           lines=[historical_line(self.first, 1)])
        with self.refusing_unchanged("number"):
            self.collect([self.d1], FRIDAY, number="ALT-1")

    def test_a_number_too_long_is_refused(self) -> None:
        with self.refusing_unchanged("number"):
            self.collect([self.d1], FRIDAY, number="n" * 31)

    def test_a_recipient_too_long_is_refused(self) -> None:
        with self.refusing_unchanged("recipient"):
            self.collect([self.d1], FRIDAY, recipient="r" * 101)

    def test_a_delivery_collected_meanwhile_refuses_the_note(self) -> None:
        """Scenario: Collected twice."""
        stale = [Movement.objects.get(pk=self.d1.pk),
                 Movement.objects.get(pk=self.d2.pk)]
        first = self.collect([self.d1], FRIDAY)
        with self.refusing_unchanged() as caught:
            self.collect(stale, FRIDAY)
        self.assertFalse(hasattr(caught.exception, "error_dict"))
        self.assertEqual(DeliveryNote.objects.get(), first)
        self.assertEqual(fresh(self.d1).delivery_note, first)
        self.assertIsNone(fresh(self.d2).delivery_note)

    def test_a_delivery_reversed_meanwhile_refuses_the_note(self) -> None:
        stale = [Movement.objects.get(pk=self.d1.pk),
                 Movement.objects.get(pk=self.d2.pk)]
        reverse(self.kl, self.d2, note="falsch gebucht")
        with self.refusing_unchanged() as caught:
            self.collect(stale, FRIDAY)
        self.assertFalse(hasattr(caught.exception, "error_dict"))
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(still_open(), [self.d1, self.d3])

    def test_a_delivery_of_a_note_is_not_collected(self) -> None:
        item = self.stocked("CH-0010", (None, 4))
        booked = self.deliver(item, 1, FRIDAY, number="LS-9")
        delivery = booked.movements.get(kind="delivery")
        with self.refusing_unchanged():
            self.collect([self.d1, delivery], FRIDAY)
        self.assertEqual(fresh(delivery).delivery_note, booked)

    def test_an_assignment_is_not_collected(self) -> None:
        item = self.stocked("CH-0010", (None, 4))
        self.open_delivery(item, 3, WEDNESDAY)
        assignment = item.movements.get(kind="assignment")
        with self.refusing_unchanged():
            self.collect([self.d1, assignment], FRIDAY)
        self.assertIsNone(fresh(assignment).delivery_note)


class OverlapTests(TransactionTestCase):
    """A collection and a reversal of one delivery, through two
    connections, serialize: whichever comes second reads what the first
    stored (end-product-inventory: Open deliveries)."""

    TIMEOUT = 20
    DAY = date(2026, 10, 28)

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL", "Klara", "Lehmann")
        self.a = make_batch(self.kl, "CH-0012", number="KL0412")
        self.item = make_item(self.kl, "CH-0012", size="10", unit="umol",
                              quantity=0)
        set_shares(self.item, (self.a, 5))
        (self.delivery,) = bookings.book_open(
            self.kl, date=self.DAY, lines=[(self.item, self.a, 2)])

    def run_in_thread(self, work: Callable[[], Any]
                      ) -> tuple[threading.Thread, dict[str, Any]]:
        outcome: dict[str, Any] = {"done": threading.Event()}

        def target() -> None:
            try:
                outcome["result"] = work()
            except BaseException as error:
                outcome["error"] = error
            finally:
                connection.close()
                outcome["done"].set()

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return thread, outcome

    def holding(self, booking: Callable[[], Any]
                ) -> tuple[threading.Event, threading.Event,
                           threading.Thread, dict[str, Any]]:
        """Run BOOKING in a transaction that stays open until the
        returned ``release`` event is set."""
        held, release = threading.Event(), threading.Event()

        def work() -> Any:
            with transaction.atomic():
                result = booking()
                held.set()
                release.wait(self.TIMEOUT)
            return result

        thread, outcome = self.run_in_thread(work)
        return held, release, thread, outcome

    def blocked(self, outcome: dict[str, Any]) -> bool:
        return not outcome["done"].wait(1.0)

    def finish(self, release: threading.Event, *threads: threading.Thread
               ) -> None:
        release.set()
        for thread in threads:
            thread.join(self.TIMEOUT)
            self.assertFalse(thread.is_alive(), "a booking is stuck")

    def collecting(self) -> Callable[[], Any]:
        return lambda: bookings.collect_note(
            self.kl, deliveries=[self.delivery], date=self.DAY)

    def reversing(self) -> Callable[[], Any]:
        return lambda: reverse(self.kl, self.delivery, note="falsch")

    def test_a_reversal_after_a_collection_waits_for_it(self) -> None:
        held, release, collector, collected = self.holding(
            self.collecting())
        self.assertTrue(held.wait(self.TIMEOUT))
        reverser, reversed_ = self.run_in_thread(self.reversing())
        self.assertTrue(self.blocked(reversed_),
                        "the reversal did not wait")
        self.finish(release, collector, reverser)
        self.assertNotIn("error", collected, collected.get("error"))
        self.assertNotIn("error", reversed_, reversed_.get("error"))
        note = DeliveryNote.objects.get()
        self.assertEqual(
            Movement.objects.get(pk=self.delivery.pk).delivery_note, note)
        self.assertTrue(Movement.objects.filter(
            reverses=self.delivery).exists())
        self.assertEqual(Item.objects.get(pk=self.item.pk).quantity, 5)

    def test_a_collection_after_a_reversal_is_refused(self) -> None:
        held, release, reverser, reversed_ = self.holding(self.reversing())
        self.assertTrue(held.wait(self.TIMEOUT))
        collector, collected = self.run_in_thread(self.collecting())
        self.assertTrue(self.blocked(collected),
                        "the collection did not wait")
        self.finish(release, reverser, collector)
        self.assertNotIn("error", reversed_, reversed_.get("error"))
        self.assertIsInstance(collected.get("error"), Refused)
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertIsNone(
            Movement.objects.get(pk=self.delivery.pk).delivery_note)
        self.assertEqual(Item.objects.get(pk=self.item.pk).quantity, 5)


class OpenListTests(OpenCase):
    """``/lab/inventory/deliveries/open/``."""

    def show(self, signed_in: bool = True) -> Element:
        if signed_in:
            self.client.force_login(self.kl)
        response = self.client.get(OPEN_DELIVERIES)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def reversal_links(self, root: Element) -> list[str]:
        return [h for h in link_hrefs(root)
                if h.startswith("/lab/inventory/items/")
                and h.endswith("/reverse/")]

    def test_the_list_shows_each_open_delivery(self) -> None:
        item = self.stocked("CH-0012", (self.a, 9), size="2.5", unit="mg",
                            name="Zimtsäure")
        (movement,) = self.book((item, self.a, 4), day=MONDAY,
                                user=self.ae, note="Eilig")
        root = self.show()
        link = root.find("a", href=movement_url(movement))
        self.assertIsNotNone(link)
        row = block_around(link, [link])
        text = row.text()
        for expected in ("26.10.2026", "CH-0012", "Zimtsäure", "KL0412",
                         "AE", "Eilig"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_number(text, "4"), text)
        self.assertTrue(has_amount(text, "2,5", "mg"), text)
        self.assertIn("CH-0012", [a.text() for a in row.find_all("a")
                                  if a.get("href") == item_url(item)])
        self.assertIn("KL0412", [a.text() for a in row.find_all("a")
                                 if a.get("href") == batch_url(self.a)])

    def test_oldest_date_first_then_oldest_booking_first(self) -> None:
        item = self.stocked("CH-0012", (self.a, 9))
        late = self.book((item, self.a, 1), day=WEDNESDAY)[0]
        early = self.book((item, self.a, 1), day=MONDAY)[0]
        same = self.book((item, self.a, 1), day=MONDAY)[0]
        root = self.show()
        self.assertEqual(
            self.reversal_links(root),
            [movement_url(early), movement_url(same), movement_url(late)])

    def test_a_reversal_link_opens_a_dialog(self) -> None:
        item = self.stocked("CH-0012", (self.a, 9))
        (movement,) = self.book((item, self.a, 1))
        link = self.show().find("a", href=movement_url(movement))
        self.assertEqual(link.text(), "Stornieren")
        self.assertIn("data-dialog", link.attrs)

    def test_only_open_deliveries_are_listed(self) -> None:
        item = self.stocked("CH-0012", (self.a, 3), (None, 20))
        (kept,) = self.book((item, self.a, 5))
        (reversed_,) = self.book((item, self.a, 1))
        (collected,) = self.book((item, self.a, 1))
        reverse(self.kl, reversed_, note="falsch")
        self.collect([collected], TODAY)
        self.deliver(item, 1, number="LS-1")
        root = self.show()
        self.assertEqual(self.reversal_links(root), [movement_url(kept)])

    def test_an_assignment_has_no_row_of_its_own(self) -> None:
        item = self.stocked("CH-0012", (self.a, 1), (None, 5))
        (movement,) = self.book((item, self.a, 3))
        self.assertTrue(item.movements.filter(kind="assignment").exists())
        self.assertEqual(self.reversal_links(self.show()),
                         [movement_url(movement)])

    def test_the_links_of_a_signed_in_user(self) -> None:
        item = self.stocked("CH-0012", (self.a, 9))
        self.book((item, self.a, 1))
        hrefs = {a.text(): a.get("href")
                 for a in self.show().find_all("a")}
        self.assertEqual(hrefs.get("Abgabe ohne Lieferschein"), NEW_OPEN)
        self.assertEqual(hrefs.get("Lieferschein aus offenen Abgaben"),
                         COLLECT)

    def test_no_collection_link_for_an_empty_list(self) -> None:
        hrefs = {a.text(): a.get("href")
                 for a in self.show().find_all("a")}
        self.assertEqual(hrefs.get("Abgabe ohne Lieferschein"), NEW_OPEN)
        self.assertNotIn("Lieferschein aus offenen Abgaben", hrefs)
        self.assertNotIn(COLLECT, hrefs.values())

    def test_the_english_links(self) -> None:
        accept(language="en")
        item = self.stocked("CH-0012", (self.a, 9))
        (movement,) = self.book((item, self.a, 1))
        root = self.show()
        hrefs = {a.text(): a.get("href") for a in root.find_all("a")}
        self.assertEqual(hrefs.get("Delivery without note"), NEW_OPEN)
        self.assertEqual(hrefs.get("Delivery note from open deliveries"),
                         COLLECT)
        self.assertEqual(root.find("a", href=movement_url(movement)).text(),
                         "Reverse")

    def test_without_sign_in_the_list_offers_no_form(self) -> None:
        item = self.stocked("CH-0012", (self.a, 9))
        self.book((item, self.a, 1))
        root = self.show(signed_in=False)
        hrefs = link_hrefs(root)
        self.assertEqual(self.reversal_links(root), [])
        self.assertNotIn(NEW_OPEN, hrefs)
        self.assertNotIn(COLLECT, hrefs)
        self.assertIn(item_url(item), hrefs)

    def test_a_reversal_through_the_dialog_takes_the_delivery_off(
            self) -> None:
        item = self.stocked("CH-0012", (self.a, 9))
        (movement,) = self.book((item, self.a, 2))
        self.client.force_login(self.kl)
        self.client.post(movement_url(movement), {"note": "falsch"})
        self.assertEqual(fresh(item).quantity, 9)
        self.assertEqual(self.reversal_links(self.show()), [])


class OpenFormTests(FormCase):
    """``/lab/inventory/deliveries/open/new/``."""

    def setUp(self) -> None:
        super().setUp()
        self.a = self.batch("CH-0012", number="KL0412")
        self.c = self.batch("CH-0013", number="KL0420")

    def stocked(self, article: str, *pairs: Any) -> Item:
        item = self.item(article, quantity=0)
        set_shares(item, *pairs)
        return item

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        names = form_names(page(self.client.get(NEW_OPEN)), "date")
        expected = {"date", "note"}
        for index in range(10):
            expected |= {f"item_{index}", f"batch_{index}",
                         f"count_{index}"}
        self.assertEqual(names, expected)

    def test_the_date_is_today_by_default(self) -> None:
        root = page(self.client.get(NEW_OPEN))
        self.assertEqual(field_value(root, "date"), TODAY.isoformat())

    def test_the_rows_offer_what_the_note_rows_offer(self) -> None:
        self.stocked("CH-0012", (self.a, 3))
        self.stocked("CH-0013", (self.c, 3))
        self.item(None, "Neuverbindung 9")
        note_form = page(self.client.get(NEW_NOTE))
        open_form = page(self.client.get(NEW_OPEN))

        def options(root: Element, name: str) -> list[tuple[Any, ...]]:
            select = root.find("select", name=name)
            self.assertIsNotNone(select, name)
            return [(o.get("value"), o.text(), o.get("data-substance"))
                    for o in select.find_all("option")]

        for name in ("item_0", "item_9", "batch_0", "batch_9"):
            with self.subTest(name=name):
                self.assertEqual(options(open_form, name),
                                 options(note_form, name))
        self.assertTrue(len(options(open_form, "item_0")) > 2)

    def test_the_batches_narrow_to_the_chosen_item(self) -> None:
        root = page(self.client.get(NEW_OPEN))
        for row in (0, 9):
            select = root.find("select", name=f"batch_{row}")
            self.assertEqual(select.get("data-batch-for"), f"item_{row}")
            self.assertEqual(select.get("data-controller"), "batch-narrow")

    def test_items_in_the_url_fill_the_rows(self) -> None:
        a = self.stocked("CH-0012", (self.a, 3))
        b = self.stocked("CH-0013", (self.c, 3))
        bare = self.item(None, "Neuverbindung 9")
        root = page(self.client.get(
            f"{NEW_OPEN}?item={a.pk}&item={b.pk}&item={a.pk}&item={bare.pk}"
            "&item=x&item=99999"))
        self.assertEqual(
            [field_value(root, f"item_{row}") or "" for row in range(10)],
            [str(a.pk), str(b.pk)] + [""] * 8)

    def test_one_item_fills_the_first_row(self) -> None:
        item = self.stocked("CH-0012", (self.a, 3))
        root = page(self.client.get(f"{NEW_OPEN}?item={item.pk}"))
        self.assertEqual(field_value(root, "item_0"), str(item.pk))
        self.assertIn(field_value(root, "item_1"), (None, ""))

    def test_booking_open_deliveries(self) -> None:
        first = self.stocked("CH-0012", (self.a, 5))
        second = self.stocked("CH-0013", (self.c, 3))
        done = self.client.post(NEW_OPEN, open_data(
            (first, 2, self.a), (second, 3, self.c), date="2026-10-28",
            note="Eilig"))
        self.assertRedirects(done, OPEN_DELIVERIES,
                             fetch_redirect_response=False)
        self.assertMessageNames(done, "2")
        self.assertEqual((fresh(first).quantity, fresh(second).quantity),
                         (3, 0))
        opened = still_open()
        self.assertEqual([(m.item_id, m.count, m.date, m.note, m.user)
                          for m in opened],
                         [(first.pk, 2, WEDNESDAY, "Eilig", self.kl),
                          (second.pk, 3, WEDNESDAY, "Eilig", self.kl)])
        self.assertEqual(DeliveryNote.objects.count(), 0)

    def test_an_open_delivery_lowers_the_stock(self) -> None:
        """Scenario: An open delivery lowers the stock (the form)."""
        item = self.stocked("CH-0012", (self.a, 5))
        self.client.post(NEW_OPEN, open_data((item, 2, self.a)))
        self.assertEqual(fresh(item).quantity, 3)
        movement = newest_movement(item)
        self.assertEqual((movement.kind, movement.count, movement.date),
                         ("delivery", 2, TODAY))
        self.assertIsNone(movement.delivery_note)
        listed = page(self.client.get(OPEN_DELIVERIES))
        self.assertIsNotNone(listed.find("a", href=movement_url(movement)))

    def test_a_row_the_batch_lacks_containers_for_is_assigned(self) -> None:
        item = self.item("CH-0012", quantity=5)
        self.client.post(NEW_OPEN, open_data((item, 2, self.a)))
        kinds = [m.kind for m in item.movements.order_by("-pk")[:2]]
        self.assertEqual(kinds, ["delivery", "assignment"])
        self.assertEqual(shares(item), {None: 3})

    def test_rows_left_empty_are_ignored(self) -> None:
        first = self.stocked("CH-0012", (self.a, 5))
        second = self.stocked("CH-0013", (self.c, 5))
        data = open_data()
        data.update({"item_3": str(first.pk), "count_3": "1",
                     "batch_3": str(self.a.pk),
                     "item_7": str(second.pk), "count_7": "2",
                     "batch_7": str(self.c.pk)})
        self.client.post(NEW_OPEN, data)
        self.assertEqual([m.count for m in still_open()], [1, 2])

    def test_all_ten_rows_can_be_used(self) -> None:
        items = [self.item(f"CH-{n:04d}", quantity=5) for n in range(10)]
        self.client.post(NEW_OPEN, open_data(*[(i, 1) for i in items]))
        self.assertEqual(len(still_open()), 10)

    def test_one_row_too_many_refuses_the_form(self) -> None:
        """Scenario: One row too many refuses the form."""
        first = self.stocked("CH-0012", (self.a, 5))
        second = self.stocked("CH-0013", (None, 3))
        before = snapshot()
        held = stock_snapshot()
        done = self.client.post(NEW_OPEN, open_data(
            (first, 2, self.a), (second, 4, self.c)))
        self.refused(done, "count_1")
        self.assertNotIn("count_0", context_form(done).errors)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_refused_fields(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        other = self.stocked("CH-0013", (self.c, 5))
        cases = [
            ("a form without a row", open_data(), None),
            ("a count of zero", open_data((item, 0, self.a)), "count_0"),
            ("a negative count", open_data((item, -1, self.a)), "count_0"),
            ("a count that is no number",
             open_data((item, "x", self.a)), "count_0"),
            ("an item without a batch and a count",
             open_data(item_0=str(item.pk)), None),
            ("an item and a count without a batch",
             open_data(item_0=str(item.pk), count_0="1"), "batch_0"),
            ("an item and a batch without a count",
             open_data(item_0=str(item.pk), batch_0=str(self.a.pk)),
             "count_0"),
            ("a count without an item", open_data(count_0="1"), "item_0"),
            ("a batch without an item",
             open_data(batch_0=str(self.a.pk), count_0="1"), "item_0"),
            ("an unknown item", open_data(item_0="9999", count_0="1"),
             "item_0"),
            ("an item and batch twice",
             open_data((item, 1, self.a), (item, 1, self.a)), "batch_1"),
            ("a batch of another substance",
             open_data((item, 1, self.c)), "batch_0"),
            ("a date after today", open_data((item, 1, self.a),
                                            date="2026-11-05"), "date"),
            ("no date", open_data((item, 1, self.a), date=""), "date"),
            ("a count above the stock", open_data((other, 6, self.c)),
             "count_0"),
        ]
        before = snapshot()
        held = stock_snapshot()
        for name, data, field in cases:
            with self.subTest(name):
                self.refused(self.client.post(NEW_OPEN, data), field)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_an_item_without_an_article_number_is_not_offered(self) -> None:
        bare = self.item(None, "Neuverbindung 9", quantity=5)
        batch = batch_for(bare)
        before = snapshot()
        done = self.client.post(NEW_OPEN, open_data((bare, 1, batch)))
        self.refused(done, "item_0")
        self.assertEqual(snapshot(), before)
        root = page(self.client.get(NEW_OPEN))
        offered = [o.get("value") for o in
                   root.find("select", name="item_0").find_all("option")]
        self.assertNotIn(str(bare.pk), offered)

    def test_the_form_keeps_what_was_typed(self) -> None:
        item = self.stocked("CH-0012", (self.a, 1))
        done = self.client.post(NEW_OPEN, open_data(
            (item, 4, self.a), note="Eilig", date="2026-10-28"))
        root = page(done)
        self.assertEqual(field_value(root, "note"), "Eilig")
        self.assertEqual(field_value(root, "date"), "2026-10-28")
        self.assertEqual(field_value(root, "item_0"), str(item.pk))
        self.assertEqual(field_value(root, "count_0"), "4")
        self.assertEqual(sent_messages(done), [])

    def test_the_list_shows_the_message(self) -> None:
        item = self.stocked("CH-0012", (self.a, 5))
        done = self.client.post(NEW_OPEN, open_data((item, 1, self.a)),
                                follow=True)
        shown = [str(m) for m in done.context["messages"]]
        self.assertEqual(len(shown), 1)
        self.assertIn(shown[0], page(done).text())


class CollectFormTests(FormCase):
    """``/lab/inventory/deliveries/collect/``."""

    def setUp(self) -> None:
        super().setUp()
        self.a = self.batch("CH-0012", number="KL0412")
        self.c = self.batch("CH-0013", number="KL0420")
        self.first = self.item("CH-0012", name="Zimtsäure", quantity=0)
        set_shares(self.first, (self.a, 5))
        self.second = self.item("CH-0013", quantity=0)
        set_shares(self.second, (self.c, 3))
        self.d1 = self.open_delivery(self.first, 2, MONDAY, batch=self.a)
        self.d2 = self.open_delivery(self.first, 1, WEDNESDAY,
                                     batch=self.a, user=self.ae)
        self.d3 = self.open_delivery(self.second, 3, WEDNESDAY,
                                     batch=self.c)

    def boxes(self, root: Element) -> list[Element]:
        return root.find_all("input", name="delivery")

    def offered(self, root: Element | None = None) -> dict[str, bool]:
        """The deliveries the form offers, each with whether it is
        checked."""
        root = root or page(self.client.get(COLLECT))
        return {box.get("value"): "checked" in box.attrs
                for box in self.boxes(root)}

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        names = form_names(page(self.client.get(COLLECT)), "number")
        self.assertEqual(names,
                         {"number", "date", "recipient", "note",
                          "delivery"})

    def test_every_open_delivery_is_checked_by_default(self) -> None:
        self.assertEqual(
            self.offered(),
            {str(self.d1.pk): True, str(self.d2.pk): True,
             str(self.d3.pk): True})
        for box in self.boxes(page(self.client.get(COLLECT))):
            self.assertEqual(box.get("type"), "checkbox")

    def test_the_other_fields_default(self) -> None:
        root = page(self.client.get(COLLECT))
        self.assertEqual(field_value(root, "date"), TODAY.isoformat())
        for name in ("number", "recipient", "note"):
            self.assertIn(field_value(root, name), (None, ""), name)

    def test_each_delivery_is_shown_with_its_data(self) -> None:
        root = page(self.client.get(COLLECT))
        boxes = self.boxes(root)
        by_value = {box.get("value"): block_around(box, boxes).text()
                    for box in boxes}
        text = by_value[str(self.d1.pk)]
        for expected in ("26.10.2026", "CH-0012", "Zimtsäure", "KL0412"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_number(text, "2"), text)
        text = by_value[str(self.d3.pk)]
        for expected in ("28.10.2026", "CH-0013", "KL0420"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_number(text, "3"), text)

    def test_a_reversed_or_collected_delivery_is_not_offered(self) -> None:
        reverse(self.kl, self.d2, note="falsch")
        self.collect([self.d1], FRIDAY)
        self.assertEqual(self.offered(), {str(self.d3.pk): True})

    def test_the_weeks_note(self) -> None:
        """Scenario: The week's note (the form with its defaults)."""
        held = stock_snapshot()
        data = collect_data(
            [], date="2026-10-30", recipient="Produktion",
            delivery=[value for value, checked in self.offered().items()
                      if checked])
        done = self.client.post(COLLECT, data)
        note = DeliveryNote.objects.get()
        self.assertRedirects(done, note_url(note),
                             fetch_redirect_response=False)
        self.assertMessageNames(done, f"#{note.pk}")
        self.assertEqual((note.date, note.recipient, note.historical,
                          note.created_by), (FRIDAY, "Produktion", False,
                                             self.kl))
        self.assertEqual(
            sorted((line.item_id, line.batch_id, line.count)
                   for line in note.lines.all()),
            sorted([(self.first.pk, self.a.pk, 3),
                    (self.second.pk, self.c.pk, 3)]))
        self.assertEqual(stock_snapshot(), held)
        self.assertEqual(
            [(fresh(m).delivery_note, fresh(m).date)
             for m in (self.d1, self.d2, self.d3)],
            [(note, MONDAY), (note, WEDNESDAY), (note, WEDNESDAY)])
        listed = page(self.client.get(OPEN_DELIVERIES))
        self.assertEqual(
            [h for h in link_hrefs(listed) if h.endswith("/reverse/")], [])

    def test_the_message_names_a_number(self) -> None:
        done = self.client.post(COLLECT, collect_data(
            [self.d1], date="2026-10-30", number="LS-2026-117"))
        self.assertMessageNames(done, "LS-2026-117")
        self.assertRedirects(done, note_url(DeliveryNote.objects.get()),
                             fetch_redirect_response=False)

    def test_a_delivery_left_for_the_next_note(self) -> None:
        """Scenario: A delivery left for the next note."""
        done = self.client.post(COLLECT, collect_data(
            [self.d1, self.d3], date="2026-10-30"))
        note = DeliveryNote.objects.get()
        self.assertRedirects(done, note_url(note),
                             fetch_redirect_response=False)
        self.assertEqual(
            sorted((line.item_id, line.count) for line in note.lines.all()),
            sorted([(self.first.pk, 2), (self.second.pk, 3)]))
        self.assertEqual(still_open(), [self.d2])
        self.assertEqual(self.offered(), {str(self.d2.pk): True})

    def test_no_note_dated_before_its_deliveries(self) -> None:
        """Scenario: No note dated before its deliveries."""
        done = self.client.post(COLLECT, collect_data(
            [self.d1, self.d2, self.d3], date="2026-10-27"))
        self.refused(done, "date")
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(len(still_open()), 3)

    def test_the_refused_fields(self) -> None:
        self.deliver(self.first, 1, number="LS-TAKEN")
        before = snapshot()
        held = stock_snapshot()
        every = [self.d1, self.d2, self.d3]
        cases = [
            ("no delivery checked", collect_data([], date="2026-10-30"),
             None),
            ("a date after today", collect_data(every, date="2026-11-05"),
             "date"),
            ("no date", collect_data(every, date=""), "date"),
            ("a taken number", collect_data(
                every, date="2026-10-30", number="LS-TAKEN"), "number"),
            ("a long number", collect_data(
                every, date="2026-10-30", number="n" * 31), "number"),
            ("a long recipient", collect_data(
                every, date="2026-10-30", recipient="r" * 101),
             "recipient"),
            ("an unknown delivery", collect_data(
                [self.d1], date="2026-10-30", delivery=["99999"]), None),
        ]
        for name, data, field in cases:
            with self.subTest(name):
                self.refused(self.client.post(COLLECT, data), field)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)
        self.assertEqual(len(still_open()), 3)

    def test_a_delivery_that_is_no_open_delivery_is_refused(self) -> None:
        booked = self.deliver(self.first, 1, FRIDAY, number="LS-9")
        delivery = booked.movements.get(kind="delivery")
        self.item("CH-0010", quantity=4)
        self.open_delivery(self.item("CH-0016", quantity=4), 3, WEDNESDAY)
        assignment = Movement.objects.filter(kind="assignment").first()
        for other in (delivery, assignment):
            with self.subTest(movement=other.kind):
                done = self.client.post(COLLECT, collect_data(
                    [self.d1, other], date="2026-10-30"))
                self.refused(done)
        self.assertEqual(DeliveryNote.objects.count(), 1)
        self.assertEqual(booked.movements.get(kind="delivery").delivery_note,
                         booked)

    def test_collected_twice(self) -> None:
        """Scenario: Collected twice."""
        self.assertEqual(self.client.get(COLLECT).status_code, 200)
        self.assertEqual(self.client.get(COLLECT).status_code, 200)
        data = collect_data([self.d1, self.d2], date="2026-10-30")
        first = self.client.post(COLLECT, data)
        self.assertEqual(first.status_code, 302)
        second = self.client.post(COLLECT, data)
        self.refused(second)
        self.assertEqual(DeliveryNote.objects.count(), 1)

    def test_a_reversal_between_the_form_and_its_post(self) -> None:
        self.assertEqual(self.client.get(COLLECT).status_code, 200)
        reverse(self.kl, self.d2, note="falsch")
        done = self.client.post(COLLECT, collect_data(
            [self.d1, self.d2], date="2026-10-30"))
        self.refused(done)
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(still_open(), [self.d1, self.d3])

    def test_a_reversed_open_delivery_is_not_collected(self) -> None:
        """Scenario: A reversed open delivery is not collected."""
        done = self.client.post(movement_url(self.d2),
                                {"note": "falsch gebucht"})
        self.assertIn(done.status_code, (200, 204, 302))
        self.assertEqual(share(self.first, self.a), 3)
        self.assertEqual(fresh(self.first).quantity, 3)
        self.assertNotIn(str(self.d2.pk), self.offered())
        listed = page(self.client.get(OPEN_DELIVERIES))
        self.assertIsNone(listed.find("a", href=movement_url(self.d2)))

    def test_the_form_keeps_what_was_typed(self) -> None:
        done = self.client.post(COLLECT, collect_data(
            [self.d1], date="2026-10-25", recipient="Produktion",
            number="LS-1", note="Eilig"))
        self.refused(done, "date")
        root = page(done)
        self.assertEqual(field_value(root, "recipient"), "Produktion")
        self.assertEqual(field_value(root, "number"), "LS-1")
        self.assertEqual(field_value(root, "note"), "Eilig")


class SignInTests(InventoryCase):
    """The forms need a signed-in user (web-app: Permissions)."""

    def test_the_forms_redirect_to_the_login(self) -> None:
        item = self.item("CH-0012", quantity=5)
        batch = batch_for(item)
        delivery = self.open_delivery(item, 1, MONDAY, batch=batch)
        paths = {
            NEW_OPEN: open_data((item, 1, batch)),
            COLLECT: collect_data([delivery], date="2026-10-30"),
        }
        before = snapshot()
        for path, data in paths.items():
            login = f"{LOGIN}?next={path}"
            with self.subTest(path=path, method="GET"):
                done = self.client.get(path)
                self.assertEqual(done.status_code, 302)
                self.assertEqual(done["Location"], login)
            with self.subTest(path=path, method="POST"):
                done = self.client.post(path, data)
                self.assertEqual(done.status_code, 302)
                self.assertEqual(done["Location"], login)
        self.assertEqual(snapshot(), before)
        self.assertEqual(DeliveryNote.objects.count(), 0)
        self.assertEqual(still_open(), [delivery])
