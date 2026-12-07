"""Tests of the closing guard on tasks: ``flask_rests``,
``confirmation``, ``close_flasks``, ``FlaskRestRefused``, the ``end`` and
``fail`` actions, ``/fail/confirm/``, the task edit form and the admin
(task-tracker: Task record, Task actions, Task forms, Tasks in the
admin)."""

from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.test import override_settings

from inventory.bookings import correct_vessel, record_batch, transfer
from inventory.models import Batch, VesselMovement
from orgsyndb_web.lab_settings import set_setting
from tasks.models import State, Task

from . import (berlin, context_form, frozen, make_batch, make_place,
               make_task, make_vessel, page, past, sent_messages,
               substance_for, task_url)
from .inventory_support import TODAY, InventoryCase, fresh, has_amount
from .task_support import TaskCase, make_product_batch
from .test_form_dialogs import HTMX
from .test_inventory_vessel_forms import newest
from .test_task_start import AdminBase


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
        self.task = make_task(self.kl, "CH-0012", steps=2, started=past(1))
        self.step1 = self.task.steps.get(position=1)
        self.step2 = self.task.steps.get(position=2)

    def test_flask_rests_lists_open_flasks_of_the_task_alone(self) -> None:
        from inventory.bookings import flask_rests

        self.assertEqual(flask_rests(self.task), [])
        flask1 = make_product_batch(
            self.task, "2", "g", flask=True, number="K-1").vessels.get()
        stored = make_vessel(
            self.kl, flask1.batch, unit="g", amount="1",
            location=make_place("shelf"))
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            number="K-INT", task_step=self.step1, yield_amount="300",
            yield_unit="mg")
        flask2 = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        empty_batch = make_batch(
            self.kl, substance=substance_for("Probe"), number="K-EMPTY",
            task_step=self.step1, yield_amount="100", yield_unit="mg")
        empty_flask = make_vessel(
            self.kl, empty_batch, unit="mg", amount="100", flask=True)
        correct_vessel(self.kl, empty_flask, amount=Decimal("0"), note="leer")

        other = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        make_product_batch(other, "2", "g", flask=True, number="K-OTHER")

        rests = flask_rests(self.task)
        self.assertEqual(len(rests), 2)
        self.assertEqual(fresh(stored).amount, Decimal("1000"))

    def test_ending_classifies_rests_by_setting_and_boundary(self) -> None:
        from inventory.bookings import FlaskRestRefused, close_flasks

        flask = make_product_batch(
            self.task, "2", "g", flask=True, number="K-END").vessels.get()
        # Exactly 5 % of 2 g is 100 mg: small rest.
        transfer(self.kl, flask, amount=Decimal("1.9"),
                 location=make_place("shelf"))
        booked = close_flasks(self.kl, self.task, State.ENDED, None)
        self.assertEqual(len(booked), 1)
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("100")))

        # Lowering flask_remainder_percent to 2.5 % makes 51 mg of 2 g large.
        set_setting("flask_remainder_percent", "2.5", user=self.kl)
        second = make_task(self.kl, "CH-0012", steps=1, started=past(1))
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
            self.task, "1", "g", flask=True, number="K-SMALL").vessels.get()
        correct_vessel(self.kl, small, amount=Decimal("0.04"), note="Rest")
        large_a = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            number="K-LARGE-A", task_step=self.step1, yield_amount="300",
            yield_unit="mg")
        flask_a = make_vessel(
            self.kl, large_a, unit="mg", amount="300", flask=True)
        large_b = make_batch(
            self.kl, substance=substance_for("Probe"),
            number="K-LARGE-B", task_step=self.step1, yield_amount="500",
            yield_unit="mg")
        flask_b = make_vessel(
            self.kl, large_b, unit="mg", amount="200", flask=True)

        with self.assertRaises(FlaskRestRefused) as caught:
            close_flasks(self.kl, self.task, State.ENDED, None)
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
            self.task, "1000", "mg", flask=True, number="K-CORR")
        flask = batch.vessels.get()
        correct_vessel(self.kl, flask, amount=Decimal("40"),
                       note="nachgewogen")
        Batch.objects.filter(pk=batch.pk).update(yield_amount=Decimal("500"))

        booked = close_flasks(self.kl, self.task, State.ENDED, None)
        self.assertEqual(len(booked), 1)
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("40")))

        # Increasing yield later does not turn a large rest against opening
        # into a small one.
        other = make_task(self.kl, "CH-0012", steps=1, started=past(1))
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
            self.task, "2", "g", flask=True, number="K-ZERO").vessels.get()
        correct_vessel(self.kl, flask, amount=Decimal("0.001"), note="Spur")
        with self.assertRaises(FlaskRestRefused):
            close_flasks(self.kl, self.task, State.ENDED, None)
        self.assertEqual(fresh(flask).amount, Decimal("1"))

        correct_vessel(self.kl, flask, amount=Decimal("0"), note="leer")
        self.assertEqual(close_flasks(self.kl, self.task, State.ENDED, None),
                         [])

    def test_fail_and_cancel_refuse_without_confirmation_and_dispose_confirmed(
            self) -> None:
        from inventory.bookings import (FlaskRestRefused, close_flasks,
                                        confirmation, flask_rests)

        for state, expected_note in (
                (State.FAILED, f"Aufgabe {self.task.number} fehlgeschlagen"),
                (State.CANCELLED, f"Aufgabe {self.task.number} verworfen")):
            with self.subTest(state=state):
                task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
                batch = make_batch(
                    self.kl, substance=substance_for("acetophenone"),
                    task_step=task.steps.get(), yield_amount="300",
                    yield_unit="mg")
                # Even a small rest (10 mg of 300 mg) requires confirmation.
                flask = make_vessel(
                    self.kl, batch, unit="mg", amount="300", flask=True)
                correct_vessel(self.kl, flask, amount=Decimal("10"),
                               note="Rest")

                with self.assertRaises(FlaskRestRefused) as caught:
                    close_flasks(self.kl, task, state, None)
                self.assertIn(str(flask), " ".join(caught.exception.messages))
                self.assertEqual(fresh(flask).amount, Decimal("10"))

                rests = flask_rests(task)
                token = confirmation(task, state, rests)
                booked = close_flasks(self.kl, task, state, token)
                self.assertEqual(len(booked), 1)
                self.assertEqual(fresh(flask).amount, 0)
                latest = newest(flask)
                self.assertEqual(
                    (latest.kind, latest.amount, latest.date, latest.note),
                    ("disposal", Decimal("10"), TODAY,
                     expected_note.replace(self.task.number, task.number)),
                )

    def test_stale_wrong_task_or_wrong_state_confirmation_is_refused(
            self) -> None:
        from inventory.bookings import (FlaskRestRefused, close_flasks,
                                        confirmation, flask_rests)

        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=self.step1, yield_amount="300", yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        rests = flask_rests(self.task)
        fail_token = confirmation(self.task, State.FAILED, rests)
        cancel_token = confirmation(self.task, State.CANCELLED, rests)
        self.assertNotEqual(fail_token, cancel_token)

        other = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        other_token = confirmation(other, State.FAILED, rests)
        self.assertNotEqual(other_token, fail_token)

        for bad in (cancel_token, other_token, ""):
            with self.subTest(bad=bad), self.assertRaises(FlaskRestRefused):
                close_flasks(self.kl, self.task, State.FAILED, bad)
        self.assertEqual(fresh(flask).amount, Decimal("300"))

        transfer(self.kl, flask, amount=Decimal("100"),
                 location=make_place("shelf"))
        with self.assertRaises(FlaskRestRefused):
            close_flasks(self.kl, self.task, State.FAILED, fail_token)
        self.assertEqual(fresh(flask).amount, Decimal("200"))

    def test_confirmation_when_no_rest_is_left_is_not_needed(self) -> None:
        from inventory.bookings import close_flasks

        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=self.step1, yield_amount="300", yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        correct_vessel(self.kl, flask, amount=Decimal("0"), note="leer")
        self.assertEqual(
            close_flasks(self.kl, self.task, State.FAILED, None), [])
        self.assertEqual(
            close_flasks(self.kl, self.task, State.CANCELLED, "stale"), [])


