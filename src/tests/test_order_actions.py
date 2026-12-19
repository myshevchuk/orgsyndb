"""Tests of the buttons on the order page (task-tracker: Order actions)."""

from datetime import date, datetime, timezone
from decimal import Decimal

from django.contrib import messages
from django.test import override_settings

from inventory.bookings import record_batch, transfer
from inventory.models import Vessel

from . import (add_run, berlin, done_days, done_run, forget_messages, frozen,
               make_batch, make_order, make_place, make_vessel, order_stages,
               order_url, page, past, run_of, sent_messages, substance_for)
from .inventory_support import has_amount
from .journal_support import run_journal_url
from .order_support import (OrderCase, add_free_stages, history_text,
                            make_product_batch, stages_of)

ACTIONS = ("start", "end")
LABELS_DE = {"start": "Beginnen", "end": "Abschließen"}
LABELS_EN = {"start": "Start", "end": "End"}
TODAY = date(2026, 11, 4)


def intermediate_run(stage):
    """A done run of ``stage`` that made a batch of an intermediate, not
    of the order's substance, so that the order has no product batch:
    the stage is given the first entry of ``OSDB-0004``, which makes
    4-acetylbiphenyl, and the batch is of that product."""
    from collection.models import ScopeEntry
    stage.entry = ScopeEntry.objects.filter(
        procedure__key="OSDB-0004").order_by("position").first()
    stage.save(update_fields=["entry"])
    return done_run(stage)


class ActionCase(OrderCase):

    def act(self, order, action: str, moment=None):
        forget_messages(self.client)
        with frozen(moment or berlin(2026, 11, 4)):
            return self.client.post(order_url(order, action))

    def close_stage(self, stage, moment=None):
        forget_messages(self.client)
        with frozen(moment or berlin(2026, 11, 4)):
            return self.client.post(
                order_url(stage.order, f"stages/{stage.pk}/done"))

    def offered(self, order) -> dict:
        root = page(self.client.get(order_url(order)))
        prefix = order_url(order)
        found = {}
        for form in root.find_all("form"):
            action = form.get("action", "")
            if action.startswith(prefix) and action != order_url(
                    order, "edit"):
                rel = action[len(prefix):].strip("/")
                if rel == "start":
                    self.assertEqual(form.get("method", "").lower(), "post")
                    found[rel] = form
        end = root.find("a", href=order_url(order, "end"))
        if end is not None:
            self.assertIn("data-dialog", end.attrs)
            found["end"] = end
        return found


