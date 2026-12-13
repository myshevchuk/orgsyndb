"""The tables of records in the widgets of the batch, vessel, delivery
note, order and notebook pages sort in the browser (web-app: Widgets,
"Widget and pane tables sort in the browser")."""

import re

from inventory.models import DeliveryNote, Vessel

from . import Element, make_order, page
from .inventory_support import InventoryCase, batch_url, note_url, vessel_url
from .journal_support import entry_of, make_notebook
from .main_lists_support import lists_records, unsorted_reasons

SHOWN_DATE = re.compile(r"\A(\d{2})\.(\d{2})\.(\d{4})( \d{2}:\d{2})?\Z")


class RecordPageTablesTests(InventoryCase):

    def setUp(self) -> None:
        super().setUp()
        item = self.item()
        self.filling(item, 2)
        self.vessel_ = Vessel.objects.get()
        self.deliver(item, 1, batch=self.vessel_.batch)
        self.order = make_order(self.kl, substance="CH-0001")
        make_notebook("AE-1", user=self.kl)
        entry_of("AE-1/1")

    def pages(self) -> dict[str, Element]:
        self.client.force_login(self.kl)
        addresses = {
            "batch": batch_url(self.vessel_.batch),
            "vessel": vessel_url(self.vessel_),
            "note": note_url(DeliveryNote.objects.get()),
            "order": f"/orders/{self.order.number}/",
            "notebook": "/journal/AE-1/",
        }
        return {name: page(self.client.get(address))
                for name, address in addresses.items()}

    def test_every_table_of_records_is_sortable(self) -> None:
        for name, root in self.pages().items():
            with self.subTest(page=name):
                main = root.find("main")
                # The order page shows its forecast in the summary, so a
                # order without steps lists no records in a table.
                if name != "order":
                    self.assertTrue([t for t in main.find_all("table")
                                     if lists_records(t)])
                self.assertEqual(unsorted_reasons(main), [])

    def test_every_date_carries_its_iso_key(self) -> None:
        for name, root in self.pages().items():
            for grid in root.find("main").find_all("table"):
                if not lists_records(grid):
                    continue
                for cell in grid.find_all("td"):
                    shown = SHOWN_DATE.match(cell.text().strip())
                    if shown is None:
                        continue
                    day, month, year, time = shown.groups()
                    with self.subTest(page=name, cell=cell.text()):
                        self.assertTrue(
                            (cell.get("data-sort") or "").startswith(
                                f"{year}-{month}-{day}"))
