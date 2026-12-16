"""Tests of the order record: state, progress, stages, numbers and
history (task-tracker: Order record, Order numbers)."""

from datetime import date
from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase
from django.utils import translation

from tasks.models import Order, State

from . import (add_task, berlin, done_days, done_run, fresh_entry, frozen,
               make_order, make_user, mark_stages_done, order_stages,
               order_url, past, run_of, substance_for)
from .collection_support import accepts, change_entry, refuses, withdraw
from .order_support import OrderCase, add_free_stages


class StateTests(SimpleTestCase):

    def test_state_follows_the_dates(self) -> None:
        self.assertEqual(Order().state, "planned")
        self.assertEqual(Order(started=past(1)).state,
                         "running")
        self.assertEqual(
            Order(started=past(1), ended=past(2)).state,
            "ended")

    def test_cancelled_outranks_the_dates(self) -> None:
        """Scenario: Cancelled outranks ended."""
        order = Order(started=past(1), ended=past(2),
                      cancelled=True)
        self.assertEqual(order.state, "cancelled")
        self.assertFalse(order.needs_follow_up)
        self.assertEqual(Order(cancelled=True).state,
                         "cancelled")
        self.assertEqual(
            Order(started=past(1), cancelled=True).state,
            "cancelled")

    def test_a_failed_order_is_failed(self) -> None:
        """Scenario: A failed synthesis (the state `failed`)."""
        order = Order(started=past(1), ended=past(2), failed=True)
        self.assertEqual(order.state, "failed")
        self.assertEqual(State.FAILED, "failed")
        self.assertIn("failed", State.values)

    def test_cancelled_outranks_failed(self) -> None:
        """Requirement: Order record (the state is `cancelled` when that
        flag is on, else `failed`)."""
        order = Order(started=past(1), ended=past(2), failed=True,
                      cancelled=True)
        self.assertEqual(order.state, "cancelled")

    def test_failed_outranks_the_dates(self) -> None:
        for dates in ({}, {"started": past(1)},
                      {"started": past(1), "ended": past(2)}):
            with self.subTest(dates=dates):
                self.assertEqual(Order(failed=True, **dates).state,
                                 "failed")


