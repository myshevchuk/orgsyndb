"""Tests of the registry's pages (lab-registry: Registry pages)."""

import re
from typing import Any

from django.test import override_settings

from vocabulary.models import Group, Project, ReactionType

from . import (demo_substance, make_batch, make_class, make_group, make_item,
               make_order, make_substance, make_vessel, table)
from . import navigation_support as ns
from .collection_support import make_procedure
from .demo_support import SeededCase
from .main_lists_support import (band_part, band_state,
                                 filter_name, unframed_controls)
from .registry_support import (REGISTRY, VOCABULARIES, RegistryCase,
                               substance_url, term_url)
from .structure_support import ETHANOL
from .widget_support import kv, widget, widget_grid

COLUMNS_DE = ["Name", "Kurzname", "Bestandsgruppe", "Stoffklassen",
              "Summenformel", "Molmasse"]
COLUMNS_EN = ["Name", "Short name", "Inventory group", "Chemical classes",
              "Formula", "Molar mass"]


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
        self.assertEqual(row["Name"].text(), "(E)-Zimtsäure")
        self.assertEqual(row["Kurzname"].text(), "ZS")
        self.assertIn("Endprodukte", row["Bestandsgruppe"].text())
        self.assertIn("Carbonsäuren", row["Stoffklassen"].text())
        self.assertEqual(row["Summenformel"].text(), "C9H8O2")
        self.assertRegex(row["Molmasse"].text(), r"148[,.]16")
        self.assertNotIn("Schlüssel", row)
        self.assertNotIn("Artikelnr.", row)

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
        pages = {term_url(vocabulary) for vocabulary in VOCABULARIES}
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


class VocabularyBandTests(SeededCase):

    VOCABULARY_NAMES = (*VOCABULARIES, "article-categories", "recipients",
                        "suppliers", "storage-places")

    def test_the_vocabularies_share_one_navigation_section(self) -> None:
        landing = term_url("chemical-classes")
        for vocabulary in self.VOCABULARY_NAMES:
            path = term_url(vocabulary)
            with self.subTest(path=path):
                self.assertEqual([link.url for link in ns.sections(path)],
                                 [landing])
                ns.assert_current(self, self.client.get(path), path)

    def test_each_vocabulary_band_links_and_counts_every_vocabulary(
            self) -> None:
        pages = {term_url(vocab): self.get(term_url(vocab))
                 for vocab in self.VOCABULARY_NAMES}
        counts = {path: len(table(root)[1]) if root.find("table") else 0
                  for path, root in pages.items()}
        for path, root in pages.items():
            with self.subTest(path=path):
                self.assertEqual(band_state(root), {
                    href: (count, "page" if href == path else None)
                    for href, count in counts.items()
                })

    def test_the_band_offers_the_form_to_a_signed_in_user(self) -> None:
        self.client.force_login(self.account("klehmann"))
        for vocabulary in self.VOCABULARY_NAMES:
            with self.subTest(vocabulary=vocabulary):
                root = self.get(term_url(vocabulary))
                actions = band_part(root, "actions")
                link = actions.find("a", href=term_url(vocabulary, "new"))
                self.assertIsNotNone(link)
                self.assertEqual(link.text(), "Neuer Begriff")
                self.assertIn("data-dialog", link.attrs)


