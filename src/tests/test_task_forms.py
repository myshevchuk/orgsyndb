"""Tests of the task forms (task-tracker: Task forms, Task record)."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.test import TestCase, override_settings
from django.utils import timezone

from collection.models import Sequence
from inventory.bookings import record_batch, transfer
from inventory.models import Vessel
from tasks.models import Task

from . import (add_subtask, berlin, context_form, done_days, edit_data,
               field_value, frozen, make_article, make_batch, make_group,
               make_item, make_place, make_substance, make_task, make_user,
               make_vessel, make_withdrawal, page, past, sent_messages,
               substance_for, task_form_data, task_steps, task_url)
from .collection_support import (change_entry, make_entry,
                                 make_entry_substance, make_procedure,
                                 withdraw, withdraw_entry)
from .test_inventory_dialogs import errors_at
from .task_support import NEW, TaskCase, history_text, make_product_batch

FIELDS = {"substance", "show_all", "priority", "assignee", "started",
          "sequence", "start_step", "steps_total", "note"}
EDIT_ONLY = {"ended", "cancelled", "failed"}


class FormCase(TaskCase):

    def setUp(self) -> None:
        super().setUp()
        for text in ("Aspirin", "Probe", "CH-0012"):
            substance_for(text)

    def only_task(self) -> Task:
        return Task.objects.get()

    def refused(self, response, field: str | None = None) -> None:
        """The form is shown again with errors, and nothing changed."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(errors, "the form shows no error")
        if field is not None:
            self.assertIn(field, errors)


class CreateTests(FormCase):

    def test_creating_a_task(self) -> None:
        """Scenario: Creating a task."""
        cinnamic = substance_for("CH-0012")
        done = self.client.post(NEW, task_form_data(
            substance=str(cinnamic.pk), priority="high",
            assignee=str(self.ae.pk)))
        task = self.only_task()
        self.assertRegex(task.number, r"^T-\d{3,}$")
        self.assertEqual(task.state, "planned")
        self.assertEqual(task.created_by, self.kl)
        self.assertEqual(task.substance, cinnamic)
        self.assertEqual(task.priority, "high")
        self.assertEqual(task.assignee, self.ae)
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        text = page(self.client.get(task_url(task))).text()
        self.assertIn(f"Aufgabe {task.number} gespeichert.", text)
        self.assertIn("(E)-Zimtsäure", text)

    def test_the_message_is_shown_on_the_page_after_the_redirect(
            self) -> None:
        done = self.client.post(NEW, task_form_data(), follow=True)
        number = self.only_task().number
        self.assertIn(f"Aufgabe {number} gespeichert.",
                      page(done).text())

    def test_the_message_is_english_on_an_english_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        done = self.client.post(NEW, task_form_data(), follow=True)
        number = self.only_task().number
        self.assertIn(f"Task {number} saved.", page(done).text())

    def test_creation_fields_and_edit_flags_are_saved(self) -> None:
        probe = substance_for("Probe")
        self.client.post(NEW, task_form_data(
            substance=str(probe.pk), priority="low", assignee=str(self.ae.pk),
            started="2025-03-02", steps_total="5",
            note="Zeile eins\nZeile zwei"))
        task = self.only_task()
        self.assertEqual(
            (task.substance, task.priority, task.assignee),
            (probe, "low", self.ae))
        self.assertEqual((task.started, task.ended), (past(2), None))
        self.assertEqual(done_days(task), [None] * 5)
        self.assertIn("Zeile zwei", task.note)
        self.assertEqual(task.state, "running")
        done = self.change(task, note="Geändert")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.note, "Geändert")
        self.assertFalse(task.cancelled)

    def test_steps_start_open_without_done_on(self) -> None:
        self.client.post(NEW, task_form_data(steps_total="4"))
        task = self.only_task()
        self.assertEqual(done_days(task), [None] * 4)
        self.assertEqual([s.status for s in task.steps.all()], ["open"] * 4)

    def test_without_a_total_steps_are_empty(self) -> None:
        self.client.post(NEW, task_form_data())
        task = self.only_task()
        self.assertEqual(task.steps.count(), 0)
        self.assertIsNone(task.progress)

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        """Requirement: Task forms (the fields, among them the start
        step and default subtasks)."""
        root = page(self.client.get(NEW))
        substance = root.find("select", name="substance")
        self.assertIsNotNone(substance)
        form = substance.closest("form")
        names = {e.get("name") for e in
                 form.find_all(("input", "select", "textarea"))}
        names.discard("csrfmiddlewaretoken")
        self.assertEqual(names, FIELDS | {"route", "defaults"})

    def test_the_edit_form_keeps_its_fields(self) -> None:
        task = make_task(self.kl)
        root = page(self.client.get(task_url(task, "edit")))
        substance = root.find("select", name="substance")
        self.assertIsNotNone(substance)
        form = substance.closest("form")
        names = {e.get("name") for e in
                 form.find_all(("input", "select", "textarea"))}
        names.discard("csrfmiddlewaretoken")
        self.assertEqual(names, FIELDS | EDIT_ONLY)
        for gone in ("steps_done", "report", "qc_list", "defaults", "route"):
            self.assertNotIn(gone, names)

    def test_priority_choices_and_default(self) -> None:
        root = page(self.client.get(NEW))
        options = root.find("select", name="priority").find_all("option")
        self.assertEqual({o.get("value"): o.text() for o in options},
                         {"high": "hoch", "medium": "mittel",
                          "low": "niedrig"})
        self.assertEqual(field_value(root, "priority"), "medium")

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
        self.client.post(NEW, task_form_data())
        self.assertEqual(self.only_task().created_by, self.ae)


