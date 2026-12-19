"""Tests of stage and task state actions, checklist toggles, and task/
checklist forms (task-tracker: Actions on tasks, Forms of tasks)."""

import json
from datetime import date
from typing import Any

from django.contrib import messages
from django.test import override_settings

from . import (add_run, add_task, berlin, context_form, done_run, field_value,
               forget_messages, fresh_entry, frozen, make_article, make_batch,
               make_item, make_order, make_vessel, make_withdrawal, order_url,
               page, past, run_of, sent_messages, substance_for)
from .collection_support import add_longer_sequences
from .journal_support import entry_of, run_journal_url
from .order_support import OrderCase, make_product_batch, stages_of
from .test_form_dialogs import HTMX


def empty_checks() -> dict[str, str]:
    """Empty management data for the ``checks`` formset."""
    return {
        "checks-TOTAL_FORMS": "0",
        "checks-INITIAL_FORMS": "0",
        "checks-MIN_NUM_FORMS": "0",
        "checks-MAX_NUM_FORMS": "1000",
    }


def checks_payload(rows: list[tuple[str | None, str, bool]],
                   initial_count: int = 0) -> dict[str, str]:
    """Build management and row fields for a ``checks`` formset of
    ``(id, text, delete)`` entries."""
    data = {
        "checks-TOTAL_FORMS": str(len(rows)),
        "checks-INITIAL_FORMS": str(initial_count),
        "checks-MIN_NUM_FORMS": "0",
        "checks-MAX_NUM_FORMS": "1000",
    }
    for idx, (pk, text, delete) in enumerate(rows):
        data[f"checks-{idx}-id"] = "" if pk is None else str(pk)
        data[f"checks-{idx}-text"] = text
        if delete:
            data[f"checks-{idx}-DELETE"] = "on"
    return data


