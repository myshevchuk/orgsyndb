"""Tests of the consumption per quarter (end-product-inventory:
Consumption)."""

from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from inventory.bookings import (Refused, enter_consumption,
                                reverse, reverse_historical)
from inventory.figures import (ConsumptionBatch, counted_deliveries,
                               figures_of)
from inventory.models import EnteredConsumption

from . import make_recipient
from .inventory_support import (TODAY, InventoryCase, fresh, historical_line,
                                historical_note, note_url, snapshot)


class QuarterTests(InventoryCase):

    def test_an_entered_value_is_the_consumption_of_its_quarter(
            self) -> None:
        item = self.item()
        self.enter(item, 2025, 2, 7)
        quarters = self.consumption(item).quarters
        self.assertEqual(quarters[(2025, 2)], 7)
        self.assertEqual(quarters.get((2025, 1), 0), 0)
        self.assertEqual(quarters.get((2025, 3), 0), 0)

    def test_a_quarter_adds_the_entered_value_and_the_lines(self) -> None:
        item = self.item(quantity=20)
        self.enter(item, 2025, 2, 5)
        self.deliver(item, 2, date(2025, 4, 1))
        self.deliver(item, 3, date(2025, 6, 30))
        self.deliver(item, 4, date(2025, 7, 1))
        quarters = self.consumption(item).quarters
        self.assertEqual(quarters[(2025, 2)], 10)
        self.assertEqual(quarters[(2025, 3)], 4)

    def test_lines_of_historical_notes_count(self) -> None:
        item = self.item(quantity=5)
        historical_note(
            self.kl, date=date(2025, 8, 3), lines=[historical_line(item, 4)])
        historical_note(
            self.kl, date=date(2025, 9, 30), lines=[historical_line(item, 3)])
        self.assertEqual(self.consumption(item).quarters[(2025, 3)], 7)

    def test_each_item_has_its_own_consumption(self) -> None:
        first = self.item("CH-0001")
        second = self.item("CH-0002")
        self.enter(first, 2025, 1, 3)
        self.assertEqual(
            self.consumption(second).quarters.get((2025, 1), 0), 0)

    def test_a_reversed_delivery_does_not_count(self) -> None:
        item = self.item(quantity=9)
        first = self.deliver_movement(item, 2, date(2025, 5, 1))
        self.deliver(item, 3, date(2025, 5, 2))
        reverse(self.kl, first, note="falsch")
        self.assertEqual(self.consumption(item).quarters[(2025, 2)], 3)


