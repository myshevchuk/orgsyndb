"""Order workbench interactions that need a browser."""

import re
from datetime import timedelta

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from . import (make_order, make_place, make_vessel, order_url, past, run_of,
               substance_for)
from .browser_support import BrowserCase
from .order_support import make_product_batch


@pytest.mark.browser
class OrderWorkbenchBrowserTests(BrowserCase):

    def test_end_dialog_replaces_the_order_content_in_the_same_document(
            self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        make_product_batch(order)
        self.page.goto(order_url(order))
        self.mark_document()
        self.page.get_by_role("link", name="Abschließen", exact=True).click()
        dialog = self.page.get_by_role(
            "dialog", name=f"Auftrag {order.number} abschließen")
        expect(dialog).to_be_visible()
        end = dialog.get_by_label(re.compile(r"^Ende\b"))
        today = timezone.localdate()
        expect(end).to_have_value(today.isoformat())
        end.fill((today + timedelta(days=1)).isoformat())
        submit = dialog.get_by_role("button", name="Abschließen", exact=True)
        # Submit the server form even if the date input has a native max.
        end.evaluate("(field) => field.form.noValidate = true")
        submit.click()
        expect(dialog).to_be_visible()
        expect(end).to_have_attribute("aria-invalid", "true")
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        self.assert_same_document()

        yesterday = today - timedelta(days=1)
        end.fill(yesterday.isoformat())
        submit.click()
        expect(dialog).to_be_hidden()
        outline = self.page.locator("#task-outline")
        expect(outline.get_by_text("Abgeschlossen", exact=True)
               ).to_be_visible()
        expect(outline.get_by_text("Fortschritt", exact=True)).to_be_visible()
        expect(outline.get_by_text("[1/1]", exact=True).first).to_be_visible()
        expect(outline.get_by_text("Stufe 1", exact=True).first
               ).to_be_visible()
        self.assert_same_document()
        order.refresh_from_db()
        self.assertEqual(order.ended, yesterday)

    def test_withdrawal_search_matches_each_column_except_amount(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        run_of(order.stages.get())
        target = make_vessel(
            self.user, substance=substance_for("Benzil"), source="bought",
            supplier_batch="L260100", amount="100", unit="g",
            location=make_place("Chemical cabinet 1",
                                label_de="Chemikalienschrank 1"))
        other = make_vessel(
            self.user, substance=order.substance, number="KL0412",
            amount="20", unit="g", location="Shelf")
        self.page.goto(order_url(order))
        dialog = self.open_form("Entnahme buchen")
        search = dialog.locator('input[type="search"]')
        target_row = dialog.get_by_role("row").filter(has_text=str(target))
        other_row = dialog.get_by_role("row").filter(has_text=str(other))
        expect(target_row).to_be_visible()
        expect(other_row).to_be_visible()

        self.mark_document()
        for query in ("l260100", "cHeMiKaLiEnScHrAnK", "HANDELSCHEMIKALIE"):
            with self.subTest(query=query):
                search.fill(query)
                expect(target_row).to_be_visible()
                expect(other_row).to_be_hidden()
        search.fill("100 g")
        expect(target_row).to_be_hidden()
        expect(other_row).to_be_hidden()
        search.fill(target.batch.substance.shown_name.swapcase())
        expect(target_row).to_be_visible()
        expect(other_row).to_be_hidden()
        search.clear()
        expect(other_row).to_be_visible()

        target_row.get_by_role("radio").check()
        other_row.get_by_role("radio").check()
        expect(target_row.get_by_role("radio")).not_to_be_checked()
        expect(other_row.get_by_role("radio")).to_be_checked()
        self.assert_same_document()