class ValidationTests(FormCase):

    def test_end_before_start(self) -> None:
        """Scenario: End before start."""
        with frozen(berlin(2026, 11, 6)):
            task = make_task(self.kl, started=date(2026, 11, 5), steps=1)
            make_product_batch(task)
            self.refused(self.change(task, ended="2026-11-04"), "ended")
        task.refresh_from_db()
        self.assertEqual(task.started, date(2026, 11, 5))
        self.assertIsNone(task.ended)
        self.assertEqual(task.history.count(), 1)

    def test_end_without_a_start(self) -> None:
        task = make_task(self.kl)
        self.refused(self.change(task, ended="2025-03-04"), "ended")
        task.refresh_from_db()
        self.assertIsNone(task.ended)

    def test_same_day_is_allowed(self) -> None:
        self.client.post(NEW, task_form_data(started="2025-03-04",
                                             steps_total="1"))
        task = self.only_task()
        make_product_batch(task)
        done = self.change(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_task().state, "ended")

    def test_dates_may_not_lie_in_the_future(self) -> None:
        done = self.client.post(NEW, task_form_data(started="2999-01-01"))
        self.refused(done, "started")
        self.assertEqual(Task.objects.count(), 0)
        task = make_task(self.kl, started=past(4))
        self.refused(self.change(task, ended="2999-01-01"), "ended")
        task.refresh_from_db()
        self.assertIsNone(task.ended)

    def test_steps_total_is_at_least_one(self) -> None:
        for value in ("-1", "two"):
            with self.subTest(value=value):
                done = self.client.post(NEW, task_form_data(
                    steps_total=value))
                self.refused(done, "steps_total")
        self.assertEqual(Task.objects.count(), 0)

    def test_the_substance_is_required(self) -> None:
        self.refused(self.client.post(NEW, task_form_data(substance="")),
                     "substance")
        self.assertEqual(Task.objects.count(), 0)

    def test_unknown_substance(self) -> None:
        self.refused(self.client.post(NEW, task_form_data(
            substance="no-such-substance")), "substance")
        self.assertEqual(Task.objects.count(), 0)

    def test_a_substance_is_named_by_its_id_alone(self) -> None:
        for text in ("Aspirin", "CH-0012", "(E)-Zimtsäure", "cinnamic-acid"):
            with self.subTest(text=text):
                self.refused(self.client.post(NEW, task_form_data(
                    substance=text)), "substance")
        self.assertEqual(Task.objects.count(), 0)

    def test_priority_must_be_one_of_the_three(self) -> None:
        self.refused(self.client.post(NEW, task_form_data(
            priority="urgent")), "priority")

    def test_assignee_must_be_an_account(self) -> None:
        self.refused(self.client.post(NEW, task_form_data(
            assignee="99999")), "assignee")

    def test_the_form_keeps_what_was_typed(self) -> None:
        probe = substance_for("Probe")
        done = self.client.post(NEW, task_form_data(
            substance=str(probe.pk), steps_total="4", priority="urgent"))
        self.refused(done, "priority")
        root = page(done)
        self.assertEqual(field_value(root, "substance"), str(probe.pk))
        self.assertEqual(field_value(root, "steps_total"), "4")

    def test_a_refused_form_sends_no_success_message(self) -> None:
        done = self.client.post(NEW, task_form_data(substance=""))
        self.assertEqual(sent_messages(done), [])


class EditTests(FormCase):

    def test_the_form_shows_the_task(self) -> None:
        task = make_task(self.kl, substance="Probe", priority="low",
                         assignee=self.ae, started=past(2),
                         steps=5, done=2, note="Notiz")
        root = page(self.client.get(task_url(task, "edit")))
        self.assertEqual(field_value(root, "substance"),
                         str(task.substance_id))
        self.assertEqual(field_value(root, "priority"), "low")
        self.assertEqual(field_value(root, "assignee"), str(self.ae.pk))
        self.assertEqual(field_value(root, "steps_total"), "5")
        self.assertIsNone(field_value(root, "steps_done"))
        self.assertIsNone(field_value(root, "report"))
        self.assertIsNone(field_value(root, "qc_list"))
        self.assertEqual(field_value(root, "note"), "Notiz")

    def test_changing_a_task(self) -> None:
        task = make_task(self.kl, substance="Probe")
        self.client.force_login(self.ae)
        done = self.client.post(task_url(task, "edit"), edit_data(
            task, priority="high", cancelled="on"))
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual(task.priority, "high")
        self.assertTrue(task.cancelled)
        self.assertEqual(task.state, "cancelled")
        self.assertEqual(task.created_by, self.kl)
        self.assertEqual(task.number, "T-001")
        text = page(self.client.get(task_url(task))).text()
        self.assertIn(f"Aufgabe {task.number} gespeichert.", text)

    def test_a_change_is_recorded_with_its_user(self) -> None:
        task = make_task(self.kl, substance="Probe")
        self.client.post(task_url(task, "edit"),
                         edit_data(task, priority="high"))
        newest = task.history.first()
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(task.history.count(), 2)

    def test_a_refused_edit_changes_nothing(self) -> None:
        task = make_task(self.kl, substance="Probe", started=past(5))
        aspirin = substance_for("Aspirin")
        done = self.client.post(task_url(task, "edit"), edit_data(
            task, ended="2025-03-04", substance=str(aspirin.pk)))
        self.refused(done, "ended")
        task.refresh_from_db()
        self.assertEqual(task.substance.name, "Probe")
        self.assertIsNone(task.ended)
        self.assertEqual(task.history.count(), 1)

    def test_a_cancelled_task_can_be_taken_back(self) -> None:
        task = make_task(self.kl, cancelled=True)
        data = edit_data(task)
        del data["cancelled"]
        self.client.post(task_url(task, "edit"), data)
        task.refresh_from_db()
        self.assertEqual(task.state, "planned")


