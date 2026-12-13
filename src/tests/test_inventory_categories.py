"""Tests of stock categories, the intermediate and commercial chemical
lists by substance, their details and vessel actions in dialogs
(end-product-inventory: Stock categories, Lists by substance, Inventory
forms).
"""

import json
from datetime import date
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

from inventory.bookings import correct_vessel, withdraw
from inventory.models import Vessel

from django.test import override_settings

from . import (PASSWORD, Element, berlin, field_value, frozen, make_batch,
               make_class, make_group, make_item, make_order, make_place,
               make_substance, make_supplier, make_vessel, page, past, run_of,
               substance_for, table, ticking)
from .inventory_support import (
    LIST,
    NEW_BATCH,
    SUBSTANCE_PAGE,
    TODAY,
    FormCase,
    InventoryCase,
    batch_url,
    fresh,
    has_amount,
    has_number,
    snapshot,
    vessel_url,
)
from .journal_support import entry_of, make_notebook
from .main_lists_support import (LOT_TABLE, band_part, band_tabs,
                                 has_ancestor_class, lot_keys,
                                 lot_marked, lot_pane, lot_rows, marked,
                                 must_outer_split, pane_head, pane_widgets,
                                 path_of, query_of, replaced, split_panes,
                                 strong_columns)
from .test_inventory_detail import pane_of
from .widget_support import grid
from .test_inventory_dialogs import (
    HTMX,
    LOGIN,
    controls_of,
    current,
    errors_at,
    heading_of,
    region,
    vary_of,
)
from .test_inventory_table import body_rows

INTERMEDIATES = "/inventory/intermediates/"
CHEMICALS = "/inventory/chemicals/"
BULK = "/inventory/end-products/bulk/"
INTERMEDIATE_COOKIE = "intermediate-list-view"
CHEMICAL_COOKIE = "chemical-list-view"
VIEWS = (None, "table", "details")
VESSEL_ACTIONS = ("Entnahme", "Umfüllen", "Korrigieren", "Bearbeiten")
DETAIL_COLS_INT_DE = [
    "Gefäß", "Charge", "Menge", "Ort", "Herkunft", "Datum"]
DETAIL_COLS_INT_EN = [
    "Vessel", "Batch", "Amount", "Location", "Source", "Date"]
DETAIL_COLS_CHEM_DE = [
    "Gefäß", "Charge", "Menge", "Ort", "Herkunft", "Datum",
    "Angebrochen am"]
DETAIL_COLS_CHEM_EN = [
    "Vessel", "Batch", "Amount", "Location", "Source", "Date",
    "Opened on"]


def detail_url(base: str, substance: Any, query: str = "") -> str:
    ident = getattr(substance, "pk", substance)
    return f"{base}{ident}/{query}"


def opened(vessel: Vessel, day: date | None) -> Vessel:
    """Set ``opened_on`` on a bought vessel for fixture setup."""
    Vessel.objects.filter(pk=vessel.pk).update(opened_on=day)
    return fresh(vessel)


def row_map(root: Element) -> dict[str, dict[str, Element]]:
    """Rows of the list table keyed by substance ID (``data-item``)."""
    header, rows = table(root)
    mapped: dict[str, dict[str, Element]] = {}
    for row in rows:
        tr = row[header[0]].closest("tr")
        key = tr.get("data-item") or ""
        mapped[key] = row
    return mapped


def detail_table(pane: Element) -> tuple[list[str], list[dict[str, Element]]]:
    """The lot table inside ``#item-detail``, a table of vessels."""
    found = pane.find("table", id=LOT_TABLE)
    assert found is not None, "the pane has no lot table"
    return grid(found)


def lot_ids(root: Element) -> list[str]:
    """The vessel ids of the lot table's rows, in order."""
    return lot_keys(root)


def outer_marked(root: Element) -> list[str]:
    """The ``data-item`` of the marked rows of the list's own table,
    leaving out the lot table's."""
    return marked(root)


class StockCategoryTests(InventoryCase):

    def test_categories_of_vessels(self) -> None:
        """Scenario: Categories of vessels."""
        self.item("CH-0012")
        made_end = make_batch(self.kl, "CH-0012", number="END-1")
        end_stored = make_vessel(
            self.kl, made_end, unit="g", amount="2", location="Shelf 1")
        end_flask_batch = make_batch(self.kl, "CH-0012", number="END-2")
        end_flask = make_vessel(
            self.kl, end_flask_batch, unit="g", amount="1", flask=True)

        acetophenone = make_substance("Acetophenone")
        aceto_id = str(acetophenone.pk)
        int_flask_batch = make_batch(
            self.kl, substance=acetophenone, number="INT-1")
        make_vessel(
            self.kl, int_flask_batch, unit="g", amount="3", flask=True)
        int_stored_batch = make_batch(
            self.kl, substance=acetophenone, number="INT-2")
        make_vessel(
            self.kl, int_stored_batch, unit="g", amount="4",
            location="Shelf 2")
        bought_batch = make_batch(
            self.kl, substance=acetophenone, source="bought",
            supplier="Sigma", supplier_batch="SUP-1")
        make_vessel(
            self.kl, bought_batch, unit="g", amount="5", location="Shelf 3")

        bulk_text = page(self.client.get(BULK)).text()
        self.assertIn(f"#{end_stored.pk}", bulk_text)
        self.assertIn(f"#{end_flask.pk}", bulk_text)
        self.assertNotIn("Acetophenone", bulk_text)

        int_rows = row_map(page(self.client.get(INTERMEDIATES)))
        self.assertEqual(set(int_rows), {aceto_id})
        self.assertTrue(
            has_amount(int_rows[aceto_id]["Menge"].text(), "7", "g"))
        self.assertIn("1 Kolben", int_rows[aceto_id]["Gefäße"].text())

        chem_rows = row_map(page(self.client.get(CHEMICALS)))
        self.assertEqual(set(chem_rows), {aceto_id})
        self.assertTrue(
            has_amount(chem_rows[aceto_id]["Menge"].text(), "5", "g"))

    def test_giving_a_substance_an_article_moves_vessels_to_end_products(
            self) -> None:
        """Requirement: Stock categories ("A substance can have vessels in
        more than one category; giving it an article moves all its vessels
        to `Endprodukte`.")."""
        sub = make_substance("Acetophenone")
        sid = str(sub.pk)
        v1 = make_vessel(self.kl, substance=sub, unit="g", amount="2",
                         flask=True)
        v2 = make_vessel(self.kl, substance=sub, unit="g", amount="3",
                         source="bought", supplier="Sigma")
        self.assertIn(sid, row_map(
            page(self.client.get(INTERMEDIATES))))
        self.assertIn(sid, row_map(
            page(self.client.get(CHEMICALS))))

        make_item(self.kl, article="CH-0099", substance=sub)
        self.assertEqual(
            row_map(page(self.client.get(INTERMEDIATES))), {})
        self.assertEqual(row_map(page(self.client.get(CHEMICALS))), {})
        bulk_text = page(self.client.get(BULK)).text()
        self.assertIn(f"#{v1.pk}", bulk_text)
        self.assertIn(f"#{v2.pk}", bulk_text)

    def test_used_up_vessels_are_not_listed(self) -> None:
        sub = make_substance("Acetophenone")
        make_vessel(self.kl, substance=sub, unit="mg", amount="0")
        make_vessel(self.kl, substance=sub, unit="mg", amount="0",
                    source="bought", supplier="Sigma")
        self.assertEqual(
            row_map(page(self.client.get(INTERMEDIATES))), {})
        self.assertEqual(row_map(page(self.client.get(CHEMICALS))), {})


