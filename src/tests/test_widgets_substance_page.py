"""Tests of the substance page as widgets: the compound widget, the
tables of containers, batches and orders, of the procedures and sequences
beside the substance, and the collapsible route tree (lab-registry:
Registry pages; web-app: Widgets)."""

import re
from datetime import date
from decimal import Decimal
from typing import Any

from django.test import override_settings

from . import (Element, demo_substance, make_batch, make_item, make_order,
               make_substance, make_vessel)
from .demo_support import SeededCase
from .inventory_support import has_amount, has_number
from .main_lists_support import (lists_records, key_number, unsorted_reasons)
from .registry_support import RegistryCase, substance_url
from .structure_support import ETHANOL
from .widget_support import (count_of, kv, kv_rows, title_of, widget,
                             widget_grid, widgets)

COMPOUND = ("Verbindung", "Compound")
EMPTY_WIDGETS = ("Hergestellt nach", "Verwendet in", "Synthesewege",
                 "Herstellungswege")
LABELS_DE = ["Artikelnr.", "Summenformel", "Molmasse", "CAS-Nummer",
             "SMILES", "Bestandsgruppe", "Stoffklassen",
             "Name", "Name deutsch", "Kurzname"]
LABELS_EN = ["Article no.", "Formula", "Molar mass", "CAS number",
             "SMILES", "Inventory group", "Chemical classes",
             "Name", "German name", "Short name", "Note"]
# The registry's catalogue has no entry for the note; the label comes
# from whichever catalogue answers for ``Note``.
NOTE_LABELS_DE = ("Notiz", "Bemerkung")


def titles(root: Element) -> list[str | None]:
    return [title_of(w) for w in widgets(root)]


def link_of(cell: Element) -> Element:
    found = cell.find("a")
    assert found is not None, f"the cell {cell.text()!r} holds no link"
    return found


class SubstanceCase(RegistryCase):

    def show(self, substance: Any, signed_in: bool = False) -> Element:
        return self.get(substance_url(substance), signed_in=signed_in)


