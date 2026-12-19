"""Opening a filling form with a task's remaining count and flask."""

from datetime import date
from urllib.parse import parse_qs, urlsplit

from django.utils import timezone

from inventory.bookings import fill
from inventory.models import Vessel

from . import (Element, add_run, add_task, field_value, make_batch,
               make_item, make_order, make_vessel, order_url, page, past,
               run_of, substance_for)
from .order_support import OrderCase


class OrderFillFromTaskTests(OrderCase):

    def setUp(self) -> None:
        super().setUp()
        self.substance = substance_for("CH-0012")
        self.item = make_item(self.kl, "CH-0012", substance=self.substance,
                              size="250", unit="mg", quantity=0)
        self.item_url = f"/inventory/items/{self.item.pk}/fill/"
        self.order = make_order(self.kl, self.substance, started=past(1),
                                stages=2, done=1)
        self.stage = self.order.stages.get(position=2)
        self.task = add_task(self.order, "filling", stage=self.stage,
                             item=self.item, count=10)
        batch = make_batch(self.kl, substance=self.substance, number="KL0412",
                           run=run_of(self.stage), date=date(2025, 3, 5))
        self.flask = make_vessel(self.kl, batch, unit="g", amount="3",
                                 flask=True)
        fill(self.kl, self.item, count=4, vessel=self.flask)

    def task_fill(self) -> Element | None:
        root = page(self.client.get(order_url(self.order)))
        task = root.find(id=f"task-{self.task.pk}")
        self.assertIsNotNone(task)
        return next((link for link in task.find_all("a")
                     if link.text() == "Abfüllen"), None)

    def assert_preset(self, flask: Vessel) -> None:
        link = self.task_fill()
        self.assertIsNotNone(link)
        self.assertIn("data-dialog", link.attrs)
        parsed = urlsplit(link.get("href"))
        self.assertEqual(parsed.path, self.item_url)
        self.assertEqual(parse_qs(parsed.query),
                         {"count": ["6"], "vessel": [str(flask.pk)]})
        response = self.client.get(link.get("href"), HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 200)
        form = page(response)
        self.assertEqual(field_value(form, "count"), "6")
        self.assertEqual(field_value(form, "vessel"), str(flask.pk))

    def test_task_uses_remaining_count_and_newest_open_matching_flask(
            self) -> None:
        self.assert_preset(self.flask)
        other = make_batch(
            self.kl, substance=substance_for("Aspirin"),
            run=add_run(self.stage), date=date(2025, 3, 6))
        make_vessel(self.kl, other, unit="g", amount="1", flask=True)
        self.assert_preset(self.flask)

        newer = make_batch(
            self.kl, substance=self.substance, run=add_run(self.stage),
            date=date(2025, 3, 7))
        flask = make_vessel(self.kl, newer, unit="g", amount="1", flask=True)
        self.assert_preset(flask)

    def test_open_task_only_presets_a_positive_remaining_count(self) -> None:
        self.task.count = 4
        self.task.save()
        link = self.task_fill()
        self.assertIsNotNone(link)
        self.assertEqual(parse_qs(urlsplit(link.get("href")).query),
                         {"vessel": [str(self.flask.pk)]})

    def test_finished_task_has_no_filling_action(self) -> None:
        self.task.status, self.task.done_on = "done", past(2)
        self.task.save()
        self.assertIsNone(self.task_fill())

    def test_positive_count_prefills_the_form(self) -> None:
        response = self.client.get(self.item_url, {"count": "6"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(field_value(page(response), "count"), "6")

    def test_invalid_query_counts_are_ignored(self) -> None:
        for value in ("0", "-2", "2.5", "many"):
            response = self.client.get(self.item_url, {"count": value})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(field_value(page(response), "count"), "", value)

    def test_posted_count_takes_precedence_over_the_query(self) -> None:
        url = f"{self.item_url}?count=6&vessel={self.flask.pk}"
        response = self.client.post(url, {
            "count": "2", "vessel": self.flask.pk,
            "date": timezone.localdate().isoformat(), "amount": "", "note": "",
        })
        self.assertEqual(response.status_code, 302)
        self.task.refresh_from_db()
        self.assertEqual(self.task.filled, 6)
