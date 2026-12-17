"""Tests of how own use shows on the item pages and lists
(end-product-inventory: Item page, Consumption, Stock levels, Delivery
list; own use is the delivery of containers for the lab itself, see Open
deliveries)."""

from datetime import date
from typing import Any

from django.test import override_settings

from . import Element, make_recipient, page, table
from .inventory_support import (LEVELS, LIST, OPEN_DELIVERIES, FormCase,
                                fresh, has_number, item_url, movement_url)
from .test_inventory_consumption_widget import (bars_of, figures_of,
                                                quarter_figures)
from .main_lists_support import band_nav
from .test_inventory_dialogs import HTMX

DELIVERIES = "/inventory/deliveries/"
OWN_USE = {"de": "Eigener Bedarf", "en": "Own use"}


class OwnUseCase(FormCase):

    def scenario(self) -> Any:
        """An item with the entered value 5 for the second quarter of
        2025, an open delivery of 3 to ``AK Weber`` and a delivery for
        own use of 2 in it, and a delivery for own use of 1 in the
        fourth quarter of 2026."""
        item = self.item("CH-0012", quantity=30)
        self.enter(item, 2025, 2, 5)
        self.open_delivery(item, 3, date(2025, 5, 10),
                           recipient=make_recipient("AK Weber"))
        self.own_use(item, 2, date(2025, 5, 20))
        self.own_use(item, 1, date(2026, 10, 15))
        return item

    def show(self, path: str, **headers: str) -> Element:
        response = self.client.get(path, **headers)
        self.assertEqual(response.status_code, 200)
        return page(response)


class QuarterTableTests(OwnUseCase):

    def test_the_table_shows_own_use_in_a_column_of_its_own(self) -> None:
        item = self.scenario()
        found = quarter_figures(self.show(item_url(item)))
        self.assertEqual(
            {name: found[(2025, 2)].get(name) for name in
             ("entered", "delivered", "total", "own_use")},
            {"entered": 5, "delivered": 3, "total": 8, "own_use": 2})
        self.assertEqual(found[(2026, 4)].get("own_use"), 1)
        self.assertEqual(found[(2026, 4)]["total"], 0)
        self.assertEqual(found[(2026, 4)]["delivered"], 0)

    def test_a_quarter_without_own_use_shows_none(self) -> None:
        item = self.scenario()
        found = quarter_figures(self.show(item_url(item)))
        self.assertIn("own_use", found[(2025, 1)])
        for quarter, row in found.items():
            if quarter not in ((2025, 2), (2026, 4)):
                with self.subTest(quarter=quarter):
                    self.assertFalse(row["own_use"])

    def test_the_column_is_headed_as_the_spec_says(self) -> None:
        item = self.scenario()
        for language, label in OWN_USE.items():
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            with self.subTest(language=language):
                root = self.show(item_url(item))
                heads = [th.text() for th in root.find_all("th")
                         if th.get("scope") == "col"]
                self.assertIn(label, heads)

    def test_a_visitor_sees_own_use_too(self) -> None:
        item = self.scenario()
        self.client.logout()
        found = quarter_figures(self.show(item_url(item)))
        self.assertEqual(found[(2025, 2)]["own_use"], 2)

    def test_the_chart_draws_consumption_alone(self) -> None:
        item = self.scenario()
        titles = bars_of(self.show(item_url(item)))
        self.assertEqual(len(titles), 12)
        by_quarter = {title.split(":")[0]: title for title in titles}
        self.assertTrue(has_number(by_quarter["Q2 2025"], "8"),
                        by_quarter["Q2 2025"])
        self.assertTrue(has_number(by_quarter["Q4 2026"], "0"),
                        by_quarter["Q4 2026"])

    def test_the_consumption_form_shares_the_table(self) -> None:
        item = self.scenario()
        shown = quarter_figures(self.show(item_url(item)))
        for name, headers in (("page", {}), ("dialog", HTMX)):
            with self.subTest(name):
                form = self.show(item_url(item, "consumption"), **headers)
                self.assertEqual(quarter_figures(form), shown)
                self.assertEqual(figures_of(form), figures_of(
                    self.show(item_url(item))))

    def test_the_existing_columns_do_not_count_own_use(self) -> None:
        item = self.item("CH-0012", quantity=10)
        self.own_use(item, 4, date(2026, 8, 3))
        found = quarter_figures(self.show(item_url(item)))
        self.assertEqual(found[(2026, 3)]["own_use"], 4)
        self.assertEqual(
            [found[(2026, 3)][name] for name in
             ("entered", "delivered", "total")], [0, 0, 0])

    def test_a_reversed_delivery_for_own_use_leaves_the_table(self) -> None:
        from inventory.bookings import reverse
        item = self.item("CH-0012", quantity=10)
        movement = self.own_use(item, 4, date(2026, 8, 3))
        reverse(self.kl, movement, note="falsch")
        found = quarter_figures(self.show(item_url(item)))
        self.assertFalse(found[(2026, 3)]["own_use"])


