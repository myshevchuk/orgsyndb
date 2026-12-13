"""Live filters, saved terms and the narrow-screen links of the
vocabulary pages (lab-registry: Vocabulary pages)."""

import re

import pytest
from playwright.sync_api import expect

from . import make_class, make_substance
from .browser_support import BrowserCase, save
from .registry_support import term_url

CLASSES = term_url("chemical-classes")
NARROW = {"width": 390, "height": 800}


@pytest.mark.browser
class VocabularyBrowserTests(BrowserCase):
    """Four chemical classes, two of them named by a substance: the
    Carbonyl compounds, filed above the Aldehydes and the Ketones, and
    the Alcohols."""

    def setUp(self) -> None:
        super().setUp()
        carbonyl = make_class("Carbonyl compounds")
        aldehydes = make_class("Aldehydes", carbonyl)
        make_class("Ketones", carbonyl)
        make_class("Alcohols")
        make_substance("Formaldehyde", classes=[carbonyl])
        make_substance("Benzaldehyde", classes=[aldehydes])
        self.page.goto(CLASSES)
        self.mark_document()
        self.rows = self.page.locator("table.main-table tbody tr")
        self.search = self.page.locator("#filter-q")
        self.unused = self.page.locator("form.lab-filters").get_by_role(
            "checkbox", name=re.compile("^Nur ungenutzte"))
        self.empty = self.page.get_by_text("Keine Begriffe.")

    def test_typing_then_ticking_updates_the_list_in_place(self) -> None:
        """Live lists: the search and a filter chip narrow the terms,
        and the ancestor of a match shows as context."""
        expect(self.rows).to_have_count(4)
        self.search.fill("ald")
        expect(self.rows).to_have_count(2)
        expect(self.rows.nth(0)).to_contain_text("Carbonyl compounds")
        expect(self.rows.nth(0)).to_have_class(re.compile("term-context"))
        expect(self.rows.nth(1)).to_contain_text("Aldehydes")
        expect(self.rows.nth(1)).not_to_have_class(
            re.compile("term-context"))
        expect(self.page).to_have_url(re.compile(r"[?&]q=ald\b"))

        self.unused.check()
        expect(self.rows).to_have_count(0)
        expect(self.empty).to_be_visible()
        expect(self.page).to_have_url(re.compile(r"[?&]unused=1\b"))
        expect(self.page).to_have_url(re.compile(r"[?&]q=ald\b"))

        self.unused.uncheck()
        expect(self.rows).to_have_count(2)
        expect(self.empty).to_be_hidden()
        self.assert_same_document()

    def test_a_search_that_finds_nothing_and_then_one_that_does(
            self) -> None:
        """Live lists: an empty result turns into a list again."""
        self.search.fill("zzz")
        expect(self.rows).to_have_count(0)
        expect(self.empty).to_be_visible()
        self.search.fill("ket")
        expect(self.rows).to_have_count(2)
        expect(self.rows.nth(1)).to_contain_text("Ketones")
        expect(self.empty).to_be_hidden()
        expect(self.page).to_have_url(re.compile(r"[?&]q=ket\b"))
        self.assert_same_document()

    def test_back_restores_the_filters(self) -> None:
        """Live lists: Back returns to the filters of the earlier
        address."""
        self.search.fill("ald")
        expect(self.rows).to_have_count(2)
        self.unused.check()
        expect(self.rows).to_have_count(0)
        expect(self.page).to_have_url(re.compile(r"[?&]unused=1\b"))

        self.page.go_back()
        expect(self.search).to_have_value("ald")
        expect(self.unused).not_to_be_checked()
        expect(self.rows).to_have_count(2)
        expect(self.page).not_to_have_url(re.compile(r"unused="))

        self.page.go_back()
        expect(self.search).to_have_value("")
        expect(self.rows).to_have_count(4)

    def test_a_saved_term_updates_counts_and_rows_with_filters_in_force(
            self) -> None:
        """Form dialogs: a term saved in the dialog shows in the
        summary, the unused count, the links' counts and the rows,
        which keep the filters."""
        self.page.goto(f"{CLASSES}?unused=1")
        self.mark_document()
        expect(self.rows).to_have_count(3)
        main = self.page.locator("main")
        expect(main).to_contain_text("4 Begriffe")
        expect(main).to_contain_text("2 ungenutzt")

        self.page.get_by_role("link", name="Neuer Begriff",
                              exact=True).click()
        dialog = self.page.locator("#lab-dialog")
        expect(dialog).to_be_visible()
        dialog.locator("#id_label").fill("Ketals")
        save(dialog).click()
        expect(dialog).to_be_hidden()

        expect(main).to_contain_text("5 Begriffe")
        expect(main).to_contain_text("3 ungenutzt")
        expect(self.rows).to_have_count(4)
        expect(self.rows.filter(has_text="Ketals")).to_have_count(1)
        expect(self.page.get_by_role(
            "checkbox", name="Nur ungenutzte (3)")).to_be_checked()
        rail = self.page.get_by_role("navigation", name="Stammdaten",
                                     exact=True)
        expect(rail.get_by_role("link", name=re.compile("Stoffklassen"))
               ).to_contain_text("5")
        expect(self.page).to_have_url(re.compile(r"[?&]unused=1\b"))
        self.assert_same_document()

    def test_the_narrow_screen_discloses_the_vocabulary_links(self) -> None:
        """Navigation: at a narrow width a disclosure opens onto the
        links of the vocabularies, which load their pages."""
        self.page.set_viewport_size(NARROW)
        self.page.goto(CLASSES)
        section = self.page.get_by_role("navigation", name="Stammdaten",
                                        exact=True)
        disclosure = section.locator("details")
        expect(disclosure).to_be_visible()
        reactions = section.get_by_role("link",
                                        name=re.compile("Reaktionstypen"))
        expect(reactions).to_be_hidden()

        disclosure.locator("summary").click()
        expect(reactions).to_be_visible()
        current = section.get_by_role("link",
                                      name=re.compile("Stoffklassen"))
        expect(current).to_have_attribute("aria-current", "page")

        reactions.click()
        expect(self.page).to_have_url(re.compile(
            re.escape(term_url("reaction-types")) + r"$"))
        expect(self.page.get_by_role(
            "heading", level=1, name=re.compile("Reaktionstypen"))
        ).to_be_visible()
