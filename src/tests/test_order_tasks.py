"""Tests of tasks, checklists, and stage/task states
(task-tracker: Tasks of an order, Checklists, Stage and task
states)."""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import override_settings
from django.utils import translation

from inventory.bookings import fill, record_batch, reverse
from inventory.models import Movement

from . import (add_run, add_task, berlin, done_run, frozen, make_batch,
               make_item, make_order, make_place, order_url, page, past,
               run_of, stage_items, substance_for)
from .journal_support import entries_named, entry_of
from .order_support import OrderCase, stages_of


class TaskModelTests(OrderCase):
    """Model fields, depth and kind limits, and filling progress
    (task-tracker: Tasks of an order)."""

    def test_two_levels_only_and_kind_placement(self) -> None:
        """Scenario: Two levels only."""
        from tasks.models import Task
        order = make_order(self.kl, "CH-0012", stages=2)
        stage1, stage2 = stages_of(order)

        analytics = Task(order=order, stage=stage2, kind="analytics")
        analytics.full_clean()
        analytics.save()

        under_analytics = Task(
            order=order, parent=analytics, kind="other", title="Extra")
        with self.assertRaises(ValidationError):
            under_analytics.full_clean()

        report = Task(order=order, kind="report")
        report.full_clean()
        report.save()

        under_report = Task(
            order=order, parent=report, kind="other", title="Appendix")
        under_report.full_clean()
        under_report.save()

        qc_under_stage = Task(order=order, stage=stage1, kind="qc")
        with self.assertRaises(ValidationError):
            qc_under_stage.full_clean()

        filling_at_order = Task(order=order, kind="filling")
        with self.assertRaises(ValidationError):
            filling_at_order.full_clean()

        # Third level under a 2nd-level task is refused.
        third_level = Task(
            order=order, parent=under_report, kind="other", title="Too deep")
        with self.assertRaises(ValidationError):
            third_level.full_clean()

        # Filling and QC are also refused under an order-level task.
        for bad_kind in ("filling", "qc"):
            with self.subTest(kind=bad_kind):
                sub = Task(order=order, parent=report, kind=bad_kind)
                with self.assertRaises(ValidationError):
                    sub.full_clean()

    def test_stage_and_parent_are_mutually_exclusive_and_same_order(
            self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", stages=1)
        other = make_order(self.kl, "Aspirin", stages=1)
        stage = stages_of(order)[0]
        parent = add_task(order, "report")

        both = Task(order=order, stage=stage, parent=parent, kind="other",
                    title="Both")
        with self.assertRaises(ValidationError):
            both.full_clean()
        with self.assertRaises(IntegrityError):
            both.save()

        wrong_stage = Task(
            order=other, stage=stage, kind="analytics")
        with self.assertRaises(ValidationError):
            wrong_stage.full_clean()

        wrong_parent = Task(
            order=other, parent=parent, kind="other", title="Cross")
        with self.assertRaises(ValidationError):
            wrong_parent.full_clean()

    def test_order_level_report_and_qc_are_unique_per_order(self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", stages=2)
        stage1, stage2 = stages_of(order)
        add_task(order, "report")
        add_task(order, "qc")

        for kind in ("report", "qc"):
            with self.subTest(kind=kind):
                dup = Task(order=order, kind=kind)
                with self.assertRaises(ValidationError):
                    dup.full_clean()

        # Report under stages may occur multiple times.
        for stage in (stage1, stage2):
            stage_report = Task(order=order, stage=stage, kind="report")
            stage_report.full_clean()
            stage_report.save()

    def test_title_required_for_other_and_defaults_on_others(self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", stages=1)
        missing = Task(order=order, kind="other", title="")
        with self.assertRaises(ValidationError):
            missing.full_clean()

        report = Task(order=order, kind="report")
        report.full_clean()
        report.save()
        self.assertEqual(report.status, "open")
        self.assertIsNone(report.done_on)
        self.assertIsNotNone(report.created_at)

    def test_positions_order_siblings(self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", stages=1)
        stage = stages_of(order)[0]
        first = Task.objects.create(
            order=order, stage=stage, kind="other", title="First")
        second = Task.objects.create(
            order=order, stage=stage, kind="other", title="Second")
        self.assertEqual(
            list(Task.objects.filter(order=order, stage=stage)
                 .order_by("position").values_list("pk", flat=True)),
            [first.pk, second.pk])

    def test_analytics_batch_and_filling_item_must_belong_to_order(
            self) -> None:
        from tasks.models import Task
        cinnamic = substance_for("CH-0012")
        cinnamic_item = make_item(self.kl, "CH-0012", substance=cinnamic)
        other_item = make_item(self.kl, "CH-0013")

        order = make_order(self.kl, cinnamic, started=past(1), stages=1)
        other_order = make_order(self.kl, cinnamic, started=past(1), stages=1)
        stage = stages_of(order)[0]
        own_batch = make_batch(self.kl, substance=cinnamic, run=run_of(stage))
        other_batch = make_batch(self.kl, substance=cinnamic,
                                 run=run_of(stages_of(other_order)[0]))
        bought_batch = make_batch(self.kl, substance=cinnamic,
                                  source="bought", supplier="Sigma")

        good_analytics = Task(order=order, stage=stage, kind="analytics",
                              batch=own_batch, reference="NMR-1")
        good_analytics.full_clean()
        under_run = Task(order=order, parent=run_of(stage), kind="analytics",
                         batch=own_batch)
        under_run.full_clean()
        second_run = add_run(stage)
        under_other_run = Task(order=order, parent=second_run,
                               kind="analytics", batch=own_batch)
        with self.assertRaises(ValidationError):
            under_other_run.full_clean()
        for bad_batch in (other_batch, bought_batch):
            with self.subTest(batch=bad_batch.pk):
                bad = Task(order=order, stage=stage, kind="analytics",
                           batch=bad_batch)
                with self.assertRaises(ValidationError):
                    bad.full_clean()

        good_filling = Task(order=order, stage=stage, kind="filling",
                            item=cinnamic_item, count=10)
        good_filling.full_clean()
        bad_item_sub = Task(order=order, stage=stage, kind="filling",
                            item=other_item, count=5)
        with self.assertRaises(ValidationError):
            bad_item_sub.full_clean()

        zero_count = Task(order=order, stage=stage, kind="filling",
                          item=cinnamic_item, count=0)
        with self.assertRaises(ValidationError):
            zero_count.full_clean()

    def test_filling_progress_from_the_batches_of_every_run(self) -> None:
        """Requirement: Tasks of an order (`<filled>` the containers of
        `filling` movements into that item from batches its stage's runs
        made)."""
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        order = make_order(self.kl, cinnamic, started=past(1), stages=2)
        stage1, stage2 = stages_of(order)
        place = make_place("Shelf")
        with frozen(berlin(2026, 11, 2)):
            batches = [
                record_batch(
                    self.kl, substance=cinnamic, number=number,
                    run=run, amount=Decimal("5"), unit="g", location=place)
                for number, run in (
                    ("R1-B", run_of(stage2)),
                    ("R2-B", add_run(stage2, status="failed",
                                     journal_entry="AE-1/9")),
                    ("S1-B", run_of(stage1)))]
        with frozen(berlin(2026, 11, 4)):
            filling = add_task(order, "filling", stage=stage2,
                               item=item, count=10)
            for count, batch in zip((1, 2, 4), batches):
                fill(self.kl, item, count=count,
                     vessel=batch.vessels.get())
        self.assertEqual(filling.filled, 3)

    def test_filling_progress_from_stage_batches(self) -> None:
        """Scenario: Filling progress."""
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        order = make_order(self.kl, cinnamic, started=past(1), stages=2)
        stage1, stage2 = stages_of(order)
        place = make_place("Shelf")

        with frozen(berlin(2026, 11, 2)):
            stage1_batch = record_batch(
                self.kl, substance=cinnamic, number="S1-B",
                run=run_of(stage1), amount=Decimal("2"), unit="g",
                location=place)
            stage2_batch = record_batch(
                self.kl, substance=cinnamic, number="S2-B",
                run=run_of(stage2), amount=Decimal("5"), unit="g",
                location=place)
            # Filling before task creation day is ignored.
            fill(self.kl, item, count=1, vessel=stage2_batch.vessels.get())

        with frozen(berlin(2026, 11, 4)):
            filling = add_task(order, "filling", stage=stage2,
                               item=item, count=10)
            # Filling from another stage's batch is ignored.
            fill(self.kl, item, count=2, vessel=stage1_batch.vessels.get())
            # Reversed filling is ignored.
            rev_move = fill(self.kl, item, count=3,
                            vessel=stage2_batch.vessels.get())
            reverse(self.kl, rev_move, note="Irrtum")
            # Valid filling on or after creation day counts.
            fill(self.kl, item, count=4, vessel=stage2_batch.vessels.get())

        self.assertEqual(Movement.objects.filter(
            item=item, kind=Movement.Kind.FILLING).count(), 4)
        text = page(self.client.get(order_url(order))).text()
        self.assertIn("4/10", text)

    def test_history_and_cascade_deletion(self) -> None:
        from tasks.models import ChecklistItem, Task
        order = make_order(self.kl, "Aspirin", stages=1)
        sub = add_task(order, "report")
        child = add_task(order, "other", parent=sub, title="Child")
        chk = ChecklistItem.objects.create(
            task=sub, text="Check 1", position=1)
        self.assertEqual(sub.history.count(), 1)
        self.assertEqual(chk.history.count(), 1)
        sub.delete()
        self.assertFalse(Task.objects.filter(pk=child.pk).exists())
        self.assertFalse(ChecklistItem.objects.filter(pk=chk.pk).exists())


class RunModelTests(OrderCase):
    """Runs as a kind of task (task-tracker: Tasks of an order, Stage
    and task states; lab-journal: Notebooks and entries)."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "Aspirin", started=past(1),
                                stages=2)
        self.first, self.second = stages_of(self.order)

    def refused(self, task) -> None:
        with self.assertRaises(ValidationError):
            task.full_clean()

    def test_a_run_stands_only_under_a_stage(self) -> None:
        """Requirement: Tasks of an order (a run only under a stage)."""
        from tasks.models import Task
        run = Task(order=self.order, stage=self.first, kind="run")
        run.full_clean()
        run.save()
        parent = add_task(self.order, "report")
        for placed in (
                Task(order=self.order, kind="run"),
                Task(order=self.order, parent=parent, kind="run"),
                Task(order=self.order, parent=run, kind="run")):
            with self.subTest(parent=placed.parent_id):
                self.refused(placed)
        other = make_order(self.kl, "Aspirin", stages=1)
        self.refused(Task(order=other, stage=self.first, kind="run"))

    def test_only_analytics_and_other_stand_under_a_run(self) -> None:
        """Requirement: Tasks of an order (under a run only `Analytik` and
        `Sonstiges`)."""
        from tasks.models import Task
        run = run_of(self.first)
        for kind in ("analytics", "other"):
            with self.subTest(kind=kind):
                child = Task(order=self.order, parent=run, kind=kind,
                             title="Extra")
                child.full_clean()
                child.save()
                self.assertEqual(child.parent_id, run.pk)
        for kind in ("filling", "report", "qc", "run"):
            with self.subTest(kind=kind):
                self.refused(Task(order=self.order, parent=run, kind=kind))

    def test_a_task_under_a_run_holds_no_task(self) -> None:
        """Requirement: Tasks of an order (only an order-level task and a
        run hold tasks)."""
        from tasks.models import Task
        run = run_of(self.first)
        child = add_task(self.order, "analytics", parent=run)
        self.refused(Task(order=self.order, parent=child, kind="other",
                          title="Too deep"))

    def test_the_tasks_under_a_stage_may_still_be_placed(self) -> None:
        """Scenario: Where tasks stand (the first `Analytik`, a `Sonstiges`
        under it and the others)."""
        from tasks.models import Task
        analytics = Task(order=self.order, stage=self.second,
                         kind="analytics")
        analytics.full_clean()
        analytics.save()
        report = add_task(self.order, "report")
        add_task(self.order, "other", parent=report, title="Anhang")
        self.refused(Task(order=self.order, parent=analytics, kind="other",
                          title="Extra"))
        self.refused(Task(order=self.order, stage=self.first, kind="qc"))
        self.refused(Task(order=self.order, kind="filling"))

    def test_an_untitled_run_shows_its_place_among_the_runs(self) -> None:
        """Requirement: Tasks of an order (`Ansatz <k>` and `Run <k>`)."""
        first = run_of(self.first)
        second = add_run(self.first)
        elsewhere = run_of(self.second)
        with translation.override("de"):
            self.assertEqual(
                [run.label for run in (first, second, elsewhere)],
                ["Ansatz 1", "Ansatz 2", "Ansatz 1"])
        with translation.override("en"):
            self.assertEqual(
                [run.label for run in (first, second, elsewhere)],
                ["Run 1", "Run 2", "Run 1"])

    def test_a_titled_run_shows_its_title(self) -> None:
        run = add_run(self.first, title="Vorversuch")
        self.assertEqual(run.label, "Vorversuch")

    def test_a_removed_run_moves_the_others_up(self) -> None:
        """Requirement: Tasks of an order (`<k>` its place among its
        stage's runs)."""
        first = run_of(self.first)
        second = add_run(self.first)
        first.delete()
        second.refresh_from_db()
        with translation.override("de"):
            self.assertEqual(second.label, "Ansatz 1")

    def test_the_page_shows_the_runs_as_numbered(self) -> None:
        """Scenario: Where tasks stand (the second run, shown as `Ansatz
        2`)."""
        run_of(self.second)
        add_run(self.second)
        text = page(self.client.get(order_url(self.order))).text()
        self.assertIn("Ansatz 1", text)
        self.assertIn("Ansatz 2", text)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        text = page(self.client.get(order_url(self.order))).text()
        self.assertIn("Run 2", text)

    def test_a_stage_may_hold_no_run(self) -> None:
        """Requirement: Tasks of an order (a stage may hold none)."""
        run = run_of(self.first)
        run.delete()
        self.assertEqual(self.first.tasks.filter(kind="run").count(), 0)

    def test_a_run_names_an_entry_no_other_run_names(self) -> None:
        """Scenario: One run per entry (lab-journal)."""
        from tasks.models import Task
        first = add_run(self.first, journal_entry="AE-1/9")
        other = another_run(self)
        other.journal_entry = first.journal_entry
        with self.assertRaises(ValidationError):
            other.save()
        other.refresh_from_db()
        self.assertIsNone(other.journal_entry)
        self.assertEqual(
            Task.objects.get(pk=first.pk).journal_entry.run.pk, first.pk)

    def test_a_run_may_let_go_of_its_entry_and_another_take_it(
            self) -> None:
        first = add_run(self.first, journal_entry="AE-1/9")
        other = another_run(self)
        first.journal_entry = None
        first.save()
        other.journal_entry = entry_of("AE-1/9")
        other.save()
        self.assertEqual(entries_named("AE-1/9"), 1)
        self.assertEqual(str(other.journal_entry), "AE-1/9")

    def test_only_a_run_names_an_entry(self) -> None:
        """Requirement: Tasks of an order (a run may name a journal
        entry)."""
        from tasks.models import Task
        entry = entry_of("AE-1/9")
        for kind in ("analytics", "report", "other"):
            with self.subTest(kind=kind):
                with self.assertRaises((ValidationError, IntegrityError)):
                    Task.objects.create(
                        order=self.order, stage=self.first, kind=kind,
                        title="x", journal_entry=entry)

    def test_a_run_works_only_while_it_names_an_entry(self) -> None:
        """Requirement: Stage and task states (a run is `in_progress`,
        `done` or `failed` only while it names a journal entry)."""
        for status in ("in_progress", "done", "failed"):
            with self.subTest(status=status):
                with self.assertRaises((ValidationError, IntegrityError)):
                    add_run(self.first, status=status)
        for status in ("open", "waiting", "skipped"):
            with self.subTest(status=status):
                add_run(self.first, status=status)

    def test_a_run_that_works_keeps_its_entry(self) -> None:
        run = add_run(self.first, status="done", journal_entry="AE-1/9")
        run.journal_entry = None
        with self.assertRaises((ValidationError, IntegrityError)):
            run.save()
        run.refresh_from_db()
        self.assertEqual(str(run.journal_entry), "AE-1/9")

    def test_the_entry_is_in_the_runs_history(self) -> None:
        """Requirement: Order record (tasks keep a change history)."""
        run = run_of(self.first)
        entry = entry_of("AE-1/9")
        run.journal_entry = entry
        run._history_user = self.kl
        run.save()
        newest = run.history.order_by("-history_id").first()
        self.assertEqual((newest.history_type, newest.journal_entry_id),
                         ("~", entry.pk))

    def test_an_entry_a_run_names_cannot_be_deleted(self) -> None:
        """Requirement: Notebooks and entries (an entry that a procedure,
        run or batch names cannot be deleted)."""
        from django.db.models import ProtectedError
        run = add_run(self.first, journal_entry="AE-1/9")
        with self.assertRaises(ProtectedError):
            run.journal_entry.delete()
        self.assertEqual(entries_named("AE-1/9"), 1)


def another_run(case):
    """The run of a stage of another order than ``case``'s."""
    other = make_order(case.kl, "Aspirin", stages=1)
    return run_of(stages_of(other)[0])


class ChecklistModelTests(OrderCase):
    """Checklist items, ordering, mutual exclusion, and history
    (task-tracker: Checklists)."""

    def test_checklist_item_belongs_to_stage_or_task(self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Aspirin", stages=1)
        stage = stages_of(order)[0]
        sub = add_task(order, "report")

        neither = ChecklistItem(text="Orphan", position=1)
        with self.assertRaises(ValidationError):
            neither.full_clean()
        with self.assertRaises(IntegrityError):
            neither.save()

        both = ChecklistItem(stage=stage, task=sub, text="Both", position=1)
        with self.assertRaises(ValidationError):
            both.full_clean()
        with self.assertRaises(IntegrityError):
            both.save()

        blank_text = ChecklistItem(stage=stage, text="", position=1)
        with self.assertRaises(ValidationError):
            blank_text.full_clean()

    def test_a_half_ticked_checklist(self) -> None:
        """Scenario: A half-ticked checklist."""
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        analytics = add_task(order, "analytics", stage=stage)
        items = [
            ChecklistItem.objects.create(
                task=analytics, text=label, position=idx)
            for idx, label in enumerate(
                ("1H-NMR", "13C-NMR", "LC-MS / HPLC", "Reinheit bestätigt"),
                start=1)
        ]

        with frozen(berlin(2026, 11, 4)):
            for chk in items[:2]:
                done = self.client.post(
                    f"/orders/{order.number}/checks/{chk.pk}/toggle/")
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

        shown = page(self.client.get(order_url(order))).text()
        self.assertIn("[2/4]", shown)
        self.assertIn("Offen", shown)
        self.assertIn("1H-NMR", shown)
        self.assertIn("13C-NMR", shown)


class StageAndTaskStateTests(OrderCase):
    """States, done_on consistency, waiting for stage, and next work
    (task-tracker: Stage and task states)."""

    def test_done_on_matches_done_status(self) -> None:
        from tasks.models import Stage, Task
        order = make_order(self.kl, "Aspirin", stages=1)
        stage = stages_of(order)[0]
        sub = add_task(order, "report")

        for obj in (stage, sub):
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
            {c[0] for c in Stage._meta.get_field("status").choices},
            {"open", "in_progress", "waiting", "done", "failed", "skipped"})
        self.assertEqual(
            {c[0] for c in Task._meta.get_field("status").choices},
            {"open", "in_progress", "waiting", "done", "failed", "skipped"})

    def test_waiting_for_a_stage(self) -> None:
        """Scenario: Waiting for a stage."""
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        stage1, stage2 = stages_of(order)
        report = add_task(order, "report")
        qc = add_task(order, "qc")
        other = add_task(order, "other", title="Note order")

        def assert_waiting_labels(stage: str, follow_up: str) -> None:
            root = page(self.client.get(order_url(order)))
            waiting = "Wartet auf Stufe "
            self.assertEqual(
                any(waiting in item.text() for item in stage_items(root)),
                bool(stage))
            if stage:
                self.assertIn(stage, stage_items(root)[1].text())
            for row, expected in (
                (root.find(id=f"task-{report.pk}"), follow_up),
                (root.find(id=f"task-{qc.pk}"), follow_up),
                (root.find(id=f"task-{other.pk}"), ""),
            ):
                with self.subTest(row=row.text()):
                    labels = [span.text() for span in row.find_all("span")
                              if span.text().startswith("Wartet auf Stufe ")]
                    self.assertEqual(labels, [expected] if expected else [])

        assert_waiting_labels("Wartet auf Stufe 1", "Wartet auf Stufe 1")
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/skip/")
        assert_waiting_labels("", "Wartet auf Stufe 2")

        done_run(stage2)
        self.client.post(f"/orders/{order.number}/stages/{stage2.pk}/done/")
        assert_waiting_labels("", "")
        root = page(self.client.get(order_url(order)))
        self.assertIn("Offen", root.find(id=f"task-{report.pk}").text())

    def test_waiting_for_a_stage_in_english(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        add_task(order, "report")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            text = page(self.client.get(order_url(order))).text()
        self.assertIn("Waiting for stage 1", text)

    def test_nothing_waits_on_a_cancelled_or_failed_or_stageless_order(
            self) -> None:
        """Scenario: Nothing waits on a cancelled order."""
        cancelled = make_order(self.kl, "Aspirin", started=past(1), stages=2,
                               cancelled=True)
        add_task(cancelled, "report")
        failed = make_order(self.kl, "Aspirin", started=past(1), ended=past(2),
                            stages=2, failed=True)
        add_task(failed, "qc")
        stageless = make_order(self.kl, "Aspirin", started=past(1))
        add_task(stageless, "report")

        for order in (cancelled, failed, stageless):
            with self.subTest(order=order.number):
                text = page(self.client.get(order_url(order))).text()
                self.assertNotIn("Wartet auf Stufe", text)