class MeanTests(InventoryCase):

    def test_means_and_coverage(self) -> None:
        """Scenario: Means and coverage."""
        item = self.means_item()
        self.assertEqual(fresh(item).quantity, 3)
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.mean_year), 18)
        self.assertAlmostEqual(float(figures.mean_quarter), 4.5)
        self.assertEqual(figures.this_year, 13)
        self.assertAlmostEqual(float(figures.coverage), 3 / 4.5)
        self.assertEqual(figures.level, "low")

    def test_years_counted(self) -> None:
        """Scenario: Years counted."""
        first = self.item("CH-0001", quantity=5)
        self.enter(first, 2024, 3, 0)
        self.enter_year(first, 2025, 8)
        second = self.item("CH-0002", quantity=5)
        self.enter_year(second, 2026, 8)
        figures = self.consumption(first)
        self.assertAlmostEqual(float(figures.mean_year), 16)
        figures = self.consumption(second)
        self.assertTrue(figures.projected)
        self.assertIsNotNone(figures.mean_year)
        self.assertIsNotNone(figures.coverage)
        self.assertEqual(figures.this_year, 32)

    def test_without_a_mean_an_empty_item_is_out(self) -> None:
        item = self.item("CH-0002", quantity=0)
        self.enter_year(item, 2026, 8)
        self.assertEqual(self.consumption(item).level, "out")

    def test_a_reversed_note_does_not_start_the_history(self) -> None:
        """Scenario: A reversed note does not start the history."""
        from inventory.bookings import reverse_historical
        item = self.item(quantity=5)
        self.enter_year(item, 2025, 8)
        note = historical_note(
            self.kl, date=date(2024, 5, 2), lines=[historical_line(item, 1)])
        self.assertAlmostEqual(
            float(self.consumption(item).mean_year), 16.5)
        reverse_historical(self.kl, note, note="falsch")
        self.assertAlmostEqual(
            float(self.consumption(item).mean_year), 32)

    def test_a_reversed_delivery_does_not_start_the_history(self) -> None:
        item = self.item(quantity=5)
        self.enter_year(item, 2025, 8)
        delivery = self.deliver_movement(item, 1, date(2023, 6, 1))
        self.assertAlmostEqual(
            float(self.consumption(item).mean_year), 33 / 3)
        reverse(self.kl, delivery, note="falsch")
        self.assertAlmostEqual(
            float(self.consumption(item).mean_year), 32)

    def test_a_delivery_before_the_entered_values_starts_the_history(
            self) -> None:
        item = self.item(quantity=5)
        self.enter(item, 2025, 1, 8)
        self.deliver(item, 2, date(2023, 6, 1))
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.mean_year), 10 / 3)
        self.assertAlmostEqual(float(figures.mean_quarter), 10 / 12)

    def test_a_zero_starts_the_history(self) -> None:
        item = self.item()
        self.enter(item, 2023, 4, 0)
        self.enter(item, 2025, 1, 6)
        self.assertAlmostEqual(
            float(self.consumption(item).mean_year), 2)

    def test_the_current_year_stays_out_of_the_mean(self) -> None:
        item = self.item(quantity=20)
        self.enter(item, 2025, 1, 8)
        self.enter(item, 2026, 1, 100)
        self.deliver(item, 5, date(2026, 10, 1))
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.mean_year), 8)
        self.assertEqual(figures.this_year, 105)

    def test_a_year_is_complete_when_today_is_in_the_next(self) -> None:
        item = self.item()
        self.enter(item, 2025, 1, 8)
        self.assertTrue(
            self.consumption(item, date(2025, 12, 31)).projected)
        figures = self.consumption(item, date(2026, 1, 1))
        self.assertFalse(figures.projected)
        self.assertAlmostEqual(float(figures.mean_year), 8)
        self.assertEqual(figures.this_year, 0)

    def test_the_current_year_so_far(self) -> None:
        item = self.item(quantity=20)
        self.enter(item, 2025, 1, 8)
        self.deliver(item, 5, date(2026, 2, 1))
        self.assertEqual(self.consumption(item).this_year, 5)
        self.assertEqual(self.consumption(item, date(2025, 6, 1)).this_year,
                         8)

    def test_a_mean_of_zero_is_never_delivered(self) -> None:
        item = self.item(quantity=2)
        self.enter(item, 2025, 1, 0)
        figures = self.consumption(item)
        self.assertEqual(float(figures.mean_year), 0)
        self.assertEqual(float(figures.mean_quarter), 0)
        self.assertIsNone(figures.coverage)
        self.assertEqual(figures.level, "undelivered")

    def test_never_delivered_wins_over_out(self) -> None:
        item = self.item(quantity=0)
        self.enter(item, 2025, 1, 0)
        self.assertEqual(self.consumption(item).level, "undelivered")

    def test_an_empty_item_has_a_coverage_of_zero(self) -> None:
        item = self.item(quantity=0)
        self.with_mean_quarter(item, 4)
        figures = self.consumption(item)
        self.assertEqual(float(figures.coverage), 0)
        self.assertEqual(figures.level, "out")

    def test_the_mean_per_quarter_is_a_quarter_of_the_year(self) -> None:
        item = self.item()
        self.enter(item, 2022, 1, 9)
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.mean_year), 9 / 4)
        self.assertAlmostEqual(float(figures.mean_quarter), 9 / 16)

    def test_no_consumption(self) -> None:
        """Scenario: No consumption."""
        item = self.item(quantity=2)
        figures = self.consumption(item)
        self.assertIsNone(figures.mean_year)
        self.assertIsNone(figures.mean_quarter)
        self.assertIsNone(figures.coverage)
        self.assertEqual(figures.level, "undelivered")
        self.assertEqual(figures.this_year, 0)


