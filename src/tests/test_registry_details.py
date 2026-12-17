"""Tests of the details of a substance in the substance list (lab-
registry: Substance details; web-app: Main lists)."""

import re
from datetime import date
from decimal import Decimal
from typing import Any

from django.test import override_settings

from . import (Element, demo_substance, make_batch, make_class, make_group,
               make_item, make_order, make_substance, make_vessel, page)
from .demo_support import SeededCase
from .inventory_support import InventoryCase, batch_url, item_url
from .main_lists_support import (body_of, cells, has_ancestor_class,
                                 headers_of, heading_of, HTMX, key_number,
                                 link_in, must_pane, pane_head, pane_widgets,
                                 record_tables, replaced, texts_of_links,
                                 unsorted_reasons)
from .registry_support import substance_url
from .structure_support import ETHANOL
from .test_inventory_dialogs import current
from .widget_support import kv, title_of

REGISTRY = "/registry/"
OPEN_PAGE = "Substanzseite öffnen"
ISO = re.compile(r"\A\d{4}-\d{2}-\d{2}\Z")
COLUMNS = {"items": ["Gebinde", "Bestand"],
           "batches": ["Charge", "Datum", "Bestand"],
           "orders": ["Nr.", "Status"]}


def detail_url(substance: Any) -> str:
    return f"{REGISTRY}substances/{getattr(substance, 'pk', substance)}/detail/"


def table_of(found: Element, kind: str) -> Element | None:
    """The table of the pane with the columns of KIND, None when the
    pane has none."""
    grids = [grid for grid in found.find_all("table")
             if headers_of(grid) == COLUMNS[kind]]
    assert len(grids) <= 1, f"{len(grids)} tables of {kind}"
    return grids[0] if grids else None


def rows_of(found: Element, kind: str) -> list[list[Element]]:
    grid = table_of(found, kind)
    assert grid is not None, f"the pane has no table of {kind}"
    return [cells(row) for row in body_of(grid)]


class DemoDetailsTests(SeededCase):
    """The details of a substance of the demo data set."""

    def test_details_of_a_substance(self) -> None:
        """Scenario: Details of a substance."""
        from inventory.models import Batch, Item
        from tasks.models import Order
        cinnamic = demo_substance("(E)-Cinnamic acid")
        cid = str(cinnamic.pk)
        response = self.client.get(f"{REGISTRY}?selected={cid}")
        found = must_pane(page(response))
        self.assertEqual(found.get("data-item"), cid)
        heading = heading_of(found)
        self.assertEqual(heading.text(), "(E)-Zimtsäure")
        self.assertEqual(link_in(heading).get("href"), substance_url(cinnamic))
        self.assertIn("CH-0012", found.text())
        links = [a.get("href") for a in found.find_all("a")]
        for item in Item.objects.filter(article__substance=cinnamic):
            self.assertIn(item_url(item), links)
        batches = Batch.objects.filter(substance=cinnamic)
        self.assertTrue(batches.exists())
        for batch in batches:
            self.assertIn(batch_url(batch), links)
        for order in Order.objects.filter(substance=cinnamic):
            self.assertIn(f"/orders/{order.number}/", links)
        self.assertEqual(texts_of_links(found)[OPEN_PAGE],
                         substance_url(cinnamic))

    def test_the_demo_details_are_marked_data_item_with_the_id(self) -> None:
        for name in ("Acetylsalicylic acid", "1-(Biphenyl-4-yl)ethanol"):
            sub = demo_substance(name)
            with self.subTest(name=name):
                found = self.client.get(detail_url(sub), **HTMX)
                self.assertEqual(found.status_code, 200)
                self.assertEqual(
                    page(found).find(id="item-detail").get("data-item"),
                    str(sub.pk))


class SubstanceDetailsCase(InventoryCase):

    def listed(self, substance: Any, signed_in: bool = False,
               query: str = "") -> Element:
        if signed_in:
            self.client.force_login(self.kl)
        sid = str(getattr(substance, "pk", substance))
        response = self.client.get(f"{REGISTRY}?selected={sid}{query}")
        self.assertEqual(response.status_code, 200)
        return page(response)

    def details(self, substance: Any, signed_in: bool = False) -> Element:
        found = must_pane(self.listed(substance, signed_in))
        self.assertIsNotNone(found, "the list has no #item-detail")
        self.assertEqual(found.get("data-item"),
                         str(getattr(substance, "pk", substance)))
        return found

    def acid(self) -> Any:
        """``(E)-Cinnamic acid`` with every field and the article
        ``CH-0012``."""
        make_group("Final products", label_de="Endprodukte")
        make_class("Carboxylic acids", label_de="Carbonsäuren")
        return make_substance(
            "(E)-Cinnamic acid", name_de="(E)-Zimtsäure",
            short_name="ZS", group=make_group("Final products"),
            classes=["Carboxylic acids"], formula="C9H8O2", mw="148.16",
            cas="140-10-3")


