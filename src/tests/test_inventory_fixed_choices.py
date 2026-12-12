"""Tests of the new-item and new-batch forms with their article or
substance fixed (web-app: Choices set by the opener)."""

from inventory.models import Batch, Item

from . import Element, field_value, make_group, make_substance, page
from .inventory_support import (ARTICLES, BATCHES, LIST, NEW_ARTICLE,
                                NEW_BATCH, NEW_ITEM, FormCase, batch_data,
                                item_data)
from .main_lists_support import CHEMICALS, INTERMEDIATES
from .planning_support import HTMX
from .registry_support import NEW_SUBSTANCE


def control(root: Element, tag: str, name: str) -> Element | None:
    return root.find(tag, attrs={"name": name})


def links_to(root: Element, path: str) -> list[Element]:
    return [link for link in root.find_all("a")
            if link.get("href", "").startswith(path)]


def context_line(root: Element) -> str:
    line = root.find(cls="lab-dialog-context")
    return line.text() if line is not None else ""


class FixedArticleTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.item("CH-0012")
        self.other = self.item("CH-0001").article
        self.own_batch = self.batch("CH-0012")
        self.batch("CH-0001")

    def get_form(self, query: str) -> Element:
        response = self.client.get(f"{NEW_ITEM}?{query}", **HTMX)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_fixed_article_is_hidden_and_narrows_batches(self) -> None:
        """Scenario: An article fixed."""
        root = self.get_form(f"article={self.cinnamic.pk}&fixed=1")
        self.assertIsNone(control(root, "select", "article"))
        hidden = control(root, "input", "article")
        self.assertEqual((hidden.get("type"), hidden.get("value")),
                         ("hidden", str(self.cinnamic.pk)))
        self.assertEqual(links_to(root, NEW_ARTICLE), [])
        self.assertIn("CH-0012", context_line(root))
        batches = [option.get("value") for option in control(
            root, "select", "batch").find_all("option")
            if option.get("value")]
        self.assertEqual(batches, [str(self.own_batch.pk)])

    def test_a_padded_article_id_is_rendered_plainly(self) -> None:
        root = self.get_form(f"article=00{self.cinnamic.pk}&fixed=1")
        self.assertEqual(control(root, "input", "article").get("value"),
                         str(self.cinnamic.pk))

    def test_fixed_article_saves_whatever_is_posted(self) -> None:
        response = self.client.post(
            f"{NEW_ITEM}?article={self.cinnamic.pk}&fixed=1",
            item_data(article=str(self.other.pk), size="25"))
        self.assertEqual(response.status_code, 302)
        item = Item.objects.get(size=25)
        self.assertEqual(item.article_id, self.cinnamic.pk)

    def test_unknown_article_fixes_nothing(self) -> None:
        """Scenario: An unknown record fixes nothing."""
        for query in ("article=0&fixed=1",
                      f"article={make_substance('No article').pk}&fixed=1"):
            with self.subTest(query=query):
                root = self.get_form(query)
                self.assertIsNotNone(control(root, "select", "article"))
                self.assertEqual(field_value(root, "article"), "")
                self.assertNotEqual(links_to(root, NEW_ARTICLE), [])

    def test_without_fixed_the_article_is_filled_in(self) -> None:
        """Scenario: Filled in without fixing."""
        root = self.get_form(f"article={self.cinnamic.pk}")
        self.assertEqual(field_value(root, "article"), str(self.cinnamic.pk))
        self.assertIsNotNone(control(root, "select", "article"))
        self.assertNotEqual(links_to(root, NEW_ARTICLE), [])
        self.assertEqual(context_line(root), "")


class FixedBatchSubstanceTests(FormCase):

    def test_fixed_substance_is_hidden_and_saved(self) -> None:
        other = make_substance("Benzol")
        for query in ("", "&source=bought"):
            url = f"{NEW_BATCH}?substance={self.cinnamic.pk}{query}&fixed=1"
            with self.subTest(url=url):
                root = page(self.client.get(url, **HTMX))
                self.assertIsNone(control(root, "select", "substance"))
                self.assertEqual(control(root, "input", "substance").get(
                    "value"), str(self.cinnamic.pk))
                self.assertEqual(links_to(root, NEW_SUBSTANCE), [])
                self.assertIn("Zimtsäure", context_line(root))
        response = self.client.post(
            f"{NEW_BATCH}?substance={self.cinnamic.pk}&fixed=1",
            batch_data(substance=str(other.pk)))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Batch.objects.get(number="KL0412").substance_id,
                         self.cinnamic.pk)

    def test_without_fixed_the_substance_is_a_choice(self) -> None:
        root = page(self.client.get(
            f"{NEW_BATCH}?substance={self.cinnamic.pk}", **HTMX))
        self.assertEqual(field_value(root, "substance"), str(self.cinnamic.pk))
        self.assertIsNotNone(control(root, "select", "substance"))
        self.assertNotEqual(links_to(root, NEW_SUBSTANCE), [])


class SelectionButtonTests(FormCase):
    """The list buttons that carry the selection, and the rows' values
    they read (web-app: Choices set by the opener)."""

    def button(self, path: str, label: str) -> Element:
        root = page(self.client.get(path))
        return next(link for link in root.find_all("a")
                    if link.text() == label and "lab-button" in link.get(
                        "class", ""))

    def selected_row(self, path: str) -> Element:
        root = page(self.client.get(path))
        return root.find("tbody", id="item-rows").find(
            "tr", attrs={"aria-current": "true"})

    def test_buttons_name_the_selection_and_rows_carry_it(self) -> None:
        item = self.item("CH-0012")
        batch = self.batch("CH-0012")
        aceto = make_substance("Acetophenone")
        self.vessel(substance=aceto)
        purchased = make_substance("Benzaldehyde",
                                   group=make_group("Reagents"))
        self.vessel(substance=purchased, source="bought")
        cases = (
            (LIST, "Neues Gebinde", "article", item.pk, item.article_id),
            (BATCHES, "Neue Charge", "substance", batch.pk,
             batch.substance_id),
            (INTERMEDIATES, "Neue Charge", "substance", aceto.pk, aceto.pk),
            (CHEMICALS, "Wareneingang", "substance", purchased.pk,
             purchased.pk),
        )
        for path, label, param, selected, value in cases:
            with self.subTest(path=path):
                link = self.button(path, label)
                self.assertIn("data-dialog", link.attrs)
                self.assertEqual(
                    (link.get("data-selection"),
                     link.get("data-selection-rows")),
                    (param, "item-rows"))
                row = self.selected_row(f"{path}?selected={selected}")
                self.assertEqual(row.get(f"data-{param}"), str(value))

    def test_the_article_list_button_takes_no_selection(self) -> None:
        """Scenario: The article list's button opens empty."""
        self.item("CH-0012")
        link = self.button(ARTICLES, "Neuer Artikel")
        self.assertNotIn("data-selection", link.attrs)
