"""Tests of the article list (end-product-inventory: Article list)."""

from datetime import date
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

from inventory.bookings import reverse, reverse_historical
from inventory.models import Item

from django.test import override_settings

from . import (Element, field_value, make_category, make_order, make_substance,
               page, past, table)
from .inventory_support import (ARTICLES, NEW_ARTICLE, NEW_ITEM,
                                InventoryCase, historical_line,
                                historical_note, item_url, newest_movement,
                                vessel_url)
from .main_lists_support import (band_actions, body_rows, marked, must_pane,
                                 pane_widgets, row_keys)
from .widget_support import title_of, widget

COOKIE = "article-list-view"
HTMX = {"HTTP_HX_REQUEST": "true"}
VIEWS = (None, "table", "details")
COLUMNS_DE = ["Artikelnr.", "Name", "Kategorie", "Eingeführt",
              "Erste Lieferung"]
COLUMNS_EN = ["Article no.", "Name", "Category", "Introduced",
              "First delivery"]
NO_FORECAST = "Kein Verbrauch, keine Prognose."
PANE_TITLES = ["Artikeldaten", "Aufträge", "Bulk", "Gebinde", "Prognose"]


def detail_url(ident: Any) -> str:
    return f"{ARTICLES}{ident}/"


def page_url(ident: Any) -> str:
    return f"/inventory/articles/{ident}/"


def number_url(ident: Any) -> str:
    return f"/inventory/articles/{ident}/number/"


def key_of(item: Item) -> str:
    """The ID of the substance of ITEM's article, which keys the list's
    rows."""
    return str(item.article.substance_id)


class ArticleListCase(InventoryCase):

    def remember(self, view: str | None) -> None:
        if view is None:
            self.client.cookies.pop(COOKIE, None)
        else:
            self.client.cookies[COOKIE] = view

    def listing(self, query: str = "", view: str | None = None,
                **extra: Any) -> Element:
        if view is not None:
            self.remember(view)
        response = self.client.get(ARTICLES + query, **extra)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def keys(self, query: str = "") -> list[str]:
        """The keys of the rows the list shows for QUERY, in order."""
        root = self.listing(query)
        return row_keys(root) if root.find(id="item-rows") else []

    def rows(self, query: str = "") -> list[dict[str, Element]]:
        return table(self.listing(query))[1]

    def numberless(self, name: str = "Neuverbindung 9",
                   size: str = "10", unit: str = "mg",
                   quantity: int = 4) -> Item:
        """An item of the article without an article number of the
        substance named NAME."""
        return self.item(None, size=size, unit=unit, quantity=quantity,
                         substance=make_substance(name))

    def zimt(self) -> tuple[Item, Item]:
        """The article ``CH-0012`` of the category ``esters`` labelled
        ``Esters`` and ``Ester``, with the items A and B of the scenario
        "Articles and their dates"."""
        esters = make_category("Esters", label_de="Ester")
        first = self.item("CH-0012", category=esters,
                          stocked_on=date(2021, 1, 10))
        self.deliver(first, 1, date(2021, 2, 3))
        second = self.item("CH-0012", size="1", unit="g",
                           stocked_on=date(2026, 11, 4))
        historical_note(
            self.kl, date=date(2019, 6, 1),
            lines=[historical_line(second, 1)])
        return first, second

    def days(self, article: str = "CH-0012") -> tuple[str, str]:
        """The shown days of introduction and first delivery of the
        article ARTICLE's row."""
        (row,) = [r for r in self.rows() if r["Artikelnr."].text() == article]
        return row["Eingeführt"].text(), row["Erste Lieferung"].text()


