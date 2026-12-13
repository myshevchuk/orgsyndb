"""Tests of an order stage's journal entry (task-tracker: Order record, Order
page, Order forms)."""

from typing import Any

from django.test import TestCase, override_settings

from tasks.models import Order, Stage

from . import (context_form, field_value, make_order, order_url, page, past,
               sent_messages)
from .demo_support import SeededCase
from .journal_support import entries_named, entry_of, stage_journal_url
from .order_support import OrderCase, history_text, stages_of
from .test_order_page import stage_items


def hrefs(item: Any) -> list[str]:
    return [a.get("href") for a in item.find_all("a")]


def buttons(form: Any) -> list[str]:
    """The texts of the buttons that submit ``form``."""
    return [*(b.text() for b in form.find_all("button")
              if b.get("type", "submit") == "submit"),
            *(b.get("value") for b in form.find_all("input")
              if b.get("type") == "submit")]


def journal_links(item: Any) -> list[Any]:
    """The links of a stage's list item to a notebook's page."""
    return [a for a in item.find_all("a")
            if a.get("href", "").startswith("/journal/")]


class StageJournalCase(OrderCase):
    """A running order of ``aspirin`` with two plain stages, signed in as
    ``kl``."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        self.first, self.second = stages_of(self.order)

    def post(self, stage: Any, value: str) -> Any:
        return self.client.post(stage_journal_url(stage),
                                {"journal_entry": value})

    def named(self, stage: Any) -> str | None:
        """The journal entry the stage names now, written
        ``<code>/<number>``, or None."""
        found = Stage.objects.select_related(
            "journal_entry__notebook").get(pk=stage.pk).journal_entry
        return None if found is None else str(found)


class StageRecordTests(StageJournalCase):
    """Requirement: Order record (a stage's `journal_entry`)."""

    def test_a_stage_names_no_entry_at_first(self) -> None:
        self.assertIsNone(self.named(self.first))

    def test_a_stage_names_an_entry(self) -> None:
        entry = entry_of("AE-1/9")
        Stage.objects.filter(pk=self.first.pk).update(
            journal_entry=entry)
        self.assertEqual(self.named(self.first), "AE-1/9")
        self.assertEqual(list(entry.stages.all()),
                         [Stage.objects.get(pk=self.first.pk)])

    def test_the_entry_is_in_the_stages_history(self) -> None:
        """Requirement: Order record (orders and their stages keep a change
        history)."""
        entry = entry_of("AE-1/9")
        stage = Stage.objects.get(pk=self.first.pk)
        stage.journal_entry = entry
        stage._history_user = self.kl
        stage.save()
        newest = stage.history.order_by("-history_id").first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.journal_entry_id, entry.pk)


