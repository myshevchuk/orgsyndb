"""Browser tests of procedure section previews, reagent rows, printing
and selecting rows on the procedure and sequence lists
(procedures: Procedure forms, Procedure text, Procedure pages,
Procedure list, Sequence list; web-app: Widgets, Main lists).
"""

import re
from decimal import Decimal

import pytest
from playwright.sync_api import Locator, expect

from . import make_substance, make_user
from .browser_support import BrowserCase, choice, choose, save
from .collection_support import (make_entry, make_entry_substance,
                                 make_procedure, make_reagent, make_revision,
                                 make_sequence, make_step)

A4_WIDTH_PT = 595.28
A4_HEIGHT_PT = 841.89
MEDIA_BOX = re.compile(
    rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]")


@pytest.mark.browser
class ProcedureBrowserTests(BrowserCase):
    """Browser tests for section previews and adding/removing reagent
    rows."""

    def setUp(self) -> None:
        super().setUp()
        from vocabulary.models import ReactionType
        ReactionType.objects.get_or_create(label="Acylation")
        self.salicylic = make_substance(
            "Salicylic acid", name_de="Salicylsäure", mw="138.12")
        self.acetic = make_substance(
            "Acetic anhydride", name_de="Essigsäureanhydrid", mw="102.09")
        self.ethanol = make_substance(
            "Ethanol", name_de="Ethanol", mw="46.07")
        self.procedure = make_procedure("OSDB-0001", title="Aspirin")

    def test_section_dialog_preview(self) -> None:
        """Scenario: A section and its preview (and missing link preview
        in a modal dialog)."""
        self.page.goto(f"/procedures/{self.procedure.key}/")
        self.mark_document()
        self.page.locator(
            f'a[href="/procedures/{self.procedure.key}'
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

    def test_a_check_is_confirmed_in_a_dialog(self) -> None:
        """Requirement: Procedure review (`Prüfen` after confirmation)."""
        self.page.goto(f"/procedures/{self.procedure.key}/")
        self.mark_document()
        self.page.get_by_role("link", name="Prüfen", exact=True).click()
        dialog = self.page.locator("#lab-dialog")
        expect(dialog.get_by_role("heading", name="Revision prüfen")
               ).to_be_visible()
        expect(dialog).to_contain_text("OSDB-0001 Aspirin")
        self.assertIsNone(self.procedure.revisions.get().checked_by)

        dialog.get_by_role("button", name="Prüfen", exact=True).click()
        expect(self.page.locator("main")).to_contain_text(
            "OSDB-0001 Revision 1 geprüft.")
        self.assertIsNotNone(self.procedure.revisions.get().checked_by)
        self.assert_same_document()

    def test_typing_and_blurring_wait_for_an_explicit_preview(self) -> None:
        url = f"/procedures/{self.procedure.key}/"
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
        self.page.goto(f"/procedures/{self.procedure.key}/")
        self.mark_document()
        self.page.locator(
            f'a[href="/procedures/{self.procedure.key}'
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
            str(self.salicylic.pk))
        expect(dialog.locator("#id_substance_2")).to_have_value(
            str(self.ethanol.pk))

        save(dialog).click()
        expect(dialog).to_be_hidden()
        self.assert_same_document()

        reagents = list(
            self.procedure.revisions.get().reagents.order_by("position"))
        self.assertEqual(
            [(r.position, r.substance_id, r.amount, r.unit, r.note)
             for r in reagents],
            [
                (1, self.salicylic.pk, Decimal("2.76"), "g", "fest"),
                (2, self.ethanol.pk, Decimal("40"), "mL", "nach Bedarf"),
            ])

    def test_print_and_tabs_survive_a_saved_dialog(self) -> None:
        """A section saved in a dialog keeps Drucken and the tabs of
        Im Labor working."""
        self.page.goto(f"/procedures/{self.procedure.key}/")
        self.mark_document()
        print_button = self.page.get_by_role(
            "button", name="Drucken", exact=True)
        expect(print_button).to_be_visible()
        self.page.locator(
            f'a[href="/procedures/{self.procedure.key}'
            '/revisions/1/sections/summary/"]').click()
        dialog = self.page.locator("#lab-dialog")
        dialog.locator("textarea").fill("Neu gefasst.")
        save(dialog).click()
        expect(dialog).to_be_hidden()
        self.assert_same_document()
        expect(self.page.locator("main").get_by_text("Neu gefasst.")
               ).to_be_visible()
        expect(print_button).to_be_visible()
        self.page.locator("#tab-batches").click()
        expect(self.page.locator("#panel-batches")).to_be_visible()
        expect(self.page.locator("#panel-notebooks")).to_be_hidden()

    def test_following_contents_link_opens_a_closed_section(self) -> None:
        revision = self.procedure.revisions.get()
        revision.notes = "Den Ansatz vor Licht schützen."
        revision.save()
        self.page.goto(f"/procedures/{self.procedure.key}/")
        notes = self.page.get_by_text(revision.notes, exact=True)
        link = self.page.get_by_role("link", name=re.compile(r"^Anmerkungen\b"))
        expect(link).to_be_visible()
        expect(notes).to_be_visible()
        self.page.locator("#sec-notes > summary").click()
        expect(notes).to_be_hidden()
        link.click()
        expect(notes).to_be_visible()

    def test_sections_start_open_and_fold_together(self) -> None:
        revision = self.procedure.revisions.get()
        revision.notes = "Den Ansatz vor Licht schützen."
        revision.save()
        self.page.goto(f"/procedures/{self.procedure.key}/")
        sections = self.page.locator('main details.widget[id^="sec-"]')
        self.assertGreaterEqual(sections.count(), 2)
        expect(self.page.locator(
            'main details.widget[id^="sec-"]:not([open])')).to_have_count(0)
        collapse = self.page.get_by_role(
            "button", name="Alle zuklappen", exact=True)
        expect(collapse).to_be_visible()
        collapse.click()
        expect(self.page.locator(
            'main details.widget[id^="sec-"][open]')).to_have_count(0)
        self.page.get_by_role(
            "button", name="Alle aufklappen", exact=True).click()
        expect(self.page.locator(
            'main details.widget[id^="sec-"]:not([open])')).to_have_count(0)
        self.page.locator("#sec-notes > summary").click()
        self.page.get_by_role(
            "button", name="Alle aufklappen", exact=True).click()
        expect(self.page.locator(
            'main details.widget[id^="sec-"]:not([open])')).to_have_count(0)


def _expect_all_hidden(locator: Locator) -> None:
    for index in range(locator.count()):
        expect(locator.nth(index)).to_be_hidden()


@pytest.mark.browser
class ProcedurePrintBrowserTests(BrowserCase):
    """Scenario: A procedure on paper (procedures: Procedure pages;
    web-app: Widgets)."""

    def setUp(self) -> None:
        super().setUp()
        from django.utils import timezone
        from vocabulary.models import ReactionType
        ReactionType.objects.get_or_create(
            label="Acylation", defaults={"label_de": "Acylierung"})
        self.salicylic = make_substance(
            "Salicylic acid", name_de="Salicylsäure", mw="138.12")
        self.acetic = make_substance(
            "Acetic anhydride", name_de="Essigsäureanhydrid", mw="102.09")
        self.aspirin = make_substance(
            "Acetylsalicylic acid", name_de="Acetylsalicylsäure",
            mw="180.16")
        self.checker = make_user("tbauer", "TB", "Tobias", "Bauer")
        self.procedure = make_procedure("OSDB-0002", title="Alt")
        rev1 = self.procedure.revisions.get()
        rev1.checked_by = self.checker
        rev1.checked_at = timezone.now()
        rev1.save()
        entry = make_entry(
            self.procedure,
            "salicylic acid + acetic anhydride >> acetylsalicylic acid", 1)
        make_entry_substance(entry, self.salicylic, "substrate", 1)
        make_entry_substance(entry, self.acetic, "substrate", 2)
        make_entry_substance(entry, self.aspirin, "product", 1,
                             yield_percent=75)
        rev2 = make_revision(
            self.procedure, number=2, title="Neu",
            summary="Acetylierung von Salicylsäure.",
            notes="Den Ansatz vor Licht schützen.")
        make_reagent(rev2, self.salicylic, position=1,
                     amount=Decimal("2.76"), unit="g")

    def test_a_procedure_on_paper(self) -> None:
        """Scenario: A procedure on paper."""
        self.page.emulate_media(media="print")

        draft_url = f"/procedures/{self.procedure.key}/draft/"
        self.page.goto(draft_url)
        main = self.page.locator("main")
        notes = main.get_by_text("Den Ansatz vor Licht schützen.", exact=True)
        ordered = [
            main.get_by_role("heading", name="OSDB-0002 Neu"),
            main.get_by_text("Revision 2 (Entwurf)"),
            main.get_by_role("heading", name="Angaben", exact=True),
            main.get_by_text("Acetylierung von Salicylsäure.", exact=True),
            main.get_by_role("heading", name=re.compile(r"^Anwendungsbereich\b")),
            main.get_by_role("heading", name=re.compile(r"^Reagenzien\b")),
            notes,
        ]
        top_edges = []
        for locator in ordered:
            expect(locator).to_be_visible()
            top_edges.append(locator.bounding_box()["y"])
        for above, below, top, bottom in zip(
                ordered, ordered[1:], top_edges, top_edges[1:]):
            self.assertLess(top, bottom,
                            f"{above.inner_text()} above {below.inner_text()}")

        expect(self.page.locator("header.site-header")).to_be_hidden()
        for label in ("Inhalt", "Im Labor"):
            _expect_all_hidden(main.get_by_text(label, exact=True))
        expect(self.page.locator(".widget", has_text="Revisionen")
               ).to_be_hidden()
        expect(self.page.locator("details.widget", has_text="Änderungen")
               ).to_be_hidden()
        _expect_all_hidden(main.locator("button"))
        _expect_all_hidden(main.locator("form"))
        _expect_all_hidden(main.locator("a[data-dialog]"))

        pdf_bytes = self.page.pdf(prefer_css_page_size=True)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        boxes = MEDIA_BOX.findall(pdf_bytes)
        self.assertTrue(boxes, "no /MediaBox found in generated PDF")
        for x0, y0, x1, y1 in boxes:
            width = float(x1) - float(x0)
            height = float(y1) - float(y0)
            self.assertAlmostEqual(width, A4_WIDTH_PT, delta=2.0)
            self.assertAlmostEqual(height, A4_HEIGHT_PT, delta=2.0)

        self.page.goto(f"/procedures/{self.procedure.key}/")
        expect(main.get_by_role("heading", name="OSDB-0002 Alt")
               ).to_be_visible()
        expect(main.locator(
            f'a[href="/procedures/{self.procedure.key}/draft/"]')
               ).to_be_hidden()
        expect(self.page.locator(".widget", has_text="Revisionen")
               ).to_be_hidden()
        expect(self.page.locator("details.widget", has_text="Änderungen")
               ).to_be_hidden()
        _expect_all_hidden(main.locator("button"))
        _expect_all_hidden(main.locator("form"))
        _expect_all_hidden(main.locator("a[data-dialog]"))

        self.page.emulate_media(media="screen")
        self.page.goto(draft_url)
        self.page.locator("#sec-notes > summary").click()
        expect(notes).to_be_hidden()
        self.page.emulate_media(media="print")
        expect(notes).to_be_visible()


@pytest.mark.browser
class CatalogueSelectionBrowserTests(BrowserCase):
    """Selecting rows on both the procedure list and the sequence list
    (web-app: Main lists)."""

    def setUp(self) -> None:
        super().setUp()
        from vocabulary.models import ReactionType
        ReactionType.objects.get_or_create(
            label="Acylation", defaults={"label_de": "Acylierung"})
        sal = make_substance("Salicylic acid", name_de="Salicylsäure")
        asa = make_substance("Acetylsalicylic acid",
                             name_de="Acetylsalicylsäure")
        self.p1 = make_procedure("OSDB-0001", title="Erste Vorschrift")
        e1 = make_entry(self.p1, "a >> salicylic-acid", 1)
        make_entry_substance(e1, sal, "product", 1)
        self.p2 = make_procedure("OSDB-0002", title="Zweite Vorschrift")
        e2 = make_entry(self.p2, "salicylic-acid >> acetylsalicylic-acid", 1)
        make_entry_substance(e2, sal, "substrate", 1)
        make_entry_substance(e2, asa, "product", 1)

        self.s1 = make_sequence("SEQ-0001", target=sal,
                                title="Erster Weg")
        make_step(self.s1, e1, 1)
        self.s2 = make_sequence("SEQ-0002", target=asa,
                                title="Zweiter Weg")
        make_step(self.s2, e1, 1)
        make_step(self.s2, e2, 2)

    def _assert_row_selection(self, url: str, key: str) -> None:
        self.page.goto(url)
        self.page.get_by_title("Details, Tabelle größer").click()
        pane = self.page.locator("#item-detail")
        expect(pane).to_be_visible()
        self.mark_document()
        row = self.page.locator(f'#item-rows tr[data-item="{key}"]')
        row.locator("td").nth(1).click()
        expect(pane).to_have_attribute("data-item", key)
        expect(pane.get_by_role("heading", name=re.compile(key))
               ).to_be_visible()
        expect(row).to_have_attribute("aria-current", "true")
        expect(self.page.locator("#item-rows [aria-current=true]")
               ).to_have_count(1)
        expect(self.page).to_have_url(
            re.compile(rf"[?&]selected={re.escape(key)}\b"))
        self.assert_same_document()

    def test_selecting_a_row_on_the_procedure_list(self) -> None:
        self._assert_row_selection("/procedures/", "OSDB-0002")

    def test_selecting_a_row_on_the_sequence_list(self) -> None:
        self._assert_row_selection("/sequences/", "SEQ-0002")
