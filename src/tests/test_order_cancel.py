"""Tests of the ``cancel`` action and ``/orders/<number>/cancel/confirm/``
(task-tracker: Order record, Order actions)."""

from decimal import Decimal
from typing import Any
from unittest import mock

from django.contrib import messages
from django.db.models import QuerySet
from django.test import override_settings

from inventory import bookings
from inventory.bookings import (confirmation, correct_vessel, flask_rests,
                                transfer)
from inventory.models import VesselMovement
from tasks.models import Order, State

from . import (berlin, forget_messages, frozen, make_batch, make_order,
               make_place, make_vessel, order_url, page, past, run_of,
               sent_messages, substance_for)
from .inventory_support import TODAY, fresh, has_amount
from .order_support import OrderCase, make_product_batch
from .test_form_dialogs import HTMX
from .test_inventory_vessel_forms import newest


def confirm_value(response: Any) -> str:
    """Return the ``confirm_flasks`` hidden field's value from RESPONSE."""
    field = page(response).find("input", name="confirm_flasks")
    assert field is not None, "no confirm_flasks hidden field found"
    assert field.get("type") == "hidden"
    return field.get("value") or ""


def post_order_confirmation_with_lock_check(
        case: OrderCase, order: Order, url: str,
        payload: dict[str, str]) -> Any:
    """Post a confirmation and check when its locked order is read."""
    events: list[str] = []
    get = QuerySet.get

    def get_row(queryset: QuerySet, *args: Any, **kwargs: Any) -> Any:
        row = get(queryset, *args, **kwargs)
        if (queryset.model is Order and queryset.query.select_for_update
                and row.pk == order.pk):
            events.append("locked order read")
        return row

    def read_rests(current: Order) -> list[bookings.Rest]:
        events.append("flask snapshot")
        return flask_rests(current)

    def comparison_token(current: Order, state: str,
                         rests: list[bookings.Rest]) -> str:
        events.append("confirmation check")
        return confirmation(current, state, rests)

    with (
        mock.patch.object(QuerySet, "get", autospec=True, side_effect=get_row),
        mock.patch.object(bookings.flasks, "flask_rests",
                          side_effect=read_rests),
        mock.patch.object(bookings.flasks, "confirmation",
                          side_effect=comparison_token),
    ):
        response = case.client.post(url, payload)

    case.assertEqual(events, [
        "locked order read", "flask snapshot", "confirmation check"])
    return response