class CompoundWidgetTests(SubstanceCase):

    def compound(self, substance: Any = None) -> Element:
        target = self.records["cinnamic"] if substance is None else substance
        return widget(self.show(target), *COMPOUND)

    def test_the_compound_widget_shows_the_id(self) -> None:
        cinnamic = self.records["cinnamic"]
        found = self.compound()
        self.assertEqual(found.tag, "section")
        self.assertIn(f"ID {cinnamic.pk}",
                      found.find(cls="widget__head").text())
        self.assertNotIn("ID", kv(found))
        self.assertNotIn("Schlüssel", kv(found))

    def test_the_widget_holds_the_figure_then_the_table(self) -> None:
        make_substance("(E)-Cinnamic acid", molfile=ETHANOL)
        found = self.compound()
        (figure,) = found.find_all("figure", cls="structure")
        table = found.find("table", cls="kv-table")
        self.assertIsNotNone(table)
        walked = list(found.walk())
        self.assertLess(walked.index(figure), walked.index(table))

    def test_the_values_of_a_full_substance(self) -> None:
        shown = kv(self.compound())
        for label in LABELS_DE:
            with self.subTest(label=label):
                self.assertIn(label, shown)
        self.assertEqual(shown["Artikelnr."].text(), "CH-0012")
        self.assertEqual(shown["Summenformel"].text(), "C9H8O2")
        self.assertRegex(shown["Molmasse"].text(), r"^148,16 g/mol$")
        self.assertEqual(shown["CAS-Nummer"].text(), "140-10-3")
        self.assertEqual(shown["Stoffklassen"].text(), "Carbonsäuren")
        self.assertEqual(shown["Name"].text(), "(E)-Cinnamic acid")
        self.assertEqual(shown["Name deutsch"].text(), "(E)-Zimtsäure")
        self.assertEqual(shown["Kurzname"].text(), "ZS")
        self.assertIn("OC(=O)/C=C/c1ccccc1", shown["SMILES"].text())

    def test_the_compound_formula_uses_subscripts(self) -> None:
        formula = kv(self.compound())["Summenformel"]
        self.assertEqual(formula.text(), "C9H8O2")
        self.assertEqual([sub.text() for sub in formula.find_all("sub")],
                         ["9", "8", "2"])

    def test_the_note_is_a_row_of_its_own(self) -> None:
        rows = kv_rows(self.compound())
        self.assertEqual(len(rows), len(LABELS_DE) + 1, rows)
        (note,) = [(key, cell) for key, cell in rows
                   if key not in LABELS_DE]
        self.assertIn(note[0], NOTE_LABELS_DE)
        self.assertEqual(note[1].text(), "Notiz")

    def test_the_group_filters_the_substance_list(self) -> None:
        cell = kv(self.compound())["Bestandsgruppe"]
        self.assertRegex(link_of(cell).get("href"),
                         r"^/registry/\?group=\d+$")
        self.assertEqual(cell.text(), "Endprodukte")

    def test_the_smiles_has_its_copy_button_beside_it(self) -> None:
        cell = kv(self.compound())["SMILES"]
        code = cell.find("code", attrs={"data-smiles": True})
        self.assertEqual(code.text(), "OC(=O)/C=C/c1ccccc1")
        (button,) = cell.find_all("button",
                                  attrs={"data-copy-smiles": True})
        self.assertIs(code.parent, button.parent)

    def test_a_missing_value_shows_a_dash(self) -> None:
        new = self.records["bare"]
        shown = kv(self.compound(new))
        for label in ("Name deutsch", "Kurzname", "Stoffklassen",
                      "Summenformel", "Molmasse", "SMILES", "CAS-Nummer",
                      "Artikelnr."):
            with self.subTest(label=label):
                self.assertEqual(shown[label].text(), "–")
        self.assertEqual(shown["Name"].text(), "New compound 7")
        (note,) = [cell for key, cell in kv_rows(self.compound(new))
                   if key not in LABELS_DE]
        self.assertEqual(note.text(), "–")

    def test_without_smiles_there_is_no_code_and_no_button(self) -> None:
        found = self.compound(self.records["bare"])
        self.assertFalse(found.find_all("code"))
        self.assertFalse(found.find_all("button"))

    def test_the_figure_is_in_the_widget_only(self) -> None:
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ETHANOL)
        root = self.show(cinnamic)
        self.assertEqual(len(root.find_all("figure", cls="structure")), 1)
        (inside,) = widget(root, *COMPOUND).find_all(
            "figure", cls="structure")
        self.assertEqual(inside.find("img").get("src"),
                         f"/registry/substances/{cinnamic.pk}/structure.svg")
        self.assertEqual(inside.find("img").get("alt"),
                         "Strukturformel von (E)-Zimtsäure")

    def test_no_metadata_list_remains(self) -> None:
        main = self.show(self.records["cinnamic"]).find("main")
        self.assertFalse(main.find_all("dl", cls="metadata"))

    def test_the_labels_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        found = self.compound()
        self.assertEqual(title_of(found), "Compound")
        shown = kv(found)
        for label in LABELS_EN:
            with self.subTest(label=label):
                self.assertIn(label, shown)
        self.assertEqual(shown["Name"].text(), "(E)-Cinnamic acid")
        self.assertEqual(shown["Note"].text(), "Notiz")
        self.assertRegex(shown["Molar mass"].text(), r"^148\.16 g/mol$")


