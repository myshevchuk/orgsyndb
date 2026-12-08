"""Tests of HTMX live inventory lists, canonical HX-Push-Url, and
split-view HX-Replace-Url (web-app: Live lists;
end-product-inventory: Live inventory lists).
"""

import json
import re
from datetime import date
from typing import Any
from urllib.parse import parse_qsl, unquote_plus, urlsplit

from . import (Element, field_value, make_category, make_class, make_group,
               make_place, make_substance, make_supplier, page)
from .main_lists_support import (BY_PATH, band_part, body_rows, cells,
                                 head_cells, hidden_fields, row_keys)
from .inventory_support import (
    ARTICLES,
    BATCHES,
    DELIVERIES,
    LIST,
    VESSELS,
    InventoryCase,
    item_url,
)
from . import test_shell
from .test_inventory_categories import CHEMICALS, INTERMEDIATES
from .test_inventory_dialogs import HTMX, current, vary_of
from .test_inventory_lists import BULK

SORT_ATTRIBUTES = {"hx-target", "hx-select", "hx-select-oob",
                   "hx-swap", "hx-push-url", "hx-sync"}
ROW_ATTRIBUTES = {"hx-target", "hx-swap", "hx-sync", "hx-indicator"}

MORPH_OOB = re.compile(r"^#[A-Za-z0-9_-]+:outerMorph$")
ITEM_LIST_OOB = {
    "#item-count:outerMorph",
    "#list-summary:outerMorph",
    "#item-cols:outerMorph",
    "#item-head:outerMorph",
    "#item-detail:outerMorph",
    "#stock-filter:outerMorph",
    "#stock-entries:outerMorph",
    "#filter-location-slot:outerMorph",
    "#filter-place:outerMorph",
    "#filter-selected:outerMorph",
    "#filter-hidden:outerMorph",
}
ITEM_RESET_OOB = (ITEM_LIST_OOB - {
    "#filter-location-slot:outerMorph", "#filter-place:outerMorph",
    "#filter-selected:outerMorph", "#filter-hidden:outerMorph",
}) | {"#filters:outerMorph"}
# What the item list's live parts no longer name: the popover of the
# more filters is gone.
MORE_FILTERS_OOB = {
    "#more-filters-button:outerMorph", "#more-filters:outerMorph",
}


def form_oob(count: str) -> set[str]:
    """The parts a filter form of a main list updates out of band: the
    count COUNT, ``#item-head``, ``#item-detail`` and
    ``#filter-selected``."""
    return {f"#{count}:outerMorph", "#item-head:outerMorph",
            "#item-detail:outerMorph", "#filter-selected:outerMorph"}


def link_oob(count: str) -> set[str]:
    """The parts a header link of a main list updates out of band: the
    count COUNT, ``#item-head``, ``#item-detail`` and ``#filters``."""
    return {f"#{count}:outerMorph", "#item-head:outerMorph",
            "#item-detail:outerMorph", "#filters:outerMorph"}


CATEGORY_OOB = form_oob("category-count")
BULK_OOB = form_oob("bulk-count")
ARTICLE_OOB = form_oob("article-count")
DELIVERY_OOB = form_oob("note-count")
BATCH_OOB = form_oob("batch-count")
VESSEL_OOB = form_oob("vessel-count")


def triggers_of(element: Element) -> list[str]:
    """Return trigger clauses with quoted selector commas kept intact."""
    raw = element.get("hx-trigger") or ""
    return [clause.strip() for clause in re.split(
        r""",(?=(?:[^"']|"[^"]*"|'[^']*')*$)""", raw) if clause.strip()]


def oob_entries(value: str | None) -> list[str]:
    """Return stripped comma-separated entries from ``hx-select-oob``."""
    return [part.strip() for part in (value or "").split(",")
            if part.strip()]


def effective_hx(element: Element, attr: str) -> str | None:
    """Return ATTR or its explicit inherited value from the nearest host."""
    if attr in element.attrs:
        return element.get(attr)
    inherited = f"{attr}:inherited"
    node: Element | None = element
    while node is not None and node.tag != "#root":
        if inherited in node.attrs:
            return node.get(inherited)
        if node.tag == "main":
            break
        node = node.parent
    return None


def is_ancestor(ancestor: Element, node: Element) -> bool:
    """Return whether ANCESTOR is NODE or contains NODE."""
    cur: Element | None = node
    while cur is not None:
        if cur is ancestor:
            return True
        cur = cur.parent
    return False


