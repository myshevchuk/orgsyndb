"""Tests of the sequence list and its details (procedures: Sequence list;
web-app: Main lists, Live lists, Form dialogs).
"""

from typing import Any

from django.contrib.auth import get_user_model
from django.test import override_settings

from collection.models import Sequence
from registry.models import Substance

from . import berlin, field_value, page, table, ticking
from .collection_support import (CollectionCase, make_entry,
                                 make_entry_substance, make_procedure,
                                 make_sequence, make_step, option_value)
from .demo_support import SeededCase
from .main_lists_support import (band_controls, band_part, band_tabs,
                                 body_rows, cells, filter_name, headers_of,
                                 must_pane, pane_head, query_of, replaced,
                                 row_keys, texts_of_links, unframed_controls)
from .registry_support import substance_url
from .test_inventory_dialogs import HTMX, current, vary_of
from .test_live_tasks_registry import LivePageContractMixin
from .widget_support import widget, widget_grid

PROCEDURES = "/lab/procedures/"
SEQUENCES = "/lab/sequences/"
COLUMNS_DE = ["ID", "Titel", "Ziel", "Stufen", "Status"]
COLUMNS_EN = ["ID", "Title", "Target", "Steps", "State"]
SEQ_OOB = ["#sequence-counts:outerMorph", "#item-head:outerMorph",
           "#item-detail:outerMorph", "#filter-selected:outerMorph"]
MIDDLE_DOT = "·"