class StepPlanningTests(FormCase):
    """Steps by hand and step planning (task-tracker: Task forms)."""

    def mark_done(self, task: Task, position: int, moment=None) -> None:
        step = task.steps.get(position=position)
        with frozen(moment or berlin(2026, 11, 5)):
            done = self.client.post(
                f"/tasks/{task.number}/steps/{step.pk}/done/")
        self.assertEqual(done.status_code, 302)

    def test_steps_by_hand(self) -> None:
        """Scenario: Steps by hand."""
        self.assertEqual(self.create(steps_total="3").status_code, 302)
        task = self.only_task()
        self.client.post(task_url(task, "start"))
        self.mark_done(task, 1, berlin(2026, 11, 5))
        self.assertEqual(task.steps.count(), 3)
        self.assertEqual([e for e, _d in task_steps(task)], [None] * 3)
        self.mark_done(task, 2, berlin(2026, 11, 6))
        self.assertEqual(done_days(self.only_task()),
                         [date(2026, 11, 5), date(2026, 11, 6), None])

    def test_steps_done_left_alone_keep_their_dates(self) -> None:
        """Requirement: Task forms (those done before keep their
        dates)."""
        task = make_task(self.kl, started=past(1), steps=3)
        self.mark_done(task, 1, berlin(2026, 11, 5))
        self.mark_done(task, 2, berlin(2026, 11, 5))
        with frozen(berlin(2026, 11, 9)):
            self.change(task, note="Another day")
        self.assertEqual(done_days(self.only_task()),
                         [date(2026, 11, 5), date(2026, 11, 5), None])

    def test_the_steps_total_adds_steps_at_the_end(self) -> None:
        """Requirement: Task forms (steps are added, not done)."""
        task = make_task(self.kl, started=past(1), steps=2)
        self.mark_done(task, 1, berlin(2026, 11, 5))
        first = [s.pk for s in task.steps.order_by("position")]
        self.change(task, steps_total="4")
        task = self.only_task()
        steps = list(task.steps.order_by("position"))
        self.assertEqual([s.position for s in steps], [1, 2, 3, 4])
        self.assertEqual([s.pk for s in steps[:2]], first)
        self.assertEqual(done_days(task),
                         [date(2026, 11, 5), None, None, None])

    def test_the_steps_total_removes_the_last_steps(self) -> None:
        """Requirement: Task forms (the last ones removed)."""
        task = make_task(self.kl, started=past(1), steps=4)
        self.mark_done(task, 1)
        first = [s.pk for s in task.steps.order_by("position")]
        self.change(task, steps_total="2")
        steps = list(self.only_task().steps.order_by("position"))
        self.assertEqual([s.pk for s in steps], first[:2])

    def test_an_empty_total_removes_every_step(self) -> None:
        """Requirement: Task forms (an empty total removes them all)."""
        self.create(steps_total="3")
        task = self.only_task()
        self.change(task, steps_total="")
        self.assertEqual(self.only_task().steps.count(), 0)

    def test_a_removed_step_is_recorded_in_its_history(self) -> None:
        """Requirement: Task record (steps keep a change history)."""
        from tasks.models import TaskStep
        self.create(steps_total="3")
        task = self.only_task()
        removed = task.steps.get(position=3)
        self.change(task, steps_total="2")
        self.assertEqual(
            TaskStep.history.filter(id=removed.pk).first().history_type,
            "-")

    def test_the_total_cannot_remove_a_step_done(self) -> None:
        """Requirement: Task forms (the last ones removed, not non-open
        ones)."""
        task = make_task(self.kl, started=past(1), steps=3)
        self.mark_done(task, 1)
        self.refused(self.change(task, steps_total=""))
        self.assertEqual(self.only_task().steps.count(), 3)

    def test_the_edit_form_shows_the_steps_total(self) -> None:
        task = make_task(self.kl, steps=5, done=2)
        root = page(self.client.get(task_url(task, "edit")))
        self.assertEqual(field_value(root, "steps_total"), "5")
        self.assertIsNone(field_value(root, "steps_done"))