class StartTests(ActionCase):

    def test_start_sets_today(self) -> None:
        order = make_order(self.kl, stages=1)
        done = self.act(order, "start")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.started, TODAY)
        self.assertEqual(order.state, "running")
        self.assertEqual(len(sent_messages(done)), 1)
        self.assertNotEqual(sent_messages(done)[0].level, messages.ERROR)

    def test_start_from_htmx_refreshes_the_page_content(self) -> None:
        order = make_order(self.kl, stages=1)
        with frozen(berlin(2026, 11, 4)):
            response = self.client.post(
                order_url(order, "start"), HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        outline = root.find(id="task-outline")
        self.assertIsNotNone(outline)
        self.assertIn("In Arbeit", outline.text())
        self.assertIn("Fortschritt", outline.text())
        self.assertIn("Stufe 1", outline.text())
        self.assertIsNone(
            outline.find("form", action=order_url(order, "start")))
        order.refresh_from_db()
        self.assertEqual(order.started, TODAY)

    def test_the_message_shows_on_the_page(self) -> None:
        order = make_order(self.kl, stages=1)
        done = self.act(order, "start")
        text = sent_messages(done)[0].message
        shown = self.client.get(order_url(order))
        self.assertIn(text, page(shown).text())

    def test_today_is_the_date_in_berlin(self) -> None:
        order = make_order(self.kl, stages=1)
        late = datetime(2026, 11, 3, 23, 30, tzinfo=timezone.utc)
        self.act(order, "start", late)
        order.refresh_from_db()
        self.assertEqual(order.started, TODAY)

    def test_the_change_is_recorded(self) -> None:
        order = make_order(self.kl, stages=1)
        self.act(order, "start")
        newest = order.history.first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(newest.started, TODAY)

    def test_starting_needs_a_stage(self) -> None:
        """Scenario: Starting needs a stage."""
        order = make_order(self.kl)
        self.assertEqual(self.offered(order), {})
        self.assertNotIn("Beginnen", page(
            self.client.get(order_url(order))).text())
        refused = self.act(order, "start")
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertIsNone(order.started)
        self.assertEqual(order.state, "planned")
        self.assertEqual(order.history.count(), 1)
        msgs = sent_messages(refused)
        self.assertEqual([m.level for m in msgs], [messages.ERROR])
        self.assertEqual(
            msgs[0].message,
            "Ein Auftrag ohne Stufen kann nicht beginnen.")

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_refused = self.act(order, "start")
        self.assertEqual(
            sent_messages(en_refused)[0].message,
            "An order without stages cannot start.")

        add_free_stages(self.client, order, 1)
        self.assertEqual(set(self.offered(order)), {"start"})
        started = self.act(order, "start")
        self.assertRedirects(started, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.started, TODAY)
        self.assertEqual(order.state, "running")

    def test_start_does_not_apply_to_other_states(self) -> None:
        for state, fields in (
                ("running", {"started": past(1)}),
                ("ended", {"started": past(1), "ended": past(2)}),
                ("cancelled", {"cancelled": True})):
            with self.subTest(state=state):
                order = make_order(self.kl, stages=1, **fields)
                before = (order.started, order.ended, order.history.count())
                done = self.act(order, "start")
                self.assertRedirects(done, order_url(order),
                                     fetch_redirect_response=False)
                order.refresh_from_db()
                self.assertEqual(
                    (order.started, order.ended, order.history.count()),
                    before)
                self.assertEqual(sent_messages(done)[0].level,
                                 messages.ERROR)


class StageTests(ActionCase):

    def test_current_stage_is_done_today(self) -> None:
        """Requirement: Actions on tasks (only the current stage)."""
        order = make_order(self.kl, started=past(1), stages=3)
        first, second, _ = stages_of(order)
        done_run(first)
        done = self.close_stage(first)
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        self.assertEqual(done_days(order), [TODAY, None, None])
        self.assertNotIn(
            messages.ERROR, [m.level for m in sent_messages(done)])
        done_run(second)
        self.close_stage(second, berlin(2026, 11, 5))
        self.assertEqual(done_days(order),
                         [TODAY, date(2026, 11, 5), None])

    def test_stage_after_a_skipped_stage_may_be_closed(self) -> None:
        """Requirement: Actions on tasks (the current stage after a skip)."""
        order = make_order(self.kl, started=past(1), stages=3)
        stage1 = order.stages.get(position=1)
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/skip/")
        second = stages_of(order)[1]
        done_run(second)
        self.close_stage(second)
        self.assertEqual(done_days(order), [None, TODAY, None])
        self.assertEqual(
            [s.status for s in order.stages.order_by("position")],
            ["skipped", "done", "open"])

    def test_the_change_is_recorded_in_the_stages_history(self) -> None:
        """Requirement: Actions on tasks (records the change in history)."""
        order = make_order(self.kl, started=past(1), stages=2)
        first = stages_of(order)[0]
        done_run(first)
        self.close_stage(first)
        newest = first.history.first()
        self.assertEqual((newest.history_type, newest.done_on,
                          newest.history_user), ("~", TODAY, self.kl))
        self.assertEqual(order.stages.get(position=2).history.count(), 1)

    def test_action_out_of_state(self) -> None:
        """Scenario: Action out of state."""
        order = make_order(self.kl, stages=2)
        before = order.history.count()
        stage_records = sum(s.history.count() for s in order.stages.all())
        done = self.act(order, "end")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(done_days(order), [None, None])
        self.assertEqual((order.started, order.ended, order.state),
                         (None, None, "planned"))
        self.assertEqual(order.history.count(), before)
        self.assertEqual(
            sum(s.history.count() for s in order.stages.all()), stage_records)
        error = sent_messages(done)
        self.assertEqual([m.level for m in error], [messages.ERROR])
        shown = page(self.client.get(order_url(order)))
        self.assertIn(error[0].message, shown.text())

    def test_step_endpoint_answers_404(self) -> None:
        """Scenario: Action out of state (the step endpoint)."""
        order = make_order(self.kl, stages=2)
        self.assertEqual(self.act(order, "step").status_code, 404)

    def test_a_finished_stage_cannot_be_closed_again(self) -> None:
        order = make_order(self.kl, started=past(1), stages=2, done=2)
        done = self.close_stage(stages_of(order)[-1])
        self.assertEqual(done_days(order), [past(2), past(2)])
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)

    def test_stage_does_not_apply_to_ended_or_cancelled_orders(self) -> None:
        for fields in ({"ended": past(2)}, {"cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, started=past(1), stages=3,
                                   done=1, **fields)
                stage = stages_of(order)[1]
                done_run(stage)
                refused = self.close_stage(stage)
                self.assertEqual(sent_messages(refused)[0].level,
                                 messages.ERROR)
                self.assertEqual(done_days(order),
                                 [past(2), None, None])

    def test_stage_on_an_order_with_a_sequence(self) -> None:
        """Requirement: Actions on tasks (done on a sequence's stage)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.act(order, "start")
        first = stages_of(order)[0]
        done_run(first)
        self.close_stage(first)
        self.assertEqual(order_stages(order), [
            (("OSDB-0004", 1), TODAY),
            (("OSDB-0009", 1), None)])

    def test_stage_waits_for_a_run(self) -> None:
        """Scenario: A stage waits for a run."""
        order = make_order(self.kl, started=past(1), stages=2)
        first = stages_of(order)[0]
        run = run_of(first)
        done = self.close_stage(first)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
        first.refresh_from_db()
        self.assertEqual((first.status, first.done_on), ("open", None))
        run_of(first, journal_entry="AE-1/9", status="done")
        done = self.close_stage(first)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
        first.refresh_from_db()
        self.assertEqual((first.status, first.done_on), ("open", None))
        make_batch(self.kl, substance=order.substance, run=run)
        done = self.close_stage(first)
        self.assertNotIn(
            messages.ERROR, [m.level for m in sent_messages(done)])
        self.assertEqual(done_days(order), [TODAY, None])

    def test_stage_needs_a_run_that_is_done_and_made_a_batch(self) -> None:
        """Requirement: Actions on tasks (a done run that made a batch)."""
        order = make_order(self.kl, started=past(1), stages=1)
        stage = stages_of(order)[0]
        done = self.close_stage(stage)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
        failed = add_run(stage, status="failed", journal_entry="AE-1/1")
        make_batch(self.kl, substance=order.substance, run=failed)
        open_run = add_run(stage)
        make_batch(self.kl, substance=order.substance, run=open_run)
        batchless = add_run(stage, status="done", journal_entry="AE-1/2")
        done = self.close_stage(stage)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
        self.assertEqual(done_days(order), [None])
        make_batch(self.kl, substance=order.substance, run=batchless)
        done = self.close_stage(stage)
        self.assertNotIn(
            messages.ERROR, [m.level for m in sent_messages(done)])
        self.assertEqual(done_days(order), [TODAY])

    def test_stage_may_be_done_after_a_failed_run(self) -> None:
        """Requirement: Tasks of an order (a failed or partial run followed
        by another)."""
        order = make_order(self.kl, started=past(1), stages=2)
        first = stages_of(order)[0]
        failed = add_run(first, status="failed", journal_entry="AE-1/9")
        make_batch(self.kl, substance=order.substance, run=failed)
        done_run(first)
        done = self.close_stage(first)
        self.assertNotIn(
            messages.ERROR, [m.level for m in sent_messages(done)])
        self.assertEqual(done_days(order), [TODAY, None])

    def test_stage_leaves_the_runs_as_they_are(self) -> None:
        """Requirement: Actions on tasks (the stage actions leave runs,
        batches, withdrawals and journal entries as they are)."""
        order = make_order(self.kl, started=past(1), stages=1)
        stage = stages_of(order)[0]
        run = done_run(stage)
        spare = add_run(stage)
        before = {r.pk: (r.status, r.done_on, r.journal_entry_id)
                  for r in (run, spare)}
        self.close_stage(stage)
        for task in (run, spare):
            task.refresh_from_db()
            self.assertEqual(
                (task.status, task.done_on, task.journal_entry_id),
                before[task.pk])
        self.assertEqual(run.batches.count(), 1)


class EndTests(ActionCase):

    def test_end_completes_the_open_stages(self) -> None:
        """Requirement: Order actions (`end` marks every stage not done as
        done today)."""
        order = make_order(self.kl, started=past(1), stages=4, done=1)
        make_product_batch(order)
        done = self.act(order, "end", berlin(2026, 11, 6))
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.ended, date(2026, 11, 6))
        self.assertEqual(done_days(order), [past(2)] + [date(2026, 11, 6)] * 3)
        self.assertEqual(order.state, "ended")
        self.assertEqual(order.progress, 100)

    def test_end_keeps_skipped_and_failed_stages(self) -> None:
        """Requirement: Order actions (`end` marks every stage neither
        done, skipped nor failed as done today)."""
        order = make_order(self.kl, started=past(1), stages=3)
        stage1, stage2, stage3 = order.stages.order_by("position")
        stage1.status = "skipped"
        stage1.save()
        stage2.status = "failed"
        stage2.save()
        make_product_batch(order)
        self.act(order, "end", berlin(2026, 11, 6))
        stages = list(order.stages.order_by("position"))
        self.assertEqual([s.status for s in stages],
                         ["skipped", "failed", "done"])
        self.assertEqual([s.done_on for s in stages],
                         [None, None, date(2026, 11, 6)])

    def test_end_needs_a_stage(self) -> None:
        """Requirement: Order record (an order needs a stage to end without
        failing)."""
        order = make_order(self.kl, started=past(1))
        done = self.act(order, "end")
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)

    def test_end_does_not_apply_to_other_states(self) -> None:
        for fields in ({}, {"started": past(1), "ended": past(2)},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, stages=3, **fields)
                before = (order.ended, done_days(order))
                done = self.act(order, "end")
                order.refresh_from_db()
                self.assertEqual((order.ended, done_days(order)), before)
                self.assertEqual(sent_messages(done)[0].level,
                                 messages.ERROR)

    def test_end_finishes_a_stage_added_by_hand(self) -> None:
        """Requirement: Order record (a save or action that leaves an
        order ended finishes its unfinished stages)."""
        order = make_order(self.kl, "CH-0012", started=past(2), stages=2,
                           done=2)
        make_product_batch(order)
        add_free_stages(self.client, order, 1)
        done = self.act(order, "end", berlin(2026, 11, 4))
        self.assertEqual(done.status_code, 302)
        stages = stages_of(self.only_order())
        self.assertEqual([s.status for s in stages],
                         ["done", "done", "done"])
        self.assertEqual([s.done_on for s in stages],
                         [past(2), past(2), date(2026, 11, 4)])

    def test_the_stages_changes_are_recorded(self) -> None:
        """Requirement: Order actions (records the change in its
        history)."""
        order = make_order(self.kl, started=past(1), stages=2)
        make_product_batch(order)
        self.act(order, "end")
        for stage in order.stages.all():
            with self.subTest(position=stage.position):
                newest = stage.history.first()
                self.assertEqual((newest.history_type, newest.history_user),
                                 ("~", self.kl))

    def test_steps_through_actions(self) -> None:
        """Scenario: Steps through actions."""
        with frozen(berlin(2026, 11, 3)):
            self.create()
            order = self.only_order()
            add_free_stages(self.client, order, 2)
        first, second = stages_of(order)
        first_run, second_run = (stage.tasks.get(kind="run")
                                 for stage in (first, second))
        self.act(order, "start", berlin(2026, 11, 4))
        with frozen(berlin(2026, 11, 4, 12)):
            record_batch(self.kl, substance=order.substance, number="KL0",
                         run=first_run, amount=Decimal("2"), unit="g",
                         location=make_place("Shelf"))
            self.client.post(run_journal_url(first_run),
                             {"journal_entry": "AE-1/9"})
            self.client.post(
                f"/orders/{order.number}/tasks/{first_run.pk}/done/")
        self.close_stage(first, berlin(2026, 11, 5, 15))
        with frozen(berlin(2026, 11, 5, 16)):
            record_batch(self.kl, substance=order.substance, number="KL1",
                         run=second_run, amount=Decimal("2"), unit="g",
                         location=make_place("Shelf"))
        self.act(order, "end", berlin(2026, 11, 6))
        order.refresh_from_db()
        self.assertEqual(order.started, date(2026, 11, 4))
        self.assertEqual(order.ended, date(2026, 11, 6))
        self.assertEqual(done_days(order),
                         [date(2026, 11, 5), date(2026, 11, 6)])
        text = history_text(page(self.client.get(order_url(order))))
        for day in ("06.11.2026", "05.11.2026", "04.11.2026",
                    "03.11.2026"):
            with self.subTest(day=day):
                self.assertIn(day, text)
        positions = [text.index(day) for day in
                     ("06.11.2026", "05.11.2026", "04.11.2026",
                      "03.11.2026")]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Stufe 1", text[text.index("05.11.2026"):
                                      text.index("04.11.2026")])
        self.assertIn("Stufe 2", text[:text.index("05.11.2026")])
        self.assertEqual(order.stages.get(position=1).history.count(), 2)
        self.assertEqual(order.stages.get(position=2).history.count(), 2)
        self.assertIn("Angelegt", text)


class ProductBatchTests(ActionCase):
    """Requirement: Order record (an order that is ended and has not failed
    has a product batch) and Order actions (`end`)."""

    def running(self, **fields):
        return make_order(self.kl, "Aspirin", started=past(1), stages=2,
                          **fields)

    def test_ending_needs_a_product_batch(self) -> None:
        """Scenario: Ending needs a product batch."""
        order = self.running()
        done = self.act(order, "end")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        self.assertEqual(order.state, "running")
        self.assertEqual(done_days(order), [None, None])
        self.assertEqual(order.history.count(), 1)
        self.assertEqual([m.level for m in sent_messages(done)],
                         [messages.ERROR])
        batch = record_batch(self.kl, substance=order.substance, number="KL1",
                             run=run_of(order.stages.get(position=2)),
                             amount=Decimal("2"), unit="g")
        transfer(self.kl, batch.vessels.get(), amount=Decimal("2"),
                 location=make_place("Shelf"))
        self.act(order, "end")
        order.refresh_from_db()
        self.assertEqual(order.ended, TODAY)
        self.assertEqual(order.state, "ended")

    def test_only_a_batch_of_the_substance_made_by_a_run_of_the_order_counts(
            self) -> None:
        """Requirement: Order record (its product batches those of the
        batches its runs made whose substance is the order's)."""
        order = self.running()
        other = self.running()
        make_batch(self.kl, substance=substance_for("Probe"),
                   run=run_of(order.stages.get(position=1)))
        make_batch(self.kl, substance=order.substance)
        make_batch(self.kl, substance=order.substance, source="bought",
                   supplier="sigma")
        make_batch(self.kl, substance=order.substance,
                   run=run_of(other.stages.get(position=1)))
        done = self.act(order, "end")
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)

    def test_a_batch_of_any_run_of_the_order_counts(self) -> None:
        order = self.running()
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=1)))
        self.act(order, "end")
        order.refresh_from_db()
        self.assertEqual(order.ended, TODAY)

    def test_a_batch_of_a_failed_run_is_no_product_batch(self) -> None:
        """Requirement: Order record (product batches: made by a run that
        has not failed)."""
        order = self.running()
        failed = add_run(order.stages.get(position=1), status="failed",
                         journal_entry="AE-1/9")
        make_batch(self.kl, substance=order.substance, run=failed)
        self.assertFalse(order.has_product_batch)
        done = self.act(order, "end")
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)

    def test_a_batch_of_a_failed_run_does_not_stop_a_failure(self) -> None:
        order = self.running()
        failed = add_run(order.stages.get(position=1), status="failed",
                         journal_entry="AE-1/9")
        make_batch(self.kl, substance=order.substance, run=failed)
        self.act(order, "fail")
        order.refresh_from_db()
        self.assertTrue(order.failed)

    def test_a_batch_of_a_second_run_counts_after_a_failed_one(self) -> None:
        order = self.running()
        stage = order.stages.get(position=1)
        failed = add_run(stage, status="failed", journal_entry="AE-1/9")
        make_batch(self.kl, substance=order.substance, run=failed)
        make_batch(self.kl, substance=order.substance,
                   run=add_run(stage, status="done",
                               journal_entry="AE-1/10"))
        self.assertEqual(order.product_batches().count(), 1)
        self.act(order, "end")
        order.refresh_from_db()
        self.assertEqual(order.ended, TODAY)

    def test_a_run_that_fails_later_takes_its_batch_out(self) -> None:
        order = self.running()
        run = run_of(order.stages.get(position=1),
                     journal_entry="AE-1/9", status="in_progress")
        make_batch(self.kl, substance=order.substance, run=run)
        self.assertTrue(order.has_product_batch)
        run_of(order.stages.get(position=1), status="failed")
        self.assertFalse(order.has_product_batch)

    def test_a_refused_end_writes_nothing_off(self) -> None:
        order = self.running()
        flask = make_vessel(
            self.kl, substance=substance_for("Probe"), unit="mg",
            amount="300", flask=True, run=run_of(order.stages.get(position=1)))
        self.act(order, "end")
        self.assertEqual(Vessel.objects.get(pk=flask.pk).amount,
                         Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)