class LiveListAssertions:
    """Shared structural assertions for live HTMX inventory lists."""

    def assert_no_submit_control(self, form: Element) -> None:
        submits = [
            control.text() or control.get("value") or control.tag
            for control in form.find_all(("button", "input"))
            if (control.get("type", "").lower() in ("submit", "image")
                or (control.tag == "button"
                    and control.get("type", "").lower()
                    not in ("button", "reset")))
        ]
        self.assertEqual(submits, [])

    def assert_scoped_triggers(
        self,
        form: Element,
        *,
        has_search: bool,
        has_select: bool,
        has_checkbox: bool,
        extra_triggers: tuple[str, ...] = (),
    ) -> None:
        raw = form.get("hx-trigger") or ""
        self.assertNotRegex(raw, r"\bfrom:select\b")
        self.assertNotRegex(raw, r"\bfrom:input\[type=search\]")
        self.assertNotRegex(raw, r"from:[^\s,]+\s+[^\s,]")
        triggers = triggers_of(form)
        self.assertIn("submit", triggers)
        if has_search:
            search = form.find("input", name="q")
            self.assertIsNotNone(search)
            self.assertEqual(search.get("id"), "filter-q")
            self.assertIn("search from:#filter-q", triggers)
            self.assertIn("input delay:200ms from:#filter-q", triggers)
            self.assertNotIn("input changed delay:200ms from:#filter-q",
                             triggers)
        form_change = [t for t in triggers
                       if t.startswith("change") and " from:" not in t]
        self.assertLessEqual(len(form_change), 1,
                             f"multiple form change clauses collide in htmx: "
                             f"{form_change}")
        if has_select and has_checkbox:
            self.assertEqual(len(form_change), 1)
            self.assertRegex(
                form_change[0],
                r"""^change target:(["'])select,\s*"""
                r"""input\[type=checkbox\]\1$""",
            )
        elif has_select:
            self.assertIn("change target:select", triggers)
        elif has_checkbox:
            self.assertIn("change target:input[type=checkbox]", triggers)
        for trigger in extra_triggers:
            self.assertIn(trigger, triggers)

    def assert_disjoint_oob(
        self,
        root: Element,
        oob_value: str | None,
        primary_selector: str,
    ) -> list[str]:
        entries = oob_entries(oob_value)
        self.assertTrue(entries, "empty hx-select-oob")
        for entry in entries:
            self.assertRegex(entry, MORPH_OOB, f"bad OOB entry {entry!r}")
        ids = [entry[1:].split(":", 1)[0] for entry in entries]
        self.assertEqual(len(ids), len(set(ids)),
                         f"duplicate OOB targets in {entries}")
        primary_id = primary_selector.removeprefix("#")
        primary = root.find(id=primary_id)
        self.assertIsNotNone(primary, f"missing primary {primary_selector}")
        nodes: list[tuple[str, Element]] = []
        for target_id in ids:
            found = root.find_all(id=target_id)
            self.assertEqual(len(found), 1, f"expected unique #{target_id}")
            node = found[0]
            self.assertFalse(
                is_ancestor(primary, node) or is_ancestor(node, primary),
                f"#{target_id} overlaps primary {primary_selector}",
            )
            nodes.append((target_id, node))
        for index, (id_a, node_a) in enumerate(nodes):
            for id_b, node_b in nodes[index + 1:]:
                self.assertFalse(
                    is_ancestor(node_a, node_b)
                    or is_ancestor(node_b, node_a),
                    f"overlapping OOB targets #{id_a} and #{id_b}",
                )
        return entries

    def assert_inherited_list_attributes(
        self, container: Element, attributes: set[str]
    ) -> None:
        """Live lists: only the designated attributes inherit on a host."""
        actual = {name for name in container.attrs if name.startswith("hx-")}
        self.assertEqual(actual, {f"{attr}:inherited" for attr in attributes})

    def assert_live_element(
        self,
        element: Element,
        root: Element,
        *,
        expected_get: str,
        target: str,
        required_oob: set[str] = (),
        forbidden_oob: set[str] = (),
    ) -> list[str]:
        self.assertEqual(element.get("hx-get"), expected_get)
        self.assertEqual(effective_hx(element, "hx-push-url"), "true")
        self.assertEqual(effective_hx(element, "hx-sync"), "#main:replace")
        self.assertEqual(effective_hx(element, "hx-target"), target)
        self.assertEqual(effective_hx(element, "hx-select"), target)
        self.assertEqual(effective_hx(element, "hx-swap"), "outerMorph")
        entries = self.assert_disjoint_oob(
            root, effective_hx(element, "hx-select-oob"), target)
        entry_set = set(entries)
        self.assertLessEqual(set(required_oob), entry_set)
        self.assertEqual(entry_set & set(forbidden_oob), set())
        return entries

    def assert_push_url(
        self,
        response: Any,
        expected_path: str,
        expected_query: dict[str, str],
        *,
        exact_url: str | None = None,
    ) -> None:
        self.assertIn("HX-Push-Url", response)
        actual = response["HX-Push-Url"]
        if exact_url is not None:
            self.assertEqual(actual, exact_url)
        parts = urlsplit(actual)
        self.assertEqual((parts.scheme, parts.netloc, parts.path),
                         ("", "", expected_path))
        pairs = parse_qsl(parts.query, keep_blank_values=True)
        self.assertEqual(len(pairs), len(dict(pairs)), actual)
        self.assertEqual(dict(pairs), expected_query, actual)

    def assert_single_detail_fragment(
        self, response: Any, expected_item: str,
        pane_id: str = "item-detail",
    ) -> Element:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        elements = [c for c in root.children if isinstance(c, Element)]
        self.assertEqual(len(elements), 1)
        self.assertEqual(elements[0].get("id"), pane_id)
        self.assertEqual(elements[0].get("data-item"), expected_item)
        return elements[0]


