"""Tests of the procedure list and its details (procedures: Procedure
list, Procedure details; web-app: Main lists, Live lists, Form dialogs).
"""

from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.test import override_settings

from registry.models import Substance
from vocabulary.models import Project, ReactionType

from . import (berlin, demo_substance, field_value, make_substance, page,
               table, ticking, test_shell)
from .collection_support import (CollectionCase, make_author, make_entry,
                                 make_entry_substance, make_procedure,
                                 make_reagent, make_revision, option_value)
from .demo_support import SeededCase
from .main_lists_support import (band_controls, band_part, band_tabs,
                                 body_rows, cells, filter_name, must_pane,
                                 pane_head, pane_widgets, path_of, query_of,
                                 replaced, row_keys, texts_of_links,
                                 unframed_controls)
from .registry_support import substance_url
from .test_inventory_dialogs import HTMX, current, vary_of
from .test_live_orders_registry import LivePageContractMixin
from .widget_support import kv, widget, widget_grid

PROCEDURES = "/procedures/"
SEQUENCES = "/sequences/"
COLUMNS_DE = ["ID", "Titel", "Reaktionstyp", "Projekt", "Produkte",
              "Revision", "Stand", "Status"]
COLUMNS_EN = ["ID", "Title", "Reaction type", "Project", "Products",
              "Revision", "As of", "State"]
PROC_OOB = ["#procedure-counts:outerMorph", "#item-head:outerMorph",
            "#item-detail:outerMorph", "#filter-selected:outerMorph"]
MIDDLE_DOT = "·"


