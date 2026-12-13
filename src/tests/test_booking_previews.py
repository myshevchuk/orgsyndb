"""Tests of live and server-rendered booking previews on the five stock
forms (end-product-inventory: Booking previews, Stock levels, Inventory
forms; web-app: Form dialogs).
"""

from datetime import date
from decimal import Decimal
from typing import Any

from inventory.bookings import transfer
from tasks.models import Order

from . import (Element, fresh_entry, make_order, make_place, make_vessel,
               page, past, run_of)
from .inventory_support import (
    LEVELS,
    TODAY,
    FormCase,
    has_amount,
    item_url,
    set_shares,
    snapshot,
    stock_snapshot,
    vessel_url,
)
from .order_support import make_product_batch
from .test_form_dialogs import HTMX, errors_at

MOLAR_MASS_MISSING = (
    "Ohne Molmasse der Substanz die entnommene Menge eingeben."
)
TRANSFER_MOLAR_MASS_MISSING = (
    "Die Substanz hat keine Molmasse, um die Menge in die Einheit des "
    "Zielgefäßes umzurechnen."
)
UNBOOKED = "Noch nicht gebucht"
RECHECK = "Verfügbarkeit wird beim Speichern erneut geprüft"


def preview_box(test: FormCase, root: Element) -> Element:
    """Assert that ``root`` holds one ``#booking-preview`` carrying the
    unbooked mark and availability note, and return it."""
    boxes = root.find_all(id="booking-preview")
    test.assertEqual(len(boxes), 1, f"found {len(boxes)} #booking-preview")
    box = boxes[0]
    text = box.text()
    test.assertIn(UNBOOKED, text)
    test.assertIn(RECHECK, text)
    return box


def assert_preview_only(test: FormCase, response: Any) -> Element:
    """Assert that ``response`` returns the preview alone with no form,
    no form controls, and no errors, and return ``#booking-preview``."""
    test.assertEqual(response.status_code, 200)
    root = page(response)
    test.assertIsNone(root.find("form"))
    test.assertEqual(root.find_all(("input", "select", "textarea")), [])
    test.assertIsNone(root.find(cls="lab-error-summary"))
    test.assertEqual(root.find_all("ul", cls="errorlist"), [])
    return preview_box(test, root)


