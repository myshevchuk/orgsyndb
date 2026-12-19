"""Ending an order on the workbench (task-tracker: Order actions)."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.contrib import messages

from inventory.bookings import transfer

from . import (berlin, field_value, frozen, make_order, make_place, order_url,
               page, sent_messages)
from .order_support import OrderCase, make_product_batch
from .test_inventory_dialogs import errors_at

HTMX = {"HTTP_HX_REQUEST": "true"}
START = date(2026, 11, 2)
BOOKING_DAY = date(2026, 11, 10)
FIRST_DONE = date(2026, 11, 5)
END = date(2026, 11, 6)


class OrderEndDialogTests(OrderCase):

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(frozen(berlin(2026, 11, 10)))
        self.order = make_order(self.kl, "CH-0012", started=START,
                                stages=2, done=1, done_on=FIRST_DONE)
        self.last = self.order.stages.get(position=2)
        self.flask = make_product_batch(
            self.order, "2", "g", flask=True).vessels.get()
        self.url = order_url(self.order, "end")

    def transfer(self, amount: str) -> None:
        transfer(self.kl, self.flask, amount=Decimal(amount),
                 location=make_place("Shelf"))

    def assert_running(self) -> None:
        self.order.refresh_from_db()
        self.last.refresh_from_db()
        self.assertEqual(self.order.state, "running")
        self.assertEqual((self.last.status, self.last.done_on), ("open", None))
        self.assertFalse(
            self.flask.movements.filter(kind="remainder").exists())

    def assert_ended(self) -> None:
        self.order.refresh_from_db()
        self.last.refresh_from_db()
        self.assertEqual(self.order.ended, END)
        self.assertEqual((self.last.status, self.last.done_on), ("done", END))
        self.assertEqual(self.order.stages.get(position=1).done_on, FIRST_DONE)
        self.assertEqual(self.order.history.first().ended, END)
        self.assertEqual(self.last.history.first().done_on, END)
        remainder = self.flask.movements.get(kind="remainder")
        self.assertEqual((remainder.amount, remainder.date),
                         (Decimal("50"), BOOKING_DAY))

    def test_end_dialog_defaults_to_today(self) -> None:
        response = self.client.get(self.url, **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        self.assertIn(f"Auftrag {self.order.number} abschließen", root.text())
        self.assertEqual(field_value(root, "ended"), BOOKING_DAY.isoformat())
        form = root.find("form", action=self.url)
        self.assertIsNotNone(form)
        self.assertIn("Ende", form.text())
        self.assertTrue(any(button.text() == "Abschließen"
                            for button in form.find_all("button")))

    def test_end_dialog_validates_bounds_before_booking(self) -> None:
        self.transfer("1.95")
        for invalid in ("2026-11-01", "2026-11-11", "2026-11-04"):
            with self.subTest(ended=invalid):
                response = self.client.post(self.url, {"ended": invalid},
                                            **HTMX)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                self.assertEqual(field_value(root, "ended"), invalid)
                self.assertTrue(errors_at(root, "ended"))
                self.assert_running()

    def test_backdated_htmx_end_refreshes_content_and_books_today(
            self) -> None:
        self.transfer("1.95")
        response = self.client.post(self.url, {"ended": END.isoformat()},
                                    **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        outline = root.find(id="task-outline")
        self.assertIsNotNone(outline)
        self.assertIn("Abgeschlossen", outline.text())
        self.assertIn("Fortschritt", outline.text())
        self.assertIn("Stufe 2", outline.text())
        self.assert_ended()

    def test_backdated_bare_end_post_redirects_and_books_today(self) -> None:
        self.transfer("1.95")
        response = self.client.post(self.url, {"ended": END.isoformat()})
        self.assertRedirects(response, order_url(self.order),
                             fetch_redirect_response=False)
        self.assert_ended()

    def test_bare_end_post_refuses_a_malformed_date(self) -> None:
        self.transfer("1.95")
        response = self.client.post(self.url, {"ended": "kein Datum"})
        self.assertRefusal(response)
        self.assert_running()

    def assertRefusal(self, response: Any) -> None:
        if response.status_code == 302:
            self.assertEqual([msg.level for msg in sent_messages(response)],
                             [messages.ERROR])
        else:
            self.assertEqual(response.status_code, 200)
            self.assertTrue(errors_at(page(response), "ended"))

    def test_large_rest_is_reported_in_the_dialog(self) -> None:
        self.transfer("1.5")
        response = self.client.post(self.url, {"ended": END.isoformat()},
                                    **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNotNone(root.find("form", action=self.url))
        self.assertIn(str(self.flask), root.text())
        self.assertRegex(root.text(), r"0,5\s*g")
        self.assert_running()
