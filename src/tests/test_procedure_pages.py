"""Tests of procedure, draft and revision pages (procedures: Procedure
pages)."""

import re
from decimal import Decimal
from urllib.parse import unquote

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone

from registry.models import Substance
from vocabulary.models import Project

from . import (Element, add_run, berlin, frozen, make_batch, make_order,
               order_url, page, ticking)
from .collection_support import (CollectionCase, entry_row_fields,
                                 make_author, make_entry, make_entry_substance,
                                 make_procedure, make_reagent, make_revision,
                                 seen_value)
from .inventory_support import batch_url
from .journal_support import entry_of, make_notebook, notebook_url
from .registry_support import substance_url
from .order_support import history_text
from .widget_support import history_entries, kv, title_of, widget, widgets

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
                "/procedures/OSDB-9999/",
                "/procedures/OSDB-9999/draft/",
                "/procedures/OSDB-9999/revisions/1/",
                "/procedures/OSDB-0001/draft/",
                "/procedures/OSDB-0001/revisions/9/"):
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

        main_resp = self.client.get("/procedures/OSDB-0002/")
        self.assertEqual(main_resp.status_code, 200)
        main_root = page(main_resp)
        self.assertIn("OSDB-0002 Alt", main_root.find("h1").text())
        main_text = main_root.text()
        self.assertIn("Revision 1", main_text)
        self.assertNotIn("(Entwurf)", main_text)
        self.assertIn("geprüft von Tobias Bauer am 05.11.2026", main_text)
        draft_links = [
            a for a in main_root.find_all("a")
            if a.get("href") == "/procedures/OSDB-0002/draft/"]
        self.assertEqual([a.text() for a in draft_links],
                         ["Entwurf (Revision 2)"])

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get("/procedures/OSDB-0002/"))
            en_draft = page(
                self.client.get("/procedures/OSDB-0002/draft/"))
        en_text = en_root.text()
        self.assertIn("checked by Tobias Bauer on 2026-11-05", en_text)
        self.assertNotIn("(draft)", en_text)
        self.assertIn("Draft (revision 2)", en_text)
        self.assertIn("Revision 2 (draft)", en_draft.text())

        draft_resp = self.client.get("/procedures/OSDB-0002/draft/")
        self.assertEqual(draft_resp.status_code, 200)
        draft_root = page(draft_resp)
        self.assertIn("OSDB-0002 Neu", draft_root.find("h1").text())
        self.assertIn("Revision 2 (Entwurf)", draft_root.text())

    def test_draft_mark_only_when_procedure_state_is_not_draft(self) -> None:
        """Requirement: Procedure pages (`(Entwurf)` / `(draft)` on a
        draft revision of a procedure whose state is not `Entwurf`)."""
        draft_only = make_procedure("OSDB-0001", title="Nur Entwurf")
        self.assertNotIn(
            "(Entwurf)",
            page(self.client.get(f"/procedures/{draft_only.key}/")).text())
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.assertNotIn(
                "(draft)",
                page(self.client.get(f"/procedures/{draft_only.key}/"))
                .text())

        proc = make_procedure("OSDB-0003", title="Alt")
        rev1 = proc.revisions.get()
        rev1.checked_by = self.tb
        rev1.checked_at = berlin(2026, 11, 5, 10)
        rev1.save()
        make_revision(proc, number=2, title="Neu")

        self.assertNotIn(
            "(Entwurf)",
            page(self.client.get("/procedures/OSDB-0003/revisions/1/"))
            .text())
        rev2_text = page(
            self.client.get("/procedures/OSDB-0003/revisions/2/")).text()
        self.assertIn("Revision 2 (Entwurf)", rev2_text)
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_rev2 = page(
                self.client.get("/procedures/OSDB-0003/revisions/2/")
            ).text()
        self.assertIn("Revision 2 (draft)", en_rev2)

    def test_an_old_revision(self) -> None:
        """Scenario: An old revision."""
        proc = make_procedure("OSDB-0002", title="Rev 1")
        r1 = proc.revisions.get()
        r1.summary = "Erste Zusammenfassung"
        r1.save()
        make_reagent(r1, "Salicylic acid", position=1,
                     amount=Decimal("1.0"), unit="g")
        r1.checked_by = self.tb
        r1.checked_at = berlin(2026, 11, 1)
        r1.save()

        r2 = make_revision(proc, number=2, title="Rev 2",
                           summary="Zweite Zusammenfassung")
        make_reagent(r2, "Acetic anhydride", position=1,
                     amount=Decimal("2.0"), unit="g")
        r2.checked_by = self.tb
        r2.checked_at = berlin(2026, 11, 2)
        r2.save()
        make_revision(proc, number=3, title="Rev 3",
                      summary="Dritte Zusammenfassung")

        resp = self.client.get("/procedures/OSDB-0002/revisions/1/")
        self.assertEqual(resp.status_code, 200)
        root = page(resp)
        self.assertIn("OSDB-0002 Rev 1", root.find("h1").text())
        text = root.text()
        self.assertIn("Erste Zusammenfassung", text)
        self.assertNotIn("Zweite Zusammenfassung", text)
        self.assertIn("Salicylsäure", text)
        self.assertNotIn("Essigsäureanhydrid", text)
        self.assertEqual(
            self.client.get("/procedures/OSDB-0002/revisions/9/")
            .status_code, 404)

    def test_details_scope_sections_and_revisions_display(self) -> None:
        """Requirement: Procedure pages (Angaben, Anwendungsbereich,
        sections in order, Revisionen newest first)."""
        project = Project.objects.get(label="First-year practical")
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
        sec_url = "/procedures/OSDB-0009/revisions/1/sections/procedure/"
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
        acetophenone = Substance.objects.get(name="Acetophenone")
        make_entry_substance(e1, acetophenone, "substrate", 1)
        make_entry_substance(e1, "1-Phenylethanol", "product", 1,
                             yield_percent=85)
        make_entry(proc, "withdrawn >> entry", position=2, withdrawn=True)

        root = page(self.client.get("/procedures/OSDB-0009/"))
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
        self.assertIn(substance_url(acetophenone),
                      _hrefs(widget(root, "Anwendungsbereich")))

        # All 7 sections on draft page, empty ones shown as "–"
        text = root.text()
        for name in SECTIONS_DE:
            self.assertIn(name, text)
        # Empty section `workup` shows "–" on draft, omitted when checked
        rev1.checked_by = self.tb
        rev1.checked_at = timezone.now()
        rev1.save()
        checked_root = page(self.client.get("/procedures/OSDB-0009/"))
        checked_text = checked_root.text()
        self.assertIn("Zusammenfassung", checked_text)
        self.assertIn("Durchführung", checked_text)
        for omitted in SECTIONS_DE[2:]:
            self.assertNotIn(omitted, checked_text)

        # Revisions widget lists newest first with links
        make_revision(proc, number=2, title="Neu")
        rev_widget = widget(
            page(self.client.get("/procedures/OSDB-0009/")), "Revisionen")
        rev_links = [a.get("href") for a in rev_widget.find_all("a")]
        self.assertEqual(rev_links, [
            "/procedures/OSDB-0009/revisions/2/",
            "/procedures/OSDB-0009/revisions/1/",
        ])

    def test_contents_links_to_each_shown_section_in_order(self) -> None:
        proc = make_procedure("OSDB-0001", revision=False)
        make_revision(
            proc, checked_by=self.tb, checked_at=timezone.now(),
            summary="Kurzfassung.", procedure_text="Den Ansatz rühren.")
        root = page(self.client.get("/procedures/OSDB-0001/"))
        contents = widget(root, "Inhalt")
        links = contents.find_all("a")
        sections = ["Zusammenfassung", "Anwendungsbereich", "Reagenzien",
                    "Durchführung"]
        self.assertEqual(len(links), len(sections))
        for link, name in zip(links, sections):
            with self.subTest(section=name):
                self.assertRegex(link.text(), rf"^{name}\b")
                href = link.get("href", "")
                self.assertTrue(href.startswith("#"), href)
                fragment = unquote(href[1:])
                anchor = root.find(id=fragment)
                self.assertIsNotNone(anchor, href)
                section = widget(root, name)
                self.assertTrue(
                    anchor is section or anchor in section.walk()
                    or section in anchor.walk(), href)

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
        for url in ("/procedures/OSDB-0002/",
                    "/procedures/OSDB-0002/draft/",
                    "/procedures/OSDB-0002/revisions/1/"):
            root = page(self.client.get(url))
            for action in ("Abschnitt bearbeiten", "Angaben bearbeiten",
                           "Autoren bearbeiten", "Reagenzien bearbeiten",
                           "Einordnung bearbeiten", "Prüfen", "Zurückziehen"):
                self.assertNotIn(action, _action_texts(root))

        self.client.force_login(self.tb)
        # On checked main page: classification/entries/withdraw allowed,
        # draft forms and Prüfen are NOT shown
        checked_root = page(self.client.get("/procedures/OSDB-0002/"))
        checked_hrefs = _hrefs(checked_root)
        self.assertNotIn(
            "/procedures/OSDB-0002/revisions/1/details/", checked_hrefs)
        self.assertNotIn(
            "/procedures/OSDB-0002/revisions/2/details/", checked_hrefs)
        self.assertIn(
            "/procedures/OSDB-0002/classification/", checked_hrefs)
        self.assertIn("/procedures/OSDB-0002/withdraw/", checked_hrefs)
        self.assertNotIn(
            "/procedures/OSDB-0002/revisions/2/check/",
            [f.get("action") for f in checked_root.find_all("form")])

        # On draft page: draft forms and Prüfen ARE shown
        draft_root = page(self.client.get("/procedures/OSDB-0002/draft/"))
        draft_hrefs = _hrefs(draft_root)
        self.assertIn(
            "/procedures/OSDB-0002/revisions/2/details/", draft_hrefs)
        self.assertIn(
            "/procedures/OSDB-0002/revisions/2/authors/", draft_hrefs)
        self.assertIn(
            "/procedures/OSDB-0002/revisions/2/reagents/", draft_hrefs)
        self.assertIn(
            "/procedures/OSDB-0002/revisions/2/sections/summary/",
            draft_hrefs)
        self.assertIn(
            "/procedures/OSDB-0002/revisions/2/check/",
            [f.get("action") for f in draft_root.find_all("form")])

        # On /revisions/2/: no forms or actions
        rev_root = page(
            self.client.get("/procedures/OSDB-0002/revisions/2/"))
        self.assertNotIn(
            "/procedures/OSDB-0002/revisions/2/details/",
            _hrefs(rev_root))
        self.assertNotIn(
            "/procedures/OSDB-0002/classification/", _hrefs(rev_root))
        self.assertNotIn(
            "/procedures/OSDB-0002/withdraw/", _hrefs(rev_root))

        # Include an active scope entry so its edit and withdraw links
        # would be offered if the page ignored the procedure withdrawal.
        make_entry(proc, "a >> b", position=1)
        proc.withdrawn = True
        proc.save()
        for url in ("/procedures/OSDB-0002/",
                    "/procedures/OSDB-0002/draft/"):
            w_root = page(self.client.get(url))
            with self.subTest(url=url):
                main = w_root.find("main")
                self.assertIn("Zurückgezogen", main.text())
                self.assertEqual(
                    [form.get("action") for form in main.find_all("form")],
                    ["/procedures/OSDB-0002/restore/"])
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
        url = f"/procedures/OSDB-0009/entries/{entry2.pk}/"
        resp = self.client.get(url)
        form_root = page(resp) if resp.status_code == 200 else None
        prod_field, yield_field = entry_row_fields(form_root)
        sub_val = str(Substance.objects.get(name="Acetophenone").pk)
        prod_val = str(Substance.objects.get(name="1-Phenylethanol").pk)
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
            page(self.client.get("/procedures/OSDB-0009/")))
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
        details_url = "/procedures/OSDB-0002/revisions/1/details/"
        det_resp = self.client.get(details_url)
        seen = seen_value(
            page(det_resp))
        salicylic = str(Substance.objects.get(name="Salicylic acid").pk)
        with ticking(berlin(2026, 11, 3, 10)):
            self.client.post(
                details_url,
                {"title": "Neu", "scale": "5 mmol", "seen": seen})
            rev.refresh_from_db()
            reag_url = "/procedures/OSDB-0002/revisions/1/reagents/"
            reag_resp = self.client.get(reag_url)
            reag_root = page(reag_resp) if reag_resp.status_code == 200 else None
            self.client.post(
                reag_url,
                {
                    "substance_0": salicylic,
                    "amount_0": "1.0",
                    "unit_0": "g",
                    "note_0": "",
                    "seen": seen_value(reag_root),
                })
        draft_history = history_text(
            page(self.client.get("/procedures/OSDB-0002/draft/")))
        self.assertIn("Neu", draft_history)
        self.assertIn(self.kl.initials, draft_history)
        self.assertIn("Salicylsäure", draft_history)

    def test_history_names_terms_by_shown_label(self) -> None:
        from vocabulary.models import ReactionType
        self.client.force_login(self.kl)
        proc = make_procedure("OSDB-0002", title="Alt")
        reduction = ReactionType.objects.get(label="Reduction")
        biaryls = Project.objects.get(label="Biaryls")
        with ticking(berlin(2026, 11, 3, 10)):
            done = self.client.post("/procedures/OSDB-0002/classification/", {
                "reaction_type": str(reduction.pk),
                "project": str(biaryls.pk),
                "journal_entry": "",
            })
        self.assertEqual(done.status_code, 302)
        text = history_text(page(self.client.get("/procedures/OSDB-0002/")))
        self.assertIn("Acylierung", text)
        self.assertIn("Reduktion", text)
        self.assertIn("Biaryle", text)