class ContainersBatchesOrdersTests(SubstanceCase):

    def widget_of(self, title: str, substance: Any = None) -> Element:
        target = self.records["cinnamic"] if substance is None else substance
        return widget(self.show(target), title)

    def test_the_three_widgets_are_sections(self) -> None:
        root = self.show(self.records["cinnamic"])
        for title in ("Gebinde", "Chargen", "Aufträge"):
            with self.subTest(title=title):
                self.assertEqual(widget(root, title).tag, "section")

    def test_empty_widgets_read_none_without_a_count(self) -> None:
        root = self.show(self.records["acetophenone"])
        for title in ("Gebinde", "Chargen", "Aufträge"):
            with self.subTest(title=title):
                found = widget(root, title)
                self.assertIn("Keine", found.text())
                self.assertIsNone(count_of(found))
                self.assertFalse(found.find_all("a"))

    def test_empty_widgets_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.show(self.records["acetophenone"])
        for title in ("Containers", "Batches", "Orders"):
            with self.subTest(title=title):
                found = widget(root, title)
                self.assertIn("None", found.text())
                self.assertIsNone(count_of(found))

    def test_the_containers_with_article_size_and_number(self) -> None:
        cinnamic = self.records["cinnamic"]
        small = make_item(self.kl, "CH-0012", size="10", unit="umol",
                          quantity=3, substance=cinnamic)
        large = make_item(self.kl, "CH-0012", size="50", unit="umol",
                          quantity=1, substance=cinnamic)
        found = self.widget_of("Gebinde")
        header, rows = widget_grid(found)
        self.assertEqual(header, ["Artikel / Gebinde", "Bestand"])
        shown = {link_of(row["Artikel / Gebinde"]).get("href"): row
                 for row in rows}
        self.assertEqual(set(shown), {f"/inventory/items/{i.pk}/"
                                      for i in (small, large)})
        first = shown[f"/inventory/items/{small.pk}/"]
        self.assertIn("CH-0012", first["Artikel / Gebinde"].text())
        self.assertTrue(has_number(first["Artikel / Gebinde"].text(),
                                   "10"))
        self.assertEqual(first["Bestand"].text(), "3 Gebinde")
        second = shown[f"/inventory/items/{large.pk}/"]
        self.assertTrue(has_number(second["Artikel / Gebinde"].text(),
                                   "50"))
        self.assertEqual(second["Bestand"].text(), "1 Gebinde")
        self.assertNotIn("Keine", found.text())

    def article_links(self, title: str,
                      substance: Any = None) -> list[Element]:
        return [a for a in self.widget_of(title, substance).find_all("a")
                if a.get("href", "").startswith("/inventory/articles/")]

    def test_the_containers_link_the_article_page(self) -> None:
        cinnamic = self.records["cinnamic"]
        make_item(self.kl, "CH-0012", size="10", quantity=3,
                  substance=cinnamic)
        links = self.article_links("Gebinde")
        self.assertEqual([(a.text(), a.get("href")) for a in links],
                         [("Artikelseite",
                           f"/inventory/articles/{cinnamic.pk}/")])

    def test_the_article_page_link_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        cinnamic = self.records["cinnamic"]
        make_item(self.kl, "CH-0012", size="10", quantity=3,
                  substance=cinnamic)
        links = self.article_links("Containers")
        self.assertEqual([(a.text(), a.get("href")) for a in links],
                         [("Article page",
                           f"/inventory/articles/{cinnamic.pk}/")])

    def test_an_article_without_items_is_still_linked(self) -> None:
        from . import make_article
        make_article(self.records["cinnamic"], "CH-0012", user=self.kl)
        self.assertEqual(len(self.article_links("Gebinde")), 1)

    def test_a_substance_without_an_article_links_no_article_page(
            self) -> None:
        self.assertEqual(
            self.article_links("Gebinde", self.records["acetophenone"]), [])

    def test_the_count_is_the_number_of_rows(self) -> None:
        cinnamic = self.records["cinnamic"]
        make_item(self.kl, "CH-0012", size="10", quantity=3,
                  substance=cinnamic)
        make_item(self.kl, "CH-0012", size="50", quantity=4,
                  substance=cinnamic)
        self.assertEqual(count_of(self.widget_of("Gebinde")), 2)

    def test_the_containers_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        make_item(self.kl, "CH-0012", size="10", quantity=3,
                  substance=self.records["cinnamic"])
        make_item(self.kl, "CH-0012", size="50", quantity=1,
                  substance=self.records["cinnamic"])
        header, rows = widget_grid(self.widget_of("Containers"))
        self.assertEqual(header, ["Article / size", "Stock"])
        self.assertEqual(sorted(row["Stock"].text() for row in rows),
                         ["1 container", "3 containers"])

    def test_the_batches_newest_first_with_their_amounts(self) -> None:
        cinnamic = self.records["cinnamic"]
        older = make_batch(self.kl, substance=cinnamic, number="B-1",
                           date=date(2026, 1, 1))
        newer = make_batch(self.kl, substance=cinnamic, number="B-2",
                           date=date(2026, 6, 1))
        undated = make_batch(self.kl, substance=cinnamic, number="B-3")
        make_batch(self.kl, substance=self.records["acetophenone"],
                   number="B-OTHER")
        make_vessel(self.kl, newer, unit="g", amount="2", flask=True)
        make_vessel(self.kl, newer, unit="mg", amount="30",
                    location="Place A")
        found = self.widget_of("Chargen")
        header, rows = widget_grid(found)
        self.assertEqual(header, ["Charge", "Bestand"])
        links = [link_of(row["Charge"]) for row in rows]
        self.assertEqual(
            [a.get("href") for a in links],
            [f"/inventory/batches/{b.pk}/"
             for b in (newer, older, undated)])
        self.assertEqual([a.text() for a in links],
                         [str(b) for b in (newer, older, undated)])
        amounts = rows[0]["Bestand"].text()
        self.assertTrue(has_amount(amounts, "2", "g"), amounts)
        self.assertTrue(has_amount(amounts, "30", "mg"), amounts)
        self.assertEqual(count_of(found), 3)
        self.assertNotIn("Keine", found.text())

    def test_a_batch_without_vessels_has_a_dash_for_stock(self) -> None:
        batch = make_batch(self.kl, substance=self.records["cinnamic"],
                           number="B-1")
        _header, rows = widget_grid(self.widget_of("Chargen"))
        (row,) = rows
        self.assertEqual(link_of(row["Charge"]).get("href"),
                         f"/inventory/batches/{batch.pk}/")
        self.assertEqual(row["Bestand"].text(), "–")

    def test_the_batches_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        make_batch(self.kl, substance=self.records["cinnamic"],
                   number="B-1")
        header, rows = widget_grid(self.widget_of("Batches"))
        self.assertEqual(header, ["Batch", "Stock"])
        self.assertEqual(len(rows), 1)

    def test_the_orders_with_their_state(self) -> None:
        order = make_order(self.kl, self.records["cinnamic"])
        make_order(self.kl, self.records["acetophenone"])
        found = self.widget_of("Aufträge")
        header, rows = widget_grid(found)
        self.assertEqual(header, ["Auftrag", "Status"])
        (row,) = rows
        link = link_of(row["Auftrag"])
        self.assertEqual(link.get("href"), f"/orders/{order.number}/")
        self.assertEqual(link.text(), str(order.number))
        badge = row["Status"].find("span", cls="badge")
        self.assertIn(f"badge--{order.state}", badge.classes)
        self.assertTrue(badge.text())
        self.assertEqual(count_of(found), 1)
        self.assertNotIn("Keine", found.text())

    def test_the_orders_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        make_order(self.kl, self.records["cinnamic"])
        header, rows = widget_grid(self.widget_of("Orders"))
        self.assertEqual(header, ["Order", "Status"])
        self.assertEqual(len(rows), 1)


