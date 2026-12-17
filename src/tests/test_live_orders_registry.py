"""Tests of HTMX live filtering and canonical HX-Push-Url
on /orders/ and /registry/ (task-tracker: Live order list;
lab-registry: Live substance list).
"""

import json
from typing import Any

from . import add_task, field_value, make_order, page, past, test_shell
from .main_lists_support import unframed_controls
from .test_inventory_dialogs import HTMX, vary_of
from .test_inventory_live_lists import (ROW_ATTRIBUTES, SORT_ATTRIBUTES,
                                        LiveListAssertions)
from .test_registry_pages import RegistryCase
from .test_order_list import ListCase

ORDERS_URL = "/orders/"
REGISTRY_URL = "/registry/"
MIDDLE_DOT = "·"
ORDER_OOB = ["#order-counts:outerMorph", "#item-head:outerMorph",
             "#item-detail:outerMorph", "#filter-selected:outerMorph"]
SUBSTANCE_OOB = ["#substance-count:outerMorph", "#item-head:outerMorph",
                 "#item-detail:outerMorph", "#filter-selected:outerMorph"]


class LivePageContractMixin(LiveListAssertions):
    """Shared structural, header, and CSP assertions for live list pages."""

    def assert_no_data_submit(self, root: Any) -> None:
        self.assertEqual(
            [e.tag for e in root.walk() if "data-submit" in e.attrs],
            [],
        )

    def assert_live_filter_form(
        self,
        root: Any,
        *,
        url: str,
        target: str,
        oob_entries: list[str],
    ) -> None:
        self.assert_no_data_submit(root)
        form = root.find("form", id="filters")
        self.assertIsNotNone(form)
        self.assertIn("lab-filters", form.classes)
        self.assertEqual(form.get("method"), "get")
        self.assertEqual(form.get("action"), url)
        self.assert_no_submit_control(form)
        entries = self.assert_live_element(
            form,
            root,
            expected_get=url,
            target=target,
            required_oob=set(oob_entries),
        )
        self.assertEqual(entries, oob_entries)
        self.assert_scoped_triggers(
            form,
            has_search=True,
            has_select=True,
            has_checkbox=False,
        )
        self.assertNotRegex(form.get("hx-trigger") or "", r"\bchanged\b")

    def assert_live_header_links(
        self,
        url: str,
        count: str,
        sortable: int,
    ) -> None:
        """The header links of the list at URL update ``#item-rows``
        in place, and out of band the count COUNT, ``#item-head``,
        ``#item-detail`` and ``#filters``."""
        root = page(self.client.get(url + "?state=all", **HTMX))
        head = root.find(id="item-head")
        self.assertIsNotNone(head)
        self.assert_inherited_list_attributes(head, SORT_ATTRIBUTES)
        links = head.find_all("a")
        self.assertEqual(len(links), sortable)
        wanted = [f"#{count}:outerMorph", "#item-head:outerMorph",
                  "#item-detail:outerMorph", "#filters:outerMorph"]
        for link in links:
            with self.subTest(link=link.text()):
                self.assertTrue(link.get("href"))
                entries = self.assert_live_element(
                    link, root, expected_get=link.get("href"),
                    target="#item-rows", required_oob=set(wanted))
                self.assertEqual(entries, wanted)

    def assert_complete_page_variants(
        self,
        *,
        base_url: str,
        full_url: str,
        expected_push_url: str,
        target: str,
        oob_entries: list[str],
    ) -> None:
        htmx_res = self.client.get(full_url, **HTMX)
        plain_res = self.client.get(full_url)
        obsolete_header = self.client.get(
            full_url, **HTMX, HTTP_HX_HISTORY_RESTORE_REQUEST="true")
        self.assertIn("HX-Push-Url", htmx_res)
        self.assertEqual(htmx_res["HX-Push-Url"], expected_push_url)
        self.assertEqual(obsolete_header.get("HX-Push-Url"),
                         expected_push_url)
        self.assertNotIn("HX-Push-Url", plain_res)
        for label, res in (
            ("htmx", htmx_res),
            ("plain", plain_res),
        ):
            with self.subTest(kind=label):
                test_shell.ShellTests.assert_scripts(self, res)
                self.assertIn("hx-request", vary_of(res))
                self.assertNotIn("hx-history-restore-request", vary_of(res))
                root = page(res)
                self.assertIsNotNone(root.find("html"))
                self.assertIsNotNone(root.find("main", id="main"))
                self.assertIsNotNone(root.find("table"))
                self.assert_live_filter_form(
                    root,
                    url=base_url,
                    target=target,
                    oob_entries=oob_entries,
                )
                self.assert_inherited_list_attributes(
                    root.find(id="item-rows"), ROW_ATTRIBUTES)
                meta = root.find("meta", attrs={"name": "htmx-config"})
                cfg = json.loads(meta.get("content"))
                self.assertEqual(cfg.get("history"), "reload")