class FillPreviewTests(FormCase):
    """Booking previews for ``/inventory/items/<id>/fill/``."""

    def fill_post(self, **data: str) -> dict[str, str]:
        payload = {
            "count": "1",
            "date": TODAY.isoformat(),
            "vessel": "",
            "amount": "",
            "note": "",
        }
        payload.update(data)
        return payload

    def test_filling_with_the_proposal(self) -> None:
        """Scenario: Filling with the proposal."""
        item = self.item("KL-1", size="1", unit="g", quantity=3)
        batch = self.batch("KL-1", number="KL26028")
        vessel = make_vessel(self.kl, batch, unit="g", amount="198.5")
        before = snapshot()
        held = stock_snapshot()

        done = self.client.post(
            item_url(item, "fill"),
            self.fill_post(count="12", vessel=str(vessel.pk), preview="1"),
        )
        box = assert_preview_only(self, done)
        text = box.text()
        self.assertIn("3 → 15", text)
        self.assertIsNotNone(box.find(cls="level-undelivered"))
        self.assertIn(LEVELS["undelivered"], text)
        self.assertTrue(has_amount(text, "12", "g"))
        self.assertIn("Vorschlag", text)
        self.assertIn("198,5 g → 186,5 g", text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_filling_more_than_the_vessel_holds(self) -> None:
        """Scenario: Filling more than the vessel holds."""
        item = self.item("KL-1", size="1", unit="g", quantity=3)
        batch = self.batch("KL-1", number="KL26028")
        vessel = make_vessel(self.kl, batch, unit="g", amount="198.5")
        before = snapshot()
        held = stock_snapshot()

        done = self.client.post(
            item_url(item, "fill"),
            self.fill_post(
                count="12", vessel=str(vessel.pk), amount="250",
                preview="1"),
        )
        box = assert_preview_only(self, done)
        text = box.text()
        self.assertTrue(has_amount(text, "250", "g"))
        self.assertTrue(has_amount(text, "198,5", "g"))
        self.assertIn("zu wenig", text)
        self.assertNotIn("Vorschlag", text)
        self.assertNotIn("198,5 g →", text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_filling_across_units(self) -> None:
        """Scenario: Filling across units."""
        item = self.item("CH-0012", size="10", unit="umol", quantity=2)
        vessel = self.vessel("CH-0012", unit="g", amount="1")
        before = snapshot()
        held = stock_snapshot()

        done = self.client.post(
            item_url(item, "fill"),
            self.fill_post(count="1", vessel=str(vessel.pk), preview="1"),
        )
        box = assert_preview_only(self, done)
        text = box.text()
        self.assertTrue(has_amount(text, "0,0014816", "g"))
        self.assertIn("Vorschlag", text)
        self.assertIn("1 g → 0,999 g", text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_no_proposal_without_a_molar_mass(self) -> None:
        """Scenario: No proposal without a molar mass."""
        item = self.item("X-1", size="10", unit="umol", quantity=3)
        vessel = self.vessel("X-1", unit="g", amount="2")
        before = snapshot()
        held = stock_snapshot()

        done = self.client.post(
            item_url(item, "fill"),
            self.fill_post(count="2", vessel=str(vessel.pk), preview="1"),
        )
        box = assert_preview_only(self, done)
        text = box.text()
        self.assertIn("3 → 5", text)
        self.assertIsNotNone(box.find(cls="level-undelivered"))
        self.assertIn(LEVELS["undelivered"], text)
        self.assertIn(MOLAR_MASS_MISSING, text)
        self.assertNotIn("Vorschlag", text)
        self.assertNotIn("2 g →", text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_shown_with_the_form(self) -> None:
        """Scenario: Shown with the form (GET with ``?vessel=`` and
        refused POST)."""
        item = self.item("CH-0012", size="10", unit="umol", quantity=3)
        vessel = self.vessel("CH-0012", unit="g", amount="2")

        shown = self.client.get(
            f"{item_url(item, 'fill')}?vessel={vessel.pk}")
        self.assertEqual(shown.status_code, 200)
        get_box = preview_box(self, page(shown))
        get_text = get_box.text()
        self.assertTrue(has_amount(get_text, "2", "g"))
        self.assertNotIn("2 g →", get_text)
        self.assertNotIn("3 →", get_text)

        before = snapshot()
        held = stock_snapshot()
        refused = self.client.post(
            item_url(item, "fill"),
            self.fill_post(count="0", vessel=str(vessel.pk)),
        )
        self.refused(refused, "count")
        refused_root = page(refused)
        self.assertTrue(errors_at(refused_root, "count"))
        post_box = preview_box(self, refused_root)
        post_text = post_box.text()
        self.assertNotIn("3 →", post_text)
        self.assertNotIn("2 g →", post_text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)


class ItemCorrectionPreviewTests(FormCase):
    """Booking previews for ``/inventory/items/<id>/correct/``."""

    def setUp(self) -> None:
        super().setUp()
        self.batch_a = self.batch("CH-0012", number="KL0412")
        self.stocked = self.item("CH-0012", quantity=6)
        self.with_mean_quarter(self.stocked, 6)
        self.deliver(
            self.stocked, 1, date(2026, 2, 1), batch=self.batch_a)
        set_shares(self.stocked, (self.batch_a, 3), (None, 2))

    def correct_post(self, **over: str) -> dict[str, str]:
        data = {
            "count": "4",
            "batch": "",
            "date": TODAY.isoformat(),
            "note": "",
        }
        data.update(over)
        return data

    def test_count_correction_with_empty_batch(self) -> None:
        """Scenario: Count correction (empty batch choice stands for the
        unknown share, level ``watch``)."""
        before = snapshot()
        held = stock_snapshot()
        done = self.client.post(
            item_url(self.stocked, "correct"),
            self.correct_post(batch="", count="4", preview="1"),
        )
        box = assert_preview_only(self, done)
        text = box.text()
        self.assertIn("2 → 4", text)
        self.assertIn("5 → 7", text)
        self.assertIsNotNone(box.find(cls="level-watch"))
        self.assertIn(LEVELS["watch"], text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_count_correction_for_named_batch(self) -> None:
        """A named batch previews that batch's share and updates the
        resulting level."""
        before = snapshot()
        held = stock_snapshot()
        done = self.client.post(
            item_url(self.stocked, "correct"),
            self.correct_post(
                batch=str(self.batch_a.pk), count="1", preview="1"),
        )
        box = assert_preview_only(self, done)
        text = box.text()
        self.assertIn("3 → 1", text)
        self.assertIn("5 → 3", text)
        self.assertIsNotNone(box.find(cls="level-low"))
        self.assertIn(LEVELS["low"], text)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_shown_on_get_and_after_refusal(self) -> None:
        """The full correction form shows the preview on GET and after a
        refused post."""
        shown = self.client.get(item_url(self.stocked, "correct"))
        self.assertEqual(shown.status_code, 200)
        get_box = preview_box(self, page(shown))
        self.assertIsNotNone(get_box.find(cls="level-low"))
        self.assertIn(LEVELS["low"], get_box.text())

        before = snapshot()
        held = stock_snapshot()
        refused = self.client.post(
            item_url(self.stocked, "correct"),
            self.correct_post(batch="", count="4", note=""),
        )
        self.refused(refused, "note")
        refused_root = page(refused)
        self.assertTrue(errors_at(refused_root, "note"))
        post_box = preview_box(self, refused_root)
        post_text = post_box.text()
        self.assertIn("2 → 4", post_text)
        self.assertIn("5 → 7", post_text)
        self.assertIsNotNone(post_box.find(cls="level-watch"))
        self.assertIn(LEVELS["watch"], post_text)

        bad_count = self.client.post(
            item_url(self.stocked, "correct"),
            self.correct_post(batch="", count="-1", note="x"),
        )
        self.refused(bad_count, "count")
        bad_box = preview_box(self, page(bad_count))
        self.assertNotIn("→", bad_box.text())
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)


class VesselPreviewTests(FormCase):
    """Booking previews for withdrawal, transfer, and vessel
    correction."""

    def setUp(self) -> None:
        super().setUp()
        self.batch_a = self.batch("CH-0012", number="KL0412")
        self.source = make_vessel(
            self.kl, self.batch_a, unit="g", amount="2", flask=True)
        self.cupboard = make_place("Cupboard", label_de="Schrank")
        self.shelf1 = make_place(
            "Shelf 1", self.cupboard, label_de="Fach 1")
        self.shelf2 = make_place(
            "Shelf 2", self.cupboard, label_de="Fach 2")
        self.order = make_order(self.kl, self.cinnamic, stages=1,
                                started=TODAY)
        self.step = self.order.stages.get()

    def withdraw_post(self, **over: str) -> dict[str, str]:
        data = {
            "run": str(run_of(self.step).pk),
            "amount": "0.5",
            "date": TODAY.isoformat(),
        }
        data.update(over)
        return data

    def transfer_post(self, **over: str) -> dict[str, str]:
        data = {
            "amount": "0.5",
            "target": "",
            "location": "",
            "date": TODAY.isoformat(),
            "note": "",
        }
        data.update(over)
        return data

    def correct_post(self, **over: str) -> dict[str, str]:
        data = {
            "amount": "1.8",
            "date": TODAY.isoformat(),
            "note": "",
        }
        data.update(over)
        return data

    def test_nothing_after_for_a_refused_amount(self) -> None:
        """Scenario: Nothing after for a refused amount."""
        url = vessel_url(self.source, "withdraw")
        before = snapshot()
        for amount in ("-1", "0.0000001"):
            with self.subTest(amount=amount):
                done = self.client.post(
                    url, self.withdraw_post(amount=amount, preview="1"))
                box = assert_preview_only(self, done)
                text = box.text()
                self.assertTrue(has_amount(text, "2", "g"))
                self.assertNotIn("→", text)
        self.assertEqual(snapshot(), before)

    def test_a_withdrawal_names_what_it_books(self) -> None:
        """Scenario: A withdrawal names what it books."""
        url = vessel_url(self.source, "withdraw")
        entry = fresh_entry(self.kl)
        target = make_order(self.kl, "Aspirin", stages=1, started=TODAY)
        run = run_of(target.stages.get(), journal_entry=entry,
                     status="in_progress")
        vessel = f"{self.cinnamic.shown_name} · {self.source}"
        without = assert_preview_only(self, self.client.post(
            url, self.withdraw_post(run="", preview="1"))).text()
        self.assertIn(vessel, without)
        self.assertIn("2 g → 1,5 g", without)
        self.assertNotIn(target.number, without)
        named = assert_preview_only(self, self.client.post(
            url, self.withdraw_post(run=str(run.pk), preview="1"))).text()
        self.assertIn(vessel, named)
        self.assertIn(f"{target.number} {target.substance.shown_name} · "
                      f"{run.run_context}", named)
        self.assertIn(str(entry), named)

    def test_withdrawal_too_few_and_valid(self) -> None:
        """Scenario: Withdrawal and vessel correction (withdrawal), plus
        GET and refused POST."""
        url = vessel_url(self.source, "withdraw")
        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        get_box = preview_box(self, page(shown))
        self.assertTrue(has_amount(get_box.text(), "2", "g"))
        self.assertNotIn("→", get_box.text())

        before = snapshot()
        too_few = self.client.post(
            url, self.withdraw_post(amount="3", preview="1"))
        few_text = assert_preview_only(self, too_few).text()
        self.assertTrue(has_amount(few_text, "2", "g"))
        self.assertIn("zu wenig", few_text)
        self.assertNotIn("→", few_text)

        valid = self.client.post(
            url, self.withdraw_post(amount="0.5", preview="1"))
        self.assertIn("2 g → 1,5 g", assert_preview_only(self, valid).text())

        refused = self.client.post(url, self.withdraw_post(amount="3"))
        self.refused(refused, "amount")
        refused_root = page(refused)
        self.assertTrue(errors_at(refused_root, "amount"))
        refused_text = preview_box(self, refused_root).text()
        self.assertIn("zu wenig", refused_text)
        self.assertNotIn("→", refused_text)
        self.assertEqual(snapshot(), before)

    def test_a_closed_flask_previews_no_correction(self) -> None:
        """A closed order's flask, which takes no booking, previews its
        amount alone."""
        from inventory.bookings import close_flasks
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        Order.objects.filter(pk=order.pk).update(ended=past(1))
        close_flasks(self.kl, Order.objects.get(pk=order.pk), "ended", None)
        done = self.client.post(
            vessel_url(flask, "correct"),
            self.correct_post(amount="1", preview="1"))
        self.assertNotIn("→", assert_preview_only(self, done).text())

    def test_an_unrepresentable_amount_previews_nothing_after(
            self) -> None:
        """An amount too large to round leaves the value after out, and
        a correction refused for its note still shows the form."""
        for kind, data in (
                ("correct", self.correct_post(amount="1e100")),
                ("withdraw", self.withdraw_post(amount="1e100"))):
            with self.subTest(kind=kind):
                url = vessel_url(self.source, kind)
                done = self.client.post(url, {**data, "preview": "1"})
                self.assertNotIn(
                    "→", assert_preview_only(self, done).text())
        refused = self.client.post(
            vessel_url(self.source, "correct"),
            self.correct_post(amount="1e100", note=""))
        self.refused(refused, "note")


    def test_a_small_correction_keeps_its_sign(self) -> None:
        """A difference below the shown places keeps its sign and
        size."""
        done = self.client.post(
            vessel_url(self.source, "correct"),
            self.correct_post(amount="1.9999", preview="1"))
        self.assertIn("(−0,0001 g)", assert_preview_only(self, done).text())

    def test_vessel_correction(self) -> None:
        """Scenario: Withdrawal and vessel correction (vessel
        correction), plus GET and refused POST."""
        url = vessel_url(self.source, "correct")
        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        get_box = preview_box(self, page(shown))
        self.assertTrue(has_amount(get_box.text(), "2", "g"))

        before = snapshot()
        done = self.client.post(
            url, self.correct_post(amount="1.8", preview="1"))
        text = assert_preview_only(self, done).text()
        self.assertIn("2 g → 1,8 g (−0,2 g)", text)

        refused = self.client.post(
            url, self.correct_post(amount="1.8", note=""))
        self.refused(refused, "note")
        refused_root = page(refused)
        self.assertTrue(errors_at(refused_root, "note"))
        self.assertIn(
            "2 g → 1,8 g (−0,2 g)",
            preview_box(self, refused_root).text(),
        )
        self.assertEqual(snapshot(), before)

    def test_transfer_into_stored_vessel_and_new_one(self) -> None:
        """Scenario: Transfer into a stored vessel and a new one, plus
        GET and refused POST."""
        target = make_vessel(
            self.kl, self.batch_a, unit="mg", amount="100",
            location=self.shelf1)
        url = vessel_url(self.source, "transfer")

        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        get_box = preview_box(self, page(shown))
        self.assertTrue(has_amount(get_box.text(), "2", "g"))
        self.assertNotIn("→", get_box.text())

        before = snapshot()
        to_stored = self.client.post(
            url, self.transfer_post(
                amount="0.5", target=str(target.pk), preview="1"),
        )
        stored_text = assert_preview_only(self, to_stored).text()
        self.assertIn("2 g → 1,5 g", stored_text)
        self.assertIn("100 mg → 600 mg", stored_text)

        to_new = self.client.post(
            url, self.transfer_post(
                amount="0.5", location=str(self.shelf2.pk), preview="1"),
        )
        new_text = assert_preview_only(self, to_new).text()
        self.assertIn("2 g → 1,5 g", new_text)
        self.assertIn("Neues Gefäß", new_text)
        self.assertIn("Schrank › Fach 2", new_text)
        self.assertTrue(has_amount(new_text, "0,5", "g"))

        both = self.client.post(
            url, self.transfer_post(
                amount="0.5", target=str(target.pk),
                location=str(self.shelf2.pk), preview="1"),
        )
        both_text = assert_preview_only(self, both).text()
        self.assertIn("2 g → 1,5 g", both_text)
        self.assertNotIn("100 mg", both_text)
        self.assertNotIn("Neues Gefäß", both_text)
        self.assertNotIn("Ort fehlt", both_text)
        self.assertNotIn("Schrank › Fach 2", both_text)

        too_few = self.client.post(
            url, self.transfer_post(
                amount="3", target=str(target.pk), preview="1"),
        )
        few_text = assert_preview_only(self, too_few).text()
        self.assertTrue(has_amount(few_text, "2", "g"))
        self.assertIn("zu wenig", few_text)
        self.assertTrue(has_amount(few_text, "100", "mg"))
        self.assertNotIn("→", few_text)

        refused = self.client.post(
            url, self.transfer_post(
                amount="0.5", target=str(target.pk),
                location=str(self.shelf2.pk)),
        )
        self.refused(refused, "location")
        refused_root = page(refused)
        self.assertTrue(errors_at(refused_root, "location"))
        refused_text = preview_box(self, refused_root).text()
        self.assertIn("2 g → 1,5 g", refused_text)
        self.assertNotIn("100 mg", refused_text)
        self.assertNotIn("Neues Gefäß", refused_text)
        self.assertNotIn("Ort fehlt", refused_text)
        self.assertEqual(snapshot(), before)

    def test_transfer_preview_before_a_location_is_chosen(self) -> None:
        url = vessel_url(self.source, "transfer")
        for request in ("get", "preview"):
            with self.subTest(request=request):
                if request == "get":
                    shown = self.client.get(url)
                    self.assertEqual(shown.status_code, 200)
                    box = preview_box(self, page(shown))
                else:
                    shown = self.client.post(
                        url, self.transfer_post(preview="1"))
                    box = assert_preview_only(self, shown)
                lines = box.find_all(cls="booking-preview-line")
                self.assertEqual(len(lines), 2)
                self.assertTrue(has_amount(lines[0].text(), "2", "g"))
                if request == "preview":
                    self.assertIn("2 g → 1,5 g", lines[0].text())
                self.assertEqual(lines[1].find("dt").text(), "Neues Gefäß")
                self.assertEqual(lines[1].find("dd").text(), "Ort fehlt")

    def test_transfer_preview_omits_the_hint_for_invalid_destinations(
            self) -> None:
        url = vessel_url(self.source, "transfer")
        for field, value in (("target", str(self.source.pk)),
                             ("location", "missing-place")):
            with self.subTest(field=field):
                shown = self.client.post(
                    url, self.transfer_post(preview="1", **{field: value}))
                box = assert_preview_only(self, shown)
                lines = box.find_all(cls="booking-preview-line")
                self.assertEqual(len(lines), 1)
                self.assertIn("2 g → 1,5 g", lines[0].text())
                self.assertNotIn("Ort fehlt", box.text())

    def test_transfer_without_molar_mass(self) -> None:
        """A transfer across kinds without a molar mass shows the
        booking's refusal message on the target."""
        plain_batch = self.batch("X-1", number="XN1")
        source = make_vessel(
            self.kl, plain_batch, unit="g", amount="2", flask=True)
        target = make_vessel(
            self.kl, plain_batch, unit="umol", amount="100",
            location=self.shelf1)
        before = snapshot()
        done = self.client.post(
            vessel_url(source, "transfer"),
            self.transfer_post(
                amount="0.5", target=str(target.pk), preview="1"),
        )
        text = assert_preview_only(self, done).text()
        self.assertIn("2 g → 1,5 g", text)
        self.assertTrue(has_amount(text, "100", "µmol"))
        self.assertNotIn("100 µmol →", text)
        self.assertIn(TRANSFER_MOLAR_MASS_MISSING, text)
        self.assertEqual(snapshot(), before)


class DialogPreviewTests(FormCase):
    """Dialog requests (``HX-Request``) on all five previewed forms."""

    def test_preview_post_in_dialog_has_no_hx_trigger(self) -> None:
        """A dialog GET shows ``#booking-preview`` and a ``preview=1``
        POST with ``HX-Request`` answers the preview alone with no
        ``HX-Trigger``."""
        item = self.item("CH-0012", size="10", unit="umol", quantity=3)
        batch = self.batch("CH-0012", number="KL0412")
        vessel = make_vessel(
            self.kl, batch, unit="g", amount="2", flask=True)
        order = make_order(self.kl, self.cinnamic, stages=1, started=TODAY)
        step = order.stages.get()
        today = TODAY.isoformat()

        cases = [
            (
                item_url(item, "fill"),
                {
                    "count": "1",
                    "date": today,
                    "vessel": str(vessel.pk),
                    "amount": "",
                    "note": "",
                },
            ),
            (
                item_url(item, "correct"),
                {
                    "count": "4",
                    "batch": "",
                    "date": today,
                    "note": "",
                },
            ),
            (
                vessel_url(vessel, "withdraw"),
                {
                    "run": str(run_of(step).pk),
                    "amount": "0.5",
                    "date": today,
                },
            ),
            (
                vessel_url(vessel, "transfer"),
                {
                    "amount": "0.5",
                    "target": "",
                    "location": "",
                    "date": today,
                    "note": "",
                },
            ),
            (
                vessel_url(vessel, "correct"),
                {
                    "amount": "1.8",
                    "date": today,
                    "note": "",
                },
            ),
            (
                vessel_url(vessel, "dispose"),
                {
                    "amount": "0.5",
                    "date": today,
                    "note": "",
                },
            ),
        ]
        before = snapshot()
        held = stock_snapshot()
        for url, payload in cases:
            with self.subTest(url=url):
                dialog_get = self.client.get(url, **HTMX)
                self.assertEqual(dialog_get.status_code, 200)
                preview_box(self, page(dialog_get))

                response = self.client.post(
                    url, {**payload, "preview": "1"}, **HTMX)
                self.assertNotIn("HX-Trigger", response)
                assert_preview_only(self, response)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)