class SetByPostTests(StageJournalCase):
    """Requirement: Order page (a value `<code>/<number>` whose code is a
    notebook's makes the stage name that entry)."""

    def test_a_value_makes_the_stage_name_the_entry(self) -> None:
        done = self.post(self.second, "CE-3/5")
        self.assertRedirects(done, order_url(self.order),
                             fetch_redirect_response=False)
        self.assertEqual(self.named(self.second), "CE-3/5")
        self.assertEqual(entries_named("CE-3/5"), 1)
        self.assertIsNone(self.named(self.first))

    def test_the_message(self) -> None:
        """Requirement: Order page (`Laborjournal von Stufe <n>
        gespeichert.`)."""
        done = self.post(self.second, "CE-3/5")
        self.assertEqual([str(m) for m in sent_messages(done)],
                         ["Laborjournal von Stufe 2 gespeichert."])

    def test_the_message_in_english(self) -> None:
        """Requirement: Order page (`Lab notebook of stage <n> saved.`)."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        done = self.post(self.first, "CE-3/5")
        self.assertEqual([str(m) for m in sent_messages(done)],
                         ["Lab notebook of stage 1 saved."])

    def test_the_change_is_recorded_in_the_history(self) -> None:
        """Requirement: Order page (the change recorded in the stage's
        history)."""
        self.post(self.second, "CE-3/5")
        stage = Stage.objects.get(pk=self.second.pk)
        newest = stage.history.order_by("-history_id").first()
        self.assertEqual(
            (newest.history_type, newest.history_user, newest.position),
            ("~", self.kl, 2))
        self.assertEqual(newest.journal_entry_id, stage.journal_entry_id)

    def test_the_history_shows_the_change(self) -> None:
        """Requirement: Order page (the change history lists the stages'
        changes)."""
        self.post(self.second, "CE-3/5")
        text = history_text(page(self.client.get(order_url(self.order))))
        self.assertIn("Stufe 2", text)
        self.assertIn("CE-3/5", text)

    def test_the_page_shows_the_entry_under_the_stage(self) -> None:
        """Requirement: Order page (`Laborjournal <entry>` linking to the
        notebook's page)."""
        self.post(self.second, "CE-3/5")
        root = page(self.client.get(order_url(self.order)))
        first, second = stage_items(root)
        self.assertEqual(journal_links(first), [])
        links = journal_links(second)
        self.assertEqual([a.text() for a in links],
                         ["Laborjournal CE-3/5"])
        self.assertEqual(hrefs(second).count("/journal/CE-3/"), 1)

    def test_the_entry_in_english(self) -> None:
        """Requirement: Order page (`Lab notebook <entry>`)."""
        self.post(self.second, "CE-3/5")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        second = stage_items(page(self.client.get(order_url(self.order))))[1]
        self.assertEqual([a.text() for a in journal_links(second)],
                         ["Lab notebook CE-3/5"])

    def test_another_value_replaces_the_entry(self) -> None:
        self.post(self.second, "CE-3/5")
        self.post(self.second, "AE-1/2")
        self.assertEqual(self.named(self.second), "AE-1/2")
        self.assertEqual(entries_named("CE-3/5"), 1)

    def test_an_empty_value_makes_the_stage_name_none(self) -> None:
        """Requirement: Order page (an empty value makes it name none)."""
        self.post(self.second, "CE-3/5")
        self.client.get(order_url(self.order))
        done = self.post(self.second, "")
        self.assertRedirects(done, order_url(self.order),
                             fetch_redirect_response=False)
        self.assertEqual([str(m) for m in sent_messages(done)],
                         ["Laborjournal von Stufe 2 gespeichert."])
        self.assertIsNone(self.named(self.second))
        self.assertEqual(entries_named("CE-3/5"), 1)
        stage = Stage.objects.get(pk=self.second.pk)
        newest = stage.history.order_by("-history_id").first()
        self.assertEqual((newest.history_type, newest.journal_entry_id),
                         ("~", None))

    def test_two_stages_may_name_one_entry(self) -> None:
        self.post(self.first, "CE-3/5")
        self.post(self.second, "CE-3/5")
        self.assertEqual(entries_named("CE-3/5"), 1)
        self.assertEqual(self.named(self.first), "CE-3/5")
        self.assertEqual(self.named(self.second), "CE-3/5")

    def test_whatever_the_state_of_the_order(self) -> None:
        """Requirement: Order page (whatever the order's state)."""
        planned = make_order(self.kl, "Aspirin", stages=1)
        cancelled = make_order(self.kl, "Aspirin", stages=1, cancelled=True)
        failed = make_order(self.kl, "Aspirin", started=past(2),
                            ended=past(1), stages=1, failed=True)
        for order in (planned, cancelled, failed):
            with self.subTest(order=order.number):
                (stage,) = stages_of(order)
                done = self.post(stage, "CE-3/6")
                self.assertRedirects(done, order_url(order),
                                     fetch_redirect_response=False)
                self.assertEqual(self.named(stage), "CE-3/6")

    def test_an_unknown_stage_answers_404(self) -> None:
        self.assertEqual(self.post(self.first, "CE-3/5").status_code, 302)
        done = self.client.post("/orders/stages/999999/journal/",
                                {"journal_entry": "CE-3/5"})
        self.assertEqual(done.status_code, 404)

    def test_a_sign_in_is_needed(self) -> None:
        """Requirement: Order page (for a signed-in user)."""
        self.client.logout()
        done = self.post(self.second, "CE-3/5")
        self.assertIn(done.status_code, (302, 403))
        self.assertIsNone(self.named(self.second))
        self.assertEqual(entries_named("CE-3/5"), 0)


class RefusedValueTests(StageJournalCase):
    """Requirement: Order page (any other value leads back with the error
    as a message and changes nothing)."""

    VALUES = ("ZZ-1/1", "CE-3", "CE-3/", "/5", "CE-3/0", "CE-3/05",
              "ce-3/5", "CE-3/x", "CE-3/5/6")

    def test_a_value_that_is_refused_leads_back_with_a_message(
            self) -> None:
        """Scenario: A stage names an unknown notebook."""
        for value in self.VALUES:
            with self.subTest(value=value):
                done = self.post(self.second, value)
                self.assertRedirects(done, order_url(self.order),
                                     fetch_redirect_response=False)
                messages = [str(m) for m in sent_messages(done)]
                self.assertTrue(messages)
                self.assertNotIn("Laborjournal von Stufe 2 gespeichert.",
                                 messages)
                self.assertIsNone(self.named(self.second))

    def test_nothing_is_created(self) -> None:
        from journal.models import Entry
        before = Entry.objects.count()
        for value in self.VALUES:
            self.post(self.second, value)
        self.assertEqual(Entry.objects.count(), before)

    def test_the_stage_keeps_the_entry_it_names(self) -> None:
        self.post(self.second, "CE-3/5")
        before = Stage.objects.get(pk=self.second.pk).history.count()
        for value in self.VALUES:
            self.post(self.second, value)
        self.assertEqual(self.named(self.second), "CE-3/5")
        self.assertEqual(
            Stage.objects.get(pk=self.second.pk).history.count(),
            before)


class StageFormOnThePageTests(StageJournalCase):
    """Requirement: Order page (a form per stage, for a signed-in user,
    posting `journal_entry` to `/orders/stages/<id>/journal/`)."""

    def form_of(self, item: Any) -> Any:
        control = item.find(("input", "select", "textarea"),
                            name="journal_entry")
        self.assertIsNotNone(control, "the stage has no journal form")
        return control.closest("form")

    def test_each_stage_has_a_form_of_its_own(self) -> None:
        root = page(self.client.get(order_url(self.order)))
        for stage, item in zip((self.first, self.second), stage_items(root),
                               strict=True):
            with self.subTest(stage=stage.position):
                form = self.form_of(item)
                self.assertEqual(form.get("action"),
                                 stage_journal_url(stage))
                self.assertEqual(form.get("method", "").lower(), "post")

    def test_the_field_and_the_button(self) -> None:
        """Requirement: Order page (a field `Laborjournal` and a button
        `Speichern`)."""
        item = stage_items(page(self.client.get(order_url(self.order))))[0]
        form = self.form_of(item)
        self.assertIn("Laborjournal", form.text())
        self.assertIn("Speichern", buttons(form))

    def test_the_field_and_the_button_in_english(self) -> None:
        """Requirement: Order page (`Lab notebook` and `Save`)."""
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        item = stage_items(page(self.client.get(order_url(self.order))))[0]
        form = self.form_of(item)
        self.assertIn("Lab notebook", form.text())
        self.assertIn("Save", buttons(form))

    def test_the_field_holds_the_stages_entry(self) -> None:
        """Requirement: Order page (a field holding the stage's entry)."""
        self.post(self.second, "CE-3/5")
        root = page(self.client.get(order_url(self.order)))
        first, second = stage_items(root)
        self.assertEqual(field_value(first, "journal_entry"), "")
        self.assertEqual(field_value(second, "journal_entry"), "CE-3/5")

    def test_no_form_without_a_sign_in(self) -> None:
        """Requirement: Order page (for a signed-in user)."""
        for item in stage_items(page(self.client.get(order_url(self.order)))):
            self.assertIsNotNone(item.find(
                ("input", "select", "textarea"), name="journal_entry"))
        self.client.logout()
        for item in stage_items(page(self.client.get(order_url(self.order)))):
            self.assertIsNone(item.find(
                ("input", "select", "textarea"), name="journal_entry"))

    def test_the_form_is_there_whatever_the_state(self) -> None:
        """Requirement: Order page (whatever the order's state)."""
        cancelled = make_order(self.kl, "Aspirin", stages=1, cancelled=True)
        failed = make_order(self.kl, "Aspirin", started=past(2),
                            ended=past(1), stages=1, failed=True)
        for order in (cancelled, failed):
            with self.subTest(order=order.number):
                (item,) = stage_items(page(self.client.get(order_url(order))))
                self.assertIsNotNone(item.find(
                    ("input", "select", "textarea"),
                    name="journal_entry"))

    def test_a_stage_that_names_an_entry_shows_its_link_to_everyone(
            self) -> None:
        """Requirement: Order page (when the stage names a journal entry,
        `Laborjournal <entry>`)."""
        self.post(self.first, "AE-2/3")
        self.client.logout()
        first = stage_items(page(self.client.get(order_url(self.order))))[0]
        links = journal_links(first)
        self.assertEqual([a.text() for a in links],
                         ["Laborjournal AE-2/3"])
        self.assertEqual([a.get("href") for a in links],
                         ["/journal/AE-2/"])


class StageSequenceTests(StageJournalCase):
    """Requirement: Order record (a stage that names a journal entry is
    never removed, and the order's `sequence` is not set, changed or
    cleared while one of its stages names one), Order forms."""

    def refused(self, response: Any, field: str) -> None:
        self.assertEqual(response.status_code, 200)
        self.assertIn(field, context_form(response).errors)

    def test_a_journal_entry_holds_the_stages(self) -> None:
        """Scenario: A journal entry holds the stages."""
        self.post(self.second, "AE-1/9")
        done = self.change(self.order, steps_total="1")
        self.refused(done, "steps_total")
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         2)

    def test_a_stage_without_an_entry_can_still_go(self) -> None:
        """Requirement: Order forms (a steps total that would remove a stage
        naming a journal entry is refused; one that removes others
        is not)."""
        self.post(self.first, "AE-1/9")
        done = self.change(self.order, steps_total="1")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         1)
        self.assertEqual(self.named(self.first), "AE-1/9")

    def test_the_steps_total_may_grow(self) -> None:
        self.post(self.second, "AE-1/9")
        done = self.change(self.order, steps_total="3")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         3)
        self.assertEqual(self.named(self.second), "AE-1/9")

    def test_a_stage_that_let_go_can_be_removed(self) -> None:
        """Requirement: Order record (a stage that names a journal entry
        is never removed: one that names none is)."""
        self.post(self.second, "AE-1/9")
        self.assertEqual(self.named(self.second), "AE-1/9")
        self.post(self.second, "")
        done = self.change(self.order, steps_total="1")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         1)

    def test_no_steps_total_removes_every_stage(self) -> None:
        """Requirement: Order forms (an empty total removes them all,
        unless a stage names a journal entry)."""
        self.post(self.first, "AE-1/9")
        self.refused(self.change(self.order, steps_total=""),
                     "steps_total")
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         2)

    def test_a_save_keeps_the_entries(self) -> None:
        """Requirement: Order record (a save that leaves the stages leaves
        what they name)."""
        from . import mark_stages_done
        self.post(self.second, "AE-1/9")
        mark_stages_done(self.order, 1)
        done = self.change(self.order, note="Eine Notiz")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.named(self.second), "AE-1/9")
        self.assertEqual(self.named(self.first), None)

    def test_a_sequence_cannot_be_set(self) -> None:
        """Requirement: Order forms (a sequence set on an order with a stage
        naming a journal entry is refused)."""
        self.post(self.first, "AE-1/9")
        done = self.change(self.order, sequence="SEQ-0001")
        self.refused(done, "sequence")
        order = Order.objects.get(pk=self.order.pk)
        self.assertIsNone(order.sequence)
        self.assertEqual(order.stages.count(), 2)

    def test_a_sequence_cannot_be_changed_or_cleared(self) -> None:
        """Requirement: Order forms (a sequence set, changed or cleared
        while a stage names a journal entry)."""
        self.create(sequence="SEQ-0002", started="2025-03-01")
        order = Order.objects.exclude(pk=self.order.pk).get()
        first, second = stages_of(order)
        self.post(second, "AE-1/9")
        for sequence in ("SEQ-0001", ""):
            with self.subTest(sequence=sequence):
                self.refused(self.change(order, sequence=sequence),
                             "sequence")
        order = Order.objects.get(pk=order.pk)
        self.assertEqual(order.sequence.key, "SEQ-0002")
        self.assertEqual(self.named(second), "AE-1/9")

    def test_a_sequence_kept_is_no_change(self) -> None:
        """Requirement: Order record (a save that leaves `sequence` as it
        was leaves the stages as they were)."""
        self.create(sequence="SEQ-0002", started="2025-03-01")
        order = Order.objects.exclude(pk=self.order.pk).get()
        first, second = stages_of(order)
        self.post(second, "AE-1/9")
        done = self.change(order, note="Notiz")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.named(second), "AE-1/9")
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 2)

    def test_a_sequence_can_be_set_once_the_entry_is_let_go(self) -> None:
        self.post(self.first, "AE-1/9")
        self.assertEqual(self.named(self.first), "AE-1/9")
        self.post(self.first, "")
        done = self.change(self.order, sequence="SEQ-0001")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            Order.objects.get(pk=self.order.pk).sequence.key, "SEQ-0001")


