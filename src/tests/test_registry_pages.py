"""Tests of the registry's pages (lab-registry: Registry pages)."""

import re
from typing import Any

from django.test import TestCase, override_settings

from inventory.models import DeliveryNote
from vocabulary.models import Group, Project, ReactionType

from . import (demo_substance, field_value, make_article, make_batch,
               make_category, make_class, make_group, make_item, make_order,
               make_recipient, make_substance, make_vessel, page, table)
from . import navigation_support as ns
from .collection_support import make_procedure
from .demo_support import SeededCase
from .inventory_support import TODAY, InventoryCase
from .main_lists_support import (band_part, band_state,
                                 filter_name, unframed_controls)
from .registry_support import (REGISTRY, RegistryCase, substance_url,
                               term_url)
from .structure_support import ETHANOL
from .widget_support import kv, widget, widget_grid

COLUMNS_DE = ["Name", "Bestandsgruppe", "Stoffklassen", "Summenformel",
              "Molmasse"]
COLUMNS_EN = ["Name", "Inventory group", "Chemical classes", "Formula",
              "Molar mass"]


def id_of(row: Any) -> str:
    """The ID of the substance a list row's name links to."""
    return row["Name"].find("a").get("href").rstrip("/").split("/")[-1]


def hrefs(root: Any) -> list[str]:
    return [a.get("href") for a in root.find_all("a")]


def names(root: Any) -> list[str]:
    """The names in the list's first column, in order."""
    header, rows = table(root)
    return [row[header[0]].text() for row in rows]


class ListTests(RegistryCase):

    def test_the_page_needs_no_sign_in(self) -> None:
        self.assertEqual(self.client.get(REGISTRY).status_code, 200)

    def test_the_heading_is_hidden_and_the_band_counts(self) -> None:
        """Requirement: Registry pages (the heading `Substanzen`, its
        number in the menu band)."""
        root = self.get(REGISTRY)
        heading = root.find("h1")
        self.assertEqual(heading.text(), "Substanzen")
        self.assertIn("visually-hidden", heading.classes)
        self.assertEqual(root.find_all(cls="lab-heading"), [])
        self.assertEqual(band_state(root)[REGISTRY], (3, "page"))
        self.assertRegex(
            band_part(root, "summary").find(id="substance-count").text(),
            r"(?<!\d)3(?!\d)")

    def test_the_heading_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(REGISTRY)
        heading = root.find("h1")
        self.assertEqual(heading.text(), "Substances")

    def test_the_columns(self) -> None:
        header, _rows = table(self.get(REGISTRY))
        self.assertEqual(header, COLUMNS_DE)

    def test_the_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        header, _rows = table(self.get(REGISTRY))
        self.assertEqual(header, COLUMNS_EN)

    def test_the_cells_of_a_substance(self) -> None:
        header, rows = table(self.get(REGISTRY))
        cinnamic = self.records["cinnamic"]
        row = next(r for r in rows if id_of(r) == str(cinnamic.pk))
        self.assertEqual(row["Name"].text(), "(E)-Zimtsäure · ZS")
        self.assertEqual(row["Name"].find("a").text(), "(E)-Zimtsäure")
        self.assertIn("Endprodukte", row["Bestandsgruppe"].text())
        self.assertIn("Carbonsäuren", row["Stoffklassen"].text())
        self.assertEqual(row["Summenformel"].text(), "C9H8O2")
        self.assertRegex(row["Molmasse"].text(), r"148[,.]16")
        self.assertNotIn("Schlüssel", row)
        self.assertNotIn("Artikelnr.", row)

    def test_the_name_without_a_short_name_stands_alone(self) -> None:
        _, rows = table(self.get(REGISTRY))
        bare_id = str(self.records["bare"].pk)
        row = next(r for r in rows if id_of(r) == bare_id)
        self.assertEqual(row["Name"].text(), "New compound 7")

    def test_formula_cells_have_subscripts_and_a_plain_sort_value(
            self) -> None:
        acid = make_substance("Essigsäure", short_name="AcOH",
                              formula="C2H4O2")
        _, rows = table(self.get(REGISTRY))
        cell = next(r["Summenformel"] for r in rows
                    if id_of(r) == str(acid.pk))
        self.assertEqual(cell.text(), "C2H4O2")
        self.assertEqual(cell.get("data-sort"), "C2H4O2")
        self.assertEqual([sub.text() for sub in cell.find_all("sub")],
                         ["2", "4", "2"])

    def test_formula_sort_uses_plain_text(self) -> None:
        later = make_substance("Probe Alpha", formula="C10H22")
        earlier = make_substance("Probe Zeta", formula="C2H6")
        bracketed = make_substance("Probe Gamma", formula="C(OH)2")
        _, rows = table(self.get(f"{REGISTRY}?q=probe&sort=formula"))
        self.assertEqual([id_of(row) for row in rows],
                         [str(earlier.pk), str(later.pk), str(bracketed.pk)])

    def test_the_name_links_to_the_substance(self) -> None:
        header, rows = table(self.get(REGISTRY))
        for row in rows:
            item_id = row["Name"].parent.get("data-item")
            with self.subTest(id=item_id):
                self.assertEqual(
                    [a.get("href") for a in row["Name"].find_all("a")],
                    [substance_url(item_id)])

    def test_the_order_ignores_case(self) -> None:
        make_substance("Zinc acetate")
        make_substance("acetone")
        make_substance("Benzaldehyde")
        self.assertEqual(
            [name for name in names(self.get(REGISTRY))
             if name in ("acetone", "Benzaldehyde", "Zinc acetate")],
            ["acetone", "Benzaldehyde", "Zinc acetate"])

    def test_same_shown_name_is_ordered_by_id(self) -> None:
        first = make_substance("Alpha two", name_de="Zeta same")
        second = make_substance("Alpha one", name_de="Zeta same")
        _header, rows = table(self.get(REGISTRY))
        ids = [id_of(row) for row in rows
               if id_of(row) in (str(first.pk), str(second.pk))]
        self.assertEqual(ids, [str(first.pk), str(second.pk)])

    def test_the_content_leaves_the_vocabularies_to_the_menu(self) -> None:
        """Requirement: Registry pages (no links to the vocabularies
        above the table)."""
        main = self.get(REGISTRY).find("main")
        pages = {term_url(vocabulary) for vocabulary in NAMES}
        self.assertEqual([h for h in hrefs(main) if h in pages], [])

    def test_the_content_leaves_the_notebooks_and_imports_to_the_menu(
            self) -> None:
        """Requirement: Registry pages (no links to the notebooks and
        imports above the table)."""
        main = self.get(REGISTRY).find("main")
        self.assertEqual([h for h in hrefs(main)
                          if h.startswith(("/journal/",
                                           "/collection/"))], [])

    def test_the_new_substance_link_needs_a_sign_in(self) -> None:
        anonymous = self.get(REGISTRY)
        self.assertNotIn(substance_url("new"), hrefs(anonymous))
        self.assertFalse([a for a in anonymous.find_all("a")
                          if a.text() == "Neue Substanz"])
        signed_in = self.get(REGISTRY, signed_in=True)
        link = next(a for a in signed_in.find_all("a")
                    if a.text() == "Neue Substanz")
        self.assertEqual(link.get("href"), substance_url("new"))

    def test_the_new_substance_link_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(REGISTRY, signed_in=True)
        self.assertTrue([a for a in root.find_all("a")
                         if a.text() == "New substance"])


