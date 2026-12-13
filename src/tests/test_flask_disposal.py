"""Tests of flask disposal: the ``dispose`` booking, the disposal form,
its preview and ``Entsorgen`` links (end-product-inventory: Vessels,
Inventory forms, Vessel page, Vessel details, Lists by substance,
Booking previews)."""

from datetime import timedelta
from decimal import Decimal

from inventory.bookings import correct_vessel, reverse_withdrawal, transfer
from inventory.models import Vessel
from tasks.models import Order

from django.test import override_settings

from . import (Element, field_value, make_batch, make_order, make_place,
               make_substance, make_vessel, page, past, run_of, substance_for)
from .inventory_support import (TODAY, FormCase, InventoryCase, fresh,
                                has_amount, snapshot, vessel_movement_url,
                                vessel_url)
from .main_lists_support import must_pane
from .order_support import TODAY_ISO, make_product_batch
from .test_booking_previews import (assert_preview_only, errors_at,
                                    preview_box)
from .test_form_dialogs import HTMX
from .test_inventory_vessel_forms import names_of, newest

INTERMEDIATES = "/inventory/intermediates/"


def disposal_links(root: Element, flask: Vessel) -> list[Element]:
    """Return every link to the disposal form of FLASK inside ROOT."""
    target = vessel_url(flask, "dispose")
    return [a for a in root.find_all("a") if a.get("href") == target]