class EnteredValueTests(InventoryCase):

    def test_entered_consumption_replaced(self) -> None:
        """Scenario: Entered consumption replaced."""
        item = self.item()
        enter_consumption(self.kl, item, year=2026, quarter=2, count=4)
        enter_consumption(self.kl, item, year=2026, quarter=2, count=5)
        entered = EnteredConsumption.objects.get(item=item, year=2026,
                                                 quarter=2)
        self.assertEqual(entered.count, 5)
        self.assertEqual(item.entered_consumption.count(), 1)

    def test_other_quarters_stay(self) -> None:
        item = self.item()
        self.enter(item, 2026, 1, 3)
        self.enter(item, 2026, 2, 4)
        self.enter(item, 2025, 2, 5)
        self.assertEqual(item.entered_consumption.count(), 3)

    def test_none_removes_the_value(self) -> None:
        item = self.item()
        self.enter(item, 2026, 1, 3)
        self.enter(item, 2026, 2, 4)
        self.enter(item, 2026, 1, None)
        self.assertEqual(
            list(item.entered_consumption.values_list("quarter", "count")),
            [(2, 4)])

    def test_zero_is_a_value(self) -> None:
        item = self.item()
        self.enter(item, 2026, 1, 0)
        self.assertEqual(item.entered_consumption.get().count, 0)

    def test_a_negative_count_is_refused(self) -> None:
        item = self.item()
        before = snapshot()
        with self.assertRaises(Refused):
            enter_consumption(self.kl, item, year=2026, quarter=1, count=-1)
        self.assertEqual(snapshot(), before)

    def test_a_quarter_is_one_to_four(self) -> None:
        item = self.item()
        before = snapshot()
        for quarter in (0, 5):
            with self.subTest(quarter=quarter), self.assertRaises(Refused):
                enter_consumption(self.kl, item, year=2026, quarter=quarter,
                                  count=1)
        self.assertEqual(snapshot(), before)

    def test_it_changes_no_quantity(self) -> None:
        item = self.item(quantity=5)
        self.enter(item, 2025, 1, 3)
        self.assertEqual(item.movements.count(), 1)
        self.assertEqual(self.consumption(item).quarters[(2025, 1)], 3)


class ExactCoverageTests(InventoryCase):

    def test_coverage_is_exact_where_the_mean_recurs(self) -> None:
        item = self.item(quantity=6)
        self.enter(item, 2023, 1, 32)
        self.enter(item, 2026, 1, 1)
        figures = self.consumption(item)
        self.assertEqual(figures.coverage, Decimal("2.25"))