class LiveListContractTests(LiveListAssertions, InventoryCase):
    """Shared ``web-app: Live lists`` contract across all six inventory lists
    (seven URLs) and CSP ``assert_scripts`` verification."""

    def setUp(self) -> None:
        super().setUp()
        self.esters = make_category("Esters", label_de="Ester")
        self.shelf_1 = make_place("Shelf 1")
        self.item_rec = self.item("CH-0012", category=self.esters)
        self.bulk_vessel = self.vessel("CH-0012", number="KL-1")
        self.note_rec = self.deliver(self.item_rec, 1, number="LS-1")
        self.int_vessel = self.vessel("Acetophenone", number="INT-1",
                                      location=self.shelf_1)
        self.chem_vessel = self.vessel("Benzaldehyde", source="bought",
                                       supplier="Sigma",
                                       supplier_batch="SUP-1")

    def list_specs(self) -> list[dict[str, Any]]:
        return [
            {
                "url": LIST,
                "active_query": f"?category={self.esters.pk}",
                "has_search": True,
                "has_select": True,
                "has_checkbox": False,
                "extra_triggers": (),
                "required_oob": ITEM_LIST_OOB,
                "split_view": True,
                "link_oob": ITEM_RESET_OOB,
            },
            {
                "url": INTERMEDIATES,
                "active_query": f"?location={self.shelf_1.pk}",
                "has_search": True,
                "has_select": True,
                "has_checkbox": True,
                "extra_triggers": (),
                "required_oob": CATEGORY_OOB,
                "split_view": True,
                "link_oob": link_oob("category-count"),
            },
            {
                "url": CHEMICALS,
                "active_query": "?sealed=1",
                "has_search": True,
                "has_select": True,
                "has_checkbox": True,
                "extra_triggers": (),
                "required_oob": CATEGORY_OOB,
                "split_view": True,
                "link_oob": link_oob("category-count"),
            },
            {
                "url": BULK,
                "active_query": "?q=CH",
                "has_search": True,
                "has_select": True,
                "has_checkbox": True,
                "extra_triggers": (),
                "required_oob": BULK_OOB,
                "split_view": True,
                "link_oob": link_oob("bulk-count"),
            },
            {
                "url": ARTICLES,
                "active_query": "?q=CH",
                "has_search": True,
                "has_select": True,
                "has_checkbox": True,
                "extra_triggers": (),
                "required_oob": ARTICLE_OOB,
                "split_view": True,
                "link_oob": link_oob("article-count"),
            },
            {
                "url": DELIVERIES,
                "active_query": "?q=LS",
                "has_search": True,
                "has_select": True,
                "has_checkbox": False,
                "extra_triggers": (),
                "required_oob": DELIVERY_OOB,
                "split_view": True,
                "link_oob": link_oob("note-count"),
            },
            {
                "url": BATCHES,
                "active_query": "?q=KL",
                "has_search": True,
                "has_select": False,
                "has_checkbox": False,
                "extra_triggers": (),
                "required_oob": BATCH_OOB,
                "split_view": True,
                "link_oob": link_oob("batch-count"),
            },
            {
                "url": VESSELS,
                "active_query": "?empty=1",
                "has_search": False,
                "has_select": True,
                "has_checkbox": True,
                "extra_triggers": (),
                "required_oob": VESSEL_OOB,
                "split_view": True,
                "link_oob": link_oob("vessel-count"),
            },
        ]

    def test_live_filter_attributes_and_csp_across_all_lists(self) -> None:
        for spec in self.list_specs():
            url = spec["url"]
            with self.subTest(url=url):
                response = self.client.get(url, **HTMX)
                test_shell.ShellTests.assert_scripts(self, response)
                root = page(response)
                self.assertEqual(
                    [e.tag for e in root.walk()
                     if "data-submit" in e.attrs],
                    [],
                )
                form = root.find("form", cls="lab-filters")
                self.assertIsNotNone(form)
                self.assertEqual(form.get("method"), "get")
                self.assertEqual(form.get("action"), url)
                self.assert_no_submit_control(form)
                tbody = root.find("table").find("tbody")
                self.assertEqual(tbody.get("id"), "item-rows")
                entries = self.assert_live_element(
                    form,
                    root,
                    expected_get=url,
                    target="#item-rows",
                    required_oob=spec["required_oob"],
                )
                self.assert_scoped_triggers(
                    form,
                    has_search=spec["has_search"],
                    has_select=spec["has_select"],
                    has_checkbox=spec["has_checkbox"],
                    extra_triggers=spec["extra_triggers"],
                )
                count_id = BY_PATH[url].count
                count_el = band_part(root, "summary").find(id=count_id)
                self.assertIsNotNone(count_el, f"{url} #{count_id}")
                self.assertIn(f"#{count_id}:outerMorph", entries)
                if spec["split_view"]:
                    self.assert_inherited_list_attributes(
                        tbody, ROW_ATTRIBUTES)
                    self.assertEqual(tbody.get("hx-sync:inherited"),
                                     "#main:replace")
                    self.assertEqual(tbody.get("hx-target:inherited"),
                                     "#item-detail")
                    self.assertEqual(tbody.get("hx-swap:inherited"),
                                     "outerHTML")
                    self.assertEqual(tbody.get("hx-indicator:inherited"),
                                     "#item-detail")
                    selected_wrap = form.find(id="filter-selected")
                    self.assertIsNotNone(selected_wrap)
                    self.assertEqual(
                        len(selected_wrap.find_all(
                            "input", type="hidden", name="selected")),
                        1,
                    )

    def test_the_header_links_are_live_on_every_list(self) -> None:
        """Each header link updates ``#item-rows`` and, out of band, the
        count, ``#item-head``, ``#item-detail`` and ``#filters``, and
        keeps its ``href``."""
        for spec in self.list_specs():
            url = spec["url"]
            with self.subTest(url=url):
                root = page(self.client.get(url, **HTMX))
                head = root.find(id="item-head")
                self.assertIsNotNone(head)
                self.assert_inherited_list_attributes(head, SORT_ATTRIBUTES)
                links = head.find_all("a")
                self.assertTrue(links)
                for link in links:
                    with self.subTest(link=link.text()):
                        self.assertTrue(link.get("href"))
                        self.assert_live_element(
                            link, root, expected_get=link.get("href"),
                            target="#item-rows",
                            required_oob=spec["link_oob"],
                            forbidden_oob={"#filter-selected:outerMorph"})

    def test_plain_and_htmx_get_on_all_lists(self) -> None:
        """Live list filter request: every HTMX GET pushes its address."""
        for spec in self.list_specs():
            url = spec["url"]
            full_url = url + spec["active_query"]
            with self.subTest(url=url):
                htmx_res = self.client.get(full_url, **HTMX)
                plain_res = self.client.get(full_url)
                obsolete_header = self.client.get(
                    full_url, **HTMX, HTTP_HX_HISTORY_RESTORE_REQUEST="true")
                self.assertIn("HX-Push-Url", htmx_res)
                self.assertEqual(obsolete_header.get("HX-Push-Url"),
                                 htmx_res["HX-Push-Url"])
                self.assertNotIn("HX-Push-Url", plain_res)
                for label, res in (("htmx", htmx_res),
                                   ("plain", plain_res)):
                    with self.subTest(kind=label):
                        test_shell.ShellTests.assert_scripts(self, res)
                        self.assertIn("hx-request", vary_of(res))
                        self.assertNotIn("hx-history-restore-request",
                                         vary_of(res))
                        root = page(res)
                        self.assertIsNotNone(root.find("html"))
                        self.assertIsNotNone(root.find("main", id="main"))
                        self.assertIsNotNone(root.find("table"))
                        form = root.find("form", cls="lab-filters")
                        self.assertEqual(form.get("method"), "get")
                        self.assertEqual(form.get("action"), url)
                        self.assert_no_submit_control(form)
                        meta = root.find("meta", attrs={"name": "htmx-config"})
                        cfg = json.loads(meta.get("content"))
                        self.assertEqual(cfg.get("history"), "reload")


