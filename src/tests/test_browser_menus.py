"""Keyboard and live-update behavior of the lab's action menus."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Route, expect

from . import make_item, make_vessel
from .browser_support import BrowserCase
from .inventory_support import LIST


@pytest.mark.browser
class ActionMenuBrowserTests(BrowserCase):

    def test_enter_opens_pane_actions_and_escape_returns_focus(self) -> None:
        vessel = make_vessel(self.user)
        self.page.emulate_media(reduced_motion="reduce")
        self.page.goto(f"/inventory/vessels/?selected={vessel.pk}")
        self.page.get_by_title("Details, Tabelle größer").click()
        pane = self.page.locator("#item-detail")
        button = pane.get_by_role("button", name="Aktionen", exact=True)
        menu = pane.get_by_role("menu", name="Aktionen")
        items = menu.get_by_role("menuitem")
        button.press("Enter")
        expect(menu).to_be_visible()
        expect(items).to_have_count(3)
        expect(items.first).to_be_focused(timeout=3000)
        expect(button).to_have_attribute("aria-expanded", "true")
        self.page.keyboard.press("ArrowUp")
        expect(items.last).to_be_focused()
        self.page.keyboard.press("Home")
        expect(items.first).to_be_focused()

        self.page.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(button).to_be_focused()
        expect(button).to_have_attribute("aria-expanded", "false")

    def test_stock_menu_moves_and_wraps_focus(self) -> None:
        make_item(self.user)
        self.page.goto(LIST)
        button = self.page.get_by_role(
            "button", name=re.compile(r"^Bestandsstatus\b"))
        button.press("ArrowDown")
        menu = self.page.get_by_role("menu", name="Bestandsstatus")
        expect(menu).to_be_visible(timeout=3000)
        items = menu.locator("a, button")
        expect(items.nth(1)).to_be_visible()
        expect(items.first).to_be_focused()

        for key, item in (
                ("ArrowUp", items.last), ("ArrowDown", items.first),
                ("ArrowDown", items.nth(1)), ("ArrowUp", items.first),
                ("End", items.last), ("Home", items.first)):
            with self.subTest(key=key):
                self.page.keyboard.press(key)
                expect(item).to_be_focused(timeout=3000)

    def test_tab_leaves_stock_menu_from_its_button(self) -> None:
        make_item(self.user)
        button = self.page.get_by_role(
            "button", name=re.compile(r"^Bestandsstatus\b"))
        menu = self.page.locator("#stock-menu")

        for key in ("Tab", "Shift+Tab"):
            with self.subTest(key=key):
                self.page.goto(LIST)
                button.press(key)
                next_focus = self.page.locator(":focus").element_handle()
                button.press("Space")
                expect(menu).to_be_visible()
                expect(menu.locator("a").first).to_be_focused()
                self.page.keyboard.press(key)
                expect(menu).to_be_hidden(timeout=3000)
                self.assertTrue(next_focus.evaluate(
                    "element => document.activeElement === element"))
                expect(button).to_have_attribute("aria-expanded", "false")

    def test_stock_menu_stays_open_and_expanded_after_search(self) -> None:
        make_item(self.user, "CH-0001", name="Zimtsäure")
        make_item(self.user, "CH-0002", name="Aceton")
        self.page.goto(LIST)
        self.mark_document()
        rows = self.page.locator("#item-rows tr[data-item]")
        expect(rows).to_have_count(2)
        button = self.page.get_by_role(
            "button", name=re.compile(r"^Bestandsstatus\b"))
        menu = self.page.locator("#stock-menu")
        held: list[Route] = []
        search_url = re.compile(r"/inventory/end-products/\?.*\bq=zimt\b")

        def hold(route: Route) -> None:
            held.append(route)

        self.page.route(search_url, hold)
        with self.page.expect_request(search_url):
            self.page.locator("#filter-q").fill("zimt")
        button.click()
        expect(menu).to_be_visible()
        with self.subTest(update="before search response"):
            expect(menu.locator("a").first).to_be_focused(timeout=3000)
            expect(button).to_have_attribute("aria-expanded", "true")
        with self.page.expect_response(search_url) as response:
            held[0].continue_()
        self.assertEqual(response.value.status, 200)
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text("Zimtsäure")
        expect(button).to_contain_text("(1)")
        expect(menu).to_be_visible()
        expect(button).to_have_attribute("aria-expanded", "true",
                                         timeout=3000)
        self.assertEqual(parse_qs(urlsplit(self.page.url).query)["q"],
                         ["zimt"])
        self.assert_same_document()
