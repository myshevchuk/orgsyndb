"""Tests of the procedure forms, dialogs, previews and stale-edit guards
(procedures: Procedure forms)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from typing import Any
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import Client, TransactionTestCase, override_settings
from django.utils import timezone

from registry.models import Substance
from vocabulary.models import Project, ReactionType

from . import (berlin, context_form, field_value, make_demo_accounts,
               make_demo_notebooks, make_order, page, ticking)
from .collection_support import (CollectionCase, entry_row_fields,
                                 make_author, make_entry, make_entry_substance,
                                 make_procedure, make_reagent, make_revision,
                                 make_sequence, make_step, option_value,
                                 seen_value, substances_of)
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
        reaction = ReactionType.objects.get(label="Acylation")
        root = self.get_form("/procedures/new/")
        rt_val = option_value(root, "reaction_type", reaction.pk)
        self.assertEqual(rt_val, str(reaction.pk))
        done = self.client.post("/procedures/new/", {
            "title": "Benzoesäure",
            "reaction_type": rt_val,
        })
        self.assertRedirects(
            done, "/procedures/OSDB-0031/",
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

        root = self.get_form("/procedures/new/")
        select = root.find("select", name="journal_entry")
        self.assertIsNotNone(select)
        texts = " ".join(o.text() for o in select.find_all("option"))
        self.assertNotIn("AE-1/1", texts)
        self.assertIn("AE-1/2", texts)
        self.assertIn("AE-1/3", texts)

    def test_dialog_and_sign_in_guards(self) -> None:
        """Requirement: Procedure forms (open in a dialog for a signed-in
        user)."""
        dialog_root = self.get_form("/procedures/new/", **HTMX)
        self.assertIsNone(dialog_root.find("header", cls="site-header"))
        self.assertIsNotNone(dialog_root.find("form"))
        self.client.logout()
        self.assertEqual(
            self.client.get("/procedures/new/").status_code, 302)
        self.assertEqual(
            self.client.get("/procedures/new/", **HTMX).status_code, 204)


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
        url = "/procedures/OSDB-0001/revisions/1/sections/summary/"
        root = self.get_form(url, **HTMX)
        self.assertIn("Zusammenfassung", root.text())
        textarea = root.find("textarea")
        self.assertIsNotNone(textarea)
        field_name = textarea.get("name")
        seen = seen_value(root)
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
                    f"/procedures/OSDB-0001/revisions/1/sections/{slug}/",
                    **HTMX)
                self.assertIn(heading, root.text())
        self.assertEqual(
            self.client.get(
                "/procedures/OSDB-0001/revisions/1/sections/nope/")
            .status_code, 404)

    def test_details_form_saves_and_validates(self) -> None:
        """Requirement: Procedure forms (`Angaben bearbeiten`)."""
        url = "/procedures/OSDB-0001/revisions/1/details/"
        root = self.get_form(url)
        seen = seen_value(root)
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
        url = "/procedures/OSDB-0001/revisions/1/authors/"
        root = self.get_form(url)
        select = root.find("select")
        self.assertIsNotNone(select)
        field_name = select.get("name")
        seen = seen_value(root)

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

    def test_reagents_form_has_a_hidden_actions_header(self) -> None:
        root = self.get_form("/procedures/OSDB-0001/revisions/1/reagents/")
        table = root.find("table", cls="note-lines")
        self.assertIsNotNone(table)
        header = table.find_all("th")[-1]
        self.assertEqual(header.text(), "Aktionen")
        hidden = header.find(cls="visually-hidden")
        self.assertIsNotNone(hidden)
        self.assertEqual(hidden.text(), "Aktionen")
        self.assertNotIn("", [cell.text() for cell in root.find_all("th")])

    def test_reagent_rows_saved(self) -> None:
        """Scenario: Reagent rows saved."""
        url = "/procedures/OSDB-0001/revisions/1/reagents/"
        root = self.get_form(url)
        seen = seen_value(root)
        salicylic = str(Substance.objects.get(name="Salicylic acid").pk)
        anhydride = str(Substance.objects.get(name="Acetic anhydride").pk)

        bad = self.client.post(url, {
            "substance_0": salicylic, "amount_0": "1.0", "unit_0": "g",
            "note_0": "",
            "substance_1": "", "amount_1": "", "unit_1": "", "note_1": "",
            "substance_2": anhydride, "amount_2": "1,5",
            "unit_2": "", "note_2": "",
            "seen": seen,
        })
        self.assertEqual(bad.status_code, 200)
        self.assertTrue(errors_at(page(bad), "unit_2")
                        or errors_at(page(bad), "amount_2"))
        self.assertEqual(self.rev.reagents.count(), 0)

        unit_without_amount = self.client.post(url, {
            "substance_0": salicylic, "amount_0": "", "unit_0": "g",
            "note_0": "", "seen": seen,
        })
        self.assertEqual(unit_without_amount.status_code, 200)
        self.assertTrue(context_form(unit_without_amount).errors)

        done = self.client.post(url, {
            "substance_0": salicylic, "amount_0": "1.0", "unit_0": "g",
            "note_0": "rein",
            "substance_1": "", "amount_1": "", "unit_1": "", "note_1": "",
            "substance_2": anhydride, "amount_2": "1,5",
            "unit_2": "g", "note_2": "",
            "seen": seen,
        })
        self.assertEqual(done.status_code, 302)
        saved = list(self.rev.reagents.order_by("position"))
        self.assertEqual(
            [(r.position, r.substance.name, r.amount, r.unit, r.note)
             for r in saved],
            [
                (1, "Salicylic acid", Decimal("1.0"), "g", "rein"),
                (2, "Acetic anhydride", Decimal("1.5"), "g", ""),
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
                "/procedures/OSDB-0001/revisions/1/details/").status_code,
            404)
        form_root = self.get_form(
            "/procedures/OSDB-0001/revisions/2/details/")
        seen = seen_value(form_root)

        rev2.checked_by = self.tb
        rev2.checked_at = timezone.now()
        rev2.save()

        stale = self.client.post(
            "/procedures/OSDB-0001/revisions/2/details/", {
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
        url = "/procedures/OSDB-0001/revisions/1/sections/summary/"
        root_one = self.get_form(url)
        seen_one = seen_value(root_one)
        field_name = root_one.find("textarea").get("name")

        self.client.force_login(self.tb)
        root_two = self.get_form(url)
        seen_two = seen_value(root_two)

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
        details = "/procedures/OSDB-0001/revisions/1/details/"
        seen = seen_value(self.get_form(details))
        self.proc.withdrawn = True
        self.proc.save()
        salicylic = str(Substance.objects.get(name="Salicylic acid").pk)
        acylation = str(ReactionType.objects.get(label="Acylation").pk)
        for url, payload in (
                (details, {"title": "Geändert", "seen": seen}),
                ("/procedures/OSDB-0001/classification/",
                 {"reaction_type": acylation}),
                ("/procedures/OSDB-0001/entries/new/",
                 {"signature": "a >> b", "substrates": [salicylic]}),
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

        ester = ReactionType.objects.get(label="Esterification")
        project = Project.objects.get(label="First-year practical")
        j_entry = entry_of("AE-1/2")

        url = "/procedures/OSDB-0002/classification/"
        root = self.get_form(url)
        rt_val = option_value(root, "reaction_type", ester.pk)
        proj_val = option_value(root, "project", project.pk)
        self.assertEqual((rt_val, proj_val), (str(ester.pk), str(project.pk)))
        done = self.client.post(url, {
            "reaction_type": rt_val,
            "project": proj_val,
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
        url = "/procedures/OSDB-0009/entries/new/"
        root = self.get_form(url)
        salicylic = str(Substance.objects.get(name="Salicylic acid").pk)
        prod_field, yield_field = entry_row_fields(root)
        done = self.client.post(url, {
            "signature": "same >> same",
            "substrates": [salicylic],
            prod_field: salicylic,
            yield_field: "80",
        })
        self.assertEqual(done.status_code, 200)
        self.assertTrue(context_form(done).errors)
        self.assertEqual(proc.entries.count(), 0)

    def test_an_entry_used_by_an_stage(self) -> None:
        self.assert_entry_cannot_be_edited("order")

    def test_an_entry_used_by_a_sequence_step(self) -> None:
        self.assert_entry_cannot_be_edited("sequence")

    def assert_entry_cannot_be_edited(self, reference: str) -> None:
        """Scenario: An entry in use."""
        from tasks.models import Stage

        proc = make_procedure("OSDB-0009", general=True)
        entry = make_entry(proc, "ketone >> alcohol", position=1)
        make_entry_substance(entry, "Acetophenone", "substrate", 1)
        make_entry_substance(entry, "1-Phenylethanol", "product", 1,
                             yield_percent=85)
        if reference == "order":
            order = make_order(self.kl, substance="1-Phenylethanol")
            Stage.objects.create(order=order, position=1, entry=entry)
        else:
            sequence = make_sequence("SEQ-0001", target="1-Phenylethanol")
            make_step(sequence, entry, position=1)

        root = self.get_form("/procedures/OSDB-0009/")
        hrefs = [a.get("href") for a in root.find_all("a")]
        edit_url = f"/procedures/OSDB-0009/entries/{entry.pk}/"
        self.assertIn(edit_url + "withdraw/", hrefs)
        self.assertNotIn(edit_url, hrefs)

        refused = self.client.post(edit_url, {
            "signature": "changed",
            "substrates": [str(Substance.objects.get(name="Benzaldehyde").pk)],
            "product_0": str(
                Substance.objects.get(name="Acetylsalicylic acid").pk),
            "yield_0": "50",
        })
        self.assertEqual(refused.status_code, 200)
        self.assertIn(
            "Ein Auftrag oder Syntheseweg verwendet diesen Eintrag; "
            "ziehen Sie ihn zurück und legen Sie einen neuen an.",
            page(refused).text())
        entry.refresh_from_db()
        self.assertEqual(entry.signature, "ketone >> alcohol")
        self.assertEqual(substances_of(entry, "substrate"),
                         [("Acetophenone", None)])
        self.assertEqual(substances_of(entry, "product"),
                         [("1-Phenylethanol", 85)])

    def test_a_specific_procedures_entry_replaced(self) -> None:
        """Scenario: A specific procedure's entry replaced."""
        from tasks.models import Stage

        proc = make_procedure("OSDB-0009", general=False)
        old = make_entry(proc, "ketone >> alcohol", position=1)
        make_entry_substance(old, "Acetophenone", "substrate", 1)
        make_entry_substance(old, "1-Phenylethanol", "product", 1)
        order = make_order(self.kl, substance="1-Phenylethanol")
        step = Stage.objects.create(order=order, position=1, entry=old)

        base = "/procedures/OSDB-0009/"
        withdrawn = self.client.post(f"{base}entries/{old.pk}/withdraw/")
        self.assertEqual(withdrawn.status_code, 302)
        old.refresh_from_db()
        self.assertTrue(old.withdrawn)

        new_url = base + "entries/new/"
        root = self.get_form(base)
        with self.subTest(action="Neuer Eintrag"):
            self.assertTrue(any(
                link.get("href") == new_url and link.text() == "Neuer Eintrag"
                for link in root.find_all("a")))
        saved = self.client.post(new_url, {
            "signature": "salicylic acid >> aspirin",
            "substrates": [
                str(Substance.objects.get(name="Salicylic acid").pk)],
            "product_0": str(
                Substance.objects.get(name="Acetylsalicylic acid").pk),
            "yield_0": "70",
        })
        self.assertRedirects(saved, base, fetch_redirect_response=False)
        self.assertEqual(proc.entries.count(), 2)
        replacement = proc.entries.get(withdrawn=False)
        self.assertEqual(replacement.position, 2)
        self.assertEqual(substances_of(replacement, "substrate"),
                         [("Salicylic acid", None)])
        self.assertEqual(substances_of(replacement, "product"),
                         [("Acetylsalicylic acid", 70)])
        step.refresh_from_db()
        self.assertEqual(step.entry_id, old.pk)

    def test_withdrawing_an_entry_confirms_and_updates_sequence_usability(
            self) -> None:
        """Requirement: Procedure forms (`Eintrag zurückziehen`)."""
        proc = make_procedure("OSDB-0009", general=True)
        entry1 = make_entry(proc, "ketone >> alcohol", position=1)
        make_entry_substance(entry1, "Acetophenone", "substrate", 1)
        make_entry_substance(entry1, "1-Phenylethanol", "product", 1,
                             yield_percent=85)
        seq = make_sequence("SEQ-0001", target="1-Phenylethanol")
        make_step(seq, entry1, position=1)

        url = f"/procedures/OSDB-0009/entries/{entry1.pk}/withdraw/"
        confirm_page = self.get_form(url, **HTMX)
        self.assertIsNotNone(confirm_page.find("form"))
        done = self.client.post(url, {})
        self.assertEqual(done.status_code, 302)
        entry1.refresh_from_db()
        self.assertTrue(entry1.withdrawn)
        self.assertIn("Nicht verwendbar", page(
            self.client.get("/sequences/SEQ-0001/")).text())