class VocabularyPageTests(RegistryCase):

    def rows(self, vocabulary: str, signed_in: bool = False) -> list:
        root = self.get(term_url(vocabulary), signed_in)
        return table(root)[1] if root.find("table") else []

    def test_every_vocabulary_answers_without_a_sign_in(self) -> None:
        for vocabulary in VOCABULARIES:
            with self.subTest(vocabulary=vocabulary):
                self.assertEqual(
                    self.client.get(term_url(vocabulary)).status_code, 200)

    def test_the_heading_is_the_vocabulary(self) -> None:
        for vocabulary, (german, english) in VOCABULARIES.items():
            with self.subTest(vocabulary=vocabulary):
                self.assertEqual(
                    self.get(term_url(vocabulary)).find("h1").text(),
                    german)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        for vocabulary, (german, english) in VOCABULARIES.items():
            with self.subTest(vocabulary=vocabulary, language="en"):
                self.assertEqual(
                    self.get(term_url(vocabulary)).find("h1").text(),
                    english)

    def test_the_columns_of_a_tree(self) -> None:
        for vocabulary in ("chemical-classes", "groups", "projects"):
            with self.subTest(vocabulary=vocabulary):
                header, _ = table(self.get(term_url(vocabulary)))
                self.assertEqual(header, [
                    "Bezeichnung", "Bezeichnung deutsch",
                    "Oberbegriff", "Verwendet"])

    def test_the_columns_of_the_reaction_types(self) -> None:
        header, _ = table(self.get(term_url("reaction-types")))
        self.assertEqual(header, ["Bezeichnung", "Bezeichnung deutsch",
                                  "Verwendet"])

    def test_the_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        header, _ = table(self.get(term_url("groups")))
        self.assertEqual(header, ["Label", "German label", "Parent",
                                  "In use"])
        header, _ = table(self.get(term_url("reaction-types")))
        self.assertEqual(header, ["Label", "German label", "In use"])

    def test_terms_follow_their_parents_by_shown_label(self) -> None:
        make_group("Buffers", make_group("Reagents", make_group("Purchased")))
        labels = [row["Bezeichnung"].text() for row in self.rows("groups")]
        self.assertEqual(labels, [
            "Synthesised", "Final products", "Intermediates",
            "Purchased", "Starting materials", "Reagents", "Buffers"])
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_labels = [row["Label"].text() for row in self.rows("groups")]
        self.assertEqual(en_labels, [
            "Purchased", "Reagents", "Buffers", "Starting materials",
            "Synthesised", "Final products", "Intermediates"])

    def test_the_classes_follow_their_parents(self) -> None:
        labels = [row["Bezeichnung"].text()
                  for row in self.rows("chemical-classes")]
        self.assertEqual(labels, ["Carbonyl compounds", "Carboxylic acids",
                                  "Ketones", "Aryl ketones"])

    def test_a_term_shows_its_labels_and_parent(self) -> None:
        row = next(r for r in self.rows("groups")
                   if r["Bezeichnung"].text() == "Reagents")
        self.assertEqual(row["Bezeichnung"].text(), "Reagents")
        self.assertEqual(row["Bezeichnung deutsch"].text(), "Reagenzien")
        self.assertEqual(row["Oberbegriff"].text(), "Zugekauft")
        top = next(r for r in self.rows("groups")
                   if r["Bezeichnung"].text() == "Purchased")
        self.assertNotIn("Purchased", top["Oberbegriff"].text())
        self.assertNotIn("Zugekauft", top["Oberbegriff"].text())

    def test_the_count_is_the_substances_naming_the_term(self) -> None:
        counts = {row["Bezeichnung"].text(): row["Verwendet"].text()
                  for row in self.rows("groups")}
        self.assertEqual(counts, {
            "Purchased": "0", "Reagents": "0", "Starting materials": "0",
            "Synthesised": "0", "Intermediates": "2",
            "Final products": "1"})

    def test_the_count_of_the_classes(self) -> None:
        carbonyl = make_class("Carbonyl compounds")
        make_substance("a", classes=[
            make_class("Carboxylic acids", carbonyl),
            make_class("Ketones", carbonyl)])
        counts = {row["Bezeichnung"].text(): row["Verwendet"].text()
                  for row in self.rows("chemical-classes")}
        self.assertEqual(counts, {
            "Carbonyl compounds": "0", "Carboxylic acids": "2",
            "Ketones": "1", "Aryl ketones": "1"})

    def test_a_vocabulary_without_terms_lists_none(self) -> None:
        self.assertEqual(self.rows("projects"), [])
        self.assertEqual(self.rows("reaction-types"), [])

    def test_labels_link_to_the_forms_for_a_signed_in_user(self) -> None:
        anonymous = self.get(term_url("groups"))
        self.assertFalse([h for h in hrefs(anonymous)
                          if h.endswith("/edit/")])
        self.assertFalse([a for a in anonymous.find_all("a")
                          if a.text() == "Neuer Begriff"])
        for row in self.rows("groups", signed_in=True):
            label = row["Bezeichnung"].text()
            group = Group.objects.get(label=label)
            with self.subTest(label=label):
                self.assertEqual(
                    [a.get("href") for a in row["Bezeichnung"].find_all("a")],
                    [term_url("groups", group, "edit")])

    def test_the_new_term_link_needs_a_sign_in(self) -> None:
        for vocabulary in VOCABULARIES:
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
        for vocabulary in VOCABULARIES:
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
            {row["Bezeichnung"].text(): row["Verwendet"].text()
             for row in self.rows("reaction-types")},
            {"Acylation": "0", "Esterification": "2"})
        self.assertEqual(
            {row["Bezeichnung"].text(): row["Verwendet"].text()
             for row in self.rows("projects")},
            {"Course": "1"})

    def test_any_other_vocabulary_answers_404(self) -> None:
        for name in ("substances", "inventory-groups", "Groups", "nope"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.get(f"{REGISTRY}{name}/").status_code, 404)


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
        self.assertEqual(row["Name"].text(), "(E)-Zimtsäure")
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
        compound = kv(widget(root, "Verbindung"))
        self.assertEqual(compound["ID"].text(), str(cinnamic.pk))
        self.assertEqual(compound["Artikelnr."].text(), "CH-0012")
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