class TaskActionGuardTests(TaskCase):
    """View tests of the ``end`` and ``fail`` actions and
    ``/lab/tasks/<number>/fail/confirm/``."""

    def running(self, **fields: Any) -> Task:
        return make_task(self.kl, "CH-0012", started=past(1), steps=2,
                         **fields)

    def act(self, task: Task, action: str) -> Any:
        with frozen(berlin(2026, 11, 4)):
            return self.client.post(task_url(task, action))

    def test_ending_writes_off_a_small_rest(self) -> None:
        """Scenario: Ending writes off a small rest."""
        task = self.running()
        batch = make_product_batch(task, "2", "g", flask=True)
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("shelf"))
        stored = batch.vessels.get(flask=False)

        done = self.act(task, "end")
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "ended")
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual((latest.kind, latest.amount),
                         ("remainder", Decimal("50")))
        self.assertEqual(fresh(stored).amount, Decimal("1950"))

    def test_a_large_rest_blocks_ending_until_disposed(self) -> None:
        """Scenario: A large rest blocks ending."""
        task = self.running()
        batch = make_product_batch(task, "2", "g", flask=True, number="KL0412")
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.5"),
                 location=make_place("shelf"))

        refused = self.act(task, "end")
        self.assertRedirects(refused, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("500"))
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertIn(str(flask), msgs[0].message)
        self.assertTrue(has_amount(msgs[0].message, "0,5", "g"),
                        msgs[0].message)

        with frozen(berlin(2026, 11, 4)):
            self.client.post(f"/lab/inventory/vessels/{flask.pk}/dispose/", {
                "amount": "0.45",
                "date": "2026-11-04",
                "note": "Verlust beim Umfüllen",
            })
        ended = self.act(task, "end")
        task.refresh_from_db()
        self.assertEqual(task.state, "ended")
        self.assertEqual(fresh(flask).amount, 0)
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("50")))
        text = " ".join(m.message for m in sent_messages(ended))
        self.assertTrue(has_amount(text, "0,05", "g"), text)

    def test_a_corrected_flask_keeps_its_opening_share_on_end_action(
            self) -> None:
        """Scenario: A corrected flask keeps its opening share (action)."""
        task = self.running()
        batch = make_product_batch(task, "1000", "mg", flask=True)
        flask = batch.vessels.get()
        correct_vessel(self.kl, flask, amount=Decimal("40"),
                       note="nachgewogen")
        Batch.objects.filter(pk=batch.pk).update(yield_amount=Decimal("500"))

        self.act(task, "end")
        task.refresh_from_db()
        self.assertEqual(task.state, "ended")
        self.assertEqual((newest(flask).kind, newest(flask).amount),
                         ("remainder", Decimal("40")))

    def test_fail_button_versus_confirm_dialog_link_on_task_page(
            self) -> None:
        task = self.running()
        no_flask = page(self.client.get(task_url(task)))
        self.assertIsNotNone(
            no_flask.find("form", action=task_url(task, "fail")))
        self.assertIsNone(
            no_flask.find("a", href=task_url(task, "fail/confirm")))

        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        with_flask = page(self.client.get(task_url(task)))
        self.assertIsNone(
            with_flask.find("form", action=task_url(task, "fail")))
        link = with_flask.find("a", href=task_url(task, "fail/confirm"))
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Fehlgeschlagen")
        self.assertIn("data-dialog", link.attrs)

        transfer(self.kl, flask, amount=Decimal("300"),
                 location=make_place("shelf"))
        emptied = page(self.client.get(task_url(task)))
        self.assertIsNotNone(
            emptied.find("form", action=task_url(task, "fail")))
        self.assertIsNone(
            emptied.find("a", href=task_url(task, "fail/confirm")))

    def test_failing_disposes_after_a_confirmation(self) -> None:
        """Scenario: Failing disposes after a confirmation."""
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        refused = self.act(task, "fail")
        self.assertRedirects(refused, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("300"))
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertIn(str(flask), msgs[0].message)
        self.assertTrue(has_amount(msgs[0].message, "300", "mg"),
                        msgs[0].message)

        url = task_url(task, "fail/confirm")
        shown = self.client.get(url)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIn(task.number, root.text())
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
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual((task.state, task.failed, task.ended),
                         ("failed", True, TODAY))
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual(
            (latest.kind, latest.amount, latest.date, latest.note),
            ("disposal", Decimal("300"), TODAY,
             f"Aufgabe {task.number} fehlgeschlagen"),
        )
        text = " ".join(m.message for m in sent_messages(done))
        self.assertTrue(has_amount(text, "300", "mg"), text)

    def test_fail_confirm_dialog_post_and_english_button(self) -> None:
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="100",
            yield_unit="mg")
        make_vessel(self.kl, inter, unit="mg", amount="100", flask=True)
        url = task_url(task, "fail/confirm")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        shown_en = self.client.get(url, **HTMX)
        self.assertEqual(shown_en.status_code, 200)
        root_en = page(shown_en)
        self.assertIsNone(root_en.find("html"))
        self.assertEqual(root_en.find("button", type="submit").text(),
                         "Dispose and mark failed")
        token = confirm_value(shown_en)

        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(url, {"confirm_flasks": token}, **HTMX)
        self.assertEqual(done.status_code, 204)
        self.assertIn("lab-saved", done.headers.get("HX-Trigger", ""))
        task.refresh_from_db()
        self.assertEqual(task.state, "failed")

    def test_a_stale_confirmation_on_fail_dialog(self) -> None:
        """Scenario: A stale confirmation."""
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        url = task_url(task, "fail/confirm")
        stale = confirm_value(self.client.get(url))

        transfer(self.kl, flask, amount=Decimal("100"),
                 location=make_place("shelf"))

        for post_data in ({"confirm_flasks": stale}, {}):
            with self.subTest(post_data=post_data):
                re_shown = self.client.post(url, post_data)
                self.assertEqual(re_shown.status_code, 200)
                text = page(re_shown).text()
                self.assertIn(str(flask), text)
                self.assertTrue(has_amount(text, "200", "mg"), text)
                fresh_token = confirm_value(re_shown)
                self.assertNotEqual(fresh_token, stale)
                task.refresh_from_db()
                self.assertEqual(task.state, "running")
                self.assertEqual(fresh(flask).amount, Decimal("200"))

        transfer(self.kl, flask, amount=Decimal("200"),
                 location=make_place("shelf"))
        done = self.act(task, "fail")
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "failed")
        self.assertFalse(
            VesselMovement.objects.filter(
                vessel=flask, kind="disposal").exists())

    def test_fail_confirm_post_when_no_rest_is_left(self) -> None:
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)
        url = task_url(task, "fail/confirm")
        token = confirm_value(self.client.get(url))
        transfer(self.kl, flask, amount=Decimal("300"),
                 location=make_place("shelf"))

        done = self.client.post(url, {"confirm_flasks": token})
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "failed")
        self.assertFalse(
            VesselMovement.objects.filter(
                vessel=flask, kind="disposal").exists())

    def test_fail_confirm_on_task_where_fail_does_not_apply_and_auth(
            self) -> None:
        planned = make_task(self.kl, "CH-0012", steps=1)
        with_product = self.running()
        make_product_batch(with_product, "1", "g", flask=True)
        ended = make_task(self.kl, "CH-0012", started=past(1), ended=past(2))

        for task in (planned, with_product, ended):
            url = task_url(task, "fail/confirm")
            for response in (self.client.get(url), self.client.post(url, {})):
                with self.subTest(task=task.number, method=response.request[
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
        anon = self.client.get(task_url(self.running(), "fail/confirm"))
        self.assertEqual(anon.status_code, 302)
        self.assertIn("/accounts/login/", anon["Location"])

        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.get("/lab/tasks/T-99999/fail/confirm/").status_code,
            404)


class TaskFormGuardTests(TaskCase):
    """Tests of the task edit form's closing guard and confirmation."""

    def running(self, **fields: Any) -> Task:
        return make_task(self.kl, "CH-0012", started=past(1), steps=2,
                         **fields)

    def test_an_end_date_blocked_by_a_large_rest(self) -> None:
        """Scenario: An end date blocked by a large rest."""
        task = self.running()
        flask = make_product_batch(
            task, "2", "g", flask=True).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.5"),
                 location=make_place("shelf"))

        done = self.change(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        errors = context_form(done).errors
        self.assertIn("ended", errors)
        error_text = " ".join(errors["ended"])
        self.assertIn(str(flask), error_text)
        self.assertTrue(has_amount(error_text, "0,5", "g"), error_text)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        self.assertIsNone(task.ended)
        self.assertEqual(fresh(flask).amount, Decimal("500"))

    def test_cancelling_disposes_after_a_confirmation(self) -> None:
        """Scenario: Cancelling disposes after a confirmation."""
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        warned = self.change(task, cancelled="on")
        self.assertEqual(warned.status_code, 200)
        self.assertFalse(context_form(warned).errors)
        warning = page(warned).find(cls="lab-warning")
        self.assertIsNotNone(warning)
        self.assertIn(str(flask), warning.text())
        self.assertTrue(has_amount(warning.text(), "300", "mg"),
                        warning.text())
        token = confirm_value(warned)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("300"))

        with frozen(berlin(2026, 11, 4)):
            done = self.change(task, cancelled="on", confirm_flasks=token)
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "cancelled")
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual(
            (latest.kind, latest.amount, latest.date, latest.note),
            ("disposal", Decimal("300"), TODAY,
             f"Aufgabe {task.number} verworfen"),
        )

    def test_both_flags_at_once(self) -> None:
        """Scenario: Both flags at once."""
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        warned = self.change(
            task, cancelled="on", failed="on", ended="2025-03-04")
        self.assertEqual(warned.status_code, 200)
        warning = page(warned).find(cls="lab-warning")
        self.assertIsNotNone(warning)
        self.assertIn("Verworfen", warning.text())
        token = confirm_value(warned)

        done = self.change(
            task, cancelled="on", failed="on", ended="2025-03-04",
            confirm_flasks=token)
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "cancelled")
        latest = newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.note),
                         ("disposal", Decimal("300"),
                          f"Aufgabe {task.number} verworfen"))

    def test_a_stale_confirmation_on_the_form(self) -> None:
        """Scenario: A stale confirmation on the form."""
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        warned = self.change(task, cancelled="on")
        token = confirm_value(warned)
        transfer(self.kl, flask, amount=Decimal("300"),
                 location=make_place("shelf"))

        done = self.change(task, cancelled="on", confirm_flasks=token)
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.state, "cancelled")
        self.assertFalse(
            VesselMovement.objects.filter(
                vessel=flask, kind="disposal").exists())

    def test_changed_rest_re_warns_and_field_errors_precede_warning(
            self) -> None:
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        warned = self.change(task, cancelled="on")
        stale = confirm_value(warned)
        transfer(self.kl, flask, amount=Decimal("100"),
                 location=make_place("shelf"))
        re_warned = self.change(task, cancelled="on", confirm_flasks=stale)
        self.assertEqual(re_warned.status_code, 200)
        warning = page(re_warned).find(cls="lab-warning")
        self.assertIsNotNone(warning)
        self.assertTrue(has_amount(warning.text(), "200", "mg"),
                        warning.text())
        self.assertNotEqual(confirm_value(re_warned), stale)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")

        # Field error takes precedence over flask warning.
        invalid = self.change(task, cancelled="on", ended="2020-01-01")
        self.assertEqual(invalid.status_code, 200)
        self.assertIn("ended", context_form(invalid).errors)
        invalid_root = page(invalid)
        self.assertIsNone(invalid_root.find(cls="lab-warning"))
        self.assertIsNone(invalid_root.find("input", name="confirm_flasks"))

    def test_failing_on_the_edit_form_dialog(self) -> None:
        task = self.running()
        inter = make_batch(
            self.kl, substance=substance_for("acetophenone"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="300", flask=True)

        from . import edit_data
        url = task_url(task, "edit")
        warned = self.client.post(
            url, edit_data(task, ended="2025-03-04", failed="on"), **HTMX)
        self.assertEqual(warned.status_code, 200)
        warning = page(warned).find(cls="lab-warning")
        self.assertIsNotNone(warning)
        self.assertIn("Fehlgeschlagen", warning.text())
        token = confirm_value(warned)

        done = self.client.post(
            url,
            edit_data(task, ended="2025-03-04", failed="on",
                      confirm_flasks=token),
            **HTMX)
        self.assertEqual(done.status_code, 204)
        self.assertIn("lab-saved", done.headers.get("HX-Trigger", ""))
        task.refresh_from_db()
        self.assertEqual(task.state, "failed")
        self.assertEqual(fresh(flask).amount, 0)
        self.assertEqual(
            (newest(flask).kind, newest(flask).note),
            ("disposal", f"Aufgabe {task.number} fehlgeschlagen"))


class AdminGuardTests(AdminBase):
    """Tests of the closing guard in the Django admin."""

    def running(self, substance: str = "CH-0012") -> Task:
        return make_task(self.kl, substance, started=past(1), steps=2)

    def post(self, task: Task, **over: Any) -> Any:
        response = self.change_page(task)
        return self.client.post(
            f"/lab/admin/tasks/task/{task.pk}/change/",
            self.posted(response, **over))

    def test_ending_through_the_admin(self) -> None:
        """Scenario: Ending through the admin."""
        task = self.running("CH-0012")
        batch = record_batch(
            self.kl, substance=task.substance, number="KL0412",
            task_step=task.steps.get(position=2),
            amount=Decimal("2"), unit="g")
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("shelf"))
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()

        done = self.post(task, ended=yesterday)
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.state, "ended")
        self.assertEqual(fresh(flask).amount, 0)
        latest = newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date),
                         ("remainder", Decimal("50"),
                          timezone.localdate()))

    def test_the_admin_refuses_a_large_rest_on_ending(self) -> None:
        task = self.running("CH-0012")
        flask = make_product_batch(
            task, "2", "g", flask=True).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.5"),
                 location=make_place("shelf"))

        done = self.post(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        form = done.context["adminform"].form
        self.assertTrue(form.errors)
        all_errors = " ".join(
            msg for msgs in form.errors.values() for msg in msgs)
        self.assertIn(str(flask), all_errors)
        self.assertTrue(has_amount(all_errors, "0,5", "g"), all_errors)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("500"))

    def test_the_admin_refuses_a_rest_on_failing(self) -> None:
        """Scenario: The admin refuses a rest on failing."""
        task = self.running("Aspirin")
        inter = make_batch(
            self.kl, substance=substance_for("4-acetylbiphenyl"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="10", flask=True)

        done = self.post(task, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 200)
        form = done.context["adminform"].form
        self.assertTrue(form.errors)
        all_errors = " ".join(
            msg for msgs in form.errors.values() for msg in msgs)
        self.assertIn(str(flask), all_errors)
        self.assertTrue(has_amount(all_errors, "10", "mg"), all_errors)
        self.assertIn("Entsorgen", all_errors)
        self.assertNotIn("Confirm", all_errors)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        self.assertEqual(fresh(flask).amount, Decimal("10"))

    def test_the_admin_refuses_a_rest_on_cancelling_and_allows_empty(
            self) -> None:
        task = self.running("Aspirin")
        inter = make_batch(
            self.kl, substance=substance_for("4-acetylbiphenyl"),
            task_step=task.steps.get(position=1), yield_amount="300",
            yield_unit="mg")
        flask = make_vessel(
            self.kl, inter, unit="mg", amount="10", flask=True)

        refused = self.post(task, cancelled="on")
        self.assertEqual(refused.status_code, 200)
        self.assertTrue(refused.context["adminform"].form.errors)
        self.assertEqual(fresh(flask).amount, Decimal("10"))

        correct_vessel(self.kl, flask, amount=Decimal("0"), note="leer")
        done = self.post(task, cancelled="on")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.state, "cancelled")