class SequenceFieldTests(FormCase):
    """The sequence choice (task-tracker: Task forms)."""

    def options(self, path: str) -> dict[str, str]:
        select = page(self.client.get(path)).find("select",
                                                  name="sequence")
        self.assertIsNotNone(select, "the form has no sequence choice")
        return {o.get("value"): o.text() for o in select.find_all("option")}

    def expected_choices(self, task: Task | None = None) -> set[str]:
        """The sequence keys the form offers: none, every non-withdrawn
        sequence, and ``task``'s own sequence if it has one."""
        keys = set(Sequence.objects.filter(withdrawn=False)
                   .values_list("key", flat=True))
        if task is not None and task.sequence_id is not None:
            keys.add(task.sequence.key)
        return {"", *keys}

    def test_the_choice_offers_the_sequences_by_id_and_title(self) -> None:
        """Requirement: Task forms (a choice of the usable sequences,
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
        """Requirement: Task forms (offer usable sequences only, and
        refuse an unusable one on a save that plans the steps anew);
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
        self.assertEqual(Task.objects.count(), 0)

    def test_a_sequence_using_a_withdrawn_entry_is_refused(self) -> None:
        self.assertIn("SEQ-0001", self.options(NEW))
        withdraw_entry("OSDB-0001")
        self.assertNotIn("SEQ-0001", self.options(NEW))
        self.refused(self.create(sequence="SEQ-0001"), "sequence")
        self.assertFalse(Task.objects.exists())

    def test_a_sequence_without_steps_has_an_unusable_sequence_error(
            self) -> None:
        from .collection_support import make_sequence

        empty = make_sequence("SEQ-0901", target="Acetylsalicylic acid",
                              title="Leer")
        response = self.create(sequence=empty.key,
                               substance=str(empty.target_id))
        self.assertFalse(Task.objects.exists())
        self.refused(response, "sequence")
        self.assertIn(f"Der Syntheseweg {empty.key} ist nicht verwendbar.",
                      errors_at(page(response), "sequence"))

    def test_existing_task_keeps_a_sequence_that_became_unusable(
            self) -> None:
        """Requirement: Task forms (keeping a sequence the task already
        has that is no longer usable)."""
        self.create(sequence="SEQ-0001", started="2025-03-01")
        task = self.only_task()
        before = task_steps(task)
        withdraw("OSDB-0001")
        choices = set(self.options(task_url(task, "edit")))
        self.assertIn("SEQ-0001", choices)
        done = self.change(task, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.note, "Bleibt")
        self.assertEqual(task.sequence.key, "SEQ-0001")
        self.assertEqual(task_steps(task), before)

    def test_the_choice_offers_no_withdrawn_sequence(self) -> None:
        """Requirement: Task forms (the sequences that are not
        withdrawn)."""
        withdraw("SEQ-0001")
        choices = set(self.options(NEW))
        self.assertEqual(choices, self.expected_choices())
        self.assertNotIn("SEQ-0001", choices)
        self.assertIn("SEQ-0002", choices)

    def test_the_choice_keeps_a_withdrawn_sequence_of_the_task(
            self) -> None:
        """Requirement: Task forms (keeping a withdrawn sequence the
        task already has)."""
        self.create(sequence="SEQ-0001")
        task = self.only_task()
        withdraw("SEQ-0001")
        path = task_url(task, "edit")
        choices = set(self.options(path))
        self.assertEqual(choices, self.expected_choices(task))
        self.assertIn("SEQ-0001", choices)
        self.assertIn("SEQ-0002", choices)
        self.assertEqual(field_value(page(self.client.get(path)),
                                     "sequence"), "SEQ-0001")
        other = make_task(self.kl)
        other_choices = set(self.options(task_url(other, "edit")))
        self.assertEqual(other_choices, self.expected_choices(other))
        self.assertNotIn("SEQ-0001", other_choices)
        self.assertIn("SEQ-0002", other_choices)

    def test_the_edit_form_shows_the_sequence(self) -> None:
        self.create(sequence="SEQ-0002")
        task = self.only_task()
        root = page(self.client.get(task_url(task, "edit")))
        self.assertEqual(field_value(root, "sequence"), "SEQ-0002")
        self.assertEqual(field_value(root, "steps_total"), "2")

    def test_the_total_is_ignored_with_a_sequence(self) -> None:
        """Requirement: Task forms (with a sequence the field is
        ignored)."""
        self.create(sequence="SEQ-0001", steps_total="7")
        self.assertEqual(self.only_task().steps.count(), 2)
        task = self.only_task()
        self.change(task, steps_total="1")
        self.assertEqual(self.only_task().steps.count(), 2)

    def test_the_steps_come_from_the_sequence(self) -> None:
        """Scenario: Steps from a sequence."""
        done = self.create(sequence="SEQ-0002", steps_total="7")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(task_steps(self.only_task()), [
            (("OSDB-0004", 1), None),
            (("OSDB-0009", 1), None)])

    def test_an_unknown_sequence(self) -> None:
        """Requirement: Task forms (invalid input shows the form
        again)."""
        self.refused(self.create(sequence="SEQ-9999"), "sequence")
        self.assertEqual(Task.objects.count(), 0)

    def test_a_withdrawn_sequence_is_refused_when_new(self) -> None:
        """Requirement: Task forms (a withdrawn sequence the task did
        not have)."""
        withdraw("SEQ-0001")
        self.refused(self.create(sequence="SEQ-0001"), "sequence")
        self.assertEqual(Task.objects.count(), 0)
        task = make_task(self.kl, steps=2)
        before = task_steps(task)
        self.assertEqual(len(before), 2)
        self.refused(self.change(task, sequence="SEQ-0001"), "sequence")
        task.refresh_from_db()
        self.assertIsNone(task.sequence)
        self.assertEqual(task_steps(task), before)

    def test_a_withdrawn_sequence_is_kept_by_a_save(self) -> None:
        """Scenario: Sequence gone from the collection (through the
        form)."""
        self.create(sequence="SEQ-0001", started="2025-03-01")
        task = self.only_task()
        withdraw("SEQ-0001")
        done = self.change(task, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task.note, "Bleibt")
        self.assertEqual(task.sequence.key, "SEQ-0001")
        self.assertEqual(task_steps(task), [
            (("OSDB-0001", 1), None),
            (("OSDB-0002", 1), None)])

    def test_a_sequence_with_work_done(self) -> None:
        """Scenario: A sequence with work done."""
        self.create(sequence="SEQ-0002", started="2025-03-01")
        task = self.only_task()
        step1 = task.steps.get(position=1)
        self.client.post(f"/tasks/{task.number}/steps/{step1.pk}/done/")
        task = self.only_task()
        before = task_steps(task)
        done = self.change(task, sequence="SEQ-0001")
        self.refused(done, "sequence")
        task = self.only_task()
        self.assertEqual(task.sequence.key, "SEQ-0002")
        self.assertEqual(task_steps(task), before)

    def test_clearing_a_sequence_with_work_done(self) -> None:
        """Requirement: Task forms (a sequence cleared on a task with a
        step done)."""
        self.create(sequence="SEQ-0002", started="2025-03-01")
        task = self.only_task()
        step1 = task.steps.get(position=1)
        self.client.post(f"/tasks/{task.number}/steps/{step1.pk}/done/")
        task = self.only_task()
        before = task_steps(task)
        self.refused(self.change(task, sequence="", steps_total="2"),
                     "sequence")
        self.assertEqual(task_steps(self.only_task()), before)

    def test_an_edit_can_set_a_sequence_and_then_mark_its_first_step_done(
            self) -> None:
        task = make_task(self.kl, started=past(1))
        done = self.change(task, sequence="SEQ-0001")
        self.assertEqual(done.status_code, 302)
        step1 = task.steps.get(position=1)
        self.client.post(f"/tasks/{task.number}/steps/{step1.pk}/done/")
        self.assertEqual([d is not None for d in done_days(task)],
                         [True, False])

    def test_a_save_that_leaves_the_sequence_changes_no_step(self) -> None:
        """Requirement: Task record (a save that leaves the sequence as
        it was leaves the steps' entries)."""
        self.create(sequence="SEQ-0002")
        task = self.only_task()
        before = task_steps(task)
        change_entry("OSDB-0009")
        done = self.change(task, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task_steps(task), before)
        self.assertEqual(task.note, "Nur eine Notiz")


