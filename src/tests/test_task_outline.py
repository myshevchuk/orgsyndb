"""Tests of the outline task page: summary, counts, next work, Wartet,
Nacharbeit, links offered, and subtask/checklist history
(task-tracker: Task page, Stage and subtask states, Checklists)."""

from decimal import Decimal

from django.test import override_settings

from inventory.bookings import fill, record_batch
from tasks.models import Task

from . import (Element, add_subtask, berlin, frozen, make_item, make_place,
               make_task, page, past, substance_for, task_url)
from .task_support import TaskCase, make_product_batch, steps_of


def stage_details(root: Element) -> list[Element]:
    """The ``<details>`` elements representing synthesis stages (excluding
    ``#history``)."""
    return [d for d in root.find_all("details")
            if d.get("id") != "history"]


class TaskOutlineSummaryTests(TaskCase):
    """Summary counts, next work, and waiting labels on ``/tasks/<number>/``."""

    def test_summary_counts_and_omits_empty_totals(self) -> None:
        from tasks.models import ChecklistItem
        bare = make_task(self.kl, "Aspirin")
        bare_text = page(self.client.get(task_url(bare))).text()
        self.assertNotIn("[0/0]", bare_text)

        task = make_task(self.kl, "Aspirin", started=past(1), steps=3, done=1)
        step1, step2, step3 = steps_of(task)
        step2.status = "skipped"
        step2.save()
        sub1 = add_subtask(task, "analytics", step=step1, status="done")
        report = add_subtask(task, "report", status="open")
        add_subtask(task, "other", parent=report, title="Appendix",
                    status="done")
        add_subtask(task, "qc")
        ChecklistItem.objects.create(
            subtask=sub1, text="1H-NMR", position=1,
            done_on=past(2), done_by=self.kl)
        ChecklistItem.objects.create(
            subtask=sub1, text="13C-NMR", position=2)
        for position, label in enumerate(("Check pH", "Check temperature",
                                          "Check pressure"), start=1):
            ChecklistItem.objects.create(
                step=step3, text=label, position=position)

        root = page(self.client.get(task_url(task)))
        progress = next(span.parent for span in root.find_all("span")
                        if span.text() == "Fortschritt")
        stages = progress.find("progress",
                               attrs={"aria-label": "Synthesestufen"})
        self.assertEqual((stages.get("value"), stages.get("max")), ("2", "3"))
        self.assertIn("[2/3]", stages.parent.text())
        for label, count in (("Teilaufgaben", "[2/4]"),
                             ("Checkliste", "[1/5]")):
            with self.subTest(label=label):
                counts = [span.text() for span in progress.find_all("span")
                          if span.text().startswith(f"{label} ")]
                self.assertEqual(counts, [f"{label} {count}"])
        analytics = root.find(id=f"subtask-{sub1.pk}")
        self.assertIn("[1/2]", analytics.text())

    def test_next_work_progression(self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=2)
        step1, step2 = steps_of(task)
        step1_sub = add_subtask(task, "other", step=step1, title="Step 1 sub")
        report = add_subtask(task, "report")

        def assert_next_work(task: Task, value: str,
                             target: str | None) -> None:
            root = page(self.client.get(task_url(task)))
            field = next(span.parent for span in root.find_all("span")
                         if span.text() == "Nächster Schritt")
            self.assertEqual(field.text(), f"Nächster Schritt {value}")
            self.assertEqual([link.get("href") for link in field.find_all("a")],
                             [] if target is None else [f"#{target}"])
            if target is not None:
                self.assertIsNotNone(root.find(id=target))

        assert_next_work(task, "Stufe 1 Offen", f"stage-{step1.pk}")
        self.client.post(f"/tasks/{task.number}/steps/{step1.pk}/done/")
        assert_next_work(task, "Stufe 2 Offen", f"stage-{step2.pk}")
        self.client.post(f"/tasks/{task.number}/steps/{step2.pk}/start/")
        assert_next_work(task, "Stufe 2 In Arbeit", f"stage-{step2.pk}")
        self.client.post(f"/tasks/{task.number}/steps/{step2.pk}/done/")
        assert_next_work(task, "Step 1 sub Offen", f"subtask-{step1_sub.pk}")

        self.client.post(
            f"/tasks/{task.number}/subtasks/{step1_sub.pk}/done/")
        assert_next_work(task, "Bericht Offen", f"subtask-{report.pk}")

        self.client.post(
            f"/tasks/{task.number}/subtasks/{report.pk}/done/")
        assert_next_work(task, "–", None)

        cancelled = make_task(self.kl, "Aspirin", started=past(1), steps=2,
                              cancelled=True)
        add_subtask(cancelled, "report")
        assert_next_work(cancelled, "–", None)

    def test_current_stage_is_open_and_finished_stages_are_folded(
            self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=3, done=1)
        stages = stage_details(page(self.client.get(task_url(task))))
        self.assertEqual(len(stages), 3)
        self.assertNotIn("open", stages[0].attrs)
        self.assertIn("open", stages[1].attrs)
        self.assertNotIn("open", stages[2].attrs)
        # Folded stages still show their state in their summary.
        self.assertIn("Erledigt", stages[0].text())
        self.assertIn("Wartet auf Stufe 2", stages[2].text())

    def test_subtask_details_and_filling_progress_on_page(self) -> None:
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        task = make_task(self.kl, cinnamic, started=past(1), steps=1)
        step = steps_of(task)[0]
        place = make_place("Shelf")
        with frozen(berlin(2026, 11, 4)):
            batch = record_batch(
                self.kl, substance=cinnamic, number="KL-99",
                task_step=step, amount=Decimal("2"), unit="g",
                location=place)
            add_subtask(task, "analytics", step=step, batch=batch,
                        reference="NMR-42")
            filling = add_subtask(task, "filling", step=step,
                                  item=item, count=10)
            fill(self.kl, item, count=4, vessel=batch.vessels.get())
            add_subtask(task, "report", reference="R-2026")

        text = page(self.client.get(task_url(task))).text()
        for expected in ("KL-99", "NMR-42", "4/10", "R-2026"):
            self.assertIn(expected, text)