class SortableTablesTests(SubstanceCase):
    """The tables that list records one per row sort in the browser
    (web-app: Widgets, "Widget and pane tables sort in the browser")."""

    def test_every_record_table_is_sortable_and_auxiliary(self) -> None:
        cinnamic = self.records["cinnamic"]
        make_item(self.kl, "CH-0012", size="10", quantity=3,
                  substance=cinnamic)
        batch = make_batch(self.kl, substance=cinnamic, number="B-1",
                           date=date(2026, 1, 1))
        make_vessel(self.kl, batch, unit="mg", amount="30")
        make_order(self.kl, cinnamic)
        root = self.show(cinnamic)
        self.assertEqual(unsorted_reasons(root), [])
        self.assertEqual(
            len([t for t in root.find_all("table") if lists_records(t)]), 3)

    def test_the_key_value_table_is_no_sortable_table(self) -> None:
        root = self.show(self.records["cinnamic"])
        found = root.find_all("table", cls="kv-table")
        self.assertTrue(found)
        for one in found:
            self.assertIn("aux-table", one.classes)
            self.assertNotIn("data-sortable", one.attrs)

    def test_a_container_count_keys_on_its_number(self) -> None:
        cinnamic = self.records["cinnamic"]
        make_item(self.kl, "CH-0012", size="10", quantity=3,
                  substance=cinnamic)
        make_item(self.kl, "CH-0012", size="50", quantity=12,
                  substance=cinnamic)
        _, rows = widget_grid(widget(self.show(cinnamic), "Gebinde"))
        self.assertEqual(
            sorted((row["Bestand"].text(), row["Bestand"].get("data-sort"))
                   for row in rows),
            [("12 Gebinde", "12"), ("3 Gebinde", "3")])

    def test_a_batch_stock_keys_on_its_masses_in_mg(self) -> None:
        cinnamic = self.records["cinnamic"]
        masses = make_batch(self.kl, substance=cinnamic, number="B-1")
        make_vessel(self.kl, masses, unit="g", amount="2")
        make_vessel(self.kl, masses, unit="mg", amount="30")
        make_vessel(self.kl, masses, unit="umol", amount="7")
        moles = make_batch(self.kl, substance=cinnamic, number="B-2")
        make_vessel(self.kl, moles, unit="umol", amount="20")
        make_vessel(self.kl, moles, unit="mmol", amount="1")
        make_batch(self.kl, substance=cinnamic, number="B-3")
        _, rows = widget_grid(widget(self.show(cinnamic), "Chargen"))
        keys = {link_of(row["Charge"]).text(): row["Bestand"].get("data-sort")
                for row in rows}
        self.assertEqual(key_number(keys["B-1"]), Decimal(2030))
        self.assertEqual(key_number(keys["B-2"]), Decimal(1020))
        self.assertNotRegex(keys["B-3"] or "", r"\d")