class ConsistencyTests(FormCase):
    """The review's cases: the posted form under the locks, the admin
    and the history of a step's position."""

    def test_a_posted_form_holds_the_import_lock(self) -> None:
        """Requirement: Task record (the steps of a sequence carry the
        latest accepted import, read under the import lock with them)."""
        from unittest import mock
        task = make_task(self.kl, substance="Probe")
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            done = self.client.post(task_url(task, "edit"),
                                    edit_data(task, note="locked"))
        self.assertEqual(done.status_code, 302)
        self.assertTrue(hold.called)

    def test_the_admin_shows_the_sequence_and_steps_read_only(
            self) -> None:
        """Requirement: Task forms (only the task form changes a task's
        sequence and steps, so its rules hold)."""
        from . import make_user
        staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        task = make_task(self.kl, substance="Probe", steps=2)
        self.client.force_login(staff)
        html = self.client.get(
            f"/admin/tasks/task/{task.pk}/change/").content.decode()
        self.assertNotIn('name="sequence"', html)
        self.assertNotIn('name="steps-0-done_on"', html)
        self.assertNotIn('name="steps-0-position"', html)

    def test_a_position_change_shows_in_the_history(self) -> None:
        """Requirement: Task page (the history lists the steps'
        changes)."""
        task = make_task(self.kl, substance="Probe", steps=2)
        last = task.steps.get(position=2)
        last.position = 3
        last.save()
        text = history_text(page(self.client.get(task_url(task))))
        self.assertIn("Stufe 3", text)


class ProductBatchTests(FormCase):
    """Requirement: Task record (a task that is ended and has not failed
    has a product batch, and a save that would end one without it is
    refused) and Task forms."""

    def running(self, **fields) -> Task:
        return make_task(self.kl, "Aspirin", started=past(1), steps=2,
                         **fields)

    def refused_at(self, response, *fields: str) -> None:
        """The form is shown again with an error at one of ``fields``."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(any(name in errors for name in fields),
                        f"no error at {fields}: {sorted(errors)}")

    def test_ending_needs_a_product_batch(self) -> None:
        """Scenario: Ending needs a product batch (through the form)."""
        task = self.running()
        done = self.change(task, ended="2025-03-04")
        self.refused_at(done, "ended")
        task.refresh_from_db()
        self.assertIsNone(task.ended)
        self.assertEqual(task.history.count(), 1)
        batch = record_batch(self.kl, substance=task.substance, number="KL1",
                             task_step=task.steps.get(position=2),
                             amount=Decimal("2"), unit="g")
        transfer(self.kl, batch.vessels.get(), amount=Decimal("2"),
                 location=make_place("shelf"))
        done = self.change(task, ended="2025-03-04")
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual((task.ended, task.state), (past(4), "ended"))

    def test_only_a_batch_of_the_substance_made_by_a_step_of_the_task_counts(
            self) -> None:
        """Requirement: Task record (its product batches those of the
        batches its steps made whose substance is the task's)."""
        task = self.running()
        other = self.running()
        make_batch(self.kl, substance=substance_for("Probe"),
                   task_step=task.steps.get(position=1))
        make_batch(self.kl, substance=task.substance)
        make_batch(self.kl, substance=task.substance, source="bought",
                   supplier="sigma")
        make_batch(self.kl, substance=task.substance,
                   task_step=other.steps.get(position=1))
        self.refused_at(self.change(task, ended="2025-03-04"), "ended")
        task.refresh_from_db()
        self.assertIsNone(task.ended)

    def test_ending_needs_a_step(self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1))
        self.refused_at(self.change(task, ended="2025-03-04"), "ended")
        task.refresh_from_db()
        self.assertIsNone(task.ended)

    def test_a_task_not_ended_needs_no_batch(self) -> None:
        task = self.running()
        done = self.change(task, note="Notiz")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.note, "Notiz")


