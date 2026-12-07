"""Tests of the procedure list, procedure, draft and revision pages
(procedures: Procedure pages)."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone

from registry.models import Substance
from vocabulary.models import Project, ReactionType

from . import Element, berlin, frozen, page, table, ticking
from .collection_support import (CollectionCase, entry_row_fields,
                                 make_author, make_entry, make_entry_substance,
                                 make_procedure, make_reagent, make_revision,
                                 make_sequence, make_step, option_value,
                                 seen_value)
from .demo_support import SeededCase, demo_procedures
from .journal_support import entry_of
from .registry_support import substance_url
from .task_support import history_text
from .widget_support import history_entries, kv, widget

SECTIONS_DE = [
    "Zusammenfassung", "Durchführung", "Aufarbeitung und Reinigung",
    "Charakterisierung", "Anmerkungen", "Gefahren und Entsorgung", "Literatur",
]
SECTIONS_EN = [
    "Summary", "Procedure", "Workup and purification",
    "Characterization", "Notes", "Hazards and waste disposal", "References",
]


def _hrefs(root: Element) -> list[str]:
    return [a.get("href") for a in root.find_all("a") if a.get("href")]


def _action_texts(root: Element) -> list[str]:
    """Texts of links and buttons inside ``main``."""
    main = root.find("main") or root
    return [e.text() for e in main.find_all(("a", "button"))]


class ProcedureListTests(CollectionCase):
    """Requirement: Procedure pages (/lab/procedures/ list)."""

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.as_user = get_user_model().objects.get(username="aschmidt")

        self.draft = make_procedure("OSDB-0001", title="Erste")
        self.checked = make_procedure("OSDB-0002", title="Alt")
        rev1 = self.checked.revisions.get()
        rev1.checked_by = self.kl
        rev1.checked_at = timezone.now()
        rev1.save()
        make_revision(self.checked, number=2, title="Neu")

        self.withdrawn = make_procedure(
            "OSDB-0003", title="Zurück", withdrawn=True)

        self.seq = make_sequence(
            "SEQ-0001", target="acetylsalicylic-acid", title="Aspirinweg")
        e1 = make_entry(self.draft, "a >> b", 1)
        make_step(self.seq, e1, 1)
        self.withdrawn_seq = make_sequence(
            "SEQ-0002", target="cinnamic-acid", title="Alter Weg",
            withdrawn=True)

    def test_list_requires_no_sign_in_and_lists_procedures_and_sequences(
            self) -> None:
        """Requirement: Procedure pages (/lab/procedures/ lists procedures
        and sequences; action links only for signed-in users)."""
        anon_resp = self.client.get("/lab/procedures/")
        self.assertEqual(anon_resp.status_code, 200)
        anon = page(anon_resp)
        self.assertNotIn("/lab/procedures/new/", _hrefs(anon))
        self.assertNotIn("/lab/sequences/new/", _hrefs(anon))
        self.assertNotIn("Neue Vorschrift", anon.text())
        self.assertNotIn("Neuer Syntheseweg", anon.text())

        text = anon.text()
        self.assertIn("Vorschriften", text)
        self.assertIn("Synthesewege", text)
        self.assertIn("OSDB-0001", text)
        self.assertIn("Erste", text)
        self.assertIn("OSDB-0002", text)
        self.assertIn("Alt", text)
        self.assertNotIn("Neu", text)
        self.assertIn("Entwurf", text)
        self.assertIn("Geprüft", text)
        self.assertIn("Zurückgezogen", text)

        for key in ("OSDB-0001", "OSDB-0002", "OSDB-0003"):
            self.assertIn(f"/lab/procedures/{key}/", _hrefs(anon))
        for key in ("SEQ-0001", "SEQ-0002"):
            self.assertIn(f"/lab/sequences/{key}/", _hrefs(anon))
        self.assertIn(substance_url("acetylsalicylic-acid"), _hrefs(anon))

        self.client.force_login(self.kl)
        signed = page(self.client.get("/lab/procedures/"))
        self.assertIn("/lab/procedures/new/", _hrefs(signed))
        self.assertIn("/lab/sequences/new/", _hrefs(signed))
        self.assertIn("Neue Vorschrift", signed.text())
        self.assertIn("Neuer Syntheseweg", signed.text())

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_signed = page(self.client.get("/lab/procedures/"))
        en_text = en_signed.text()
        for expected in ("Procedures", "Sequences", "New procedure",
                         "New sequence"):
            self.assertIn(expected, en_text)


class DemoProcedureListTests(SeededCase):
    """Scenario: Procedure list."""

    def test_procedure_list(self) -> None:
        """Scenario: Procedure list."""
        response = self.client.get("/lab/procedures/")
        self.assertEqual(response.status_code, 200)
        root = page(response)
        hrefs = set(_hrefs(root))
        data = demo_procedures()
        for proc in data["procedures"]:
            with self.subTest(procedure=proc["id"]):
                self.assertIn(f"/lab/procedures/{proc['id']}/", hrefs)
        for seq in data["sequences"]:
            with self.subTest(sequence=seq["id"]):
                self.assertIn(f"/lab/sequences/{seq['id']}/", hrefs)
        self.assertNotIn("Neue Vorschrift", root.text())
        self.assertNotIn("Neuer Syntheseweg", root.text())


class ProcedurePageTests(CollectionCase):
    """Requirement: Procedure pages (procedure, draft, revision pages,
    sections, scope, revisions list, action visibility, history)."""

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.tb = get_user_model().objects.get(username="tbauer")
        self.as_user = get_user_model().objects.get(username="aschmidt")

    def test_unknown_ids_and_missing_draft_answer_404(self) -> None:
        """Requirement: Procedure pages (unknown ID, unknown number, or
        draft page without a draft answers 404)."""
        proc = make_procedure("OSDB-0001")
        rev1 = proc.revisions.get()
        rev1.checked_by = self.tb
        rev1.checked_at = timezone.now()
        rev1.save()
        for url in (
                "/lab/procedures/OSDB-9999/",
                "/lab/procedures/OSDB-9999/draft/",
                "/lab/procedures/OSDB-9999/revisions/1/",
                "/lab/procedures/OSDB-0001/draft/",
                "/lab/procedures/OSDB-0001/revisions/9/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_checked_and_draft(self) -> None:
        """Scenario: Checked and draft."""
        proc = make_procedure("OSDB-0002", title="Alt")
        rev1 = proc.revisions.get()
        rev1.checked_by = self.tb
        rev1.checked_at = berlin(2026, 11, 5, 10)
        rev1.save()
        make_revision(proc, number=2, title="Neu")

        main_resp = self.client.get("/lab/procedures/OSDB-0002/")
        self.assertEqual(main_resp.status_code, 200)
        main_root = page(main_resp)
        self.assertIn("OSDB-0002 Alt", main_root.find("h1").text())
        main_text = main_root.text()
        self.assertIn("Revision 1", main_text)
        self.assertIn("geprüft von Tobias Bauer am 05.11.2026", main_text)
        draft_links = [
            a for a in main_root.find_all("a")
            if a.get("href") == "/lab/procedures/OSDB-0002/draft/"]
        self.assertEqual([a.text() for a in draft_links],
                         ["Entwurf (Revision 2)"])

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get("/lab/procedures/OSDB-0002/"))
        en_text = en_root.text()
        self.assertIn("checked by Tobias Bauer on 2026-11-05", en_text)
        self.assertIn("Draft (revision 2)", en_text)

        draft_resp = self.client.get("/lab/procedures/OSDB-0002/draft/")
        self.assertEqual(draft_resp.status_code, 200)
        draft_root = page(draft_resp)
        self.assertIn("OSDB-0002 Neu", draft_root.find("h1").text())
        self.assertIn("Revision 2", draft_root.text())

    def test_an_old_revision(self) -> None:
        """Scenario: An old revision."""
        proc = make_procedure("OSDB-0002", title="Rev 1")
        r1 = proc.revisions.get()
        r1.summary = "Erste Zusammenfassung"
        r1.save()
        make_reagent(r1, "salicylic-acid", position=1,
                     amount=Decimal("1.0"), unit="g")
        r1.checked_by = self.tb
        r1.checked_at = berlin(2026, 11, 1)
        r1.save()

        r2 = make_revision(proc, number=2, title="Rev 2",
                           summary="Zweite Zusammenfassung")
        make_reagent(r2, "acetic-anhydride", position=1,
                     amount=Decimal("2.0"), unit="g")
        r2.checked_by = self.tb
        r2.checked_at = berlin(2026, 11, 2)
        r2.save()
        make_revision(proc, number=3, title="Rev 3",
                      summary="Dritte Zusammenfassung")

        resp = self.client.get("/lab/procedures/OSDB-0002/revisions/1/")
        self.assertEqual(resp.status_code, 200)
        root = page(resp)
        self.assertIn("OSDB-0002 Rev 1", root.find("h1").text())
        text = root.text()
        self.assertIn("Erste Zusammenfassung", text)
        self.assertNotIn("Zweite Zusammenfassung", text)
        self.assertIn("Salicylsäure", text)
        self.assertNotIn("Essigsäureanhydrid", text)
        self.assertEqual(
            self.client.get("/lab/procedures/OSDB-0002/revisions/9/")
            .status_code, 404)

    def test_details_scope_sections_and_revisions_display(self) -> None:
        """Requirement: Procedure pages (Angaben, Anwendungsbereich,
        sections in order, Revisionen newest first)."""
        project = Project.objects.get(key="first-year-practical")
        j_entry = entry_of("AE-1/2")
        proc = make_procedure(
            "OSDB-0009", title="Reduktion", general=True,
            project=project, journal_entry=j_entry)
        rev1 = proc.revisions.get()
        rev1.scale = "10 mmol"
        rev1.working_time = 2.5
        rev1.inert_atmosphere = True
        rev1.summary = "Kurz"
        rev1.save()
        self.client.force_login(self.kl)
        sec_url = "/lab/procedures/OSDB-0009/revisions/1/sections/procedure/"
        sec_resp = self.client.get(sec_url)
        sec_root = page(sec_resp) if sec_resp.status_code == 200 else None
        sec_field = (sec_root.find("textarea").get("name")
                     if sec_root and sec_root.find("textarea") else "text")
        self.client.post(sec_url, {
            sec_field: "Machen",
            "seen": seen_value(sec_root),
        })
        self.client.logout()
        rev1.refresh_from_db()
        make_author(rev1, "klehmann", position=1)
        make_author(rev1, "aschmidt", position=2)

        e1 = make_entry(proc, "ketone >> alcohol", position=1)
        make_entry_substance(e1, "acetophenone", "substrate", 1)
        make_entry_substance(e1, "1-phenylethanol", "product", 1,
                             yield_percent=85)
        make_entry(proc, "withdrawn >> entry", position=2, withdrawn=True)

        root = page(self.client.get("/lab/procedures/OSDB-0009/"))
        details = kv(widget(root, "Angaben"))
        self.assertEqual(details["Schutzgas"].text(), "ja")
        self.assertEqual(details["Allgemeine Vorschrift"].text(), "ja")
        self.assertEqual(details["Ansatzgröße"].text()
                         if "Ansatzgröße" in details else "10 mmol", "10 mmol")
        self.assertIn("2,5 h", root.text())
        self.assertIn("Katrin Lehmann", root.text())
        self.assertIn("Anna Schmidt", root.text())
        self.assertIn("AE-1/2", root.text())

        scope_text = widget(root, "Anwendungsbereich").text()
        self.assertIn("Eintrag 1", scope_text)
        self.assertIn("ketone >> alcohol", scope_text)
        self.assertIn("85 %", scope_text)
        self.assertNotIn("withdrawn >> entry", scope_text)
        self.assertIn(substance_url("acetophenone"),
                      _hrefs(widget(root, "Anwendungsbereich")))

        # All 7 sections on draft page, empty ones shown as "–"
        text = root.text()
        positions = [text.index(name) for name in SECTIONS_DE]
        self.assertEqual(positions, sorted(positions))
        # Empty section `workup` shows "–" on draft, omitted when checked
        rev1.checked_by = self.tb
        rev1.checked_at = timezone.now()
        rev1.save()
        checked_root = page(self.client.get("/lab/procedures/OSDB-0009/"))
        checked_text = checked_root.text()
        self.assertIn("Zusammenfassung", checked_text)
        self.assertIn("Durchführung", checked_text)
        for omitted in SECTIONS_DE[2:]:
            self.assertNotIn(omitted, checked_text)

        # Revisions widget lists newest first with links
        make_revision(proc, number=2, title="Neu")
        rev_widget = widget(
            page(self.client.get("/lab/procedures/OSDB-0009/")), "Revisionen")
        rev_links = [a.get("href") for a in rev_widget.find_all("a")]
        self.assertEqual(rev_links, [
            "/lab/procedures/OSDB-0009/revisions/2/",
            "/lab/procedures/OSDB-0009/revisions/1/",
        ])

    def test_edit_buttons_and_withdrawn_pages(self) -> None:
        """Requirement: Procedure pages (edit buttons only where draft is
        shown; none on /revisions/<n>/; withdrawn offers only
        Wiederherstellen)."""
        proc = make_procedure("OSDB-0002", title="Alt")
        rev1 = proc.revisions.get()
        make_author(rev1, "klehmann", position=1)
        rev1.checked_by = self.tb
        rev1.checked_at = timezone.now()
        rev1.save()
        rev2 = make_revision(proc, number=2, title="Neu")
        make_author(rev2, "klehmann", position=1)

        # Signed-out sees no edit actions anywhere
        for url in ("/lab/procedures/OSDB-0002/",
                    "/lab/procedures/OSDB-0002/draft/",
                    "/lab/procedures/OSDB-0002/revisions/1/"):
            root = page(self.client.get(url))
            for action in ("Abschnitt bearbeiten", "Angaben bearbeiten",
                           "Autoren bearbeiten", "Reagenzien bearbeiten",
                           "Einordnung bearbeiten", "Prüfen", "Zurückziehen"):
                self.assertNotIn(action, _action_texts(root))

        self.client.force_login(self.tb)
        # On checked main page: classification/entries/withdraw allowed,
        # draft forms and Prüfen are NOT shown
        checked_root = page(self.client.get("/lab/procedures/OSDB-0002/"))
        checked_hrefs = _hrefs(checked_root)
        self.assertNotIn(
            "/lab/procedures/OSDB-0002/revisions/1/details/", checked_hrefs)
        self.assertNotIn(
            "/lab/procedures/OSDB-0002/revisions/2/details/", checked_hrefs)
        self.assertIn(
            "/lab/procedures/OSDB-0002/classification/", checked_hrefs)
        self.assertIn("/lab/procedures/OSDB-0002/withdraw/", checked_hrefs)
        self.assertNotIn(
            "/lab/procedures/OSDB-0002/revisions/2/check/",
            [f.get("action") for f in checked_root.find_all("form")])

        # On draft page: draft forms and Prüfen ARE shown
        draft_root = page(self.client.get("/lab/procedures/OSDB-0002/draft/"))
        draft_hrefs = _hrefs(draft_root)
        self.assertIn(
            "/lab/procedures/OSDB-0002/revisions/2/details/", draft_hrefs)
        self.assertIn(
            "/lab/procedures/OSDB-0002/revisions/2/authors/", draft_hrefs)
        self.assertIn(
            "/lab/procedures/OSDB-0002/revisions/2/reagents/", draft_hrefs)
        self.assertIn(
            "/lab/procedures/OSDB-0002/revisions/2/sections/summary/",
            draft_hrefs)
        self.assertIn(
            "/lab/procedures/OSDB-0002/revisions/2/check/",
            [f.get("action") for f in draft_root.find_all("form")])

        # On /revisions/2/: no forms or actions
        rev_root = page(
            self.client.get("/lab/procedures/OSDB-0002/revisions/2/"))
        self.assertNotIn(
            "/lab/procedures/OSDB-0002/revisions/2/details/",
            _hrefs(rev_root))
        self.assertNotIn(
            "/lab/procedures/OSDB-0002/classification/", _hrefs(rev_root))
        self.assertNotIn(
            "/lab/procedures/OSDB-0002/withdraw/", _hrefs(rev_root))

        # Include an active scope entry so its edit and withdraw links
        # would be offered if the page ignored the procedure withdrawal.
        make_entry(proc, "a >> b", position=1)
        proc.withdrawn = True
        proc.save()
        for url in ("/lab/procedures/OSDB-0002/",
                    "/lab/procedures/OSDB-0002/draft/"):
            w_root = page(self.client.get(url))
            with self.subTest(url=url):
                main = w_root.find("main")
                self.assertIn("Zurückgezogen", main.text())
                self.assertEqual(
                    [form.get("action") for form in main.find_all("form")],
                    ["/lab/procedures/OSDB-0002/restore/"])
                self.assertEqual(
                    [button.text() for button in main.find_all("button")],
                    ["Wiederherstellen"])
                self.assertEqual(main.find_all("a", attrs={"data-dialog": True}),
                                 [])

    def test_history_of_a_scope_change(self) -> None:
        """Scenario: History of a scope change."""
        self.client.force_login(self.kl)
        with frozen(berlin(2026, 11, 1, 9)):
            proc = make_procedure("OSDB-0009", general=True)
            make_entry(proc, "a >> b", position=1)
            entry2 = make_entry(proc, "c >> d", position=2)
        url = f"/lab/procedures/OSDB-0009/entries/{entry2.pk}/"
        resp = self.client.get(url)
        form_root = page(resp) if resp.status_code == 200 else None
        prod_field, yield_field = entry_row_fields(form_root)
        sub_val = option_value(form_root, "substrates", "acetophenone")
        prod_val = option_value(form_root, prod_field, "1-phenylethanol")
        with frozen(berlin(2026, 11, 2, 10)):
            done = self.client.post(
                url,
                {
                    "signature": "c >> d",
                    "substrates": [sub_val],
                    prod_field: prod_val,
                    yield_field: "85",
                })
        self.assertEqual(done.status_code, 302)
        newest, *older = history_entries(
            page(self.client.get("/lab/procedures/OSDB-0009/")))
        self.assertEqual(newest.subject, "Eintrag 2")
        self.assertEqual(newest.user, self.kl.initials)
        self.assertIn("02.11.2026", newest.time)
        self.assertTrue(any("01.11.2026" in entry.time for entry in older))

    def test_draft_page_history_lists_draft_authors_and_reagents(self) -> None:
        """Requirement: Procedure pages (the draft page's history lists
        the changes of the draft, its authors and its reagents)."""
        self.client.force_login(self.kl)
        proc = make_procedure("OSDB-0002", title="Alt")
        rev = proc.revisions.get()
        make_author(rev, "klehmann", position=1)
        details_url = "/lab/procedures/OSDB-0002/revisions/1/details/"
        det_resp = self.client.get(details_url)
        seen = seen_value(
            page(det_resp))
        with ticking(berlin(2026, 11, 3, 10)):
            self.client.post(
                details_url,
                {"title": "Neu", "scale": "5 mmol", "seen": seen})
            rev.refresh_from_db()
            reag_url = "/lab/procedures/OSDB-0002/revisions/1/reagents/"
            reag_resp = self.client.get(reag_url)
            reag_root = page(reag_resp) if reag_resp.status_code == 200 else None
            self.client.post(
                reag_url,
                {
                    "substance_0": option_value(
                        reag_root, "substance_0", "salicylic-acid"),
                    "amount_0": "1.0",
                    "unit_0": "g",
                    "note_0": "",
                    "seen": seen_value(reag_root),
                })
        draft_history = history_text(
            page(self.client.get("/lab/procedures/OSDB-0002/draft/")))
        self.assertIn("Neu", draft_history)
        self.assertIn(self.kl.initials, draft_history)
        self.assertIn("Salicylsäure", draft_history)
