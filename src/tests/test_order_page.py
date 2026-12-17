"""Tests of the order page (task-tracker: Order page, Change history)."""

import re
from datetime import date
from urllib.parse import quote

from django.test import override_settings

from inventory.bookings import reverse_withdrawal
from inventory.forms import vessel_label
from tasks.models import Order

from . import (NOT_IN_COLLECTION, Element, add_run, add_task, berlin, done_run,
               frozen, make_article, make_batch, make_order, make_vessel,
               make_place, make_withdrawal, order_form_data, order_url, page,
               past, run_of,
               runs_of, stage_items, substance_for)
from .collection_support import change_entry, withdraw
from .inventory_support import batch_url, has_amount, vessel_url
from .journal_support import entry_of
from .main_lists_support import marked, must_pane
from .registry_support import substance_url
from .order_support import (OrderCase, add_free_stages, history_text,
                            make_product_batch, stage_remove_url, stages_of)
from .planning_support import PlanningCase
from .widget_support import kv_rows

WITHDRAWN = {"de": "zurückgezogen", "en": "withdrawn"}


def run_item(root: Element, run) -> Element:
    """Return the order page's jump target for the run."""
    found = root.find(id=f"task-{run.pk}")
    assert found is not None, "the run has no jump target"
    return found


class PageCase(OrderCase):

    def setUp(self) -> None:
        super().setUp()
        self.client.logout()

    def show(self, order: Order):
        response = self.client.get(order_url(order))
        self.assertEqual(response.status_code, 200)
        return page(response)


