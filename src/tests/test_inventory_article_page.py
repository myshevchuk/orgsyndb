"""Tests of the article page (end-product-inventory: Article page;
web-app: Back links)."""

from datetime import date
from typing import Any

from django.utils import translation
from django.test import override_settings

from . import (Element, make_article, make_category, make_order, make_place,
               make_substance, parse)
from .inventory_support import (LEVELS, has_amount, has_number, item_url,
                                vessel_url)
from .planning_support import PlanningCase, has_date, has_days, metadata
from .widget_support import (body_rows, cells_of, history_entries, kv_rows,
                             title_of, widget, widgets)

ARTICLES = "/inventory/articles/"
LIST = "/inventory/end-products/articles/"
TITLES_DE = ["Gebinde", "Prognose", "Bulk", "Aufträge", "Änderungen"]
TITLES_EN = ["Containers", "Forecast", "Bulk", "Orders", "History"]
NO_FORECAST = "Kein Verbrauch, keine Prognose."


def article_ident(target: Any) -> Any:
    """The substance ID (or literal path segment) for ``target``."""
    from inventory.models import Article
    if hasattr(target, "article"):
        return target.article.substance_id
    if hasattr(target, "substance_id"):
        return target.substance_id
    if hasattr(target, "pk"):
        return target.pk
    if isinstance(target, str):
        found = Article.objects.filter(article_number=target).values_list(
            "substance_id", flat=True).first()
        if found is not None:
            return found
    return target


def article_url(target: Any) -> str:
    return f"{ARTICLES}{article_ident(target)}/"


class ArticleCase(PlanningCase):

    def show(self, target: Any = "CH-0012", signed_in: bool = False
             ) -> Element:
        return self.get(article_url(target), signed_in)

    def containers(self, root: Element, *titles: str) -> list[Element]:
        """The body rows of the table of the widget ``Gebinde``."""
        found = widget(root, *(titles or ("Gebinde", "Containers")))
        table = found.find("table")
        self.assertIsNotNone(table, "the widget holds no table")
        return body_rows(table)

    def sizes(self, root: Element) -> list[str]:
        """The hrefs of the links to item pages in the widget
        ``Gebinde``, one per row, in page order."""
        found = []
        for row in self.containers(root):
            links = [a.get("href") for a in row.find_all("a")
                     if a.get("href", "").startswith(
                         "/inventory/items/")]
            self.assertEqual(len(links), 1, row.text())
            found.append(links[0])
        return found

    def zimt(self) -> dict[str, Any]:
        """The article ``CH-0012`` in 1 g (discontinued), 500 mg and
        100 mg."""
        return {
            "large": self.item("CH-0012", size="1", unit="g",
                               quantity=4, status="discontinued"),
            "middle": self.item("CH-0012", size="500", unit="mg",
                                quantity=4),
            "small": self.item("CH-0012", size="100", unit="mg",
                               quantity=4),
        }


class HeadingTests(ArticleCase):

    def test_the_heading_is_the_number_and_the_name(self) -> None:
        self.item("CH-0012")
        root = self.show("CH-0012")
        self.assertEqual(root.find("h1").text(), "CH-0012 · (E)-Zimtsäure")

    def test_the_heading_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.item("CH-0012")
        root = self.show("CH-0012")
        self.assertEqual(root.find("h1").text(),
                         "CH-0012 · (E)-Cinnamic acid")

    def test_an_article_without_a_number_has_the_name_alone(self) -> None:
        substance = make_substance("Neuverbindung 9")
        self.item(None, size="10", unit="mg", quantity=4,
                  substance=substance)
        root = self.show(substance)
        self.assertEqual(root.find("h1").text(), "Neuverbindung 9")

    def test_the_substance_links_its_page(self) -> None:
        item = self.item("CH-0012")
        root = self.show(item)
        links = [a for a in root.find_all("a")
                 if a.get("href") ==
                 f"/registry/substances/{item.article.substance_id}/"]
        self.assertTrue(links, "the page links no substance")
        self.assertIn("(E)-Zimtsäure", [a.text() for a in links])

    def values(self, root: Element) -> dict[str, str]:
        found = {key: cell.text() for key, cell in kv_rows(root)}
        found.update({key: cell.text()
                      for key, cell in metadata(root).items()})
        return found

    def test_the_category_is_shown(self) -> None:
        self.item("CH-0012", category=make_category("Acids",
                                                    label_de="Säuren"))
        shown = self.values(self.show("CH-0012"))
        self.assertEqual(shown.get("Kategorie"), "Säuren")

    def test_no_category_reads_a_dash(self) -> None:
        self.item("CH-0012")
        shown = self.values(self.show("CH-0012"))
        self.assertEqual(shown.get("Kategorie"), "–")

    def test_the_widgets_have_their_titles(self) -> None:
        self.item("CH-0012")
        root = self.show("CH-0012")
        found = [title_of(w) for w in widgets(root)]
        for title in TITLES_DE:
            with self.subTest(title=title):
                self.assertIn(title, found)
        self.assertEqual(len(found), len(set(found)), found)

    def test_the_widgets_have_their_english_titles(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.item("CH-0012")
        found = [title_of(w) for w in widgets(self.show("CH-0012"))]
        for title in TITLES_EN:
            with self.subTest(title=title):
                self.assertIn(title, found)

    def test_the_page_needs_no_sign_in(self) -> None:
        item = self.item("CH-0012")
        self.client.logout()
        response = self.client.get(article_url(item))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            parse(response.content.decode("utf-8")).find("h1").text(),
            "CH-0012 · (E)-Zimtsäure")


