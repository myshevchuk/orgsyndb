"""Tests of the page shell and the interface language (web-app: Page
shell, Interface language)."""

import html
import json
import re
from datetime import date
from pathlib import Path

from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.test import SimpleTestCase, TestCase, override_settings

from orgsyndb_web.context_processors import GROUPS, navigation

from . import (HTMX, SHELL_SCRIPT, SRC, STIMULUS, Element, make_item,
               make_order, make_user, make_vessel, page, shell_scripts,
               substance_for, table, order_url, ticking, berlin)
from . import navigation_support as ns
from .demo_support import SeededCase

STYLESHEETS = ["tokens.css", "base.css", "screen.css", "print.css"]
REMOVED_LINKS = ("/help/", "/collection/")
OLD_PREFIX = "/lab/"
REMOVED_HTMX_SETTINGS = {
    "allowEval", "historyCacheSize", "refreshOnHistoryMiss",
    "includeIndicatorStyles",
}
INHERITED_LIST_ATTRIBUTES = {
    **dict.fromkeys(("item-head", "stock-entries"), {
        "hx-target", "hx-select", "hx-select-oob", "hx-swap",
        "hx-push-url", "hx-sync",
    }),
    **dict.fromkeys(("item-rows", "lot-rows"), {
        "hx-target", "hx-swap", "hx-sync", "hx-indicator",
    }),
}


class ShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.order = make_order(cls.kl, substance="CH-0012")

    def shell(self, signed_in: bool, path: str = "/orders/") -> Element:
        if signed_in:
            self.client.force_login(self.kl)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def nav_links(self, root: Element) -> tuple[Element, list[Element]]:
        header = root.find("header", cls="site-header")
        self.assertIsNotNone(header)
        return header, header.find("nav").find_all("a")

    def test_stylesheets_in_order(self) -> None:
        """Scenario: Shell (stylesheets)."""
        for signed_in in (True, False):
            with self.subTest(signed_in=signed_in):
                self.client.logout()
                root = self.shell(signed_in)
                links = [e for e in root.find_all("link")
                         if e.get("rel") == "stylesheet"]
                self.assertEqual(
                    [e.get("href") for e in links],
                    [f"/static/site/{n}" for n in STYLESHEETS]
                    + ["/static/tom-select/tom-select.css",
                       "/static/lab.css"])
                media = {e.get("href").rsplit("/", 1)[1]: e.get("media")
                         for e in links}
                self.assertEqual(media["screen.css"], "screen")
                self.assertEqual(media["print.css"], "print")

    def test_navigation(self) -> None:
        """Scenario: Shell (title, no search form and navigation)."""
        for signed_in in (True, False):
            with self.subTest(signed_in=signed_in):
                self.client.logout()
                root = self.shell(signed_in)
                self.assert_skip_link(root)
                header, links = self.nav_links(root)
                ns.shown(root)
                self.assertEqual(ns.nav(root).get("aria-label"),
                                 ns.NAV_LABEL["de"])
                title = header.find("a", cls="site-title")
                self.assertIsNotNone(title)
                self.assertEqual((title.get("href"), title.text()),
                                 ("/", "OrgSynDB"))
                self.assertEqual(header.find_all("form", cls="site-search"),
                                 [])
                hrefs = {a.get("href") for a in links}
                self.assertEqual(hrefs & set(REMOVED_LINKS), set())
                self.assertFalse(
                    [h for h in hrefs if h and h.startswith(OLD_PREFIX)])

    def test_one_navigation_across_linked_pages(self) -> None:
        """Scenario: One navigation."""
        defined = [sorted(link.url for link in group) for _, group in GROUPS]
        for link in ns.links():
            path = link.url
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200, path)
                root = page(response)
                self.assertEqual(ns.nav(root).get("aria-label"),
                                 ns.NAV_LABEL["de"])
                shown = ns.shown(root)
                self.assertCountEqual(
                    [sorted(hrefs) for _, hrefs in shown], defined)
                hrefs = [href for _, urls in shown for href in urls]
                self.assertFalse(set(hrefs).intersection(REMOVED_LINKS))
                self.assertFalse([h for h in hrefs if h.startswith(
                    OLD_PREFIX)])
                ns.assert_current(self, response, path)

    def test_current_link_on_forms(self) -> None:
        """Scenario: Current link on pages inside linked sections."""
        paths = (order_url(self.order), order_url(self.order, "edit"),
                 "/orders/new/", "/procedures/new/", "/sequences/new/",
                 "/registry/groups/new/", "/journal/new/")
        self.client.force_login(self.kl)
        for path in paths:
            with self.subTest(path=path):
                ns.assert_current(self, self.client.get(path), path)

    def test_an_account_page_marks_nothing(self) -> None:
        self.client.force_login(self.kl)
        response = self.client.get("/accounts/password/")
        self.assertEqual(ns.marks(page(response)), [])

    def test_signed_in_state(self) -> None:
        """Scenario: Shell (sign-in state)."""
        header, _ = self.nav_links(self.shell(True))
        self.assertIn("KL", header.text())
        forms = [f for f in header.find_all("form")
                 if f.get("action") == "/accounts/logout/"]
        self.assertEqual(len(forms), 1)
        self.assertEqual(forms[0].get("method", "").lower(), "post")
        self.assertIsNotNone(forms[0].find("button"))
        self.assertFalse([a for a in header.find_all("a")
                          if a.text() == "Anmelden"])

    def test_signed_out_state(self) -> None:
        header, _ = self.nav_links(self.shell(False))
        links = [a for a in header.find_all("a") if a.text() == "Anmelden"]
        self.assertEqual(len(links), 1)
        self.assertTrue(links[0].get("href").startswith(
            "/accounts/login/"))
        self.assertFalse([f for f in header.find_all("form")
                          if f.get("action") == "/accounts/logout/"])

    def test_scripts_from_the_applications_files(self) -> None:
        """Scenario: Scripts from the application's files (web-app:
        Scripts)."""
        menu = [link.url for link in ns.links()]
        self.client.force_login(self.kl)
        for path in [*menu, order_url(self.order), order_url(self.order,
                                                             "edit")]:
            with self.subTest(path=path):
                self.assert_scripts(self.client.get(path))
        self.client.logout()
        with self.subTest(path="/accounts/login/", signed_in=False):
            self.assert_scripts(self.client.get("/accounts/login/"))

    def assert_scripts(self, response: HttpResponse) -> None:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for script in root.find_all("script"):
            self.assertNotIn("/idiomorph/", script.get("src") or "")
            self.assertTrue(script.get("src", "").startswith("/static/"),
                            script.get("src"))
            self.assertEqual(script.text(), "")
        for element in root.walk():
            for name in element.attrs:
                self.assertFalse(
                    name.startswith(("on", "hx-on", "data-hx-on")),
                    f"<{element.tag}> carries {name}")
            self.assertNotIn("hx-ext", element.attrs)
            self.assertNotIn("hx-disabled-elt", element.attrs)
            inherited = {name.removesuffix(":inherited")
                         for name in element.attrs
                         if name.endswith(":inherited")}
            allowed = INHERITED_LIST_ATTRIBUTES.get(element.get("id"), set())
            self.assertLessEqual(inherited, allowed)
            for attr in ("hx-swap", "data-hx-swap", "hx-swap:inherited"):
                if attr in element.attrs:
                    style = element.attrs[attr].partition(" ")[0]
                    self.assertFalse(style.startswith("morph"), style)
        ShellTests.assert_htmx_config(self, root)

    def test_the_htmx_configuration(self) -> None:
        """Scripts and Live lists: configure htmx 4 history and swaps."""
        self.assert_htmx_config(self.shell(signed_in=True))

    def assert_htmx_config(self, root: Element) -> None:
        config = root.find("meta", attrs={"name": "htmx-config"})
        self.assertIsNotNone(config, "no meta htmx-config")
        htmx_config = json.loads(config.get("content"))
        self.assertEqual(htmx_config.get("history"), "reload")
        self.assertIs(htmx_config.get("includeIndicatorCSS"), False)
        self.assertEqual(htmx_config.get("noSwap"), [204, 304, "4xx", "5xx"])
        self.assertEqual(REMOVED_HTMX_SETTINGS & htmx_config.keys(), set())

    def test_the_sidebar_toggle(self) -> None:
        for signed_in, language in ((False, "de"), (True, "en")):
            with self.subTest(signed_in=signed_in, language=language):
                with override_settings(ORGSYNDB_LANGUAGE=language):
                    header = self.shell(signed_in).find(
                        "header", cls="site-header")
                toggles = header.find_all("button",
                                          attrs={"data-sidebar-toggle": True})
                self.assertEqual(len(toggles), 1)
                self.assertEqual(
                    (toggles[0].get("type"), toggles[0].get("aria-expanded"),
                     toggles[0].text()),
                    ("button", "true", ns.SIDEBAR_TOGGLE[language]))
                brand = toggles[0].parent
                self.assertIn("site-brand", brand.classes)
                self.assertEqual(
                    [c.tag for c in brand.children if not isinstance(c, str)],
                    ["button", "a"])

    def test_shell_uses_no_hx_ext(self) -> None:
        """Page shell: the page uses htmx's built-in morph swaps."""
        for signed_in in (True, False):
            with self.subTest(signed_in=signed_in):
                self.client.logout()
                root = self.shell(signed_in)
                shell_scripts(root)
                body = root.find("body")
                self.assertIsNotNone(body)
                self.assertNotIn("hx-ext", body.attrs)

    def test_every_page_carries_the_shell(self) -> None:
        paths = [order_url(self.order), "/orders/new/",
                 order_url(self.order, "edit"), "/accounts/password/"]
        self.client.force_login(self.kl)
        for path in paths:
            with self.subTest(path=path):
                self.assert_shell(self.client.get(path))
        self.client.logout()
        with self.subTest(path="/accounts/login/"):
            self.assert_shell(self.client.get("/accounts/login/"))

    def assert_skip_link(self, root: Element) -> None:
        """Every page outside the admin holds a skip link to ``#main``
        and one ``main`` element with ``id="main"``."""
        links = [a for a in root.find_all("a") if a.get("href") == "#main"]
        self.assertEqual(len(links), 1, links)
        self.assertTrue(links[0].text().strip())
        mains = root.find_all("main")
        self.assertEqual(len(mains), 1, mains)
        self.assertEqual(mains[0].get("id"), "main")
        elements = list(root.walk())
        self.assertLess(elements.index(links[0]), elements.index(mains[0]))

    def assert_shell(self, response: HttpResponse) -> None:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assert_skip_link(root)
        self.assertIsNotNone(root.find("header", cls="site-header"))
        body = root.find("body")
        self.assertIsNotNone(body)
        self.assertNotIn("hx-ext", body.attrs)
        hrefs = [e.get("href") for e in root.find_all("link")
                 if e.get("rel") == "stylesheet"]
        self.assertEqual(hrefs[-1], "/static/lab.css")
        self.assertEqual(len(hrefs), 6)


