"""Tests of sequence pages and forms (procedures: Sequence pages and
forms)."""

from typing import Any

from django.contrib.auth import get_user_model
from django.test import override_settings

from registry.models import Substance

from . import (Element, berlin, context_form, make_item, make_order,
               order_form_data, order_stages, order_url, page, ticking)
from .collection_support import (CollectionCase, make_entry,
                                 make_entry_substance, make_procedure,
                                 make_sequence, make_step, option_value,
                                 seed_base_collection)
from .registry_support import substance_url
from .order_support import history_text
from .test_inventory_dialogs import HTMX, errors_at
from .widget_support import widget, widget_grid


class SequencePageCase(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(ticking(berlin(2026, 11, 5, 11)))
        self.kl = get_user_model().objects.get(username="klehmann")
        seed_base_collection()
        self.client.force_login(self.kl)


class SequencePageTests(SequencePageCase):
    """Requirement: Sequence pages and forms (`/sequences/<ID>/`)."""

    def test_unknown_id_answers_404(self) -> None:
        self.assertEqual(
            self.client.get("/sequences/SEQ-9999/").status_code, 404)

    def test_sequence_page_shows_steps_links_and_history(self) -> None:
        """Requirement: Sequence pages and forms (heading, target link,
        steps with procedure link and entry number only for general,
        change history)."""
        self.client.logout()
        resp = self.client.get("/sequences/SEQ-0002/")
        self.assertEqual(resp.status_code, 200)
        root = page(resp)
        self.assertIn("SEQ-0002", root.find("h1").text())
        self.assertIn("1-(Biphenyl-4-yl)ethanol", root.find("h1").text())
        hrefs = [a.get("href") for a in root.find_all("a")]
        self.assertIn(
            substance_url(Substance.objects.get(
                name="1-(Biphenyl-4-yl)ethanol")),
            hrefs)
        self.assertIn("/procedures/OSDB-0004/", hrefs)
        self.assertIn("/procedures/OSDB-0009/", hrefs)
        text = root.text()
        self.assertNotIn("Nicht verwendbar", text)
        self.assertIn("4-Acetylbiphenyl", text)
        self.assertIn("Eintrag 1", text)
        self.assertNotIn("Angaben bearbeiten", text)
        self.assertNotIn("Schritte bearbeiten", text)

        # Signed in sees edit links and history
        self.client.force_login(self.kl)
        signed = page(self.client.get("/sequences/SEQ-0002/"))
        signed_hrefs = [a.get("href") for a in signed.find_all("a")]
        self.assertIn("/sequences/SEQ-0002/edit/", signed_hrefs)
        self.assertIn("/sequences/SEQ-0002/steps/", signed_hrefs)
        self.assertIn("/sequences/SEQ-0002/withdraw/", signed_hrefs)

    def test_unusable_sequence_shows_not_usable_with_reason(self) -> None:
        """Requirement: Sequence pages and forms (`Nicht verwendbar` /
        `Not usable` with the reason)."""
        empty = make_sequence("SEQ-0010", target="Acetylsalicylic acid",
                              title="Leer")
        root = page(self.client.get(f"/sequences/{empty.key}/"))
        self.assertIn("Nicht verwendbar", root.text())
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get(f"/sequences/{empty.key}/"))
        self.assertIn("Not usable", en_root.text())

    def assert_step_yields(self, root: Element, *expected: str) -> None:
        headers, rows = widget_grid(widget(root, "Stufen"))
        self.assertIn("Ausbeute", headers)
        self.assertEqual([row["Ausbeute"].text() for row in rows],
                         list(expected))

    def test_yields_and_orders_of_a_sequence(self) -> None:
        """Scenario: Yields and orders of a sequence."""
        from collection.models import Sequence
        sequence = Sequence.objects.get(key="SEQ-0001")
        revision = sequence.steps.get(position=2).entry.procedure.revisions.get()
        revision.checked_by = self.kl
        revision.checked_at = berlin(2026, 11, 5, 10)
        revision.save()
        older = make_order(self.kl, sequence.target, number="P-024",
                           sequence=sequence)
        newer = make_order(self.kl, sequence.target, number="P-025",
                           sequence=sequence, started=berlin(2026, 11, 5).date())
        make_order(self.kl, sequence.target, number="P-026")

        root = page(self.client.get("/sequences/SEQ-0001/"))
        self.assert_step_yields(root, "80 %", "75 %")
        _, rows = widget_grid(widget(root, "Stufen"))
        self.assertEqual(
            [[badge.text() for cell in row.values()
              for badge in cell.find_all(cls="badge")] for row in rows],
            [["Entwurf"], ["Geprüft"]])
        data = widget(root, "Synthesewegdaten").text()
        self.assertRegex(data, r"\b2\b")
        self.assertIn("60 % (80 % × 75 %)", data)

        orders = widget(root, "Aufträge")
        self.assertEqual(
            [(link.text(), link.get("href")) for link in orders.find_all("a")],
            [("P-025", order_url(newer)), ("P-024", order_url(older))])
        self.assertEqual(
            [badge.text() for badge in orders.find_all(cls="badge")],
            ["In Arbeit", "Geplant"])
        plan = root.find("a", href="/orders/new/?sequence=SEQ-0001&fixed=1")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.text(), "Synthese planen")

    def test_a_step_with_two_products_uses_the_intermediate_yield(self) -> None:
        """Scenario: A step with two products."""
        from collection.models import Sequence
        sequence = Sequence.objects.get(key="SEQ-0001")
        first = sequence.steps.get(position=1).entry
        second = sequence.steps.get(position=2).entry
        first.substances.filter(role="product").update(
            position=2, yield_percent=90)
        make_entry_substance(first, "Acetone", "product", 1)
        second.substances.filter(role="product").update(yield_percent=50)

        self.client.logout()
        root = page(self.client.get("/sequences/SEQ-0001/"))
        self.assert_step_yields(root, "90 %", "50 %")
        self.assertIn("45 % (90 % × 50 %)",
                      widget(root, "Synthesewegdaten").text())

    def test_a_step_without_yield(self) -> None:
        """Scenario: A step without yield."""
        from collection.models import Sequence
        sequence = Sequence.objects.get(key="SEQ-0001")
        first = sequence.steps.get(position=1).entry
        first.substances.filter(role="product").update(yield_percent=None)

        self.client.logout()
        root = page(self.client.get("/sequences/SEQ-0001/"))
        self.assert_step_yields(root, "–", "75 %")
        data = widget(root, "Synthesewegdaten")
        self.assertIn("–", [node.text() for node in data.walk()])
        self.assertIn("Keine", widget(root, "Aufträge").text())
        self.assertNotIn("Synthese planen",
                         [link.text() for link in root.find_all("a")])

    def test_zero_step_yield_counts_in_the_overall_yield(self) -> None:
        """A zero yield is a known value."""
        from collection.models import Sequence
        sequence = Sequence.objects.get(key="SEQ-0001")
        first = sequence.steps.get(position=1).entry
        first.substances.filter(role="product").update(yield_percent=0)

        root = page(self.client.get("/sequences/SEQ-0001/"))
        self.assert_step_yields(root, "0 %", "75 %")
        self.assertIn("0 % (0 % × 75 %)",
                      widget(root, "Synthesewegdaten").text())