class SearchTests(RegistryCase):

    def found(self, query: str) -> list[str]:
        header, rows = table(self.get(f"{REGISTRY}?q={query}"))
        return sorted(id_of(row) for row in rows)

    def test_the_search_field_is_labelled(self) -> None:
        search = self.get(REGISTRY).find("main").find("input", name="q")
        self.assertIn("Substanzen suchen", search.parent.text())

    def test_the_search_field_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        search = self.get(REGISTRY).find("main").find("input", name="q")
        self.assertIn("Search substances", search.parent.text())

    def test_the_controls_are_inline(self) -> None:
        form = self.get(REGISTRY).find("form", id="filters")
        self.assertEqual([s.get("name") for s in form.find_all("select")],
                         ["group", "class"])
        self.assertEqual(unframed_controls(form), [])
        self.assertEqual([filter_name(s) for s in form.find_all("select")],
                         ["Bestandsgruppe", "Stoffklasse"])

    def test_the_search_field_names_what_it_searches(self) -> None:
        search = self.get(REGISTRY).find("form", id="filters").find(
            "input", name="q")
        placeholder = search.get("placeholder")
        self.assertIn("Name", placeholder)
        self.assertIn("CAS", placeholder)
        self.assertNotIn("Schlüssel", placeholder)

    def test_the_search_placeholder_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        search = self.get(REGISTRY).find("form", id="filters").find(
            "input", name="q")
        placeholder = search.get("placeholder")
        self.assertIn("Name", placeholder)
        self.assertIn("CAS", placeholder)
        self.assertNotIn("key", placeholder.lower())

    def test_a_removed_key_is_not_searched(self) -> None:
        self.assertEqual(self.found("new-comp"), [])
        self.assertEqual(self.found("cinnamic-acid"), [])

    def test_the_name(self) -> None:
        self.assertEqual(
            self.found("acetoph"), [str(self.records["acetophenone"].pk)])

    def test_the_german_name(self) -> None:
        self.assertEqual(
            self.found("zimts"), [str(self.records["cinnamic"].pk)])

    def test_the_short_name(self) -> None:
        self.assertEqual(self.found("ZS"), [str(self.records["cinnamic"].pk)])

    def test_the_cas_number(self) -> None:
        self.assertEqual(
            self.found("140-10"), [str(self.records["cinnamic"].pk)])

    def test_case_does_not_matter(self) -> None:
        self.assertEqual(
            self.found("ACETOPH"), [str(self.records["acetophenone"].pk)])
        self.assertEqual(self.found("zs"), [str(self.records["cinnamic"].pk)])

    def test_other_fields_are_not_searched(self) -> None:
        self.assertEqual(self.found("C9H8O2"), [])
        self.assertEqual(self.found("Notiz"), [])

    def test_without_text_every_substance_is_listed(self) -> None:
        self.assertEqual(len(self.found("")), 3)

    def test_the_summary_follows_the_search_and_the_badge_does_not(
            self) -> None:
        root = self.get(f"{REGISTRY}?q=acetoph")
        self.assertRegex(
            band_part(root, "summary").find(id="substance-count").text(),
            r"(?<!\d)1(?!\d)")
        self.assertEqual(band_state(root)[REGISTRY], (3, "page"))


class SubstancePageTests(RegistryCase):

    def test_the_page_needs_no_sign_in(self) -> None:
        response = self.client.get(substance_url(self.records["cinnamic"]))
        self.assertEqual(response.status_code, 200)

    def test_the_name_is_the_heading(self) -> None:
        self.assertEqual(
            self.get(substance_url(self.records["cinnamic"]))
            .find("h1").text(),
            "(E)-Zimtsäure")
        self.assertEqual(
            self.get(substance_url(self.records["acetophenone"]))
            .find("h1").text(),
            "Acetophenone")

    def test_the_heading_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(
            self.get(substance_url(self.records["cinnamic"]))
            .find("h1").text(),
            "(E)-Cinnamic acid")

    def test_every_field_is_shown(self) -> None:
        cinnamic = self.records["cinnamic"]
        text = self.get(substance_url(cinnamic)).text()
        for shown in (str(cinnamic.pk), "(E)-Cinnamic acid",
                      "(E)-Zimtsäure", "ZS", "Endprodukte", "Carbonsäuren",
                      "C9H8O2", "OC(=O)/C=C/c1ccccc1", "140-10-3", "Notiz",
                      "CH-0012"):
            with self.subTest(shown=shown):
                self.assertIn(shown, text)
        self.assertRegex(text, r"148[,.]16")

    def test_the_inventory_group_links_to_its_filtered_substances(
            self) -> None:
        found = self.records["cinnamic"]
        root = self.get(substance_url(found))
        cell = kv(widget(root, "Verbindung"))["Bestandsgruppe"]
        link = cell.find("a")
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Endprodukte")
        self.assertEqual(link.get("href"),
                         f"/registry/?group={found.group_id}")
        _, rows = table(self.get(link.get("href")))
        self.assertEqual([row["Name"].find("a").text() for row in rows],
                         ["(E)-Zimtsäure"])

    def test_a_missing_value_shows_a_dash(self) -> None:
        text = self.get(substance_url(self.records["bare"])).text()
        # German name, short name, classes, formula, molar mass, SMILES,
        # CAS number, note and article number.
        self.assertGreaterEqual(text.count("–"), 9)

    def test_a_full_substance_shows_few_dashes(self) -> None:
        bare = self.get(substance_url(self.records["bare"])).text()
        full = self.get(substance_url(self.records["cinnamic"])).text()
        self.assertLess(full.count("–"), bare.count("–"))

    def site_links(self, substance: Any) -> list[str]:
        """The targets of the links in the content of ``substance``'s
        page that read ``In der Sammlung`` or ``In the collection``,
        or that lead under ``/compounds/``. The site's menu around the
        content is not the registry's and is left out."""
        return [a.get("href")
                for a in self.get(substance_url(substance)).find("main")
                .find_all("a")
                if a.text() in ("In der Sammlung", "In the collection")
                or a.get("href", "").startswith("/compounds/")]

    def test_no_collection_site_links_in_either_language(self) -> None:
        """Requirement: Registry pages (no link `In der Sammlung`, no
        path under `/compounds/`), in both languages."""
        for language in ("de", "en"):
            with override_settings(ORGSYNDB_LANGUAGE=language):
                for name in ("cinnamic", "acetophenone", "bare"):
                    with self.subTest(language=language, name=name):
                        self.assertEqual(
                            self.site_links(self.records[name]), [])

    def test_the_edit_link_needs_a_sign_in(self) -> None:
        cinnamic = self.records["cinnamic"]
        anonymous = self.get(substance_url(cinnamic))
        self.assertFalse([a for a in anonymous.find_all("a")
                          if a.text() == "Bearbeiten"])
        signed_in = self.get(substance_url(cinnamic), signed_in=True)
        links = [a for a in signed_in.find_all("a")
                 if a.text() == "Bearbeiten"]
        self.assertEqual([a.get("href") for a in links],
                         [substance_url(cinnamic, "edit")])

    def test_an_unknown_or_non_numeric_id_answers_404(self) -> None:
        for bad in (0, 999999, "no-such-substance", "zimt"):
            with self.subTest(bad=bad):
                self.assertEqual(
                    self.client.get(substance_url(bad)).status_code, 404)