class JournalEntryClashTests(TransactionTestCase):
    """Requirement: Procedure forms (a journal-entry clash found at write
    time answers with the constraint's message at ``journal_entry`` and
    writes nothing)."""

    def setUp(self) -> None:
        self.kl, *_ = make_demo_accounts()
        make_demo_notebooks()
        self.reaction = ReactionType.objects.create(label="Acylation")
        self.entry = entry_of("AE-1/1")

    def test_new_procedure_journal_entry_clash_answers_at_field(self) -> None:
        from collection.forms import NewProcedureForm
        from collection.models import (Procedure, ProcedureRevision,
                                       RevisionAuthor)

        barrier = Barrier(2, timeout=5)
        orig_clean = NewProcedureForm.clean

        def wait_clean(form_self: NewProcedureForm) -> dict[str, Any]:
            cleaned = orig_clean(form_self)
            barrier.wait()
            return cleaned

        def post(title: str) -> Any:
            try:
                client = Client()
                client.force_login(self.kl)
                return client.post("/procedures/new/", {
                    "title": title,
                    "reaction_type": str(self.reaction.pk),
                    "journal_entry": str(self.entry.pk),
                })
            finally:
                connections.close_all()

        with mock.patch.object(
                NewProcedureForm, "clean", autospec=True,
                side_effect=wait_clean):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(post, "Erste")
                second = pool.submit(post, "Zweite")
                responses = [first.result(timeout=10),
                             second.result(timeout=10)]

        responses.sort(key=lambda r: r.status_code)
        self.assertEqual([r.status_code for r in responses], [200, 302])
        refused = responses[0]
        self.assertIn(
            "Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.",
            " ".join(errors_at(page(refused), "journal_entry")))
        self.assertEqual(Procedure.objects.count(), 1)
        self.assertEqual(ProcedureRevision.objects.count(), 1)
        self.assertEqual(RevisionAuthor.objects.count(), 1)
        self.assertEqual(Procedure.history.count(), 1)

    def test_classification_journal_entry_clash_answers_at_field(
            self) -> None:
        from collection.forms import ClassificationForm
        from collection.models import Procedure

        p1 = make_procedure("OSDB-0001")
        p2 = make_procedure("OSDB-0002")
        barrier = Barrier(2, timeout=5)
        orig_clean = ClassificationForm.clean

        def wait_clean(form_self: ClassificationForm) -> dict[str, Any]:
            cleaned = orig_clean(form_self)
            barrier.wait()
            return cleaned

        def post(key: str) -> tuple[str, Any]:
            try:
                client = Client()
                client.force_login(self.kl)
                return key, client.post(
                    f"/procedures/{key}/classification/", {
                        "reaction_type": str(self.reaction.pk),
                        "journal_entry": str(self.entry.pk),
                    })
            finally:
                connections.close_all()

        with mock.patch.object(
                ClassificationForm, "clean", autospec=True,
                side_effect=wait_clean):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(post, p1.key)
                second = pool.submit(post, p2.key)
                results = [first.result(timeout=10),
                           second.result(timeout=10)]

        results.sort(key=lambda item: item[1].status_code)
        self.assertEqual([r.status_code for _, r in results], [200, 302])
        loser_key, refused = results[0]
        winner_key, _ = results[1]
        self.assertIn(
            "Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.",
            " ".join(errors_at(page(refused), "journal_entry")))
        loser = Procedure.objects.get(key=loser_key)
        winner = Procedure.objects.get(key=winner_key)
        self.assertIsNone(loser.journal_entry_id)
        self.assertEqual(loser.history.count(), 1)
        self.assertEqual(winner.journal_entry_id, self.entry.pk)