class DemoStageTests(SeededCase):
    """Scenarios: A stage's journal entry, A stage names an unknown
    notebook."""

    def running(self) -> Any:
        return Order.objects.get(sequence__key="SEQ-0002",
                                 started__isnull=False,
                                 ended__isnull=True)

    def test_a_stages_journal_entry(self) -> None:
        """Scenario: A stage's journal entry."""
        order = self.running()
        stage = stages_of(order)[1]
        self.client.force_login(self.account("klehmann"))
        done = self.client.post(stage_journal_url(stage),
                                {"journal_entry": "CE-3/5"})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        root = page(self.client.get(order_url(order)))
        item = stage_items(root)[1]
        links = [a for a in item.find_all("a")
                 if a.text() == "Laborjournal CE-3/5"]
        self.assertEqual([a.get("href") for a in links],
                         ["/journal/CE-3/"])
        self.assertEqual(entries_named("CE-3/5"), 1)
        newest = Stage.objects.get(pk=stage.pk).history.order_by(
            "-history_id").first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.history_user, self.account("klehmann"))
        self.assertEqual(newest.journal_entry_id,
                         Stage.objects.get(pk=stage.pk).journal_entry_id)

    def test_a_stage_names_an_unknown_notebook(self) -> None:
        """Scenario: A stage names an unknown notebook."""
        order = self.running()
        stage = stages_of(order)[1]
        self.client.force_login(self.account("klehmann"))
        for value in ("ZZ-1/1", "CE-3"):
            with self.subTest(value=value):
                done = self.client.post(stage_journal_url(stage),
                                        {"journal_entry": value})
                self.assertRedirects(done, order_url(order),
                                     fetch_redirect_response=False)
                self.assertTrue(sent_messages(done))
                self.assertIsNone(
                    Stage.objects.get(pk=stage.pk).journal_entry)

    def test_the_done_first_stage_names_its_entry(self) -> None:
        """Requirement: Demo notebooks (the done first stage of the
        running order of `SEQ-0002` names the entry `CE-3/2`)."""
        first = stages_of(self.running())[0]
        self.assertIsNotNone(first.done_on)
        self.assertEqual(str(first.journal_entry), "CE-3/2")


class StageModelOnlyTests(TestCase):

    def test_the_field_is_a_foreign_key_to_the_entries(self) -> None:
        """Requirement: Order record (`journal_entry`, the journal entry
        it is written down in, or none)."""
        from django.db.models import PROTECT
        field = Stage._meta.get_field("journal_entry")
        self.assertTrue(field.null)
        self.assertEqual(field.remote_field.on_delete, PROTECT)
        self.assertEqual(field.remote_field.model._meta.label,
                         "journal.Entry")
        self.assertEqual(field.remote_field.related_name, "stages")
