"""Tests of the step a task starts at and the substance it makes
(task-tracker: Task record, Task forms, Task page, Tasks in the
admin)."""

from datetime import date
from typing import Any

from django.db import models
from django.test import override_settings

from tasks.models import Task

from . import (NOT_IN_COLLECTION, context_form, demo_substance, field_value,
               make_task, make_user, make_vessel, make_withdrawal, page,
               substance_for, task_form_data, task_steps, task_url)
from .collection_support import (add_longer_sequences, retarget_seq_0993,
                                 shorten_seq_0993, withdraw)
from .journal_support import step_journal_url
from .task_support import NEW, TaskCase, steps_of

ASA = "Acetylsalicylic acid"
CINNAMIC = "(E)-Cinnamic acid"
THREE = [("OSDB-0990", 1), ("OSDB-0007", 1), ("OSDB-0008", 1)]


def sid(name: str) -> str:
    """The ID (as text) of the saved substance named ``name``."""
    return str(demo_substance(name).pk)


class StartCase(TaskCase):
    """The task case with the base collection and ``longer`` sequences:
    ``SEQ-0001`` of two steps makes ``Acetylsalicylic acid``, and
    ``SEQ-0993`` of three steps and ``SEQ-0994`` of two make
    ``(E)-Cinnamic acid``. ``kl`` is signed in; a form that names a
    sequence without a substance names its target."""

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        add_longer_sequences()

    def entries(self, task: Task) -> list[tuple[str, int] | None]:
        return [entry for entry, _done in task_steps(task)]

    def refused(self, response: Any, *fields: str) -> None:
        """The form is shown again with an error at one of FIELDS."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(any(name in errors for name in fields),
                        f"no error at {fields}: {sorted(errors)}")

    def followed(self, sequence: str = "SEQ-0993", start_step: str = "",
                 **fields: str) -> Task:
        """The only task, made through the form."""
        done = self.create(sequence=sequence, start_step=start_step,
                           **fields)
        self.assertEqual(done.status_code, 302)
        return self.only_task()


class RecordTests(StartCase):

    def test_the_field_is_a_positive_integer_that_is_1_by_default(
            self) -> None:
        """Requirement: Task record (`start_step`, from 1, and 1 for a
        task without a sequence)."""
        field = Task._meta.get_field("start_step")
        self.assertIsInstance(field, (models.PositiveIntegerField,
                                      models.PositiveSmallIntegerField))
        self.assertEqual(field.default, 1)
        self.assertEqual(make_task(self.kl).start_step, 1)

    def test_a_task_that_starts_at_the_second_step(self) -> None:
        """Scenario: A task that starts at the second step."""
        done = self.create(substance=sid(ASA), sequence="SEQ-0001",
                           start_step="2")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task.start_step, 2)
        self.assertEqual(task_steps(task),
                         [(("OSDB-0002", 1), None)])
        self.assertEqual([s.position for s in steps_of(task)], [1])

    def test_the_steps_are_the_sequences_from_the_start(self) -> None:
        """Requirement: Task record (the task's steps become one per
        step of the sequence from `start_step` on, in its order)."""
        wanted = {"": THREE, "1": THREE, "2": THREE[1:], "3": THREE[2:]}
        for start, entries in wanted.items():
            with self.subTest(start_step=start):
                Task.objects.all().delete()
                task = self.followed(start_step=start)
                self.assertEqual(self.entries(task), entries)
                self.assertEqual([s.position for s in steps_of(task)],
                                 list(range(1, len(entries) + 1)))
                self.assertEqual(task.start_step, int(start or 1))

    def test_the_last_step_may_be_the_start(self) -> None:
        """Requirement: Task record (`start_step` at most the number of
        steps)."""
        task = self.followed("SEQ-0001", "2", substance=sid(ASA))
        self.assertEqual(task.steps.count(), 1)

    def test_the_steps_total_is_ignored_with_a_sequence(self) -> None:
        """Requirement: Task forms (with a sequence the field is
        ignored)."""
        task = self.followed(start_step="2", steps_total="7")
        self.assertEqual(task.steps.count(), 2)

    def test_the_start_step_is_ignored_without_a_sequence(self) -> None:
        """Requirement: Task forms (ignored without a sequence); Task
        record (1 for a task without a sequence)."""
        done = self.create(start_step="3", steps_total="2")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task.start_step, 1)
        self.assertEqual(task_steps(task), [(None, None)] * 2)

    def test_the_steps_done_count_the_steps_from_the_start(self) -> None:
        """Requirement: Task record (progress counts the steps from the
        start)."""
        task = self.followed(start_step="2", started="2025-03-01")
        first = steps_of(task)[0]
        done = self.client.post(f"/tasks/{task.number}/steps/{first.pk}/done/")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(
            [step.done_on is not None for step in steps_of(task)],
            [True, False])
        self.assertEqual(task.progress, 50)


class StartStepRuleTests(StartCase):
    """The range of the start step and the sequence's target."""

    def test_a_start_step_beyond_the_sequence(self) -> None:
        """Scenario: A start step beyond the sequence."""
        done = self.create(substance=sid(ASA), sequence="SEQ-0001",
                           start_step="3")
        self.refused(done, "start_step")
        self.assertEqual(Task.objects.count(), 0)

    def test_a_start_step_that_is_no_step(self) -> None:
        """Requirement: Task forms (start step, a whole number, from
        1)."""
        for text in ("0", "-1", "two", "1.5"):
            with self.subTest(start_step=text):
                done = self.create(sequence="SEQ-0993", start_step=text)
                self.refused(done, "start_step")
                self.assertEqual(Task.objects.count(), 0)

    def test_a_sequence_of_another_target(self) -> None:
        """Scenario: A sequence of another target."""
        done = self.create(substance=sid(CINNAMIC), sequence="SEQ-0001")
        self.refused(done, "sequence")
        self.assertEqual(Task.objects.count(), 0)

    def test_the_target_rule_holds_for_every_sequence(self) -> None:
        """Requirement: Task record (its target is the task's
        substance)."""
        for sequence, substance in (("SEQ-0001", "Aspirin"),
                                    ("SEQ-0002", ASA),
                                    ("SEQ-0993", ASA),
                                    ("SEQ-0994", "Aspirin")):
            with self.subTest(sequence=sequence, substance=substance):
                self.refused(self.create(substance=sid(substance),
                                         sequence=sequence), "sequence")
        self.assertEqual(Task.objects.count(), 0)

    def test_the_target_of_the_sequence_is_accepted(self) -> None:
        """Requirement: Task record (its target is the task's
        substance)."""
        for sequence, substance in (
                ("SEQ-0001", ASA),
                ("SEQ-0002", "1-(Biphenyl-4-yl)ethanol"),
                ("SEQ-0993", CINNAMIC),
                ("SEQ-0994", CINNAMIC)):
            with self.subTest(sequence=sequence):
                done = self.create(substance=sid(substance),
                                   sequence=sequence)
                self.assertEqual(done.status_code, 302)
        self.assertEqual(Task.objects.count(), 4)

    def test_a_sequence_set_on_a_task_of_another_substance(self) -> None:
        """Requirement: Task forms (on a save that plans the steps anew a
        sequence whose target is not the task's substance)."""
        task = make_task(self.kl, "Aspirin", steps=2)
        self.refused(self.change(task, sequence="SEQ-0001",
                                 substance=sid("Aspirin")), "sequence")
        task.refresh_from_db()
        self.assertIsNone(task.sequence)
        self.assertEqual(task.steps.count(), 2)
        done = self.change(task, sequence="SEQ-0001", substance=sid(ASA))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_task().sequence.key, "SEQ-0001")

    def test_a_sequence_changed_to_one_of_another_target(self) -> None:
        """Requirement: Task forms (on a save that plans the steps anew
        a sequence whose target is not the task's substance)."""
        task = self.followed()
        done = self.change(task, sequence="SEQ-0001", substance=sid(CINNAMIC))
        self.refused(done, "sequence")
        task = self.only_task()
        self.assertEqual(task.sequence.key, "SEQ-0993")
        self.assertEqual(self.entries(task), THREE)

    def test_a_substance_changed_away_from_the_target(self) -> None:
        """Requirement: Task forms (a substance changed on a task with a
        sequence to another than the sequence's target)."""
        task = self.followed()
        self.refused(self.change(task, substance=sid("Aspirin")), "substance",
                     "sequence")
        task = self.only_task()
        self.assertEqual(task.substance.name, CINNAMIC)
        self.assertEqual(self.entries(task), THREE)

    def test_a_substance_may_change_on_a_task_without_a_sequence(
            self) -> None:
        """Requirement: Task record (a task without a sequence makes any
        substance)."""
        task = make_task(self.kl, "Aspirin", steps=1)
        done = self.change(task, substance=sid(CINNAMIC))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_task().substance.name, CINNAMIC)

    def test_the_range_is_not_checked_without_a_sequence(self) -> None:
        """Requirement: Task forms (a start step above the sequence's
        number of steps, on a save that plans the steps anew)."""
        done = self.create(start_step="99", steps_total="1")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_task().start_step, 1)


