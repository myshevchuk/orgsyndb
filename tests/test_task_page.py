"""Tests of the task page (task-tracker: Task page, Change history)."""

import re
from datetime import date

from django.test import override_settings

from tasks.models import Task

from . import (NOT_IN_COLLECTION, Element, add_subtask, berlin, frozen,
               make_article, make_batch, make_task, make_vessel,
               make_withdrawal, page, past, substance_for, task_form_data,
               task_url)
from .collection_support import change_entry, withdraw
from .inventory_support import batch_url, has_amount, vessel_url
from .journal_support import entry_of
from .task_support import TaskCase, history_text, make_product_batch, steps_of
from .widget_support import kv_rows

WITHDRAWN = {"de": "zurückgezogen", "en": "withdrawn"}


class PageCase(TaskCase):

    def setUp(self) -> None:
        super().setUp()
        self.client.logout()

    def show(self, task: Task):
        response = self.client.get(task_url(task))
        self.assertEqual(response.status_code, 200)
        return page(response)


class DetailTests(PageCase):

    def test_unknown_number_answers_404(self) -> None:
        self.assertEqual(self.client.get("/tasks/T-999/").status_code,
                         404)
        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.get("/tasks/T-999/edit/").status_code, 404)
        self.assertEqual(
            self.client.post("/tasks/T-999/start/").status_code, 404)

    def test_the_page_shows_the_record(self) -> None:
        task = make_task(
            self.kl, substance="Probe", priority="high", assignee=self.ae,
            started=past(3, 11), steps=5, done=2,
            note="Zeile eins\nZeile zwei")
        add_subtask(task, "report", status="done")
        batch = make_product_batch(task, number="B-17")
        root = self.show(task)
        self.assertIn(batch_url(batch), [a.get("href")
                                         for a in root.find_all("a")])
        heading = root.find("h1").text()
        self.assertIn(task.number, heading)
        self.assertIn("Probe", heading)
        text = root.text()
        for expected in ("In Arbeit", "hoch", "03.11.2025", "B-17",
                         "Zeile eins", "Zeile zwei"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue("Anna Eisele" in text or "AE" in text)
        self.assertTrue("Klara Lehmann" in text or "KL" in text)
        self.assertIsNotNone(root.find("progress"))
        self.assertNotIn("Verworfen", text)

    def test_the_substance_links_to_its_page(self) -> None:
        task = make_task(self.kl, substance="CH-0012")
        root = self.show(task)
        self.assertIn("(E)-Zimtsäure", root.find("h1").text())
        self.assertIn(f"/registry/substances/{task.substance_id}/",
                      [a.get("href") for a in root.find_all("a")])
        self.assertFalse([a for a in root.find_all("a")
                          if a.get("href", "").startswith("/compounds/")])

    def test_an_article_without_items_matches(self) -> None:
        found = substance_for("CH-0099")
        make_article(found, "CH-0099")
        task = make_task(self.kl, substance=found)
        root = self.show(task)
        self.assertIn("/planning/", [a.get("href")
                                         for a in root.find_all("a")])
        text = root.text()
        self.assertIn("CH-0099", text)
        self.assertIn("Kein Verbrauch, keine Prognose.", text)

    def test_no_substance_is_marked_as_missing_from_the_collection(
            self) -> None:
        """Every substance is in the registry."""
        for language in ("de", "en"):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            task = make_task(self.kl, substance="Probe")
            text = self.show(task).text()
            self.assertNotIn(NOT_IN_COLLECTION[language], text)
            self.assertNotIn(WITHDRAWN[language], text)

    def test_follow_up_is_shown(self) -> None:
        task = make_task(self.kl, started=past(1), ended=past(2))
        add_subtask(task, "report", status="done")
        add_subtask(task, "qc", status="open")
        badges = self.show(task).find_all(cls="badge")
        badge_texts = " ".join(b.text() for b in badges)
        self.assertIn("Abgeschlossen", badge_texts)
        self.assertIn("Nacharbeit", badge_texts)
        done = make_task(self.kl, started=past(1), ended=past(2))
        add_subtask(done, "report", status="done")
        add_subtask(done, "qc", status="done")
        done_badges = " ".join(b.text() for b in self.show(done).find_all(
            cls="badge"))
        self.assertNotIn("Nacharbeit", done_badges)

    def test_cancelled_state_is_shown(self) -> None:
        task = make_task(self.kl, started=past(1), ended=past(2),
                         cancelled=True)
        text = self.show(task).text()
        self.assertIn("Verworfen", text)
        self.assertNotIn("Nacharbeit", text)

    def test_planned_state_is_shown(self) -> None:
        self.assertIn("Geplant", self.show(make_task(self.kl)).text())

    def test_the_edit_link_is_for_signed_in_users(self) -> None:
        task = make_task(self.kl)
        path = task_url(task, "edit")
        self.assertIsNone(self.show(task).find("a", href=path))
        self.client.force_login(self.kl)
        links = self.show(task).find_all("a", href=path)
        self.assertEqual([a.text() for a in links], ["Bearbeiten"])

    def test_english_page(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        task = make_task(self.kl, substance="Probe", priority="high",
                         started=past(3, 11))
        text = self.show(task).text()
        self.assertIn("Running", text)
        self.assertIn("2025-11-03", text)
        self.assertIn("high", text)
        self.client.force_login(self.kl)
        self.assertEqual(
            [a.text() for a in self.show(task).find_all(
                "a", href=task_url(task, "edit"))], ["Edit"])


def sequence_links(root) -> list[str]:
    return [a.get("href") for a in root.find_all("a")
            if re.match(r"/sequences/[^/]+/\Z", a.get("href", ""))]


class SequenceTests(PageCase):
    """The sequence and the steps the page lists (task-tracker: Task
    page)."""

    def follow(self, sequence: str, **fields: str) -> Task:
        """A task of ``sequence``, saved through the form."""
        self.client.force_login(self.kl)
        self.create(sequence=sequence, **fields)
        self.client.logout()
        return self.only_task()

    def steps(self, task: Task) -> list:
        return self.show(task).find("ol").find_all("li")

    def test_task_with_a_sequence(self) -> None:
        """Scenario: Task with a sequence."""
        task = self.follow("SEQ-0002")
        task.steps.filter(position=1).update(
            status="done", done_on=date(2026, 11, 3))
        root = self.show(task)
        self.assertIsNone(root.find("a", href=task_url(task, "edit")))
        self.assertEqual(sequence_links(root), ["/sequences/SEQ-0002/"])
        first, second = self.steps(task)
        self.assertIn("OSDB-0004", first.text())
        self.assertIn("erledigt am 03.11.2026", first.text())
        self.assertNotIn("Eintrag", first.text())
        self.assertIn("OSDB-0009", second.text())
        self.assertIn("Eintrag 1", second.text())
        self.assertNotIn("erledigt", second.text())
        self.assertEqual(
            [(a.text(), a.get("href")) for a in first.find_all("a")],
            [("OSDB-0004", "/procedures/OSDB-0004/")])
        self.assertEqual(
            [(a.text(), a.get("href")) for a in second.find_all("a")],
            [("OSDB-0009", "/procedures/OSDB-0009/")])

    def test_the_sequence_links_to_its_page(self) -> None:
        """Requirement: Task page (the sequence's ID links to its
        page)."""
        task = self.follow("SEQ-0001")
        root = self.show(task)
        self.assertIn("SEQ-0001", root.text())
        self.assertEqual(sequence_links(root), ["/sequences/SEQ-0001/"])

    def test_a_task_without_a_sequence_shows_none(self) -> None:
        root = self.show(make_task(self.kl))
        self.assertEqual(sequence_links(root), [])
        self.assertIsNone(root.find("ol"))

    def test_entry_numbers_only_for_general_procedures(self) -> None:
        """Requirement: Task page (`Eintrag <n>` appears only for an
        entry of a general procedure)."""
        from collection.models import ScopeEntry
        from tasks.models import TaskStep
        task = make_task(self.kl)
        for position, (procedure, number) in enumerate(
                (("OSDB-0009", 2), ("OSDB-0009", 3), ("OSDB-0002", 1)),
                start=1):
            TaskStep.objects.create(
                task=task, position=position,
                entry=ScopeEntry.objects.get(procedure__key=procedure,
                                             position=number))
        first, second, third = self.steps(task)
        self.assertIn("Eintrag 2", first.text())
        self.assertIn("Eintrag 3", second.text())
        self.assertIn("OSDB-0002", third.text())
        self.assertNotIn("Eintrag", third.text())
        self.assertEqual(
            [[a.get("href") for a in item.find_all("a")]
             for item in (first, second, third)],
            [["/procedures/OSDB-0009/"],
             ["/procedures/OSDB-0009/"],
             ["/procedures/OSDB-0002/"]])

    def test_a_step_without_an_entry_shows_its_position(self) -> None:
        """Requirement: Task page (a step without an entry as `Stufe
        <n>`)."""
        task = make_task(self.kl, steps=3, done=1)
        first, second, third = self.steps(task)
        self.assertIn("Stufe 1", first.text())
        self.assertIn("erledigt am 02.03.2025", first.text())
        self.assertIn("Stufe 2", second.text())
        self.assertIn("Stufe 3", third.text())
        self.assertNotIn("erledigt", second.text() + third.text())
        for item in (first, second, third):
            self.assertEqual(item.find_all("a"), [])

    def test_the_steps_in_english(self) -> None:
        """Requirement: Task page (`Step <n>`, `Entry <n>`, `done on
        <date>`)."""
        task = self.follow("SEQ-0002")
        task.steps.filter(position=2).update(
            status="done", done_on=date(2026, 11, 3))
        plain = make_task(self.kl, steps=2, done=1)
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            first, second = self.steps(task)
            one, two = self.steps(plain)
        self.assertIn("OSDB-0004", first.text())
        self.assertIn("OSDB-0009", second.text())
        self.assertIn("Entry 1", second.text())
        self.assertIn("done on 2026-11-03", second.text())
        self.assertIn("Step 1", one.text())
        self.assertIn("done on 2025-03-02", one.text())
        self.assertIn("Step 2", two.text())

    def test_a_withdrawn_sequence_links_with_mark(self) -> None:
        """Requirement: Task page (a withdrawn sequence links with the
        mark `zurückgezogen`)."""
        task = self.follow("SEQ-0001")
        withdraw("SEQ-0001")
        root = self.show(task)
        self.assertIn("SEQ-0001", root.text())
        self.assertIn(WITHDRAWN["de"], root.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], root.text())
        self.assertEqual(sequence_links(root), ["/sequences/SEQ-0001/"])
        self.assertEqual(len(self.steps(task)), 2)
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = self.show(task)
        self.assertIn(WITHDRAWN["en"], en_root.text())
        self.assertNotIn(NOT_IN_COLLECTION["en"], en_root.text())

    def test_a_sequence_in_the_collection_is_not_marked(self) -> None:
        task = self.follow("SEQ-0001")
        text = self.show(task).text()
        self.assertNotIn(WITHDRAWN["de"], text)
        self.assertNotIn(NOT_IN_COLLECTION["de"], text)

    def test_a_withdrawn_procedure_links_with_mark(self) -> None:
        """Requirement: Task page (a withdrawn procedure links with the
        mark `zurückgezogen`)."""
        from collection.models import ScopeEntry
        from tasks.models import TaskStep
        task = make_task(self.kl)
        for position, key in enumerate(("OSDB-0006", "OSDB-0008"),
                                       start=1):
            TaskStep.objects.create(
                task=task, position=position,
                entry=ScopeEntry.objects.get(procedure__key=key))
        withdraw("OSDB-0006")
        gone, kept = self.steps(task)
        self.assertIn("OSDB-0006", gone.text())
        self.assertIn(WITHDRAWN["de"], gone.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], gone.text())
        self.assertEqual(
            [a.get("href") for a in gone.find_all("a")],
            ["/procedures/OSDB-0006/"])
        self.assertEqual(
            [a.get("href") for a in kept.find_all("a")],
            ["/procedures/OSDB-0008/"])
        self.assertNotIn(WITHDRAWN["de"], kept.text())

    def test_a_withdrawn_entry(self) -> None:
        """Scenario: A withdrawn entry."""
        from collection.models import ScopeEntry

        task = self.follow("SEQ-0002")
        last = ScopeEntry.objects.filter(procedure__key="OSDB-0009").latest(
            "position")
        replacement = change_entry("OSDB-0009")
        replacement.refresh_from_db()
        self.assertEqual(replacement.position, last.position + 1)
        first, second = self.steps(task)
        self.assertIn("OSDB-0009", second.text())
        self.assertIn("4-Acetylbiphenyl >> 1-(Biphenyl-4-yl)ethanol",
                      second.text())
        self.assertIn(WITHDRAWN["de"], second.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], second.text())
        self.assertNotIn("Eintrag 1", second.text())
        self.assertEqual(
            [a.get("href") for a in second.find_all("a")],
            ["/procedures/OSDB-0009/"])
        self.assertIn("OSDB-0004", first.text())
        self.assertNotIn(WITHDRAWN["de"], first.text())
        self.assertEqual(
            [a.get("href") for a in first.find_all("a")],
            ["/procedures/OSDB-0004/"])

    def test_a_withdrawn_entry_of_a_specific_procedure(self) -> None:
        """Requirement: Task page (a step whose entry is withdrawn,
        shown by its procedure's ID and the entry's signature)."""
        task = self.follow("SEQ-0002")
        change_entry("OSDB-0004")
        first, second = self.steps(task)
        self.assertIn("OSDB-0004", first.text())
        self.assertIn("4′-Bromoacetophenone + Phenylboronic acid >> "
                      "4-Acetylbiphenyl", first.text())
        self.assertIn(WITHDRAWN["de"], first.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], first.text())
        self.assertEqual(
            [a.get("href") for a in first.find_all("a")],
            ["/procedures/OSDB-0004/"])
        self.assertNotIn(WITHDRAWN["de"], second.text())

    def test_a_withdrawn_entry_in_english(self) -> None:
        task = self.follow("SEQ-0002")
        change_entry("OSDB-0009")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            second = self.steps(task)[1]
        self.assertIn(WITHDRAWN["en"], second.text())
        self.assertNotIn(NOT_IN_COLLECTION["en"], second.text())
        self.assertNotIn("Entry 1", second.text())
        self.assertEqual(
            [a.get("href") for a in second.find_all("a")],
            ["/procedures/OSDB-0009/"])

    def test_the_steps_come_from_the_task_not_the_collection(self) -> None:
        """Requirement: Task record (the steps keep their entries)."""
        task = self.follow("SEQ-0001")
        change_entry("OSDB-0002")
        items = self.steps(task)
        self.assertEqual([i.text().split()[0] for i in items],
                         ["OSDB-0001", "OSDB-0002"])

    def test_the_progress_counts_the_steps_done(self) -> None:
        """Requirement: Task page (progress)."""
        task = self.follow("SEQ-0001", started="2025-03-01")
        task.steps.filter(position=1).update(
            status="done", done_on=past(2))
        root = self.show(task)
        self.assertIn("50", root.find("progress").parent.text())