class ArticleListTests(ArticleListCase):

    def test_columns_in_order(self) -> None:
        """Requirement: Article list ("with the columns `Artikelnr.`,
        `Name`, `Kategorie`, `Eingeführt` and `Erste Lieferung`")."""
        self.item("CH-0012")
        self.assertEqual(table(self.listing())[0], COLUMNS_DE)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(table(self.listing())[0], COLUMNS_EN)

    def test_articles_and_their_dates(self) -> None:
        """Scenario: Articles and their dates."""
        cinnamic, _ = self.zimt()
        unnumbered = self.numberless()
        Item.objects.filter(article__substance=unnumbered.article.substance
                            ).update(stocked_on=None)
        found = self.rows()
        self.assertEqual([r["Name"].text() for r in found],
                         ["(E)-Zimtsäure", "Neuverbindung 9"])
        first, second = found
        self.assertEqual(first["Artikelnr."].text(), "CH-0012")
        self.assertEqual(first["Kategorie"].text(), "Ester")
        self.assertEqual(first["Eingeführt"].text(), "01.06.2019")
        self.assertEqual(first["Erste Lieferung"].text(), "01.06.2019")
        self.assertEqual(second["Artikelnr."].text(), "")
        self.assertEqual(second["Kategorie"].text(), "–")
        self.assertEqual(second["Eingeführt"].text(), "–")
        self.assertEqual(second["Erste Lieferung"].text(), "–")
        cinnamic_id = key_of(cinnamic)
        unnumbered_id = key_of(unnumbered)
        self.assertEqual(
            [a.get("href") for a in first["Name"].find_all("a")],
            [page_url(cinnamic_id)])
        self.assertEqual(
            [a.get("href") for a in second["Name"].find_all("a")],
            [page_url(unnumbered_id)])
        self.assertEqual(self.keys("?q=esters"), [cinnamic_id])

    def test_an_article_lists_once_whatever_its_items(self) -> None:
        cinnamic, _ = self.zimt()
        self.item("CH-0012", size="500", unit="mg")
        self.assertEqual(self.keys(), [key_of(cinnamic)])

    def test_the_day_introduced_is_the_earliest_stocked_on(self) -> None:
        """Requirement: Article list (the day it was introduced is the
        earliest of the `stocked_on` of its items)."""
        self.item("CH-0012", stocked_on=date(2024, 5, 6))
        self.item("CH-0012", size="1", unit="g",
                  stocked_on=date(2022, 3, 4))
        self.assertEqual(self.days(), ("04.03.2022", "–"))

    def test_a_delivery_before_stocking_is_the_introduction(self) -> None:
        item = self.item("CH-0012", stocked_on=date(2026, 5, 1))
        self.deliver(item, 1, date(2026, 3, 2))
        self.assertEqual(self.days(), ("02.03.2026", "02.03.2026"))

    def test_the_first_delivery_is_the_earliest_of_all_items(self) -> None:
        first = self.item("CH-0012", stocked_on=date(2020, 1, 1))
        second = self.item("CH-0012", size="1", unit="g",
                           stocked_on=date(2020, 1, 1))
        self.deliver(first, 1, date(2026, 6, 1))
        self.deliver(second, 1, date(2026, 2, 1))
        self.assertEqual(self.days(), ("01.01.2020", "01.02.2026"))

    def test_deliveries_that_do_not_count(self) -> None:
        """Scenario: Deliveries that do not count."""
        item = self.item("CH-0012", quantity=10,
                         stocked_on=date(2026, 5, 1))
        reversed_note = historical_note(
            self.kl, date=date(2026, 1, 5), lines=[historical_line(item, 1)])
        reverse_historical(self.kl, reversed_note, note="falsch")
        self.deliver(item, 1, date(2026, 2, 1))
        reverse(self.kl, newest_movement(item), note="falsch")
        self.own_use(item, 1, date(2026, 3, 1))
        opened = self.open_delivery(item, 1, date(2026, 4, 2))
        self.collect([opened], day=date(2026, 4, 10))
        self.assertEqual(self.days(), ("02.04.2026", "02.04.2026"))

    def test_an_open_delivery_counts_from_its_handout_day(self) -> None:
        item = self.item("CH-0012", stocked_on=date(2026, 5, 1))
        self.open_delivery(item, 1, date(2026, 4, 2))
        self.assertEqual(self.days(), ("02.04.2026", "02.04.2026"))

    def test_a_delivery_of_the_day_it_was_made_not_its_notes(self) -> None:
        """Requirement: Article list (a delivery dated the day it was
        made, whether a delivery note names it or not)."""
        item = self.item("CH-0012", stocked_on=date(2026, 1, 1))
        opened = self.open_delivery(item, 1, date(2026, 4, 2))
        self.collect([opened], day=date(2026, 6, 20))
        self.assertEqual(self.days(), ("01.01.2026", "02.04.2026"))

    def test_only_a_reversed_delivery_leaves_the_day_empty(self) -> None:
        item = self.item("CH-0012")
        self.deliver(item, 1, date(2026, 2, 1))
        reverse(self.kl, newest_movement(item), note="falsch")
        Item.objects.filter(pk=item.pk).update(stocked_on=None)
        self.assertEqual(self.days(), ("–", "–"))

    def test_the_default_order(self) -> None:
        """Requirement: Article list (the default order is by `Artikelnr.`
        ascending: articles without a number last, then by name
        regardless of case)."""
        beta = self.item("NV-2", "Beta")
        gamma = self.item("NV-3", "gamma")
        banana = self.item(None, "Banana")
        apple = self.item(None, "apple")
        first = self.item("NV-1", "Delta")
        self.assertEqual(
            self.keys(),
            [key_of(each) for each in (first, beta, gamma, apple, banana)])

    def test_every_column_sorts(self) -> None:
        """Requirement: Article list (every column sorts)."""
        acids = make_category("Acids", label_de="Säure")
        esters = make_category("Esters", label_de="Ester")
        older = self.item("NV-1", "Beta", category=acids,
                          stocked_on=date(2025, 3, 1))
        newer = self.item("NV-2", "Gamma", category=esters,
                          stocked_on=date(2024, 1, 1))
        plain = self.item(None, "Alpha", stocked_on=date(2026, 2, 2))
        bare = self.item(None, "zeta")
        Item.objects.filter(pk=bare.pk).update(stocked_on=None)
        self.deliver(older, 1, date(2025, 6, 1))
        self.deliver(newer, 1, date(2025, 1, 1))
        a, b, c, d = (key_of(each) for each in (older, newer, plain, bare))
        cases = {
            "sort=number": [a, b, c, d],
            "sort=number&dir=desc": [b, a, c, d],
            "sort=name": [c, a, b, d],
            "sort=name&dir=desc": [d, b, a, c],
            "sort=category": [b, a, c, d],
            "sort=category&dir=desc": [a, b, c, d],
            "sort=introduced": [b, a, c, d],
            "sort=introduced&dir=desc": [c, a, b, d],
            "sort=first_delivery": [b, a, c, d],
            "sort=first_delivery&dir=desc": [a, b, c, d],
            "sort=bogus": [a, b, c, d],
        }
        for query, wanted in cases.items():
            with self.subTest(query=query):
                self.assertEqual(self.keys("?" + query), wanted)

    def test_articles_without_a_number(self) -> None:
        """Scenario: Articles without a number."""
        cinnamic = key_of(self.item("CH-0012"))
        unnumbered = key_of(self.numberless())
        self.assertEqual(self.keys("?unnumbered=1"), [unnumbered])
        self.assertEqual(self.keys("?q=zimt"), [cinnamic])

    def test_text_filter_q(self) -> None:
        """Requirement: Article list (`q` those in whose article number, or
        in whose substance's name or German name, the text is found
        regardless of case)."""
        cinnamic = key_of(self.item("CH-0012"))
        unnumbered = key_of(self.numberless())
        beta = key_of(self.item("X-1", "Beta Compound",
                                name_de="Beta-Stoff"))
        cases = {
            "ch-0012": [cinnamic],
            "CH-00": [cinnamic],
            "cinnamic-acid": [],
            "ZIMTSÄURE": [cinnamic],
            "(e)-cinnamic": [cinnamic],
            "compound-9": [],
            "neuverbindung": [unnumbered],
            "beta compound": [beta],
            "beta-stoff": [beta],
            "nichts": [],
        }
        for query, wanted in cases.items():
            with self.subTest(q=query):
                self.assertEqual(self.keys(f"?q={quote(query)}"), wanted)

    def test_category_filter_and_offered_categories(self) -> None:
        """Requirement: Article list (`category` those of the article
        category with that ID, the page offering each category in use)."""
        acids = make_category("Acids", label_de="Säure")
        esters = make_category("Esters", label_de="Ester")
        nv1 = key_of(self.item("NV-1", "Beta", category=acids))
        nv2 = key_of(self.item("NV-2", "Gamma", category=esters))
        nv3 = key_of(self.item("NV-3", "Delta", category=esters))
        self.item("NV-4", "Eta")
        self.assertEqual(self.keys(f"?category={acids.pk}"), [nv1])
        self.assertEqual(self.keys(f"?category={esters.pk}"), [nv2, nv3])
        self.assertEqual(self.keys("?category=nirgends"), [])
        self.assertEqual(self.keys("?category=999999"), [])
        offered = {o.get("value"): o.text() for o in
                   self.listing().find("select", name="category"
                                       ).find_all("option")
                   if o.get("value")}
        self.assertEqual(
            offered, {str(acids.pk): "Säure", str(esters.pk): "Ester"})

    def test_filters_combine_and_keep_their_values(self) -> None:
        """Requirement: Article list (GET parameters select the articles
        listed and keep their values)."""
        acids = make_category("Acids", label_de="Säure")
        esters = make_category("Esters", label_de="Ester")
        self.item("NV-1", "Beta", category=esters)
        gamma = key_of(self.item(None, "Gamma", category=esters))
        self.item(None, "Delta", category=acids)
        self.assertEqual(
            self.keys(f"?category={esters.pk}&unnumbered=1"),
            [gamma])
        root = self.listing(f"?q=ga&category={esters.pk}&unnumbered=1")
        self.assertEqual(field_value(root, "q"), "ga")
        self.assertEqual(field_value(root, "category"), str(esters.pk))
        self.assertEqual(field_value(root, "unnumbered"), "on")

    def test_the_list_needs_no_sign_in(self) -> None:
        self.item("CH-0012")
        self.assertEqual(self.client.get(ARTICLES).status_code, 200)

    def test_new_article_is_the_primary_action_for_signed_in_users(
            self) -> None:
        self.item("CH-0012")
        self.assertEqual(band_actions(self.listing()), [])
        self.client.force_login(self.kl)
        for language, label in (("de", "Neuer Artikel"),
                                ("en", "New article")):
            with self.subTest(language=language):
                self.enterContext(
                    override_settings(ORGSYNDB_LANGUAGE=language))
                primary = [a for a in band_actions(self.listing())
                           if "lab-button--primary" in a.classes]
                self.assertEqual([(a.get("href"), a.text()) for a in primary],
                                 [(NEW_ARTICLE, label)])
                self.assertIn("data-dialog", primary[0].attrs)


