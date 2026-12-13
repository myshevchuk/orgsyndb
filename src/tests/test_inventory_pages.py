"""Tests of the item, batch, vessel and delivery note pages (end-product-
inventory: Item page, Batch page, Vessel page, Delivery list)."""

from collections import Counter
from datetime import date
from decimal import Decimal

from inventory.bookings import (correct, correct_vessel, reverse,
                                reverse_historical, transfer, withdraw)

from django.test import override_settings

from . import (make_batch, make_category, make_order, make_place,
               make_recipient, make_vessel, page, past, run_of)
from .inventory_support import (MICRO, NEW_OPEN, InventoryCase, batch_url,
                                book_collected_note, delivery_line,
                                has_amount, has_number, historical_line,
                                historical_note, item_url, ledger,
                                movement_url, note_url, vessel_ledger,
                                vessel_url)
from .journal_support import entry_of, make_notebook
from .test_inventory_consumption_widget import quarter_figures
from .widget_support import grid, kv

QUARTERS = [(year, quarter) for year in (2024, 2025, 2026)
            for quarter in (1, 2, 3, 4)]


class PageCase(InventoryCase):

    def show(self, path: str):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return page(response)


class ItemHeadTests(PageCase):

    def test_the_heading_and_the_record(self) -> None:
        end = make_category("End products", label_de="Endprodukt")
        item = self.item("CH-0012", name="Zimtsäure", size="2.5",
                         unit="mg", quantity=7, category=end,
                         note="Zeile eins")
        root = self.show(item_url(item))
        heading = root.find("h1").text()
        self.assertIn("CH-0012", heading)
        self.assertIn("Zimtsäure", heading)
        text = root.text()
        for expected in ("Endprodukt", "Zeile eins"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_amount(text, "2,5", "mg"), text)
        hrefs = [a.get("href") for a in root.find_all("a")]
        self.assertIn(
            f"/registry/substances/{item.article.substance_id}/", hrefs)
        self.assertFalse([h for h in hrefs
                          if (h or "").startswith("/compounds/")])

    def test_the_substance_is_named_by_language(self) -> None:
        item = self.item("CH-0012")
        self.assertIn("(E)-Zimtsäure", self.show(item_url(item)).text())
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertIn("(E)-Cinnamic acid",
                      self.show(item_url(item)).text())

    def test_the_figures(self) -> None:
        item = self.means_item("CH-0012", name="Zimtsäure")
        text = self.show(item_url(item)).text()
        self.assertTrue(has_number(text, "4,5"), text)
        self.assertTrue(has_number(text, "0,7"), text)
        self.assertRegex(text, r"(?<![\d,.])18(,0)?(?![\d,])")
        self.assertTrue(has_number(text, "13"), text)

    def test_the_english_page(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = self.means_item("CH-0012")
        text = self.show(item_url(item)).text()
        self.assertIn("4.5", text)
        self.assertIn("0.7", text)

    def test_an_unknown_item_answers_404(self) -> None:
        self.assertEqual(
            self.client.get("/inventory/items/9999/").status_code, 404)

    def test_an_item_keeps_a_history(self) -> None:
        item = self.item("CH-0012")
        text = self.show(item_url(item)).text()
        self.assertIn("Angelegt", text)
        self.assertIn("KL", text)


class ChartTests(PageCase):

    def chart_item(self, article: str = "CH-0012"):
        item = self.item(article, name="Zimtsäure", quantity=40)
        self.enter(item, 2025, 1, 11)
        self.enter(item, 2025, 2, 13)
        self.enter(item, 2025, 3, 17)
        self.deliver(item, 7, date(2026, 2, 10), number="LS-1")
        self.deliver(item, 9, date(2026, 8, 20), number="LS-2")
        return item

    EXPECTED = {(2024, 1): 0, (2024, 2): 0, (2024, 3): 0, (2024, 4): 0,
                (2025, 1): 11, (2025, 2): 13, (2025, 3): 17, (2025, 4): 0,
                (2026, 1): 7, (2026, 2): 0, (2026, 3): 9, (2026, 4): 0}

    def bars(self, root) -> list[str]:
        svg = root.find("svg")
        self.assertIsNotNone(svg, "the page draws no chart")
        return [t.text() for t in svg.find_all("title")
                if t.parent is not svg]

    def test_chart_and_ledger(self) -> None:
        """Scenario: Chart and ledger."""
        root = self.show(item_url(self.chart_item()))
        titles = self.bars(root)
        self.assertEqual(len(titles), 12)
        for (year, _), total in sorted(self.EXPECTED.items()):
            matching = [t for t in titles
                        if str(year) in t and has_number(t, str(total))]
            self.assertTrue(matching, f"no bar for {year}: {total}")
            titles.remove(matching[0])
        self.assertEqual(titles, [])
        kinds = [kind for kind, _ in ledger(root)]
        self.assertEqual(kinds, ["delivery", "delivery", "opening"])

    def test_the_bars_have_distinct_titles(self) -> None:
        titles = self.bars(self.show(item_url(self.chart_item())))
        self.assertEqual(len(set(titles)), 12)

    def test_the_table_lists_the_same_values(self) -> None:
        root = self.show(item_url(self.chart_item()))
        found = quarter_figures(root)
        self.assertEqual(len(found), 12)
        triples = [tuple(int(row[name] or Decimal(0)) for name in
                         ("entered", "delivered", "total"))
                   for row in found.values()]
        expected = [(0, 0, 0)] * 4 + [(11, 0, 11), (13, 0, 13), (17, 0, 17),
                                      (0, 0, 0), (0, 7, 7), (0, 0, 0),
                                      (0, 9, 9), (0, 0, 0)]
        self.assertEqual(Counter(triples), Counter(expected))

    def test_the_mean_is_drawn_as_a_line(self) -> None:
        with_mean = self.show(item_url(self.chart_item("CH-0012")))
        item = self.item("CH-0013", quantity=40)
        self.enter_year(item, 2026, 0)
        without = self.show(item_url(item))
        tags = ("line", "polyline", "path")
        self.assertGreater(len(with_mean.find("svg").find_all(tags)),
                           len(without.find("svg").find_all(tags)))
        self.assertEqual(len(self.bars(without)), 12)

    def test_an_item_without_data_still_has_twelve_bars(self) -> None:
        root = self.show(item_url(self.item("CH-0014")))
        self.assertEqual(len(self.bars(root)), 12)


class LedgerTests(PageCase):

    def booked(self):
        item = self.item("CH-0012", quantity=10)
        filling = self.filling(item, 4, note="Charge 7")
        delivery = self.deliver_movement(item, 2)
        correction = correct(self.kl, item, count=9, note="gezählt")
        return item, filling, delivery, correction

    def test_the_movements_come_newest_first(self) -> None:
        item, *_ = self.booked()
        kinds = [kind for kind, _ in ledger(self.show(item_url(item)))]
        self.assertEqual(kinds, ["correction", "delivery", "filling",
                                 "opening"])

    def test_booking_order_decides_not_the_date(self) -> None:
        item = self.item("CH-0012", quantity=10)
        self.deliver(item, 1, date(2026, 10, 15), number="LS-LATE")
        self.deliver(item, 2, date(2026, 8, 1), number="LS-EARLY")
        rows = ledger(self.show(item_url(item)))
        self.assertEqual([kind for kind, _ in rows],
                         ["delivery", "delivery", "opening"])
        self.assertIn("LS-EARLY", rows[0][1].text())
        self.assertIn("LS-LATE", rows[1][1].text())

    def test_a_row_shows_the_booking(self) -> None:
        item = self.item("CH-0012", quantity=10)
        self.deliver(item, 2, date(2026, 10, 15), number="LS-9",
                     recipient=make_recipient("Production",
                                              label_de="Produktion"),
                     note="Eilig", user=self.ae)
        _, row = ledger(self.show(item_url(item)))[0]
        text = row.text()
        for expected in ("15.10.2026", "AE", "LS-9", "Produktion", "Eilig"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_number(text, "2"), text)
        self.assertTrue(has_number(text, "8"), text)

    def test_notes_and_counts_of_the_other_kinds(self) -> None:
        item, *_ = self.booked()
        rows = dict(ledger(self.show(item_url(item))))
        self.assertIn("gezählt", rows["correction"].text())
        self.assertTrue(has_number(rows["correction"].text(), "9"))
        self.assertIn("Charge 7", rows["filling"].text())
        self.assertTrue(has_number(rows["filling"].text(), "14"))
        self.assertTrue(has_number(rows["opening"].text(), "10"))
        self.assertIn("KL", rows["opening"].text())

    def test_a_reversed_movement_is_marked(self) -> None:
        item, filling, delivery, _ = self.booked()
        reverse(self.kl, delivery, note="falsch gebucht")
        rows = ledger(self.show(item_url(item)))
        self.assertEqual([kind for kind, _ in rows],
                         ["reversal", "correction", "delivery", "filling",
                          "opening"])
        by_kind = {kind: row for kind, row in rows}
        self.assertIn("storniert", by_kind["delivery"].text())
        self.assertNotIn("storniert", by_kind["filling"].text())
        self.assertIn("falsch gebucht", by_kind["reversal"].text())

    def test_the_actions_of_a_signed_in_user(self) -> None:
        item, filling, delivery, correction = self.booked()
        self.assertFalse(self.actions(item))
        self.client.force_login(self.kl)
        links = self.actions(item)
        self.assertEqual(links, {
            "Abgabe buchen": f"{NEW_OPEN}?item={item.pk}",
            "Abfüllen": item_url(item, "fill"),
            "Bestand korrigieren": item_url(item, "correct"),
            "Verbrauch nachtragen": item_url(item, "consumption"),
            "Bearbeiten": item_url(item, "edit")})
        reversals = self.reversals(item)
        self.assertEqual(
            sorted(reversals), sorted([movement_url(filling),
                                       movement_url(delivery)]))

    def test_a_reversed_movement_offers_no_reversal(self) -> None:
        item, filling, delivery, _ = self.booked()
        reverse(self.kl, delivery, note="falsch")
        self.client.force_login(self.kl)
        self.assertEqual(self.reversals(item), [movement_url(filling)])

    def test_english_links(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item, *_ = self.booked()
        self.client.force_login(self.kl)
        self.assertEqual(
            set(self.actions(item)),
            {"Book delivery", "Fill", "Correct count", "Enter consumption",
             "Edit"})

    def actions(self, item) -> dict[str, str]:
        wanted = {"Abgabe buchen", "Abfüllen", "Bestand korrigieren",
                  "Verbrauch nachtragen", "Bearbeiten", "Book delivery",
                  "Fill", "Correct count", "Enter consumption", "Edit"}
        root = self.show(item_url(item))
        return {a.text(): a.get("href") for a in root.find_all("a")
                if a.text() in wanted}

    def reversals(self, item) -> list[str]:
        root = self.show(item_url(item))
        return [a.get("href") for a in root.find_all("a")
                if a.get("href", "").endswith("/reverse/")
                and "/movements/" in a.get("href", "")]


class ItemHistoryTests(PageCase):

    def test_a_change_is_in_the_history(self) -> None:
        item = self.item("CH-0012", note="alt")
        self.client.force_login(self.ae)
        self.client.post(item_url(item, "edit"), {
            "note": "neu", "status": "active",
            "stocked_on": "2019-01-02"})
        text = self.show(item_url(item)).text()
        for expected in ("alt", "neu", "AE", "KL", "Angelegt"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertLess(text.find("neu"), text.rfind("Angelegt"))


class VesselPageTests(PageCase):

    def filled(self):
        item = self.item("CH-0012", size="10", unit="umol", quantity=0)
        vessel = self.vessel(
            "CH-0012", "mg", "50", number="B-1",
            location=make_place("Cold room", label_de="Kühlraum"),
            date=date(2026, 10, 1), note="Rest")
        from inventory.bookings import fill
        fill(self.kl, item, count=5, vessel=vessel)
        return item, vessel

    def test_the_record(self) -> None:
        _, vessel = self.filled()
        root = self.show(vessel_url(vessel))
        self.assertIn(f"B-1 #{vessel.pk}", root.find("h1").text())
        text = root.text()
        for expected in ("CH-0012", "B-1", "Rest"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        fields = kv(root)
        self.assertEqual(fields["Art"].text(), "Endprodukt")
        self.assertEqual(fields["Ort"].text(), "Kühlraum")
        self.assertNotIn("Behälter", fields)
        self.assertTrue(has_amount(text, "42,592", "mg"), text)
        self.assertNotIn("aufgebraucht", text)
        hrefs = [a.get("href") for a in root.find_all("a")]
        self.assertIn(batch_url(vessel.batch), hrefs)
        self.assertIn(
            f"/registry/substances/{vessel.batch.substance_id}/", hrefs)

    def test_a_flask_shows_its_kind_and_container_in_separate_rows(
            self) -> None:
        self.item("CH-0012")
        for substance, kind in (("CH-0012", "Endprodukt"),
                                ("Acetophenone", "Zwischenprodukt")):
            with self.subTest(kind=kind):
                flask = self.vessel(substance, "g", "2", flask=True)
                fields = kv(self.show(vessel_url(flask)))
                self.assertEqual(fields["Art"].text(), kind)
                self.assertIn("Behälter", fields)
                self.assertEqual(fields["Behälter"].text(), "Kolben")
                self.assertEqual(fields["Ort"].text(), "–")

    def test_the_substance_the_source_and_the_kind(self) -> None:
        self.item("CH-0012")
        commercial = self.vessel("Acetophenone", "mg", "5", source="bought",
                                 supplier="Sigma")
        root = self.show(vessel_url(commercial))
        self.assertIn(
            f"/registry/substances/{commercial.batch.substance_id}/",
            [a.get("href") for a in root.find_all("a")])
        self.assertIn("Handelschemikalie", root.text())
        self.assertNotRegex(root.text(), r"[A-Z]{2}-\d{4}")

    def test_an_intermediate(self) -> None:
        vessel = self.vessel("Acetophenone", "mg", "5", source="made")
        fields = kv(self.show(vessel_url(vessel)))
        self.assertEqual(fields["Art"].text(), "Zwischenprodukt")
        self.assertNotIn("Behälter", fields)
        self.assertEqual(fields["Ort"].text(), "–")

    def test_vessel_page_after_a_filling(self) -> None:
        """Scenario: Vessel page after a filling."""
        item, vessel = self.filled()
        rows = vessel_ledger(self.show(vessel_url(vessel)))
        self.assertEqual([kind for kind, _ in rows], ["filling", "opening"])
        newest = rows[0][1]
        self.assertIn(item_url(item),
                      [a.get("href") for a in newest.find_all("a")])
        text = newest.text()
        self.assertTrue(has_number(text, "7,408"), text)
        self.assertTrue(has_number(text, "42,592"), text)
        self.assertIn("KL", text)
        opening = rows[1][1].text()
        self.assertTrue(has_number(opening, "50"), opening)

    def test_vessel_page_after_a_transfer(self) -> None:
        """Scenario: Vessel page after a transfer."""
        flask = self.vessel("CH-0012", "g", "2", number="KL0412",
                            flask=True)
        out, into = transfer(self.kl, flask, amount=Decimal("1.5"),
                             location=make_place("Fridge 2"))
        rows = vessel_ledger(self.show(vessel_url(flask)))
        self.assertEqual([kind for kind, _ in rows],
                         ["transfer_out", "opening"])
        self.assertIn(vessel_url(into.vessel),
                      [a.get("href") for a in rows[0][1].find_all("a")])
        back = vessel_ledger(self.show(vessel_url(into.vessel)))
        self.assertEqual([kind for kind, _ in back], ["transfer_in"])
        self.assertIn(vessel_url(flask),
                      [a.get("href") for a in back[0][1].find_all("a")])
        self.assertEqual(out.transferred, into)

    def test_a_withdrawal_names_its_order_stage_and_run(self) -> None:
        """Requirement: Inventory pages (a withdrawal names the order,
        stage and run it was booked into)."""
        plain = make_order(self.kl, "Aspirin", stages=2, started=past(1))
        vessel = self.vessel("CH-0012", "g", "2")
        withdraw(self.kl, vessel, run=run_of(plain.stages.get(position=2)),
                 amount=Decimal("0.5"))
        (row,) = [row for kind, row in vessel_ledger(
            self.show(vessel_url(vessel))) if kind == "withdrawal"]
        self.assertIn(f"/orders/{plain.number}/",
                      [a.get("href") for a in row.find_all("a")])
        self.assertIn(plain.number, row.text())
        self.assertIn("Stufe 2", row.text())
        self.assertIn("Ansatz 1", row.text())

    def test_a_reversal_names_the_movement_it_reverses(self) -> None:
        from inventory.bookings import reverse_withdrawal
        plain = make_order(self.kl, "Aspirin", stages=1, started=past(1))
        vessel = self.vessel("CH-0012", "g", "2")
        taken = withdraw(self.kl, vessel, run=run_of(plain.stages.get()),
                         amount=Decimal("0.5"))
        reverse_withdrawal(self.kl, taken)
        rows = vessel_ledger(self.show(vessel_url(vessel)))
        self.assertEqual([kind for kind, _ in rows],
                         ["reversal", "withdrawal", "opening"])
        self.assertIn("Entnahme", rows[0][1].text())

    def test_a_remainder_is_listed(self) -> None:
        from inventory.bookings import close_flasks, transfer
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        from .order_support import make_product_batch
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        close_flasks(self.kl, order, "ended", None)
        rows = vessel_ledger(self.show(vessel_url(flask)))
        self.assertEqual([kind for kind, _ in rows],
                         ["remainder", "transfer_out", "opening"])
        self.assertIn("aufgebraucht", self.show(vessel_url(flask)).text())

    def test_a_used_up_vessel_is_marked(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "5")
        correct_vessel(self.kl, vessel, amount=Decimal("0"), note="leer")
        text = self.show(vessel_url(vessel)).text()
        self.assertIn("aufgebraucht", text)

    def test_the_amount_shows_in_the_unit_of_the_vessel(self) -> None:
        vessel = self.vessel("X-1", "mmol", "2.5")
        self.assertTrue(has_amount(self.show(vessel_url(vessel)).text(),
                                   "2,5", "mmol"))

    def test_corrections_and_reversals_are_listed(self) -> None:
        item, vessel = self.filled()
        correct_vessel(self.kl, vessel, amount=Decimal("40"),
                       note="nachgewogen")
        reverse(self.kl, item.movements.get(kind="filling"), note="doppelt")
        rows = vessel_ledger(self.show(vessel_url(vessel)))
        self.assertEqual([kind for kind, _ in rows],
                         ["reversal", "correction", "filling", "opening"])
        self.assertIn("nachgewogen", rows[1][1].text())

    def test_the_actions_of_a_signed_in_user(self) -> None:
        vessel = self.vessel()
        root = self.show(vessel_url(vessel))
        self.assertIsNone(root.find("a", href=vessel_url(vessel, "correct")))
        self.assertIsNone(root.find("a", href=vessel_url(vessel, "edit")))
        self.client.force_login(self.kl)
        root = self.show(vessel_url(vessel))
        self.assertEqual([a.text() for a in root.find_all(
            "a", href=vessel_url(vessel, "correct"))], ["Korrigieren"])
        self.assertEqual([a.text() for a in root.find_all(
            "a", href=vessel_url(vessel, "edit"))], ["Bearbeiten"])

    def test_the_vessel_keeps_a_history(self) -> None:
        vessel = self.vessel()
        self.assertIn("Angelegt", self.show(vessel_url(vessel)).text())

    def test_an_unknown_vessel_answers_404(self) -> None:
        self.assertEqual(
            self.client.get("/inventory/vessels/9999/").status_code,
            404)


class BatchPageTests(PageCase):

    def test_a_made_batch(self) -> None:
        make_notebook("AE-1", self.kl)
        self.item("CH-0012", name="Zimtsäure")
        order = make_order(self.kl, "CH-0012", stages=2, started=past(1))
        step = order.stages.get(position=2)
        batch = make_batch(
            self.kl, "CH-0012", number="KL0412", date=date(2026, 10, 30),
            note="Rest", run=run_of(step), journal_entry=entry_of("AE-1/9"),
            yield_amount="2", yield_unit="g")
        root = self.show(batch_url(batch))
        self.assertIn("KL0412", root.find("h1").text())
        text = root.text()
        for expected in ("CH-0012", "Zimtsäure", "hergestellt", "AE-1/9",
                         "30.10.2026", "Rest"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertRegex(text, rf"{order.number}\W+Stufe 2\W+Ansatz 1")
        self.assertTrue(has_amount(text, "2", "g"), text)
        hrefs = [a.get("href") for a in root.find_all("a")]
        for href in (f"/registry/substances/{batch.substance_id}/",
                     "/journal/AE-1/", f"/orders/{order.number}/"):
            with self.subTest(href=href):
                self.assertIn(href, hrefs)

    def test_a_bought_batch(self) -> None:
        batch = make_batch(
            self.kl, "Acetophenone", source="bought", supplier="Sigma",
            supplier_article_number="C80857", supplier_batch="MKCK1234",
            date=date(2026, 11, 2))
        root = self.show(batch_url(batch))
        self.assertIn("MKCK1234", root.find("h1").text())
        text = root.text()
        for expected in ("gekauft", "Sigma", "C80857", "MKCK1234",
                         "02.11.2026"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertNotRegex(text, r"[A-Z]{2}-\d{4}")

    def test_a_field_without_a_value_shows_a_dash(self) -> None:
        batch = make_batch(self.kl, "Acetophenone", number="KL1")
        self.assertIn("–", self.show(batch_url(batch)).text())

    def test_a_batch_without_a_number_shows_its_id(self) -> None:
        batch = make_batch(self.kl, "Acetophenone", source="bought")
        self.assertIn(f"#{batch.pk}", self.show(batch_url(batch)).find(
            "h1").text())

    def test_the_vessels_open_ones_first_then_by_id(self) -> None:
        self.item("CH-0012")
        batch = make_batch(self.kl, "CH-0012", number="KL0412")
        used = make_vessel(self.kl, batch, unit="mg", amount="0",
                           location="Place A")
        first = make_vessel(self.kl, batch, unit="g", amount="1",
                            location=make_place("B"))
        second = make_vessel(self.kl, batch, unit="mg", amount="30",
                             flask=True)
        root = self.show(batch_url(batch))
        hrefs = [a.get("href") for a in root.find("main").find_all("a")
                 if a.get("href", "").startswith("/inventory/vessels/")
                 and a.get("href").rstrip("/").split("/")[-1].isdigit()]
        self.assertEqual(hrefs, [vessel_url(first), vessel_url(second),
                                 vessel_url(used)])
        rows = {a.text(): a.closest("tr") for a in root.find_all("a")
                if a.get("href") in hrefs}
        self.assertEqual(sorted(rows), sorted(
            f"#{v.pk}" for v in (used, first, second)))
        self.assertIn("aufgebraucht", rows[f"#{used.pk}"].text())
        self.assertNotIn("aufgebraucht", rows[f"#{first.pk}"].text())
        self.assertIn("B", rows[f"#{first.pk}"].text())
        self.assertTrue(has_amount(rows[f"#{first.pk}"].text(), "1", "g"))
        _, vessel_rows = grid(root.find("table", id="batch-vessels"))
        stored_kind, flask_kind, used_kind = (
            row["Art"] for row in vessel_rows)
        self.assertEqual(stored_kind.text(), "Endprodukt")
        self.assertEqual(flask_kind.text(), "Endprodukt Kolben")
        badge = flask_kind.find(cls="badge--flask")
        self.assertIsNotNone(badge)
        self.assertEqual(badge.text(), "Kolben")
        self.assertEqual(
            [cell.get("data-sort")
             for cell in (stored_kind, flask_kind, used_kind)],
            ["Endprodukt"] * 3,
        )

    def test_where_a_batch_went(self) -> None:
        """Scenario: Where a batch went."""
        item = self.item("CH-0012", size="10", unit="umol", quantity=0)
        batch = make_batch(self.kl, "CH-0012", number="KL0412")
        flask = make_vessel(self.kl, batch, unit="mg", amount="2000",
                            flask=True)
        from inventory.bookings import fill
        fill(self.kl, item, count=5, vessel=flask)
        _out, into = transfer(self.kl, flask, amount=Decimal("1992.592"),
                              location=make_place("Fridge 2"))
        root = self.show(batch_url(batch))
        hrefs = [a.get("href") for a in root.find("main").find_all("a")
                 if a.get("href") in (vessel_url(flask),
                                      vessel_url(into.vessel))]
        self.assertEqual(hrefs[:2], [vessel_url(into.vessel),
                                     vessel_url(flask)])
        flask_row = next(a for a in root.find_all("a")
                         if a.get("href") == vessel_url(flask)
                         ).closest("tr")
        self.assertIn("aufgebraucht", flask_row.text())
        rows = [a.closest("tr") for a in root.find_all("a")
                if a.get("href") == item_url(item)]
        filling = next(row for row in rows if row is not None
                       and f"#{flask.pk}" in row.text())
        self.assertTrue(has_number(filling.text(), "5"), filling.text())
        self.assertIn(f"#{flask.pk}", filling.text())

    def test_fillings_newest_first_and_a_reversed_one_marked(self) -> None:
        first = self.item("CH-0012", size="10", unit="umol", quantity=0)
        second = self.item("CH-0012", size="50", unit="umol", quantity=0)
        vessel = self.vessel("CH-0012", "g", "2")
        from inventory.bookings import fill
        one = fill(self.kl, first, count=1, vessel=vessel,
                   date=date(2026, 10, 1))
        fill(self.kl, second, count=1, vessel=vessel,
             date=date(2026, 10, 20))
        reverse(self.kl, one, note="doppelt")
        root = self.show(batch_url(vessel.batch))
        rows = [a.closest("tr") for a in root.find("main").find_all("a")
                if a.get("href") in (item_url(first), item_url(second))]
        rows = [r for r in rows
                if r is not None and f"#{vessel.pk}" in r.text()]
        hrefs = [[a.get("href") for a in r.find_all("a")
                  if a.get("href") in (item_url(first), item_url(second))][0]
                 for r in rows]
        self.assertEqual(hrefs, [item_url(second), item_url(first)])
        self.assertNotIn("storniert", rows[0].text())
        self.assertIn("storniert", rows[1].text())

    def test_the_actions_of_a_signed_in_user(self) -> None:
        batch = make_batch(self.kl, "CH-0012", number="KL0412")
        root = self.show(batch_url(batch))
        self.assertIsNone(root.find("a", href=batch_url(batch, "edit")))
        self.assertIsNone(root.find(
            "a", href=batch_url(batch, "vessels/new")))
        self.client.force_login(self.kl)
        root = self.show(batch_url(batch))
        self.assertEqual([a.text() for a in root.find_all(
            "a", href=batch_url(batch, "edit"))], ["Bearbeiten"])
        self.assertEqual([a.text() for a in root.find_all(
            "a", href=batch_url(batch, "vessels/new"))], ["Neues Gefäß"])

    def test_the_batch_keeps_a_history(self) -> None:
        batch = make_batch(self.kl, "CH-0012", number="KL0412")
        self.assertIn("Angelegt", self.show(batch_url(batch)).text())

    def test_the_order_and_the_batch_link_each_other(self) -> None:
        """production-planning, Batches of orders (a batch from a step)."""
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        batch = make_batch(self.kl, "CH-0012", number="KL0412",
                           run=run_of(order.stages.get()))
        self.assertIn(f"/orders/{order.number}/", [
            a.get("href") for a in self.show(batch_url(batch)).find_all("a")])
        self.assertIn(batch_url(batch), [
            a.get("href") for a in self.show(
                f"/orders/{order.number}/").find_all("a")])

    def test_a_batch_without_a_step_links_no_order(self) -> None:
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        batch = make_batch(self.kl, "CH-0012", number="KL0412")
        self.assertNotIn(f"/orders/{order.number}/", [
            a.get("href") for a in self.show(batch_url(batch)).find_all("a")])
        self.assertNotIn(batch_url(batch), [
            a.get("href") for a in self.show(
                f"/orders/{order.number}/").find_all("a")])

    def test_an_unknown_batch_answers_404(self) -> None:
        self.assertEqual(
            self.client.get("/inventory/batches/9999/").status_code,
            404)


class ItemPageVesselTests(PageCase):
    """Requirement: Item page (its bulk: the open vessels of its
    substance, each with its batch and amount and linking to its
    page)."""

    def test_the_open_vessels_with_their_batches(self) -> None:
        item = self.item("CH-0012", size="10", unit="umol")
        open_one = self.vessel("CH-0012", "mg", "50", number="B-7")
        flask = self.vessel("CH-0012", "g", "2", number="B-8", flask=True)
        used = self.vessel("CH-0012", "mg", "0", number="B-USED")
        other = self.vessel("CH-0013", "mg", "20", number="B-OTHER")
        root = self.show(item_url(item))
        hrefs = [a.get("href") for a in root.find_all("a")]
        for vessel in (open_one, flask):
            with self.subTest(vessel=vessel.pk):
                self.assertIn(vessel_url(vessel), hrefs)
        for vessel in (used, other):
            with self.subTest(vessel=vessel.pk):
                self.assertNotIn(vessel_url(vessel), hrefs)
        text = root.text()
        self.assertIn("B-7", text)
        self.assertTrue(has_amount(text, "50", "mg"), text)
        self.assertTrue(has_amount(text, "2", "g"), text)


class NotePageTests(PageCase):

    def test_a_current_note(self) -> None:
        first = self.item("CH-0012", name="Zimtsäure", quantity=9)
        second = self.item("X-1", name="Anderes", size="2.5", unit="mg",
                           quantity=9)
        note = book_collected_note(
            self.kl, date=date(2026, 10, 15), number="LS-9",
            recipient=make_recipient("Production", label_de="Produktion"),
            note="Eilig",
            lines=[delivery_line(first, 2), delivery_line(second, 3)])
        root = self.show(note_url(note))
        self.assertIn("LS-9", root.find("h1").text())
        text = root.text()
        for expected in ("15.10.2026", "Produktion", "Eilig", "CH-0012",
                         "Zimtsäure", "X-1", "Anderes", "Abgabe", "KL",
                         "Angelegt"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue(has_amount(text, "10", MICRO + "mol"), text)
        self.assertTrue(has_amount(text, "2,5", "mg"), text)
        self.assertNotIn("nachgetragen", text)

    def test_a_note_without_a_number_is_shown_by_its_id(self) -> None:
        item = self.item(quantity=9)
        note = self.deliver(item, 1)
        self.assertIn(f"#{note.pk}", self.show(note_url(note)).find(
            "h1").text())

    def test_a_historical_note(self) -> None:
        item = self.item(quantity=9)
        note = historical_note(
            self.kl, date=date(2025, 3, 12), number="ALT-1",
            lines=[historical_line(item, 4)])
        text = self.show(note_url(note)).text()
        self.assertIn("nachgetragen", text)
        self.assertIn("12.03.2025", text)
        self.assertNotIn("Abgabe", text)
        reverse_historical(self.kl, note, note="doppelt erfasst")
        text = self.show(note_url(note)).text()
        self.assertIn("storniert", text)

    def test_an_unknown_note_answers_404(self) -> None:
        self.assertEqual(
            self.client.get("/inventory/deliveries/9999/").status_code,
            404)


class OpenDeliveryItemPageTests(PageCase):
    """The item page and open deliveries (end-product-inventory: Item
    page, "An open delivery in the ledger")."""

    NEW_OPEN = "/inventory/deliveries/open/new/"

    def links(self, item) -> dict[str, str]:
        return {a.text(): a.get("href")
                for a in self.show(item_url(item)).find_all("a")}

    def test_an_open_delivery_in_the_ledger(self) -> None:
        """Scenario: An open delivery in the ledger."""
        item = self.item("CH-0012", quantity=10)
        self.deliver(item, 1, date(2026, 10, 15), number="LS-9")
        movement = self.open_delivery(item, 2, date(2026, 10, 28))
        self.client.force_login(self.kl)
        root = self.show(item_url(item))
        rows = [row for kind, row in ledger(root) if kind == "delivery"]
        open_row, noted_row = rows
        self.assertIn("offen", open_row.text())
        self.assertIn("Produktion", open_row.text())
        self.assertNotIn("LS-9", open_row.text())
        self.assertIn("LS-9", noted_row.text())
        self.assertNotIn("offen", noted_row.text())
        opening = [row for kind, row in ledger(root) if kind == "opening"]
        self.assertNotIn("offen", opening[0].text())
        self.assertIsNotNone(root.find("a", href=movement_url(movement)))

    def test_an_open_delivery_and_a_delivery_for_own_use_in_the_ledger(
            self) -> None:
        """Scenario: An open delivery in the ledger (with a delivery for
        own use)."""
        item = self.item("CH-0012", quantity=10)
        open_ = self.open_delivery(item, 2, date(2026, 10, 28),
                                   recipient=make_recipient("AK Weber"))
        own = self.own_use(item, 1, date(2026, 10, 29))
        self.client.force_login(self.kl)
        root = self.show(item_url(item))
        shown = {}
        for movement in (open_, own):
            link = root.find("a", href=movement_url(movement))
            self.assertIsNotNone(link)
            self.assertEqual(link.text(), "Stornieren")
            shown[movement.pk] = link.closest("tr").text()
        self.assertIn("offen", shown[open_.pk])
        self.assertIn("AK Weber", shown[open_.pk])
        self.assertNotIn("Eigener Bedarf", shown[open_.pk])
        self.assertIn("Eigener Bedarf", shown[own.pk])
        self.assertNotIn("offen", shown[own.pk])
        self.assertNotIn("AK Weber", shown[own.pk])
        self.assertEqual(self.links(item)["Abgabe buchen"],
                         f"{self.NEW_OPEN}?item={item.pk}")

    def test_the_ledger_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = self.item("CH-0012", quantity=10)
        open_ = self.open_delivery(item, 2, date(2026, 10, 28),
                                   recipient=make_recipient("AK Weber"))
        own = self.own_use(item, 1, date(2026, 10, 29))
        self.client.force_login(self.kl)
        root = self.show(item_url(item))
        open_text = root.find("a", href=movement_url(open_)).closest(
            "tr").text()
        own_text = root.find("a", href=movement_url(own)).closest(
            "tr").text()
        self.assertIn("open", open_text)
        self.assertIn("AK Weber", open_text)
        self.assertIn("Own use", own_text)
        self.assertNotIn("open", own_text)

    def test_a_reversed_delivery_for_own_use_is_marked(self) -> None:
        item = self.item("CH-0012", quantity=10)
        own = self.own_use(item, 1, date(2026, 10, 29))
        reverse(self.kl, own, note="falsch")
        text = dict(ledger(self.show(item_url(item))))["delivery"].text()
        self.assertIn("storniert", text)
        self.assertNotIn("offen", text)

    def test_a_note_s_recipient_edit_shows_on_its_deliveries(self) -> None:
        """Scenario: A delivery takes its note's recipient (the ledger)."""
        item = self.item("CH-0012", quantity=10)
        weber = make_recipient("AK Weber")
        weber_schulz = make_recipient("AK Weber-Schulz")
        movement = self.open_delivery(item, 2, date(2026, 10, 28),
                                      recipient=weber)
        note = self.collect([movement], date(2026, 10, 30), number="LS-001")
        self.client.force_login(self.kl)
        self.client.post(note_url(note, "edit"), {
            "number": "LS-001", "recipient": str(weber_schulz.pk),
            "note": ""})
        (row,) = [row for kind, row in ledger(self.show(item_url(item)))
                  if kind == "delivery"]
        self.assertIn("AK Weber-Schulz", row.text())

    def test_a_collected_delivery_shows_its_note(self) -> None:
        item = self.item("CH-0012", quantity=10)
        movement = self.open_delivery(item, 2, date(2026, 10, 28))
        self.collect(
            [movement], date(2026, 10, 30), number="LS-W",
            recipient=make_recipient("Production", label_de="Produktion"))
        (row,) = [row for kind, row in ledger(self.show(item_url(item)))
                  if kind == "delivery"]
        self.assertIn("LS-W", row.text())
        self.assertIn("Produktion", row.text())
        self.assertNotIn("offen", row.text())

    def test_a_reversed_open_delivery_is_marked(self) -> None:
        item = self.item("CH-0012", quantity=10)
        movement = self.open_delivery(item, 2, date(2026, 10, 28))
        reverse(self.kl, movement, note="falsch")
        rows = dict(ledger(self.show(item_url(item))))
        self.assertIn("storniert", rows["delivery"].text())

    def test_the_link_to_the_open_delivery_form(self) -> None:
        item = self.item("CH-0012", quantity=10)
        self.assertNotIn("Abgabe buchen", self.links(item))
        self.client.force_login(self.kl)
        links = self.links(item)
        self.assertEqual(links["Abgabe buchen"],
                         f"{NEW_OPEN}?item={item.pk}")

    def test_the_english_link(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = self.item("CH-0012", quantity=10)
        self.client.force_login(self.kl)
        self.assertEqual(self.links(item)["Book delivery"],
                         f"{self.NEW_OPEN}?item={item.pk}")

    def test_an_item_without_an_article_number_has_no_such_link(
            self) -> None:
        item = self.item(None, "Neuverbindung 9", quantity=10)
        self.client.force_login(self.kl)
        links = self.links(item)
        self.assertNotIn("Abgabe buchen", links)
        self.assertNotIn("Artikelnr. eintragen", links)
        self.assertNotIn(self.NEW_OPEN, [h.split("?")[0]
                                         for h in links.values()])

    def test_the_form_opened_from_the_page_names_the_item(self) -> None:
        from . import field_value
        item = self.item("CH-0012", quantity=10)
        self.client.force_login(self.kl)
        root = page(self.client.get(self.links(item)[
            "Abgabe buchen"]))
        self.assertEqual(field_value(root, "item_0"), str(item.pk))