class IntermediateListTests(InventoryCase):

    def listing(self, query: str = "", view: str | None = None) -> Element:
        if view is None:
            self.client.cookies.pop(INTERMEDIATE_COOKIE, None)
        else:
            self.client.cookies[INTERMEDIATE_COOKIE] = view
        response = self.client.get(INTERMEDIATES + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_intermediates_by_substance(self) -> None:
        """Scenario: Intermediates by substance."""
        sub = make_substance("Acetophenone")
        t21 = make_order(self.kl, sub, stages=1, started=past(1),
                         number="P-021")
        t8 = make_order(self.kl, sub, stages=1, started=past(1),
                        number="P-008")
        b21 = make_batch(self.kl, substance=sub, number="B-21",
                         run=run_of(t21.stages.get()))
        b8 = make_batch(self.kl, substance=sub, number="B-8",
                        run=run_of(t8.stages.get()))
        make_vessel(self.kl, b21, unit="g", amount="1", flask=True)
        chem3 = make_place("Chemical cupboard 3",
                           label_de="Chemikalienschrank 3")
        make_vessel(self.kl, b21, unit="g", amount="1.5",
                    location=chem3)
        make_vessel(self.kl, b8, unit="g", amount="12",
                    location=chem3)
        make_vessel(self.kl, substance=sub, unit="g", amount="5",
                    source="bought", supplier="Sigma")

        rows = row_map(self.listing())
        self.assertEqual(list(rows), [str(sub.pk)])
        row = rows[str(sub.pk)]
        self.assertIn("+gekauft", row["Substanz"].text())
        self.assertTrue(has_amount(row["Menge"].text(), "14,5", "g"),
                        row["Menge"].text())
        vessels_text = row["Gefäße"].text()
        self.assertTrue(has_number(vessels_text, "3"), vessels_text)
        self.assertIn("1 Kolben", vessels_text)
        loc_text = row["Ort"].text()
        self.assertIn("Chemikalienschrank 3", loc_text)
        self.assertIn("im Kolben", loc_text)
        source_text = row["Herkunft"].text()
        self.assertIn("P-008", source_text)
        self.assertIn("P-021", source_text)
        self.assertLess(source_text.index("P-008"),
                        source_text.index("P-021"))

    def test_the_substance_and_the_amount_are_strong(self) -> None:
        sub = make_substance("Acetophenone")
        make_vessel(self.kl, substance=sub, unit="g", amount="5")
        root = self.listing()
        self.assertEqual(strong_columns(root),
                         (["Substanz", "Menge"], ["Substanz", "Menge"]))
        cell = row_map(root)[str(sub.pk)]["Substanz"]
        self.assertIn("Acetophenone", " ".join(
            (cell.get("title") or "").split()))

    def test_heading_counts_and_substance_order(self) -> None:
        """Requirement: Lists by substance ("under the headings
        `Zwischenprodukte` (`Intermediates`) ..., and ordered by the
        substance's name regardless of case"), with the numbers of
        substances and of vessels listed in the menu band's summary and
        the tab's badge."""
        beta = make_substance("beta-Ketone")
        alpha = make_substance("Alpha-Ketone")
        gamma = make_substance("Gamma-Ketone", name_de="Ceta-Keton")
        make_vessel(self.kl, substance=beta, unit="mg", amount="10")
        make_vessel(self.kl, substance=beta, unit="mg", amount="20")
        make_vessel(self.kl, substance=alpha, unit="mg", amount="30")
        make_vessel(self.kl, substance=gamma, unit="mg", amount="40")

        root = self.listing()
        self.assertEqual(root.find("main").find("h1").text(),
                         "Zwischenprodukte")
        self.assertEqual(root.find_all(cls="lab-heading"), [])
        counts = band_part(root, "summary").find(id="category-count")
        self.assertRegex(counts.text(), r"\b3\s+Substanzen\b")
        self.assertRegex(counts.text(), r"\b4\s+Gefäße\b")
        self.assertEqual(band_tabs(root)[0][:3],
                         ("Zwischenprodukte", INTERMEDIATES, 3))
        keys = [str(alpha.pk), str(beta.pk), str(gamma.pk)]
        self.assertEqual(list(row_map(root)), keys)

        filtered = self.listing("?q=beta")
        fcounts = band_part(filtered, "summary").find(id="category-count")
        self.assertRegex(fcounts.text(), r"\b1\s+Substanz\b")
        self.assertRegex(fcounts.text(), r"\b2\s+Gefäße\b")
        self.assertEqual(band_tabs(filtered)[0][:3],
                         ("Zwischenprodukte", INTERMEDIATES, 3))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = self.listing()
        self.assertEqual(en_root.find("main").find("h1").text(),
                         "Intermediates")
        en_counts = band_part(en_root, "summary").find(id="category-count")
        self.assertRegex(en_counts.text(), r"\b3\s+substances\b")
        self.assertRegex(en_counts.text(), r"\b4\s+vessels\b")
        self.assertEqual(list(row_map(en_root)), keys)

    def test_heading_new_batch_link_for_signed_in_user_only(self) -> None:
        """Requirement: Lists by substance ("A signed-in user sees a link
        `Neue Charge` (`New batch`) to `/inventory/batches/new/` on the
        intermediate list")."""
        make_vessel(self.kl, substance=make_substance("S1"))
        self.assertIsNone(self.listing().find("a", href=NEW_BATCH))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_BATCH)
        self.assertEqual([a.text() for a in links], ["Neue Charge"])
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        links = self.listing().find_all("a", href=NEW_BATCH)
        self.assertEqual([a.text() for a in links], ["New batch"])

    def test_substance_cell_classes_and_bought_mark(self) -> None:
        """Requirement: Lists by substance ("linking to its page, followed on
        the intermediate list by its chemical classes, by label, ... and the
        mark `+gekauft` (`+bought`) on the intermediate list ... when the
        substance has an open vessel of the other of the two categories,
        whatever the filters")."""
        ketones = make_class("Ketones", label_de="Ketone")
        acids = make_class("Acids", label_de="Carbonsäuren")
        sub = make_substance("Sub 1", classes=[ketones, acids])
        make_vessel(self.kl, substance=sub, flask=True)
        bought = make_vessel(self.kl, substance=sub, source="bought",
                             amount="10")

        row = row_map(self.listing("?flask=1"))[str(sub.pk)]
        cell = row["Substanz"]
        self.assertEqual([a.get("href") for a in cell.find_all("a")],
                         [f"/registry/substances/{sub.pk}/"])
        text = cell.text()
        self.assertIn("Carbonsäuren", text)
        self.assertIn("Ketone", text)
        self.assertLess(text.index("Carbonsäuren"), text.index("Ketone"))
        self.assertIn("+gekauft", text)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_text = row_map(self.listing("?flask=1"))[str(sub.pk)][
            "Substance"].text()
        self.assertIn("Acids", en_text)
        self.assertIn("Ketones", en_text)
        self.assertLess(en_text.index("Acids"), en_text.index("Ketones"))
        self.assertIn("+bought", en_text)

        Vessel.objects.filter(pk=bought.pk).update(amount=0)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        self.assertNotIn(
            "+gekauft", row_map(self.listing())[str(sub.pk)][
                "Substanz"].text())

    def test_amount_cell_units_order(self) -> None:
        """Requirement: Lists by substance ("`Menge` (`Amount`): the amount
        in its vessels summed per unit, the units in the order `mg`, `g`,
        `µmol`, `mmol`")."""
        sub = make_substance("Multi unit")
        make_vessel(self.kl, substance=sub, unit="mmol", amount="2")
        make_vessel(self.kl, substance=sub, unit="g", amount="1.5")
        make_vessel(self.kl, substance=sub, unit="mg", amount="7.4085")
        make_vessel(self.kl, substance=sub, unit="umol", amount="10")
        make_vessel(self.kl, substance=sub, unit="g", amount="0.5")

        text = row_map(self.listing())[str(sub.pk)]["Menge"].text()
        for num_str, unit in (("7,409", "mg"), ("2", "g"),
                              ("10", "µmol"), ("2", "mmol")):
            self.assertTrue(has_amount(text, num_str, unit), text)
        places = [text.index(u) for u in ("mg", "g", "µmol", "mmol")]
        self.assertEqual(places, sorted(places), text)

    def test_vessels_cell_flask_count(self) -> None:
        """Requirement: Lists by substance ("`Gefäße` (`Vessels`): their
        number, followed on the intermediate list by `<n> Kolben` (`<n> in
        flask`) when flasks are among them")."""
        both = make_substance("Both")
        make_vessel(self.kl, substance=both, flask=True)
        make_vessel(self.kl, substance=both, location="Shelf")
        stored_only = make_substance("Stored only")
        make_vessel(self.kl, substance=stored_only, location="Shelf")

        rows = row_map(self.listing())
        self.assertIn("2", rows[str(both.pk)]["Gefäße"].text())
        self.assertIn("1 Kolben", rows[str(both.pk)]["Gefäße"].text())
        self.assertEqual(rows[str(stored_only.pk)]["Gefäße"].text(), "1")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_rows = row_map(self.listing())
        self.assertIn("1 in flask", en_rows[str(both.pk)]["Vessels"].text())

    def test_locations_cell_order_not_recorded_and_flask(self) -> None:
        """Requirement: Lists by substance (`Ort`: natural order, `+<n>`,
        `nicht hinterlegt` last, `im Kolben` alone when all are flasks, a
        flask's own location is not shown)."""
        shelf2 = make_place("Shelf 2", label_de="Regal 2")
        shelf10 = make_place("Shelf 10", label_de="Regal 10")
        secret = make_place("Secret", label_de="Geheim")
        shared = make_substance("A Shared")
        make_vessel(self.kl, substance=shared, location=shelf2)
        make_vessel(self.kl, substance=shared, location=shelf2)

        multi = make_substance("B Multi")
        make_vessel(self.kl, substance=multi, location=shelf10)
        make_vessel(self.kl, substance=multi, location=shelf2)
        make_vessel(self.kl, substance=multi, location=None)

        none_loc = make_substance("C None")
        make_vessel(self.kl, substance=none_loc, location=None)

        flask_loc = make_substance("D Flask")
        make_vessel(self.kl, substance=flask_loc, flask=True,
                    location=secret)

        rows = row_map(self.listing())
        self.assertEqual(rows[str(shared.pk)]["Ort"].text(), "Regal 2")
        self.assertEqual(rows[str(multi.pk)]["Ort"].text(), "Regal 2 +2")
        self.assertEqual(rows[str(none_loc.pk)]["Ort"].text(),
                         "nicht hinterlegt")
        self.assertEqual(rows[str(flask_loc.pk)]["Ort"].text(), "im Kolben")
        self.assertNotIn("Geheim", rows[str(flask_loc.pk)]["Ort"].text())

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_rows = row_map(self.listing())
        self.assertEqual(en_rows[str(none_loc.pk)]["Location"].text(),
                         "not recorded")
        self.assertEqual(en_rows[str(flask_loc.pk)]["Location"].text(),
                         "in flask")

    def test_source_cell_order_value_order_and_no_order(self) -> None:
        """Requirement: Lists by substance ("`Herkunft` (`Source`): the
        numbers of the orders whose steps made the batches, linking to the
        orders' pages, in the order of the orders' numbers by value, at
        most two followed by `+<n>`, then `ohne Auftrag` (`no order`) when
        a batch was made by no step, alone when none was")."""
        sub_many = make_substance("A Many")
        t1000 = make_order(self.kl, sub_many, stages=1, started=past(1),
                           number="P-1000")
        t21 = make_order(self.kl, sub_many, stages=1, started=past(1),
                         number="P-021")
        t8 = make_order(self.kl, sub_many, stages=1, started=past(1),
                        number="P-008")
        for order in (t1000, t21, t8):
            make_vessel(self.kl, substance=sub_many,
                        run=run_of(order.stages.get()))
        make_vessel(self.kl, substance=sub_many)

        sub_none = make_substance("B None")
        make_vessel(self.kl, substance=sub_none)

        rows = row_map(self.listing())
        cell = rows[str(sub_many.pk)]["Herkunft"]
        links = cell.find_all("a")
        self.assertEqual([(a.text(), a.get("href")) for a in links], [
            ("P-008", "/orders/P-008/"),
            ("P-021", "/orders/P-021/"),
        ])
        self.assertNotIn("P-1000", cell.text())
        self.assertIn("+1", cell.text())
        self.assertIn("ohne Auftrag", cell.text())
        self.assertEqual(rows[str(sub_none.pk)]["Herkunft"].text(),
                         "ohne Auftrag")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_rows = row_map(self.listing())
        self.assertIn("no order", en_rows[str(sub_many.pk)]["Source"].text())
        self.assertEqual(en_rows[str(sub_none.pk)]["Source"].text(),
                         "no order")

    def test_ages(self) -> None:
        """Scenario: Ages."""
        s1 = make_substance("A Young")
        make_vessel(self.kl, substance=s1, date=date(2026, 11, 20))
        make_vessel(self.kl, substance=s1, date=date(2026, 4, 6))
        s2 = make_substance("B Older")
        make_vessel(self.kl, substance=s2, date=date(2025, 5, 1))
        s3 = make_substance("C Year")
        make_vessel(self.kl, substance=s3, date=date(2025, 11, 24))

        with frozen(berlin(2026, 11, 24, 9)):
            rows = row_map(self.listing())
            self.assertEqual(rows[str(s1.pk)]["Alter"].text(),
                             "4 Tage – 7 Mon.")
            self.assertIsNone(rows[str(s1.pk)]["Alter"].find(
                "span", "age-old"))

            for sub, label in ((s2, "1 J 6 Mon."), (s3, "1 J")):
                span = rows[str(sub.pk)]["Alter"].find("span", "age-old")
                self.assertIsNotNone(span, sub.name)
                self.assertEqual(span.text(), label)

            old_rows = row_map(self.listing("?old=1"))
            self.assertEqual(list(old_rows), [str(s2.pk), str(s3.pk)])

    def test_month_ends(self) -> None:
        """Scenario: Month ends."""
        sub = make_substance("Month end")
        sid = str(sub.pk)
        make_vessel(self.kl, substance=sub, date=date(2026, 1, 31))

        with frozen(berlin(2026, 2, 28, 9)):
            self.assertEqual(
                row_map(self.listing())[sid]["Alter"].text(),
                "1 Mon.")
        with frozen(berlin(2026, 2, 27, 9)):
            self.assertEqual(
                row_map(self.listing())[sid]["Alter"].text(),
                "27 Tage")

    def test_age_cell_same_label_and_undated(self) -> None:
        """Requirement: Lists by substance ("joined by ` – `, or one when the
        two read alike, `–` when no batch has a date")."""
        alike = make_substance("A Alike")
        make_vessel(self.kl, substance=alike, date=date(2026, 10, 1))
        make_vessel(self.kl, substance=alike, date=date(2026, 10, 2))
        undated = make_substance("B Undated")
        make_vessel(self.kl, substance=undated)

        with frozen(berlin(2026, 11, 24, 9)):
            rows = row_map(self.listing())
            self.assertEqual(rows[str(alike.pk)]["Alter"].text(), "1 Mon.")
            self.assertEqual(rows[str(undated.pk)]["Alter"].text(), "–")

    def test_filters_and_kept_values_on_intermediate_list(self) -> None:
        """Requirement: Lists by substance (`q` incl. order number, `location`
        never admitting flasks, `flask=1`, `old=1`, values kept)."""
        sub = make_substance(
            "Acetophenone", name_de="Acetophenon",
            short_name="AP", cas="98-86-2")
        sid = str(sub.pk)
        t8 = make_order(self.kl, sub, stages=1, started=past(1),
                        number="P-008")
        t21 = make_order(self.kl, sub, stages=1, started=past(1),
                         number="P-021")
        shelf1 = make_place("Shelf 1", label_de="Regal 1")
        make_vessel(
            self.kl, substance=sub, number="KL0412", unit="g", amount="2",
            run=run_of(t8.stages.get()), location=shelf1,
            date=date(2025, 1, 1))
        make_vessel(
            self.kl, substance=sub, number="KL0413", unit="g", amount="3",
            run=run_of(t21.stages.get()), flask=True, location=shelf1,
            date=date(2026, 10, 1))

        for q, want in (
                ("acetophenone", "5"),
                ("acetophenon", "5"),
                ("AP", "5"),
                ("98-86", "5"),
                ("kl0412", "2"),
                ("p-008", "2"),
        ):
            with self.subTest(q=q):
                rows = row_map(self.listing(f"?q={quote(q)}"))
                self.assertEqual(list(rows), [sid])
                self.assertTrue(
                    has_amount(rows[sid]["Menge"].text(), want, "g"))

        loc_rows = row_map(self.listing(f"?location={shelf1.pk}"))
        self.assertTrue(
            has_amount(loc_rows[sid]["Menge"].text(), "2", "g"))
        self.assertNotIn("Kolben", loc_rows[sid]["Gefäße"].text())

        flask_rows = row_map(self.listing("?flask=1"))
        self.assertTrue(
            has_amount(flask_rows[sid]["Menge"].text(), "3", "g"))

        kept = self.listing(
            f"?q=p-008&location={shelf1.pk}&flask=1&old=1")
        self.assertEqual(field_value(kept, "q"), "p-008")
        self.assertEqual(field_value(kept, "location"), str(shelf1.pk))
        self.assertEqual(field_value(kept, "flask"), "on")
        self.assertEqual(field_value(kept, "old"), "on")

    def test_classes_below_a_class(self) -> None:
        """Scenario: Classes below a class."""
        ketones = make_class("Ketones", label_de="Ketone")
        aryl = make_class("Aryl ketones", parent=ketones,
                          label_de="Arylketone")
        sub = make_substance("Acetophenone", classes=[aryl])
        make_vessel(self.kl, substance=sub)

        self.assertEqual(
            list(row_map(self.listing(f"?class={ketones.pk}"))),
            [str(sub.pk)])
        for bad_val in ("nothing", "999999"):
            self.assertEqual(
                list(row_map(self.listing(f"?class={bad_val}"))), [])

    def test_class_hierarchy_depth_and_offered_terms_order(self) -> None:
        """Requirement: Lists by substance ("substances filed under the
        chemical class of that ID or under a class filed below it, at any
        depth" and "each term of the chemical classes ... in the order of the
        vocabulary's page")."""
        top = make_class("Carbonyl compounds",
                         label_de="Carbonylverbindungen")
        acids = make_class("Carboxylic acids", parent=top,
                           label_de="Carbonsäuren")
        ketones = make_class("Ketones", parent=top,
                             label_de="Ketone")
        aryl = make_class("Aryl ketones", parent=ketones,
                          label_de="Arylketone")
        sub = make_substance("Acetophenone", classes=[aryl])
        make_vessel(self.kl, substance=sub)

        self.assertEqual(
            list(row_map(self.listing(f"?class={top.pk}"))),
            [str(sub.pk)])
        self.assertEqual(
            list(row_map(self.listing(f"?class={acids.pk}"))), [])

        root = self.listing(f"?class={ketones.pk}")
        self.assertEqual(field_value(root, "class"), str(ketones.pk))
        values = [o.get("value") for o in
                  root.find("select", name="class").find_all("option")
                  if o.get("value")]
        self.assertEqual(values, [
            str(top.pk), str(acids.pk), str(ketones.pk), str(aryl.pk)])

    def test_offered_locations_and_value_in_force(self) -> None:
        """Requirement: Lists by substance ("The page offers each location of
        the category's open stored vessels ...; the value in force is offered
        even when no vessel has it any more.")."""
        sub = make_substance("Sub")
        cupboard_a = make_place("Cupboard A", label_de="Schrank A")
        make_vessel(self.kl, substance=sub, location=cupboard_a)
        make_vessel(self.kl, substance=sub, location="Spent", amount="0")
        make_vessel(self.kl, substance=sub, flask=True, location="Flask place")
        make_vessel(self.kl, substance=sub, source="bought",
                    location="Bought shelf")
        self.item("CH-0012")
        make_vessel(self.kl, article="CH-0012", location="End store")

        for bad_val in ("gone", "999999"):
            root = self.listing(f"?location={bad_val}")
            offered = [o.get("value") for o in
                       root.find("select", name="location").find_all("option")
                       if o.get("value")]
            self.assertEqual(offered, [str(cupboard_a.pk), bad_val])
            self.assertEqual(field_value(root, "location"), bad_val)


