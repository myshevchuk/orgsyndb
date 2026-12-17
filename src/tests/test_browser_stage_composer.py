"""Putting stages together on an order page in the browser."""

import re

import pytest
from collection.models import ScopeEntry
from playwright.sync_api import expect

from . import (demo_substance, load_demo_registry, make_demo_accounts,
               make_demo_notebooks, make_order, order_url, past)
from .browser_support import BrowserCase, save
from .collection_support import seed_base_collection, withdraw_entry


@pytest.mark.browser
class StageComposerBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        load_demo_registry()
        make_demo_accounts()
        make_demo_notebooks()
        seed_base_collection()

    def test_folded_stage_header_is_operable_by_keyboard(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=3)
        first, second, _ = order.stages.order_by("position")
        first.entry = ScopeEntry.objects.get(
            procedure__key="OSDB-0008", position=1)
        first.status = "in_progress"
        first.save(update_fields=["entry", "status"])
        self.page.goto(order_url(order))

        stage = self.page.locator(f"#stage-{second.pk}")
        toggle = stage.locator("summary")
        expect(stage).to_have_js_property("open", False)
        toggle.press("Enter")
        expect(stage).to_have_js_property("open", True)
        self.page.keyboard.press("Space")
        expect(stage).to_have_js_property("open", False)

        # The header's buttons come just before the fold toggle in the
        # tab order, whether the stage is folded or not.
        remove = stage.locator("xpath=ancestor::li[1]").get_by_role(
            "button", name="Entfernen", exact=True)
        self.page.keyboard.press("Shift+Tab")
        expect(remove).to_be_focused(timeout=3000)
        expect(remove).to_be_visible()
        expect(stage).to_have_js_property("open", False)
        toggle.press("Enter")
        expect(stage).to_have_js_property("open", True)
        self.page.keyboard.press("Shift+Tab")
        expect(remove).to_be_focused(timeout=3000)
        expect(stage).to_have_js_property("open", True)

    def test_appending_stages_and_refreshing_after_an_order_edit(self) -> None:
        withdraw_entry("OSDB-0009", position=2)
        entry = ScopeEntry.objects.get(procedure__key="OSDB-0009", position=1)
        product = demo_substance("1-(Biphenyl-4-yl)ethanol")
        order = make_order(self.user, product)
        self.page.goto(order_url(order))
        self.mark_document()

        outline = self.page.locator("#task-outline")
        composer = outline.get_by_role("form", name="Stufe hinzufügen")
        procedure_mode = composer.get_by_role("radio", name="Aus Vorschrift")
        free_mode = composer.get_by_role("radio", name="Freie Stufe")
        procedure = composer.locator('select[name="procedure"]')
        entries = composer.locator('select[name="entry"]')
        name = composer.get_by_label(re.compile(r"^Bezeichnung:?$"))
        append = composer.get_by_role("button", name="Stufe anhängen")
        # A stage's procedure link stands beside its fold toggle, so the
        # whole stage item is its header here.
        stage_headers = outline.locator(".order-stages > li")

        expect(stage_headers).to_have_count(0)
        composer.get_by_text("Aus Vorschrift", exact=True).click()
        expect(procedure_mode).to_be_checked()
        procedure.select_option("OSDB-0008")
        expect(entries.locator("option")).to_have_text([
            "–", re.compile(r"^Eintrag 1 · .*Zimtsäure$")])

        procedure.select_option("OSDB-0009")
        expect(entries.locator("option")).to_have_text([
            "–", re.compile(r"^Eintrag 1 · 4-Acetylbiphenyl → "),
            re.compile(r"^Eintrag 3 · "),
        ])
        entries.select_option(str(entry.pk))
        append.click()
        expect(stage_headers).to_have_count(1)
        expect(stage_headers.first).to_contain_text("OSDB-0009")
        expect(stage_headers.first).to_contain_text("Eintrag 1")
        self.assert_same_document()

        composer.get_by_text("Freie Stufe", exact=True).click()
        expect(free_mode).to_be_checked()
        name.fill("Umkristallisation")
        append.click()
        expect(stage_headers).to_have_count(2)
        expect(stage_headers.nth(1)).to_contain_text(
            "Stufe 2 · Umkristallisation")
        expect(free_mode).to_be_checked()
        expect(name).to_be_visible()
        expect(name).to_have_value("")
        expect(procedure).to_be_hidden()
        expect(entries).to_be_hidden()
        expect(append).to_be_enabled()
        self.assert_same_document()

        composer.get_by_text("Aus Vorschrift", exact=True).click()
        composer.get_by_text("Freie Stufe", exact=True).click()
        expect(free_mode).to_be_checked()
        expect(name).to_be_visible()

        dialog = self.open_form("Bearbeiten")
        note = "Produkt nach der Aufarbeitung prüfen."
        dialog.get_by_label(re.compile(r"^Notiz:?$")).fill(note)
        save(dialog).click()
        expect(dialog).to_be_hidden()
        expect(outline.get_by_text(note, exact=True)).to_be_visible()
        self.assert_same_document()

        if free_mode.is_checked():
            expect(procedure_mode).not_to_be_checked()
            expect(name).to_be_visible()
            expect(procedure).to_be_hidden()
            expect(entries).to_be_hidden()
        else:
            expect(procedure_mode).to_be_checked()
            expect(procedure).to_be_visible()
            expect(entries).to_be_visible()
            expect(name).to_be_hidden()
