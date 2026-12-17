"""Tests of the journal's pages (lab-journal: Journal pages)."""

from typing import Any

from django.test import override_settings

from . import (NOT_IN_COLLECTION, Element, field_value, make_user, order_url,
               page, table)
from .collection_support import withdraw
from .demo_support import SeededCase
from .journal_support import (JOURNAL, NEW_NOTEBOOK, JournalCase,
                              entry_of, make_notebook, notebook_url)
from .main_lists_support import (HTMX, aria_sorts, band_part, main_table,
                                 marked, must_outer_split, must_pane, row_for)

LIST_DE = ["Journal", "Inhaber", "Einträge", "Notiz"]
LIST_EN = ["Notebook", "Owner", "Entries", "Note"]
# The columns the page names: the third lists the run that names the
# entry, and the spec leaves its heading open.
ENTRIES_DE = ["Eintrag", "Vorschrift", None, "Chargen"]
ENTRIES_EN = ["Entry", "Procedure", None, "Batches"]
RUNS = 2


def hrefs(element: Any) -> list[str]:
    return [a.get("href") for a in element.find_all("a")]


def run_cell(row: dict[str, Any]) -> Any:
    """The cell of ``row`` that lists the run naming the entry."""
    return list(row.values())[RUNS]


def named_columns(header: list[str]) -> list[str | None]:
    """The headings of ``header`` the spec fixes, the run's left None."""
    return [None if index == RUNS else text
            for index, text in enumerate(header)]


def rows_of(root: Any) -> dict[str, dict[str, Any]]:
    """The rows of the first table of ``root`` by the text of their
    first cell."""
    header, rows = table(root)
    return {row[header[0]].text(): row for row in rows}


class DemoJournalCase(SeededCase):
    """The demo data set, with its four notebooks and their entries."""

    def anonymous(self, path: str) -> Any:
        self.client.logout()
        return self.get(path)

    def signed_in(self, path: str) -> Any:
        self.client.force_login(self.account("klehmann"))
        return self.get(path)