class SequenceListCase(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(ticking(berlin(2026, 11, 1, 9)))
        self.kl = get_user_model().objects.get(username="klehmann")

    def listing(self, query: str = "", **extra: Any) -> Any:
        response = self.client.get(SEQUENCES + query, **extra)
        self.assertEqual(response.status_code, 200, query)
        return page(response)

    def shown(self, query: str = "") -> list[str]:
        return row_keys(self.listing(query))

    def usable_sequence(self, key: str = "SEQ-0001",
                        target: str = "salicylic-acid",
                        title: str = "Salicylsäure-Weg") -> Any:
        proc = make_procedure(f"OSDB-{key.removeprefix('SEQ-')}",
                              title="Salicylsäure")
        entry = make_entry(proc, f"methyl-salicylate >> {target}", 1)
        make_entry_substance(entry, "methyl-salicylate", "substrate", 1)
        make_entry_substance(entry, target, "product", 1, yield_percent=80)
        seq = make_sequence(key, target=target, title=title)
        make_step(seq, entry, 1)
        return seq


class SequenceListTests(SequenceListCase):
    """Columns, states, counts, search, filters, live updates and
    actions."""

    def test_sequences_and_their_states(self) -> None:
        """Scenario: Sequences and their states."""
        self.usable_sequence("SEQ-0001", target="salicylic-acid",
                             title="Brauchbar")
        make_sequence("SEQ-0002", target="cinnamic-acid", title="Leer")
        make_sequence("SEQ-0003", target="acetophenone", title="Weg",
                      withdrawn=True)

        default = self.listing()
        self.assertEqual(row_keys(default), ["SEQ-0001", "SEQ-0002"])
        _h, rows = table(default)
        self.assertEqual(rows[0]["Status"].text(), "Verwendbar")
        self.assertEqual(rows[1]["Status"].text(), "Nicht verwendbar")
        counts = default.find(id="sequence-counts")
        self.assertIsNotNone(counts)
        self.assertEqual(counts.text(),
                         f"1 verwendbar {MIDDLE_DOT} 1 nicht verwendbar")

        unusable = self.listing("?state=unusable")
        self.assertEqual(row_keys(unusable), ["SEQ-0002"])
        self.assertEqual(unusable.find(id="sequence-counts").text(),
                         f"1 verwendbar {MIDDLE_DOT} 1 nicht verwendbar")

        self.assertEqual(self.shown("?state=usable"), ["SEQ-0001"])
        self.assertEqual(self.shown("?state=withdrawn"), ["SEQ-0003"])

        every = self.listing("?state=all")
        self.assertEqual(row_keys(every), ["SEQ-0001", "SEQ-0002", "SEQ-0003"])
        _h, all_rows = table(every)
        self.assertEqual(all_rows[2]["Status"].text(), "Zurückgezogen")

    def test_columns_links_and_english_labels(self) -> None:
        self.usable_sequence("SEQ-0001", target="cinnamic-acid",
                             title="Zimtsäureweg")
        make_sequence("SEQ-0002", target="acetophenone", title="Leer")

        anon = self.listing()
        header, rows = table(anon)
        self.assertEqual(header, COLUMNS_DE)
        self.assertEqual(
            [a.get("href") for a in rows[0]["ID"].find_all("a")],
            ["/lab/sequences/SEQ-0001/"])
        self.assertEqual(rows[0]["Titel"].text(), "Zimtsäureweg")
        self.assertEqual(rows[0]["Ziel"].text(), "(E)-Zimtsäure")
        self.assertEqual(
            [a.get("href") for a in rows[0]["Ziel"].find_all("a")],
            [substance_url("cinnamic-acid")])
        self.assertEqual(rows[0]["Stufen"].text(), "1")
        self.assertEqual(rows[1]["Stufen"].text(), "0")
        self.assertNotIn("Neuer Syntheseweg", anon.text())
        self.assertIsNone(anon.find("a", href="/lab/sequences/new/"))

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.client.force_login(self.kl)
            en_root = self.listing()
        en_header, en_rows = table(en_root)
        self.assertEqual(en_header, COLUMNS_EN)
        self.assertEqual(en_rows[0]["Target"].text(), "(E)-Cinnamic acid")
        self.assertEqual(en_rows[0]["State"].text(), "Usable")
        self.assertEqual(en_rows[1]["State"].text(), "Not usable")
        self.assertEqual(en_root.find(id="sequence-counts").text(),
                         f"1 usable {MIDDLE_DOT} 1 not usable")
        self.assertEqual(
            [a.text() for a in en_root.find_all(
                "a", href="/lab/sequences/new/")],
            ["New sequence"])

    def test_tabs_and_new_sequence_from_list_leads_to_new_page(self) -> None:
        self.usable_sequence("SEQ-0001")
        self.client.force_login(self.kl)
        root = self.listing()
        self.assertEqual(
            [(label, path, count)
             for label, path, count, _ in band_tabs(root)],
            [("Vorschriften", PROCEDURES, 1),
             ("Synthesewege", SEQUENCES, 1)])
        link = root.find("a", href="/lab/sequences/new/")
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Neuer Syntheseweg")
        self.assertIn("data-dialog", link.attrs)

        form_root = page(self.client.get(
            "/lab/sequences/new/", **current(SEQUENCES)))
        target = option_value(form_root, "target", "cinnamic-acid")
        res = self.client.post(
            "/lab/sequences/new/",
            {"title": "Neuer Weg", "target": target},
            **current(SEQUENCES))
        self.assertEqual(res.status_code, 204)
        self.assertEqual(res["HX-Redirect"], "/lab/sequences/SEQ-0002/")
        self.assertNotIn("HX-Trigger", res.headers)

    def test_filters_search_and_unknown_values(self) -> None:
        Substance.objects.filter(key="cinnamic-acid").update(short_name="ZS")
        self.usable_sequence("SEQ-0001", target="cinnamic-acid",
                             title="Alpha")
        make_sequence("SEQ-0002", target="acetophenone", title="Beta")
        make_sequence("SEQ-0003", target="acetophenone", title="Gamma",
                      withdrawn=True)

        for query in ("seq-0001", "ALPHA", "cinnamic-ac", "(E)-Cinnamic",
                      "zimts\u00e4ure", "ZS", "140-10-3", "osdb-0001"):
            with self.subTest(q=query):
                self.assertEqual(self.shown(f"?q={query}"), ["SEQ-0001"])

        bogus = self.listing("?state=bogus")
        self.assertEqual(row_keys(bogus), ["SEQ-0001", "SEQ-0002"])
        self.assertEqual(field_value(bogus, "state"), "active")

        form = bogus.find("form", id="filters")
        self.assertEqual([s.get("name") for s in form.find_all("select")],
                         ["state"])
        self.assertEqual(unframed_controls(form), [])
        self.assertEqual([filter_name(s) for s in form.find_all("select")],
                         ["Status"])
        self.assertIn("Synthesewege suchen",
                      form.find("input", name="q").parent.text())
        self.assertEqual(
            [c.get("name") for c in band_controls(bogus)
             if c.get("type") != "radio"],
            ["q", "state"])

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_form = self.listing().find("form", id="filters")
        self.assertIn("Search sequences",
                      en_form.find("input", name="q").parent.text())

    def test_sorting_by_title_both_ways(self) -> None:
        make_sequence("SEQ-0001", target="cinnamic-acid", title="Cäsium")
        make_sequence("SEQ-0002", target="cinnamic-acid", title="Brom")
        make_sequence("SEQ-0003", target="cinnamic-acid", title="Arsen")
        self.assertEqual(self.shown("?sort=title"),
                         ["SEQ-0003", "SEQ-0002", "SEQ-0001"])
        self.assertEqual(self.shown("?sort=title&dir=desc"),
                         ["SEQ-0001", "SEQ-0002", "SEQ-0003"])

    def test_no_paging_and_default_order_by_id(self) -> None:
        keys = [f"SEQ-{index:04d}" for index in range(1, 56)]
        for key in reversed(keys):
            make_sequence(key, target="cinnamic-acid", title=key)
        self.assertEqual(self.shown(), keys)


class LiveSequenceListTests(LivePageContractMixin, SequenceListCase):
    """Live updates and canonical HX-Push-Url on ``/lab/sequences/``."""

    def test_live_sequence_list(self) -> None:
        match = self.usable_sequence("SEQ-0001", target="cinnamic-acid",
                                     title="Zimtweg")
        make_sequence("SEQ-0002", target="acetophenone", title="Anderer")

        expected_push = (f"{SEQUENCES}?state=usable&q=Zimt"
                         f"&selected={match.key}")
        self.assert_complete_page_variants(
            base_url=SEQUENCES,
            full_url=f"{SEQUENCES}?state=usable&q=+Zimt+",
            expected_push_url=expected_push,
            target="#item-rows",
            oob_entries=SEQ_OOB,
        )
        res = self.client.get(
            f"{SEQUENCES}?state=bogus&q=+Zimt+", **HTMX)
        self.assertEqual(res["HX-Push-Url"],
                         f"{SEQUENCES}?q=Zimt&selected=SEQ-0001")
        rows = body_rows(page(res))
        self.assertEqual(
            [(r.get("id"), r.get("data-item")) for r in rows],
            [(f"sequence-row-{match.pk}", "SEQ-0001")])

    def test_header_links_update_in_place(self) -> None:
        self.usable_sequence("SEQ-0001")
        self.assert_live_header_links(SEQUENCES, "sequence-counts", 5)


class SequenceDetailsEndpointTests(SequenceListCase):
    """``/lab/sequences/<ID>/detail/`` and unusable/empty sequence panes."""

    def detail_url(self, key: str) -> str:
        return f"{SEQUENCES}{key}/detail/"

    def test_details_requested_with_and_without_htmx(self) -> None:
        empty = make_sequence("SEQ-0001", target="cinnamic-acid", title="Leer")
        withdrawn = make_sequence("SEQ-0002", target="acetophenone",
                                  title="Weg", withdrawn=True)

        htmx_res = self.client.get(
            self.detail_url(empty.key),
            **current(f"{SEQUENCES}?state=unusable"))
        self.assertEqual(
            replaced(self, htmx_res),
            f"{SEQUENCES}?state=unusable&selected=SEQ-0001")
        root = page(htmx_res)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        kids = [c for c in root.children if hasattr(c, "tag")]
        self.assertEqual([(c.get("id"), c.get("data-item")) for c in kids],
                         [("item-detail", "SEQ-0001")])
        self.assertLessEqual({"hx-request", "hx-current-url"}, vary_of(htmx_res))

        self.assertRedirects(
            self.client.get(self.detail_url(empty.key)),
            f"{SEQUENCES}?selected=SEQ-0001",
            fetch_redirect_response=False)
        self.assertRedirects(
            self.client.get(self.detail_url(withdrawn.key)),
            f"{SEQUENCES}?state=withdrawn&selected=SEQ-0002",
            fetch_redirect_response=False)

    def test_unusable_sequence_details_show_reason_and_no_steps_table(
            self) -> None:
        empty = make_sequence("SEQ-0001", target="cinnamic-acid", title="Leer")
        seq_page = page(self.client.get("/lab/sequences/SEQ-0001/"))
        pane = must_pane(self.listing("?selected=SEQ-0001"))
        self.assertIn("Nicht verwendbar", pane.text())
        self.assertIn(str(empty.unusable_reason), pane.text())
        self.assertIn(str(empty.unusable_reason), seq_page.text())
        self.assertEqual(
            [g for g in pane.find_all("table")
             if headers_of(g) == ["Stufe", "Vorschrift", "Produkte"]], [])

    def test_sequence_details_are_not_an_action(self) -> None:
        from collection.models import Sequence
        make_sequence("SEQ-0001", target="cinnamic-acid", title="Leer")
        self.client.force_login(self.kl)
        before = list(Sequence.objects.values_list("pk", "withdrawn"))
        for method in ("post", "put", "delete", "patch"):
            with self.subTest(method=method):
                res = getattr(self.client, method)(self.detail_url("SEQ-0001"))
                self.assertEqual(res.status_code, 405)
        self.assertEqual(
            list(Sequence.objects.values_list("pk", "withdrawn")), before)
        for extra in ({}, HTMX):
            self.assertEqual(
                self.client.get(self.detail_url("SEQ-9999"),
                                **extra).status_code, 404)


class DemoSequenceListAndDetailsTests(SeededCase):
    """Scenarios on the demo data set: Searching by procedure, Details of
    a sequence."""

    def test_searching_by_procedure(self) -> None:
        """Scenario: Searching by procedure."""
        self.assertEqual(row_keys(self.get(f"{SEQUENCES}?q=OSDB-0009")),
                         ["SEQ-0002"])

    def test_details_of_a_sequence(self) -> None:
        """Scenario: Details of a sequence."""
        pane = must_pane(self.get(f"{SEQUENCES}?selected=SEQ-0002"))
        self.assertEqual(pane.get("data-item"), "SEQ-0002")
        head = pane_head(pane)
        self.assertIsNotNone(head)
        title = head.find("h2", id="item-detail-title")
        self.assertIsNotNone(title)
        self.assertEqual(
            title.text(),
            f"SEQ-0002 {Sequence.objects.get(key='SEQ-0002').title}")
        self.assertEqual(title.find("a").get("href"),
                         "/lab/sequences/SEQ-0002/")
        self.assertIn(substance_url("1-biphenyl-4-yl-ethanol"),
                      [a.get("href") for a in pane.find_all("a")])

        steps_widget = widget(pane, "Stufen")
        header, rows = widget_grid(steps_widget)
        self.assertEqual(header, ["Stufe", "Vorschrift", "Produkte"])
        self.assertEqual(len(rows), 2)
        first, second = rows
        self.assertEqual(first["Stufe"].text(), "1")
        self.assertEqual(
            [a.get("href") for a in first["Vorschrift"].find_all("a")],
            ["/lab/procedures/OSDB-0004/"])
        self.assertIn("OSDB-0004", first["Vorschrift"].text())
        self.assertNotIn("Eintrag", first["Vorschrift"].text())
        self.assertEqual(second["Stufe"].text(), "2")
        self.assertEqual(
            [a.get("href") for a in second["Vorschrift"].find_all("a")],
            ["/lab/procedures/OSDB-0009/"])
        self.assertIn("Eintrag 1", second["Vorschrift"].text())
        self.assertIn("1-(Biphenyl-4-yl)ethanol", second["Produkte"].text())

        links = texts_of_links(pane)
        self.assertEqual(links["Syntheseweg öffnen"],
                         "/lab/sequences/SEQ-0002/")

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_pane = must_pane(self.get(f"{SEQUENCES}?selected=SEQ-0002"))
        en_header, _rows = widget_grid(widget(en_pane, "Steps"))
        self.assertEqual(en_header, ["Step", "Procedure", "Products"])
        self.assertEqual(texts_of_links(en_pane)["Open sequence"],
                         "/lab/sequences/SEQ-0002/")
