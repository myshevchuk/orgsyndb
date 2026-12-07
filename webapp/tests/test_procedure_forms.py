"""Tests of the procedure forms, dialogs, previews and stale-edit guards
(procedures: Procedure forms)."""

from datetime import timedelta
from decimal import Decimal
from typing import Any
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone

from vocabulary.models import Project, ReactionType

from . import (berlin, context_form, field_value, make_task, page,
               ticking)
from .collection_support import (CollectionCase, entry_row_fields,
                                 make_author, make_entry, make_entry_substance,
                                 make_procedure, make_reagent, make_revision,
                                 make_sequence, make_step, option_value,
                                 seen_value)
from .journal_support import entry_of
from .test_inventory_dialogs import HTMX, errors_at


class ProcedureFormsCase(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.tb = get_user_model().objects.get(username="tbauer")
        self.client.force_login(self.kl)

    def get_form(self, url: str, **headers: str) -> Any:
        resp = self.client.get(url, **headers)
        self.assertEqual(resp.status_code, 200, url)
        return page(resp)


class NewProcedureFormTests(ProcedureFormsCase):
    """Requirement: Procedure forms (`Neue Vorschrift`)."""

    def test_a_new_procedure(self) -> None:
        """Scenario: A new procedure."""
        from collection.models import Procedure
        make_procedure("OSDB-0030")
        reaction = ReactionType.objects.get(key="acylation")
        root = self.get_form("/lab/procedures/new/")
        rt_val = option_value(root, "reaction_type", reaction.key, reaction.pk)
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            done = self.client.post("/lab/procedures/new/", {
                "title": "Benzoesäure",
                "reaction_type": rt_val,
            })
        self.assertTrue(hold.called)
        self.assertRedirects(
            done, "/lab/procedures/OSDB-0031/",
            fetch_redirect_response=False)
        proc = Procedure.objects.get(key="OSDB-0031")
        rev = proc.revisions.get()
        self.assertEqual((rev.number, rev.title), (1, "Benzoesäure"))
        self.assertIsNone(rev.checked_by)
        self.assertEqual(
            [a.user for a in rev.authors.order_by("position")], [self.kl])

    def test_journal_entry_choices_exclude_taken_active_entries(self) -> None:
        """Requirement: Procedure forms (journal entry among entries no
        procedure that is not withdrawn names)."""
        taken = entry_of("AE-1/1")
        freed = entry_of("AE-1/2")
        free = entry_of("AE-1/3")
        make_procedure("OSDB-0001", journal_entry=taken)
        make_procedure("OSDB-0002", journal_entry=freed, withdrawn=True)

        root = self.get_form("/lab/procedures/new/")
        select = root.find("select", name="journal_entry")
        self.assertIsNotNone(select)
        texts = " ".join(o.text() for o in select.find_all("option"))
        self.assertNotIn("AE-1/1", texts)
        self.assertIn("AE-1/2", texts)
        self.assertIn("AE-1/3", texts)

    def test_dialog_and_sign_in_guards(self) -> None:
        """Requirement: Procedure forms (open in a dialog for a signed-in
        user)."""
        dialog_root = self.get_form("/lab/procedures/new/", **HTMX)
        self.assertIsNone(dialog_root.find("header", cls="site-header"))
        self.assertIsNotNone(dialog_root.find("form"))
        self.client.logout()
        self.assertEqual(
            self.client.get("/lab/procedures/new/").status_code, 302)
        self.assertEqual(
            self.client.get("/lab/procedures/new/", **HTMX).status_code, 204)


class DraftFormsTests(ProcedureFormsCase):
    """Requirement: Procedure forms (section, details, authors, reagents,
    stale posts, checked revisions, withdrawn refusal)."""

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(ticking(berlin(2026, 11, 5, 9)))
        self.proc = make_procedure("OSDB-0001", title="Alt")
        self.rev = self.proc.revisions.get()
        make_author(self.rev, "klehmann", position=1)

    def test_a_section_and_its_preview(self) -> None:
        """Scenario: A section and its preview."""
        url = "/lab/procedures/OSDB-0001/revisions/1/sections/summary/"
        root = self.get_form(url, **HTMX)
        self.assertIn("Zusammenfassung", root.text())
        textarea = root.find("textarea")
        self.assertIsNotNone(textarea)
        field_name = textarea.get("name")
        seen = seen_value(root, self.rev.edited_at.isoformat())
        preview_btn = next(
            b for b in root.find_all("button") if b.text() == "Vorschau")

        previewed = self.client.post(url, {
            field_name: "H~2~O",
            "seen": seen,
            preview_btn.get("name", "preview"): preview_btn.get("value", "1"),
        }, **HTMX)
        self.assertEqual(previewed.status_code, 200)
        p_root = page(previewed)
        self.assertEqual([s.text() for s in p_root.find_all("sub")], ["2"])
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.summary, "")

        saved = self.client.post(url, {
            field_name: "H~2~O",
            "seen": seen,
        })
        self.assertEqual(saved.status_code, 302)
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.summary, "H~2~O")

    def test_all_seven_sections_and_unknown_section(self) -> None:
        """Requirement: Procedure forms (the seven sections)."""
        sections = (
            ("summary", "Zusammenfassung"),
            ("procedure", "Durchführung"),
            ("workup", "Aufarbeitung und Reinigung"),
            ("characterization", "Charakterisierung"),
            ("notes", "Anmerkungen"),
            ("hazards", "Gefahren und Entsorgung"),
            ("references", "Literatur"),
        )
        for slug, heading in sections:
            with self.subTest(section=slug):
                root = self.get_form(
                    f"/lab/procedures/OSDB-0001/revisions/1/sections/{slug}/",
                    **HTMX)
                self.assertIn(heading, root.text())
        self.assertEqual(
            self.client.get(
                "/lab/procedures/OSDB-0001/revisions/1/sections/nope/")
            .status_code, 404)

    def test_details_form_saves_and_validates(self) -> None:
        """Requirement: Procedure forms (`Angaben bearbeiten`)."""
        url = "/lab/procedures/OSDB-0001/revisions/1/details/"
        root = self.get_form(url)
        seen = seen_value(root, self.rev.edited_at.isoformat())
        bad = self.client.post(url, {
            "title": "Neu", "scale": "10 mmol", "working_time": "-1",
            "seen": seen,
        })
        self.assertEqual(bad.status_code, 200)
        self.assertIn("working_time", context_form(bad).errors)

        done = self.client.post(url, {
            "title": "Neu", "scale": "10 mmol", "working_time": "2,5",
            "inert_atmosphere": "on", "seen": seen,
        })
        self.assertEqual(done.status_code, 302)
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.title, "Neu")
        self.assertEqual(self.rev.scale, "10 mmol")
        self.assertEqual(float(self.rev.working_time), 2.5)
        self.assertIs(self.rev.inert_atmosphere, True)

    def test_authors_form_preserves_chosen_order_and_requires_one(
            self) -> None:
        """Requirement: Procedure forms (`Autoren bearbeiten`)."""
        url = "/lab/procedures/OSDB-0001/revisions/1/authors/"
        root = self.get_form(url)
        select = root.find("select")
        self.assertIsNotNone(select)
        field_name = select.get("name")
        seen = seen_value(root, self.rev.edited_at.isoformat())

        empty = self.client.post(url, {field_name: [], "seen": seen})
        self.assertEqual(empty.status_code, 200)
        self.assertTrue(context_form(empty).errors)

        tb_val = option_value(root, field_name, self.tb.pk,
                              label=self.tb.display_name)
        kl_val = option_value(root, field_name, self.kl.pk,
                              label=self.kl.display_name)
        done = self.client.post(url, {
            field_name: [tb_val, kl_val],
            "seen": seen,
        })
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            [a.user.username
             for a in self.rev.authors.order_by("position")],
            ["tbauer", "klehmann"])

    def test_reagent_rows_saved(self) -> None:
        """Scenario: Reagent rows saved."""
        url = "/lab/procedures/OSDB-0001/revisions/1/reagents/"
        root = self.get_form(url)
        seen = seen_value(root, self.rev.edited_at.isoformat())

        bad = self.client.post(url, {
            "substance_0": "salicylic-acid", "amount_0": "1.0", "unit_0": "g",
            "note_0": "",
            "substance_1": "", "amount_1": "", "unit_1": "", "note_1": "",
            "substance_2": "acetic-anhydride", "amount_2": "1,5",
            "unit_2": "", "note_2": "",
            "seen": seen,
        })
        self.assertEqual(bad.status_code, 200)
        self.assertTrue(errors_at(page(bad), "unit_2")
                        or errors_at(page(bad), "amount_2"))
        self.assertEqual(self.rev.reagents.count(), 0)

        unit_without_amount = self.client.post(url, {
            "substance_0": "salicylic-acid", "amount_0": "", "unit_0": "g",
            "note_0": "", "seen": seen,
        })
        self.assertEqual(unit_without_amount.status_code, 200)
        self.assertTrue(context_form(unit_without_amount).errors)

        done = self.client.post(url, {
            "substance_0": "salicylic-acid", "amount_0": "1.0", "unit_0": "g",
            "note_0": "rein",
            "substance_1": "", "amount_1": "", "unit_1": "", "note_1": "",
            "substance_2": "acetic-anhydride", "amount_2": "1,5",
            "unit_2": "g", "note_2": "",
            "seen": seen,
        })
        self.assertEqual(done.status_code, 302)
        saved = list(self.rev.reagents.order_by("position"))
        self.assertEqual(
            [(r.position, r.substance.key, r.amount, r.unit, r.note)
             for r in saved],
            [
                (1, "salicylic-acid", Decimal("1.0"), "g", "rein"),
                (2, "acetic-anhydride", Decimal("1.5"), "g", ""),
            ])

    def test_no_form_on_a_checked_revision(self) -> None:
        """Scenario: No form on a checked revision."""
        from collection.models import ProcedureRevision
        self.rev.checked_by = self.tb
        self.rev.checked_at = timezone.now()
        self.rev.save()
        rev2 = make_revision(self.proc, number=2, title="Zwei")

        self.assertEqual(
            self.client.get(
                "/lab/procedures/OSDB-0001/revisions/1/details/").status_code,
            404)
        form_root = self.get_form(
            "/lab/procedures/OSDB-0001/revisions/2/details/")
        seen = seen_value(form_root, rev2.edited_at.isoformat())

        rev2.checked_by = self.tb
        rev2.checked_at = timezone.now()
        rev2.save()

        stale = self.client.post(
            "/lab/procedures/OSDB-0001/revisions/2/details/", {
                "title": "Zu spät", "scale": "", "working_time": "",
                "seen": seen,
            })
        self.assertEqual(stale.status_code, 200)
        self.assertIn(
            "Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.",
            page(stale).text())
        self.assertEqual(field_value(page(stale), "title"), "Zu spät")
        self.assertEqual(
            ProcedureRevision.objects.get(pk=self.rev.pk).title, "Alt")
        self.assertEqual(
            ProcedureRevision.objects.get(pk=rev2.pk).title, "Zwei")

    def test_a_stale_edit(self) -> None:
        """Scenario: A stale edit."""
        url = "/lab/procedures/OSDB-0001/revisions/1/sections/summary/"
        root_one = self.get_form(url)
        seen_one = seen_value(root_one, self.rev.edited_at.isoformat())
        field_name = root_one.find("textarea").get("name")

        self.client.force_login(self.tb)
        root_two = self.get_form(url)
        seen_two = seen_value(root_two, self.rev.edited_at.isoformat())

        self.client.force_login(self.kl)
        first = self.client.post(url, {
            field_name: "Erster Text", "seen": seen_one,
        })
        self.assertEqual(first.status_code, 302)

        self.client.force_login(self.tb)
        second = self.client.post(url, {
            field_name: "Zweiter Text", "seen": seen_two,
        })
        self.assertEqual(second.status_code, 200)
        self.assertIn(
            "Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.",
            page(second).text())
        self.assertEqual(field_value(page(second), field_name), "Zweiter Text")
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.summary, "Erster Text")

    def test_withdrawn_procedure_refuses_every_form(self) -> None:
        """Requirement: Procedure forms (refused, changing nothing, for a
        withdrawn procedure)."""
        self.proc.withdrawn = True
        self.proc.save()
        seen = self.rev.edited_at.isoformat()
        for url, payload in (
                ("/lab/procedures/OSDB-0001/revisions/1/details/",
                 {"title": "Geändert", "seen": seen}),
                ("/lab/procedures/OSDB-0001/classification/",
                 {"reaction_type": "acylation"}),
                ("/lab/procedures/OSDB-0001/entries/new/",
                 {"signature": "a >> b", "substrates": ["salicylic-acid"]}),
        ):
            with self.subTest(url=url):
                resp = self.client.post(url, payload)
                self.assertNotEqual(resp.status_code, 302)
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.title, "Alt")
        self.assertEqual(self.proc.entries.count(), 0)