class DeliveryDayTests(InventoryCase):
    """A delivery counts as consumption on the day it was made, whether
    a delivery note names it or not (end-product-inventory:
    Consumption)."""

    MONDAY = date(2026, 10, 26)
    WEDNESDAY = date(2026, 10, 28)
    FRIDAY = date(2026, 10, 30)

    def two_deliveries(self):
        """A note of the Friday that collected open deliveries of 2 and
        1 containers of one batch, and the item."""
        item = self.item("CH-0012", quantity=9)
        batch = self.batch("CH-0012", number="KL0412")
        first = self.open_delivery(item, 2, self.MONDAY, batch=batch)
        second = self.open_delivery(item, 1, self.WEDNESDAY, batch=batch)
        return item, first, second, self.collect([first, second],
                                                 self.FRIDAY)

    def test_a_delivery_counts_on_its_own_day(self) -> None:
        """Scenario: A delivery counts on its own day."""
        item = self.item(quantity=5)
        delivery = self.open_delivery(item, 2, date(2026, 9, 30))
        before = self.consumption(item).quarters
        self.assertEqual((before.get((2026, 3), 0), before.get((2026, 4), 0)),
                         (2, 0))
        self.collect([delivery], date(2026, 10, 2))
        after = self.consumption(item).quarters
        self.assertEqual((after.get((2026, 3), 0), after.get((2026, 4), 0)),
                         (2, 0))

    def test_an_open_delivery_counts_before_any_note(self) -> None:
        item = self.item(quantity=5)
        self.open_delivery(item, 2, self.MONDAY)
        figures = self.consumption(item)
        self.assertEqual(figures.quarters[(2026, 4)], 2)
        self.assertEqual(figures.delivered[(2026, 4)], 2)
        self.assertEqual(figures.this_year, 2)
        self.assertEqual(
            [(each.day, each.count) for each in counted_deliveries(item)],
            [(self.MONDAY, 2)])

    def test_a_delivery_of_a_current_note_counts_on_the_notes_day(
            self) -> None:
        item = self.item(quantity=5)
        self.deliver(item, 2, date(2026, 9, 30))
        quarters = self.consumption(item).quarters
        self.assertEqual(quarters[(2026, 3)], 2)
        self.assertEqual(quarters.get((2026, 4), 0), 0)

    def test_a_reversed_open_delivery_never_counts(self) -> None:
        item = self.item(quantity=5)
        movement = self.open_delivery(item, 2, self.MONDAY)
        reverse(self.kl, movement, note="falsch")
        self.assertEqual(
            sum(self.consumption(item).quarters.values()), 0)
        self.assertEqual(counted_deliveries(item), [])

    def test_the_containers_of_a_notes_deliveries_are_summed(self) -> None:
        item, _first, _second, _note = self.two_deliveries()
        self.assertEqual(self.consumption(item).quarters[(2026, 4)], 3)
        self.assertEqual(
            sorted(each.count for each in counted_deliveries(item)), [1, 2])

    def test_one_delivery_of_a_line_reversed(self) -> None:
        """Scenario: One delivery of a line reversed (consumption)."""
        item, _first, second, _note = self.two_deliveries()
        reverse(self.kl, second, note="falsch")
        self.assertEqual(self.consumption(item).quarters[(2026, 4)], 2)
        self.assertEqual(
            [each.count for each in counted_deliveries(item)], [2])

    def test_a_note_whose_deliveries_are_all_reversed_counts_nothing(
            self) -> None:
        item, first, second, note = self.two_deliveries()
        reverse(self.kl, first, note="falsch")
        reverse(self.kl, second, note="falsch")
        self.assertEqual(
            self.consumption(item).quarters.get((2026, 4), 0), 0)
        self.assertEqual(counted_deliveries(item), [])
        self.assertEqual(counted_deliveries(items=[item]), [])
        self.assertEqual(counted_deliveries(), [])
        self.assertEqual(
            ConsumptionBatch.load([item]).consumption(item, TODAY).quarters
            .get((2026, 4), 0), 0)
        self.assertEqual(note.lines.count(), 1)

    def test_a_reversal_leaves_the_notes_other_items(self) -> None:
        item, first, second, _note = self.two_deliveries()
        other = self.item("CH-0013", quantity=5)
        collected = self.open_delivery(other, 4, self.WEDNESDAY)
        self.collect([collected], self.FRIDAY)
        reverse(self.kl, first, note="falsch")
        reverse(self.kl, second, note="falsch")
        self.assertEqual(
            [each.item_id for each in counted_deliveries(
                items=[item, other])], [other.pk])
        self.assertEqual(self.consumption(other).quarters[(2026, 4)], 4)

    def test_the_quarter_is_the_deliveries_not_the_notes(self) -> None:
        item = self.item(quantity=5)
        batch = self.batch()
        early = self.open_delivery(item, 2, date(2026, 9, 29), batch=batch)
        late = self.open_delivery(item, 1, date(2026, 9, 30), batch=batch)
        self.collect([early, late], date(2026, 10, 2))
        quarters = self.consumption(item).quarters
        self.assertEqual(quarters[(2026, 3)], 3)
        self.assertEqual(quarters.get((2026, 4), 0), 0)

    def test_a_delivery_left_open_counts_all_the_same(self) -> None:
        item = self.item(quantity=9)
        batch = self.batch()
        early = self.open_delivery(item, 2, date(2026, 9, 29), batch=batch)
        late = self.open_delivery(item, 1, date(2026, 9, 30), batch=batch)
        self.collect([early], date(2026, 9, 30))
        self.assertEqual(self.consumption(item).quarters[(2026, 3)], 3)
        self.collect([late], date(2026, 10, 2))
        quarters = self.consumption(item).quarters
        self.assertEqual((quarters[(2026, 3)], quarters.get((2026, 4), 0)),
                         (3, 0))

    def test_a_delivery_of_the_years_last_day_counts_in_that_year(
            self) -> None:
        item = self.item(quantity=5)
        delivery = self.open_delivery(item, 2, date(2025, 12, 31))
        self.collect([delivery], date(2026, 1, 2))
        quarters = self.consumption(item).quarters
        self.assertEqual(quarters[(2025, 4)], 2)
        self.assertEqual(quarters.get((2026, 1), 0), 0)


