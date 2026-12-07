"""Row validation and query counts for delivery bookings."""

from datetime import date

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils.translation import override

from inventory.bookings import book_historical_note, book_open
from inventory.models import (Article, Batch, DeliveryNote, EnteredConsumption,
                              Item, Movement)

from . import make_batch, make_recipient
from .inventory_support import TODAY, InventoryCase, batch_for

HISTORICAL_DATE = date(2025, 3, 12)


class DeliveryNoteCheckTests(InventoryCase):

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(override("en"))
        self.recipient = make_recipient("production", "Production")
        self.first = self.item("CH-0001", quantity=5)
        self.second = self.item("CH-0002", quantity=5)
        self.third = self.item("CH-0003", quantity=5)
        self.first_batch = batch_for(self.first, self.kl)
        self.second_batch = batch_for(self.second, self.kl)
        self.third_batch = batch_for(self.third, self.kl)
        self.lines = [
            (self.first, self.first_batch, 1),
            (self.second, self.second_batch, 1),
            (self.third, self.third_batch, 1),
        ]

    def _book_historical(self, lines: list[tuple[Item, Batch | None, int]]
                         ) -> DeliveryNote:
        return book_historical_note(
            self.kl, date=HISTORICAL_DATE, lines=lines,
            recipient=self.recipient)

    def _book_open(self, lines: list[tuple[Item, Batch | None, int]]
                   ) -> list[Movement]:
        return book_open(self.kl, date=TODAY, lines=lines,
                         recipient=self.recipient)

    def test_batch_error_precedes_an_earlier_quarter_conflict(self) -> None:
        self.enter(self.first, 2025, 1, 3)
        for batch, message in (
                (None, "Choose the batch."),
                (self.first_batch, "The batch is of another substance.")):
            with self.subTest(message=message):
                with self.refusing("batch") as caught:
                    self._book_historical([
                        *self.lines[:2], (self.third, batch, 1)])
                self.assertEqual(caught.exception.line, 2)
                self.assertEqual(caught.exception.message_dict,
                                 {"batch": [message]})

    def test_batch_error_precedes_an_earlier_stock_shortage(self) -> None:
        for batch, message in (
                (None, "Choose the batch."),
                (self.first_batch, "The batch is of another substance.")):
            with self.subTest(message=message):
                with self.refusing("batch", shares=True) as caught:
                    self._book_open([
                        (self.first, self.first_batch, 6), self.lines[1],
                        (self.third, batch, 1)])
                self.assertEqual(caught.exception.line, 2)
                self.assertEqual(caught.exception.message_dict,
                                 {"batch": [message]})

    def test_row_validation_reports_the_first_failing_row(self) -> None:
        lines = [
            self.lines[0],
            (self.third, self.third_batch, 0),
            (self.second, None, 1),
        ]
        for book in (self._book_historical, self._book_open):
            with self.subTest(booking=book.__name__):
                with self.refusing("count", shares=True) as caught:
                    book(lines)
                self.assertEqual(caught.exception.line, 1)
                self.assertEqual(caught.exception.message_dict, {
                    "count": ["The count must be above zero."],
                })

    def test_quarter_checks_report_the_first_conflict(self) -> None:
        self.enter(self.second, 2025, 1, 3)
        self.enter(self.third, 2025, 1, 4)
        with self.refusing("count") as caught:
            self._book_historical(
                [self.lines[0], self.lines[2], self.lines[1]])
        self.assertEqual(caught.exception.line, 1)
        self.assertIn(str(self.third), caught.exception.message_dict[
            "count"][0])

    def test_stock_checks_report_the_first_shortage(self) -> None:
        with self.refusing("count", shares=True) as caught:
            self._book_open([
                self.lines[0], (self.third, self.third_batch, 6),
                (self.second, self.second_batch, 7),
            ])
        self.assertEqual(caught.exception.line, 1)
        self.assertIn(str(self.third), caught.exception.message_dict[
            "count"][0])

    def test_later_stock_refusal_rolls_back_earlier_assignments(self) -> None:
        other_batch = make_batch(self.kl, article="CH-0001")
        # The last row needs the same unknown-batch stock as the first.
        with self.refusing("count", shares=True) as caught:
            self._book_open([
                (self.first, self.first_batch, 4), self.lines[1],
                (self.first, other_batch, 2),
            ])
        self.assertEqual(caught.exception.line, 2)

    def _assert_one_read(self, queries: CaptureQueriesContext,
                         table: str) -> None:
        source = f"FROM {connection.ops.quote_name(table)}"
        reads = [query["sql"] for query in queries
                 if query["sql"].startswith("SELECT")
                 and source in query["sql"]]
        self.assertEqual(len(reads), 1, f"Reads from {table}: {reads}")

    def test_historical_note_reads_article_numbers_in_one_query(
            self) -> None:
        with CaptureQueriesContext(connection) as queries:
            note = self._book_historical(self.lines)
        self.assertEqual(note.lines.count(), 3)
        self._assert_one_read(queries, Article._meta.db_table)

    def test_open_delivery_reads_article_numbers_in_one_query(self) -> None:
        with CaptureQueriesContext(connection) as queries:
            movements = self._book_open(self.lines)
        self.assertEqual(len(movements), 3)
        self._assert_one_read(queries, Article._meta.db_table)

    def test_historical_note_reads_quarters_in_one_query(self) -> None:
        with CaptureQueriesContext(connection) as queries:
            note = self._book_historical(self.lines)
        self.assertEqual(note.lines.count(), 3)
        self._assert_one_read(queries, EnteredConsumption._meta.db_table)
