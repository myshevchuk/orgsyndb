"""Tests of subtasks, checklists, and stage/subtask states
(task-tracker: Subtasks, Checklists, Stage and subtask states)."""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import override_settings

from inventory.bookings import fill, record_batch, reverse
from inventory.models import Movement

from . import (add_subtask, berlin, frozen, make_batch, make_item, make_place,
               make_task, page, past, substance_for, task_url)
from .task_support import TaskCase, steps_of


class SubtaskModelTests(TaskCase):
    """Model fields, depth and kind limits, and filling progress
    (task-tracker: Subtasks)."""

    def test_two_levels_only_and_kind_placement(self) -> None:
        """Scenario: Two levels only."""
        from tasks.models import Subtask
        task = make_task(self.kl, "CH-0012", steps=2)
        step1, step2 = steps_of(task)

        analytics = Subtask(task=task, step=step2, kind="analytics")
        analytics.full_clean()
        analytics.save()

        under_analytics = Subtask(
            task=task, parent=analytics, kind="other", title="Extra")
        with self.assertRaises(ValidationError):
            under_analytics.full_clean()

        report = Subtask(task=task, kind="report")
        report.full_clean()
        report.save()

        under_report = Subtask(
            task=task, parent=report, kind="other", title="Appendix")
        under_report.full_clean()
        under_report.save()

        qc_under_step = Subtask(task=task, step=step1, kind="qc")
        with self.assertRaises(ValidationError):
            qc_under_step.full_clean()

        filling_at_task = Subtask(task=task, kind="filling")
        with self.assertRaises(ValidationError):
            filling_at_task.full_clean()

        # Third level under a 2nd-level subtask is refused.
        third_level = Subtask(
            task=task, parent=under_report, kind="other", title="Too deep")
        with self.assertRaises(ValidationError):
            third_level.full_clean()

        # Filling and QC are also refused under a task-level subtask.
        for bad_kind in ("filling", "qc"):
            with self.subTest(kind=bad_kind):
                sub = Subtask(task=task, parent=report, kind=bad_kind)
                with self.assertRaises(ValidationError):
                    sub.full_clean()

    def test_step_and_parent_are_mutually_exclusive_and_same_task(
            self) -> None:
        from tasks.models import Subtask
        task = make_task(self.kl, "Aspirin", steps=1)
        other = make_task(self.kl, "Aspirin", steps=1)
        step = steps_of(task)[0]
        parent = add_subtask(task, "report")

        both = Subtask(task=task, step=step, parent=parent, kind="other",
                       title="Both")
        with self.assertRaises(ValidationError):
            both.full_clean()
        with self.assertRaises(IntegrityError):
            both.save()

        wrong_step = Subtask(
            task=other, step=step, kind="analytics")
        with self.assertRaises(ValidationError):
            wrong_step.full_clean()

        wrong_parent = Subtask(
            task=other, parent=parent, kind="other", title="Cross")
        with self.assertRaises(ValidationError):
            wrong_parent.full_clean()

    def test_task_level_report_and_qc_are_unique_per_task(self) -> None:
        from tasks.models import Subtask
        task = make_task(self.kl, "Aspirin", steps=2)
        step1, step2 = steps_of(task)
        add_subtask(task, "report")
        add_subtask(task, "qc")

        for kind in ("report", "qc"):
            with self.subTest(kind=kind):
                dup = Subtask(task=task, kind=kind)
                with self.assertRaises(ValidationError):
                    dup.full_clean()

        # Report under steps may occur multiple times.
        for step in (step1, step2):
            step_report = Subtask(task=task, step=step, kind="report")
            step_report.full_clean()
            step_report.save()

    def test_title_required_for_other_and_defaults_on_others(self) -> None:
        from tasks.models import Subtask
        task = make_task(self.kl, "Aspirin", steps=1)
        missing = Subtask(task=task, kind="other", title="")
        with self.assertRaises(ValidationError):
            missing.full_clean()

        report = Subtask(task=task, kind="report")
        report.full_clean()
        report.save()
        self.assertEqual(report.status, "open")
        self.assertIsNone(report.done_on)
        self.assertIsNotNone(report.created_at)

    def test_positions_order_siblings(self) -> None:
        from tasks.models import Subtask
        task = make_task(self.kl, "Aspirin", steps=1)
        step = steps_of(task)[0]
        first = Subtask.objects.create(
            task=task, step=step, kind="other", title="First")
        second = Subtask.objects.create(
            task=task, step=step, kind="other", title="Second")
        self.assertEqual(
            list(Subtask.objects.filter(task=task, step=step)
                 .order_by("position").values_list("pk", flat=True)),
            [first.pk, second.pk])

    def test_analytics_batch_and_filling_item_must_belong_to_task(
            self) -> None:
        from tasks.models import Subtask
        cinnamic = substance_for("CH-0012")
        cinnamic_item = make_item(self.kl, "CH-0012", substance=cinnamic)
        other_item = make_item(self.kl, "CH-0013")

        task = make_task(self.kl, cinnamic, started=past(1), steps=1)
        other_task = make_task(self.kl, cinnamic, started=past(1), steps=1)
        step = steps_of(task)[0]
        own_batch = make_batch(self.kl, substance=cinnamic, task_step=step)
        other_batch = make_batch(self.kl, substance=cinnamic,
                                 task_step=steps_of(other_task)[0])
        bought_batch = make_batch(self.kl, substance=cinnamic,
                                  source="bought", supplier="Sigma")

        good_analytics = Subtask(task=task, step=step, kind="analytics",
                                 batch=own_batch, reference="NMR-1")
        good_analytics.full_clean()
        for bad_batch in (other_batch, bought_batch):
            with self.subTest(batch=bad_batch.pk):
                bad = Subtask(task=task, step=step, kind="analytics",
                              batch=bad_batch)
                with self.assertRaises(ValidationError):
                    bad.full_clean()

        good_filling = Subtask(task=task, step=step, kind="filling",
                               item=cinnamic_item, count=10)
        good_filling.full_clean()
        bad_item_sub = Subtask(task=task, step=step, kind="filling",
                               item=other_item, count=5)
        with self.assertRaises(ValidationError):
            bad_item_sub.full_clean()

        zero_count = Subtask(task=task, step=step, kind="filling",
                             item=cinnamic_item, count=0)
        with self.assertRaises(ValidationError):
            zero_count.full_clean()

    def test_filling_progress_from_step_batches(self) -> None:
        """Scenario: Filling progress."""
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        task = make_task(self.kl, cinnamic, started=past(1), steps=2)
        step1, step2 = steps_of(task)
        place = make_place("Shelf")

        with frozen(berlin(2026, 11, 2)):
            step1_batch = record_batch(
                self.kl, substance=cinnamic, number="S1-B",
                task_step=step1, amount=Decimal("2"), unit="g",
                location=place)
            step2_batch = record_batch(
                self.kl, substance=cinnamic, number="S2-B",
                task_step=step2, amount=Decimal("5"), unit="g",
                location=place)
            # Filling before subtask creation day is ignored.
            fill(self.kl, item, count=1, vessel=step2_batch.vessels.get())

        with frozen(berlin(2026, 11, 4)):
            filling = add_subtask(task, "filling", step=step2,
                                  item=item, count=10)
            # Filling from another step's batch is ignored.
            fill(self.kl, item, count=2, vessel=step1_batch.vessels.get())
            # Reversed filling is ignored.
            rev_move = fill(self.kl, item, count=3,
                            vessel=step2_batch.vessels.get())
            reverse(self.kl, rev_move, note="Irrtum")
            # Valid filling on or after creation day counts.
            fill(self.kl, item, count=4, vessel=step2_batch.vessels.get())

        self.assertEqual(Movement.objects.filter(
            item=item, kind=Movement.Kind.FILLING).count(), 4)
        text = page(self.client.get(task_url(task))).text()
        self.assertIn("4/10", text)

    def test_history_and_cascade_deletion(self) -> None:
        from tasks.models import ChecklistItem, Subtask
        task = make_task(self.kl, "Aspirin", steps=1)
        sub = add_subtask(task, "report")
        child = add_subtask(task, "other", parent=sub, title="Child")
        chk = ChecklistItem.objects.create(
            subtask=sub, text="Check 1", position=1)
        self.assertEqual(sub.history.count(), 1)
        self.assertEqual(chk.history.count(), 1)
        sub.delete()
        self.assertFalse(Subtask.objects.filter(pk=child.pk).exists())
        self.assertFalse(ChecklistItem.objects.filter(pk=chk.pk).exists())