class CommercialListTests(InventoryCase):

    def listing(self, query: str = "", view: str | None = None) -> Element:
        if view is None:
            self.client.cookies.pop(CHEMICAL_COOKIE, None)
        else:
            self.client.cookies[CHEMICAL_COOKIE] = view
        response = self.client.get(CHEMICALS + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_commercial_chemicals_by_substance(self) -> None:
        """Scenario: Commercial chemicals by substance."""
        sub = make_substance("Benzaldehyde")
        sid = str(sub.pk)
        b1 = make_batch(self.kl, substance=sub, source="bought",
                        supplier=make_supplier("Sigma-Aldrich"),
                        supplier_batch="S-1")
        v1 = make_vessel(
            self.kl, b1, unit="g", amount="41",
            location=make_place("Fridge 1", label_de="Kühlschrank 1"))
        opened(v1, date(2026, 3, 5))
        b2 = make_batch(self.kl, substance=sub, source="bought",
                        supplier=make_supplier("TCI"),
                        supplier_batch="T-1")
        make_vessel(
            self.kl, b2, unit="g", amount="100",
            location=make_place("Fridge 2", label_de="Kühlschrank 2"))

        rows = row_map(self.listing())
        self.assertEqual(list(rows), [sid])
        row = rows[sid]
        self.assertTrue(has_amount(row["Menge"].text(), "141", "g"),
                        row["Menge"].text())
        vessels_text = row["Gefäße"].text()
        self.assertTrue(has_number(vessels_text, "2"), vessels_text)
        self.assertIn("(1 versiegelt)", vessels_text)
        self.assertEqual(row["Ort"].text(), "Kühlschrank 1 +1")
        self.assertEqual(row["Lieferanten"].text(), "Sigma-Aldrich +1")
        self.assertEqual(row["Angebrochen"].text(), "05.03.2026")

    def test_the_substance_and_the_amount_are_strong(self) -> None:
        sub = make_substance("Benzaldehyde", name_de="Benzaldehyd")
        make_vessel(self.kl, substance=sub, unit="g", amount="5",
                    source="bought",
                    supplier=make_supplier("Sigma-Aldrich"))
        root = self.listing()
        self.assertEqual(strong_columns(root),
                         (["Substanz", "Menge"], ["Substanz", "Menge"]))
        cell = row_map(root)[str(sub.pk)]["Substanz"]
        self.assertIn("Benzaldehyd", " ".join(
            (cell.get("title") or "").split()))

    def test_filters_narrow_the_sums(self) -> None:
        """Scenario: Filters narrow the sums."""
        sub = make_substance("Benzaldehyde")
        sid = str(sub.pk)
        b1 = make_batch(self.kl, substance=sub, source="bought",
                        supplier=make_supplier("Sigma-Aldrich"),
                        supplier_batch="S-1")
        v1 = make_vessel(
            self.kl, b1, unit="g", amount="41",
            location=make_place("Fridge 1", label_de="Kühlschrank 1"))
        opened(v1, date(2026, 3, 5))
        tci = make_supplier("TCI")
        b2 = make_batch(self.kl, substance=sub, source="bought",
                        supplier=tci, supplier_batch="T-1")
        v2 = make_vessel(
            self.kl, b2, unit="g", amount="100",
            location=make_place("Fridge 2", label_de="Kühlschrank 2"))

        for query in (f"?supplier={tci.pk}", "?sealed=1"):
            with self.subTest(query=query):
                root = self.listing(query, view="details")
                rows = row_map(root)
                self.assertEqual(list(rows), [sid])
                row = rows[sid]
                self.assertTrue(has_amount(row["Menge"].text(), "100", "g"))
                self.assertEqual(row["Gefäße"].text(), "1 (1 versiegelt)")
                self.assertEqual(row["Ort"].text(), "Kühlschrank 2")
                self.assertEqual(row["Lieferanten"].text(), "TCI")
                self.assertEqual(row["Angebrochen"].text(), "versiegelt")

                _, detail_rows = detail_table(pane_of(root))
                self.assertEqual(
                    [r["Gefäß"].text() for r in detail_rows], [f"#{v2.pk}"])

    def test_locations_not_recorded(self) -> None:
        """Scenario: Locations not recorded."""
        sub_bought = make_substance("Sub Bought")
        make_vessel(self.kl, substance=sub_bought, source="bought",
                    location=make_place("Shelf 10", label_de="Regal 10"),
                    supplier_batch="B-1")
        v_missing = make_vessel(
            self.kl, substance=sub_bought, source="bought", location=None,
            supplier_batch="B-2")

        sub_flask = make_substance("Sub Flask")
        make_vessel(self.kl, substance=sub_flask, flask=True)

        chem_root = self.listing(view="details")
        chem_rows = row_map(chem_root)
        self.assertEqual(chem_rows[str(sub_bought.pk)]["Ort"].text(),
                         "Regal 10 +1")
        _, d_rows = detail_table(pane_of(chem_root))
        by_id = {r["Gefäß"].text(): r for r in d_rows}
        self.assertEqual(
            by_id[f"#{v_missing.pk}"]["Ort"].text(), "nicht hinterlegt")

        int_rows = row_map(page(self.client.get(INTERMEDIATES)))
        self.assertEqual(int_rows[str(sub_flask.pk)]["Ort"].text(),
                         "im Kolben")

    def test_heading_counts_and_substance_order(self) -> None:
        """Requirement: Lists by substance ("`Handelschemikalien`
        (`Commercial chemicals`), ... and ordered by the substance's name
        regardless of case"), with the numbers of substances and of vessels
        listed in the menu band's summary and the tab's badge."""
        b = make_substance("beta")
        a = make_substance("Alpha")
        make_vessel(self.kl, substance=b, source="bought")
        make_vessel(self.kl, substance=b, source="bought")
        make_vessel(self.kl, substance=a, source="bought")

        root = self.listing()
        self.assertEqual(root.find("main").find("h1").text(),
                         "Handelschemikalien")
        self.assertEqual(root.find_all(cls="lab-heading"), [])
        counts = band_part(root, "summary").find(id="category-count")
        self.assertRegex(counts.text(), r"\b2\s+Substanzen\b")
        self.assertRegex(counts.text(), r"\b3\s+Gefäße\b")
        self.assertEqual(band_tabs(root)[1][:3],
                         ("Handelschemikalien", CHEMICALS, 2))
        self.assertEqual(list(row_map(root)), [str(a.pk), str(b.pk)])
        narrowed = self.listing("?q=beta")
        self.assertEqual(band_tabs(narrowed)[1][:3],
                         ("Handelschemikalien", CHEMICALS, 2))
        self.assertRegex(band_part(narrowed, "summary").text(),
                         r"\b1\s+Substanz\b")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = self.listing()
        self.assertEqual(en_root.find("main").find("h1").text(),
                         "Commercial chemicals")
        en_counts = band_part(en_root, "summary").find(id="category-count")
        self.assertRegex(en_counts.text(), r"\b2\s+substances\b")
        self.assertRegex(en_counts.text(), r"\b3\s+vessels\b")

    def test_heading_goods_receipt_link_for_signed_in_user_only(self) -> None:
        """Requirement: Lists by substance ("`Wareneingang` (`Goods receipt`)
        to `/inventory/batches/new/?source=bought` on the commercial
        chemical list")."""
        make_vessel(self.kl, substance=make_substance("S1"),
                    source="bought")
        href = f"{NEW_BATCH}?source=bought"
        self.assertIsNone(self.listing().find("a", href=href))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=href)
        self.assertEqual([a.text() for a in links], ["Wareneingang"])
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        links = self.listing().find_all("a", href=href)
        self.assertEqual([a.text() for a in links], ["Goods receipt"])

    def test_substance_cell_short_name_cas_and_made_mark(self) -> None:
        """Requirement: Lists by substance ("followed on the commercial
        chemical list by its short name and CAS number where it has them;
        and the mark ... `+hergestellt` (`+made`) on the commercial chemical
        list, when the substance has an open vessel of the other of the two
        categories, whatever the filters")."""
        sub = make_substance(
            "Benzaldehyde", short_name="BZA", cas="100-52-7")
        sid = str(sub.pk)
        make_vessel(self.kl, substance=sub, source="bought")
        made = make_vessel(self.kl, substance=sub, source="made", amount="5")

        row = row_map(self.listing("?sealed=1"))[sid]
        cell = row["Substanz"]
        self.assertEqual([a.get("href") for a in cell.find_all("a")],
                         [f"/registry/substances/{sub.pk}/"])
        text = cell.text()
        self.assertIn("BZA", text)
        self.assertIn("100-52-7", text)
        self.assertIn("+hergestellt", text)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertIn(
            "+made",
            row_map(self.listing("?sealed=1"))[sid]["Substance"]
            .text())

        Vessel.objects.filter(pk=made.pk).update(amount=0)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        self.assertNotIn(
            "+hergestellt",
            row_map(self.listing())[sid]["Substanz"].text())

    def test_vessels_group_suppliers_and_opened_cells(self) -> None:
        """Requirement: Lists by substance (`Gruppe`, `Gefäße` sealed count,
        `Lieferanten` with `unbekannt` and `+<n>`, `Angebrochen` earliest or
        `versiegelt`)."""
        reagents = make_group("Reagents", label_de="Reagenzien")
        s1 = make_substance("A Mixed", group=reagents)
        v_late = make_vessel(self.kl, substance=s1, source="bought",
                             supplier=make_supplier("TCI"))
        opened(v_late, date(2026, 5, 10))
        v_early = make_vessel(self.kl, substance=s1, source="bought",
                              supplier=make_supplier("Alfa"))
        opened(v_early, date(2026, 2, 1))
        make_vessel(self.kl, substance=s1, source="bought", supplier="")

        s2 = make_substance("B Sealed", group=reagents)
        make_vessel(self.kl, substance=s2, source="bought", supplier="")

        rows = row_map(self.listing())
        r1 = rows[str(s1.pk)]
        self.assertEqual(r1["Gruppe"].text(), "Reagenzien")
        self.assertEqual(r1["Gefäße"].text(), "3 (1 versiegelt)")
        self.assertEqual(r1["Lieferanten"].text(), "Alfa +2")
        self.assertEqual(r1["Angebrochen"].text(), "01.02.2026")

        r2 = rows[str(s2.pk)]
        self.assertEqual(r2["Gefäße"].text(), "1 (1 versiegelt)")
        self.assertEqual(r2["Lieferanten"].text(), "unbekannt")
        self.assertEqual(r2["Angebrochen"].text(), "versiegelt")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_rows = row_map(self.listing())
        self.assertEqual(en_rows[str(s1.pk)]["Group"].text(), "Reagents")
        self.assertEqual(en_rows[str(s1.pk)]["Vessels"].text(), "3 (1 sealed)")
        self.assertEqual(en_rows[str(s2.pk)]["Suppliers"].text(), "unknown")
        self.assertEqual(en_rows[str(s2.pk)]["Opened"].text(), "sealed")

    def test_filters_and_offered_values_on_commercial_list(self) -> None:
        """Requirement: Lists by substance (`q`, `location`, `group` tree and
        unknown value, `supplier`, `sealed=1`, offered locations, suppliers,
        groups, kept values)."""
        purchased = make_group("Purchased", label_de="Zugekauft")
        solvents = make_group("Solvents", parent=purchased,
                              label_de="Lösungsmittel")
        reagents = make_group("Reagents", parent=purchased,
                              label_de="Reagenzien")
        sub = make_substance(
            "Acetone", name_de="Aceton", short_name="AC",
            cas="67-64-1", group=solvents)
        sid = str(sub.pk)
        merck = make_supplier("Merck")
        tci = make_supplier("TCI")
        hood1 = make_place("Hood 1", label_de="Abzug 1")
        hood2 = make_place("Hood 2", label_de="Abzug 2")
        make_vessel(self.kl, substance=sub, source="bought",
                    supplier=merck,
                    supplier_batch="MK-11",
                    location=hood1,
                    amount="10")
        v_opened = make_vessel(
            self.kl, substance=sub, source="bought",
            supplier=tci,
            supplier_batch="TC-22",
            location=hood2,
            amount="20")
        opened(v_opened, date(2026, 4, 1))
        make_vessel(self.kl, substance=sub, source="bought",
                    supplier=make_supplier("Verbraucht"),
                    location="Empty", amount="0")
        alt = make_supplier("Alt")
        make_vessel(self.kl, substance=sub, source="made",
                    location="Temp", amount="5")

        for q, want in (
                ("acetone", "30"),
                ("aceton", "30"),
                ("AC", "30"),
                ("67-64", "30"),
                ("mk-11", "10"),
                ("merck", "10"),
        ):
            with self.subTest(q=q):
                rows = row_map(self.listing(f"?q={quote(q)}"))
                self.assertEqual(list(rows), [sid])
                self.assertTrue(
                    has_amount(rows[sid]["Menge"].text(), want, "mg"))

        self.assertEqual(
            list(row_map(self.listing(f"?group={purchased.pk}"))), [sid])
        self.assertEqual(
            list(row_map(self.listing(f"?group={reagents.pk}"))), [])
        for bad_val in ("nothing", "999999"):
            self.assertEqual(
                list(row_map(self.listing(f"?group={bad_val}"))), [])

        self.assertTrue(has_amount(
            row_map(self.listing(f"?location={hood2.pk}"))[sid]
            ["Menge"].text(), "20", "mg"))

        root = self.listing(
            f"?q=ac&location=gone&group={solvents.pk}"
            f"&supplier={alt.pk}&sealed=1")
        self.assertEqual(field_value(root, "q"), "ac")
        self.assertEqual(field_value(root, "location"), "gone")
        self.assertEqual(field_value(root, "group"), str(solvents.pk))
        self.assertEqual(field_value(root, "supplier"), str(alt.pk))
        self.assertEqual(field_value(root, "sealed"), "on")

        locs = [o.get("value") for o in
                root.find("select", name="location").find_all("option")
                if o.get("value")]
        # No vessel passes the other filters: only the value in force.
        self.assertEqual(locs, ["gone"])
        all_locs = [o.get("value") for o in
                    self.listing("").find("select", name="location")
                    .find_all("option") if o.get("value")]
        self.assertEqual(all_locs, [str(hood1.pk), str(hood2.pk)])

        sups = [(o.get("value"), o.text()) for o in
                root.find("select", name="supplier").find_all("option")
                if o.get("value")]
        self.assertEqual(sups, [(str(alt.pk), "Alt"), (str(merck.pk), "Merck"),
                                (str(tci.pk), "TCI")])

        groups = [o.get("value") for o in
                  root.find("select", name="group").find_all("option")
                  if o.get("value")]
        self.assertEqual(
            groups, [str(purchased.pk), str(solvents.pk), str(reagents.pk)])


