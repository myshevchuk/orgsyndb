"""Live lists and browser history in the inventory."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

from . import (make_article, make_category, make_order, make_substance,
               make_vessel)
from .browser_support import BrowserCase
from .inventory_support import ARTICLES, VESSELS
from .journal_support import JOURNAL, make_notebook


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


@pytest.mark.browser
class OrderSplitBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        self.page.set_viewport_size({"width": 1680, "height": 1050})
        # Without motion the view switch runs no view transition, whose
        # overlay would take a drag that starts before it ends.
        self.page.emulate_media(reduced_motion="reduce")
        make_order(self.user, substance="Probe")
        self.page.goto("/orders/")
        self.page.get_by_title("Details, Tabelle größer").click()
        self.split = self.page.locator(".split--outer")
        self.handle = self.split.locator(":scope > .split__handle").and_(
            self.page.get_by_role("separator"))
        expect(self.handle).to_be_visible()

    def share_cookies(self) -> list[tuple[str, str]]:
        return [(cookie["value"], cookie["path"])
                for cookie in self.context.cookies()
                if cookie["name"] == "order-list-share"]

    def test_dragging_the_boundary_persists_until_double_click(self) -> None:
        default = self.handle.get_attribute("aria-valuenow")
        self.assertIsNotNone(default)
        self.assertNotEqual(float(default), 50)
        self.handle.scroll_into_view_if_needed()
        split = self.split.bounding_box()
        handle = self.handle.bounding_box()
        self.assertIsNotNone(split)
        self.assertIsNotNone(handle)
        x = handle["x"] + handle["width"] / 2
        y = handle["y"] + handle["height"] / 2
        self.page.mouse.move(x, y)
        self.page.mouse.down()
        if self.handle.get_attribute("aria-orientation") == "horizontal":
            y = split["y"] + split["height"] / 2
        else:
            x = split["x"] + split["width"] / 2
        self.page.mouse.move(x, y, steps=8)
        self.page.mouse.up()
        dragged = self.handle.get_attribute("aria-valuenow")
        self.assertIsNotNone(dragged)
        self.assertLessEqual(abs(int(dragged) - 50), 2, dragged)
        self.assertEqual(self.share_cookies(), [(dragged, "/orders/")])

        self.page.reload()
        expect(self.handle).to_have_attribute("aria-valuenow", dragged)
        self.assert_table_share(int(dragged))
        self.handle.dblclick()
        expect(self.handle).to_have_attribute("aria-valuenow", default)
        self.assertEqual(self.share_cookies(), [])

        self.page.reload()
        expect(self.handle).to_have_attribute("aria-valuenow", default)

    def assert_table_share(self, share: int) -> None:
        """Assert the table pane takes about SHARE % of the two panes."""
        horizontal = (self.handle.get_attribute("aria-orientation")
                      == "horizontal")
        size = "height" if horizontal else "width"
        panes = [box[size] for box in
                 (pane.bounding_box() for pane in
                  self.split.locator(":scope > .split__pane").all())]
        self.assertEqual(len(panes), 2)
        measured = 100 * panes[0] / (panes[0] + panes[1])
        self.assertLessEqual(abs(measured - share), 3, measured)

    def test_the_handle_moves_with_the_keyboard_and_stops_at_its_limits(
            self) -> None:
        orientation = self.handle.get_attribute("aria-orientation")
        increase = "ArrowDown" if orientation == "horizontal" else "ArrowRight"
        decrease = "ArrowUp" if orientation == "horizontal" else "ArrowLeft"
        self.handle.press("Home")
        expect(self.handle).to_have_attribute("aria-valuenow", "20")
        self.handle.press(decrease)
        expect(self.handle).to_have_attribute("aria-valuenow", "20")
        self.handle.press(increase)
        expect(self.handle).to_have_attribute("aria-valuenow", "22")
        self.handle.press(decrease)
        expect(self.handle).to_have_attribute("aria-valuenow", "20")
        self.handle.press(increase)
        expect(self.handle).to_have_attribute("aria-valuenow", "22")
        self.handle.press("End")
        self.handle.press(increase)
        expect(self.handle).to_have_attribute("aria-valuenow", "80")
        self.assertEqual(self.share_cookies(), [("80", "/orders/")])


@pytest.mark.browser
class NotebookListBrowserTests(BrowserCase):

    def test_saving_a_notebook_selects_it_in_the_list(self) -> None:
        make_notebook("AE-1", self.user)
        self.page.goto(JOURNAL + "?selected=AE-1")
        dialog = self.open_form("Neues Laborjournal")
        dialog.locator('input[name="code"]').fill("CE-4")
        dialog.get_by_role("button", name="Speichern", exact=True).click()
        expect(dialog).to_be_hidden()
        row = self.page.locator('#item-rows tr[data-item="CE-4"]')
        expect(row).to_have_attribute("aria-current", "true")
        pane = self.page.locator("#item-detail")
        expect(pane).to_have_attribute("data-item", "CE-4")
        expect(pane).to_contain_text("CE-4")
        expect(self.page).to_have_url(re.compile(r"/journal/\?selected=CE-4$"))

    def test_reset_keeps_a_selection_made_in_place(self) -> None:
        """Scenario: Reset only under a filter (a selection made after
        the page loaded)."""
        make_notebook("AE-1", self.user)
        make_notebook("AE-2", self.user)
        self.page.goto(JOURNAL + "?q=AE&selected=AE-1")
        self.page.get_by_title("Details, Tabelle größer").click()
        row = self.page.locator('#item-rows tr[data-item="AE-2"]')
        row.get_by_role("cell").nth(2).click()
        expect(row).to_have_attribute("aria-current", "true")
        self.page.locator("#list-reset").get_by_role(
            "link", name="Zurücksetzen").click()
        expect(self.page).to_have_url(
            re.compile(r"/journal/\?selected=AE-2$"))
        expect(self.page.locator("#item-detail")).to_have_attribute(
            "data-item", "AE-2")