class StageActionTests(OrderCase):
    """Tests of ``/orders/<number>/stages/<id>/<action>/``
    (task-tracker: Actions on tasks)."""

    def stage_url(self, order: Any, stage: Any, action: str) -> str:
        return f"/orders/{order.number}/stages/{stage.pk}/{action}/"

    def test_labels_of_done(self) -> None:
        """Scenario: Labels of done."""
        for language, labels in (
                ("de", ("Ansatz abschließen", "Erledigt",
                        "Stufe abschließen")),
                ("en", ("Close run", "Done", "Close stage"))):
            with self.subTest(language=language), override_settings(
                    ORGSYNDB_LANGUAGE=language):
                order = make_order(self.kl, "Aspirin", started=past(1),
                                   stages=1)
                stage = stages_of(order)[0]
                run = run_of(stage, journal_entry=fresh_entry(self.kl),
                             status="in_progress")
                analytics = add_task(order, "analytics", parent=run)
                root = page(self.client.get(order_url(order)))
                for task, label in zip((run, analytics), labels[:2],
                                       strict=True):
                    with self.subTest(task=task.kind):
                        form = root.find(
                            "form", action=order_url(
                                order, f"tasks/{task.pk}/done"))
                        self.assertIsNotNone(form)
                        self.assertEqual(form.find("button").text(), label)

                make_batch(self.kl, substance=order.substance, run=run)
                run_of(stage, status="done")
                root = page(self.client.get(order_url(order)))
                form = root.find(
                    "form", action=self.stage_url(order, stage, "done"))
                self.assertIsNotNone(form)
                self.assertEqual(form.find("button").text(), labels[2])

    def test_stage_actions_finish_in_order_and_reopen_last_finished(
            self) -> None:
        """Scenario: A stage done from the page."""
        order = make_order(self.kl, "Aspirin", started=past(1), stages=3)
        stage1, stage2, stage3 = stages_of(order)
        done_run(stage1)

        with frozen(berlin(2026, 11, 5)):
            done = self.client.post(self.stage_url(order, stage1, "done"))
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        stage1.refresh_from_db()
        self.assertEqual((stage1.status, stage1.done_on),
                         ("done", date(2026, 11, 5)))
        self.assertEqual(stage1.history.first().history_user, self.kl)

        # Out-of-order action on stage 3 is refused.
        refused = self.client.post(self.stage_url(order, stage3, "done"))
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        stage3.refresh_from_db()
        self.assertEqual((stage3.status, stage3.done_on), ("open", None))
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)

        # Reopen stage 1 leaves it open without a date.
        reopened = self.client.post(self.stage_url(order, stage1, "reopen"))
        self.assertRedirects(reopened, order_url(order),
                             fetch_redirect_response=False)
        stage1.refresh_from_db()
        self.assertEqual((stage1.status, stage1.done_on), ("open", None))

        # Finish stage 1 and skip stage 2: reopen is allowed on stage 2 only.
        self.client.post(self.stage_url(order, stage1, "done"))
        self.client.post(self.stage_url(order, stage2, "skip"))
        bad_reopen = self.client.post(self.stage_url(order, stage1, "reopen"))
        self.assertEqual(sent_messages(bad_reopen)[0].level, messages.ERROR)
        stage1.refresh_from_db()
        self.assertEqual(stage1.status, "done")

        self.client.post(self.stage_url(order, stage2, "reopen"))
        stage2.refresh_from_db()
        self.assertEqual(stage2.status, "open")

    def test_start_wait_fail_and_no_op_refusals(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        stage1, stage2 = stages_of(order)

        self.client.post(self.stage_url(order, stage1, "start"))
        stage1.refresh_from_db()
        self.assertEqual(stage1.status, "in_progress")
        # Repeating start does not change state -> refused.
        repeat = self.client.post(self.stage_url(order, stage1, "start"))
        self.assertEqual(sent_messages(repeat)[0].level, messages.ERROR)

        self.client.post(self.stage_url(order, stage1, "wait"))
        stage1.refresh_from_db()
        self.assertEqual(stage1.status, "waiting")

        self.client.post(self.stage_url(order, stage1, "fail"))
        stage1.refresh_from_db()
        self.assertEqual((stage1.status, stage1.done_on), ("failed", None))

        # Reopen on open stage2 is refused.
        bad_reopen = self.client.post(self.stage_url(order, stage2, "reopen"))
        self.assertEqual(sent_messages(bad_reopen)[0].level, messages.ERROR)

    def test_stage_actions_leave_runs_batches_withdrawals_and_journal_alone(
            self) -> None:
        """Requirement: Actions on tasks (the stage actions leave runs,
        batches, withdrawals and journal entries as they are)."""
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        entry = entry_of("AE-1/9")
        run = run_of(stage, journal_entry=entry, status="in_progress")
        batch = make_batch(self.kl, substance=order.substance, run=run)
        vessel = make_vessel(self.kl, substance=order.substance, amount="5")
        make_withdrawal(self.kl, vessel, run, "1")

        self.client.post(self.stage_url(order, stage, "skip"))
        stage.refresh_from_db()
        run.refresh_from_db()
        self.assertEqual(stage.status, "skipped")
        self.assertEqual((run.status, run.journal_entry), (
            "in_progress", entry))
        self.assertTrue(run.batches.filter(pk=batch.pk).exists())
        self.assertEqual(run.withdrawals.count(), 1)

    def test_a_stage_is_done_only_once_a_run_is_done_and_made_a_batch(
            self) -> None:
        """Requirement: Actions on tasks (`done` only once one of its
        runs is `done` and made a batch)."""
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage1 = stages_of(order)[0]

        def attempt() -> None:
            forget_messages(self.client)
            done = self.client.post(self.stage_url(order, stage1, "done"))
            self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
            stage1.refresh_from_db()
            self.assertEqual((stage1.status, stage1.done_on), ("open", None))

        attempt()
        run = run_of(stage1)
        attempt()
        make_batch(self.kl, substance=order.substance, run=run)
        attempt()
        run_of(stage1, journal_entry="AE-1/9", status="in_progress")
        attempt()
        run_of(stage1, status="done")
        forget_messages(self.client)
        done = self.client.post(self.stage_url(order, stage1, "done"))
        self.assertNotIn(
            messages.ERROR, [m.level for m in sent_messages(done)])
        stage1.refresh_from_db()
        self.assertEqual(stage1.status, "done")

    def test_a_stage_whose_only_batch_came_from_a_failed_run_waits(
            self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        run_of(stage, journal_entry="AE-1/9", status="done")
        failed = add_run(stage, status="failed", journal_entry="AE-1/10")
        make_batch(self.kl, substance=order.substance, run=failed)
        done = self.client.post(self.stage_url(order, stage, "done"))
        self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
        stage.refresh_from_db()
        self.assertEqual(stage.status, "open")

    def test_the_gate_leaves_the_other_stage_actions_alone(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=3)
        stage1, stage2, stage3 = stages_of(order)
        for action, status in (("start", "in_progress"),
                               ("wait", "waiting"), ("fail", "failed")):
            with self.subTest(action=action):
                fresh = make_order(self.kl, "Aspirin", started=past(1),
                                   stages=1)
                stage = stages_of(fresh)[0]
                self.client.post(self.stage_url(fresh, stage, action))
                stage.refresh_from_db()
                self.assertEqual(stage.status, status)
        self.client.post(self.stage_url(order, stage1, "skip"))
        stage1.refresh_from_db()
        self.assertEqual(stage1.status, "skipped")

    def test_stage_actions_require_running_order(self) -> None:
        for fields in ({},
                       {"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, "Aspirin", stages=1, **fields)
                stage = stages_of(order)[0]
                done = self.client.post(self.stage_url(order, stage, "done"))
                self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
                stage.refresh_from_db()
                self.assertEqual(stage.status, "open")

        ended = make_order(self.kl, "Aspirin", started=past(1), stages=2,
                           done=2)
        make_product_batch(ended)
        self.assertEqual(self.client.post(order_url(ended, "end")).status_code,
                         302)
        ended.refresh_from_db()
        self.assertEqual(ended.state, "ended")
        last_stage = stages_of(ended)[-1]
        refused = self.client.post(self.stage_url(ended, last_stage, "reopen"))
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)
        last_stage.refresh_from_db()
        self.assertEqual((last_stage.status, last_stage.done_on),
                         ("done", past(2)))

    def test_stage_action_from_htmx_returns_outline(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        stage1 = stages_of(order)[0]
        done_run(stage1)
        with frozen(berlin(2026, 11, 5)):
            response = self.client.post(
                self.stage_url(order, stage1, "done"), **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        self.assertIn("[1/2]", root.text())
        self.assertIn("erledigt am 05.11.2026", root.text())

    def test_no_failed_stage_in_a_routine_order(self) -> None:
        """Scenario: No failed stage in a routine order."""
        add_longer_sequences()
        cinnamic = substance_for("CH-0012")
        self.client.post("/orders/new/", {
            "substance": str(cinnamic.pk),
            "route": "sequence",
            "sequence": "SEQ-0993",
            "start_step": "1",
            "priority": "",
            "assignee": "",
            "planned_start": "",
            "note": "",
        })
        from tasks.models import Order
        order = Order.objects.latest("pk")
        self.client.post(order_url(order, "start"))
        stage = stages_of(order)[0]
        run = run_of(stage)

        shown = page(self.client.get(order_url(order)))
        skip_form = shown.find("form", action=self.stage_url(order, stage,
                                                             "skip"))
        self.assertIsNotNone(skip_form)
        self.assertEqual(skip_form.find("button").text(), "Überspringen")
        self.assertIsNone(
            shown.find("form", action=self.stage_url(order, stage, "fail")))

        refused = self.client.post(self.stage_url(order, stage, "fail"))
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)
        stage.refresh_from_db()
        self.assertEqual(stage.status, "open")

        self.client.post(run_journal_url(run), {"journal_entry": "AE-1/9"})
        self.client.post(order_url(order, f"tasks/{run.pk}/fail"))
        run.refresh_from_db()
        self.assertEqual(run.status, "failed")

    def test_stage_fail_offered_and_accepted_unless_routine(self) -> None:
        """Requirement: Actions on tasks (routine order: a sequence whose
        substance has an article)."""
        from inventory.models import Article
        from tasks.models import Order
        # Sequenced order without an article keeps stage fail.
        asa = substance_for("Acetylsalicylic acid")
        Article.objects.filter(substance=asa).delete()
        self.client.post("/orders/new/", {
            "substance": str(asa.pk),
            "route": "sequence",
            "sequence": "SEQ-0001",
            "start_step": "1",
            "priority": "",
            "assignee": "",
            "planned_start": "",
            "note": "",
        })
        no_article = Order.objects.latest("pk")
        self.client.post(order_url(no_article, "start"))
        stage_a = stages_of(no_article)[0]
        self.assertIsNotNone(page(self.client.get(order_url(no_article))).find(
            "form", action=self.stage_url(no_article, stage_a, "fail")))
        self.client.post(self.stage_url(no_article, stage_a, "fail"))
        stage_a.refresh_from_db()
        self.assertEqual(stage_a.status, "failed")

        # Unnumbered article on a sequenced order makes it routine.
        asa = substance_for("Acetylsalicylic acid")
        make_article(asa)
        self.client.post("/orders/new/", {
            "substance": str(asa.pk),
            "route": "sequence",
            "sequence": "SEQ-0001",
            "start_step": "1",
            "priority": "",
            "assignee": "",
            "planned_start": "",
            "note": "",
        })
        unnumbered = Order.objects.latest("pk")
        self.client.post(order_url(unnumbered, "start"))
        stage_u = stages_of(unnumbered)[0]
        self.assertIsNone(page(self.client.get(order_url(unnumbered))).find(
            "form", action=self.stage_url(unnumbered, stage_u, "fail")))
        refused = self.client.post(
            self.stage_url(unnumbered, stage_u, "fail"))
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)
        stage_u.refresh_from_db()
        self.assertEqual(stage_u.status, "open")

        # Non-sequenced order with an article keeps stage fail.
        plain_article = make_order(
            self.kl, "CH-0012", started=past(1), stages=1)
        stage_p = stages_of(plain_article)[0]
        self.assertIsNotNone(
            page(self.client.get(order_url(plain_article))).find(
                "form", action=self.stage_url(
                    plain_article, stage_p, "fail")))
        self.client.post(self.stage_url(plain_article, stage_p, "fail"))
        stage_p.refresh_from_db()
        self.assertEqual(stage_p.status, "failed")


class TaskAndCheckActionTests(OrderCase):
    """Tests of ``/orders/<number>/tasks/<id>/<action>/`` and
    ``/orders/<number>/checks/<id>/toggle/``."""

    def sub_url(self, order: Any, sub: Any, action: str) -> str:
        return f"/orders/{order.number}/tasks/{sub.pk}/{action}/"

    def test_task_state_actions_work_on_planned_running_and_ended(
            self) -> None:
        for fields in ({}, {"started": past(1)},
                       {"started": past(1), "ended": past(2)}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, "Aspirin", **fields)
                sub = add_task(order, "report")
                with frozen(berlin(2026, 11, 5)):
                    self.client.post(self.sub_url(order, sub, "start"))
                    sub.refresh_from_db()
                    self.assertEqual(sub.status, "in_progress")
                    self.client.post(self.sub_url(order, sub, "wait"))
                    sub.refresh_from_db()
                    self.assertEqual(sub.status, "waiting")
                    self.client.post(self.sub_url(order, sub, "done"))
                    sub.refresh_from_db()
                    self.assertEqual((sub.status, sub.done_on),
                                     ("done", date(2026, 11, 5)))
                    self.client.post(self.sub_url(order, sub, "reopen"))
                    sub.refresh_from_db()
                    self.assertEqual((sub.status, sub.done_on),
                                     ("open", None))
                    self.client.post(self.sub_url(order, sub, "skip"))
                    sub.refresh_from_db()
                    self.assertEqual(sub.status, "skipped")

    def test_task_actions_and_check_toggles_refused_on_failed_or_cancelled(
            self) -> None:
        from tasks.models import ChecklistItem
        for fields in ({"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, "Aspirin", stages=1, **fields)
                sub = add_task(order, "report")
                chk = ChecklistItem.objects.create(
                    task=sub, text="Check", position=1)
                sub_res = self.client.post(self.sub_url(order, sub, "done"))
                chk_res = self.client.post(
                    f"/orders/{order.number}/checks/{chk.pk}/toggle/")
                self.assertEqual(sent_messages(sub_res)[0].level,
                                 messages.ERROR)
                self.assertEqual(sent_messages(chk_res)[0].level,
                                 messages.ERROR)
                sub.refresh_from_db()
                chk.refresh_from_db()
                self.assertEqual(sub.status, "open")
                self.assertIsNone(chk.done_on)

    def test_ticking_from_htmx(self) -> None:
        """Scenario: Ticking from htmx."""
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        analytics = add_task(order, "analytics", stage=stage)
        items = [
            ChecklistItem.objects.create(
                task=analytics, text=label, position=idx)
            for idx, label in enumerate(("1H-NMR", "13C-NMR"), start=1)
        ]

        toggle = f"/orders/{order.number}/checks/{items[0].pk}/toggle/"
        with frozen(berlin(2026, 11, 4)):
            res = self.client.post(toggle, **HTMX)
        self.assertEqual(res.status_code, 200)
        root = page(res)
        self.assertIsNone(root.find("html"))
        outline = root.find(id="task-outline")
        self.assertIsNotNone(outline)
        task = outline.find(id=f"task-{analytics.pk}")
        button = task.find("form", action=toggle).find("button")
        self.assertIn("1H-NMR", button.text())
        self.assertEqual(button.get("aria-pressed"), "true")
        self.assertIn("☑", button.text())
        self.assertIn("[1/2]", task.text())
        self.assertIn("Checkliste [1/2]", outline.text())
        items[0].refresh_from_db()
        self.assertEqual((items[0].done_on, items[0].done_by),
                         (date(2026, 11, 4), self.kl))

        # Toggling again unticks it.
        res2 = self.client.post(toggle, **HTMX)
        self.assertEqual(res2.status_code, 200)
        self.assertIn("[0/2]", page(res2).text())
        items[0].refresh_from_db()
        self.assertIsNone(items[0].done_on)
        self.assertIsNone(items[0].done_by)

    def test_unknown_or_cross_order_ids_return_404(self) -> None:
        from tasks.models import ChecklistItem
        t1 = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        t2 = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        sub2 = add_task(t2, "report")
        chk2 = ChecklistItem.objects.create(
            task=sub2, text="Check", position=1)
        stage2 = stages_of(t2)[0]
        for url in (
            self.stage_url_for(t1, stage2, "done"),
            self.sub_url(t1, sub2, "done"),
            f"/orders/{t1.number}/checks/{chk2.pk}/toggle/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url).status_code, 404)

    def stage_url_for(self, order: Any, stage: Any, action: str) -> str:
        return f"/orders/{order.number}/stages/{stage.pk}/{action}/"


class RunActionTests(OrderCase):
    """Tests of the state actions on runs (task-tracker: Actions on
    tasks, Stage and task states)."""

    def run_url(self, order: Any, run: Any, action: str) -> str:
        return f"/orders/{order.number}/tasks/{run.pk}/{action}/"

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "Aspirin", started=past(1),
                                stages=1)
        self.run = run_of(stages_of(self.order)[0])

    def act(self, action: str) -> Any:
        forget_messages(self.client)
        with frozen(berlin(2026, 11, 5)):
            return self.client.post(self.run_url(self.order, self.run,
                                                 action))

    def status(self) -> tuple[str, Any]:
        self.run.refresh_from_db()
        return self.run.status, self.run.done_on

    def test_a_run_starts_with_its_entry(self) -> None:
        """Scenario: A run starts with its entry."""
        refused = self.act("start")
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)
        self.assertEqual(self.status(), ("open", None))
        self.client.post(f"{run_journal_url(self.run)}",
                         {"journal_entry": "AE-1/9"})
        started = self.act("start")
        self.assertNotIn(
            messages.ERROR, [m.level for m in sent_messages(started)])
        self.assertEqual(self.status(), ("in_progress", None))

    def test_a_run_waits_for_its_journal_entry(self) -> None:
        hint = "Abschließen nach Laborjournal-Eintrag"
        url = order_url(self.order)
        action = self.run_url(self.order, self.run, "done")
        before = page(self.client.get(url))
        self.assertIn(hint, before.text())
        self.assertIsNone(before.find("form", action=action))

        self.client.post(run_journal_url(self.run),
                         {"journal_entry": "AE-1/9"})
        after = page(self.client.get(url))
        self.assertNotIn(hint, after.text())
        form = after.find("form", action=action)
        self.assertIsNotNone(form)
        self.assertIn("Ansatz abschließen", form.text())

    def test_start_done_and_fail_need_an_entry(self) -> None:
        """Requirement: Actions on tasks (on a run `start`, `done` and
        `fail` only while it names a journal entry)."""
        for action in ("start", "done", "fail"):
            with self.subTest(action=action):
                refused = self.act(action)
                self.assertEqual(sent_messages(refused)[0].level,
                                 messages.ERROR)
                self.assertEqual(self.status(), ("open", None))

    def test_the_other_actions_need_no_entry(self) -> None:
        for action, expected in (("wait", ("waiting", None)),
                                 ("reopen", ("open", None)),
                                 ("skip", ("skipped", None))):
            with self.subTest(action=action):
                self.act(action)
                self.assertEqual(self.status(), expected)

    def test_a_run_named_an_entry_may_start_finish_and_fail(self) -> None:
        run_of(stages_of(self.order)[0], journal_entry="AE-1/9")
        self.act("start")
        self.assertEqual(self.status(), ("in_progress", None))
        self.act("done")
        self.assertEqual(self.status(), ("done", date(2026, 11, 5)))
        self.act("reopen")
        self.assertEqual(self.status(), ("open", None))
        self.act("fail")
        self.assertEqual(self.status(), ("failed", None))

    def test_a_run_may_be_done_without_a_batch(self) -> None:
        """Requirement: Actions on tasks (only the stage's `done` needs a
        batch)."""
        run_of(stages_of(self.order)[0], journal_entry="AE-1/9")
        self.act("done")
        self.assertEqual(self.status()[0], "done")
        self.assertEqual(self.run.batches.count(), 0)

    def test_a_run_may_be_started_on_a_planned_order(self) -> None:
        planned = make_order(self.kl, "Aspirin", stages=1)
        run = run_of(stages_of(planned)[0], journal_entry="AE-1/8")
        self.client.post(self.run_url(planned, run, "start"))
        run.refresh_from_db()
        self.assertEqual(run.status, "in_progress")

    def test_a_run_changes_are_in_its_history(self) -> None:
        run_of(stages_of(self.order)[0], journal_entry="AE-1/9")
        self.act("start")
        newest = self.run.history.order_by("-history_id").first()
        self.assertEqual((newest.history_type, newest.status,
                          newest.history_user),
                         ("~", "in_progress", self.kl))

    def test_no_action_applies_on_a_failed_or_cancelled_order(self) -> None:
        for fields in ({"started": past(1), "ended": past(2),
                        "failed": True}, {"started": past(1),
                                          "cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, "Aspirin", stages=1, **fields)
                run = run_of(stages_of(order)[0], journal_entry=fresh_entry(
                    self.kl))
                forget_messages(self.client)
                refused = self.client.post(self.run_url(order, run, "start"))
                self.assertEqual(sent_messages(refused)[0].level,
                                 messages.ERROR)
                run.refresh_from_db()
                self.assertEqual(run.status, "open")


    def test_a_run_of_an_ended_order_stays_as_it_is(self) -> None:
        """Scenario: A run of an ended order stays as it is."""
        order = make_order(self.kl, "Aspirin", started=past(1),
                           ended=past(3), stages=1)
        run = done_run(stages_of(order)[0], substance=order.substance)
        for action in ("fail", "reopen", "start"):
            with self.subTest(action=action):
                forget_messages(self.client)
                refused = self.client.post(self.run_url(order, run, action))
                self.assertEqual(sent_messages(refused)[0].level,
                                 messages.ERROR)
                run.refresh_from_db()
                self.assertEqual(run.status, "done")
        self.assertEqual(len(order.product_batches()), 1)

class TaskFormTests(OrderCase):
    """Tests of ``/orders/<number>/tasks/new/``, ``edit/``, ``delete/``,
    and ``/orders/<number>/stages/<id>/checklist/``
    (task-tracker: Forms of tasks)."""

    def new_url(self, order: Any, parent: str) -> str:
        return f"/orders/{order.number}/tasks/new/?parent={parent}"

    def kind_values(self, root: Any) -> set[str]:
        select = root.find("select", name="kind")
        if select is not None:
            return {o.get("value") for o in select.find_all("option")
                    if o.get("value")}
        radios = root.find_all("input", type="radio", name="kind")
        return {r.get("value") for r in radios if r.get("value")}

    def test_a_filling_task(self) -> None:
        """Scenario: A filling task."""
        from tasks.models import Task
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        other_item = make_item(self.kl, "CH-0013")
        order = make_order(self.kl, cinnamic, started=past(1), stages=2,
                           done=1)
        last_stage = stages_of(order)[1]

        url = self.new_url(order, f"stage-{last_stage.pk}")
        shown = self.client.get(url, **HTMX)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIsNone(root.find("html"))
        self.assertIn("Neue Aufgabe", root.text())
        self.assertEqual(
            self.kind_values(root),
            {"analytics", "filling", "report", "other"})
        item_select = root.find("select", name="item")
        item_vals = {o.get("value") for o in item_select.find_all("option")
                     if o.get("value")}
        self.assertIn(str(item.pk), item_vals)
        self.assertNotIn(str(other_item.pk), item_vals)

        posted = self.client.post(url, {
            "kind": "filling",
            "title": "",
            "assignee": "",
            "note": "",
            "item": str(item.pk),
            "count": "10",
            **empty_checks(),
        }, **HTMX)
        self.assertEqual(posted.status_code, 204)
        self.assertIn("lab-saved", posted.headers.get("HX-Trigger", ""))
        sub = Task.objects.get(order=order, stage=last_stage, kind="filling")
        self.assertEqual((sub.item, sub.count), (item, 10))
        self.assertIn("0/10", page(self.client.get(order_url(order))).text())

    def test_order_and_child_parent_allowed_kinds_and_refusals(self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "CH-0012", started=past(1), stages=1)
        stage = stages_of(order)[0]

        order_root = page(self.client.get(self.new_url(order, "order"),
                                          **HTMX))
        self.assertEqual(self.kind_values(order_root),
                         {"analytics", "report", "qc", "other"})
        # Filling at order level is refused.
        bad = self.client.post(self.new_url(order, "order"), {
            "kind": "filling", **empty_checks()})
        self.assertEqual(bad.status_code, 200)
        self.assertTrue(context_form(bad).errors)
        self.assertFalse(Task.objects.exists())

        # Create order-level report, then child under it.
        self.client.post(self.new_url(order, "order"), {
            "kind": "report", "reference": "REF-1", **empty_checks()})
        report = Task.objects.get(order=order, kind="report")

        child_url = self.new_url(order, f"task-{report.pk}")
        child_root = page(self.client.get(child_url, **HTMX))
        self.assertNotIn("qc", self.kind_values(child_root))
        self.assertNotIn("filling", self.kind_values(child_root))
        posted = self.client.post(child_url, {
            "kind": "other", "title": "Appendix", **empty_checks(),
        }, **HTMX)
        self.assertEqual(posted.status_code, 204)
        child = Task.objects.get(order=order, kind="other", title="Appendix")
        self.assertEqual(child.parent, report)
        self.assertIsNone(child.stage_id)

        # Parent of another order is refused.
        other = make_order(self.kl, "Aspirin", stages=1)
        other_stage = stages_of(other)[0]
        self.assertIn(
            self.client.get(
                self.new_url(order, f"stage-{other_stage.pk}")).status_code,
            (400, 404))

        # Stage-level parent cannot hold child tasks.
        analytics = add_task(order, "analytics", stage=stage)
        self.assertIn(
            self.client.get(
                self.new_url(order, f"task-{analytics.pk}")).status_code,
            (400, 404))

    def test_a_run_form_offers_analytics_and_other_only(self) -> None:
        """Requirement: Forms of tasks (the kinds allowed under a run)."""
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        run = run_of(stages_of(order)[0])
        url = self.new_url(order, f"task-{run.pk}")
        root = page(self.client.get(url, **HTMX))
        self.assertEqual(self.kind_values(root), {"analytics", "other"})
        posted = self.client.post(url, {
            "kind": "other", "title": "Spektrum", **empty_checks()}, **HTMX)
        self.assertEqual(posted.status_code, 204)
        self.assertEqual(
            Task.objects.get(order=order, title="Spektrum").parent, run)
        bad = self.client.post(url, {"kind": "filling", **empty_checks()})
        self.assertEqual(bad.status_code, 200)
        self.assertTrue(context_form(bad).errors)

    def test_the_run_dialog_fixes_the_kind(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = order.stages.get()
        run_of(stage)
        task_url = self.new_url(order, f"stage-{stage.pk}")
        url = f"{task_url}&kind=run"
        shown = self.client.get(url, **HTMX)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIn("Neuer Ansatz", root.text())
        self.assertFalse(self.kind_values(root))

        posted = self.client.post(url, empty_checks(), **HTMX)
        self.assertEqual(posted.status_code, 204)
        runs = list(stage.tasks.filter(kind="run").order_by("position"))
        self.assertEqual(len(runs), 2)
        self.assertIsNone(runs[1].parent_id)
        self.assertIn("Ansatz 2",
                      page(self.client.get(order_url(order))).text())

    def test_the_stage_task_form_refuses_a_posted_run(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = order.stages.get()
        url = self.new_url(order, f"stage-{stage.pk}")
        refused = self.client.post(
            url, {"kind": "run", **empty_checks()}, **HTMX)
        self.assertEqual(refused.status_code, 200)
        self.assertTrue(context_form(refused).errors)
        self.assertFalse(stage.tasks.filter(kind="run").exists())

    def test_a_run_is_refused_at_the_order_level_and_under_a_task(
            self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        report = add_task(order, "report")
        for parent in ("order", f"task-{report.pk}"):
            with self.subTest(parent=parent):
                bad = self.client.post(self.new_url(order, parent), {
                    "kind": "run", **empty_checks()})
                self.assertEqual(bad.status_code, 200)
                self.assertTrue(context_form(bad).errors)
        self.assertFalse(Task.objects.filter(kind="run").exists())

    def test_a_run_that_did_work_is_not_deleted(self) -> None:
        """Requirement: Forms of tasks (refused for a run that names a
        journal entry, made a batch or took a withdrawal)."""
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        vessel = make_vessel(self.kl, substance=order.substance, amount="5")
        runs = {
            "entry": run_of(stage, journal_entry="AE-1/9"),
            "batch": add_run(stage),
            "withdrawal": add_run(stage),
        }
        make_batch(self.kl, substance=order.substance, run=runs["batch"])
        make_withdrawal(self.kl, vessel, runs["withdrawal"], "1")
        for name, run in runs.items():
            with self.subTest(work=name):
                url = f"/orders/{order.number}/tasks/{run.pk}/delete/"
                self.client.post(url, {}, **HTMX)
                self.assertTrue(Task.objects.filter(pk=run.pk).exists())

    def test_an_empty_run_is_deleted_with_its_tasks(self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        run = run_of(stages_of(order)[0])
        child = add_task(order, "analytics", parent=run)
        url = f"/orders/{order.number}/tasks/{run.pk}/delete/"
        deleted = self.client.post(url, {}, **HTMX)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Task.objects.filter(
            pk__in=[run.pk, child.pk]).exists())

    def test_analytics_default_checklist_boxes_can_be_unticked(self) -> None:
        from tasks.models import ChecklistItem, Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        url = self.new_url(order, f"stage-{stage.pk}")
        root = page(self.client.get(url, **HTMX))
        boxes = root.find_all("input", type="checkbox")
        default_boxes = [b for b in boxes if b.get("value") in (
            "1H-NMR", "13C-NMR", "LC-MS / HPLC", "Reinheit bestätigt")]
        self.assertEqual(len(default_boxes), 4)
        self.assertTrue(all("checked" in b.attrs for b in default_boxes))
        field_name = default_boxes[0].get("name")

        self.client.post(url, {
            "kind": "analytics",
            field_name: ["1H-NMR", "LC-MS / HPLC"],
            **checks_payload([(None, "Schmelzpunkt", False)]),
        })
        sub = Task.objects.get(order=order, stage=stage, kind="analytics")
        self.assertEqual(
            list(ChecklistItem.objects.filter(task=sub)
                 .order_by("position").values_list("text", flat=True)),
            ["1H-NMR", "LC-MS / HPLC", "Schmelzpunkt"])

    def test_save_and_add_another_reopens_same_parent(self) -> None:
        from tasks.models import Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        url = self.new_url(order, f"stage-{stage.pk}")

        htmx_res = self.client.post(url, {
            "kind": "other",
            "title": "Erste Prüfung",
            "again": "1",
            **empty_checks(),
        }, **HTMX)
        self.assertEqual(htmx_res.status_code, 200)
        trigger = json.loads(htmx_res.headers["HX-Trigger"]).get("lab-saved")
        self.assertTrue(trigger.get("again"))
        self.assertIn(f"parent=stage-{stage.pk}",
                      page(htmx_res).find("form").get("hx-post", ""))
        self.assertEqual(Task.objects.filter(order=order, stage=stage).count(),
                         1)

        page_res = self.client.post(url, {
            "kind": "other",
            "title": "Zweite Prüfung",
            "again": "1",
            **empty_checks(),
        })
        self.assertRedirects(page_res, url, fetch_redirect_response=False)
        self.assertEqual(Task.objects.filter(order=order, stage=stage).count(),
                         2)

    def test_edit_and_delete_task_preserve_ticked_and_cascade(self) -> None:
        from tasks.models import ChecklistItem, Task
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        report = add_task(order, "report", reference="OLD")
        child = add_task(order, "other", parent=report, title="Child")
        chk1 = ChecklistItem.objects.create(
            task=report, text="Keep me", position=1,
            done_on=past(2), done_by=self.kl)
        chk2 = ChecklistItem.objects.create(
            task=report, text="Remove me", position=2)

        edit_url = f"/orders/{order.number}/tasks/{report.pk}/edit/"
        shown = page(self.client.get(edit_url, **HTMX))
        self.assertIn("Bearbeiten", shown.text())
        # Kind is fixed on edit.
        kind_ctrl = shown.find(("select", "input"), name="kind")
        self.assertTrue(
            kind_ctrl is None or "disabled" in kind_ctrl.attrs
            or kind_ctrl.get("type") == "hidden")

        saved = self.client.post(edit_url, {
            "title": "Bericht final",
            "assignee": str(self.ae.pk),
            "note": "Aktualisiert",
            "reference": "NEW-REF",
            **checks_payload([
                (chk1.pk, "Kept & renamed", False),
                (chk2.pk, "Remove me", True),
                (None, "Added item", False),
            ], initial_count=2),
        }, **HTMX)
        self.assertEqual(saved.status_code, 204)
        report.refresh_from_db()
        self.assertEqual((report.title, report.assignee, report.reference),
                         ("Bericht final", self.ae, "NEW-REF"))
        chk1.refresh_from_db()
        self.assertEqual((chk1.text, chk1.done_on, chk1.done_by),
                         ("Kept & renamed", past(2), self.kl))
        self.assertFalse(ChecklistItem.objects.filter(pk=chk2.pk).exists())
        self.assertTrue(ChecklistItem.objects.filter(
            task=report, text="Added item").exists())

        del_url = f"/orders/{order.number}/tasks/{report.pk}/delete/"
        confirm_res = self.client.get(del_url, **HTMX)
        self.assertEqual(confirm_res.status_code, 200)
        self.assertIn("Bericht final", page(confirm_res).text())
        deleted = self.client.post(del_url, {}, **HTMX)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Task.objects.filter(pk=report.pk).exists())
        self.assertFalse(Task.objects.filter(pk=child.pk).exists())

    def test_stage_checklist_dialog(self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        chk1 = ChecklistItem.objects.create(
            stage=stage, text="Vorbereiten", position=1,
            done_on=past(2), done_by=self.kl)

        url = f"/orders/{order.number}/stages/{stage.pk}/checklist/"
        shown = self.client.get(url, **HTMX)
        self.assertEqual(shown.status_code, 200)
        self.assertIn("Vorbereiten", page(shown).text())

        done = self.client.post(url, checks_payload([
            (chk1.pk, "Vorbereiten", False),
            (None, "Nachspülen", False),
        ], initial_count=1), **HTMX)
        self.assertEqual(done.status_code, 204)
        items = list(ChecklistItem.objects.filter(stage=stage).order_by(
            "position"))
        self.assertEqual([i.text for i in items],
                         ["Vorbereiten", "Nachspülen"])
        self.assertEqual(items[0].done_on, past(2))

    def test_forms_refused_on_failed_or_cancelled_order_and_require_signin(
            self) -> None:
        for fields in ({"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, "Aspirin", stages=1, **fields)
                stage = stages_of(order)[0]
                sub = add_task(order, "report")
                for url in (
                    self.new_url(order, "order"),
                    f"/orders/{order.number}/tasks/{sub.pk}/edit/",
                    f"/orders/{order.number}/tasks/{sub.pk}/delete/",
                    f"/orders/{order.number}/stages/{stage.pk}/checklist/",
                ):
                    self.assertIn(self.client.get(url).status_code,
                                  (400, 403, 404))
                    self.assertIn(self.client.post(url, {}).status_code,
                                  (400, 403, 404))

        open_order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        open_stage = stages_of(open_order)[0]
        open_sub = add_task(open_order, "report")
        self.client.logout()
        for url in (
            self.new_url(open_order, "order"),
            f"/orders/{open_order.number}/tasks/{open_sub.pk}/edit/",
            f"/orders/{open_order.number}/tasks/{open_sub.pk}/delete/",
            f"/orders/{open_order.number}/stages/{open_stage.pk}/checklist/",
            f"/orders/{open_order.number}/stages/{open_stage.pk}/done/",
            f"/orders/{open_order.number}/tasks/{open_sub.pk}/done/",
        ):
            res = self.client.post(url, {})
            self.assertEqual(res.status_code, 302)
            self.assertIn("/accounts/login/", res["Location"])
