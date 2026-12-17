"""Delivering items ticked across live list updates."""

import re
from typing import Any

import pytest
from playwright.sync_api import Locator, expect

from . import make_category, make_item
from .browser_support import BrowserCase
from .inventory_support import LIST


@pytest.mark.browser
class DeliverySelectionTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        self.ester = make_category(label_de="Ester")
        self.ketone = make_category("Ketones", label_de="Ketone")
        self.first = self.item(1, category=self.ester)
        self.second = self.item(2, category=self.ketone)
        self.third = self.item(3, category=self.ketone)

    def item(self, number: int, **fields: Any) -> Any:
        return make_item(self.user, f"CH-{number:04}", **fields)

    def open_list(self) -> None:
        self.page.goto(LIST)
        self.mark_document()
        self.body = self.page.locator("#item-rows")
        self.button = self.page.get_by_role(
            "button", name=re.compile(r"^Auswahl abgeben(?: \(\d+\))?$"))

    def box(self, item: Any) -> Locator:
        return self.body.locator(f'tr[data-item="{item.pk}"]').get_by_role(
            "checkbox")

    def test_the_action_counts_ticks_and_disables_at_zero(self) -> None:
        self.open_list()
        expect(self.button).to_have_text("Auswahl abgeben")
        expect(self.button).to_have_js_property("disabled", True)
        expect(self.button).to_have_attribute("aria-disabled", "true")
        for item in (self.first, self.second, self.third):
            self.box(item).check()
        expect(self.button).to_have_text("Auswahl abgeben (3)")
        expect(self.button).to_be_enabled()
        self.box(self.second).uncheck()
        expect(self.button).to_have_text("Auswahl abgeben (2)")
        self.box(self.first).uncheck()
        self.box(self.third).uncheck()
        expect(self.button).to_have_text("Auswahl abgeben")
        expect(self.button).to_be_disabled()

    def test_the_form_receives_visible_and_hidden_ticks(self) -> None:
        self.open_list()
        self.box(self.first).check()
        self.page.locator("#filter-category").select_option(
            str(self.ketone.pk))
        expect(self.box(self.first)).to_have_count(0)
        self.assert_same_document()
        self.box(self.second).check()
        header = self.page.get_by_role("columnheader", name="Name", exact=True)
        header.get_by_role("link").click()
        expect(self.page).to_have_url(re.compile(r"[?&]sort=name\b"))
        expect(self.box(self.second)).to_be_checked()
        text = self.button.inner_text()
        self.button.click()
        dialog = self.page.get_by_role("dialog", name="Abgabe buchen")
        expect(dialog).to_be_visible()
        items = dialog.locator('tbody select[name^="item_"]')
        selected = items.evaluate_all(
            "(selects) => selects.map(select => select.value).filter(Boolean)")
        self.assertCountEqual(selected,
                              [str(self.first.pk), str(self.second.pk)])
        self.assertEqual(text, "Auswahl abgeben (2)")

    def test_both_reset_links_restore_hidden_ticks(self) -> None:
        self.open_list()
        self.box(self.first).check()
        for label in ("Filter zurücksetzen", "Zurücksetzen"):
            with self.subTest(link=label):
                self.page.locator("#filters input[name=q]").fill("zzzz")
                expect(self.box(self.first)).to_have_count(0)
                self.page.get_by_role("link", name=label, exact=True).click()
                expect(self.box(self.first)).to_be_checked()
                expect(self.button).to_have_text("Auswahl abgeben (1)")
                self.assert_same_document()

    def test_only_fifty_items_can_be_ticked(self) -> None:
        items = [self.first, self.second, self.third]
        items.extend(self.item(number) for number in range(4, 52))
        self.open_list()
        for item in items[:50]:
            self.box(item).check()
        expect(self.box(items[50])).to_be_disabled()
        expect(self.button).to_have_text("Auswahl abgeben (50)")
        self.box(self.first).uncheck()
        expect(self.box(items[50])).to_be_enabled()

    def test_reloading_clears_the_ticks(self) -> None:
        self.open_list()
        self.box(self.first).check()
        self.box(self.second).check()
        self.page.reload()
        expect(self.box(self.first)).not_to_be_checked()
        expect(self.box(self.second)).not_to_be_checked()
        expect(self.button).to_have_text("Auswahl abgeben")
        expect(self.button).to_be_disabled()