class NacharbeitAndLinksTests(TaskCase):
    """Tests of ``Nacharbeit`` and the links/actions offered on the outline
    page."""

    def test_nacharbeit_shows_task_level_and_on_ended_step_open_subtasks(
            self) -> None:
        task = make_task(self.kl, "CH-0012", started=past(1), steps=2, done=2)
        step1, step2 = steps_of(task)
        add_subtask(task, "analytics", step=step1, title="Step 1 NMR",
                    status="open")
        add_subtask(task, "other", step=step2, title="Step 2 Done",
                    status="done")
        report = add_subtask(task, "report", status="open")
        add_subtask(task, "other", parent=report, title="Appendix note",
                    status="open")

        # While running, Nacharbeit shows task-level subtasks (with children)
        # and does not duplicate step-level open subtasks.
        running_root = page(self.client.get(task_url(task)))
        self.assertIn("Nacharbeit", running_root.text())
        after_nacharbeit_running = running_root.find(
            id="task-follow-up").text()
        self.assertIn("Bericht", after_nacharbeit_running)
        self.assertIn("Appendix note", after_nacharbeit_running)
        self.assertNotIn("Step 1 NMR", after_nacharbeit_running)

        # Once ended, Nacharbeit also lists the open subtask under step 1,
        # naming its step.
        make_product_batch(task)
        task.ended = past(1)
        task.save()
        ended_root = page(self.client.get(task_url(task)))
        after_nacharbeit_ended = ended_root.find(id="task-follow-up").text()
        self.assertIn("Step 1 NMR", after_nacharbeit_ended)
        self.assertIn("Stufe 1", after_nacharbeit_ended)
        self.assertNotIn("Step 2 Done", after_nacharbeit_ended)

    def test_links_offered_for_signed_in_user_vs_visitor_and_closed(
            self) -> None:
        from tasks.models import ChecklistItem
        task = make_task(self.kl, "Aspirin", started=past(1), steps=2, done=1)
        step1, step2 = steps_of(task)
        step_sub = add_subtask(task, "analytics", step=step2)
        task_sub = add_subtask(task, "report")
        child_sub = add_subtask(task, "other", parent=task_sub, title="Child")
        chk = ChecklistItem.objects.create(
            subtask=step_sub, text="1H-NMR", position=1)

        root = page(self.client.get(task_url(task)))
        hrefs = {a.get("href") for a in root.find_all("a")}
        actions = {f.get("action") for f in root.find_all("form")}

        self.assertIn(f"/tasks/{task.number}/subtasks/new/?parent=task", hrefs)
        self.assertIn(
            f"/tasks/{task.number}/subtasks/new/?parent=step-{step2.pk}",
            hrefs)
        self.assertIn(
            f"/tasks/{task.number}/subtasks/new/?parent=subtask-{task_sub.pk}",
            hrefs)
        self.assertNotIn(
            f"/tasks/{task.number}/subtasks/new/?parent=subtask-{step_sub.pk}",
            hrefs)
        self.assertNotIn(
            f"/tasks/{task.number}/subtasks/new/?parent=subtask-{child_sub.pk}",
            hrefs)

        for sub in (step_sub, task_sub, child_sub):
            self.assertIn(f"/tasks/{task.number}/subtasks/{sub.pk}/edit/",
                          hrefs)
            self.assertIn(f"/tasks/{task.number}/subtasks/{sub.pk}/delete/",
                          hrefs)
        self.assertIn(f"/tasks/{task.number}/steps/{step2.pk}/checklist/",
                      hrefs)
        self.assertIn(f"/tasks/{task.number}/steps/{step2.pk}/done/", actions)
        self.assertIn(f"/tasks/{task.number}/steps/{step1.pk}/reopen/",
                      actions)
        self.assertIn(f"/tasks/{task.number}/subtasks/{step_sub.pk}/done/",
                      actions)
        self.assertIn(f"/tasks/{task.number}/checks/{chk.pk}/toggle/",
                      actions)

        # Visitor sees none of these.
        self.client.logout()
        visitor_root = page(self.client.get(task_url(task)))
        self.assertEqual(
            [a for a in visitor_root.find_all("a")
             if "subtasks/" in (a.get("href") or "")
             or "/checklist/" in (a.get("href") or "")], [])
        self.assertEqual(
            [f for f in visitor_root.find_all("form")
             if "/steps/" in (f.get("action") or "")
             or "/subtasks/" in (f.get("action") or "")
             or "/checks/" in (f.get("action") or "")], [])

        # Signed-in user on failed or cancelled task sees none of them either.
        self.client.force_login(self.kl)
        for flags in ({"ended": past(1), "failed": True},
                      {"cancelled": True}):
            with self.subTest(flags=flags):
                closed = make_task(self.kl, "Aspirin", started=past(2),
                                   steps=1, **flags)
                c_step = steps_of(closed)[0]
                c_sub = add_subtask(closed, "report")
                ChecklistItem.objects.create(
                    subtask=c_sub, text="Item", position=1)
                c_root = page(self.client.get(task_url(closed)))
                self.assertEqual(
                    [a for a in c_root.find_all("a")
                     if "subtasks/" in (a.get("href") or "")
                     or "/checklist/" in (a.get("href") or "")], [])
                self.assertEqual(
                    [f for f in c_root.find_all("form")
                     if f"/tasks/{closed.number}/steps/"
                     in (f.get("action") or "")
                     or "/subtasks/" in (f.get("action") or "")
                     or "/checks/" in (f.get("action") or "")], [])

    def test_english_outline_labels(self) -> None:
        task = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        add_subtask(task, "report")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            text = page(self.client.get(task_url(task))).text()
        for expected in ("Follow-up", "Subtask", "Checklist", "Report",
                         "Waiting for stage 1"):
            self.assertIn(expected, text)


