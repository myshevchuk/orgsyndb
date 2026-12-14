"""Tests of the order forms (task-tracker: Order forms, Order record)."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.test import TestCase, override_settings
from django.utils import timezone

from collection.models import Sequence
from inventory.bookings import record_batch, transfer
from inventory.models import Vessel
from tasks.models import Order

from . import (add_task, berlin, context_form, done_days, done_run,
               edit_data, field_value, frozen, make_article, make_batch,
               make_group, make_item, make_order, make_place, make_substance,
               make_user, make_vessel, make_withdrawal, order_form_data,
               order_stages, order_url, page, past, run_of, sent_messages,
               substance_for)
from .collection_support import (change_entry, make_entry,
                                 make_entry_substance, make_procedure,
                                 withdraw, withdraw_entry)
from .test_inventory_dialogs import errors_at
from .order_support import (NEW, OrderCase, history_text, make_product_batch,
                            stages_of)

NEW_FIELDS = {"substance", "show_all", "route", "sequence", "start_step",
              "priority", "assignee", "planned_start", "note", "defaults"}
EDIT_BASE = {"substance", "show_all", "priority", "assignee",
             "sequence", "start_step", "steps_total", "ended",
             "cancelled", "failed", "note"}


class FormCase(OrderCase):

    def setUp(self) -> None:
        super().setUp()
        for text in ("Aspirin", "Probe", "CH-0012"):
            substance_for(text)

    def only_order(self) -> Order:
        return Order.objects.get()

    def refused(self, response, field: str | None = None) -> None:
        """The form is shown again with errors, and nothing changed."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(errors, "the form shows no error")
        if field is not None:
            self.assertIn(field, errors)


class CreateTests(FormCase):

    def test_creating_an_order(self) -> None:
        """Scenario: Creating an order."""
        cinnamic = substance_for("CH-0012")
        done = self.client.post(NEW, order_form_data(
            substance=str(cinnamic.pk), priority="high",
            assignee=str(self.ae.pk), planned_start="2026-11-06"))
        order = self.only_order()
        self.assertRegex(order.number, r"^P-\d{3,}$")
        self.assertEqual(order.state, "planned")
        self.assertEqual(order.created_by, self.kl)
        self.assertEqual(order.substance, cinnamic)
        self.assertEqual(order.priority, "high")
        self.assertEqual(order.assignee, self.ae)
        self.assertEqual(order.planned_start, date(2026, 11, 6))
        self.assertIsNone(order.started)
        self.assertEqual(order.stages.count(), 0)
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        text = page(self.client.get(order_url(order))).text()
        self.assertIn(f"Auftrag {order.number} gespeichert.", text)
        self.assertIn("(E)-Zimtsäure", text)

    def test_the_message_is_shown_on_the_page_after_the_redirect(
            self) -> None:
        done = self.client.post(NEW, order_form_data(), follow=True)
        number = self.only_order().number
        self.assertIn(f"Auftrag {number} gespeichert.",
                      page(done).text())

    def test_the_message_is_english_on_an_english_site(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        done = self.client.post(NEW, order_form_data(), follow=True)
        number = self.only_order().number
        self.assertIn(f"Order {number} saved.", page(done).text())

    def test_creation_fields_and_edit_flags_are_saved(self) -> None:
        probe = substance_for("Probe")
        self.client.post(NEW, order_form_data(
            substance=str(probe.pk), priority="low", assignee=str(self.ae.pk),
            planned_start="2025-03-02",
            note="Zeile eins\nZeile zwei"))
        order = self.only_order()
        self.assertEqual(
            (order.substance, order.priority, order.assignee),
            (probe, "low", self.ae))
        self.assertEqual((order.planned_start, order.started, order.ended),
                         (past(2), None, None))
        self.assertEqual(order.stages.count(), 0)
        self.assertIn("Zeile zwei", order.note)
        self.assertEqual(order.state, "planned")
        done = self.change(order, steps_total="5", note="Geändert")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(done_days(order), [None] * 5)
        self.assertEqual(order.note, "Geändert")
        self.assertFalse(order.cancelled)

    def test_stages_start_open_without_done_on(self) -> None:
        self.client.post(NEW, order_form_data())
        order = self.only_order()
        self.change(order, steps_total="4")
        self.assertEqual(done_days(order), [None] * 4)
        self.assertEqual([s.status for s in order.stages.all()], ["open"] * 4)

    def test_without_a_total_stages_are_empty(self) -> None:
        self.client.post(NEW, order_form_data())
        order = self.only_order()
        self.assertEqual(order.stages.count(), 0)
        self.assertIsNone(order.progress)

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        """Requirement: Order forms (the fields, among them the start
        stage and default tasks)."""
        root = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        substance = root.find("select", name="substance")
        self.assertIsNotNone(substance)
        form = substance.closest("form")
        names = {e.get("name") for e in
                 form.find_all(("input", "select", "textarea"))}
        names.discard("csrfmiddlewaretoken")
        self.assertEqual(names, NEW_FIELDS)

    def test_the_edit_form_keeps_its_fields(self) -> None:
        planned = make_order(self.kl)
        running = make_order(self.kl, started=past(1))
        for order, expected in (
                (planned, EDIT_BASE | {"planned_start"}),
                (running, EDIT_BASE | {"started"})):
            with self.subTest(state=order.state):
                root = page(self.client.get(order_url(order, "edit")))
                substance = root.find("select", name="substance")
                self.assertIsNotNone(substance)
                form = substance.closest("form")
                names = {e.get("name") for e in
                         form.find_all(("input", "select", "textarea"))}
                names.discard("csrfmiddlewaretoken")
                self.assertEqual(names, expected)
                for gone in ("steps_done", "report", "qc_list",
                             "defaults", "route"):
                    self.assertNotIn(gone, names)

    def test_priority_choices_and_default(self) -> None:
        root = page(self.client.get(NEW))
        options = root.find("select", name="priority").find_all("option")
        self.assertEqual([o.get("value") for o in options],
                         ["", "high", "medium", "low"])
        self.assertEqual({o.get("value"): o.text() for o in options},
                         {"": "automatisch", "high": "hoch",
                          "medium": "mittel", "low": "niedrig"})
        self.assertEqual(field_value(root, "priority"), "")
        help_text = root.find(id="id_priority_helptext")
        self.assertIsNotNone(help_text)
        self.assertEqual(
            help_text.text(),
            "Automatisch folgt der Prognose; eine Wahl hat Vorrang.")

    def test_assignee_choices(self) -> None:
        root = page(self.client.get(NEW))
        options = root.find("select", name="assignee").find_all("option")
        values = [o.get("value") for o in options]
        self.assertIn("", values)
        self.assertLessEqual({str(self.kl.pk), str(self.ae.pk)},
                             set(values))
        texts = [o.text() for o in options]
        self.assertTrue(any("AE" in t and "Anna Eisele" in t
                            for t in texts), texts)
        self.assertEqual(field_value(root, "assignee"), "")

    def test_the_creator_is_the_signed_in_user(self) -> None:
        self.client.force_login(self.ae)
        self.client.post(NEW, order_form_data())
        self.assertEqual(self.only_order().created_by, self.ae)


class ValidationTests(FormCase):

    def test_end_before_start(self) -> None:
        """Scenario: End before start."""
        with frozen(berlin(2026, 11, 6)):
            order = make_order(self.kl, started=date(2026, 11, 5), stages=1)
            make_product_batch(order)
            self.refused(self.change(order, ended="2026-11-04"), "ended")
        order.refresh_from_db()
        self.assertEqual(order.started, date(2026, 11, 5))
        self.assertIsNone(order.ended)
        self.assertEqual(order.history.count(), 1)

    def test_end_without_a_start(self) -> None:
        order = make_order(self.kl)
        self.refused(self.change(order, ended="2025-03-04"), "ended")
        order.refresh_from_db()
        self.assertIsNone(order.ended)

    def test_same_day_is_allowed(self) -> None:
        order = make_order(self.kl, started=past(4), stages=1)
        make_product_batch(order)
        done = self.change(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_order().state, "ended")

    def test_dates_may_not_lie_in_the_future(self) -> None:
        done = self.client.post(NEW, order_form_data(
            planned_start="2999-01-01"))
        self.assertEqual(done.status_code, 302)
        Order.objects.all().delete()
        order = make_order(self.kl, started=past(4))
        self.refused(self.change(order, started="2999-01-01"), "started")
        self.refused(self.change(order, ended="2999-01-01"), "ended")
        order.refresh_from_db()
        self.assertEqual(order.started, past(4))
        self.assertIsNone(order.ended)

    def test_steps_total_is_at_least_one(self) -> None:
        order = make_order(self.kl)
        for value in ("-1", "two"):
            with self.subTest(value=value):
                done = self.change(order, steps_total=value)
                self.refused(done, "steps_total")
        self.assertEqual(order.stages.count(), 0)

    def test_the_substance_is_required(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(substance="")),
                     "substance")
        self.assertEqual(Order.objects.count(), 0)

    def test_unknown_substance(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(
            substance="no-such-substance")), "substance")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_substance_is_named_by_its_id_alone(self) -> None:
        for text in ("Aspirin", "CH-0012", "(E)-Zimtsäure", "cinnamic-acid"):
            with self.subTest(text=text):
                self.refused(self.client.post(NEW, order_form_data(
                    substance=text)), "substance")
        self.assertEqual(Order.objects.count(), 0)

    def test_priority_must_be_one_of_the_three(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(
            priority="urgent")), "priority")

    def test_assignee_must_be_an_account(self) -> None:
        self.refused(self.client.post(NEW, order_form_data(
            assignee="99999")), "assignee")

    def test_the_form_keeps_what_was_typed(self) -> None:
        probe = substance_for("Probe")
        done = self.client.post(NEW, order_form_data(
            substance=str(probe.pk), planned_start="2026-11-10",
            priority="urgent"))
        self.refused(done, "priority")
        root = page(done)
        self.assertEqual(field_value(root, "substance"), str(probe.pk))
        self.assertEqual(field_value(root, "planned_start"), "2026-11-10")

    def test_a_refused_form_sends_no_success_message(self) -> None:
        done = self.client.post(NEW, order_form_data(substance=""))
        self.assertEqual(sent_messages(done), [])


