"""Browser behavior when a dialog request fails or loses its session."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from django.conf import settings
from inventory.models import Article
from playwright.sync_api import Locator, Route, expect

from . import (
    PASSWORD,
    make_batch,
    make_category,
    make_item,
    make_substance,
)
from .browser_support import BrowserCase, choice, choose, save
from .inventory_support import (
    ARTICLES,
    HISTORICAL_NOTE,
    MAINTENANCE,
    NEW_ARTICLE,
)

LOGIN = "/accounts/login/"


@pytest.mark.browser
class FailedDialogBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        self.substance = make_substance("Aceton")
        self.category = make_category(label_de="Ester")
        self.page.goto(ARTICLES + "?q=Aceton")
        self.address = self.page.url
        self.mark_document()

    def expire_session(self) -> None:
        self.context.clear_cookies(name=settings.SESSION_COOKIE_NAME)

    def filled_form(self) -> Locator:
        dialog = self.open_form("Neuer Artikel")
        choose(choice(dialog, "id_substance"), "Aceton")
        dialog.get_by_label("Artikelnr.", exact=True).fill("CH-0002")
        return dialog

    def test_server_error_keeps_input_and_warns(self) -> None:
        """Form dialogs: a server error preserves input and warns."""
        dialog = self.filled_form()

        def fail_save(route: Route) -> None:
            if route.request.method == "POST":
                route.fulfill(status=500, body="Serverfehler")
            else:
                route.continue_()

        self.page.route(f"**{NEW_ARTICLE}", fail_save)
        save(dialog).click()
        expect(dialog.get_by_role("alert")).to_contain_text(
            "Speichern fehlgeschlagen")
        expect(dialog.get_by_label("Artikelnr.", exact=True)
               ).to_have_value("CH-0002")
        expect(dialog.locator("#id_substance")).to_have_value(
            str(self.substance.pk))
        expect(self.page).to_have_url(self.address)
        self.assert_same_document()
        self.page.keyboard.press("Escape")
        expect(dialog.get_by_role("button", name="Weiter bearbeiten")
               ).to_be_focused()
        self.assertFalse(Article.objects.exists())

    def test_session_expires_then_save_after_signing_in(self) -> None:
        """Form dialogs: signing in in a new tab lets the save be retried."""
        dialog = self.filled_form()
        csrf = settings.CSRF_COOKIE_NAME
        cookie = next(c for c in self.context.cookies() if c["name"] == csrf)
        self.expire_session()
        self.assertIn(cookie, self.context.cookies())
        save(dialog).click()
        notice = dialog.get_by_role("alert")
        expect(notice).to_contain_text("Sitzung abgelaufen")
        expect(dialog.get_by_label("Artikelnr.", exact=True)
               ).to_have_value("CH-0002")
        expect(dialog.locator("#id_substance")).to_have_value(
            str(self.substance.pk))
        expect(self.page).to_have_url(self.address)
        self.assert_same_document()
        self.assertFalse(Article.objects.exists())

        with self.context.expect_page() as opened:
            notice.get_by_role("link", name="In neuem Tab anmelden").click()
        login = opened.value
        expect(login).to_have_url(re.compile(re.escape(LOGIN)))
        login.get_by_label("Benutzername").fill(self.user.username)
        login.get_by_label("Passwort").fill(PASSWORD)
        login.get_by_role("button", name="Anmelden", exact=True).click()
        expect(login).to_have_url(self.live_server_url + "/")
        issued = next(c for c in self.context.cookies() if c["name"] == csrf)
        self.assertNotEqual(issued["value"], cookie["value"])
        login.close()
        self.page.bring_to_front()
        save(dialog).click()
        expect(dialog).to_be_hidden()
        self.assert_same_document()
        self.assertEqual(Article.objects.get().article_number, "CH-0002")

    def test_signed_out_form_request_returns_to_origin(self) -> None:
        """Permissions: requesting a form while signed out sets next."""
        self.expire_session()
        self.page.get_by_role("link", name="Neuer Artikel", exact=True).click()
        expect(self.page).to_have_url(re.compile(re.escape(LOGIN) + r"\?"))
        expect(self.page.get_by_role("heading", name="Anmelden")
               ).to_be_visible()
        next_url, = parse_qs(urlsplit(self.page.url).query)["next"]
        origin = urlsplit(self.address)
        self.assertEqual(next_url, f"{origin.path}?{origin.query}")
        self.assertFalse(Article.objects.exists())

    def test_signed_out_subdialog_request_keeps_host_input(self) -> None:
        """Form dialogs: expired auxiliary GET leaves its host intact."""
        dialog = self.open_form("Neuer Artikel")
        choose(choice(dialog, "id_category"), "Ester")
        self.expire_session()
        dialog.get_by_role("link", name="Neue Substanz").click()
        expect(dialog.get_by_role("alert")).to_contain_text(
            "Sitzung abgelaufen")
        expect(self.page.locator("#lab-subdialog")).to_be_hidden()
        expect(dialog.locator("#id_category")).to_have_value(
            str(self.category.pk))
        expect(self.page).to_have_url(self.address)
        self.assert_same_document()


@pytest.mark.browser
class FailedPreviewBrowserTests(BrowserCase):
    """Preview answers: a live preview's error answer keeps the input
    and the preview shown, and says so at the dialog's top."""

    def setUp(self) -> None:
        super().setUp()
        self.item = make_item(self.user, "CH-0012")
        make_batch(self.user, number="KL0412",
                   substance=self.item.article.substance)
        self.page.goto(MAINTENANCE)
        self.dialog = self.open_form("Historischer Lieferschein")
        choose(choice(self.dialog, "id_item_0"), "CH-0012")
        self.count = self.dialog.locator("#id_count_0")
        self.count.click()
        self.count.fill("2")
        expect(self.dialog.get_by_text("1 Zeile · 2 Gebinde", exact=True)
               ).to_be_visible()

    def fail_previews(self, status: int) -> None:
        def fail(route: Route) -> None:
            if 'name="preview"' in (route.request.post_data or ""):
                route.fulfill(status=status, body="")
            else:
                route.continue_()

        self.page.route(f"**{HISTORICAL_NOTE}**", fail)

    def test_session_ended_before_a_preview(self) -> None:
        """Scenario: Session ended before a preview."""
        self.context.clear_cookies(name=settings.SESSION_COOKIE_NAME)
        self.count.fill("3")
        expect(self.dialog.get_by_role("alert")).to_contain_text(
            "Sitzung abgelaufen")
        expect(self.count).to_have_value("3")
        expect(self.dialog.get_by_text("1 Zeile · 2 Gebinde", exact=True)
               ).to_be_visible()

    def test_server_error_on_a_preview(self) -> None:
        """Scenario: Server error on a preview."""
        self.fail_previews(500)
        self.count.fill("3")
        notice = self.dialog.get_by_role("alert")
        expect(notice).to_contain_text("Vorschau nicht verfügbar")
        expect(self.count).to_have_value("3")
        expect(self.dialog.get_by_text("1 Zeile · 2 Gebinde", exact=True)
               ).to_be_visible()
        self.page.unroute(f"**{HISTORICAL_NOTE}**")
        self.count.fill("4")
        expect(self.dialog.get_by_text("1 Zeile · 4 Gebinde", exact=True)
               ).to_be_visible()
        expect(notice).to_be_hidden()