class SectionTests(RegistryCase):
    """The widgets ``Gebinde``, ``Chargen`` and ``Aufträge``."""

    def sections(self, substance: Any) -> dict:
        root = self.get(substance_url(substance))
        return {name: widget(root, name)
                for name in ("Gebinde", "Chargen", "Aufträge")}

    def test_empty_sections_say_none(self) -> None:
        for name, held in self.sections(
                self.records["acetophenone"]).items():
            with self.subTest(section=name):
                self.assertIn("Keine", held.text())
                self.assertFalse(held.find_all("a"))

    def test_the_sections_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(substance_url(self.records["acetophenone"]))
        for name in ("Containers", "Batches", "Orders"):
            with self.subTest(section=name):
                self.assertIn("None", widget(root, name).text())

    def test_the_containers_of_its_article(self) -> None:
        cinnamic = self.records["cinnamic"]
        small = make_item(self.kl, "CH-0012", size="10", unit="umol",
                          substance=cinnamic)
        large = make_item(self.kl, "CH-0012", size="50", unit="umol",
                          substance=cinnamic)
        make_item(self.kl, "CH-0099")
        held = self.sections(cinnamic)["Gebinde"]
        self.assertEqual(
            sorted(a.get("href") for a in held.find_all("a")),
            sorted([f"/inventory/items/{item.pk}/"
                    for item in (small, large)]
                   + [f"/inventory/articles/{cinnamic.pk}/"]))
        self.assertNotIn("Keine", held.text())

    def test_the_batches_of_the_substance(self) -> None:
        """Requirement: Registry pages (`Chargen`, its batches, each
        linking to its page)."""
        from datetime import date
        cinnamic = self.records["cinnamic"]
        older = make_batch(self.kl, substance=cinnamic, number="B-1",
                           date=date(2026, 1, 1))
        newer = make_batch(self.kl, substance=cinnamic, number="B-2",
                           date=date(2026, 6, 1))
        undated = make_batch(self.kl, substance=cinnamic, number="B-3")
        make_batch(self.kl, substance=self.records["acetophenone"],
                   number="B-OTHER")
        held = self.sections(cinnamic)["Chargen"]
        self.assertEqual(
            [a.get("href") for a in held.find_all("a")],
            [f"/inventory/batches/{batch.pk}/"
             for batch in (newer, older, undated)])
        self.assertNotIn("Keine", held.text())

    def test_a_batch_is_followed_by_the_amount_in_its_open_vessels(
            self) -> None:
        from .inventory_support import has_amount
        cinnamic = self.records["cinnamic"]
        batch = make_batch(self.kl, substance=cinnamic, number="B-1")
        make_vessel(self.kl, batch, unit="g", amount="2", flask=True)
        make_vessel(self.kl, batch, unit="mg", amount="30", location="place-a")
        make_vessel(self.kl, batch, unit="mg", amount="0", location="place-b")
        held = self.sections(cinnamic)["Chargen"]
        (row,) = widget_grid(held)[1]
        text = row["Bestand"].text()
        self.assertTrue(has_amount(text, "2", "g"), text)
        self.assertTrue(has_amount(text, "30", "mg"), text)

    def test_a_batch_without_vessels_is_listed(self) -> None:
        cinnamic = self.records["cinnamic"]
        batch = make_batch(self.kl, substance=cinnamic, number="B-1")
        held = self.sections(cinnamic)["Chargen"]
        self.assertEqual([a.get("href") for a in held.find_all("a")],
                         [f"/inventory/batches/{batch.pk}/"])

    def test_the_batches_of_a_substance_without_an_article(self) -> None:
        acetophenone = self.records["acetophenone"]
        batch = make_batch(self.kl, substance=acetophenone, number="B-1")
        held = self.sections(acetophenone)["Chargen"]
        self.assertEqual([a.get("href") for a in held.find_all("a")],
                         [f"/inventory/batches/{batch.pk}/"])
        self.assertIn("Keine", self.sections(acetophenone)["Gebinde"].text())

    def test_no_bulk_lots_section_remains(self) -> None:
        root = self.get(substance_url(self.records["cinnamic"]))
        self.assertNotIn("Bulk-Lose", root.text())

    def test_the_orders(self) -> None:
        cinnamic = self.records["cinnamic"]
        order = make_order(self.kl, cinnamic)
        make_order(self.kl, self.records["acetophenone"])
        held = self.sections(cinnamic)["Aufträge"]
        self.assertEqual([a.get("href") for a in held.find_all("a")],
                         [f"/orders/{order.number}/"])


NAMES = {
    "chemical-classes": ("Stoffklassen", "Chemical classes"),
    "groups": ("Bestandsgruppen", "Inventory groups"),
    "projects": ("Projekte", "Projects"),
    "reaction-types": ("Reaktionstypen", "Reaction types"),
    "article-categories": ("Artikelkategorien", "Article categories"),
    "recipients": ("Empfänger", "Recipients"),
    "suppliers": ("Lieferanten", "Suppliers"),
    "storage-places": ("Lagerorte", "Storage places"),
}
TREES = ("chemical-classes", "groups", "projects", "storage-places")
FLAT = ("reaction-types", "article-categories", "recipients", "suppliers")
LIVE = {"HTTP_HX_REQUEST": "true"}