class CategoryViewAndDetailsTests(InventoryCase):

    def test_view_cookies_and_selected_key(self) -> None:
        """Requirement: Lists by substance ("The list shows its substances in
        the views `Tabelle` and `Details`, remembered in the cookies
        `intermediate-list-view` and `chemical-list-view`, with one substance
        selected by `selected=<id>`, as the item list does with its
        items.")."""
        alpha = make_substance("Alpha")
        beta = make_substance("Beta")
        alpha_id, beta_id = str(alpha.pk), str(beta.pk)
        make_vessel(self.kl, substance=alpha, source="made")
        make_vessel(self.kl, substance=beta, source="made")
        make_vessel(self.kl, substance=alpha, source="bought")
        make_vessel(self.kl, substance=beta, source="bought")

        for path, cookie in ((INTERMEDIATES, INTERMEDIATE_COOKIE),
                             (CHEMICALS, CHEMICAL_COOKIE)):
            for val, want in ((None, "table"), ("table", "table"),
                              ("details", "details"), ("other", "table"),
                              ("", "table")):
                with self.subTest(path=path, cookie=val):
                    if val is None:
                        self.client.cookies.pop(cookie, None)
                    else:
                        self.client.cookies[cookie] = val
                    root = page(self.client.get(path))
                    layout = must_outer_split(root)
                    self.assertEqual(layout.get("data-view"), want)
                    radios = {r.get("id"): r for r in root.find_all(
                        "input", type="radio", name="view")}
                    self.assertEqual(
                        [n for n, r in radios.items()
                         if "checked" in r.attrs], [f"view-{want}"])
                    for r in radios.values():
                        self.assertIsNone(r.closest("form"))
                        self.assertIsNone(r.get("form"))

            for view in VIEWS:
                if view is None:
                    self.client.cookies.pop(cookie, None)
                else:
                    self.client.cookies[cookie] = view
                for query, want_id in (
                        ("", alpha_id),
                        (f"?selected={beta_id}", beta_id),
                        ("?selected=unknown", alpha_id),
                        (f"?q=beta&selected={alpha_id}", beta_id)):
                    with self.subTest(path=path, view=view, query=query):
                        root = page(self.client.get(path + query))
                        self.assertEqual(outer_marked(root), [want_id])
                        pane = pane_of(root)
                        self.assertEqual(pane.get("data-item"), want_id)
                        self.assertEqual(
                            field_value(root, "selected"), want_id)

                empty_root = page(self.client.get(
                    f"{path}?q=no-such&selected={alpha_id}"))
                self.assertEqual(outer_marked(empty_root), [])
                self.assertIsNone(pane_of(empty_root).get("data-item"))
                self.assertIsNone(field_value(empty_root, "selected"))

    def test_containers_of_the_selected_substance(self) -> None:
        """Scenario: Containers of the selected substance."""
        sub = make_substance("Acetophenone")
        sid = str(sub.pk)
        t21 = make_order(self.kl, sub, stages=1, started=past(1),
                         number="P-021")
        t8 = make_order(self.kl, sub, stages=1, started=past(1),
                        number="P-008")
        b21 = make_batch(self.kl, substance=sub, number="B-21",
                         run=run_of(t21.stages.get()))
        b8 = make_batch(self.kl, substance=sub, number="B-8",
                        run=run_of(t8.stages.get()))
        flask = make_vessel(self.kl, b21, unit="g", amount="1", flask=True)
        chem3 = make_place("Chemical cupboard 3",
                           label_de="Chemikalienschrank 3")
        make_vessel(self.kl, b21, unit="g", amount="1.5",
                    location=chem3)
        make_vessel(self.kl, b8, unit="g", amount="12",
                    location=chem3)

        self.client.force_login(self.kl)
        self.client.cookies[INTERMEDIATE_COOKIE] = "details"
        root = page(self.client.get(f"{INTERMEDIATES}?selected={sid}"))
        pane = pane_of(root)
        self.assertEqual(pane.get("data-item"), sid)
        header, rows = detail_table(pane)
        self.assertEqual(header, DETAIL_COLS_INT_DE)
        self.assertEqual(len(rows), 3)
        by_id = {r["Gefäß"].text(): r for r in rows}
        flask_row = by_id[f"#{flask.pk}"]
        self.assertEqual(flask_row["Ort"].text(), "Kolben")
        self.assertIn("P-021", flask_row["Herkunft"].text())

        # The first vessel of the table is the selected lot, and its
        # details, not its row, offer the actions.
        self.assertEqual(lot_marked(root), [lot_ids(root)[0]])
        self.assertEqual(lot_pane(root).get("data-item"), lot_ids(root)[0])
        for row in lot_rows(root):
            self.assertEqual(
                [a for a in row.find_all("a") if "data-dialog" in a.attrs],
                [])
        actions = {a.text(): a for a in lot_pane(root).find_all("a")
                   if a.text() in VESSEL_ACTIONS}
        self.assertEqual(set(actions), set(VESSEL_ACTIONS))
        for link in actions.values():
            self.assertIn("data-dialog", link.attrs)

        new_batch = pane.find(
            "a", href=f"{NEW_BATCH}?substance={sid}&fixed=1")
        self.assertIsNotNone(new_batch)
        self.assertEqual(new_batch.text(), "Neue Charge")

    def test_one_bottle_with_its_movements(self) -> None:
        """Scenario: One bottle with its movements."""
        sub = make_substance("Benzaldehyde")
        vessel = make_vessel(self.kl, substance=sub, source="bought",
                             unit="g", amount="100", supplier="Sigma",
                             supplier_batch="B-1")
        order = make_order(self.kl, sub, stages=1, started=past(1))
        step = order.stages.get()
        withdraw(self.kl, vessel, run=run_of(step), amount=Decimal("10"),
                 date=date(2026, 10, 1))
        withdraw(self.kl, vessel, run=run_of(step), amount=Decimal("15"),
                 date=date(2026, 10, 2))

        self.client.cookies[CHEMICAL_COOKIE] = "details"
        root = page(self.client.get(
            f"{CHEMICALS}?selected={sub.pk}"))
        self.assertEqual(lot_ids(root), [str(vessel.pk)])
        self.assertEqual(lot_marked(root), [str(vessel.pk)])
        details = lot_pane(root)
        self.assertEqual(details.get("data-item"), str(vessel.pk))
        text = details.text()
        self.assertIn("Anfangsmenge", text)
        self.assertIn("Entnahme", text)
        moves = details.find(id="lot-detail-movements").text()
        self.assertLess(moves.index("02.10.2026"),
                        moves.index("01.10.2026"))
        self.assertIsNotNone(details.find("a", href=vessel_url(vessel)))
        self.assertIsNone(root.find(id="category-detail-movements"))
        self.assertEqual(root.find_all(cls="split-movements-head"), [])

    def test_details_fragment_behavior_and_filter_propagation(self) -> None:
        """Requirement: Lists by substance (details endpoint HTMX fragment,
        Vary on HX-Request, redirect without HTMX, 404 without open vessel of
        category, `Keine Gefäße` when filters hide all, `hx-get` carries
        filters)."""
        sub = make_substance("Acetophenone")
        sid = str(sub.pk)
        shelf1 = make_place("Shelf 1", label_de="Regal 1")
        v = make_vessel(self.kl, substance=sub, source="made",
                        location=shelf1)
        bought = make_substance("Bought only")
        make_vessel(self.kl, substance=bought, source="bought",
                    location=shelf1)
        used = make_substance("Used only")
        make_vessel(self.kl, substance=used, source="made", amount="0")
        end_sub = make_substance("(E)-Cinnamic acid")
        make_item(self.kl, "CH-0012", substance=end_sub)
        make_vessel(self.kl, substance=end_sub, source="made")

        list_root = page(self.client.get(
            f"{INTERMEDIATES}?location={shelf1.pk}"))
        row = body_rows(list_root)[0]
        hx_get = row.get("hx-get")
        parts = urlsplit(hx_get)
        self.assertEqual(parts.path, detail_url(INTERMEDIATES, sid))
        self.assertEqual(parse_qs(parts.query), {"location": [str(shelf1.pk)]})

        frag = self.client.get(hx_get, **HTMX)
        self.assertEqual(frag.status_code, 200)
        frag_root = page(frag)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(frag_root.find_all(tag), [], tag)
        self.assertEqual(frag_root.find(id="item-detail").get("data-item"),
                         sid)
        self.assertIn(f"#{v.pk}", frag_root.text())
        self.assertIn("hx-request", vary_of(frag))
        self.assertEqual(lot_ids(frag_root), [str(v.pk)])
        self.assertEqual(lot_pane(frag_root).get("data-item"), str(v.pk))

        plain = self.client.get(detail_url(INTERMEDIATES, sid))
        self.assertIn(plain.status_code, (302, 303))
        target = urlsplit(plain["Location"])
        self.assertEqual(target.path, INTERMEDIATES)
        self.assertEqual(
            parse_qs(target.query), {"selected": [sid]})
        self.assertIn("hx-request", vary_of(plain))

        for missing in ("unknown", "999999", str(bought.pk), str(used.pk),
                        str(end_sub.pk)):
            with self.subTest(missing=missing):
                self.assertEqual(
                    self.client.get(
                        detail_url(INTERMEDIATES, missing),
                        **HTMX).status_code,
                    404)

        hidden = self.client.get(
            detail_url(INTERMEDIATES, sid, "?flask=1"), **HTMX)
        self.assertEqual(hidden.status_code, 200)
        self.assertIn("Keine Gefäße", page(hidden).text())
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        hidden_en = self.client.get(
            detail_url(INTERMEDIATES, sid, "?flask=1"), **HTMX)
        self.assertIn("No vessels", page(hidden_en).text())

    def test_details_table_columns_cells_and_actions(self) -> None:
        """Requirement: Lists by substance (details heading, columns, vessel
        order, origin with order/step/journal, no order with journal, supplier
        and article no., opened on commercial only, signed-in actions)."""
        make_notebook("AE-1", self.kl)
        entry = entry_of("AE-1/9")
        sub = make_substance("Acetophenone")
        sid = str(sub.pk)
        order = make_order(self.kl, sub, stages=2, started=past(1),
                           number="P-007")
        step = order.stages.get(position=2)
        b_old = make_batch(
            self.kl, substance=sub, number="B-OLD", date=date(2026, 1, 5),
            run=run_of(step), journal_entry=entry)
        b_none = make_batch(
            self.kl, substance=sub, number="B-NODATE", date=None,
            journal_entry=entry)
        v_none = make_vessel(self.kl, b_none, location=None, note="ohne Datum")
        v_old = make_vessel(
            self.kl, b_old,
            location=make_place("Shelf 1", label_de="Regal 1"),
            note="alt")

        b_chem = make_batch(
            self.kl, substance=sub, source="bought", supplier="Sigma",
            supplier_article_number="S-999", supplier_batch="SB-1",
            date=date(2026, 2, 1))
        v_chem = make_vessel(
            self.kl, b_chem,
            location=make_place("Cold room", label_de="Kühlraum"),
            note="kühl")

        # Anonymous sees no actions and no heading batch link.
        anon_root = page(self.client.get(INTERMEDIATES))
        anon_int = pane_of(anon_root)
        self.assertIsNone(
            anon_int.find("a", href=f"{NEW_BATCH}?substance={sid}&fixed=1"))
        for action in VESSEL_ACTIONS:
            self.assertNotIn(action, anon_int.text())
        self.assertEqual(
            [a for a in anon_int.find_all("a") if "data-dialog" in a.attrs],
            [])

        self.client.force_login(self.kl)
        int_root = page(self.client.get(INTERMEDIATES))
        int_pane = pane_of(int_root)
        self.assertIsNotNone(int_pane.find(
            "a", href=f"/registry/substances/{sid}/"))
        int_head, int_rows = detail_table(int_pane)
        self.assertEqual(int_head, DETAIL_COLS_INT_DE)
        self.assertEqual(
            [r["Gefäß"].text() for r in int_rows],
            [f"#{v_old.pk}", f"#{v_none.pk}"])

        r_old, r_none = int_rows
        self.assertEqual(
            r_old["Gefäß"].find("a").get("href"), vessel_url(v_old))
        self.assertEqual(
            r_old["Charge"].find("a").get("href"), batch_url(b_old))
        self.assertIn("P-007", r_old["Herkunft"].text())
        self.assertIn("Stufe 2", r_old["Herkunft"].text())
        self.assertIn("Ansatz 1", r_old["Herkunft"].text())
        self.assertIn("AE-1/9", r_old["Herkunft"].text())
        self.assertEqual(
            [a.get("href") for a in r_old["Herkunft"].find_all("a")],
            ["/orders/P-007/", "/journal/AE-1/"])
        self.assertEqual(r_old["Datum"].text(), "05.01.2026")
        self.assertNotIn("Bemerkung", int_head)
        self.assertNotIn("alt", [cell.text() for cell in r_old.values()])
        # The note is in the details of the lot, which is the first one.
        self.assertEqual(lot_pane(int_root).get("data-item"), str(v_old.pk))
        self.assertIn("alt", lot_pane(int_root).text())
        for row in lot_rows(int_root):
            self.assertEqual([a for a in row.find_all("a")
                              if "data-dialog" in a.attrs], [])

        self.assertIn("ohne Auftrag", r_none["Herkunft"].text())
        self.assertIn("AE-1/9", r_none["Herkunft"].text())
        self.assertEqual(
            [a.get("href") for a in r_none["Herkunft"].find_all("a")],
            ["/journal/AE-1/"])

        chem_root = page(self.client.get(CHEMICALS))
        chem_pane = pane_of(chem_root)
        self.assertIsNotNone(chem_pane.find(
            "a", href=f"{NEW_BATCH}?substance={sid}&source=bought&fixed=1"))
        chem_head, chem_rows = detail_table(chem_pane)
        self.assertEqual(chem_head, DETAIL_COLS_CHEM_DE)
        self.assertEqual(len(chem_rows), 1)
        rc = chem_rows[0]
        self.assertIn("Sigma", rc["Herkunft"].text())
        self.assertIn("S-999", rc["Herkunft"].text())
        self.assertEqual(rc["Angebrochen am"].text(), "versiegelt")
        self.assertIn("kühl", lot_pane(chem_root).text())
        self.assertIsNotNone(rc["Gefäß"].find("a", href=vessel_url(v_chem)))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(
            detail_table(pane_of(page(self.client.get(INTERMEDIATES))))[0],
            DETAIL_COLS_INT_EN)
        self.assertEqual(
            detail_table(pane_of(page(self.client.get(CHEMICALS))))[0],
            DETAIL_COLS_CHEM_EN)

    def test_the_lot_shows_its_five_newest_movements(self) -> None:
        """Requirement: Lists by substance (the lot's details show "its
        five newest movements"), whether the substance has one vessel or
        several, and no block of movements stands apart from the lot's
        details."""
        sub = make_substance("Acetophenone")
        v1 = make_vessel(self.kl, substance=sub, unit="mg", amount="100")
        for n in range(1, 7):
            correct_vessel(self.kl, v1, amount=Decimal(str(100 - n)),
                           note=f"Bew-{n}")

        for second in (False, True):
            with self.subTest(second_vessel=second):
                if second:
                    make_vessel(self.kl, substance=sub, unit="mg",
                                amount="50")
                root = page(self.client.get(INTERMEDIATES))
                self.assertEqual(lot_marked(root), [str(v1.pk)])
                text = lot_pane(root).text()
                for n in range(2, 7):
                    self.assertIn(f"Bew-{n}", text)
                self.assertNotIn("Bew-1", text)
                self.assertNotIn("Anfangsmenge", text)
                for newer, older in zip(("Bew-6", "Bew-5", "Bew-4",
                                         "Bew-3"),
                                        ("Bew-5", "Bew-4", "Bew-3",
                                         "Bew-2")):
                    self.assertLess(text.index(newer), text.index(older))
                self.assertIsNone(root.find(id="category-detail-movements"))
                self.assertEqual(root.find_all(cls="split-movements-head"),
                                 [])

class VesselDialogTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.sub = make_substance("Acetophenone")
        self.order = make_order(self.kl, self.sub, stages=1, started=past(1))
        self.step = self.order.stages.get()
        self.shelf1 = make_place("Shelf 1", label_de="Regal 1")
        self.shelf2 = make_place("Shelf 2", label_de="Regal 2")
        self.shelf3 = make_place("Shelf 3", label_de="Regal 3")
        self.vessel = make_vessel(
            self.kl, substance=self.sub, unit="g", amount="12",
            location=self.shelf1)

    def urls(self) -> dict[str, str]:
        return {
            "withdraw": vessel_url(self.vessel, "withdraw"),
            "transfer": vessel_url(self.vessel, "transfer"),
            "correct": vessel_url(self.vessel, "correct"),
            "edit": vessel_url(self.vessel, "edit"),
        }

    def valid_posts(self) -> dict[str, dict[str, str]]:
        return {
            "withdraw": {"run": str(run_of(self.step).pk), "amount": "2",
                         "date": TODAY.isoformat()},
            "transfer": {"amount": "1", "target": "",
                         "location": str(self.shelf2.pk),
                         "date": TODAY.isoformat(), "note": "umgefüllt"},
            "correct": {"amount": "10", "date": TODAY.isoformat(),
                        "note": "nachgewogen"},
            "edit": {"location": str(self.shelf3.pk), "note": "neu"},
        }

    def test_vessel_forms_as_dialog_answer_form_alone(self) -> None:
        for name, url in self.urls().items():
            with self.subTest(form=name):
                whole = page(self.client.get(url))
                title = whole.find("main").find("h1").text()
                response = self.client.get(url, **HTMX)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                for tag in ("html", "head", "body", "nav", "main",
                            "script", "dialog"):
                    self.assertIsNone(root.find(tag), tag)
                self.assertEqual(heading_of(root), title)
                form = root.find("form")
                self.assertEqual(form.get("hx-post"), url)
                self.assertEqual(form.get("action"), url)
                self.assertEqual(form.get("method"), "post")
                self.assertIn("hx-target", form.attrs)
                self.assertEqual(form.get("hx-disable"), "#lab-dialog button")
                self.assertNotIn("hx-disabled-elt", form.attrs)
                self.assertEqual(
                    controls_of(form), controls_of(whole.find("main")))
                self.assertIn("hx-request", vary_of(response))
                self.assertNotIn("hx-history-restore-request",
                                 vary_of(response))

    def test_vessel_forms_as_pages(self) -> None:
        """Inventory forms: a plain GET returns a complete form page."""
        for name, url in self.urls().items():
            with self.subTest(form=name):
                root = page(self.client.get(url))
                self.assertIsNotNone(root.find("html"))
                form = root.find("main").find("form")
                self.assertEqual(
                    [n for n in form.attrs if n.startswith("hx-")], [])

    def test_vessel_dialog_errors_and_saves(self) -> None:
        bad = {
            "withdraw": ("amount", {"run": str(run_of(self.step).pk),
                                    "amount": "x",
                                    "date": TODAY.isoformat()}),
            "transfer": ("amount", {"amount": "x", "target": "",
                                    "location": str(self.shelf2.pk),
                                    "date": TODAY.isoformat(), "note": ""}),
            "correct": ("note", {"amount": "10", "date": TODAY.isoformat(),
                                 "note": ""}),
            "edit": ("location", {"location": "no-such-place", "note": ""}),
        }
        before = snapshot()
        for name, (field, data) in bad.items():
            url = self.urls()[name]
            with self.subTest(form=name):
                res = self.client.post(url, data, **HTMX)
                self.assertEqual(res.status_code, 200)
                root = page(res)
                self.assertIsNone(root.find("html"))
                self.assertTrue(errors_at(root, field))
        self.assertEqual(snapshot(), before)

        for name, data in self.valid_posts().items():
            url = self.urls()[name]
            with self.subTest(save=name):
                done = self.client.post(url, data, **HTMX)
                self.assertEqual(done.status_code, 204)
                self.assertEqual(done.content, b"")
                payload = json.loads(done["HX-Trigger"])
                self.assertIn("lab-saved", payload)
                self.assertIn("hx-request", vary_of(done))
                self.assertNotIn("hx-history-restore-request",
                                 vary_of(done))

    def test_signed_out_vessel_dialog_redirects_to_login(self) -> None:
        self.client.logout()
        origin = f"{INTERMEDIATES}?selected={self.sub.pk}"
        before = snapshot()
        for name, url in self.urls().items():
            for method, res in (
                    ("GET", self.client.get(url, **current(origin))),
                    ("POST", self.client.post(
                        url, self.valid_posts()[name], **current(origin)))):
                with self.subTest(form=name, method=method):
                    if method == "POST":
                        self.assertEqual(res.status_code, 401)
                        self.assertNotIn("HX-Redirect", res.headers)
                        continue
                    self.assertEqual(res.status_code, 204)
                    target = urlsplit(res["HX-Redirect"])
                    self.assertEqual(target.path, LOGIN)
                    self.assertEqual(
                        parse_qs(target.query), {"next": [origin]})
        self.assertEqual(snapshot(), before)

    def test_category_lists_mark_refreshed_parts(self) -> None:
        """Design: the heading's counts, the rows, the offered locations and
        suppliers, and the details with its vessel table carry `data-refresh`
        with an `id`."""
        make_vessel(self.kl, substance=self.sub, source="bought",
                    supplier="Sigma", location="Cold room")
        for path, selects in ((INTERMEDIATES, ("location",)),
                              (CHEMICALS, ("location", "supplier"))):
            with self.subTest(path=path):
                root = page(self.client.get(path))
                for node in [
                        band_part(root, "summary").find(id="category-count"),
                             root.find("tbody"),
                             pane_of(root),
                             *(root.find("select", name=s) for s in selects)]:
                    self.assertIsNotNone(node)
                    marked = region(node)
                    self.assertIsNotNone(marked)
                    self.assertTrue(marked.get("id"))

    def test_booking_in_a_dialog(self) -> None:
        """Scenario: Booking in a dialog."""
        self.client.cookies[INTERMEDIATE_COOKIE] = "details"
        withdraw_url = vessel_url(self.vessel, "withdraw")
        self.assertEqual(
            self.client.get(withdraw_url, **HTMX).status_code, 200)
        done = self.client.post(withdraw_url, {
            "run": str(run_of(self.step).pk), "amount": "2",
            "date": TODAY.isoformat()}, **HTMX)
        self.assertEqual(done.status_code, 204)
        self.assertIn("lab-saved", json.loads(done["HX-Trigger"]))

        root = page(self.client.get(
            f"{INTERMEDIATES}?selected={self.sub.pk}&lot={self.vessel.pk}"))
        self.assertEqual(must_outer_split(root).get("data-view"), "details")
        rows = row_map(root)
        sid = str(self.sub.pk)
        self.assertTrue(
            has_amount(rows[sid]["Menge"].text(), "10", "g"))
        pane = pane_of(root)
        self.assertEqual(pane.get("data-item"), sid)
        _, vrows = detail_table(pane)
        self.assertTrue(has_amount(vrows[0]["Menge"].text(), "10", "g"))
        self.assertEqual(lot_marked(root), [str(self.vessel.pk)])
        self.assertEqual(lot_pane(root).get("data-item"),
                         str(self.vessel.pk))
        self.assertTrue(has_amount(lot_pane(root).text(), "10", "g"))

    def test_the_last_admitted_bottle_opened(self) -> None:
        """Scenario: The last admitted bottle opened."""
        benz = make_substance("Benzaldehyde")
        tol = make_substance("Toluene")
        benz_id, tol_id = str(benz.pk), str(tol.pk)
        v_benz = make_vessel(self.kl, substance=benz, source="bought",
                             unit="g", amount="50", supplier="Sigma")
        v_tol = make_vessel(self.kl, substance=tol, source="bought",
                            unit="g", amount="50", supplier="Sigma")

        self.client.cookies[CHEMICAL_COOKIE] = "details"
        first_root = page(self.client.get(
            f"{CHEMICALS}?sealed=1&selected={benz_id}"))
        self.assertEqual(
            list(row_map(first_root)), [benz_id, tol_id])
        self.assertEqual(
            pane_of(first_root).get("data-item"), benz_id)

        done1 = self.client.post(vessel_url(v_benz, "withdraw"), {
            "run": str(run_of(self.step).pk), "amount": "1",
            "date": TODAY.isoformat()}, **HTMX)
        self.assertEqual(done1.status_code, 204)

        second_root = page(self.client.get(
            f"{CHEMICALS}?sealed=1&selected={benz_id}"))
        self.assertEqual(list(row_map(second_root)), [tol_id])
        self.assertEqual(outer_marked(second_root), [tol_id])
        self.assertEqual(pane_of(second_root).get("data-item"), tol_id)
        self.assertEqual(field_value(second_root, "selected"), tol_id)

        done2 = self.client.post(vessel_url(v_tol, "withdraw"), {
            "run": str(run_of(self.step).pk), "amount": "1",
            "date": TODAY.isoformat()}, **HTMX)
        self.assertEqual(done2.status_code, 204)

        third_root = page(self.client.get(
            f"{CHEMICALS}?sealed=1&selected={tol_id}"))
        self.assertEqual(row_map(third_root), {})
        self.assertEqual(outer_marked(third_root), [])
        self.assertIsNone(pane_of(third_root).get("data-item"))