class DisposeServiceTests(InventoryCase):
    """Service-level tests of ``inventory.bookings.dispose``."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        self.flask = make_product_batch(
            self.order, "2", "g", flask=True).vessels.get()

    def test_disposing_of_part_of_a_flask(self) -> None:
        """Scenario: Disposing of part of a flask."""
        from inventory.bookings import dispose

        movement = dispose(
            self.kl, self.flask, Decimal("0.5"), TODAY, "zersetzt")
        self.assertEqual(fresh(self.flask).amount, Decimal("1500"))
        self.assertEqual(movement.pk, newest(self.flask).pk)
        self.assertEqual(
            (movement.kind, movement.amount, movement.amount_after,
             movement.date, movement.user, movement.note),
            ("disposal", Decimal("500"), Decimal("1500"), TODAY, self.kl,
             "zersetzt"),
        )
        with self.refusing("amount"):
            dispose(self.kl, self.flask, Decimal("2"), TODAY, "noch mehr")
        with self.refusing("note"):
            dispose(self.kl, self.flask, Decimal("1"), TODAY, "")
        self.assertEqual(fresh(self.flask).amount, Decimal("1500"))

    def test_disposing_whole_flask_substance_unit_and_open_states(
            self) -> None:
        from inventory.bookings import dispose

        dispose(self.kl, self.flask, Decimal("2"), TODAY, "  zersetzt  ")
        self.assertEqual(fresh(self.flask).amount, 0)
        self.assertEqual(newest(self.flask).note, "zersetzt")

        planned = make_order(self.kl, "Acetophenone", stages=1)
        mmol_flask = make_vessel(
            self.kl, substance=planned.substance, unit="mmol", amount="1",
            flask=True, run=run_of(planned.stages.get()))
        movement = dispose(
            self.kl, mmol_flask, Decimal("0.25"), TODAY, "verunreinigt")
        self.assertEqual(fresh(mmol_flask).amount, Decimal("750"))
        self.assertEqual(movement.amount, Decimal("250"))

        orderless = make_vessel(self.kl, make_batch(self.kl, "CH-0012"),
                                unit="mg", amount="100", flask=True)
        dispose(self.kl, orderless, Decimal("100"), TODAY, "Rest")
        self.assertEqual(fresh(orderless).amount, 0)

    def test_refuses_non_positive_future_and_non_flask(self) -> None:
        from inventory.bookings import dispose

        for amount in (Decimal("0"), Decimal("-1"), Decimal("0.0000001")):
            with self.subTest(amount=amount), self.refusing("amount"):
                dispose(self.kl, self.flask, amount, TODAY, "x")

        with self.refusing("note"):
            dispose(self.kl, self.flask, Decimal("0.5"), TODAY, "   ")

        with self.refusing("date"):
            dispose(self.kl, self.flask, Decimal("0.5"),
                    TODAY + timedelta(days=1), "x")

        stored_made = make_vessel(
            self.kl, self.flask.batch, unit="g", amount="1",
            location=make_place("Shelf"))
        stored_bought = self.vessel("CH-0012", "g", "1", source="bought")
        for vessel in (stored_made, stored_bought):
            with self.subTest(vessel=vessel.pk), self.refusing():
                dispose(self.kl, vessel, Decimal("0.5"), TODAY, "x")

        correct_vessel(self.kl, self.flask, amount=Decimal("0"), note="leer")
        with self.refusing():
            dispose(self.kl, self.flask, Decimal("0.5"), TODAY, "x")

    def test_refuses_closed_orders_flask_including_prepared_while_open(
            self) -> None:
        from inventory.bookings import dispose

        closings = {
            "ended": {"ended": past(1)},
            "failed": {"ended": past(1), "failed": True},
            "cancelled": {"cancelled": True},
        }
        for how, fields in closings.items():
            with self.subTest(how=how):
                Order.objects.filter(pk=self.order.pk).update(
                    ended=None, failed=False, cancelled=False)
                prepared = Vessel.objects.select_related(
                    "batch__run__order").get(pk=self.flask.pk)
                Order.objects.filter(pk=self.order.pk).update(**fields)
                with self.refusing():
                    dispose(self.kl, prepared, Decimal("0.5"), TODAY, "x")

    def test_a_disposal_is_not_reversed(self) -> None:
        from inventory.bookings import dispose

        movement = dispose(
            self.kl, self.flask, Decimal("0.5"), TODAY, "zersetzt")
        with self.refusing():
            reverse_withdrawal(self.kl, movement)
        before = snapshot()
        self.client.force_login(self.kl)
        self.client.post(vessel_movement_url(movement))
        self.assertEqual(snapshot(), before)


class DisposalFormTests(FormCase):
    """Tests of ``/inventory/vessels/<id>/dispose/``."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        self.flask = make_product_batch(
            self.order, "2", "g", flask=True).vessels.get()

    def url(self, vessel: Vessel | None = None) -> str:
        return vessel_url(vessel or self.flask, "dispose")

    def data(self, **over: str) -> dict[str, str]:
        payload = {"amount": "0.5", "date": TODAY_ISO, "note": "zersetzt"}
        payload.update(over)
        return payload

    def test_the_disposal_form(self) -> None:
        """Scenario: The disposal form."""
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertLessEqual({"amount", "date", "note"},
                             names_of(root, "amount"))
        self.assertEqual(field_value(root, "amount"), "2")
        self.assertEqual(field_value(root, "date"), TODAY_ISO)
        self.assertEqual(field_value(root, "note") or "", "")
        self.assertIn("g", root.text())

        before = snapshot()
        missing_note = self.client.post(self.url(), {
            "amount": field_value(root, "amount"),
            "date": field_value(root, "date"),
            "note": "",
        })
        self.refused(missing_note, "note")
        self.assertEqual(snapshot(), before)

        stored = make_vessel(
            self.kl, self.flask.batch, unit="g", amount="1",
            location=make_place("Shelf"))
        closed_order = make_order(self.kl, "CH-0012", stages=1,
                                  started=past(1))
        closed_flask = make_product_batch(
            closed_order, "2", "g", flask=True).vessels.get()
        Order.objects.filter(pk=closed_order.pk).update(ended=past(1))

        before = snapshot()
        for vessel in (stored, closed_flask):
            with self.subTest(vessel=vessel.pk):
                shown = self.client.get(self.url(vessel))
                self.refused(shown)
                posted = self.client.post(self.url(vessel), self.data())
                self.refused(posted)
        self.assertEqual(snapshot(), before)

    def test_initial_amount_is_exact_not_rounded(self) -> None:
        exact = make_vessel(
            self.kl, make_batch(self.kl, "CH-0012"), unit="g",
            amount="1.2345", flask=True)
        root = page(self.client.get(self.url(exact)))
        shown = field_value(root, "amount")
        self.assertEqual(Decimal(shown.replace(",", ".")),
                         Decimal("1.2345"))
        done = self.client.post(self.url(exact), {
            "amount": shown, "date": TODAY_ISO, "note": "komplett"})
        self.assertRedirects(done, vessel_url(exact),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(exact).amount, 0)

    def test_valid_disposal_saves_as_page_and_as_dialog(self) -> None:
        done = self.client.post(self.url(), self.data())
        self.assertRedirects(done, vessel_url(self.flask),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(self.flask).amount, Decimal("1500"))
        latest = newest(self.flask)
        self.assertEqual((latest.kind, latest.amount, latest.note,
                          latest.user),
                         ("disposal", Decimal("500"), "zersetzt", self.kl))
        self.assertMessageNames(done, f"#{self.flask.pk}")

        dialog_get = self.client.get(self.url(), **HTMX)
        self.assertEqual(dialog_get.status_code, 200)
        dialog_root = page(dialog_get)
        for tag in ("html", "head", "body", "main", "nav"):
            self.assertIsNone(dialog_root.find(tag), tag)
        self.assertEqual(dialog_root.find("form").get("hx-post"), self.url())

        dialog_post = self.client.post(
            self.url(), self.data(amount="0.5"), **HTMX)
        self.assertEqual(dialog_post.status_code, 204)
        self.assertIn("lab-saved", dialog_post.headers.get("HX-Trigger", ""))
        self.assertEqual(fresh(self.flask).amount, Decimal("1000"))

    def test_refused_inputs_and_used_up_flask(self) -> None:
        before = snapshot()
        for field, value in (("amount", "0"), ("amount", "-1"),
                             ("amount", "2.1"), ("amount", "x"),
                             ("amount", ""), ("date", "2026-11-05"),
                             ("note", "")):
            with self.subTest(field=field, value=value):
                self.refused(
                    self.client.post(self.url(),
                                     self.data(**{field: value})),
                    field)
        correct_vessel(self.kl, self.flask, amount=Decimal("0"), note="leer")
        before_empty = snapshot()
        self.refused(self.client.post(self.url(), self.data()))
        self.assertEqual(snapshot(), before_empty)

    def test_auth_and_unknown_vessel(self) -> None:
        self.client.logout()
        before = snapshot()
        for response in (self.client.get(self.url()),
                         self.client.post(self.url(), self.data())):
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response["Location"])
        dialog_anon = self.client.get(self.url(), **HTMX)
        self.assertEqual(dialog_anon.status_code, 204)
        self.assertIn("/accounts/login/",
                      dialog_anon.headers.get("HX-Redirect", ""))
        self.assertEqual(snapshot(), before)

        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.get("/inventory/vessels/999999/dispose/"
                            ).status_code,
            404)