class PlanningTileTests(PlanningCase):

    def planning_tile(self, order: Order) -> Element:
        root = self.get(order_url(order))
        tile = root.find(cls="order-summary__planning")
        self.assertIsNotNone(tile, "the order has no planning tile")
        return tile

    def test_the_product_forecast_shows_how_slack_was_calculated(self) -> None:
        self.planned_item("NV-1", quantity=10)
        order = make_order(self.kl, substance="NV-1")
        tile = self.planning_tile(order)
        links = [(a.text(), a.get("href")) for a in tile.find_all("a")]
        self.assertEqual(links, [("NV-1", "/planning/?selected=NV-1")])
        text = tile.text()
        for expected in (r"\bPlanung\b", r"11 Tage\s+Spielraum",
                         r"Reichweite 60\s*\(?grob\)? − Puffer 28 − "
                         r"Synthese 21 Tage",
                         r"Start bis 15\.11\.2026", r"Auftrag 11 Tage"):
            with self.subTest(expected=expected):
                self.assertRegex(text, expected)

    def test_the_article_link_widens_the_list_to_select_its_article(
            self) -> None:
        self.planned_item("NV-1", quantity=5)
        number = "XY 1&2+3#4/5"
        item = self.planned_item(number, quantity=25)
        order = make_order(self.kl, substance=item.article.substance)
        tile = self.planning_tile(order)
        links = [(a.text(), a.get("href")) for a in tile.find_all("a")]
        self.assertEqual(links, [
            (number, "/planning/?all=1&selected=" + quote(number, safe=""))])
        listing = self.get(links[0][1])
        self.assertEqual(marked(listing), [number])
        self.assertEqual(must_pane(listing).get("data-item"), number)

    def test_the_order_slack_marks_a_late_order(self) -> None:
        self.planned_item("NV-5", quantity=5)
        order = make_order(self.kl, substance="NV-5")
        text = self.planning_tile(order).text()
        self.assertRegex(text, r"Auftrag [-−]25 Tage\s+verspätet")

    def test_the_english_tile(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.planned_item("NV-1", quantity=10)
        order = make_order(self.kl, substance="NV-1")
        text = self.planning_tile(order).text()
        for expected in (r"Runway 60\s*\(?rough\)? − buffer 28 − "
                         r"synthesis 21 days",
                         r"Start by 2026-11-15", r"Order 11 days"):
            with self.subTest(expected=expected):
                self.assertRegex(text, expected)

    def test_an_ended_order_has_no_slack_of_its_own(self) -> None:
        self.planned_item("NV-1", quantity=10)
        order = make_order(self.kl, substance="NV-1",
                           started=date(2026, 9, 1), ended=date(2026, 9, 20))
        text = self.planning_tile(order).text()
        self.assertRegex(text, r"Reichweite 60")
        self.assertNotIn("Auftrag", text)


class DetailTests(PageCase):

    def test_unknown_number_answers_404(self) -> None:
        self.assertEqual(self.client.get("/orders/P-999/").status_code,
                         404)
        self.client.force_login(self.kl)
        self.assertEqual(
            self.client.get("/orders/P-999/edit/").status_code, 404)
        self.assertEqual(
            self.client.post("/orders/P-999/start/").status_code, 404)

    def test_the_page_shows_the_record(self) -> None:
        order = make_order(
            self.kl, substance="Probe", priority="high", assignee=self.ae,
            started=past(3, 11), stages=5, done=2,
            note="Zeile eins\nZeile zwei")
        add_task(order, "report", status="done")
        batch = make_product_batch(order, number="B-17")
        root = self.show(order)
        self.assertIn(batch_url(batch), [a.get("href")
                                         for a in root.find_all("a")])
        heading = root.find("h1").text()
        self.assertIn(order.number, heading)
        self.assertIn("Probe", heading)
        text = root.text()
        for expected in ("In Arbeit", "hoch", "03.11.2025", "B-17",
                         "Zeile eins", "Zeile zwei"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertTrue("Anna Eisele" in text or "AE" in text)
        self.assertTrue("Klara Lehmann" in text or "KL" in text)
        self.assertIsNotNone(root.find("progress"))
        self.assertNotIn("Verworfen", text)

    def test_the_substance_links_to_its_page(self) -> None:
        order = make_order(self.kl, substance="CH-0012")
        root = self.show(order)
        self.assertIn("(E)-Zimtsäure", root.find("h1").text())
        self.assertIn(f"/registry/substances/{order.substance_id}/",
                      [a.get("href") for a in root.find_all("a")])
        self.assertFalse([a for a in root.find_all("a")
                          if a.get("href", "").startswith("/compounds/")])

    def test_an_article_without_items_matches(self) -> None:
        found = substance_for("CH-0099")
        make_article(found, "CH-0099")
        order = make_order(self.kl, substance=found)
        root = self.show(order)
        tile = root.find(cls="order-summary__planning")
        links = [(a.text(), a.get("href")) for a in tile.find_all("a")]
        self.assertEqual(links, [
            ("CH-0099", f"/inventory/articles/{found.pk}/")])
        text = root.text()
        self.assertIn("CH-0099", text)
        self.assertIn("Kein Verbrauch, keine Prognose.", text)

    def test_no_substance_is_marked_as_missing_from_the_collection(
            self) -> None:
        """Every substance is in the registry."""
        for language in ("de", "en"):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            order = make_order(self.kl, substance="Probe")
            text = self.show(order).text()
            self.assertNotIn(NOT_IN_COLLECTION[language], text)
            self.assertNotIn(WITHDRAWN[language], text)

    def test_follow_up_is_shown(self) -> None:
        order = make_order(self.kl, started=past(1), ended=past(2))
        add_task(order, "report", status="done")
        add_task(order, "qc", status="open")
        badges = self.show(order).find_all(cls="badge")
        badge_texts = " ".join(b.text() for b in badges)
        self.assertIn("Abgeschlossen", badge_texts)
        self.assertIn("Nacharbeit", badge_texts)
        done = make_order(self.kl, started=past(1), ended=past(2))
        add_task(done, "report", status="done")
        add_task(done, "qc", status="done")
        done_badges = " ".join(b.text() for b in self.show(done).find_all(
            cls="badge"))
        self.assertNotIn("Nacharbeit", done_badges)

    def test_cancelled_state_is_shown(self) -> None:
        order = make_order(self.kl, started=past(1), ended=past(2),
                           cancelled=True)
        text = self.show(order).text()
        self.assertIn("Verworfen", text)
        self.assertNotIn("Nacharbeit", text)

    def test_planned_state_is_shown(self) -> None:
        self.assertIn("Geplant", self.show(make_order(self.kl)).text())

    def test_the_edit_link_is_for_signed_in_users(self) -> None:
        order = make_order(self.kl)
        path = order_url(order, "edit")
        self.assertIsNone(self.show(order).find("a", href=path))
        self.client.force_login(self.kl)
        links = self.show(order).find_all("a", href=path)
        self.assertEqual([a.text() for a in links], ["Bearbeiten"])

    def test_english_page(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        order = make_order(self.kl, substance="Probe", priority="high",
                           started=past(3, 11))
        text = self.show(order).text()
        self.assertIn("Running", text)
        self.assertIn("2025-11-03", text)
        self.assertIn("high", text)
        self.client.force_login(self.kl)
        self.assertEqual(
            [a.text() for a in self.show(order).find_all(
                "a", href=order_url(order, "edit"))], ["Edit"])

    def test_header_has_no_start_without_stages_and_no_fail(self) -> None:
        self.client.force_login(self.kl)
        planned = make_order(self.kl)
        planned_root = self.show(planned)
        self.assertIsNone(
            planned_root.find("form", action=order_url(planned, "start")))
        running = make_order(self.kl, started=past(1), stages=1)
        running_root = self.show(running)
        self.assertIsNone(
            running_root.find("form", action=order_url(running, "fail")))
        self.assertIsNone(
            running_root.find("a", href=order_url(running, "fail/confirm")))


def sequence_links(root) -> list[str]:
    return [a.get("href") for a in root.find_all("a")
            if re.match(r"/sequences/[^/]+/\Z", a.get("href", ""))]


class SequenceTests(PageCase):
    """The sequence and the stages the page lists (task-tracker: Order
    page)."""

    def follow(self, sequence: str, **fields: str) -> Order:
        """An order of ``sequence``, saved through the form."""
        self.client.force_login(self.kl)
        started = fields.pop("started", "")
        self.create(sequence=sequence, **fields)
        order = self.only_order()
        if started:
            order.started = date.fromisoformat(started)
            order.save(update_fields=["started"])
        self.client.logout()
        return order

    def stages(self, order: Order) -> list:
        return stage_items(self.show(order))

    def test_order_with_a_sequence(self) -> None:
        """Scenario: Order with a sequence."""
        order = self.follow("SEQ-0002")
        order.stages.filter(position=1).update(
            status="done", done_on=date(2026, 11, 3))
        root = self.show(order)
        self.assertIsNone(root.find("a", href=order_url(order, "edit")))
        self.assertEqual(sequence_links(root), ["/sequences/SEQ-0002/"])
        first, second = self.stages(order)
        self.assertIn("OSDB-0004", first.text())
        self.assertIn("erledigt am 03.11.2026", first.text())
        self.assertNotIn("Eintrag", first.text())
        self.assertIn("OSDB-0009", second.text())
        self.assertIn("Eintrag 1", second.text())
        self.assertNotIn("erledigt", second.text())
        self.assertEqual(
            [(a.text(), a.get("href")) for a in first.find_all("a")],
            [("OSDB-0004", "/procedures/OSDB-0004/")])
        self.assertEqual(
            [(a.text(), a.get("href")) for a in second.find_all("a")],
            [("OSDB-0009", "/procedures/OSDB-0009/")])

    def test_the_sequence_links_to_its_page(self) -> None:
        """Requirement: Order page (the sequence's ID links to its
        page)."""
        order = self.follow("SEQ-0001")
        root = self.show(order)
        self.assertIn("SEQ-0001", root.text())
        self.assertEqual(sequence_links(root), ["/sequences/SEQ-0001/"])

    def test_an_order_without_a_sequence_shows_none(self) -> None:
        root = self.show(make_order(self.kl))
        self.assertEqual(sequence_links(root), [])
        self.assertIsNone(root.find("ol"))
        self.assertIn("Dieser Auftrag hat noch keine Stufen.", root.text())
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.assertIn("This order has no stages yet.",
                          self.show(self.only_order()).text())

    def test_entry_numbers_only_for_general_procedures(self) -> None:
        """Requirement: Order page (`Eintrag <n>` appears only for an
        entry of a general procedure)."""
        from collection.models import ScopeEntry
        from tasks.models import Stage
        order = make_order(self.kl)
        for position, (procedure, number) in enumerate(
                (("OSDB-0009", 2), ("OSDB-0009", 3), ("OSDB-0002", 1)),
                start=1):
            Stage.objects.create(
                order=order, position=position,
                entry=ScopeEntry.objects.get(procedure__key=procedure,
                                             position=number))
        first, second, third = self.stages(order)
        self.assertIn("Eintrag 2", first.text())
        self.assertIn("Eintrag 3", second.text())
        self.assertIn("OSDB-0002", third.text())
        self.assertNotIn("Eintrag", third.text())
        self.assertEqual(
            [[a.get("href") for a in item.find_all("a")]
             for item in (first, second, third)],
            [["/procedures/OSDB-0009/"],
             ["/procedures/OSDB-0009/"],
             ["/procedures/OSDB-0002/"]])

    def test_a_stage_without_an_entry_shows_its_position(self) -> None:
        """Requirement: Order page (a stage without an entry as `Stufe
        <n>`, followed by ` · <name>` when it has a name)."""
        from tasks.models import Stage
        order = make_order(self.kl, stages=3, done=1)
        Stage.objects.filter(order=order, position=2).update(
            name="Umkristallisation")
        first, second, third = self.stages(order)
        self.assertIn("Stufe 1", first.text())
        self.assertIn("erledigt am 02.03.2025", first.text())
        self.assertIn("Stufe 2 · Umkristallisation", second.text())
        self.assertIn("Stufe 3", third.text())
        self.assertNotIn("erledigt", second.text() + third.text())
        for item in (first, second, third):
            self.assertEqual(item.find_all("a"), [])

    def test_the_stages_in_english(self) -> None:
        """Requirement: Order page (`Stage <n>`, `Entry <n>`, `done on
        <date>`)."""
        order = self.follow("SEQ-0002")
        order.stages.update(
            status="done", done_on=date(2026, 11, 3))
        plain = make_order(self.kl, stages=2, done=1)
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            first, second = self.stages(order)
            one, two = self.stages(plain)
        self.assertIn("OSDB-0004", first.text())
        self.assertIn("OSDB-0009", second.text())
        self.assertIn("Entry 1", second.text())
        self.assertIn("done on 2026-11-03", second.text())
        self.assertIn("Stage 1", one.text())
        self.assertIn("done on 2025-03-02", one.text())
        self.assertIn("Stage 2", two.text())

    def test_a_withdrawn_sequence_links_with_mark(self) -> None:
        """Requirement: Order page (a withdrawn sequence links with the
        mark `zurückgezogen`)."""
        order = self.follow("SEQ-0001")
        withdraw("SEQ-0001")
        root = self.show(order)
        self.assertIn("SEQ-0001", root.text())
        self.assertIn(WITHDRAWN["de"], root.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], root.text())
        self.assertEqual(sequence_links(root), ["/sequences/SEQ-0001/"])
        self.assertEqual(len(self.stages(order)), 2)
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = self.show(order)
        self.assertIn(WITHDRAWN["en"], en_root.text())
        self.assertNotIn(NOT_IN_COLLECTION["en"], en_root.text())

    def test_a_sequence_in_the_collection_is_not_marked(self) -> None:
        order = self.follow("SEQ-0001")
        text = self.show(order).text()
        self.assertNotIn(WITHDRAWN["de"], text)
        self.assertNotIn(NOT_IN_COLLECTION["de"], text)

    def test_a_withdrawn_procedure_links_with_mark(self) -> None:
        """Requirement: Order page (a withdrawn procedure links with the
        mark `zurückgezogen`)."""
        from collection.models import ScopeEntry
        from tasks.models import Stage
        order = make_order(self.kl)
        for position, key in enumerate(("OSDB-0006", "OSDB-0008"),
                                       start=1):
            Stage.objects.create(
                order=order, position=position,
                entry=ScopeEntry.objects.get(procedure__key=key))
        withdraw("OSDB-0006")
        gone, kept = self.stages(order)
        self.assertIn("OSDB-0006", gone.text())
        self.assertIn(WITHDRAWN["de"], gone.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], gone.text())
        self.assertEqual(
            [a.get("href") for a in gone.find_all("a")],
            ["/procedures/OSDB-0006/"])
        self.assertEqual(
            [a.get("href") for a in kept.find_all("a")],
            ["/procedures/OSDB-0008/"])
        self.assertNotIn(WITHDRAWN["de"], kept.text())

    def test_a_withdrawn_entry(self) -> None:
        """Scenario: A withdrawn entry."""
        from collection.models import ScopeEntry

        order = self.follow("SEQ-0002")
        last = ScopeEntry.objects.filter(procedure__key="OSDB-0009").latest(
            "position")
        replacement = change_entry("OSDB-0009")
        replacement.refresh_from_db()
        self.assertEqual(replacement.position, last.position + 1)
        first, second = self.stages(order)
        self.assertIn("OSDB-0009", second.text())
        self.assertIn("4-Acetylbiphenyl >> 1-(Biphenyl-4-yl)ethanol",
                      second.text())
        self.assertIn(WITHDRAWN["de"], second.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], second.text())
        self.assertNotIn("Eintrag 1", second.text())
        self.assertEqual(
            [a.get("href") for a in second.find_all("a")],
            ["/procedures/OSDB-0009/"])
        self.assertIn("OSDB-0004", first.text())
        self.assertNotIn(WITHDRAWN["de"], first.text())
        self.assertEqual(
            [a.get("href") for a in first.find_all("a")],
            ["/procedures/OSDB-0004/"])

    def test_a_withdrawn_entry_of_a_specific_procedure(self) -> None:
        """Requirement: Order page (a stage whose entry is withdrawn,
        shown by its procedure's ID and the entry's signature)."""
        order = self.follow("SEQ-0002")
        change_entry("OSDB-0004")
        first, second = self.stages(order)
        self.assertIn("OSDB-0004", first.text())
        self.assertIn("4′-Bromoacetophenone + Phenylboronic acid >> "
                      "4-Acetylbiphenyl", first.text())
        self.assertIn(WITHDRAWN["de"], first.text())
        self.assertNotIn(NOT_IN_COLLECTION["de"], first.text())
        self.assertEqual(
            [a.get("href") for a in first.find_all("a")],
            ["/procedures/OSDB-0004/"])
        self.assertNotIn(WITHDRAWN["de"], second.text())

    def test_a_withdrawn_entry_in_english(self) -> None:
        order = self.follow("SEQ-0002")
        change_entry("OSDB-0009")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            second = self.stages(order)[1]
        self.assertIn(WITHDRAWN["en"], second.text())
        self.assertNotIn(NOT_IN_COLLECTION["en"], second.text())
        self.assertNotIn("Entry 1", second.text())
        self.assertEqual(
            [a.get("href") for a in second.find_all("a")],
            ["/procedures/OSDB-0009/"])

    def test_the_stages_come_from_the_order_not_the_collection(self) -> None:
        """Requirement: Order record (the stages keep their entries)."""
        order = self.follow("SEQ-0001")
        change_entry("OSDB-0002")
        items = self.stages(order)
        self.assertEqual([i.text().split()[0] for i in items],
                         ["OSDB-0001", "OSDB-0002"])

    def test_the_progress_counts_the_stages_done(self) -> None:
        """Requirement: Order page (progress)."""
        order = self.follow("SEQ-0001", started="2025-03-01")
        order.stages.filter(position=1).update(
            status="done", done_on=past(2))
        root = self.show(order)
        self.assertIn("50 %", root.find("aside").text())