class EmptyWidgetsTests(SubstanceCase):
    """Scenario: Empty widgets of a substance."""

    def test_the_optional_widgets_are_left_out(self) -> None:
        for name in ("acetophenone", "bare"):
            root = self.show(self.records[name])
            with self.subTest(name=name):
                self.assertIn("Verbindung", titles(root))
                for title in EMPTY_WIDGETS:
                    self.assertNotIn(title, titles(root))
                for title in ("Gebinde", "Chargen", "Aufträge"):
                    self.assertIn("Keine", widget(root, title).text())

    def test_the_optional_widgets_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.show(self.records["acetophenone"])
        self.assertIn("Compound", titles(root))
        for title in ("Made by", "Used in", "Sequences", "Routes"):
            self.assertNotIn(title, titles(root))


class ProcedureTablesTests(SeededCase):
    """Scenario: Procedures beside a substance."""

    def show(self, name: str) -> Element:
        return self.get(substance_url(demo_substance(name)))

    def test_made_by_columns_and_cells(self) -> None:
        found = widget(self.show("Acetylsalicylic acid"),
                       "Hergestellt nach")
        self.assertEqual(found.tag, "section")
        header, rows = widget_grid(found)
        self.assertEqual(header,
                         ["Vorschrift", "Eintrag", "Ausbeute", "Status"])
        (row,) = rows
        self.assertEqual(
            [(a.text(), a.get("href")) for a in row["Vorschrift"].find_all("a")],
            [("OSDB-0002", "/procedures/OSDB-0002/")])
        self.assertEqual(row["Vorschrift"].text(),
                         "OSDB-0002 Aspirin (Acetylsalicylsäure)")
        self.assertEqual(row["Eintrag"].text(), "–")
        self.assertEqual(row["Ausbeute"].text(), "75 %")
        badge = row["Status"].find("span", cls="badge")
        self.assertEqual(badge.text(), "Entwurf")
        self.assertIn("badge--draft", badge.classes)
        self.assertEqual(count_of(found), 1)

    def test_an_entry_of_a_general_procedure(self) -> None:
        found = widget(self.show("1-(Biphenyl-4-yl)ethanol"),
                       "Hergestellt nach")
        _header, rows = widget_grid(found)
        self.assertEqual(
            [[(a.text(), a.get("href")) for a in row["Vorschrift"].find_all("a")]
             for row in rows],
            [[("OSDB-0005", "/procedures/OSDB-0005/")],
             [("OSDB-0009", "/procedures/OSDB-0009/")]])
        self.assertTrue(
            rows[0]["Vorschrift"].text().startswith("OSDB-0005 "))
        self.assertTrue(
            rows[1]["Vorschrift"].text().startswith("OSDB-0009 "))
        self.assertEqual([row["Eintrag"].text() for row in rows],
                         ["–", "Eintrag 1"])
        self.assertEqual([row["Ausbeute"].text() for row in rows],
                         ["90 %", "90 %"])
        self.assertEqual(count_of(found), 2)

    def test_the_cells_of_the_made_by_table_key_on_their_values(
            self) -> None:
        """Compound cells key on their value (web-app: Widgets)."""
        _header, rows = widget_grid(widget(
            self.show("1-(Biphenyl-4-yl)ethanol"), "Hergestellt nach"))
        self.assertEqual([row["Eintrag"].text() for row in rows],
                         ["–", "Eintrag 1"])
        self.assertIn(rows[0]["Eintrag"].get("data-sort"), (None, "", "–"))
        self.assertEqual(rows[1]["Eintrag"].get("data-sort"), "1")
        self.assertEqual([row["Ausbeute"].get("data-sort") for row in rows],
                         ["90", "90"])

    def test_every_record_table_of_a_demo_substance_is_sortable(
            self) -> None:
        for name in ("Acetylsalicylic acid", "Salicylic acid",
                     "1-(Biphenyl-4-yl)ethanol", "(E)-Cinnamic acid"):
            with self.subTest(name=name):
                root = self.show(name)
                self.assertEqual(unsorted_reasons(root), [])
                self.assertTrue([t for t in root.find_all("table")
                                 if lists_records(t)])

    def test_an_unknown_yield_is_a_dash(self) -> None:
        from collection.models import EntrySubstance
        salicylic = demo_substance("Salicylic acid")
        EntrySubstance.objects.filter(
            entry__procedure__key="OSDB-0001", role="product",
            substance=salicylic).update(yield_percent=None)
        _header, rows = widget_grid(widget(self.show("Salicylic acid"),
                                           "Hergestellt nach"))
        (row,) = rows
        self.assertEqual(row["Ausbeute"].text(), "–")

    def test_a_checked_procedure_shows_checked_badge_and_shown_title(
            self) -> None:
        """Requirement: Registry pages (shown title is its shown
        revision's title; status badge shows `Geprüft` / `checked` when
        checked)."""
        from django.utils import timezone
        from collection.models import Procedure
        from .collection_support import make_revision
        proc = Procedure.objects.get(key="OSDB-0001")
        rev1 = proc.revisions.get(number=1)
        rev1.title = "Alt"
        rev1.checked_by = self.account("klehmann")
        rev1.checked_at = timezone.now()
        rev1.save()
        make_revision(proc, number=2, title="Neu")
        _header, rows = widget_grid(widget(self.show("Salicylic acid"),
                                           "Hergestellt nach"))
        (row,) = rows
        self.assertEqual(row["Vorschrift"].text(), "OSDB-0001 Alt")
        self.assertEqual(row["Status"].text(), "Geprüft")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            _en_header, en_rows = widget_grid(
                widget(self.show("Salicylic acid"), "Made by"))
            self.assertEqual(
                en_rows[0]["Status"].text(),
                "checked")

    def test_used_in_columns_and_cells(self) -> None:
        found = widget(self.show("Salicylic acid"), "Verwendet in")
        self.assertEqual(found.tag, "section")
        header, rows = widget_grid(found)
        self.assertEqual(header, ["Vorschrift", "Status"])
        (row,) = rows
        self.assertEqual(
            [(a.text(), a.get("href")) for a in row["Vorschrift"].find_all("a")],
            [("OSDB-0002", "/procedures/OSDB-0002/")])
        self.assertTrue(row["Vorschrift"].text().startswith("OSDB-0002 "))
        self.assertEqual(row["Status"].find("span", cls="badge").text(),
                         "Entwurf")
        self.assertEqual(count_of(found), 1)

    def test_a_substance_made_and_used_has_no_route_widget(self) -> None:
        root = self.show("Salicylic acid")
        self.assertIn("Hergestellt nach", titles(root))
        self.assertIn("Verwendet in", titles(root))
        self.assertNotIn("Herstellungswege", titles(root))

    def test_the_sequences(self) -> None:
        found = widget(self.show("Acetylsalicylic acid"), "Synthesewege")
        self.assertEqual(found.tag, "section")
        header, rows = widget_grid(found)
        self.assertEqual(header, ["Syntheseweg"])
        (row,) = rows
        cell = row["Syntheseweg"]
        self.assertEqual(
            [(a.text(), a.get("href")) for a in cell.find_all("a")],
            [("SEQ-0001", "/sequences/SEQ-0001/")])
        self.assertTrue(cell.text().startswith("SEQ-0001 "), cell.text())
        self.assertIn("Aspirin", cell.text())
        self.assertEqual(count_of(found), 1)

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_english_columns(self) -> None:
        root = self.show("1-(Biphenyl-4-yl)ethanol")
        header, rows = widget_grid(widget(root, "Made by"))
        self.assertEqual(header, ["Procedure", "Entry", "Yield", "Status"])
        self.assertEqual([row["Entry"].text() for row in rows],
                         ["–", "entry 1"])
        self.assertEqual(rows[0]["Status"].find("span", cls="badge").text(),
                         "draft")
        header, _rows = widget_grid(widget(self.show("Salicylic acid"),
                                           "Used in"))
        self.assertEqual(header, ["Procedure", "Status"])
        header, _rows = widget_grid(widget(
            self.show("Acetylsalicylic acid"), "Sequences"))
        self.assertEqual(header, ["Sequence"])

    def test_a_widget_without_rows_is_left_out(self) -> None:
        from collection.models import Procedure
        Procedure.objects.filter(key="OSDB-0002").update(withdrawn=True)
        root = self.show("Acetylsalicylic acid")
        self.assertIn("Verbindung", titles(root))
        self.assertNotIn("Hergestellt nach", titles(root))
        self.assertNotIn("Herstellungswege", titles(root))