class WriteOffTests(ActionCase):
    """Requirement: Order record (ending, failing or cancelling writes
    off what the flasks hold) and Order actions (`end`, `fail`)."""

    def running(self, **fields):
        return make_order(self.kl, "CH-0012", started=past(1), stages=2,
                          **fields)

    def test_ending_writes_off_the_flask(self) -> None:
        """Scenario: Ending writes off a small rest."""
        order = self.running()
        batch = make_product_batch(order, "2", "g", flask=True)
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        stored = batch.vessels.get(flask=False)
        self.act(order, "end")
        order.refresh_from_db()
        self.assertEqual(order.state, "ended")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = flask.movements.order_by("-pk").first()
        self.assertEqual((latest.kind, latest.amount, latest.amount_after,
                          latest.date, latest.user),
                         ("remainder", Decimal("50"), Decimal("0"), TODAY,
                          self.kl))
        stored.refresh_from_db()
        self.assertEqual(stored.amount, Decimal("1950"))

    def test_the_message_names_each_amount_written_off(self) -> None:
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        done = self.act(order, "end")
        text = " ".join(m.message for m in sent_messages(done))
        self.assertTrue(has_amount(text, "0,05", "g"), text)

    def test_the_message_names_the_amounts_of_several_flasks(self) -> None:
        order = self.running()
        first = make_product_batch(order, "2", "g", flask=True,
                                   number="K-A").vessels.get()
        transfer(self.kl, first, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        second = make_batch(self.kl, substance=substance_for("Probe"),
                            number="K-B",
                            run=run_of(order.stages.get(position=1)))
        second_flask = make_vessel(self.kl, second, unit="mg", amount="300",
                                   flask=True)
        transfer(self.kl, second_flask, amount=Decimal("290"),
                 location=make_place("Shelf"))
        done = self.act(order, "end")
        text = " ".join(m.message for m in sent_messages(done))
        self.assertTrue(has_amount(text, "0,05", "g"), text)
        self.assertTrue(has_amount(text, "10", "mg"), text)

    def test_ending_with_an_empty_flask_writes_nothing_off(self) -> None:
        order = self.running()
        batch = make_product_batch(order, "2", "g", flask=True)
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("2"),
                 location=make_place("Shelf"))
        count = flask.movements.count()
        self.act(order, "end")
        self.assertEqual(flask.movements.count(), count)

    def test_failing_writes_off_an_intermediates_flask(self) -> None:
        """Scenario: Failing disposes after a confirmation."""
        order = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        confirm_url = order_url(order, "fail/confirm")
        confirm = page(self.client.get(confirm_url)).find(
            "input", name="confirm_flasks").get("value")
        with frozen(berlin(2026, 11, 4)):
            done = self.client.post(confirm_url, {"confirm_flasks": confirm})
        order.refresh_from_db()
        self.assertEqual(order.state, "failed")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = flask.movements.order_by("-pk").first()
        self.assertEqual((latest.kind, latest.amount, latest.date,
                          latest.note),
                         ("disposal", Decimal("300"), TODAY,
                          f"Auftrag {order.number} fehlgeschlagen"))
        text = " ".join(m.message for m in sent_messages(done))
        self.assertIn("300", text)

    def test_the_flask_of_another_orders_batch_stays(self) -> None:
        order = self.running()
        other = self.running()
        make_product_batch(order, "2", "g")
        flask = make_product_batch(other, "3", "g", flask=True
                                   ).vessels.get()
        self.act(order, "end")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("3000"))

    def test_the_remainder_is_booked_in_the_ending_transaction(self) -> None:
        """A refused action writes off nothing; an applied one
        both ends the order and writes off."""
        order = self.running()
        batch = make_product_batch(order, "2", "g", flask=True)
        flask = batch.vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        self.act(order, "end")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        order.refresh_from_db()
        self.assertEqual(order.ended, TODAY)


