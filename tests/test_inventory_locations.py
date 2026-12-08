"""Tests of the items' locations and of ticking items into a delivery
note (end-product-inventory: Items, Item list, Delivery list, Item page
and Inventory forms)."""

import re

from inventory.models import DeliveryNote, Item

from . import field_value, make_article, make_place, make_user, page, table
from .inventory_support import (DELIVERIES, HISTORICAL_NOTE, LIST, NEW_ITEM,
                                NEW_OPEN, OPEN_DELIVERIES, FormCase,
                                InventoryCase, fresh,
                                item_url, note_url, open_data, still_open)
from .widget_support import history_widget, item_widget, kv

ADMIN_ITEMS = "/admin/inventory/item/"


def kept(item: Item, place: Any) -> Item:
    if isinstance(place, str):
        place = make_place(place) if place else None
    Item.objects.filter(pk=item.pk).update(place=place)
    return fresh(item)


def chosen_rows(root) -> list[str]:
    """The item chosen in each row of a note form, empty for none."""
    rows = []
    for select in root.find_all("select"):
        if select.closest("template") is not None:
            continue
        if not re.fullmatch(r"item_\d+", select.get("name", "")):
            continue
        options = select.find_all("option")
        chosen = [o for o in options if "selected" in o.attrs] or options[:1]
        rows.append(chosen[0].get("value", "") if chosen else "")
    return rows


class ItemFormTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        make_article(self.cinnamic, "CH-0012")

    def test_a_new_item_with_its_location(self) -> None:
        shelf = make_place("shelf-2", "Shelf 2", label_de="Fach 2")
        self.client.post(NEW_ITEM, {
            "article": str(self.cinnamic.pk), "size": "10", "unit": "umol",
            "quantity": "3",
            "stocked_on": "", "place": "shelf-2", "note": ""})
        item = Item.objects.get()
        self.assertEqual(item.place, shelf)

    def test_the_locations_are_optional(self) -> None:
        self.client.post(NEW_ITEM, {
            "article": str(self.cinnamic.pk), "size": "10", "unit": "umol",
            "quantity": "3",
            "stocked_on": "", "place": "", "note": ""})
        self.assertIsNone(Item.objects.get().place)

    def test_the_edit_form_changes_them(self) -> None:
        shelf = make_place("shelf-3", "Shelf 3", label_de="Fach 3")
        item = self.item("CH-0012")
        self.client.post(item_url(item, "edit"), {
            "note": "",
            "status": "active", "stocked_on": "2019-01-02",
            "place": "shelf-3"})
        self.assertEqual(fresh(item).place, shelf)

    def test_the_history_shows_them(self) -> None:
        room = make_place("room", "Room", label_de="Raum")
        shelf2 = make_place("shelf-2", "Shelf 2", room, label_de="Fach 2")
        make_place("shelf-3", "Shelf 3", room, label_de="Fach 3")
        item = self.item("CH-0012", place=shelf2)
        self.client.post(item_url(item, "edit"), {
            "note": "",
            "status": "active", "stocked_on": "2019-01-02",
            "place": "shelf-3"})
        history = history_widget(page(self.client.get(
            item_url(item)))).text()
        for shown in ("Lagerort", "Raum \u203a Fach 2", "Raum \u203a Fach 3"):
            with self.subTest(shown=shown):
                self.assertIn(shown, history)
        self.assertNotIn("Kein Feld", history)

    def test_the_admin_edits_them(self) -> None:
        self.client.force_login(make_user("boss", "BO", is_staff=True,
                                          is_superuser=True))
        item = self.item("CH-0012")
        names = {e.get("name") for e in page(self.client.get(
            f"{ADMIN_ITEMS}{item.pk}/change/")).find_all(("input", "select"))}
        self.assertIn("place", names)


