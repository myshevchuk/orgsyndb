"""Tests of the item, batch, vessel and delivery lists (end-product-
inventory: Item list, Batch list, Vessel list, Delivery list)."""

from datetime import date, datetime, timezone
from urllib.parse import parse_qs, quote, urlsplit

from inventory.bookings import reverse, reverse_historical

from django.test import override_settings

from . import (field_value, frozen, make_category, make_place, make_recipient,
               make_substance, make_supplier, page, table)
from .inventory_support import (BATCHES, COMPOUND_PAGE, DELIVERIES, LEVELS,
                                LIST, MICRO, NEW_BATCH, NEW_ITEM, NEW_NOTE,
                                OPEN_DELIVERIES, VESSELS, InventoryCase,
                                batch_url, book_collected_note, delivery_line,
                                has_amount, has_number, historical_line,
                                historical_note, item_url, note_blocks,
                                note_url, num, still_open, vessel_url)
from .journal_support import entry_of, make_notebook
from .main_lists_support import (band_nav, band_tabs, has_ancestor_class,
                                 must_pane, pane_head, pane_widgets,
                                 projected_marks, record_tables, row_for,
                                 strong_columns, texts_of_links)

COLUMNS_DE = ["Artikelnr.", "Name", "Kategorie", "Gebinde", "Bestand",
              "Ø Jahr", "Abgegeben", "Reichweite", "Fach / Box", "Bulk"]
COLUMNS_EN = ["Article no.", "Name", "Category", "Container", "Stock",
              "Mean per year", "Delivered", "Coverage", "Compartment / Box",
              "Bulk"]
BATCHES_DE = ["Charge", "Name", "Artikelnr.", "Herkunft", "Laborjournal",
              "Datum", "Ausbeute", "Bestand"]
BATCHES_EN = ["Batch", "Name", "Article no.", "Source", "Lab notebook",
              "Date", "Yield", "Stock"]
VESSELS_DE = ["Gefäß", "Name", "Art", "Charge", "Herkunft", "Menge", "Ort",
              "Datum"]
VESSELS_EN = ["Vessel", "Name", "Kind", "Batch", "Source", "Amount",
              "Location", "Date"]


