"""Tests of the back links on the lab's record pages (web-app: Back
links), on the pages of the demo data set."""

from typing import Iterator
from urllib.parse import parse_qs, urlsplit

from django.test import override_settings

from . import Element, page
from .demo_support import SeededCase
from .main_lists_support import marked, must_pane, query_of, tab_label

ARROW = "←"


def position(order: list[Element], found: Element) -> int:
    """The place of ``found`` in the document ORDER of elements."""
    return next(index for index, each in enumerate(order)
                if each is found)


def in_navigation(link: Element) -> bool:
    """Whether ``link`` stands in a ``nav``: the page's navigation or
    its section tabs."""
    return link.closest("nav") is not None


def hidden(found: Element) -> bool:
    return found.get("aria-hidden") == "true"


class BackLinkTests(SeededCase):

    def records(self) -> list[tuple[str, str, str]]:
        """One page of each kind of record: its name, its URL and the
        URL of the list it belongs to."""
        from inventory.models import Batch, DeliveryNote, Item, Vessel
        from journal.models import Notebook
        from registry.models import Substance
        from tasks.models import Order
        item = Item.objects.first()
        return [
            ("article",
             f"/inventory/articles/{item.article.substance_id}/",
             "/inventory/end-products/articles/"),
            ("item", f"/inventory/items/{item.pk}/",
             f"/inventory/articles/{item.article.substance_id}/"),
            ("batch",
             f"/inventory/batches/{Batch.objects.first().pk}/",
             "/inventory/batches/"),
            ("vessel",
             f"/inventory/vessels/{Vessel.objects.first().pk}/",
             "/inventory/vessels/"),
            ("delivery note",
             f"/inventory/deliveries/{DeliveryNote.objects.first().pk}/",
             "/inventory/deliveries/"),
            ("order", f"/orders/{Order.objects.first().number}/",
             "/orders/"),
            ("substance",
             f"/registry/substances/{Substance.objects.first().pk}/",
             "/registry/"),
            ("notebook", f"/journal/{Notebook.objects.first().code}/",
             "/journal/"),
        ]

    def url_of(self, kind: str) -> str:
        """The URL of the record page of KIND."""
        return next(url for each, url, _ in self.records()
                    if each == kind)

    def selections(self) -> dict[str, str | None]:
        """The ``selected`` that the back link of each kind of record
        names: the record's key, the ID of its substance for an article,
        none for an item."""
        from inventory.models import Batch, DeliveryNote, Item, Vessel
        from journal.models import Notebook
        from registry.models import Substance
        from tasks.models import Order
        return {
            "article": str(Item.objects.first().article.substance_id),
            "item": None,
            "batch": str(Batch.objects.first().pk),
            "vessel": str(Vessel.objects.first().pk),
            "delivery note": str(DeliveryNote.objects.first().pk),
            "order": Order.objects.first().number,
            "substance": str(Substance.objects.first().pk),
            "notebook": Notebook.objects.first().code,
        }

    def pages(self) -> Iterator[tuple[str, Element, str, Element]]:
        """Each record page, with its kind, the URL of its list and the
        list's page."""
        for kind, url, list_url in self.records():
            yield kind, self.get(url), list_url, self.get(list_url)

    def back_link(self, root: Element) -> Element:
        found = root.find_all("p", "lab-back")
        self.assertEqual(len(found), 1)
        return found[0]

    def check_links(self, article_label: str) -> None:
        """Assert the contract of the back links on every kind of
        record page in the language the site has now."""
        from inventory.models import Item
        number = Item.objects.first().article.article_number
        self.assertTrue(number)
        for kind, root, list_url, listing in self.pages():
            with self.subTest(kind=kind):
                back = self.back_link(root)
                links = back.find_all("a")
                key = self.selections()[kind]
                self.assertEqual(len(links), 1)
                href = links[0].get("href")
                self.assertEqual(href.split("?")[0], list_url)
                if key is None:
                    self.assertEqual(href, list_url)
                else:
                    self.assertEqual(query_of(href).get("selected"), [key])
                tab = listing.find("nav", cls="menu-tabs")
                current = (tab.find("a", attrs={"aria-current": "page"})
                           if tab else None)
                heading = (tab_label(current) if current
                           else listing.find("h1").text())
                self.assertNotEqual(heading, "")
                expected = (f"{article_label} {number}" if kind == "item"
                            else heading)
                self.assertEqual(links[0].text(hidden), expected)
                self.assertEqual(back.text(hidden), expected)
                arrows = [e for e in back.walk() if hidden(e)]
                self.assertEqual([e.text() for e in arrows], [ARROW])
                self.assertTrue(back.text().startswith(ARROW))
                own = set(parse_qs(urlsplit(links[0].get("href")).query))
                self.assertEqual(
                    [a for a in root.find_all("a")
                     if urlsplit(a.get("href") or "").path == list_url
                     and set(parse_qs(urlsplit(a.get("href")).query)) <= own
                     and not in_navigation(a)],
                    [links[0]])

    def test_back_links_match_their_lists(self) -> None:
        """Scenario: Back links match their lists."""
        self.check_links("Artikel")

    def test_english_back_links(self) -> None:
        """Scenario: English back links."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.check_links("Article")
        for kind, wanted in (("article", "Articles"),
                             ("delivery note", "Delivery notes"),
                             ("notebook", "Lab notebooks"),
                             ("substance", "Substances")):
            with self.subTest(kind=kind):
                root = self.get(self.url_of(kind))
                self.assertEqual(
                    self.back_link(root).find("a").text(hidden), wanted)

    def test_the_german_labels_name_the_lists(self) -> None:
        """Scenario: Back links match their lists (the table's German
        headings)."""
        found = {kind: self.back_link(root).find("a").text(hidden)
                 for kind, root, _, _ in self.pages()}
        self.assertEqual(found["article"], "Artikel")
        self.assertEqual(found["delivery note"], "Lieferscheine")
        self.assertEqual(found["substance"], "Substanzen")
        self.assertEqual(found["notebook"], "Laborjournale")

    def test_the_addresses_name_the_record_in_selected(self) -> None:
        """Requirement: Back links (the table of addresses)."""
        wanted = {
            "article": "/inventory/end-products/articles/?selected={}",
            "item": "/inventory/articles/{}/",
            "batch": "/inventory/batches/?selected={}",
            "vessel": "/inventory/vessels/?{}selected={}",
            "delivery note": "/inventory/deliveries/?selected={}",
            "order": "/orders/?{}selected={}",
            "substance": "/registry/?selected={}",
            "notebook": "/journal/?selected={}",
        }
        from inventory.models import Vessel
        from tasks.models import Order
        keys = self.selections()
        keys["item"] = keys["article"]
        # A list that hides the record by default is told to show it.
        hidden = {
            "order": "" if Order.objects.get(number=keys["order"]).active
            else "state=all&",
            "vessel": "" if Vessel.objects.get(pk=keys["vessel"]).amount
            else "empty=1&",
        }
        for kind, url, _ in self.records():
            with self.subTest(kind=kind):
                link = self.back_link(self.get(url)).find("a")
                args = ((hidden[kind], keys[kind]) if kind in hidden
                        else (keys[kind],))
                self.assertEqual(link.get("href"),
                                 wanted[kind].format(*args))
                self.assertIn("data-back", link.attrs)

    def test_each_list_selects_the_record_its_back_link_names(
            self) -> None:
        """Scenario: Back links match their lists (each list page
        selects the record its back link names)."""
        for kind, root, _, _ in self.pages():
            link = self.back_link(root).find("a")
            names = query_of(link.get("href")).get("selected")
            if kind == "item":
                self.assertIsNone(names)
                continue
            with self.subTest(kind=kind):
                self.assertIsNotNone(names)
                self.assertEqual(len(names), 1)
                listing = self.get(link.get("href"))
                self.assertEqual(marked(listing), names)
                self.assertEqual(must_pane(listing).get("data-item"),
                                 names[0])

    def test_the_back_link_stands_after_the_demo_note(self) -> None:
        """Requirement: Back links (after the notices of the page
        shell, before the heading)."""
        for kind, root, _, _ in self.pages():
            with self.subTest(kind=kind):
                note = root.find("p", "lab-demo")
                self.assertIsNotNone(note)
                walked = list(root.walk())
                back = self.back_link(root)
                self.assertLess(position(walked, note),
                                position(walked, back))
                self.assertLess(position(walked, back),
                                position(walked, root.find("h1")))

    def test_the_back_link_stands_after_the_messages(self) -> None:
        """Requirement: Back links (after the notices of the page
        shell: the demo note and the messages)."""
        self.client.force_login(self.account("tbauer"))
        response = self.client.post("/orders/P-001/start/", follow=True)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        note = root.find("p", "lab-demo")
        self.assertIsNotNone(note)
        messages = root.find(cls="lab-messages")
        self.assertIsNotNone(messages)
        walked = list(root.walk())
        back = self.back_link(root)
        self.assertLess(position(walked, note), position(walked, messages))
        self.assertLess(position(walked, messages), position(walked, back))
        self.assertLess(position(walked, back),
                        position(walked, root.find("h1")))


    def test_a_historical_note_returns_to_its_source_list(self) -> None:
        from inventory.models import DeliveryNote

        note = DeliveryNote.objects.filter(historical=True).first()
        path = f"/inventory/deliveries/{note.pk}/"
        link = self.get("/maintenance/").find("a",
                                              href=path + "?from=maintenance")
        self.assertIsNotNone(link)
        cases = (
            (link.get("href"), "/maintenance/", "Historische Lieferscheine"),
            (path, "/inventory/deliveries/", "Lieferscheine"),
        )
        for address, listing, label in cases:
            with self.subTest(address=address):
                back = self.back_link(self.get(address)).find("a")
                self.assertEqual(back.get("href"),
                                 f"{listing}?selected={note.pk}")
                self.assertEqual(back.text(hidden), label)
                self.assertEqual(marked(self.get(back.get("href"))),
                                 [str(note.pk)])
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            back = self.back_link(self.get(link.get("href"))).find("a")
            self.assertEqual(back.text(hidden), "Historical delivery notes")