class FailTests(ActionCase):

    def running(self, **fields):
        return make_order(self.kl, "Aspirin", started=past(1), stages=2,
                          done=1, **fields)

    def test_a_failed_synthesis(self) -> None:
        """Scenario: A failed synthesis."""
        order = self.running()
        done = self.act(order, "fail")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.ended, order.failed), (TODAY, True))
        self.assertEqual(order.state, "failed")
        self.assertFalse(order.needs_follow_up)
        self.assertEqual(len(sent_messages(done)), 1)
        self.assertNotEqual(sent_messages(done)[0].level, messages.ERROR)

    def test_the_stages_stay_as_they_are(self) -> None:
        """Requirement: Order actions (`fail` leaves its stages as they
        are)."""
        order = self.running()
        self.act(order, "fail")
        order.refresh_from_db()
        self.assertEqual(order.ended, TODAY)
        self.assertEqual(done_days(order), [past(2), None])

    def test_the_change_is_recorded(self) -> None:
        """Requirement: Order actions (records the change in its
        history)."""
        order = self.running()
        self.act(order, "fail")
        newest = order.history.first()
        self.assertEqual((newest.history_type, newest.history_user,
                          newest.failed, newest.ended),
                         ("~", self.kl, True, TODAY))

    def test_the_page_shows_the_state(self) -> None:
        order = self.running()
        self.act(order, "fail")
        text = page(self.client.get(order_url(order))).text()
        self.assertIn("Fehlgeschlagen", text)
        self.assertNotIn("Nacharbeit", text)

    def test_an_order_with_a_product_batch_cannot_fail(self) -> None:
        """Requirement: Order actions (`fail` on a running order without a
        product batch)."""
        order = self.running()
        make_product_batch(order)
        done = self.act(order, "fail")
        order.refresh_from_db()
        self.assertEqual((order.failed, order.ended), (False, None))
        self.assertEqual(order.history.count(), 1)
        self.assertEqual([m.level for m in sent_messages(done)],
                         [messages.ERROR])

    def test_a_batch_of_an_intermediate_does_not_stop_a_failure(
            self) -> None:
        order = self.running()
        make_batch(self.kl, substance=substance_for("Probe"),
                   run=run_of(order.stages.get(position=1)))
        self.act(order, "fail")
        order.refresh_from_db()
        self.assertTrue(order.failed)

    def test_fail_does_not_apply_to_other_states(self) -> None:
        for state, fields in (
                ("planned", {}),
                ("ended", {"started": past(1), "ended": past(2),
                           "failed": True}),
                ("cancelled", {"started": past(1), "cancelled": True})):
            with self.subTest(state=state):
                order = make_order(self.kl, "Aspirin", **fields)
                before = (order.failed, order.ended, order.history.count())
                done = self.act(order, "fail")
                self.assertRedirects(done, order_url(order),
                                     fetch_redirect_response=False)
                order.refresh_from_db()
                self.assertEqual((order.failed, order.ended,
                                  order.history.count()), before)
                self.assertEqual(sent_messages(done)[-1].level,
                                 messages.ERROR)

    def test_an_ended_order_that_has_not_failed_cannot_fail(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1),
                           ended=past(2))
        self.act(order, "fail")
        order.refresh_from_db()
        self.assertFalse(order.failed)

    def test_no_action_applies_to_a_failed_order(self) -> None:
        order = self.running()
        self.act(order, "fail")
        for action in ("start", "end", "fail", "cancel"):
            with self.subTest(action=action):
                done = self.act(order, action)
                self.assertEqual(sent_messages(done)[-1].level,
                                 messages.ERROR)
        self.assertEqual(set(self.offered(order)), set())