class HistoryTests(PageCase):

    def change_priority(self, creator, changer) -> Order:
        self.client.force_login(creator)
        aspirin = substance_for("Aspirin")
        self.client.post("/orders/new/", order_form_data(
            substance=str(aspirin.pk), priority="medium"))
        order = Order.objects.get()
        self.client.force_login(changer)
        done = self.change(order, priority="high")
        self.assertEqual(done.status_code, 302)
        self.client.logout()
        return order

    def test_history_of_a_change(self) -> None:
        """Scenario: History of a change."""
        order = self.change_priority(self.kl, self.kl)
        self.assertEqual(order.history.count(), 2)
        newest = order.history.first()
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(newest.priority, "high")
        text = self.show(order).text()
        for expected in ("Priorität", "mittel", "hoch", "KL", "Angelegt"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    def test_newest_entry_comes_first(self) -> None:
        order = self.change_priority(self.kl, self.kl)
        text = self.show(order).text()
        self.assertLess(text.find("mittel"), text.rfind("Angelegt"))

    def test_the_entry_names_the_user_who_changed_it(self) -> None:
        order = self.change_priority(self.kl, self.ae)
        self.assertEqual(order.history.first().history_user, self.ae)
        self.assertEqual(order.history.last().history_user, self.kl)
        self.assertIn("AE", self.show(order).text())

    def test_an_order_never_changed_shows_its_creation(self) -> None:
        self.assertIn("Angelegt", self.show(make_order(self.kl)).text())

    def test_english_history(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        order = self.change_priority(self.kl, self.kl)
        text = self.show(order).text()
        for expected in ("Priority", "medium", "high", "Created"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)


class StageHistoryTests(PageCase):
    """The change history lists the order's changes and its stages'
    (task-tracker: Order page)."""

    def make(self, stages: str = "2") -> Order:
        self.client.force_login(self.kl)
        with frozen(berlin(2026, 11, 1)):
            order = make_order(self.kl, started=date(2026, 11, 1))
            add_free_stages(self.client, order, int(stages))
        return self.only_order()

    def test_a_stages_change_is_headed_with_its_position(self) -> None:
        """Requirement: Order page (a stage's change is headed `Stufe
        <n>`)."""
        order = self.make()
        first = stages_of(order)[0]
        done_run(first)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(f"/orders/{order.number}/stages/{first.pk}/done/")
        self.client.logout()
        text = history_text(self.show(order))
        newest = text[text.index("02.11.2026"):text.index("01.11.2026")]
        self.assertIn("Stufe 1", newest)

    def test_the_history_runs_from_the_newest_change(self) -> None:
        """Requirement: Order page (newest first, the order's changes and
        its stages' together)."""
        order = self.make()
        first, second = stages_of(order)
        done_run(first)
        done_run(second)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(f"/orders/{order.number}/stages/{first.pk}/done/")
        with frozen(berlin(2026, 11, 3)):
            self.change(self.only_order(), priority="high")
        with frozen(berlin(2026, 11, 4)):
            self.client.post(
                f"/orders/{order.number}/stages/{second.pk}/done/")
        self.client.logout()
        text = history_text(self.show(order))
        positions = [text.index(day) for day in
                     ("04.11.2026", "03.11.2026", "02.11.2026",
                      "01.11.2026")]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Stufe 2", text[:text.index("03.11.2026")])
        self.assertIn("Priorität", text[text.index("03.11.2026"):
                                         text.index("02.11.2026")])

    def test_a_removed_stage(self) -> None:
        """Requirement: Order page (a removed stage's `Stufe <n>
        entfernt`)."""
        order = self.make("3")
        with frozen(berlin(2026, 11, 2)):
            self.client.post(stage_remove_url(stages_of(order)[2]))
        self.client.logout()
        text = history_text(self.show(order))
        newest = text[text.index("02.11.2026"):text.index("01.11.2026")]
        self.assertIn("Stufe 3 entfernt", newest)
        self.assertNotIn("Stufe 2 entfernt", text)

    def test_the_headings_in_english(self) -> None:
        """Requirement: Order page (`Stage <n>`, `Stage <n> removed`)."""
        order = self.make("3")
        first = stages_of(order)[0]
        done_run(first)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(stage_remove_url(stages_of(order)[2]))
            self.client.post(f"/orders/{order.number}/stages/{first.pk}/done/")
        self.client.logout()
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        text = history_text(self.show(order))
        self.assertIn("Stage 3 removed", text)
        self.assertIn("Stage 1", text)

    def test_the_stages_of_a_sequence_are_in_the_history(self) -> None:
        """Requirement: Order record (orders and their stages keep a change
        history)."""
        self.client.force_login(self.kl)
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        self.client.logout()
        text = history_text(self.show(order))
        self.assertIn("Angelegt", text)
        self.assertIn("Stufe 1", text)
        self.assertIn("Stufe 2", text)


def vessel_href(vessel, action: str = "", run=None) -> str:
    path = vessel_url(vessel, action)
    return f"{path}?run={run.pk}" if run else path


def hrefs(item: Element) -> list[str]:
    return [a.get("href") for a in item.find_all("a")]


class FailedPageTests(PageCase):

    def test_a_failed_order_shows_its_state_and_no_follow_up(self) -> None:
        """Requirement: Order record (the state `failed`; a failed order
        needs no follow-up)."""
        order = make_order(self.kl, started=past(1), ended=past(2),
                           failed=True)
        text = self.show(order).text()
        self.assertIn("Fehlgeschlagen", text)
        self.assertNotIn("Nacharbeit", text)
        self.assertNotIn("Abgeschlossen", text)

    def test_the_state_in_english(self) -> None:
        order = make_order(self.kl, started=past(1), ended=past(2),
                           failed=True)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        text = self.show(order).text()
        self.assertIn("Failed", text)
        self.assertNotIn("Follow-up", text)

    def test_a_failed_order_offers_no_record(self) -> None:
        order = make_order(self.kl, started=past(1), ended=past(2),
                           failed=True, stages=1)
        self.client.force_login(self.kl)
        text = self.show(order).text()
        for gone in ("Charge erfassen", "Als Bulk erfassen",
                     "Los erfassen"):
            self.assertNotIn(gone, text)


class OrderWorkbenchTests(PageCase):

    STEPS = ("1. Laborjournal", "2. Entnahmen", "3. Aufgaben",
             "4. Charge erfassen")
    CONDITIONS = ("Laborjournal", "Mind. 1 Charge", "Ansatz erledigt")

    def marked_labels(self, root: Element,
                      labels: tuple[str, ...]) -> list[str]:
        """Find the text grouped with each label, regardless of tag."""
        for label in labels:
            self.assertIn(label, root.text())
        group = root
        while (child := next(
                (node for node in group.children
                 if isinstance(node, Element)
                 and all(label in node.text() for label in labels)),
                None)) is not None:
            group = child

        lines = []
        for label in labels:
            node = next((node for node in group.children
                         if isinstance(node, Element)
                         and label in node.text()), None)
            self.assertIsNotNone(node, f"No separate status for {label}")
            lines.append(node.text())
        return lines

    def assert_run_steps(self, order: Order, run, done: tuple[bool, ...],
                         next_step: str | None) -> None:
        run_panel = run_item(self.show(order), run)
        lines = self.marked_labels(run_panel, self.STEPS)
        text = run_panel.text()
        positions = [text.index(label) for label in self.STEPS]
        self.assertEqual(positions, sorted(positions))
        for label, line, finished in zip(self.STEPS, lines, done, strict=True):
            with self.subTest(step=label):
                self.assertEqual("✓" in line, finished, line)
                self.assertEqual(
                    "Als Nächstes" in line, label == next_step, line)
        self.assertEqual(text.count("Als Nächstes"),
                         int(next_step is not None))

    def test_the_steps_of_a_run(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        stage = stages_of(order)[0]
        run = run_of(stage, journal_entry="AE-1/9", status="in_progress")
        vessel = make_vessel(self.kl, substance=order.substance, amount="5")
        make_withdrawal(self.kl, vessel, run, "1")
        analytics = add_task(order, "analytics", parent=run)

        with self.subTest(work="journal and withdrawal"):
            self.assert_run_steps(order, run, (True, True, False, False),
                                  "4. Charge erfassen")

        make_batch(self.kl, substance=order.substance, run=run)
        with self.subTest(work="batch recorded"):
            self.assert_run_steps(order, run, (True, True, False, True),
                                  "3. Aufgaben")

        analytics.status, analytics.done_on = "done", past(2)
        analytics.save()
        with self.subTest(work="analytics done"):
            self.assert_run_steps(order, run, (True, True, True, True), None)

        run_of(stage, status="done")
        with self.subTest(work="run done"):
            self.assert_run_steps(order, run, (True, True, True, True), None)

    def test_a_run_without_a_journal_entry(self) -> None:
        order = make_order(self.kl, "Aspirin", stages=1)
        run = run_of(stages_of(order)[0])
        self.assert_run_steps(order, run, (False, False, True, False),
                              "1. Laborjournal")

    def test_a_reversed_withdrawal_leaves_the_step_open(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        run = run_of(stages_of(order)[0], journal_entry="AE-1/9")
        make_batch(self.kl, substance=order.substance, run=run)
        vessel = make_vessel(self.kl, substance=order.substance, amount="5")
        taken = make_withdrawal(self.kl, vessel, run, "1")
        reverse_withdrawal(self.kl, taken)

        self.assert_run_steps(order, run, (True, False, True, True), None)

    def test_no_steps_or_closing_conditions_on_closed_orders(self) -> None:
        for state, fields in (
                ("ended", {"ended": past(2)}),
                ("failed", {"ended": past(2), "failed": True}),
                ("cancelled", {"cancelled": True})):
            with self.subTest(state=state):
                order = make_order(self.kl, "Aspirin", started=past(1),
                                   stages=1, done=1, **fields)
                done_run(stages_of(order)[0])
                self.assertEqual(order.state, state)
                text = self.show(order).text()
                for label in (*self.STEPS, *self.CONDITIONS[1:],
                              "Stufe 1 abschließen"):
                    self.assertNotIn(label, text)

    def test_what_closing_a_stage_needs(self) -> None:
        self.client.force_login(self.kl)
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        stage, waiting = stages_of(order)
        done_run(waiting)
        failed = run_of(stage, journal_entry="AE-1/9", status="failed")
        make_batch(self.kl, substance=order.substance, run=failed)
        close = order_url(order, f"stages/{stage.pk}/done")
        heading = "Stufe 1 abschließen"

        with self.subTest(work="only a failed run"):
            root = self.show(order)
            self.assertIn(heading, root.text())
            for line in self.marked_labels(root, self.CONDITIONS):
                self.assertIn("○", line)

        add_run(stage, journal_entry="AE-1/10", status="done")
        with self.subTest(work="batch from a failed run"):
            root = self.show(order)
            self.assertIsNone(root.find("form", action=close))
            self.assertNotIn("Stufe 2 abschließen", root.text())
            self.assertIn(heading, root.text())
            lines = self.marked_labels(root, self.CONDITIONS)
            for line, mark in zip(lines, ("✓", "○", "○"), strict=True):
                self.assertIn(mark, line)

        third = add_run(stage, journal_entry="AE-1/11", status="done")
        make_batch(self.kl, substance=order.substance, run=third)
        with self.subTest(work="batch from a done run"):
            root = self.show(order)
            form = root.find("form", action=close)
            self.assertIsNotNone(form)
            self.assertEqual(form.find("button").text(), "Stufe abschließen")
            for line in self.marked_labels(root, self.CONDITIONS):
                self.assertIn("✓", line)


class RunBatchesPageTests(PageCase):
    """Requirement: Order page (under each run the batches it made and
    the withdrawals booked into it, and the links to record either)."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        self.first, self.second = stages_of(self.order)
        self.run1, self.run2 = run_of(self.first), run_of(self.second)

    def sequence_order(self) -> Order:
        self.client.force_login(self.kl)
        self.create(sequence="SEQ-0002")
        order = Order.objects.order_by("-pk").first()
        order.started = past(1)
        order.save(update_fields=["started"])
        self.client.logout()
        return order

    def test_a_run_lists_the_batches_it_made(self) -> None:
        batch = make_batch(self.kl, substance=self.order.substance,
                           number="KL0412", run=self.run1)
        first, second = stage_items(self.show(self.order))
        self.assertIn(batch_url(batch), hrefs(first))
        self.assertNotIn(batch_url(batch), hrefs(second))
        self.assertIn("KL0412", first.text())

    def test_a_batch_shows_its_entry_its_flask_and_its_stored_amount(
            self) -> None:
        entry = entry_of("AE-1/9")
        batch = make_batch(self.kl, substance=self.order.substance,
                           number="KL0412", run=self.run1,
                           journal_entry=entry)
        make_vessel(self.kl, batch, unit="g", amount="2", flask=True)
        make_vessel(self.kl, batch, unit="mg", amount="300",
                    location="shelf")
        text = stage_items(self.show(self.order))[0].text()
        self.assertIn("AE-1/9", text)
        self.assertTrue(has_amount(text, "2", "g"), text)
        self.assertTrue(has_amount(text, "300", "mg"), text)

    def test_an_empty_flask_shows_no_amount_while_stored_vessels_do(
            self) -> None:
        batch = make_batch(self.kl, substance=self.order.substance,
                           number="KL0412", run=self.run1)
        make_vessel(self.kl, batch, unit="g", amount="0", flask=True)
        make_vessel(self.kl, batch, unit="mg", amount="300",
                    location="shelf")
        text = stage_items(self.show(self.order))[0].text()
        self.assertTrue(has_amount(text, "300", "mg"), text)
        self.assertFalse(has_amount(text, "0", "g"), text)

    def test_a_run_lists_the_withdrawals_into_it(self) -> None:
        vessel = make_vessel(self.kl, substance=self.order.substance)
        make_withdrawal(self.kl, vessel, self.run2, "1")
        first, second = stage_items(self.show(self.order))
        self.assertIn(vessel_href(vessel), hrefs(second))
        self.assertNotIn(vessel_href(vessel), hrefs(first))

    def test_the_batches_of_other_orders_are_not_listed(self) -> None:
        other = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        batch = make_batch(self.kl, substance=other.substance,
                           run=run_of(other.stages.get()))
        for item in stage_items(self.show(self.order)):
            self.assertNotIn(batch_url(batch), hrefs(item))

    def test_each_run_of_a_stage_lists_its_own_batches(self) -> None:
        """Scenario: A second run after a partial one (the stage holds
        both runs, each with its own entry and batch)."""
        failed = run_of(self.first, journal_entry="AE-1/9",
                        status="failed")
        second_run = add_run(self.first, status="done",
                             journal_entry="AE-1/10")
        small = make_batch(self.kl, substance=self.order.substance,
                           number="KL1", run=failed,
                           journal_entry=failed.journal_entry)
        enough = make_batch(self.kl, substance=self.order.substance,
                            number="KL2", run=second_run,
                            journal_entry=second_run.journal_entry)
        vessel = make_vessel(self.kl, substance=self.order.substance)
        make_withdrawal(self.kl, vessel, failed, "1")
        self.client.force_login(self.kl)
        root = self.show(self.order)
        own = {failed: ({batch_url(small), vessel_href(vessel)}, "KL1"),
               second_run: ({batch_url(enough)}, "KL2")}
        for run, (links, number) in own.items():
            others = set().union(*(found for other, (found, _n) in
                                   own.items() if other != run))
            with self.subTest(run=run.pk):
                item = run_item(root, run)
                self.assertLessEqual(links, set(hrefs(item)))
                self.assertFalse(others & set(hrefs(item)))
                self.assertIn(number, item.text())
                self.assertIn(str(run.journal_entry), item.text())
        self.assertEqual(
            sorted(self.order.batches().values_list("pk", flat=True)),
            sorted([small.pk, enough.pk]))

    def test_each_run_of_a_stage_offers_the_links_of_its_own(self) -> None:
        """Requirement: Order page (each run offers to record a batch)."""
        self.client.force_login(self.kl)
        added = add_run(self.first)
        item = stage_items(self.show(self.order))[0]
        found = [a.get("href") for a in item.find_all("a")
                 if a.text() == "Charge erfassen"]
        self.assertEqual(sorted(found), sorted(
            f"/inventory/batches/new/?run={run.pk}"
            for run in (self.run1, added)))

    def test_each_run_of_an_open_order_offers_to_record_a_batch(
            self) -> None:
        """Requirement: Order page (`Charge erfassen` to
        `/inventory/batches/new/?run=<id>`)."""
        self.client.force_login(self.kl)
        planned = make_order(self.kl, "Aspirin", stages=2)
        runs = {self.order: runs_of(self.order),
                planned: runs_of(planned)}
        for order in (self.order, planned):
            items = stage_items(self.show(order))
            for run, item in zip(runs[order], items, strict=True):
                with self.subTest(order=order.number, run=run.pk):
                    links = [a for a in item.find_all("a")
                             if a.text() == "Charge erfassen"]
                    self.assertEqual(
                        [a.get("href") for a in links],
                        [f"/inventory/batches/new/?run={run.pk}"])

    def test_the_link_in_english(self) -> None:
        self.client.force_login(self.kl)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = stage_items(self.show(self.order))[0]
        self.assertIn("Record batch", [a.text() for a in item.find_all("a")])

    def test_no_links_to_record_without_a_sign_in(self) -> None:
        for item in stage_items(self.show(self.order)):
            self.assertEqual([a for a in item.find_all("a")
                              if a.text() in ("Charge erfassen",
                                              "Entnahme buchen")], [])

    def test_no_links_to_record_on_an_order_that_is_not_open(self) -> None:
        """Requirement: Order page (while the order is planned or
        running)."""
        self.client.force_login(self.kl)
        ended = make_order(self.kl, "Aspirin", started=past(1),
                           ended=past(2), stages=1)
        add_task(ended, "report", status="done")
        add_task(ended, "qc", status="done")
        failed = make_order(self.kl, "Aspirin", started=past(1),
                            ended=past(2), stages=1, failed=True)
        cancelled = make_order(self.kl, "Aspirin", stages=1, cancelled=True)
        for order in (ended, failed, cancelled):
            with self.subTest(order=order.number):
                (item,) = stage_items(self.show(order))
                self.assertEqual(
                    [a for a in item.find_all("a")
                     if a.text() in ("Charge erfassen", "Entnahme buchen")],
                    [])

    def test_a_withdrawal_comes_from_the_open_vessels_of_the_substrates(
            self) -> None:
        """Requirement: Order page (`Entnahme buchen`, listing the open
        vessels of the run's stage's substrates)."""
        order = self.sequence_order()
        first, second = runs_of(order)
        self.client.force_login(self.kl)
        open_vessel = make_vessel(self.kl, substance=substance_for(
            "4-Acetylbiphenyl"))
        used_up = make_vessel(self.kl, substance=substance_for(
            "4-Acetylbiphenyl"), amount="0")
        other = make_vessel(self.kl, substance=substance_for(
            "(E)-Cinnamic acid"))
        items = stage_items(self.show(order))
        self.assertIn("Entnahme buchen", items[1].text())
        self.assertIn(vessel_href(open_vessel, "withdraw", second),
                      hrefs(items[1]))
        for vessel in (used_up, other):
            with self.subTest(vessel=vessel.pk):
                self.assertNotIn(vessel_href(vessel, "withdraw", second),
                                 hrefs(items[1]))
        self.assertNotIn(vessel_href(open_vessel, "withdraw", first),
                         hrefs(items[0]))

    def test_withdrawal_vessels_are_grouped_by_substance(self) -> None:
        """Requirement: Order page (`Entnahme buchen`, grouped under their
        substance's shown name, each offered as the filling form offers a
        vessel)."""
        self.client.force_login(self.kl)
        place = make_place("Cupboard 1", label_de="Chemikalienschrank 1")
        aspirin = make_vessel(self.kl, substance=self.order.substance,
                              unit="g", amount="100", location=place)
        cinnamic = substance_for("(E)-Cinnamic acid")
        flask = make_vessel(self.kl, substance=cinnamic, unit="g",
                            amount="2", flask=True)
        root = self.show(self.order)
        menu = root.find(id=f"run-{self.run1.pk}-withdraw")
        groups = {group.get("aria-label"): group
                  for group in menu.find_all(role="group")}
        self.assertEqual(
            set(groups), {self.order.substance.shown_name,
                          cinnamic.shown_name})
        for substance, vessel in ((self.order.substance.shown_name, aspirin),
                                  (cinnamic.shown_name, flask)):
            with self.subTest(vessel=vessel.pk):
                group = groups[substance]
                heading = group.find("a", cls="lab-popup__heading")
                self.assertEqual(heading.text(), substance)
                self.assertEqual(heading.get("href"), substance_url(
                    vessel.batch.substance))
                (link,) = [a for a in group.find_all("a")
                           if a.get("href") == vessel_href(
                               vessel, "withdraw", self.run1)]
                self.assertEqual(link.text(), vessel_label(vessel))
        self.assertIn("Chemikalienschrank 1",
                      vessel_label(aspirin))

    def test_a_flask_is_offered_for_a_withdrawal_too(self) -> None:
        order = self.sequence_order()
        first, second = runs_of(order)
        self.client.force_login(self.kl)
        intermediate = make_batch(
            self.kl, substance=substance_for("4-Acetylbiphenyl"),
            run=first)
        flask = make_vessel(self.kl, intermediate, unit="g", amount="1",
                            flask=True)
        items = stage_items(self.show(order))
        self.assertIn(vessel_href(flask, "withdraw", second),
                      hrefs(items[1]))

    def test_a_run_of_a_stage_without_an_entry_offers_every_open_vessel(
            self) -> None:
        self.client.force_login(self.kl)
        mine = make_vessel(self.kl, substance=self.order.substance)
        other = make_vessel(self.kl, substance=substance_for(
            "(E)-Cinnamic acid"))
        used_up = make_vessel(self.kl, substance=self.order.substance,
                              amount="0")
        first, second = stage_items(self.show(self.order))
        for item, run in ((first, self.run1), (second, self.run2)):
            with self.subTest(run=run.pk):
                self.assertIn("Entnahme buchen", item.text())
                self.assertIn(vessel_href(mine, "withdraw", run),
                              hrefs(item))
                self.assertIn(vessel_href(other, "withdraw", run),
                              hrefs(item))
                self.assertNotIn(vessel_href(used_up, "withdraw", run),
                                 hrefs(item))

    def test_the_withdrawal_link_in_english(self) -> None:
        self.client.force_login(self.kl)
        make_vessel(self.kl, substance=self.order.substance)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = stage_items(self.show(self.order))[0]
        self.assertIn("Book a withdrawal", item.text())