class EditTests(FormCase):

    def test_the_form_shows_the_order(self) -> None:
        order = make_order(self.kl, substance="Probe", priority="low",
                           assignee=self.ae, started=past(2),
                           stages=5, done=2, note="Notiz")
        root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(field_value(root, "substance"),
                         str(order.substance_id))
        self.assertEqual(field_value(root, "priority"), "low")
        self.assertEqual(field_value(root, "assignee"), str(self.ae.pk))
        self.assertEqual(field_value(root, "steps_total"), "5")
        self.assertIsNone(field_value(root, "steps_done"))
        self.assertIsNone(field_value(root, "report"))
        self.assertIsNone(field_value(root, "qc_list"))
        self.assertEqual(field_value(root, "note"), "Notiz")

    def test_changing_an_order(self) -> None:
        order = make_order(self.kl, substance="Probe")
        self.client.force_login(self.ae)
        done = self.client.post(order_url(order, "edit"), edit_data(
            order, priority="high", cancelled="on"))
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual(order.priority, "high")
        self.assertTrue(order.cancelled)
        self.assertEqual(order.state, "cancelled")
        self.assertEqual(order.created_by, self.kl)
        self.assertEqual(order.number, "P-001")
        text = page(self.client.get(order_url(order))).text()
        self.assertIn(f"Auftrag {order.number} gespeichert.", text)

    def test_a_change_is_recorded_with_its_user(self) -> None:
        order = make_order(self.kl, substance="Probe")
        self.client.post(order_url(order, "edit"),
                         edit_data(order, priority="high"))
        newest = order.history.first()
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(order.history.count(), 2)

    def test_a_refused_edit_changes_nothing(self) -> None:
        order = make_order(self.kl, substance="Probe", started=past(5))
        aspirin = substance_for("Aspirin")
        done = self.client.post(order_url(order, "edit"), edit_data(
            order, ended="2025-03-04", substance=str(aspirin.pk)))
        self.refused(done, "ended")
        order.refresh_from_db()
        self.assertEqual(order.substance.name, "Probe")
        self.assertIsNone(order.ended)
        self.assertEqual(order.history.count(), 1)

    def test_a_cancelled_order_can_be_taken_back(self) -> None:
        order = make_order(self.kl, cancelled=True)
        data = edit_data(order)
        del data["cancelled"]
        self.client.post(order_url(order, "edit"), data)
        order.refresh_from_db()
        self.assertEqual(order.state, "planned")