class OrderListLiveTests(LivePageContractMixin, ListCase):
    """Live filtering and canonical HX-Push-Url on
    ``/orders/`` (task-tracker: Live order list).
    """

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        cls.planned = make_order(
            cls.kl, substance="Alpha", assignee=cls.kl, priority="low",
        )
        cls.running = make_order(
            cls.kl, substance="Beta", assignee=cls.ae, priority="high",
            started=past(1),
        )
        cls.followup = make_order(
            cls.kl, substance="Delta", assignee=None, priority="low",
            started=past(1), ended=past(2),
        )
        add_task(cls.followup, "report")
        add_task(cls.followup, "qc", status="done")
        cls.done = make_order(
            cls.kl, substance="Gamma", assignee=None, started=past(1),
            ended=past(2),
        )
        add_task(cls.done, "report", status="done")
        add_task(cls.done, "qc", status="done")
        cls.cancelled = make_order(
            cls.kl, substance="Epsilon", assignee=cls.kl, cancelled=True,
        )

    def row_ids(self, root: Any) -> list[str]:
        tbody = root.find("tbody", id="item-rows")
        self.assertIsNotNone(tbody)
        return [tr.get("id") for tr in tbody.find_all("tr")
                if tr.get("data-item") is not None]

    def row_keys(self, root: Any) -> list[str]:
        return [tr.get("data-item") for tr in
                root.find("tbody", id="item-rows").find_all("tr")
                if tr.get("data-item") is not None]

    def test_the_filter_controls_are_inline(self) -> None:
        for kind, extra in (("plain", {}), ("htmx", HTMX)):
            with self.subTest(kind=kind):
                root = page(self.client.get(ORDERS_URL, **extra))
                form = root.find("form", id="filters")
                self.assertTrue(form.find("select"))
                self.assertEqual(unframed_controls(form), [])

    def test_live_filtering_and_canonical_push_url(self) -> None:
        """Scenario: Live filtering and canonical URL on the order list."""
        cases = [
            (
                f"{ORDERS_URL}?state=active&person=kl&priority=bogus"
                "&q=+Alpha+",
                {"person": "KL", "q": "Alpha"},
                f"{ORDERS_URL}?person=KL&q=Alpha",
                [self.planned],
                f"1 geplant {MIDDLE_DOT} 0 in Arbeit "
                f"{MIDDLE_DOT} 0 Nacharbeit",
            ),
            (
                f"{ORDERS_URL}?state=all&person=none",
                {"state": "all", "person": "none"},
                f"{ORDERS_URL}?state=all&person=none",
                [self.done, self.followup],
                f"0 geplant {MIDDLE_DOT} 0 in Arbeit "
                f"{MIDDLE_DOT} 1 Nacharbeit",
            ),
            (
                f"{ORDERS_URL}?state=running&sort=number",
                {"state": "running", "sort": "number"},
                f"{ORDERS_URL}?state=running&sort=number",
                [self.running],
                f"1 geplant {MIDDLE_DOT} 1 in Arbeit "
                f"{MIDDLE_DOT} 1 Nacharbeit",
            ),
            (
                f"{ORDERS_URL}?priority=high",
                {"priority": "high"},
                f"{ORDERS_URL}?priority=high",
                [self.running],
                f"0 geplant {MIDDLE_DOT} 1 in Arbeit "
                f"{MIDDLE_DOT} 0 Nacharbeit",
            ),
            (
                f"{ORDERS_URL}?state=bogus",
                {},
                ORDERS_URL,
                [self.running, self.planned, self.followup],
                f"1 geplant {MIDDLE_DOT} 1 in Arbeit "
                f"{MIDDLE_DOT} 1 Nacharbeit",
            ),
            (
                f"{ORDERS_URL}?q=no-match",
                {"q": "no-match"},
                f"{ORDERS_URL}?q=no-match",
                [],
                f"0 geplant {MIDDLE_DOT} 0 in Arbeit "
                f"{MIDDLE_DOT} 0 Nacharbeit",
            ),
        ]
        for (query, expected_q, exact_url, expected_orders,
             counts_text) in cases:
            with self.subTest(query=query):
                if expected_orders:
                    chosen = expected_orders[0].number
                    expected_q = {**expected_q, "selected": chosen}
                    exact_url += ("&" if "?" in exact_url else "?") \
                        + f"selected={chosen}"
                res = self.client.get(query, **HTMX)
                test_shell.ShellTests.assert_scripts(self, res)
                self.assertIn("hx-request", vary_of(res))
                self.assertNotIn("hx-history-restore-request", vary_of(res))
                self.assert_push_url(
                    res, ORDERS_URL, expected_q, exact_url=exact_url,
                )
                root = page(res)
                self.assert_live_filter_form(
                    root,
                    url=ORDERS_URL,
                    target="#item-rows",
                    oob_entries=ORDER_OOB,
                )
                self.assertEqual(
                    self.row_ids(root),
                    [f"order-row-{t.pk}" for t in expected_orders],
                )
                self.assertEqual(self.row_keys(root),
                                 [t.number for t in expected_orders])
                counts = root.find(id="order-counts")
                self.assertIsNotNone(counts)
                self.assertEqual(counts.text(), counts_text)

    def test_the_header_links_update_the_list_in_place(self) -> None:
        self.assert_live_header_links(ORDERS_URL, "order-counts", 9)

    def test_the_filter_form_hides_nothing_in_the_default_order(self) -> None:
        root = page(self.client.get(ORDERS_URL, **HTMX))
        form = root.find("form", id="filters")
        names = {i.get("name") for i in form.find_all("input", type="hidden")}
        self.assertNotIn("sort", names)
        root = page(self.client.get(f"{ORDERS_URL}?sort=number&dir=desc"))
        found = {i.get("name"): i.get("value") for i in
                 root.find("form", id="filters").find_all(
                     "input", type="hidden")}
        self.assertEqual((found.get("sort"), found.get("dir")),
                         ("number", "desc"))

    def test_htmx_get_and_plain_get(self) -> None:
        """Scenario: Live filtering and canonical URL."""
        self.assert_complete_page_variants(
            base_url=ORDERS_URL,
            full_url=f"{ORDERS_URL}?state=running",
            expected_push_url=(f"{ORDERS_URL}?state=running"
                               f"&selected={self.running.number}"),
            target="#item-rows",
            oob_entries=ORDER_OOB,
        )


