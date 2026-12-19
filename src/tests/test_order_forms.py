"""Tests of the order forms (task-tracker: Order forms, Order record)."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.contrib.messages import constants
from django.test import TestCase, override_settings

from collection.models import Sequence
from tasks.models import ChecklistItem, Order, Task

from . import (add_run, add_task, berlin, context_form, done_days, done_run,
               edit_data, field_value, forget_messages, frozen, make_article,
               make_batch, make_group, make_item, make_order, make_substance,
               make_user, make_vessel, make_withdrawal, order_form_data,
               order_stages, order_url, page, past, run_of, sent_messages,
               substance_for)
from .collection_support import (change_entry, make_entry,
                                 make_entry_substance, make_procedure,
                                 withdraw, withdraw_entry)
from .test_inventory_dialogs import errors_at
from .order_support import (NEW, OrderCase, add_free_stage, add_free_stages,
                            history_text, make_product_batch, stage_remove_url,
                            stages_of)

NEW_FIELDS = {"substance", "show_all", "route", "sequence", "start_step",
              "priority", "assignee", "planned_start", "note", "defaults"}
EDIT_BASE = {"priority", "assignee", "note"}


class FormCase(OrderCase):

    def setUp(self) -> None:
        super().setUp()
        for text in ("Aspirin", "Probe", "CH-0012"):
            substance_for(text)

    def only_order(self) -> Order:
        return Order.objects.get()

    def refused(self, response, field: str | None = None) -> None:
        """The form is shown again with errors, and nothing changed."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(errors, "the form shows no error")
        if field is not None:
            self.assertIn(field, errors)


class CreateTests(FormCase):

    def test_creating_an_order(self) -> None:
        """Scenario: Creating an order."""
        cinnamic = substance_for("CH-0012")
        done = self.client.post(NEW, order_form_data(
            substance=str(cinnamic.pk), priority="high",
            assignee=str(self.ae.pk), planned_start="2026-11-06"))
        order = self.only_order()
        self.assertRegex(order.number, r"^P-\d{3,}$")
        self.assertEqual(order.state, "planned")
        self.assertEqual(order.created_by, self.kl)
        self.assertEqual(order.substance, cinnamic)
        self.assertEqual(order.priority, "high")
        self.assertEqual(order.assignee, self.ae)
        self.assertEqual(order.planned_start, date(2026, 11, 6))
        self.assertIsNone(order.started)
        self.assertEqual(order.stages.count(), 0)
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        text = page(self.client.get(order_url(order))).text()
        self.assertIn(f"Auftrag {order.number} gespeichert.", text)
        self.assertIn("(E)-Zimtsäure", text)

    def test_the_message_is_shown_on_the_page_after_the_redirect(
            self) -> None:
        done = self.client.post(NEW, order_form_data(), follow=True)
        number = self.only_order().number
        self.assertIn(f"Auftrag {number} gespeichert.",
                      page(done).text())

    def test_the_message_is_english_on_an_english_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        done = self.client.post(NEW, order_form_data(), follow=True)
        number = self.only_order().number
        self.assertIn(f"Order {number} saved.", page(done).text())

    def test_creation_fields_and_edit_flags_are_saved(self) -> None:
        probe = substance_for("Probe")
        self.client.post(NEW, order_form_data(
            substance=str(probe.pk), priority="low", assignee=str(self.ae.pk),
            planned_start="2025-03-02",
            note="Zeile eins\nZeile zwei"))
        order = self.only_order()
        self.assertEqual(
            (order.substance, order.priority, order.assignee),
            (probe, "low", self.ae))
        self.assertEqual((order.planned_start, order.started, order.ended),
                         (past(2), None, None))
        self.assertEqual(order.stages.count(), 0)
        self.assertIn("Zeile zwei", order.note)
        self.assertEqual(order.state, "planned")
        add_free_stages(self.client, order, 5)
        done = self.change(order, note="Geändert")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(done_days(order), [None] * 5)
        self.assertEqual(order.note, "Geändert")
        self.assertFalse(order.cancelled)

    def test_stages_start_open_without_done_on(self) -> None:
        self.client.post(NEW, order_form_data())
        order = self.only_order()
        add_free_stages(self.client, order, 4)
        self.assertEqual(done_days(order), [None] * 4)
        self.assertEqual([s.status for s in order.stages.all()], ["open"] * 4)

    def test_without_a_total_stages_are_empty(self) -> None:
        self.client.post(NEW, order_form_data())
        order = self.only_order()
        self.assertEqual(order.stages.count(), 0)
        self.assertIsNone(order.progress)

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        """Requirement: Order forms (the fields, among them the start
        stage and default tasks)."""
        root = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        substance = root.find("select", name="substance")
        self.assertIsNotNone(substance)
        form = substance.closest("form")
        names = {e.get("name") for e in
                 form.find_all(("input", "select", "textarea"))}
        names.discard("csrfmiddlewaretoken")
        self.assertEqual(names, NEW_FIELDS)

    def test_edit_fields_follow_the_order_state_and_omit_closure_links(
            self) -> None:
        """Scenario: Only what a new order needs."""
        planned = make_order(self.kl)
        running = make_order(self.kl, started=past(1))
        self.create(sequence="SEQ-0001")
        planned_seq = Order.objects.get(sequence__key="SEQ-0001")
        self.create(sequence="SEQ-0001")
        running_seq = Order.objects.filter(sequence__key="SEQ-0001").exclude(
            pk=planned_seq.pk).get()
        running_seq.started = past(1)
        running_seq.save(update_fields=["started"])
        running_batch = make_order(self.kl, started=past(1), stages=1)
        make_product_batch(running_batch)
        ended = make_order(self.kl, started=past(1), ended=past(2), stages=1)
        failed = make_order(self.kl, started=past(1), ended=past(2),
                            failed=True, stages=1)
        cancelled = make_order(self.kl, cancelled=True, stages=1)

        cases = [
            (planned, EDIT_BASE | {"substance", "show_all", "planned_start"}),
            (running, EDIT_BASE | {"substance", "show_all", "started"}),
            (planned_seq, EDIT_BASE | {"planned_start", "start_step"}),
            (running_seq, EDIT_BASE | {"started"}),
            (running_batch, EDIT_BASE | {"started"}),
            (ended, EDIT_BASE | {"substance", "show_all", "started", "ended"}),
            (failed, EDIT_BASE | {"substance", "show_all", "started"}),
            (cancelled, EDIT_BASE | {"substance", "show_all", "started"}),
        ]
        for order, expected in cases:
            with self.subTest(state=order.state,
                              seq=bool(order.sequence_id),
                              batch=order.has_product_batch):
                root = page(self.client.get(order_url(order, "edit")))
                form = root.find("form", cls="lab-form")
                self.assertIsNotNone(form)
                names = {e.get("name") for e in
                         form.find_all(("input", "select", "textarea"))}
                names.discard("csrfmiddlewaretoken")
                self.assertEqual(names, expected)
                for gone in ("route", "sequence", "steps_total", "steps_done",
                             "report", "qc_list", "defaults",
                             "cancelled", "failed"):
                    self.assertNotIn(gone, names)
                if order.sequence_id:
                    self.assertIn(order.sequence.key, root.text())
                if "start_step" in expected:
                    radios = form.find_all("input", type="radio",
                                           name="start_step")
                    self.assertTrue(radios)
                for action in ("cancel", "fail"):
                    self.assertIsNone(root.find(
                        "a", href=order_url(order, f"{action}/confirm")))

    def test_priority_choices_and_default(self) -> None:
        root = page(self.client.get(NEW))
        options = root.find("select", name="priority").find_all("option")
        self.assertEqual([o.get("value") for o in options],
                         ["", "high", "medium", "low"])
        self.assertEqual({o.get("value"): o.text() for o in options},
                         {"": "automatisch", "high": "hoch",
                          "medium": "mittel", "low": "niedrig"})
        self.assertEqual(field_value(root, "priority"), "")
        help_text = root.find(id="id_priority_helptext")
        self.assertIsNotNone(help_text)
        self.assertEqual(
            help_text.text(),
            "Automatisch folgt der Prognose; eine Wahl hat Vorrang.")

    def test_assignee_choices(self) -> None:
        root = page(self.client.get(NEW))
        options = root.find("select", name="assignee").find_all("option")
        values = [o.get("value") for o in options]
        self.assertIn("", values)
        self.assertLessEqual({str(self.kl.pk), str(self.ae.pk)},
                             set(values))
        texts = [o.text() for o in options]
        self.assertTrue(any("AE" in t and "Anna Eisele" in t
                            for t in texts), texts)
        self.assertEqual(field_value(root, "assignee"), "")

    def test_the_creator_is_the_signed_in_user(self) -> None:
        self.client.force_login(self.ae)
        self.client.post(NEW, order_form_data())
        self.assertEqual(self.only_order().created_by, self.ae)


