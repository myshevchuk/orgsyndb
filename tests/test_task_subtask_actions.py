"""Tests of stage and subtask state actions, checklist toggles, and subtask/
checklist forms (task-tracker: Subtask actions, Subtask forms)."""

import json
from datetime import date
from typing import Any

from django.contrib import messages
from django.test import override_settings

from . import (add_subtask, berlin, context_form, field_value, frozen,
               make_batch, make_item, make_task, make_vessel, make_withdrawal,
               page, past, sent_messages, substance_for, task_url)
from .journal_support import entry_of
from .task_support import TaskCase, make_product_batch, steps_of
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


class StageActionTests(TaskCase):
    """Tests of ``/tasks/<number>/steps/<id>/<action>/``
    (task-tracker: Subtask actions)."""

    def step_url(self, task: Any, step: Any, action: str) -> str:
        return f"/tasks/{task.number}/steps/{step.pk}/{action}/"

    def test_stage_actions_finish_in_order_and_reopen_last_finished(
            self) -> None:
        """Scenario: A stage done from the page."""
        task = make_task(self.kl, "Aspirin", started=past(1), steps=3)
        step1, step2, step3 = steps_of(task)

        with frozen(berlin(2026, 11, 5)):
            done = self.client.post(self.step_url(task, step1, "done"))
        self.assertRedirects(done, task_url(task),
                             fetch_redirect_response=False)
        step1.refresh_from_db()
        self.assertEqual((step1.status, step1.done_on),
                         ("done", date(2026, 11, 5)))
        self.assertEqual(step1.history.first().history_user, self.kl)

        # Out-of-order action on step 3 is refused.
        refused = self.client.post(self.step_url(task, step3, "done"))
        self.assertRedirects(refused, task_url(task),
                             fetch_redirect_response=False)
        step3.refresh_from_db()
        self.assertEqual((step3.status, step3.done_on), ("open", None))
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)

        # Reopen step 1 leaves it open without a date.
        reopened = self.client.post(self.step_url(task, step1, "reopen"))
        self.assertRedirects(reopened, task_url(task),
                             fetch_redirect_response=False)
        step1.refresh_from_db()
        self.assertEqual((step1.status, step1.done_on), ("open", None))

        # Finish step 1 and skip step 2: reopen is allowed on step 2 only.
        self.client.post(self.step_url(task, step1, "done"))
        self.client.post(self.step_url(task, step2, "skip"))
        bad_reopen = self.client.post(self.step_url(task, step1, "reopen"))
        self.assertEqual(sent_messages(bad_reopen)[0].level, messages.ERROR)
        step1.refresh_from_db()
        self.assertEqual(step1.status, "done")

        self.client.post(self.step_url(task, step2, "reopen"))
        step2.refresh_from_db()
        self.assertEqual(step2.status, "open")

    def test_start_wait_fail_and_no_op_refusals(self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=2)
        step1, step2 = steps_of(task)

        self.client.post(self.step_url(task, step1, "start"))
        step1.refresh_from_db()
        self.assertEqual(step1.status, "in_progress")
        # Repeating start does not change state -> refused.
        repeat = self.client.post(self.step_url(task, step1, "start"))
        self.assertEqual(sent_messages(repeat)[0].level, messages.ERROR)

        self.client.post(self.step_url(task, step1, "wait"))
        step1.refresh_from_db()
        self.assertEqual(step1.status, "waiting")

        self.client.post(self.step_url(task, step1, "fail"))
        step1.refresh_from_db()
        self.assertEqual((step1.status, step1.done_on), ("failed", None))

        # Reopen on open step2 is refused.
        bad_reopen = self.client.post(self.step_url(task, step2, "reopen"))
        self.assertEqual(sent_messages(bad_reopen)[0].level, messages.ERROR)

    def test_stage_actions_leave_batches_withdrawals_and_journal_alone(
            self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        step = steps_of(task)[0]
        entry = entry_of("AE-1/9")
        step.journal_entry = entry
        step.save()
        batch = make_batch(self.kl, substance=task.substance, task_step=step)
        vessel = make_vessel(self.kl, substance=task.substance, amount="5")
        make_withdrawal(self.kl, vessel, step, "1")

        self.client.post(self.step_url(task, step, "skip"))
        step.refresh_from_db()
        self.assertEqual(step.status, "skipped")
        self.assertEqual(step.journal_entry, entry)
        self.assertTrue(step.batches.filter(pk=batch.pk).exists())
        self.assertEqual(step.vessel_movements.count(), 1)

    def test_stage_actions_require_running_task(self) -> None:
        for fields in ({},
                       {"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                task = make_task(self.kl, "Aspirin", steps=1, **fields)
                step = steps_of(task)[0]
                done = self.client.post(self.step_url(task, step, "done"))
                self.assertEqual(sent_messages(done)[0].level, messages.ERROR)
                step.refresh_from_db()
                self.assertEqual(step.status, "open")

        ended = make_task(self.kl, "Aspirin", started=past(1), steps=2,
                          done=2)
        make_product_batch(ended)
        self.assertEqual(self.client.post(task_url(ended, "end")).status_code,
                         302)
        ended.refresh_from_db()
        self.assertEqual(ended.state, "ended")
        last_step = steps_of(ended)[-1]
        refused = self.client.post(self.step_url(ended, last_step, "reopen"))
        self.assertEqual(sent_messages(refused)[0].level, messages.ERROR)
        last_step.refresh_from_db()
        self.assertEqual((last_step.status, last_step.done_on),
                         ("done", past(2)))

    def test_stage_action_from_htmx_returns_outline(self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=2)
        step1 = steps_of(task)[0]
        with frozen(berlin(2026, 11, 5)):
            response = self.client.post(
                self.step_url(task, step1, "done"), **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        self.assertIn("[1/2]", root.text())
        self.assertIn("erledigt am 05.11.2026", root.text())


class SubtaskAndCheckActionTests(TaskCase):
    """Tests of ``/tasks/<number>/subtasks/<id>/<action>/`` and
    ``/tasks/<number>/checks/<id>/toggle/``."""

    def sub_url(self, task: Any, sub: Any, action: str) -> str:
        return f"/tasks/{task.number}/subtasks/{sub.pk}/{action}/"

    def test_subtask_state_actions_work_on_planned_running_and_ended(
            self) -> None:
        for fields in ({}, {"started": past(1)},
                       {"started": past(1), "ended": past(2)}):
            with self.subTest(fields=fields):
                task = make_task(self.kl, "Aspirin", **fields)
                sub = add_subtask(task, "report")
                with frozen(berlin(2026, 11, 5)):
                    self.client.post(self.sub_url(task, sub, "start"))
                    sub.refresh_from_db()
                    self.assertEqual(sub.status, "in_progress")
                    self.client.post(self.sub_url(task, sub, "wait"))
                    sub.refresh_from_db()
                    self.assertEqual(sub.status, "waiting")
                    self.client.post(self.sub_url(task, sub, "done"))
                    sub.refresh_from_db()
                    self.assertEqual((sub.status, sub.done_on),
                                     ("done", date(2026, 11, 5)))
                    self.client.post(self.sub_url(task, sub, "reopen"))
                    sub.refresh_from_db()
                    self.assertEqual((sub.status, sub.done_on),
                                     ("open", None))
                    self.client.post(self.sub_url(task, sub, "skip"))
                    sub.refresh_from_db()
                    self.assertEqual(sub.status, "skipped")

    def test_subtask_actions_and_check_toggles_refused_on_failed_or_cancelled(
            self) -> None:
        from tasks.models import ChecklistItem
        for fields in ({"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                task = make_task(self.kl, "Aspirin", steps=1, **fields)
                sub = add_subtask(task, "report")
                chk = ChecklistItem.objects.create(
                    subtask=sub, text="Check", position=1)
                sub_res = self.client.post(self.sub_url(task, sub, "done"))
                chk_res = self.client.post(
                    f"/tasks/{task.number}/checks/{chk.pk}/toggle/")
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
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        step = steps_of(task)[0]
        analytics = add_subtask(task, "analytics", step=step)
        items = [
            ChecklistItem.objects.create(
                subtask=analytics, text=label, position=idx)
            for idx, label in enumerate(("1H-NMR", "13C-NMR"), start=1)
        ]

        toggle = f"/tasks/{task.number}/checks/{items[0].pk}/toggle/"
        with frozen(berlin(2026, 11, 4)):
            res = self.client.post(toggle, **HTMX)
        self.assertEqual(res.status_code, 200)
        root = page(res)
        self.assertIsNone(root.find("html"))
        outline = root.find(id="task-outline")
        self.assertIsNotNone(outline)
        subtask = outline.find(id=f"subtask-{analytics.pk}")
        button = subtask.find("form", action=toggle).find("button")
        self.assertIn("1H-NMR", button.text())
        self.assertEqual(button.get("aria-pressed"), "true")
        self.assertIn("☑", button.text())
        self.assertIn("[1/2]", subtask.text())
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

    def test_unknown_or_cross_task_ids_return_404(self) -> None:
        from tasks.models import ChecklistItem
        t1 = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        t2 = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        sub2 = add_subtask(t2, "report")
        chk2 = ChecklistItem.objects.create(
            subtask=sub2, text="Check", position=1)
        step2 = steps_of(t2)[0]
        for url in (
            self.step_url_for(t1, step2, "done"),
            self.sub_url(t1, sub2, "done"),
            f"/tasks/{t1.number}/checks/{chk2.pk}/toggle/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url).status_code, 404)

    def step_url_for(self, task: Any, step: Any, action: str) -> str:
        return f"/tasks/{task.number}/steps/{step.pk}/{action}/"


class SubtaskFormTests(TaskCase):
    """Tests of ``/tasks/<number>/subtasks/new/``, ``edit/``, ``delete/``,
    and ``/tasks/<number>/steps/<id>/checklist/``
    (task-tracker: Subtask forms)."""

    def new_url(self, task: Any, parent: str) -> str:
        return f"/tasks/{task.number}/subtasks/new/?parent={parent}"

    def kind_values(self, root: Any) -> set[str]:
        select = root.find("select", name="kind")
        if select is not None:
            return {o.get("value") for o in select.find_all("option")
                    if o.get("value")}
        radios = root.find_all("input", type="radio", name="kind")
        return {r.get("value") for r in radios if r.get("value")}

    def test_a_filling_subtask(self) -> None:
        """Scenario: A filling subtask."""
        from tasks.models import Subtask
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        other_item = make_item(self.kl, "CH-0013")
        task = make_task(self.kl, cinnamic, started=past(1), steps=2)
        last_step = steps_of(task)[1]

        url = self.new_url(task, f"step-{last_step.pk}")
        shown = self.client.get(url, **HTMX)
        self.assertEqual(shown.status_code, 200)
        root = page(shown)
        self.assertIsNone(root.find("html"))
        self.assertIn("Neue Teilaufgabe", root.text())
        self.assertEqual(self.kind_values(root),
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
        sub = Subtask.objects.get(task=task, step=last_step, kind="filling")
        self.assertEqual((sub.item, sub.count), (item, 10))
        self.assertIn("0/10", page(self.client.get(task_url(task))).text())

    def test_task_and_child_parent_allowed_kinds_and_refusals(self) -> None:
        from tasks.models import Subtask
        task = make_task(self.kl, "CH-0012", started=past(1), steps=1)
        step = steps_of(task)[0]

        task_root = page(self.client.get(self.new_url(task, "task"), **HTMX))
        self.assertEqual(self.kind_values(task_root),
                         {"analytics", "report", "qc", "other"})
        # Filling at task level is refused.
        bad = self.client.post(self.new_url(task, "task"), {
            "kind": "filling", **empty_checks()})
        self.assertEqual(bad.status_code, 200)
        self.assertTrue(context_form(bad).errors)
        self.assertFalse(Subtask.objects.exists())

        # Create task-level report, then child under it.
        self.client.post(self.new_url(task, "task"), {
            "kind": "report", "reference": "REF-1", **empty_checks()})
        report = Subtask.objects.get(task=task, kind="report")

        child_url = self.new_url(task, f"subtask-{report.pk}")
        child_root = page(self.client.get(child_url, **HTMX))
        self.assertNotIn("qc", self.kind_values(child_root))
        self.assertNotIn("filling", self.kind_values(child_root))
        posted = self.client.post(child_url, {
            "kind": "other", "title": "Appendix", **empty_checks(),
        }, **HTMX)
        self.assertEqual(posted.status_code, 204)
        child = Subtask.objects.get(task=task, kind="other", title="Appendix")
        self.assertEqual(child.parent, report)
        self.assertIsNone(child.step_id)

        # Parent of another task is refused.
        other = make_task(self.kl, "Aspirin", steps=1)
        other_step = steps_of(other)[0]
        self.assertIn(
            self.client.get(
                self.new_url(task, f"step-{other_step.pk}")).status_code,
            (400, 404))

        # Step-level parent cannot hold child subtasks.
        analytics = add_subtask(task, "analytics", step=step)
        self.assertIn(
            self.client.get(
                self.new_url(task, f"subtask-{analytics.pk}")).status_code,
            (400, 404))

    def test_analytics_default_checklist_boxes_can_be_unticked(self) -> None:
        from tasks.models import ChecklistItem, Subtask
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        step = steps_of(task)[0]
        url = self.new_url(task, f"step-{step.pk}")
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
        sub = Subtask.objects.get(task=task, step=step, kind="analytics")
        self.assertEqual(
            list(ChecklistItem.objects.filter(subtask=sub)
                 .order_by("position").values_list("text", flat=True)),
            ["1H-NMR", "LC-MS / HPLC", "Schmelzpunkt"])

    def test_save_and_add_another_reopens_same_parent(self) -> None:
        from tasks.models import Subtask
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        step = steps_of(task)[0]
        url = self.new_url(task, f"step-{step.pk}")

        htmx_res = self.client.post(url, {
            "kind": "other",
            "title": "Erste Prüfung",
            "again": "1",
            **empty_checks(),
        }, **HTMX)
        self.assertEqual(htmx_res.status_code, 200)
        trigger = json.loads(htmx_res.headers["HX-Trigger"]).get("lab-saved")
        self.assertTrue(trigger.get("again"))
        self.assertIn(f"parent=step-{step.pk}",
                      page(htmx_res).find("form").get("hx-post", ""))
        self.assertEqual(Subtask.objects.filter(task=task, step=step).count(),
                         1)

        page_res = self.client.post(url, {
            "kind": "other",
            "title": "Zweite Prüfung",
            "again": "1",
            **empty_checks(),
        })
        self.assertRedirects(page_res, url, fetch_redirect_response=False)
        self.assertEqual(Subtask.objects.filter(task=task, step=step).count(),
                         2)

    def test_edit_and_delete_subtask_preserve_ticked_and_cascade(self) -> None:
        from tasks.models import ChecklistItem, Subtask
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        report = add_subtask(task, "report", reference="OLD")
        child = add_subtask(task, "other", parent=report, title="Child")
        chk1 = ChecklistItem.objects.create(
            subtask=report, text="Keep me", position=1,
            done_on=past(2), done_by=self.kl)
        chk2 = ChecklistItem.objects.create(
            subtask=report, text="Remove me", position=2)

        edit_url = f"/tasks/{task.number}/subtasks/{report.pk}/edit/"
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
            subtask=report, text="Added item").exists())

        del_url = f"/tasks/{task.number}/subtasks/{report.pk}/delete/"
        confirm_res = self.client.get(del_url, **HTMX)
        self.assertEqual(confirm_res.status_code, 200)
        self.assertIn("Bericht final", page(confirm_res).text())
        deleted = self.client.post(del_url, {}, **HTMX)
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Subtask.objects.filter(pk=report.pk).exists())
        self.assertFalse(Subtask.objects.filter(pk=child.pk).exists())

    def test_step_checklist_dialog(self) -> None:
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        step = steps_of(task)[0]
        chk1 = ChecklistItem.objects.create(
            step=step, text="Vorbereiten", position=1,
            done_on=past(2), done_by=self.kl)

        url = f"/tasks/{task.number}/steps/{step.pk}/checklist/"
        shown = self.client.get(url, **HTMX)
        self.assertEqual(shown.status_code, 200)
        self.assertIn("Vorbereiten", page(shown).text())

        done = self.client.post(url, checks_payload([
            (chk1.pk, "Vorbereiten", False),
            (None, "Nachspülen", False),
        ], initial_count=1), **HTMX)
        self.assertEqual(done.status_code, 204)
        items = list(ChecklistItem.objects.filter(step=step).order_by(
            "position"))
        self.assertEqual([i.text for i in items],
                         ["Vorbereiten", "Nachspülen"])
        self.assertEqual(items[0].done_on, past(2))

    def test_forms_refused_on_failed_or_cancelled_task_and_require_signin(
            self) -> None:
        for fields in ({"started": past(1), "ended": past(2), "failed": True},
                       {"started": past(1), "cancelled": True}):
            with self.subTest(fields=fields):
                task = make_task(self.kl, "Aspirin", steps=1, **fields)
                step = steps_of(task)[0]
                sub = add_subtask(task, "report")
                for url in (
                    self.new_url(task, "task"),
                    f"/tasks/{task.number}/subtasks/{sub.pk}/edit/",
                    f"/tasks/{task.number}/subtasks/{sub.pk}/delete/",
                    f"/tasks/{task.number}/steps/{step.pk}/checklist/",
                ):
                    self.assertIn(self.client.get(url).status_code,
                                  (400, 403, 404))
                    self.assertIn(self.client.post(url, {}).status_code,
                                  (400, 403, 404))

        open_task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        open_step = steps_of(open_task)[0]
        open_sub = add_subtask(open_task, "report")
        self.client.logout()
        for url in (
            self.new_url(open_task, "task"),
            f"/tasks/{open_task.number}/subtasks/{open_sub.pk}/edit/",
            f"/tasks/{open_task.number}/subtasks/{open_sub.pk}/delete/",
            f"/tasks/{open_task.number}/steps/{open_step.pk}/checklist/",
            f"/tasks/{open_task.number}/steps/{open_step.pk}/done/",
            f"/tasks/{open_task.number}/subtasks/{open_sub.pk}/done/",
        ):
            res = self.client.post(url, {})
            self.assertEqual(res.status_code, 302)
            self.assertIn("/accounts/login/", res["Location"])
