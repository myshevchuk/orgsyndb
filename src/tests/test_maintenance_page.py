"""The catch-up actions and navigation of the lab maintenance page."""

from . import page
from .inventory_support import HISTORICAL_NOTE, MAINTENANCE, InventoryCase
from .test_inventory_dialogs import HTMX


class MaintenancePageTests(InventoryCase):

    def test_maintenance_page_and_navigation(self) -> None:
        """Scenario: The maintenance page."""
        for signed_in in (False, True):
            with self.subTest(signed_in=signed_in):
                if signed_in:
                    self.client.force_login(self.kl)
                response = self.client.get(MAINTENANCE)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                main = root.find("main")
                self.assertEqual(main.find("h1").text(), "Wartung")
                self.assertIn("Historischer Lieferschein", main.text())
                navigation = [link for nav in root.find_all("nav")
                              for link in nav.find_all("a", href=MAINTENANCE)]
                self.assertTrue(navigation, "no maintenance navigation link")
                for link in navigation:
                    self.assertEqual(link.text(), "Wartung")
                    self.assertEqual(link.get("aria-current"), "page")

                action = main.find("a", href=HISTORICAL_NOTE)
                if signed_in:
                    self.assertIsNotNone(action)
                    self.assertEqual(action.text(), "Historischer Lieferschein")
                    self.assertIn("data-dialog", action.attrs)
                    opened = self.client.get(action.get("href"), **HTMX)
                    self.assertEqual(opened.status_code, 200)
                    form = page(opened).find("form")
                    self.assertEqual(form.get("hx-target"), "#lab-dialog-body")
                else:
                    self.assertIsNone(action)