class RemovedFlagActionsTests(ActionCase):

    def test_report_and_qc_list_actions_are_gone(self) -> None:
        order = make_order(self.kl, started=past(1), ended=past(2))
        for action in ("report", "qc-list"):
            with self.subTest(action=action):
                self.assertEqual(self.act(order, action).status_code, 404)


class ButtonTests(ActionCase):

    def test_the_actions_that_apply_are_offered(self) -> None:
        cases = [
            ({}, set()),
            ({"stages": 1}, {"start"}),
            ({"started": past(1), "stages": 2}, set()),
            ({"started": past(1), "stages": 2, "run": True}, set()),
            ({"started": past(1), "stages": 2, "run": "product"},
             {"end"}),
            ({"started": past(1), "stages": 2, "done": 2}, set()),
            ({"started": past(1)}, set()),
            ({"started": past(1), "stages": 2, "batch": True}, {"end"}),
            ({"started": past(1), "stages": 2, "batch": True,
              "run": True}, {"end"}),
            ({"started": past(1), "stages": 2, "done": 2, "batch": True},
             {"end"}),
            ({"started": past(1), "ended": past(2)}, set()),
            ({"cancelled": True}, set()),
            ({"started": past(1), "cancelled": True}, set()),
            ({"started": past(1), "ended": past(2), "failed": True},
             set()),
        ]
        for fields, expected in cases:
            with self.subTest(fields=fields):
                fields = dict(fields)
                batch = fields.pop("batch", False)
                run = fields.pop("run", False)
                order = make_order(self.kl, **fields)
                if run == "product":
                    done_run(stages_of(order)[0])
                elif run:
                    intermediate_run(stages_of(order)[0])
                if batch:
                    make_product_batch(order)
                self.assertEqual(set(self.offered(order)), expected)

    def test_order_offers_applicable_confirmation_links(self) -> None:
        for fields, has_product, expected in (
                ({}, False, {"cancel"}),
                ({"started": past(1)}, False, {"cancel", "fail"}),
                ({"started": past(1)}, True, {"cancel"}),
                ({"cancelled": True}, False, set()),
                ({"started": past(1), "ended": past(2)}, False, set()),
                ({"started": past(1), "ended": past(2), "failed": True},
                 False, set())):
            with self.subTest(fields=fields, has_product=has_product):
                order = make_order(self.kl, stages=1, **fields)
                if has_product:
                    make_product_batch(order)
                root = page(self.client.get(order_url(order)))
                self.assertIsNotNone(root.find(
                    "a", href=order_url(order, "edit")))
                for action, label in (("cancel", "Verwerfen"),
                                      ("fail", "Fehlgeschlagen")):
                    self.assertIsNone(root.find(
                        "form", action=order_url(order, action)))
                    link = root.find(
                        "a", href=order_url(order, f"{action}/confirm"))
                    self.assertEqual(link is not None, action in expected)
                    if link is not None:
                        self.assertEqual(link.text(), label)
                        self.assertIn("data-dialog", link.attrs)

    def stocked(self):
        """A running order with a product batch, whose current stage may
        be marked done."""
        order = make_order(self.kl, started=past(1), stages=2)
        make_product_batch(order)
        done_run(stages_of(order)[0])
        return order

    def test_buttons_are_labelled(self) -> None:
        planned = make_order(self.kl, stages=1)
        for shown in (self.offered(planned), self.offered(self.stocked())):
            for action, form in shown.items():
                with self.subTest(action=action):
                    button = form.find("button") if action == "start" else form
                    self.assertEqual(button.text(), LABELS_DE[action])

    def test_buttons_are_labelled_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        shown = {**self.offered(make_order(self.kl, stages=1)),
                 **self.offered(self.stocked())}
        self.assertEqual(set(shown), set(ACTIONS))
        for action, form in shown.items():
            with self.subTest(action=action):
                button = form.find("button") if action == "start" else form
                self.assertEqual(button.text(), LABELS_EN[action])

    def test_nothing_is_offered_without_a_sign_in(self) -> None:
        orders = [make_order(self.kl, stages=1),
                  make_order(self.kl, started=past(1)),
                  make_order(self.kl, started=past(1), ended=past(2))]
        self.client.logout()
        for order in orders:
            with self.subTest(order=order.number):
                self.assertEqual(self.offered(order), {})


class ConcurrencyTests(ActionCase):

    def test_an_action_writes_only_its_own_fields(self) -> None:
        """A change committed between an action's read and its save
        survives the save."""
        from dataclasses import replace
        from unittest import mock

        from tasks.models import Order
        from tasks.views import actions
        order = make_order(self.kl, stages=1)
        start = actions.ACTIONS["start"]

        def meanwhile(current):
            Order.objects.filter(pk=current.pk).update(note="concurrent")
            return start.change(current)

        with mock.patch.dict(actions.ACTIONS,
                             {"start": replace(start, change=meanwhile)}):
            self.act(order, "start")
        order.refresh_from_db()
        self.assertEqual(order.started, TODAY)
        self.assertEqual(order.note, "concurrent")
