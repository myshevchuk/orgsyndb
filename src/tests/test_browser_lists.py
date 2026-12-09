"""Live lists and browser history in the inventory."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

from . import make_article, make_category, make_substance, make_vessel
from .browser_support import BrowserCase
from .inventory_support import ARTICLES, VESSELS


@pytest.mark.browser
class ArticleListBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        self.category = make_category(label_de="Ester")
        self.zimt = make_substance("Zimtsäure")
        self.aceton = make_substance("Aceton")
        make_article(self.zimt, "CH-0001", self.category, self.user)
        make_article(self.aceton, "CH-0002", user=self.user)
        make_article(make_substance("Probe"), user=self.user)
        self.page.goto(ARTICLES)
        self.page.get_by_title("Details, Tabelle größer").click()
        expect(self.page.locator("#item-detail")).to_be_visible()
        self.mark_document()
        self.rows = self.page.locator("#item-rows").get_by_role("row")

    def test_sort_by_name(self) -> None:
        """Live lists and Main lists: sorting updates rows in place."""
        expect(self.rows.nth(0)).to_contain_text("Zimtsäure")
        name = self.page.get_by_role("columnheader", name="Name")
        name.get_by_role("link").click()
        expect(self.rows.nth(0)).to_contain_text("Aceton")
        expect(self.rows.nth(1)).to_contain_text("Probe")
        expect(self.rows.nth(2)).to_contain_text("Zimtsäure")
        expect(name).to_have_attribute("aria-sort", "ascending")
        expect(self.page).to_have_url(re.compile(r"[?&]sort=name\b"))
        self.assert_same_document()

    def test_select_row(self) -> None:
        """Main lists: row selection changes the pane and address."""
        row = self.rows.filter(has_text="Aceton")
        row.get_by_role("cell", name="CH-0002", exact=True).click()
        pane = self.page.locator("#item-detail")
        expect(pane.get_by_role("heading", name=re.compile("Aceton"))
               ).to_be_visible()
        expect(row).to_have_attribute("aria-current", "true")
        expect(self.page.locator("#item-rows [aria-current=true]")
               ).to_have_count(1)
        expect(self.page).to_have_url(
            re.compile(rf"[?&]selected={self.aceton.pk}\b"))
        self.assert_same_document()

    def test_category_filter_and_back(self) -> None:
        """Live lists: Kategorie filters in place; Back restores it."""
        category = self.page.locator("#filter-category")
        category.select_option(label="Ester")
        expect(self.rows).to_have_count(1)
        expect(self.rows).to_contain_text("Zimtsäure")
        expect(self.page).to_have_url(
            re.compile(rf"[?&]category={self.category.pk}\b"))
        self.assert_same_document()
        self.page.go_back()
        expect(category).to_have_value("")
        expect(self.rows).to_have_count(3)
        self.assertNotIn("category", parse_qs(urlsplit(self.page.url).query))

    def test_unnumbered_filter(self) -> None:
        """Article list: Ohne Artikelnr. filters and updates the count."""
        self.page.get_by_role("checkbox", name="Ohne Artikelnr.").check()
        expect(self.rows).to_have_count(1)
        expect(self.rows).to_contain_text("Probe")
        expect(self.page.locator("#article-count")).to_have_text("1 Artikel")
        expect(self.page).to_have_url(re.compile(r"[?&]unnumbered=1\b"))
        self.assert_same_document()

    def test_search(self) -> None:
        """Live lists: typing a search updates the list in place."""
        self.page.locator("#filters").get_by_label("Suche").fill("zimt")
        expect(self.rows).to_have_count(1)
        expect(self.rows).to_contain_text("Zimtsäure")
        expect(self.page).to_have_url(re.compile(r"[?&]q=zimt\b"))
        self.assert_same_document()


@pytest.mark.browser
class VesselListBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        make_vessel(self.user, number="KL1001", flask=True)
        make_vessel(self.user, number="KL1002")
        make_vessel(self.user, number="KL1003", amount="0")
        make_vessel(self.user, source="bought", supplier_batch="EXT-1")
        self.page.goto(VESSELS)
        self.mark_document()
        self.rows = self.page.locator("#item-rows").get_by_role("row")

    def test_kind_filter(self) -> None:
        """Live inventory lists: the vessel kind narrows the rows."""
        kind = self.page.locator("#filters select[name=kind]")
        kind.select_option("commercial")
        expect(self.rows).to_have_count(1)
        expect(self.rows).to_contain_text("EXT-1")
        self.assert_same_document()

    def test_flask_filter(self) -> None:
        """Live inventory lists: Nur Kolben narrows the vessel rows."""
        self.page.get_by_role("checkbox", name="Nur Kolben").check()
        expect(self.rows).to_have_count(1)
        expect(self.rows).to_contain_text("KL1001")
        self.assert_same_document()

    def test_include_used_up_vessels(self) -> None:
        """Vessel list: the used-up checkbox adds exhausted vessels."""
        expect(self.rows).to_have_count(3)
        self.page.get_by_role("checkbox", name="Auch aufgebrauchte").check()
        expect(self.rows).to_have_count(4)
        expect(self.rows.filter(has_text="KL1003")).to_contain_text(
            "aufgebraucht")
        self.assert_same_document()
