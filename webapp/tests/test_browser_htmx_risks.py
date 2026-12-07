"""Browser coverage for live lists, dialog navigation and scripts."""

import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Request, expect

from . import make_article, make_category, make_item, make_substance
from .browser_support import BrowserCase, choice, choose, save
from .inventory_support import ARTICLES, LIST, item_url


@pytest.mark.browser
class HtmxRiskBrowserTests(BrowserCase):

    def test_changed_consumption_dialog_guards_quarter_links(self) -> None:
        """Form dialogs: a quarter link asks before discarding input."""
        item = make_item(self.user, name="Zimtsäure")
        self.page.goto(item_url(item))
        table = self.page.locator(".widget--consumption")
        table.locator(".consumption-table tbody a").first.press("Enter")
        dialog = self.page.locator("#lab-dialog")
        heading = dialog.locator(".lab-quarter")
        expect(heading).to_be_visible()
        original = heading.inner_text()
        count = dialog.locator("#id_count")
        count.fill("23")
        quarter = dialog.locator(".consumption-table tbody a").nth(1)
        href = quarter.get_attribute("href")
        self.assertIsNotNone(href)
        params = parse_qs(urlsplit(href).query)
        keep = dialog.get_by_role("button", name="Weiter bearbeiten")
        discard = dialog.get_by_role("button", name="Änderungen verwerfen")
        requests: list[Request] = []

        def record(request: Request) -> None:
            if urlsplit(request.url).path == item_url(item, "consumption"):
                requests.append(request)

        self.page.on("request", record)
        for dismiss in ("keep", "escape"):
            quarter.press("Enter")
            expect(keep).to_be_focused()
            self.assertEqual(len(requests), 0)
            if dismiss == "keep":
                keep.click()
            else:
                self.page.keyboard.press("Escape")
            expect(keep).to_be_hidden()
            expect(heading).to_have_text(original)
            expect(count).to_have_value("23")
            self.page.wait_for_load_state("networkidle")
            self.assertEqual(len(requests), 0)

        quarter.press("Enter")
        expect(keep).to_be_focused()
        self.assertEqual(len(requests), 0)
        discard.click()
        other_quarter = f"Q{params['quarter'][0]} {params['year'][0]}"
        self.assertNotEqual(other_quarter, original)
        expect(heading).to_have_text(other_quarter)
        expect(count).not_to_have_value("23")
        self.assertEqual(len(requests), 1)
        self.assertEqual(urlsplit(requests[0].url).query, urlsplit(href).query)

    def test_record_back_link_after_edit(self) -> None:
        """Back links: saving a record keeps the originating list entry."""
        substance = make_substance("zimt", "Zimtsäure")
        make_article(substance, "CH-0001", user=self.user)
        make_article(make_substance("aceton", "Aceton"), "CH-0002",
                     user=self.user)
        make_category(label_de="Ester")
        address = f"{ARTICLES}?q=zimt&selected=zimt"
        self.page.goto(address)
        self.page.get_by_title("Details, Tabelle größer").click()
        self.page.locator("#item-detail").get_by_role(
            "link", name="Artikelseite öffnen").click()
        expect(self.page).to_have_url(re.compile(r"/inventory/articles/zimt/"))
        self.page.get_by_role("link", name="Bearbeiten", exact=True).click()
        dialog = self.page.locator("#lab-dialog")
        expect(dialog).to_be_visible()
        choose(choice(dialog, "id_category"), "Ester")
        save(dialog).click()
        expect(dialog).to_be_hidden()
        expect(self.page.locator(".badge--class")).to_have_text("Ester")

        self.page.locator("p.lab-back a").click()
        expect(self.page).to_have_url(self.live_server_url + address)
        expect(self.page.locator("#filter-q")).to_have_value("zimt")
        rows = self.page.locator("#item-rows tr[data-item]")
        expect(rows).to_have_count(1)
        expect(rows).to_have_attribute("aria-current", "true")
        expect(rows).to_contain_text("Zimtsäure")

    def test_item_reset_after_live_typing(self) -> None:
        """Live inventory lists: Reset clears the search and its results."""
        make_item(self.user, "CH-0001", name="Zimtsäure")
        make_item(self.user, "CH-0002", name="Aceton")
        self.page.goto(LIST)
        self.mark_document()
        search = self.page.locator("#filter-q")
        rows = self.page.locator("#item-rows tr[data-item]")
        search.fill("zimt")
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text("Zimtsäure")
        expect(self.page).to_have_url(re.compile(r"[?&]q=zimt\b"))

        self.page.get_by_role("link", name="Zurücksetzen").click()
        expect(search).to_have_value("")
        expect(rows).to_have_count(2)
        expect(rows.filter(has_text="Aceton")).to_be_visible()
        self.assertNotIn("q", parse_qs(urlsplit(self.page.url).query))
        self.assert_same_document()

    def test_item_reset_after_choosing_a_category(self) -> None:
        """Live inventory lists: Reset clears a chosen category too."""
        esters = make_category(label_de="Ester")
        make_item(self.user, "CH-0001", name="Zimtsäure", category=esters)
        make_item(self.user, "CH-0002", name="Aceton")
        self.page.goto(LIST)
        self.mark_document()
        control = self.page.locator("#filter-category")
        rows = self.page.locator("#item-rows tr[data-item]")
        control.select_option(label="Ester")
        expect(rows).to_have_count(1)

        self.page.get_by_role("link", name="Zurücksetzen").click()
        expect(rows).to_have_count(2)
        expect(control).to_have_value("")
        self.assertNotIn("category",
                         parse_qs(urlsplit(self.page.url).query))
        self.assert_same_document()

    def test_failed_filter_keeps_the_address(self) -> None:
        """Live lists: an error answer neither swaps nor moves the
        address."""
        category = make_category(label_de="Ester")
        make_article(make_substance("zimt", "Zimtsäure"), "CH-0001",
                     category, self.user)
        make_article(make_substance("aceton", "Aceton"), "CH-0002",
                     user=self.user)
        self.page.goto(ARTICLES)
        self.mark_document()
        rows = self.page.locator("#item-rows tr[data-item]")
        expect(rows).to_have_count(2)
        self.page.route(re.compile(r".*[?&]category=esters\b.*"),
                        lambda route: route.fulfill(status=500, body="x"))
        self.await_request_end()
        self.page.locator("#filter-category").select_option(label="Ester")
        self.page.wait_for_function("window.__requestEnded")
        expect(rows).to_have_count(2)
        expect(self.page).to_have_url(self.live_server_url + ARTICLES)
        self.assert_same_document()

    def test_failed_row_keeps_the_address(self) -> None:
        """Live lists: a row whose details fail leaves the address."""
        make_article(make_substance("zimt", "Zimtsäure"), "CH-0001",
                     user=self.user)
        make_article(make_substance("aceton", "Aceton"), "CH-0002",
                     user=self.user)
        self.page.goto(ARTICLES)
        self.mark_document()
        rows = self.page.locator("#item-rows tr[data-item]")
        expect(rows).to_have_count(2)
        self.page.route(re.compile(r".*/articles/aceton/$"),
                        lambda route: route.fulfill(status=500, body="x"))
        self.await_request_end()
        rows.nth(1).click()
        self.page.wait_for_function("window.__requestEnded")
        expect(self.page).to_have_url(self.live_server_url + ARTICLES)
        self.assert_same_document()

    def test_typing_during_reset_keeps_the_text(self) -> None:
        """Live inventory lists: text typed while Reset runs stays, and
        the other controls follow the response."""
        esters = make_category(label_de="Ester")
        make_item(self.user, "CH-0001", name="Zimtsäure", category=esters)
        make_item(self.user, "CH-0002", name="Aceton")
        self.page.clock.install()
        self.page.goto(LIST)
        control = self.page.locator("#filter-category")
        search = self.page.locator("#filter-q")
        rows = self.page.locator("#item-rows tr[data-item]")
        control.select_option(label="Ester")
        expect(rows).to_have_count(1)
        held = []
        self.page.route(
            lambda url: urlsplit(url).path == LIST
            and "category" not in url, lambda route: held.append(route))
        self.await_request_end()
        self.page.get_by_role("link", name="Zurücksetzen").click()
        self.page.wait_for_function("window.__requestStarted")
        search.press_sequentially("z")
        while not held:
            self.page.wait_for_timeout(20)
        held[0].continue_()
        self.page.wait_for_function("window.__requestEnded")
        expect(rows).to_have_count(2)
        expect(control).to_have_value("")
        expect(search).to_have_value("z")

    def await_request_end(self) -> None:
        """Mark when the next htmx request starts and when it ends."""
        # Only the end of the request that starts after this call counts:
        # an earlier one can still be finishing.
        self.page.evaluate("""() => {
          window.__requestStarted = window.__requestEnded = false;
          let started = null;
          document.addEventListener("htmx:before:request", (event) => {
            started ??= event.detail.ctx;
            window.__requestStarted = true;
          });
          document.addEventListener("htmx:finally:request", (event) => {
            if (started && event.detail.ctx === started) {
              window.__requestEnded = true;
            }
          });
        }""")

    def test_older_debounced_search_does_not_undo_sort(self) -> None:
        """Live lists: a newer sort cancels a pending search."""
        make_article(make_substance("zimt", "Zimtsäure"), "CH-0001",
                     user=self.user)
        make_article(make_substance("aceton", "Aceton"), "CH-0002",
                     user=self.user)
        self.page.clock.install()
        self.page.goto(ARTICLES)
        self.mark_document()
        rows = self.page.locator("#item-rows tr[data-item]")
        expect(rows.first).to_contain_text("Zimtsäure")
        queries = []

        def record(request: Request) -> None:
            url = urlsplit(request.url)
            if url.path == ARTICLES:
                queries.append(parse_qs(url.query))

        self.page.on("request", record)
        # Dispatch both user actions in one browser turn so the debounce
        # cannot expire before the click reaches the page.
        name = self.page.get_by_role("columnheader", name="Name")
        name.get_by_role("link").evaluate('''link => {
          const field = document.getElementById("filter-q");
          field.value = "zimt";
          field.dispatchEvent(new Event("input", {bubbles: true}));
          link.click();
        }''')
        self.page.clock.run_for(250)
        self.page.wait_for_load_state("networkidle")
        expect(name).to_have_attribute("aria-sort", "ascending")
        expect(rows).to_have_count(2)
        expect(rows.first).to_contain_text("Aceton")
        expect(self.page).to_have_url(re.compile(r"[?&]sort=name\b"))
        self.assertEqual([query.get("sort") for query in queries], [["name"]])
        self.assertNotIn("q", queries[0])
        self.assert_same_document()

    def test_back_and_forward_restore_live_filter(self) -> None:
        """Live lists: Back and Forward restore both rows and controls."""
        category = make_category(label_de="Ester")
        make_article(make_substance("zimt", "Zimtsäure"), "CH-0001",
                     category, self.user)
        make_article(make_substance("aceton", "Aceton"), "CH-0002",
                     user=self.user)
        self.page.goto(ARTICLES)
        self.mark_document()
        control = self.page.locator("#filter-category")
        rows = self.page.locator("#item-rows tr[data-item]")
        control.select_option(label="Ester")
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text("Zimtsäure")
        expect(self.page).to_have_url(re.compile(r"[?&]category=esters\b"))
        filtered_address = self.page.url
        self.assert_same_document()

        # History entries reload the page whole (htmx history "reload").
        self.page.go_back()
        expect(self.page).to_have_url(self.live_server_url + ARTICLES)
        expect(control).to_have_value("")
        expect(rows).to_have_count(2)
        expect(rows.filter(has_text="Aceton")).to_be_visible()
        self.assertIsNone(self.page.evaluate("window.__noReload"))
        self.mark_document()
        self.page.go_forward()
        expect(self.page).to_have_url(filtered_address)
        expect(control).to_have_value("esters")
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text("Zimtsäure")
        self.assertIsNone(self.page.evaluate("window.__noReload"))

    def test_htmx_runs_no_code_from_an_attribute(self) -> None:
        """Scripts scenario: htmx runs no code from an attribute."""
        self.page.goto(LIST)
        self.page.route("**/lab/attribute-probe/*",
                        lambda route: route.fulfill(status=204))
        self.page.evaluate('''() => {
          const probes = document.createElement("section");
          probes.innerHTML = `
            <button hx-get="/lab/attribute-probe/vals"
                    hx-vals="js:{probe: (window.probeVals = true)}">
              Values
            </button>
            <button hx-get="/lab/attribute-probe/filter"
                    hx-trigger="click[window.probeFilter=true]">
              Filter
            </button>
            <button hx-get="/lab/attribute-probe/control">Control</button>
          `;
          document.querySelector("main").prepend(probes);
          htmx.process(probes);
        }''')
        self.page.get_by_role("button", name="Values", exact=True).click()
        self.page.get_by_role("button", name="Filter", exact=True).click()
        with self.page.expect_response("**/lab/attribute-probe/control"):
            self.page.get_by_role("button", name="Control", exact=True).click()
        self.assertEqual(self.page.evaluate(
            '["probeVals", "probeFilter"].filter(key => key in window)'), [])