class CountedDeliveriesTests(InventoryCase):
    """What ``counted_deliveries`` returns (end-product-inventory:
    Consumption)."""

    def test_an_open_delivery(self) -> None:
        item = self.item("CH-0012", quantity=9)
        weber = make_recipient("weber", "AK Weber")
        movement = self.open_delivery(item, 2, date(2026, 10, 26),
                                      recipient=weber)
        (found,) = counted_deliveries(item)
        self.assertEqual(
            (found.item_id, found.item, found.day, found.count,
             found.recipient, found.own_use, found.note_id),
            (item.pk, item, date(2026, 10, 26), 2, weber, False, None))
        self.assertEqual([e.item_id for e in counted_deliveries()],
                         [item.pk])
        self.assertEqual(fresh(movement).recipient, weber)

    def test_a_delivery_for_own_use_is_counted_and_marked(self) -> None:
        item = self.item("CH-0012", quantity=9)
        self.open_delivery(item, 2, date(2026, 10, 26),
                           recipient=make_recipient("x", "X"))
        self.own_use(item, 3, date(2026, 10, 27))
        found = sorted(counted_deliveries(item), key=lambda e: e.day)
        self.assertEqual([(e.count, e.own_use, e.note_id) for e in found],
                         [(2, False, None), (3, True, None)])

    def test_a_collected_delivery_keeps_its_day_and_takes_the_notes_recipient(
            self) -> None:
        item = self.item("CH-0012", quantity=9)
        weber = make_recipient("weber", "AK Weber")
        delivery = self.open_delivery(item, 2, date(2026, 10, 26),
                                      recipient=weber)
        note = self.collect([delivery], date(2026, 10, 30))
        (found,) = counted_deliveries(item)
        self.assertEqual(
            (found.day, found.count, found.recipient, found.own_use,
             found.note_id),
            (date(2026, 10, 26), 2, weber, False, None))
        self.assertEqual(fresh(delivery).delivery_note, note)

    def test_a_delivery_takes_its_notes_recipient(self) -> None:
        """Scenario: A delivery takes its note's recipient."""
        item = self.item("CH-0012", quantity=9)
        weber = make_recipient("weber", "AK Weber")
        weber_schulz = make_recipient("weber-schulz", "AK Weber-Schulz")
        delivery = self.open_delivery(item, 2, date(2026, 10, 26),
                                      recipient=weber)
        note = self.collect([delivery], date(2026, 10, 30))
        self.client.force_login(self.kl)
        done = self.client.post(note_url(note, "edit"), {
            "number": "LS-001", "recipient": "weber-schulz", "note": ""})
        self.assertEqual(done.status_code, 302)
        (found,) = counted_deliveries(item)
        self.assertEqual(found.recipient, weber_schulz)

    def test_the_delivery_of_a_current_note(self) -> None:
        item = self.item("CH-0012", quantity=9)
        prod = make_recipient("production", "Produktion")
        self.deliver(item, 2, date(2026, 10, 30), recipient=prod)
        (found,) = counted_deliveries(item)
        self.assertEqual(
            (found.day, found.count, found.recipient, found.own_use,
             found.note_id),
            (date(2026, 10, 30), 2, prod, False, None))

    def test_a_delivery_of_a_note_without_a_recipient_has_none(self) -> None:
        item = self.item("CH-0012", quantity=9)
        note = self.deliver(item, 2, date(2026, 10, 30), number="LS-001")
        self.client.force_login(self.kl)
        done = self.client.post(note_url(note, "edit"), {
            "number": "LS-001", "recipient": "", "note": ""})
        self.assertEqual(done.status_code, 302)
        (found,) = counted_deliveries(item)
        self.assertIsNone(found.recipient)

    def test_a_line_of_a_historical_note(self) -> None:
        item = self.item("CH-0012", quantity=9)
        altkunde = make_recipient("altkunde", "Altkunde")
        note = historical_note(
            self.kl, date=date(2025, 3, 12), recipient=altkunde,
            lines=[historical_line(item, 4)])
        (found,) = counted_deliveries(item)
        self.assertEqual(
            (found.item_id, found.day, found.count, found.recipient,
             found.own_use, found.note_id),
            (item.pk, date(2025, 3, 12), 4, altkunde, False, note.pk))

    def test_every_line_of_a_historical_note_is_a_record_of_its_note(
            self) -> None:
        item = self.item("CH-0012", quantity=9)
        first = self.batch("CH-0012", number="KL0412")
        second = self.batch("CH-0012", number="KL0413")
        note = historical_note(
            self.kl, date=date(2025, 3, 12),
            lines=[historical_line(item, 4, first),
                   historical_line(item, 1, second)])
        found = counted_deliveries(item)
        self.assertEqual(sorted(e.count for e in found), [1, 4])
        self.assertEqual({e.note_id for e in found}, {note.pk})
        self.assertEqual({e.day for e in found}, {date(2025, 3, 12)})

    def test_two_batches_of_a_handout_are_two_records(self) -> None:
        item = self.item("CH-0012", quantity=9)
        from inventory import bookings
        bookings.book_open(
            self.kl, date=date(2026, 10, 26),
            recipient=make_recipient("production", "Produktion"),
            lines=[(item, self.batch("CH-0012", number="KL0412"), 2),
                   (item, self.batch("CH-0012", number="KL0413"), 1)])
        self.assertEqual(
            sorted((e.day, e.count) for e in counted_deliveries(item)),
            [(date(2026, 10, 26), 1), (date(2026, 10, 26), 2)])

    def test_a_reversed_historical_note_is_left_out(self) -> None:
        item = self.item("CH-0012", quantity=9)
        note = historical_note(
            self.kl, date=date(2025, 3, 12), lines=[historical_line(item, 4)])
        reverse_historical(self.kl, note, note="falsch")
        self.assertEqual(counted_deliveries(item), [])

    def test_other_movements_are_not_counted(self) -> None:
        item = self.item("CH-0012", quantity=3)
        self.open_delivery(item, 3, date(2026, 10, 26))
        self.filling(item, 2)
        self.assertEqual(
            [e.count for e in counted_deliveries(item)], [3])

    def test_each_item_by_itself_or_among_items_or_all(self) -> None:
        one = self.item("CH-0012", quantity=9)
        two = self.item("CH-0013", quantity=9)
        three = self.item("CH-0016", quantity=9)
        for each, count in ((one, 1), (two, 2), (three, 3)):
            self.open_delivery(each, count, date(2026, 10, 26))
        self.assertEqual([e.item_id for e in counted_deliveries(one)],
                         [one.pk])
        self.assertEqual(
            sorted(e.item_id for e in counted_deliveries(items=[one, three])),
            sorted([one.pk, three.pk]))
        self.assertEqual(
            sorted(e.item_id for e in counted_deliveries()),
            sorted([one.pk, two.pk, three.pk]))
        self.assertEqual(counted_deliveries(items=[]), [])
        self.assertEqual(counted_deliveries(items=iter([two]))[0].item_id,
                         two.pk)


