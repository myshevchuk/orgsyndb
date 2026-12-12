"""Searchable choices exercised through the visible picker."""

import re
import time

import pytest
from inventory.models import Article
from playwright.sync_api import expect

from . import make_article, make_item, make_substance
from .browser_support import (
    BrowserCase,
    choice,
    choose,
    picker_options,
    save,
)
from .inventory_support import ARTICLES, LIST


@pytest.mark.browser
class PickerBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        make_article(make_substance("Benzol"), "CH-0001",
                     user=self.user)
        self.zimt_a = make_substance("Zimt Probe")
        make_substance("Zimt Zweite Probe")
        make_substance("Probe mit Zimt")
        self.aceton = make_substance("Aceton")
        self.page.goto(ARTICLES)
        self.dialog = self.open_form("Neuer Artikel")
        self.picker = choice(self.dialog, "id_substance")
        self.options = picker_options(self.picker).get_by_role("option")
        self.native = self.dialog.locator("#id_substance")

    def test_options_are_visible_and_clickable(self) -> None:
        """Searchable choices: the picker opens within the dialog."""
        self.picker.press("ArrowDown")
        option = picker_options(self.picker).get_by_role(
            "option", name=f"Aceton · ID {self.aceton.pk}", exact=True)
        expect(option).to_be_in_viewport()
        option.click()
        expect(self.native).to_have_value(str(self.aceton.pk))
        expect(option).to_be_hidden()

    def test_search_is_literal_and_case_insensitive(self) -> None:
        """Typing narrows a choice to a literal case-insensitive match."""
        self.picker.click()
        self.picker.fill("zIMT")
        expect(self.options).to_have_text(
            [re.compile(r"^Probe mit Zimt"), re.compile(r"^Zimt Probe"),
             re.compile(r"^Zimt Zweite Probe")])
        self.picker.fill("zIMT pRO")
        expect(self.options).to_have_text([re.compile(r"^Zimt Probe")])
        self.picker.fill("Zimt  Probe")
        expect(self.options).to_have_count(0)
        self.picker.fill("zIMT pRO")
        expect(self.options).to_have_text([re.compile(r"^Zimt Probe")])
        self.picker.press("ArrowDown")
        self.picker.press("Enter")
        expect(self.native).to_have_value(str(self.zimt_a.pk))

    def test_choice_survives_validation_and_still_works(self) -> None:
        """Searchable choices: after an error the choice stays usable."""
        choose(self.picker, "Aceton")
        number = self.dialog.get_by_label("Artikelnr.", exact=True)
        number.fill("CH-0001")
        save(self.dialog).click()
        expect(self.dialog.get_by_role("alert")).to_contain_text(
            "Bitte Folgendes korrigieren:")
        expect(self.native).to_have_value(str(self.aceton.pk))
        expect(self.picker).to_have_attribute("aria-expanded", "false")
        self.picker.focus()
        self.picker.press("ArrowDown")
        expect(self.picker).to_have_attribute("aria-expanded", "true")
        self.picker.fill("Zimt Probe")
        expect(self.options).to_have_text([re.compile(r"^Zimt Probe")])
        self.picker.press("ArrowDown")
        self.picker.press("Enter")
        expect(self.native).to_have_value(str(self.zimt_a.pk))
        number.fill("CH-0002")
        save(self.dialog).click()
        expect(self.dialog).to_be_hidden()
        self.assertEqual(Article.objects.get(
            article_number="CH-0002").substance_id, self.zimt_a.pk)

    def test_escape_closes_picker_before_dialog(self) -> None:
        """Searchable choices: Escape closes the list alone, and for good;
        typing alone does not dirty the form."""
        # A paused clock keeps the refresh that typing schedules pending
        # until run_for, however slowly the test proceeds; run_for(1)
        # fires only what opening the list scheduled at once.
        self.page.clock.install()
        self.page.clock.pause_at(time.time() * 1000 + 1000)
        self.picker.click()
        self.picker.fill("Zi")
        self.page.clock.run_for(1)
        expect(self.picker).to_have_attribute("aria-expanded", "true")
        self.page.keyboard.press("Escape")
        expect(self.picker).to_have_attribute("aria-expanded", "false")
        # Past any refresh the typing left pending.
        self.page.clock.run_for(2000)
        expect(self.picker).to_have_attribute("aria-expanded", "false")
        expect(self.picker).to_be_focused()
        expect(self.dialog).to_be_visible()
        expect(self.dialog.get_by_role(
            "button", name=re.compile("Weiter bearbeiten"))).to_be_hidden()
        self.page.keyboard.press("Escape")
        expect(self.dialog).to_be_hidden()


@pytest.mark.browser
class SelectionPickerBrowserTests(BrowserCase):
    """A list's create button fills in the selection, and the filled-in
    choice starts closed (web-app: Searchable choices, Choices set by
    the opener)."""

    def setUp(self) -> None:
        super().setUp()
        self.zimt = make_substance("Zimtsäure")
        self.aceton = make_substance("Aceton")
        make_item(self.user, "CH-0001", substance=self.zimt)
        make_item(self.user, "CH-0002", substance=self.aceton)
        self.page.goto(LIST)

    def test_the_selected_items_article_fills_in_new_item(self) -> None:
        """Scenarios: A chosen picker starts closed; The selection fills
        in a list's button."""
        rows = self.page.locator("#item-rows").get_by_role("row")
        row = rows.filter(has_text="CH-0002")
        # The name links to the item's page; the size selects the row.
        row.get_by_text("10 µmol").click()
        expect(row).to_have_attribute("aria-current", "true")
        dialog = self.open_form("Neues Gebinde")
        native = dialog.locator("#id_article")
        expect(native).to_have_value(str(self.aceton.pk))
        picker = choice(dialog, "id_article")
        expect(picker).to_have_attribute("aria-expanded", "false")
        picker.click()
        expect(picker).to_have_attribute("aria-expanded", "true")
        choose(picker, re.compile(r"^CH-0001 · "))
        expect(native).to_have_value(str(self.zimt.pk))

    def test_no_row_shown_opens_new_item_empty(self) -> None:
        self.page.locator("#filter-q").fill("nichts dergleichen")
        expect(self.page.locator("#item-rows").get_by_role("row")
               ).to_have_count(0)
        dialog = self.open_form("Neues Gebinde")
        expect(dialog.locator("#id_article")).to_have_value("")
