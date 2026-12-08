"""Form dialogs, refreshed lists, discard prompts and save locking."""

import re
from urllib.parse import urlsplit

import pytest
from django.utils import timezone
from inventory.models import Article, DeliveryNote
from playwright.sync_api import Route, expect

from . import (
    make_article,
    make_batch,
    make_category,
    make_item,
    make_substance,
)
from .browser_support import BrowserCase, choice, choose, save
from .inventory_support import ARTICLES, MAINTENANCE, NEW_ARTICLE

ARTICLE = "Neuer Artikel"
HISTORICAL = "Historischer Lieferschein"


@pytest.mark.browser
class ArticleDialogBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        self.original = make_substance("Benzol")
        self.substance = make_substance("Aceton")
        self.category = make_category(label_de="Ester")
        make_article(self.original, "CH-0001", self.category, self.user)
        self.page.goto(
            f"{ARTICLES}?category={self.category.pk}"
            f"&selected={self.original.pk}")
        self.page.get_by_title("Details, Tabelle größer").click()
        self.address = self.page.url
        self.mark_document()
        self.form = self.open_form(ARTICLE)
        self.number = self.form.get_by_label("Artikelnr.", exact=True)

    def fill_article(self, number: str = "CH-0002") -> None:
        choose(choice(self.form, "id_substance"), "Aceton")
        choose(choice(self.form, "id_category"), "Ester")
        self.number.fill(number)

    def test_open_over_the_list(self) -> None:
        """Form dialogs: the list opens a titled modal at its own URL."""
        expect(self.form.get_by_role("heading", name=ARTICLE)).to_be_visible()
        expect(self.form.get_by_text("* Pflichtfeld", exact=True)
               ).to_be_visible()
        expect(self.page.locator("#article-count")).to_have_text("1 Artikel")
        self.assertTrue(self.form.evaluate("node => node.matches(':modal')"))
        expect(self.page).to_have_url(self.address)
        self.assert_same_document()

    def test_invalid_input_stays_in_the_dialog(self) -> None:
        """Form dialogs: errors link to their field and preserve input."""
        self.fill_article("CH-0001")
        save(self.form).click()
        summary = self.form.get_by_role("alert")
        expect(summary).to_contain_text("Bitte Folgendes korrigieren:")
        jump = summary.get_by_role("link", name=re.compile("Artikelnr"))
        expect(jump).to_have_attribute("href", "#id_article_number")
        jump.click()
        expect(self.number).to_be_focused()
        expect(self.number).to_have_value("CH-0001")
        expect(self.form.locator("#id_article_number_error")
               ).to_be_visible()
        expect(self.page).to_have_url(self.address)
        self.assert_same_document()
        self.assertFalse(Article.objects.filter(
            substance=self.substance).exists())

    def test_save_refreshes_and_selects_created_article(self) -> None:
        """Form dialogs: an admitted creation refreshes and is selected."""
        self.fill_article()
        save(self.form).click()
        expect(self.form).to_be_hidden()
        expect(self.page.get_by_role("status").filter(
            has_text=re.compile(r"Artikel .*Aceton.* angelegt\.")
        )).to_be_visible()
        expect(self.page.locator("#article-count")).to_have_text("2 Artikel")
        row = self.page.locator("#item-rows").get_by_role("row").filter(
            has_text="Aceton")
        expect(row).to_contain_text("CH-0002")
        expect(row).to_have_attribute("aria-current", "true")
        expect(self.page.locator("#item-detail").get_by_role(
            "heading", name=re.compile("Aceton"))).to_be_visible()
        expect(self.page).to_have_url(
            re.compile(rf"[?&]selected={self.substance.pk}\b"))
        expect(self.page.locator("#filter-category")
               ).to_have_value(str(self.category.pk))
        self.assert_same_document()
        article = Article.objects.get(substance=self.substance)
        self.assertEqual(article.article_number, "CH-0002")
        self.assertEqual(article.category, self.category)

    def test_save_keeps_selection_if_filter_excludes_creation(self) -> None:
        """Form dialogs: a filtered-out creation still shows its message."""
        choose(choice(self.form, "id_substance"), "Aceton")
        self.number.fill("CH-0002")
        save(self.form).click()
        expect(self.form).to_be_hidden()
        expect(self.page.locator("#article-count")).to_have_text("1 Artikel")
        expect(self.page.locator("#item-rows [aria-current=true]")
               ).to_contain_text("Benzol")
        expect(self.page).to_have_url(
            re.compile(rf"[?&]selected={self.original.pk}\b"))
        self.assert_same_document()
        self.assertTrue(Article.objects.filter(
            substance=self.substance).exists())
        expect(self.page.get_by_role("status").filter(
            has_text=re.compile(r"Artikel .*Aceton.* angelegt\.")
        )).to_be_visible()

    def test_changed_form_offers_keep_editing_and_discard(self) -> None:
        """Form dialogs: Cancel, Escape and Close guard a changed form."""
        self.number.fill("CH-0002")
        keep = self.form.get_by_role("button", name="Weiter bearbeiten")
        discard = self.form.get_by_role("button",
                                        name="Änderungen verwerfen")
        self.form.get_by_role("link", name="Abbrechen").click()
        expect(keep).to_be_focused()
        keep.click()
        expect(keep).to_be_hidden()
        expect(self.number).to_have_value("CH-0002")
        self.page.keyboard.press("Escape")
        expect(keep).to_be_focused()
        self.page.keyboard.press("Escape")
        expect(keep).to_be_hidden()
        expect(self.number).to_have_value("CH-0002")
        self.form.get_by_role("button", name="Schließen").click()
        expect(keep).to_be_focused()
        discard.click()
        expect(self.form).to_be_hidden()
        self.assertEqual(Article.objects.count(), 1)

    def test_unchanged_form_closes_with_escape(self) -> None:
        """Form dialogs: Escape closes an untouched form immediately."""
        self.number.focus()
        self.page.keyboard.press("Escape")
        expect(self.form).to_be_hidden()
        expect(self.page).to_have_url(self.address)
        self.assertEqual(Article.objects.count(), 1)

    def test_double_click_sends_one_pending_save(self) -> None:
        """Form dialogs: the save lock prevents duplicate POSTs."""
        self.fill_article()
        posts: list[Route] = []

        def hold_save(route: Route) -> None:
            if route.request.method == "POST":
                posts.append(route)
            else:
                route.continue_()

        self.page.route(f"**{NEW_ARTICLE}", hold_save)
        button = save(self.form)
        with self.page.expect_request(
            lambda request: request.method == "POST"
            and urlsplit(request.url).path == NEW_ARTICLE
        ):
            button.dblclick()
        expect(button).to_be_disabled()
        self.assertEqual(len(posts), 1)
        self.assertEqual(Article.objects.count(), 1)
        posts[0].continue_()
        expect(self.form).to_be_hidden()
        expect(self.page.locator("#article-count")).to_have_text("2 Artikel")
        self.assertEqual(len(posts), 1)
        self.assertEqual(Article.objects.filter(
            substance=self.substance).count(), 1)