def compact(text: str) -> str:
    """TEXT without any white space, for comparing text whose markup
    the contract leaves open."""
    return "".join(text.split())


class Row(dict):
    """A row of a table: its cells by header, failing an assertion for a
    header the table lacks."""

    def __missing__(self, header: str) -> Any:
        raise AssertionError(
            f"the table has no column {header!r}, only {list(self)}")


def terms(root: Any) -> tuple[list[str], list[Row]]:
    """The header texts and rows of the terms' table of a vocabulary
    page."""
    header, rows = table(root.find("main"))
    return header, [Row(row) for row in rows]


def shown_column(root: Any, header: str = "Bezeichnung (DE)") -> list[str]:
    """The texts of the column HEADER of the terms' table, in order."""
    return [row[header].text() for row in terms(root)[1]]


def section_navs(root: Any) -> list[Any]:
    """The navs inside ``main`` that link a vocabulary page."""
    pages = {term_url(vocabulary) for vocabulary in NAMES}
    return [nav for nav in root.find("main").find_all("nav")
            if pages & set(hrefs(nav))]


def accessible_name(root: Any, control: Any) -> str:
    """The name a label, ``aria-label`` or wrapping label gives
    CONTROL."""
    if control.get("aria-label"):
        return control.get("aria-label")
    for label in root.find_all("label"):
        if label.get("for") and label.get("for") == control.get("id"):
            return label.text()
    wrapper = control.closest("label")
    return wrapper.text(lambda node: node is control) if wrapper else ""


def chip(root: Any, name: str) -> Any:
    """The check box NAME of the filter form of a vocabulary page; None
    when the page offers none."""
    return root.find("main").find("input", name=name)


def filter_form(root: Any) -> Any:
    """The one filter form of a vocabulary page."""
    forms = root.find("main").find_all("form", cls="lab-filters")
    assert len(forms) == 1, f"{len(forms)} forms of class lab-filters"
    return forms[0]


class SectionNavigationMixin:
    """Assertions on the section navigation of vocabulary pages."""

    def assert_section(self, root: Any, current: str,
                       counts: dict[str, int], language: int = 0) -> None:
        """Every nav of ROOT that links the vocabularies links each of
        them once, naming it and its count, and marks CURRENT alone."""
        navs = section_navs(root)
        self.assertTrue(navs, "the page holds no section navigation")
        for nav in navs:
            links = {}
            for a in nav.find_all("a"):
                links.setdefault(a.get("href"), []).append(a)
            for vocabulary, names in NAMES.items():
                path = term_url(vocabulary)
                with self.subTest(vocabulary=vocabulary, current=current):
                    self.assertEqual(len(links.get(path, [])), 1)
                    text = links[path][0].text()
                    self.assertIn(names[language], text)
                    self.assertRegex(
                        text, rf"(?<!\d){counts[vocabulary]}(?!\d)")
            self.assertEqual(
                [(a.get("href"), a.get("aria-current"))
                 for a in nav.find_all("a") if "aria-current" in a.attrs],
                [(current, "page")])


class VocabularyNavigationTests(SectionNavigationMixin, SeededCase):

    def test_the_vocabularies_share_one_navigation_section(self) -> None:
        landing = term_url("chemical-classes")
        for vocabulary in NAMES:
            path = term_url(vocabulary)
            with self.subTest(path=path):
                self.assertEqual([link.url for link in ns.sections(path)],
                                 [landing])
                ns.assert_current(self, self.client.get(path), path)

    def test_every_vocabulary_page_links_and_counts_every_vocabulary(
            self) -> None:
        """Requirement: Vocabulary pages (the section navigation)."""
        pages = {vocabulary: self.get(term_url(vocabulary))
                 for vocabulary in NAMES}
        counts = {vocabulary: len(terms(root)[1])
                  for vocabulary, root in pages.items()}
        for vocabulary, root in pages.items():
            with self.subTest(vocabulary=vocabulary):
                self.assert_section(root, term_url(vocabulary), counts)

    def test_the_links_are_named_in_english_on_an_english_site(
            self) -> None:
        counts = {vocabulary: len(terms(self.get(term_url(vocabulary)))[1])
                  for vocabulary in NAMES}
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assert_section(self.get(term_url("groups")),
                            term_url("groups"), counts, language=1)

    def test_the_page_offers_the_form_to_a_signed_in_user(self) -> None:
        self.client.force_login(self.account("klehmann"))
        for vocabulary in NAMES:
            with self.subTest(vocabulary=vocabulary):
                root = self.get(term_url(vocabulary))
                (link,) = [a for a in root.find("main").find_all("a")
                           if a.text() == "Neuer Begriff"]
                self.assertEqual(link.get("href"),
                                 term_url(vocabulary, "new"))
                self.assertIn("data-dialog", link.attrs)