class CancelActionTests(OrderCase):
    """POST ``/orders/<number>/cancel/``."""

    def act(self, order: Order, moment: Any = None) -> Any:
        forget_messages(self.client)
        with frozen(moment or berlin(2026, 11, 4)):
            return self.client.post(order_url(order, "cancel"))

    def test_cancel_planned_order_without_flasks(self) -> None:
        order = make_order(self.kl, "Aspirin", stages=1)
        done = self.act(order)
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertTrue(order.cancelled)
        self.assertIsNone(order.ended)
        self.assertEqual(order.state, "cancelled")
        self.assertFalse(order.needs_follow_up)
        newest_hist = order.history.first()
        self.assertEqual((newest_hist.history_type, newest_hist.history_user,
                          newest_hist.cancelled), ("~", self.kl, True))
        msgs = sent_messages(done)
        self.assertEqual(len(msgs), 1)
        self.assertNotEqual(msgs[0].level, messages.ERROR)
        self.assertFalse(
            VesselMovement.objects.filter(kind="disposal").exists())

    def test_cancel_running_order_even_with_product_batch(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        make_product_batch(order)
        done = self.act(order)
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.cancelled, order.ended),
                         ("cancelled", True, None))

    def test_a_refused_save_keeps_the_flask(self) -> None:
        """Scenario: A refused save keeps the flask."""
        order = make_order(self.kl, "CH-0012", started=past(1), stages=2)
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        refused = self.act(order)
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.cancelled), ("running", False))
        self.assertEqual(fresh(flask).amount, Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertIn(str(flask), msgs[0].message)
        self.assertTrue(has_amount(msgs[0].message, "300", "mg"),
                        msgs[0].message)

    def test_small_and_multiple_flask_rests_refuse_cancel(self) -> None:
        order = make_order(self.kl, "CH-0012", started=past(1), stages=2)
        first = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask_a = make_vessel(
            self.kl, first, unit="mg", amount="300", flask=True)
        correct_vessel(self.kl, flask_a, amount=Decimal("10"), note="Rest")
        flask_b = make_product_batch(
            order, "1", "g", flask=True, number="K-B").vessels.get()

        refused = self.act(order)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        text = msgs[0].message
        self.assertIn(str(flask_a), text)
        self.assertTrue(has_amount(text, "10", "mg"), text)
        self.assertIn(str(flask_b), text)
        self.assertTrue(has_amount(text, "1", "g"), text)

    def test_cancel_does_not_apply_to_closed_orders(self) -> None:
        for state, fields in (
                ("ended", {"started": past(1), "ended": past(2)}),
                ("failed", {"started": past(1), "ended": past(2),
                            "failed": True}),
                ("cancelled", {"started": past(1), "cancelled": True})):
            with self.subTest(state=state):
                order = make_order(self.kl, "Aspirin", stages=1, **fields)
                before = (order.cancelled, order.history.count())
                done = self.act(order)
                self.assertRedirects(done, order_url(order),
                                     fetch_redirect_response=False)
                order.refresh_from_db()
                self.assertEqual((order.cancelled, order.history.count()),
                                 before)
                self.assertEqual(sent_messages(done)[-1].level,
                                 messages.ERROR)


class CancelConfirmTests(OrderCase):
    """GET and POST ``/orders/<number>/cancel/confirm/``."""

    def running(self, **fields: Any) -> Order:
        return make_order(self.kl, "CH-0012", started=past(1), stages=2,
                          **fields)

    def test_cancelling_after_a_confirmation(self) -> None:
        """Scenario: Cancelling after a confirmation."""
        order = make_order(self.kl, "CH-0012", stages=1)
        url = order_url(order, "cancel/confirm")
        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIn(f"Auftrag {order.number} verwerfen?", root.text())
        self.assertIsNone(root.find(cls="lab-warning"))
        button = root.find("form", cls="lab-form").find(
            "button", type="submit")
        self.assertIsNotNone(button)
        self.assertEqual(button.text(), "Verwerfen")
        token = confirm_value(shown)

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get(url))
        self.assertIn(f"Cancel order {order.number}?", en_root.text())
        self.assertEqual(
            en_root.find("form", cls="lab-form").find(
                "button", type="submit").text(),
            "Cancel")

        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(url, {"confirm_flasks": token})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.cancelled, order.ended),
                         ("cancelled", True, None))
        self.assertFalse(
            VesselMovement.objects.filter(kind="disposal").exists())

    def test_cancelling_disposes_after_a_confirmation(self) -> None:
        """Scenario: Cancelling disposes after a confirmation."""
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        refused = self.client.post(order_url(order, "cancel"))
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertIn(str(flask), msgs[0].message)
        self.assertTrue(has_amount(msgs[0].message, "300", "mg"),
                        msgs[0].message)

        url = order_url(order, "cancel/confirm")
        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIn(f"Auftrag {order.number} verwerfen?", root.text())
        self.assertIn(str(flask), root.text())
        self.assertTrue(has_amount(root.text(), "300", "mg"), root.text())
        button = root.find("form", cls="lab-form").find(
            "button", type="submit")
        self.assertIsNotNone(button)
        self.assertEqual(button.text(), "Entsorgen und verwerfen")
        token = confirm_value(shown)

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get(url))
        self.assertIn(f"Cancel order {order.number}?", en_root.text())
        self.assertEqual(
            en_root.find("form", cls="lab-form").find(
                "button", type="submit").text(),
            "Dispose and cancel")

        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(url, {"confirm_flasks": token})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.cancelled, order.ended),
                         ("cancelled", True, None))
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual(
            (latest.kind, latest.amount, latest.date, latest.note),
            ("disposal", Decimal("300"), TODAY,
             f"Auftrag {order.number} verworfen"))
        text = " ".join(m.message for m in sent_messages(done))
        self.assertTrue(has_amount(text, "300", "mg"), text)

    def test_htmx_confirm_dialog_and_post(self) -> None:
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="100",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="100", flask=True)
        url = order_url(order, "cancel/confirm")
        shown = self.client.get(url, **HTMX)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIsNone(root.find("html"))
        self.assertIn(f"Auftrag {order.number} verwerfen?", root.text())
        token = confirm_value(shown)

        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(url, {"confirm_flasks": token}, **HTMX)
        self.assertEqual(done.status_code, 204)
        self.assertIn("lab-saved", done.headers.get("HX-Trigger", ""))
        order.refresh_from_db()
        self.assertEqual(order.state, "cancelled")
        self.assertEqual(fresh(flask).amount, 0)

    def test_a_stale_cancel_confirmation(self) -> None:
        """Scenario: A stale cancel confirmation."""
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        url = order_url(order, "cancel/confirm")
        stale = confirm_value(self.client.get(url))

        transfer(self.kl, flask, amount=Decimal("300"),
                 location=make_place("Shelf"))

        re_shown = self.client.post(url, {"confirm_flasks": stale})
        self.assertEqual(re_shown.status_code, 200)
        root = page(re_shown)
        self.assertIn(f"Auftrag {order.number} verwerfen?", root.text())
        self.assertIsNone(root.find(cls="lab-warning"))
        self.assertNotIn(str(flask), root.text())
        self.assertEqual(
            root.find("form", cls="lab-form").find(
                "button", type="submit").text(),
            "Verwerfen")
        fresh_token = confirm_value(re_shown)
        self.assertNotEqual(fresh_token, stale)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")

        done = self.client.post(url, {"confirm_flasks": fresh_token})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.state, "cancelled")
        self.assertFalse(
            VesselMovement.objects.filter(
                vessel=flask, kind="disposal").exists())

    def test_stale_cancel_confirmation_when_amount_changed(self) -> None:
        order = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        url = order_url(order, "cancel/confirm")
        stale = confirm_value(self.client.get(url))

        transfer(self.kl, flask, amount=Decimal("100"),
                 location=make_place("Shelf"))

        for post_data in ({"confirm_flasks": stale}, {}):
            with self.subTest(post_data=post_data):
                re_shown = post_order_confirmation_with_lock_check(
                    self, order, url, post_data)
                self.assertEqual(re_shown.status_code, 200)
                root = page(re_shown)
                self.assertIn(str(flask), root.text())
                self.assertTrue(has_amount(root.text(), "200", "mg"),
                                root.text())
                self.assertEqual(
                    root.find("form", cls="lab-form").find(
                        "button", type="submit").text(),
                    "Entsorgen und verwerfen")
                self.assertNotEqual(confirm_value(re_shown), stale)
                order.refresh_from_db()
                self.assertEqual(order.state, "running")
                self.assertEqual(fresh(flask).amount, Decimal("200"))

    def test_missing_or_wrong_confirmation_refused_even_when_empty(
            self) -> None:
        """Task 1.6: confirmation endpoints check confirm_flasks under
        the order lock even when no flask holds anything."""
        planned = make_order(self.kl, "CH-0012", stages=1)
        running = self.running()
        other = self.running()
        empty_other = confirmation(other, State.CANCELLED, flask_rests(other))
        for order in (planned, running):
            url = order_url(order, "cancel/confirm")
            wrong_state = confirmation(
                order, State.FAILED, flask_rests(order))
            expected = confirm_value(self.client.get(url))
            for payload in ({}, {"confirm_flasks": ""},
                            {"confirm_flasks": wrong_state},
                            {"confirm_flasks": empty_other}):
                with self.subTest(order=order.number, payload=payload):
                    res = post_order_confirmation_with_lock_check(
                        self, order, url, payload)
                    self.assertEqual(res.status_code, 200)
                    root = page(res)
                    self.assertEqual(
                        root.find("form", cls="lab-form").find(
                            "button", type="submit").text(),
                        "Verwerfen")
                    self.assertEqual(confirm_value(res), expected)
                    order.refresh_from_db()
                    self.assertFalse(order.cancelled)

    def test_cancel_confirm_when_action_does_not_apply_and_auth(
            self) -> None:
        ended = make_order(self.kl, "CH-0012", started=past(1), ended=past(2))
        failed = make_order(self.kl, "CH-0012", started=past(1),
                            ended=past(2), failed=True)
        cancelled = make_order(self.kl, "CH-0012", cancelled=True)

        for order in (ended, failed, cancelled):
            url = order_url(order, "cancel/confirm")
            for response in (self.client.get(url), self.client.post(url, {})):
                with self.subTest(order=order.number, method=response.request[
                        "REQUEST_METHOD"]):
                    self.assertEqual(response.status_code, 200)
                    root = page(response)
                    form = root.find("form", cls="lab-form")
                    self.assertIsNone(
                        form and form.find("button", type="submit"))
                    self.assertIsNotNone(root.find(cls="lab-error-summary"))
                    self.assertNotIn("confirm_flasks",
                                     response.content.decode())

        self.client.logout()
        anon = self.client.get(order_url(self.running(), "cancel/confirm"))
        self.assertEqual(anon.status_code, 302)
        self.assertIn("/accounts/login/", anon["Location"])

        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.get("/orders/P-99999/cancel/confirm/").status_code,
            404)
