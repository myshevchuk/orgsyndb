"""Tests of the substance links and the substance choice (web-app:
Substance links)."""

import re

from django.test import TestCase, override_settings

from inventory.models import Article
from tasks.models import Task

from . import (context_form, field_value, make_article, make_item,
               make_substance, make_task, make_user, make_vessel, page,
               substance_for, table, task_url)
from .demo_support import SeededCase
from .inventory_support import NEW_ARTICLE

SUBSTANCE_PAGE = "/lab/registry/substances/cinnamic-acid/"
COMPOUND_PAGE = re.compile(r"/compounds/[^/]+/\Z")


class LinkCase(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")
        cls.known = make_task(cls.kl, substance="CH-0012")
        cls.other = make_task(cls.kl, substance="Neuverbindung 7")

    def product_cells(self) -> dict:
        _, rows = table(page(self.client.get("/lab/tasks/")))
        return {(row["Nr."] if "Nr." in row else row["No."]).text():
                row["Produkt"] if "Produkt" in row else row["Product"]
                for row in rows}


class TaskLinkTests(LinkCase):

    def test_a_task_links_the_name_of_its_substance(self) -> None:
        cells = self.product_cells()
        known = cells[self.known.number]
        links = known.find_all("a")
        self.assertEqual([a.get("href") for a in links], [SUBSTANCE_PAGE])
        self.assertEqual(links[0].text(), "(E)-Zimtsäure")
        other = cells[self.other.number]
        self.assertEqual(
            [a.get("href") for a in other.find_all("a")],
            ["/lab/registry/substances/neuverbindung-7/"])

    def test_the_task_page(self) -> None:
        root = page(self.client.get(task_url(self.known)))
        self.assertIn("(E)-Zimtsäure", root.find("h1").text())
        hrefs = [a.get("href") for a in root.find_all("a")]
        self.assertIn(SUBSTANCE_PAGE, hrefs)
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
                 table(page(self.client.get("/lab/tasks/")))[1]}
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
                    [SUBSTANCE_PAGE])


class InventoryLinkTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")

    def test_the_item_page_the_batch_and_vessel_pages_and_the_lists(
            self) -> None:
        """Requirement: Substance links (the substance of an item, a
        batch, a vessel or a task)."""
        item = make_item(self.kl, "CH-0012")
        vessel = make_vessel(self.kl, article="CH-0012", number="B-1")
        for path in (f"/lab/inventory/items/{item.pk}/",
                     f"/lab/inventory/batches/{vessel.batch_id}/",
                     f"/lab/inventory/vessels/{vessel.pk}/",
                     "/lab/inventory/batches/",
                     "/lab/inventory/vessels/",
                     "/lab/inventory/end-products/"):
            with self.subTest(path=path):
                root = page(self.client.get(path))
                hrefs = [a.get("href") for a in root.find_all("a")]
                self.assertIn(SUBSTANCE_PAGE, hrefs)
                self.assertFalse([h for h in hrefs
                                  if COMPOUND_PAGE.match(h)])


class SubstanceChoiceTests(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL")
        make_article(substance_for("CH-0012"), "CH-0012")
        make_substance("acetophenone", "Acetophenone")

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

    def test_every_substance_is_offered_by_key_with_its_name(self) -> None:
        for path in ("/lab/tasks/new/", "/lab/inventory/batches/new/"):
            with self.subTest(path=path):
                self.assertEqual(self.options(path), {
                    "cinnamic-acid": "(E)-Zimtsäure · CH-0012 · cinnamic-acid",
                    "acetophenone": "Acetophenone · acetophenone"})

    def test_the_edit_form_of_a_task_offers_them_too(self) -> None:
        task = make_task(self.kl, substance="CH-0012")
        path = task_url(task, "edit")
        self.assertEqual(self.options(path), {
            "cinnamic-acid": "(E)-Zimtsäure · CH-0012 · cinnamic-acid",
            "acetophenone": "Acetophenone · acetophenone"})
        self.assertEqual(field_value(page(self.client.get(path)), "substance"),
                         "cinnamic-acid")

    def test_labels_are_in_the_language_of_the_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(self.options("/lab/tasks/new/"), {
            "cinnamic-acid": "(E)-Cinnamic acid · CH-0012 · cinnamic-acid",
            "acetophenone": "Acetophenone · acetophenone"})

    def test_a_new_substance_is_offered_at_once(self) -> None:
        make_substance("added", "Added")
        self.assertIn("added", self.options("/lab/tasks/new/"))

    def test_an_unknown_key_is_an_error_at_the_field(self) -> None:
        response = self.client.post(
            NEW_ARTICLE, {"substance": "no-such-substance"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("substance", context_form(response).errors)
        self.assertEqual(Article.objects.count(), 1)


class DemoLinkTests(SeededCase):

    def test_a_tasks_substance(self) -> None:
        """Scenario: A task's substance."""
        _, rows = table(self.get("/lab/tasks/?state=all"))
        cinnamic = [row for row in rows
                    if row["Produkt"].find("a") is not None
                    and row["Produkt"].find("a").get("href")
                    == SUBSTANCE_PAGE]
        self.assertTrue(cinnamic)
        self.assertEqual(
            len(cinnamic),
            Task.objects.filter(substance__key="cinnamic-acid").count())
        for row in cinnamic:
            self.assertEqual(row["Produkt"].find("a").text(),
                             "(E)-Zimtsäure")