class FieldsTests(SubstanceDetailsCase):

    def test_the_fields_of_a_substance(self) -> None:
        acid = self.acid()
        self.item("CH-0012")
        found = self.details(acid)
        self.assertEqual(kv(found)["ID"].text(), str(acid.pk))
        text = found.text()
        for shown in ("ZS", "Endprodukte", "Carbonsäuren",
                      "C9H8O2", "148,16", "140-10-3", "CH-0012"):
            self.assertIn(shown, text)

    def test_the_formula_uses_subscripts_in_the_details_fragment(self) -> None:
        acid = self.acid()
        response = self.client.get(detail_url(acid), **HTMX)
        self.assertEqual(response.status_code, 200)
        formula = kv(must_pane(page(response)))["Summenformel"]
        self.assertEqual(formula.text(), "C9H8O2")
        self.assertEqual([sub.text() for sub in formula.find_all("sub")],
                         ["9", "8", "2"])

    def test_each_field_without_a_value_reads_a_dash(self) -> None:
        bare = make_substance("Bare")
        text = self.details(bare).text()
        self.assertGreaterEqual(text.count("–"), 5)

    def test_the_heading_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        acid = self.acid()
        self.assertEqual(self.details(acid).find(("h2", "h3")).text(),
                         "(E)-Cinnamic acid")

    def test_a_substance_with_a_structure_shows_its_figure(self) -> None:
        ethanol = make_substance("Ethanol", molfile=ETHANOL)
        plain = make_substance("Plain")
        found = self.details(ethanol)
        figure = found.find("figure", cls="structure")
        self.assertIsNotNone(figure)
        self.assertEqual(
            figure.find("img").get("src"),
            f"{REGISTRY}substances/{ethanol.pk}/structure.svg")
        self.assertIsNone(self.details(plain).find("figure", cls="structure"))

    def test_a_visitor_sees_the_details_and_no_edit_link(self) -> None:
        acid = self.acid()
        links = texts_of_links(self.details(acid))
        self.assertNotIn("Bearbeiten", links)
        self.assertIn(OPEN_PAGE, links)

    def test_a_signed_in_user_may_edit(self) -> None:
        acid = self.acid()
        links = texts_of_links(self.details(acid, True))
        self.assertEqual(links["Bearbeiten"], substance_url(acid, "edit"))


class TablesTests(SubstanceDetailsCase):

    def test_the_items_of_the_article(self) -> None:
        acid = self.acid()
        small = self.item("CH-0012", size="10", unit="umol", quantity=5)
        large = self.item("CH-0012", size="1", unit="mg", quantity=2)
        found = self.details(acid)
        rows = rows_of(found, "items")
        hrefs = [row[0].find("a").get("href") for row in rows]
        self.assertCountEqual(hrefs, [item_url(small), item_url(large)])
        by_href = dict(zip(hrefs, rows))
        row = by_href[item_url(small)]
        self.assertIn("CH-0012", row[0].text())
        self.assertIn("10 µmol", row[0].text())
        self.assertIn("5", row[1].text())
        self.assertEqual(row[1].get("data-sort"), "5")

    def test_the_batches_newest_first_with_their_stock(self) -> None:
        acid = self.acid()
        old = make_batch(self.kl, "CH-0012", number="KL-1",
                         date=date(2026, 1, 2))
        new = make_batch(self.kl, "CH-0012", number="KL-2",
                         date=date(2026, 3, 4))
        make_vessel(self.kl, new, unit="g", amount="2")
        make_vessel(self.kl, new, unit="mg", amount="500")
        make_vessel(self.kl, old, unit="mg", amount="0")
        rows = rows_of(self.details(acid), "batches")
        self.assertEqual([row[0].find("a").get("href") for row in rows],
                         [batch_url(new), batch_url(old)])
        self.assertEqual(rows[0][1].text(), "04.03.2026")
        self.assertEqual(rows[0][1].get("data-sort"), "2026-03-04")
        self.assertIn("2 g", rows[0][2].text())
        self.assertIn("500 mg", rows[0][2].text())
        self.assertEqual(key_number(rows[0][2].get("data-sort")),
                         Decimal(2500))
        self.assertEqual(rows[1][2].text(), "–")

    def test_a_stock_of_amounts_of_substance_keys_on_micromoles(
            self) -> None:
        acid = self.acid()
        batch = make_batch(self.kl, "CH-0012", number="KL-1")
        make_vessel(self.kl, batch, unit="umol", amount="20")
        (row,) = rows_of(self.details(acid), "batches")
        self.assertEqual(key_number(row[2].get("data-sort")), Decimal(20))
        self.assertEqual(row[1].text(), "")
        self.assertFalse(ISO.match(row[1].get("data-sort") or ""))

    def test_the_orders_with_their_state(self) -> None:
        acid = self.acid()
        planned = make_order(self.kl, acid)
        rows = rows_of(self.details(acid), "orders")
        self.assertEqual(
            [(row[0].find("a").get("href"), row[1].text())
             for row in rows],
            [(f"/orders/{planned.number}/", "Geplant")])

    def test_each_table_without_a_row_reads_none(self) -> None:
        """Scenario: Details of a bare substance."""
        bare = make_substance("Bare")
        found = self.details(bare)
        self.assertEqual(record_tables(found), [])
        self.assertGreaterEqual(found.text().count("Keine"), 3)

    def test_a_table_without_a_row_reads_none_alone(self) -> None:
        acid = self.acid()
        make_item(self.kl, "CH-0012", quantity=1)
        found = self.details(acid)
        self.assertIsNotNone(table_of(found, "items"))
        self.assertIsNone(table_of(found, "batches"))
        self.assertIsNone(table_of(found, "orders"))
        self.assertEqual(found.text().count("Keine"), 2)

    def test_the_tables_sort_in_the_browser(self) -> None:
        acid = self.acid()
        self.item("CH-0012")
        make_vessel(self.kl, make_batch(self.kl, "CH-0012", number="KL-1",
                                        date=date(2026, 1, 2)),
                    unit="mg", amount="5")
        make_order(self.kl, acid)
        found = self.details(acid)
        self.assertEqual(len(record_tables(found)), 3)
        self.assertEqual(unsorted_reasons(found), [])


