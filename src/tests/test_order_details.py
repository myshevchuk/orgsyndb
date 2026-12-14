"""Tests of the details of an order in the order list (task-tracker: Order
details; web-app: Main lists)."""

import re
from datetime import date
from typing import Any

from django.test import override_settings

from tasks.models import Order

from . import Element, add_task, make_order, page, past
from .collection_support import change_entry, withdraw
from .main_lists_support import (body_of, cells, has_ancestor_class,
                                 headers_of, heading_of, HTMX, link_in,
                                 must_pane, pane_head, pane_widgets,
                                 record_tables, replaced, row_for,
                                 texts_of_links, unsorted_reasons)
from .order_support import StageCase, make_product_batch, stages_of
from .test_inventory_dialogs import current

ORDERS = "/orders/"
OPEN_PAGE = "Auftragsseite öffnen"
ISO = re.compile(r"\A\d{4}-\d{2}-\d{2}\Z")


def detail_url(order: Any) -> str:
    return f"{ORDERS}{order.number}/detail/"


class OrderDetailsCase(StageCase):

    def listed(self, order: Any, query: str = "?state=all") -> Element:
        """The order list with ``selected`` naming ORDER."""
        response = self.client.get(
            f"{ORDERS}{query}&selected={order.number}")
        self.assertEqual(response.status_code, 200)
        return page(response)

    def details(self, order: Any, query: str = "?state=all") -> Element:
        found = must_pane(self.listed(order, query))
        self.assertIsNotNone(found, "the list has no #item-detail")
        self.assertEqual(found.get("data-item"), order.number)
        return found

    def sequenced(self) -> Any:
        """An order of ``SEQ-0002`` whose first stage was done on
        2026-11-03."""
        order = self.follow("SEQ-0002")
        first = stages_of(order)[0]
        first.done_on = date(2026, 11, 3)
        first.status = "done"
        first.save()
        return order

    def stages(self, found: Element) -> list[list[str]]:
        grids = [grid for grid in found.find_all("table")
                 if headers_of(grid) == ["Stufe", "Vorschrift", "Erledigt"]]
        self.assertEqual(len(grids), 1, "the pane has no stages table")
        return [[cell.text() for cell in cells(row)]
                for row in body_of(grids[0])]


class HeadAndWidgetsTests(OrderDetailsCase):

    def test_the_head_titles_the_order_and_the_data_is_in_widgets(
            self) -> None:
        order = self.sequenced()
        found = self.details(order)
        head = pane_head(found)
        self.assertIsNotNone(head, "the pane has no head")
        title = head.find("h2", id="item-detail-title")
        self.assertIsNotNone(title, "the head has no title")
        self.assertEqual(title.find("a").get("href"),
                         f"{ORDERS}{order.number}/")
        self.assertTrue(pane_widgets(found))
        for each in pane_widgets(found):
            self.assertIsNotNone(each.find(cls="widget__head").find("h3"))
        for grid in record_tables(found):
            self.assertIsNotNone(has_ancestor_class(grid, "widget"))


