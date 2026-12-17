"""Tests of the order list (task-tracker: Order list)."""

from datetime import date
from urllib.parse import quote

from django.test import TestCase, override_settings

from . import (add_task, field_value, make_batch, make_order, make_user,
               numbers, order_url, page, past, run_of, substance_for, table)
from . import navigation_support as ns
from .main_lists_support import (band_controls, band_part, band_state,
                                 filter_name, unframed_controls)
from .order_support import make_product_batch

COLUMNS_DE = ["Nr.", "Produkt", "Priorität", "Bearbeitung", "Beginn",
              "Ende", "Fortschritt", "Charge", "Bericht", "QC-Liste",
              "Status"]
COLUMNS_EN = ["No.", "Product", "Priority", "Assignee", "Started", "Ended",
              "Progress", "Batch", "Report", "QC list", "State"]
MIDDLE_DOT = "·"


class ListCase(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.ae = make_user("ae", "AE", "Anna", "Eisele")

    def listing(self, query: str = ""):
        response = self.client.get("/orders/" + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def shown(self, query: str = "") -> list[str]:
        return numbers(self.listing(query))


class PathTests(ListCase):

    def test_the_old_list_path_is_gone(self) -> None:
        """`/orders/` lists the orders and `/tasks/` answers 404."""
        self.assertEqual(self.client.get("/orders/").status_code, 200)
        for path in ("/tasks/", "/tasks/new/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_the_old_path_of_an_order_is_gone(self) -> None:
        order = make_order(self.kl, substance="Alpha")
        self.assertEqual(
            self.client.get(f"/tasks/{order.number}/").status_code, 404)


class DefaultViewTests(ListCase):

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        cls.planned = make_order(cls.kl, substance="Alpha", priority="low")
        cls.running = make_order(cls.kl, substance="Beta", priority="high",
                                 started=past(1))
        cls.done = make_order(cls.kl, substance="Gamma", started=past(1),
                              ended=past(2))
        add_task(cls.done, "report", status="done")
        add_task(cls.done, "qc", status="done")
        cls.followup = make_order(cls.kl, substance="Delta", priority="low",
                                  started=past(1), ended=past(2))
        add_task(cls.followup, "report", status="open")
        add_task(cls.followup, "qc", status="done")
        cls.cancelled = make_order(cls.kl, substance="Epsilon",
                                   cancelled=True)
        cls.failed = make_order(cls.kl, substance="Zeta", started=past(1),
                                ended=past(2), failed=True)

    def test_default_view(self) -> None:
        """Scenario: Default view."""
        root = self.listing()
        self.assertEqual(numbers(root), [self.running.number,
                                         self.planned.number,
                                         self.followup.number])
        header, rows = table(root)
        by_number = {row[header[0]].text(): row for row in rows}
        self.assertIn("Nacharbeit",
                      by_number[self.followup.number]["Status"].text())
        self.assertNotIn("Nacharbeit",
                         by_number[self.running.number]["Status"].text())
        self.assertNotIn("Nacharbeit",
                         by_number[self.planned.number]["Status"].text())
        self.assertIn(f"1 geplant {MIDDLE_DOT} 1 in Arbeit {MIDDLE_DOT} "
                      "1 Nacharbeit", root.text())

    def test_state_filters(self) -> None:
        expected = {
            "": [self.running, self.planned, self.followup],
            "?state=active": [self.running, self.planned, self.followup],
            "?state=planned": [self.planned],
            "?state=running": [self.running],
            "?state=followup": [self.followup],
            "?state=ended": [self.done, self.followup],
            "?state=failed": [self.failed],
            "?state=cancelled": [self.cancelled],
            "?state=all": [self.running, self.done, self.failed,
                           self.cancelled, self.planned, self.followup],
        }
        for query, orders in expected.items():
            with self.subTest(query=query):
                self.assertEqual(self.shown(query),
                                 [t.number for t in orders])

    def test_failed_orders(self) -> None:
        """Scenario: Failed orders (the filter)."""
        root = self.listing("?state=failed")
        self.assertEqual(numbers(root), [self.failed.number])
        self.assertEqual(field_value(root, "state"), "failed")
        select = root.find("main").find("select", name="state")
        labels = {o.get("value"): o.text() for o in select.find_all("option")}
        self.assertEqual(labels["failed"], "Fehlgeschlagen")

    def test_filters_keep_their_values_in_the_form(self) -> None:
        root = self.listing("?state=running&person=KL&priority=high&q=be")
        self.assertEqual(field_value(root, "state"), "running")
        self.assertEqual(field_value(root, "person"), "KL")
        self.assertEqual(field_value(root, "priority"), "high")
        self.assertEqual(field_value(root, "q"), "be")

    def test_the_form_shows_the_defaults(self) -> None:
        root = self.listing()
        self.assertEqual(field_value(root, "state"), "active")
        self.assertIn(field_value(root, "q"), (None, ""))

    def test_unknown_filter_values_are_ignored(self) -> None:
        default = self.shown()
        for query in ("?state=bogus", "?priority=urgent", "?person=ZZ",
                      "?state=&priority=&person=", "?state=ALL"):
            with self.subTest(query=query):
                self.assertEqual(self.shown(query), default)
        self.assertEqual(field_value(self.listing("?state=bogus"), "state"),
                         "active")

    def test_priority_filter(self) -> None:
        self.assertEqual(self.shown("?priority=high"),
                         [self.running.number])
        self.assertEqual(self.shown("?state=all&priority=low"),
                         [self.planned.number, self.followup.number])
        self.assertEqual(self.shown("?priority=medium"), [])

    def test_the_link_to_a_new_order_is_for_signed_in_users(self) -> None:
        root = self.listing()
        self.assertIsNone(root.find("a", href="/orders/new/"))
        self.client.force_login(self.kl)
        root = self.listing()
        links = root.find_all("a", href="/orders/new/")
        self.assertEqual([a.text() for a in links], ["Neuer Auftrag"])


class ColumnTests(ListCase):

    def test_columns(self) -> None:
        make_order(self.kl, substance="Probe")
        header, _ = table(self.listing())
        self.assertEqual(header, COLUMNS_DE)

    def test_a_row(self) -> None:
        order = make_order(self.kl, substance="Probe", priority="high",
                           assignee=self.ae, started=date(2025, 11, 3),
                           stages=5, done=2)
        add_task(order, "report", status="done")
        add_task(order, "qc", status="open")
        make_product_batch(order, number="B-17")
        header, rows = table(self.listing())
        row = rows[0]
        link = row["Nr."].find("a")
        self.assertEqual(link.text(), order.number)
        self.assertEqual(link.get("href"), order_url(order))
        self.assertIn("Probe", row["Produkt"].text())
        self.assertEqual(
            [a.get("href") for a in row["Produkt"].find_all("a")],
            [f"/registry/substances/{order.substance_id}/"])
        self.assertIn("hoch", row["Priorität"].text())
        self.assertIn("manuell", row["Priorität"].text())
        cell = row["Bearbeitung"]
        self.assertEqual(cell.text(), "AE")
        titled = [e for e in [cell, *cell.walk()] if e.get("title")]
        self.assertEqual([e.get("title") for e in titled], ["Anna Eisele"])
        self.assertEqual(row["Beginn"].text(), "03.11.2025")
        self.assertEqual(row["Ende"].text(), "")
        self.assertIn("2/5", row["Fortschritt"].text())
        self.assertIsNotNone(row["Fortschritt"].find("progress"))
        self.assertEqual(row["Charge"].text(), "B-17")
        self.assertEqual(row["Bericht"].text(), "ja")
        self.assertEqual(row["QC-Liste"].text(), "nein")
        self.assertIn("In Arbeit", row["Status"].text())

    def test_the_batch_column_joins_the_product_batches(self) -> None:
        """Requirement: Order list (the numbers of its product batches,
        joined by `, `)."""
        order = make_order(self.kl, substance="Probe", started=past(1),
                           stages=2)
        make_product_batch(order, number="B-17")
        make_product_batch(order, number="B-18")
        make_batch(self.kl, substance=substance_for("Acetophenone"),
                   number="B-IM", run=run_of(order.stages.get(position=1)))
        _, rows = table(self.listing())
        self.assertEqual(rows[0]["Charge"].text(), "B-17, B-18")

    def test_an_order_without_a_product_batch_has_an_empty_cell(self) -> None:
        make_order(self.kl, substance="Probe", started=past(1), stages=1)
        _, rows = table(self.listing())
        self.assertEqual(rows[0]["Charge"].text(), "")

    def test_title_is_the_user_name_without_a_full_name(self) -> None:
        plain = make_user("plain", "PL")
        make_order(self.kl, assignee=plain)
        _, rows = table(self.listing())
        cell = rows[0]["Bearbeitung"]
        titles = [e.get("title") for e in [cell, *cell.walk()]
                  if e.get("title")]
        self.assertEqual(titles, ["plain"])

    def test_a_row_without_assignee_or_total(self) -> None:
        make_order(self.kl, substance="Probe")
        _, rows = table(self.listing())
        row = rows[0]
        self.assertEqual(row["Bearbeitung"].text(), "")
        self.assertEqual(row["Fortschritt"].text(), "")
        self.assertIsNone(row["Fortschritt"].find("progress"))
        self.assertEqual(row["Beginn"].text(), "")
        self.assertEqual(row["Bericht"].text(), "–")
        self.assertEqual(row["QC-Liste"].text(), "–")
        self.assertIn("Geplant", row["Status"].text())

    def test_report_and_qc_columns_show_yes_no_or_dash(self) -> None:
        """Requirement: Order list (`Bericht` and `QC-Liste` show `ja`,
        `nein`, or `–` from order-level tasks)."""
        yes_order = make_order(self.kl, substance="Yes")
        add_task(yes_order, "report", status="done")
        add_task(yes_order, "qc", status="done")
        no_order = make_order(self.kl, substance="No")
        add_task(no_order, "report", status="open")
        add_task(no_order, "qc", status="in_progress")
        stage_only = make_order(self.kl, substance="StageOnly", stages=1)
        add_task(stage_only, "report", stage=stage_only.stages.get(),
                 status="done")
        _, rows = table(self.listing())
        by_num = {r["Nr."].text(): r for r in rows}
        self.assertEqual((by_num[yes_order.number]["Bericht"].text(),
                          by_num[yes_order.number]["QC-Liste"].text()),
                         ("ja", "ja"))
        self.assertEqual((by_num[no_order.number]["Bericht"].text(),
                          by_num[no_order.number]["QC-Liste"].text()),
                         ("nein", "nein"))
        self.assertEqual((by_num[stage_only.number]["Bericht"].text(),
                          by_num[stage_only.number]["QC-Liste"].text()),
                         ("–", "–"))

    def test_report_and_qc_sorting_keeps_dash_last_both_ways(self) -> None:
        """Requirement: Order list (`Bericht` and `QC-Liste` sorted by
        that text with `–` last in either direction)."""
        dash = make_order(self.kl, substance="Dash")
        no = make_order(self.kl, substance="No")
        add_task(no, "report", status="open")
        add_task(no, "qc", status="open")
        yes = make_order(self.kl, substance="Yes")
        add_task(yes, "report", status="done")
        add_task(yes, "qc", status="done")
        for col in ("report", "qc"):
            with self.subTest(col=col, lang="de"):
                self.assertEqual(
                    self.shown(f"?sort={col}"),
                    [yes.number, no.number, dash.number])
                self.assertEqual(
                    self.shown(f"?sort={col}&dir=desc"),
                    [no.number, yes.number, dash.number])
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            for col in ("report", "qc"):
                with self.subTest(col=col, lang="en"):
                    self.assertEqual(
                        self.shown(f"?sort={col}"),
                        [no.number, yes.number, dash.number])
                    self.assertEqual(
                        self.shown(f"?sort={col}&dir=desc"),
                        [yes.number, no.number, dash.number])

    def test_state_badges(self) -> None:
        make_order(self.kl, substance="P")
        make_order(self.kl, substance="R", started=past(1))
        ended = make_order(self.kl, substance="E", started=past(1),
                           ended=past(2))
        add_task(ended, "report", status="done")
        add_task(ended, "qc", status="done")
        make_order(self.kl, substance="C", cancelled=True)
        _, rows = table(self.listing("?state=all"))
        labels = {r["Produkt"].text().split()[0]: r["Status"].text()
                  for r in rows}
        self.assertIn("Geplant", labels["P"])
        self.assertIn("In Arbeit", labels["R"])
        self.assertIn("Abgeschlossen", labels["E"])
        self.assertIn("Verworfen", labels["C"])

    def test_english_columns_and_texts(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        order = make_order(self.kl, substance="Probe", priority="high",
                           assignee=self.ae, started=date(2025, 11, 3),
                           stages=5, done=2)
        add_task(order, "report", status="done")
        add_task(order, "qc", status="open")
        root = self.listing()
        header, rows = table(root)
        self.assertEqual(header, COLUMNS_EN)
        row = rows[0]
        self.assertIn("high", row["Priority"].text())
        self.assertIn("entered", row["Priority"].text())
        self.assertEqual(row["Started"].text(), "2025-11-03")
        self.assertEqual(row["Report"].text(), "yes")
        self.assertEqual(row["QC list"].text(), "no")
        self.assertIn("Running", row["State"].text())
        self.assertIn(f"0 planned {MIDDLE_DOT} 1 running {MIDDLE_DOT} "
                      "0 follow-up", root.text())

    def test_english_follow_up_and_new_order_link(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        followup = make_order(self.kl, substance="Probe", started=past(1),
                              ended=past(2))
        add_task(followup, "report", status="open")
        self.client.force_login(self.kl)
        root = self.listing()
        _, rows = table(root)
        self.assertIn("Follow-up", rows[0]["State"].text())
        self.assertEqual(
            [a.text() for a in root.find_all("a", href="/orders/new/")],
            ["New order"])


class SubstanceLinkTests(ListCase):

    def test_a_substance_links_to_its_page_in_the_german_name(self) -> None:
        """Scenario: An order's substance."""
        cinnamic_order = make_order(self.kl, substance="CH-0012")
        make_order(self.kl, substance="Aspirin")
        _, rows = table(self.listing())
        cinnamic = next(r for r in rows
                        if "Zimtsäure" in r["Produkt"].text())
        self.assertEqual(cinnamic["Produkt"].text(), "(E)-Zimtsäure")
        self.assertEqual(
            [a.get("href") for a in cinnamic["Produkt"].find_all("a")],
            [f"/registry/substances/{cinnamic_order.substance_id}/"])

    def test_the_name_is_english_on_an_english_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        make_order(self.kl, substance="CH-0012")
        _, rows = table(self.listing())
        self.assertEqual(rows[0]["Product"].text(), "(E)-Cinnamic acid")


class OrderTests(ListCase):

    def test_priority_comes_first(self) -> None:
        low = make_order(self.kl, priority="low", started=past(1))
        medium = make_order(self.kl, priority="medium", started=past(1))
        high_followup = make_order(self.kl, priority="high",
                                   started=past(1), ended=past(2))
        add_task(high_followup, "report", status="open")
        high_planned = make_order(self.kl, priority="high")
        self.assertEqual(
            self.shown(),
            [high_planned.number, high_followup.number, medium.number,
             low.number])

    def test_state_order_within_a_priority(self) -> None:
        cancelled = make_order(self.kl, cancelled=True)
        failed = make_order(self.kl, started=past(1), ended=past(2),
                            failed=True)
        ended = make_order(self.kl, started=past(1), ended=past(2))
        planned = make_order(self.kl)
        running = make_order(self.kl, started=past(3))
        self.assertEqual(
            self.shown("?state=all"),
            [running.number, planned.number, ended.number,
             failed.number, cancelled.number])

    def test_the_state_column_sorts_failed_before_cancelled(self) -> None:
        cancelled = make_order(self.kl, cancelled=True)
        failed = make_order(self.kl, started=past(1), ended=past(2),
                            failed=True)
        ended = make_order(self.kl, started=past(1), ended=past(2))
        self.assertEqual(
            self.shown("?state=all&sort=state"),
            [ended.number, failed.number, cancelled.number])

    def test_start_date_then_number(self) -> None:
        late = make_order(self.kl, started=past(20))
        early = make_order(self.kl, started=past(2))
        middle_a = make_order(self.kl, started=past(10))
        middle_b = make_order(self.kl, started=past(10))
        self.assertEqual(
            self.shown(),
            [early.number, middle_a.number, middle_b.number, late.number])

    def test_orders_without_a_start_date_come_last(self) -> None:
        none_b = make_order(self.kl, cancelled=True)
        late = make_order(self.kl, cancelled=True, started=past(20))
        none_a = make_order(self.kl, cancelled=True)
        early = make_order(self.kl, cancelled=True, started=past(2))
        self.assertEqual(
            self.shown("?state=cancelled"),
            [early.number, late.number, none_b.number, none_a.number])

    def test_number_breaks_ties(self) -> None:
        orders = [make_order(self.kl) for _ in range(4)]
        self.assertEqual(self.shown(), [t.number for t in orders])


class CountTests(ListCase):

    def test_counts_of_an_empty_list(self) -> None:
        text = self.listing().text()
        self.assertIn(f"0 geplant {MIDDLE_DOT} 0 in Arbeit {MIDDLE_DOT} "
                      "0 Nacharbeit", text)

    def test_counts_by_state(self) -> None:
        for _ in range(2):
            make_order(self.kl)
        for _ in range(3):
            make_order(self.kl, started=past(1))
        for _ in range(2):
            f = make_order(self.kl, started=past(1), ended=past(2))
            add_task(f, "report", status="open")
        done = make_order(self.kl, started=past(1), ended=past(2))
        add_task(done, "report", status="done")
        add_task(done, "qc", status="done")
        make_order(self.kl, cancelled=True)
        self.assertIn(f"2 geplant {MIDDLE_DOT} 3 in Arbeit {MIDDLE_DOT} "
                      "2 Nacharbeit", self.listing().text())

    def test_the_shared_band_opens_at_orders_from_the_sidebar(self) -> None:
        for path in ("/orders/", "/planning/"):
            with self.subTest(path=path):
                self.assertEqual([link.url for link in ns.sections(path)],
                                 ["/orders/"])
                response = self.client.get(path)
                ns.assert_current(self, response, path)
                self.assertEqual(set(band_state(page(response))),
                                 {"/orders/", "/planning/"})

    def test_the_badge_counts_the_orders_listed_and_the_summary_the_filter(
            self) -> None:
        """The tab counts the default list and the summary follows filters."""
        for _ in range(2):
            make_order(self.kl)
        for _ in range(3):
            make_order(self.kl, started=past(1))
        followup = make_order(self.kl, started=past(1), ended=past(2))
        add_task(followup, "report", status="open")
        done = make_order(self.kl, started=past(1), ended=past(2))
        add_task(done, "report", status="done")
        add_task(done, "qc", status="done")
        make_order(self.kl, cancelled=True)
        root = self.listing()
        self.assertEqual(len(numbers(root)), 6)
        tabs = band_state(root)
        self.assertEqual(set(tabs), {"/orders/", "/planning/"})
        self.assertEqual(tabs["/orders/"], (6, "page"))
        self.assertIsNone(tabs["/planning/"][1])
        planned = self.listing("?state=planned")
        self.assertEqual(len(numbers(planned)), 2)
        self.assertEqual(band_state(planned), tabs)
        # The counts span every state whatever the state filter (Live
        # order list).
        summary = band_part(planned, "summary")
        self.assertIn(f"2 geplant {MIDDLE_DOT} 3 in Arbeit {MIDDLE_DOT} "
                      "1 Nacharbeit", summary.find(id="order-counts").text())

    def test_there_is_no_paging(self) -> None:
        for _ in range(60):
            make_order(self.kl)
        self.assertEqual(len(self.shown()), 60)


class FilterTests(ListCase):

    def make(self, who, **fields):
        return make_order(self.kl, assignee=who, **fields)

    def test_filters(self) -> None:
        """Scenario: Filters."""
        found = [
            self.make(self.kl, substance="CH-0012", started=past(1)),
            self.make(self.kl, substance="(E)-Cinnamic acid"),
            self.make(self.kl, substance="Zimt-Derivat"),
            self.make(self.kl, substance="Aspirin",
                      note="Vorstufe von Zimts\u00e4ure"),
            self.make(self.kl, substance="Aspirin", stages=1,
                      cancelled=True),
        ]
        make_batch(self.kl, substance=found[4].substance, number="ZIMT-7",
                   run=run_of(found[4].stages.get()))
        self.make(self.kl, substance="Aspirin")
        self.make(self.ae, substance="CH-0012")
        self.make(None, substance="CH-0012")
        self.make(self.kl, substance="Aspirin", note="nichts")
        root = self.listing("?state=all&person=KL&q=zimt")
        self.assertEqual(sorted(numbers(root)),
                         sorted(t.number for t in found))
        self.assertEqual(field_value(root, "state"), "all")
        self.assertEqual(field_value(root, "person"), "KL")
        self.assertEqual(field_value(root, "q"), "zimt")

    def test_the_controls_are_inline(self) -> None:
        root = self.listing()
        form = root.find("form", id="filters")
        self.assertEqual([s.get("name") for s in form.find_all("select")],
                         ["state", "person", "priority"])
        self.assertEqual(unframed_controls(form), [])
        self.assertEqual([filter_name(s) for s in form.find_all("select")],
                         ["Status", "Person", "Priorität"])
        self.assertEqual(
            [c.get("name") for c in band_controls(root)
             if c.get("type") != "radio"],
            ["q", "state", "person", "priority"])

    def test_the_search_field_names_what_it_searches(self) -> None:
        search = self.listing().find("form", id="filters").find(
            "input", name="q")
        self.assertEqual(search.get("placeholder"),
                         "Nr., Substanz, Charge oder Notiz")
        self.assertIn("Suche", search.parent.text())

    def test_the_search_placeholder_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        search = self.listing().find("form", id="filters").find(
            "input", name="q")
        self.assertEqual(search.get("placeholder"),
                         "Number, substance, batch or note")

    def test_text_is_found_regardless_of_case(self) -> None:
        match = self.make(None, substance="CH-0012")
        self.make(None, substance="Aspirin")
        for query in ("zimt", "ZIMT", "Zimt", "zIMTs\u00c4ure"):
            with self.subTest(query=query):
                self.assertEqual(self.shown(f"?q={query}"),
                                 [match.number])

    def test_text_is_found_in_every_field(self) -> None:
        by_product = self.make(None, substance="Ferrocen")
        by_batch = self.make(None, substance="A", stages=1)
        make_batch(self.kl, substance=by_batch.substance, number="FC-0815",
                   run=run_of(by_batch.stages.get()))
        by_intermediate = self.make(None, substance="D", stages=1)
        make_batch(self.kl, substance=substance_for("Acetophenone"),
                   number="FC-0816", run=run_of(by_intermediate.stages.get()))
        by_note = self.make(None, substance="B", note="mit Ferrocen-Rest")
        self.make(None, substance="C")
        self.assertEqual(self.shown("?q=ferrocen"),
                         [by_product.number, by_note.number])
        self.assertEqual(self.shown("?q=fc-0815"), [by_batch.number])
        self.assertEqual(self.shown("?q=FC-0816"),
                         [by_intermediate.number])

    def test_text_is_found_in_the_number(self) -> None:
        orders = [self.make(None) for _ in range(3)]
        self.assertEqual(self.shown(f"?q={orders[1].number.lower()}"),
                         [orders[1].number])
        self.assertEqual(self.shown("?q=p-00"),
                         [t.number for t in orders])

    def test_text_is_found_in_the_substances_names_only(self) -> None:
        match = self.make(None, substance="CH-0012")
        self.make(None, substance="Aspirin")
        for query in ("(e)-cinnamic", "zimts\u00e4ure"):
            with self.subTest(query=query):
                self.assertEqual(self.shown(f"?q={quote(query)}"),
                                 [match.number])
        self.assertEqual(self.shown("?q=cinnamic-acid"), [])

    def test_the_article_number_is_no_text_of_the_order(self) -> None:
        self.make(None, substance="CH-0012")
        self.assertEqual(self.shown("?q=ch-0012"), [])

    def test_person_filter(self) -> None:
        mine = self.make(self.kl, substance="A")
        hers = self.make(self.ae, substance="B")
        nobody = self.make(None, substance="C")
        self.assertEqual(self.shown("?person=KL"), [mine.number])
        self.assertEqual(self.shown("?person=AE"), [hers.number])
        self.assertEqual(self.shown("?person=none"), [nobody.number])
        self.assertEqual(self.shown(),
                         [mine.number, hers.number, nobody.number])
        root = self.listing("?person=none")
        self.assertEqual(field_value(root, "person"), "none")

    def test_filters_combine(self) -> None:
        match = self.make(self.kl, substance="Zimt", priority="high",
                          started=past(1))
        self.make(self.kl, substance="Zimt", priority="low")
        self.make(self.ae, substance="Zimt", priority="high")
        self.make(self.kl, substance="Aspirin", priority="high")
        self.assertEqual(
            self.shown("?person=KL&priority=high&state=running&q=zimt"),
            [match.number])


class NoneInitialsTests(ListCase):

    def test_initials_none_name_an_account(self) -> None:
        """`none` is the unassigned filter; the initials NONE name an
        account."""
        nobody = make_user("nobody", "NONE")
        mine = make_order(self.kl, assignee=nobody)
        unassigned = make_order(self.kl, assignee=None)
        self.assertEqual(self.shown("?person=NONE"), [mine.number])
        self.assertEqual(self.shown("?person=none"), [unassigned.number])