class DisposalPreviewTests(FormCase):
    """Tests of booking previews for the disposal form."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        self.flask = make_product_batch(
            self.order, "2", "g", flask=True).vessels.get()

    def url(self, vessel: Vessel | None = None) -> str:
        return vessel_url(vessel or self.flask, "dispose")

    def post_data(self, **over: str) -> dict[str, str]:
        payload = {"amount": "0.5", "date": TODAY_ISO, "note": "zersetzt"}
        payload.update(over)
        return payload

    def test_disposal_preview_states(self) -> None:
        shown = self.client.get(self.url())
        self.assertEqual(shown.status_code, 200)
        get_box = preview_box(self, page(shown))
        self.assertIn("2 g → 0 g", get_box.text())

        before = snapshot()
        valid = self.client.post(
            self.url(), self.post_data(amount="0.5", preview="1"))
        self.assertIn("2 g → 1,5 g", assert_preview_only(self, valid).text())

        too_few = self.client.post(
            self.url(), self.post_data(amount="3", preview="1"))
        few_text = assert_preview_only(self, too_few).text()
        self.assertTrue(has_amount(few_text, "2", "g"))
        self.assertIn("zu wenig", few_text)
        self.assertNotIn("→", few_text)

        for amount in ("-1", "0", "0.0000001"):
            with self.subTest(amount=amount):
                bad = self.client.post(
                    self.url(), self.post_data(amount=amount, preview="1"))
                bad_text = assert_preview_only(self, bad).text()
                self.assertTrue(has_amount(bad_text, "2", "g"))
                self.assertNotIn("→", bad_text)

        refused = self.client.post(
            self.url(), self.post_data(amount="0.5", note=""))
        self.refused(refused, "note")
        refused_root = page(refused)
        self.assertTrue(errors_at(refused_root, "note"))
        self.assertIn("2 g → 1,5 g",
                      preview_box(self, refused_root).text())
        self.assertEqual(snapshot(), before)

        stored = make_vessel(
            self.kl, self.flask.batch, unit="g", amount="1",
            location=make_place("Shelf"))
        closed_order = make_order(self.kl, "CH-0012", stages=1,
                                  started=past(1))
        closed_flask = make_product_batch(
            closed_order, "2", "g", flask=True).vessels.get()
        Order.objects.filter(pk=closed_order.pk).update(ended=past(1))
        before = snapshot()
        for vessel in (stored, closed_flask):
            with self.subTest(vessel=vessel.pk):
                resp = self.client.post(
                    self.url(vessel),
                    self.post_data(amount="0.5", preview="1"))
                self.assertNotIn("→", assert_preview_only(self, resp).text())
        self.assertEqual(snapshot(), before)


class DisposalLinksAndLedgerTests(FormCase):
    """Tests of ``Entsorgen`` links and ``disposal`` ledger entries."""

    def test_entsorgen_on_a_flask(self) -> None:
        """Scenario: Entsorgen on a flask."""
        running = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        open_flask = make_product_batch(
            running, "2", "g", flask=True, number="K-OPEN").vessels.get()
        planned = make_order(self.kl, "CH-0012", stages=1)
        planned_flask = make_product_batch(
            planned, "1", "g", flask=True, number="K-PLAN").vessels.get()
        stored = make_vessel(
            self.kl, open_flask.batch, unit="g", amount="1",
            location=make_place("Shelf"))
        used_order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        used_flask = make_product_batch(
            used_order, "1", "g", flask=True, number="K-EMPTY").vessels.get()
        correct_vessel(self.kl, used_flask, amount=Decimal("0"), note="leer")
        ended = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        ended_flask = make_product_batch(
            ended, "2", "g", flask=True, number="K-END").vessels.get()
        transfer(self.kl, ended_flask, amount=Decimal("2"),
                 location=make_place("Shelf"))
        Order.objects.filter(pk=ended.pk).update(ended=past(1))

        for flask in (open_flask, planned_flask):
            with self.subTest(flask=flask.pk):
                links = disposal_links(
                    page(self.client.get(vessel_url(flask))), flask)
                self.assertEqual(len(links), 1)
                self.assertEqual(links[0].text(), "Entsorgen")
                self.assertIn("data-dialog", links[0].attrs)

        for other in (stored, used_flask, ended_flask):
            with self.subTest(other=other.pk):
                self.assertEqual(
                    disposal_links(
                        page(self.client.get(vessel_url(other))), other),
                    [])

        self.client.logout()
        self.assertEqual(
            disposal_links(
                page(self.client.get(vessel_url(open_flask))), open_flask),
            [])

    def test_disposal_movement_on_vessel_page_in_de_and_en(self) -> None:
        from inventory.bookings import dispose

        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        flask = make_product_batch(
            order, "2", "g", flask=True).vessels.get()
        dispose(self.kl, flask, Decimal("0.5"), TODAY, "zersetzt")

        root_de = page(self.client.get(vessel_url(flask)))
        table = root_de.find("table", id="vessel-movements")
        self.assertIn("Entsorgt", table.text())
        self.assertIn("zersetzt", table.text())
        self.assertEqual(table.find_all("button"), [])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root_en = page(self.client.get(vessel_url(flask)))
        self.assertIn("Disposed",
                      root_en.find("table", id="vessel-movements").text())

    def test_entsorgen_in_lists_by_substance(self) -> None:
        """Requirement: Lists by substance (`Entsorgen` on an open flask
        of an order that is not closed)."""
        sub = make_substance("Acetophenone")
        order = make_order(self.kl, sub, stages=1, started=past(1))
        batch = make_batch(self.kl, substance=sub, number="INT-1",
                           run=run_of(order.stages.get()))
        flask = make_vessel(self.kl, batch, unit="g", amount="2", flask=True)
        stored = make_vessel(self.kl, batch, unit="g", amount="1",
                             location=make_place("Shelf"))

        self.client.cookies["intermediate-list-view"] = "details"
        list_root = page(self.client.get(
            f"{INTERMEDIATES}?selected={sub.pk}&lot={flask.pk}"))
        pane = must_pane(list_root)
        links = disposal_links(pane, flask)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].text(), "Entsorgen")
        self.assertIn("data-dialog", links[0].attrs)

        htmx_flask = page(self.client.get(
            f"{INTERMEDIATES}{sub.pk}/lots/{flask.pk}/", **HTMX))
        self.assertEqual(len(disposal_links(htmx_flask, flask)), 1)

        htmx_stored = page(self.client.get(
            f"{INTERMEDIATES}{sub.pk}/lots/{stored.pk}/", **HTMX))
        self.assertEqual(disposal_links(htmx_stored, stored), [])

        self.client.logout()
        anon = page(self.client.get(
            f"{INTERMEDIATES}{sub.pk}/lots/{flask.pk}/", **HTMX))
        self.assertEqual(disposal_links(anon, flask), [])