class WriteOffTests(FormCase):
    """Requirement: Task record (a save that ends, fails or cancels a
    task writes off what its flasks hold, dated the day it is booked,
    and a refused save writes off nothing)."""

    def running(self, **fields) -> Task:
        return make_task(self.kl, "CH-0012", started=past(1), steps=2,
                         **fields)

    def newest(self, vessel: Vessel):
        return vessel.movements.order_by("-pk").first()

    def test_a_backdated_end_books_the_remainder_today(self) -> None:
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("shelf"))
        done = self.change(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.ended, past(4))
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date),
                         ("remainder", Decimal("50"),
                          timezone.localdate()))

    def test_a_failure_writes_off_an_intermediates_flask(self) -> None:
        task = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            task_step=task.steps.get(position=1))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        warned = self.change(task, ended="2025-03-04", failed="on")
        self.assertEqual(warned.status_code, 200)
        confirm = page(warned).find(
            "input", name="confirm_flasks").get("value")
        done = self.change(task, ended="2025-03-04", failed="on",
                           confirm_flasks=confirm)
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date,
                          latest.note),
                         ("disposal", Decimal("300"),
                          timezone.localdate(),
                          f"Aufgabe {task.number} fehlgeschlagen"))

    def test_cancelling_writes_off_the_flasks(self) -> None:
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        warned = self.change(task, cancelled="on")
        self.assertEqual(warned.status_code, 200)
        confirm = page(warned).find(
            "input", name="confirm_flasks").get("value")
        done = self.change(task, cancelled="on", confirm_flasks=confirm)
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.note),
                         ("disposal", f"Aufgabe {task.number} verworfen"))

    def test_stored_vessels_are_left(self) -> None:
        task = self.running()
        batch = make_product_batch(task, "2", "g", flask=True)
        transfer(self.kl, batch.vessels.get(), amount=Decimal("1.95"),
                 location=make_place("shelf"))
        stored = make_vessel(self.kl, batch, unit="g", amount="1",
                             location="shelf")
        self.change(task, ended="2025-03-04")
        stored.refresh_from_db()
        self.assertEqual(stored.amount, Decimal("1000"))

    def test_a_refused_save_keeps_the_flask(self) -> None:
        """Scenario: A refused save keeps the flask."""
        task = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            task_step=task.steps.get(position=1))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        done = self.change(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        self.assertIn("ended", context_form(done).errors)
        task.refresh_from_db()
        self.assertEqual((task.state, task.ended), ("running", None))
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)

    def test_a_save_that_does_not_close_the_task_keeps_the_flask(
            self) -> None:
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        self.change(task, note="Notiz")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))


