"""The stock level projected by a first open delivery."""

from datetime import date
from decimal import Decimal
from unittest import TestCase

from inventory.figures import figures_of, quarter_of
from inventory.previews import (DeliveryRowInput, ItemStockState,
                                delivery_preview)

from . import berlin, page, ticking
from .inventory_support import NEW_OPEN, FormCase, stock_snapshot
from .test_delivery_rows import sparse_rows, stock_cell

TODAY = date(2026, 12, 5)


class FirstDeliveryLevelTests(TestCase):

    def assert_first_delivery_levels(
            self, quantity: int, dated: date, today: date,
            counts: tuple[int, ...], levels: tuple[str, ...]) -> None:
        rows = [DeliveryRowInput(0, 1, None, False, None)]
        rows.extend(DeliveryRowInput(index, 1, 2, True, count)
                    for index, count in enumerate(counts, start=1))
        stock = {1: ItemStockState(quantity, {None: quantity}, None,
                                  consumed=False, recent=False)}
        expected = []
        remaining = quantity
        for count, level in zip(counts, levels, strict=True):
            after = remaining - count
            booked = figures_of(
                after, {}, {quarter_of(dated): quantity - after}, today)
            self.assertEqual(booked.level, level)
            expected.append((remaining, after, booked.level))
            remaining = after

        historical = delivery_preview(
            rows, stock, date=dated, today=today, historical=True)
        self.assertEqual(
            [(row.before, row.after, row.level) for row in historical.rows],
            [(quantity, None, "undelivered")] * len(rows))

        preview = delivery_preview(rows, stock, date=dated, today=today)
        self.assertEqual(len(preview.rows), len(rows))
        start, *counted = preview.rows
        self.assertEqual((start.before, start.after, start.level),
                         (quantity, None, "undelivered"))
        self.assertEqual(
            [(row.before, row.after, row.level) for row in counted], expected)

    def test_first_delivery_thresholds_match_the_booked_levels(self) -> None:
        cases = ((2, "ok"), (4, "watch"), (6, "low"),
                 (8, "critical"), (10, "out"))
        for count, level in cases:
            with self.subTest(count=count):
                self.assert_first_delivery_levels(
                    10, TODAY, TODAY, (count,), (level,))

    def test_rows_of_one_item_accumulate_use(self) -> None:
        self.assert_first_delivery_levels(
            10, TODAY, TODAY, (2, 3), ("ok", "watch"))

    def test_the_form_date_controls_the_projection(self) -> None:
        cases = (
            (10, 4, date(2026, 7, 1), TODAY, "ok"),
            (10, 4, date(2024, 12, 5), TODAY, "dormant"),
            (200, 67, date(2026, 12, 31), date(2026, 12, 31), "ok"),
        )
        for quantity, count, dated, today, expected in cases:
            with self.subTest(date=dated):
                self.assert_first_delivery_levels(
                    quantity, dated, today, (count,), (expected,))

    def test_existing_use_keeps_the_prebooking_mean(self) -> None:
        rows = [DeliveryRowInput(0, 1, 2, True, 4)]
        stock = {1: ItemStockState(10, {2: 10}, Decimal("3"))}
        preview = delivery_preview(rows, stock, date=TODAY, today=TODAY)
        (row,) = preview.rows
        self.assertEqual((row.before, row.after, row.level), (10, 6, "ok"))


class FirstDeliveryLevelViewTests(FormCase):

    def test_first_delivery_shows_the_quantity_and_projected_level(
            self) -> None:
        cases = (
            (TODAY, 2, "10 → 8", "ausreichend"),
            (TODAY, 4, "10 → 6", "beobachten"),
            (date(2026, 7, 1), 4, "10 → 6", "ausreichend"),
        )
        with ticking(berlin(2026, 12, 5)):
            item = self.item(quantity=10)
            batch = self.batch(number="KL0412")
            before = stock_snapshot()
            for dated, count, stock_text, level in cases:
                with self.subTest(date=dated, count=count):
                    response = self.client.post(NEW_OPEN, sparse_rows(
                        NEW_OPEN, {0: (item, batch, count)}, preview="1",
                        date=dated.isoformat()))
                    self.assertEqual(response.status_code, 200)
                    root = page(response)
                    self.assertIsNone(root.find("form"))
                    self.assertEqual(stock_snapshot(), before)
                    cell = stock_cell(root, 0)
                    self.assertIsNotNone(cell)
                    self.assertIn(stock_text, cell.text())
                    self.assertIn(level, cell.text())