class OwnUseConsumptionTests(InventoryCase):
    """Own use is left out of consumption and counts in use
    (end-product-inventory: Consumption, Stock levels)."""

    def test_a_delivery_for_own_use_is_no_consumption(self) -> None:
        """Scenario: Own use (consumption and own use of the quarter)."""
        item = self.item(quantity=5)
        self.own_use(item, 2, date(2026, 10, 15))
        figures = self.consumption(item)
        self.assertEqual(figures.quarters.get((2026, 4), 0), 0)
        self.assertEqual(figures.delivered.get((2026, 4), 0), 0)
        self.assertEqual(figures.own_use[(2026, 4)], 2)
        self.assertEqual(figures.total((2026, 4)), 0)
        self.assertEqual(figures.this_year, 0)

    def test_own_use_is_added_up_by_quarter(self) -> None:
        item = self.item(quantity=20)
        self.own_use(item, 2, date(2026, 4, 1))
        self.own_use(item, 3, date(2026, 6, 30))
        self.own_use(item, 4, date(2026, 7, 1))
        self.open_delivery(item, 5, date(2026, 6, 30))
        figures = self.consumption(item)
        self.assertEqual(figures.own_use[(2026, 2)], 5)
        self.assertEqual(figures.own_use[(2026, 3)], 4)
        self.assertEqual(figures.quarters[(2026, 2)], 5)
        self.assertEqual(figures.own_use.get((2026, 4), 0), 0)

    def test_a_reversed_delivery_for_own_use_does_not_count(self) -> None:
        item = self.item(quantity=5)
        movement = self.own_use(item, 2, date(2026, 10, 15))
        reverse(self.kl, movement, note="falsch")
        figures = self.consumption(item)
        self.assertEqual(sum(figures.own_use.values()), 0)
        self.assertEqual(figures.level, "undelivered")

    def test_own_use_counts_in_the_coverage_alone(self) -> None:
        """Scenario: Own use counts in the coverage alone."""
        item = self.item(quantity=11)
        self.enter_year(item, 2025, 2)
        for quarter in range(1, 5):
            self.own_use(item, 2, date(2025, 3 * quarter - 1, 10))
        self.assertEqual(fresh(item).quantity, 3)
        figures = self.consumption(item)
        for quarter in range(1, 5):
            with self.subTest(quarter=quarter):
                self.assertEqual(figures.quarters[(2025, quarter)], 2)
                self.assertEqual(figures.own_use[(2025, quarter)], 2)
        self.assertAlmostEqual(float(figures.mean_year), 8)
        self.assertAlmostEqual(float(figures.mean_quarter), 2)
        self.assertAlmostEqual(float(figures.coverage), 0.75)
        self.assertEqual(figures.level, "low")

    def test_an_item_used_in_house_only(self) -> None:
        """Scenario: Used in-house only."""
        item = self.item(quantity=5)
        self.own_use(item, 3, date(2026, 10, 15))
        self.assertEqual(fresh(item).quantity, 2)
        figures = self.consumption(item)
        self.assertEqual(figures.quarters.get((2026, 4), 0), 0)
        self.assertIsNone(figures.mean_year)
        self.assertIsNone(figures.mean_quarter)
        self.assertAlmostEqual(float(figures.coverage), 2 / 3)
        self.assertEqual(figures.level, "low")

    def test_own_use_alone_is_no_year_of_consumption(self) -> None:
        item = self.item(quantity=9)
        self.enter(item, 2025, 1, 8)
        self.own_use(item, 4, date(2023, 6, 1))
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.mean_year), 8)
        self.assertAlmostEqual(float(figures.mean_quarter), 2)

    def test_the_use_means_start_with_the_first_own_use(self) -> None:
        item = self.item(quantity=6)
        self.enter(item, 2025, 1, 8)
        self.own_use(item, 4, date(2023, 6, 1))
        self.assertEqual(fresh(item).quantity, 2)
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.coverage), 2.0)
        self.assertEqual(figures.level, "ok")

    def test_the_level_follows_the_use(self) -> None:
        item = self.item(quantity=13)
        self.enter(item, 2025, 1, 16)
        self.own_use(item, 8, date(2025, 2, 10))
        self.assertEqual(fresh(item).quantity, 5)
        figures = self.consumption(item)
        self.assertAlmostEqual(float(figures.mean_quarter), 4)
        self.assertAlmostEqual(float(figures.coverage), 5 / 6)
        self.assertEqual(figures.level, "low")

    def test_own_use_alone_keeps_an_item_from_the_dormant_level(
            self) -> None:
        item = self.item(quantity=9)
        self.enter(item, 2023, 1, 8)
        self.assertEqual(self.consumption(item).level, "dormant")
        self.own_use(item, 1, date(2026, 10, 15))
        self.assertNotEqual(self.consumption(item).level, "dormant")

    def test_own_use_long_ago_alone_is_dormant(self) -> None:
        item = self.item(quantity=9)
        self.own_use(item, 1, date(2023, 10, 15))
        figures = self.consumption(item)
        self.assertEqual(figures.level, "dormant")
        self.assertIsNone(figures.coverage)

    def test_an_item_that_is_out_is_out_whatever_its_use(self) -> None:
        item = self.item(quantity=2)
        self.own_use(item, 2, date(2026, 10, 15))
        self.assertEqual(self.consumption(item).level, "out")

    def test_the_batch_figures_are_the_items_own(self) -> None:
        own = self.item("CH-0001", quantity=20)
        mixed = self.item("CH-0002", quantity=20)
        collected = self.item("CH-0010", quantity=20)
        old = self.item("CH-0012", quantity=20)
        self.own_use(own, 3, date(2026, 10, 15))
        self.enter(mixed, 2025, 2, 8)
        self.own_use(mixed, 2, date(2025, 5, 3))
        self.open_delivery(mixed, 1, date(2026, 8, 3))
        self.collect([self.open_delivery(collected, 2, date(2026, 9, 29))],
                     date(2026, 10, 2))
        historical_note(
            self.kl, date=date(2025, 3, 12), lines=[historical_line(old, 4)])
        items = [fresh(each) for each in (own, mixed, collected, old)]
        loaded = ConsumptionBatch.load(items)
        everyone = ConsumptionBatch.load()
        for each in items:
            with self.subTest(item=str(each)):
                expected = self.consumption(each)
                for found in (loaded.consumption(each, TODAY),
                              everyone.consumption(each, TODAY)):
                    for name in ("entered", "delivered", "quarters",
                                 "own_use", "mean_year", "mean_quarter",
                                 "this_year", "coverage", "level",
                                 "projected"):
                        self.assertEqual(getattr(found, name),
                                         getattr(expected, name), name)