class ListTests(InventoryCase):

    def test_a_single_location_collapses_to_compartment_and_box(self) -> None:
        room = make_place("room", "Room", label_de="Raum")
        shelf2 = make_place("shelf-2", "Shelf 2", room, label_de="Fach 2")
        shelf10 = make_place("shelf-10", "Shelf 10", room, label_de="Fach 10")
        box = make_place("box-7", "Box 7", shelf2)
        self.item("A-1", place=box)
        self.item("A-2", place=shelf10)
        self.item("A-3", place=room)
        make_place("unused-root")
        self.client.cookies["item-list-view"] = "details"
        root = page(self.client.get(LIST))
        header, rows = table(root)
        self.assertEqual(header[8], "Fach / Box")
        self.assertNotIn("Lagerort", header)
        self.assertIsNone(root.find("select", name="location"))
        self.assertEqual([(row["Fach / Box"].text(),
                           row["Fach / Box"].get("title")) for row in rows],
                         [("Fach 2 › Box 7", "Raum › Fach 2 › Box 7"),
                          ("Fach 10", "Raum › Fach 10"), ("Raum", "Raum")])
        details = root.find(id="item-detail")
        self.assertIn("Raum › Fach 2 › Box 7", details.text())
        for place, expected in (("shelf-2", ["A-1"]),
                                ("room", ["A-1", "A-2", "A-3"])):
            with self.subTest(place=place):
                filtered = page(self.client.get(LIST, {"place": place}))
                self.assertEqual(field_value(filtered, "place"), place)
                filtered_header, filtered_rows = table(filtered)
                self.assertEqual(filtered_header, header)
                self.assertEqual([row["Artikelnr."].text()
                                  for row in filtered_rows], expected)

    def test_the_filters_offer_the_values_in_use(self) -> None:
        room = make_place("room", "Room", label_de="Raum")
        make_place("shelf-10", "Shelf 10", room, label_de="Fach 10")
        make_place("shelf-2", "Shelf 2", room, label_de="Fach 2")
        kept(self.item("A-1"), "shelf-10")
        kept(self.item("A-2"), "shelf-2")
        self.item("A-3", place=room)
        root = page(self.client.get(LIST + "?place=shelf-10"))
        select = root.find("select", name="place")
        self.assertEqual([(option.get("value"), option.text())
                          for option in select.find_all("option")],
                         [("", "Alle"), ("room", "Raum"),
                          ("shelf-2", "Fach 2"), ("shelf-10", "Fach 10")])
        self.assertEqual(field_value(root, "place"), "shelf-10")

    def test_no_check_boxes_for_visitors(self) -> None:
        self.item("CH-0012")
        root = page(self.client.get(LIST))
        self.assertEqual(root.find_all("input", type="checkbox",
                                       name="item"), [])
        self.assertIsNone(root.find("form", id="pick"))