class StagePlanningTests(FormCase):
    """Stages by hand and stage planning (task-tracker: Order forms)."""

    def mark_done(self, order: Order, position: int, moment=None) -> None:
        stage = order.stages.get(position=position)
        done_run(stage)
        with frozen(moment or berlin(2026, 11, 5)):
            done = self.client.post(
                f"/orders/{order.number}/stages/{stage.pk}/done/")
        self.assertEqual(done.status_code, 302)

    def test_steps_by_hand(self) -> None:
        """Scenario: Steps by hand."""
        self.assertEqual(self.create().status_code, 302)
        order = self.only_order()
        self.assertEqual(order.stages.count(), 0)
        self.assertEqual(self.change(order, steps_total="3").status_code, 302)
        self.client.post(order_url(order, "start"))
        first = order.stages.get(position=1)
        with frozen(berlin(2026, 11, 5)):
            self.client.post(
                f"/orders/{order.number}/stages/{first.pk}/skip/")
        self.mark_done(order, 2, berlin(2026, 11, 6))
        order = self.only_order()
        self.assertEqual(order.stages.count(), 3)
        self.assertEqual([e for e, _d in order_stages(order)], [None] * 3)
        self.assertEqual([stage.tasks.filter(kind="run").count()
                          for stage in stages_of(order)], [1, 1, 1])
        self.assertEqual(
            [stage.status for stage in stages_of(order)],
            ["skipped", "done", "open"])
        self.assertEqual(done_days(order),
                         [None, date(2026, 11, 6), None])

    def test_stages_done_left_alone_keep_their_dates(self) -> None:
        """Requirement: Order forms (those done before keep their
        dates)."""
        order = make_order(self.kl, started=past(1), stages=3)
        self.mark_done(order, 1, berlin(2026, 11, 5))
        self.mark_done(order, 2, berlin(2026, 11, 5))
        with frozen(berlin(2026, 11, 9)):
            self.change(order, note="Another day")
        self.assertEqual(done_days(self.only_order()),
                         [date(2026, 11, 5), date(2026, 11, 5), None])

    def test_the_steps_total_adds_stages_at_the_end(self) -> None:
        """Requirement: Order forms (stages are added, not done)."""
        order = make_order(self.kl, started=past(1), stages=2)
        self.mark_done(order, 1, berlin(2026, 11, 5))
        first = [s.pk for s in order.stages.order_by("position")]
        self.change(order, steps_total="4")
        order = self.only_order()
        stages = list(order.stages.order_by("position"))
        self.assertEqual([s.position for s in stages], [1, 2, 3, 4])
        self.assertEqual([s.pk for s in stages[:2]], first)
        self.assertEqual(done_days(order),
                         [date(2026, 11, 5), None, None, None])

    def test_the_steps_total_removes_the_last_stages(self) -> None:
        """Requirement: Order forms (the last ones removed)."""
        order = make_order(self.kl, started=past(1), stages=4)
        self.mark_done(order, 1)
        first = [s.pk for s in order.stages.order_by("position")]
        self.change(order, steps_total="2")
        stages = list(self.only_order().stages.order_by("position"))
        self.assertEqual([s.pk for s in stages], first[:2])

    def test_an_empty_total_removes_every_stage(self) -> None:
        """Requirement: Order forms (an empty total removes them all)."""
        order = make_order(self.kl, stages=3)
        self.change(order, steps_total="")
        self.assertEqual(self.only_order().stages.count(), 0)

    def test_a_removed_stage_is_recorded_in_its_history(self) -> None:
        """Requirement: Order record (stages keep a change history)."""
        from tasks.models import Stage
        order = make_order(self.kl, stages=3)
        removed = order.stages.get(position=3)
        self.change(order, steps_total="2")
        self.assertEqual(
            Stage.history.filter(id=removed.pk).first().history_type,
            "-")

    def test_the_total_cannot_remove_a_stage_done(self) -> None:
        """Requirement: Order forms (the last ones removed, not non-open
        ones)."""
        order = make_order(self.kl, started=past(1), stages=3)
        self.mark_done(order, 1)
        self.refused(self.change(order, steps_total=""))
        self.assertEqual(self.only_order().stages.count(), 3)

    def test_the_edit_form_shows_the_steps_total(self) -> None:
        order = make_order(self.kl, stages=5, done=2)
        root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(field_value(root, "steps_total"), "5")
        self.assertIsNone(field_value(root, "steps_done"))