class NoPageTests(ArticleCase):

    def test_no_article_no_page(self) -> None:
        """Scenario: No article, no page."""
        acetophenone = make_substance("Acetophenone", name_de="Acetophenon")
        item = self.item("CH-0012")
        self.assertEqual(
            self.client.get(article_url(item)).status_code, 200)
        for bad in (0, "nope", "cinnamic-acid", acetophenone.pk):
            with self.subTest(bad=bad):
                self.assertEqual(
                    self.client.get(f"{ARTICLES}{bad}/").status_code, 404)

    def test_the_number_does_not_address_the_article(self) -> None:
        item = self.item("CH-0012")
        self.assertEqual(
            self.client.get(article_url(item)).status_code, 200)
        self.assertEqual(
            self.client.get(f"{ARTICLES}CH-0012/").status_code, 404)


class SizesTests(ArticleCase):

    def test_sizes_of_an_article(self) -> None:
        """Scenario: Sizes of an article."""
        found = self.zimt()
        root = self.show("CH-0012")
        self.assertEqual(root.find("h1").text(), "CH-0012 · (E)-Zimtsäure")
        self.assertEqual(self.sizes(root), [
            item_url(found["small"]), item_url(found["middle"]),
            item_url(found["large"])])
        rows = self.containers(root)
        self.assertEqual(len(rows), 3)
        for row, (number, unit) in zip(rows, (("100", "mg"), ("500", "mg"),
                                              ("1", "g"))):
            self.assertTrue(
                has_amount(row.find("a").text(), number, unit), row.text())
        self.assertIn("auslaufend", rows[2].text())
        for row in rows[:2]:
            self.assertNotIn("auslaufend", row.text())

    def test_active_sizes_come_first_then_the_others(self) -> None:
        aside = self.item("NV-1", size="50", unit="mg", status="not_needed")
        active_large = self.item("NV-1", size="1", unit="g")
        active_micro = self.item("NV-1", size="10", unit="umol")
        active_small = self.item("NV-1", size="100", unit="mg")
        later = self.item("NV-1", size="2", unit="g",
                          status="discontinued")
        self.assertEqual(self.sizes(self.show("NV-1")), [
            item_url(active_small), item_url(active_large),
            item_url(active_micro), item_url(aside), item_url(later)])

    def test_the_status_of_a_size_not_needed(self) -> None:
        self.item("NV-1", size="50", unit="mg", status="not_needed")
        self.item("NV-1", size="1", unit="g")
        first, second = self.containers(self.show("NV-1"))
        self.assertNotIn("nicht benötigt", first.text())
        self.assertIn("nicht benötigt", second.text())

    def test_a_row_shows_the_figures_of_its_size(self) -> None:
        item = self.means_item("CH-0012")
        (row,) = self.containers(self.show("CH-0012"))
        self.assertTrue([e for e in (row, *row.walk())
                         if "level-low" in e.classes], row.text())
        self.assertIn(LEVELS["low"], row.text())
        text = row.text()
        self.assertTrue(has_number(text, "3"), text)
        self.assertTrue(has_number(text, "18") or "18,0" in text, text)
        self.assertTrue(has_number(text, "13"), text)
        self.assertEqual(row.find("a").get("href"), item_url(item))

    def test_the_runway_on_hand_of_a_size(self) -> None:
        self.planned_item("NV-1", size="1", quantity=10)
        self.item("NV-1", "NV-1", "5", "mg", 4)
        busy, quiet = self.containers(self.show("NV-1"))
        self.assertTrue(has_days(busy.text(), 60), busy.text())
        self.assertFalse(has_days(quiet.text(), 60), quiet.text())
        self.assertIn("–", quiet.text())
        self.assertNotIn("Tage", quiet.text())

    def test_no_mean_reads_a_dash(self) -> None:
        self.item("NV-1", "NV-1", "5", "mg", 4)
        (row,) = self.containers(self.show("NV-1"))
        self.assertIn("–", [c.text() for c in cells_of(row)])

    def test_an_article_without_items_reads_none(self) -> None:
        article = make_article(make_substance("Neuverbindung 5"), "NV-5",
                               user=self.kl)
        root = self.show(article)
        self.assertIn("Keine", widget(root, "Gebinde").text())
        self.assertEqual(self.containers(root), [])
        self.assertIn(NO_FORECAST, widget(root, "Prognose").text())

    def test_an_article_without_items_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        article = make_article(make_substance("Neuverbindung 5"), "NV-5",
                               user=self.kl)
        self.assertIn("None", widget(self.show(article),
                                     "Containers").text())

    def test_the_items_of_another_article_are_not_listed(self) -> None:
        mine = self.item("CH-0012")
        self.item("CH-0010")
        self.assertEqual(self.sizes(self.show(mine)),
                         [item_url(mine)])


