"""Tests of the outline order page: summary, counts, next work, Wartet,
Nacharbeit, links offered, and task/checklist history
(task-tracker: Order page, Stage and task states, Checklists)."""

from decimal import Decimal

from collection.models import ScopeEntry
from django.test import override_settings

from inventory.bookings import fill, record_batch
from tasks.models import Order

from . import (Element, add_run, add_task, berlin, done_run, frozen,
               make_item, make_order, make_place, order_url, page, past,
               run_of, substance_for)
from .order_support import OrderCase, make_product_batch, stages_of


def stage_details(root: Element) -> list[Element]:
    """The disclosure elements representing synthesis stages."""
    return root.find_all("details", cls="order-stage")


class StageHeaderTests(OrderCase):

    def test_stage_controls_are_outside_the_disclosures(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=3,
                           done=1)
        first, second, third = stages_of(order)
        first.entry = ScopeEntry.objects.get(
            procedure__key="OSDB-0008", position=1)
        first.save(update_fields=["entry"])
        response = self.client.get(order_url(order))
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for stage, buttons in (
                (first, ()), (second, ("Nach unten", "Entfernen")),
                (third, ("Nach oben", "Entfernen"))):
            details = root.find("details", id=f"stage-{stage.pk}")
            self.assertIsNotNone(details)
            summary = details.find("summary")
            self.assertIsNotNone(summary)
            with self.subTest(stage=stage.position, element="summary"):
                controls = summary.find_all(
                    ("a", "button", "input", "select", "textarea"))
                self.assertEqual([control.tag for control in controls], [])

            stage_item = details.closest("li")
            self.assertIsNotNone(stage_item)
            if stage == first:
                with self.subTest(stage=stage.position, control="Vorschrift"):
                    link = stage_item.find("a", href="/procedures/OSDB-0008/")
                    self.assertIsNotNone(link)
                    self.assertEqual(link.text(), "OSDB-0008")
                    self.assertIsNone(link.closest("details"))
            for label in buttons:
                with self.subTest(stage=stage.position, control=label):
                    button = stage_item.find("button",
                                             attrs={"aria-label": label})
                    self.assertIsNotNone(button)
                    self.assertIsNone(button.closest("details"))