class OutlineHistoryTests(TaskCase):
    """Subtask and checklist changes appear in the task page history
    (task-tracker: Task page, Subtasks, Checklists)."""

    def test_a_half_ticked_checklist_and_subtask_changes_in_history(
            self) -> None:
        """Scenario: A half-ticked checklist and its history."""
        with frozen(berlin(2026, 11, 1)):
            self.assertEqual(self.create(
                started="2026-11-01", steps_total="1",
                defaults="analytics").status_code, 302)
        task = self.only_task()
        analytics = task.subtasks.get(kind="analytics")
        self.assertCountEqual(
            analytics.checklist.values_list("text", flat=True),
            ["1H-NMR", "13C-NMR", "LC-MS / HPLC", "Reinheit bestätigt"])

        with frozen(berlin(2026, 11, 2)):
            for label in ("1H-NMR", "13C-NMR"):
                item = analytics.checklist.get(text=label)
                self.client.post(
                    f"/tasks/{task.number}/checks/{item.pk}/toggle/")
        root = page(self.client.get(task_url(task)))
        subtask = root.find(id=f"subtask-{analytics.pk}")
        self.assertIn("[2/4]", subtask.text())
        self.assertIn("Offen", subtask.text())

        with frozen(berlin(2026, 11, 3)):
            self.client.post(
                f"/tasks/{task.number}/subtasks/{analytics.pk}/done/")

        root = page(self.client.get(task_url(task)))
        rows = [[cell.text() for cell in row.find_all("td")]
                for row in root.find(id="history").find_all("tr")]
        entries = [row for row in rows if len(row) == 4]
        for label in ("1H-NMR", "13C-NMR"):
            with self.subTest(item=label):
                ticks = [when for when, _, subject, change in entries
                         if subject == f"Analytik · {label}"
                         and change == "Erledigt am: – → 02.11.2026"]
                self.assertEqual(len(ticks), 1)
                self.assertTrue(ticks[0].startswith("02.11.2026"))
        self.assertTrue(any(
            when.startswith("03.11.2026") and subject.endswith(" · Analytik")
            and change == "Status: Offen → Erledigt"
            for when, _, subject, change in entries))