# ---------------------------------------------------------------------------
# The lots of a substance (end-product-inventory: Lists by substance)

LOT_VALUES = {
    "data-master-detail-level-value": "inner",
    "data-master-detail-rows-value": "lot-rows",
    "data-master-detail-pane-value": "lot-detail",
    "data-master-detail-param-value": "lot",
}


def lot_url(base: str, substance: Any, vessel: Vessel) -> str:
    ident = getattr(substance, "pk", substance)
    return f"{base}{ident}/lots/{vessel.pk}/"


def single(root: Element) -> Element:
    """The one element that a fragment holds."""
    found = [c for c in root.children if isinstance(c, Element)]
    assert len(found) == 1, f"{len(found)} elements"
    return found[0]


def ids_of(root: Element) -> list[str]:
    return [e.get("id") for e in root.walk() if e.get("id")]


class LotCase(InventoryCase):
    """``Acetophenone`` with three stored intermediate vessels in
    ``Regal 1``, in the order of their ids, and ``Benzaldehyde`` with two
    sealed bottles."""

    def setUp(self) -> None:
        super().setUp()
        self.aceto = make_substance("Acetophenone")
        self.aceto_id = str(self.aceto.pk)
        self.shelf1 = make_place("Shelf 1", label_de="Regal 1")
        self.lots = [
            make_vessel(self.kl, substance=self.aceto, unit="g",
                        amount=str(n), location=self.shelf1)
            for n in (1, 2, 3)]
        self.benz = make_substance("Benzaldehyde")
        self.benz_id = str(self.benz.pk)
        self.bottles = [
            make_vessel(self.kl, substance=self.benz, source="bought",
                        unit="g", amount=str(n), supplier="Sigma")
            for n in (10, 20)]

    def listing(self, base: str = INTERMEDIATES, query: str = "",
                signed_in: bool = False, **extra: Any) -> Element:
        if signed_in:
            self.client.force_login(self.kl)
        self.client.cookies[INTERMEDIATE_COOKIE] = "details"
        self.client.cookies[CHEMICAL_COOKIE] = "details"
        response = self.client.get(base + query, **extra)
        self.assertEqual(response.status_code, 200)
        return page(response)