class VocabularyPageTests(RegistryCase):

    def rows(self, vocabulary: str, signed_in: bool = False) -> list:
        return terms(self.get(term_url(vocabulary), signed_in))[1]

    def test_every_vocabulary_answers_without_a_sign_in(self) -> None:
        for vocabulary in NAMES:
            with self.subTest(vocabulary=vocabulary):
                self.assertEqual(
                    self.client.get(term_url(vocabulary)).status_code, 200)

    def test_the_heading_names_the_master_data_and_the_vocabulary(
            self) -> None:
        for vocabulary, (german, english) in NAMES.items():
            with self.subTest(vocabulary=vocabulary):
                self.assertEqual(
                    self.get(term_url(vocabulary)).find("h1").text(),
                    f"Stammdaten · {german}")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        for vocabulary, (german, english) in NAMES.items():
            with self.subTest(vocabulary=vocabulary, language="en"):
                self.assertEqual(
                    self.get(term_url(vocabulary)).find("h1").text(),
                    f"Master data · {english}")

    def test_the_columns_of_a_tree(self) -> None:
        for vocabulary in TREES:
            with self.subTest(vocabulary=vocabulary):
                self.client.logout()
                header, _ = terms(self.get(term_url(vocabulary)))
                self.assertEqual(header, [
                    "Bezeichnung (DE)", "Bezeichnung (EN)",
                    "Oberbegriff", "Verwendet"])
                header, _ = terms(self.get(term_url(vocabulary), True))
                self.assertEqual(header, [
                    "Bezeichnung (DE)", "Bezeichnung (EN)",
                    "Oberbegriff", "Verwendet", "Aktion"])

    def test_the_columns_of_a_flat_vocabulary(self) -> None:
        for vocabulary in FLAT:
            with self.subTest(vocabulary=vocabulary):
                self.client.logout()
                header, _ = terms(self.get(term_url(vocabulary)))
                self.assertEqual(header, [
                    "Bezeichnung (DE)", "Bezeichnung (EN)", "Verwendet"])
                header, _ = terms(self.get(term_url(vocabulary), True))
                self.assertEqual(header, [
                    "Bezeichnung (DE)", "Bezeichnung (EN)", "Verwendet",
                    "Aktion"])

    def test_the_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        header, _ = terms(self.get(term_url("groups")))
        self.assertEqual(header, ["Label (EN)", "Label (DE)", "Parent",
                                  "In use"])
        header, _ = terms(self.get(term_url("groups"), True))
        self.assertEqual(header, ["Label (EN)", "Label (DE)", "Parent",
                                  "In use", "Action"])
        header, _ = terms(self.get(term_url("reaction-types"), True))
        self.assertEqual(header, ["Label (EN)", "Label (DE)", "In use",
                                  "Action"])

    def test_the_table_is_a_main_table_without_sorting(self) -> None:
        main = self.get(term_url("groups"), True).find("main")
        found = main.find_all("table", cls="main-table")
        self.assertEqual(len(found), 1)
        grid = found[0]
        self.assertEqual(len(main.find_all("table")), 1)
        headers = grid.find("thead").find_all("th")
        self.assertTrue(headers)
        for cell in headers:
            with self.subTest(header=cell.text()):
                self.assertEqual(cell.find_all("a"), [])
                self.assertNotIn("aria-sort", cell.attrs)

    def test_terms_follow_their_parents_by_shown_label(self) -> None:
        make_group("Buffers", make_group("Reagents", make_group("Purchased")))
        root = self.get(term_url("groups"))
        self.assertEqual(shown_column(root), [
            "Selbst hergestellt", "Endprodukte", "Zwischenprodukte",
            "Zugekauft", "Ausgangsstoffe", "Reagenzien", "Buffers"])
        self.assertEqual(shown_column(root, "Bezeichnung (EN)"), [
            "Synthesised", "Final products", "Intermediates",
            "Purchased", "Starting materials", "Reagents", "Buffers"])
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = self.get(term_url("groups"))
        self.assertEqual(shown_column(en_root, "Label (EN)"), [
            "Purchased", "Reagents", "Buffers", "Starting materials",
            "Synthesised", "Final products", "Intermediates"])
        self.assertEqual(shown_column(en_root, "Label (DE)"), [
            "Zugekauft", "Reagenzien", "", "Ausgangsstoffe",
            "Selbst hergestellt", "Endprodukte", "Zwischenprodukte"])

    def test_the_classes_follow_their_parents(self) -> None:
        self.assertEqual(
            shown_column(self.get(term_url("chemical-classes"))),
            ["Carbonylverbindungen", "Carbonsäuren", "Ketone",
             "Arylketone"])

    def test_a_term_shows_its_labels_and_parent(self) -> None:
        by_label = {row["Bezeichnung (DE)"].text(): row
                    for row in self.rows("groups")}
        row = by_label["Reagenzien"]
        self.assertEqual(row["Bezeichnung (EN)"].text(), "Reagents")
        self.assertEqual(row["Oberbegriff"].text(), "Zugekauft")
        self.assertEqual(by_label["Zugekauft"]["Oberbegriff"].text(), "")

    def test_the_count_is_the_substances_naming_the_term(self) -> None:
        counts = {row["Bezeichnung (DE)"].text(): row["Verwendet"].text()
                  for row in self.rows("groups")}
        self.assertEqual(counts, {
            "Zugekauft": "0", "Reagenzien": "0", "Ausgangsstoffe": "0",
            "Selbst hergestellt": "0", "Zwischenprodukte": "2",
            "Endprodukte": "1"})

    def test_the_count_of_the_classes(self) -> None:
        carbonyl = make_class("Carbonyl compounds")
        make_substance("a", classes=[
            make_class("Carboxylic acids", carbonyl),
            make_class("Ketones", carbonyl)])
        counts = {row["Bezeichnung (DE)"].text(): row["Verwendet"].text()
                  for row in self.rows("chemical-classes")}
        self.assertEqual(counts, {
            "Carbonylverbindungen": "0", "Carbonsäuren": "2",
            "Ketone": "1", "Arylketone": "1"})

    def test_a_vocabulary_without_terms_says_so(self) -> None:
        """Scenario: Nothing found (a vocabulary with no term)."""
        for vocabulary in ("projects", "reaction-types"):
            with self.subTest(vocabulary=vocabulary):
                root = self.get(term_url(vocabulary))
                self.assertEqual(terms(root)[1], [])
                self.assertIn("Keine Begriffe.", root.find("main").text())
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertIn("No terms.",
                      self.get(term_url("projects")).find("main").text())

    def test_a_signed_in_user_edits_through_the_action_column(self) -> None:
        anonymous = self.get(term_url("groups"))
        self.assertFalse([h for h in hrefs(anonymous)
                          if h.endswith("/edit/")])
        self.assertFalse([a for a in anonymous.find_all("a")
                          if a.text() == "Neuer Begriff"])
        groups = {group.label_de or group.label: group
                  for group in Group.objects.all()}
        rows = self.rows("groups", signed_in=True)
        self.assertEqual(len(rows), len(groups))
        for row in rows:
            label = row["Bezeichnung (DE)"].text()
            with self.subTest(label=label):
                self.assertEqual(row["Bezeichnung (DE)"].find_all("a"), [])
                (link,) = row["Aktion"].find_all("a")
                self.assertEqual(link.text(), "Bearbeiten")
                self.assertEqual(
                    link.get("href"),
                    term_url("groups", groups[label], "edit"))
                self.assertIn("data-dialog", link.attrs)

    def test_the_edit_link_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        for row in self.rows("groups", signed_in=True):
            with self.subTest(label=row["Label (EN)"].text()):
                self.assertEqual(
                    [a.text() for a in row["Action"].find_all("a")],
                    ["Edit"])

    def test_the_new_term_link_needs_a_sign_in(self) -> None:
        for vocabulary in NAMES:
            with self.subTest(vocabulary=vocabulary):
                root = self.get(term_url(vocabulary), signed_in=True)
                links = [a for a in root.find_all("a")
                         if a.text() == "Neuer Begriff"]
                self.assertEqual([a.get("href") for a in links],
                                 [term_url(vocabulary, "new")])

    def test_the_new_term_link_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(term_url("groups"), signed_in=True)
        self.assertTrue([a for a in root.find_all("a")
                         if a.text() == "New term"])

    def test_no_link_back_to_the_substances(self) -> None:
        for vocabulary in NAMES:
            with self.subTest(vocabulary=vocabulary):
                main = self.get(term_url(vocabulary)).find("main")
                self.assertNotIn(REGISTRY, hrefs(main))

    def test_projects_and_reaction_types_count_procedures(self) -> None:
        """Scenario: Uses of a reaction type."""
        ReactionType.objects.create(label="Acylation")
        esterification = ReactionType.objects.create(label="Esterification")
        Project.objects.create(label="Course")
        course = Project.objects.get(label="Course")
        make_procedure("OSDB-0002", reaction_type=esterification,
                       project=course)
        make_procedure("OSDB-0003", reaction_type=esterification,
                       withdrawn=True)
        self.assertEqual(
            {row["Bezeichnung (DE)"].text(): row["Verwendet"].text()
             for row in self.rows("reaction-types")},
            {"Acylation": "0", "Esterification": "2"})
        self.assertEqual(
            {row["Bezeichnung (DE)"].text(): row["Verwendet"].text()
             for row in self.rows("projects")},
            {"Course": "1"})

    def test_any_other_vocabulary_answers_404(self) -> None:
        for name in ("substances", "inventory-groups", "Groups", "nope"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.get(f"{REGISTRY}{name}/").status_code, 404)