class ClassificationAndEntryFormsTests(ProcedureFormsCase):
    """Requirement: Procedure forms (`Einordnung bearbeiten`, `Neuer
    Eintrag`, `Eintrag bearbeiten`, `Eintrag zurückziehen`)."""

    def test_classification_can_change_on_checked_procedure(self) -> None:
        """Requirement: Procedure forms (`Einordnung bearbeiten`, not
        part of a revision)."""
        proc = make_procedure("OSDB-0002", general=False)
        rev = proc.revisions.get()
        rev.checked_by = self.tb
        rev.checked_at = timezone.now()
        rev.save()

        ester = ReactionType.objects.get(key="esterification")
        project = Project.objects.get(key="first-year-practical")
        j_entry = entry_of("AE-1/2")

        url = "/lab/procedures/OSDB-0002/classification/"
        root = self.get_form(url)
        done = self.client.post(url, {
            "reaction_type": option_value(
                root, "reaction_type", ester.key, ester.pk),
            "project": option_value(root, "project", project.key, project.pk),
            "journal_entry": option_value(
                root, "journal_entry", j_entry.pk, str(j_entry)),
        })
        self.assertEqual(done.status_code, 302)
        proc.refresh_from_db()
        self.assertEqual(proc.reaction_type, ester)
        self.assertEqual(proc.project, project)
        self.assertEqual(proc.journal_entry, j_entry)

    def test_entry_rejects_same_substance_as_substrate_and_product(
            self) -> None:
        """Requirement: Procedure forms (a substance both a substrate
        and a product is refused)."""
        proc = make_procedure("OSDB-0009", general=True)
        url = "/lab/procedures/OSDB-0009/entries/new/"
        root = self.get_form(url)
        prod_field, yield_field = entry_row_fields(root)
        done = self.client.post(url, {
            "signature": "same >> same",
            "substrates": [option_value(root, "substrates", "salicylic-acid")],
            prod_field: option_value(root, prod_field, "salicylic-acid"),
            yield_field: "80",
        })
        self.assertEqual(done.status_code, 200)
        self.assertTrue(context_form(done).errors)
        self.assertEqual(proc.entries.count(), 0)

    def test_an_entry_in_use(self) -> None:
        """Scenario: An entry in use (task step and sequence step)."""
        proc = make_procedure("OSDB-0009", general=True)
        entry1 = make_entry(proc, "ketone >> alcohol", position=1)
        make_entry_substance(entry1, "acetophenone", "substrate", 1)
        make_entry_substance(entry1, "1-phenylethanol", "product", 1,
                             yield_percent=85)
        seq = make_sequence("SEQ-0001", target="1-phenylethanol")
        make_step(seq, entry1, position=1)
        task = make_task(self.kl, substance="1-phenylethanol")
        from tasks.models import TaskStep
        TaskStep.objects.create(task=task, position=1, entry=entry1)

        proc_page = self.get_form("/lab/procedures/OSDB-0009/")
        hrefs = [a.get("href") for a in proc_page.find_all("a")]
        self.assertIn(
            f"/lab/procedures/OSDB-0009/entries/{entry1.pk}/withdraw/", hrefs)
        self.assertNotIn(
            f"/lab/procedures/OSDB-0009/entries/{entry1.pk}/", hrefs)

        edit_url = f"/lab/procedures/OSDB-0009/entries/{entry1.pk}/"
        edit_resp = self.client.get(edit_url)
        form_root = page(edit_resp) if edit_resp.status_code == 200 else None
        prod_field, yield_field = entry_row_fields(form_root)
        refused = self.client.post(edit_url, {
            "signature": "changed",
            "substrates": [option_value(
                form_root, "substrates", "acetophenone")],
            prod_field: option_value(
                form_root, prod_field, "acetylsalicylic-acid"),
            yield_field: "50",
        })
        self.assertEqual(refused.status_code, 200)
        self.assertIn(
            "Ein Auftrag oder Syntheseweg verwendet diesen Eintrag; "
            "ziehen Sie ihn zurück und legen Sie einen neuen an.",
            page(refused).text())
        entry1.refresh_from_db()
        self.assertEqual(entry1.signature, "ketone >> alcohol")

    def test_withdrawing_an_entry_confirms_and_updates_sequence_usability(
            self) -> None:
        """Requirement: Procedure forms (`Eintrag zurückziehen`)."""
        proc = make_procedure("OSDB-0009", general=True)
        entry1 = make_entry(proc, "ketone >> alcohol", position=1)
        make_entry_substance(entry1, "acetophenone", "substrate", 1)
        make_entry_substance(entry1, "1-phenylethanol", "product", 1,
                             yield_percent=85)
        seq = make_sequence("SEQ-0001", target="1-phenylethanol")
        make_step(seq, entry1, position=1)

        url = f"/lab/procedures/OSDB-0009/entries/{entry1.pk}/withdraw/"
        confirm_page = self.get_form(url, **HTMX)
        self.assertIsNotNone(confirm_page.find("form"))
        done = self.client.post(url, {})
        self.assertEqual(done.status_code, 302)
        entry1.refresh_from_db()
        self.assertTrue(entry1.withdrawn)
        self.assertIn("Nicht verwendbar", page(
            self.client.get("/lab/sequences/SEQ-0001/")).text())