class ValidationTests(FormCase):

    def test_start_after_end(self) -> None:
        """Scenario: Start after end."""
        with frozen(berlin(2026, 11, 6)):
            order = make_order(self.kl, started=date(2026, 11, 1),
                               ended=date(2026, 11, 4), stages=1)
            make_product_batch(order)
            self.refused(self.change(order, started="2026-11-05"), "started")
        order.refresh_from_db()
        self.assertEqual(order.started, date(2026, 11, 1))
        self.assertEqual(order.ended, date(2026, 11, 4))
        self.assertEqual(order.history.count(), 1)

    def test_correcting_the_end_date_keeps_stage_dates(self) -> None:
        with frozen(berlin(2026, 11, 10)):
            order = make_order(
                self.kl, started=date(2026, 11, 2), stages=2,
                done=2, done_on=date(2026, 11, 4))
            last = order.stages.get(position=2)
            last.done_on = date(2026, 11, 6)
            last.save()
            make_product_batch(order)
            order.ended = date(2026, 11, 6)
            order.save()
            stage_dates = done_days(order)
            endpoint = order_url(order, "edit")
            self.assertEqual(field_value(page(self.client.get(endpoint)),
                                         "ended"), "2026-11-06")
            for invalid in ("2026-11-11", "2026-11-05", ""):
                with self.subTest(ended=invalid):
                    response = self.change(order, ended=invalid)
                    self.refused(response, "ended")
                    self.assertTrue(errors_at(page(response), "ended"))
                    order.refresh_from_db()
                    self.assertEqual(order.ended, date(2026, 11, 6))
                    self.assertEqual(done_days(order), stage_dates)

            saved = self.change(order, ended="2026-11-08")
            self.assertRedirects(saved, order_url(order),
                                 fetch_redirect_response=False)
            order.refresh_from_db()
            self.assertEqual(order.ended, date(2026, 11, 8))
            self.assertEqual(order.history.first().ended, order.ended)
            self.assertEqual(done_days(order), stage_dates)

            running = make_order(self.kl, started=date(2026, 11, 2), stages=1)
            make_product_batch(running)
            self.assertEqual(self.change(running, ended="2026-11-05")
                             .status_code, 302)
            running.refresh_from_db()
            self.assertEqual((running.state, running.ended), ("running", None))

    def test_start_date_cannot_be_cleared_on_edit(self) -> None:
        """Requirement: Order forms (start date can be corrected, never
        cleared)."""
        running = make_order(self.kl, started=past(4))
        ended = make_order(self.kl, started=past(4), ended=past(5), stages=1)
        for order in (running, ended):
            with self.subTest(state=order.state):
                self.refused(self.change(order, started=""), "started")
                order.refresh_from_db()
                self.assertEqual(order.started, past(4))

    def test_same_day_is_allowed(self) -> None:
        order = make_order(self.kl, started=past(1), ended=past(4), stages=1)
        make_product_batch(order)
        done = self.change(order, started="2025-03-04")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_order().started, past(4))

    def test_dates_may_not_lie_in_the_future(self) -> None:
        done = self.client.post(NEW, order_form_data(
            planned_start="2999-01-01"))
        self.assertEqual(done.status_code, 302)
        Order.objects.all().delete()
        order = make_order(self.kl, started=past(4))
        self.refused(self.change(order, started="2999-01-01"), "started")
        self.assertEqual(
            self.change(order, ended="2999-01-01").status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.started, past(4))
        self.assertIsNone(order.ended)

    def test_posted_extra_fields_are_ignored_on_edit(self) -> None:
        order = make_order(self.kl)
        for value in ("-1", "two", "3"):
            with self.subTest(value=value):
                done = self.change(
                    order, steps_total=value, ended="2025-03-04",
                    cancelled="on", failed="on")
                self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.stages.count(), 0)
        self.assertIsNone(order.ended)
        self.assertFalse(order.cancelled)
        self.assertFalse(order.failed)

    def test_the_substance_is_required(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(substance="")),
                     "substance")
        self.assertEqual(Order.objects.count(), 0)

    def test_unknown_substance(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(
            substance="no-such-substance")), "substance")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_substance_is_named_by_its_id_alone(self) -> None:
        for text in ("Aspirin", "CH-0012", "(E)-Zimtsäure", "cinnamic-acid"):
            with self.subTest(text=text):
                self.refused(self.client.post(NEW, order_form_data(
                    substance=text)), "substance")
        self.assertEqual(Order.objects.count(), 0)

    def test_priority_must_be_one_of_the_three(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(
            priority="urgent")), "priority")

    def test_assignee_must_be_an_account(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(
            assignee="99999")), "assignee")

    def test_the_form_keeps_what_was_typed(self) -> None:
        probe = substance_for("Probe")
        done = self.client.post(NEW, order_form_data(
            substance=str(probe.pk), planned_start="2026-11-10",
            priority="urgent"))
        self.refused(done, "priority")
        root = page(done)
        self.assertEqual(field_value(root, "substance"), str(probe.pk))
        self.assertEqual(field_value(root, "planned_start"), "2026-11-10")

    def test_a_refused_form_sends_no_success_message(self) -> None:
        done = self.client.post(NEW, order_form_data(substance=""))
        self.assertEqual(sent_messages(done), [])