class VocabularyScenarioTests(SectionNavigationMixin, RegistryCase):
    """The scenarios of "Vocabulary pages" that name their records."""

    def test_columns_in_the_sites_language(self) -> None:
        """Scenario: Columns in the site's language."""
        carbonyl = make_class("Carbonyl compounds")
        esters = make_class("Esters", carbonyl, label_de="Ester")
        root = self.get(term_url("chemical-classes"), signed_in=True)
        header, rows = terms(root)
        self.assertEqual(header, ["Bezeichnung (DE)", "Bezeichnung (EN)",
                                  "Oberbegriff", "Verwendet", "Aktion"])
        row = next(r for r in rows
                   if r["Bezeichnung (DE)"].text() == "Ester")
        self.assertEqual(row["Bezeichnung (EN)"].text(), "Esters")
        self.assertEqual(row["Oberbegriff"].text(), "Carbonylverbindungen")
        self.assertEqual(row["Bezeichnung (DE)"].find_all("a"), [])
        (link,) = row["Aktion"].find_all("a")
        self.assertEqual(link.text(), "Bearbeiten")
        self.assertEqual(
            link.get("href"),
            term_url("chemical-classes", esters, "edit"))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        header, rows = terms(
            self.get(term_url("chemical-classes"), signed_in=True))
        self.assertEqual(header, ["Label (EN)", "Label (DE)", "Parent",
                                  "In use", "Action"])
        row = next(r for r in rows if r["Label (EN)"].text() == "Esters")
        self.assertEqual(row["Label (DE)"].text(), "Ester")
        self.assertEqual(row["Parent"].text(), "Carbonyl compounds")

    def test_links_to_every_vocabulary(self) -> None:
        """Scenario: Links to every vocabulary."""
        for label in ("Oxidation", "Reduction", "Coupling"):
            ReactionType.objects.create(label=label)
        counts = {vocabulary: len(terms(self.get(term_url(vocabulary)))[1])
                  for vocabulary in NAMES}
        self.assertEqual(counts["reaction-types"], 3)
        for vocabulary in ("reaction-types", "storage-places"):
            with self.subTest(vocabulary=vocabulary):
                self.assert_section(self.get(term_url(vocabulary)),
                                    term_url(vocabulary), counts)

    def test_the_count(self) -> None:
        """Scenario: The count."""
        oxidation = ReactionType.objects.create(label="Oxidation")
        ReactionType.objects.create(label="Reduction")
        ReactionType.objects.create(label="Coupling")
        make_procedure("OSDB-0002", reaction_type=oxidation)
        for query in ("", "?q=ox"):
            with self.subTest(query=query):
                root = self.get(term_url("reaction-types") + query)
                self.assertIn(
                    compact("3 Begriffe · 1 verwendet · 2 ungenutzt"),
                    compact(root.find("main").text()))
                self.assertEqual(
                    compact(chip(root, "unused").closest("label").text()),
                    compact("Nur ungenutzte (2)"))
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(term_url("reaction-types") + "?q=ox")
        self.assertIn(compact("3 terms · 1 in use · 2 unused"),
                      compact(root.find("main").text()))
        self.assertEqual(
            compact(chip(root, "unused").closest("label").text()),
            compact("Unused only (2)"))

    def test_the_count_ignores_the_filters(self) -> None:
        ReactionType.objects.create(label="Oxidation")
        ReactionType.objects.create(label="Reduction")
        root = self.get(term_url("reaction-types") + "?unused=1&q=red")
        self.assertIn(compact("2 Begriffe · 0 verwendet · 2 ungenutzt"),
                      compact(root.find("main").text()))
        self.assertEqual(len(terms(root)[1]), 1)

    def test_search_keeps_the_ancestors(self) -> None:
        """Scenario: Search keeps the ancestors."""
        make_class("Aldehydes", make_class("Carbonyl compounds"))
        root = self.get(term_url("chemical-classes") + "?q=%20ARYL%20")
        rows = terms(root)[1]
        self.assertEqual([r["Bezeichnung (DE)"].text() for r in rows],
                         ["Carbonylverbindungen", "Ketone", "Arylketone"])
        self.assertEqual(
            [("term-context" in r["Bezeichnung (DE)"].parent.classes)
             for r in rows], [True, True, False])
        self.assertEqual(field_value(root, "q"), " ARYL ")

    def test_search_finds_either_label_on_either_site(self) -> None:
        for query in ("arylketone", "aryl%20ketones"):
            with self.subTest(query=query):
                root = self.get(
                    term_url("chemical-classes") + f"?q={query}")
                self.assertEqual(
                    shown_column(root),
                    ["Carbonylverbindungen", "Ketone", "Arylketone"])
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(term_url("chemical-classes") + "?q=arylketone")
        self.assertEqual(shown_column(root, "Label (EN)"),
                         ["Carbonyl compounds", "Ketones", "Aryl ketones"])

    def test_an_empty_search_filters_nothing(self) -> None:
        every = shown_column(self.get(term_url("chemical-classes")))
        for query in ("?q=", "?q=%20%20"):
            with self.subTest(query=query):
                self.assertEqual(
                    shown_column(
                        self.get(term_url("chemical-classes") + query)),
                    every)

    def test_the_form_keeps_the_values_of_its_filters(self) -> None:
        for query, values in (
                ("", ("", "", "")),
                ("?q=ket&unused=1&top=1", ("ket", "on", "on")),
                ("?unused=yes&top=yes", ("", "", ""))):
            with self.subTest(query=query):
                root = self.get(term_url("chemical-classes") + query)
                self.assertEqual(
                    tuple(field_value(root, name) or ""
                          for name in ("q", "unused", "top")), values)

    def test_the_filters_are_named_for_a_reader(self) -> None:
        root = self.get(term_url("chemical-classes"))
        search = filter_form(root).find("input", id="filter-q")
        self.assertEqual(search.get("name"), "q")
        self.assertEqual(accessible_name(root, search), "Begriffe suchen")
        top = chip(root, "top")
        self.assertEqual(compact(top.closest("label").text()),
                         compact("Nur Oberbegriffe"))
        self.assertEqual(top.get("value"), "1")
        self.assertEqual(chip(root, "unused").get("value"), "1")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(term_url("chemical-classes"))
        search = filter_form(root).find("input", id="filter-q")
        self.assertEqual(accessible_name(root, search), "Search terms")
        self.assertEqual(
            compact(chip(root, "top").closest("label").text()),
            compact("Top-level only"))

    def test_only_the_trees_offer_top_level_terms(self) -> None:
        for vocabulary in NAMES:
            with self.subTest(vocabulary=vocabulary):
                offered = chip(self.get(term_url(vocabulary)), "top")
                self.assertEqual(offered is not None, vocabulary in TREES)

    def test_live_filters(self) -> None:
        """Scenario: Live filters."""
        cases = (
            ("chemical-classes", "?q=%20aryl%20&unused=yes&top=1",
             "?q=aryl&top=1"),
            ("reaction-types", "?unused=1&top=1", "?unused=1"),
            ("groups", "?q=%20%20", ""),
        )
        for vocabulary, query, pushed in cases:
            path = term_url(vocabulary)
            with self.subTest(path=path, query=query):
                response = self.client.get(path + query, **LIVE)
                self.assertEqual(response.status_code, 200)
                self.assertIn("hx-request", {
                    name.strip().lower()
                    for name in response["Vary"].split(",")})
                self.assertEqual(response["HX-Push-Url"], path + pushed)
                root = page(response)
                form = filter_form(root)
                self.assertEqual(form.get("method").lower(), "get")
                self.assertEqual(form.get("action"), path)
                self.assertIn("hx-get", form.attrs)
                self.assertFalse([
                    c for c in form.find_all(("button", "input"))
                    if c.get("type", "submit" if c.tag == "button" else "")
                    == "submit"])
                self.assertTrue(terms(root)[0])

    def test_a_plain_request_is_not_pushed(self) -> None:
        path = term_url("chemical-classes")
        response = self.client.get(path + "?q=aryl")
        self.assertIn("hx-request", {
            name.strip().lower() for name in response["Vary"].split(",")})
        self.assertNotIn("HX-Push-Url", response)
        form = filter_form(page(response))
        self.assertEqual(form.get("method").lower(), "get")
        self.assertEqual(form.get("action"), path)


