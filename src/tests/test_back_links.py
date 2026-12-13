"""Tests of the back links on the lab's record pages (web-app: Back
links), on the pages of the demo data set."""

from typing import Iterator
from urllib.parse import urlsplit

from django.test import override_settings

from . import Element, page
from .demo_support import SeededCase
from .main_lists_support import marked, must_pane, query_of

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
        none for an item and a notebook."""
        from inventory.models import Batch, DeliveryNote, Item, Vessel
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
            "notebook": None,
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

    def check_links(self) -> None:
        """Assert the contract of the back links on every kind of
        record page in the language the site has now."""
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
                self.assertEqual(links[0].text(hidden),
                                 listing.find("h1").text())
                self.assertNotEqual(listing.find("h1").text(), "")
                self.assertEqual(back.text(hidden),
                                 listing.find("h1").text())
                arrows = [e for e in back.walk() if hidden(e)]
                self.assertEqual([e.text() for e in arrows], [ARROW])
                self.assertTrue(back.text().startswith(ARROW))
                self.assertEqual(
                    [a for a in root.find_all("a")
                     if urlsplit(a.get("href") or "").path == list_url
                     and not in_navigation(a)],
                    [links[0]])

    def test_back_links_match_their_lists(self) -> None:
        """Scenario: Back links match their lists."""
        self.check_links()

    def test_english_back_links(self) -> None:
        """Scenario: English back links."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.check_links()
        for kind, wanted in (("article", "End products"),
                             ("substance", "Substances")):
            with self.subTest(kind=kind):
                root = self.get(self.url_of(kind))
                self.assertEqual(
                    self.back_link(root).find("a").text(hidden), wanted)
        article = self.get(self.url_of("article"))
        item = self.get(self.url_of("item"))
        self.assertEqual(self.back_link(item).find("a").text(hidden),
                         article.find("h1").text())
        self.assertRegex(article.find("h1").text(), r" · \S")

    def test_the_text_is_the_lists_german_heading(self) -> None:
        """Scenario: Back links match their lists (the table's German
        headings)."""
        found = {kind: self.back_link(root).find("a").text(hidden)
                 for kind, root, _, _ in self.pages()}
        self.assertEqual(found["article"], "Endprodukte")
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
            "notebook": "/journal/",
        }
        from inventory.models import Vessel
        from tasks.models import Order
        keys = self.selections()
        from inventory.models import Item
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

    def test_the_notebook_link_carries_no_selected(self) -> None:
        from journal.models import Notebook
        root = self.get(f"/journal/{Notebook.objects.first().code}/")
        href = self.back_link(root).find("a").get("href")
        self.assertEqual(href, "/journal/")
        self.assertEqual(query_of(href), {})

    def test_each_list_selects_the_record_its_back_link_names(
            self) -> None:
        """Scenario: Back links match their lists (each list page
        selects the record its back link names)."""
        for kind, root, _, _ in self.pages():
            link = self.back_link(root).find("a")
            names = query_of(link.get("href")).get("selected")
            if kind in ("item", "notebook"):
                self.assertIsNone(names)
                continue
            with self.subTest(kind=kind):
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

    def test_the_notebook_page_keeps_no_plain_link(self) -> None:
        """Requirement: Back links (the notebook page's former plain
        link to ``/journal/`` is gone)."""
        from journal.models import Notebook
        root = self.get(f"/journal/{Notebook.objects.first().code}/")
        links = [a for a in root.find_all("a")
                 if a.get("href") == "/journal/"
                 and not in_navigation(a)]
        self.assertEqual(len(links), 1)
        self.assertIsNotNone(links[0].closest("p"))
        self.assertIn("lab-back", links[0].closest("p").classes)