class EditTests(FormCase):

    def test_the_form_shows_the_order(self) -> None:
        order = make_order(self.kl, substance="Probe", priority="low",
                           assignee=self.ae, started=past(2),
                           stages=5, done=2, note="Notiz")
        root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(field_value(root, "substance"),
                         str(order.substance_id))
        self.assertEqual(field_value(root, "priority"), "low")
        self.assertEqual(field_value(root, "assignee"), str(self.ae.pk))
        self.assertEqual(field_value(root, "started"), past(2).isoformat())
        for gone in ("planned_start", "ended", "cancelled", "failed",
                     "steps_total", "sequence", "start_step", "steps_done",
                     "report", "qc_list"):
            self.assertIsNone(field_value(root, gone), gone)
        self.assertEqual(field_value(root, "note"), "Notiz")

    def test_changing_an_order(self) -> None:
        order = make_order(self.kl, substance="Probe")
        self.client.force_login(self.ae)
        done = self.client.post(order_url(order, "edit"), edit_data(
            order, priority="high", note="Geändert"))
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.priority, "high")
        self.assertEqual(order.note, "Geändert")
        self.assertFalse(order.cancelled)
        self.assertEqual(order.state, "planned")
        self.assertEqual(order.created_by, self.kl)
        self.assertEqual(order.number, "P-001")
        text = page(self.client.get(order_url(order))).text()
        self.assertIn(f"Auftrag {order.number} gespeichert.", text)

    def test_a_change_is_recorded_with_its_user(self) -> None:
        order = make_order(self.kl, substance="Probe")
        self.client.post(order_url(order, "edit"),
                         edit_data(order, priority="high"))
        newest = order.history.first()
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(order.history.count(), 2)

    def test_a_refused_edit_changes_nothing(self) -> None:
        order = make_order(self.kl, substance="Probe", started=past(5))
        aspirin = substance_for("Aspirin")
        done = self.client.post(order_url(order, "edit"), edit_data(
            order, started="2999-01-01", substance=str(aspirin.pk)))
        self.refused(done, "started")
        order.refresh_from_db()
        self.assertEqual(order.substance.name, "Probe")
        self.assertEqual(order.started, past(5))
        self.assertEqual(order.history.count(), 1)

    def test_posted_closing_flags_are_ignored_on_edit(self) -> None:
        order = make_order(self.kl, started=past(1))
        done = self.change(order, cancelled="on", failed="on",
                           ended="2025-03-04", note="Bleibt offen")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.state, order.cancelled, order.failed,
                          order.ended, order.note),
                         ("running", False, False, None, "Bleibt offen"))

        cancelled = make_order(self.kl, cancelled=True)
        self.assertEqual(
            self.change(cancelled, note="Immer noch verworfen").status_code,
            302)
        cancelled.refresh_from_db()
        self.assertEqual(cancelled.state, "cancelled")


class StagePlanningTests(FormCase):
    """Stages by hand and stage planning (task-tracker: Order forms)."""

    def mark_done(self, order: Order, position: int, moment=None) -> None:
        stage = order.stages.get(position=position)
        done_run(stage)
        with frozen(moment or berlin(2026, 11, 5)):
            done = self.client.post(
                f"/orders/{order.number}/stages/{stage.pk}/done/")
        self.assertEqual(done.status_code, 302)

    def remove(self, stage: Any) -> Any:
        forget_messages(self.client)
        return self.client.post(stage_remove_url(stage))

    def assertErrorMessage(self, response: Any) -> None:
        self.assertEqual([m.level for m in sent_messages(response)],
                         [constants.ERROR])

    def test_steps_by_hand(self) -> None:
        """Scenario: Steps by hand."""
        self.assertEqual(self.create().status_code, 302)
        order = self.only_order()
        self.assertEqual(order.stages.count(), 0)
        add_free_stages(self.client, order, 3)
        self.client.post(order_url(order, "start"))
        first = order.stages.get(position=1)
        with frozen(berlin(2026, 11, 5)):
            self.client.post(
                f"/orders/{order.number}/stages/{first.pk}/skip/")
        self.mark_done(order, 2, berlin(2026, 11, 6))
        order = self.only_order()
        self.assertEqual(order.stages.count(), 3)
        self.assertEqual([e for e, _d in order_stages(order)], [None] * 3)
        self.assertEqual([stage.tasks.filter(kind="run").count()
                          for stage in stages_of(order)], [1, 1, 1])
        self.assertEqual(
            [stage.status for stage in stages_of(order)],
            ["skipped", "done", "open"])
        self.assertEqual(done_days(order),
                         [None, date(2026, 11, 6), None])

    def test_stages_done_left_alone_keep_their_dates(self) -> None:
        """Requirement: Order forms (those done before keep their
        dates)."""
        order = make_order(self.kl, started=past(1), stages=3)
        self.mark_done(order, 1, berlin(2026, 11, 5))
        self.mark_done(order, 2, berlin(2026, 11, 5))
        with frozen(berlin(2026, 11, 9)):
            self.change(order, note="Another day")
        self.assertEqual(done_days(self.only_order()),
                         [date(2026, 11, 5), date(2026, 11, 5), None])

    def test_composer_adds_stages_at_the_end(self) -> None:
        """Requirement: Stages put together by hand (appending keeps
        earlier stages as they are)."""
        order = make_order(self.kl, started=past(1), stages=2)
        self.mark_done(order, 1, berlin(2026, 11, 5))
        first = [s.pk for s in order.stages.order_by("position")]
        add_free_stages(self.client, order, 2)
        order = self.only_order()
        stages = list(order.stages.order_by("position"))
        self.assertEqual([s.position for s in stages], [1, 2, 3, 4])
        self.assertEqual([s.pk for s in stages[:2]], first)
        self.assertEqual(done_days(order),
                         [date(2026, 11, 5), None, None, None])

    def test_composer_removes_untouched_last_stages(self) -> None:
        """Requirement: Stages put together by hand (removing untouched
        last stages)."""
        order = make_order(self.kl, started=past(1), stages=4)
        self.mark_done(order, 1)
        first = [s.pk for s in order.stages.order_by("position")]
        for stage in reversed(stages_of(order)[2:]):
            self.remove(stage)
        stages = list(self.only_order().stages.order_by("position"))
        self.assertEqual([s.pk for s in stages], first[:2])

    def test_composer_removes_every_stage_when_planned(self) -> None:
        """Requirement: Stages put together by hand (planned order may
        drop back to none)."""
        order = make_order(self.kl, stages=3)
        for stage in reversed(stages_of(order)):
            self.remove(stage)
        self.assertEqual(self.only_order().stages.count(), 0)

    def test_a_removed_stage_is_recorded_in_its_history(self) -> None:
        """Requirement: Order record (stages keep a change history)."""
        from tasks.models import Stage
        order = make_order(self.kl, stages=3)
        removed = order.stages.get(position=3)
        self.remove(removed)
        self.assertEqual(
            Stage.history.filter(id=removed.pk).first().history_type,
            "-")

    def test_composer_cannot_remove_a_stage_done(self) -> None:
        """Requirement: Stages put together by hand (not a stage that is
        not untouched)."""
        order = make_order(self.kl, started=past(1), stages=3)
        self.mark_done(order, 1)
        self.assertErrorMessage(self.remove(stages_of(order)[0]))
        self.assertEqual(self.only_order().stages.count(), 3)

    def test_the_edit_form_has_no_steps_total(self) -> None:
        order = make_order(self.kl, stages=5, done=2)
        root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(field_value(root, "steps_total"))
        self.assertIsNone(field_value(root, "sequence"))
        self.assertIsNone(field_value(root, "steps_done"))