class BatchBoundSteps(FormCase):
    """Requirement: Task record and Task forms (the substance, the
    sequence, the start step and the steps total of a task whose steps
    made a batch or took a withdrawal)."""

    def test_the_substance_is_fixed_once_a_step_made_a_batch(self) -> None:
        task = make_task(self.kl, "Probe", started=past(1), steps=2)
        aspirin = substance_for("Aspirin")
        probe = substance_for("Probe")
        self.assertEqual(self.change(task, substance=str(aspirin.pk)
                                     ).status_code, 302)
        task.refresh_from_db()
        make_batch(self.kl, substance=task.substance,
                   task_step=task.steps.get(position=1))
        done = self.change(task, substance=str(probe.pk))
        self.assertEqual(done.status_code, 200)
        self.assertIn("substance", context_form(done).errors)
        task.refresh_from_db()
        self.assertEqual(task.substance, aspirin)
        self.assertEqual(self.change(task, note="Notiz").status_code, 302)

    def test_the_total_cannot_remove_a_step_that_made_a_batch(self) -> None:
        task = make_task(self.kl, "Probe", started=past(1), steps=3)
        make_batch(self.kl, substance=task.substance,
                   task_step=task.steps.get(position=3))
        self.refused(self.change(task, steps_total="2"), "steps_total")
        self.assertEqual(Task.objects.get(pk=task.pk).steps.count(), 3)

    def test_the_total_cannot_remove_a_step_that_took_a_withdrawal(
            self) -> None:
        task = make_task(self.kl, "Probe", started=past(1), steps=3)
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        make_withdrawal(self.kl, vessel, task.steps.get(position=3), "0.5")
        self.refused(self.change(task, steps_total="2"), "steps_total")
        self.assertEqual(Task.objects.get(pk=task.pk).steps.count(), 3)

    def test_the_total_may_remove_steps_that_did_nothing(self) -> None:
        task = make_task(self.kl, "Probe", started=past(1), steps=3)
        make_batch(self.kl, substance=task.substance,
                   task_step=task.steps.get(position=1))
        done = self.change(task, steps_total="1")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Task.objects.get(pk=task.pk).steps.count(), 1)

    def test_the_sequence_is_fixed_once_a_step_made_a_batch(self) -> None:
        """Requirement: Task record (a sequence changes only while no
        step has made a batch or taken a withdrawal)."""
        self.create(sequence="SEQ-0002", started="2025-03-01")
        task = self.only_task()
        first = task.steps.get(position=1)
        make_batch(self.kl, substance=first.products()[0],
                   task_step=first)
        before = task_steps(task)
        for fields in ({"sequence": "SEQ-0001"},
                       {"sequence": "", "steps_total": "2"}):
            with self.subTest(**fields):
                self.refused(self.change(self.only_task(), **fields),
                             "sequence")
                self.assertEqual(task_steps(self.only_task()), before)
        self.assertEqual(self.only_task().sequence.key, "SEQ-0002")

    def test_the_start_step_is_fixed_once_a_step_made_a_batch(self) -> None:
        self.create(sequence="SEQ-0001", started="2025-03-01")
        task = self.only_task()
        first = task.steps.get(position=1)
        make_batch(self.kl, substance=first.products()[0],
                   task_step=first)
        done = self.change(self.only_task(), start_step="2")
        self.assertEqual(done.status_code, 200)
        self.assertEqual(self.only_task().start_step, 1)

    def test_a_sequence_is_fixed_once_a_step_took_a_withdrawal(self) -> None:
        self.create(sequence="SEQ-0002", started="2025-03-01")
        task = self.only_task()
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        make_withdrawal(self.kl, vessel, task.steps.get(position=2), "0.5")
        self.refused(self.change(task, sequence="SEQ-0001"), "sequence")
        self.assertEqual(self.only_task().sequence.key, "SEQ-0002")

    def test_a_save_that_leaves_the_plan_may_follow_a_batch(self) -> None:
        self.create(sequence="SEQ-0002", started="2025-03-01")
        task = self.only_task()
        first = task.steps.get(position=1)
        make_batch(self.kl, substance=first.products()[0],
                   task_step=first)
        done = self.change(self.only_task(), note="Notiz")
        self.assertEqual(done.status_code, 302)


class FailedTaskTests(FormCase):
    """Requirement: Task forms (failed, on the edit form only) and Task
    record."""

    def running(self, **fields) -> Task:
        return make_task(self.kl, "Aspirin", started=past(1), steps=2,
                         **fields)

    def test_a_task_is_failed_through_the_form(self) -> None:
        task = self.running()
        done = self.change(task, ended="2025-03-04", failed="on")
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        task.refresh_from_db()
        self.assertEqual((task.state, task.ended), ("failed", past(4)))
        self.assertFalse(task.needs_follow_up)
        text = page(self.client.get(task_url(task))).text()
        self.assertIn("Fehlgeschlagen", text)

    def test_a_failed_task_needs_no_product_batch(self) -> None:
        """Requirement: Task record (a task that is ended and has not
        failed has a product batch)."""
        task = self.running()
        self.change(task, ended="2025-03-04", failed="on")
        task = Task.objects.get(pk=task.pk)
        done = self.change(task, note="Notiz")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual((task.note, task.state), ("Notiz", "failed"))

    def test_a_task_with_a_product_batch_cannot_be_marked_failed(
            self) -> None:
        """Requirement: Task record (a failed task has no product
        batch)."""
        task = self.running()
        make_product_batch(task)
        done = self.change(task, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 200)
        self.assertTrue(context_form(done).errors)
        task.refresh_from_db()
        self.assertEqual((task.failed, task.ended), (False, None))
        self.assertEqual(task.history.count(), 1)

    def test_a_batch_of_an_intermediate_does_not_stop_a_failure(
            self) -> None:
        task = self.running()
        make_batch(self.kl, substance=substance_for("Probe"),
                   task_step=task.steps.get(position=1))
        done = self.change(task, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 302)

    def test_the_flag_can_be_turned_off(self) -> None:
        task = self.running()
        self.change(task, ended="2025-03-04", failed="on")
        task = Task.objects.get(pk=task.pk)
        data = edit_data(task, ended="")
        del data["failed"]
        self.assertEqual(self.client.post(
            task_url(task, "edit"), data).status_code, 302)
        task.refresh_from_db()
        self.assertEqual((task.failed, task.state), (False, "running"))