# Required pages, independent of the sidebar and the tabs it exposes.
MAIN_LIST_PATHS = (
    "/orders/", "/planning/", "/procedures/", "/sequences/", "/registry/",
    "/inventory/end-products/", "/inventory/end-products/bulk/",
    "/inventory/end-products/articles/", "/inventory/deliveries/",
    "/inventory/intermediates/", "/inventory/chemicals/",
    "/inventory/batches/", "/inventory/vessels/",
)
VOCABULARY_PATHS = (
    "/registry/chemical-classes/", "/registry/groups/",
    "/registry/projects/", "/registry/reaction-types/",
    "/registry/article-categories/", "/registry/recipients/",
    "/registry/suppliers/", "/registry/storage-places/",
)
REQUIRED_DESTINATIONS = (
    "/", "/journal/", "/maintenance/", "/inventory/deliveries/open/",
    *MAIN_LIST_PATHS, *VOCABULARY_PATHS,
)


class NavigationTests(SeededCase):

    def test_everything_is_reachable(self) -> None:
        """Scenario: Everything is reachable."""
        root = self.get("/")
        linked = {href for _, hrefs in ns.shown(root) for href in hrefs}
        visited = set()
        sectional = set()
        for path in sorted(linked):
            with self.subTest(link=path):
                root = self.get(path)
                visited.add(path)
                for section in root.find("main").find_all("nav"):
                    sectional.update(a.get("href")
                                     for a in section.find_all("a"))
        for path in sorted(sectional - visited):
            with self.subTest(section_link=path):
                self.get(path)
                visited.add(path)
        self.assertEqual(set(REQUIRED_DESTINATIONS) - visited, set())


    def test_delivery_pages_mark_the_deliveries_section(self) -> None:
        from inventory.models import DeliveryNote

        opens = "/inventory/deliveries/open/"
        for path, current in (
                (opens, "page"),
                ("/inventory/deliveries/", "true"),
                (f"/inventory/deliveries/{DeliveryNote.objects.first().pk}/",
                 "true")):
            with self.subTest(path=path):
                nav = ns.nav(self.get(path))
                link = nav.find("a", href=opens)
                self.assertIsNotNone(link)
                self.assertEqual(link.text(), "Lieferungen")
                self.assertEqual(link.get("aria-current"), current)
                self.assertIsNone(
                    nav.find("a", href="/inventory/end-products/")
                    .get("aria-current"))

    def test_every_lab_page_lies_in_a_section(self) -> None:
        """Scenario: Every lab page lies in a section."""
        from collection.models import Procedure, Sequence
        from inventory.models import Batch, DeliveryNote, Item, Vessel
        from journal.models import Notebook
        from registry.models import Substance
        from tasks.models import Order

        item = Item.objects.first()
        records = (
            f"/journal/{Notebook.objects.first().code}/",
            f"/registry/substances/{Substance.objects.first().pk}/",
            f"/procedures/{Procedure.objects.first().key}/",
            f"/sequences/{Sequence.objects.first().key}/",
            order_url(Order.objects.first()),
            f"/inventory/articles/{item.article.substance_id}/",
            f"/inventory/items/{item.pk}/",
            f"/inventory/deliveries/{DeliveryNote.objects.first().pk}/",
            f"/inventory/batches/{Batch.objects.first().pk}/",
            f"/inventory/vessels/{Vessel.objects.first().pk}/",
        )
        for path in (*REQUIRED_DESTINATIONS, *records):
            with self.subTest(path=path):
                ns.assert_current(self, self.client.get(path), path)


class InventoryShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")

    def setUp(self) -> None:
        self.enterContext(ticking(berlin(2026, 11, 4, 8)))
        self.item = make_item(self.kl, "CH-0012", quantity=5)
        self.vessel = make_vessel(self.kl, article="CH-0012")

    def paths(self) -> list[str]:
        return ["/inventory/batches/",
                "/inventory/vessels/",
                "/inventory/deliveries/",
                f"/inventory/items/{self.item.pk}/",
                f"/inventory/batches/{self.vessel.batch_id}/",
                f"/inventory/vessels/{self.vessel.pk}/",
                f"/inventory/vessels/{self.vessel.pk}/transfer/",
                f"/inventory/batches/{self.vessel.batch_id}/vessels/new/",
                "/inventory/end-products/new/",
                "/inventory/deliveries/new/",
                "/inventory/batches/new/",
                f"/inventory/items/{self.item.pk}/fill/",
                f"/inventory/items/{self.item.pk}/edit/"]

    def test_every_page_under_the_inventory_marks_its_section(self) -> None:
        self.client.force_login(self.kl)
        paths = ["/inventory/end-products/", "/inventory/end-products/bulk/",
                 "/inventory/intermediates/", "/inventory/chemicals/",
                 *self.paths()]
        for path in paths:
            with self.subTest(path=path):
                ns.assert_current(self, self.client.get(path), path)

    def test_the_inventory_pages_carry_the_shell(self) -> None:
        self.client.force_login(self.kl)
        for path in ["/inventory/end-products/", *self.paths()]:
            with self.subTest(path=path):
                response = self.client.get(path)
                root = page(response)
                ShellTests.assert_skip_link(self, root)
                shell_scripts(root)
                self.assertNotIn("hx-ext", root.find("body").attrs)
                self.assertIsNotNone(root.find("header", cls="site-header"))
                hrefs = [e.get("href") for e in root.find_all("link")
                         if e.get("rel") == "stylesheet"]
                self.assertEqual(
                    hrefs, [f"/static/site/{n}" for n in STYLESHEETS]
                    + ["/static/tom-select/tom-select.css",
                       "/static/lab.css"])

    def test_scripts_on_every_page(self) -> None:
        """Scenario: Scripts on every page."""
        for path in ("/inventory/end-products/",
                     f"/inventory/items/{self.item.pk}/",
                     "/planning/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                shell_scripts(page(response))

    def test_the_script_is_collected(self) -> None:
        self.assertIsNotNone(finders.find("lab.js"))

    def test_the_message_shows_above_the_content(self) -> None:
        self.client.force_login(self.kl)
        done = self.client.post(
            "/inventory/items/%d/edit/" % self.item.pk,
            {"note": "Neu", "status": "active"},
            follow=True)
        root = page(done)
        self.assertIsNotNone(root.find("ul", cls="lab-messages"))


class PlanningShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")

    def test_the_planning_list_marks_its_section(self) -> None:
        for path in ("/planning/", "/planning/?all=1"):
            with self.subTest(path=path):
                response = self.client.get(path)
                ns.assert_current(self, response, path)

    def test_the_planning_list_carries_the_shell(self) -> None:
        for signed_in in (False, True):
            if signed_in:
                self.client.force_login(self.kl)
            with self.subTest(signed_in=signed_in):
                response = self.client.get("/planning/")
                root = page(response)
                ShellTests.assert_skip_link(self, root)
                shell_scripts(root)
                self.assertNotIn("hx-ext", root.find("body").attrs)
                self.assertIsNotNone(root.find("header", cls="site-header"))
                hrefs = [e.get("href") for e in root.find_all("link")
                         if e.get("rel") == "stylesheet"]
                self.assertEqual(
                    hrefs, [f"/static/site/{n}" for n in STYLESHEETS]
                    + ["/static/tom-select/tom-select.css",
                       "/static/lab.css"])


class RegistryShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.substance = substance_for("CH-0012")

    def test_the_registry_pages_mark_their_section(self) -> None:
        self.client.force_login(self.kl)
        for path in ("/registry/",
                     f"/registry/substances/{self.substance.pk}/",
                     f"/registry/substances/{self.substance.pk}/edit/",
                     "/registry/substances/new/",
                     "/registry/groups/",
                     "/registry/groups/new/",
                     "/registry/chemical-classes/",
                     "/registry/projects/",
                     "/registry/reaction-types/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                ns.assert_current(self, response, path)

    def test_the_registry_pages_carry_the_shell(self) -> None:
        for path in ("/registry/", "/registry/groups/",
                     f"/registry/substances/{self.substance.pk}/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                root = page(response)
                ShellTests.assert_skip_link(self, root)
                shell_scripts(root)
                self.assertNotIn("hx-ext", root.find("body").attrs)
                self.assertIsNotNone(root.find("header", cls="site-header"))
                hrefs = [e.get("href") for e in root.find_all("link")
                         if e.get("rel") == "stylesheet"]
                self.assertEqual(
                    hrefs, [f"/static/site/{n}" for n in STYLESHEETS]
                    + ["/static/tom-select/tom-select.css",
                       "/static/lab.css"])


class StaticFilesTests(SimpleTestCase):

    def test_the_sites_stylesheets_are_collected(self) -> None:
        for name in STYLESHEETS:
            with self.subTest(name=name):
                found = finders.find(f"site/{name}")
                self.assertTrue(found, f"site/{name} is not found")
                self.assertEqual(
                    Path(found).resolve(),
                    (SRC / "orgsyndb_web" / "static"
                     / "site" / name).resolve())

    def test_the_applications_stylesheet_is_collected(self) -> None:
        self.assertTrue(finders.find("lab.css"))

    def test_htmx_kept_with_its_licence(self) -> None:
        """Scenario: htmx kept with its licence (web-app: Scripts)."""
        found = finders.find(HTMX.removeprefix("/static/"))
        self.assertTrue(found, f"{HTMX} is not found")
        self.assertTrue((Path(found).parent / "LICENSE").is_file())

    def test_idiomorph_is_absent_from_static_files(self) -> None:
        """Scripts: htmx supplies morphing without an idiomorph bundle."""
        paths = {path for finder in finders.get_finders()
                 for path, _ in finder.list([])}
        self.assertFalse(any(path.startswith("idiomorph/") for path in paths))

    def test_stimulus_kept_with_its_licence(self) -> None:
        """Scenario: Stimulus kept with its licence (web-app: Scripts)."""
        found = finders.find(STIMULUS.removeprefix("/static/"))
        self.assertTrue(found, f"{STIMULUS} is not found")
        self.assertTrue((Path(found).parent / "LICENSE").is_file())

    def test_the_sites_script_is_collected(self) -> None:
        found = finders.find(SHELL_SCRIPT.removeprefix("/static/"))
        self.assertTrue(found, f"{SHELL_SCRIPT} is not found")
        self.assertEqual(
            Path(found).resolve(),
            (SRC / "orgsyndb_web" / "static"
             / "site" / "site.js").resolve())


class ScriptsHelperTests(SimpleTestCase):
    """Unit tests for the morph swap check in ``ShellTests.assert_scripts``."""

    def _page_with_swap(self, attr: str, value: str) -> HttpResponse:
        escaped = html.escape(value, quote=True)
        config = json.dumps({
            "history": "reload",
            "includeIndicatorCSS": False,
            "noSwap": [204, 304, "4xx", "5xx"],
        })
        return HttpResponse(
            "<html><head>"
            f"<meta name='htmx-config' content='{config}'>"
            f'</head><body><div {attr}="{escaped}"></div></body></html>')

    def test_assert_scripts_rejects_disallowed_morph_swaps(self) -> None:
        for attr in ("hx-swap", "data-hx-swap"):
            for value in ("morph", "morph:outerHTML", "morph:innerHTML",
                          "morph:outerHTML scroll:top"):
                with self.subTest(attr=attr, value=value):
                    with self.assertRaises(AssertionError):
                        ShellTests.assert_scripts(
                            self, self._page_with_swap(attr, value))

    def test_assert_scripts_allows_standard_morph_swaps(self) -> None:
        for attr in ("hx-swap", "data-hx-swap"):
            for value in ("outerMorph", "innerMorph", "outerMorph scroll:top",
                          "outerHTML"):
                with self.subTest(attr=attr, value=value):
                    ShellTests.assert_scripts(
                        self, self._page_with_swap(attr, value))


class LanguageTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.order = make_order(cls.kl, substance="X", started=date(2026, 11,
                                                                   3))

    def language(self, path: str = "/orders/") -> str:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return page(response).find("html").get("lang")

    def test_german_site(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="de"):
            response = self.client.get("/orders/?state=all")
        root = page(response)
        self.assertEqual(root.find("html").get("lang"), "de")
        self.assertEqual(response["Content-Language"], "de")
        header, rows = table(root)
        self.assertEqual(rows[0]["Beginn"].text(), "03.11.2026")

    def test_english_site(self) -> None:
        """Scenario: English site."""
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            response = self.client.get("/orders/?state=all")
        root = page(response)
        self.assertEqual(root.find("html").get("lang"), "en")
        self.assertEqual(response["Content-Language"], "en")
        self.assertEqual(ns.nav(root).get("aria-label"), ns.NAV_LABEL["en"])
        self.assert_group_labels(root, "en")
        header = root.find("header", cls="site-header")
        self.assertEqual([a.text() for a in header.find_all("a")
                          if a.get("href", "").startswith(
                              "/accounts/login/")], ["Sign in"])
        header, rows = table(root)
        self.assertEqual(rows[0]["Started"].text(), "2026-11-03")

    def test_english_site_dates_on_the_order_page(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.assertIn("2026-11-03",
                          page(self.client.get(order_url(self.order))).text())

    def test_german_site_dates_on_the_order_page(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="de"):
            self.assertIn("03.11.2026",
                          page(self.client.get(order_url(self.order))).text())

    def test_german_by_default(self) -> None:
        """Scenario: German by default."""
        response = self.client.get("/orders/")
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertEqual(root.find("html").get("lang"), "de")
        self.assertEqual(response["Content-Language"], "de")
        self.assert_group_labels(root, "de")

    def assert_group_labels(self, root: Element, language: str) -> None:
        self.assertCountEqual(
            [(label, sorted(hrefs)) for label, hrefs in ns.shown(root)],
            [(group["label"], sorted(link["url"] for link in group["links"]))
             for group in navigation("/orders/", language)])

    def test_sign_in_page_speaks_the_language(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            root = page(self.client.get("/accounts/login/"))
        self.assertEqual(root.find("html").get("lang"), "en")
        header = root.find("header", cls="site-header")
        self.assertIn("Sign in", [a.text() for a in header.find_all("a")])

    def test_admin_index_shows_collection_as_sammlung(self) -> None:
        """Requirement: Interface language (the admin index in German
        shows the collection app as `Sammlung`)."""
        staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        self.client.force_login(staff)
        with override_settings(ORGSYNDB_LANGUAGE="de"):
            response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        root = page(response)
        links = [a for a in root.find_all("a")
                 if a.get("href") == "/admin/collection/"]
        self.assertEqual(len(links), 1, links)
        self.assertEqual(links[0].text(), "Sammlung")