class ChangingTheStartTests(StartCase):
    """A save that changes the start step plans the steps anew, under
    the rules for changing the sequence."""

    def booked(self, task: Task) -> Any:
        """The first step of TASK, with a batch it made."""
        first = steps_of(task)[0]
        make_vessel(self.kl, substance=first.products()[0], source="made",
                    task_step=first, unit="g", amount="2", flask=True)
        return first

    def test_changing_the_start_step_replaces_the_steps(self) -> None:
        """Requirement: Task record (a save that changes `start_step`
        plans the steps anew)."""
        task = self.followed(start_step="3")
        done = self.change(task, start_step="2")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task.start_step, 2)
        self.assertEqual(task_steps(task), [
            (("OSDB-0007", 1), None),
            (("OSDB-0008", 1), None)])
        self.change(task, start_step="1")
        task = self.only_task()
        self.assertEqual((task.start_step, self.entries(task)),
                         (1, THREE))

    def test_changing_the_sequence_keeps_the_posted_start(self) -> None:
        """Requirement: Task record (when it sets or changes either,
        the steps become one per step of the sequence from
        `start_step`)."""
        task = self.followed(start_step="2")
        done = self.change(task, sequence="SEQ-0994")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual((task.sequence.key, task.start_step), (
            "SEQ-0994", 2))
        self.assertEqual(self.entries(task), [("OSDB-0008", 1)])

    def test_setting_a_sequence_with_a_start_step(self) -> None:
        """Requirement: Task record (a sequence set replaces the steps
        from `start_step` on)."""
        task = make_task(self.kl, CINNAMIC, steps=5)
        done = self.change(task, sequence="SEQ-0993", start_step="2")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task.start_step, 2)
        self.assertEqual(self.entries(task), THREE[1:])

    def test_clearing_the_sequence_gives_plain_steps_from_1(self) -> None:
        """Requirement: Task record (1 for a task without a sequence;
        when it clears the sequence the steps become plain)."""
        task = self.followed(start_step="2")
        done = self.change(task, sequence="", steps_total="3")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task.start_step, 1)
        self.assertEqual(task_steps(task), [(None, None)] * 3)

    def test_a_start_step_changed_beyond_a_shorter_sequence(self) -> None:
        """Requirement: Task forms (a start step above the sequence's
        number of steps, on a save that plans the steps anew)."""
        task = self.followed()
        shorten_seq_0993()
        self.refused(self.change(task, start_step="3"), "start_step")
        task = self.only_task()
        self.assertEqual((task.start_step, self.entries(task)),
                         (1, THREE))

    def test_no_change_of_the_start_step_with_a_step_done(self) -> None:
        """Requirement: Task forms (a start step changed on a task with
        a step done)."""
        task = self.followed(started="2025-03-01")
        first = steps_of(task)[0]
        self.assertEqual(
            self.client.post(f"/tasks/{task.number}/steps/{first.pk}/done/"
                             ).status_code, 302)
        before = task_steps(task)
        self.refused(self.change(task, start_step="2"), "start_step")
        task = self.only_task()
        self.assertEqual((task.start_step, task_steps(task)), (1, before))

    def test_no_change_with_a_batch_made(self) -> None:
        """Requirement: Task record (a save may change `start_step` only
        while no step has made a batch)."""
        task = self.followed()
        self.booked(task)
        self.refused(self.change(task, start_step="2"), "start_step")
        task = self.only_task()
        self.assertEqual((task.start_step, self.entries(task)),
                         (1, THREE))

    def test_no_change_with_a_withdrawal_taken(self) -> None:
        """Requirement: Task record (a save may change `start_step` only
        while no step has taken a withdrawal)."""
        task = self.followed()
        vessel = make_vessel(
            self.kl, substance=steps_of(task)[1].substrates()[0],
            unit="g", amount="5")
        make_withdrawal(self.kl, vessel, steps_of(task)[1], "1")
        self.refused(self.change(task, start_step="2"), "start_step")
        self.assertEqual(self.only_task().start_step, 1)

    def test_no_change_with_a_journal_entry_named(self) -> None:
        """Requirement: Task forms (a start step changed on a task with
        a step naming a journal entry)."""
        task = self.followed()
        done = self.client.post(step_journal_url(steps_of(task)[0]),
                                {"journal_entry": "AE-1/9"})
        self.assertEqual(done.status_code, 302)
        self.refused(self.change(task, start_step="2"), "start_step")
        self.assertEqual(self.only_task().start_step, 1)

    def test_a_start_step_kept_is_no_change(self) -> None:
        """Requirement: Task record (a save that leaves `sequence` and
        `start_step` as they were leaves the steps)."""
        task = self.followed(start_step="2", started="2025-03-01")
        first = steps_of(task)[0]
        self.assertEqual(
            self.client.post(f"/tasks/{task.number}/steps/{first.pk}/done/"
                             ).status_code, 302)
        before = task_steps(task)
        done = self.change(task, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual(task_steps(task), before)
        self.assertEqual((task.start_step, task.note), (2, "Nur eine Notiz"))

    def test_a_plan_outlives_a_shorter_sequence(self) -> None:
        """Scenario: A plan outlives a shorter sequence."""
        task = self.followed(start_step="3")
        before = task_steps(task)
        self.assertEqual(self.entries(task), THREE[2:])
        shorten_seq_0993()
        done = self.change(task, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual((task.start_step, task.note), (3, "Nur eine Notiz"))
        self.assertEqual(task_steps(task), before)

    def test_a_plan_outlives_a_retargeted_sequence(self) -> None:
        """Requirement: Task record (other saves keep a plan whose
        sequence the collection has since changed, whatever its
        target)."""
        task = self.followed(start_step="3")
        before = task_steps(task)
        retarget_seq_0993()
        done = self.change(task, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual((task.start_step, task.substance.name),
                         (3, CINNAMIC))
        self.assertEqual(task_steps(task), before)

    def test_a_plan_outlives_a_withdrawn_sequence(self) -> None:
        """Requirement: Task record (a task keeps its steps after the
        sequence is withdrawn)."""
        task = self.followed("SEQ-0001", "2", substance=sid(ASA))
        withdraw("SEQ-0001")
        done = self.change(task, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual((task.start_step, task.sequence.key),
                         (2, "SEQ-0001"))
        self.assertEqual(self.entries(task), [("OSDB-0002", 1)])


class FormTests(StartCase):
    """The form's field and what the planning list fills in."""

    def test_the_new_form_fills_in_the_sequence_and_the_start(self) -> None:
        """Scenario: Filled in from the planning list."""
        asa = sid(ASA)
        root = page(self.client.get(
            f"{NEW}?substance={asa}&sequence=SEQ-0001&start_step=2"))
        self.assertEqual(field_value(root, "substance"), asa)
        self.assertEqual(field_value(root, "sequence"), "SEQ-0001")
        self.assertEqual(field_value(root, "start_step"), "2")

    def test_a_form_filled_in_from_the_list_saves(self) -> None:
        """Scenario: Filled in from the planning list (the form posts
        as it is)."""
        asa = sid(ASA)
        root = page(self.client.get(
            f"{NEW}?substance={asa}&sequence=SEQ-0001&start_step=2"))
        done = self.client.post(NEW, task_form_data(**{
            name: field_value(root, name) or ""
            for name in ("substance", "sequence", "start_step")}))
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual((task.sequence.key, task.start_step), (
            "SEQ-0001", 2))

    def test_the_form_has_the_start_step_field_with_its_label(self) -> None:
        """Requirement: Task forms (start step, `Beginn ab Stufe`)."""
        root = page(self.client.get(NEW))
        self.assertIsNotNone(root.find(("input", "select"),
                                       name="start_step"))
        self.assertIn("Beginn ab Stufe", root.text())
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertIn("Start at step", page(self.client.get(NEW)).text())

    def test_the_edit_form_shows_the_start_step(self) -> None:
        """Requirement: Task forms (start step)."""
        task = self.followed(start_step="2")
        root = page(self.client.get(task_url(task, "edit")))
        self.assertEqual(field_value(root, "start_step"), "2")
        self.assertEqual(field_value(root, "sequence"), "SEQ-0993")
        self.assertEqual(field_value(root, "steps_total"), "2")


class PageTests(StartCase):
    """The task page (task-tracker: Task page)."""

    def show(self, task: Task) -> Any:
        self.client.logout()
        response = self.client.get(task_url(task))
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_the_page_shows_where_the_task_starts(self) -> None:
        """Requirement: Task page (the sequence's ID links to its page,
        followed by `ab Stufe <k>` when its `start_step` is above 1)."""
        task = self.followed("SEQ-0001", "2", substance=sid(ASA))
        root = self.show(task)
        self.assertIn("SEQ-0001 ab Stufe 2", root.text())
        self.assertEqual(
            [a.get("href") for a in root.find_all("a")
             if a.text() == "SEQ-0001"],
            ["/sequences/SEQ-0001/"])
        self.assertEqual(
            root.find_all("a", href="/sequences/seq-0001/"), [])

    def test_the_page_shows_where_the_task_starts_in_english(self) -> None:
        """Requirement: Task page (`from step <k>`)."""
        task = self.followed("SEQ-0001", "2", substance=sid(ASA))
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.assertIn("SEQ-0001 from step 2", self.show(task).text())

    def test_a_task_from_the_first_step_shows_no_start(self) -> None:
        """Requirement: Task page (when its `start_step` is above 1)."""
        task = self.followed("SEQ-0001", "1", substance=sid(ASA))
        text = self.show(task).text()
        self.assertIn("SEQ-0001", text)
        self.assertNotIn("ab Stufe", text)

    def test_a_task_without_a_sequence_shows_no_start(self) -> None:
        """Requirement: Task page (a task with a sequence shows the
        sequence's ID)."""
        task = make_task(self.kl, CINNAMIC, steps=2)
        self.assertNotIn("ab Stufe", self.show(task).text())

    def test_the_steps_listed_are_those_from_the_start(self) -> None:
        """Requirement: Task page (a task with steps lists them in
        order)."""
        task = self.followed(start_step="2")
        items = self.show(task).find("ol").find_all("li")
        self.assertEqual(
            [[a.get("href") for a in item.find_all("a")] for item in items],
            [["/procedures/OSDB-0007/"], ["/procedures/OSDB-0008/"]])
        self.assertIn("OSDB-0007", items[0].text())
        self.assertIn("OSDB-0008", items[1].text())
        self.assertIn("SEQ-0993 ab Stufe 2", self.show(task).text())

    def test_a_withdrawn_sequence_keeps_the_start_on_the_page(
            self) -> None:
        """Requirement: Task page (a withdrawn sequence links with the
        mark `zurückgezogen`)."""
        task = self.followed("SEQ-0001", "2", substance=sid(ASA))
        withdraw("SEQ-0001")
        root = self.show(task)
        text = root.text()
        self.assertIn("zurückgezogen", text)
        self.assertNotIn(NOT_IN_COLLECTION["de"], text)
        self.assertIn("ab Stufe 2", text)
        self.assertEqual(
            [a.get("href") for a in root.find_all("a")
             if a.text() == "SEQ-0001"],
            ["/sequences/SEQ-0001/"])


class AdminBase(StartCase):
    """The admin's change page of a task and the form it posts."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True,
                               is_superuser=True)

    def change_page(self, task: Task) -> Any:
        self.client.force_login(self.staff)
        return self.client.get(f"/admin/tasks/task/{task.pk}/change/")

    def posted(self, response: Any, **over: Any) -> dict[str, Any]:
        """The change page's form as it stands, with OVER applied: every
        field of the form, and the empty management form of the
        steps."""
        form = response.context["adminform"].form
        data: dict[str, Any] = {}
        for name in form.fields:
            value = form[name].value()
            if value is True:
                data[name] = "on"
            elif value not in (None, False):
                data[name] = (value.isoformat()
                              if isinstance(value, date) else value)
            elif value is None:
                data[name] = ""
        data.update({"steps-TOTAL_FORMS": "0", "steps-INITIAL_FORMS": "0",
                     "steps-MIN_NUM_FORMS": "0",
                     "steps-MAX_NUM_FORMS": "1000"})
        data.update(over)
        return data


class AdminTests(AdminBase):
    """Requirement: Tasks in the admin (the plan read-only; the same
    refusal of a substance change)."""

    def test_the_plan_shows_read_only(self) -> None:
        """Scenario: The plan read-only in the admin (the sequence and
        the start step show read-only)."""
        task = self.followed(start_step="2")
        html = self.change_page(task).content.decode()
        self.assertNotIn('name="sequence"', html)
        self.assertNotIn('name="start_step"', html)
        self.assertIn("field-sequence", html)
        self.assertIn("field-start_step", html)

    def test_a_save_in_the_admin_as_it_stands(self) -> None:
        """Scenario: The plan read-only in the admin (a post that
        changes nothing is saved)."""
        task = self.followed(start_step="2")
        response = self.change_page(task)
        done = self.client.post(
            f"/admin/tasks/task/{task.pk}/change/",
            self.posted(response, note="Aus dem Admin"))
        self.assertEqual(done.status_code, 302)
        task = self.only_task()
        self.assertEqual((task.note, task.start_step, task.sequence.key),
                         ("Aus dem Admin", 2, "SEQ-0993"))

    def test_no_revert_from_the_history(self) -> None:
        """Requirement: Tasks in the admin (`start_step` read-only:
        reverting to a past version, which would restore it without
        planning the steps, is refused)."""
        task = self.followed(start_step="2")
        first = task.history.order_by("history_id").first()
        task.start_step = 1
        task.save()
        self.client.force_login(self.staff)
        path = (f"/admin/tasks/task/{task.pk}/history/"
                f"{first.history_id}/")
        shown = self.client.get(path)
        self.assertEqual(shown.status_code, 200)
        done = self.client.post(path, self.posted(shown))
        self.assertEqual(done.status_code, 403)
        self.assertEqual(Task.objects.get(pk=task.pk).start_step, 1)

    def test_the_admin_refuses_another_substance(self) -> None:
        """Scenario: The plan read-only in the admin."""
        from registry.models import Substance
        task = self.followed(start_step="2")
        response = self.change_page(task)
        done = self.client.post(
            f"/admin/tasks/task/{task.pk}/change/",
            self.posted(response, substance=Substance.objects.get(
                name="Aspirin").pk))
        self.assertEqual(done.status_code, 200)
        self.assertTrue(
            done.context["adminform"].form.errors
            or "errornote" in done.content.decode())
        task = self.only_task()
        self.assertEqual(task.substance.name, CINNAMIC)
        self.assertEqual(task.start_step, 2)

    def test_the_admin_changes_the_substance_of_a_task_without_a_sequence(
            self) -> None:
        """Requirement: Tasks in the admin (a substance changed on a
        task with a sequence is refused, not on one without)."""
        from registry.models import Substance
        task = make_task(self.kl, "Aspirin", steps=1)
        response = self.change_page(task)
        done = self.client.post(
            f"/admin/tasks/task/{task.pk}/change/",
            self.posted(response, substance=Substance.objects.get(
                name=CINNAMIC).pk))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Task.objects.get().substance.name, CINNAMIC)


class AdminClosingTests(AdminBase):
    """Requirement: Tasks in the admin (a save that ends, fails or
    cancels a task writes off its flasks, and a substance changed on a
    task one of whose steps made a batch is refused)."""

    def running(self) -> Task:
        return make_task(self.kl, "Aspirin", started=date(2025, 3, 1),
                         steps=2)

    def post(self, task: Task, **over: Any) -> Any:
        response = self.change_page(task)
        return self.client.post(
            f"/admin/tasks/task/{task.pk}/change/",
            self.posted(response, **over))

    def newest(self, vessel: Any) -> Any:
        return vessel.movements.order_by("-pk").first()

    def test_ending_through_the_admin(self) -> None:
        """Scenario: Ending through the admin."""
        from decimal import Decimal

        from django.utils import timezone

        from inventory.bookings import transfer

        from . import make_place
        from .task_support import make_product_batch
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        done = self.post(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        task.refresh_from_db()
        self.assertEqual((task.state, task.ended),
                         ("ended", date(2025, 3, 4)))
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date),
                         ("remainder", Decimal("50"),
                          timezone.localdate()))

    def test_ending_with_a_product_batch_writes_the_flask_off(self) -> None:
        from decimal import Decimal

        from inventory.bookings import transfer

        from . import make_place
        from .task_support import make_product_batch
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        done = self.post(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        self.assertEqual(self.newest(flask).kind, "remainder")

    def test_cancelling_with_a_rest_is_refused_in_the_admin(self) -> None:
        from decimal import Decimal

        from .task_support import make_product_batch
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        done = self.post(task, cancelled="on")
        self.assertEqual(done.status_code, 200)
        self.assertTrue(done.context["adminform"].form.errors)
        task.refresh_from_db()
        self.assertEqual(task.state, "running")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))

    def test_an_end_without_a_product_batch_is_an_error_at_the_end(
            self) -> None:
        from decimal import Decimal

        from . import make_batch, substance_for
        task = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("4-Acetylbiphenyl"),
            task_step=task.steps.get(position=1))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        done = self.post(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        self.assertIn("ended", done.context["adminform"].form.errors)
        task.refresh_from_db()
        self.assertIsNone(task.ended)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)

    def test_a_save_that_closes_nothing_keeps_the_flask(self) -> None:
        from decimal import Decimal

        from .task_support import make_product_batch
        task = self.running()
        flask = make_product_batch(task, "2", "g", flask=True
                                   ).vessels.get()
        done = self.post(task, note="Aus dem Admin")
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))

    def test_the_admin_refuses_another_substance_once_a_step_made_a_batch(
            self) -> None:
        from registry.models import Substance

        from . import make_batch
        task = self.running()
        make_batch(self.kl, substance=task.substance,
                   task_step=task.steps.get(position=1))
        done = self.post(task, substance=Substance.objects.get(
            name=CINNAMIC).pk)
        self.assertEqual(done.status_code, 200)
        self.assertIn("substance", done.context["adminform"].form.errors)
        task.refresh_from_db()
        self.assertEqual(task.substance.name, "Aspirin")

    def test_ending_through_the_admin_finishes_unfinished_stages(
            self) -> None:
        from . import berlin, frozen
        from .task_support import make_product_batch
        task = make_task(self.kl, "CH-0012", started=date(2025, 3, 1),
                         steps=3)
        step1, step2, _step3 = steps_of(task)
        step1.status = "skipped"
        step1.save()
        step2.status = "failed"
        step2.save()
        make_product_batch(task)
        with frozen(berlin(2026, 11, 4)):
            done = self.post(task, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        steps = steps_of(task)
        self.assertEqual([s.status for s in steps],
                         ["skipped", "failed", "done"])
        self.assertEqual([s.done_on for s in steps],
                         [None, None, date(2026, 11, 4)])

    def test_the_admin_refuses_another_substance_with_filling_item(
            self) -> None:
        from registry.models import Substance

        from . import add_subtask, make_item
        cinnamic = demo_substance(CINNAMIC)
        item = make_item(self.kl, "CH-0012", substance=cinnamic)
        task = make_task(self.kl, cinnamic, started=date(2025, 3, 1), steps=1)
        add_subtask(task, "filling", step=steps_of(task)[0], item=item,
                    count=5)
        done = self.post(task, substance=Substance.objects.get(
            name="Aspirin").pk)
        self.assertEqual(done.status_code, 200)
        self.assertIn("substance", done.context["adminform"].form.errors)
        task.refresh_from_db()
        self.assertEqual(task.substance, cinnamic)