class NotebookListTests(DemoJournalCase):

    def test_the_list_needs_no_sign_in(self) -> None:
        """Requirement: Journal pages (they need no sign-in)."""
        self.client.logout()
        self.assertEqual(self.client.get(JOURNAL).status_code, 200)

    def test_notebook_list(self) -> None:
        """Scenario: Notebook list."""
        root = self.anonymous(JOURNAL)
        header, rows = table(root)
        self.assertEqual([row[header[0]].text() for row in rows],
                         ["AE-1", "AE-2", "CE-1", "CE-3"])
        self.assertEqual(rows[0]["Inhaber"].text(), "KL Katrin Lehmann")
        self.assertNotIn(NEW_NOTEBOOK, hrefs(root))
        self.assertFalse([a for a in root.find_all("a")
                          if a.text() == "Neues Laborjournal"])

    def test_the_heading_and_the_columns(self) -> None:
        """Requirement: Journal pages (the heading `Laborjournale` and
        the columns `Journal`, `Inhaber`, `Einträge` and `Notiz`)."""
        root = self.anonymous(JOURNAL)
        self.assertEqual(root.find("h1").text(), "Laborjournale")
        self.assertIsNotNone(main_table(root))
        self.assertEqual(must_outer_split(root).get("data-view"), "table")
        self.assertEqual(table(root)[0], LIST_DE)

    def test_the_heading_and_the_columns_in_english(self) -> None:
        """Requirement: Journal pages (`Lab notebooks`, `Notebook`,
        `Owner`, `Entries` and `Note`)."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.anonymous(JOURNAL)
        self.assertEqual(root.find("h1").text(), "Lab notebooks")
        self.assertEqual(table(root)[0], LIST_EN)

    def test_a_code_links_to_its_page(self) -> None:
        """Requirement: Journal pages (its code linking to its page)."""
        for code, row in rows_of(self.anonymous(JOURNAL)).items():
            with self.subTest(code=code):
                self.assertEqual(hrefs(row["Journal"]),
                                 [notebook_url(code)])

    def test_the_owners(self) -> None:
        """Requirement: Journal pages (`Inhaber`, the account's initials
        and display name)."""
        owners = {code: row["Inhaber"].text() for code, row
                  in rows_of(self.anonymous(JOURNAL)).items()}
        self.assertEqual(owners, {
            "AE-1": "KL Katrin Lehmann", "AE-2": "AS Anna Schmidt",
            "CE-1": "JK Jonas Koch", "CE-3": "MW Miriam Wolf"})

    def test_the_number_of_entries(self) -> None:
        """Requirement: Journal pages (`Einträge`, the number of its
        entries)."""
        from journal.models import Entry

        def stored() -> dict[str, str]:
            return {code: str(Entry.objects.filter(
                notebook__code=code).count())
                for code in ("AE-1", "AE-2", "CE-1", "CE-3")}

        counts = {code: row["Einträge"].text() for code, row
                  in rows_of(self.anonymous(JOURNAL)).items()}
        self.assertEqual(counts, stored())
        before = int(counts["CE-1"])
        entry_of("CE-1/990")
        counts = {code: row["Einträge"].text() for code, row
                  in rows_of(self.anonymous(JOURNAL)).items()}
        self.assertEqual(counts["CE-1"], str(before + 1))
        self.assertEqual(counts, stored())

    def test_the_note(self) -> None:
        """Requirement: Journal pages (`Notiz`)."""
        from journal.models import Notebook
        notebook = Notebook.objects.get(code="CE-1")
        notebook.note = "Gelbes Heft"
        notebook.save()
        rows = rows_of(self.anonymous(JOURNAL))
        self.assertEqual(rows["CE-1"]["Notiz"].text(), "Gelbes Heft")
        self.assertEqual(rows["AE-1"]["Notiz"].text(), "")

    def test_the_notebooks_are_ordered_by_code(self) -> None:
        """Requirement: Journal pages (ordered by code)."""
        owner = self.account("jkoch")
        for code in ("B-1", "AA-1", "AE-10"):
            make_notebook(code, owner)
        root = self.anonymous(JOURNAL)
        self.assertEqual(aria_sorts(root), ["ascending", None, None, None])
        self.assertEqual(list(rows_of(root)),
                         ["AA-1", "AE-1", "AE-2", "AE-10", "B-1", "CE-1",
                          "CE-3"])

    def test_sorting_by_owner_keeps_the_notebook_selected(self) -> None:
        root = self.anonymous(JOURNAL + "?sort=owner&dir=desc&selected=AE-2")
        self.assertEqual(list(rows_of(root)), ["CE-3", "AE-1", "CE-1", "AE-2"])
        self.assertEqual(aria_sorts(root), [None, "descending", None, None])
        self.assertEqual(marked(root), ["AE-2"])
        row = row_for(root, "AE-2")
        self.assertEqual(row.get("hx-get"), notebook_url("AE-2", "detail"))
        self.assertEqual(row.get("hx-trigger"), "item-select")
        self.assertEqual(must_pane(root).get("data-item"), "AE-2")

    def test_notebooks_filter_by_owner_and_search_text(self) -> None:
        make_notebook("ZZ-1", self.account("aschmidt"), note="Gelbes Heft")
        for field, value, code in (
                ("owner", "MW", "CE-3"), ("q", "lehmann", "AE-1"),
                ("q", "jk", "CE-1"), ("q", "ae-2", "AE-2"),
                ("q", "gelbes", "ZZ-1")):
            with self.subTest(field=field, value=value):
                root = self.anonymous(f"{JOURNAL}?{field}={value}")
                self.assertEqual(list(rows_of(root)), [code])
                self.assertEqual(field_value(root.find(id="filters"), field),
                                 value)
        owner = self.anonymous(JOURNAL).find("select", name="owner")
        self.assertIsNotNone(owner)
        self.assertEqual({option.get("value") for option in
                          owner.find_all("option") if option.get("value")},
                         {"AS", "JK", "KL", "MW"})

    def assert_notebook_pane(self, pane: Element) -> None:
        self.assertEqual(pane.get("data-item"), "AE-1")
        self.assertIn("Katrin Lehmann", pane.text())
        self.assertIn(notebook_url("AE-1"), hrefs(pane))
        rows = rows_of(pane)
        self.assertEqual(list(rows), ["AE-1/1", "AE-1/2", "AE-1/3"])
        for index, row in enumerate(rows.values(), 1):
            self.assertEqual(hrefs(row["Vorschrift"]),
                             [f"/procedures/OSDB-{index:04}/"])

    def test_the_details_view_shows_the_selected_notebook(self) -> None:
        self.client.cookies["notebook-list-view"] = "details"
        root = self.get(JOURNAL + "?selected=AE-1")
        self.assertEqual(must_outer_split(root).get("data-view"), "details")
        self.assert_notebook_pane(must_pane(root))

    def test_the_details_endpoint_serves_the_pane_for_htmx(self) -> None:
        from journal.models import Notebook

        note = "Grünes Laborjournal"
        Notebook.objects.filter(code="AE-1").update(note=note)
        response = self.client.get(notebook_url("AE-1", "detail"), **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        pane = must_pane(root)
        self.assert_notebook_pane(pane)
        self.assertIn(note, pane.text())

    def test_the_details_endpoint_redirects_to_the_selected_notebook(
            self) -> None:
        response = self.client.get(notebook_url("AE-2", "detail"))
        self.assertRedirects(response, JOURNAL + "?selected=AE-2")
        for headers in ({}, HTMX):
            self.assertEqual(self.client.get(
                notebook_url("ZZ-999", "detail"), **headers).status_code, 404)

    def test_the_new_link_is_for_signed_in_users(self) -> None:
        """Requirement: Journal pages (for a signed-in user it links
        `Neues Laborjournal` to `/journal/new/`)."""
        root = self.signed_in(JOURNAL)
        links = [a for a in root.find_all("a")
                 if a.text() == "Neues Laborjournal"]
        self.assertEqual([a.get("href") for a in links], [NEW_NOTEBOOK])
        primary = band_part(root, "actions").find("a", href=NEW_NOTEBOOK)
        self.assertIsNotNone(primary)
        self.assertIn("lab-button--primary", primary.classes)
        self.assertIn("data-dialog", primary.attrs)

    def test_the_new_link_in_english(self) -> None:
        """Requirement: Journal pages (`New lab notebook`)."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.signed_in(JOURNAL)
        links = [a for a in root.find_all("a")
                 if a.text() == "New lab notebook"]
        self.assertEqual([a.get("href") for a in links], [NEW_NOTEBOOK])