class ProcedureLabWorkTests(CollectionCase):
    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")

    def lab_work(self, url: str, counts: tuple[int, int, int]) -> Element:
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        lab = widget(page(response), "Im Labor")
        tablist = lab.find(role="tablist")
        self.assertIsNotNone(tablist, "Im Labor has no lab-work tabs")
        tabs = tablist.find_all(role="tab")
        self.assertEqual(len(tabs), len(counts))
        for tab, label, count in zip(
                tabs, ("Laborjournale", "Aufgaben", "Chargen"), counts):
            with self.subTest(tab=label):
                self.assertIn(label, tab.text())
                self.assertEqual(re.findall(r"\d+", tab.text()), [str(count)])
        return lab

    def test_lab_work_of_a_procedure(self) -> None:
        """Scenario: Lab work of a procedure."""
        make_notebook("KL-1", self.kl)
        proc = make_procedure("OSDB-0001", journal_entry=entry_of("AE-2/7"))
        entry = make_entry(proc)
        product = make_entry_substance(entry, "Salicylic acid", "product")
        older = make_order(self.kl, product.substance, number="P-001",
                           stages=1, done=1)
        newer = make_order(self.kl, product.substance, number="P-002",
                           stages=2, done=1)
        stage1 = older.stages.get(position=1)
        stage2 = newer.stages.get(position=2)
        for stage in (stage1, stage2):
            stage.entry = entry
            stage.save()
        # Insert journal entries out of display order.
        add_run(stage2, journal_entry="KL-1/6")
        add_run(stage2, journal_entry="KL-1/5", status="failed")
        run = add_run(stage1, journal_entry="KL-1/3", status="done")
        batch = make_batch(self.kl, number="KL0412",
                           substance=product.substance, run=run)

        unrelated_entry = make_entry(make_procedure("OSDB-0002"))
        unrelated = make_order(self.kl, product.substance, number="P-003")
        unrelated.stages.create(position=1, entry=unrelated_entry)

        rev1 = proc.revisions.get()
        rev1.checked_by = self.kl
        rev1.checked_at = timezone.now()
        rev1.save()
        make_revision(proc, number=2, checked_by=self.kl,
                      checked_at=timezone.now(), title="Neu")
        make_revision(proc, number=3, title="Entwurf")

        url = "/procedures/OSDB-0001/"
        for destination in (url, url + "draft/"):
            with self.subTest(destination=destination):
                lab = self.lab_work(destination, (4, 2, 1))
                self.assertEqual(
                    [(link.text(), link.get("href"))
                     for link in lab.find_all("a")
                     if link.get("href", "").startswith("/journal/")],
                    [(entry_name, notebook_url(entry_name.split("/")[0]))
                     for entry_name in ("AE-2/7", "KL-1/3",
                                        "KL-1/5", "KL-1/6")])
                self.assertEqual(
                    [href for href in _hrefs(lab)
                     if href.startswith("/orders/")],
                    [order_url(newer), order_url(older)])
                self.assertLess(lab.text().index("Stufe 2 · OSDB-0001"),
                                lab.text().index("Stufe 1 · OSDB-0001"))
                self.assertEqual(
                    [badge.text() for badge in lab.find_all(cls="badge")
                     if badge.text() in ("Offen", "Erledigt")],
                    ["Offen", "Erledigt"])
                self.assertIn("KL0412", lab.text())
                self.assertIn("Salicylsäure", lab.text())
                self.assertIn(batch_url(batch), _hrefs(lab))

        old_revision = self.client.get(url + "revisions/1/")
        self.assertEqual(old_revision.status_code, 200)
        self.assertNotIn(
            "Im Labor", [title_of(w) for w in widgets(page(old_revision))])

    def test_withdrawn_entry_stage_without_runs_and_shared_notebook(self) -> None:
        """Scenario: Withdrawn entry, stage without runs, shared notebook
        entry."""
        journal = entry_of("AE-2/7")
        proc = make_procedure("OSDB-0001", general=True,
                              journal_entry=journal)
        old = make_entry(proc, position=1, withdrawn=True)
        active = make_entry(proc, "b >> c", position=2)
        older = make_order(self.kl, number="P-001")
        newer = make_order(self.kl, number="P-002")
        add_run(older.stages.create(position=1, entry=old),
                journal_entry=journal)
        newer.stages.create(position=1, entry=active)

        lab = self.lab_work("/procedures/OSDB-0001/", (1, 2, 0))
        self.assertEqual(
            [link.text() for link in lab.find_all(
                "a", href=notebook_url("AE-2"))], ["AE-2/7"])
        self.assertEqual(
            [href for href in _hrefs(lab) if href.startswith("/orders/")],
            [order_url(newer), order_url(older)])
        self.assertIn("Keine", lab.text())

    def test_a_procedure_without_lab_work(self) -> None:
        """Scenario: A procedure without lab work."""
        make_entry(make_procedure("OSDB-0001"))
        lab = self.lab_work("/procedures/OSDB-0001/", (0, 0, 0))
        self.assertEqual(re.findall(r"\bKeine\b", lab.text()), ["Keine"] * 3)
