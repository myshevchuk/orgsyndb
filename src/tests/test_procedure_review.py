"""Tests of procedure review actions: check, new draft, withdraw and
restore (procedures: Procedure review)."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from typing import Any
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import Client, TransactionTestCase, override_settings
from django.utils import timezone

from vocabulary.models import ReactionType

from . import (berlin, field_value, make_demo_accounts, make_demo_notebooks,
               make_user, page, sent_messages, ticking)
from .collection_support import (CollectionCase, make_author, make_procedure,
                                 make_reagent, seen_value)
from .journal_support import entry_of
from .main_lists_support import must_pane, path_of, query_of
from .test_inventory_dialogs import HTMX, current


CHECK_URL = "/procedures/OSDB-0031/revisions/1/check/"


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
        self.rev.procedure_text = "Lang"
        self.rev.save()
        make_author(self.rev, "klehmann", position=1)
        make_reagent(self.rev, "Salicylic acid", position=1,
                     amount=Decimal("1.38"), unit="g", note="trocken")

    def _seen_on(self, url: str) -> str:
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200, url)
        return seen_value(page(resp))

    def _check_link(self, url: str) -> Any:
        """The `Prüfen` dialog link on the page at URL."""
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200, url)
        links = [a for a in page(resp).find_all("a")
                 if path_of(a.get("href", "")) == CHECK_URL]
        self.assertEqual(len(links), 1, "no single check link")
        self.assertEqual(links[0].text(), "Prüfen")
        self.assertIn("data-dialog", links[0].attrs)
        return links[0]

    def _check_seen(self, url: str) -> str:
        """The `seen` that the check link on the page at URL carries."""
        seen = query_of(self._check_link(url).get("href"))["seen"]
        self.assertEqual(len(seen), 1)
        return seen[0]

    def test_review_actions_require_sign_in(self) -> None:
        """Requirement: Procedure review (signed-in user required)."""
        for url in (
                "/procedures/OSDB-0031/revisions/1/check/",
                "/procedures/OSDB-0031/draft/new/",
                "/procedures/OSDB-0031/withdraw/",
                "/procedures/OSDB-0031/restore/"):
            with self.subTest(url=url):
                resp = self.client.post(url, {})
                self.assertEqual(resp.status_code, 302)
                self.assertIn("/accounts/login/", resp["Location"])

    def test_checked_by_someone_else(self) -> None:
        """Scenario: Checked by someone else."""
        self.client.force_login(self.tb)
        seen = self._check_seen("/procedures/OSDB-0031/")
        done = self.client.post(
            "/procedures/OSDB-0031/revisions/1/check/",
            {"seen": seen})
        self.assertRedirects(
            done, "/procedures/OSDB-0031/",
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
        seen = self._check_seen("/procedures/OSDB-0031/")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            done = self.client.post(
                "/procedures/OSDB-0031/revisions/1/check/",
                {"seen": seen})
        self.assertIn("OSDB-0031 revision 1 checked.",
                      [str(m) for m in sent_messages(done)])

    def test_an_author_cannot_check(self) -> None:
        """Scenario: An author cannot check."""
        self.client.force_login(self.tb)
        seen = self._check_seen("/procedures/OSDB-0031/draft/")
        self.client.force_login(self.kl)
        draft_resp = self.client.get("/procedures/OSDB-0031/draft/")
        self.assertEqual(draft_resp.status_code, 200)
        root = page(draft_resp)
        self.assertIn("Prüfen kann nur, wer nicht Autor ist.", root.text())
        self.assertEqual(
            [node for node in root.find_all(("a", "button"))
             if node.text() == "Prüfen"], [])

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get("/procedures/OSDB-0031/draft/"))
        self.assertIn("Only someone who is not an author can check.",
                      en_root.text())

        done = self.client.post(
            "/procedures/OSDB-0031/revisions/1/check/",
            {"seen": seen}, follow=True)
        self.rev.refresh_from_db()
        self.assertIsNone(self.rev.checked_by)
        self.assertIn("Prüfen kann nur, wer nicht Autor ist.",
                      page(done).text())

    def test_review_from_the_details(self) -> None:
        """Scenario: Review from the details."""
        reviewer = make_user("aeckert", "AE", "Anna", "Eckert")
        list_url = "/procedures/?selected=OSDB-0031"
        detail_url = "/procedures/OSDB-0031/detail/"
        for user in (reviewer, self.kl):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                pane = must_pane(page(self.client.get(
                    detail_url, **current(list_url))))
                self.assertIn("Zurückziehen", pane.text())
                self.assertNotIn("Prüfen", [
                    node.text() for node in pane.find_all(("a", "button"))])
                self.assertEqual(
                    [node for node in pane.find_all(("a", "form"))
                     if CHECK_URL in (node.get("href", "")
                                      + node.get("action", ""))], [])

        self.client.logout()
        guest = must_pane(page(self.client.get(detail_url, **current(list_url))))
        self.assertTrue(
            {"Prüfen", "Zurückziehen", "Neuen Entwurf beginnen",
             "Wiederherstellen"}.isdisjoint(
                node.text() for node in guest.find_all(("a", "button"))))

    def test_the_details_return_to_the_filtered_list(self) -> None:
        """Requirement: Procedure details (a refusal keeps the filters)."""
        self.proc.withdrawn = True
        self.proc.save()
        list_url = "/procedures/?state=withdrawn&q=Benzo&selected=OSDB-0031"
        self.client.force_login(self.tb)
        pane = must_pane(page(self.client.get(
            "/procedures/OSDB-0031/detail/", **current(list_url))))
        form = pane.find("form", action="/procedures/OSDB-0031/restore/")
        self.assertIsNotNone(form)
        returned = field_value(form, "next")
        self.assertEqual(path_of(returned), "/procedures/")
        self.assertEqual(query_of(returned), query_of(list_url))

        entry = entry_of("AE-1/1")
        self.proc.journal_entry = entry
        self.proc.save()
        make_procedure("OSDB-0032", title="Andere", journal_entry=entry)
        refused = self.client.post(
            "/procedures/OSDB-0031/restore/", {"next": returned})
        self.assertEqual(path_of(refused["Location"]), "/procedures/")
        self.assertEqual(query_of(refused["Location"]), query_of(list_url))
        self.assertIn(
            "Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.",
            [str(m) for m in sent_messages(refused)])
        self.proc.refresh_from_db()
        self.assertTrue(self.proc.withdrawn)

    def _confirmation(self, link: Any, **headers: Any) -> Any:
        """Open the confirmation LINK leads to and return it and its form."""
        resp = self.client.get(link.get("href"), **headers)
        self.assertEqual(resp.status_code, 200)
        root = page(resp)
        forms = [form for form in root.find_all("form")
                 if path_of(form.get("action", "")) == CHECK_URL]
        self.assertEqual(len(forms), 1, "the confirmation has no form")
        form = forms[0]
        self.assertEqual(form.get("method"), "post")
        return root, form

    def test_the_check_asks_for_confirmation(self) -> None:
        """Scenario: Checked by someone else (the confirmation)."""
        self.client.force_login(self.tb)
        link = self._check_link("/procedures/OSDB-0031/")
        root, form = self._confirmation(
            link, **current("/procedures/OSDB-0031/"))
        self.assertIn("Revision prüfen", root.text())
        self.assertIn("OSDB-0031 Benzoesäure", root.text())
        self.assertIn(
            "Revision 1 prüfen? Eine geprüfte Revision kann nicht mehr "
            "bearbeitet werden; Änderungen brauchen einen neuen Entwurf.",
            root.text())
        self.assertEqual(path_of(form.get("action")), CHECK_URL)
        self.assertEqual(seen_value(form),
                         self._check_seen("/procedures/OSDB-0031/"))
        self.assertIn("Prüfen", [b.text() for b in form.find_all("button")])
        self.rev.refresh_from_db()
        self.assertIsNone(self.rev.checked_by)

        done = self.client.post(
            form.get("action"), {"seen": seen_value(form)},
            **current("/procedures/OSDB-0031/"))
        self.assertEqual(done.status_code, 204)
        self.assertNotIn("HX-Redirect", done)
        self.assertIn("lab-saved", done["HX-Trigger"])
        self.rev.refresh_from_db()
        self.assertEqual(self.rev.checked_by, self.tb)
        self.assertIn("OSDB-0031 Revision 1 geprüft.",
                      [str(m) for m in sent_messages(done)])

    def test_the_confirmation_as_a_page_and_in_english(self) -> None:
        """Requirement: Procedure review (the confirmation in English and
        without htmx)."""
        self.client.force_login(self.tb)
        link = self._check_link("/procedures/OSDB-0031/draft/")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            root, form = self._confirmation(link)
        self.assertIsNotNone(root.find("h1"))
        self.assertIn("Check revision", root.text())
        self.assertIn(
            "Check revision 1? A checked revision can no longer be "
            "edited; changes need a new draft.", root.text())
        done = self.client.post(
            form.get("action"),
            {"seen": seen_value(form), "next": field_value(form, "next")})
        self.assertRedirects(done, "/procedures/OSDB-0031/",
                             fetch_redirect_response=False)

    def test_a_stale_confirmation_is_refused(self) -> None:
        """Scenario: Checking a changed draft (from the dialog)."""
        self.client.force_login(self.tb)
        link = self._check_link("/procedures/OSDB-0031/")
        self.client.force_login(self.kl)
        summary = "/procedures/OSDB-0031/revisions/1/sections/summary/"
        self.client.post(summary, {"text": "Neu",
                                   "seen": self._seen_on(summary)})
        self.client.force_login(self.tb)
        _root, form = self._confirmation(
            link, **current("/procedures/OSDB-0031/"))
        refused = self.client.post(
            form.get("action"),
            {"seen": seen_value(form), "next": field_value(form, "next")},
            **current("/procedures/OSDB-0031/"))
        self.assertEqual(refused.status_code, 200)
        self.rev.refresh_from_db()
        self.assertIsNone(self.rev.checked_by)
        again = page(refused)
        self.assertIn(
            "Der Entwurf wurde inzwischen geändert oder geprüft; "
            "bitte neu öffnen.", again.find("div", cls="lab-error-summary", role="alert").text())
        self.assertEqual(seen_value(again), seen_value(form))
        self.assertEqual(sent_messages(refused), [])

    def test_a_check_from_the_draft_page_leads_to_the_procedure(
            self) -> None:
        """Requirement: Procedure review (a check from the draft page
        leads to the procedure's page; cancelling returns to the
        draft)."""
        self.rev.checked_by = self.kl
        self.rev.checked_at = timezone.now()
        self.rev.save()
        self.client.force_login(self.tb)
        self.client.post("/procedures/OSDB-0031/draft/new/")
        draft_url = "/procedures/OSDB-0031/draft/"
        resp = self.client.get(draft_url)
        links = [a for a in page(resp).find_all("a")
                 if path_of(a.get("href", ""))
                 == "/procedures/OSDB-0031/revisions/2/check/"]
        self.assertEqual(len(links), 1)
        standalone = page(self.client.get(links[0].get("href")))
        self.assertIn(draft_url, [a.get("href")
                                  for a in standalone.find_all("a")])
        form = next(f for f in standalone.find_all("form")
                    if path_of(f.get("action", "")).endswith("/check/"))
        done = self.client.post(
            form.get("action"),
            {"seen": seen_value(form), "next": field_value(form, "next")},
            **current(draft_url))
        self.assertEqual(done["HX-Redirect"], "/procedures/OSDB-0031/")
        self.assertIsNotNone(
            self.proc.revisions.get(number=2).checked_by)

    def test_no_confirmation_for_a_withdrawn_procedure(self) -> None:
        """Requirement: Procedure review (nothing acts on a withdrawn
        procedure but restore)."""
        self.proc.withdrawn = True
        self.proc.save()
        self.client.force_login(self.tb)
        self.assertEqual(self.client.get(CHECK_URL, **HTMX).status_code, 404)

    def assert_check_refused_after_edit(
            self, form_path: str, data: dict[str, Any]) -> None:
        """Open the check, save an edit, and submit the original check."""
        self.client.force_login(self.tb)
        seen = self._check_seen("/procedures/OSDB-0031/")

        self.client.force_login(self.kl)
        url = f"/procedures/OSDB-0031/revisions/1/{form_path}/"
        saved = self.client.post(url, {**data, "seen": self._seen_on(url)})
        self.assertEqual(saved.status_code, 302)

        self.client.force_login(self.tb)
        refused = self.client.post(
            "/procedures/OSDB-0031/revisions/1/check/",
            {"seen": seen}, follow=True)
        self.rev.refresh_from_db()
        self.assertIsNone(self.rev.checked_by)
        self.assertIn(
            "Der Entwurf wurde inzwischen geändert oder geprüft; "
            "bitte neu öffnen.", page(refused).text())

    def test_checking_a_changed_draft(self) -> None:
        """Scenario: Checking a changed draft."""
        self.assert_check_refused_after_edit(
            "sections/summary", {"text": "Geändert"})
        self.assertEqual(self.rev.summary, "Geändert")

    def test_checking_after_an_authors_only_edit(self) -> None:
        other = get_user_model().objects.get(username="mwolf")
        self.assert_check_refused_after_edit(
            "authors", {"authors": [str(other.pk)]})
        self.assertEqual(self.rev.authors.get().user, other)

    def test_checking_after_a_reagents_only_edit(self) -> None:
        from registry.models import Substance
        salicylic = Substance.objects.get(name="Salicylic acid")
        self.assert_check_refused_after_edit("reagents", {
            "substance_0": str(salicylic.pk), "amount_0": "1.38",
            "unit_0": "g", "note_0": "frisch getrocknet",
        })
        self.assertEqual(self.rev.reagents.get().note, "frisch getrocknet")

    def test_a_new_draft_keeps_the_checked_text(self) -> None:
        """Scenario: A new draft keeps the checked text (and copies all
        fields, authors and reagents; refused when a draft exists)."""
        self.rev.authors.all().delete()
        make_author(self.rev, "aschmidt", position=2)
        make_author(self.rev, "mwolf", position=1)
        self.rev.checked_by = self.tb
        self.rev.checked_at = timezone.now()
        self.rev.save()

        self.client.force_login(self.kl)
        done = self.client.post("/procedures/OSDB-0031/draft/new/")
        self.assertRedirects(
            done, "/procedures/OSDB-0031/draft/",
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
            self.client.get("/procedures/OSDB-0031/draft/")).text()
        self.assertIn("Lang", draft_text)
        self.assertEqual(
            [a.user.username for a in rev2.authors.order_by("position")],
            ["mwolf", "aschmidt"])
        r2_reagent = rev2.reagents.get()
        self.assertEqual(
            (r2_reagent.substance.name, r2_reagent.amount, r2_reagent.unit,
             r2_reagent.note),
            ("Salicylic acid", Decimal("1.38"), "g", "trocken"))

        sec_url = "/procedures/OSDB-0031/revisions/2/sections/summary/"
        sec_resp = self.client.get(sec_url)
        sec_root = page(sec_resp) if sec_resp.status_code == 200 else None
        field_name = (sec_root.find("textarea").get("name")
                      if sec_root and sec_root.find("textarea") else "text")
        self.client.post(sec_url, {
            field_name: "Neue Zusammenfassung",
            "seen": seen_value(sec_root),
        })
        rev2.refresh_from_db()
        self.assertEqual(rev2.summary, "Neue Zusammenfassung")

        shown_text = page(
            self.client.get("/procedures/OSDB-0031/")).text()
        self.assertIn("Kurz", shown_text)
        self.assertNotIn("Neue Zusammenfassung", shown_text)

        # Second draft refused
        dup = self.client.post(
            "/procedures/OSDB-0031/draft/new/", follow=True)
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
            "/procedures/OSDB-0031/withdraw/", **HTMX)
        self.assertEqual(confirm.status_code, 200)
        self.assertIsNotNone(page(confirm).find("form"))

        withdrawn = self.client.post(
            "/procedures/OSDB-0031/withdraw/", {})
        self.assertRedirects(
            withdrawn, "/procedures/OSDB-0031/",
            fetch_redirect_response=False)
        self.proc.refresh_from_db()
        self.assertTrue(self.proc.withdrawn)
        self.assertEqual(self.proc.state, "withdrawn")

        w_page = page(self.client.get("/procedures/OSDB-0031/"))
        self.assertIn("Zurückgezogen", w_page.text())
        self.assertIn("Wiederherstellen", w_page.text())
        self.assertNotIn("Neuen Entwurf beginnen", w_page.text())

        # Refuses draft/new while withdrawn
        self.client.post("/procedures/OSDB-0031/draft/new/")
        self.assertEqual(self.proc.revisions.count(), 1)

        # Restore works when journal entry is free
        restored = self.client.post("/procedures/OSDB-0031/restore/", {})
        self.assertRedirects(
            restored, "/procedures/OSDB-0031/",
            fetch_redirect_response=False)
        self.proc.refresh_from_db()
        self.assertFalse(self.proc.withdrawn)
        self.assertEqual(self.proc.state, "checked")

        # Withdraw again, let another procedure take AE-1/1 -> restore refused
        self.client.post("/procedures/OSDB-0031/withdraw/", {})
        make_procedure("OSDB-0032", journal_entry=entry_of("AE-1/1"))
        blocked = self.client.post(
            "/procedures/OSDB-0031/restore/", {}, follow=True)
        self.proc.refresh_from_db()
        self.assertTrue(self.proc.withdrawn)
        self.assertIn(
            "Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.",
            page(blocked).text())


class RestoreClashTests(TransactionTestCase):
    """Requirement: Procedure review (a journal-entry clash found when
    restoring answers with the constraint's message and writes
    nothing)."""

    def setUp(self) -> None:
        self.kl, *_ = make_demo_accounts()
        make_demo_notebooks()
        ReactionType.objects.create(label="Acylation")

    def test_restore_journal_entry_clash_answers_with_error(self) -> None:
        from collection.models import Procedure

        entry = entry_of("AE-1/1")
        p1 = make_procedure(
            "OSDB-0031", withdrawn=True, journal_entry=entry)
        p2 = make_procedure(
            "OSDB-0032", withdrawn=True, journal_entry=entry)

        barrier = Barrier(2, timeout=5)
        orig_save = Procedure.save

        def wait_save(proc_self: Procedure, *args: Any, **kwargs: Any) -> None:
            barrier.wait()
            orig_save(proc_self, *args, **kwargs)

        def post(key: str) -> tuple[str, Any]:
            try:
                client = Client()
                client.force_login(self.kl)
                return key, client.post(
                    f"/procedures/{key}/restore/", {}, follow=True)
            finally:
                connections.close_all()

        with mock.patch.object(
                Procedure, "save", autospec=True, side_effect=wait_save):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(post, p1.key)
                second = pool.submit(post, p2.key)
                results = [first.result(timeout=10),
                           second.result(timeout=10)]

        p1.refresh_from_db()
        p2.refresh_from_db()
        withdrawn_states = sorted([p1.withdrawn, p2.withdrawn])
        self.assertEqual(withdrawn_states, [False, True])
        loser = p1 if p1.withdrawn else p2
        winner = p2 if p1.withdrawn else p1
        self.assertEqual(loser.history.count(), 1)
        self.assertEqual(winner.history.count(), 2)
        loser_resp = dict(results)[loser.key]
        self.assertIn(
            "Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.",
            page(loser_resp).text())