class RegistryListLiveTests(LivePageContractMixin, RegistryCase):
    """Live filtering, unknown filter preservation, and canonical
    HX-Push-Url on ``/registry/`` (lab-registry: Live substance
    list).
    """

    def row_ids(self, root: Any) -> list[str]:
        tbody = root.find("tbody", id="item-rows")
        self.assertIsNotNone(tbody)
        return [tr.get("id") for tr in tbody.find_all("tr")
                if tr.get("data-item") is not None]

    def row_keys(self, root: Any) -> list[str]:
        return [tr.get("data-item") for tr in
                root.find("tbody", id="item-rows").find_all("tr")
                if tr.get("data-item") is not None]

    def test_the_filter_controls_are_inline(self) -> None:
        for kind, extra in (("plain", {}), ("htmx", HTMX)):
            with self.subTest(kind=kind):
                root = page(self.client.get("/registry/", **extra))
                form = root.find("form", id="filters")
                self.assertTrue(form.find("select"))
                self.assertEqual(unframed_controls(form), [])

    def assert_selected_option(
        self, root: Any, field: str, expected: str,
    ) -> None:
        select = root.find("select", name=field)
        self.assertIsNotNone(select)
        selected = [
            opt.get("value") for opt in select.find_all("option")
            if "selected" in opt.attrs
        ]
        self.assertEqual(selected, [expected])
        self.assertEqual(field_value(root, field), expected)

    def test_live_filtering_and_canonical_push_url(self) -> None:
        """Scenario: Live filtering and canonical URL on the substance list."""
        cinnamic = self.records["cinnamic"]
        acetophenone = self.records["acetophenone"]
        bare = self.records["bare"]
        all_rows = sorted(
            [cinnamic, acetophenone, bare],
            key=lambda s: (s.shown_name.casefold(), s.pk),
        )
        final_id = str(cinnamic.group_id)
        cases = [
            (
                f"{REGISTRY_URL}?q=+zimt+&group=+{final_id}+&class=",
                {"q": "zimt", "group": final_id},
                f"{REGISTRY_URL}?q=zimt&group={final_id}",
                [cinnamic],
                "1",
                ("group", final_id),
            ),
            (
                f"{REGISTRY_URL}?group=nope",
                {"group": "nope"},
                f"{REGISTRY_URL}?group=nope",
                [],
                "0",
                ("group", "nope"),
            ),
            (
                f"{REGISTRY_URL}?group=999999",
                {"group": "999999"},
                f"{REGISTRY_URL}?group=999999",
                [],
                "0",
                ("group", "999999"),
            ),
            (
                f"{REGISTRY_URL}?group=nope&q=zimt",
                {"q": "zimt", "group": "nope"},
                f"{REGISTRY_URL}?q=zimt&group=nope",
                [],
                "0",
                ("group", "nope"),
            ),
            (
                f"{REGISTRY_URL}?group=&q=zimt",
                {"q": "zimt"},
                f"{REGISTRY_URL}?q=zimt",
                [cinnamic],
                "1",
                ("group", None),
            ),
            (
                f"{REGISTRY_URL}?q=+",
                {},
                REGISTRY_URL,
                all_rows,
                "3",
                ("group", None),
            ),
            (
                f"{REGISTRY_URL}?class=nope",
                {"class": "nope"},
                f"{REGISTRY_URL}?class=nope",
                [],
                "0",
                ("class", "nope"),
            ),
            (
                f"{REGISTRY_URL}?class=nope&q=zimt",
                {"q": "zimt", "class": "nope"},
                f"{REGISTRY_URL}?q=zimt&class=nope",
                [],
                "0",
                ("class", "nope"),
            ),
            (
                f"{REGISTRY_URL}?class=&q=zimt",
                {"q": "zimt"},
                f"{REGISTRY_URL}?q=zimt",
                [cinnamic],
                "1",
                ("class", None),
            ),
            (
                f"{REGISTRY_URL}?group=&q=zimt&sort=formula&dir=desc",
                {"q": "zimt", "sort": "formula", "dir": "desc"},
                f"{REGISTRY_URL}?q=zimt&sort=formula&dir=desc",
                [cinnamic],
                "1",
                ("group", None),
            ),
        ]
        for (
            query,
            expected_q,
            exact_url,
            expected_subs,
            count_text,
            (select_name, selected_value),
        ) in cases:
            with self.subTest(query=query):
                if expected_subs:
                    chosen = str(expected_subs[0].pk)
                    expected_q = {**expected_q, "selected": chosen}
                    exact_url += ("&" if "?" in exact_url else "?") \
                        + f"selected={chosen}"
                res = self.client.get(query, **HTMX)
                test_shell.ShellTests.assert_scripts(self, res)
                self.assertIn("hx-request", vary_of(res))
                self.assertNotIn("hx-history-restore-request", vary_of(res))
                self.assert_push_url(
                    res, REGISTRY_URL, expected_q, exact_url=exact_url,
                )
                root = page(res)
                self.assert_live_filter_form(
                    root,
                    url=REGISTRY_URL,
                    target="#item-rows",
                    oob_entries=SUBSTANCE_OOB,
                )
                self.assertEqual(
                    self.row_ids(root),
                    [f"substance-row-{s.pk}" for s in expected_subs],
                )
                self.assertEqual(self.row_keys(root),
                                 [str(s.pk) for s in expected_subs])
                count_el = root.find(id="substance-count")
                self.assertIsNotNone(count_el)
                self.assertEqual(count_el.text(), count_text)
                if selected_value is not None:
                    self.assert_selected_option(
                        root, select_name, selected_value,
                    )
                else:
                    self.assertIn(
                        field_value(root, select_name), ("", None),
                    )

    def test_the_header_links_update_the_list_in_place(self) -> None:
        self.assert_live_header_links(REGISTRY_URL, "substance-count", 5)

    def test_htmx_get_and_plain_get(self) -> None:
        """Scenario: Live filtering and canonical URL."""
        cinnamic = self.records["cinnamic"]
        self.assert_complete_page_variants(
            base_url=REGISTRY_URL,
            full_url=f"{REGISTRY_URL}?q=zimt",
            expected_push_url=(f"{REGISTRY_URL}?q=zimt"
                               f"&selected={cinnamic.pk}"),
            target="#item-rows",
            oob_entries=SUBSTANCE_OOB,
        )
