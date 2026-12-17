"""Historical delivery notes and their form on the maintenance page."""

import json

from inventory.models import DeliveryNote

from . import Element, field_value, make_recipient, page
from . import navigation_support as ns
from .demo_support import SeededCase
from .inventory_support import (HISTORICAL_NOTE, MAINTENANCE, TODAY,
                                InventoryCase,
                                historical_line, historical_note, note_data,
                                note_url)
from .main_lists_support import (HTMX, aria_sorts, band_part, band_tabs,
                                 body_rows, main_table, marked, must_pane,
                                 row_keys)
from .test_inventory_dialogs import current, region


def maintenance_note_url(note: DeliveryNote) -> str:
    return note_url(note) + "?from=maintenance"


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
                self.assertEqual(band_tabs(main), [
                    ("Historische Lieferscheine", MAINTENANCE,
                     len(notes), "page"),
                ])
                self.assertIsNotNone(main_table(main))
                links = [row.find("a") for row in body_rows(main)]
                self.assertEqual(
                    [a.get("href") for a in links],
                    [maintenance_note_url(note) for note in notes])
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
        action = band_part(root, "actions").find("a", href=HISTORICAL_NOTE)
        self.assertIsNotNone(action)
        self.assertEqual(action.text(), "Historischer Lieferschein")
        self.assertIn("data-dialog", action.attrs)
        self.assertIn("lab-button--primary", action.classes)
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
        href = maintenance_note_url(note)
        link = after.find("a", href=href)
        self.assertIsNotNone(link, "the saved note is missing")
        refreshed = region(link)
        self.assertIsNotNone(refreshed, "the saved note lies outside refresh")
        key = refreshed.get("id")
        self.assertTrue(key, "the refresh region needs an ID")
        old_regions = before.find_all(id=key, attrs={"data-refresh": True})
        self.assertEqual(len(old_regions), 1)
        self.assertEqual(len(after.find_all(id=key)), 1)
        self.assertIsNone(old_regions[0].find("a", href=href))
        if previous is not None:
            earlier = maintenance_note_url(previous)
            self.assertIsNotNone(old_regions[0].find("a", href=earlier))
            self.assertIsNotNone(refreshed.find("a", href=earlier))

    def test_the_first_note_appears_in_the_empty_list_after_save(self) -> None:
        self.assertFalse(DeliveryNote.objects.exists())
        self.assert_note_appears_after_save()

    def test_a_saved_note_appears_alongside_existing_notes(self) -> None:
        previous = historical_note(
            self.kl, date=TODAY, lines=[historical_line(self.item(), 1)])
        self.assert_note_appears_after_save(previous)


class HistoricalListTests(InventoryCase):

    def setUp(self) -> None:
        super().setUp()
        self.item_record = self.item("CH-0012", quantity=5)
        self.weber = make_recipient("AK Weber")
        production = make_recipient("Production", label_de="Produktion")
        self.first = historical_note(
            self.kl, date=TODAY.replace(day=1), number="LS-101",
            recipient=self.weber, lines=[historical_line(self.item_record, 1)])
        self.second = historical_note(
            self.kl, date=TODAY, number="LS-102", recipient=production,
            lines=[historical_line(self.item_record, 2)])
        self.current = self.deliver(self.item_record, 1, number="LS-103",
                                    recipient=self.weber)
        self.deliver(self.item_record, 1, number="LS-104", recipient="Other")

    def listing(self, query: str = "") -> Element:
        response = self.client.get(MAINTENANCE + query)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_the_filters_keep_their_values_and_list_historical_notes(
            self) -> None:
        for field, value, note in (
                ("recipient", str(self.weber.pk), self.first),
                ("q", "pRoDuKtIoN", self.second),
                ("q", "production", self.second),
                ("q", "ls-101", self.first)):
            with self.subTest(field=field, value=value):
                root = self.listing(f"?{field}={value}")
                self.assertEqual(row_keys(root), [str(note.pk)])
                form = root.find(id="filters")
                self.assertEqual(field_value(form, field), value)
                recipients = form.find("select", name="recipient")
                self.assertEqual({option.text() for option in
                                  recipients.find_all("option")
                                  if option.get("value")},
                                 {"AK Weber", "Produktion"})

    def test_an_unknown_recipient_lists_no_note(self) -> None:
        historical_note(self.kl, date=TODAY, number="LS-105",
                        lines=[historical_line(self.item_record, 1)])
        for value in ("bogus", "999999"):
            with self.subTest(value=value):
                self.assertEqual(
                    row_keys(self.listing(f"?recipient={value}")), [])

    def test_sorting_keeps_the_selected_note(self) -> None:
        default = self.listing()
        self.assertEqual(aria_sorts(default), [None, "descending", None, None])
        root = self.listing(f"?sort=number&selected={self.second.pk}")
        self.assertEqual(row_keys(root),
                         [str(self.first.pk), str(self.second.pk)])
        self.assertEqual(aria_sorts(root), ["ascending", None, None, None])
        self.assertEqual(marked(root), [str(self.second.pk)])
        self.assertEqual(must_pane(root).get("data-item"), str(self.second.pk))

    def test_the_details_endpoint_serves_a_historical_note_pane(self) -> None:
        path = f"{MAINTENANCE}{self.second.pk}/detail/"
        response = self.client.get(path, **HTMX)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertIsNone(root.find("html"))
        pane = must_pane(root)
        self.assertEqual(pane.get("data-item"), str(self.second.pk))
        self.assertIn(self.second.number, pane.text())
        self.assertIn("CH-0012", pane.text())
        self.assertIsNotNone(
            pane.find("a", href=maintenance_note_url(self.second)))

    def test_the_details_endpoint_redirects_only_for_a_historical_note(
            self) -> None:
        self.assertRedirects(
            self.client.get(f"{MAINTENANCE}{self.second.pk}/detail/"),
            f"{MAINTENANCE}?selected={self.second.pk}")
        for key in (self.current.pk, 999999):
            with self.subTest(key=key):
                self.assertEqual(self.client.get(
                    f"{MAINTENANCE}{key}/detail/", **HTMX).status_code, 404)