class ChecklistModelTests(TaskCase):
    """Checklist items, ordering, mutual exclusion, and history
    (task-tracker: Checklists)."""

    def test_checklist_item_belongs_to_step_or_subtask(self) -> None:
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Aspirin", steps=1)
        step = steps_of(task)[0]
        sub = add_subtask(task, "report")

        neither = ChecklistItem(text="Orphan", position=1)
        with self.assertRaises(ValidationError):
            neither.full_clean()
        with self.assertRaises(IntegrityError):
            neither.save()

        both = ChecklistItem(step=step, subtask=sub, text="Both", position=1)
        with self.assertRaises(ValidationError):
            both.full_clean()
        with self.assertRaises(IntegrityError):
            both.save()

        blank_text = ChecklistItem(step=step, text="", position=1)
        with self.assertRaises(ValidationError):
            blank_text.full_clean()

    def test_a_half_ticked_checklist(self) -> None:
        """Scenario: A half-ticked checklist."""
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        step = steps_of(task)[0]
        analytics = add_subtask(task, "analytics", step=step)
        items = [
            ChecklistItem.objects.create(
                subtask=analytics, text=label, position=idx)
            for idx, label in enumerate(
                ("1H-NMR", "13C-NMR", "LC-MS / HPLC", "Reinheit bestätigt"),
                start=1)
        ]

        with frozen(berlin(2026, 11, 4)):
            for chk in items[:2]:
                done = self.client.post(
                    f"/tasks/{task.number}/checks/{chk.pk}/toggle/")
                self.assertEqual(done.status_code, 302)

        analytics.refresh_from_db()
        self.assertEqual(analytics.status, "open")
        self.assertIsNone(analytics.done_on)
        for chk in items[:2]:
            chk.refresh_from_db()
            self.assertEqual(chk.done_on, date(2026, 11, 4))
            self.assertEqual(chk.done_by, self.kl)
        for chk in items[2:]:
            chk.refresh_from_db()
            self.assertIsNone(chk.done_on)
            self.assertIsNone(chk.done_by)

        shown = page(self.client.get(task_url(task))).text()
        self.assertIn("[2/4]", shown)
        self.assertIn("Offen", shown)
        self.assertIn("1H-NMR", shown)
        self.assertIn("13C-NMR", shown)