class DetailsOfAOrderTests(OrderDetailsCase):

    def test_details_of_an_order(self) -> None:
        """Scenario: Details of an order."""
        order = self.sequenced()
        self.client.logout()
        found = self.details(order)
        heading = heading_of(found)
        self.assertIn(order.number, heading.text())
        self.assertIn(order.substance.name, heading.text())
        self.assertEqual(link_in(heading).get("href"),
                         f"{ORDERS}{order.number}/")
        self.assertEqual(self.stages(found), [
            ["1", "OSDB-0004", "03.11.2026"],
            ["2", "OSDB-0009 Eintrag 1", ""]])
        stages_table = next(
            grid for grid in found.find_all("table")
            if headers_of(grid) == ["Stufe", "Vorschrift", "Erledigt"])
        self.assertEqual(
            [(a.text(), a.get("href")) for a in stages_table.find_all("a")],
            [("OSDB-0004", "/procedures/OSDB-0004/"),
             ("OSDB-0009", "/procedures/OSDB-0009/")])
        links = texts_of_links(found)
        self.assertEqual(links["OSDB-0004"], "/procedures/OSDB-0004/")
        self.assertEqual(links["OSDB-0009"], "/procedures/OSDB-0009/")
        self.assertEqual(links[OPEN_PAGE], f"{ORDERS}{order.number}/")
        self.assertNotIn("Bearbeiten", links)

    def test_withdrawn_procedure_and_entry_in_details(self) -> None:
        """Requirement: Order details (withdrawn procedure and withdrawn
        entry link with mark `zurückgezogen`)."""
        order = self.sequenced()
        withdraw("OSDB-0004")
        change_entry("OSDB-0009")
        found = self.details(order)
        stages = self.stages(found)
        self.assertIn("OSDB-0004", stages[0][1])
        self.assertIn("zurückgezogen", stages[0][1])
        self.assertIn("OSDB-0009", stages[1][1])
        self.assertIn("4-Acetylbiphenyl >> 1-(Biphenyl-4-yl)ethanol",
                      stages[1][1])
        self.assertIn("zurückgezogen", stages[1][1])
        self.assertNotIn("Eintrag 1", stages[1][1])
        links = texts_of_links(found)
        self.assertEqual(links["OSDB-0004"], "/procedures/OSDB-0004/")
        self.assertEqual(links["OSDB-0009"], "/procedures/OSDB-0009/")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_found = self.details(order)
        self.assertIn("withdrawn", en_found.text())

    def test_a_signed_in_user_may_edit(self) -> None:
        order = self.sequenced()
        links = texts_of_links(self.details(order))
        self.assertEqual(links["Bearbeiten"], f"{ORDERS}{order.number}/edit/")

    def test_the_state_the_priority_and_the_progress(self) -> None:
        order = self.sequenced()
        root = self.listed(order)
        row = row_for(root, order.number)
        priority = cells(row)[2].text()
        self.assertTrue(priority)
        text = must_pane(root).text()
        self.assertIn(priority, text)
        self.assertIn("1/2", text)
        badge = must_pane(root).find(cls=f"badge--{order.state}")
        self.assertIsNotNone(badge)
        self.assertEqual(badge.text(), order.state_label)

    def test_an_order_that_needs_follow_up_says_so(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), ended=past(2))
        add_task(order, "report", status="open")
        add_task(order, "qc", status="done")
        self.assertIn("Nacharbeit", self.details(order).text())
        done = make_order(self.kl, "Aspirin", started=past(1), ended=past(2))
        add_task(done, "report", status="done")
        add_task(done, "qc", status="done")
        self.assertNotIn("Nacharbeit", self.details(done).text())

    def test_report_and_qc_read_yes_or_no_or_dash(self) -> None:
        def values(order: Order) -> dict[str, str]:
            return {header.text(): header.closest("tr").find("td").text()
                    for header in self.details(order).find_all(
                        "th", scope="row")
                    if header.text() in ("Bericht", "QC-Liste")}

        order = make_order(self.kl, "Aspirin")
        add_task(order, "report", status="done")
        add_task(order, "qc", status="open")
        self.assertEqual(values(order), {"Bericht": "ja", "QC-Liste": "nein"})

        other = make_order(self.kl, "Aspirin")
        add_task(other, "report", status="open")
        add_task(other, "qc", status="done")
        self.assertEqual(values(other), {"Bericht": "nein", "QC-Liste": "ja"})

        none = make_order(self.kl, "Aspirin", stages=1)
        add_task(none, "report", stage=none.stages.get(), status="open")
        self.assertEqual(values(none), {"Bericht": "–", "QC-Liste": "–"})

    def test_task_counts_show_in_details_only_when_present(self) -> None:
        without = make_order(self.kl, "Aspirin", stages=2, done=1)
        self.assertNotIn("[", self.details(without).text())
        with_subs = make_order(self.kl, "Aspirin", stages=2, done=1)
        add_task(with_subs, "report", status="done")
        add_task(with_subs, "qc", status="open")
        self.assertIn("[1/2]", self.details(with_subs).text())

    def test_the_assignee_the_dates_and_the_note(self) -> None:
        order = make_order(self.kl, "Aspirin", assignee=self.ae,
                           started=past(1), ended=past(2), note="Rührt gut")
        text = self.details(order).text()
        for shown in ("AE", "01.03.2025", "02.03.2025", "Rührt gut"):
            self.assertIn(shown, text)

    def test_each_field_without_a_value_reads_a_dash(self) -> None:
        order = make_order(self.kl, "Aspirin")
        found = self.details(order)
        self.assertGreaterEqual(found.text().count("–"), 4)
        self.assertEqual(record_tables(found), [])

    def test_the_product_batches_link_their_pages(self) -> None:
        order = make_order(self.kl, "Aspirin", stages=1)
        batch = make_product_batch(order)
        links = texts_of_links(self.details(order))
        self.assertEqual(links[batch.number],
                         f"/inventory/batches/{batch.pk}/")

    def test_an_order_without_stages_has_no_stages_table(self) -> None:
        order = make_order(self.kl, "Aspirin")
        self.assertEqual(record_tables(self.details(order)), [])

    def test_a_stage_without_an_entry_has_its_position_alone(self) -> None:
        order = make_order(self.kl, "Aspirin", stages=2, done=1,
                           done_on=past(2))
        self.assertEqual(self.stages(self.details(order)),
                         [["1", "", "02.03.2025"], ["2", "", ""]])

    def test_a_free_stage_with_a_name_shows_its_name(self) -> None:
        """Requirement: Order details (a step without an entry shows its
        name, or empty without one)."""
        from tasks.models import Stage
        order = make_order(self.kl, "Aspirin")
        Stage.objects.create(order=order, position=1, status="done",
                             done_on=past(2), name="Umkristallisation")
        Stage.objects.create(order=order, position=2)
        self.assertEqual(
            self.stages(self.details(order)),
            [["1", "Umkristallisation", "02.03.2025"], ["2", "", ""]])

    def test_the_stages_sort_in_the_browser(self) -> None:
        order = self.sequenced()
        found = self.details(order)
        self.assertEqual(unsorted_reasons(found), [])
        grid = next(grid for grid in found.find_all("table")
                    if headers_of(grid)[0] == "Stufe")
        rows = body_of(grid)
        self.assertEqual(cells(rows[0])[2].get("data-sort"), "2026-11-03")
        for cell in cells(rows[1])[2:]:
            self.assertFalse(ISO.match(cell.get("data-sort") or ""))