class ItemListLiveTests(LiveListAssertions, InventoryCase):
    """Live filtering, sorting, stock menu, reset, and canonical push URLs
    on ``item_list``."""

    def test_switching_location_clears_a_mismatched_place(self) -> None:
        c1 = make_place("Schrank 1")
        c2 = make_place("Schrank 2")
        first = make_place("Fach 1", c1)
        second = make_place("Fach 2", c2)
        self.item("A-1", place=first)
        item = self.item("A-2", place=second)

        response = self.client.get(
            LIST, {"location": str(c2.pk), "place": str(first.pk)}, **HTMX)
        self.assertEqual(response.status_code, 200)
        self.assert_push_url(response, LIST,
                             {"location": str(c2.pk),
                              "selected": str(item.pk)})
        root = page(response)
        self.assertEqual(row_keys(root), [str(item.pk)])
        self.assertEqual(field_value(root, "location"), str(c2.pk))
        self.assertEqual(field_value(root, "place"), "")
        form = root.find("form", id="filters")
        self.assert_live_element(form, root, expected_get=LIST,
                                 target="#item-rows",
                                 required_oob=ITEM_LIST_OOB)
        for target in ("item-head", "stock-entries"):
            links = root.find(id=target).find_all("a")
            self.assertTrue(links, target)
            for link in links:
                href = link.get("href")
                with self.subTest(target=target, href=href):
                    self.assert_live_element(link, root, expected_get=href,
                                             target="#item-rows",
                                             required_oob=ITEM_RESET_OOB)
                    params = dict(parse_qsl(urlsplit(href).query,
                                            keep_blank_values=True))
                    self.assertEqual(params.get("location"), str(c2.pk))
                    self.assertNotIn("place", params)

        unknown = self.client.get(
            LIST, {"location": str(c2.pk), "place": "999999"}, **HTMX)
        self.assert_push_url(unknown, LIST,
                             {"location": str(c2.pk), "place": "999999"})
        root = page(unknown)
        self.assertEqual(row_keys(root), [])
        self.assertEqual(field_value(root, "place"), "999999")

    def test_dialog_refresh_updates_the_table_when_locations_split_or_merge(
            self) -> None:
        c1 = make_place("Schrank 1")
        c2 = make_place("Schrank 2")
        first = make_place("Fach 1", c1)
        second = make_place("Fach 2", c2)
        a = self.item("A-1", place=first)
        b = self.item("A-2", place=first)
        self.client.force_login(self.kl)
        address = f"{LIST}?sort=location&dir=desc&selected={b.pk}"

        for destination in (None, second, first):
            with self.subTest(place=destination):
                split = destination is second
                if destination is not None:
                    saved = self.client.post(item_url(b, "edit"), {
                        "note": "", "status": "active",
                        "stocked_on": "", "place": str(destination.pk),
                    }, **current(address))
                    self.assertEqual(saved.status_code, 204)
                    event = json.loads(saved["HX-Trigger"])["lab-saved"]
                    self.assertEqual(str(event["item"]), str(b.pk))

                # The dialog fetches the current page with a plain GET.
                response = self.client.get(address)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                for target in ("item-cols", "item-head", "item-rows",
                               "filter-location-slot", "filter-place",
                               "filter-hidden", "item-count", "list-summary",
                               "stock-filter", "stock-entries", "item-detail"):
                    parts = root.find_all(id=target)
                    self.assertEqual(len(parts), 1, target)
                    self.assertIn("data-refresh", parts[0].attrs, target)
                cols = root.find(id="item-cols")
                self.assertEqual(cols.tag, "colgroup")
                slot = root.find(id="filter-location-slot")
                self.assertEqual(slot.tag, "span")
                self.assertIn("filter-slot", slot.classes)
                place_select = root.find(id="filter-place")
                self.assertEqual(place_select.get("name"), "place")
                headers = head_cells(root)
                rows = body_rows(root)
                self.assertEqual([
                    (th.text(lambda node: node.tag == "small"),
                     th.get("aria-sort")) for th in headers
                    if "aria-sort" in th.attrs],
                    [("Lagerort", "descending")] if split
                    else [("Kategorie", "ascending")])
                places = [(opt.get("value"), opt.text())
                          for opt in place_select.find_all("option")]
                order = hidden_fields(root)
                locations = [r.find("td", cls="col-location") for r in rows]
                if split:
                    self.assertEqual(len(headers), 11)
                    self.assertEqual(row_keys(root), [str(b.pk), str(a.pk)])
                    location = slot.find("select", name="location")
                    self.assertIsNotNone(location)
                    self.assertEqual(location.get("id"), "filter-location")
                    self.assertEqual([opt.get("value") for opt in
                                      location.find_all("option")],
                                     ["", str(c1.pk), str(c2.pk)])
                    self.assertEqual(places, [
                        ("", "Alle"), (str(first.pk), "Schrank 1 › Fach 1"),
                        (str(second.pk), "Schrank 2 › Fach 2"),
                    ])
                    self.assertEqual((order.get("sort"), order.get("dir")),
                                     ("location", "desc"))
                    self.assertEqual([cell.text() for cell in locations],
                                     ["Schrank 2", "Schrank 1"])
                else:
                    self.assertEqual(len(headers), 10)
                    self.assertEqual(row_keys(root), [str(a.pk), str(b.pk)])
                    self.assertEqual(list(slot.walk()), [])
                    self.assertEqual(places,
                                     [("", "Alle"), (str(first.pk), "Fach 1")])
                    self.assertNotIn("sort", order)
                    self.assertNotIn("dir", order)
                    self.assertEqual(locations, [None, None])
                self.assertEqual(len(cols.find_all("col")), len(headers))
                self.assertEqual([len(cells(row)) for row in rows],
                                 [len(headers)] * 2)

        self.assert_push_url(self.client.get(address, **HTMX), LIST,
                             {"selected": str(b.pk)})

    def test_live_filtering_sorting_stock_status_and_reset(self) -> None:
        """Scenario: Live filtering, sorting, stock status, and reset on the
        item list."""
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        ester = self.item("CH-0012", category=esters, place="Shelf 2")
        self.item("CH-0001", category=acids)
        res = self.client.get(
            f"{LIST}?category={esters.pk}&stock=bogus&sort=stock&dir=desc&q=",
            **HTMX,
        )
        self.assert_push_url(
            res,
            LIST,
            {
                "category": str(esters.pk),
                "sort": "stock",
                "dir": "desc",
                "selected": str(ester.pk),
            },
            exact_url=(
                f"{LIST}?category={esters.pk}&sort=stock&dir=desc"
                f"&selected={ester.pk}"
            ),
        )
        root = page(res)
        form = root.find("form", id="filters")
        self.assert_live_element(
            form, root, expected_get=LIST, target="#item-rows",
            required_oob=ITEM_LIST_OOB,
        )
        self.assert_scoped_triggers(
            form,
            has_search=True,
            has_select=True,
            has_checkbox=False,
        )
        self.assertNotRegex(form.get("hx-trigger") or "",
                            r"change from:#filter-")
        for name in ("container", "place"):
            self.assertIsNotNone(form.find("select", name=name), name)
        self.assertEqual(root.find_all("select", name="box"), [])
        self.assertIsNotNone(form.find(id="filter-hidden"))
        self.assertIsNone(root.find(id="more-filters-button"))
        self.assertIsNone(root.find(id="more-filters"))
        self.assertEqual(
            set(oob_entries(form.get("hx-select-oob"))) & MORE_FILTERS_OOB,
            set())

        head = root.find(id="item-head")
        self.assertIsNotNone(head)
        self.assert_inherited_list_attributes(head, SORT_ATTRIBUTES)
        sort_links = head.find_all("a")
        self.assertEqual(len(sort_links), 10)
        for link in sort_links:
            with self.subTest(sort_link=link.text()):
                self.assertTrue(link.get("href"))
                self.assert_live_element(
                    link, root, expected_get=link.get("href"),
                    target="#item-rows", required_oob=ITEM_RESET_OOB,
                    forbidden_oob={"#filter-selected:outerMorph",
                                   "#filter-hidden:outerMorph"}
                    | MORE_FILTERS_OOB,
                )

        entries = root.find(id="stock-entries")
        self.assertIsNotNone(entries)
        self.assert_inherited_list_attributes(entries, SORT_ATTRIBUTES)
        stock_links = entries.find_all("a")
        self.assertEqual(len(stock_links), 8)
        for link in stock_links:
            with self.subTest(stock_link=link.find("strong").text()):
                self.assertTrue(link.get("href"))
                self.assert_live_element(
                    link, root, expected_get=link.get("href"),
                    target="#item-rows", required_oob=ITEM_RESET_OOB,
                    forbidden_oob={"#filter-selected:outerMorph",
                                   "#filter-hidden:outerMorph"}
                    | MORE_FILTERS_OOB,
                )

        summary = root.find(id="list-summary")
        self.assertIsNotNone(summary)
        reset_links = [a for a in summary.find_all("a")
                       if a.text() == "Zurücksetzen"]
        self.assertEqual(len(reset_links), 1)
        reset = reset_links[0]
        self.assert_live_element(
            reset,
            root,
            expected_get=reset.get("href"),
            target="#item-rows",
            required_oob=ITEM_RESET_OOB,
            forbidden_oob={"#filter-selected:outerMorph",
                           "#filter-hidden:outerMorph"}
            | MORE_FILTERS_OOB,
        )
        self.assertNotIn("hx-ext", reset.attrs)

    def test_canonical_push_url_cleaning_and_empty_selection(self) -> None:
        acids = make_category("Acids", label_de="Säuren")
        shelf_2 = make_place("Shelf 2")
        item = self.item("CH-0012", category=acids, size="100", unit="mg",
                         place=shelf_2)
        res_default = self.client.get(
            f"{LIST}?sort=bogus&dir=up&q=+&selected=999999", **HTMX)
        self.assert_push_url(
            res_default,
            LIST,
            {"selected": str(item.pk)},
            exact_url=f"{LIST}?selected={item.pk}",
        )

        res_filtered = self.client.get(
            f"{LIST}?q=+S%C3%A4uren+&category={acids.pk}&stock=undelivered"
            f"&container=100+mg&place={shelf_2.pk}&box=7&sort=name",
            **HTMX,
        )
        self.assert_push_url(
            res_filtered,
            LIST,
            {
                "q": "Säuren",
                "category": str(acids.pk),
                "stock": "undelivered",
                "container": "100 mg",
                "place": str(shelf_2.pk),
                "sort": "name",
                "selected": str(item.pk),
            },
        )
        self.assertIn("q=Säuren",
                      unquote_plus(res_filtered["HX-Push-Url"]))

        res_empty = self.client.get(
            f"{LIST}?category=999999&selected={item.pk}", **HTMX)
        self.assert_push_url(
            res_empty,
            LIST,
            {"category": "999999"},
            exact_url=f"{LIST}?category=999999",
        )
        selected_wrap = page(res_empty).find(id="filter-selected")
        self.assertIsNotNone(selected_wrap)
        self.assertEqual(selected_wrap.find_all("input", name="selected"), [])


    def test_the_default_order_is_not_pushed(self) -> None:
        """Scenario: The canonical address omits the default order."""
        esters = make_category("Esters", label_de="Ester")
        item = self.item("CH-0012", category=esters)
        for query, pushed in (
                ("", f"{LIST}?selected={item.pk}"),
                ("?sort=category", f"{LIST}?selected={item.pk}"),
                ("?sort=category&dir=up", f"{LIST}?selected={item.pk}"),
                ("?sort=category&dir=desc",
                 f"{LIST}?sort=category&dir=desc&selected={item.pk}"),
                ("?sort=name",
                 f"{LIST}?sort=name&selected={item.pk}")):
            with self.subTest(query=query):
                res = self.client.get(LIST + query, **HTMX)
                self.assertEqual(res["HX-Push-Url"], pushed)

    def test_the_filter_form_holds_the_order_unless_it_is_the_default(
            self) -> None:
        esters = make_category("Esters", label_de="Ester")
        self.item("CH-0012", category=esters)
        for query, held in (
                ("", {}), ("?sort=category", {}),
                ("?sort=name", {"sort": "name"}),
                ("?sort=name&dir=desc", {"sort": "name", "dir": "desc"})):
            with self.subTest(query=query):
                root = page(self.client.get(LIST + query, **HTMX))
                form = root.find("form", id="filters")
                fields = {i.get("name"): i.get("value")
                          for i in form.find_all("input", type="hidden")
                          if i.get("name") in ("sort", "dir")}
                self.assertEqual(fields, held)