class SequenceFormsTests(SequencePageCase):
    """Requirement: Sequence pages and forms (new, edit, steps, withdraw,
    restore)."""

    def test_a_new_sequence_with_steps(self) -> None:
        """Scenario: A new sequence with steps."""
        from collection.models import ScopeEntry, Sequence
        self.client.get("/sequences/new/", **HTMX)
        asa = str(Substance.objects.get(name="Acetylsalicylic acid").pk)
        created = self.client.post("/sequences/new/", {
            "title": "Aspirinweg",
            "target": asa,
        })
        self.assertRedirects(
            created, "/sequences/SEQ-0003/",
            fetch_redirect_response=False)
        seq = Sequence.objects.get(key="SEQ-0003")
        self.assertEqual(seq.steps.count(), 0)

        e1 = ScopeEntry.objects.get(procedure__key="OSDB-0001", position=1)
        e2 = ScopeEntry.objects.get(procedure__key="OSDB-0002", position=1)
        steps_url = "/sequences/SEQ-0003/steps/"
        steps_root = page(self.client.get(steps_url, **HTMX))
        done = self.client.post(steps_url, {
            "entry_0": option_value(steps_root, "entry_0", e1.pk),
            "entry_1": "",
            "entry_2": option_value(steps_root, "entry_0", e2.pk),
        })
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            [(s.position, s.entry_id) for s in seq.steps.order_by("position")],
            [(1, e1.pk), (2, e2.pk)])
        seq_page = page(self.client.get("/sequences/SEQ-0003/"))
        text = seq_page.text()
        self.assertLess(text.index("OSDB-0001"), text.index("OSDB-0002"))
        self.assertIn("OSDB-0001", history_text(seq_page))

    def test_a_new_sequence_is_not_usable_yet(self) -> None:
        """Scenario: A new sequence is not usable yet."""
        from collection.models import ScopeEntry
        from .inventory_support import TODAY
        from .planning_support import PLAN
        from inventory.bookings import enter_consumption
        from .planning_support import WINDOW
        item = make_item(self.kl, "CH-0010", quantity=1)
        for year, quarter in WINDOW:
            enter_consumption(self.kl, item, year=year, quarter=quarter,
                              count=9)
        # Create a sequence targeting Acetylsalicylic acid without steps
        self.client.get("/sequences/new/")
        self.client.post("/sequences/new/", {
            "title": "Neuer Weg",
            "target": str(
                Substance.objects.get(name="Acetylsalicylic acid").pk),
        })
        plan_text = page(self.client.get(PLAN + "?all=1")).text()
        self.assertNotIn("SEQ-0003", plan_text)
        order_select = page(self.client.get("/orders/new/")).find(
            "select", name="sequence")
        self.assertNotIn(
            "SEQ-0003",
            {o.get("value") for o in order_select.find_all("option")})

        # Save its steps -> now proposed and offered
        e1 = ScopeEntry.objects.get(procedure__key="OSDB-0001", position=1)
        e2 = ScopeEntry.objects.get(procedure__key="OSDB-0002", position=1)
        steps_url = "/sequences/SEQ-0003/steps/"
        steps_resp = self.client.get(steps_url)
        steps_root = page(steps_resp) if steps_resp.status_code == 200 else None
        self.client.post(steps_url, {
            "entry_0": option_value(steps_root, "entry_0", e1.pk),
            "entry_1": option_value(steps_root, "entry_0", e2.pk),
        })
        plan_text_after = page(self.client.get(PLAN + "?all=1")).text()
        self.assertIn("SEQ-0003", plan_text_after)
        order_select_after = page(self.client.get("/orders/new/")).find(
            "select", name="sequence")
        self.assertIn(
            "SEQ-0003",
            {o.get("value") for o in order_select_after.find_all("option")})

    def test_a_broken_chain_and_wrong_target(self) -> None:
        """Scenario: A broken chain (and last step not making target)."""
        from collection.models import ScopeEntry, Sequence
        e4 = ScopeEntry.objects.get(procedure__key="OSDB-0004", position=1)
        e2 = ScopeEntry.objects.get(procedure__key="OSDB-0002", position=1)
        e1 = ScopeEntry.objects.get(procedure__key="OSDB-0001", position=1)
        seq = Sequence.objects.get(key="SEQ-0001")
        before = [(s.position, s.entry_id)
                  for s in seq.steps.order_by("position")]

        url = "/sequences/SEQ-0001/steps/"
        steps_resp = self.client.get(url)
        steps_root = page(steps_resp) if steps_resp.status_code == 200 else None
        broken = self.client.post(url, {
            "entry_0": option_value(steps_root, "entry_0", e4.pk),
            "entry_1": option_value(steps_root, "entry_0", e2.pk),
        })
        self.assertEqual(broken.status_code, 200)
        self.assertTrue(errors_at(page(broken), "entry_1"))
        self.assertEqual(
            [(s.position, s.entry_id) for s in seq.steps.order_by("position")],
            before)

        wrong = self.client.post(url, {
            "entry_0": option_value(steps_root, "entry_0", e1.pk),
        })
        self.assertEqual(wrong.status_code, 200)
        self.assertTrue(errors_at(page(wrong), "entry_0"))
        self.assertIn("Der letzte Schritt stellt das Ziel nicht her.",
                      page(wrong).text())

    def test_step_choices_format_and_withdrawn_filtering(self) -> None:
        """Requirement: Sequence pages and forms (step choices offer
        non-withdrawn entries of non-withdrawn procedures, plus the entry
        the step names, labelled `<ID> <title>` and ` · Eintrag <n>`)."""
        from collection.models import Procedure
        Procedure.objects.filter(key="OSDB-0006").update(withdrawn=True)
        root = page(self.client.get("/sequences/SEQ-0002/steps/"))
        select = root.find("select", name="entry_0")
        self.assertIsNotNone(select)
        labels = [o.text() for o in select.find_all("option") if o.get("value")]
        self.assertTrue(any(
            "OSDB-0009 Sekundäre Benzylalkohole" in lbl and " · Eintrag 1" in lbl
            for lbl in labels), labels)
        self.assertFalse(any("OSDB-0006" in lbl for lbl in labels), labels)

    def test_edit_details_refuses_target_not_made_by_last_step(self) -> None:
        """Requirement: Sequence pages and forms (`Angaben bearbeiten`
        refuses target the last step does not make)."""
        url = "/sequences/SEQ-0001/edit/"
        root = page(self.client.get(url))
        bad = self.client.post(url, {
            "title": "Falsch",
            "target": str(Substance.objects.get(name="(E)-Cinnamic acid").pk),
        })
        self.assertEqual(bad.status_code, 200)
        self.assertTrue(errors_at(page(bad), "target"))
        self.assertIn("Der letzte Schritt stellt das Ziel nicht her.",
                      page(bad).text())

        ok = self.client.post(url, {
            "title": "Neuer Titel",
            "target": str(
                Substance.objects.get(name="Acetylsalicylic acid").pk),
        })
        self.assertEqual(ok.status_code, 302)
        from collection.models import Sequence
        self.assertEqual(
            Sequence.objects.get(key="SEQ-0001").title, "Neuer Titel")

    def test_orders_keep_their_steps(self) -> None:
        """Scenario: Orders keep their steps."""
        from collection.models import ScopeEntry, Sequence
        from tasks.models import Order
        self.client.post("/orders/new/", order_form_data(
            substance=str(Substance.objects.get(
                name="Acetylsalicylic acid").pk),
            sequence="SEQ-0001"))
        order = Order.objects.get()
        before = order_stages(order)

        extra_proc = make_procedure("OSDB-0050", title="Vorschritt")
        extra_entry = make_entry(
            extra_proc, "acetone >> methyl salicylate", 1)
        make_entry_substance(extra_entry, "Acetone", "substrate", 1)
        make_entry_substance(extra_entry, "Methyl salicylate", "product", 1,
                             yield_percent=70)
        e1 = ScopeEntry.objects.get(procedure__key="OSDB-0001", position=1)
        e2 = ScopeEntry.objects.get(procedure__key="OSDB-0002", position=1)

        steps_url = "/sequences/SEQ-0001/steps/"
        steps_resp = self.client.get(steps_url)
        steps_root = page(steps_resp) if steps_resp.status_code == 200 else None
        done = self.client.post(steps_url, {
            "entry_0": option_value(steps_root, "entry_0", extra_entry.pk),
            "entry_1": option_value(steps_root, "entry_0", e1.pk),
            "entry_2": option_value(steps_root, "entry_0", e2.pk),
        })
        self.assertEqual(done.status_code, 302)
        sequence = Sequence.objects.get(key="SEQ-0001")
        self.assertEqual(
            list(sequence.steps.order_by("position")
                 .values_list("position", "entry_id")),
            [(1, extra_entry.pk), (2, e1.pk), (3, e2.pk)])
        self.assertEqual(order_stages(Order.objects.get(pk=order.pk)), before)

    def test_withdraw_and_restore_sequence(self) -> None:
        """Requirement: Sequence pages and forms (`Zurückziehen` and
        `Wiederherstellen`)."""
        from collection.models import Sequence
        confirm = self.client.get("/sequences/SEQ-0001/withdraw/", **HTMX)
        self.assertEqual(confirm.status_code, 200)
        self.assertIsNotNone(page(confirm).find("form"))

        done = self.client.post("/sequences/SEQ-0001/withdraw/", {})
        self.assertRedirects(
            done, "/sequences/SEQ-0001/", fetch_redirect_response=False)
        self.assertTrue(Sequence.objects.get(key="SEQ-0001").withdrawn)

        w_page = page(self.client.get("/sequences/SEQ-0001/"))
        self.assertIn("Zurückgezogen", w_page.text())
        self.assertIn("Wiederherstellen", w_page.text())
        self.assertNotIn("Angaben bearbeiten", w_page.text())
        self.assertNotIn("Schritte bearbeiten", w_page.text())

        for url, payload in (
                ("/sequences/SEQ-0001/edit/",
                 {"title": "X",
                  "target": str(
                      Substance.objects.get(name="Acetylsalicylic acid").pk)}),
                ("/sequences/SEQ-0001/steps/", {"entry_0": ""}),
        ):
            self.assertNotEqual(self.client.post(url, payload).status_code, 302)

        restored = self.client.post("/sequences/SEQ-0001/restore/", {})
        self.assertRedirects(
            restored, "/sequences/SEQ-0001/",
            fetch_redirect_response=False)
        self.assertFalse(Sequence.objects.get(key="SEQ-0001").withdrawn)
