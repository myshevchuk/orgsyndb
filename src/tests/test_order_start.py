"""Tests of the stage an order starts at and the substance it makes
(task-tracker: Order record, Order forms, Order page, Orders in the
admin)."""

from datetime import date
from typing import Any

from django.db import models
from django.test import override_settings

from tasks.models import Order

from . import (NOT_IN_COLLECTION, context_form, demo_substance, done_run,
               field_value, make_order, make_user, make_vessel,
               make_withdrawal, order_form_data, order_stages, order_url, page,
               past, run_of, stage_items, substance_for)
from .collection_support import (add_longer_sequences, retarget_seq_0993,
                                 shorten_seq_0993, withdraw)
from .journal_support import run_journal_url
from .order_support import (NEW, OrderCase, add_free_stages, radio_value,
                            stages_of)

ASA = "Acetylsalicylic acid"
CINNAMIC = "(E)-Cinnamic acid"
THREE = [("OSDB-0990", 1), ("OSDB-0007", 1), ("OSDB-0008", 1)]


def sid(name: str) -> str:
    """The ID (as text) of the saved substance named ``name``."""
    return str(demo_substance(name).pk)


class StartCase(OrderCase):
    """The order case with the base collection and ``longer`` sequences:
    ``SEQ-0001`` of two stages makes ``Acetylsalicylic acid``, and
    ``SEQ-0993`` of three stages and ``SEQ-0994`` of two make
    ``(E)-Cinnamic acid``. ``kl`` is signed in; a form that names a
    sequence without a substance names its target."""

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        add_longer_sequences()

    def entries(self, order: Order) -> list[tuple[str, int] | None]:
        return [entry for entry, _done in order_stages(order)]

    def refused(self, response: Any, *fields: str) -> None:
        """The form is shown again with an error at one of FIELDS."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(any(name in errors for name in fields),
                        f"no error at {fields}: {sorted(errors)}")

    def stock(self, name: str, amount: str = "1") -> Any:
        """An open vessel of the demo substance ``name``."""
        return make_vessel(self.kl, substance=demo_substance(name),
                           amount=amount)

    def followed(self, sequence: str = "SEQ-0993", start_step: str = "",
                 **fields: str) -> Order:
        """The only order, made through the form."""
        done = self.create(sequence=sequence, start_step=start_step,
                           **fields)
        self.assertEqual(done.status_code, 302)
        return self.only_order()


class RecordTests(StartCase):

    def test_the_field_is_a_positive_integer_that_is_1_by_default(
            self) -> None:
        """Requirement: Order record (`start_step`, from 1, and 1 for a
        order without a sequence)."""
        field = Order._meta.get_field("start_step")
        self.assertIsInstance(field, (models.PositiveIntegerField,
                                      models.PositiveSmallIntegerField))
        self.assertEqual(field.default, 1)
        self.assertEqual(make_order(self.kl).start_step, 1)

    def test_an_order_that_starts_at_the_second_stage(self) -> None:
        """Scenario: An order that starts at the second stage."""
        self.stock("Salicylic acid")
        done = self.create(substance=sid(ASA), sequence="SEQ-0001",
                           start_step="2")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.start_step, 2)
        self.assertEqual(order_stages(order),
                         [(("OSDB-0002", 1), None)])
        self.assertEqual([s.position for s in stages_of(order)], [1])

    def test_the_stages_are_the_sequences_from_the_start(self) -> None:
        """Requirement: Order record (the order's stages become one per
        step of the sequence from `start_step` on, in its order)."""
        self.stock("Benzaldehyde")
        self.stock("Ethyl (E)-cinnamate")
        wanted = {"": THREE, "1": THREE, "2": THREE[1:], "3": THREE[2:]}
        for start, entries in wanted.items():
            with self.subTest(start_step=start):
                Order.objects.all().delete()
                order = self.followed(start_step=start)
                self.assertEqual(self.entries(order), entries)
                self.assertEqual([s.position for s in stages_of(order)],
                                 list(range(1, len(entries) + 1)))
                self.assertEqual(order.start_step, int(start or 1))

    def test_the_last_stage_may_be_the_start(self) -> None:
        """Requirement: Order record (`start_step` at most the number of
        stages)."""
        self.stock("Salicylic acid")
        order = self.followed("SEQ-0001", "2", substance=sid(ASA))
        self.assertEqual(order.stages.count(), 1)

    def test_the_steps_total_is_ignored_with_a_sequence(self) -> None:
        """Requirement: Order forms (with a sequence the field is
        ignored)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2", steps_total="7")
        self.assertEqual(order.stages.count(), 2)

    def test_the_start_step_is_ignored_without_a_sequence(self) -> None:
        """Requirement: Order forms (ignored without a sequence); Order
        record (1 for an order without a sequence)."""
        done = self.create(start_step="3")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.start_step, 1)
        self.assertEqual(order_stages(order), [])
        add_free_stages(self.client, order, 2)
        self.assertEqual(
            self.change(order, start_step="3", note="x").status_code, 302)
        order = self.only_order()
        self.assertEqual(order.start_step, 1)
        self.assertEqual(order_stages(order), [(None, None)] * 2)

    def test_the_stages_done_count_the_stages_from_the_start(self) -> None:
        """Requirement: Order record (progress counts the stages from the
        start)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        self.client.post(order_url(order, "start"))
        first = stages_of(order)[0]
        done_run(first)
        done = self.client.post(
            f"/orders/{order.number}/stages/{first.pk}/done/")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(
            [stage.done_on is not None for stage in stages_of(order)],
            [True, False])
        self.assertEqual(order.progress, 50)


class StartStepRuleTests(StartCase):
    """The range of the start step and the sequence's target."""

    def test_a_start_step_beyond_the_sequence(self) -> None:
        """Scenario: A start step beyond the sequence."""
        done = self.create(substance=sid(ASA), sequence="SEQ-0001",
                           start_step="3")
        self.refused(done, "start_step")
        self.assertEqual(Order.objects.count(), 0)

    def test_a_start_step_that_is_no_stage(self) -> None:
        """Requirement: Order forms (start step, a whole number, from
        1)."""
        for text in ("0", "-1", "two", "1.5"):
            with self.subTest(start_step=text):
                done = self.create(sequence="SEQ-0993", start_step=text)
                self.refused(done, "start_step")
                self.assertEqual(Order.objects.count(), 0)

    def test_a_sequence_of_another_target(self) -> None:
        """Scenario: A sequence of another target."""
        done = self.create(substance=sid(CINNAMIC), sequence="SEQ-0001")
        self.refused(done, "sequence")
        self.assertEqual(Order.objects.count(), 0)

    def test_the_target_rule_holds_for_every_sequence(self) -> None:
        """Requirement: Order record (its target is the order's
        substance)."""
        for sequence, substance in (("SEQ-0001", "Aspirin"),
                                    ("SEQ-0002", ASA),
                                    ("SEQ-0993", ASA),
                                    ("SEQ-0994", "Aspirin")):
            with self.subTest(sequence=sequence, substance=substance):
                self.refused(self.create(substance=sid(substance),
                                         sequence=sequence), "sequence")
        self.assertEqual(Order.objects.count(), 0)

    def test_the_target_of_the_sequence_is_accepted(self) -> None:
        """Requirement: Order record (its target is the order's
        substance)."""
        for sequence, substance in (
                ("SEQ-0001", ASA),
                ("SEQ-0002", "1-(Biphenyl-4-yl)ethanol"),
                ("SEQ-0993", CINNAMIC),
                ("SEQ-0994", CINNAMIC)):
            with self.subTest(sequence=sequence):
                done = self.create(substance=sid(substance),
                                   sequence=sequence)
                self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.count(), 4)

    def test_a_sequence_posted_on_edit_of_plain_order_is_ignored(
            self) -> None:
        """Requirement: Order record (`sequence` chosen when created and not
        changed afterwards); Order forms (ignores a posted sequence)."""
        order = make_order(self.kl, "Aspirin", stages=2)
        done = self.change(order, sequence="SEQ-0001", note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertIsNone(order.sequence)
        self.assertEqual(order.note, "Bleibt")
        self.assertEqual(order.stages.count(), 2)

    def test_posting_another_sequence_on_edit_is_ignored(self) -> None:
        """Requirement: Order forms (ignores a posted sequence)."""
        order = self.followed()
        done = self.change(order, sequence="SEQ-0001", note="Neu")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0993")
        self.assertEqual(order.note, "Neu")
        self.assertEqual(self.entries(order), THREE)

    def test_a_substance_changed_away_from_the_target(self) -> None:
        """Requirement: Order forms (edit form holds no substance on a
        sequenced order and ignores a posted substance)."""
        order = self.followed()
        edit_root = page(self.client.get(order_url(order, "edit")))
        self.assertIsNone(edit_root.find(("select", "input"),
                                         name="substance"))
        done = self.change(order, substance=sid("Aspirin"), note="Neu")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.substance.name, CINNAMIC)
        self.assertEqual(order.note, "Neu")
        self.assertEqual(self.entries(order), THREE)

    def test_a_substance_may_change_on_an_order_without_a_sequence(
            self) -> None:
        """Requirement: Order record (an order without a sequence makes any
        substance)."""
        order = make_order(self.kl, "Aspirin", stages=1)
        done = self.change(order, substance=sid(CINNAMIC))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.only_order().substance.name, CINNAMIC)

    def test_the_range_is_not_checked_without_a_sequence(self) -> None:
        """Requirement: Order forms (a start step above the sequence's
        number of stages, on a save that plans the stages anew)."""
        done = self.create(start_step="99")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.start_step, 1)
        self.assertEqual(
            self.change(order, start_step="99", note="x").status_code, 302)
        self.assertEqual(self.only_order().start_step, 1)