class OrderOutlineSummaryTests(OrderCase):
    """Summary counts, next work, and waiting labels on
    ``/orders/<number>/``."""

    def test_summary_counts_and_omits_empty_totals(self) -> None:
        from tasks.models import ChecklistItem
        bare = make_order(self.kl, "Aspirin")
        bare_text = page(self.client.get(order_url(bare))).text()
        self.assertNotIn("[0/0]", bare_text)
        self.assertIn("Dieser Auftrag hat noch keine Stufen.", bare_text)

        order = make_order(self.kl, "Aspirin", started=past(1), stages=3,
                           done=1)
        stage1, stage2, stage3 = stages_of(order)
        stage2.status = "skipped"
        stage2.save()
        sub1 = add_task(order, "analytics", stage=stage1, status="done")
        report = add_task(order, "report", status="open")
        add_task(order, "other", parent=report, title="Appendix",
                 status="done")
        add_task(order, "qc")
        ChecklistItem.objects.create(
            task=sub1, text="1H-NMR", position=1,
            done_on=past(2), done_by=self.kl)
        ChecklistItem.objects.create(
            task=sub1, text="13C-NMR", position=2)
        for position, label in enumerate(("Check pH", "Check temperature",
                                          "Check pressure"), start=1):
            ChecklistItem.objects.create(
                stage=stage3, text=label, position=position)

        root = page(self.client.get(order_url(order)))
        progress = next(span.parent for span in root.find_all("span")
                        if span.text() == "Fortschritt")
        stages = progress.find("progress",
                               attrs={"aria-label": "Stufen"})
        self.assertEqual((stages.get("value"), stages.get("max")), ("2", "3"))
        self.assertIn("[2/3]", stages.parent.text())
        for label, count in (("Aufgaben", "[2/4]"),
                             ("Checkliste", "[1/5]")):
            with self.subTest(label=label):
                counts = [span.text() for span in progress.find_all("span")
                          if span.text().startswith(f"{label} ")]
                self.assertEqual(counts, [f"{label} {count}"])
        analytics = root.find(id=f"task-{sub1.pk}")
        self.assertIn("[1/2]", analytics.text())

    def test_next_work_progression(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        stage1, stage2 = stages_of(order)
        stage1_sub = add_task(order, "other", stage=stage1,
                              title="Stage 1 sub")
        report = add_task(order, "report")

        def assert_next_work(order: Order, value: str,
                             target: str | None) -> None:
            root = page(self.client.get(order_url(order)))
            field = next(span.parent for span in root.find_all("span")
                         if span.text() == "Nächster Schritt")
            self.assertEqual(field.text(), f"Nächster Schritt {value}")
            self.assertEqual([link.get("href") for link in field.find_all("a")],
                             [] if target is None else [f"#{target}"])
            if target is not None:
                self.assertIsNotNone(root.find(id=target))

        assert_next_work(order, "Stufe 1 Offen", f"stage-{stage1.pk}")
        done_run(stage1)
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/done/")
        assert_next_work(order, "Stufe 2 Offen", f"stage-{stage2.pk}")
        self.client.post(f"/orders/{order.number}/stages/{stage2.pk}/start/")
        assert_next_work(order, "Stufe 2 In Arbeit", f"stage-{stage2.pk}")
        done_run(stage2)
        self.client.post(f"/orders/{order.number}/stages/{stage2.pk}/done/")
        assert_next_work(order, "Stage 1 sub Offen", f"task-{stage1_sub.pk}")

        self.client.post(
            f"/orders/{order.number}/tasks/{stage1_sub.pk}/done/")
        assert_next_work(order, "Bericht Offen", f"task-{report.pk}")

        self.client.post(
            f"/orders/{order.number}/tasks/{report.pk}/done/")
        assert_next_work(order, "–", None)

        cancelled = make_order(self.kl, "Aspirin", started=past(1), stages=2,
                               cancelled=True)
        add_task(cancelled, "report")
        assert_next_work(cancelled, "–", None)

    def test_next_work_links_the_current_stages_open_run(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        run_of(stage, journal_entry="AE-1/9", status="failed")
        second = add_run(stage)
        root = page(self.client.get(order_url(order)))
        field = next(span.parent for span in root.find_all("span")
                     if span.text() == "Nächster Schritt")
        self.assertEqual([link.get("href") for link in field.find_all("a")],
                         [f"#task-{second.pk}"])

    def next_work(self, order: Order) -> str:
        root = page(self.client.get(order_url(order)))
        field = next(span.parent for span in root.find_all("span")
                     if span.text() == "Nächster Schritt")
        return field.text().removeprefix("Nächster Schritt").strip()

    def test_a_run_is_no_next_work_of_an_ended_order(self) -> None:
        """Requirement: Stage and task states (an ended order's next work
        is its first open task other than a run)."""
        order = make_order(self.kl, "Aspirin", started=past(1),
                           ended=past(2), stages=1, done=1)
        run = run_of(stages_of(order)[0])
        self.assertEqual(self.next_work(order), "–")
        add_task(order, "analytics", parent=run, title="Spektren")
        self.assertIn("Spektren", self.next_work(order))
        self.assertNotIn("Ansatz", self.next_work(order))

    def test_a_runs_tasks_come_right_after_the_run(self) -> None:
        """Requirement: Stage and task states (next work: tasks under
        stages in the stages' order, a run's tasks after the run, before
        those at the order level)."""
        order = make_order(self.kl, "Aspirin", started=past(1),
                           ended=past(2), stages=1, done=1)
        stage = stages_of(order)[0]
        under_run = add_task(order, "analytics", parent=run_of(stage),
                             title="Spektren")
        after_run = add_task(order, "other", stage=stage, title="Waage")
        add_task(order, "other", title="Ablage")
        for finished, expected in ((None, "Spektren"), (under_run, "Waage"),
                                   (after_run, "Ablage")):
            if finished is not None:
                finished.status, finished.done_on = "done", past(1)
                finished.save()
            with self.subTest(expected=expected):
                self.assertIn(expected, self.next_work(order))

    def test_current_stage_is_open_and_finished_stages_are_folded(
            self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=3,
                           done=1)
        stages = stage_details(page(self.client.get(order_url(order))))
        self.assertEqual(len(stages), 3)
        self.assertNotIn("open", stages[0].attrs)
        self.assertIn("open", stages[1].attrs)
        self.assertNotIn("open", stages[2].attrs)
        # Folded stages still show their state in their summary.
        self.assertIn("Erledigt", stages[0].text())
        self.assertIn("Wartet auf Stufe 2", stages[2].text())

    def test_task_details_and_filling_progress_on_page(self) -> None:
        cinnamic = substance_for("CH-0012")
        item = make_item(self.kl, "CH-0012", substance=cinnamic,
                         size="250", unit="mg", quantity=0)
        order = make_order(self.kl, cinnamic, started=past(1), stages=1)
        stage = stages_of(order)[0]
        place = make_place("Shelf")
        with frozen(berlin(2026, 11, 4)):
            batch = record_batch(
                self.kl, substance=cinnamic, number="KL-99",
                run=run_of(stage), amount=Decimal("2"), unit="g",
                location=place)
            add_task(order, "analytics", stage=stage, batch=batch,
                     reference="NMR-42")
            filling = add_task(order, "filling", stage=stage,
                               item=item, count=10)
            fill(self.kl, item, count=4, vessel=batch.vessels.get())
            add_task(order, "report", reference="R-2026")

        text = page(self.client.get(order_url(order))).text()
        for expected in ("KL-99", "NMR-42", "4/10", "R-2026"):
            self.assertIn(expected, text)


class NacharbeitAndLinksTests(OrderCase):
    """Tests of ``Nacharbeit`` and the links/actions offered on the outline
    page."""

    def test_nacharbeit_shows_order_level_and_on_ended_stage_open_tasks(
            self) -> None:
        order = make_order(self.kl, "CH-0012", started=past(1), stages=2,
                           done=2)
        stage1, stage2 = stages_of(order)
        add_task(order, "analytics", stage=stage1, title="Stage 1 NMR",
                 status="open")
        add_task(order, "other", stage=stage2, title="Stage 2 Done",
                 status="done")
        report = add_task(order, "report", status="open")
        add_task(order, "other", parent=report, title="Appendix note",
                 status="open")

        # While running, Nacharbeit shows order-level tasks (with children)
        # and does not duplicate stage-level open tasks.
        running_root = page(self.client.get(order_url(order)))
        self.assertIn("Nacharbeit", running_root.text())
        after_nacharbeit_running = running_root.find(
            id="task-follow-up").text()
        self.assertIn("Bericht", after_nacharbeit_running)
        self.assertIn("Appendix note", after_nacharbeit_running)
        self.assertNotIn("Stage 1 NMR", after_nacharbeit_running)

        # Once ended, Nacharbeit also lists the open task under stage 1,
        # naming its stage.
        make_product_batch(order)
        order.ended = past(1)
        order.save()
        ended_root = page(self.client.get(order_url(order)))
        after_nacharbeit_ended = ended_root.find(id="task-follow-up").text()
        self.assertIn("Stage 1 NMR", after_nacharbeit_ended)
        self.assertIn("Stufe 1", after_nacharbeit_ended)
        self.assertNotIn("Stage 2 Done", after_nacharbeit_ended)

        # A named free stage shows its full label in Nacharbeit.
        stage1.name = "Umkristallisation"
        stage1.save(update_fields=["name"])
        named_ended = page(self.client.get(order_url(order))).find(
            id="task-follow-up").text()
        self.assertIn("Stufe 1 · Umkristallisation", named_ended)

    def test_links_offered_for_signed_in_user_vs_visitor_and_closed(
            self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2,
                           done=1)
        stage1, stage2 = stages_of(order)
        run = done_run(stage2)
        stage_sub = add_task(order, "analytics", stage=stage2)
        order_sub = add_task(order, "report")
        child_sub = add_task(order, "other", parent=order_sub, title="Child")
        chk = ChecklistItem.objects.create(
            task=stage_sub, text="1H-NMR", position=1)

        root = page(self.client.get(order_url(order)))
        hrefs = {a.get("href") for a in root.find_all("a")}
        actions = {f.get("action") for f in root.find_all("form")}

        self.assertIn(f"/orders/{order.number}/tasks/new/?parent=order", hrefs)
        self.assertIn(
            f"/orders/{order.number}/tasks/new/?parent=stage-{stage2.pk}",
            hrefs)
        self.assertIn(
            f"/orders/{order.number}/tasks/new/?parent=task-{order_sub.pk}",
            hrefs)
        self.assertIn(
            f"/orders/{order.number}/tasks/new/?parent=task-{run.pk}",
            hrefs)
        self.assertIn(f"/orders/{order.number}/tasks/{run.pk}/edit/", hrefs)
        self.assertNotIn(
            f"/orders/{order.number}/tasks/new/?parent=task-{stage_sub.pk}",
            hrefs)
        self.assertNotIn(
            f"/orders/{order.number}/tasks/new/?parent=task-{child_sub.pk}",
            hrefs)

        for sub in (stage_sub, order_sub, child_sub):
            self.assertIn(f"/orders/{order.number}/tasks/{sub.pk}/edit/",
                          hrefs)
            self.assertIn(f"/orders/{order.number}/tasks/{sub.pk}/delete/",
                          hrefs)
        self.assertIn(f"/orders/{order.number}/stages/{stage2.pk}/checklist/",
                      hrefs)
        self.assertIn(f"/orders/{order.number}/stages/{stage2.pk}/done/",
                      actions)
        self.assertIn(f"/orders/{order.number}/stages/{stage1.pk}/reopen/",
                      actions)
        self.assertIn(f"/orders/{order.number}/tasks/{stage_sub.pk}/done/",
                      actions)
        self.assertIn(f"/orders/{order.number}/checks/{chk.pk}/toggle/",
                      actions)

        # Visitor sees none of these.
        self.client.logout()
        visitor_root = page(self.client.get(order_url(order)))
        self.assertEqual(
            [a for a in visitor_root.find_all("a")
             if "tasks/" in (a.get("href") or "")
             or "/checklist/" in (a.get("href") or "")], [])
        self.assertEqual(
            [f for f in visitor_root.find_all("form")
             if "/stages/" in (f.get("action") or "")
             or "/tasks/" in (f.get("action") or "")
             or "/checks/" in (f.get("action") or "")], [])

        # Signed-in user on failed or cancelled order sees none of them either.
        self.client.force_login(self.kl)
        for flags in ({"ended": past(3), "failed": True},
                      {"cancelled": True}):
            with self.subTest(flags=flags):
                closed = make_order(self.kl, "Aspirin", started=past(2),
                                    stages=1, **flags)
                c_stage = stages_of(closed)[0]
                c_sub = add_task(closed, "report")
                ChecklistItem.objects.create(
                    task=c_sub, text="Item", position=1)
                c_root = page(self.client.get(order_url(closed)))
                self.assertEqual(
                    [a for a in c_root.find_all("a")
                     if "tasks/" in (a.get("href") or "")
                     or "/checklist/" in (a.get("href") or "")], [])
                self.assertEqual(
                    [f for f in c_root.find_all("form")
                     if f"/orders/{closed.number}/stages/"
                     in (f.get("action") or "")
                     or "/tasks/" in (f.get("action") or "")
                     or "/checks/" in (f.get("action") or "")], [])

    def test_a_stage_offers_aufgabe_starting_with_a_run(self) -> None:
        """Requirement: Order page (Aufgabe where a task may go)."""
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        (stage,) = stages_of(order)
        new = f"/orders/{order.number}/tasks/new/?parent=stage-{stage.pk}"
        root = page(self.client.get(order_url(order)))
        links = [a for a in root.find_all("a") if a.get("href") == new]
        self.assertEqual(len(links), 1)
        self.assertIn("Aufgabe", links[0].text())
        form = page(self.client.get(new))
        chosen = [i.get("value") for i in form.find_all("input")
                  if i.get("name") == "kind" and "checked" in i.attrs]
        self.assertEqual(chosen, ["run"])

    def test_english_outline_labels(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        add_task(order, "report")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            text = page(self.client.get(order_url(order))).text()
        for expected in ("Follow-up", "Task", "Checklist", "Report",
                         "Waiting for stage 1"):
            self.assertIn(expected, text)


class OutlineHistoryTests(OrderCase):
    """Task and checklist changes appear in the order page history
    (task-tracker: Order page, Tasks of an order, Checklists)."""

    def test_a_half_ticked_checklist_and_task_changes_in_history(
            self) -> None:
        """Scenario: A half-ticked checklist and its history."""
        with frozen(berlin(2026, 11, 1)):
            self.assertEqual(self.create(
                sequence="SEQ-0001", defaults="analytics").status_code, 302)
            order = self.only_order()
            self.client.post(order_url(order, "start"))
        order = self.only_order()
        analytics = order.tasks.get(kind="analytics")
        self.assertCountEqual(
            analytics.checklist.values_list("text", flat=True),
            ["1H-NMR", "13C-NMR", "LC-MS / HPLC", "Reinheit bestätigt"])

        with frozen(berlin(2026, 11, 2)):
            for label in ("1H-NMR", "13C-NMR"):
                item = analytics.checklist.get(text=label)
                self.client.post(
                    f"/orders/{order.number}/checks/{item.pk}/toggle/")
        root = page(self.client.get(order_url(order)))
        task = root.find(id=f"task-{analytics.pk}")
        self.assertIn("[2/4]", task.text())
        self.assertIn("Offen", task.text())

        with frozen(berlin(2026, 11, 3)):
            self.client.post(
                f"/orders/{order.number}/tasks/{analytics.pk}/done/")

        root = page(self.client.get(order_url(order)))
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