class LotSplitTests(LotCase):
    """The pane of a substance with vessels is a second split."""

    def test_the_pane_holds_a_columns_split_of_the_lots(self) -> None:
        root = self.listing(query=f"?selected={self.aceto_id}")
        pane = pane_of(root)
        splits = pane.find_all("div", cls="split")
        self.assertEqual(len(splits), 1)
        inner = splits[0]
        self.assertIn("split--columns", inner.classes)
        self.assertNotIn("split--outer", inner.classes)
        self.assertEqual(inner.get("data-major"), "first")
        self.assertEqual(inner.get("data-controller"), "master-detail")
        for name, value in LOT_VALUES.items():
            self.assertEqual(inner.get(name), value, name)
        first, second = split_panes(inner)
        grid_ = first.find("table", id=LOT_TABLE)
        self.assertIsNotNone(grid_)
        self.assertIsNotNone(second.find("aside", id="lot-detail"))

    def test_the_lot_table_is_a_main_table_that_sorts(self) -> None:
        root = self.listing(query=f"?selected={self.aceto_id}")
        found = root.find_all("table", id=LOT_TABLE)
        self.assertEqual(len(found), 1)
        found = found[0]
        self.assertIn("main-table", found.classes)
        self.assertNotIn("aux-table", found.classes)
        self.assertIn("data-sortable", found.attrs)
        self.assertIn("sortable-table",
                      (found.get("data-controller") or "").split())

    def test_the_rows_ask_for_their_lot_and_the_body_takes_it(self) -> None:
        root = self.listing(query=f"?selected={self.aceto_id}")
        body = root.find("tbody", id="lot-rows")
        self.assertIsNotNone(body)
        self.assertEqual(
            {name: body.get(f"{name}:inherited") for name in (
                "hx-target", "hx-swap", "hx-sync", "hx-indicator")},
            {"hx-target": "#lot-detail", "hx-swap": "outerHTML",
             "hx-sync": "#main:replace", "hx-indicator": "#lot-detail"})
        self.assertEqual({name for name in body.attrs
                          if name.startswith("hx-")},
                         {"hx-target:inherited", "hx-swap:inherited",
                          "hx-sync:inherited", "hx-indicator:inherited"})
        self.assertEqual(lot_ids(root), [str(v.pk) for v in self.lots])
        for row, vessel in zip(lot_rows(root), self.lots):
            self.assertEqual(
                path_of(row.get("hx-get")),
                lot_url(INTERMEDIATES, self.aceto_id, vessel))
            self.assertEqual(row.get("hx-trigger"), "item-select")

    def test_one_lot_is_selected_and_its_details_are_shown(self) -> None:
        root = self.listing(query=f"?selected={self.aceto_id}")
        first = self.lots[0]
        self.assertEqual(lot_marked(root), [str(first.pk)])
        details = lot_pane(root)
        self.assertEqual(details.tag, "aside")
        self.assertEqual(details.get("data-item"), str(first.pk))

    def test_the_lot_details_are_a_head_and_widgets(self) -> None:
        self.client.force_login(self.kl)
        root = self.listing(query=f"?selected={self.aceto_id}")
        details = lot_pane(root)
        head = pane_head(details)
        self.assertIsNotNone(head)
        title = head.find("h2", id="lot-detail-title")
        self.assertIsNotNone(title)
        self.assertEqual(title.find("a").get("href"),
                         vessel_url(self.lots[0]))
        found = pane_widgets(details)
        self.assertTrue(found)
        for each in found:
            self.assertIsNotNone(each.find(cls="widget__head").find("h3"))
            self.assertIsNotNone(has_ancestor_class(each, "widget-grid"))

    def test_the_lot_actions_are_in_a_popover_for_a_signed_in_user(
            self) -> None:
        root = self.listing(query=f"?selected={self.aceto_id}", signed_in=True)
        details = lot_pane(root)
        menu = details.find(id="lot-actions")
        self.assertIsNotNone(menu)
        self.assertIn("popover", menu.attrs)
        opener = details.find("button",
                              attrs={"popovertarget": "lot-actions"})
        self.assertIsNotNone(opener)
        self.assertIn(opener, list(pane_head(details).walk()))
        links = {a.text(): a for a in details.find_all("a")
                 if "data-dialog" in a.attrs}
        self.assertLessEqual(set(VESSEL_ACTIONS), set(links))
        self.assertIn(vessel_url(self.lots[0], "edit"),
                      [a.get("href") for a in menu.find_all("a")])

    def test_no_id_repeats_on_the_page(self) -> None:
        for signed_in in (False, True):
            for base, sid in ((INTERMEDIATES, self.aceto_id),
                              (CHEMICALS, self.benz_id)):
                with self.subTest(base=base, signed_in=signed_in):
                    root = self.listing(base, f"?selected={sid}",
                                        signed_in=signed_in)
                    found = ids_of(root)
                    self.assertEqual(
                        sorted(i for i in set(found)
                               if found.count(i) > 1), [])
                    self.assertIn("lot-detail-title", found)
                    self.assertIn("item-detail-title", found)
                    if signed_in:
                        self.assertIn("lot-actions", found)

    def test_nothing_in_the_pane_but_the_pane_is_refreshed(self) -> None:
        for signed_in in (False, True):
            for base, sid in ((INTERMEDIATES, self.aceto_id),
                              (CHEMICALS, self.benz_id)):
                with self.subTest(base=base, signed_in=signed_in):
                    pane = pane_of(self.listing(base, f"?selected={sid}",
                                                signed_in=signed_in))
                    self.assertIn("data-refresh", pane.attrs)
                    self.assertEqual(
                        [e.get("id") for e in pane.walk()
                         if "data-refresh" in e.attrs], [])

    def test_a_pane_without_vessels_has_no_second_split(self) -> None:
        root = self.listing(
            INTERMEDIATES, f"?selected={self.aceto_id}&flask=1")
        # No vessel of the substance is a flask: the list is empty.
        self.assertEqual(pane_of(root).find_all("div", cls="split"), [])
        details = self.client.get(
            f"{INTERMEDIATES}{self.aceto_id}/?flask=1", **HTMX)
        found = page(details)
        self.assertIn("Keine Gefäße", found.text())
        self.assertIsNone(found.find(id=LOT_TABLE))
        self.assertIsNone(found.find(id="lot-detail"))

    def test_the_lot_columns_in_german_and_english(self) -> None:
        for base, sid, german, english in (
                (INTERMEDIATES, self.aceto_id, DETAIL_COLS_INT_DE,
                 DETAIL_COLS_INT_EN),
                (CHEMICALS, self.benz_id, DETAIL_COLS_CHEM_DE,
                 DETAIL_COLS_CHEM_EN)):
            with self.subTest(base=base):
                self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
                header, _ = detail_table(
                    pane_of(self.listing(base, f"?selected={sid}")))
                self.assertEqual(header, german)
                self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
                header, _ = detail_table(
                    pane_of(self.listing(base, f"?selected={sid}")))
                self.assertEqual(header, english)