class ProcedureListCase(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(ticking(berlin(2026, 11, 1, 9)))
        self.kl = get_user_model().objects.get(username="klehmann")
        self.tb = get_user_model().objects.get(username="tbauer")

    def listing(self, query: str = "", **extra: Any) -> Any:
        response = self.client.get(PROCEDURES + query, **extra)
        self.assertEqual(response.status_code, 200, query)
        return page(response)

    def shown(self, query: str = "") -> list[str]:
        return row_keys(self.listing(query))

    def check(self, revision: Any, user: Any = None,
              at: Any = None) -> Any:
        revision.checked_by = user or self.tb
        revision.checked_at = at or berlin(2026, 11, 2, 10)
        revision.save()
        return revision


class DefaultListAndColumnsTests(ProcedureListCase):
    """Columns, order, counts, sign-in link, and default filtering."""

    def test_default_list(self) -> None:
        """Scenario: Default list."""
        checked = make_procedure("OSDB-0001", title="Erste")
        self.check(checked.revisions.get())
        make_procedure("OSDB-0002", title="Zweite")
        make_procedure("OSDB-0003", title="Zurück", withdrawn=True)

        root = self.listing()
        self.assertEqual(row_keys(root), ["OSDB-0001", "OSDB-0002"])
        _header, rows = table(root)
        by_id = {r["ID"].text(): r for r in rows}
        self.assertEqual([a.get("href") for a in by_id["OSDB-0001"]["ID"]
                          .find_all("a")], ["/procedures/OSDB-0001/"])
        self.assertEqual([a.get("href") for a in by_id["OSDB-0002"]["ID"]
                          .find_all("a")], ["/procedures/OSDB-0002/"])
        self.assertEqual(by_id["OSDB-0001"]["Status"].text(), "Geprüft")
        self.assertEqual(by_id["OSDB-0002"]["Status"].text(), "Entwurf")
        counts = root.find(id="procedure-counts")
        self.assertIsNotNone(counts)
        self.assertEqual(counts.text(), f"1 geprüft {MIDDLE_DOT} 1 Entwurf")
        self.assertNotIn("Neue Vorschrift", root.text())
        self.assertIsNone(root.find("a", href="/procedures/new/"))
        login = [a for a in root.find_all("a") if a.text() == "Anmelden"]
        self.assertEqual(len(login), 1)
        self.assertTrue(login[0].get("href", "").startswith(
            "/accounts/login/"))

    def test_columns_and_cells(self) -> None:
        """Requirement: Procedure list (columns, shown revision, products
        deduplicated in entry/product order, date, state)."""
        proc = make_procedure(
            "OSDB-0009", title="Alt",
            reaction_type=ReactionType.objects.get(label="Reduction"),
            project=Project.objects.get(label="Biaryls"), general=True)
        rev1 = proc.revisions.get()
        self.check(rev1, self.tb, berlin(2026, 11, 3, 14))
        make_revision(proc, number=2, title="Neu")

        e1 = make_entry(proc, "a >> b", position=1)
        make_entry_substance(e1, "1-(Biphenyl-4-yl)ethanol", "product", 1)
        make_entry_substance(e1, "1-Phenylethanol", "product", 2)
        e2 = make_entry(proc, "c >> d", position=2)
        make_entry_substance(e2, "1-Phenylethanol", "product", 1)
        make_entry_substance(e2, "Salicylic acid", "product", 2)
        gone = make_entry(proc, "e >> f", position=3, withdrawn=True)
        make_entry_substance(gone, "(E)-Cinnamic acid", "product", 1)

        bare = make_procedure("OSDB-0010", title="Ohne")
        # A save sets edited_at to the clock's time; set it directly.
        bare.revisions.update(edited_at=berlin(2026, 11, 4, 9))

        root = self.listing()
        header, rows = table(root)
        self.assertEqual(header, COLUMNS_DE)
        first, second = rows
        self.assertEqual(first["ID"].text(), "OSDB-0009")
        self.assertEqual(first["Titel"].text(), "Alt")
        self.assertEqual(first["Reaktionstyp"].text(), "Reduktion")
        self.assertEqual(first["Projekt"].text(), "Biaryle")
        self.assertEqual(
            first["Produkte"].text(),
            "1-(Biphenyl-4-yl)ethanol, 1-Phenylethanol, Salicylsäure")
        self.assertEqual(first["Revision"].text(), "1")
        self.assertEqual(first["Stand"].text(), "03.11.2026")
        self.assertEqual(first["Status"].text(), "Geprüft")

        self.assertEqual(second["Projekt"].text(), "–")
        self.assertEqual(second["Produkte"].text(), "–")
        self.assertEqual(second["Revision"].text(), "1")
        self.assertEqual(second["Stand"].text(), "04.11.2026")
        self.assertEqual(second["Status"].text(), "Entwurf")

    def test_columns_and_counts_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        checked = make_procedure(
            "OSDB-0001", title="Alt",
            reaction_type=ReactionType.objects.get(label="Reduction"),
            project=Project.objects.get(label="Biaryls"))
        self.check(checked.revisions.get(), self.tb, berlin(2026, 11, 3, 14))
        make_procedure("OSDB-0002", title="Neu")

        self.client.force_login(self.kl)
        root = self.listing()
        header, rows = table(root)
        self.assertEqual(header, COLUMNS_EN)
        self.assertEqual(rows[0]["Reaction type"].text(), "Reduction")
        self.assertEqual(rows[0]["Project"].text(), "Biaryls")
        self.assertEqual(rows[0]["As of"].text(), "2026-11-03")
        self.assertEqual(rows[0]["State"].text(), "checked")
        self.assertEqual(rows[1]["State"].text(), "draft")
        self.assertEqual(root.find(id="procedure-counts").text(),
                         f"1 checked {MIDDLE_DOT} 1 draft")
        self.assertEqual(
            [a.text() for a in root.find_all("a", href="/procedures/new/")],
            ["New procedure"])

    def test_count_plural_and_counts_ignore_filters(self) -> None:
        p1 = make_procedure("OSDB-0001", title="Eins")
        self.check(p1.revisions.get())
        make_procedure("OSDB-0002", title="Zwei")
        make_procedure("OSDB-0003", title="Drei")
        make_procedure("OSDB-0004", title="Weg", withdrawn=True)

        expected = f"1 geprüft {MIDDLE_DOT} 2 Entwürfe"
        for query in ("", "?state=checked", "?state=withdrawn", "?q=Eins",
                      "?q=no-match", "?kind=general"):
            with self.subTest(query=query):
                self.assertEqual(
                    self.listing(query).find(id="procedure-counts").text(),
                    expected)

    def test_default_order_and_no_paging(self) -> None:
        keys = [f"OSDB-{index:04d}" for index in range(1, 56)]
        for key in reversed(keys):
            make_procedure(key, title=key)
        self.assertEqual(self.shown(), keys)

    def test_sorting_by_title_both_ways(self) -> None:
        make_procedure("OSDB-0001", title="Cäsium")
        make_procedure("OSDB-0002", title="Brom")
        make_procedure("OSDB-0003", title="Arsen")
        self.assertEqual(self.shown("?sort=title"),
                         ["OSDB-0003", "OSDB-0002", "OSDB-0001"])
        self.assertEqual(self.shown("?sort=title&dir=desc"),
                         ["OSDB-0001", "OSDB-0002", "OSDB-0003"])

    def test_tabs_and_new_procedure_link_from_list(self) -> None:
        make_procedure("OSDB-0001", title="Eins")
        self.client.force_login(self.kl)
        root = self.listing()
        self.assertEqual(
            [(label, path, count)
             for label, path, count, _ in band_tabs(root)],
            [("Vorschriften", PROCEDURES, 1),
             ("Synthesewege", SEQUENCES, 0)])
        new_link = root.find("a", href="/procedures/new/")
        self.assertIsNotNone(new_link)
        self.assertEqual(new_link.text(), "Neue Vorschrift")
        self.assertIn("data-dialog", new_link.attrs)

    def test_new_procedure_from_list_leads_to_new_page(self) -> None:
        """Requirement: Procedure list & Form dialogs (`Neue Vorschrift`
        from the list leads to the new procedure's page)."""
        self.client.force_login(self.kl)
        rt = ReactionType.objects.get(label="Acylation")
        form_root = page(self.client.get(
            "/procedures/new/", **current(PROCEDURES)))
        rt_val = option_value(form_root, "reaction_type", rt.pk)
        self.assertEqual(rt_val, str(rt.pk))
        res = self.client.post(
            "/procedures/new/",
            {"title": "Benzoesäure", "reaction_type": rt_val},
            **current(PROCEDURES))
        self.assertEqual(res.status_code, 204)
        self.assertEqual(res["HX-Redirect"], "/procedures/OSDB-0001/")
        self.assertNotIn("HX-Trigger", res.headers)


class FilterAndSearchTests(ProcedureListCase):
    """Filters, search, and unknown filter fallback."""

    def test_filters_together(self) -> None:
        """Scenario: Filters together."""
        research = Project.objects.get(label="Research")
        biaryls = Project.objects.get(label="Biaryls")
        sub_biaryls = Project.objects.create(
            label="Sub-biaryls", parent=biaryls)
        reduction = ReactionType.objects.get(label="Reduction")
        acylation = ReactionType.objects.get(label="Acylation")

        wanted = make_procedure(
            "OSDB-0001", title="Treffer", reaction_type=reduction,
            project=sub_biaryls, general=True)
        self.check(wanted.revisions.get())
        make_procedure(
            "OSDB-0002", title="Entwurf", reaction_type=reduction,
            project=sub_biaryls, general=True)
        specific = make_procedure(
            "OSDB-0003", title="Spezifisch", reaction_type=reduction,
            project=sub_biaryls, general=False)
        self.check(specific.revisions.get())
        other_type = make_procedure(
            "OSDB-0004", title="Anderer Typ", reaction_type=acylation,
            project=sub_biaryls, general=True)
        self.check(other_type.revisions.get())
        other_proj = make_procedure(
            "OSDB-0005", title="Anderes Projekt", reaction_type=reduction,
            project=Project.objects.get(label="Cinnamates"), general=True)
        self.check(other_proj.revisions.get())

        root = self.listing(
            f"?type={reduction.pk}&project={biaryls.pk}"
            "&state=checked&kind=general")
        self.assertEqual(row_keys(root), ["OSDB-0001"])
        self.assertEqual(field_value(root, "type"), str(reduction.pk))
        self.assertEqual(field_value(root, "project"), str(biaryls.pk))
        self.assertEqual(field_value(root, "state"), "checked")
        self.assertEqual(field_value(root, "kind"), "general")
        self.assertEqual(self.shown("?kind=specific&state=all"),
                         ["OSDB-0003"])

        # Parent project (`Research`) matches procedures below it too.
        self.assertEqual(
            self.shown(f"?project={research.pk}&state=all"),
            ["OSDB-0001", "OSDB-0002", "OSDB-0003", "OSDB-0004", "OSDB-0005"])

    def test_withdrawn_and_unknown_values(self) -> None:
        """Scenario: Withdrawn and unknown values."""
        make_procedure("OSDB-0001", title="Aktiv")
        make_procedure("OSDB-0002", title="Weg", withdrawn=True)

        withdrawn_root = self.listing("?state=withdrawn")
        self.assertEqual(row_keys(withdrawn_root), ["OSDB-0002"])
        _h, rows = table(withdrawn_root)
        self.assertEqual(rows[0]["Status"].text(), "Zurückgezogen")

        self.assertEqual(self.shown("?state=all"), ["OSDB-0001", "OSDB-0002"])

        for query in ("?state=bogus&kind=bogus&type=bogus&project=bogus",
                      "?type=999999&project=999999"):
            with self.subTest(query=query):
                bogus = self.listing(query)
                self.assertEqual(row_keys(bogus), ["OSDB-0001"])
                self.assertEqual(field_value(bogus, "state"), "active")
                self.assertEqual(field_value(bogus, "kind"), "")
                self.assertEqual(field_value(bogus, "type"), "")
                self.assertEqual(field_value(bogus, "project"), "")

    def test_search_matches_id_shown_title_and_substances(self) -> None:
        """Requirement: Procedure list (search q)."""
        Substance.objects.filter(name="(E)-Cinnamic acid").update(
            short_name="ZS")
        by_id = make_procedure("OSDB-0042", title="Alpha")
        self.check(by_id.revisions.get())
        make_revision(by_id, number=2, title="GeheimEntwurf")

        by_entry = make_procedure("OSDB-0043", title="Beta")
        entry = make_entry(by_entry, "cinnamic >> salicylic", 1)
        make_entry_substance(entry, "(E)-Cinnamic acid", "substrate", 1)
        make_entry_substance(entry, "Salicylic acid", "product", 1)

        withdrawn_entry_proc = make_procedure("OSDB-0044", title="Gamma")
        gone = make_entry(withdrawn_entry_proc, "cinnamic >> b", 1,
                          withdrawn=True)
        make_entry_substance(gone, "(E)-Cinnamic acid", "substrate", 1)

        by_reagent = make_procedure("OSDB-0045", title="Delta")
        make_reagent(by_reagent.revisions.get(), "Acetophenone", position=1)
        self.check(by_reagent.revisions.get())
        draft_rev = make_revision(by_reagent, number=2, title="Delta 2")
        make_reagent(draft_rev, "(E)-Cinnamic acid", position=1)

        self.assertEqual(self.shown("?q=osdb-0042"), ["OSDB-0042"])
        self.assertEqual(self.shown("?q=alpha"), ["OSDB-0042"])
        self.assertEqual(self.shown("?q=GeheimEntwurf"), [])
        self.assertEqual(self.shown("?q=cinnamic-acid"), [])
        # Matches name, German name, short name, CAS of entry substance
        for query in ("Cinnamic acid", "Zimts\u00e4ure", "zs", "140-10-3"):
            with self.subTest(q=query):
                self.assertEqual(self.shown(f"?q={query}"), ["OSDB-0043"])
        # Matches reagent of shown revision, not unshown draft revision
        self.assertEqual(self.shown("?q=acetophenone"), ["OSDB-0045"])

    def test_controls_and_labels(self) -> None:
        root = self.listing()
        form = root.find("form", id="filters")
        self.assertEqual([s.get("name") for s in form.find_all("select")],
                         ["type", "project", "state", "kind"])
        self.assertEqual(unframed_controls(form), [])
        self.assertEqual([filter_name(s) for s in form.find_all("select")],
                         ["Reaktionstyp", "Projekt", "Status", "Art"])
        search = form.find("input", name="q")
        self.assertIn("Vorschriften suchen", search.parent.text())
        self.assertEqual(
            [c.get("name") for c in band_controls(root)
             if c.get("type") != "radio"],
            ["q", "type", "project", "state", "kind"])

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_form = self.listing().find("form", id="filters")
        self.assertEqual([filter_name(s) for s in en_form.find_all("select")],
                         ["Reaction type", "Project", "State", "Kind"])
        self.assertIn("Search procedures",
                      en_form.find("input", name="q").parent.text())


class LiveProcedureListTests(LivePageContractMixin, ProcedureListCase):
    """Scenario: Live procedure list (web-app: Live lists)."""

    def test_live_procedure_list(self) -> None:
        """Scenario: Live procedure list."""
        match = make_procedure("OSDB-0001", title="Zimt-Vorschrift")
        make_procedure("OSDB-0002", title="Andere")

        url = f"{PROCEDURES}?state=draft&q=+Zimt+&type=bogus"
        expected_push = (f"{PROCEDURES}?state=draft&q=Zimt"
                         f"&selected={match.key}")

        self.assert_complete_page_variants(
            base_url=PROCEDURES,
            full_url=url,
            expected_push_url=expected_push,
            target="#item-rows",
            oob_entries=PROC_OOB,
        )
        root = page(self.client.get(url, **HTMX))
        rows = body_rows(root)
        self.assertEqual(
            [(r.get("id"), r.get("data-item")) for r in rows],
            [(f"procedure-row-{match.pk}", "OSDB-0001")])

    def test_header_links_update_in_place(self) -> None:
        make_procedure("OSDB-0001", title="Eins")
        self.assert_live_header_links(PROCEDURES, "procedure-counts", 8)

    def test_canonical_url_omits_empty_selection_and_defaults(self) -> None:
        make_procedure("OSDB-0001", title="Eins")
        res = self.client.get(
            f"{PROCEDURES}?state=active&kind=bogus&q=+&sort=id", **HTMX)
        self.assertEqual(res["HX-Push-Url"], f"{PROCEDURES}?selected=OSDB-0001")
        empty = self.client.get(f"{PROCEDURES}?q=no-such-99", **HTMX)
        self.assertEqual(empty["HX-Push-Url"], f"{PROCEDURES}?q=no-such-99")


class ProcedureDetailsEndpointTests(ProcedureListCase):
    """Scenarios: Details requested with and without htmx, Procedure
    details are not an action."""

    def detail_url(self, key: str) -> str:
        return f"{PROCEDURES}{key}/detail/"

    def test_details_requested_with_and_without_htmx(self) -> None:
        """Scenario: Details requested with and without htmx."""
        general = make_procedure("OSDB-0009", title="Allgemein", general=True)
        withdrawn = make_procedure("OSDB-0010", title="Weg", withdrawn=True)

        htmx_res = self.client.get(
            self.detail_url(general.key),
            **current(f"{PROCEDURES}?kind=general"))
        self.assertEqual(
            replaced(self, htmx_res),
            f"{PROCEDURES}?kind=general&selected=OSDB-0009")
        root = page(htmx_res)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        kids = [c for c in root.children if hasattr(c, "tag")]
        self.assertEqual([(c.get("id"), c.get("data-item")) for c in kids],
                         [("item-detail", "OSDB-0009")])
        self.assertLessEqual({"hx-request", "hx-current-url"}, vary_of(htmx_res))

        plain_active = self.client.get(self.detail_url(general.key))
        self.assertRedirects(
            plain_active, f"{PROCEDURES}?selected=OSDB-0009",
            fetch_redirect_response=False)

        plain_withdrawn = self.client.get(self.detail_url(withdrawn.key))
        self.assertRedirects(
            plain_withdrawn,
            f"{PROCEDURES}?state=withdrawn&selected=OSDB-0010",
            fetch_redirect_response=False)

    def test_checked_procedure_details_show_shown_revision_and_empty_summary(
            self) -> None:
        proc = make_procedure("OSDB-0001", title="Geprüfter Titel")
        rev1 = proc.revisions.get()
        make_author(rev1, "klehmann", position=1)
        self.check(rev1, self.tb, berlin(2026, 11, 3, 12))
        draft = make_revision(proc, number=2, title="Entwurfstitel",
                              summary="Nur im Entwurf")
        make_reagent(draft, "Acetophenone", position=1)

        pane = must_pane(self.listing("?selected=OSDB-0001"))
        self.assertIn("Geprüfter Titel", pane.text())
        self.assertNotIn("Entwurfstitel", pane.text())
        self.assertNotIn("Nur im Entwurf", pane.text())
        self.assertIn("Revision 1", pane.text())
        self.assertIn("geprüft von Tobias Bauer am 03.11.2026", pane.text())
        self.assertIn("–", widget(pane, "Zusammenfassung").text())

    def test_procedure_details_are_not_an_action(self) -> None:
        """Scenario: Procedure details are not an action."""
        from collection.models import Procedure
        make_procedure("OSDB-0002", title="Aspirin")
        self.client.force_login(self.kl)
        before = list(Procedure.objects.values_list("pk", "withdrawn"))
        for method in ("post", "put", "delete", "patch"):
            with self.subTest(method=method):
                res = getattr(self.client, method)(self.detail_url("OSDB-0002"))
                self.assertEqual(res.status_code, 405)
        self.assertEqual(
            list(Procedure.objects.values_list("pk", "withdrawn")), before)
        for extra in ({}, HTMX):
            self.assertEqual(
                self.client.get(self.detail_url("OSDB-9999"),
                                **extra).status_code, 404)


class DemoProcedureListAndDetailsTests(SeededCase):
    """Scenarios on the demo data set: Searching by substance, Details of
    a procedure."""

    def test_searching_by_substance(self) -> None:
        """Scenario: Searching by substance."""
        root = self.get(f"{PROCEDURES}?q=essigsäureanhydrid")
        self.assertEqual(row_keys(root), ["OSDB-0002", "OSDB-0025"])
        for row in body_rows(root):
            self.assertNotIn("essigsäureanhydrid", row.text().lower())
        self.assertEqual(row_keys(self.get(f"{PROCEDURES}?q=acetic-anhydride")),
                         [])

    def test_details_of_a_procedure(self) -> None:
        """Scenario: Details of a procedure."""
        root = self.get(f"{PROCEDURES}?selected=OSDB-0002")
        pane = must_pane(root)
        self.assertEqual(pane.get("data-item"), "OSDB-0002")
        head = pane_head(pane)
        self.assertIsNotNone(head)
        title = head.find("h2", id="item-detail-title")
        self.assertIsNotNone(title)
        self.assertEqual(title.text(), "OSDB-0002 Aspirin (Acetylsalicylsäure)")
        self.assertEqual(title.find("a").get("href"),
                         "/procedures/OSDB-0002/")
        badge = pane.find("span", cls="badge")
        self.assertIsNotNone(badge)
        self.assertEqual(badge.text(), "Entwurf")
        self.assertIn("Revision 1", pane.text())

        details = kv(widget(pane, "Angaben"))
        self.assertEqual(details["Reaktionstyp"].text(), "Acylierung")
        self.assertEqual(details["Allgemeine Vorschrift"].text(), "nein")
        self.assertEqual(details["Eintrag im Laborjournal"].text(), "AE-1/2")
        self.assertEqual(details["Ansatzgröße"].text(), "20 mmol")
        self.assertIn("2,5 h", details["Arbeitszeit"].text())
        self.assertEqual(details["Schutzgas"].text(), "nein")

        scope = widget(pane, "Anwendungsbereich")
        self.assertIn(substance_url(demo_substance("Salicylic acid")),
                      [a.get("href") for a in scope.find_all("a")])
        self.assertIn("75 %", scope.text())

        reagents = widget(pane, "Reagenzien")
        _h, r_rows = widget_grid(reagents)
        self.assertTrue(r_rows)
        self.assertIn("Salicylsäure", reagents.text())
        self.assertIn("Essigsäureanhydrid", reagents.text())

        summary = widget(pane, "Zusammenfassung")
        self.assertIn("Acetylsalicylsäure (Aspirin)", summary.text())

        links = texts_of_links(pane)
        self.assertEqual(links["Vorschrift öffnen"],
                         "/procedures/OSDB-0002/")

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_pane = must_pane(self.get(f"{PROCEDURES}?selected=OSDB-0002"))
        self.assertEqual(texts_of_links(en_pane)["Open procedure"],
                         "/procedures/OSDB-0002/")