class UseFigureTests(OwnUseCase):
    """The coverage and the level come from the use, consumption plus
    own use."""

    def covered_item(self) -> Any:
        """Scenario: Own use counts in the coverage alone."""
        item = self.item("CH-0012", quantity=11)
        self.enter_year(item, 2025, 2)
        for quarter in range(1, 5):
            self.own_use(item, 2, date(2025, 3 * quarter - 1, 10))
        return item

    def test_the_page_shows_the_means_of_consumption_and_the_coverage_of_use(
            self) -> None:
        item = self.covered_item()
        text = self.show(item_url(item)).text()
        self.assertTrue(has_number(text, "8,0"), text)
        self.assertTrue(has_number(text, "2,0"), text)
        self.assertTrue(has_number(text, "0,8"), text)

    def test_an_item_used_in_house_only_has_a_level_in_the_list(self) -> None:
        """Scenario: Used in-house only."""
        item = self.item("CH-0012", quantity=5)
        self.own_use(item, 3, date(2026, 10, 15))
        root = page(self.client.get(LIST))
        header, rows = table(root)
        (row,) = [r for r in rows if "CH-0012" in r[header[0]].text()]
        cell = row["Bestand"]
        self.assertIn("level-low", cell.classes)
        self.assertIn(LEVELS["low"], cell.text() + " " + (
            cell.get("title") or ""))

    def test_an_item_used_in_house_only_has_a_coverage_on_its_page(
            self) -> None:
        item = self.item("CH-0012", quantity=5)
        self.own_use(item, 3, date(2026, 10, 15))
        text = self.show(item_url(item)).text()
        self.assertTrue(has_number(text, "0,7"), text)
        self.assertIn(LEVELS["low"], text)


class DeliveryListTests(OwnUseCase):
    """The delivery list counts open deliveries, own use not among them
    (Open deliveries, "Own use")."""

    def test_own_use_is_not_counted_as_open(self) -> None:
        item = self.item("CH-0012", quantity=20)
        self.open_delivery(item, 1, date(2026, 10, 26))
        self.own_use(item, 1, date(2026, 10, 27))
        self.own_use(item, 1, date(2026, 10, 28))
        root = self.show(DELIVERIES)
        (link,) = band_nav(root).find_all("a", href=OPEN_DELIVERIES)
        self.assertTrue(has_number(link.text(), "1"), link.text())
        self.assertFalse(has_number(link.text(), "3"), link.text())


class ReversalTests(OwnUseCase):
    """A delivery for own use is reversed from the item page as any
    delivery is (Item movements)."""

    def test_the_ledger_reverses_it(self) -> None:
        item = self.item("CH-0012", quantity=10)
        own = self.own_use(item, 4, date(2026, 8, 3))
        self.assertEqual(fresh(item).quantity, 6)
        done = self.client.post(movement_url(own),
                                {"note": "falsch gebucht"})
        self.assertIn(done.status_code, (200, 204, 302))
        self.assertEqual(fresh(item).quantity, 10)
        found = quarter_figures(self.show(item_url(item)))
        self.assertFalse(found[(2026, 3)]["own_use"])

    def test_a_note_is_required(self) -> None:
        item = self.item("CH-0012", quantity=10)
        own = self.own_use(item, 4, date(2026, 8, 3))
        self.client.post(movement_url(own), {"note": ""})
        self.assertEqual(fresh(item).quantity, 6)