class CategoryListLiveTests(LiveListAssertions, InventoryCase):
    """Live filtering and canonical ``HX-Push-Url`` on intermediate and
    commercial chemical lists."""

    def test_live_filtering_on_category_lists(self) -> None:
        """Scenario: Live filtering on category lists."""
        shelf_1 = make_place("Shelf 1")
        sub_int = make_substance("Acetophenone")
        v_int = self.vessel(substance=sub_int, location=shelf_1)
        sub_chem = make_substance("Benzaldehyde")
        v_chem = self.vessel(substance=sub_chem, source="bought",
                             supplier="Sigma")
        sid_int = str(sub_int.pk)
        sid_chem = str(sub_chem.pk)

        res_int = self.client.get(
            f"{INTERMEDIATES}?location={shelf_1.pk}&sealed=1"
            "&selected=missing",
            **HTMX,
        )
        root_int = page(res_int)
        form_int = root_int.find("form", id="filters")
        self.assert_live_element(
            form_int, root_int, expected_get=INTERMEDIATES,
            target="#item-rows", required_oob=CATEGORY_OOB,
        )
        self.assert_scoped_triggers(
            form_int, has_search=True, has_select=True, has_checkbox=True)
        self.assert_push_url(
            res_int,
            INTERMEDIATES,
            {"location": str(shelf_1.pk), "selected": sid_int,
             "lot": str(v_int.pk)},
            exact_url=(
                f"{INTERMEDIATES}?location={shelf_1.pk}&selected={sid_int}"
                f"&lot={v_int.pk}"
            ),
        )

        res_empty = self.client.get(
            f"{INTERMEDIATES}?location=999999", **HTMX)
        self.assert_push_url(
            res_empty,
            INTERMEDIATES,
            {"location": "999999"},
            exact_url=f"{INTERMEDIATES}?location=999999",
        )
        self.assertEqual(
            page(res_empty).find(id="filter-selected").find_all(
                "input", name="selected"),
            [],
        )
        self.assertEqual(
            page(res_empty).find(id="filter-selected").find_all(
                "input", name="lot"),
            [],
        )

        res_chem = self.client.get(
            f"{CHEMICALS}?sealed=1&flask=1", **HTMX)
        root_chem = page(res_chem)
        form_chem = root_chem.find("form", id="filters")
        self.assert_live_element(
            form_chem, root_chem, expected_get=CHEMICALS,
            target="#item-rows", required_oob=CATEGORY_OOB,
        )
        self.assert_scoped_triggers(
            form_chem, has_search=True, has_select=True, has_checkbox=True)
        self.assert_push_url(
            res_chem,
            CHEMICALS,
            {"sealed": "1", "selected": sid_chem,
             "lot": str(v_chem.pk)},
            exact_url=(f"{CHEMICALS}?sealed=1&selected={sid_chem}"
                       f"&lot={v_chem.pk}"),
        )

    def test_category_lists_push_an_order_that_is_not_the_default(
            self) -> None:
        sub_int = make_substance("Acetophenone")
        lot = self.vessel(substance=sub_int, location="Shelf 1").pk
        sub_chem = make_substance("Benzaldehyde")
        chem = self.vessel(
            substance=sub_chem, source="bought", supplier="Sigma").pk
        sid = str(sub_int.pk)
        for query, pushed in (
                ("?sort=substance",
                 f"{INTERMEDIATES}?selected={sid}&lot={lot}"),
                ("?sort=amount",
                 f"{INTERMEDIATES}?sort=amount&selected={sid}&lot={lot}"),
                ("?sort=amount&dir=desc",
                 f"{INTERMEDIATES}?sort=amount&dir=desc&selected={sid}"
                 f"&lot={lot}"),
                ("?sort=substance&dir=desc",
                 f"{INTERMEDIATES}?sort=substance&dir=desc"
                 f"&selected={sid}&lot={lot}")):
            with self.subTest(query=query):
                res = self.client.get(INTERMEDIATES + query, **HTMX)
                self.assertEqual(res["HX-Push-Url"], pushed)
        res = self.client.get(f"{CHEMICALS}?sort=group&dir=desc", **HTMX)
        self.assertEqual(
            res["HX-Push-Url"],
            f"{CHEMICALS}?sort=group&dir=desc&selected={sub_chem.pk}"
            f"&lot={chem}")

    def test_a_lot_the_request_names_is_pushed_when_the_table_lists_it(
            self) -> None:
        """The address names the resolved ``lot``: the one the request
        names among the vessels the table lists, else the first."""
        shelf_1 = make_place("Shelf 1")
        shelf_2 = make_place("Shelf 2")
        sub = make_substance("Acetophenone")
        sid = str(sub.pk)
        first = self.vessel(substance=sub, location=shelf_1)
        second = self.vessel(substance=sub, location=shelf_1)
        other = self.vessel(substance=sub, location=shelf_2)
        for query, lot in (
                (f"?selected={sid}&lot={second.pk}", second),
                (f"?location={shelf_1.pk}&selected={sid}&lot={other.pk}",
                 first),
                (f"?location={shelf_2.pk}&selected={sid}&lot={other.pk}",
                 other),
                (f"?selected={sid}&lot=nonsense", first),
                (f"?selected={sid}", first)):
            with self.subTest(query=query):
                res = self.client.get(INTERMEDIATES + query, **HTMX)
                pairs = dict(parse_qsl(urlsplit(res["HX-Push-Url"]).query))
                self.assertEqual(pairs["lot"], str(lot.pk))
                self.assertEqual(pairs["selected"], sid)

    def test_a_header_link_request_keeps_the_lot(self) -> None:
        sub = make_substance("Acetophenone")
        sid = str(sub.pk)
        self.vessel(substance=sub)
        second = self.vessel(substance=sub)
        res = self.client.get(
            f"{INTERMEDIATES}?sort=amount&selected={sid}"
            f"&lot={second.pk}", **HTMX)
        self.assertEqual(
            res["HX-Push-Url"],
            f"{INTERMEDIATES}?sort=amount&selected={sid}"
            f"&lot={second.pk}")
        oob = page(res)
        self.assertEqual(
            oob.find(id="filter-selected").find("input", name="lot")
            .get("value"), str(second.pk))

    def test_category_lists_canonical_push_url_rules(self) -> None:
        ketones = make_class("Ketones")
        solvents = make_group("Solvents")
        merck = make_supplier("Merck")
        cold_room = make_place("Cold room")
        sub_int = make_substance("Acetophenone", classes=[ketones])
        v_flask = self.vessel(substance=sub_int, flask=True,
                              date=date(2020, 1, 1))
        sub_chem = make_substance("Acetone", group=solvents)
        v_acetone = self.vessel(substance=sub_chem, source="bought",
                                supplier=merck, location=cold_room)

        res_int = self.client.get(
            f"{INTERMEDIATES}?q=+acet+&class={ketones.pk}&flask=1&old=1"
            f"&group={solvents.pk}&supplier={merck.pk}&sealed=1",
            **HTMX,
        )
        self.assert_push_url(
            res_int,
            INTERMEDIATES,
            {
                "q": "acet",
                "class": str(ketones.pk),
                "flask": "1",
                "old": "1",
                "selected": str(sub_int.pk),
                "lot": str(v_flask.pk),
            },
        )

        res_chem = self.client.get(
            f"{CHEMICALS}?q=+acet+&location=+{cold_room.pk}+"
            f"&group={solvents.pk}&supplier=+{merck.pk}+&sealed=1"
            f"&class={ketones.pk}&flask=1&old=1",
            **HTMX,
        )
        self.assert_push_url(
            res_chem,
            CHEMICALS,
            {
                "q": "acet",
                "location": str(cold_room.pk),
                "group": str(solvents.pk),
                "supplier": str(merck.pk),
                "sealed": "1",
                "selected": str(sub_chem.pk),
                "lot": str(v_acetone.pk),
            },
        )

        res_no_match = self.client.get(
            f"{CHEMICALS}?q=missing&selected={sub_chem.pk}", **HTMX)
        self.assert_push_url(
            res_no_match,
            CHEMICALS,
            {"q": "missing"},
            exact_url=f"{CHEMICALS}?q=missing",
        )