class TickingTests(FormCase):

    def test_ticking_rows(self) -> None:
        """Scenario: Ticking rows."""
        first = self.item("CH-0012")
        second = self.item("CH-0010")
        self.item(None, "Neuverbindung 9")
        root = page(self.client.get(LIST))
        boxes = root.find_all("input", type="checkbox", name="item")
        self.assertEqual(sorted(box.get("value") for box in boxes),
                         sorted([str(first.pk), str(second.pk)]))
        form = root.find("form", id="pick")
        self.assertEqual(form.get("method"), "get")
        self.assertEqual(form.get("action"), NEW_OPEN)
        self.assertTrue(all(box.get("form") == "pick" for box in boxes))
        self.assertIsNone(form.closest("form"))
        self.assertEqual(form.find("button").text(), "Auswahl abgeben")
        header, rows = table(root)
        self.assertEqual(sorted(row[header[0]].text() for row in rows
                                if row[header[0]].text()),
                         ["CH-0010", "CH-0012"])

    def test_delivery_rows_from_the_selection(self) -> None:
        """Scenario: A note from the selection."""
        a = self.item("CH-0012")
        b = self.item("CH-0010")
        c = self.item(None, "Neuverbindung 9")
        for url in (HISTORICAL_NOTE, NEW_OPEN):
            with self.subTest(url=url):
                root = page(self.client.get(
                    f"{url}?item={a.pk}&item={b.pk}&item={a.pk}"
                    f"&item={c.pk}&item=x&item=99999"))
                self.assertEqual(chosen_rows(root), [str(a.pk), str(b.pk)])

    def test_one_item_still_fills_the_first_row(self) -> None:
        a = self.item("CH-0012")
        root = page(self.client.get(f"{NEW_OPEN}?item={a.pk}"))
        self.assertEqual(chosen_rows(root), [str(a.pk)])

    def test_fifty_rows_at_most(self) -> None:
        items = [self.item(f"A-{n:02d}") for n in range(52)]
        query = "&".join(f"item={item.pk}" for item in items)
        root = page(self.client.get(f"{NEW_OPEN}?{query}"))
        self.assertEqual(chosen_rows(root),
                         [str(item.pk) for item in items[:50]])

    def test_the_selection_books_as_open_deliveries(self) -> None:
        a = self.item("CH-0012", quantity=5)
        b = self.item("CH-0010", quantity=5)
        done = self.client.post(NEW_OPEN, open_data((a, 1), (b, 2)))
        self.assertRedirects(done, OPEN_DELIVERIES,
                             fetch_redirect_response=False)
        self.assertEqual(len(still_open()), 2)
        self.assertFalse(DeliveryNote.objects.exists())
        self.assertEqual((fresh(a).quantity, fresh(b).quantity), (4, 3))

    def test_rows_name_the_location(self) -> None:
        """Scenario: Rows name the location."""
        shelf2 = make_place("shelf-2", "Shelf 2", label_de="Fach 2")
        box7 = make_place("box-7", "Box 7", shelf2)
        box4 = make_place("box-4", "Box 4")
        kept(self.item("CH-0012", "(E)-Zimtsäure", "100", "mg"), box7)
        kept(self.item("CH-0010", "Aspirin", "1", "g"), box4)
        self.item("CH-0016", "Isopentylacetat", "5", "g")
        labels = [option.text() for option in page(self.client.get(
            NEW_OPEN)).find("select", name="item_0").find_all("option")
            if option.get("value")]
        self.assertEqual(sorted(labels), sorted([
            "CH-0012 \u00b7 100 mg \u00b7 (E)-Zimts\u00e4ure \u00b7 Fach 2 \u203a Box 7",
            "CH-0010 \u00b7 1 g \u00b7 Aspirin \u00b7 Box 4",
            "CH-0016 \u00b7 5 g \u00b7 Isopentylacetat"]))


class PageTests(FormCase):

    def test_the_item_page_shows_the_locations(self) -> None:
        shelf2 = make_place("shelf-2", "Shelf 2", label_de="Fach 2")
        box7 = make_place("box-7", "Box 7", shelf2)
        item = kept(self.item("CH-0012"), box7)
        bare = self.item("CH-0010")
        for record, wanted in ((item, "Fach 2 \u203a Box 7"),
                               (bare, "\u2013")):
            with self.subTest(item=record.article.article_number):
                data = kv(item_widget(page(self.client.get(
                    item_url(record)))))
                self.assertEqual(data["Lagerort"].text(), wanted)

    def test_a_pick_list(self) -> None:
        """Scenario: A pick list."""
        shelf2 = make_place("shelf-2", "Shelf 2", label_de="Fach 2")
        box7 = make_place("box-7", "Box 7", shelf2)
        item = kept(self.item("CH-0012", quantity=5), box7)
        note = self.deliver(item, 2)
        header, rows = table(page(self.client.get(note_url(note))))
        self.assertIn("Lagerort", header)
        self.assertEqual(rows[0]["Lagerort"].text(),
                         "Fach 2 \u203a Box 7")
        self.assertTrue(DELIVERIES)
