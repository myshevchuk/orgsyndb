"""Historical delivery notes and their form on the maintenance page."""

import json
import re

from inventory.models import DeliveryNote

from . import Element, page
from . import navigation_support as ns
from .demo_support import SeededCase
from .inventory_support import (HISTORICAL_NOTE, MAINTENANCE, TODAY,
                                InventoryCase,
                                historical_line, historical_note, note_data,
                                note_url)
from .test_inventory_dialogs import current, region


class MaintenancePageTests(SeededCase):

    def test_historical_notes_are_listed_for_every_reader(self) -> None:
        notes = list(DeliveryNote.objects.filter(historical=True)
                     .order_by("-date", "-created_at", "-pk"))
        self.assertGreater(len(notes), 1)
        self.assertEqual(sum(note.reversed for note in notes), 1)
        self.assertTrue(DeliveryNote.objects.filter(historical=False).exists())
        for signed_in in (False, True):
            with self.subTest(signed_in=signed_in):
                if signed_in:
                    self.client.force_login(self.account("klehmann"))
                main = self.get(MAINTENANCE).find("main")
                self.assertEqual(main.find("h1").text(), "Wartung")
                links = [a for a in main.find_all("a")
                         if re.fullmatch(r"/inventory/deliveries/\d+/",
                                         a.get("href", ""))]
                self.assertEqual([a.get("href") for a in links],
                                 [note_url(note) for note in notes])
                for link, note in zip(links, notes):
                    with self.subTest(note=note.number):
                        self.assertEqual(link.text(), str(note))
                        row = link.closest("tr")
                        self.assertIsNotNone(row)
                        self.assertIsNotNone(row.closest("table"))
                        cells = [cell.text()
                                 for cell in row.find_all(("td", "th"))]
                        self.assertIn(note.date.strftime("%d.%m.%Y"), cells)
                        if note.recipient:
                            label = (note.recipient.label_de
                                     or note.recipient.label)
                            self.assertIn(label, cells)
                        self.assertIn(str(note.lines.count()), cells)
                        self.assertEqual("storniert" in row.text(),
                                         note.reversed)

    def test_the_form_opens_in_a_dialog_only_for_a_signed_in_user(
            self) -> None:
        root = self.get(MAINTENANCE)
        self.assertIsNone(root.find("main").find("a", href=HISTORICAL_NOTE))
        self.client.force_login(self.account("klehmann"))
        root = self.get(MAINTENANCE)
        action = root.find("main").find("a", href=HISTORICAL_NOTE)
        self.assertIsNotNone(action)
        self.assertEqual(action.text(), "Historischer Lieferschein")
        self.assertIn("data-dialog", action.attrs)
        opened = self.client.get(action.get("href"), **current(MAINTENANCE))
        self.assertEqual(opened.status_code, 200)
        form = page(opened).find("form")
        self.assertIsNotNone(form)
        self.assertEqual(form.get("hx-target"), "#lab-dialog-body")

    def test_the_sidebar_links_and_marks_the_page(self) -> None:
        response = self.client.get(MAINTENANCE)
        ns.assert_current(self, response, MAINTENANCE)
        link = ns.nav(page(response)).find("a", href=MAINTENANCE)
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), page(response).find("h1").text())


class MaintenanceRefreshTests(InventoryCase):

    def maintenance(self) -> Element:
        response = self.client.get(MAINTENANCE)
        self.assertEqual(response.status_code, 200)
        main = page(response).find("main")
        self.assertIsNotNone(main)
        return main

    def test_the_empty_list_has_a_refresh_region(self) -> None:
        self.assertFalse(DeliveryNote.objects.exists())
        main = self.maintenance()
        self.assertTrue(
            [node for node in main.find_all(attrs={"data-refresh": True})
             if node.get("id")],
            "the empty list has no refresh region with an ID")

    def assert_note_appears_after_save(
            self, previous: DeliveryNote | None = None) -> None:
        self.client.force_login(self.kl)
        before = self.maintenance()
        action = before.find("a", href=HISTORICAL_NOTE)
        self.assertIsNotNone(action)
        done = self.client.post(action.get("href"), note_data(
            (self.item("CH-0002"), 1), number="LS-101"),
            **current(MAINTENANCE))
        self.assertEqual(done.status_code, 204)
        self.assertIn("lab-saved", json.loads(done["HX-Trigger"]))

        note = DeliveryNote.objects.get(number="LS-101")
        after = self.maintenance()
        link = after.find("a", href=note_url(note))
        self.assertIsNotNone(link, "the saved note is missing")
        refreshed = region(link)
        self.assertIsNotNone(refreshed, "the saved note lies outside refresh")
        key = refreshed.get("id")
        self.assertTrue(key, "the refresh region needs an ID")
        old_regions = before.find_all(id=key, attrs={"data-refresh": True})
        self.assertEqual(len(old_regions), 1)
        self.assertEqual(len(after.find_all(id=key)), 1)
        self.assertIsNone(old_regions[0].find("a", href=note_url(note)))
        if previous is not None:
            self.assertIsNotNone(old_regions[0].find(
                "a", href=note_url(previous)))
            self.assertIsNotNone(refreshed.find("a", href=note_url(previous)))

    def test_the_first_note_appears_in_the_empty_list_after_save(self) -> None:
        self.assertFalse(DeliveryNote.objects.exists())
        self.assert_note_appears_after_save()

    def test_a_saved_note_appears_alongside_existing_notes(self) -> None:
        previous = historical_note(
            self.kl, date=TODAY, lines=[historical_line(self.item(), 1)])
        self.assert_note_appears_after_save(previous)