@pytest.mark.browser
class HistoricalNoteDialogBrowserTests(BrowserCase):

    def test_save_and_add_another_starts_fresh(self) -> None:
        """Delivery rows and Form dialogs: save and start another."""
        item = make_item(self.user, "CH-0012")
        batch = make_batch(self.user, number="KL0412",
                           substance=item.article.substance)
        self.page.goto(MAINTENANCE)
        self.mark_document()
        dialog = self.open_form(HISTORICAL)
        date = dialog.get_by_label(re.compile(r"^Datum"))
        number = dialog.get_by_label(re.compile(r"^Nummer"))
        dialog.get_by_role("button", name="Ändern", exact=True).click()
        number.fill("LS-101")
        date.fill("2025-03-12")
        choose(choice(dialog, "id_item_0"), "CH-0012")
        choose(choice(dialog, "id_batch_0"), batch.number)
        count = dialog.locator("#id_count_0")
        count.click()
        count.fill("2")
        expect(count).to_have_value("2")
        dialog.get_by_role("button", name="Zeile hinzufügen").click()
        expect(choice(dialog, "id_item_1")).to_be_visible()
        expect(dialog.get_by_text("1 Zeile · 2 Gebinde", exact=True)
               ).to_be_visible()
        save(dialog, "Speichern und weitere").click()

        expect(date).to_have_value(timezone.localdate().isoformat())
        expect(number).to_be_focused()
        expect(dialog.locator("#id_item_0")).to_have_value("")
        expect(dialog.locator("#id_batch_0")).to_have_value("")
        expect(dialog.locator("#id_count_0")).to_have_value("")
        expect(choice(dialog, "id_item_1")).to_have_count(0)
        expect(self.page.get_by_text(
            "Lieferschein LS-101 gebucht.", exact=True)
        ).to_be_visible()
        self.assert_same_document()
        note = DeliveryNote.objects.get(number="LS-101")
        self.assertTrue(note.historical)
        self.assertEqual(note.lines.get().count, 2)
        self.page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
