"""Auxiliary forms that return a new choice to their host dialog."""

import re

import pytest
from inventory.models import Article, Batch, Recipient
from playwright.sync_api import Locator, expect
from registry.models import Substance

from . import (
    make_article,
    make_batch,
    make_class,
    make_group,
    make_item,
    make_recipient,
    make_substance,
)
from .browser_support import (
    BrowserCase,
    choice,
    choose,
    picker_options,
    save,
    selected_option,
)
from .inventory_support import (
    ARTICLES,
    LIST,
    MAINTENANCE,
    OPEN_DELIVERIES,
    VESSELS,
)


@pytest.mark.browser
class SubdialogBrowserTests(BrowserCase):

    def open_auxiliary(self, host: Locator, label: str,
                       title: str | re.Pattern[str] | None = None,
                       *, link: Locator | None = None) -> Locator:
        opener = (host.get_by_role("link", name=label, exact=True)
                  if link is None else link)
        opener.click()
        sub = self.page.get_by_role(
            "dialog", name=title or label, exact=True)
        expect(sub).to_be_visible()
        self.assertTrue(sub.evaluate("node => node.matches(':modal')"))
        expect(self.page.locator("#lab-dialog")).to_be_visible()
        return self.page.locator("#lab-subdialog")

    def assert_returned(self, sub: Locator, host: Locator) -> None:
        expect(sub).to_be_hidden()
        expect(host).to_be_visible()
        expect(self.page.locator(".lab-messages")).to_have_count(0)
        self.assert_same_document()

    def cancel(self, sub: Locator, host: Locator) -> None:
        sub.get_by_role("link", name="Abbrechen", exact=True).click()
        self.assert_returned(sub, host)

    def assert_errors(self, sub: Locator, error_field: str) -> None:
        summary = sub.get_by_role("alert").filter(
            has_text="Bitte Folgendes korrigieren:")
        expect(summary.locator(f'a[href="#{error_field}"]')).to_be_visible()
        expect(sub).to_be_visible()

    def test_new_substance_returns_to_article_form(self) -> None:
        """Form dialogs: Neue Substanz selects a new article substance."""
        make_substance("aceton", "Aceton")
        make_group("reagents", label_de="Reagenzien")
        make_class("ketones", label_de="Ketone")
        self.page.goto(ARTICLES)
        self.mark_document()
        host = self.open_form("Neuer Artikel")
        number = host.get_by_label("Artikelnr.", exact=True)
        number.fill("CH-0008")
        sub = self.open_auxiliary(host, "Neue Substanz")
        self.cancel(sub, host)
        expect(number).to_have_value("CH-0008")
        expect(host.locator("#id_substance")).to_have_value("")

        sub = self.open_auxiliary(host, "Neue Substanz")
        sub.locator("#id_sub_key").fill("aceton")
        sub.locator("#id_sub_name").fill("Testsubstanz")
        choose(choice(sub, "id_sub_group"), "Reagenzien")
        choose(choice(sub, "id_sub_chemical_classes"), "Ketone")
        save(sub).click()
        self.assert_errors(sub, "id_sub_key")
        expect(self.page.locator("#lab-dialog #id_article_number")
               ).to_have_value("CH-0008")
        expect(sub.locator("#id_sub_name")).to_have_value("Testsubstanz")
        self.assertEqual(Substance.objects.count(), 1)
        sub.locator("#id_sub_key").fill("testsubstanz")
        save(sub).click()
        self.assert_returned(sub, host)
        expect(host.locator("#id_substance")).to_have_value("testsubstanz")
        expect(selected_option(choice(host, "id_substance"),
                               "Testsubstanz · testsubstanz")).to_be_visible()
        expect(number).to_have_value("CH-0008")
        self.assertTrue(Substance.objects.filter(key="testsubstanz").exists())
        self.assertFalse(Article.objects.exists())

    def test_new_batch_returns_to_vessel_form(self) -> None:
        """Form dialogs: Neues Gefäß takes the saved batch as its choice."""
        substance = make_substance("aceton", "Aceton")
        make_batch(self.user, number="KL0001", substance=substance)
        self.page.goto(VESSELS)
        self.mark_document()
        host = self.open_form("Neues Gefäß")
        amount = host.locator("#id_amount")
        amount.fill("25")
        sub = self.open_auxiliary(host, "Neue Charge")
        self.cancel(sub, host)
        expect(host.locator("#id_batch")).to_have_value("")
        expect(amount).to_have_value("25")

        sub = self.open_auxiliary(host, "Neue Charge")
        choose(choice(sub, "id_sub_substance"), "Aceton")
        sub.get_by_role("button", name="Ändern", exact=True).click()
        number = sub.locator("#id_sub_number")
        number.fill("KL0001")
        save(sub).click()
        self.assert_errors(sub, "id_sub_number")
        expect(self.page.locator("#lab-dialog #id_amount")
               ).to_have_value("25")
        self.assertEqual(Batch.objects.count(), 1)
        number.fill("KL0002")
        save(sub).click()
        self.assert_returned(sub, host)
        batch = Batch.objects.get(number="KL0002")
        expect(host.locator("#id_batch")).to_have_value(str(batch.pk))
        expect(selected_option(choice(host, "id_batch"), "KL0002 · Aceton")
               ).to_be_visible()
        expect(amount).to_have_value("25")
        self.assertFalse(batch.vessels.exists())

    def test_delivery_row_selects_only_a_matching_new_batch(self) -> None:
        """Delivery rows: a new batch is selected only in a matching row."""
        item = make_item(self.user, "CH-0012")
        other = make_item(self.user, "CH-0013")
        existing = make_batch(self.user, number="KL0001",
                              substance=item.article.substance)
        self.page.goto(MAINTENANCE)
        self.mark_document()
        host = self.open_form("Historischer Lieferschein")
        choose(choice(host, "id_item_0"), "CH-0012")
        host.locator("#id_count_0").fill("3")
        host.get_by_role("button", name="Zeile hinzufügen").click()
        choose(choice(host, "id_item_1"), "CH-0012")
        link = host.get_by_role("link", name="Neue Charge", exact=True).nth(0)
        sub = self.open_auxiliary(host, "Neue Charge", link=link)
        self.cancel(sub, host)
        expect(host.locator("#id_batch_0")).to_have_value("")
        expect(host.locator("#id_count_0")).to_have_value("3")

        sub = self.open_auxiliary(host, "Neue Charge", link=link)
        sub.get_by_role("button", name="Ändern", exact=True).click()
        number = sub.locator("#id_sub_number")
        number.fill(existing.number)
        save(sub).click()
        self.assert_errors(sub, "id_sub_number")
        expect(self.page.locator("#lab-dialog #id_count_0")
               ).to_have_value("3")
        self.assertEqual(Batch.objects.count(), 1)
        number.fill("KL0002")
        save(sub).click()
        self.assert_returned(sub, host)
        matching = Batch.objects.get(number="KL0002")
        expect(host.locator("#id_batch_0")).to_have_value(str(matching.pk))
        expect(host.locator("#id_batch_1")).to_have_value("")
        expect(host.locator(f'#id_batch_1 option[value="{matching.pk}"]')
               ).to_have_count(1)

        sub = self.open_auxiliary(host, "Neue Charge", link=link)
        choose(choice(sub, "id_sub_substance"),
               other.article.substance.shown_name)
        save(sub).click()
        self.assert_returned(sub, host)
        different = Batch.objects.get(substance=other.article.substance)
        expect(host.locator("#id_batch_0")).to_have_value(str(matching.pk))
        expect(host.locator("#id_count_0")).to_have_value("3")
        choose(choice(host, "id_item_1"), "CH-0013")
        choose(choice(host, "id_batch_1"), different.number)
        expect(host.locator("#id_batch_1")).to_have_value(str(different.pk))

    def test_new_article_narrows_item_batch_choices(self) -> None:
        """Inline sub-dialog updates target choice and dependent batches."""
        original = make_substance("benzol", "Benzol")
        new = make_substance("aceton", "Aceton")
        make_article(original, "CH-0001", user=self.user)
        make_batch(self.user, number="KL0001", substance=original)
        batch = make_batch(self.user, number="KL0002", substance=new)
        self.page.goto(LIST)
        self.mark_document()
        host = self.open_form("Neues Gebinde")
        size = host.locator("#id_size")
        size.fill("25")
        sub = self.open_auxiliary(host, "Neuer Artikel")
        self.cancel(sub, host)
        expect(host.locator("#id_article")).to_have_value("")
        expect(size).to_have_value("25")

        sub = self.open_auxiliary(host, "Neuer Artikel")
        expect(sub.get_by_role("link", name="Neue Substanz")).to_have_count(0)
        choose(choice(sub, "id_sub_substance"), "Aceton")
        number = sub.locator("#id_sub_article_number")
        number.fill("CH-0001")
        save(sub).click()
        self.assert_errors(sub, "id_sub_article_number")
        expect(self.page.locator("#lab-dialog #id_size")).to_have_value("25")
        self.assertEqual(Article.objects.count(), 1)
        number.fill("CH-0002")
        save(sub).click()
        self.assert_returned(sub, host)
        expect(host.locator("#id_article")).to_have_value("aceton")
        expect(selected_option(choice(host, "id_article"),
                               "CH-0002 · Aceton")).to_be_visible()
        expect(size).to_have_value("25")
        batch_choice = choice(host, "id_batch")
        batch_choice.press("ArrowDown")
        options = picker_options(batch_choice)
        expect(options.get_by_role("option", name=re.compile("KL0002"))
               ).to_be_visible()
        expect(options.get_by_role("option", name=re.compile("KL0001"))
               ).to_have_count(0)
        choose(batch_choice, "KL0002")
        expect(host.locator("#id_batch")).to_have_value(str(batch.pk))

    def test_new_recipient_returns_to_open_delivery_form(self) -> None:
        """Form dialogs: Neuer Empfänger updates Abgabe buchen alone."""
        make_item(self.user, "CH-0012")
        make_recipient("production", "Produktion")
        self.page.goto(OPEN_DELIVERIES)
        self.mark_document()
        host = self.open_form("Abgabe buchen")
        choose(choice(host, "id_item_0"), "CH-0012")
        count = host.locator("#id_count_0")
        count.fill("2")
        title = re.compile(r"Neuer Begriff: .*Empfänger")
        sub = self.open_auxiliary(host, "Neuer Empfänger", title)
        self.cancel(sub, host)
        expect(host.locator("#id_recipient")).to_have_value("")
        expect(count).to_have_value("2")

        sub = self.open_auxiliary(host, "Neuer Empfänger", title)
        key = sub.locator("#id_sub_key")
        key.fill("production")
        sub.locator("#id_sub_label").fill("Quality control")
        sub.locator("#id_sub_label_de").fill("Qualitätskontrolle")
        save(sub).click()
        self.assert_errors(sub, "id_sub_key")
        expect(self.page.locator("#lab-dialog #id_count_0")
               ).to_have_value("2")
        self.assertEqual(Recipient.objects.count(), 1)
        key.fill("quality-control")
        save(sub).click()
        self.assert_returned(sub, host)
        expect(host.locator("#id_recipient")).to_have_value("quality-control")
        expect(selected_option(choice(host, "id_recipient"),
                               "Qualitätskontrolle")).to_be_visible()
        expect(count).to_have_value("2")
        self.assertTrue(Recipient.objects.filter(key="quality-control")
                        .exists())