class VocabularyFilterTests(TestCase):
    """The scenarios "Unused and top-level terms" and "Nothing found"
    on a database that holds only the records they name."""

    def setUp(self) -> None:
        carbonyl = make_class("Carbonyl compounds")
        make_class("Ketones", carbonyl)
        make_class("Ethers")
        make_substance("a", classes=[carbonyl])

    def listed(self, path: str) -> list[tuple[str, bool]]:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return [(row["Bezeichnung (DE)"].text(),
                 "term-context" in row["Bezeichnung (DE)"].parent.classes)
                for row in terms(page(response))[1]]

    def test_unused_and_top_level_terms(self) -> None:
        """Scenario: Unused and top-level terms."""
        base = term_url("chemical-classes")
        self.assertEqual(
            self.listed(base + "?unused=1"),
            [("Carbonyl compounds", True), ("Ketones", False),
             ("Ethers", False)])
        self.assertEqual(
            self.listed(base + "?top=1"),
            [("Carbonyl compounds", False), ("Ethers", False)])
        self.assertEqual(self.listed(base + "?unused=1&top=1"),
                         [("Ethers", False)])
        self.assertEqual(
            self.listed(base + "?unused=yes"),
            [("Carbonyl compounds", False), ("Ketones", False),
             ("Ethers", False)])

    def test_top_level_terms_of_a_vocabulary_without_parents(self) -> None:
        for label in ("Oxidation", "Reduction"):
            ReactionType.objects.create(label=label)
        root = page(self.client.get(term_url("reaction-types") + "?top=1"))
        self.assertEqual(shown_column(root), ["Oxidation", "Reduction"])
        self.assertIsNone(chip(root, "top"))
        self.assertNotIn("Nur Oberbegriffe", root.find("main").text())

    def test_nothing_found(self) -> None:
        """Scenario: Nothing found."""
        Project.objects.create(label="Course")
        root = page(self.client.get(term_url("projects") + "?q=zzz"))
        self.assertEqual(terms(root)[1], [])
        self.assertIn("Keine Begriffe.", root.find("main").text())
        self.assertNotIn(
            "Keine Begriffe.",
            page(self.client.get(term_url("projects"))).find("main").text())


class ArticleCategoriesPageTests(RegistryCase):

    def test_the_article_categories_page(self) -> None:
        """Scenario: The article categories' page."""
        esters = make_category("Esters")
        acids = make_category("Acids")
        make_article(self.records["cinnamic"], "CH-0012", esters)
        make_article(self.records["acetophenone"], "CH-0013", esters)
        root = self.get(term_url("article-categories"))
        header, rows = terms(root)
        self.assertEqual(header, ["Bezeichnung (DE)", "Bezeichnung (EN)",
                                  "Verwendet"])
        self.assertEqual(
            [(r["Bezeichnung (DE)"].text(), r["Bezeichnung (EN)"].text(),
              r["Verwendet"].text()) for r in rows],
            [("Acids", "Acids", "0"), ("Esters", "Esters", "2")])
        self.assertFalse([a for a in root.find_all("a")
                          if a.text() == "Neuer Begriff"])

        signed = self.get(term_url("article-categories"), signed_in=True)
        header, rows = terms(signed)
        self.assertEqual(header[-1], "Aktion")
        self.assertEqual(
            [a.get("href") for a in signed.find_all("a")
             if a.text() == "Neuer Begriff"],
            [term_url("article-categories", "new")])
        by_label = {r["Bezeichnung (DE)"].text(): r for r in rows}
        for label, category in (("Esters", esters), ("Acids", acids)):
            with self.subTest(label=label):
                row = by_label[label]
                self.assertEqual(row["Bezeichnung (DE)"].find_all("a"), [])
                self.assertEqual(
                    [(a.text(), a.get("href"))
                     for a in row["Aktion"].find_all("a")],
                    [("Bearbeiten",
                      term_url("article-categories", category, "edit"))])


