"""Tests of procedure review actions: check, new draft, withdraw and
restore (procedures: Procedure review)."""

from decimal import Decimal
from typing import Any
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone

from . import berlin, page, sent_messages, ticking
from .collection_support import (CollectionCase, make_author, make_procedure,
                                 make_reagent, seen_value)
from .journal_support import entry_of
from .test_inventory_dialogs import HTMX


class ProcedureReviewTests(CollectionCase):
    """Requirement: Procedure review."""

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(ticking(berlin(2026, 11, 5, 10)))
        self.kl = get_user_model().objects.get(username="klehmann")
        self.tb = get_user_model().objects.get(username="tbauer")
        self.proc = make_procedure("OSDB-0031", title="Benzoesäure")
        self.rev = self.proc.revisions.get()
        self.rev.scale = "10 mmol"
        self.rev.working_time = 2.0
        self.rev.inert_atmosphere = True
        self.rev.summary = "Kurz"
        self.rev.workup = "Aufarbeiten"
        self.rev.characterization = "NMR"
        self.rev.notes = "Notiz"
        self.rev.hazards = "Gefahr"
        self.rev.references = "Lit"
        self.rev.save()
        self.client.force_login(self.kl)
        sec_url = "/lab/procedures/OSDB-0031/revisions/1/sections/procedure/"
        sec_resp = self.client.get(sec_url)
        sec_root = page(sec_resp) if sec_resp.status_code == 200 else None
        sec_field = (sec_root.find("textarea").get("name")
                     if sec_root and sec_root.find("textarea") else "text")
        self.client.post(sec_url, {
            sec_field: "Lang",
            "seen": seen_value(sec_root, self.rev.edited_at.isoformat()),
        })
        self.client.logout()
        self.rev.refresh_from_db()
        make_author(self.rev, "klehmann", position=1)
        make_reagent(self.rev, "salicylic-acid", position=1,
                     amount=Decimal("1.38"), unit="g", note="trocken")

    def _seen_on(self, url: str) -> str:
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200, url)
        return seen_value(page(resp), self.rev.edited_at.isoformat())

    def test_review_actions_require_sign_in(self) -> None:
        """Requirement: Procedure review (signed-in user required)."""
        for url in (
                "/lab/procedures/OSDB-0031/revisions/1/check/",
                "/lab/procedures/OSDB-0031/draft/new/",
                "/lab/procedures/OSDB-0031/withdraw/",
                "/lab/procedures/OSDB-0031/restore/"):
            with self.subTest(url=url):
                resp = self.client.post(url, {})
                self.assertEqual(resp.status_code, 302)
                self.assertIn("/lab/accounts/login/", resp["Location"])

    def test_checked_by_someone_else(self) -> None:
        """Scenario: Checked by someone else."""
        self.client.force_login(self.tb)
        seen = self._seen_on("/lab/procedures/OSDB-0031/")
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            done = self.client.post(
                "/lab/procedures/OSDB-0031/revisions/1/check/",
                {"seen": seen})
        self.assertTrue(hold.called)
        self.assertRedirects(
            done, "/lab/procedures/OSDB-0031/",
            fetch_redirect_response=False)
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.checked_by, self.tb)
        self.assertIsNotNone(self.rev.checked_at)
        self.assertEqual(self.proc.state, "checked")
        msgs = [str(m) for m in sent_messages(done)]
        self.assertIn("OSDB-0031 Revision 1 geprüft.", msgs)

    def test_checked_message_in_english(self) -> None:
        """Requirement: Procedure review (English message)."""
        self.client.force_login(self.tb)
        seen = self._seen_on("/lab/procedures/OSDB-0031/")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            done = self.client.post(
                "/lab/procedures/OSDB-0031/revisions/1/check/",
                {"seen": seen})
        self.assertIn("OSDB-0031 revision 1 checked.",
                      [str(m) for m in sent_messages(done)])

    def test_an_author_cannot_check(self) -> None:
        """Scenario: An author cannot check."""
        self.client.force_login(self.kl)
        draft_resp = self.client.get("/lab/procedures/OSDB-0031/draft/")
        self.assertEqual(draft_resp.status_code, 200)
        root = page(draft_resp)
        self.assertIn("Prüfen kann nur, wer nicht Autor ist.", root.text())
        self.assertEqual(
            [b for b in root.find_all("button") if b.text() == "Prüfen"], [])

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get("/lab/procedures/OSDB-0031/draft/"))
        self.assertIn("Only someone who is not an author can check.",
                      en_root.text())

        done = self.client.post(
            "/lab/procedures/OSDB-0031/revisions/1/check/",
            {"seen": self.rev.edited_at.isoformat()}, follow=True)
        self.rev.refresh_from_db()
        self.assertIsNone(self.rev.checked_by)
        self.assertIn("Prüfen kann nur, wer nicht Autor ist.",
                      page(done).text())

    def test_checking_a_changed_draft(self) -> None:
        """Scenario: Checking a changed draft."""
        self.client.force_login(self.tb)
        seen = self._seen_on("/lab/procedures/OSDB-0031/")

        self.client.force_login(self.kl)
        sec_url = "/lab/procedures/OSDB-0031/revisions/1/sections/summary/"
        sec_resp = self.client.get(sec_url)
        sec_root = page(sec_resp) if sec_resp.status_code == 200 else None
        field_name = (sec_root.find("textarea").get("name")
                      if sec_root and sec_root.find("textarea") else "text")
        self.client.post(sec_url, {
            field_name: "Geändert",
            "seen": seen_value(sec_root, seen),
        })

        self.client.force_login(self.tb)
        refused = self.client.post(
            "/lab/procedures/OSDB-0031/revisions/1/check/",
            {"seen": seen}, follow=True)
        self.rev.refresh_from_db()
        self.assertIsNone(self.rev.checked_by)
        self.assertIn(
            "Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.",
            page(refused).text())

    def test_a_new_draft_keeps_the_checked_text(self) -> None:
        """Scenario: A new draft keeps the checked text (and copies all
        fields, authors and reagents; refused when a draft exists)."""
        self.rev.checked_by = self.tb
        self.rev.checked_at = timezone.now()
        self.rev.save()

        self.client.force_login(self.kl)
        done = self.client.post("/lab/procedures/OSDB-0031/draft/new/")
        self.assertRedirects(
            done, "/lab/procedures/OSDB-0031/draft/",
            fetch_redirect_response=False)

        rev2 = self.proc.revisions.get(number=2)
        self.assertIsNone(rev2.checked_by)
        self.assertEqual(rev2.title, "Benzoesäure")
        self.assertEqual(rev2.scale, "10 mmol")
        self.assertEqual(float(rev2.working_time), 2.0)
        self.assertIs(rev2.inert_atmosphere, True)
        self.assertEqual(
            (rev2.summary, rev2.workup,
             rev2.characterization, rev2.notes, rev2.hazards,
             rev2.references),
            ("Kurz", "Aufarbeiten", "NMR", "Notiz", "Gefahr", "Lit"))
        draft_text = page(
            self.client.get("/lab/procedures/OSDB-0031/draft/")).text()
        self.assertIn("Lang", draft_text)
        self.assertEqual(
            [a.user.username for a in rev2.authors.order_by("position")],
            ["klehmann"])
        r2_reagent = rev2.reagents.get()
        self.assertEqual(
            (r2_reagent.substance.key, r2_reagent.amount, r2_reagent.unit,
             r2_reagent.note),
            ("salicylic-acid", Decimal("1.38"), "g", "trocken"))

        sec_url = "/lab/procedures/OSDB-0031/revisions/2/sections/summary/"
        sec_resp = self.client.get(sec_url)
        sec_root = page(sec_resp) if sec_resp.status_code == 200 else None
        field_name = (sec_root.find("textarea").get("name")
                      if sec_root and sec_root.find("textarea") else "text")
        self.client.post(sec_url, {
            field_name: "Neue Zusammenfassung",
            "seen": seen_value(sec_root, rev2.edited_at.isoformat()),
        })
        rev2.refresh_from_db()
        self.assertEqual(rev2.summary, "Neue Zusammenfassung")

        shown_text = page(
            self.client.get("/lab/procedures/OSDB-0031/")).text()
        self.assertIn("Kurz", shown_text)
        self.assertNotIn("Neue Zusammenfassung", shown_text)

        # Second draft refused
        dup = self.client.post(
            "/lab/procedures/OSDB-0031/draft/new/", follow=True)
        self.assertEqual(self.proc.revisions.count(), 2)
        self.assertIn("OSDB-0031 hat schon einen Entwurf.",
                      page(dup).text())

    def test_withdrawn_and_restored(self) -> None:
        """Scenario: Withdrawn and restored (and refusal when journal
        entry is taken by another active procedure)."""
        self.rev.checked_by = self.tb
        self.rev.checked_at = timezone.now()
        self.rev.save()
        self.proc.journal_entry = entry_of("AE-1/1")
        self.proc.save()

        self.client.force_login(self.tb)
        confirm = self.client.get(
            "/lab/procedures/OSDB-0031/withdraw/", **HTMX)
        self.assertEqual(confirm.status_code, 200)
        self.assertIsNotNone(page(confirm).find("form"))

        withdrawn = self.client.post(
            "/lab/procedures/OSDB-0031/withdraw/", {})
        self.assertRedirects(
            withdrawn, "/lab/procedures/OSDB-0031/",
            fetch_redirect_response=False)
        self.proc.refresh_from_db()
        self.assertTrue(self.proc.withdrawn)
        self.assertEqual(self.proc.state, "withdrawn")

        w_page = page(self.client.get("/lab/procedures/OSDB-0031/"))
        self.assertIn("Zurückgezogen", w_page.text())
        self.assertIn("Wiederherstellen", w_page.text())
        self.assertNotIn("Neuen Entwurf beginnen", w_page.text())

        # Refuses draft/new while withdrawn
        self.client.post("/lab/procedures/OSDB-0031/draft/new/")
        self.assertEqual(self.proc.revisions.count(), 1)

        # Restore works when journal entry is free
        restored = self.client.post("/lab/procedures/OSDB-0031/restore/", {})
        self.assertRedirects(
            restored, "/lab/procedures/OSDB-0031/",
            fetch_redirect_response=False)
        self.proc.refresh_from_db()
        self.assertFalse(self.proc.withdrawn)
        self.assertEqual(self.proc.state, "checked")

        # Withdraw again, let another procedure take AE-1/1 -> restore refused
        self.client.post("/lab/procedures/OSDB-0031/withdraw/", {})
        make_procedure("OSDB-0032", journal_entry=entry_of("AE-1/1"))
        blocked = self.client.post(
            "/lab/procedures/OSDB-0031/restore/", {}, follow=True)
        self.proc.refresh_from_db()
        self.assertTrue(self.proc.withdrawn)
        self.assertIn(
            "Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.",
            page(blocked).text())
