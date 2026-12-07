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

from . import (HTMX, REPO, SHELL_SCRIPT, STIMULUS, Element, make_item,
               make_task, make_user, make_vessel, page, shell_scripts,
               substance_for, table, task_url, ticking, berlin)
from . import navigation_support as ns

STYLESHEETS = ["tokens.css", "base.css", "screen.css", "print.css"]
REMOVED_LINKS = ("/procedures/", "/sequences/", "/help/", "/lab/collection/")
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
        cls.task = make_task(cls.kl, substance="CH-0012")

    def shell(self, signed_in: bool, path: str = "/lab/tasks/"):
        if signed_in:
            self.client.force_login(self.kl)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def nav_links(self, root):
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
                    [f"/lab/static/site/{n}" for n in STYLESHEETS]
                    + ["/lab/static/tom-select/tom-select.css",
                       "/lab/static/lab.css"])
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
                self.assertEqual(ns.shown(root), ns.expected("de"))
                self.assertEqual(ns.nav(root).get("aria-label"),
                                 ns.NAV_LABEL["de"])
                title = header.find("a", cls="site-title")
                self.assertIsNotNone(title)
                self.assertEqual((title.get("href"), title.text()),
                                 ("/lab/", "OrgSynDB"))
                self.assertEqual(header.find_all("form", cls="site-search"),
                                 [])
                hrefs = {a.get("href") for a in links}
                self.assertEqual(hrefs & set(REMOVED_LINKS), set())

    def test_one_navigation_across_linked_pages(self) -> None:
        """Scenario: One navigation (defined in orgsyndb_web, on every
        page the navigation links)."""
        from orgsyndb_web import context_processors
        for entry in ns.links():
            path = entry["url"]
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200, path)
                root = page(response)
                self.assertEqual(ns.shown(root), ns.expected("de"))
                all_hrefs = {a.get("href") for a in root.find_all("a")}
                self.assertEqual(all_hrefs & set(REMOVED_LINKS), set())
                self.assertEqual(ns.marks(response),
                                 ns.expected_marks(path))
        self.assertTrue(hasattr(context_processors, "navigation"))
        defined = context_processors.navigation("/lab/", "de")
        self.assertEqual(len(defined), 3)

    def test_the_menu_groups_the_lab_by_workflow(self) -> None:
        """Requirement: Navigation (the three groups)."""
        for signed_in in (True, False):
            with self.subTest(signed_in=signed_in):
                self.client.logout()
                shown = ns.shown(self.shell(signed_in))
                self.assertEqual(shown[:2], ns.LAB_MENU["de"])
                self.assertEqual(len(shown), 3)
                self.assertEqual(shown[2][0], "Stammdaten")

    def test_current_link(self) -> None:
        """Scenario: Current link on the application's pages, by route:
        a task's pages lie in the section `Synthese`, and procedures and
        sequences lie in `Vorschriften`."""
        from .collection_support import make_procedure, make_sequence
        planning, registry = ns.PLANNING_LINK, ns.SUBSTANCES_LINK
        procedures = ns.PROCEDURES_LINK
        routes = {
            "/lab/": {"/lab/": "page"},
            "/lab/planning/": {planning: "page"},
            "/lab/tasks/": {planning: "true"},
            task_url(self.task): {planning: "true"},
            task_url(self.task, "edit"): {planning: "true"},
            "/lab/tasks/new/": {planning: "true"},
            procedures: {procedures: "page"},
            "/lab/procedures/new/": {procedures: "true"},
            "/lab/sequences/new/": {procedures: "true"},
            "/lab/registry/": {registry: "page"},
            "/lab/registry/groups/": {"/lab/registry/groups/": "page"},
            "/lab/journal/": {"/lab/journal/": "page"},
            "/lab/journal/new/": {"/lab/journal/": "true"}}
        self.client.force_login(self.kl)
        for path, expected in routes.items():
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(ns.marks(response), expected)
        with self.subTest(path="/lab/procedures/OSDB-0001/"):
            from vocabulary.models import ReactionType
            ReactionType.objects.get_or_create(
                key="acylation", defaults={"label": "Acylation"})
            make_procedure("OSDB-0001")
            response = self.client.get("/lab/procedures/OSDB-0001/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(ns.marks(response), {procedures: "true"})
        with self.subTest(path="/lab/sequences/SEQ-0001/"):
            make_sequence("SEQ-0001", target="cinnamic-acid")
            response = self.client.get("/lab/sequences/SEQ-0001/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(ns.marks(response), {procedures: "true"})

    def test_an_account_page_marks_nothing(self) -> None:
        self.client.force_login(self.kl)
        response = self.client.get("/lab/accounts/password/")
        self.assertEqual(ns.marks(response), {})

    def test_signed_in_state(self) -> None:
        """Scenario: Shell (sign-in state)."""
        header, _ = self.nav_links(self.shell(True))
        self.assertIn("KL", header.text())
        forms = [f for f in header.find_all("form")
                 if f.get("action") == "/lab/accounts/logout/"]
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
            "/lab/accounts/login/"))
        self.assertFalse([f for f in header.find_all("form")
                          if f.get("action") == "/lab/accounts/logout/"])

    def test_scripts_from_the_applications_files(self) -> None:
        """Scenario: Scripts from the application's files (web-app:
        Scripts)."""
        menu = [e["url"] for e in ns.links() if e["url"].startswith("/lab/")]
        self.client.force_login(self.kl)
        for path in [*menu, task_url(self.task), task_url(self.task, "edit")]:
            with self.subTest(path=path):
                self.assert_scripts(self.client.get(path))
        self.client.logout()
        with self.subTest(path="/lab/accounts/login/", signed_in=False):
            self.assert_scripts(self.client.get("/lab/accounts/login/"))

    def assert_scripts(self, response) -> None:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for script in root.find_all("script"):
            self.assertNotIn("/idiomorph/", script.get("src") or "")
            self.assertTrue(script.get("src", "").startswith("/lab/static/"),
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
        paths = [task_url(self.task), "/lab/tasks/new/",
                 task_url(self.task, "edit"), "/lab/accounts/password/"]
        self.client.force_login(self.kl)
        for path in paths:
            with self.subTest(path=path):
                self.assert_shell(self.client.get(path))
        self.client.logout()
        with self.subTest(path="/lab/accounts/login/"):
            self.assert_shell(self.client.get("/lab/accounts/login/"))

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

    def assert_shell(self, response) -> None:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assert_skip_link(root)
        self.assertIsNotNone(root.find("header", cls="site-header"))
        body = root.find("body")
        self.assertIsNotNone(body)
        self.assertNotIn("hx-ext", body.attrs)
        hrefs = [e.get("href") for e in root.find_all("link")
                 if e.get("rel") == "stylesheet"]
        self.assertEqual(hrefs[-1], "/lab/static/lab.css")
        self.assertEqual(len(hrefs), 6)


class InventoryShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")

    def setUp(self) -> None:
        self.enterContext(ticking(berlin(2026, 11, 4, 8)))
        self.item = make_item(self.kl, "CH-0012", quantity=5)
        self.vessel = make_vessel(self.kl, article="CH-0012")

    def marks(self, path: str) -> dict[str, str]:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return ns.marks(response)

    def paths(self) -> list[str]:
        return ["/lab/inventory/batches/",
                "/lab/inventory/vessels/",
                "/lab/inventory/deliveries/",
                f"/lab/inventory/items/{self.item.pk}/",
                f"/lab/inventory/batches/{self.vessel.batch_id}/",
                f"/lab/inventory/vessels/{self.vessel.pk}/",
                f"/lab/inventory/vessels/{self.vessel.pk}/transfer/",
                f"/lab/inventory/batches/{self.vessel.batch_id}/vessels/new/",
                "/lab/inventory/end-products/new/",
                "/lab/inventory/deliveries/new/",
                "/lab/inventory/batches/new/",
                f"/lab/inventory/items/{self.item.pk}/fill/",
                f"/lab/inventory/items/{self.item.pk}/edit/"]

    def routes(self) -> dict[str, dict[str, str]]:
        """The marks of each page under the inventory, by address."""
        end, lab = ns.END_PRODUCTS_LINK, ns.LAB_STOCK_LINK
        batch, vessel = self.vessel.batch_id, self.vessel.pk
        return {
            end: {end: "page"},
            "/lab/inventory/end-products/bulk/": {end: "true"},
            "/lab/inventory/deliveries/": {end: "true"},
            f"/lab/inventory/items/{self.item.pk}/": {end: "true"},
            "/lab/inventory/end-products/new/": {end: "true"},
            "/lab/inventory/deliveries/new/": {end: "true"},
            f"/lab/inventory/items/{self.item.pk}/fill/": {end: "true"},
            f"/lab/inventory/items/{self.item.pk}/edit/": {end: "true"},
            lab: {lab: "page"},
            "/lab/inventory/chemicals/": {lab: "true"},
            "/lab/inventory/batches/": {lab: "true"},
            "/lab/inventory/vessels/": {lab: "true"},
            f"/lab/inventory/batches/{batch}/": {lab: "true"},
            f"/lab/inventory/vessels/{vessel}/": {lab: "true"},
            f"/lab/inventory/vessels/{vessel}/transfer/": {lab: "true"},
            f"/lab/inventory/batches/{batch}/vessels/new/": {lab: "true"},
            "/lab/inventory/batches/new/": {lab: "true"}}

    def test_every_page_under_the_inventory_marks_its_section(self) -> None:
        """Requirement: Navigation (the end products' pages lie in
        `Endprodukte`, the lab stock's in `Laborlager`)."""
        self.client.force_login(self.kl)
        for path, expected in self.routes().items():
            with self.subTest(path=path):
                self.assertEqual(self.marks(path), expected)

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_english_texts(self) -> None:
        response = self.client.get("/lab/inventory/end-products/")
        shown = ns.shown(page(response))
        self.assertEqual(shown, ns.expected("en"))
        self.assertEqual(shown[:2], ns.LAB_MENU["en"])

    def test_the_inventory_pages_carry_the_shell(self) -> None:
        self.client.force_login(self.kl)
        for path in ["/lab/inventory/end-products/", *self.paths()]:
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
                    hrefs, [f"/lab/static/site/{n}" for n in STYLESHEETS]
                    + ["/lab/static/tom-select/tom-select.css",
                       "/lab/static/lab.css"])

    def test_scripts_on_every_page(self) -> None:
        """Scenario: Scripts on every page."""
        for path in ("/lab/inventory/end-products/",
                     f"/lab/inventory/items/{self.item.pk}/",
                     "/lab/planning/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                shell_scripts(page(response))

    def test_the_script_is_collected(self) -> None:
        self.assertIsNotNone(finders.find("lab.js"))

    def test_the_message_shows_above_the_content(self) -> None:
        self.client.force_login(self.kl)
        done = self.client.post(
            "/lab/inventory/items/%d/edit/" % self.item.pk,
            {"note": "Neu", "status": "active"},
            follow=True)
        root = page(done)
        self.assertIsNotNone(root.find("ul", cls="lab-messages"))


class PlanningShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")

    def test_the_planning_list_marks_its_section(self) -> None:
        for path in ("/lab/planning/", "/lab/planning/?all=1"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(ns.marks(response),
                                 {ns.PLANNING_LINK: "page"})

    def test_the_planning_list_carries_the_shell(self) -> None:
        for signed_in in (False, True):
            if signed_in:
                self.client.force_login(self.kl)
            with self.subTest(signed_in=signed_in):
                response = self.client.get("/lab/planning/")
                root = page(response)
                ShellTests.assert_skip_link(self, root)
                shell_scripts(root)
                self.assertNotIn("hx-ext", root.find("body").attrs)
                self.assertIsNotNone(root.find("header", cls="site-header"))
                hrefs = [e.get("href") for e in root.find_all("link")
                         if e.get("rel") == "stylesheet"]
                self.assertEqual(
                    hrefs, [f"/lab/static/site/{n}" for n in STYLESHEETS]
                    + ["/lab/static/tom-select/tom-select.css",
                       "/lab/static/lab.css"])


class RegistryShellTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.substance = substance_for("CH-0012")

    @staticmethod
    def marks_of(path: str) -> dict[str, str]:
        """The marks of the registry page at PATH: the list marks
        `Substanzen`, a substance's pages lie in it, and each vocabulary
        has a link of its own."""
        if path == "/lab/registry/":
            return {ns.SUBSTANCES_LINK: "page"}
        if path.startswith("/lab/registry/substances/"):
            return {ns.SUBSTANCES_LINK: "true"}
        parts = path.strip("/").split("/")
        link = "/".join(["", *parts[:3], ""])
        return {link: "page" if len(parts) == 3 else "true"}

    def test_the_registry_pages_mark_their_section(self) -> None:
        self.client.force_login(self.kl)
        for path in ("/lab/registry/",
                     "/lab/registry/substances/cinnamic-acid/",
                     "/lab/registry/substances/cinnamic-acid/edit/",
                     "/lab/registry/substances/new/",
                     "/lab/registry/groups/",
                     "/lab/registry/groups/new/",
                     "/lab/registry/chemical-classes/",
                     "/lab/registry/projects/",
                     "/lab/registry/reaction-types/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200, path)
                self.assertEqual(ns.marks(response), self.marks_of(path))

    def test_the_registry_pages_carry_the_shell(self) -> None:
        for path in ("/lab/registry/", "/lab/registry/groups/",
                     "/lab/registry/substances/cinnamic-acid/"):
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
                    hrefs, [f"/lab/static/site/{n}" for n in STYLESHEETS]
                    + ["/lab/static/tom-select/tom-select.css",
                       "/lab/static/lab.css"])


class StaticFilesTests(SimpleTestCase):

    def test_the_sites_stylesheets_are_collected(self) -> None:
        for name in STYLESHEETS:
            with self.subTest(name=name):
                found = finders.find(f"site/{name}")
                self.assertTrue(found, f"site/{name} is not found")
                self.assertEqual(
                    Path(found).resolve(),
                    (REPO / "webapp" / "orgsyndb_web" / "static"
                     / "site" / name).resolve())

    def test_the_applications_stylesheet_is_collected(self) -> None:
        self.assertTrue(finders.find("lab.css"))

    def test_htmx_kept_with_its_licence(self) -> None:
        """Scenario: htmx kept with its licence (web-app: Scripts)."""
        found = finders.find(HTMX.removeprefix("/lab/static/"))
        self.assertTrue(found, f"{HTMX} is not found")
        self.assertTrue((Path(found).parent / "LICENSE").is_file())

    def test_idiomorph_is_absent_from_static_files(self) -> None:
        """Scripts: htmx supplies morphing without an idiomorph bundle."""
        paths = {path for finder in finders.get_finders()
                 for path, _ in finder.list([])}
        self.assertFalse(any(path.startswith("idiomorph/") for path in paths))

    def test_stimulus_kept_with_its_licence(self) -> None:
        """Scenario: Stimulus kept with its licence (web-app: Scripts)."""
        found = finders.find(STIMULUS.removeprefix("/lab/static/"))
        self.assertTrue(found, f"{STIMULUS} is not found")
        self.assertTrue((Path(found).parent / "LICENSE").is_file())

    def test_the_sites_script_is_collected(self) -> None:
        found = finders.find(SHELL_SCRIPT.removeprefix("/lab/static/"))
        self.assertTrue(found, f"{SHELL_SCRIPT} is not found")
        self.assertEqual(
            Path(found).resolve(),
            (REPO / "webapp" / "orgsyndb_web" / "static"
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
        cls.task = make_task(cls.kl, substance="X", started=date(2026, 11, 3))

    def language(self, path: str = "/lab/tasks/") -> str:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return page(response).find("html").get("lang")

    def test_german_site(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="de"):
            response = self.client.get("/lab/tasks/?state=all")
        root = page(response)
        self.assertEqual(root.find("html").get("lang"), "de")
        self.assertEqual(response["Content-Language"], "de")
        header, rows = table(root)
        self.assertEqual(rows[0]["Beginn"].text(), "03.11.2026")

    def test_english_site(self) -> None:
        """Scenario: English site."""
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            response = self.client.get("/lab/tasks/?state=all")
        root = page(response)
        self.assertEqual(root.find("html").get("lang"), "en")
        self.assertEqual(response["Content-Language"], "en")
        self.assertEqual(ns.shown(root), ns.expected("en"))
        header = root.find("header", cls="site-header")
        self.assertEqual([a.text() for a in header.find_all("a")
                          if a.get("href", "").startswith(
                              "/lab/accounts/login/")], ["Sign in"])
        header, rows = table(root)
        self.assertEqual(rows[0]["Started"].text(), "2026-11-03")

    def test_english_site_dates_on_the_task_page(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.assertIn("2026-11-03",
                          page(self.client.get(task_url(self.task))).text())

    def test_german_site_dates_on_the_task_page(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="de"):
            self.assertIn("03.11.2026",
                          page(self.client.get(task_url(self.task))).text())

    def test_german_by_default(self) -> None:
        """Scenario: German by default."""
        response = self.client.get("/lab/tasks/")
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertEqual(root.find("html").get("lang"), "de")
        self.assertEqual(response["Content-Language"], "de")
        groups = [label for label, _links in ns.shown(root)]
        self.assertEqual(groups, ["Labor", "Bestand", "Stammdaten"])

    def test_sign_in_page_speaks_the_language(self) -> None:
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            root = page(self.client.get("/lab/accounts/login/"))
        self.assertEqual(root.find("html").get("lang"), "en")
        header = root.find("header", cls="site-header")
        self.assertIn("Sign in", [a.text() for a in header.find_all("a")])

    def test_admin_index_shows_collection_as_sammlung(self) -> None:
        """Requirement: Interface language (the admin index in German
        shows the collection app as `Sammlung`)."""
        staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        self.client.force_login(staff)
        with override_settings(ORGSYNDB_LANGUAGE="de"):
            response = self.client.get("/lab/admin/")
        self.assertEqual(response.status_code, 200)
        root = page(response)
        links = [a for a in root.find_all("a")
                 if a.get("href") == "/lab/admin/collection/"]
        self.assertEqual(len(links), 1, links)
        self.assertEqual(links[0].text(), "Sammlung")