class HeadAndWidgetsTests(SubstanceDetailsCase):

    def test_the_head_titles_the_substance_and_the_data_is_in_widgets(
            self) -> None:
        acid = self.acid()
        found = self.details(acid)
        head = pane_head(found)
        self.assertIsNotNone(head, "the pane has no head")
        title = head.find("h2", id="item-detail-title")
        self.assertIsNotNone(title, "the head has no title")
        self.assertEqual(title.find("a").get("href"), substance_url(acid))
        self.assertTrue(pane_widgets(found))
        for each in pane_widgets(found):
            self.assertIsNotNone(each.find(cls="widget__head").find("h3"))
        for grid in record_tables(found):
            self.assertIsNotNone(has_ancestor_class(grid, "widget"))

    def test_the_compound_comes_first_and_the_records_follow_beside_it(
            self) -> None:
        """The widget grid of the pane holds the compound widget first,
        then one column of the containers, batches and orders."""
        acid = self.acid()
        found = self.details(acid)
        grid = found.find(cls="widget-grid")
        self.assertIsNotNone(grid, "the pane has no widget grid")
        kids = [kid for kid in grid.children if isinstance(kid, Element)]
        self.assertEqual(len(kids), 2)
        compound, column = kids
        self.assertEqual(compound.tag, "section")
        self.assertIn("widget", compound.classes)
        self.assertEqual(title_of(compound), "Verbindung")
        self.assertIn("widget-grid__col", column.classes)
        self.assertEqual(
            [title_of(each) for each in column.find_all(cls="widget")],
            ["Gebinde", "Chargen", "Aufträge"])
        self.assertEqual(
            [title_of(each) for each in pane_widgets(found)],
            ["Verbindung", "Gebinde", "Chargen", "Aufträge"])

    def test_the_compound_is_not_in_the_records_column(self) -> None:
        acid = self.acid()
        found = self.details(acid)
        column = found.find(cls="widget-grid__col")
        self.assertIsNotNone(column)
        self.assertEqual(
            [each for each in column.find_all(cls="widget")
             if title_of(each) == "Verbindung"], [])
        self.assertIsNone(column.find(cls="kv-table"))
        self.assertIsNone(column.find(cls="structure"))


class EndpointTests(SubstanceDetailsCase):
    """``/registry/substances/<id>/detail/``."""

    def test_htmx_gets_the_pane_alone_without_a_sign_in(self) -> None:
        acid = self.acid()
        response = self.client.get(detail_url(acid), **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        found = [c for c in root.children if isinstance(c, Element)]
        self.assertEqual([(e.get("id"), e.get("data-item")) for e in found],
                         [("item-detail", str(acid.pk))])

    def test_the_address_keeps_the_filters_of_the_page(self) -> None:
        acid = self.acid()
        response = self.client.get(
            detail_url(acid),
            **current(f"{REGISTRY}?q=zimt&sort=formula&dir=desc"
                      "&selected=other"))
        self.assertEqual(
            replaced(self, response),
            f"{REGISTRY}?q=zimt&sort=formula&dir=desc"
            f"&selected={acid.pk}")

    def test_without_htmx_the_list_is_the_answer(self) -> None:
        acid = self.acid()
        self.assertRedirects(
            self.client.get(detail_url(acid)),
            f"{REGISTRY}?selected={acid.pk}",
            fetch_redirect_response=False)

    def test_an_unknown_or_non_numeric_substance_is_not_found(self) -> None:
        acid = self.acid()
        self.assertEqual(self.client.get(
            detail_url(acid), **HTMX).status_code, 200)
        for bad in (0, 999999, "no-such-key"):
            for extra in ({}, HTMX):
                with self.subTest(bad=bad, extra=extra):
                    self.assertEqual(
                        self.client.get(detail_url(bad),
                                        **extra).status_code, 404)

    def test_the_answer_varies_on_the_headers_it_reads(self) -> None:
        acid = self.acid()
        response = self.client.get(detail_url(acid), **HTMX)
        found = {name.strip().lower()
                 for name in response.get("Vary", "").split(",")}
        self.assertLessEqual({"hx-request", "hx-current-url"}, found)