class FiguresOfTests(SimpleTestCase):
    """``figures_of`` with the own use of each quarter."""

    def test_without_own_use_nothing_changes(self) -> None:
        plain = figures_of(3, {(2025, 1): 8}, {}, TODAY)
        same = figures_of(3, {(2025, 1): 8}, {}, TODAY, own_use=None)
        empty = figures_of(3, {(2025, 1): 8}, {}, TODAY, own_use={})
        for found in (same, empty):
            self.assertEqual(found.quarters, plain.quarters)
            self.assertEqual(found.mean_year, plain.mean_year)
            self.assertEqual(found.mean_quarter, plain.mean_quarter)
            self.assertEqual(found.coverage, plain.coverage)
            self.assertEqual(found.level, plain.level)
        self.assertEqual(plain.own_use, {})
        self.assertEqual(same.own_use, {})

    def test_the_own_use_is_kept_by_quarter(self) -> None:
        found = figures_of(3, {}, {}, TODAY,
                           own_use={(2026, 3): 2, (2026, 4): 1})
        self.assertEqual(found.own_use, {(2026, 3): 2, (2026, 4): 1})
        self.assertEqual(found.total((2026, 3)), 0)

    def test_own_use_counts_in_the_coverage_alone(self) -> None:
        found = figures_of(
            3, {(2025, q): 2 for q in range(1, 5)}, {}, TODAY,
            own_use={(2025, q): 2 for q in range(1, 5)})
        self.assertEqual(found.mean_year, Decimal(8))
        self.assertEqual(found.mean_quarter, Decimal(2))
        self.assertEqual(found.coverage, Decimal("0.75"))
        self.assertEqual(found.level, "low")
        self.assertEqual(found.quarters,
                         {(2025, q): 2 for q in range(1, 5)})

    def test_an_item_used_in_house_only(self) -> None:
        found = figures_of(2, {}, {}, TODAY, own_use={(2026, 4): 3})
        self.assertIsNone(found.mean_year)
        self.assertIsNone(found.mean_quarter)
        self.assertAlmostEqual(float(found.coverage), 2 / 3)
        self.assertEqual(found.level, "low")

    def test_the_means_of_use_are_projected_when_all_use_is_this_year(
            self) -> None:
        found = figures_of(2, {}, {}, TODAY, own_use={(2026, 4): 3})
        self.assertAlmostEqual(float(found.coverage), 2 / 3)
        later = figures_of(2, {}, {}, date(2026, 12, 31),
                           own_use={(2026, 4): 3})
        self.assertAlmostEqual(
            float(later.coverage), 2 * (92 * 10000) / (3 * 913125))

    def test_the_use_decides_dormant_and_undelivered(self) -> None:
        cases = [
            ("no use", figures_of(2, {}, {}, TODAY), "undelivered"),
            ("own use this year", figures_of(
                2, {(2023, 1): 8}, {}, TODAY, own_use={(2026, 1): 1}),
             "ok"),
            ("own use long ago", figures_of(
                2, {}, {}, TODAY, own_use={(2023, 1): 1}), "dormant"),
            ("own use last year", figures_of(
                2, {}, {}, TODAY, own_use={(2025, 1): 1}), None),
        ]
        for name, found, level in cases:
            with self.subTest(name):
                if level is None:
                    self.assertNotIn(found.level,
                                     ("dormant", "undelivered"))
                else:
                    self.assertEqual(found.level, level)
        self.assertIsNone(cases[2][1].coverage)
        self.assertIsNone(cases[0][1].coverage)

    def test_a_status_set_aside_wins(self) -> None:
        found = figures_of(2, {}, {}, TODAY, status="discontinued",
                           own_use={(2026, 4): 3})
        self.assertEqual(found.level, "dormant")
        self.assertIsNone(found.coverage)

    def test_the_level_compares_the_mean_of_use(self) -> None:
        entered = {(2025, 1): 16}
        use = {(2025, 1): 16}
        self.assertEqual(figures_of(5, entered, {}, TODAY).level, "watch")
        found = figures_of(5, entered, {}, TODAY, own_use=use)
        self.assertEqual(found.level, "low")
        self.assertAlmostEqual(float(found.mean_quarter), 4)
        self.assertAlmostEqual(float(found.coverage), 5 / 8)

    def test_the_use_means_start_with_the_first_use(self) -> None:
        found = figures_of(2, {(2025, 1): 8}, {}, TODAY,
                           own_use={(2023, 1): 4})
        self.assertEqual(found.mean_year, Decimal(8))
        self.assertEqual(found.mean_quarter, Decimal(2))
        self.assertEqual(found.coverage, Decimal(2))
        self.assertEqual(found.level, "ok")

    def test_an_empty_item_is_out(self) -> None:
        found = figures_of(0, {}, {}, TODAY, own_use={(2026, 4): 3})
        self.assertEqual(found.level, "out")