class BackLinkTests(ArticleCase):

    def back(self, root: Element) -> Element:
        found = root.find_all("p", "lab-back")
        self.assertEqual(len(found), 1)
        links = found[0].find_all("a")
        self.assertEqual(len(links), 1)
        return links[0]

    def test_the_link_selects_the_article(self) -> None:
        """Scenario: Back links match their lists (the article page)."""
        small = self.zimt()["small"]
        link = self.back(self.show(small))
        self.assertEqual(link.get("href"),
                         f"{LIST}?selected={small.article.substance_id}")
        self.assertEqual(link.text().removeprefix("←").strip(),
                         "Endprodukte")

    def test_an_article_without_items_selects_itself(self) -> None:
        article = make_article(make_substance("Neuverbindung 5"), "NV-5",
                               user=self.kl)
        link = self.back(self.show(article))
        self.assertEqual(link.get("href"),
                         f"{LIST}?selected={article.substance_id}")

    def test_the_link_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = self.item("CH-0012")
        link = self.back(self.show(item))
        self.assertEqual(link.get("href"),
                         f"{LIST}?selected={item.article.substance_id}")
        self.assertEqual(link.text().removeprefix("←").strip(),
                         "End products")

    def test_the_item_page_leads_back_to_the_article(self) -> None:
        """Scenario: Back to the article."""
        item = self.item("CH-0012", size="500", unit="mg")
        root = self.get(item_url(item))
        link = self.back(root)
        self.assertEqual(link.get("href"), article_url(item))
        self.assertEqual(link.text().removeprefix("←").strip(),
                         "CH-0012 · (E)-Zimtsäure")
        self.assertEqual(
            link.text().removeprefix("←").strip(),
            self.show(item).find("h1").text())

    def test_the_item_page_of_a_numberless_article(self) -> None:
        substance = make_substance("Neuverbindung 9")
        item = self.item(None, size="10", unit="mg", quantity=4,
                         substance=substance)
        link = self.back(self.get(item_url(item)))
        self.assertEqual(link.get("href"), article_url(substance))
        self.assertEqual(link.text().removeprefix("←").strip(),
                         "Neuverbindung 9")

    def test_the_item_page_names_no_other_link_to_the_article(self) -> None:
        item = self.item("CH-0012")
        links = [a for a in self.get(item_url(item)).find_all("a")
                 if a.get("href") == article_url(item)
                 and a.closest("nav") is None]
        self.assertEqual(len(links), 1)


class AnArticleWithoutANumberTests(ArticleCase):

    def test_an_article_without_an_article_number(self) -> None:
        """Scenario: An article without an article number."""
        substance = make_substance("Neuverbindung 9")
        item = self.item(None, size="10", unit="mg", quantity=4,
                         substance=substance)
        root = self.show(substance)
        self.assertEqual(root.find("h1").text(), "Neuverbindung 9")
        self.assertEqual(self.sizes(root), [item_url(item)])
        self.assertIn(NO_FORECAST, widget(root, "Prognose").text())