class SelectingALotTests(LotCase):
    """Scenario: Selecting a lot."""

    def test_a_lot_names_the_marked_row_and_its_details(self) -> None:
        second = self.lots[1]
        root = self.listing(
            query=f"?selected={self.aceto_id}&lot={second.pk}")
        self.assertEqual(lot_marked(root), [str(second.pk)])
        self.assertEqual(lot_pane(root).get("data-item"), str(second.pk))

    def test_a_lot_that_is_none_of_the_lots_is_the_first(self) -> None:
        other = self.bottles[0]
        for value in (str(other.pk), "", "abc", "-1", "99999999",
                      str(self.lots[0].pk + 1000), "1.5"):
            with self.subTest(lot=value):
                root = self.listing(
                    query=f"?selected={self.aceto_id}&lot={value}")
                self.assertEqual(lot_marked(root),
                                 [str(self.lots[0].pk)])
                self.assertEqual(lot_pane(root).get("data-item"),
                                 str(self.lots[0].pk))

    def test_a_lot_the_filters_hide_is_not_selected(self) -> None:
        shelf2 = make_place("Shelf 2", label_de="Regal 2")
        make_vessel(self.kl, substance=self.aceto, unit="g", amount="4",
                    location=shelf2)
        hidden = self.lots[0]
        root = self.listing(
            query=f"?selected={self.aceto_id}&location={shelf2.pk}"
                  f"&lot={hidden.pk}")
        self.assertEqual(len(lot_ids(root)), 1)
        self.assertNotIn(str(hidden.pk), lot_ids(root))
        self.assertEqual(lot_marked(root), lot_ids(root))

    def test_a_lot_is_read_where_the_substance_is_selected(self) -> None:
        second = self.bottles[1]
        root = self.listing(
            CHEMICALS, f"?selected={self.benz_id}&lot={second.pk}")
        self.assertEqual(lot_marked(root), [str(second.pk)])

    def test_the_filter_bar_and_the_headers_name_the_lot(self) -> None:
        second = self.lots[1]
        root = self.listing(
            query=f"?selected={self.aceto_id}&lot={second.pk}")
        fields = {c.get("name"): c.get("value") for c in
                  root.find(id="filter-selected").find_all(
                      "input", type="hidden")}
        self.assertEqual(fields, {"selected": self.aceto_id,
                                  "lot": str(second.pk)})
        links = root.find(id="item-head").find_all("a")
        self.assertTrue(links)
        for link in links:
            found = query_of(link.get("href"))
            self.assertEqual(found.get("selected"), [self.aceto_id])
            self.assertEqual(found.get("lot"), [str(second.pk)])
            self.assertEqual(query_of(link.get("hx-get")), found)

    def test_the_resolved_first_lot_is_named_too(self) -> None:
        root = self.listing(query=f"?selected={self.aceto_id}")
        fields = {c.get("name"): c.get("value") for c in
                  root.find(id="filter-selected").find_all(
                      "input", type="hidden")}
        self.assertEqual(fields.get("lot"), str(self.lots[0].pk))
        for link in root.find(id="item-head").find_all("a"):
            self.assertEqual(query_of(link.get("href")).get("lot"),
                             [str(self.lots[0].pk)])

    def test_a_list_without_vessels_names_no_lot(self) -> None:
        root = self.listing(query="?q=no-such-thing")
        self.assertEqual(
            root.find(id="filter-selected").find_all("input", name="lot"),
            [])
        for link in root.find(id="item-head").find_all("a"):
            self.assertNotIn("lot", query_of(link.get("href")))

    def test_the_lot_details_endpoint(self) -> None:
        """The lot's details alone, its address, and the redirect."""
        second = self.lots[1]
        path = lot_url(INTERMEDIATES, self.aceto_id, second)
        response = self.client.get(path, **current(
            f"{INTERMEDIATES}?location={self.shelf1.pk}"
            f"&selected={self.aceto_id}"))
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        found = single(root)
        self.assertEqual(found.get("id"), "lot-detail")
        self.assertEqual(found.get("data-item"), str(second.pk))
        self.assertEqual(root.find_all(id="item-detail"), [])
        self.assertLessEqual({"hx-request", "hx-current-url"},
                             vary_of(response))
        self.assertEqual(
            response["HX-Replace-Url"],
            f"{INTERMEDIATES}?location={self.shelf1.pk}"
            f"&selected={self.aceto_id}&lot={second.pk}")
        plain = self.client.get(path)
        self.assertIn(plain.status_code, (302, 303))
        target = urlsplit(plain["Location"])
        self.assertEqual(target.path, INTERMEDIATES)
        self.assertEqual(
            parse_qs(target.query),
            {"selected": [self.aceto_id], "lot": [str(second.pk)]})
        self.assertLessEqual({"hx-request", "hx-current-url"},
                             vary_of(plain))

    def test_the_lot_endpoint_ignores_a_foreign_current_url(self) -> None:
        path = lot_url(INTERMEDIATES, self.aceto_id, self.lots[2])
        response = self.client.get(path, **current(
            f"{INTERMEDIATES}?location=Nowhere&selected=x",
            host="evil.example"))
        self.assertEqual(
            response["HX-Replace-Url"],
            f"{INTERMEDIATES}?selected={self.aceto_id}&lot={self.lots[2].pk}")

    def test_the_lot_endpoint_of_the_commercial_chemicals(self) -> None:
        path = lot_url(CHEMICALS, self.benz_id, self.bottles[1])
        response = self.client.get(path, **HTMX)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(single(page(response)).get("data-item"),
                         str(self.bottles[1].pk))
        self.assertEqual(
            response["HX-Replace-Url"],
            f"{CHEMICALS}?selected={self.benz_id}&lot={self.bottles[1].pk}")

    def test_the_rows_of_the_substance_list_name_no_lot(self) -> None:
        root = self.listing(query=f"?lot={self.lots[1].pk}")
        for row in root.find("tbody", id="item-rows").find_all("tr"):
            self.assertNotIn("lot", query_of(row.get("hx-get")))


class LotNotFoundTests(LotCase):
    """Scenarios: A lot of another substance; A lot the filters hide."""

    def test_a_lot_of_another_substance_or_category(self) -> None:
        # The lot of its own substance and category is found.
        self.assertEqual(self.client.get(
            lot_url(INTERMEDIATES, self.aceto_id, self.lots[0]),
            **HTMX).status_code, 200)
        self.assertEqual(self.client.get(
            lot_url(CHEMICALS, self.benz_id, self.bottles[0]),
            **HTMX).status_code, 200)
        for path in (
                lot_url(INTERMEDIATES, self.aceto_id, self.bottles[0]),
                lot_url(CHEMICALS, self.aceto_id, self.lots[0]),
                lot_url(INTERMEDIATES, self.benz_id, self.lots[0]),
                lot_url(INTERMEDIATES, self.benz_id, self.bottles[0])):
            for extra in (HTMX, {}):
                with self.subTest(path=path, htmx=bool(extra)):
                    self.assertEqual(
                        self.client.get(path, **extra).status_code, 404)

    def test_an_unknown_key_or_id_or_a_used_up_vessel(self) -> None:
        used = make_vessel(self.kl, substance=self.aceto, unit="g",
                           amount="0")
        self.assertEqual(self.client.get(
            lot_url(INTERMEDIATES, self.aceto_id, self.lots[1]),
            **HTMX).status_code, 200)
        for path in (
                lot_url(INTERMEDIATES, "no-such-substance", self.lots[0]),
                lot_url(INTERMEDIATES, self.aceto.pk + 999999, self.lots[0]),
                f"{INTERMEDIATES}{self.aceto_id}/lots/{used.pk + 999}/",
                lot_url(INTERMEDIATES, self.aceto_id, used)):
            for extra in (HTMX, {}):
                with self.subTest(path=path, htmx=bool(extra)):
                    self.assertEqual(
                        self.client.get(path, **extra).status_code, 404)

    def test_a_lot_the_filters_hide(self) -> None:
        """Scenario: A lot the filters hide."""
        opened = self.bottles[0]
        Vessel.objects.filter(pk=opened.pk).update(
            opened_on=date(2026, 3, 5))
        path = lot_url(CHEMICALS, self.benz_id, opened)
        self.assertEqual(self.client.get(path, **current(
            f"{CHEMICALS}?sealed=1&selected={self.benz_id}")).status_code, 404)
        self.assertEqual(self.client.get(path, **current(
            f"{CHEMICALS}?selected={self.benz_id}")).status_code, 200)

    def test_the_request_query_filters_without_a_current_url(self) -> None:
        opened = self.bottles[0]
        Vessel.objects.filter(pk=opened.pk).update(
            opened_on=date(2026, 3, 5))
        path = lot_url(CHEMICALS, self.benz_id, opened)
        self.assertEqual(
            self.client.get(path + "?sealed=1", **HTMX).status_code, 404)
        self.assertEqual(self.client.get(path, **HTMX).status_code, 200)
        foreign = self.client.get(path + "?sealed=1", **current(
            f"{CHEMICALS}?selected={self.benz_id}", host="evil.example"))
        self.assertEqual(foreign.status_code, 404)


class NewSubstanceTests(LotCase):
    """Scenario: A new substance brings its first lot."""

    def test_the_substance_endpoint_names_its_first_lot(self) -> None:
        other = make_substance("Other")
        earlier = make_vessel(self.kl, substance=other, unit="g",
                              amount="5")
        response = self.client.get(
            f"{INTERMEDIATES}{self.aceto_id}/",
            **current(f"{INTERMEDIATES}?selected={other.pk}"
                      f"&lot={earlier.pk}"))
        address = replaced(self, response)
        self.assertEqual(urlsplit(address).path, INTERMEDIATES)
        self.assertEqual(query_of(address), {
            "selected": [self.aceto_id], "lot": [str(self.lots[0].pk)]})

    def test_an_earlier_lot_is_ignored_even_when_it_is_the_same_substance(
            self) -> None:
        response = self.client.get(
            f"{INTERMEDIATES}{self.aceto_id}/?lot={self.lots[2].pk}",
            **current(f"{INTERMEDIATES}?selected={self.aceto_id}"
                      f"&lot={self.lots[2].pk}"))
        self.assertEqual(
            query_of(replaced(self, response)).get("lot"),
            [str(self.lots[0].pk)])
        found = single(page(response))
        self.assertEqual(found.get("id"), "item-detail")
        self.assertEqual(lot_pane(found).get("data-item"),
                         str(self.lots[0].pk))
        self.assertEqual(lot_marked(found), [str(self.lots[0].pk)])

    def test_the_first_lot_is_the_oldest_batch(self) -> None:
        old = make_vessel(
            self.kl, substance=self.aceto, unit="g", amount="9",
            date=date(2020, 1, 1))
        make_vessel(self.kl, substance=self.aceto, unit="g", amount="9",
                    date=date(2021, 1, 1))
        response = self.client.get(f"{INTERMEDIATES}{self.aceto_id}/", **HTMX)
        self.assertEqual(query_of(replaced(self, response)).get("lot"),
                         [str(old.pk)])
        root = self.listing(query=f"?selected={self.aceto_id}")
        self.assertEqual(lot_ids(root)[0], str(old.pk))
        self.assertEqual(lot_ids(root)[-1], str(self.lots[-1].pk))

    def test_no_lot_is_named_when_the_filters_admit_no_vessel(self) -> None:
        response = self.client.get(
            f"{INTERMEDIATES}{self.aceto_id}/?flask=1", **HTMX)
        address = replaced(self, response)
        self.assertEqual(query_of(address).get("selected"),
                         [self.aceto_id])
        self.assertNotIn("lot", query_of(address))

    def test_the_lists_push_address_names_the_resolved_lot(self) -> None:
        for query, wanted in (
                ("", self.lots[0]),
                (f"?lot={self.lots[1].pk}", self.lots[1]),
                (f"?selected={self.aceto_id}&lot={self.lots[2].pk}",
                 self.lots[2]),
                (f"?selected={self.aceto_id}&lot={self.bottles[0].pk}",
                 self.lots[0])):
            with self.subTest(query=query):
                response = self.client.get(INTERMEDIATES + query, **HTMX)
                pushed = response["HX-Push-Url"]
                self.assertEqual(query_of(pushed).get("lot"),
                                 [str(wanted.pk)])
                self.assertEqual(query_of(pushed).get("selected"),
                                 [self.aceto_id])


class LotDialogTests(FormCase):
    """Scenario: The selected lot opened."""

    def setUp(self) -> None:
        super().setUp()
        self.sub = make_substance("Benzaldehyde")
        self.order = make_order(self.kl, self.sub, stages=1, started=past(1))
        self.step = self.order.stages.get()
        self.first, self.second = [
            make_vessel(self.kl, substance=self.sub, source="bought",
                        unit="g", amount="50", supplier="Sigma")
            for _ in range(2)]

    def test_the_selected_lot_opened(self) -> None:
        self.client.cookies[CHEMICAL_COOKIE] = "details"
        sid = str(self.sub.pk)
        before = page(self.client.get(
            f"{CHEMICALS}?sealed=1&selected={sid}"
            f"&lot={self.second.pk}"))
        self.assertEqual(lot_ids(before),
                         [str(self.first.pk), str(self.second.pk)])
        self.assertEqual(lot_marked(before), [str(self.second.pk)])

        done = self.client.post(vessel_url(self.second, "withdraw"), {
            "run": str(run_of(self.step).pk), "amount": "1",
            "date": TODAY.isoformat()}, **HTMX)
        self.assertEqual(done.status_code, 204)

        # The page is fetched from the address that still names the
        # second bottle, which no longer is a lot.
        stale = f"{CHEMICALS}?sealed=1&selected={sid}" \
                f"&lot={self.second.pk}"
        after = page(self.client.get(stale))
        self.assertEqual(outer_marked(after), [sid])
        self.assertEqual(lot_ids(after), [str(self.first.pk)])
        self.assertEqual(lot_marked(after), [str(self.first.pk)])
        self.assertEqual(lot_pane(after).get("data-item"),
                         str(self.first.pk))
        live = self.client.get(stale, **HTMX)
        self.assertEqual(query_of(live["HX-Push-Url"]).get("lot"),
                         [str(self.first.pk)])
        fields = {c.get("name"): c.get("value") for c in
                  after.find(id="filter-selected").find_all(
                      "input", type="hidden")}
        self.assertEqual(fields.get("lot"), str(self.first.pk))