class StageAndSubtaskStateTests(TaskCase):
    """States, done_on consistency, waiting for stage, and next work
    (task-tracker: Stage and subtask states)."""

    def test_done_on_matches_done_status(self) -> None:
        from tasks.models import Subtask, TaskStep
        task = make_task(self.kl, "Aspirin", steps=1)
        step = steps_of(task)[0]
        sub = add_subtask(task, "report")

        for obj in (step, sub):
            with self.subTest(model=type(obj).__name__):
                obj.status = "done"
                obj.done_on = None
                with self.assertRaises(ValidationError):
                    obj.full_clean()
                obj.status = "open"
                obj.done_on = past(2)
                with self.assertRaises(ValidationError):
                    obj.full_clean()
                obj.status = "skipped"
                obj.done_on = past(2)
                with self.assertRaises(ValidationError):
                    obj.full_clean()

        self.assertEqual(
            {c[0] for c in TaskStep._meta.get_field("status").choices},
            {"open", "in_progress", "waiting", "done", "failed", "skipped"})
        self.assertEqual(
            {c[0] for c in Subtask._meta.get_field("status").choices},
            {"open", "in_progress", "waiting", "done", "failed", "skipped"})

    def test_waiting_for_a_stage(self) -> None:
        """Scenario: Waiting for a stage."""
        task = make_task(self.kl, "Aspirin", started=past(1), steps=2)
        step1, step2 = steps_of(task)
        report = add_subtask(task, "report")
        qc = add_subtask(task, "qc")
        other = add_subtask(task, "other", title="Note task")

        def assert_waiting_labels(stage: str, follow_up: str) -> None:
            root = page(self.client.get(task_url(task)))
            later = root.find(id=f"stage-{step2.pk}").find("summary")
            for row, expected in (
                (later, stage),
                (root.find(id=f"subtask-{report.pk}"), follow_up),
                (root.find(id=f"subtask-{qc.pk}"), follow_up),
                (root.find(id=f"subtask-{other.pk}"), ""),
            ):
                with self.subTest(row=row.text()):
                    labels = [span.text() for span in row.find_all("span")
                              if span.text().startswith("Wartet auf Stufe ")]
                    self.assertEqual(labels, [expected] if expected else [])

        assert_waiting_labels("Wartet auf Stufe 1", "Wartet auf Stufe 1")
        self.client.post(f"/tasks/{task.number}/steps/{step1.pk}/skip/")
        assert_waiting_labels("", "Wartet auf Stufe 2")

        self.client.post(f"/tasks/{task.number}/steps/{step2.pk}/done/")
        assert_waiting_labels("", "")
        root = page(self.client.get(task_url(task)))
        self.assertIn("Offen", root.find(id=f"subtask-{report.pk}").text())

    def test_waiting_for_a_stage_in_english(self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=2)
        add_subtask(task, "report")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            text = page(self.client.get(task_url(task))).text()
        self.assertIn("Waiting for stage 1", text)

    def test_nothing_waits_on_a_cancelled_or_failed_or_stepless_task(
            self) -> None:
        """Scenario: Nothing waits on a cancelled task."""
        cancelled = make_task(self.kl, "Aspirin", started=past(1), steps=2,
                              cancelled=True)
        add_subtask(cancelled, "report")
        failed = make_task(self.kl, "Aspirin", started=past(1), ended=past(2),
                           steps=2, failed=True)
        add_subtask(failed, "qc")
        stepless = make_task(self.kl, "Aspirin", started=past(1))
        add_subtask(stepless, "report")

        for task in (cancelled, failed, stepless):
            with self.subTest(task=task.number):
                text = page(self.client.get(task_url(task))).text()
                self.assertNotIn("Wartet auf Stufe", text)