class RouteWidgetTests(SeededCase):
    """The widget ``Herstellungswege``."""

    def route(self, name: str = "Acetylsalicylic acid") -> Element:
        return widget(self.get(substance_url(demo_substance(name))),
                      "Herstellungswege")

    def test_it_is_a_collapsible_widget_open_on_load(self) -> None:
        found = self.route()
        self.assertEqual(found.tag, "details")
        self.assertIn("open", found.attrs)
        self.assertTrue(found.get("id"))
        head = found.find(cls="widget__head")
        self.assertEqual(head.tag, "summary")

    def test_its_id_is_not_another_elements(self) -> None:
        root = self.get(substance_url(demo_substance("Acetylsalicylic acid")))
        wanted = self.route().get("id")
        self.assertTrue(wanted)
        self.assertEqual(
            len([e for e in root.walk() if e.get("id") == wanted]), 1)

    def test_it_holds_the_tree(self) -> None:
        route = self.route()
        tree = route.find("ul", cls="route-tree")
        self.assertIsNotNone(tree)
        salicylic_url = substance_url(demo_substance("Salicylic acid"))
        methyl_url = substance_url(demo_substance("Methyl salicylate"))
        anhydride_url = substance_url(demo_substance("Acetic anhydride"))
        self.assertEqual(
            [a.get("href") for a in tree.find_all("a")],
            ["/procedures/OSDB-0002/",
             salicylic_url,
             "/procedures/OSDB-0001/",
             methyl_url,
             anhydride_url])
        (top,) = [li for li in tree.children
                  if isinstance(li, Element) and li.tag == "li"]
        self.assertIn("route-step", top.classes)
        self.assertIn("OSDB-0002", top.text())
        self.assertEqual(link_of(top).get("href"),
                         "/procedures/OSDB-0002/")
        self.assertEqual(
            [link_of(li).get("href") for li in top.find_all("li")
             if "route-compound" in li.classes and li.parent.parent is top],
            [salicylic_url, anhydride_url])
        inner = [li for li in top.find_all("li")
                 if "route-step" in li.classes]
        self.assertEqual(len(inner), 1)
        self.assertIn("OSDB-0001", inner[0].text())
        self.assertEqual(link_of(inner[0]).get("href"),
                         "/procedures/OSDB-0001/")
        self.assertIn(" · 80 % · ", inner[0].text())

    def test_it_is_not_a_table(self) -> None:
        self.assertFalse(self.route().find_all("table"))

    def test_no_route_widget_without_a_tree(self) -> None:
        for name in ("Salicylic acid", "New compound 7"):
            with self.subTest(name=name):
                root = self.get(substance_url(demo_substance(name)))
                self.assertIn("Verbindung", titles(root))
                self.assertNotIn("Herstellungswege", titles(root))

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_title_in_english(self) -> None:
        found = widget(
            self.get(substance_url(demo_substance("Acetylsalicylic acid"))),
            "Routes")
        self.assertEqual(found.tag, "details")
        self.assertIn("open", found.attrs)


