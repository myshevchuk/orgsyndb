"""Tests of the closing guard on orders: ``flask_rests``,
``confirmation``, ``close_flasks``, ``FlaskRestRefused``, the ``end`` and
``fail`` actions, ``/fail/confirm/``, the order edit form and the admin
(task-tracker: Order record, Order actions, Order forms, Orders in the
admin)."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.test import override_settings

from inventory.bookings import (confirmation, correct_vessel, flask_rests,
                                record_batch, transfer)
from inventory.models import Batch, VesselMovement
from orgsyndb_web.lab_settings import set_setting
from tasks.models import Order, State

from . import (berlin, frozen, make_batch, make_order,
               make_place, make_vessel, order_url, page, past, run_of,
               sent_messages, substance_for)
from .inventory_support import TODAY, InventoryCase, fresh, has_amount
from .order_support import OrderCase, make_product_batch
from .test_form_dialogs import HTMX
from .test_inventory_vessel_forms import newest
from .test_order_cancel import post_order_confirmation_with_lock_check
from .test_order_start import AdminBase


def confirm_value(response: Any) -> str:
    """Return the ``confirm_flasks`` hidden field's value from RESPONSE."""
    field = page(response).find("input", name="confirm_flasks")
    assert field is not None, "no confirm_flasks hidden field found"
    assert field.get("type") == "hidden"
    return field.get("value") or ""