class FollowUpTests(TestCase):
    """Requirement: Order record (`needs_follow_up` from open tasks)."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")

    def test_follow_up(self) -> None:
        """Scenario: Follow-up."""
        order = make_order(self.kl, started=past(1), ended=past(2), stages=2,
                           done=2)
        last_stage = order.stages.get(position=2)
        add_task(order, "report", status="done")
        qc = add_task(order, "qc", status="open")
        analytics = add_task(order, "analytics", stage=last_stage,
                             status="open")
        self.assertEqual(order.state, "ended")
        self.assertTrue(order.needs_follow_up)
        qc.status = "done"
        qc.done_on = past(2)
        qc.save()
        self.assertTrue(order.needs_follow_up)
        analytics.status = "skipped"
        analytics.save()
        self.assertFalse(order.needs_follow_up)

    def ended_order(self) -> Any:
        order = make_order(self.kl, started=past(1), ended=past(2), stages=1,
                           done=1)
        add_task(order, "report", status="done")
        add_task(order, "qc", status="done")
        return order

    def test_an_unused_run_is_no_follow_up(self) -> None:
        """Requirement: Order record (follow-up while it has an open task
        other than a run)."""
        order = self.ended_order()
        self.assertFalse(order.needs_follow_up)
        run_of(order.stages.get())
        self.assertFalse(order.needs_follow_up)

    def test_a_task_under_a_run_stays_follow_up_whatever_the_run(
            self) -> None:
        """Requirement: Stage and task states (a task under a run stays
        open whatever the run's state)."""
        for status in ("open", "done", "failed"):
            with self.subTest(run=status):
                order = self.ended_order()
                run = run_of(order.stages.get(),
                             journal_entry=fresh_entry(self.kl),
                             status=status)
                task = add_task(order, "analytics", parent=run)
                self.assertTrue(order.needs_follow_up)
                task.status = "skipped"
                task.save()
                self.assertFalse(order.needs_follow_up)

    def test_follow_up_needs_an_open_task_on_an_ended_order(self) -> None:
        ended = make_order(self.kl, started=past(1), ended=past(2), stages=1,
                           done=1)
        self.assertFalse(ended.needs_follow_up)
        parent = add_task(ended, "other", title="Parent", status="done")
        add_task(ended, "other", parent=parent, title="Child",
                 status="open")
        self.assertFalse(ended.needs_follow_up)
        open_sub = add_task(ended, "other", title="Open", status="open")
        self.assertTrue(ended.needs_follow_up)
        open_sub.status = "failed"
        open_sub.save()
        self.assertFalse(ended.needs_follow_up)

    def test_non_ended_orders_need_no_follow_up_even_with_open_tasks(
            self) -> None:
        for fields in ({}, {"started": past(1)},
                       {"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "ended": past(2),
                        "cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, stages=1, **fields)
                add_task(order, "report", status="open")
                add_task(order, "qc", status="open")
                self.assertFalse(order.needs_follow_up)


class DefaultTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")
        cls.substance = substance_for("Aspirin")

    def test_a_new_order_starts_planned(self) -> None:
        order = make_order(self.kl, self.substance)
        order.refresh_from_db()
        self.assertEqual(order.number, "P-001")
        self.assertEqual(order.substance, self.substance)
        self.assertIsNone(order.priority)
        self.assertIsNone(order.assignee)
        self.assertIsNone(order.planned_start)
        self.assertIsNone(order.started)
        self.assertIsNone(order.ended)
        self.assertIsNone(order.sequence)
        self.assertEqual(list(order.stages.all()), [])
        self.assertFalse(order.cancelled)
        self.assertIs(order.failed, False)
        self.assertFalse(order.note)
        self.assertEqual(order.created_by, self.kl)
        self.assertIsNotNone(order.created_at)
        self.assertEqual(order.state, "planned")
        self.assertFalse(order.needs_follow_up)
        self.assertIsNone(order.progress)

    def test_priority_values(self) -> None:
        for priority in (None, "high", "medium", "low"):
            with self.subTest(priority=priority):
                self.assertNotIn("priority", self.errors(priority=priority))
        self.assertIn("priority", self.errors(priority="urgent"))

    def errors(self, **fields) -> dict:
        order = Order(created_by=self.kl,
                      **{"substance": self.substance, **fields})
        try:
            order.full_clean(exclude=["number"])
        except ValidationError as exc:
            return exc.message_dict
        return {}

    def test_a_valid_order_has_no_errors(self) -> None:
        self.assertEqual(self.errors(), {})

    def test_the_substance_is_required(self) -> None:
        self.assertNotIn("substance", self.errors())
        self.assertIn("substance", self.errors(substance=None))

    def test_ended_and_future_date_validation(self) -> None:
        with translation.override("en"):
            self.assertEqual(self.errors(ended=past(2))["ended"],
                             ["An end needs a start."])
            self.assertEqual(
                self.errors(started=past(4), ended=past(3))["ended"],
                ["The end may not precede the start."])
            self.assertIn("started", self.errors(started=date(2999, 1, 1)))
            self.assertEqual(
                self.errors(started=past(4), ended=date(2999, 1, 1))["ended"],
                ["The end may not lie in the future."])

    def test_an_order_has_no_batch_field(self) -> None:
        """Requirement: Order record (`Order.batch` is gone; an order's
        batches are those its stages made)."""
        names = {field.name for field in Order._meta.get_fields()}
        self.assertNotIn("batch", names)
        self.assertNotIn("batch", {f.name for f in
                                   Order.history.model._meta.get_fields()})
        order = make_order(self.kl, self.substance)
        self.assertFalse(hasattr(order, "batch"))

    def test_an_order_has_no_report_or_qc_list_fields(self) -> None:
        """Requirement: Order record (`report` and `qc_list` are gone)."""
        names = {field.name for field in Order._meta.get_fields()}
        hist_names = {f.name for f in Order.history.model._meta.get_fields()}
        for gone in ("report", "qc_list"):
            with self.subTest(field=gone):
                self.assertNotIn(gone, names)
                self.assertNotIn(gone, hist_names)

    def test_database_keeps_dates_and_flags_consistent(self) -> None:
        """Scenario: The database keeps the order's dates and flags
        consistent."""
        order = make_order(self.kl, self.substance, started=past(2))
        for idx, bad in enumerate((
                {"cancelled": True, "failed": True},
                {"started": None, "ended": past(2)},
                {"started": past(3), "ended": past(1)},
        ), 1):
            with self.subTest(create=bad):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Order.objects.create(
                        created_by=self.kl, substance=self.substance,
                        number=f"P-BAD-{idx}", **bad)
            with self.subTest(update=bad):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Order.objects.filter(pk=order.pk).update(**bad)
        order.refresh_from_db()
        self.assertEqual((order.started, order.ended, order.cancelled,
                          order.failed),
                         (past(2), None, False, False))

        same_day = make_order(self.kl, self.substance, started=past(1),
                              ended=past(1))
        self.assertEqual(same_day.state, "ended")


class NumberTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")

    def test_numbers_count_up(self) -> None:
        numbers = [make_order(self.kl).number for _ in range(3)]
        self.assertEqual(numbers, ["P-001", "P-002", "P-003"])

    def test_saving_again_keeps_the_number(self) -> None:
        order = make_order(self.kl)
        order.note = "Changed"
        order.save()
        order.refresh_from_db()
        self.assertEqual(order.number, "P-001")
        self.assertEqual(make_order(self.kl).number, "P-002")

    def test_numbers_after_a_deletion(self) -> None:
        """Scenario: Numbers after a deletion."""
        orders = [make_order(self.kl) for _ in range(3)]
        orders[2].delete()
        self.assertEqual(make_order(self.kl).number, "P-004")

    def test_a_deleted_first_order_does_not_free_its_number(self) -> None:
        first = make_order(self.kl)
        first.delete()
        self.assertEqual(make_order(self.kl).number, "P-002")
        self.assertFalse(Order.objects.filter(number="P-001").exists())

    def test_numbers_have_at_least_three_digits(self) -> None:
        numbers = [make_order(self.kl).number for _ in range(1000)]
        self.assertEqual(numbers[98:101], ["P-099", "P-100", "P-101"])
        self.assertEqual(numbers[998:], ["P-999", "P-1000"])
        self.assertEqual(len(set(numbers)), 1000)


class HistoryTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")

    def test_creation_and_changes_are_kept(self) -> None:
        order = make_order(self.kl, priority="medium")
        self.assertEqual(order.history.count(), 1)
        self.assertEqual(order.history.get().history_type, "+")
        order._history_user = self.kl
        order.priority = "high"
        order.save()
        self.assertEqual(order.history.count(), 2)
        newest = order.history.first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(newest.priority, "high")
        self.assertEqual(order.history.last().priority, "medium")

    def test_the_failed_flag_is_kept_in_the_history(self) -> None:
        """Requirement: Order record (`failed`; orders keep a change
        history)."""
        order = make_order(self.kl, started=past(1))
        order._history_user = self.kl
        order.failed = True
        order.ended = past(1)
        order.save()
        newest = order.history.first()
        self.assertEqual((newest.failed, newest.ended),
                         (True, past(1)))
        self.assertIs(order.history.last().failed, False)

    def test_history_names_the_order(self) -> None:
        order = make_order(self.kl)
        self.assertEqual(order.history.get().number, order.number)


class ProgressTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")

    def test_running_order_and_its_progress(self) -> None:
        """Scenario: State and progress."""
        order = make_order(self.kl, started=date(2026, 11, 2), stages=5,
                           done=2)
        self.assertEqual(order.state, "running")
        self.assertEqual(order.progress, 40)

    def test_progress_is_rounded_down(self) -> None:
        """Requirement: Order record (a whole percentage rounded
        down)."""
        for done, total, expected in ((0, 5, 0), (1, 3, 33), (2, 3, 66),
                                      (3, 3, 100), (1, 1, 100),
                                      (199, 200, 99)):
            with self.subTest(done=done, total=total):
                order = make_order(self.kl, stages=total, done=done)
                self.assertEqual(order.progress, expected)

    def test_progress_needs_stages(self) -> None:
        """Requirement: Order record (no value without stages)."""
        self.assertIsNone(make_order(self.kl).progress)

    def test_progress_counts_the_stages_done_wherever_they_are(self) -> None:
        """Requirement: Order record (the stages done over the stages; skipped
        and failed stages are not counted as done)."""
        order = make_order(self.kl, stages=4)
        order.stages.filter(position=1).update(status="done", done_on=past(2))
        order.stages.filter(position=2).update(status="skipped")
        order.stages.filter(position=3).update(status="failed")
        self.assertEqual(order.progress, 25)
        order.stages.filter(position=2).update(status="done", done_on=past(2))
        self.assertEqual(order.progress, 50)

    def test_progress_follows_the_stages(self) -> None:
        order = make_order(self.kl, stages=2, done=1)
        self.assertEqual(order.progress, 50)
        order.stages.filter(done_on=None).delete()
        self.assertEqual(order.progress, 100)


class StageRecordTests(OrderCase):
    """The stage rows (task-tracker: Order record)."""

    def entry(self, procedure: str, position: int = 1):
        from collection.models import ScopeEntry
        return ScopeEntry.objects.get(procedure__key=procedure,
                                      position=position)

    def test_a_stage_holds_its_fields(self) -> None:
        """Requirement: Order record (a stage's position, entry and day
        done)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        made = Stage.objects.create(
            order=order, position=1, entry=self.entry("OSDB-0009", 2),
            status="done", done_on=past(3))
        found = Stage.objects.get(pk=made.pk)
        self.assertEqual(
            (found.order, found.position, found.entry, found.done_on),
            (order, 1, self.entry("OSDB-0009", 2), past(3)))

    def test_entry_and_day_may_be_none(self) -> None:
        """Requirement: Order record (a stage not written down as an
        entry; not done)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        made = Stage(order=order, position=1)
        made.full_clean()
        made.save()
        found = Stage.objects.get(pk=made.pk)
        self.assertEqual((found.entry, found.done_on, found.name),
                         (None, None, ""))

    def test_stage_name_and_label(self) -> None:
        """Requirement: Order record (`name`, optional, at most 60 chars);
        Order page (`Stufe <n> · <name>`)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        field = Stage._meta.get_field("name")
        self.assertEqual(field.max_length, 60)
        self.assertTrue(field.blank)
        unnamed = accepts(self, lambda: Stage(order=order, position=1))
        self.assertEqual(unnamed.label, "Stufe 1")
        named = accepts(self, lambda: Stage(
            order=order, position=2, name="Umkristallisation"))
        self.assertEqual(named.label, "Stufe 2 · Umkristallisation")
        with translation.override("en"):
            self.assertEqual(unnamed.label, "Stage 1")
            self.assertEqual(named.label, "Stage 2 · Umkristallisation")
        accepts(self, lambda: Stage(order=order, position=3, name="X" * 60))
        refuses(self, lambda: Stage(order=order, position=4, name="X" * 61))

    def test_the_stages_come_in_order_of_their_position(self) -> None:
        """Requirement: Order record (its stages, in order)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        for position in (3, 1, 2):
            Stage.objects.create(order=order, position=position)
        self.assertEqual([s.position for s in order.stages.all()],
                         [1, 2, 3])

    def test_a_position_is_taken_once_per_order(self) -> None:
        """Requirement: Order record (`position`, from 1, unique per
        order)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        other = make_order(self.kl)
        Stage.objects.create(order=order, position=1)
        Stage.objects.create(order=other, position=1)
        refuses(self, lambda: Stage(order=order, position=1))

    def test_a_position_starts_at_one(self) -> None:
        """Requirement: Order record (`position`, from 1)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        refuses(self, lambda: Stage(order=order, position=0))
        accepts(self, lambda: Stage(order=order, position=1))

    def test_deleting_an_order_deletes_its_stages(self) -> None:
        from tasks.models import Stage
        order = make_order(self.kl, stages=3)
        make_order(self.kl, stages=1)
        order.delete()
        self.assertEqual(Stage.objects.count(), 1)

    def test_an_order_whose_stage_made_a_batch_cannot_be_deleted(self) -> None:
        """Requirement: Batches (a batch an order stage made is never
        deleted, so neither is the stage or its order)."""
        from tasks.models import Stage
        from . import make_batch
        order = make_order(self.kl, "CH-0012", stages=2)
        stage = order.stages.get(position=1)
        make_batch(self.kl, substance=order.substance, run=run_of(stage))
        with self.assertRaises(ProtectedError):
            order.delete()
        self.assertTrue(Order.objects.filter(pk=order.pk).exists())
        self.assertEqual(Stage.objects.filter(order=order).count(), 2)

    def test_an_entry_a_stage_names_cannot_be_deleted(self) -> None:
        """Requirement: Imported rows (a scope entry that a row names
        cannot be deleted)."""
        from tasks.models import Stage
        entry = self.entry("OSDB-0006")
        order = make_order(self.kl)
        Stage.objects.create(order=order, position=1, entry=entry)
        with self.assertRaises(ProtectedError):
            entry.delete()

    def test_an_order_names_a_sequence_row(self) -> None:
        """Requirement: Order record (`sequence`, a synthesis sequence of
        the collection)."""
        from collection.models import Sequence
        sequence = Sequence.objects.get(key="SEQ-0001")
        order = make_order(self.kl, sequence=sequence)
        order.refresh_from_db()
        self.assertEqual(order.sequence, sequence)
        self.assertIsNone(make_order(self.kl).sequence)

    def test_stages_keep_a_history(self) -> None:
        """Requirement: Order record (orders and their stages keep a change
        history)."""
        from tasks.models import Stage
        order = make_order(self.kl, stages=1)
        (stage,) = order.stages.all()
        self.assertEqual([r.history_type for r in stage.history.all()],
                         ["+"])
        stage._history_user = self.kl
        stage.status = "done"
        stage.done_on = past(4)
        stage.save()
        newest = stage.history.first()
        self.assertEqual((newest.history_type, newest.done_on,
                          newest.history_user),
                         ("~", past(4), self.kl))
        self.assertEqual(stage.history.count(), 2)
        pk = stage.pk
        stage.delete()
        self.assertEqual(
            Stage.history.filter(id=pk).first().history_type, "-")


class StagesFromASequenceTests(OrderCase):
    """The stages a save gives the order (task-tracker: Order record)."""

    def entries(self, order) -> list[tuple[str, int]]:
        return [entry for entry, _done in order_stages(order)]

    def test_stages_from_a_sequence(self) -> None:
        """Scenario: Stages from a sequence."""
        done = self.create(sequence="SEQ-0002", steps_total="7")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0002")
        self.assertEqual(order.stages.count(), 2)
        self.assertEqual(order_stages(order), [
            (("OSDB-0004", 1), None),
            (("OSDB-0009", 1), None)])

    def test_the_stages_follow_the_sequence_in_its_order(self) -> None:
        """Requirement: Order record (one per step of the sequence, in
        its order)."""
        self.create(sequence="SEQ-0001")
        self.assertEqual(self.entries(self.only_order()),
                         [("OSDB-0001", 1), ("OSDB-0002", 1)])

    def test_a_save_that_keeps_the_sequence_keeps_the_stages(self) -> None:
        """Requirement: Order record (an order keeps its stages after the
        sequence changes in the collection)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        before = [stage.pk for stage in order.stages.order_by("position")]
        change_entry("OSDB-0009")
        self.change(order, note="Only a note")
        order = self.only_order()
        self.assertEqual(
            [stage.pk for stage in order.stages.order_by("position")], before)
        self.assertEqual(order_stages(order), [
            (("OSDB-0004", 1), None),
            (("OSDB-0009", 1), None)])

    def test_sequence_gone_from_the_collection(self) -> None:
        """Scenario: Sequence gone from the collection."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        withdraw("SEQ-0001")
        from collection.models import Sequence
        self.assertTrue(Sequence.objects.get(key="SEQ-0001").withdrawn)
        done = self.change(order, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order_stages(order), [
            (("OSDB-0001", 1), None),
            (("OSDB-0002", 1), None)])

    def test_a_withdrawn_sequence_cannot_be_set(self) -> None:
        """Requirement: Order record (a sequence that is not withdrawn
        when a save sets or changes it)."""
        withdraw("SEQ-0001")
        self.create(sequence="SEQ-0001")
        from tasks.models import Order
        self.assertEqual(Order.objects.count(), 0)

    def test_without_a_sequence_the_stages_carry_no_entry(self) -> None:
        """Requirement: Order record (without a sequence the stages are put
        together by hand and carry no entry when free)."""
        order = make_order(self.kl)
        add_free_stages(self.client, order, 3)
        order = self.only_order()
        self.assertIsNone(order.sequence)
        self.assertEqual(order_stages(order), [(None, None)] * 3)
        self.assertEqual([s.position for s in order.stages.all()],
                         [1, 2, 3])

    def test_clearing_the_sequence_is_ignored_on_edit(self) -> None:
        """Requirement: Order record (`sequence` chosen at creation and not
        changed afterwards); Order forms."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        done = self.change(order, sequence="", steps_total="3", note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(self.entries(order),
                         [("OSDB-0001", 1), ("OSDB-0002", 1)])

    def test_changing_the_sequence_is_ignored_on_edit(self) -> None:
        """Requirement: Order record (`sequence` not changed afterwards)."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        done = self.change(order, sequence="SEQ-0002")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(self.entries(order),
                         [("OSDB-0001", 1), ("OSDB-0002", 1)])

    def test_setting_a_sequence_on_an_order_with_plain_stages_is_ignored(
            self) -> None:
        """Requirement: Order record (`sequence` not changed afterwards)."""
        order = make_order(self.kl, stages=5)
        done = self.change(order, sequence="SEQ-0001")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertIsNone(order.sequence)
        self.assertEqual(order_stages(order), [(None, None)] * 5)

    def test_an_order_with_stages_done_may_keep_its_sequence(self) -> None:
        """Requirement: Order record."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        stage1 = order.stages.get(position=1)
        done_run(stage1)
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/done/")
        done = self.change(self.only_order(), note="Still the same")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_order().note, "Still the same")

    def test_the_stages_are_recorded_with_the_save_day(self) -> None:
        """Requirement: Order record (`done_on`)."""
        order = make_order(self.kl, stages=2, started=date(2026, 11, 4))
        stage1 = order.stages.get(position=1)
        done_run(stage1)
        with frozen(berlin(2026, 11, 5)):
            self.client.post(
                f"/orders/{order.number}/stages/{stage1.pk}/done/")
        self.assertEqual(done_days(self.only_order()),
                         [date(2026, 11, 5), None])

    def test_creating_the_stages_records_their_history(self) -> None:
        """Requirement: Order record (orders and their stages keep a
        change history)."""
        from tasks.models import Stage
        order = make_order(self.kl)
        add_free_stages(self.client, order, 2)
        order = self.only_order()
        self.assertEqual(
            Stage.history.filter(order_id=order.pk).count(), 2)
        self.assertEqual(self.client.get(order_url(order)).status_code, 200)