class BulkTests(ArticleCase):

    def test_each_open_vessel_is_listed(self) -> None:
        item = self.item("CH-0012")
        stored = self.vessel(
            "CH-0012", "mg", "50", number="B-1",
            location=make_place("Shelf 1", label_de="Regal 1"))
        flask = self.vessel("CH-0012", "g", "4", number="B-2", flask=True)
        bare = self.vessel("CH-0012", "mg", "20", number="B-3")
        self.vessel("CH-0012", "mg", "0", number="USED")
        found = widget(self.show(item), "Bulk")
        links = {a.get("href"): a for a in found.find_all("a")}
        for vessel in (stored, flask, bare):
            self.assertIn(vessel_url(vessel), links)
        self.assertEqual(len([h for h in links
                              if h.startswith("/inventory/vessels/")]),
                         3)
        text = found.text()
        for shown in ("Regal 1", "Kolben", "nicht hinterlegt", "B-1",
                      "B-2", "B-3"):
            self.assertIn(shown, text)
        self.assertNotIn("USED", text)
        self.assertTrue(has_amount(text, "50", "mg"), text)

    def test_the_vessels_of_other_substances_are_left_out(self) -> None:
        item = self.item("CH-0012")
        other = self.vessel("CH-0010", "mg", "50", number="B-9")
        found = widget(self.show(item), "Bulk")
        self.assertNotIn(vessel_url(other),
                         [a.get("href") for a in found.find_all("a")])
        self.assertIn("Keine", found.text())

    def test_no_vessel_reads_none(self) -> None:
        item = self.item("CH-0012")
        self.assertIn("Keine", widget(self.show(item),
                                      "Bulk").text())


class OrderTests(ArticleCase):

    def numbers(self, root: Element) -> list[str]:
        found = widget(root, "Aufträge", "Orders")
        return [a.get("href").split("/")[2] for a in found.find_all("a")
                if a.get("href", "").startswith("/orders/")]

    def test_the_orders_of_the_article_in_order(self) -> None:
        self.planned_item("NV-1", quantity=10)
        planned_b = make_order(self.kl, substance="NV-1")
        old = self.synthesis("NV-1", 10, date(2026, 8, 1))
        cancelled = make_order(self.kl, substance="NV-1", cancelled=True)
        running = self.running("NV-1", 2)
        planned_a = make_order(self.kl, substance="NV-1")
        new = self.synthesis("NV-1", 10, date(2026, 10, 1))
        other = make_order(self.kl, substance="Aspirin")
        root = self.show("NV-1")
        wanted = [running.number,
                  *sorted([planned_a.number, planned_b.number]),
                  new.number, old.number, cancelled.number]
        self.assertEqual(self.numbers(root), wanted)
        self.assertNotIn(other.number, self.numbers(root))

    def rows(self, root: Element) -> dict[str, Element]:
        """The element of each order of the widget ``Aufträge`` that holds
        its number, its state and its mark, by number."""
        found = {}
        for link in widget(root, "Aufträge", "Orders").find_all("a"):
            if link.get("href", "").startswith("/orders/"):
                found[link.text()] = (link.closest("li")
                                      or link.closest("tr")
                                      or link.parent)
        return found

    def test_each_order_shows_its_state(self) -> None:
        self.planned_item("NV-1", quantity=10)
        planned = make_order(self.kl, substance="NV-1")
        running = self.running("NV-1", 2)
        rows = self.rows(self.show("NV-1"))
        with translation.override("de"):
            for order in (planned, running):
                with self.subTest(order=order.number):
                    self.assertIn(str(order.state_label),
                                  rows[order.number].text())

    def test_a_late_order_is_marked(self) -> None:
        self.planned_item("NV-5", quantity=5)
        planned = make_order(self.kl, substance="NV-5")
        running = self.running("NV-5", 3)
        ended = self.synthesis("NV-5", 5, date(2026, 10, 1))
        rows = self.rows(self.show("NV-5"))
        for order in (planned, running):
            with self.subTest(order=order.number):
                self.assertIn("verspätet", rows[order.number].text())
        self.assertNotIn("verspätet", rows[ended.number].text())

    def test_an_order_in_time_is_not_marked(self) -> None:
        self.planned_item("NV-1", quantity=10)
        make_order(self.kl, substance="NV-1")
        self.assertNotIn("verspätet",
                         widget(self.show("NV-1"), "Aufträge").text())

    def test_no_order_reads_none(self) -> None:
        self.item("CH-0012")
        self.assertIn("Keine", widget(self.show("CH-0012"),
                                      "Aufträge").text())