class OtherInventoryListsLiveTests(LiveListAssertions, InventoryCase):
    """Live filtering and canonical ``HX-Push-Url`` on bulk, delivery, batch,
    and vessel lists."""

    def test_live_filtering_on_bulk_article_delivery_batch_and_vessel_lists(
        self,
    ) -> None:
        """Scenario: Live filtering on bulk, article, delivery, batch, and
        vessel lists."""
        item = self.item("CH-0012")
        unnumbered = self.item(None, "Zimt-Derivat")
        flask = self.vessel("CH-0012", number="B-1", flask=True)
        note = self.deliver(item, 1, number="LS-1")
        used_up = self.vessel("CH-0012", amount="0", number="USED-1")

        res_bulk = self.client.get(
            f"{BULK}?flask=1&source=bogus&q=+CH+", **HTMX)
        root_bulk = page(res_bulk)
        self.assert_live_element(
            root_bulk.find("form", id="filters"),
            root_bulk,
            expected_get=BULK,
            target="#item-rows",
            required_oob=BULK_OOB,
        )
        self.assert_scoped_triggers(
            root_bulk.find("form", id="filters"),
            has_search=True, has_select=True, has_checkbox=True,
        )
        self.assert_push_url(
            res_bulk,
            BULK,
            {"q": "CH", "flask": "1", "selected": str(flask.pk)},
        )

        res_article = self.client.get(
            f"{ARTICLES}?q=+zimt+&category=&unnumbered=1", **HTMX)
        root_article = page(res_article)
        self.assert_live_element(
            root_article.find("form", id="filters"),
            root_article,
            expected_get=ARTICLES,
            target="#item-rows",
            required_oob=ARTICLE_OOB,
        )
        self.assert_scoped_triggers(
            root_article.find("form", id="filters"),
            has_search=True, has_select=True, has_checkbox=True,
        )
        sid = str(unnumbered.article.substance_id)
        self.assertEqual(row_keys(root_article), [sid])
        self.assert_push_url(
            res_article,
            ARTICLES,
            {"q": "zimt", "unnumbered": "1", "selected": sid},
            exact_url=f"{ARTICLES}?q=zimt&unnumbered=1&selected={sid}",
        )

        res_note = self.client.get(
            f"{DELIVERIES}?q=+LS+&item=abc", **HTMX)
        root_note = page(res_note)
        self.assert_live_element(
            root_note.find("form", id="filters"),
            root_note,
            expected_get=DELIVERIES,
            target="#item-rows",
            required_oob=DELIVERY_OOB,
        )
        self.assert_scoped_triggers(
            root_note.find("form", id="filters"),
            has_search=True, has_select=True, has_checkbox=False,
        )
        self.assert_push_url(
            res_note,
            DELIVERIES,
            {"q": "LS", "selected": str(note.pk)},
        )

        res_batch = self.client.get(
            f"{BATCHES}?q=+B-1+&sort=bogus", **HTMX)
        root_batch = page(res_batch)
        self.assert_live_element(
            root_batch.find("form", cls="lab-filters"),
            root_batch,
            expected_get=BATCHES,
            target="#item-rows",
            required_oob=BATCH_OOB,
        )
        self.assert_scoped_triggers(
            root_batch.find("form", cls="lab-filters"),
            has_search=True, has_select=False, has_checkbox=False,
        )
        chosen = row_keys(root_batch)[0]
        self.assertEqual(chosen, str(flask.batch_id))
        self.assert_push_url(
            res_batch,
            BATCHES,
            {"q": "B-1", "selected": chosen},
            exact_url=f"{BATCHES}?q=B-1&selected={chosen}",
        )

        res_vessel = self.client.get(
            f"{VESSELS}?kind=bogus&empty=1&sort=amount", **HTMX)
        root_vessel = page(res_vessel)
        self.assert_live_element(
            root_vessel.find("form", cls="lab-filters"),
            root_vessel,
            expected_get=VESSELS,
            target="#item-rows",
            required_oob=VESSEL_OOB,
        )
        self.assert_scoped_triggers(
            root_vessel.find("form", cls="lab-filters"),
            has_search=False, has_select=True, has_checkbox=True,
        )
        chosen = row_keys(root_vessel)[0]
        self.assertEqual(chosen, str(used_up.pk))
        self.assert_push_url(
            res_vessel,
            VESSELS,
            {"empty": "1", "sort": "amount", "selected": chosen},
            exact_url=f"{VESSELS}?empty=1&sort=amount&selected={chosen}",
        )

    def test_vessel_flask_filters_in_the_push_url(self) -> None:
        self.item("CH-0012")
        flask = self.vessel("CH-0012", amount="0", flask=True)
        for query, filters in (
            ("kind=flask&flask=1&empty=1", {"flask": "1", "empty": "1"}),
            ("kind=end-product&flask=1&empty=1&sort=amount",
             {"kind": "end-product", "flask": "1", "empty": "1",
              "sort": "amount"}),
        ):
            with self.subTest(query=query):
                response = self.client.get(f"{VESSELS}?{query}", **HTMX)
                self.assert_push_url(
                    response, VESSELS, {**filters, "selected": str(flask.pk)})

    def test_canonical_push_url_edge_cases_on_other_lists(self) -> None:
        shelf_1 = make_place("Shelf 1")
        item = self.item("CH-0012")
        vessel = self.vessel("CH-0012", source="made", location=shelf_1)
        note = self.deliver(item, 1, number="LS-1")

        self.assert_push_url(
            self.client.get(
                f"{BULK}?location=+{shelf_1.pk}+&source=made&flask=0", **HTMX),
            BULK,
            {
                "location": str(shelf_1.pk),
                "source": "made",
                "selected": str(vessel.pk),
            },
        )
        self.assert_push_url(
            self.client.get(f"{BULK}?q=nothing&selected={vessel.pk}", **HTMX),
            BULK,
            {"q": "nothing"},
        )
        self.assert_push_url(
            self.client.get(
                f"{DELIVERIES}?item={item.pk}&q=+LS+", **HTMX),
            DELIVERIES,
            {"q": "LS", "item": str(item.pk), "selected": str(note.pk)},
        )
        self.assert_push_url(
            self.client.get(
                f"{DELIVERIES}?q=nothing&selected={note.pk}", **HTMX),
            DELIVERIES,
            {"q": "nothing"},
        )
        self.assert_push_url(
            self.client.get(f"{BATCHES}?q=+&foo=bar", **HTMX),
            BATCHES,
            {"selected": str(vessel.batch_id)},
            exact_url=f"{BATCHES}?selected={vessel.batch_id}",
        )
        self.assert_push_url(
            self.client.get(f"{BATCHES}?q=nothing", **HTMX),
            BATCHES,
            {"q": "nothing"},
            exact_url=f"{BATCHES}?q=nothing",
        )
        self.assert_push_url(
            self.client.get(f"{VESSELS}?kind=intermediate&empty=0", **HTMX),
            VESSELS,
            {"kind": "intermediate"},
            exact_url=f"{VESSELS}?kind=intermediate",
        )
        self.assert_push_url(
            self.client.get(VESSELS, **HTMX),
            VESSELS,
            {"selected": str(vessel.pk)},
            exact_url=f"{VESSELS}?selected={vessel.pk}",
        )