class ArticleDetailTests(ArticleListCase):

    def test_view_cookie_and_selected(self) -> None:
        """Requirement: Article list (the views `Tabelle` and `Details`,
        remembered in the cookie `article-list-view`, with one article
        selected by `selected=<key>`)."""
        first = key_of(self.item("NV-1", "Beta"))
        second = key_of(self.item("NV-2", "Gamma"))
        for cookie, want in ((None, "table"), ("table", "table"),
                             ("details", "details"), ("other", "table"),
                             ("", "table")):
            with self.subTest(cookie=cookie):
                root = self.listing(view=cookie)
                layout = root.find(attrs={"data-view": True})
                self.assertIsNotNone(layout)
                self.assertEqual(layout.get("data-view"), want)
        for view in VIEWS:
            for query, target in (("", first),
                                  (f"?selected={second}", second),
                                  ("?selected=nope", first),
                                  (f"?q=gamma&selected={first}", second)):
                with self.subTest(view=view, query=query):
                    root = self.listing(query, view)
                    self.assertEqual(marked(root), [target])
                    (row,) = [r for r in body_rows(root)
                              if r.get("data-item") == target]
                    self.assertEqual(row.get("hx-get"), detail_url(target))
                    self.assertEqual(
                        must_pane(root).get("data-item"), target)
            with self.subTest(view=view, empty=True):
                root = self.listing(f"?q=nothing&selected={first}", view)
                self.assertEqual(marked(root), [])
                self.assertFalse(must_pane(root).get("data-item"))

    def pane(self, key: str, signed_in: bool = False) -> Element:
        """The details pane of the article KEY in the list page."""
        if signed_in:
            self.client.force_login(self.kl)
        return must_pane(self.listing(f"?selected={key}", "details"))

    def test_details_of_an_article(self) -> None:
        """Scenario: Details of an article."""
        item = self.numberless()
        ident = key_of(item)
        pane = self.pane(ident, signed_in=True)
        heading = pane.find(("h2", "h3"))
        self.assertEqual(heading.text(), "Neuverbindung 9")
        self.assertIsNotNone(pane.find("a", href=page_url(ident)))
        rows = [r for r in widget(pane, "Gebinde").find_all("tr")
                if r.find("a", href=item_url(item))]
        self.assertEqual(len(rows), 1)
        self.assertIn("10", rows[0].text())
        link = pane.find("a", href=number_url(ident))
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Artikelnr. eintragen")
        self.assertIn("data-dialog", link.attrs)

    def test_detail_and_page_actions_follow_the_articles_number(self) -> None:
        unnumbered = key_of(self.numberless())
        cinnamic = key_of(self.item("CH-0012"))
        for ident, numbered in ((unnumbered, False), (cinnamic, True)):
            item_path = f"{NEW_ITEM}?article={ident}&fixed=1"
            number_path = number_url(ident)
            edit_path = page_url(ident) + "edit/"
            paths = {number_path: "Artikelnr. eintragen",
                     item_path: "Neues Gebinde", edit_path: "Bearbeiten"}
            for signed_in in (False, True):
                self.client.logout()
                if signed_in:
                    self.client.force_login(self.kl)
                surfaces = {"list": self.pane(ident),
                            "page": page(self.client.get(page_url(ident)))}
                for surface, root in surfaces.items():
                    with self.subTest(ident=ident, surface=surface,
                                      signed_in=signed_in):
                        for href, label in paths.items():
                            link = root.find("a", href=href)
                            if not signed_in or (numbered and
                                                 href == number_path):
                                self.assertIsNone(link)
                                continue
                            self.assertIsNotNone(link, href)
                            self.assertEqual(link.text(), label)
                            self.assertIn("data-dialog", link.attrs)
                            if href in (number_path, item_path):
                                primary = item_path if numbered else number_path
                                primary_class = (
                                    "pane-head__btn" if surface == "list"
                                    else "lab-button--primary")
                                self.assertEqual(
                                    primary_class in link.classes,
                                    href == primary)

    def test_the_details_show_the_parts_of_the_article_page(self) -> None:
        """Requirement: Article list (the parts `Artikeldaten`, `Gebinde`,
        `Prognose`, `Bulk` and `Aufträge` as the article's page shows
        them, its change history left to the page)."""
        esters = make_category("Esters", label_de="Ester")
        item = self.item("CH-0012", category=esters)
        ident = key_of(item)
        vessel = self.vessel("CH-0012", "mg", "50", number="B-1")
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        pane = self.pane(ident)
        self.assertEqual(sorted(title_of(w) for w in pane_widgets(pane)),
                         PANE_TITLES)
        self.assertEqual(pane.find(("h2", "h3")).text(),
                         page_url_heading(self, ident))
        self.assertIsNotNone(
            widget(pane, "Gebinde").find("a", href=item_url(item)))
        self.assertIsNotNone(
            widget(pane, "Bulk").find("a", href=vessel_url(vessel)))
        self.assertIsNotNone(widget(pane, "Aufträge").find(
            "a", href=f"/orders/{order.number}/"))
        self.assertIn("Ester", widget(pane, "Artikeldaten").text())
        self.assertIn(NO_FORECAST, widget(pane, "Prognose").text())

    def test_the_details_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        ident = key_of(self.item("CH-0012"))
        pane = self.pane(ident)
        self.assertEqual(
            sorted(title_of(w) for w in pane_widgets(pane)),
            ["Article data", "Bulk", "Containers", "Forecast", "Orders"])

    def test_the_details_endpoint(self) -> None:
        """Requirement: Article list (its details endpoint)."""
        item = self.item("CH-0012")
        ident = key_of(item)
        response = self.client.get(detail_url(ident), **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for tag in ("html", "head", "body", "main", "nav", "script"):
            self.assertEqual(root.find_all(tag), [], tag)
        found = [c for c in root.children if isinstance(c, Element)]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].get("id"), "item-detail")
        self.assertEqual(found[0].get("data-item"), ident)
        self.assertIsNotNone(found[0].find("a", href=page_url(ident)))
        self.assertIn("hx-request", {
            name.strip().lower()
            for name in response.get("Vary", "").split(",")})

    def test_non_htmx_details_redirect_to_the_list(self) -> None:
        item = self.item("CH-0012")
        ident = key_of(item)
        plain = self.client.get(detail_url(ident))
        self.assertIn(plain.status_code, (302, 303))
        target = urlsplit(plain["Location"])
        self.assertEqual(target.path, ARTICLES)
        self.assertEqual(parse_qs(target.query),
                         {"selected": [ident]})

    def test_an_id_that_names_no_article_answers_404(self) -> None:
        """Requirement: Article list (an ID that names no article answers
        404)."""
        cinnamic = key_of(self.item("CH-0012"))
        acetophenone = make_substance("Acetophenone")
        self.assertEqual(
            self.client.get(detail_url(cinnamic), **HTMX
                            ).status_code, 200)
        for ident in ("0", "nope", "cinnamic-acid", str(acetophenone.pk),
                      "CH-0012"):
            for extra in ({}, HTMX):
                with self.subTest(ident=ident, extra=bool(extra)):
                    self.assertEqual(
                        self.client.get(detail_url(ident), **extra
                                        ).status_code, 404)


def page_url_heading(case: ArticleListCase, key: str) -> str:
    """The heading of the article page of KEY."""
    return page(case.client.get(page_url(key))).find("h1").text()
