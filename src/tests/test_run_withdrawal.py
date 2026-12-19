"""Choosing a vessel for a run (end-product-inventory: Withdrawals into
a run)."""

from decimal import Decimal
from urllib.parse import urlencode

from django.http import HttpResponse
from django.utils import timezone

from inventory.models import Vessel
from tasks.models import Task

from . import (Element, context_form, field_value, make_order, make_place,
               make_vessel, page, past, run_of, substance_for)
from .collection_support import (make_entry, make_entry_substance,
                                 make_procedure)
from .order_support import OrderCase, make_product_batch
from .test_inventory_dialogs import errors_at

HTMX = {"HTTP_HX_REQUEST": "true"}
WITHDRAW = "/inventory/vessels/withdraw/"


def withdrawal_url(run: Task) -> str:
    return f"{WITHDRAW}?{urlencode({'run': run.pk})}"


class RunWithdrawalTests(OrderCase):

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        self.stage = self.order.stages.get()
        self.run = run_of(self.stage)
        entry = make_entry(make_procedure("OSDB-9998"))
        benzil = substance_for("Benzil")
        diphenylacetone = substance_for("1,3-Diphenylacetone")
        make_entry_substance(entry, benzil, "substrate", position=1)
        make_entry_substance(entry, diphenylacetone, "substrate", position=2)
        self.stage.entry = entry
        self.stage.save()
        self.benzil = make_vessel(self.kl, substance=benzil)
        self.empty = make_vessel(self.kl, substance=benzil, amount="0")
        self.vessel = make_vessel(
            self.kl, substance=diphenylacetone, amount="100", unit="g",
            location=make_place("Chemical cabinet 1",
                                label_de="Chemikalienschrank 1"),
            source="bought", supplier_batch="L260100")
        self.toluene = make_vessel(self.kl, substance=substance_for("Toluene"))
        self.url = withdrawal_url(self.run)

    def withdrawal_table(self) -> tuple[Element, Element]:
        response = self.client.get(self.url, **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        self.assertIn("Entnahme buchen", root.text())
        self.assertIn(self.order.number, root.text())
        self.assertIn("Ansatz 1", root.text())
        table = next((node for node in root.find_all("table")
                      if "Substanz" in node.text()), None)
        self.assertIsNotNone(table)
        return root, table

    def test_only_open_vessels_of_substrates_are_offered(self) -> None:
        root, table = self.withdrawal_table()
        self.assertEqual([th.text() for th in table.find_all("th")
                          if th.text()],
                         ["Substanz", "Gefäß", "Art", "Ort", "Menge"])
        rows = [row for row in table.find_all("tr") if row.find("td")]
        self.assertEqual(len(rows), 2)
        self.assertRegex(rows[0].text(), r"100\s*g")
        for value in ("1,3-Diphenylaceton", f"L260100 #{self.vessel.pk}",
                      "Handelschemikalie", "Chemikalienschrank 1"):
            self.assertIn(value, rows[0].text())
        self.assertIn("Benzil", rows[1].text())
        self.assertIn(str(self.benzil), rows[1].text())
        picks = table.find_all("input", name="vessel", type="radio")
        self.assertEqual({i.get("value") for i in picks},
                         {str(self.vessel.pk), str(self.benzil.pk)})
        self.assertEqual(field_value(root, "date"),
                         timezone.localdate().isoformat())
        self.assertIsNotNone(root.find("input", name="amount"))

    def test_free_stage_offers_every_open_nonempty_vessel(self) -> None:
        self.stage.entry = None
        self.stage.save()
        _, table = self.withdrawal_table()
        for vessel in (self.benzil, self.vessel, self.toluene):
            self.assertIn(str(vessel), table.text())
        self.assertNotIn(str(self.empty), table.text())

    def posted(self, vessel: Vessel | None = None,
               **extra: str) -> HttpResponse:
        data = {"amount": "10", "date": timezone.localdate().isoformat()}
        if vessel is not None:
            data["vessel"] = str(vessel.pk)
        return self.client.post(self.url, {**data, **extra}, **HTMX)

    def test_booking_a_vessel_records_its_amount_date_and_run(self) -> None:
        booked = self.posted(self.vessel)
        self.assertIn(booked.status_code, (200, 204, 302))
        movement = self.vessel.movements.get(kind="withdrawal")
        self.assertEqual((movement.amount, movement.date, movement.run),
                         (Decimal("10000"), timezone.localdate(), self.run))
        self.vessel.refresh_from_db()
        self.assertEqual(self.vessel.amount, Decimal("90000"))

    def test_missing_empty_and_non_substrate_vessels_are_field_errors(
            self) -> None:
        for vessel in (None, self.empty, self.toluene):
            with self.subTest(vessel=vessel):
                refused = self.posted(vessel)
                self.assertEqual(refused.status_code, 200)
                self.assertIn("vessel", context_form(refused).errors)
                self.assertIsNotNone(page(refused).find(cls="errorlist"))
                self.assertFalse(self.run.withdrawals.exists())

    def test_preview_matches_the_per_vessel_preview_without_booking(
            self) -> None:
        preview = self.posted(self.vessel, preview="1")
        old = self.client.post(
            f"/inventory/vessels/{self.vessel.pk}/withdraw/",
            {"run": self.run.pk, "amount": "10",
             "date": timezone.localdate().isoformat(), "preview": "1"}, **HTMX)
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(old.status_code, 200)
        self.assertRegex(page(old).text(), r"90\s*g")
        self.assertEqual(page(preview).text(), page(old).text())
        self.assertFalse(self.run.withdrawals.exists())

    def test_refusals_of_amount_and_date_do_not_book(self) -> None:
        for fields, field in (({"amount": "101"}, "amount"),
                              ({"amount": "0"}, "amount"),
                              ({"date": "2999-01-01"}, "date")):
            with self.subTest(fields=fields):
                refused = self.posted(self.vessel, **fields)
                self.assertEqual(refused.status_code, 200)
                self.assertTrue(errors_at(page(refused), field))
                self.assertFalse(self.run.withdrawals.exists())

    def test_ended_order_refuses_get_and_post(
            self) -> None:
        make_product_batch(self.order)
        self.order.ended = timezone.localdate()
        self.order.save()
        for response in (self.client.get(self.url, **HTMX),
                         self.posted(self.vessel)):
            with self.subTest(method=response.wsgi_request.method):
                self.assertIn(response.status_code, (200, 400, 403, 409))
                root = page(response)
                self.assertTrue(root.find(cls="errorlist") or
                                root.find(role="alert"),
                                root.text())
        self.assertFalse(self.run.withdrawals.exists())

    def test_unknown_run_answers_404(self) -> None:
        self.assertEqual(self.client.get(
            f"{WITHDRAW}?run=99999999", **HTMX).status_code, 404)