class ChangingTheStartTests(StartCase):
    """A save that changes the start step plans the stages anew, under
    the rules for changing the sequence."""

    def booked(self, order: Order) -> Any:
        """The first stage of ORDER, with a batch it made."""
        first = stages_of(order)[0]
        make_vessel(self.kl, substance=first.products()[0], source="made",
                    run=run_of(first), unit="g", amount="2", flask=True)
        return first

    def test_changing_the_start_step_replaces_the_stages(self) -> None:
        """Requirement: Order record (a save that changes `start_step`
        plans the stages anew)."""
        self.stock("Benzaldehyde")
        self.stock("Ethyl (E)-cinnamate")
        order = self.followed(start_step="3")
        done = self.change(order, start_step="2")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.start_step, 2)
        self.assertEqual(order_stages(order), [
            (("OSDB-0007", 1), None),
            (("OSDB-0008", 1), None)])
        self.change(order, start_step="1")
        order = self.only_order()
        self.assertEqual((order.start_step, self.entries(order)),
                         (1, THREE))

    def test_clearing_the_sequence_on_edit_is_ignored(self) -> None:
        """Requirement: Order record (`sequence` not changed afterwards);
        Order forms (ignores a posted sequence or steps total)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        done = self.change(order, sequence="", steps_total="3")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.sequence.key, "SEQ-0993")
        self.assertEqual(order.start_step, 2)
        self.assertEqual(self.entries(order), THREE[1:])

    def test_a_start_step_changed_beyond_a_shorter_sequence(self) -> None:
        """Requirement: Order forms (a start step above the sequence's
        number of stages, on a save that plans the stages anew)."""
        order = self.followed()
        shorten_seq_0993()
        self.refused(self.change(order, start_step="3"), "start_step")
        order = self.only_order()
        self.assertEqual((order.start_step, self.entries(order)),
                         (1, THREE))

    def test_no_change_of_the_start_step_with_a_stage_done(self) -> None:
        """Requirement: Order forms (a start step changed on an order with
        a stage done)."""
        self.stock("Benzaldehyde")
        order = self.followed()
        first = stages_of(order)[0]
        first.status = "done"
        first.done_on = date(2025, 3, 2)
        first.save()
        before = order_stages(order)
        self.refused(self.change(order, start_step="2"), "start_step")
        order = self.only_order()
        self.assertEqual((order.start_step, order_stages(order)), (1, before))

    def test_start_step_only_while_planned(self) -> None:
        """Scenario: The start step only while planned."""
        from . import berlin, frozen, past
        self.stock("Salicylic acid")
        order = self.followed("SEQ-0001", "1", substance=sid(ASA))
        order.started = past(2)
        order.save(update_fields=["started"])
        before = order_stages(order)

        with frozen(berlin(2026, 11, 4)):
            yesterday = date(2026, 11, 3)
            done = self.change(order, start_step="2",
                               started=yesterday.isoformat())
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.start_step, 1)
        self.assertEqual(order_stages(order), before)
        self.assertEqual(order.started, yesterday)
        newest = order.history.first()
        self.assertEqual(newest.started, yesterday)

    def test_no_change_with_a_batch_made(self) -> None:
        """Requirement: Order record (a save may change `start_step` only
        while no stage has made a batch)."""
        self.stock("Benzaldehyde")
        order = self.followed()
        self.booked(order)
        self.refused(self.change(order, start_step="2"), "start_step")
        order = self.only_order()
        self.assertEqual((order.start_step, self.entries(order)),
                         (1, THREE))

    def test_no_change_with_a_withdrawal_taken(self) -> None:
        """Requirement: Order record (a save may change `start_step` only
        while no stage has taken a withdrawal)."""
        self.stock("Benzaldehyde")
        order = self.followed()
        vessel = make_vessel(
            self.kl, substance=stages_of(order)[1].substrates()[0],
            unit="g", amount="5")
        make_withdrawal(self.kl, vessel, run_of(stages_of(order)[1]), "1")
        self.refused(self.change(order, start_step="2"), "start_step")
        self.assertEqual(self.only_order().start_step, 1)

    def test_no_change_with_a_journal_entry_named(self) -> None:
        """Requirement: Order forms (a start step changed on an order with
        a run naming a journal entry)."""
        self.stock("Benzaldehyde")
        order = self.followed()
        done = self.client.post(run_journal_url(run_of(stages_of(order)[0])),
                                {"journal_entry": "AE-1/9"})
        self.assertEqual(done.status_code, 302)
        self.refused(self.change(order, start_step="2"), "start_step")
        self.assertEqual(self.only_order().start_step, 1)

    def test_a_start_step_kept_is_no_change(self) -> None:
        """Requirement: Order record (a save that leaves `sequence` and
        `start_step` as they were leaves the stages)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        self.client.post(order_url(order, "start"))
        first = stages_of(order)[0]
        done_run(first)
        self.assertEqual(
            self.client.post(f"/orders/{order.number}/stages/{first.pk}/done/"
                             ).status_code, 302)
        before = order_stages(order)
        done = self.change(order, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual(order_stages(order), before)
        self.assertEqual((order.start_step, order.note), (2, "Nur eine Notiz"))

    def test_a_plan_outlives_a_shorter_sequence(self) -> None:
        """Scenario: A plan outlives a shorter sequence."""
        self.stock("Ethyl (E)-cinnamate")
        order = self.followed(start_step="3")
        before = order_stages(order)
        self.assertEqual(self.entries(order), THREE[2:])
        shorten_seq_0993()
        shown = self.client.get(order_url(order, "edit"))
        self.assertEqual(shown.status_code, 200)
        self.assertEqual(radio_value(page(shown), "start_step"), "3")

        done = self.change(order, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual((order.start_step, order.note), (3, "Nur eine Notiz"))
        self.assertEqual(order_stages(order), before)

    def test_a_plan_outlives_a_retargeted_sequence(self) -> None:
        """Requirement: Order record (other saves keep a plan whose
        sequence the collection has since changed, whatever its
        target)."""
        self.stock("Ethyl (E)-cinnamate")
        order = self.followed(start_step="3")
        before = order_stages(order)
        retarget_seq_0993()
        done = self.change(order, note="Nur eine Notiz")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual((order.start_step, order.substance.name),
                         (3, CINNAMIC))
        self.assertEqual(order_stages(order), before)

    def test_a_plan_outlives_a_withdrawn_sequence(self) -> None:
        """Requirement: Order record (an order keeps its stages after the
        sequence is withdrawn)."""
        self.stock("Salicylic acid")
        order = self.followed("SEQ-0001", "2", substance=sid(ASA))
        withdraw("SEQ-0001")
        done = self.change(order, note="Bleibt")
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual((order.start_step, order.sequence.key),
                         (2, "SEQ-0001"))
        self.assertEqual(self.entries(order), [("OSDB-0002", 1)])


class FormTests(StartCase):
    """The form's field and what the planning list fills in."""

    def test_the_new_form_fills_in_the_sequence_and_the_start(self) -> None:
        """Scenario: Filled in from the planning list."""
        self.stock("Salicylic acid")
        asa = sid(ASA)
        root = page(self.client.get(
            f"{NEW}?substance={asa}&sequence=SEQ-0001&start_step=2"))
        self.assertEqual(field_value(root, "substance"), asa)
        self.assertEqual(field_value(root, "sequence"), "SEQ-0001")
        self.assertEqual(radio_value(root, "start_step"), "2")

    def test_a_form_filled_in_from_the_list_saves(self) -> None:
        """Scenario: Filled in from the planning list (the form posts
        as it is)."""
        self.stock("Salicylic acid")
        asa = sid(ASA)
        root = page(self.client.get(
            f"{NEW}?substance={asa}&sequence=SEQ-0001&start_step=2"))
        done = self.client.post(NEW, order_form_data(
            substance=field_value(root, "substance") or "",
            sequence=field_value(root, "sequence") or "",
            start_step=radio_value(root, "start_step") or ""))
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual((order.sequence.key, order.start_step), (
            "SEQ-0001", 2))

    def test_the_form_has_the_start_step_field_with_its_label(self) -> None:
        """Requirement: Order forms (start step, `Beginn ab Stufe`)."""
        root = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        self.assertIsNotNone(root.find(("input", "select"),
                                       name="start_step"))
        self.assertIn("Beginn ab Stufe", root.text())
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertIn("Start at step",
                      page(self.client.get(f"{NEW}?sequence=SEQ-0001")).text())

    def test_the_edit_form_shows_the_start_step(self) -> None:
        """Requirement: Order forms (start step, as the step list while
        planned, names sequence without offering to change it, no steps
        total)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(radio_value(root, "start_step"), "2")
        self.assertIsNone(field_value(root, "sequence"))
        self.assertIsNone(field_value(root, "steps_total"))
        self.assertIn("SEQ-0993", root.text())

        order.started = date(2025, 3, 1)
        order.save(update_fields=["started"])
        running_root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(
            running_root.find_all("input", name="start_step"), [])


class PageTests(StartCase):
    """The order page (task-tracker: Order page)."""

    def show(self, order: Order) -> Any:
        self.client.logout()
        response = self.client.get(order_url(order))
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_the_page_shows_where_the_order_starts(self) -> None:
        """Requirement: Order page (the sequence's ID links to its page,
        followed by `ab Stufe <k>` when its `start_step` is above 1)."""
        self.stock("Salicylic acid")
        order = self.followed("SEQ-0001", "2", substance=sid(ASA))
        root = self.show(order)
        self.assertIn("SEQ-0001 ab Stufe 2", root.text())
        self.assertEqual(
            [a.get("href") for a in root.find_all("a")
             if a.text() == "SEQ-0001"],
            ["/sequences/SEQ-0001/"])
        self.assertEqual(
            root.find_all("a", href="/sequences/seq-0001/"), [])

    def test_the_page_shows_where_the_order_starts_in_english(self) -> None:
        """Requirement: Order page (`from step <k>`)."""
        self.stock("Salicylic acid")
        order = self.followed("SEQ-0001", "2", substance=sid(ASA))
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            self.assertIn("SEQ-0001 from step 2", self.show(order).text())

    def test_an_order_from_the_first_stage_shows_no_start(self) -> None:
        """Requirement: Order page (when its `start_step` is above 1)."""
        order = self.followed("SEQ-0001", "1", substance=sid(ASA))
        text = self.show(order).text()
        self.assertIn("SEQ-0001", text)
        self.assertNotIn("ab Stufe", text)

    def test_an_order_without_a_sequence_shows_no_start(self) -> None:
        """Requirement: Order page (an order with a sequence shows the
        sequence's ID)."""
        order = make_order(self.kl, CINNAMIC, stages=2)
        self.assertNotIn("ab Stufe", self.show(order).text())

    def test_the_stages_listed_are_those_from_the_start(self) -> None:
        """Requirement: Order page (an order with stages lists them in
        order)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        items = stage_items(self.show(order))
        self.assertEqual(
            [[a.get("href") for a in item.find_all("a")] for item in items],
            [["/procedures/OSDB-0007/"], ["/procedures/OSDB-0008/"]])
        self.assertIn("OSDB-0007", items[0].text())
        self.assertIn("OSDB-0008", items[1].text())
        self.assertIn("SEQ-0993 ab Stufe 2", self.show(order).text())

    def test_a_withdrawn_sequence_keeps_the_start_on_the_page(
            self) -> None:
        """Requirement: Order page (a withdrawn sequence links with the
        mark `zurückgezogen`)."""
        self.stock("Salicylic acid")
        order = self.followed("SEQ-0001", "2", substance=sid(ASA))
        withdraw("SEQ-0001")
        root = self.show(order)
        text = root.text()
        self.assertIn("zurückgezogen", text)
        self.assertNotIn(NOT_IN_COLLECTION["de"], text)
        self.assertIn("ab Stufe 2", text)
        self.assertEqual(
            [a.get("href") for a in root.find_all("a")
             if a.text() == "SEQ-0001"],
            ["/sequences/SEQ-0001/"])


class AdminBase(StartCase):
    """The admin's change page of an order and the form it posts."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True,
                               is_superuser=True)

    def change_page(self, order: Order) -> Any:
        self.client.force_login(self.staff)
        return self.client.get(f"/admin/tasks/order/{order.pk}/change/")

    def posted(self, response: Any, **over: Any) -> dict[str, Any]:
        """The change page's form as it stands, with OVER applied: every
        field of the form, and the empty management form of the
        stages."""
        form = response.context["adminform"].form
        data: dict[str, Any] = {}
        for name in form.fields:
            value = form[name].value()
            if value is True:
                data[name] = "on"
            elif value not in (None, False):
                data[name] = (value.isoformat()
                              if isinstance(value, date) else value)
            elif value is None:
                data[name] = ""
        data.update({"stages-TOTAL_FORMS": "0", "stages-INITIAL_FORMS": "0",
                     "stages-MIN_NUM_FORMS": "0",
                     "stages-MAX_NUM_FORMS": "1000"})
        data.update(over)
        return data


class AdminTests(AdminBase):
    """Requirement: Orders in the admin (the plan read-only; the same
    refusal of a substance change)."""

    def test_the_plan_shows_read_only(self) -> None:
        """Scenario: The plan read-only in the admin (the sequence and
        the start step show read-only)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        html = self.change_page(order).content.decode()
        self.assertNotIn('name="sequence"', html)
        self.assertNotIn('name="start_step"', html)
        self.assertIn("field-sequence", html)
        self.assertIn("field-start_step", html)

    def test_a_save_in_the_admin_as_it_stands(self) -> None:
        """Scenario: The plan read-only in the admin (a post that
        changes nothing is saved)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        response = self.change_page(order)
        done = self.client.post(
            f"/admin/tasks/order/{order.pk}/change/",
            self.posted(response, note="Aus dem Admin"))
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        self.assertEqual((order.note, order.start_step, order.sequence.key),
                         ("Aus dem Admin", 2, "SEQ-0993"))

    def test_no_revert_from_the_history(self) -> None:
        """Requirement: Orders in the admin (`start_step` read-only:
        reverting to a past version, which would restore it without
        planning the stages, is refused)."""
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        first = order.history.order_by("history_id").first()
        order.start_step = 1
        order.save()
        self.client.force_login(self.staff)
        path = (f"/admin/tasks/order/{order.pk}/history/"
                f"{first.history_id}/")
        shown = self.client.get(path)
        self.assertEqual(shown.status_code, 200)
        done = self.client.post(path, self.posted(shown))
        self.assertEqual(done.status_code, 403)
        self.assertEqual(Order.objects.get(pk=order.pk).start_step, 1)

    def test_the_admin_refuses_an_order_both_cancelled_and_failed(
            self) -> None:
        """Scenario: The admin refuses an order both cancelled and
        failed."""
        order = make_order(self.kl, started=past(1), stages=1)
        response = self.change_page(order)
        done = self.client.post(
            f"/admin/tasks/order/{order.pk}/change/",
            self.posted(response, cancelled="on", failed="on"))
        self.assertEqual(done.status_code, 200)
        self.assertTrue(done.context["adminform"].form.errors)
        order.refresh_from_db()
        self.assertEqual((order.cancelled, order.failed), (False, False))

    def test_the_admin_refuses_another_substance(self) -> None:
        """Scenario: The plan read-only in the admin."""
        from registry.models import Substance
        self.stock("Benzaldehyde")
        order = self.followed(start_step="2")
        response = self.change_page(order)
        done = self.client.post(
            f"/admin/tasks/order/{order.pk}/change/",
            self.posted(response, substance=Substance.objects.get(
                name="Aspirin").pk))
        self.assertEqual(done.status_code, 200)
        self.assertTrue(
            done.context["adminform"].form.errors
            or "errornote" in done.content.decode())
        order = self.only_order()
        self.assertEqual(order.substance.name, CINNAMIC)
        self.assertEqual(order.start_step, 2)

    def test_the_admin_changes_the_substance_of_an_order_without_a_sequence(
            self) -> None:
        """Requirement: Orders in the admin (a substance changed on a
        order with a sequence is refused, not on one without)."""
        from registry.models import Substance
        order = make_order(self.kl, "Aspirin", stages=1)
        response = self.change_page(order)
        done = self.client.post(
            f"/admin/tasks/order/{order.pk}/change/",
            self.posted(response, substance=Substance.objects.get(
                name=CINNAMIC).pk))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get().substance.name, CINNAMIC)


class AdminClosingTests(AdminBase):
    """Requirement: Orders in the admin (a save that ends, fails or
    cancels an order writes off its flasks, and a substance changed on a
    order one of whose stages made a batch is refused)."""

    def running(self) -> Order:
        return make_order(self.kl, "Aspirin", started=date(2025, 3, 1),
                          stages=2)

    def post(self, order: Order, **over: Any) -> Any:
        response = self.change_page(order)
        return self.client.post(
            f"/admin/tasks/order/{order.pk}/change/",
            self.posted(response, **over))

    def newest(self, vessel: Any) -> Any:
        return vessel.movements.order_by("-pk").first()

    def test_ending_through_the_admin(self) -> None:
        """Scenario: Ending through the admin."""
        from decimal import Decimal

        from django.utils import timezone

        from inventory.bookings import transfer

        from . import make_place
        from .order_support import make_product_batch
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        done = self.post(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.state, order.ended),
                         ("ended", date(2025, 3, 4)))
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        latest = self.newest(flask)
        self.assertEqual((latest.kind, latest.amount, latest.date),
                         ("remainder", Decimal("50"),
                          timezone.localdate()))

    def test_ending_with_a_product_batch_writes_the_flask_off(self) -> None:
        from decimal import Decimal

        from inventory.bookings import transfer

        from . import make_place
        from .order_support import make_product_batch
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        done = self.post(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, 0)
        self.assertEqual(self.newest(flask).kind, "remainder")

    def test_cancelling_with_a_rest_is_refused_in_the_admin(self) -> None:
        from decimal import Decimal

        from .order_support import make_product_batch
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        done = self.post(order, cancelled="on")
        self.assertEqual(done.status_code, 200)
        self.assertTrue(done.context["adminform"].form.errors)
        order.refresh_from_db()
        self.assertEqual(order.state, "running")
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))

    def test_an_end_without_a_product_batch_is_an_error_at_the_end(
            self) -> None:
        from decimal import Decimal

        from . import make_batch, substance_for
        order = self.running()
        intermediate = make_batch(
            self.kl, substance=substance_for("4-Acetylbiphenyl"),
            run=run_of(order.stages.get(position=1)))
        flask = make_vessel(self.kl, intermediate, unit="mg", amount="300",
                            flask=True)
        done = self.post(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 200)
        self.assertIn("ended", done.context["adminform"].form.errors)
        order.refresh_from_db()
        self.assertIsNone(order.ended)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("300"))
        self.assertEqual(flask.movements.count(), 1)

    def test_a_save_that_closes_nothing_keeps_the_flask(self) -> None:
        from decimal import Decimal

        from .order_support import make_product_batch
        order = self.running()
        flask = make_product_batch(order, "2", "g", flask=True
                                   ).vessels.get()
        done = self.post(order, note="Aus dem Admin")
        self.assertEqual(done.status_code, 302)
        flask.refresh_from_db()
        self.assertEqual(flask.amount, Decimal("2000"))

    def test_the_admin_refuses_another_substance_once_a_stage_made_a_batch(
            self) -> None:
        from registry.models import Substance

        from . import make_batch
        order = self.running()
        make_batch(self.kl, substance=order.substance,
                   run=run_of(order.stages.get(position=1)))
        done = self.post(order, substance=Substance.objects.get(
            name=CINNAMIC).pk)
        self.assertEqual(done.status_code, 200)
        self.assertIn("substance", done.context["adminform"].form.errors)
        order.refresh_from_db()
        self.assertEqual(order.substance.name, "Aspirin")

    def test_ending_through_the_admin_finishes_unfinished_stages(
            self) -> None:
        from . import berlin, frozen
        from .order_support import make_product_batch
        order = make_order(self.kl, "CH-0012", started=date(2025, 3, 1),
                           stages=3)
        stage1, stage2, _stage3 = stages_of(order)
        stage1.status = "skipped"
        stage1.save()
        stage2.status = "failed"
        stage2.save()
        make_product_batch(order)
        with frozen(berlin(2026, 11, 4)):
            done = self.post(order, ended="2025-03-04")
        self.assertEqual(done.status_code, 302)
        stages = stages_of(order)
        self.assertEqual([s.status for s in stages],
                         ["skipped", "failed", "done"])
        self.assertEqual([s.done_on for s in stages],
                         [None, None, date(2026, 11, 4)])

    def test_the_admin_refuses_another_substance_with_filling_item(
            self) -> None:
        from registry.models import Substance

        from . import add_task, make_item
        cinnamic = demo_substance(CINNAMIC)
        item = make_item(self.kl, "CH-0012", substance=cinnamic)
        order = make_order(self.kl, cinnamic, started=date(2025, 3, 1),
                           stages=1)
        add_task(order, "filling", stage=stages_of(order)[0], item=item,
                 count=5)
        done = self.post(order, substance=Substance.objects.get(
            name="Aspirin").pk)
        self.assertEqual(done.status_code, 200)
        self.assertIn("substance", done.context["adminform"].form.errors)
        order.refresh_from_db()
        self.assertEqual(order.substance, cinnamic)