class HistoryTests(PageCase):

    def change_priority(self, creator, changer) -> Task:
        self.client.force_login(creator)
        aspirin = substance_for("Aspirin")
        self.client.post("/tasks/new/", task_form_data(
            substance=str(aspirin.pk), priority="medium"))
        task = Task.objects.get()
        self.client.force_login(changer)
        done = self.change(task, priority="high")
        self.assertEqual(done.status_code, 302)
        self.client.logout()
        return task

    def test_history_of_a_change(self) -> None:
        """Scenario: History of a change."""
        task = self.change_priority(self.kl, self.kl)
        self.assertEqual(task.history.count(), 2)
        newest = task.history.first()
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(newest.priority, "high")
        text = self.show(task).text()
        for expected in ("Priorität", "mittel", "hoch", "KL", "Angelegt"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    def test_newest_entry_comes_first(self) -> None:
        task = self.change_priority(self.kl, self.kl)
        text = self.show(task).text()
        self.assertLess(text.find("mittel"), text.rfind("Angelegt"))

    def test_the_entry_names_the_user_who_changed_it(self) -> None:
        task = self.change_priority(self.kl, self.ae)
        self.assertEqual(task.history.first().history_user, self.ae)
        self.assertEqual(task.history.last().history_user, self.kl)
        self.assertIn("AE", self.show(task).text())

    def test_a_task_never_changed_shows_its_creation(self) -> None:
        self.assertIn("Angelegt", self.show(make_task(self.kl)).text())

    def test_english_history(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        task = self.change_priority(self.kl, self.kl)
        text = self.show(task).text()
        for expected in ("Priority", "medium", "high", "Created"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)


class StepHistoryTests(PageCase):
    """The change history lists the task's changes and its steps'
    (task-tracker: Task page)."""

    def make(self, steps: str = "2") -> Task:
        self.client.force_login(self.kl)
        with frozen(berlin(2026, 11, 1)):
            self.create(steps_total=steps, started="2026-11-01")
        task = self.only_task()
        return task

    def test_a_steps_change_is_headed_with_its_position(self) -> None:
        """Requirement: Task page (a step's change is headed `Stufe
        <n>`)."""
        task = self.make()
        first = steps_of(task)[0]
        with frozen(berlin(2026, 11, 2)):
            self.client.post(f"/tasks/{task.number}/steps/{first.pk}/done/")
        self.client.logout()
        text = history_text(self.show(task))
        newest = text[text.index("02.11.2026"):text.index("01.11.2026")]
        self.assertIn("Stufe 1", newest)

    def test_the_history_runs_from_the_newest_change(self) -> None:
        """Requirement: Task page (newest first, the task's changes and
        its steps' together)."""
        task = self.make()
        first, second = steps_of(task)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(f"/tasks/{task.number}/steps/{first.pk}/done/")
        with frozen(berlin(2026, 11, 3)):
            self.change(self.only_task(), priority="high")
        with frozen(berlin(2026, 11, 4)):
            self.client.post(f"/tasks/{task.number}/steps/{second.pk}/done/")
        self.client.logout()
        text = history_text(self.show(task))
        positions = [text.index(day) for day in
                     ("04.11.2026", "03.11.2026", "02.11.2026",
                      "01.11.2026")]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Stufe 2", text[:text.index("03.11.2026")])
        self.assertIn("Priorität", text[text.index("03.11.2026"):
                                         text.index("02.11.2026")])

    def test_a_removed_step(self) -> None:
        """Requirement: Task page (a removed step's `Stufe <n>
        entfernt`)."""
        task = self.make("3")
        with frozen(berlin(2026, 11, 2)):
            self.change(task, steps_total="2")
        self.client.logout()
        text = history_text(self.show(task))
        newest = text[text.index("02.11.2026"):text.index("01.11.2026")]
        self.assertIn("Stufe 3 entfernt", newest)
        self.assertNotIn("Stufe 2 entfernt", text)

    def test_the_headings_in_english(self) -> None:
        """Requirement: Task page (`Step <n>`, `Step <n> removed`)."""
        task = self.make("3")
        first = steps_of(task)[0]
        with frozen(berlin(2026, 11, 2)):
            self.change(task, steps_total="2")
            self.client.post(f"/tasks/{task.number}/steps/{first.pk}/done/")
        self.client.logout()
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        text = history_text(self.show(task))
        self.assertIn("Step 3 removed", text)
        self.assertIn("Step 1", text)

    def test_the_steps_of_a_sequence_are_in_the_history(self) -> None:
        """Requirement: Task record (tasks and their steps keep a change
        history)."""
        self.client.force_login(self.kl)
        self.create(sequence="SEQ-0001")
        task = self.only_task()
        self.client.logout()
        text = history_text(self.show(task))
        self.assertIn("Angelegt", text)
        self.assertIn("Stufe 1", text)
        self.assertIn("Stufe 2", text)


def vessel_href(vessel, action: str = "", step=None) -> str:
    path = vessel_url(vessel, action)
    return f"{path}?step={step.pk}" if step else path


def step_items(root) -> list[Element]:
    """The items of the task page's list of steps, in order."""
    return [item for item in root.find("ol").children
            if isinstance(item, Element) and item.tag == "li"]


def hrefs(item: Element) -> list[str]:
    return [a.get("href") for a in item.find_all("a")]


class FailedPageTests(PageCase):

    def test_a_failed_task_shows_its_state_and_no_follow_up(self) -> None:
        """Requirement: Task record (the state `failed`; a failed task
        needs no follow-up)."""
        task = make_task(self.kl, started=past(1), ended=past(2),
                         failed=True)
        text = self.show(task).text()
        self.assertIn("Fehlgeschlagen", text)
        self.assertNotIn("Nacharbeit", text)
        self.assertNotIn("Abgeschlossen", text)

    def test_the_state_in_english(self) -> None:
        task = make_task(self.kl, started=past(1), ended=past(2),
                         failed=True)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        text = self.show(task).text()
        self.assertIn("Failed", text)
        self.assertNotIn("Follow-up", text)

    def test_a_failed_task_offers_no_record(self) -> None:
        task = make_task(self.kl, started=past(1), ended=past(2),
                         failed=True, steps=1)
        self.client.force_login(self.kl)
        text = self.show(task).text()
        for gone in ("Charge erfassen", "Als Bulk erfassen",
                     "Los erfassen"):
            self.assertNotIn(gone, text)


class StepBatchesPageTests(PageCase):
    """Requirement: Task page (under each step the batches it made and
    the withdrawals booked into it, and the links to record either)."""

    def setUp(self) -> None:
        super().setUp()
        self.task = make_task(self.kl, "Aspirin", started=past(1), steps=2)
        self.first, self.second = steps_of(self.task)

    def sequence_task(self) -> Task:
        self.client.force_login(self.kl)
        self.create(sequence="SEQ-0002", started="2025-03-01")
        self.client.logout()
        return Task.objects.order_by("-pk").first()

    def test_a_step_lists_the_batches_it_made(self) -> None:
        batch = make_batch(self.kl, substance=self.task.substance,
                           number="KL0412", task_step=self.first)
        first, second = step_items(self.show(self.task))
        self.assertIn(batch_url(batch), hrefs(first))
        self.assertNotIn(batch_url(batch), hrefs(second))
        self.assertIn("KL0412", first.text())

    def test_a_batch_shows_its_entry_its_flask_and_its_stored_amount(
            self) -> None:
        entry = entry_of("AE-1/9")
        batch = make_batch(self.kl, substance=self.task.substance,
                           number="KL0412", task_step=self.first,
                           journal_entry=entry)
        make_vessel(self.kl, batch, unit="g", amount="2", flask=True)
        make_vessel(self.kl, batch, unit="mg", amount="300",
                    location="shelf")
        text = step_items(self.show(self.task))[0].text()
        self.assertIn("AE-1/9", text)
        self.assertTrue(has_amount(text, "2", "g"), text)
        self.assertTrue(has_amount(text, "300", "mg"), text)

    def test_an_empty_flask_shows_no_amount_while_stored_vessels_do(
            self) -> None:
        batch = make_batch(self.kl, substance=self.task.substance,
                           number="KL0412", task_step=self.first)
        make_vessel(self.kl, batch, unit="g", amount="0", flask=True)
        make_vessel(self.kl, batch, unit="mg", amount="300",
                    location="shelf")
        text = step_items(self.show(self.task))[0].text()
        self.assertTrue(has_amount(text, "300", "mg"), text)
        self.assertFalse(has_amount(text, "0", "g"), text)

    def test_a_step_lists_the_withdrawals_into_it(self) -> None:
        vessel = make_vessel(self.kl, substance=self.task.substance)
        make_withdrawal(self.kl, vessel, self.second, "1")
        first, second = step_items(self.show(self.task))
        self.assertIn(vessel_href(vessel), hrefs(second))
        self.assertNotIn(vessel_href(vessel), hrefs(first))

    def test_the_batches_of_other_tasks_are_not_listed(self) -> None:
        other = make_task(self.kl, "Aspirin", started=past(1), steps=1)
        batch = make_batch(self.kl, substance=other.substance,
                           task_step=other.steps.get())
        for item in step_items(self.show(self.task)):
            self.assertNotIn(batch_url(batch), hrefs(item))

    def test_each_step_of_an_open_task_offers_to_record_a_batch(
            self) -> None:
        """Requirement: Task page (`Charge erfassen` to
        `/inventory/batches/new/?step=<id>`)."""
        self.client.force_login(self.kl)
        planned = make_task(self.kl, "Aspirin", steps=2)
        for task in (self.task, planned):
            items = step_items(self.show(task))
            for step, item in zip(steps_of(task), items, strict=True):
                with self.subTest(task=task.number, step=step.position):
                    links = [a for a in item.find_all("a")
                             if a.text() == "Charge erfassen"]
                    self.assertEqual(
                        [a.get("href") for a in links],
                        [f"/inventory/batches/new/?step={step.pk}"])

    def test_the_link_in_english(self) -> None:
        self.client.force_login(self.kl)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = step_items(self.show(self.task))[0]
        self.assertIn("Record batch", [a.text() for a in item.find_all("a")])

    def test_no_links_to_record_without_a_sign_in(self) -> None:
        for item in step_items(self.show(self.task)):
            self.assertEqual([a for a in item.find_all("a")
                              if a.text() in ("Charge erfassen",
                                              "Entnahme buchen")], [])

    def test_no_links_to_record_on_a_task_that_is_not_open(self) -> None:
        """Requirement: Task page (while the task is planned or
        running)."""
        self.client.force_login(self.kl)
        ended = make_task(self.kl, "Aspirin", started=past(2),
                          ended=past(1), steps=1)
        add_subtask(ended, "report", status="done")
        add_subtask(ended, "qc", status="done")
        failed = make_task(self.kl, "Aspirin", started=past(2),
                           ended=past(1), steps=1, failed=True)
        cancelled = make_task(self.kl, "Aspirin", steps=1, cancelled=True)
        for task in (ended, failed, cancelled):
            with self.subTest(task=task.number):
                (item,) = step_items(self.show(task))
                self.assertEqual(
                    [a for a in item.find_all("a")
                     if a.text() in ("Charge erfassen", "Entnahme buchen")],
                    [])

    def test_a_withdrawal_comes_from_the_open_vessels_of_the_substrates(
            self) -> None:
        """Requirement: Task page (`Entnahme buchen`, listing the open
        vessels of the step's substrates)."""
        task = self.sequence_task()
        first, second = steps_of(task)
        self.client.force_login(self.kl)
        open_vessel = make_vessel(self.kl, substance=substance_for(
            "4-Acetylbiphenyl"))
        used_up = make_vessel(self.kl, substance=substance_for(
            "4-Acetylbiphenyl"), amount="0")
        other = make_vessel(self.kl, substance=substance_for(
            "(E)-Cinnamic acid"))
        items = step_items(self.show(task))
        self.assertIn("Entnahme buchen", items[1].text())
        self.assertIn(vessel_href(open_vessel, "withdraw", second),
                      hrefs(items[1]))
        for vessel in (used_up, other):
            with self.subTest(vessel=vessel.pk):
                self.assertNotIn(vessel_href(vessel, "withdraw", second),
                                 hrefs(items[1]))
        self.assertNotIn(vessel_href(open_vessel, "withdraw", first),
                         hrefs(items[0]))

    def test_a_flask_is_offered_for_a_withdrawal_too(self) -> None:
        task = self.sequence_task()
        first, second = steps_of(task)
        self.client.force_login(self.kl)
        intermediate = make_batch(
            self.kl, substance=substance_for("4-Acetylbiphenyl"),
            task_step=first)
        flask = make_vessel(self.kl, intermediate, unit="g", amount="1",
                            flask=True)
        items = step_items(self.show(task))
        self.assertIn(vessel_href(flask, "withdraw", second),
                      hrefs(items[1]))

    def test_a_step_without_an_entry_offers_every_open_vessel(self) -> None:
        self.client.force_login(self.kl)
        mine = make_vessel(self.kl, substance=self.task.substance)
        other = make_vessel(self.kl, substance=substance_for(
            "(E)-Cinnamic acid"))
        used_up = make_vessel(self.kl, substance=self.task.substance,
                              amount="0")
        first, second = step_items(self.show(self.task))
        for item, step in ((first, self.first), (second, self.second)):
            with self.subTest(step=step.position):
                self.assertIn("Entnahme buchen", item.text())
                self.assertIn(vessel_href(mine, "withdraw", step),
                              hrefs(item))
                self.assertIn(vessel_href(other, "withdraw", step),
                              hrefs(item))
                self.assertNotIn(vessel_href(used_up, "withdraw", step),
                                 hrefs(item))

    def test_the_withdrawal_link_in_english(self) -> None:
        self.client.force_login(self.kl)
        make_vessel(self.kl, substance=self.task.substance)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = step_items(self.show(self.task))[0]
        self.assertIn("Book a withdrawal", item.text())
