"""Browser tests of procedure section previews and reagent rows
(procedures: Procedure forms, Procedure text)."""

from decimal import Decimal

import pytest
from playwright.sync_api import expect

from . import make_substance
from .browser_support import BrowserCase, choice, choose, save
from .collection_support import make_procedure


@pytest.mark.browser
class ProcedureBrowserTests(BrowserCase):
    """Browser tests for section previews and adding/removing reagent
    rows."""

    def setUp(self) -> None:
        super().setUp()
        from vocabulary.models import ReactionType
        ReactionType.objects.get_or_create(
            key="acylation", defaults={"label": "Acylation"})
        self.salicylic = make_substance(
            "salicylic-acid", "Salicylic acid", name_de="Salicylsäure",
            mw="138.12")
        self.acetic = make_substance(
            "acetic-anhydride", "Acetic anhydride",
            name_de="Essigsäureanhydrid", mw="102.09")
        self.ethanol = make_substance(
            "ethanol", "Ethanol", name_de="Ethanol", mw="46.07")
        self.procedure = make_procedure("OSDB-0001", title="Aspirin")

    def test_section_dialog_preview(self) -> None:
        """Scenario: A section and its preview (and missing link preview
        in a modal dialog)."""
        self.page.goto(f"/lab/procedures/{self.procedure.key}/")
        self.mark_document()
        self.page.locator(
            f'a[href="/lab/procedures/{self.procedure.key}'
            '/revisions/1/sections/summary/"]'
        ).click()
        dialog = self.page.locator("#lab-dialog")
        expect(dialog).to_be_visible()
        expect(dialog.get_by_role("heading", name="Zusammenfassung")
               ).to_be_visible()
        self.assert_same_document()

        textarea = dialog.locator("textarea")
        textarea.fill("H~2~O [Fehlend](substance:999999)")
        dialog.get_by_role("button", name="Vorschau", exact=True).click()
        expect(dialog.locator("sub")).to_have_text("2")
        expect(dialog.locator(".link-missing")).to_have_text("Fehlend")
        self.assertEqual(self.procedure.revisions.get().summary, "")

        textarea.fill("H~2~O")
        save(dialog).click()
        expect(dialog).to_be_hidden()
        self.assert_same_document()
        expect(self.page.locator("main sub")).to_have_text("2")
        self.assertEqual(self.procedure.revisions.get().summary, "H~2~O")

    def test_typing_and_blurring_wait_for_an_explicit_preview(self) -> None:
        url = f"/lab/procedures/{self.procedure.key}/"
        section_url = url + "revisions/1/sections/summary/"
        self.page.goto(url)
        self.page.locator(f'a[href="{section_url}"]').click()
        dialog = self.page.locator("#lab-dialog")
        textarea = dialog.locator("textarea")
        expect(textarea).to_be_visible()

        requests = []
        self.page.on("request", lambda request: requests.append(request.url))
        textarea.press_sequentially("H~2~O")
        textarea.press("Tab")
        expect(textarea).not_to_be_focused()
        textarea.press("End")
        textarea.press_sequentially(" und x^2^")
        # Observe both immediate change events and any debounced submission.
        self.page.wait_for_timeout(500)
        self.assertEqual(requests, [])
        expect(textarea).to_have_value("H~2~O und x^2^")

        dialog.get_by_role("button", name="Vorschau", exact=True).click()
        preview = dialog.get_by_role("region", name="Vorschau")
        expect(preview).to_have_text("H2O und x2")
        expect(preview.locator("sub")).to_have_text("2")
        expect(preview.locator("sup")).to_have_text("2")

    def test_add_and_remove_reagent_rows(self) -> None:
        """Requirement: Procedure forms (`Reagenzien bearbeiten`: adding
        and removing rows in the browser)."""
        self.page.goto(f"/lab/procedures/{self.procedure.key}/")
        self.mark_document()
        self.page.locator(
            f'a[href="/lab/procedures/{self.procedure.key}'
            '/revisions/1/reagents/"]'
        ).click()
        dialog = self.page.locator("#lab-dialog")
        expect(dialog).to_be_visible()

        choose(choice(dialog, "id_substance_0"), "Salicylsäure")
        dialog.locator("#id_amount_0").fill("2,76")
        dialog.locator("#id_unit_0").select_option("g")
        dialog.locator("#id_note_0").fill("fest")

        add_btn = dialog.get_by_role(
            "button", name="Zeile hinzufügen", exact=True)
        add_btn.click()
        expect(choice(dialog, "id_substance_1")).to_be_visible()
        add_btn.click()
        expect(choice(dialog, "id_substance_2")).to_be_visible()

        choose(choice(dialog, "id_substance_1"), "Essigsäureanhydrid")
        dialog.locator("#id_amount_1").fill("6,13")
        dialog.locator("#id_unit_1").select_option("g")

        choose(choice(dialog, "id_substance_2"), "Ethanol")
        dialog.locator("#id_amount_2").fill("40")
        dialog.locator("#id_unit_2").select_option("mL")
        dialog.locator("#id_note_2").fill("nach Bedarf")

        row1 = dialog.locator('[data-row-index="1"]')
        row1.get_by_role("button", name="Zeile entfernen").click()
        expect(dialog.locator("#id_substance_1")).to_have_count(0)
        expect(dialog.locator("#id_substance_0")).to_have_value(
            "salicylic-acid")
        expect(dialog.locator("#id_substance_2")).to_have_value("ethanol")

        save(dialog).click()
        expect(dialog).to_be_hidden()
        self.assert_same_document()

        reagents = list(
            self.procedure.revisions.get().reagents.order_by("position"))
        self.assertEqual(
            [(r.position, r.substance.key, r.amount, r.unit, r.note)
             for r in reagents],
            [
                (1, "salicylic-acid", Decimal("2.76"), "g", "fest"),
                (2, "ethanol", Decimal("40"), "mL", "nach Bedarf"),
            ])