class SequenceFieldTests(FormCase):
    """The sequence choice (task-tracker: Order forms)."""

    def options(self, path: str) -> dict[str, str]:
        select = page(self.client.get(path)).find("select",
                                                  name="sequence")
        self.assertIsNotNone(select, "the form has no sequence choice")
        return {o.get("value"): o.text() for o in select.find_all("option")}

    def expected_choices(self, order: Order | None = None) -> set[str]:
        """The sequence keys the form offers: none, every non-withdrawn
        sequence, and ``order``'s own sequence if it has one."""
        keys = set(Sequence.objects.filter(withdrawn=False)
                   .values_list("key", flat=True))
        if order is not None and order.sequence_id is not None:
            keys.add(order.sequence.key)
        return {"", *keys}

    def test_the_choice_offers_the_sequences_by_id_and_title(self) -> None:
        """Requirement: Order forms (a choice of the usable sequences,
        by ID and title, or none; title does not switch with
        language)."""
        options = self.options(NEW)
        self.assertEqual(set(options), self.expected_choices())
        for key in ("SEQ-0001", "SEQ-0002"):
            with self.subTest(key=key):
                self.assertIn(key, options[key])
        self.assertIn("Aspirin aus Wintergrünöl", options["SEQ-0001"])
        self.assertEqual(field_value(page(self.client.get(NEW)),
                                     "sequence"), "")
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_options = self.options(NEW)
        self.assertIn("Aspirin aus Wintergrünöl", en_options["SEQ-0001"])

    def test_unusable_sequences_are_not_offered_and_are_refused(self) -> None:
        """Requirement: Order forms (offer usable sequences only, and
        refuse an unusable one on a save that plans the stages anew);
        Procedure records (usable sequence)."""
        from collection.models import ScopeEntry
        from .collection_support import make_sequence, make_step
        empty_seq = make_sequence("SEQ-0901", target="Acetylsalicylic acid",
                                  title="Empty")
        broken_seq = make_sequence("SEQ-0902", target="Acetylsalicylic acid",
                                   title="Broken")
        make_step(broken_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0004", position=1), position=1)
        make_step(broken_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0002", position=1), position=2)
        wrong_target = make_sequence(
            "SEQ-0903", target="Acetylsalicylic acid", title="Wrong target")
        make_step(wrong_target, ScopeEntry.objects.get(
            procedure__key="OSDB-0001", position=1), position=1)
        withdrawn_proc_seq = make_sequence(
            "SEQ-0904", target="(E)-Cinnamic acid", title="Withdrawn proc")
        make_step(withdrawn_proc_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0007", position=1), position=1)
        make_step(withdrawn_proc_seq, ScopeEntry.objects.get(
            procedure__key="OSDB-0008", position=1), position=2)
        withdraw("OSDB-0007")
        choices = set(self.options(NEW))
        for bad in (empty_seq, broken_seq, wrong_target, withdrawn_proc_seq):
            with self.subTest(unusable=bad.key):
                self.assertNotIn(bad.key, choices)
                self.refused(self.create(sequence=bad.key,
                                         substance=str(bad.target_id)),
                             "sequence")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_sequence_using_a_withdrawn_entry_is_refused(self) -> None:
        self.assertIn("SEQ-0001", self.options(NEW))
        withdraw_entry("OSDB-0001")
        self.assertNotIn("SEQ-0001", self.options(NEW))
        self.refused(self.create(sequence="SEQ-0001"), "sequence")
        self.assertFalse(Order.objects.exists())

    def test_a_sequence_without_stages_has_an_unusable_sequence_error(
            self) -> None:
        from .collection_support import make_sequence

        empty = make_sequence("SEQ-0901", target="Acetylsalicylic acid",
                              title="Leer")
        response = self.create(sequence=empty.key,
                               substance=str(empty.target_id))
        self.assertFalse(Order.objects.exists())
        self.refused(response, "sequence")
        self.assertIn(f"Der Syntheseweg {empty.key} ist nicht verwendbar.",
                      errors_at(page(response), "sequence"))

    def test_existing_order_keeps_a_sequence_that_became_unusable(
            self) -> None:
        """Requirement: Order forms (keeping a sequence the order already
        has that is no longer usable)."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        before = order_stages(order)
        withdraw("OSDB-0001")
        choices = set(self.options(order_url(order, "edit")))
        self.assertIn("SEQ-0001", choices)
        done = self.change(order, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order_stages(order), before)

    def test_the_choice_offers_no_withdrawn_sequence(self) -> None:
        """Requirement: Order forms (the sequences that are not
        withdrawn)."""
        withdraw("SEQ-0001")
        choices = set(self.options(NEW))
        self.assertEqual(choices, self.expected_choices())
        self.assertNotIn("SEQ-0001", choices)
        self.assertIn("SEQ-0002", choices)

    def test_the_choice_keeps_a_withdrawn_sequence_of_the_order(
            self) -> None:
        """Requirement: Order forms (keeping a withdrawn sequence the
        order already has)."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        withdraw("SEQ-0001")
        path = order_url(order, "edit")
        choices = set(self.options(path))
        self.assertEqual(choices, self.expected_choices(order))
        self.assertIn("SEQ-0001", choices)
        self.assertIn("SEQ-0002", choices)
        self.assertEqual(field_value(page(self.client.get(path)),
                                     "sequence"), "SEQ-0001")
        other = make_order(self.kl)
        other_choices = set(self.options(order_url(other, "edit")))
        self.assertEqual(other_choices, self.expected_choices(other))
        self.assertNotIn("SEQ-0001", other_choices)
        self.assertIn("SEQ-0002", other_choices)

    def test_the_edit_form_shows_the_sequence(self) -> None:
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(field_value(root, "sequence"), "SEQ-0002")
        self.assertEqual(field_value(root, "steps_total"), "2")

    def test_the_total_is_ignored_with_a_sequence(self) -> None:
        """Requirement: Order forms (with a sequence the field is
        ignored)."""
        self.create(sequence="SEQ-0001", steps_total="7")
        self.assertEqual(self.only_order().stages.count(), 2)
        order = self.only_order()
        self.change(order, steps_total="1")
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_the_stages_come_from_the_sequence(self) -> None:
        """Scenario: Stages from a sequence."""
        done = self.create(sequence="SEQ-0002", steps_total="7")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(order_stages(self.only_order()), [
            (("OSDB-0004", 1), None),
            (("OSDB-0009", 1), None)])

    def test_an_unknown_sequence(self) -> None:
        """Requirement: Order forms (invalid input shows the form
        again)."""
        self.refused(self.create(sequence="SEQ-9999"), "sequence")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_withdrawn_sequence_is_refused_when_new(self) -> None:
        """Requirement: Order forms (a withdrawn sequence the order did
        not have)."""
        withdraw("SEQ-0001")
        self.refused(self.create(sequence="SEQ-0001"), "sequence")
        self.assertEqual(Order.objects.count(), 0)
        order = make_order(self.kl, stages=2)
        before = order_stages(order)
        self.assertEqual(len(before), 2)
        self.refused(self.change(order, sequence="SEQ-0001"), "sequence")
        order.refresh_from_db()
        self.assertIsNone(order.sequence)
        self.assertEqual(order_stages(order), before)

    def test_a_withdrawn_sequence_is_kept_by_a_save(self) -> None:
        """Scenario: Sequence gone from the collection (through the
        form)."""
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        withdraw("SEQ-0001")
        done = self.change(order, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order_stages(order), [
            (("OSDB-0001", 1), None),
            (("OSDB-0002", 1), None)])

    def test_a_sequence_with_work_done(self) -> None:
        """Scenario: A sequence with work done."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        stage1 = order.stages.get(position=1)
        done_run(stage1)
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/done/")
        order = self.only_order()
        before = order_stages(order)
        done = self.change(order, sequence="SEQ-0001")
        self.refused(done, "sequence")
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0002")
        self.assertEqual(order_stages(order), before)

    def test_clearing_a_sequence_with_work_done(self) -> None:
        """Requirement: Order forms (a sequence cleared on an order with a
        stage done)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        stage1 = order.stages.get(position=1)
        done_run(stage1)
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/done/")
        order = self.only_order()
        before = order_stages(order)
        self.refused(self.change(order, sequence="", steps_total="2"),
                     "sequence")
        self.assertEqual(order_stages(self.only_order()), before)

    def test_an_edit_can_set_a_sequence_and_then_mark_its_first_stage_done(
            self) -> None:
        order = make_order(self.kl, started=past(1))
        done = self.change(order, sequence="SEQ-0001")
        self.assertEqual(done.status_code, 302)
        stage1 = order.stages.get(position=1)
        done_run(stage1)
        self.client.post(f"/orders/{order.number}/stages/{stage1.pk}/done/")
        self.assertEqual([d is not None for d in done_days(order)],
                         [True, False])

    def test_a_save_that_leaves_the_sequence_changes_no_stage(self) -> None:
        """Requirement: Order record (a save that leaves the sequence as
        it was leaves the stages' entries)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        before = order_stages(order)
        change_entry("OSDB-0009")
        done = self.change(order, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order_stages(order), before)
        self.assertEqual(order.note, "Nur eine Notiz")


class ConsistencyTests(FormCase):
    """The review's cases: the posted form under the locks, the admin
    and the history of a stage's position."""

    def test_a_posted_form_holds_the_import_lock(self) -> None:
        """Requirement: Order record (the steps of a sequence carry the
        latest accepted import, read under the import lock with them)."""
        from unittest import mock
        order = make_order(self.kl, substance="Probe")
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            done = self.client.post(order_url(order, "edit"),
                                    edit_data(order, note="locked"))
        self.assertEqual(done.status_code, 302)
        self.assertTrue(hold.called)

    def test_the_admin_shows_the_sequence_and_stages_read_only(
            self) -> None:
        """Requirement: Order forms (only the order form changes an order's
        sequence and stages, so its rules hold)."""
        from . import make_user
        staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        order = make_order(self.kl, substance="Probe", stages=2)
        self.client.force_login(staff)
        html = self.client.get(
            f"/admin/tasks/order/{order.pk}/change/").content.decode()
        self.assertNotIn('name="sequence"', html)
        self.assertNotIn('name="stages-0-done_on"', html)
        self.assertNotIn('name="stages-0-position"', html)

    def test_a_position_change_shows_in_the_history(self) -> None:
        """Requirement: Order page (the history lists the stages'
        changes)."""
        order = make_order(self.kl, substance="Probe", stages=2)
        last = order.stages.get(position=2)
        last.position = 3
        last.save()
        text = history_text(page(self.client.get(order_url(order))))
        self.assertIn("Stufe 3", text)


class ProductBatchTests(FormCase):
    """Requirement: Order record (an order that is ended and has not failed
    has a product batch, and a save that would end one without it is
    refused) and Order forms."""

    def running(self, **fields) -> Order:
        return make_order(self.kl, "Aspirin", started=past(1), stages=2,
                          **fields)

    def refused_at(self, response, *fields: str) -> None:
        """The form is shown again with an error at one of ``fields``."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(any(name in errors for name in fields),
                        f"no error at {fields}: {sorted(errors)}")

    def test_ending_needs_a_product_batch(self) -> None:
        """Scenario: Ending needs a product batch (through the form)."""
        order = self.running()
        done = self.change(order, ended="2025-03-04")
        self.refused_at(done, "ended")
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        self.assertEqual(order.history.count(), 1)
        batch = record_batch(self.kl, substance=order.substance, number="KL1",
                             run=run_of(order.stages.get(position=2)),
                             amount=Decimal("2"), unit="g")
        transfer(self.kl, batch.vessels.get(), amount=Decimal("2"),
                 location=make_place("shelf"))
        done = self.change(order, ended="2025-03-04")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.ended, order.state), (past(4), "ended"))

    def test_only_a_batch_of_the_substance_made_by_a_run_of_the_order_counts(
            self) -> None:
        """Requirement: Order record (its product batches those of the
        batches its runs made whose substance is the order's)."""
        order = self.running()
        other = self.running()
        make_batch(self.kl, substance=substance_for("Probe"),
                   run=run_of(order.stages.get(position=1)))
        make_batch(self.kl, substance=order.substance)
        make_batch(self.kl, substance=order.substance, source="bought",
                   supplier="sigma")
        make_batch(self.kl, substance=order.substance,
                   run=run_of(other.stages.get(position=1)))
        self.refused_at(self.change(order, ended="2025-03-04"), "ended")
        order.refresh_from_db()
        self.assertIsNone(order.ended)

    def test_ending_needs_a_stage(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1))
        self.refused_at(self.change(order, ended="2025-03-04"), "ended")
        order.refresh_from_db()
        self.assertIsNone(order.ended)

    def test_an_order_not_ended_needs_no_batch(self) -> None:
        order = self.running()
        done = self.change(order, note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.note, "Notiz")


class WriteOffTests(FormCase):
    """Requirement: Order record (a save that ends, fails or cancels a
    order writes off what its flasks hold, dated the day it is booked,
    and a refused save writes off nothing)."""

    def running(self, **fields) -> Order:
        return make_order(self.kl, "CH-0012", started=past(1), stages=2,
                          **fields)

    def newest(self, vessel: Vessel):
        return vessel.movements.order_by("-pk").first()

    def test_a_backdated_end_books_the_remainder_today(self) -> None:
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("shelf"))
        done = self.change(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.ended, past(4))
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date),
                         ("remainder", Decimal("50"),
                          timezone.localdate()))

    def test_a_failure_writes_off_an_intermediates_flask(self) -> None:
        order = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        warned = self.change(order, ended="2025-03-04", failed="on")
        self.assertEqual(warned.status_code, 200)
        confirm = page(warned).find(
            "input", name="confirm_flasks").get("value")
        done = self.change(order, ended="2025-03-04", failed="on",
                           confirm_flasks=confirm)
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date,
                          latest.note),
                         ("disposal", Decimal("300"),
                          timezone.localdate(),
                          f"Auftrag {order.number} fehlgeschlagen"))

    def test_cancelling_writes_off_the_flasks(self) -> None:
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        warned = self.change(order, cancelled="on")
        self.assertEqual(warned.status_code, 200)
        confirm = page(warned).find(
            "input", name="confirm_flasks").get("value")
        done = self.change(order, cancelled="on", confirm_flasks=confirm)
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.note),
                         ("disposal", f"Auftrag {order.number} verworfen"))

    def test_stored_vessels_are_left(self) -> None:
        order = self.running()
        batch = make_product_batch(order, "2", "g", flask=True)
        transfer(self.kl, batch.vessels.get(), amount=Decimal("1.95"),
                 location=make_place("shelf"))
        stored = make_vessel(self.kl, batch, unit="g", amount="1",
                             location="shelf")
        self.change(order, ended="2025-03-04")
        stored.refresh_from_db()
        self.assertEqual(stored.amount, Decimal("1000"))

    def test_a_refused_save_keeps_the_flask(self) -> None:
        """Scenario: A refused save keeps the flask."""
        order = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("Acetophenone"),
            run=run_of(order.stages.get(position=1)))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        done = self.change(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        self.assertIn("ended", context_form(done).errors)
        order.refresh_from_db()
        self.assertEqual((order.state, order.ended), ("running", None))
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)

    def test_a_save_that_does_not_close_the_order_keeps_the_flask(
            self) -> None:
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        self.change(order, note="Notiz")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))