class LabMadeTests(TestCase):
    """Requirement: Task forms (lab-made substances without the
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
    """Replanning guards and stage-work preservation (task-tracker: Task
    record, Task forms)."""

    def test_stages_added_to_an_ended_task_are_finished(self) -> None:
        """Requirement: Task record (a save that leaves a task ended
        finishes its stages)."""
        task = make_task(self.kl, started=past(2), steps=2, done=2)
        make_product_batch(task)
        self.assertEqual(self.change(task, ended=str(past(3))).status_code,
                         302)
        done = self.change(self.only_task(), steps_total="3")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            [step.status for step in
             self.only_task().steps.order_by("position")],
            ["done", "done", "done"])

    def test_replanning_keeps_stage_work(self) -> None:
        """Scenario: Replanning keeps stage work."""
        from tasks.models import ChecklistItem, Subtask
        asa = substance_for("Acetylsalicylic acid")
        self.assertEqual(
            self.create(substance=str(asa.pk), route="sequence",
                        sequence="SEQ-0001", start_step="1").status_code,
            302)
        task = self.only_task()
        step2 = task.steps.get(position=2)
        analytics = add_subtask(task, "analytics", step=step2)
        item = ChecklistItem.objects.create(
            subtask=analytics, text="1H-NMR", position=1)

        done = self.change(task, start_step="2")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.steps.count(), 1)
        new_step = task.steps.get(position=1)
        analytics.refresh_from_db()
        self.assertEqual(analytics.step, new_step)
        item.refresh_from_db()
        self.assertEqual(item.subtask, analytics)
        self.assertIsNone(item.step_id)

        item.done_on = past(2)
        item.done_by = self.kl
        item.save()
        self.refused(self.change(task, start_step="1"))
        task.refresh_from_db()
        self.assertEqual(task.start_step, 2)
        self.assertEqual(task.steps.count(), 1)

        item.done_on = None
        item.done_by = None
        item.save()
        self.refused(self.change(task, sequence="", steps_total=""))
        task.refresh_from_db()
        self.assertEqual(task.steps.count(), 1)
        self.assertEqual(Subtask.objects.get(pk=analytics.pk).step, new_step)

    def test_replanning_refused_while_a_stage_is_not_open(self) -> None:
        from tasks.models import TaskStep
        for status in ("in_progress", "waiting", "done", "failed", "skipped"):
            with self.subTest(status=status):
                Task.objects.all().delete()
                self.create(sequence="SEQ-0001")
                task = self.only_task()
                step = task.steps.get(position=1)
                step.status = status
                if status == "done":
                    step.done_on = past(2)
                step.save()
                self.refused(self.change(task, start_step="2"))
                self.refused(self.change(task, sequence="", steps_total="1"))
                self.assertEqual(task.steps.count(), 2)
                self.assertEqual(TaskStep.objects.get(pk=step.pk).status,
                                 status)

    def test_replanning_refused_for_non_open_subtask_or_ticked_stage_item(
            self) -> None:
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Acetylsalicylic acid", steps=2)
        step1, step2 = task.steps.order_by("position")
        sub = add_subtask(task, "analytics", step=step2, status="in_progress")
        self.refused(self.change(task, steps_total="1"))
        self.refused(self.change(task, sequence="SEQ-0001"))
        self.assertEqual(task.steps.count(), 2)

        sub.status = "open"
        sub.save()
        chk = ChecklistItem.objects.create(
            step=step2, text="Check", position=1,
            done_on=past(2), done_by=self.kl)
        self.refused(self.change(task, steps_total="1"))
        self.refused(self.change(task, sequence="SEQ-0001"))
        self.assertEqual(task.steps.count(), 2)
        chk.done_on = None
        chk.done_by = None
        chk.save()
        self.assertEqual(self.change(task, steps_total="1").status_code, 302)
        sub.refresh_from_db()
        self.assertEqual(sub.step, step1)

    def test_removing_trailing_steps_moves_work_to_new_last_step(self) -> None:
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Probe", steps=3)
        step1, step2, step3 = task.steps.order_by("position")
        kept = add_subtask(task, "report", step=step2)
        moved_sub = add_subtask(task, "analytics", step=step3)
        moved_chk = ChecklistItem.objects.create(
            step=step3, text="Step 3 check", position=1)
        done = self.change(task, steps_total="2")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(task.steps.count(), 2)
        kept.refresh_from_db()
        moved_sub.refresh_from_db()
        moved_chk.refresh_from_db()
        self.assertEqual(kept.step, step2)
        self.assertEqual(moved_sub.step, step2)
        self.assertEqual(moved_chk.step, step2)

    def test_removing_every_step_is_refused_with_stage_checklist_item(
            self) -> None:
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Probe", steps=1)
        step1 = task.steps.get()
        ChecklistItem.objects.create(step=step1, text="Open check", position=1)
        self.refused(self.change(task, steps_total=""), "steps_total")
        self.assertEqual(task.steps.count(), 1)


class ClosureAndFillingSubstanceTests(FormCase):
    """Closure to ended finishes unfinished stages; substance is fixed
    while an ``Abfüllen`` names an item (task-tracker: Task record, Task
    forms, Tasks in the admin)."""

    def test_closure_to_ended_through_edit_form_finishes_unfinished_stages(
            self) -> None:
        task = make_task(self.kl, "CH-0012", started=past(1), steps=3)
        step1, step2, step3 = task.steps.order_by("position")
        step1.status = "skipped"
        step1.save()
        step2.status = "in_progress"
        step2.save()
        make_product_batch(task)
        with frozen(berlin(2026, 11, 4)):
            done = self.change(task, ended="2026-11-04")
        self.assertEqual(done.status_code, 302)
        steps = list(task.steps.order_by("position"))
        self.assertEqual([s.status for s in steps],
                         ["skipped", "done", "done"])
        self.assertEqual([s.done_on for s in steps],
                         [None, date(2026, 11, 4), date(2026, 11, 4)])

    def test_substance_is_fixed_while_an_abfuellen_names_an_item(self) -> None:
        cinnamic = substance_for("CH-0012")
        aspirin = substance_for("Aspirin")
        item = make_item(self.kl, "CH-0012", substance=cinnamic)
        task = make_task(self.kl, cinnamic, started=past(1), steps=1)
        step = task.steps.get()
        add_subtask(task, "filling", step=step, item=item, count=5)

        self.refused(self.change(task, substance=str(aspirin.pk)), "substance")
        task.refresh_from_db()
        self.assertEqual(task.substance, cinnamic)