class SplitViewDetailReplaceUrlTests(LiveListAssertions, InventoryCase):
    """``HX-Replace-Url``, single ``#item-detail`` body, and ``Vary`` across
    all eight split-view detail endpoints."""

    def test_inventory_detail_endpoints_replace_the_list_url(self) -> None:
        """Scenario: Inventory detail endpoints replace the list URL."""
        esters = make_category("Esters", label_de="Ester")
        shelf_1 = make_place("Shelf 1")
        item = self.item("CH-0012", category=esters)
        lot = self.vessel("Acetophenone", location=shelf_1)
        lot_sid = str(lot.batch.substance_id)

        res_same = self.client.get(
            f"/inventory/items/{item.pk}/detail/",
            **current(f"{LIST}?category={esters.pk}&selected=999"),
        )
        self.assert_single_detail_fragment(res_same, str(item.pk))
        self.assertEqual(
            res_same["HX-Replace-Url"],
            f"{LIST}?category={esters.pk}&selected={item.pk}",
        )

        res_keep = self.client.get(
            f"{INTERMEDIATES}{lot_sid}/?location={shelf_1.pk}",
            **HTMX,
        )
        self.assert_single_detail_fragment(res_keep, lot_sid)
        self.assertEqual(
            res_keep["HX-Replace-Url"],
            f"{INTERMEDIATES}?"
            f"location={shelf_1.pk}&selected={lot_sid}&lot={lot.pk}",
        )

        batch = self.vessel("CH-0012", number="KL-9").batch
        res_batch = self.client.get(
            f"/inventory/batches/{batch.pk}/detail/",
            **current(f"{BATCHES}?q=KL&sort=yield"),
        )
        self.assert_single_detail_fragment(res_batch, str(batch.pk))
        self.assertEqual(
            res_batch["HX-Replace-Url"],
            f"{BATCHES}?q=KL&sort=yield&selected={batch.pk}",
        )

        unnumbered = self.item(None, "Neuverbindung 9")
        un_sid = str(unnumbered.article.substance_id)
        res_article = self.client.get(
            f"{ARTICLES}{un_sid}/",
            **current(f"{ARTICLES}?unnumbered=1&selected=nope"),
        )
        self.assert_single_detail_fragment(res_article, un_sid)
        self.assertEqual(
            res_article["HX-Replace-Url"],
            f"{ARTICLES}?unnumbered=1&selected={un_sid}",
        )

        res_foreign = self.client.get(
            f"/inventory/items/{item.pk}/detail/",
            **current(
                f"{LIST}?category={esters.pk}&selected=999",
                host="evil.example",
            ),
        )
        self.assert_single_detail_fragment(res_foreign, str(item.pk))
        self.assertEqual(
            res_foreign["HX-Replace-Url"],
            f"{LIST}?selected={item.pk}",
        )

    def test_all_eight_detail_endpoints_vary_and_replace_url(self) -> None:
        """Scenario: Split-view detail response sets HX-Replace-Url."""
        esters = make_category("Esters", label_de="Ester")
        shelf_1 = make_place("Shelf 1")
        sigma = make_supplier("Sigma")
        item = self.item("CH-0012", category=esters)
        bulk_v = self.vessel("CH-0012", flask=True)
        note = self.deliver(item, 1, number="LS-1")
        lots = {
            INTERMEDIATES: self.vessel("Acetophenone", location=shelf_1),
            CHEMICALS: self.vessel("Benzaldehyde", source="bought",
                                   supplier=sigma),
        }
        batch_v = self.vessel("CH-0012", number="KL-2")
        int_sid = str(lots[INTERMEDIATES].batch.substance_id)
        chem_sid = str(lots[CHEMICALS].batch.substance_id)
        art_sid = str(item.article.substance_id)

        endpoints = [
            (f"/inventory/items/{item.pk}/detail/", LIST,
             f"category={esters.pk}", str(item.pk), False),
            (f"{INTERMEDIATES}{int_sid}/", INTERMEDIATES,
             f"location={shelf_1.pk}", int_sid, True),
            (f"{CHEMICALS}{chem_sid}/", CHEMICALS,
             f"supplier={sigma.pk}", chem_sid, True),
            (f"{BULK}{bulk_v.pk}/", BULK,
             "flask=1", str(bulk_v.pk), False),
            (f"{ARTICLES}{art_sid}/", ARTICLES,
             f"category={esters.pk}", art_sid, False),
            (f"{DELIVERIES}{note.pk}/detail/", DELIVERIES,
             "q=LS", str(note.pk), False),
            (f"{BATCHES}{batch_v.batch_id}/detail/", BATCHES,
             "q=KL", str(batch_v.batch_id), False),
            (f"{VESSELS}{bulk_v.pk}/detail/", VESSELS,
             "kind=end-product&flask=1&empty=1&sort=amount",
             str(bulk_v.pk), False),
        ]
        for detail_url, base_url, flt, rec_id, keep_query in endpoints:
            # The category lists name the first lot of the substance too.
            lot = (f"&lot={lots[base_url].pk}" if base_url in lots else "")
            with self.subTest(detail_url=detail_url):
                same = self.client.get(
                    detail_url,
                    **current(f"{base_url}?{flt}&selected=stale"),
                )
                self.assert_single_detail_fragment(same, rec_id)
                self.assertLessEqual(
                    {"hx-request", "hx-current-url"}, vary_of(same))
                self.assertEqual(
                    same["HX-Replace-Url"],
                    f"{base_url}?{flt}&selected={rec_id}{lot}",
                )

                foreign = self.client.get(
                    detail_url,
                    **current(
                        f"{base_url}?{flt}&selected=stale",
                        host="foreign.example",
                    ),
                )
                self.assert_single_detail_fragment(foreign, rec_id)
                self.assertLessEqual(
                    {"hx-request", "hx-current-url"}, vary_of(foreign))
                self.assertEqual(
                    foreign["HX-Replace-Url"],
                    f"{base_url}?selected={rec_id}{lot}",
                )

                absent = self.client.get(detail_url, **HTMX)
                self.assert_single_detail_fragment(absent, rec_id)
                self.assertLessEqual(
                    {"hx-request", "hx-current-url"}, vary_of(absent))
                self.assertEqual(
                    absent["HX-Replace-Url"],
                    f"{base_url}?selected={rec_id}{lot}",
                )

                if keep_query:
                    fallback = self.client.get(
                        f"{detail_url}?{flt}",
                        **current(
                            f"{base_url}?supplier=evil&selected=stale",
                            host="foreign.example",
                        ),
                    )
                    self.assert_single_detail_fragment(fallback, rec_id)
                    self.assertEqual(
                        fallback["HX-Replace-Url"],
                        f"{base_url}?{flt}&selected={rec_id}{lot}",
                    )

    def test_the_lot_endpoints_vary_and_replace_the_url(self) -> None:
        """The lot endpoints answer with ``#lot-detail`` alone and name the
        substance and the lot ("Lists by substance")."""
        shelf_1 = make_place("Shelf 1")
        sigma = make_supplier("Sigma")
        v_int = self.vessel("Acetophenone", location=shelf_1)
        v_chem = self.vessel("Benzaldehyde", source="bought",
                             supplier=sigma)
        lots = {
            INTERMEDIATES: (str(v_int.batch.substance_id),
                            f"location={shelf_1.pk}", v_int),
            CHEMICALS: (str(v_chem.batch.substance_id),
                        f"supplier={sigma.pk}", v_chem),
        }
        for base_url, (sid, flt, vessel) in lots.items():
            detail_url = f"{base_url}{sid}/lots/{vessel.pk}/"
            wanted = f"{base_url}?{flt}&selected={sid}&lot={vessel.pk}"
            with self.subTest(base_url=base_url):
                same = self.client.get(
                    detail_url,
                    **current(f"{base_url}?{flt}&selected=stale&lot=0"))
                self.assert_single_detail_fragment(
                    same, str(vessel.pk), "lot-detail")
                self.assertLessEqual(
                    {"hx-request", "hx-current-url"}, vary_of(same))
                self.assertEqual(same["HX-Replace-Url"], wanted)

                foreign = self.client.get(
                    detail_url,
                    **current(f"{base_url}?{flt}&selected=stale",
                              host="foreign.example"))
                self.assert_single_detail_fragment(
                    foreign, str(vessel.pk), "lot-detail")
                self.assertEqual(
                    foreign["HX-Replace-Url"],
                    f"{base_url}?selected={sid}&lot={vessel.pk}")

                plain = self.client.get(detail_url)
                self.assertIn(plain.status_code, (302, 303))
                self.assertEqual(
                    dict(parse_qsl(urlsplit(plain["Location"]).query)),
                    {"selected": sid, "lot": str(vessel.pk)})