class EndpointTests(OrderDetailsCase):
    """``/orders/<number>/detail/``."""

    def test_htmx_gets_the_pane_alone(self) -> None:
        order = self.sequenced()
        response = self.client.get(detail_url(order), **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        found = [c for c in root.children if isinstance(c, Element)]
        self.assertEqual([(e.get("id"), e.get("data-item")) for e in found],
                         [("item-detail", order.number)])

    def test_the_address_keeps_the_filters_of_the_page(self) -> None:
        order = self.sequenced()
        response = self.client.get(
            detail_url(order),
            **current(f"{ORDERS}?state=all&person=KL&selected=P-999"))
        self.assertEqual(
            replaced(self, response),
            f"{ORDERS}?state=all&person=KL&selected={order.number}")

    def test_without_htmx_the_list_is_the_answer(self) -> None:
        order = self.sequenced()
        self.assertRedirects(
            self.client.get(detail_url(order)),
            f"{ORDERS}?selected={order.number}",
            fetch_redirect_response=False)

    def test_an_unknown_order_is_not_found(self) -> None:
        order = self.sequenced()
        self.assertEqual(self.client.get(
            detail_url(order), **HTMX).status_code, 200)
        for extra in ({}, HTMX):
            self.assertEqual(
                self.client.get(f"{ORDERS}P-999999/detail/",
                                **extra).status_code, 404)

    def test_details_are_not_an_action(self) -> None:
        """Scenario: Details are not an action."""
        order = self.sequenced()
        found = self.client.get(detail_url(order), **HTMX)
        self.assertEqual(found.status_code, 200)
        self.assertEqual(page(found).find(id="item-detail")
                         .get("data-item"), order.number)
        before = list(Order.objects.values_list(
            "pk", "started", "ended", "cancelled", "failed"))
        for extra in ({}, HTMX):
            response = self.client.post(detail_url(order), {}, **extra)
            self.assertEqual(response.status_code, 405)
        self.assertEqual(
            list(Order.objects.values_list(
                "pk", "started", "ended", "cancelled", "failed")), before)

    def test_other_methods_are_refused_too(self) -> None:
        order = self.sequenced()
        self.assertEqual(self.client.get(detail_url(order),
                                         **HTMX).status_code, 200)
        for method in ("put", "delete", "patch"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(detail_url(order))
                self.assertEqual(response.status_code, 405)

    def test_an_action_still_reaches_the_order_action(self) -> None:
        order = make_order(self.kl, "Aspirin", stages=1)
        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.post(f"{ORDERS}{order.number}/start/").status_code,
            302)
        self.assertIsNotNone(Order.objects.get(pk=order.pk).started)

    def test_the_answer_varies_on_the_headers_it_reads(self) -> None:
        order = self.sequenced()
        response = self.client.get(detail_url(order), **HTMX)
        found = {name.strip().lower()
                 for name in response.get("Vary", "").split(",")}
        self.assertLessEqual({"hx-request", "hx-current-url"}, found)