class ListCase(InventoryCase):

    def listing(self, query: str = ""):
        response = self.client.get(LIST + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def rows(self, query: str = ""):
        return table(self.listing(query))[1]

    def articles(self, query: str = "") -> list[str]:
        root = self.listing(query)
        if root.find("table") is None:
            return []
        header, rows = table(root)
        return [row[header[0]].text() for row in rows]

    def keys(self, query: str = "") -> list[str]:
        """Each row as the article number and the container."""
        root = self.listing(query)
        header, rows = table(root)
        return [f"{r[header[0]].text()} {r['Gebinde'].text()}"
                for r in rows]


class ItemColumnTests(ListCase):

    def test_columns(self) -> None:
        self.item()
        self.assertEqual(table(self.listing())[0], COLUMNS_DE)

    def test_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.item()
        self.assertEqual(table(self.listing())[0], COLUMNS_EN)

    def test_a_row(self) -> None:
        end = make_category("end-products", "End products",
                            label_de="Endprodukt")
        item = self.means_item("CH-0012", name="Zimtsäure",
                               category=end, note="Notiz")
        row = self.rows()[0]
        link = row["Artikelnr."].find("a")
        self.assertEqual(link.text(), "CH-0012")
        self.assertEqual(link.get("href"), item_url(item))
        self.assertEqual([a.get("href") for a in row["Name"].find_all("a")],
                         [f"/inventory/articles/{item.article.substance_id}/"])
        self.assertFalse([a for a in row["Name"].find_all("a")
                          if COMPOUND_PAGE.match(a.get("href", ""))])
        self.assertIn("Zimtsäure", row["Name"].text())
        self.assertEqual(row["Kategorie"].text(), "Endprodukt")
        self.assertTrue(has_amount(row["Gebinde"].text(), "10",
                                   MICRO + "mol"), row["Gebinde"].text())
        stock = row["Bestand"]
        self.assertEqual(num(stock), 3)
        self.assertIn("level-low", stock.classes)
        self.assertEqual(num(row["Ø Jahr"]), 18)
        self.assertEqual(num(row["Abgegeben"]), 13)
        self.assertEqual(num(row["Reichweite"]), num("0,7"))
        self.assertNotIn("Bemerkung", row)
        self.assertNotIn("Notiz", [cell.text() for cell in row.values()])

    def test_the_name_and_the_container_are_strong(self) -> None:
        self.means_item("CH-0012", name="Zimtsäure")
        root = self.listing()
        self.assertEqual(strong_columns(root),
                         (["Name", "Gebinde"], ["Name", "Gebinde"]))
        cell = table(root)[1][0]["Name"]
        self.assertIn("Zimtsäure", cell.get("title") or "")

    def test_the_means_show_one_decimal_place(self) -> None:
        self.means_item("CH-0012")
        row = self.rows()[0]
        self.assertEqual(row["Reichweite"].text(), "0,7")
        self.assertRegex(row["Ø Jahr"].text(), r"^18(,0)?$")

    def test_the_figures_round_half_up(self) -> None:
        year = self.item("R-2", quantity=9)
        self.enter(year, 2022, 1, 9)
        cover = self.item("R-3", quantity=2)
        self.enter(cover, 2025, 1, 32)
        rows = {r["Artikelnr."].text(): r for r in self.rows()}
        self.assertEqual(num(rows["R-2"]["Ø Jahr"]), num("2,3"))
        self.assertEqual(num(rows["R-3"]["Reichweite"]), num("0,3"))

    def test_an_item_without_a_mean_has_empty_figures(self) -> None:
        self.item("N-1", quantity=2)
        row = self.rows()[0]
        for column in ("Ø Jahr", "Reichweite"):
            with self.subTest(column=column):
                self.assertIsNone(num(row[column]))

    def test_the_size_shows_without_trailing_zeros(self) -> None:
        self.item("S-1", size="2.5", unit="mg")
        self.item("S-2", size="10", unit="g")
        rows = {r["Artikelnr."].text(): r["Gebinde"].text()
                for r in self.rows()}
        self.assertTrue(has_amount(rows["S-1"], "2,5", "mg"), rows)
        self.assertTrue(has_amount(rows["S-2"], "10", "g"), rows)

    def test_english_numbers(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.means_item("CH-0012")
        row = self.rows()[0]
        self.assertEqual(row["Mean per year"].text(), "18.0")
        self.assertEqual(row["Coverage"].text(), "0.7")

    def test_an_item_outside_the_collection_links_its_article(
            self) -> None:
        item = self.item("X-9999", name="Neu")
        row = self.rows()[0]
        self.assertEqual([a.get("href") for a in row["Name"].find_all("a")],
                         [f"/inventory/articles/{item.article.substance_id}/"])
        self.assertIn("Neu", row["Name"].text())

    def test_every_name_links_its_article_page(self) -> None:
        """Scenario: Items without an article number last."""
        from inventory.models import Item
        self.item("CH-0012")
        self.item("CH-0001")
        for name in ("Neuverbindung 9", "Brücke 3"):
            self.item(None, name)
        _, rows = table(self.listing())
        self.assertEqual(len(rows), 4)
        found = [[a.get("href") for a in row["Name"].find_all("a")]
                 for row in rows]
        for hrefs in found:
            self.assertEqual(len(hrefs), 1)
        self.assertEqual(
            sorted(hrefs[0] for hrefs in found),
            sorted(f"/inventory/articles/{item.article.substance_id}/"
                   for item in Item.objects.all()))


class ItemOrderTests(ListCase):

    def test_rows_are_ordered_by_article_and_container(self) -> None:
        for article, size, unit in (
                ("CH-0002", "10", "umol"), ("CH-0001", "50", "mg"),
                ("CH-0001", "5", "g"), ("CH-0001", "100", "mg"),
                ("CH-0001", "20", "mg"), ("CH-0001", "10", "umol")):
            self.item(article, size=size, unit=unit)
        self.assertEqual(
            [k.replace(" ", "") for k in self.keys()],
            ["CH-000120mg", "CH-000150mg", "CH-0001100mg", "CH-00015g",
             f"CH-000110{MICRO}mol", f"CH-000210{MICRO}mol"])

    def test_urgent_items_first(self) -> None:
        """Scenario: Urgent items first."""
        for article, quantity in (("A-1", 7), ("A-2", 8), ("A-3", 0),
                                  ("A-4", 2)):
            self.with_mean_quarter(self.item(article, quantity=quantity), 4)
        self.assertEqual(self.articles(), ["A-1", "A-2", "A-3", "A-4"])
        self.assertEqual(self.articles("?sort=stock"),
                         ["A-3", "A-4", "A-1", "A-2"])

    def test_the_levels_follow_one_another(self) -> None:
        for article, quantity in (("A-1", 7), ("A-2", 8), ("A-3", 0),
                                  ("A-4", 2), ("A-5", 1)):
            self.with_mean_quarter(self.item(article, quantity=quantity), 4)
        self.assertEqual(self.articles("?sort=stock"),
                         ["A-3", "A-5", "A-4", "A-1", "A-2"])

    def test_the_smaller_coverage_comes_first_within_a_level(self) -> None:
        self.with_mean_quarter(self.item("B-1", quantity=3), 4)
        self.enter(self.item("B-2", quantity=4), 2025, 1, 32)
        self.assertEqual(self.articles(), ["B-1", "B-2"])
        self.assertEqual(self.articles("?sort=stock"), ["B-2", "B-1"])

    def test_items_without_a_coverage_come_last_in_their_level(
            self) -> None:
        self.with_mean_quarter(self.item("C-1", quantity=20), 4)
        self.with_mean_quarter(self.item("C-2", quantity=8), 4)
        self.item("C-3", quantity=2)
        self.assertEqual(self.articles("?sort=stock"),
                         ["C-2", "C-1", "C-3"])

    def test_an_empty_item_with_a_mean_comes_before_one_without(
            self) -> None:
        self.item("D-1", quantity=0)
        self.with_mean_quarter(self.item("D-2", quantity=0), 4)
        self.assertEqual(self.articles("?sort=stock"), ["D-2", "D-1"])

    def test_ties_keep_the_order_of_the_list(self) -> None:
        for article in ("E-2", "E-3", "E-1"):
            self.item(article, quantity=0)
        self.assertEqual(self.articles("?sort=stock"),
                         ["E-1", "E-2", "E-3"])


class ItemFilterTests(ListCase):

    def leveled(self) -> None:
        for quantity in (0, 1, 2, 4, 8):
            self.with_mean_quarter(
                self.item(f"L-{quantity}", quantity=quantity), 4)
        self.item("L-N", quantity=3)

    def test_each_level_exactly(self) -> None:
        self.leveled()
        expected = {"out": ["L-0"], "critical": ["L-1"], "low": ["L-2"],
                    "watch": ["L-4"], "ok": ["L-8"],
                    "undelivered": ["L-N"], "dormant": []}
        for level, want in expected.items():
            with self.subTest(level=level):
                self.assertEqual(self.articles(f"?stock={level}"), want)

    def test_no_filter_lists_every_item(self) -> None:
        self.leveled()
        self.assertEqual(len(self.articles()), 6)

    def test_category_filter(self) -> None:
        end = make_category("end-products", "End products",
                            label_de="Endprodukt")
        inter = make_category("intermediates", "Intermediates",
                              label_de="Zwischenstufe")
        self.item("K-1", category=end)
        self.item("K-2", category=inter)
        self.item("K-3", category=end)
        self.item("K-4")
        self.assertEqual(self.articles("?category=end-products"),
                         ["K-1", "K-3"])
        self.assertEqual(self.articles("?category=intermediates"), ["K-2"])

    def test_text_filter(self) -> None:
        green = make_category("green", "Green", label_de="Grün")
        self.item("AB-1", name="Probe Eins")
        self.item("AB-2", name="Beta", category=green)
        self.item("AB-3", name="Gamma", note="Hinweis Xyz")
        self.item("CH-0012")
        cases = {"ab-1": ["AB-1"], "BETA": ["AB-2"], "grün": ["AB-2"],
                 "GRÜN": ["AB-2"], "green": ["AB-2"], "xyz": ["AB-3"],
                 "(e)-zimts": ["CH-0012"], "cinnamic": ["CH-0012"],
                 "cinnamic-acid": [], "probe": ["AB-1"], "nichts": []}
        for text, want in cases.items():
            with self.subTest(q=text):
                self.assertEqual(self.articles(f"?q={quote(text)}"), want)

    def test_filters_combine(self) -> None:
        end = make_category("end-products", "End products",
                            label_de="Endprodukt")
        inter = make_category("intermediates", "Intermediates",
                              label_de="Zwischenstufe")
        self.with_mean_quarter(
            self.item("F-1", quantity=0, category=end), 4)
        self.with_mean_quarter(
            self.item("F-2", quantity=0, category=inter), 4)
        self.with_mean_quarter(
            self.item("F-3", quantity=8, category=end), 4)
        self.assertEqual(
            self.articles("?category=end-products&stock=out&q=f-"), ["F-1"])

    def test_filters_keep_their_values_in_the_form(self) -> None:
        green = make_category("green", "Green", label_de="Grün")
        self.item("G-1", category=green)
        root = self.listing("?category=green&stock=low&q=g-")
        self.assertEqual(field_value(root, "category"), "green")
        self.assertEqual(field_value(root, "stock"), "low")
        self.assertEqual(field_value(root, "q"), "g-")


class ItemListFurnishingTests(ListCase):

    def summary(self, root):
        """The line that counts the items, which must precede the
        table."""
        line = root.find(id="list-summary")
        elements = list(root.walk())
        self.assertLess(elements.index(line),
                        elements.index(root.find("table")))
        return line.text().split(" · ")[0]

    def test_the_count_is_above_the_table(self) -> None:
        for number in range(7):
            self.item(f"C-{number}")
        self.assertEqual(self.summary(self.listing()), "7 von 7 Gebinden")

    def test_the_count_follows_the_filter(self) -> None:
        one = make_category("one", "One", label_de="Eins")
        for number in range(7):
            self.item(f"C-{number}", category=one if number < 3 else None)
        self.assertEqual(self.summary(self.listing("?category=one")),
                         "3 von 7 Gebinden")

    def test_one_item(self) -> None:
        self.item("C-1")
        self.assertEqual(self.summary(self.listing()), "1 von 1 Gebinde")

    def test_the_stock_menu_names_the_levels_above_the_table(self) -> None:
        self.item("C-1")
        root = self.listing()
        menu = root.find(id="stock-menu")
        elements = list(root.walk())
        self.assertLess(elements.index(menu),
                        elements.index(root.find("table")))
        names = [strong.text() for strong in menu.find_all("strong")]
        self.assertEqual(names[1:], [label[0].upper() + label[1:]
                                     for label in LEVELS.values()])

    def test_the_link_to_a_new_item_is_for_signed_in_users(self) -> None:
        self.item()
        self.assertIsNone(self.listing().find("a", href=NEW_ITEM))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_ITEM)
        self.assertEqual([a.text() for a in links], ["Neues Gebinde"])

    def test_english_link(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_ITEM)
        self.assertEqual([a.text() for a in links], ["New item"])

    def test_the_details_link_the_item_page(self) -> None:
        item = self.item()
        detail = self.listing().find("aside", id="item-detail")
        self.assertEqual(texts_of_links(detail)["Gebindeseite öffnen"],
                         f"/inventory/items/{item.pk}/")

    def test_the_inventory_redirects_to_the_list(self) -> None:
        done = self.client.get("/inventory/")
        self.assertIn(done.status_code, (301, 302))
        self.assertEqual(done["Location"], LIST)

    def test_an_empty_list_is_served(self) -> None:
        response = self.client.get(LIST)
        self.assertEqual(response.status_code, 200)

    def test_the_calendar_is_the_one_in_berlin(self) -> None:
        item = self.item("Y-1", quantity=5)
        self.enter_year(item, 2026, 8)
        late = datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc)
        with frozen(late):
            root = self.listing()
        row = table(root)[1][0]
        self.assertEqual(num(row["Ø Jahr"]), 32)
        self.assertEqual(num(row["Abgegeben"]), 0)
        self.assertEqual(projected_marks(root), [])
        before = datetime(2026, 12, 31, 22, 30, tzinfo=timezone.utc)
        with frozen(before):
            root = self.listing()
        row = table(root)[1][0]
        self.assertEqual(num(row["Abgegeben"]), 32)
        self.assertEqual(projected_marks(root), [])

    def test_a_projected_mean_is_not_marked(self) -> None:
        self.means_item("P-1")
        self.item("P-2", quantity=3)
        item = self.item("P-3", quantity=3)
        self.enter(item, 2026, 2, 6)
        root = self.listing()
        by_article = {r["Artikelnr."].text(): r for r in table(root)[1]}
        self.assertIsNotNone(num(by_article["P-3"]["Ø Jahr"]))
        self.assertEqual(projected_marks(root), [])
        self.assertNotIn("projected", by_article["P-3"]["Ø Jahr"].classes)
        self.assertNotIn("projected", by_article["P-3"]["Reichweite"].classes)