class NotebookPageTests(DemoJournalCase):

    def test_the_page_needs_no_sign_in(self) -> None:
        """Requirement: Journal pages (they need no sign-in)."""
        self.client.logout()
        self.assertEqual(
            self.client.get(notebook_url("AE-1")).status_code, 200)

    def test_an_unknown_code_answers_404(self) -> None:
        """Requirement: Journal pages (an unknown code answers 404)."""
        self.assertEqual(
            self.client.get(notebook_url("AE-1")).status_code, 200)
        for path in (notebook_url("ZZ-9"), notebook_url("ZZ-9", "edit")):
            with self.subTest(path=path):
                self.client.force_login(self.account("klehmann"))
                self.assertEqual(self.client.get(path).status_code, 404)
        self.client.logout()
        self.assertEqual(
            self.client.get(notebook_url("ZZ-9")).status_code, 404)

    def test_entries_of_a_notebook(self) -> None:
        """Scenario: Entries of a notebook."""
        root = self.anonymous(notebook_url("AE-1"))
        header, rows = table(root)
        self.assertEqual([row[header[0]].text() for row in rows],
                         ["AE-1/1", "AE-1/2", "AE-1/3"])
        for row, ident in zip(rows, ("OSDB-0001", "OSDB-0002",
                                     "OSDB-0003")):
            with self.subTest(ident=ident):
                self.assertEqual(row["Vorschrift"].text(), ident)
                self.assertEqual(hrefs(row["Vorschrift"]),
                                 [f"/procedures/{ident}/"])

    def test_the_heading_the_owner_and_the_note(self) -> None:
        """Requirement: Journal pages (the code as heading, the owner
        and the note)."""
        from journal.models import Notebook
        notebook = Notebook.objects.get(code="AE-1")
        notebook.note = "Kristallisationen"
        notebook.save()
        root = self.anonymous(notebook_url("AE-1"))
        self.assertEqual(root.find("h1").text(), "AE-1")
        text = root.text()
        self.assertIn("Katrin Lehmann", text)
        self.assertIn("Kristallisationen", text)

    def test_the_columns(self) -> None:
        """Requirement: Journal pages (`Eintrag`, `Vorschrift`, the run
        and `Chargen`)."""
        self.assertEqual(named_columns(
            table(self.anonymous(notebook_url("AE-1")))[0]), ENTRIES_DE)

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_columns_in_english(self) -> None:
        """Requirement: Journal pages (`Entry`, `Procedure`, the run and
        `Batches`)."""
        self.assertEqual(named_columns(
            table(self.anonymous(notebook_url("AE-1")))[0]), ENTRIES_EN)

    def test_the_entries_are_in_order_of_number(self) -> None:
        """Requirement: Journal pages (in order of number, so 8 comes
        before 11)."""
        header, rows = table(self.anonymous(notebook_url("AE-2")))
        self.assertEqual([row[header[0]].text() for row in rows],
                         ["AE-2/7", "AE-2/8", "AE-2/11", "AE-2/12"])
        self.assertEqual([row["Vorschrift"].text() for row in rows],
                         ["OSDB-0004", "OSDB-0005", "OSDB-0007",
                          "OSDB-0008"])

    def test_a_run_names_its_entry(self) -> None:
        """Requirement: Journal pages (the run that names it, as its
        order's number, its stage and its label, linking to the order's
        page)."""
        from tasks.models import Task
        run = Task.objects.get(journal_entry__notebook__code="CE-3",
                               journal_entry__number=2)
        rows = rows_of(self.anonymous(notebook_url("CE-3")))
        self.assertLessEqual({"CE-3/1", "CE-3/2"}, set(rows))
        cell = run_cell(rows["CE-3/2"])
        self.assertIn(run.order.number, cell.text())
        self.assertIn("Stufe 1", cell.text())
        self.assertIn(run.label, cell.text())
        self.assertEqual(hrefs(cell), [order_url(run.order)])
        self.assertEqual(rows["CE-3/2"]["Vorschrift"].text(), "")
        self.assertEqual(rows["CE-3/1"]["Vorschrift"].text(), "OSDB-0009")
        self.assertEqual(run_cell(rows["CE-3/1"]).text(), "")

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_stage_in_english(self) -> None:
        """Requirement: Journal pages (`Stage <n>`)."""
        rows = rows_of(self.anonymous(notebook_url("CE-3")))
        self.assertRegex(run_cell(rows["CE-3/2"]).text(),
                         r"P-\d+\W+Stage 1")

    def test_a_procedure_and_a_run_name_one_entry(self) -> None:
        """Requirement: Journal pages (the procedures and the run that
        name it)."""
        from tasks.models import Task
        run = Task.objects.filter(
            kind="run", journal_entry__isnull=True, status="open"
        ).order_by("pk").first()
        run.journal_entry = entry_of("AE-1/1")
        run.save()
        row = rows_of(self.anonymous(notebook_url("AE-1")))["AE-1/1"]
        self.assertEqual(row["Vorschrift"].text(), "OSDB-0001")
        self.assertEqual(hrefs(row["Vorschrift"]),
                         ["/procedures/OSDB-0001/"])
        self.assertEqual(hrefs(run_cell(row)), [order_url(run.order)])

    def test_a_withdrawn_procedure_is_marked(self) -> None:
        """Requirement: Journal pages (a withdrawn procedure with the
        mark `zurückgezogen`, linking to its page)."""
        withdraw("OSDB-0002", "SEQ-0001")
        rows = rows_of(self.anonymous(notebook_url("AE-1")))
        gone = rows["AE-1/2"]["Vorschrift"]
        self.assertIn("OSDB-0002", gone.text())
        self.assertIn("zurückgezogen", gone.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], gone.text())
        self.assertEqual(hrefs(gone), ["/procedures/OSDB-0002/"])
        kept = rows["AE-1/3"]["Vorschrift"]
        self.assertNotIn("zurückgezogen", kept.text())
        self.assertEqual(hrefs(kept), ["/procedures/OSDB-0003/"])

    def test_a_withdrawn_procedure_in_english(self) -> None:
        """Requirement: Journal pages (the mark in English)."""
        withdraw("OSDB-0002", "SEQ-0001")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            gone = rows_of(self.anonymous(notebook_url("AE-1")))[
                "AE-1/2"]["Procedure"]
        self.assertIn("withdrawn", gone.text())
        self.assertNotIn(NOT_IN_COLLECTION["en"], gone.text())
        self.assertEqual(hrefs(gone), ["/procedures/OSDB-0002/"])

    def test_an_entry_nothing_names_shows_empty_cells(self) -> None:
        """Requirement: Journal pages (an entry that no procedure or run
        names has no procedure and no run)."""
        entry_of("CE-1/990")
        row = rows_of(self.anonymous(notebook_url("CE-1")))["CE-1/990"]
        self.assertEqual(row["Vorschrift"].text(), "")
        self.assertEqual(run_cell(row).text(), "")
        self.assertEqual(row["Chargen"].text(), "")

    def test_every_batch_of_the_demo_is_listed_at_its_entry(self) -> None:
        """Requirement: Journal pages (`Chargen`, each batch that names
        the entry, linking to the batch's page)."""
        from inventory.models import Batch
        named = Batch.objects.exclude(journal_entry=None).select_related(
            "journal_entry__notebook")
        self.assertTrue(named, "no demo batch names an entry")
        for batch in named:
            with self.subTest(batch=batch.pk):
                entry = batch.journal_entry
                rows = rows_of(self.anonymous(
                    notebook_url(entry.notebook.code)))
                cell = rows[str(entry)]["Chargen"]
                self.assertIn(f"/inventory/batches/{batch.pk}/",
                              hrefs(cell))
                self.assertIn(str(batch), cell.text())

    def test_the_demo_has_two_batches_of_one_entry(self) -> None:
        """Requirement: Demo inventory (two of them naming one
        entry)."""
        from django.db.models import Count

        from inventory.models import Batch
        shared = Batch.objects.exclude(journal_entry=None).values(
            "journal_entry").annotate(n=Count("pk")).filter(n__gte=2)
        self.assertTrue(shared)

    def test_the_edit_link_is_for_signed_in_users(self) -> None:
        """Requirement: Journal pages (for a signed-in user it links
        `Bearbeiten` to `/journal/<code>/edit/`)."""
        path = notebook_url("AE-1", "edit")
        root = self.anonymous(notebook_url("AE-1"))
        self.assertNotIn(path, hrefs(root))
        links = [a for a in self.signed_in(notebook_url("AE-1")
                                           ).find_all("a")
                 if a.text() == "Bearbeiten"]
        self.assertEqual([a.get("href") for a in links], [path])

    def test_the_edit_link_in_english(self) -> None:
        """Requirement: Journal pages (`Edit`)."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        links = [a for a in self.signed_in(notebook_url("AE-1")
                                           ).find_all("a")
                 if a.text() == "Edit"]
        self.assertEqual([a.get("href") for a in links],
                         [notebook_url("AE-1", "edit")])


class BatchesOfAnEntryTests(JournalCase):
    """Requirement: Journal pages (`Chargen`)."""

    def make(self, number: str, substance: str = "(E)-Cinnamic acid",
             **fields: Any):
        from . import make_batch, substance_for
        return make_batch(self.kl, substance=substance_for(substance),
                          number=number, **fields)

    def test_batches_of_an_entry(self) -> None:
        """Scenario: Batches of an entry."""
        entry = entry_of("AE-1/9")
        first = self.make("AE1009FA", journal_entry=entry)
        second = self.make("AE1009FB", journal_entry=entry)
        rows = rows_of(self.get(notebook_url("AE-1")))
        cell = rows["AE-1/9"]["Chargen"]
        self.assertEqual(sorted(hrefs(cell)), sorted([
            f"/inventory/batches/{first.pk}/",
            f"/inventory/batches/{second.pk}/"]))
        text = cell.text()
        self.assertIn("AE1009FA", text)
        self.assertIn("AE1009FB", text)

    def test_each_batch_is_followed_by_its_substances_name(self) -> None:
        entry = entry_of("AE-1/9")
        self.make("AE1009FA", "(E)-Cinnamic acid", journal_entry=entry)
        self.make("AE1009FB", "Acetophenone", journal_entry=entry)
        text = rows_of(self.get(notebook_url("AE-1")))[
            "AE-1/9"]["Chargen"].text()
        self.assertRegex(text, r"AE1009FA\W+\(E\)-Cinnamic acid|"
                               r"AE1009FA\W+\(E\)-Zimtsäure")
        self.assertRegex(text, r"AE1009FB\W+Acetophenone")

    def test_another_entrys_batches_are_not_listed(self) -> None:
        mine = self.make("AE1009FA", journal_entry=entry_of("AE-1/9"))
        other = self.make("AE1010", journal_entry=entry_of("AE-1/10"))
        self.make("LOOSE")
        rows = rows_of(self.get(notebook_url("AE-1")))
        self.assertEqual(hrefs(rows["AE-1/9"]["Chargen"]),
                         [f"/inventory/batches/{mine.pk}/"])
        self.assertEqual(hrefs(rows["AE-1/10"]["Chargen"]),
                         [f"/inventory/batches/{other.pk}/"])

    def test_a_batch_makes_an_entry_a_row(self) -> None:
        entry_of("AE-1/9")
        rows = rows_of(self.get(notebook_url("AE-1")))
        self.assertEqual(rows["AE-1/9"]["Chargen"].text(), "")
        self.make("AE1009FA", journal_entry=entry_of("AE-1/9"))
        rows = rows_of(self.get(notebook_url("AE-1")))
        self.assertIn("AE1009FA", rows["AE-1/9"]["Chargen"].text())

    def test_a_run_and_a_batch_name_one_entry(self) -> None:
        from . import make_order, run_of
        order = make_order(self.kl, "Aspirin", stages=1)
        entry = entry_of("AE-1/9")
        run = run_of(order.stages.get(), journal_entry=entry)
        batch = self.make("AE1009FA", journal_entry=entry, run=run)
        row = rows_of(self.get(notebook_url("AE-1")))["AE-1/9"]
        self.assertEqual(hrefs(run_cell(row)), [order_url(order)])
        self.assertEqual(hrefs(row["Chargen"]),
                         [f"/inventory/batches/{batch.pk}/"])

    def test_the_header_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        entry_of("AE-1/9")
        self.assertEqual(
            named_columns(table(self.get(notebook_url("AE-1")))[0]),
            ENTRIES_EN)


class EmptyNotebookTests(JournalCase):

    def test_a_notebook_without_entries(self) -> None:
        """Requirement: Journal pages (a notebook without entries shows
        `Keine Einträge.`)."""
        root = self.get(notebook_url("AE-1"))
        self.assertIn("Keine Einträge.", root.text())
        self.assertEqual(root.find("h1").text(), "AE-1")

    def test_a_notebook_without_entries_in_english(self) -> None:
        """Requirement: Journal pages (`No entries.`)."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertIn("No entries.", self.get(notebook_url("AE-1")).text())

    def test_a_notebook_with_entries_shows_no_such_text(self) -> None:
        """Requirement: Journal pages (`Keine Einträge.` only for a
        notebook without entries)."""
        entry_of("AE-1/1")
        self.assertNotIn("Keine Einträge.",
                         self.get(notebook_url("AE-1")).text())

    def test_the_list_shows_a_notebook_without_entries(self) -> None:
        """Requirement: Journal pages (`Einträge`, the number of its
        entries, 0 for none)."""
        rows = rows_of(self.get(JOURNAL))
        self.assertEqual(rows["AE-1"]["Einträge"].text(), "0")
        self.assertEqual(rows["AE-2"]["Notiz"].text(), "Zweites Buch")

    def test_an_owner_without_a_full_name(self) -> None:
        """Requirement: Journal pages (`Inhaber`, the account's initials
        and display name, which is the user name without a full
        name)."""
        make_notebook("ZZ-1", make_user("nameless", "NL"))
        rows = rows_of(self.get(JOURNAL))
        self.assertEqual(rows["ZZ-1"]["Inhaber"].text(), "NL nameless")
