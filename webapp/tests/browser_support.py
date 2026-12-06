"""Live-server fixtures shared by the Chromium tests."""

import os
from contextlib import ExitStack, suppress
from pathlib import Path

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import Client
from playwright.sync_api import (
    BrowserContext,
    Error,
    Locator,
    expect,
    sync_playwright,
)

from . import make_user

RESULTS = Path(__file__).resolve().parents[1] / "test-results"
ASYNC_UNSAFE = "DJANGO_ALLOW_ASYNC_UNSAFE"
# Generous for parallel runs, where every worker runs a browser and a
# server; a passing wait ends as soon as its condition holds.
TIMEOUT = 15_000

expect.set_options(timeout=TIMEOUT)


class BrowserCase(StaticLiveServerTestCase):

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        with ExitStack() as cleanup:
            previous = os.environ.get(ASYNC_UNSAFE)
            if previous is None:
                cleanup.callback(os.environ.pop, ASYNC_UNSAFE, None)
            else:
                cleanup.callback(os.environ.__setitem__, ASYNC_UNSAFE,
                                 previous)
            os.environ[ASYNC_UNSAFE] = "true"
            playwright = cleanup.enter_context(sync_playwright())
            cls.browser = playwright.chromium.launch()
            cleanup.callback(cls.browser.close)
            cls._browser_cleanup = cleanup.pop_all()
            cls.addClassCleanup(cls._browser_cleanup.close)

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls._browser_cleanup.close()
        finally:
            super().tearDownClass()

    def setUp(self) -> None:
        super().setUp()
        self.context = self.browser.new_context(
            base_url=self.live_server_url, locale="de-DE",
            timezone_id=settings.TIME_ZONE,
            viewport={"width": 1440, "height": 1000})
        self.addCleanup(self.context.close)
        self.context.set_default_timeout(TIMEOUT)
        self.context.tracing.start(screenshots=True, snapshots=True)
        self.addCleanup(self._finish_trace)
        self.page = self.context.new_page()
        self.page.bring_to_front()
        self.user = make_user("klar", "KL")
        self.sign_in(self.context, self.user)

    def _finish_trace(self) -> None:
        # pytest's unittest adapter records failures in _excinfo before
        # tearDown and cleanups. unittest's own result uses two lists.
        result = self._outcome.result
        failures = (
            getattr(result, "_excinfo", ())
            or [case for kind in ("errors", "failures")
                for case, _ in getattr(result, kind, ()) if case is self])
        if failures:
            directory = RESULTS / self.id()
            directory.mkdir(parents=True, exist_ok=True)
            if self.context.pages:
                with suppress(Error):
                    self.context.pages[0].screenshot(
                        path=directory / "screenshot.png", timeout=3000)
            self.context.tracing.stop(path=directory / "trace.zip")
        else:
            self.context.tracing.stop()

    def sign_in(self, context: BrowserContext,
                user: AbstractBaseUser) -> None:
        client = Client()
        client.force_login(user)
        session = client.cookies[settings.SESSION_COOKIE_NAME]
        context.add_cookies([{
            "name": session.key, "value": session.value,
            "domain": self.host, "path": "/lab/",
        }])

    def mark_document(self) -> None:
        self.page.evaluate("window.__noReload = true")

    def assert_same_document(self) -> None:
        self.assertIs(self.page.evaluate("window.__noReload"), True)

    def open_form(self, title: str) -> Locator:
        self.page.get_by_role("link", name=title, exact=True).click()
        dialog = self.page.get_by_role("dialog", name=title, exact=True)
        expect(dialog).to_be_visible()
        return self.page.locator("#lab-dialog")


def save(dialog: Locator, name: str = "Speichern") -> Locator:
    return dialog.get_by_role("button", name=name, exact=True)


def choice(scope: Locator, field_id: str) -> Locator:
    return scope.locator(f'[id="{field_id}-ts-control"]')


def picker_options(picker: Locator) -> Locator:
    list_id = picker.get_attribute("aria-controls")
    assert list_id, "the picker does not identify its list"
    return picker.page.locator(f'[id="{list_id}"]')


def choose(picker: Locator, label: str) -> None:
    picker.press("ArrowDown")
    picker_options(picker).get_by_role("option", name=label).click()


def selected_option(picker: Locator, label: str) -> Locator:
    return picker.locator("..").get_by_text(label, exact=True)