class BatchBoundStages(FormCase):
    """Requirement: Order record and Order forms (the substance, the
    sequence, the start step and the steps total of an order whose stages
    made a batch or took a withdrawal)."""

    def test_the_substance_is_fixed_once_a_stage_made_a_batch(self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=2)
        aspirin = substance_for("Aspirin")
        probe = substance_for("Probe")
        self.assertEqual(self.change(order, substance=str(aspirin.pk)
                                     ).status_code, 302)
        order.refresh_from_db()
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=1)))
        done = self.change(order, substance=str(probe.pk))
        self.assertEqual(done.status_code, 200)
        self.assertIn("substance", context_form(done).errors)
        order.refresh_from_db()
        self.assertEqual(order.substance, aspirin)
        self.assertEqual(self.change(order, note="Notiz").status_code, 302)

    def test_the_total_cannot_remove_a_stage_whose_run_made_a_batch(
            self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=3)
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=3)))
        self.refused(self.change(order, steps_total="2"), "steps_total")
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 3)

    def test_the_total_cannot_remove_a_stage_whose_run_took_a_withdrawal(
            self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=3)
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        make_withdrawal(self.kl, vessel,
                        run_of(order.stages.get(position=3)), "0.5")
        self.refused(self.change(order, steps_total="2"), "steps_total")
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 3)

    def test_the_total_may_remove_stages_whose_runs_did_nothing(
            self) -> None:
        order = make_order(self.kl, "Probe", started=past(1), stages=3)
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=1)))
        done = self.change(order, steps_total="1")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 1)

    def test_the_sequence_is_fixed_once_a_stage_made_a_batch(self) -> None:
        """Requirement: Order record (a sequence changes only while no
        stage has made a batch or taken a withdrawal)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        first = order.stages.get(position=1)
        make_batch(self.kl, substance=first.products()[0],
                   run=run_of(first))
        before = order_stages(order)
        for fields in ({"sequence": "SEQ-0001"},
                       {"sequence": "", "steps_total": "2"}):
            with self.subTest(**fields):
                self.refused(self.change(self.only_order(), **fields),
                             "sequence")
                self.assertEqual(order_stages(self.only_order()), before)
        self.assertEqual(self.only_order().sequence.key, "SEQ-0002")

    def test_the_start_step_is_fixed_once_a_stage_made_a_batch(self) -> None:
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        first = order.stages.get(position=1)
        batch = make_batch(self.kl, substance=first.products()[0],
                           run=run_of(first))
        make_vessel(self.kl, batch, amount="1")
        done = self.change(self.only_order(), start_step="2")
        self.assertEqual(done.status_code, 200)
        self.assertEqual(self.only_order().start_step, 1)

    def test_a_sequence_is_fixed_once_a_stage_took_a_withdrawal(self) -> None:
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        make_withdrawal(self.kl, vessel,
                        run_of(order.stages.get(position=2)), "0.5")
        self.refused(self.change(order, sequence="SEQ-0001"), "sequence")
        self.assertEqual(self.only_order().sequence.key, "SEQ-0002")

    def test_a_save_that_leaves_the_plan_may_follow_a_batch(self) -> None:
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        self.client.post(order_url(order, "start"))
        order.refresh_from_db()
        first = order.stages.get(position=1)
        make_batch(self.kl, substance=first.products()[0],
                   run=run_of(first))
        done = self.change(self.only_order(), note="Notiz")
        self.assertEqual(done.status_code, 302)


class FailedOrderTests(FormCase):
    """Requirement: Order forms (failed, on the edit form only) and Order
    record."""

    def running(self, **fields) -> Order:
        return make_order(self.kl, "Aspirin", started=past(1), stages=2,
                          **fields)

    def test_an_order_is_failed_through_the_form(self) -> None:
        order = self.running()
        done = self.change(order, ended="2025-03-04", failed="on")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        order.refresh_from_db()
        self.assertEqual((order.state, order.ended), ("failed", past(4)))
        self.assertFalse(order.needs_follow_up)
        text = page(self.client.get(order_url(order))).text()
        self.assertIn("Fehlgeschlagen", text)

    def test_a_failed_order_needs_no_product_batch(self) -> None:
        """Requirement: Order record (an order that is ended and has not
        failed has a product batch)."""
        order = self.running()
        self.change(order, ended="2025-03-04", failed="on")
        order = Order.objects.get(pk=order.pk)
        done = self.change(order, note="Notiz")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.note, order.state), ("Notiz", "failed"))

    def test_an_order_with_a_product_batch_cannot_be_marked_failed(
            self) -> None:
        """Requirement: Order record (a failed order has no product
        batch)."""
        order = self.running()
        make_product_batch(order)
        done = self.change(order, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 200)
        self.assertTrue(context_form(done).errors)
        order.refresh_from_db()
        self.assertEqual((order.failed, order.ended), (False, None))
        self.assertEqual(order.history.count(), 1)

    def test_a_batch_of_an_intermediate_does_not_stop_a_failure(
            self) -> None:
        order = self.running()
        make_batch(self.kl, substance=substance_for("Probe"),
                   run=run_of(order.stages.get(position=1)))
        done = self.change(order, ended="2025-03-04", failed="on")
        self.assertEqual(done.status_code, 302)

    def test_the_flag_can_be_turned_off(self) -> None:
        order = self.running()
        self.change(order, ended="2025-03-04", failed="on")
        order = Order.objects.get(pk=order.pk)
        data = edit_data(order, ended="")
        del data["failed"]
        self.assertEqual(self.client.post(
            order_url(order, "edit"), data).status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.failed, order.state), (False, "running"))


class LabMadeTests(TestCase):
    """Requirement: Order forms (lab-made substances without the
    synthesised group)."""

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL")
        self.client.force_login(self.kl)

    def _options(self, query: str = "") -> tuple[Any, dict[str, Any]]:
        root = page(self.client.get(f"{NEW}{query}"))
        select = root.find("select", name="substance")
        return root, {o.get("value"): o for o in select.find_all("option")
                      if o.get("value")}

    def test_synthesised_group_alone_is_not_lab_made(self) -> None:
        synthesised = make_group("Synthesised")
        intermediates = make_group("Intermediates", parent=synthesised)
        make_substance("Group only root", group=synthesised)
        make_substance("Group only child", group=intermediates)
        root, options = self._options()
        self.assertIsNone(root.find("input", name="show_all"))
        for opt in options.values():
            self.assertNotIn("data-lab-made", opt.attrs)

    def test_lab_made_marks_article_product_and_made_batch(self) -> None:
        from vocabulary.models import ReactionType
        synthesised = make_group("Synthesised")
        reagents = make_group("Reagents")
        ReactionType.objects.get_or_create(label="Acylation")

        with_article = make_substance("With article", group=reagents)
        make_article(with_article, "CH-0901")

        with_product = make_substance("With product", group=reagents)
        active = make_procedure("OSDB-0901")
        active_entry = make_entry(active, "a >> b", position=1)
        make_entry_substance(active_entry, with_product, "product", 1)

        with_made_batch = make_substance("With made batch", group=reagents)
        make_batch(self.kl, substance=with_made_batch, source="made")

        in_synth_only = make_substance("In synth only", group=synthesised)
        make_batch(self.kl, substance=in_synth_only, source="bought")
        withdrawn_proc = make_procedure("OSDB-0902", withdrawn=True)
        e_wproc = make_entry(withdrawn_proc, "a >> b", position=1)
        make_entry_substance(e_wproc, in_synth_only, "product", 1)
        withdrawn_entry = make_entry(active, "c >> d", position=2,
                                     withdrawn=True)
        make_entry_substance(withdrawn_entry, in_synth_only, "product", 1)

        root, options = self._options()
        for sub in (with_article, with_product, with_made_batch):
            self.assertEqual(options[str(sub.pk)].get("data-lab-made"), "1")
        self.assertNotIn("data-lab-made", options[str(in_synth_only.pk)].attrs)
        self.assertEqual(field_value(root, "show_all"), "")

        initial_other, _ = self._options(f"?substance={in_synth_only.pk}")
        self.assertEqual(field_value(initial_other, "show_all"), "on")


class ReplanningTests(FormCase):
    """Replanning guards and stage-work preservation (task-tracker: Order
    record, Order forms)."""

    def test_stages_added_to_an_ended_order_are_finished(self) -> None:
        """Requirement: Order record (a save that leaves an order ended
        finishes its stages)."""
        order = make_order(self.kl, started=past(2), stages=2, done=2)
        make_product_batch(order)
        self.assertEqual(self.change(order, ended=str(past(3))).status_code,
                         302)
        done = self.change(self.only_order(), steps_total="3")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            [stage.status for stage in
             self.only_order().stages.order_by("position")],
            ["done", "done", "done"])

    def test_replanning_keeps_stage_work(self) -> None:
        """Scenario: Replanning keeps stage work."""
        from tasks.models import ChecklistItem, Task
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        asa = substance_for("Acetylsalicylic acid")
        self.assertEqual(
            self.create(substance=str(asa.pk), route="sequence",
                        sequence="SEQ-0001", start_step="1").status_code,
            302)
        order = self.only_order()
        stage2 = order.stages.get(position=2)
        analytics = add_task(order, "analytics", stage=stage2)
        item = ChecklistItem.objects.create(
            task=analytics, text="1H-NMR", position=1)

        done = self.change(order, start_step="2")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.stages.count(), 1)
        new_stage = order.stages.get(position=1)
        analytics.refresh_from_db()
        self.assertEqual(analytics.stage, new_stage)
        item.refresh_from_db()
        self.assertEqual(item.task, analytics)
        self.assertIsNone(item.stage_id)

        item.done_on = past(2)
        item.done_by = self.kl
        item.save()
        self.refused(self.change(order, start_step="1"))
        order.refresh_from_db()
        self.assertEqual(order.start_step, 2)
        self.assertEqual(order.stages.count(), 1)

        item.done_on = None
        item.done_by = None
        item.save()
        self.refused(self.change(order, sequence="", steps_total=""))
        order.refresh_from_db()
        self.assertEqual(order.stages.count(), 1)
        self.assertEqual(Task.objects.get(pk=analytics.pk).stage, new_stage)

    def test_replanning_refused_while_a_stage_is_not_open(self) -> None:
        from tasks.models import Stage
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        for status in ("in_progress", "waiting", "done", "failed", "skipped"):
            with self.subTest(status=status):
                Order.objects.all().delete()
                self.create(sequence="SEQ-0001")
                order = self.only_order()
                stage = order.stages.get(position=1)
                stage.status = status
                if status == "done":
                    stage.done_on = past(2)
                stage.save()
                self.refused(self.change(order, start_step="2"))
                self.refused(self.change(order, sequence="", steps_total="1"))
                self.assertEqual(order.stages.count(), 2)
                self.assertEqual(Stage.objects.get(pk=stage.pk).status,
                                 status)

    def test_replanning_refused_for_non_open_task_or_ticked_stage_item(
            self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Acetylsalicylic acid", stages=2)
        stage1, stage2 = order.stages.order_by("position")
        sub = add_task(order, "analytics", stage=stage2, status="in_progress")
        self.refused(self.change(order, steps_total="1"))
        self.refused(self.change(order, sequence="SEQ-0001"))
        self.assertEqual(order.stages.count(), 2)

        sub.status = "open"
        sub.save()
        chk = ChecklistItem.objects.create(
            stage=stage2, text="Check", position=1,
            done_on=past(2), done_by=self.kl)
        self.refused(self.change(order, steps_total="1"))
        self.refused(self.change(order, sequence="SEQ-0001"))
        self.assertEqual(order.stages.count(), 2)
        chk.done_on = None
        chk.done_by = None
        chk.save()
        self.assertEqual(self.change(order, steps_total="1").status_code, 302)
        sub.refresh_from_db()
        self.assertEqual(sub.stage, stage1)

    def test_removing_trailing_stages_moves_work_to_new_last_stage(
            self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Probe", stages=3)
        stage1, stage2, stage3 = order.stages.order_by("position")
        kept = add_task(order, "report", stage=stage2)
        moved_sub = add_task(order, "analytics", stage=stage3)
        moved_chk = ChecklistItem.objects.create(
            stage=stage3, text="Stage 3 check", position=1)
        done = self.change(order, steps_total="2")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(order.stages.count(), 2)
        kept.refresh_from_db()
        moved_sub.refresh_from_db()
        moved_chk.refresh_from_db()
        self.assertEqual(kept.stage, stage2)
        self.assertEqual(moved_sub.stage, stage2)
        self.assertEqual(moved_chk.stage, stage2)

    def test_removing_every_stage_is_refused_with_stage_checklist_item(
            self) -> None:
        from tasks.models import ChecklistItem
        order = make_order(self.kl, "Probe", stages=1)
        stage1 = order.stages.get()
        ChecklistItem.objects.create(stage=stage1, text="Open check",
                                     position=1)
        self.refused(self.change(order, steps_total=""), "steps_total")
        self.assertEqual(order.stages.count(), 1)


class RunPlanningTests(FormCase):
    """Runs of the stages a save plans (task-tracker: Order record, Order
    forms)."""

    def runs(self, stage: Any) -> list[Any]:
        return list(stage.tasks.filter(kind="run").order_by("position"))

    def assertEmptyRun(self, run: Any) -> None:
        self.assertEqual(
            (run.status, run.title, run.assignee_id, run.note,
             run.journal_entry_id, run.parent_id),
            ("open", "", None, "", None, None))
        self.assertEqual(run.batches.count(), 0)
        self.assertEqual(run.withdrawals.count(), 0)
        self.assertEqual(run.children.count(), 0)
        self.assertEqual(run.checklist.count(), 0)

    def test_every_stage_a_save_adds_gets_one_open_run(self) -> None:
        """Requirement: Order record (every stage a save adds gets one
        run)."""
        order = make_order(self.kl)
        self.change(order, steps_total="3")
        order = self.only_order()
        for stage in order.stages.order_by("position"):
            with self.subTest(position=stage.position):
                (run,) = self.runs(stage)
                self.assertEmptyRun(run)

    def test_the_stages_of_a_sequence_get_a_run_each(self) -> None:
        """Scenario: Steps from a sequence (each holding one `open`
        run)."""
        self.create(sequence="SEQ-0002")
        order = self.only_order()
        stages = list(order.stages.order_by("position"))
        self.assertEqual(len(stages), 2)
        for stage in stages:
            (run,) = self.runs(stage)
            self.assertEmptyRun(run)

    def test_a_stage_added_later_gets_a_run_the_others_keep_theirs(
            self) -> None:
        order = make_order(self.kl)
        self.change(order, steps_total="2")
        order = self.only_order()
        before = {stage.position: [r.pk for r in self.runs(stage)]
                  for stage in order.stages.all()}
        self.change(order, steps_total="4")
        after = {stage.position: [r.pk for r in self.runs(stage)]
                 for stage in self.only_order().stages.all()}
        self.assertEqual({k: v for k, v in after.items() if k <= 2}, before)
        self.assertEqual([len(after[3]), len(after[4])], [1, 1])

    def test_a_save_adds_no_run_to_a_stage_that_holds_none(self) -> None:
        """Requirement: Tasks of an order (a stage may hold none)."""
        order = make_order(self.kl)
        self.change(order, steps_total="2")
        order = self.only_order()
        for run in self.runs(order.stages.get(position=1)):
            run.delete()
        self.change(order, note="Notiz")
        self.change(self.only_order(), steps_total="3")
        order = self.only_order()
        self.assertEqual(
            [len(self.runs(stage))
             for stage in order.stages.order_by("position")], [0, 1, 1])

    def test_setting_a_sequence_gives_each_stage_a_run(self) -> None:
        order = make_order(self.kl, "Acetylsalicylic acid", started=past(1))
        self.assertEqual(
            self.change(order, sequence="SEQ-0001").status_code, 302)
        stages = list(self.only_order().stages.order_by("position"))
        self.assertEqual(len(stages), 2)
        for stage in stages:
            (run,) = self.runs(stage)
            self.assertEmptyRun(run)

    def test_empty_runs_go_with_their_stage(self) -> None:
        """Scenario: Empty runs go with their stage."""
        from tasks.models import Task
        order = make_order(self.kl)
        self.change(order, steps_total="3")
        order = self.only_order()
        first, second, third = order.stages.order_by("position")
        run_of(second, journal_entry="AE-1/9")
        gone = self.runs(third)[0]
        done = self.change(order, steps_total="2")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_order().stages.count(), 2)
        self.assertFalse(Task.objects.filter(pk=gone.pk).exists())
        self.assertEqual(
            Task.objects.filter(order=order, kind="run").count(), 2)
        self.refused(self.change(self.only_order(), steps_total="1"),
                     "steps_total")
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_empty_runs_do_not_keep_the_total_from_reaching_zero(
            self) -> None:
        """Requirement: Order record (an empty run is not a task that keeps
        the stages total from reaching zero)."""
        from tasks.models import Task
        order = make_order(self.kl)
        self.change(order, steps_total="2")
        order = self.only_order()
        done = self.change(order, steps_total="")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_order().stages.count(), 0)
        self.assertEqual(Task.objects.filter(order=order).count(), 0)

    def test_a_run_with_content_keeps_the_total_from_reaching_zero(
            self) -> None:
        """Requirement: Order record (an empty run is an `open` run
        without title, assignee or note, entry, batch, withdrawal, task or
        checklist item)."""
        from tasks.models import ChecklistItem, Task
        contents = {
            "a title": lambda run: Task.objects.filter(pk=run.pk).update(
                title="Vorversuch"),
            "an assignee": lambda run: Task.objects.filter(
                pk=run.pk).update(assignee=self.ae),
            "a note": lambda run: Task.objects.filter(pk=run.pk).update(
                note="Notiz"),
            "an entry": lambda run: run_of(
                run.stage, journal_entry="AE-1/9"),
            "a batch": lambda run: make_batch(
                self.kl, substance=substance_for("Probe"), run=run),
            "a task": lambda run: add_task(
                run.order, "other", parent=run, title="Extra"),
            "a checklist item": lambda run: ChecklistItem.objects.create(
                task=run, text="Prüfen", position=1),
            "a waiting state": lambda run: Task.objects.filter(
                pk=run.pk).update(status="waiting"),
        }
        for name, give in contents.items():
            with self.subTest(content=name):
                order = make_order(self.kl)
                self.change(order, steps_total="1")
                run = self.runs(order.stages.get())[0]
                give(run)
                self.refused(self.change(order, steps_total=""),
                             "steps_total")
                self.assertEqual(order.stages.count(), 1)

    def test_a_run_with_content_goes_to_the_new_last_stage(self) -> None:
        """Requirement: Order record (the tasks of a stage that no longer
        exists go to the new last stage, except its empty runs)."""
        from tasks.models import Task
        order = make_order(self.kl)
        self.change(order, steps_total="3")
        order = self.only_order()
        first, second, third = order.stages.order_by("position")
        titled = self.runs(third)[0]
        Task.objects.filter(pk=titled.pk).update(title="Vorversuch")
        child = add_task(order, "analytics", parent=titled)
        plain = self.runs(second)[0]
        done = self.change(order, steps_total="2")
        self.assertEqual(done.status_code, 302)
        titled.refresh_from_db()
        child.refresh_from_db()
        self.assertEqual((titled.stage, titled.title), (second, "Vorversuch"))
        self.assertEqual(child.parent, titled)
        self.assertEqual(
            sorted(r.pk for r in self.runs(second)),
            sorted([plain.pk, titled.pk]))

    def test_a_stage_with_a_run_that_is_not_open_cannot_be_removed(
            self) -> None:
        """Requirement: Order record (a save that would remove a stage is
        refused while a task under it is not `open`)."""
        from tasks.models import Task
        order = make_order(self.kl)
        self.change(order, steps_total="2")
        order = self.only_order()
        run = self.runs(order.stages.get(position=2))[0]
        Task.objects.filter(pk=run.pk).update(status="waiting")
        self.refused(self.change(order, steps_total="1"), "steps_total")
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_a_run_that_is_not_open_blocks_replanning(self) -> None:
        """Requirement: Order record (a save that would plan the stages
        anew is refused while a task under a stage is not `open`)."""
        from tasks.models import Task
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        run = self.runs(order.stages.get(position=1))[0]
        Task.objects.filter(pk=run.pk).update(status="waiting")
        self.refused(self.change(order, start_step="2"))
        self.refused(self.change(order, sequence="", steps_total="1"))
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_a_task_of_a_run_that_is_not_open_blocks_replanning(
            self) -> None:
        """Requirement: Order record (a save that would plan the stages
        anew, or remove a stage, is refused while a task under it holds
        a task that is not `open`)."""
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        run = self.runs(order.stages.get(position=2))[0]
        add_task(order, "analytics", parent=run, status="in_progress")
        self.refused(self.change(order, start_step="2"))
        self.refused(self.change(order, sequence="", steps_total="1"))
        self.assertEqual(self.only_order().stages.count(), 2)

    def test_replanning_removes_the_empty_runs_of_stages_that_go(
            self) -> None:
        from tasks.models import Task
        make_vessel(self.kl, substance=substance_for("Salicylic acid"),
                    amount="1")
        self.create(sequence="SEQ-0001")
        order = self.only_order()
        gone = self.runs(order.stages.get(position=2))[0]
        kept = self.runs(order.stages.get(position=1))[0]
        self.assertEqual(self.change(order, start_step="2").status_code, 302)
        self.assertFalse(Task.objects.filter(pk=gone.pk).exists())
        self.assertTrue(Task.objects.filter(pk=kept.pk).exists())

    def test_a_stage_whose_run_took_a_withdrawal_is_never_removed(
            self) -> None:
        """Requirement: Order record (a stage one of whose runs has taken
        a withdrawal is never removed)."""
        order = make_order(self.kl)
        self.change(order, steps_total="2")
        order = self.only_order()
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2")
        make_withdrawal(self.kl, vessel, self.runs(
            order.stages.get(position=2))[0], "0.5")
        self.refused(self.change(order, steps_total="1"), "steps_total")
        self.refused(self.change(order, steps_total=""), "steps_total")
        self.assertEqual(self.only_order().stages.count(), 2)


class ClosureAndFillingSubstanceTests(FormCase):
    """Closure to ended finishes unfinished stages; substance is fixed
    while an ``Abfüllen`` names an item (task-tracker: Order record, Order
    forms, Orders in the admin)."""

    def test_closure_to_ended_through_edit_form_finishes_unfinished_stages(
            self) -> None:
        order = make_order(self.kl, "CH-0012", started=past(1), stages=3)
        stage1, stage2, stage3 = order.stages.order_by("position")
        stage1.status = "skipped"
        stage1.save()
        stage2.status = "in_progress"
        stage2.save()
        make_product_batch(order)
        with frozen(berlin(2026, 11, 4)):
            done = self.change(order, ended="2026-11-04")
        self.assertEqual(done.status_code, 302)
        stages = list(order.stages.order_by("position"))
        self.assertEqual([s.status for s in stages],
                         ["skipped", "done", "done"])
        self.assertEqual([s.done_on for s in stages],
                         [None, date(2026, 11, 4), date(2026, 11, 4)])

    def test_substance_is_fixed_while_an_abfuellen_names_an_item(self) -> None:
        cinnamic = substance_for("CH-0012")
        aspirin = substance_for("Aspirin")
        item = make_item(self.kl, "CH-0012", substance=cinnamic)
        order = make_order(self.kl, cinnamic, started=past(1), stages=1)
        stage = order.stages.get()
        add_task(order, "filling", stage=stage, item=item, count=5)

        self.refused(self.change(order, substance=str(aspirin.pk)),
                     "substance")
        order.refresh_from_db()
        self.assertEqual(order.substance, cinnamic)