BULK = "/inventory/end-products/bulk/"
INTERMEDIATES = "/inventory/intermediates/"
CHEMICALS = "/inventory/chemicals/"
HTMX = {"HTTP_HX_REQUEST": "true"}
DELIVERY_COOKIE = "delivery-list-view"
VIEWS = (None, "table", "details")


class SectionTabTests(ListCase):
    """The tabs of the lab stock in the menu band, and the old section
    tabs that are gone (Batch list)."""

    TABS = [("Zwischenprodukte", INTERMEDIATES),
            ("Handelschemikalien", CHEMICALS), ("Chargen", BATCHES),
            ("Alle Gefäße", VESSELS)]
    LISTS = [INTERMEDIATES, CHEMICALS, BATCHES, VESSELS]
    OTHERS = [LIST, BULK, DELIVERIES]

    def tabs(self, path: str):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return band_tabs(page(response))

    def test_the_four_lists_of_the_lab_stock_carry_its_tabs(self) -> None:
        """Requirement: Batch list (the lab stock's lists, the batch list
        among them, carry the tabs `Zwischenprodukte`, `Handelschemikalien`,
        `Chargen` and `Alle Gefäße` in the menu band, each with its
        count, and mark their own as current)."""
        self.vessel("CH-0012", flask=True)
        self.vessel("Acetophenone", source="bought")
        self.vessel("Benzaldehyde", source="bought", unit="g")
        for path in self.LISTS:
            with self.subTest(path=path):
                found = self.tabs(path)
                self.assertEqual([(a, b) for a, b, _, _ in found], self.TABS)
                self.assertEqual(
                    [current for _, _, _, current in found],
                    ["page" if href == path else None
                     for _, href in self.TABS])
                self.assertEqual([count for _, _, count, _ in found],
                                 [1, 2, 3, 3])

    def test_the_badges_do_not_follow_the_filters(self) -> None:
        self.vessel("CH-0012", flask=True)
        self.vessel("Acetophenone", source="bought")
        for path, query in ((INTERMEDIATES, "?q=nothing"),
                            (CHEMICALS, "?q=nothing"),
                            (BATCHES, "?q=nothing"),
                            (VESSELS, "?flask=1")):
            with self.subTest(path=path):
                self.assertEqual(self.tabs(path + query), self.tabs(path))

    def test_the_end_product_lists_carry_the_layers_instead(self) -> None:
        for path in self.OTHERS:
            with self.subTest(path=path):
                found = self.tabs(path)
                self.assertEqual([label for label, _, _, _ in found],
                                 ["Gebinde", "Bulk", "Artikel", "Lieferungen"])

    def test_english_tabs(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        found = self.tabs(BATCHES)
        self.assertEqual([label for label, _, _, _ in found],
                         ["Intermediates", "Commercial chemicals",
                          "Batches", "All vessels"])
        self.assertEqual(
            band_nav(page(self.client.get(BATCHES))).get("aria-label"),
            "Lab stock")


class OldAddressTests(InventoryCase):
    """The old `/inventory/bulk/` addresses are gone."""

class BatchListTests(InventoryCase):

    def listing(self, query: str = ""):
        response = self.client.get(BATCHES + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def rows(self, query: str = "") -> dict[str, dict]:
        """The rows by the batch as it shows."""
        header, rows = table(self.listing(query))
        return {r["Charge"].text(): r for r in rows}

    def numbers(self, query: str = "") -> list[str]:
        header, rows = table(self.listing(query))
        return [r["Charge"].text() for r in rows]

    def test_columns(self) -> None:
        self.batch()
        self.assertEqual(table(self.listing())[0], BATCHES_DE)

    def test_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.batch()
        self.assertEqual(table(self.listing())[0], BATCHES_EN)

    def test_the_name_and_the_stock_are_strong(self) -> None:
        self.batch()
        root = self.listing()
        self.assertEqual(strong_columns(root),
                         (["Name", "Bestand"], ["Name", "Bestand"]))
        cell = table(root)[1][0]["Name"]
        self.assertTrue(cell.get("title"))
        self.assertIn(cell.get("title"), cell.text())

    def test_batches_of_either_source(self) -> None:
        """Scenario: Batches of either source."""
        from . import make_batch, make_task, make_vessel, past
        make_notebook("AE-1", self.kl)
        self.item("CH-0012", name="Zimtsäure")
        task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        made = make_batch(
            self.kl, "CH-0012", number="KL0412", date=date(2026, 10, 30),
            task_step=task.steps.get(), journal_entry=entry_of("AE-1/9"),
            yield_amount="2", yield_unit="g")
        make_vessel(self.kl, made, unit="g", amount="2")
        bought = make_batch(
            self.kl, "Acetophenone", source="bought", supplier="sigma",
            supplier_batch="MKCK1234", date=date(2026, 11, 2))
        header, rows = table(self.listing())
        self.assertEqual([r["Charge"].text() for r in rows],
                         ["MKCK1234", "KL0412"])
        first, second = rows
        self.assertEqual(first["Artikelnr."].text(), "")
        self.assertEqual(first["Herkunft"].text(), "gekauft · Sigma")
        self.assertEqual(first["Bestand"].text(), "–")
        self.assertEqual([a.get("href") for a in first["Charge"].find_all(
            "a")], [batch_url(bought)])
        self.assertEqual(second["Artikelnr."].text(), "CH-0012")
        self.assertEqual(second["Herkunft"].text(),
                         f"hergestellt · {task.number}")
        self.assertEqual([a.get("href") for a in second["Herkunft"].find_all(
            "a")], [f"/tasks/{task.number}/"])
        self.assertEqual(second["Laborjournal"].text(), "AE-1/9")
        self.assertEqual([a.get("href") for a in second[
            "Laborjournal"].find_all("a")], ["/journal/AE-1/"])
        self.assertEqual(second["Datum"].text(), "30.10.2026")
        self.assertTrue(has_amount(second["Ausbeute"].text(), "2", "g"))
        self.assertTrue(has_amount(second["Bestand"].text(), "2", "g"))
        self.assertEqual([a.get("href") for a in second["Charge"].find_all(
            "a")], [batch_url(made)])
        self.assertEqual(second["Name"].text(), "Zimtsäure")
        self.assertEqual([a.get("href") for a in second["Name"].find_all(
            "a")], [f"/registry/substances/{made.substance_id}/"])

    def test_the_source_and_the_supplier(self) -> None:
        self.batch("X-1", number="B-M", source="made")
        self.batch("X-1", source="bought", supplier_batch="B-B")
        self.batch("X-1", source="bought", supplier="sigma",
                   supplier_batch="B-S")
        rows = self.rows()
        self.assertEqual(rows["B-M"]["Herkunft"].text(), "hergestellt")
        self.assertEqual(rows["B-B"]["Herkunft"].text(), "gekauft")
        self.assertEqual(rows["B-S"]["Herkunft"].text(), "gekauft · Sigma")

    def test_the_source_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.batch("X-1", number="B-M", source="made")
        self.batch("X-1", source="bought", supplier="sigma",
                   supplier_batch="B-S")
        rows = {r["Batch"].text(): r for r in table(self.listing())[1]}
        self.assertEqual(rows["B-M"]["Source"].text(), "made")
        self.assertEqual(rows["B-S"]["Source"].text(), "bought · Sigma")

    def test_a_made_batch_without_a_step_names_no_task(self) -> None:
        self.batch("X-1", number="B-M")
        row = self.rows()["B-M"]
        self.assertEqual(row["Herkunft"].text(), "hergestellt")
        self.assertEqual(row["Herkunft"].find_all("a"), [])

    def test_a_bought_batch_without_a_supplier_batch_shows_its_id(
            self) -> None:
        batch = self.batch("X-1", source="bought", supplier="sigma")
        self.assertIn(f"#{batch.pk}", self.rows())

    def test_batches_of_an_intermediate_have_no_article_number(self) -> None:
        self.item("CH-0012", name="Zimtsäure")
        self.batch("Acetophenone", number="B-I")
        self.batch("CH-0012", source="bought", supplier="sigma",
                   supplier_batch="B-C")
        rows = self.rows()
        self.assertEqual(rows["B-I"]["Artikelnr."].text(), "")
        self.assertEqual(rows["B-C"]["Artikelnr."].text(), "CH-0012")

    def test_the_article_of_an_article_without_a_number_is_empty(
            self) -> None:
        self.item(None, "Ohne Nummer")
        self.batch("Ohne Nummer", number="B-N")
        self.assertEqual(self.rows()["B-N"]["Artikelnr."].text(), "")

    def test_the_stock_is_the_amount_in_the_open_vessels_by_unit(
            self) -> None:
        from . import make_vessel
        batch = self.batch("X-1", number="B-S")
        make_vessel(self.kl, batch, unit="g", amount="1", flask=True)
        make_vessel(self.kl, batch, unit="g", amount="0.5", location="place-a")
        make_vessel(self.kl, batch, unit="mg", amount="30", location="place-b")
        make_vessel(self.kl, batch, unit="mg", amount="0", location="place-c")
        text = self.rows()["B-S"]["Bestand"].text()
        self.assertTrue(has_amount(text, "1,5", "g"), text)
        self.assertTrue(has_amount(text, "30", "mg"), text)

    def test_a_batch_with_only_used_up_vessels_shows_a_dash(self) -> None:
        from . import make_vessel
        batch = self.batch("X-1", number="B-U")
        make_vessel(self.kl, batch, amount="0")
        self.assertEqual(self.rows()["B-U"]["Bestand"].text(), "–")

    def test_the_yield_shows_three_places_rounded_half_up(self) -> None:
        self.batch("X-1", number="B-1", yield_amount="7.4085",
                   yield_unit="mg")
        self.assertTrue(has_amount(self.rows()["B-1"]["Ausbeute"].text(),
                                   "7,409", "mg"))

    def test_rows_are_ordered_by_date_newest_first_and_undated_last(
            self) -> None:
        self.batch("X-1", number="B-OLD", date=date(2020, 1, 1))
        self.batch("X-1", number="B-NEW", date=date(2026, 5, 1))
        self.batch("X-1", number="B-NONE1")
        self.batch("X-1", number="B-NONE2")
        self.batch("X-1", number="B-MID", date=date(2025, 1, 1))
        self.assertEqual(self.numbers(), ["B-NEW", "B-MID", "B-OLD",
                                          "B-NONE2", "B-NONE1"])

    def test_every_batch_is_listed_with_or_without_vessels(self) -> None:
        self.batch("X-1", number="B-1")
        self.vessel("X-2", number="B-2")
        self.assertEqual(sorted(self.numbers()), ["B-1", "B-2"])

    def test_searching_batches(self) -> None:
        """Scenario: Searching batches."""
        self.batch("CH-0012", number="KL0412", date=date(2026, 10, 30))
        self.batch("Acetophenone", source="bought", supplier="sigma",
                   supplier_batch="MKCK1234", date=date(2026, 11, 2))
        self.assertEqual(self.numbers("?q=kl04"), ["KL0412"])
        self.assertEqual(self.numbers("?q=sigma"), ["MKCK1234"])

    def test_the_search_covers_number_supplier_batch_supplier_and_substance(
            self) -> None:
        self.batch("CH-0012", number="KL0412")
        self.batch("Acetophenone", source="bought", supplier="merck",
                   supplier_batch="ZZ99")
        cases = {"kl0412": ["KL0412"], "KL04": ["KL0412"],
                 "zz9": ["ZZ99"], "merck": ["ZZ99"], "MERCK": ["ZZ99"],
                 "cinnamic": ["KL0412"], "zimt": ["KL0412"],
                 "cinnamic-acid": [], "acetophenone": ["ZZ99"],
                 "nichts": []}
        for text, want in cases.items():
            with self.subTest(q=text):
                self.assertEqual(self.numbers(f"?q={quote(text)}"), want)

    def test_the_form_keeps_its_value(self) -> None:
        self.batch("X-1", number="KL1")
        self.assertEqual(field_value(self.listing("?q=kl"), "q"), "kl")

    def test_the_link_to_a_new_batch_is_for_signed_in_users(self) -> None:
        self.batch()
        self.assertIsNone(self.listing().find("a", href=NEW_BATCH))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_BATCH)
        self.assertEqual([a.text() for a in links], ["Neue Charge"])

    def test_the_english_link(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_BATCH)
        self.assertEqual([a.text() for a in links], ["New batch"])


class VesselListTests(InventoryCase):

    def listing(self, query: str = ""):
        response = self.client.get(VESSELS + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def rows(self, query: str = "") -> dict[str, dict]:
        """The rows by batch."""
        header, rows = table(self.listing(query))
        return {r["Charge"].text(): r for r in rows}

    def batches(self, query: str = "") -> list[str]:
        header, rows = table(self.listing(query))
        return [r["Charge"].text() for r in rows]

    def test_columns(self) -> None:
        self.vessel()
        self.assertEqual(table(self.listing())[0], VESSELS_DE)

    def test_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.vessel()
        self.assertEqual(table(self.listing())[0], VESSELS_EN)

    def test_a_row(self) -> None:
        self.item("CH-0012", name="Zimtsäure")
        vessel = self.vessel(
            "CH-0012", "mg", "50", number="B-1",
            location=make_place("cold-room", "Cold room",
                                label_de="Kühlraum"),
            date=date(2026, 10, 1), note="Rest")
        row = self.rows()["B-1"]
        self.assertEqual(row["Gefäß"].text(), f"#{vessel.pk}")
        self.assertEqual([a.get("href") for a in row["Gefäß"].find_all("a")],
                         [vessel_url(vessel)])
        self.assertEqual(row["Name"].text(), "Zimtsäure")
        self.assertEqual([a.get("href") for a in row["Name"].find_all("a")],
                         [f"/registry/substances/{vessel.batch.substance_id}/"])
        self.assertEqual(row["Art"].text(), "Endprodukt")
        self.assertEqual([a.get("href") for a in row["Charge"].find_all(
            "a")], [batch_url(vessel.batch)])
        self.assertEqual(row["Herkunft"].text(), "")
        self.assertTrue(has_amount(row["Menge"].text(), "50", "mg"))
        self.assertEqual(row["Ort"].text(), "Kühlraum")
        self.assertEqual(row["Datum"].text(), "01.10.2026")
        for gone in ("Artikelnr.", "Angebrochen", "Bemerkung"):
            self.assertNotIn(gone, row)
        self.assertNotIn("Rest", [cell.text() for cell in row.values()])
        self.assertNotIn("CH-0012", [cell.text() for cell in row.values()])

    def test_the_name_and_the_amount_are_strong(self) -> None:
        self.item("CH-0012", name="Zimtsäure")
        self.vessel("CH-0012", "mg", "50", number="B-1")
        root = self.listing()
        self.assertEqual(strong_columns(root),
                         (["Name", "Menge"], ["Name", "Menge"]))

    def test_the_names_are_not_cut(self) -> None:
        """Requirement: Vessel list (names are shown whole): neither
        the header nor a cell of the name column carries the class that
        the stylesheet caps with an ellipsis."""
        self.item("CH-0012", name="9,10-Dihydro-9,10-ethanoanthracen-11,"
                  "12-dicarbonsäureanhydrid")
        self.vessel("CH-0012", "mg", "50", number="B-1")
        root = self.listing()
        cell = table(root)[1][0]["Name"]
        self.assertIn("dicarbonsäureanhydrid", cell.text())
        self.assertNotIn("col-name", cell.classes)
        self.assertNotIn("col-name",
                         root.find(id="item-head").find_all("th")[1].classes)

    def test_the_source_is_the_task_or_the_supplier(self) -> None:
        """Requirement: Vessel list (for a made batch the number of the
        task that made it, linking to the task's page, and for a bought
        one its supplier, empty when the batch names neither)."""
        from . import make_batch, make_task, make_vessel, past
        self.item("CH-0012", name="Zimtsäure")
        task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        made = make_batch(self.kl, "CH-0012", number="B-T",
                          task_step=task.steps.get())
        make_vessel(self.kl, made, unit="g", amount="2")
        self.vessel("X-1", number="B-M", source="made")
        self.vessel("X-1", source="bought", supplier_batch="B-B")
        self.vessel("X-1", source="bought", supplier="sigma",
                    supplier_batch="B-S")
        rows = self.rows()
        self.assertEqual(rows["B-T"]["Herkunft"].text(), task.number)
        self.assertEqual([a.get("href") for a in rows["B-T"][
            "Herkunft"].find_all("a")], [f"/tasks/{task.number}/"])
        self.assertEqual(rows["B-M"]["Herkunft"].text(), "")
        self.assertEqual(rows["B-B"]["Herkunft"].text(), "")
        self.assertEqual(rows["B-S"]["Herkunft"].text(), "Sigma")
        self.assertEqual(rows["B-S"]["Herkunft"].find_all("a"), [])

    def test_the_english_source_has_no_word_either(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.vessel("X-1", number="B-M", source="made")
        self.vessel("X-1", source="bought", supplier="sigma",
                    supplier_batch="B-S")
        rows = {r["Batch"].text(): r for r in table(self.listing())[1]}
        self.assertEqual(rows["B-M"]["Source"].text(), "")
        self.assertEqual(rows["B-S"]["Source"].text(), "Sigma")

    def test_the_source_sorts_as_it_shows(self) -> None:
        """The order by `source` is that of the task numbers and
        suppliers, empty cells last in either direction, not that of the
        words `gekauft` and `hergestellt`."""
        from . import make_batch, make_task, make_vessel, past
        self.item("CH-0012", name="Zimtsäure")
        task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        made = make_batch(self.kl, "CH-0012", number="B-T",
                          task_step=task.steps.get())
        make_vessel(self.kl, made, unit="g", amount="2")
        self.vessel("X-1", source="bought", supplier="zeta",
                    supplier_batch="B-S")
        self.vessel("X-1", number="B-M", source="made")
        self.assertEqual(self.batches("?sort=source"),
                         ["B-T", "B-S", "B-M"])
        self.assertEqual(self.batches("?sort=source&dir=desc"),
                         ["B-S", "B-T", "B-M"])

    def test_the_amount_shows_in_the_unit_of_the_vessel(self) -> None:
        self.vessel("X-1", "g", "1", number="B-G")
        self.vessel("X-1", "mmol", "2.5", number="B-M")
        rows = self.rows()
        self.assertTrue(has_amount(rows["B-G"]["Menge"].text(), "1", "g"))
        self.assertTrue(
            has_amount(rows["B-M"]["Menge"].text(), "2,5", "mmol"))

    def test_the_amount_shows_three_places_rounded_half_up(self) -> None:
        self.vessel("X-1", "mg", "7.4085", number="B-1")
        self.assertTrue(has_amount(self.rows()["B-1"]["Menge"].text(),
                                   "7,409", "mg"))

    def test_the_name_is_the_substances(self) -> None:
        self.vessel("X-1", "mg", "5", number="B-1")
        self.assertEqual(self.rows()["B-1"]["Name"].text(), "X-1")

    def test_rows_are_ordered_by_name_then_batch_date_then_id(self) -> None:
        beta = make_substance("beta")
        alpha = make_substance("Alpha")
        gamma = make_substance("Gamma")
        self.vessel(substance=gamma, number="B-3", date=date(2020, 1, 1))
        self.vessel(substance=beta, number="B-2")
        self.vessel(substance=beta, number="B-1", date=date(2025, 1, 1))
        self.vessel(substance=alpha, number="B-0", date=date(2026, 5, 1))
        self.vessel(substance=beta, number="B-2b")
        self.assertEqual(self.batches(),
                         ["B-0", "B-1", "B-2", "B-2b", "B-3"])

    def test_used_up_vessels(self) -> None:
        """Scenario: Used-up vessels."""
        self.vessel("X-1", "mg", "5", number="B-OPEN")
        self.vessel("X-1", "mg", "0", number="B-USED")
        self.assertEqual(self.batches(), ["B-OPEN"])
        self.assertEqual(sorted(self.batches("?empty=1")),
                         ["B-OPEN", "B-USED"])

    def test_vessels_by_kind(self) -> None:
        """Scenario: Vessels by kind."""
        self.item("CH-0012", name="Zimtsäure")
        product = self.batch("CH-0012", number="KL0412")
        intermediate = self.batch("Acetophenone", number="B-I")
        stored_product = self.vessel(batch=product, location="shelf")
        product_flask = self.vessel(batch=product, flask=True)
        intermediate_flask = self.vessel(batch=intermediate, flask=True)
        stored_intermediate = self.vessel(batch=intermediate,
                                          location="shelf")
        used_up_flask = self.vessel("Acetophenone", amount="0", flask=True)
        commercial = self.vessel("Acetophenone", source="bought",
                                 supplier="sigma", supplier_batch="B-R")

        open_vessels = (stored_product, product_flask, intermediate_flask,
                        stored_intermediate, commercial)
        cases = {
            "": open_vessels,
            "?kind=end-product": (stored_product, product_flask),
            "?kind=intermediate": (stored_intermediate, intermediate_flask),
            "?flask=1": (product_flask, intermediate_flask),
            "?kind=end-product&flask=1": (product_flask,),
            "?flask=1&empty=1": (product_flask, intermediate_flask,
                                 used_up_flask),
            "?kind=commercial": (commercial,),
            "?kind=flask": open_vessels,
        }
        for query, want in cases.items():
            with self.subTest(query=query):
                _, rows = table(self.listing(query))
                self.assertCountEqual([row["Gefäß"].text() for row in rows],
                                      [f"#{vessel.pk}" for vessel in want])

        rows = {row["Gefäß"].text(): row for row in table(self.listing())[1]}
        for vessel, kind in zip(
                open_vessels, ("Endprodukt", "Endprodukt Kolben",
                               "Zwischenprodukt Kolben", "Zwischenprodukt",
                               "Handelschemikalie")):
            with self.subTest(vessel=vessel.pk):
                self.assertEqual(rows[f"#{vessel.pk}"]["Art"].text(), kind)
        for vessel in (product_flask, intermediate_flask):
            with self.subTest(flask=vessel.pk):
                row = rows[f"#{vessel.pk}"]
                badge = row["Art"].find(cls="badge--flask")
                self.assertIsNotNone(badge)
                self.assertEqual(badge.text(), "Kolben")
                self.assertEqual(row["Ort"].text(), "")
        self.assertEqual(rows[f"#{commercial.pk}"]["Herkunft"].text(),
                         "Sigma")

    def test_another_kind_lists_every_kind(self) -> None:
        self.vessel("Acetophenone", number="B-I")
        self.vessel("Acetophenone", source="bought", supplier_batch="B-R")
        for query in ("?kind=other", "?kind=", ""):
            with self.subTest(query=query):
                self.assertEqual(sorted(self.batches(query)),
                                 ["B-I", "B-R"])

    def test_the_kind_filter_combines_with_used_up_vessels(self) -> None:
        self.vessel("Acetophenone", "mg", "0", number="B-I")
        self.vessel("Acetophenone", number="B-J")
        self.assertEqual(self.batches("?kind=intermediate"), ["B-J"])
        self.assertEqual(sorted(self.batches("?kind=intermediate&empty=1")),
                         ["B-I", "B-J"])

    def test_the_page_offers_each_kind_and_shows_the_one_in_force(
            self) -> None:
        filters = self.listing("?kind=commercial").find(id="filters")
        kind = filters.find("select", name="kind")
        self.assertIsNotNone(kind)
        self.assertCountEqual(
            [(option.get("value"), option.text())
             for option in kind.find_all("option") if option.get("value")],
            [("end-product", "Endprodukt"),
             ("intermediate", "Zwischenprodukt"),
             ("commercial", "Handelschemikalie")],
        )
        self.assertEqual(
            [option.get("value")
             for option in kind.find_all("option", selected=True)],
            ["commercial"],
        )

    def test_the_flask_checkbox_shows_whether_it_is_in_force(self) -> None:
        for query, checked in (("", False), ("?flask=1", True)):
            with self.subTest(query=query):
                filters = self.listing(query).find(id="filters")
                flask = filters.find("input", name="flask", type="checkbox")
                self.assertIsNotNone(flask)
                self.assertEqual(flask.get("value"), "1")
                self.assertEqual(flask.closest("label").text(), "Nur Kolben")
                self.assertEqual("checked" in flask.attrs, checked)

    def test_the_link_to_a_new_vessel_is_for_signed_in_users(self) -> None:
        new_vessel = "/inventory/vessels/new/"
        self.vessel()
        self.assertIsNone(self.listing().find("a", href=new_vessel))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=new_vessel)
        self.assertEqual([a.text() for a in links], ["Neues Gefäß"])


class DeliveryListTests(InventoryCase):

    def listing(self, query: str = ""):
        response = self.client.get(DELIVERIES + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def numbers(self, query: str = "") -> list[str]:
        return [link.text() for link, _ in note_blocks(self.listing(query))]

    def test_newest_date_first_then_newest_booking(self) -> None:
        item = self.item(quantity=20)
        self.deliver(item, 1, date(2026, 10, 1), number="LS-1")
        self.deliver(item, 1, date(2026, 10, 20), number="LS-2")
        self.deliver(item, 1, date(2026, 10, 20), number="LS-3")
        self.deliver(item, 1, date(2026, 10, 10), number="LS-4")
        self.assertEqual(self.numbers(), ["LS-3", "LS-2", "LS-4", "LS-1"])

    def test_the_number_links_to_the_page_of_the_note(self) -> None:
        item = self.item(quantity=20)
        note = self.deliver(item, 1, number="LS-1")
        link, _ = note_blocks(self.listing())[0]
        self.assertEqual(link.get("href"), note_url(note))

    def test_a_note_without_a_number_shows_its_id(self) -> None:
        item = self.item(quantity=20)
        note = self.deliver(item, 1)
        link, _ = note_blocks(self.listing())[0]
        self.assertEqual(link.text(), f"#{note.pk}")

    def test_a_row_holds_the_note_and_the_count_of_its_lines(self) -> None:
        first = self.item("CH-0012", name="Zimtsäure", size="10",
                          unit="umol", quantity=20)
        second = self.item("X-1", name="Anderes", size="2.5", unit="mg",
                           quantity=20)
        batch = self.batch("CH-0012", number="KL12")
        note = book_collected_note(
            self.kl, date=date(2026, 10, 15), number="LS-9",
            recipient=make_recipient("production", "Produktion"),
            lines=[delivery_line(first, 2, batch), delivery_line(second, 7)])
        header, rows = table(self.listing())
        self.assertEqual(header, ["Nummer", "Datum", "Empfänger", "Zeilen"])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["Nummer"].text(), "LS-9")
        self.assertEqual([a.get("href") for a in row["Nummer"].find_all("a")],
                         [note_url(note)])
        self.assertEqual(row["Datum"].text(), "15.10.2026")
        self.assertEqual(row["Empfänger"].text(), "Produktion")
        self.assertEqual(row["Zeilen"].text(), "2")

    def test_a_row_names_no_line(self) -> None:
        """Requirement: Delivery list (the table has no `contents`
        column: the lines, with their articles, sizes and batches, show
        in the details)."""
        first = self.item("CH-0012", name="Zimtsäure", size="10",
                          unit="umol", quantity=20)
        second = self.item("X-1", name="Anderes", size="2.5", unit="mg",
                           quantity=20)
        batch = self.batch("CH-0012", number="KL12")
        book_collected_note(self.kl, date=date(2026, 10, 15), number="LS-9",
                  recipient=make_recipient("production", "Produktion"),
                  lines=[delivery_line(first, 2, batch),
                         delivery_line(second, 7)])
        root = self.listing()
        self.assertNotIn("Inhalt", table(root)[0])
        self.assertNotIn("Contents", table(root)[0])
        rows = root.find(id="item-rows").text()
        for line in ("CH-0012", "Zimtsäure", "X-1", "Anderes", "KL12"):
            with self.subTest(line=line):
                self.assertNotIn(line, rows)
        self.assertEqual(root.find(id="item-rows").find_all("li"), [])

    def test_the_english_columns(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = self.item(quantity=20)
        self.deliver(item, 1, number="LS-1")
        self.assertEqual(table(self.listing())[0],
                         ["Number", "Date", "Recipient", "Lines"])

    def test_the_details_show_the_lines_with_their_batches(self) -> None:
        """Requirement: Delivery list (the details view shows the
        selected note as its page shows it, with its lines)."""
        first = self.item("CH-0012", name="Zimtsäure", size="10",
                          unit="umol", quantity=20)
        second = self.item("X-1", name="Anderes", size="2.5", unit="mg",
                           quantity=20)
        made = self.batch("CH-0012", number="KL12")
        bought = self.batch("X-1", source="bought", supplier="sigma",
                            supplier_batch="S-77")
        note = book_collected_note(
            self.kl, date=date(2026, 10, 15), number="LS-9",
            recipient=make_recipient("production", "Produktion"),
            lines=[delivery_line(first, 2, made),
                   delivery_line(second, 7, bought)])
        text = must_pane(self.listing(f"?selected={note.pk}")).text()
        for expected in ("LS-9", "15.10.2026", "Produktion", "CH-0012",
                         "Zimtsäure", "X-1", "Anderes", "KL12", "S-77"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_amount(text, "10", MICRO + "mol"), text)
        self.assertTrue(has_amount(text, "2,5", "mg"), text)
        self.assertTrue(has_number(text, "2"), text)
        self.assertTrue(has_number(text, "7"), text)

    def test_the_details_are_a_head_and_widgets(self) -> None:
        """The note's details: its number titles a head that links to its
        page, and its data and lines are in widgets."""
        item = self.item("CH-0012", name="Zimtsäure", quantity=20)
        note = book_collected_note(
            self.kl, date=date(2026, 10, 15), number="LS-9",
            recipient=make_recipient("production", "Produktion"),
            lines=[delivery_line(item, 2, self.batch("CH-0012"))])
        pane = must_pane(self.listing(f"?selected={note.pk}"))
        head = pane_head(pane)
        self.assertIsNotNone(head, "the pane has no head")
        title = head.find("h2", id="item-detail-title")
        self.assertIsNotNone(title, "the head has no title")
        self.assertIn("LS-9", title.text())
        self.assertEqual(title.find("a").get("href"),
                         f"/inventory/deliveries/{note.pk}/")
        found = pane_widgets(pane)
        self.assertTrue(found)
        for each in found:
            self.assertIsNotNone(each.find(cls="widget__head").find("h3"))
        for grid in record_tables(pane):
            self.assertIsNotNone(has_ancestor_class(grid, "widget"))

    def test_the_details_of_a_historical_note_show_its_lines(self) -> None:
        item = self.item("X-1", name="Anderes", quantity=50)
        note = historical_note(
            self.kl, date=date(2025, 3, 1), number="H-1",
            lines=[historical_line(item, 4)])
        root = self.listing(f"?selected={note.pk}")
        self.assertEqual(root.find(id="item-rows").find_all("li"), [])
        text = must_pane(root).text()
        for expected in ("H-1", "X-1", "Anderes"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_number(text, "4"), text)

    def test_the_marks(self) -> None:
        item = self.item("X-1", quantity=50)
        other = self.item("X-2", quantity=50)
        historical_note(
            self.kl, date=date(2025, 3, 1), number="H-1",
            lines=[historical_line(item, 1)])
        gone = historical_note(
            self.kl, date=date(2025, 3, 2), number="H-2",
            lines=[historical_line(item, 1)])
        reverse_historical(self.kl, gone, note="falsch")
        self.deliver(item, 1, date(2026, 10, 1), number="C-1")
        some = book_collected_note(
            self.kl, date=date(2026, 10, 3), number="C-3",
            lines=[delivery_line(item, 1), delivery_line(other, 1)])
        reverse(self.kl, item.movements.get(delivery_note=some,
                                            kind="delivery"),
                note="falsch")
        blocks = {link.text(): block.text()
                  for link, block in note_blocks(self.listing())}
        self.assertEqual(set(blocks), {"H-1", "H-2", "C-1", "C-3"})
        self.assertIn("nachgetragen", blocks["H-1"])
        self.assertNotIn("storniert", blocks["H-1"])
        self.assertIn("nachgetragen", blocks["H-2"])
        self.assertIn("storniert", blocks["H-2"])
        self.assertNotIn("nachgetragen", blocks["C-1"])
        self.assertNotIn("storniert", blocks["C-1"])
        self.assertNotIn("nachgetragen", blocks["C-3"])
        self.assertIn("teilweise storniert", blocks["C-3"])

    def test_a_note_with_all_lines_reversed_shows_reversed(self) -> None:
        item = self.item("X-1", quantity=50)
        other = self.item("X-2", quantity=50)
        keep = self.deliver(item, 1, date(2026, 10, 1), number="C-1")
        note = book_collected_note(
            self.kl, date=date(2026, 10, 2), number="C-2",
            lines=[delivery_line(item, 1), delivery_line(other, 1)])
        for each in (item, other):
            reverse(self.kl, each.movements.get(delivery_note=note,
                                                kind="delivery"),
                    note="falsch")
        blocks = {link.text(): block.text()
                  for link, block in note_blocks(self.listing())}
        self.assertIn("storniert", blocks["C-2"])
        self.assertNotIn("teilweise", blocks["C-2"])
        self.assertNotIn("storniert", blocks["C-1"])
        self.assertEqual(keep.number, "C-1")

    def test_deliveries_of_one_item(self) -> None:
        """Scenario: Deliveries of one item."""
        item = self.item("X-1", quantity=20)
        other = self.item("X-2", quantity=20)
        self.deliver(item, 1, date(2026, 10, 1), number="LS-1")
        self.deliver(other, 1, date(2026, 10, 2), number="LS-2")
        self.deliver(item, 1, date(2026, 10, 3), number="LS-3")
        self.assertEqual(self.numbers(f"?item={item.pk}"), ["LS-3", "LS-1"])

    def test_the_item_filter_lists_historical_notes_too(self) -> None:
        item = self.item("X-1", quantity=20)
        historical_note(
            self.kl, date=date(2025, 3, 1), number="H-1",
            lines=[historical_line(item, 1)])
        self.deliver(item, 1, date(2026, 10, 1), number="LS-1")
        self.assertEqual(self.numbers(f"?item={item.pk}"), ["LS-1", "H-1"])

    def test_text_filter(self) -> None:
        item = self.item(quantity=20)
        self.deliver(item, 1, number="LS-2026-117",
                     recipient=make_recipient("production", "Produktion"))
        self.deliver(item, 1, number="AB-1",
                     recipient=make_recipient("labor-nord", "Labor Nord"))
        self.deliver(item, 1, number="CD-2",
                     recipient=make_recipient("other", "Anderes"),
                     note="Produktion eilig")
        cases = {"ls-2026": ["LS-2026-117"], "LS-": ["LS-2026-117"],
                 "produktion": ["LS-2026-117"], "NORD": ["AB-1"],
                 "-": ["CD-2", "AB-1", "LS-2026-117"], "nichts": []}
        for text, want in cases.items():
            with self.subTest(q=text):
                self.assertEqual(self.numbers(f"?q={quote(text)}"), want)

    def test_filters_keep_their_values_in_the_form(self) -> None:
        item = self.item(quantity=20)
        self.deliver(item, 1, number="LS-1")
        root = self.listing(f"?q=ls&item={item.pk}")
        self.assertEqual(field_value(root, "q"), "ls")
        self.assertEqual(field_value(root, "item"), str(item.pk))

    def test_the_link_to_a_new_note_is_for_signed_in_users(self) -> None:
        self.assertIsNone(self.listing().find("a", href=NEW_NOTE))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_NOTE)
        self.assertEqual([a.text() for a in links], ["Neuer Lieferschein"])

    def test_open_deliveries_counted(self) -> None:
        """Scenario: Open deliveries counted."""
        item = self.item("CH-0012", quantity=20)
        batch = self.batch("CH-0012", number="KL0412")
        self.open_delivery(item, 1, date(2026, 10, 26), batch=batch)
        self.open_delivery(item, 1, date(2026, 10, 27), batch=batch)
        gone = self.open_delivery(item, 1, date(2026, 10, 28), batch=batch)
        reverse(self.kl, gone, note="falsch")
        taken = self.open_delivery(item, 1, date(2026, 10, 29), batch=batch)
        self.collect([taken], date(2026, 10, 30), number="LS-W")
        self.deliver(item, 1, date(2026, 10, 31), number="LS-1")
        (link,) = self.listing().find_all("a", href=OPEN_DELIVERIES)
        self.assertTrue(has_number(link.text(), "2"), link.text())
        reverse(self.kl, still_open()[0], note="falsch")
        (link,) = self.listing().find_all("a", href=OPEN_DELIVERIES)
        self.assertTrue(has_number(link.text(), "1"), link.text())

    def test_the_link_to_the_open_deliveries_is_for_everyone(self) -> None:
        item = self.item("CH-0012", quantity=20)
        self.open_delivery(item, 1, date(2026, 10, 26))
        self.assertEqual(len(self.listing().find_all(
            "a", href=OPEN_DELIVERIES)), 1)
        self.client.force_login(self.kl)
        self.assertEqual(len(self.listing().find_all(
            "a", href=OPEN_DELIVERIES)), 1)

    def test_a_collected_note_is_listed_with_its_lines(self) -> None:
        item = self.item("CH-0012", quantity=20)
        other = self.item("CH-0013", quantity=20)
        batch = self.batch("CH-0012", number="KL0412")
        deliveries = [
            self.open_delivery(item, 1, date(2026, 10, 26), batch=batch),
            self.open_delivery(item, 2, date(2026, 10, 27), batch=batch),
            self.open_delivery(other, 1, date(2026, 10, 27))]
        note = self.collect(deliveries, date(2026, 10, 30), number="LS-W",
                            recipient="production")
        row = row_for(self.listing(), str(note.pk)).text()
        self.assertIn("Produktion", row)
        self.assertIn("30.10.2026", row)
        counted = row.replace("LS-W", "")
        self.assertTrue(has_number(counted, "2"), row)
        self.assertFalse(has_number(counted, "3"), row)

    def test_english_link(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.client.force_login(self.kl)
        links = self.listing().find_all("a", href=NEW_NOTE)
        self.assertEqual([a.text() for a in links], ["New delivery note"])

    def test_heading_is_end_products(self) -> None:
        """Requirement: Delivery list ("`/inventory/deliveries/` SHALL list
        the delivery notes, under the heading `Endprodukte`")."""
        self.assertEqual(self.listing().find("main").find("h1").text(),
                         "Endprodukte")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(self.listing().find("main").find("h1").text(),
                         "End products")

    def test_view_cookie_and_selected(self) -> None:
        """Requirement: Delivery list ("The list shows its notes in the views
        `Tabelle` and `Details`, remembered in the cookie `delivery-list-view`,
        with one note selected by `selected=<id>`, as the item list does with
        its items")."""
        item = self.item(quantity=20)
        first = self.deliver(item, 1, date(2026, 10, 1), number="LS-1")
        second = self.deliver(item, 1, date(2026, 10, 2), number="LS-2")
        for cookie, want in ((None, "table"), ("table", "table"),
                             ("details", "details"), ("other", "table"),
                             ("", "table")):
            with self.subTest(cookie=cookie):
                if cookie is None:
                    self.client.cookies.pop(DELIVERY_COOKIE, None)
                else:
                    self.client.cookies[DELIVERY_COOKIE] = cookie
                root = self.listing()
                layout = root.find(attrs={"data-view": True})
                self.assertIsNotNone(layout)
                self.assertEqual(layout.get("data-view"), want)
                radios = {r.get("id"): r for r in root.find_all(
                    "input", type="radio", name="view")}
                self.assertEqual(
                    sorted(radios),
                    ["view-details", "view-details-wide", "view-table"])
                self.assertEqual(
                    [r.get("value") for r in radios.values()
                     if "checked" in r.attrs],
                    [want])
        for view in VIEWS:
            for query, target in (
                    ("", second),
                    (f"?selected={first.pk}", first),
                    ("?selected=999999", second),
                    (f"?q=LS-1&selected={second.pk}", first)):
                with self.subTest(view=view, query=query):
                    if view is None:
                        self.client.cookies.pop(DELIVERY_COOKIE, None)
                    else:
                        self.client.cookies[DELIVERY_COOKIE] = view
                    root = self.listing(query)
                    grid = root.find("table")
                    marked = [
                        tr for tr in grid.find("tbody").find_all("tr")
                        if tr.closest("table") is grid
                        and tr.get("aria-current") == "true"]
                    self.assertEqual(len(marked), 1)
                    self.assertEqual(
                        marked[0].get("hx-get"),
                        f"/inventory/deliveries/{target.pk}/detail/")
                    aside = root.find("main").find("aside")
                    self.assertIsNotNone(aside)
                    self.assertIsNotNone(
                        aside.find("a", href=note_url(target)))

    def test_a_note_in_the_details_view(self) -> None:
        """Scenario: A note in the details view."""
        first = self.item("CH-0013", size="100", unit="mg", quantity=20)
        second = self.item("CH-0016", size="1", unit="g", quantity=20)
        batch1 = self.batch("CH-0013", number="KL13")
        batch2 = self.batch("CH-0016", number="KL16")
        self.deliver(first, 1, date(2026, 10, 20), number="LS-2026-200")
        note = book_collected_note(
            self.kl, date=date(2026, 10, 15), number="LS-2026-156",
            recipient=make_recipient("production", "Produktion"),
            lines=[delivery_line(first, 2, batch1),
                   delivery_line(second, 3, batch2)])
        self.client.cookies[DELIVERY_COOKIE] = "details"
        root = self.listing(f"?selected={note.pk}")
        aside = root.find("main").find("aside")
        self.assertIsNotNone(aside)
        text = aside.text()
        for expected in ("LS-2026-156", "CH-0013", "KL13", "CH-0016", "KL16"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_number(text, "2"), text)
        self.assertTrue(has_number(text, "3"), text)
        self.assertIsNotNone(aside.find("a", href=note_url(note)))
        detail = f"/inventory/deliveries/{note.pk}/detail/"
        fragment = self.client.get(detail, **HTMX)
        self.assertEqual(fragment.status_code, 200)
        frag_root = page(fragment)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(frag_root.find_all(tag), [], tag)
        self.assertIn("LS-2026-156", frag_root.text())
        self.assertIsNotNone(frag_root.find("a", href=note_url(note)))
        plain = self.client.get(detail)
        self.assertIn(plain.status_code, (302, 303))
        target = urlsplit(plain["Location"])
        self.assertEqual(target.path, DELIVERIES)
        self.assertEqual(parse_qs(target.query), {"selected": [str(note.pk)]})
        self.assertEqual(
            self.client.get(
                f"/inventory/deliveries/{note.pk + 999}/detail/",
                **HTMX).status_code,
            404)