class ClosingServiceTests(InventoryCase):
    """Service-level tests of ``flask_rests``, ``confirmation`` and
    ``close_flasks``."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "CH-0012", stages=2, started=past(1))
        self.step1 = self.order.stages.get(position=1)
        self.step2 = self.order.stages.get(position=2)

    def test_flask_rests_lists_open_flasks_of_the_order_alone(self) -> None:
        from inventory.bookings import flask_rests

        self.assertEqual(flask_rests(self.order), [])
        flask1 = make_product_batch(
            self.order, "2", "g", flask=True, number="K-1").vessels.get()
        stored = make_vessel(
            self.kl, flask1.batch, unit="g", amount="1",
            location=make_place("Shelf"))
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            number="K-INT", run=run_of(self.step1), yield_amount="300",
            yield_unit="mg")
        flask2 = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        empty_batch = make_batch(
            self.kl, substance=substance_for("Probe"), number="K-EMPTY",
            run=run_of(self.step1), yield_amount="100", yield_unit="mg")
        empty_flask = make_vessel(
            self.kl, empty_batch, unit="mg", amount="100", flask=True)
        correct_vessel(self.kl, empty_flask, amount=Decimal("0"), note="leer")

        other = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        make_product_batch(other, "2", "g", flask=True, number="K-OTHER")

        rests = flask_rests(self.order)
        self.assertEqual(len(rests), 2)
        self.assertEqual(fresh(stored).amount, Decimal("1000"))

    def test_ending_classifies_rests_by_setting_and_boundary(self) -> None:
        from inventory.bookings import FlaskRestRefused, close_flasks

        flask = make_product_batch(
            self.order, "2", "g", flask=True, number="K-END").vessels.get()
        # Exactly 5 % of 2 g is 100 mg: small rest.
        transfer(self.kl, flask, amount=Decimal("1.9"),
                 location=make_place("Shelf"))
        booked = close_flasks(self.kl, self.order, State.ENDED, None)
        self.assertEqual(len(booked), 1)
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("100")))

        # Lowering flask_remainder_percent to 2.5 % makes 51 mg of 2 g large.
        set_setting("flask_remainder_percent", "2.5", user=self.kl)
        second = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        flask2 = make_product_batch(
            second, "2", "g", flask=True, number="K-2").vessels.get()
        correct_vessel(self.kl, flask2, amount=Decimal("0.051"),
                       note="nachgewogen")
        with self.assertRaises(FlaskRestRefused) as caught:
            close_flasks(self.kl, second, State.ENDED, None)
        self.assertIsInstance(caught.exception, ValidationError)
        self.assertIn(str(flask2), " ".join(caught.exception.messages))
        self.assertEqual(fresh(flask2).amount, Decimal("51"))

        correct_vessel(self.kl, flask2, amount=Decimal("0.05"),
                       note="genau 2.5%")
        close_flasks(self.kl, second, State.ENDED, None)
        self.assertEqual(fresh(flask2).amount, 0)

    def test_a_large_rest_refuses_all_flasks_atomically_and_names_each(
            self) -> None:
        from inventory.bookings import FlaskRestRefused, close_flasks

        small = make_product_batch(
            self.order, "1", "g", flask=True, number="K-SMALL").vessels.get()
        correct_vessel(self.kl, small, amount=Decimal("0.04"), note="Rest")
        large_a = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            number="K-LARGE-A", run=run_of(self.step1), yield_amount="300",
            yield_unit="mg")
        flask_a = make_vessel(
            self.kl, large_a, unit="mg", amount="300", flask=True)
        large_b = make_batch(
            self.kl, substance=substance_for("Probe"),
            number="K-LARGE-B", run=run_of(self.step1), yield_amount="500",
            yield_unit="mg")
        flask_b = make_vessel(
            self.kl, large_b, unit="mg", amount="200", flask=True)

        with self.assertRaises(FlaskRestRefused) as caught:
            close_flasks(self.kl, self.order, State.ENDED, None)
        message = " ".join(caught.exception.messages)
        self.assertIn(str(flask_a), message)
        self.assertIn(str(flask_b), message)
        self.assertNotIn(str(small), message)
        self.assertEqual(fresh(small).amount, Decimal("40"))
        self.assertEqual(fresh(flask_a).amount, Decimal("300"))
        self.assertEqual(fresh(flask_b).amount, Decimal("200"))

    def test_a_corrected_flask_keeps_its_opening_share(self) -> None:
        """Scenario: A corrected flask keeps its opening share (service)."""
        from inventory.bookings import FlaskRestRefused, close_flasks

        batch = make_product_batch(
            self.order, "1000", "mg", flask=True, number="K-CORR")
        flask = batch.vessels.get()
        correct_vessel(self.kl, flask, amount=Decimal("40"),
                       note="nachgewogen")
        Batch.objects.filter(pk=batch.pk).update(yield_amount=Decimal("500"))

        booked = close_flasks(self.kl, self.order, State.ENDED, None)
        self.assertEqual(len(booked), 1)
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("40")))

        # Increasing yield later does not turn a large rest against opening
        # into a small one.
        other = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        batch2 = make_product_batch(
            other, "1000", "mg", flask=True, number="K-CORR-2")
        flask2 = batch2.vessels.get()
        correct_vessel(self.kl, flask2, amount=Decimal("80"),
                       note="nachgewogen")
        Batch.objects.filter(pk=batch2.pk).update(
            yield_amount=Decimal("2000"))
        with self.assertRaises(FlaskRestRefused):
            close_flasks(self.kl, other, State.ENDED, None)
        self.assertEqual(fresh(flask2).amount, Decimal("80"))

    def test_setting_share_zero_makes_every_non_zero_rest_large(self) -> None:
        from inventory.bookings import FlaskRestRefused, close_flasks

        set_setting("flask_remainder_percent", "0", user=self.kl)
        flask = make_product_batch(
            self.order, "2", "g", flask=True, number="K-ZERO").vessels.get()
        correct_vessel(self.kl, flask, amount=Decimal("0.001"), note="Spur")
        with self.assertRaises(FlaskRestRefused):
            close_flasks(self.kl, self.order, State.ENDED, None)
        self.assertEqual(fresh(flask).amount, Decimal("1"))

        correct_vessel(self.kl, flask, amount=Decimal("0"), note="leer")
        self.assertEqual(close_flasks(self.kl, self.order, State.ENDED, None),
                         [])

    def test_fail_and_cancel_refuse_without_confirmation_and_dispose_confirmed(
            self) -> None:
        from inventory.bookings import (FlaskRestRefused, close_flasks,
                                        confirmation, flask_rests)

        for state, expected_note in (
                (State.FAILED, f"Auftrag {self.order.number} fehlgeschlagen"),
                (State.CANCELLED, f"Auftrag {self.order.number} verworfen")):
            with self.subTest(state=state):
                order = make_order(self.kl, "CH-0012", stages=1,
                                   started=past(1))
                batch = make_batch(
                    self.kl, substance=substance_for("Acetophenone"),
                    run=run_of(order.stages.get()), yield_amount="300",
                    yield_unit="mg")
                # Even a small rest (10 mg of 300 mg) requires confirmation.
                flask = make_vessel(
                    self.kl, batch, unit="mg", amount="300", flask=True)
                correct_vessel(self.kl, flask, amount=Decimal("10"),
                               note="Rest")

                with self.assertRaises(FlaskRestRefused) as caught:
                    close_flasks(self.kl, order, state, None)
                self.assertIn(str(flask), " ".join(caught.exception.messages))
                self.assertEqual(fresh(flask).amount, Decimal("10"))

                rests = flask_rests(order)
                token = confirmation(order, state, rests)
                booked = close_flasks(self.kl, order, state, token)
                self.assertEqual(len(booked), 1)
                self.assertEqual(fresh(flask).amount, 0)
                latest = newest(flask)
                self.assertEqual(
                    (latest.kind, latest.amount, latest.date, latest.note),
                    ("disposal", Decimal("10"), TODAY,
                     expected_note.replace(self.order.number, order.number)),
                )

    def test_stale_wrong_order_or_wrong_state_confirmation_is_refused(
            self) -> None:
        from inventory.bookings import (FlaskRestRefused, close_flasks,
                                        confirmation, flask_rests)

        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(self.step1), yield_amount="300", yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        rests = flask_rests(self.order)
        fail_token = confirmation(self.order, State.FAILED, rests)
        cancel_token = confirmation(self.order, State.CANCELLED, rests)
        self.assertNotEqual(fail_token, cancel_token)

        other = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        other_token = confirmation(other, State.FAILED, rests)
        self.assertNotEqual(other_token, fail_token)

        for bad in (cancel_token, other_token, ""):
            with self.subTest(bad=bad), self.assertRaises(FlaskRestRefused):
                close_flasks(self.kl, self.order, State.FAILED, bad)
        self.assertEqual(fresh(flask).amount, Decimal("300"))

        transfer(self.kl, flask, amount=Decimal("100"),
                 location=make_place("Shelf"))
        with self.assertRaises(FlaskRestRefused):
            close_flasks(self.kl, self.order, State.FAILED, fail_token)
        self.assertEqual(fresh(flask).amount, Decimal("200"))

    def test_confirmation_when_no_rest_is_left_is_not_needed(self) -> None:
        from inventory.bookings import close_flasks

        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(self.step1), yield_amount="300", yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        correct_vessel(self.kl, flask, amount=Decimal("0"), note="leer")
        self.assertEqual(
            close_flasks(self.kl, self.order, State.FAILED, None), [])
        self.assertEqual(
            close_flasks(self.kl, self.order, State.CANCELLED, "stale"), [])


class OrderActionGuardTests(OrderCase):
    """View tests of the ``end`` and ``fail`` actions and
    ``/orders/<number>/fail/confirm/``."""

    def running(self, **fields: Any) -> Order:
        return make_order(self.kl, "CH-0012", started=past(1), stages=2,
                          **fields)

    def act(self, order: Order, action: str) -> Any:
        with frozen(berlin(2026, 11, 4)):
            return self.client.post(order_url(order, action))

    def test_ending_writes_off_a_small_rest(self) -> None:
        """Scenario: Ending writes off a small rest."""
        order = self.running()
        batch = make_product_batch(order, "2", "g", flask=True)
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        stored = batch.vessels.get(flask=False)

        done = self.act(order, "end")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "ended")
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual((latest.kind, latest.amount),
                         ("remainder", Decimal("50")))
        self.assertEqual(fresh(stored).amount, Decimal("1950"))

    def test_a_large_rest_blocks_ending_until_disposed(self) -> None:
        """Scenario: A large rest blocks ending."""
        order = self.running()
        batch = make_product_batch(order, "2", "g", flask=True,
                                   number="KL0412")
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.5"),
                 location=make_place("Shelf"))

        refused = self.act(order, "end")
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("500"))
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertIn(str(flask), msgs[0].message)
        self.assertTrue(has_amount(msgs[0].message, "0,5", "g"),
                        msgs[0].message)

        with frozen(berlin(2026, 11, 4)):
            self.client.post(f"/inventory/vessels/{flask.pk}/dispose/", {
                "amount": "0.45",
                "date": "2026-11-04",
                "note": "Verlust beim Umfüllen",
            })
        ended = self.act(order, "end")
        order.refresh_from_db()
        self.assertEqual(order.state, "ended")
        self.assertEqual(fresh(flask).amount, 0)
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("50")))
        text = " ".join(m.message for m in sent_messages(ended))
        self.assertTrue(has_amount(text, "0,05", "g"), text)

    def test_a_corrected_flask_keeps_its_opening_share_on_end_action(
            self) -> None:
        """Scenario: A corrected flask keeps its opening share (action)."""
        order = self.running()
        batch = make_product_batch(order, "1000", "mg", flask=True)
        flask = batch.vessels.get()
        correct_vessel(self.kl, flask, amount=Decimal("40"),
                       note="nachgewogen")
        Batch.objects.filter(pk=batch.pk).update(yield_amount=Decimal("500"))

        self.act(order, "end")
        order.refresh_from_db()
        self.assertEqual(order.state, "ended")
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("40")))

    def test_order_page_links_to_failure_confirmation(
            self) -> None:
        order = self.running()
        for has_flask in (False, True):
            if has_flask:
                inter = make_batch(
                    self.kl, substance=substance_for("Acetophenone"),
                    run=run_of(order.stages.get(position=1)),
                    yield_amount="300", yield_unit="mg")
                make_vessel(self.kl, inter, unit="mg", amount="300",
                            flask=True)
            with self.subTest(has_flask=has_flask):
                page_root = page(self.client.get(order_url(order)))
                self.assertIsNone(
                    page_root.find("form", action=order_url(order, "fail")))
                link = page_root.find(
                    "a", href=order_url(order, "fail/confirm"))
                self.assertIsNotNone(link)
                self.assertEqual(link.text(), "Fehlgeschlagen")
                self.assertIn("data-dialog", link.attrs)

    def test_failing_disposes_after_a_confirmation(self) -> None:
        """Scenario: Failing disposes after a confirmation."""
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        refused = self.act(order, "fail")
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("300"))
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertIn(str(flask), msgs[0].message)
        self.assertTrue(has_amount(msgs[0].message, "300", "mg"),
                        msgs[0].message)

        url = order_url(order, "fail/confirm")
        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIn(
            f"Auftrag {order.number} als fehlgeschlagen markieren?",
            root.text())
        self.assertIn(str(flask), root.text())
        self.assertTrue(has_amount(root.text(), "300", "mg"), root.text())
        button = root.find("form", cls="lab-form").find(
            "button", type="submit")
        self.assertIsNotNone(button)
        self.assertEqual(button.text(),
                         "Entsorgen und als fehlgeschlagen markieren")
        token = confirm_value(shown)

        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(url, {"confirm_flasks": token})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.failed, order.ended),
                         ("failed", True, TODAY))
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual(
            (latest.kind, latest.amount, latest.date, latest.note),
            ("disposal", Decimal("300"), TODAY,
             f"Auftrag {order.number} fehlgeschlagen"),
        )
        text = " ".join(m.message for m in sent_messages(done))
        self.assertTrue(has_amount(text, "300", "mg"), text)

    def test_fail_confirm_dialog_post_and_english_button(self) -> None:
        order = self.running()
        url = order_url(order, "fail/confirm")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        empty_en = page(self.client.get(url, **HTMX))
        self.assertIn(f"Mark order {order.number} failed?", empty_en.text())
        self.assertEqual(empty_en.find("button", type="submit").text(),
                         "Mark failed")

        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="100",
            yield_unit="mg")
        make_vessel(self.kl, inter, unit="mg", amount="100", flask=True)

        shown_en = self.client.get(url, **HTMX)
        self.assertEqual(shown_en.status_code, 200)
        root_en = page(shown_en)
        self.assertIsNone(root_en.find("html"))
        self.assertIn(f"Mark order {order.number} failed?", root_en.text())
        self.assertEqual(root_en.find("button", type="submit").text(),
                         "Dispose and mark failed")
        token = confirm_value(shown_en)

        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(url, {"confirm_flasks": token}, **HTMX)
        self.assertEqual(done.status_code, 204)
        self.assertIn("lab-saved", done.headers.get("HX-Trigger", ""))
        order.refresh_from_db()
        self.assertEqual(order.state, "failed")

    def test_a_stale_confirmation_on_fail_dialog(self) -> None:
        """Scenario: A stale confirmation."""
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        url = order_url(order, "fail/confirm")
        stale = confirm_value(self.client.get(url))

        transfer(self.kl, flask, amount=Decimal("100"),
                 location=make_place("Shelf"))

        for post_data in ({"confirm_flasks": stale}, {}):
            with self.subTest(post_data=post_data):
                re_shown = post_order_confirmation_with_lock_check(
                    self, order, url, post_data)
                self.assertEqual(re_shown.status_code, 200)
                text = page(re_shown).text()
                self.assertIn(str(flask), text)
                self.assertTrue(has_amount(text, "200", "mg"), text)
                fresh_token = confirm_value(re_shown)
                self.assertNotEqual(fresh_token, stale)
                order.refresh_from_db()
                self.assertEqual(order.state, "running")
                self.assertEqual(fresh(flask).amount, Decimal("200"))

        transfer(self.kl, flask, amount=Decimal("200"),
                 location=make_place("Shelf"))
        done = self.act(order, "fail")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "failed")
        self.assertFalse(
            VesselMovement.objects.filter(
                vessel=flask, kind="disposal").exists())

    def test_fail_confirm_post_when_no_rest_is_left(self) -> None:
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        url = order_url(order, "fail/confirm")
        stale = confirm_value(self.client.get(url))
        transfer(self.kl, flask, amount=Decimal("300"),
                 location=make_place("Shelf"))

        for post_data in ({"confirm_flasks": stale}, {}):
            with self.subTest(post_data=post_data):
                re_shown = self.client.post(url, post_data)
                self.assertEqual(re_shown.status_code, 200)
                root = page(re_shown)
                self.assertIsNone(root.find(cls="lab-warning"))
                self.assertEqual(
                    root.find("form", cls="lab-form").find(
                        "button", type="submit").text(),
                    "Als fehlgeschlagen markieren")
                fresh_token = confirm_value(re_shown)
                self.assertNotEqual(fresh_token, stale)
                order.refresh_from_db()
                self.assertEqual(order.state, "running")

        done = self.client.post(url, {"confirm_flasks": fresh_token})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "failed")
        self.assertFalse(
            VesselMovement.objects.filter(
                vessel=flask, kind="disposal").exists())

    def test_fail_confirm_checks_under_order_lock_even_when_empty(
            self) -> None:
        """Task 1.6: missing or stale confirmation is refused under the
        order lock even when no flask holds anything."""
        order = self.running()
        other = self.running()
        url = order_url(order, "fail/confirm")
        expected = confirm_value(self.client.get(url))
        wrong_state = confirmation(order, State.CANCELLED, flask_rests(order))
        other_order = confirmation(other, State.FAILED, flask_rests(other))
        for payload in ({}, {"confirm_flasks": ""},
                        {"confirm_flasks": wrong_state},
                        {"confirm_flasks": other_order}):
            with self.subTest(payload=payload):
                res = post_order_confirmation_with_lock_check(
                    self, order, url, payload)
                self.assertEqual(res.status_code, 200)
                self.assertEqual(confirm_value(res), expected)
                order.refresh_from_db()
                self.assertEqual(order.state, "running")

    def test_fail_confirm_on_order_where_fail_does_not_apply_and_auth(
            self) -> None:
        planned = make_order(self.kl, "CH-0012", stages=1)
        with_product = self.running()
        make_product_batch(with_product, "1", "g", flask=True)
        ended = make_order(self.kl, "CH-0012", started=past(1), ended=past(2))

        for order in (planned, with_product, ended):
            url = order_url(order, "fail/confirm")
            for response in (self.client.get(url), self.client.post(url, {})):
                with self.subTest(order=order.number, method=response.request[
                        "REQUEST_METHOD"]):
                    self.assertEqual(response.status_code, 200)
                    root = page(response)
                    form = root.find("form", cls="lab-form")
                    self.assertIsNone(
                        form and form.find("button", type="submit"))
                    self.assertIn("kann fehlschlagen", root.text())
                    self.assertNotIn("confirm_flasks",
                                     response.content.decode())

        self.client.logout()
        anon = self.client.get(order_url(self.running(), "fail/confirm"))
        self.assertEqual(anon.status_code, 302)
        self.assertIn("/accounts/login/", anon["Location"])

        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.get("/orders/P-99999/fail/confirm/").status_code,
            404)


class OrderFormGuardTests(OrderCase):
    """The order edit form holds no closing fields and ignores them if
    posted."""

    def running(self, **fields: Any) -> Order:
        return make_order(self.kl, "CH-0012", started=past(1), stages=2,
                          **fields)

    def test_edit_form_ignores_posted_closing_fields_and_keeps_flasks(
            self) -> None:
        from . import edit_data
        order = self.running()
        make_product_batch(order, "2", "g", flask=True)
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        token = confirmation(order, State.CANCELLED, flask_rests(order))
        done = self.client.post(order_url(order, "edit"), edit_data(
            order, ended="2025-03-04", cancelled="on", failed="on",
            confirm_flasks=token, note="Nur Notiz"))
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.ended, order.cancelled,
                          order.failed, order.note),
                         ("running", None, False, False, "Nur Notiz"))
        self.assertEqual(fresh(flask).amount, Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)


class AdminGuardTests(AdminBase):
    """Tests of the closing guard in the Django admin."""

    def running(self, substance: str = "CH-0012") -> Order:
        return make_order(self.kl, substance, started=past(1), stages=2)

    def post(self, order: Order, **over: Any) -> Any:
        response = self.change_page(order)
        return self.client.post(
            f"/admin/tasks/order/{order.pk}/change/",
            self.posted(response, **over))

    def test_ending_through_the_admin(self) -> None:
        """Scenario: Ending through the admin."""
        order = self.running("CH-0012")
        batch = record_batch(
            self.kl, substance=order.substance, number="KL0412",
            run=run_of(order.stages.get(position=2)),
            amount=Decimal("2"), unit="g")
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()

        done = self.post(order, ended=yesterday)
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.state, "ended")
        self.assertEqual(list(order.stages.values_list("status", "done_on")),
                         [("done", date.fromisoformat(yesterday))] * 2)
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date),
                         ("remainder", Decimal("50"),
                          timezone.localdate()))

    def test_admin_end_cannot_precede_a_completed_stage(self) -> None:
        order = make_order(self.kl, "CH-0012", started=past(1), stages=2,
                           done=1, done_on=past(5))
        flask = make_product_batch(order, "2", "g", flask=True).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        refused = self.post(order, ended=past(4).isoformat())
        self.assertEqual(refused.status_code, 200)
        self.assertIn("ended", refused.context["adminform"].form.errors)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        self.assertEqual(order.stages.get(position=1).done_on, past(5))
        self.assertEqual(order.stages.get(position=2).status, "open")
        self.assertEqual(fresh(flask).amount, Decimal("50"))

    def test_the_admin_refuses_a_large_rest_on_ending(self) -> None:
        order = self.running("CH-0012")
        flask = make_product_batch(
            order, "2", "g", flask=True).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.5"),
                 location=make_place("Shelf"))

        done = self.post(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        form = done.context["adminform"].form
        self.assertTrue(form.errors)
        all_errors = " ".join(
            msg for msgs in form.errors.values() for msg in msgs)
        self.assertIn(str(flask), all_errors)
        self.assertTrue(has_amount(all_errors, "0,5", "g"), all_errors)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("500"))

    def test_the_admin_refuses_a_rest_on_failing(self) -> None:
        """Scenario: The admin refuses a rest on failing."""
        order = self.running("Aspirin")
        inter = make_batch(
            self.kl, substance=substance_for("4-Acetylbiphenyl"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="10", flask=True)

        done = self.post(order, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 200)
        form = done.context["adminform"].form
        self.assertTrue(form.errors)
        all_errors = " ".join(
            msg for msgs in form.errors.values() for msg in msgs)
        self.assertIn(str(flask), all_errors)
        self.assertTrue(has_amount(all_errors, "10", "mg"), all_errors)
        self.assertIn("Entsorgen", all_errors)
        self.assertNotIn("Confirm", all_errors)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("10"))

    def test_the_admin_refuses_a_rest_on_cancelling_and_allows_empty(
            self) -> None:
        order = self.running("Aspirin")
        inter = make_batch(
            self.kl, substance=substance_for("4-Acetylbiphenyl"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="10", flask=True)

        refused = self.post(order, cancelled="on")
        self.assertEqual(refused.status_code, 200)
        self.assertTrue(refused.context["adminform"].form.errors)
        self.assertEqual(fresh(flask).amount, Decimal("10"))

        correct_vessel(self.kl, flask, amount=Decimal("0"), note="leer")
        done = self.post(order, cancelled="on")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.state, "cancelled")

    def test_the_admin_still_edits_and_clears_dates_and_flags(self) -> None:
        """Requirement: Orders in the admin (the admin may set, correct
        or clear the dates and flags of an order)."""
        planned = make_order(self.kl, "Aspirin")
        self.assertEqual(
            self.post(planned, started="2025-03-01").status_code, 302)
        planned.refresh_from_db()
        self.assertEqual((planned.state, planned.started),
                         ("running", date(2025, 3, 1)))

        self.assertEqual(
            self.post(planned, ended="2025-03-04", failed="on").status_code,
            302)
        planned.refresh_from_db()
        self.assertEqual((planned.state, planned.ended),
                         ("failed", date(2025, 3, 4)))

        self.assertEqual(
            self.post(planned, ended="", failed="").status_code, 302)
        planned.refresh_from_db()
        self.assertEqual((planned.state, planned.failed, planned.ended),
                         ("running", False, None))

        self.assertEqual(self.post(planned, cancelled="on").status_code, 302)
        planned.refresh_from_db()
        self.assertEqual(planned.state, "cancelled")

        self.assertEqual(
            self.post(planned, cancelled="", started="").status_code, 302)
        planned.refresh_from_db()
        self.assertEqual((planned.state, planned.cancelled, planned.started),
                         ("planned", False, None))
