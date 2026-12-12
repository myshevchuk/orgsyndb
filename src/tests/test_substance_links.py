"""Tests of the substance links and the substance choice (web-app:
Substance links)."""

import re

from django.test import TestCase, override_settings

from inventory.models import Article
from tasks.models import Order

from . import (context_form, demo_substance, field_value, make_article,
               make_item, make_order, make_substance, make_user, make_vessel,
               order_url, page, substance_for, table)
from .demo_support import SeededCase
from .inventory_support import NEW_ARTICLE
from .registry_support import substance_url

COMPOUND_PAGE = re.compile(r"/compounds/[^/]+/\Z")


class LinkCase(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")
        cls.known = make_order(cls.kl, substance="CH-0012")
        cls.other = make_order(cls.kl, substance="Neuverbindung 7")

    def product_cells(self) -> dict:
        _, rows = table(page(self.client.get("/orders/")))
        return {(row["Nr."] if "Nr." in row else row["No."]).text():
                row["Produkt"] if "Produkt" in row else row["Product"]
                for row in rows}


class OrderLinkTests(LinkCase):

    def test_an_order_links_the_name_of_its_substance(self) -> None:
        cells = self.product_cells()
        known = cells[self.known.number]
        links = known.find_all("a")
        self.assertEqual([a.get("href") for a in links],
                         [substance_url(self.known.substance)])
        self.assertEqual(links[0].text(), "(E)-Zimtsäure")
        other = cells[self.other.number]
        self.assertEqual(
            [a.get("href") for a in other.find_all("a")],
            [substance_url(self.other.substance)])

    def test_the_order_page(self) -> None:
        root = page(self.client.get(order_url(self.known)))
        self.assertIn("(E)-Zimtsäure", root.find("h1").text())
        hrefs = [a.get("href") for a in root.find_all("a")]
        self.assertIn(substance_url(self.known.substance), hrefs)
        self.assertFalse([h for h in hrefs if COMPOUND_PAGE.match(h)])

    def test_no_substance_is_marked_as_withdrawn_or_outside(self) -> None:
        for language, marks in (
                ("de", ("nicht in der Sammlung", "zurückgezogen")),
                ("en", ("not in the collection", "withdrawn"))):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            with self.subTest(language=language):
                for cell in self.product_cells().values():
                    for mark in marks:
                        self.assertNotIn(mark, cell.text())

    def test_the_name_follows_the_language_of_the_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        cells = {row["No."].text(): row["Product"] for row in
                 table(page(self.client.get("/orders/")))[1]}
        known = cells[self.known.number]
        self.assertEqual([a.text() for a in known.find_all("a")],
                         ["(E)-Cinnamic acid"])

    def test_the_link_does_not_depend_on_an_import(self) -> None:
        for language in (None, "de"):
            if language:
                self.enterContext(
                    override_settings(ORGSYNDB_LANGUAGE=language))
            with self.subTest(language=language):
                known = self.product_cells()[self.known.number]
                self.assertEqual(
                    [a.get("href") for a in known.find_all("a")],
                    [substance_url(self.known.substance)])


class InventoryLinkTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")

    def test_the_item_page_the_batch_and_vessel_pages_and_the_lists(
            self) -> None:
        """Requirement: Substance links (the substance of an item, a
        batch, a vessel or an order)."""
        item = make_item(self.kl, "CH-0012")
        vessel = make_vessel(self.kl, article="CH-0012", number="B-1")
        page_url = substance_url(item.article.substance)
        for path in (f"/inventory/items/{item.pk}/",
                     f"/inventory/batches/{vessel.batch_id}/",
                     f"/inventory/vessels/{vessel.pk}/",
                     "/inventory/batches/",
                     "/inventory/vessels/",
                     "/inventory/end-products/"):
            with self.subTest(path=path):
                root = page(self.client.get(path))
                hrefs = [a.get("href") for a in root.find_all("a")]
                self.assertIn(page_url, hrefs)
                self.assertFalse([h for h in hrefs
                                  if COMPOUND_PAGE.match(h)])


class SubstanceChoiceTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")
        cls.cinnamic = substance_for("CH-0012")
        make_article(cls.cinnamic, "CH-0012")
        cls.acetophenone = make_substance("Acetophenone")

    def setUp(self) -> None:
        self.client.force_login(self.kl)

    def options(self, path: str) -> dict[str, str]:
        root = page(self.client.get(path))
        self.assertIsNone(root.find("datalist", id="substances"))
        select = root.find("select", name="substance")
        self.assertIsNotNone(select)
        options = select.find_all("option")
        self.assertEqual(options[0].get("value"), "")
        return {o.get("value"): o.text() for o in options if o.get("value")}

    def test_every_substance_is_offered_by_id_with_its_name(self) -> None:
        expected = {
            str(self.cinnamic.pk):
                f"(E)-Zimtsäure · CH-0012 · ID {self.cinnamic.pk}",
            str(self.acetophenone.pk):
                f"Acetophenone · ID {self.acetophenone.pk}"}
        for path in ("/orders/new/", "/inventory/batches/new/"):
            with self.subTest(path=path):
                self.assertEqual(self.options(path), expected)

    def test_the_edit_form_of_an_order_offers_them_too(self) -> None:
        order = make_order(self.kl, substance="CH-0012")
        path = order_url(order, "edit")
        self.assertEqual(self.options(path), {
            str(self.cinnamic.pk):
                f"(E)-Zimtsäure · CH-0012 · ID {self.cinnamic.pk}",
            str(self.acetophenone.pk):
                f"Acetophenone · ID {self.acetophenone.pk}"})
        self.assertEqual(field_value(page(self.client.get(path)), "substance"),
                         str(self.cinnamic.pk))

    def test_labels_are_in_the_language_of_the_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(self.options("/orders/new/"), {
            str(self.cinnamic.pk):
                f"(E)-Cinnamic acid · CH-0012 · ID {self.cinnamic.pk}",
            str(self.acetophenone.pk):
                f"Acetophenone · ID {self.acetophenone.pk}"})

    def test_a_new_substance_is_offered_at_once(self) -> None:
        added = make_substance("Added")
        self.assertIn(str(added.pk), self.options("/orders/new/"))

    def test_an_unknown_or_non_numeric_id_is_an_error_at_the_field(
            self) -> None:
        for bad in ("0", "no-such-substance"):
            with self.subTest(bad=bad):
                response = self.client.post(NEW_ARTICLE, {"substance": bad})
                self.assertEqual(response.status_code, 200)
                self.assertIn("substance", context_form(response).errors)
        self.assertEqual(Article.objects.count(), 1)


class DemoLinkTests(SeededCase):

    def test_an_orders_substance(self) -> None:
        """Scenario: An order's substance."""
        cinnamic = demo_substance("(E)-Cinnamic acid")
        _, rows = table(self.get("/orders/?state=all"))
        found = [row for row in rows
                 if row["Produkt"].find("a") is not None
                 and row["Produkt"].find("a").get("href")
                 == substance_url(cinnamic)]
        self.assertTrue(found)
        self.assertEqual(
            len(found),
            Order.objects.filter(substance=cinnamic).count())
        for row in found:
            self.assertEqual(row["Produkt"].find("a").text(),
                             "(E)-Zimtsäure")
