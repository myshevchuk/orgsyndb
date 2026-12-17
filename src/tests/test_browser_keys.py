"""Keyboard navigation of the lab's main lists."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from journal.models import Notebook
from playwright.sync_api import expect

from . import make_item, make_vessel
from .browser_support import BrowserCase
from .inventory_support import LIST, item_url, vessel_url


@pytest.mark.browser
class MainListKeysTests(BrowserCase):

    def open_notebooks(self) -> None:
        for code in ("AE-1", "AE-2", "CE-1"):
            Notebook.objects.create(code=code, user=self.user)
        self.page.goto("/journal/?selected=AE-2")
        self.mark_document()

    def test_tab_reaches_the_selected_row_then_the_last_focused_row(
            self) -> None:
        self.open_notebooks()
        rows = self.page.locator("#item-rows tr[data-item]")
        tab_stop = rows.and_(self.page.locator('[tabindex="0"]'))
        first, middle, last = (rows.nth(index) for index in range(3))
        expect(tab_stop).to_have_attribute("data-item", "AE-2")

        first.get_by_role("link", name="AE-1", exact=True).focus()
        self.page.keyboard.press("Tab")
        expect(middle).to_be_focused()

        self.page.keyboard.press("ArrowDown")
        expect(last).to_be_focused()
        expect(last).to_have_attribute("aria-current", "true")
        expect(tab_stop).to_have_attribute("data-item", "CE-1")
        self.page.keyboard.press("Tab")
        expect(last.get_by_role("link", name="CE-1")).to_be_focused()
        self.page.keyboard.press("Shift+Tab")
        expect(last).to_be_focused()

    def test_navigation_keys_focus_and_select_then_enter_opens_the_page(
            self) -> None:
        self.open_notebooks()
        rows = self.page.locator("#item-rows tr[data-item]")
        rows.nth(1).focus()
        for key, code in (
                ("End", "CE-1"), ("Home", "AE-1"), ("ArrowUp", "AE-1"),
                ("ArrowDown", "AE-2"), ("ArrowUp", "AE-1")):
            with self.subTest(key=key, notebook=code):
                self.page.keyboard.press(key)
                row = rows.and_(self.page.locator(f'[data-item="{code}"]'))
                expect(row).to_be_focused(timeout=3000)
                expect(row).to_have_attribute("aria-current", "true")
                expect(rows.and_(self.page.locator('[tabindex="0"]'))
                       ).to_have_attribute("data-item", code)
                expect(self.page.locator("#item-detail")).to_have_attribute(
                    "data-item", code)
                self.assertEqual(
                    parse_qs(urlsplit(self.page.url).query)["selected"],
                    [code])
        self.assert_same_document()
        self.page.keyboard.press("Enter")
        expect(self.page).to_have_url(
            self.live_server_url + "/journal/AE-1/", timeout=3000)

    def test_a_key_at_the_end_retries_details_that_failed(self) -> None:
        self.open_notebooks()
        rows = self.page.locator("#item-rows tr[data-item]")
        last = rows.and_(self.page.locator('[data-item="CE-1"]'))
        pane = self.page.locator("#item-detail")
        self.page.route("**/journal/CE-1/detail/**",
                        lambda route: route.fulfill(status=500, body=""))
        rows.nth(1).focus()
        with self.page.expect_response("**/journal/CE-1/detail/**"):
            self.page.keyboard.press("End")
        expect(last).to_be_focused()
        expect(pane).to_have_attribute("data-item", "AE-2")
        # The focus moved; the selection and the address did not, and the
        # tab stop is the row the user is on, not the selected one.
        selected = rows.and_(self.page.locator('[aria-current="true"]'))
        expect(selected).to_have_attribute("data-item", "AE-2")
        self.assertEqual(
            parse_qs(urlsplit(self.page.url).query)["selected"], ["AE-2"])
        tab_stop = rows.and_(self.page.locator('[tabindex="0"]'))
        expect(tab_stop).to_have_attribute("data-item", "CE-1")
        self.page.unroute("**/journal/CE-1/detail/**")
        self.page.keyboard.press("End")
        expect(pane).to_have_attribute("data-item", "CE-1", timeout=3000)
        expect(last).to_have_attribute("aria-current", "true")

    def test_enter_on_an_unnumbered_item_row_opens_the_item(self) -> None:
        item = make_item(self.user, None, name="Neuverbindung 9")
        self.page.goto(LIST)
        row = self.page.locator(f'#item-rows tr[data-item="{item.pk}"]')
        expect(row.get_by_role("link").first).to_have_attribute(
            "href", f"/inventory/articles/{item.article_id}/")
        row.press("Enter")
        expect(self.page).to_have_url(
            self.live_server_url + item_url(item), timeout=3000)

    def test_enter_on_a_bulk_row_opens_the_vessel(self) -> None:
        make_item(self.user, "CH-0001")
        vessel = make_vessel(self.user, article="CH-0001")
        self.page.goto(LIST + "bulk/")
        row = self.page.locator(f'#item-rows tr[data-item="{vessel.pk}"]')
        expect(row.get_by_role("link").first).to_have_attribute(
            "href", f"/inventory/articles/{vessel.batch.substance_id}/")
        row.press("Enter")
        expect(self.page).to_have_url(
            self.live_server_url + vessel_url(vessel), timeout=3000)

    def test_enter_on_a_row_link_follows_the_link(self) -> None:
        item = make_item(self.user, None, name="Neuverbindung 9")
        self.page.goto(LIST)
        row = self.page.locator(f'#item-rows tr[data-item="{item.pk}"]')
        row.get_by_role("link", name="Neuverbindung 9", exact=True).press(
            "Enter")
        expect(self.page).to_have_url(re.compile(
            rf"/inventory/articles/{item.article_id}/(?:\?.*)?$"))