class DemoSubstancePageTests(SeededCase):
    """Scenarios: Substance page, Structure on the page."""

    def test_the_compound_widget_of_the_demo_substance(self) -> None:
        cinnamic = demo_substance("(E)-Cinnamic acid")
        root = self.get(substance_url(cinnamic))
        self.assertEqual(root.find("h1").text(), "(E)-Zimtsäure")
        found = widget(root, *COMPOUND)
        self.assertIn(f"ID {cinnamic.pk}",
                      found.find(cls="widget__head").text())
        self.assertEqual(kv(found)["Artikelnr."].text(), "CH-0012")
        self.assertTrue(re.fullmatch(
            r"/inventory/items/\d+/",
            link_of(widget_grid(widget(root, "Gebinde"))[1][0]
                    ["Artikel / Gebinde"]).get("href")))

    def test_the_figure_of_the_demo_substance(self) -> None:
        iso = demo_substance("Isopentyl acetate")
        root = self.get(substance_url(iso))
        (figure,) = widget(root, *COMPOUND).find_all("figure",
                                                     cls="structure")
        (image,) = figure.find_all("img")
        self.assertEqual(
            image.get("src"),
            f"/registry/substances/{iso.pk}/structure.svg")
        self.assertEqual(image.get("alt"),
                         "Strukturformel von Isopentylacetat")

    def test_no_figure_for_a_substance_without_a_molfile(self) -> None:
        root = self.get(substance_url(demo_substance("New compound 7")))
        self.assertFalse(widget(root, *COMPOUND).find_all(
            "figure", cls="structure"))
        self.assertFalse(root.find("main").find_all("figure",
                                                    cls="structure"))

    def test_the_demo_containers_are_items_of_its_article(self) -> None:
        _header, rows = widget_grid(widget(
            self.get(substance_url(demo_substance("(E)-Cinnamic acid"))),
            "Gebinde"))
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(row=row["Artikel / Gebinde"].text()):
                self.assertIn("CH-0012", row["Artikel / Gebinde"].text())
                self.assertRegex(row["Bestand"].text(),
                                 r"^\d+ Gebinde$")