class SequenceFieldTests(FormCase):
    """The sequence choice (task-tracker: Order forms)."""

    def options(self, path: str) -> dict[str, str]:
        select = page(self.client.get(path)).find("select",
                                                  name="sequence")
        self.assertIsNotNone(select, "the form has no sequence choice")
        return {o.get("value"): o.text() for o in select.find_all("option")}

    def expected_choices(self, order: Order | None = None) -> set[str]:
        """The sequence keys the form offers: none, every non-withdrawn
        sequence, and ``order``'s own sequence if it has one."""
        keys = set(Sequence.objects.filter(withdrawn=False)
                   .values_list("key", flat=True))
        if order is not None and order.sequence_id is not None:
            keys.add(order.sequence.key)
        return {"", *keys}

    def test_the_choice_offers_the_sequences_by_id_and_title(self) -> None:
        """Requirement: Order forms (a choice of the usable sequences,
        by ID and title, or none; title does not switch with
        language)."""
        options = self.options(NEW)
        self.assertEqual(set(options), self.expected_choices())
        for key in ("SEQ-0001", "SEQ-0002"):
            with self.subTest(key=key):
                self.assertIn(key, options[key])
        self.assertIn("Aspirin aus Wintergrünöl", options["SEQ-0001"])
        self.assertEqual(field_value(page(self.client.get(NEW)),
                                     "sequence"), "")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_options = self.options(NEW)
        self.assertIn("Aspirin aus Wintergrünöl", en_options["SEQ-0001"])

    def test_unusable_sequences_are_not_offered_and_are_refused(self) -> None:
        """Requirement: Order forms (offer usable sequences only, and
        refuse an unusable one on a save that plans the stages anew);
        Procedure records (usable sequence)."""
        from collection.models import ScopeEntry
        from .collection_support import make_sequence, make_step
        empty_seq = make_sequence("SEQ-0901", target="Acetylsalicylic acid",
                                  title="Empty")
        broken_seq = make_sequence("SEQ-0902", target="Acetylsalicylic acid",
                                   title="Broken")
        make_step(broken_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0004", position=1), position=1)
        make_step(broken_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0002", position=1), position=2)
        wrong_target = make_sequence(
            "SEQ-0903", target="Acetylsalicylic acid", title="Wrong target")
        make_step(wrong_target, ScopeEntry.objects.get(
            procedure__key="OSDB-0001", position=1), position=1)
        withdrawn_proc_seq = make_sequence(
            "SEQ-0904", target="(E)-Cinnamic acid", title="Withdrawn proc")
        make_step(withdrawn_proc_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0007", position=1), position=1)
        make_step(withdrawn_proc_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0008", position=1), position=2)
        withdraw("OSDB-0007")
        choices = set(self.options(NEW))
        for bad in (empty_seq, broken_seq, wrong_target, withdrawn_proc_seq):
            with self.subTest(unusable=bad.key):
                self.assertNotIn(bad.key, choices)
                self.refused(self.create(sequence=bad.key,
                                         substance=str(bad.target_id)),
                             "sequence")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_sequence_using_a_withdrawn_entry_is_refused(self) -> None:
        self.assertIn("SEQ-0001", self.options(NEW))
        withdraw_entry("OSDB-0001")
        self.assertNotIn("SEQ-0001", self.options(NEW))
        self.refused(self.create(sequence="SEQ-0001"), "sequence")
        self.assertFalse(Order.objects.exists())

    def test_a_sequence_without_stages_has_an_unusable_sequence_error(
            self) -> None:
        from .collection_support import make_sequence

        empty = make_sequence("SEQ-0901", target="Acetylsalicylic acid",
                              title="Leer")
        response = self.create(sequence=empty.key,
                               substance=str(empty.target_id))
        self.assertFalse(Order.objects.exists())
        self.refused(response, "sequence")
        self.assertIn(f"Der Syntheseweg {empty.key} ist nicht verwendbar.",
                      errors_at(page(response), "sequence"))

    def test_existing_order_keeps_a_sequence_that_became_unusable(
            self) -> None:
        """Requirement: Order forms (names the sequence without offering to
        change it; save keeps an unusable sequence)."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        before = order_stages(order)
        withdraw("OSDB-0001")
        root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(root.find("select", name="sequence"))
        self.assertIn("SEQ-0001", root.text())
        done = self.change(order, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order_stages(order), before)

    def test_the_choice_offers_no_withdrawn_sequence(self) -> None:
        """Requirement: Order forms (the sequences that are not
        withdrawn)."""
        withdraw("SEQ-0001")
        choices = set(self.options(NEW))
        self.assertEqual(choices, self.expected_choices())
        self.assertNotIn("SEQ-0001", choices)
        self.assertIn("SEQ-0002", choices)

    def test_the_edit_form_names_the_sequence_without_a_choice(self) -> None:
        """Requirement: Order forms (edit form names the order's sequence
        without offering to change it, holds no steps total)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(root.find("select", name="sequence"))
        self.assertIsNone(root.find("input", name="sequence"))
        self.assertIsNone(field_value(root, "steps_total"))
        self.assertIn("SEQ-0002", root.text())

        withdraw("SEQ-0002")
        w_root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(w_root.find("select", name="sequence"))
        self.assertIn("SEQ-0002", w_root.text())

    def test_the_total_is_ignored_with_a_sequence(self) -> None:
        """Requirement: Order forms (with a sequence the field is
        ignored)."""
        self.create(sequence="SEQ-0001", steps_total="7")
        self.assertEqual(self.only_order().stages.count(), 2)
        order = self.only_order()
        self.change(order, steps_total="1")
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_the_stages_come_from_the_sequence(self) -> None:
        """Scenario: Stages from a sequence."""
        done = self.create(sequence="SEQ-0002", steps_total="7")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(order_stages(self.only_order()), [
            (("OSDB-0004", 1), None),
            (("OSDB-0009", 1), None)])

    def test_an_unknown_sequence(self) -> None:
        """Requirement: Order forms (invalid input shows the form
        again)."""
        self.refused(self.create(sequence="SEQ-9999"), "sequence")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_withdrawn_sequence_is_refused_when_new(self) -> None:
        """Requirement: Order forms (a withdrawn sequence is refused when
        new, and ignored when posted on edit)."""
        withdraw("SEQ-0001")
        self.refused(self.create(sequence="SEQ-0001"), "sequence")
        self.assertEqual(Order.objects.count(), 0)
        order = make_order(self.kl, stages=2)
        before = order_stages(order)
        self.assertEqual(len(before), 2)
        done = self.change(order, sequence="SEQ-0001")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertIsNone(order.sequence)
        self.assertEqual(order_stages(order), before)

    def test_a_withdrawn_sequence_is_kept_by_a_save(self) -> None:
        """Scenario: Sequence gone from the collection (through the
        form)."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        withdraw("SEQ-0001")
        done = self.change(order, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order_stages(order), [
            (("OSDB-0001", 1), None),
            (("OSDB-0002", 1), None)])

    def test_the_route_stays(self) -> None:
        """Scenario: The route stays."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        before = order_stages(order)
        done = self.change(order, sequence="SEQ-0001", note="Neu")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0002")
        self.assertEqual(order.note, "Neu")
        self.assertEqual(order_stages(order), before)

    def test_clearing_sequence_and_steps_total_ignored_on_edit(self) -> None:
        """Requirement: Order forms (ignores a posted sequence or steps
        total)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        before = order_stages(order)
        done = self.change(order, sequence="", steps_total="1", note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0002")
        self.assertEqual(order_stages(order), before)

        plain = make_order(self.kl, started=past(1))
        self.assertEqual(
            self.change(plain, sequence="SEQ-0001", steps_total="3"
                        ).status_code, 302)
        plain.refresh_from_db()
        self.assertIsNone(plain.sequence)
        self.assertEqual(plain.stages.count(), 0)

    def test_a_save_that_leaves_the_sequence_changes_no_stage(self) -> None:
        """Requirement: Order record (a save that leaves the sequence as
        it was leaves the stages' entries)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        before = order_stages(order)
        change_entry("OSDB-0009")
        done = self.change(order, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order_stages(order), before)
        self.assertEqual(order.note, "Nur eine Notiz")


class ConsistencyTests(FormCase):
    """The review's cases: the posted form under the locks, the admin
    and the history of a stage's position."""

    def test_a_posted_form_locks_the_order(self) -> None:
        """Requirement: Order record (an edit form locks the order's row
        and writes without the advisory lock)."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        order = make_order(self.kl, substance="Probe")
        with CaptureQueriesContext(connection) as queries:
            done = self.client.post(order_url(order, "edit"),
                                    edit_data(order, note="locked"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get(pk=order.pk).note, "locked")
        sqls = [q["sql"] for q in queries]
        self.assertFalse(
            any("pg_advisory_xact_lock" in s.lower() for s in sqls))
        self.assertTrue(any(
            '"tasks_order"' in s and "FOR UPDATE" in s.upper()
            for s in sqls))

    def test_the_admin_shows_the_sequence_and_stages_read_only(
            self) -> None:
        """Requirement: Order forms (only the order form changes an order's
        sequence and stages, so its rules hold)."""
        from . import make_user
        staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        order = make_order(self.kl, substance="Probe", stages=2)
        self.client.force_login(staff)
        html = self.client.get(
            f"/admin/tasks/order/{order.pk}/change/").content.decode()
        self.assertNotIn('name="sequence"', html)
        self.assertNotIn('name="stages-0-done_on"', html)
        self.assertNotIn('name="stages-0-position"', html)
        self.assertNotIn('name="stages-0-name"', html)

    def test_a_position_change_shows_in_the_history(self) -> None:
        """Requirement: Order page (the history lists the stages'
        changes)."""
        order = make_order(self.kl, substance="Probe", stages=2)
        last = order.stages.get(position=2)
        last.position = 3
        last.save()
        text = history_text(page(self.client.get(order_url(order))))
        self.assertIn("Stufe 3", text)


class ProductBatchTests(FormCase):
    """Requirement: Order forms (edit form ignores a posted end date
    even when the order has a stage and product batch)."""

    def test_posted_ended_is_ignored_even_with_product_batch(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        make_product_batch(order)
        done = self.change(order, ended="2025-03-04", note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        self.assertEqual(order.state, "running")
        self.assertEqual(order.note, "Notiz")


class WriteOffTests(FormCase):
    """Requirement: Order record (a save that does not close the order
    keeps the flask)."""

    def running(self, **fields) -> Order:
        return make_order(self.kl, "CH-0012", started=past(1), stages=2,
                          **fields)

    def test_posted_closing_fields_do_not_touch_the_flask(self) -> None:
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        done = self.change(order, ended="2025-03-04", failed="on",
                           cancelled="on", note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))
        self.assertEqual(flask.movements.count(), 1)

    def test_a_save_that_does_not_close_the_order_keeps_the_flask(
            self) -> None:
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        self.change(order, note="Notiz")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))


class BatchBoundStages(FormCase):
    """Requirement: Order record and Order forms (the substance and the
    start step of an order whose stages made a batch or took a
    withdrawal)."""

    def test_the_substance_is_fixed_once_a_stage_made_a_batch(self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=2)
        aspirin = substance_for("Aspirin")
        probe = substance_for("Probe")
        self.assertEqual(self.change(order, substance=str(aspirin.pk)
                                     ).status_code, 302)
        order.refresh_from_db()
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=1)))
        edit_root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(edit_root.find(("select", "input"),
                                         name="substance"))
        self.assertIsNone(edit_root.find("input", name="show_all"))
        done = self.change(order, substance=str(probe.pk), note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.substance, aspirin)
        self.assertEqual(order.note, "Notiz")

    def remove(self, stage: Any) -> Any:
        forget_messages(self.client)
        return self.client.post(stage_remove_url(stage))

    def test_composer_cannot_remove_a_stage_whose_run_made_a_batch(
            self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=3)
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=3)))
        res = self.remove(order.stages.get(position=3))
        self.assertEqual([m.level for m in sent_messages(res)],
                         [constants.ERROR])
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 3)

    def test_composer_cannot_remove_a_stage_whose_run_took_a_withdrawal(
            self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=3)
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        make_withdrawal(self.kl, vessel,
                        run_of(order.stages.get(position=3)), "0.5")
        res = self.remove(order.stages.get(position=3))
        self.assertEqual([m.level for m in sent_messages(res)],
                         [constants.ERROR])
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 3)

    def test_composer_may_remove_stages_whose_runs_did_nothing(
            self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=3)
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=1)))
        for pos in (3, 2):
            res = self.remove(order.stages.get(position=pos))
            self.assertNotIn(constants.ERROR,
                             [m.level for m in sent_messages(res)])
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 1)

    def test_the_start_step_is_fixed_once_a_stage_made_a_batch(self) -> None:
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        first = order.stages.get(position=1)
        batch = make_batch(self.kl, substance=first.products()[0],
                           run=run_of(first))
        make_vessel(self.kl, batch, amount="1")
        done = self.change(self.only_order(), start_step="2")
        self.assertEqual(done.status_code, 200)
        self.assertIn("start_step", context_form(done).errors)
        self.assertEqual(self.only_order().start_step, 1)

    def test_a_save_that_leaves_the_plan_may_follow_a_batch(self) -> None:
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        first = order.stages.get(position=1)
        make_batch(self.kl, substance=first.products()[0],
                   run=run_of(first))
        done = self.change(self.only_order(), note="Notiz")
        self.assertEqual(done.status_code, 302)


class FailedOrderTests(FormCase):
    """Requirement: Order record and Order forms (editing a failed order;
    posted failed ignored on edit)."""

    def test_a_failed_order_needs_no_product_batch(self) -> None:
        """Requirement: Order record (a failed order has no product
        batch)."""
        order = make_order(self.kl, "Aspirin", started=past(1),
                           ended=past(2), stages=2, failed=True)
        done = self.change(order, note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.note, order.state), ("Notiz", "failed"))

    def test_posted_failed_is_ignored_on_edit(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        done = self.change(order, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.failed, order.ended, order.state),
                         (False, None, "running"))


class LabMadeTests(TestCase):
    """Requirement: Order forms (lab-made substances without the
    synthesised group)."""

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL")
        self.client.force_login(self.kl)

    def _options(self, query: str = "") -> tuple[Any, dict[str, Any]]:
        root = page(self.client.get(f"{NEW}{query}"))
        select = root.find("select", name="substance")
        return root, {o.get("value"): o for o in select.find_all("option")
                      if o.get("value")}

    def test_synthesised_group_alone_is_not_lab_made(self) -> None:
        synthesised = make_group("Synthesised")
        intermediates = make_group("Intermediates", parent=synthesised)
        make_substance("Group only root", group=synthesised)
        make_substance("Group only child", group=intermediates)
        root, options = self._options()
        self.assertIsNone(root.find("input", name="show_all"))
        for opt in options.values():
            self.assertNotIn("data-lab-made", opt.attrs)

    def test_lab_made_marks_article_product_and_made_batch(self) -> None:
        from vocabulary.models import ReactionType
        synthesised = make_group("Synthesised")
        reagents = make_group("Reagents")
        ReactionType.objects.get_or_create(label="Acylation")

        with_article = make_substance("With article", group=reagents)
        make_article(with_article, "CH-0901")

        with_product = make_substance("With product", group=reagents)
        active = make_procedure("OSDB-0901")
        active_entry = make_entry(active, "a >> b", position=1)
        make_entry_substance(active_entry, with_product, "product", 1)

        with_made_batch = make_substance("With made batch", group=reagents)
        make_batch(self.kl, substance=with_made_batch, source="made")

        in_synth_only = make_substance("In synth only", group=synthesised)
        make_batch(self.kl, substance=in_synth_only, source="bought")
        withdrawn_proc = make_procedure("OSDB-0902", withdrawn=True)
        e_wproc = make_entry(withdrawn_proc, "a >> b", position=1)
        make_entry_substance(e_wproc, in_synth_only, "product", 1)
        withdrawn_entry = make_entry(active, "c >> d", position=2,
                                     withdrawn=True)
        make_entry_substance(withdrawn_entry, in_synth_only, "product", 1)

        root, options = self._options()
        for sub in (with_article, with_product, with_made_batch):
            self.assertEqual(options[str(sub.pk)].get("data-lab-made"), "1")
        self.assertNotIn("data-lab-made", options[str(in_synth_only.pk)].attrs)
        self.assertEqual(field_value(root, "show_all"), "")

        initial_other, _ = self._options(f"?substance={in_synth_only.pk}")
        self.assertEqual(field_value(initial_other, "show_all"), "on")


class ReplanningTests(FormCase):
    """Replanning guards and stage-work preservation (task-tracker: Order
    record, Order forms)."""

    def remove(self, stage: Any) -> Any:
        forget_messages(self.client)
        return self.client.post(stage_remove_url(stage))

    def test_replanning_keeps_stage_work(self) -> None:
        """Scenario: Replanning keeps stage work."""
        from tasks.models import ChecklistItem, Task
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        asa = substance_for("Acetylsalicylic acid")
        self.assertEqual(
            self.create(substance=str(asa.pk), route="sequence",
                        sequence="SEQ-0001", start_step="1").status_code,
            302)
        order = self.only_order()
        stage2 = order.stages.get(position=2)
        analytics = add_task(order, "analytics", stage=stage2)
        item = ChecklistItem.objects.create(
            task=analytics, text="1H-NMR", position=1)

        done = self.change(order, start_step="2")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.stages.count(), 1)
        new_stage = order.stages.get(position=1)
        analytics.refresh_from_db()
        self.assertEqual(analytics.stage, new_stage)
        item.refresh_from_db()
        self.assertEqual(item.task, analytics)
        self.assertIsNone(item.stage_id)

        item.done_on = past(2)
        item.done_by = self.kl
        item.save()
        self.refused(self.change(order, start_step="1"))
        order.refresh_from_db()
        self.assertEqual(order.start_step, 2)
        self.assertEqual(order.stages.count(), 1)

        item.done_on = None
        item.done_by = None
        item.save()
        self.assertEqual(
            self.change(order, sequence="", steps_total="").status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order.stages.count(), 1)
        self.assertEqual(Task.objects.get(pk=analytics.pk).stage, new_stage)

    def test_replanning_refused_while_a_stage_is_not_open(self) -> None:
        from tasks.models import Stage
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        for status in ("in_progress", "waiting", "done", "failed", "skipped"):
            with self.subTest(status=status):
                Order.objects.all().delete()
                self.create(sequence="SEQ-0001")
                order = self.only_order()
                stage = order.stages.get(position=1)
                stage.status = status
                if status == "done":
                    stage.done_on = past(2)
                stage.save()
                self.refused(self.change(order, start_step="2"))
                self.assertEqual(order.stages.count(), 2)
                self.assertEqual(Stage.objects.get(pk=stage.pk).status,
                                 status)

    def test_replanning_moves_checklist_and_run_with_work_from_removed_stage(
            self) -> None:
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.assertEqual(self.create(sequence="SEQ-0001").status_code, 302)
        order = self.only_order()
        first, removed = stages_of(order)
        item = ChecklistItem.objects.create(
            stage=removed, text="Spektrum prüfen", position=1)
        empty_runs = [run_of(removed).pk, add_run(removed).pk]
        run = add_run(removed)
        child = add_task(order, parent=run, title="Probe vorbereiten")

        self.assertEqual(self.change(order, start_step="2").status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.start_step, 2)
        self.assertEqual(stages_of(order), [first])
        item.refresh_from_db()
        self.assertEqual(item.stage, first)
        self.assertIsNone(item.task_id)
        self.assertIsNone(item.done_on)
        self.assertIsNone(item.done_by_id)
        run.refresh_from_db()
        self.assertEqual(run.stage, first)
        child.refresh_from_db()
        self.assertEqual(child.parent, run)
        self.assertFalse(Task.objects.filter(pk__in=empty_runs).exists())

    def test_replanning_refused_for_non_open_task_or_ticked_stage_item(
            self) -> None:
        from tasks.models import ChecklistItem
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        stage1, stage2 = order.stages.order_by("position")
        sub = add_task(order, "analytics", stage=stage2, status="in_progress")
        self.refused(self.change(order, start_step="2"))
        self.assertEqual(order.stages.count(), 2)

        sub.status = "open"
        sub.save()
        chk = ChecklistItem.objects.create(
            stage=stage2, text="Check", position=1,
            done_on=past(2), done_by=self.kl)
        self.refused(self.change(order, start_step="2"))
        self.assertEqual(order.stages.count(), 2)
        chk.done_on = None
        chk.done_by = None
        chk.save()
        self.assertEqual(self.change(order, start_step="2").status_code, 302)
        sub.refresh_from_db()
        self.assertEqual(sub.stage, stage1)

    def test_composer_refuses_removing_stage_with_task_or_checklist_item(
            self) -> None:
        """Requirement: Stages put together by hand (removal only takes
        untouched stages, so nothing moves)."""
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Probe", stages=3)
        _stage1, stage2, stage3 = order.stages.order_by("position")
        sub = add_task(order, "analytics", stage=stage3)
        res1 = self.remove(stage3)
        self.assertEqual([m.level for m in sent_messages(res1)],
                         [constants.ERROR])
        self.assertEqual(order.stages.count(), 3)
        sub.delete()

        ChecklistItem.objects.create(
            stage=stage3, text="Stage 3 check", position=1)
        res2 = self.remove(stage3)
        self.assertEqual([m.level for m in sent_messages(res2)],
                         [constants.ERROR])
        self.assertEqual(order.stages.count(), 3)
        self.assertEqual(stage2.tasks.filter(kind="analytics").count(), 0)

    def test_removing_every_stage_is_refused_with_stage_checklist_item(
            self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Probe", stages=1)
        stage1 = order.stages.get()
        ChecklistItem.objects.create(stage=stage1, text="Open check",
                                     position=1)
        res = self.remove(stage1)
        self.assertEqual([m.level for m in sent_messages(res)],
                         [constants.ERROR])
        self.assertEqual(order.stages.count(), 1)


class RunPlanningTests(FormCase):
    """Runs of the stages a save plans (task-tracker: Order record, Order
    forms)."""

    def runs(self, stage: Any) -> list[Any]:
        return list(stage.tasks.filter(kind="run").order_by("position"))

    def assertEmptyRun(self, run: Any) -> None:
        self.assertEqual(
            (run.status, run.title, run.assignee_id, run.note,
             run.journal_entry_id, run.parent_id),
            ("open", "", None, "", None, None))
        self.assertEqual(run.batches.count(), 0)
        self.assertEqual(run.withdrawals.count(), 0)
        self.assertEqual(run.children.count(), 0)
        self.assertEqual(run.checklist.count(), 0)

    def remove(self, stage: Any) -> Any:
        forget_messages(self.client)
        return self.client.post(stage_remove_url(stage))

    def assertErrorMessage(self, response: Any) -> None:
        self.assertEqual([m.level for m in sent_messages(response)],
                         [constants.ERROR])

    def test_every_stage_added_by_hand_gets_one_open_run(self) -> None:
        """Requirement: Order record (every stage added gets one run)."""
        order = make_order(self.kl)
        add_free_stages(self.client, order, 3)
        order = self.only_order()
        for stage in order.stages.order_by("position"):
            with self.subTest(position=stage.position):
                (run,) = self.runs(stage)
                self.assertEmptyRun(run)

    def test_the_stages_of_a_sequence_get_a_run_each(self) -> None:
        """Scenario: Steps from a sequence (each holding one `open`
        run)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        stages = list(order.stages.order_by("position"))
        self.assertEqual(len(stages), 2)
        for stage in stages:
            (run,) = self.runs(stage)
            self.assertEmptyRun(run)

    def test_a_stage_added_later_gets_a_run_the_others_keep_theirs(
            self) -> None:
        order = make_order(self.kl)
        add_free_stages(self.client, order, 2)
        order = self.only_order()
        before = {stage.position: [r.pk for r in self.runs(stage)]
                  for stage in order.stages.all()}
        add_free_stages(self.client, order, 2)
        after = {stage.position: [r.pk for r in self.runs(stage)]
                 for stage in self.only_order().stages.all()}
        self.assertEqual({k: v for k, v in after.items() if k <= 2}, before)
        self.assertEqual([len(after[3]), len(after[4])], [1, 1])

    def test_a_save_adds_no_run_to_a_stage_that_holds_none(self) -> None:
        """Requirement: Tasks of an order (a stage may hold none)."""
        order = make_order(self.kl)
        add_free_stages(self.client, order, 2)
        order = self.only_order()
        for run in self.runs(order.stages.get(position=1)):
            run.delete()
        self.change(order, note="Notiz")
        self.assertEqual(add_free_stage(self.client, order).status_code, 302)
        order = self.only_order()
        self.assertEqual(
            [len(self.runs(stage))
             for stage in order.stages.order_by("position")], [0, 1, 1])

    def test_empty_runs_go_with_their_stage(self) -> None:
        """Scenario: Empty runs go with their stage."""
        from tasks.models import Task
        order = make_order(self.kl)
        add_free_stages(self.client, order, 3)
        order = self.only_order()
        first, second, third = order.stages.order_by("position")
        run_of(second, journal_entry="AE-1/9")
        gone = self.runs(third)[0]
        done = self.remove(third)
        self.assertNotIn(constants.ERROR,
                         [m.level for m in sent_messages(done)])
        self.assertEqual(self.only_order().stages.count(), 2)
        self.assertFalse(Task.objects.filter(pk=gone.pk).exists())
        self.assertEqual(
            Task.objects.filter(order=order, kind="run").count(), 2)
        self.assertErrorMessage(self.remove(second))
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_empty_runs_do_not_keep_a_planned_order_from_zero(
            self) -> None:
        """Requirement: Order record, Stages put together by hand (an empty
        run goes with its stage)."""
        from tasks.models import Task
        order = make_order(self.kl)
        add_free_stages(self.client, order, 2)
        for stage in reversed(stages_of(self.only_order())):
            self.assertNotIn(constants.ERROR,
                             [m.level for m in sent_messages(
                                 self.remove(stage))])
        self.assertEqual(self.only_order().stages.count(), 0)
        self.assertEqual(Task.objects.filter(order=order).count(), 0)

    def test_a_run_with_content_blocks_stage_removal(self) -> None:
        """Requirement: Order record (an empty run is an `open` run
        without title, assignee or note, entry, batch, withdrawal, task or
        checklist item)."""
        from tasks.models import ChecklistItem, Task
        contents = {
            "a title": lambda run: Task.objects.filter(pk=run.pk).update(
                title="Vorversuch"),
            "an assignee": lambda run: Task.objects.filter(
                pk=run.pk).update(assignee=self.ae),
            "a note": lambda run: Task.objects.filter(pk=run.pk).update(
                note="Notiz"),
            "an entry": lambda run: run_of(
                run.stage, journal_entry="AE-1/9"),
            "a batch": lambda run: make_batch(
                self.kl, substance=substance_for("Probe"), run=run),
            "a task": lambda run: add_task(
                run.order, "other", parent=run, title="Extra"),
            "a checklist item": lambda run: ChecklistItem.objects.create(
                task=run, text="Prüfen", position=1),
            "a waiting state": lambda run: Task.objects.filter(
                pk=run.pk).update(status="waiting"),
        }
        for name, give in contents.items():
            with self.subTest(content=name):
                order = make_order(self.kl)
                add_free_stages(self.client, order, 1)
                stage = order.stages.get()
                run = self.runs(stage)[0]
                give(run)
                self.assertErrorMessage(self.remove(stage))
                self.assertEqual(order.stages.count(), 1)

    def test_a_stage_with_a_run_that_is_not_open_cannot_be_removed(
            self) -> None:
        """Requirement: Stages put together by hand (every task under it
        is an empty run)."""
        from tasks.models import Task
        order = make_order(self.kl)
        add_free_stages(self.client, order, 2)
        order = self.only_order()
        stage2 = order.stages.get(position=2)
        run = self.runs(stage2)[0]
        Task.objects.filter(pk=run.pk).update(status="waiting")
        self.assertErrorMessage(self.remove(stage2))
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_a_run_that_is_not_open_blocks_replanning(self) -> None:
        """Requirement: Order record (a save that would plan the stages
        anew is refused while a task under a stage is not `open`)."""
        from tasks.models import Task
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        run = self.runs(order.stages.get(position=1))[0]
        Task.objects.filter(pk=run.pk).update(status="waiting")
        self.refused(self.change(order, start_step="2"))
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_a_task_of_a_run_that_is_not_open_blocks_replanning(
            self) -> None:
        """Requirement: Order record (a save that would plan the stages
        anew is refused while a task under it holds a task that is not
        `open`)."""
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        run = self.runs(order.stages.get(position=2))[0]
        add_task(order, "analytics", parent=run, status="in_progress")
        self.refused(self.change(order, start_step="2"))
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_replanning_removes_the_empty_runs_of_stages_that_go(
            self) -> None:
        from tasks.models import Task
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        gone = self.runs(order.stages.get(position=2))[0]
        kept = self.runs(order.stages.get(position=1))[0]
        self.assertEqual(self.change(order, start_step="2").status_code, 302)
        self.assertFalse(Task.objects.filter(pk=gone.pk).exists())
        self.assertTrue(Task.objects.filter(pk=kept.pk).exists())

    def test_a_stage_whose_run_took_a_withdrawal_is_never_removed(
            self) -> None:
        """Requirement: Order record (a stage one of whose runs has taken
        a withdrawal is never removed)."""
        order = make_order(self.kl)
        add_free_stages(self.client, order, 2)
        order = self.only_order()
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        stage2 = order.stages.get(position=2)
        make_withdrawal(self.kl, vessel, self.runs(stage2)[0], "0.5")
        self.assertErrorMessage(self.remove(stage2))
        self.assertEqual(self.only_order().stages.count(), 2)


class FillingSubstanceTests(FormCase):
    """Substance is hidden and ignored on edit while an ``Abfüllen`` names
    an item (task-tracker: Order record, Order forms)."""

    def test_substance_is_fixed_while_an_abfuellen_names_an_item(self) -> None:
        cinnamic = substance_for("CH-0012")
        aspirin = substance_for("Aspirin")
        item = make_item(self.kl, "CH-0012", substance=cinnamic)
        order = make_order(self.kl, cinnamic, started=past(1), stages=1)
        stage = order.stages.get()
        add_task(order, "filling", stage=stage, item=item, count=5)

        edit_root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(edit_root.find(("select", "input"),
                                         name="substance"))
        self.assertIsNone(edit_root.find("input", name="show_all"))
        done = self.change(order, substance=str(aspirin.pk), note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.substance, cinnamic)
        self.assertEqual(order.note, "Notiz")