class RecipientsPageTests(InventoryCase):

    def test_the_recipients_page(self) -> None:
        """Scenario: The recipients' page."""
        weber = make_recipient("Weber group", label_de="AK Weber")
        item = self.item("CH-0012", quantity=10)
        DeliveryNote.objects.create(number="LS-1", date=TODAY,
                                    recipient=weber, created_by=self.kl)
        self.open_delivery(item, 1, recipient=weber)
        header, rows = terms(page(
            self.client.get(term_url("recipients"))))
        self.assertEqual(header, ["Bezeichnung (DE)", "Bezeichnung (EN)",
                                  "Verwendet"])
        self.assertEqual(
            [(r["Bezeichnung (DE)"].text(), r["Bezeichnung (EN)"].text(),
              r["Verwendet"].text()) for r in rows],
            [("AK Weber", "Weber group", "2")])


class DemoRegistryPageTests(SeededCase):
    """The scenarios that name the demo data set."""

    def test_substance_list_and_search(self) -> None:
        """Scenario: Substance list and search."""
        cinnamic = demo_substance("(E)-Cinnamic acid")
        cid = str(cinnamic.pk)
        header, rows = table(self.get(f"{REGISTRY}?q=zimt"))
        found = {id_of(row): row for row in rows}
        self.assertIn(cid, found)
        row = found[cid]
        self.assertEqual(
            [a.get("href") for a in row["Name"].find_all("a")],
            [substance_url(cinnamic)])
        self.assertEqual(row["Name"].find("a").text(), "(E)-Zimtsäure")
        from registry.models import Substance
        for pk_str in found:
            with self.subTest(id=pk_str):
                substance = Substance.objects.get(pk=pk_str)
                self.assertIn("zimt", " ".join([
                    substance.name, substance.name_de or "",
                    substance.short_name or "", substance.cas or ""
                ]).lower())
        every = Substance.objects.count()
        self.assertGreater(every, len(found))

    def test_substance_page(self) -> None:
        """Scenario: Substance page."""
        cinnamic = demo_substance("(E)-Cinnamic acid")
        root = self.get(substance_url(cinnamic))
        self.assertEqual(root.find("h1").text(), "(E)-Zimtsäure")
        content = root.find("main")
        self.assertEqual([h for h in hrefs(content)
                          if h.startswith("/compounds/")], [])
        self.assertIn("/procedures/OSDB-0008/", hrefs(content))
        self.assertFalse([a for a in content.find_all("a") if a.text()
                          in ("In der Sammlung", "In the collection")])
        compound = widget(root, "Verbindung")
        self.assertIn(f"ID {cinnamic.pk}",
                      compound.find(cls="widget__head").text())
        self.assertEqual(kv(compound)["Artikelnr."].text(), "CH-0012")
        held = widget(root, "Gebinde")
        links = [a.get("href") for a in held.find_all("a")]
        article_href = f"/inventory/articles/{cinnamic.pk}/"
        self.assertIn(article_href, links)
        self.assertTrue(all(
            re.fullmatch(r"/inventory/items/\d+/", href)
            for href in links
            if href != article_href))
        self.assertEqual(self.client.get(substance_url(0)).status_code, 404)
        self.assertEqual(
            self.client.get(substance_url("zimt")).status_code, 404)

    def test_item_names_link_to_their_articles(self) -> None:
        header, rows = table(self.get("/inventory/end-products/"))
        for row in rows:
            link = row[header[1]].find("a")
            with self.subTest(name=row[header[1]].text()):
                self.assertIsNotNone(link)
                self.assertRegex(link.get("href"),
                                 r"/inventory/articles/\d+/\Z")


def figures(root: Any) -> list[Any]:
    """The ``figure.structure`` elements of the widget ``Verbindung``
    of a page."""
    return widget(root, "Verbindung", "Compound").find_all(
        "figure", "structure")


class StructureFigureTests(RegistryCase):
    """Requirement: Registry pages (the substance page's figure, when
    the substance has a structure image)."""

    def figure(self, substance: Any) -> Any:
        found = figures(self.get(substance_url(substance)))
        self.assertEqual(len(found), 1)
        return found[0]

    def test_the_figure_in_german(self) -> None:
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ETHANOL)
        image = self.figure(cinnamic).find_all("img")
        self.assertEqual(len(image), 1)
        self.assertEqual(
            image[0].get("src"),
            f"/registry/substances/{cinnamic.pk}/structure.svg")
        self.assertEqual(image[0].get("alt"),
                         "Strukturformel von (E)-Zimtsäure")

    def test_the_figure_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ETHANOL)
        image = self.figure(cinnamic).find("img")
        self.assertEqual(
            image.get("src"),
            f"/registry/substances/{cinnamic.pk}/structure.svg")
        self.assertEqual(image.get("alt"),
                         "Structure of (E)-Cinnamic acid")

    def test_the_alt_names_the_name_the_page_shows(self) -> None:
        acetophenone = make_substance("Acetophenone", molfile=ETHANOL)
        self.assertEqual(
            self.figure(acetophenone).find("img").get("alt"),
            "Strukturformel von Acetophenone")

    def test_no_figure_without_a_molfile(self) -> None:
        for name in ("cinnamic", "bare"):
            with self.subTest(name=name):
                self.assertEqual(
                    figures(self.get(substance_url(self.records[name]))), [])

    def test_no_figure_after_the_molfile_is_removed(self) -> None:
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ETHANOL)
        self.assertEqual(len(figures(self.get(substance_url(cinnamic)))), 1)
        make_substance("(E)-Cinnamic acid", molfile="")
        self.assertEqual(figures(self.get(substance_url(cinnamic))), [])

    def test_the_image_the_figure_names_is_served(self) -> None:
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ETHANOL)
        src = self.figure(cinnamic).find("img").get("src")
        self.assertEqual(self.client.get(src).status_code, 200)


class DemoStructureFigureTests(SeededCase):
    """Scenario: Structure on the page."""

    def test_the_demos_figure(self) -> None:
        iso = demo_substance("Isopentyl acetate")
        found = figures(self.get(substance_url(iso)))
        self.assertEqual(len(found), 1)
        images = found[0].find_all("img")
        self.assertEqual(len(images), 1)
        self.assertEqual(
            images[0].get("src"),
            f"/registry/substances/{iso.pk}/structure.svg")
        self.assertEqual(images[0].get("alt"),
                         "Strukturformel von Isopentylacetat")

    def test_a_substance_without_a_molfile_has_no_figure(self) -> None:
        new = demo_substance("New compound 7")
        self.assertEqual(figures(self.get(substance_url(new))), [])