class HistoryTests(ArticleCase):

    def test_the_history_of_the_article(self) -> None:
        item = self.item("CH-0012")
        article = item.article
        article.category = make_category("Acids", label_de="Säuren")
        article._history_user = self.ae
        article.save()
        entries = history_entries(self.show(item))
        self.assertGreaterEqual(len(entries), 2)
        self.assertEqual(entries[0].user, "AE")
        self.assertIn("Kategorie", entries[0].text)
        self.assertIn("Säuren", entries[0].text)
        self.assertEqual(entries[-1].user, "KL")
        self.assertIn("Angelegt", entries[-1].text)


class ForecastTests(ArticleCase):

    def forecast(self, article: str = "NV-1") -> Element:
        return widget(self.show(article), "Prognose")

    def test_article_figures(self) -> None:
        """Scenario: Article figures (production-planning: Article
        forecast)."""
        self.planned_item("NV-1", quantity=10)
        text = self.forecast("NV-1").text()
        self.assertTrue(has_days(text, 60), text)
        self.assertTrue(has_days(text, 21), text)
        self.assertIn("Vorgabe", text)
        self.assertTrue(has_days(text, 11), text)
        self.assertTrue(has_date(text, date(2026, 11, 15)), text)
        self.assertIn("hoch", text)
        self.assertTrue(has_amount(text, "42", "mg"), text)
        self.assertGreaterEqual(text.count("grob"), 5, text)

    def test_the_last_delivery_is_the_latest_of_the_items(self) -> None:
        one = self.item("NV-1", "NV-1", "1", "mg", 20)
        other = self.item("NV-1", "NV-1", "5", "mg", 20)
        self.deliver(one, 1, date(2026, 8, 1))
        self.deliver(other, 1, date(2026, 9, 1))
        found = [text for key, text in
                 ((k, c.text()) for k, c in kv_rows(self.forecast("NV-1")))
                 if key == "Letzte Lieferung"]
        self.assertEqual(len(found), 1)
        self.assertTrue(has_date(found[0], date(2026, 9, 1)), found[0])

    def test_an_article_without_demand(self) -> None:
        self.item("NV-1", "NV-1", "1", "mg", 10)
        found = self.forecast("NV-1")
        self.assertIn(NO_FORECAST, found.text())
        self.assertEqual(kv_rows(found), [])

    def test_an_article_without_demand_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.item("NV-1", "NV-1", "1", "mg", 10)
        self.assertIn("No consumption, no forecast.",
                      widget(self.show("NV-1"), "Forecast").text())

    def test_the_figures_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.planned_item("NV-1", quantity=10)
        keys = [key for key, _ in kv_rows(widget(self.show("NV-1"),
                                                 "Forecast"))]
        for key in ("Usable bulk", "Runway", "Synthesis time", "Slack",
                    "Latest start", "Priority", "New synthesis",
                    "Last delivery"):
            with self.subTest(key=key):
                self.assertIn(key, keys)

    def test_the_forecast_agrees_with_the_planning_list(self) -> None:
        self.planned_item("NV-1", quantity=10)
        found = self.forecast("NV-1")
        listed = self.get("/planning/?all=1")
        row = [tr for tr in listed.find_all("tr")
               if tr.get("data-item") == "NV-1"][0]
        self.assertTrue(has_days(row.text(), 60), row.text())
        self.assertTrue(has_days(found.text(), 60), found.text())
        self.assertTrue(has_date(row.text(), date(2026, 11, 15)))
        self.assertTrue(has_date(found.text(), date(2026, 11, 15)))

    def test_the_parameters_are_named(self) -> None:
        self.planned_item("NV-1", quantity=10)
        self.parameters(certainty=0.9, buffer_days=33, target_days=222)
        text = self.forecast("NV-1").text()
        self.assertRegex(text, r"(?<![\d,.])(?:0,9|90)(?!\d)")
        self.assertTrue(has_number(text, "33"), text)
        self.assertTrue(has_number(text, "222"), text)

    def test_the_forecast_is_public(self) -> None:
        self.planned_item("NV-1", quantity=10)
        self.client.logout()
        self.assertTrue(has_days(self.forecast("NV-1").text(), 60))
