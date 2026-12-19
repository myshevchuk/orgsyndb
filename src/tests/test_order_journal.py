"""Tests of a run's journal entry (task-tracker: Order record, Order page,
Order forms, Stage and task states; lab-journal: Notebooks and entries)."""

import threading
from typing import Any

from django.contrib.messages import constants
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings

from tasks.models import Order, Task

from . import (add_run, add_task, context_form, field_value, forget_messages,
               make_order, make_user, order_url, page, past, run_of,
               sent_messages)
from .demo_support import SeededCase
from .journal_support import (entries_named, entry_of, make_notebook,
                              run_journal_url)
from .order_support import (OrderCase, add_free_stage, history_text,
                            make_product_batch, stage_remove_url, stages_of)


def journal_links(root: Any) -> list[Any]:
    """The links of ``root`` to a notebook's page."""
    return [a for a in root.find_all("a")
            if a.get("href", "").startswith("/journal/")]


def levels(response: Any) -> list[int]:
    """The levels of the messages the request behind ``response``
    queued."""
    return [message.level for message in sent_messages(response)]


class RunJournalCase(OrderCase):
    """A running order of ``aspirin`` with two plain stages, each with a
    run, signed in as ``kl``."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        self.first, self.second = (run_of(stage)
                                   for stage in stages_of(self.order))

    def post(self, run: Any, value: str) -> Any:
        forget_messages(self.client)
        return self.client.post(run_journal_url(run),
                                {"journal_entry": value})

    def named(self, run: Any) -> str | None:
        """The journal entry the run names now, written
        ``<code>/<number>``, or None."""
        found = Task.objects.select_related(
            "journal_entry__notebook").get(pk=run.pk).journal_entry
        return None if found is None else str(found)


class RunRecordTests(RunJournalCase):
    """Requirement: Tasks of an order (a run may name a journal entry)."""

    def test_a_run_names_no_entry_at_first(self) -> None:
        self.assertIsNone(self.named(self.first))

    def test_a_run_names_an_entry(self) -> None:
        entry = entry_of("AE-1/9")
        Task.objects.filter(pk=self.first.pk).update(journal_entry=entry)
        self.assertEqual(self.named(self.first), "AE-1/9")
        self.assertEqual(entry.run.pk, self.first.pk)

    def test_the_entry_is_in_the_runs_history(self) -> None:
        """Requirement: Order record (orders and their tasks keep a change
        history)."""
        entry = entry_of("AE-1/9")
        run = Task.objects.get(pk=self.first.pk)
        run.journal_entry = entry
        run._history_user = self.kl
        run.save()
        newest = run.history.order_by("-history_id").first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.journal_entry_id, entry.pk)


class SetByPostTests(RunJournalCase):
    """Requirement: Order page (a value `<code>/<number>` whose code is a
    notebook's makes the run name that entry)."""

    def test_a_value_makes_the_run_name_the_entry(self) -> None:
        done = self.post(self.second, "CE-3/5")
        self.assertRedirects(done, order_url(self.order),
                             fetch_redirect_response=False)
        self.assertEqual(self.named(self.second), "CE-3/5")
        self.assertEqual(entries_named("CE-3/5"), 1)
        self.assertIsNone(self.named(self.first))

    def test_the_answer_is_a_message(self) -> None:
        done = self.post(self.second, "CE-3/5")
        self.assertEqual(levels(done), [constants.SUCCESS])

    def test_the_change_is_recorded_in_the_history(self) -> None:
        """Requirement: Order page (the change recorded in the run's
        history)."""
        self.post(self.second, "CE-3/5")
        run = Task.objects.get(pk=self.second.pk)
        newest = run.history.order_by("-history_id").first()
        self.assertEqual((newest.history_type, newest.history_user),
                         ("~", self.kl))
        self.assertEqual(newest.journal_entry_id, run.journal_entry_id)

    def test_the_history_shows_the_change(self) -> None:
        self.post(self.second, "CE-3/5")
        text = history_text(page(self.client.get(order_url(self.order))))
        self.assertIn("CE-3/5", text)

    def test_the_page_shows_the_entry_with_its_run(self) -> None:
        """Requirement: Order page (the entry linking to the notebook's
        page)."""
        self.post(self.first, "CE-3/5")
        root = page(self.client.get(order_url(self.order)))
        links = journal_links(root.find(id=f"task-{self.first.pk}"))
        self.assertEqual(len(links), 1)
        self.assertIn("CE-3/5", links[0].text())
        self.assertEqual(links[0].get("href"), "/journal/CE-3/")

    def test_the_entry_is_shown_to_everyone(self) -> None:
        self.post(self.first, "AE-2/3")
        self.client.logout()
        root = page(self.client.get(order_url(self.order)))
        links = journal_links(root.find(id=f"task-{self.first.pk}"))
        self.assertEqual([a.get("href") for a in links], ["/journal/AE-2/"])
        self.assertIn("AE-2/3", links[0].text())

    def test_another_value_replaces_the_entry(self) -> None:
        self.post(self.second, "CE-3/5")
        self.post(self.second, "AE-1/2")
        self.assertEqual(self.named(self.second), "AE-1/2")
        self.assertEqual(entries_named("CE-3/5"), 1)

    def test_an_empty_value_makes_the_run_name_none(self) -> None:
        """Requirement: Order page (an empty value makes it name none)."""
        self.post(self.second, "CE-3/5")
        done = self.post(self.second, "")
        self.assertRedirects(done, order_url(self.order),
                             fetch_redirect_response=False)
        self.assertEqual(levels(done), [constants.SUCCESS])
        self.assertIsNone(self.named(self.second))
        self.assertEqual(entries_named("CE-3/5"), 1)
        run = Task.objects.get(pk=self.second.pk)
        newest = run.history.order_by("-history_id").first()
        self.assertEqual((newest.history_type, newest.journal_entry_id),
                         ("~", None))

    def test_the_same_value_again_changes_nothing(self) -> None:
        self.post(self.second, "CE-3/5")
        done = self.post(self.second, "CE-3/5")
        self.assertRedirects(done, order_url(self.order),
                             fetch_redirect_response=False)
        self.assertEqual(self.named(self.second), "CE-3/5")

    def test_whatever_the_state_of_the_order(self) -> None:
        """Requirement: Order page (whatever the order's state)."""
        planned = make_order(self.kl, "Aspirin", stages=1)
        cancelled = make_order(self.kl, "Aspirin", stages=1, cancelled=True)
        failed = make_order(self.kl, "Aspirin", started=past(1),
                            ended=past(2), stages=1, failed=True)
        for number, order in enumerate((planned, cancelled, failed), 6):
            with self.subTest(order=order.number):
                run = run_of(stages_of(order)[0])
                done = self.post(run, f"CE-3/{number}")
                self.assertRedirects(done, order_url(order),
                                     fetch_redirect_response=False)
                self.assertEqual(self.named(run), f"CE-3/{number}")

    def test_done_run_of_an_ended_order_can_change_its_entry(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1,
                           done=1)
        run = run_of(order.stages.get(), status="done", journal_entry="CE-3/2")
        make_product_batch(order)
        order.ended = past(3)
        order.save()
        response = self.post(run, "CE-3/8")
        self.assertRedirects(response, order_url(order),
                             fetch_redirect_response=False)
        self.assertEqual(self.named(run), "CE-3/8")
        change = run.history.first()
        self.assertEqual(change.journal_entry_id, entry_of("CE-3/8").pk)
        self.assertEqual(change.history_user, self.kl)

    def test_an_unknown_run_answers_404(self) -> None:
        done = self.client.post(
            f"/orders/{self.order.number}/tasks/999999/journal/",
            {"journal_entry": "CE-3/5"})
        self.assertEqual(done.status_code, 404)

    def test_a_sign_in_is_needed(self) -> None:
        """Requirement: Order page (for a signed-in user)."""
        self.client.logout()
        done = self.post(self.second, "CE-3/5")
        self.assertIn(done.status_code, (302, 403))
        self.assertIsNone(self.named(self.second))
        self.assertEqual(entries_named("CE-3/5"), 0)

    def test_a_task_that_is_no_run_names_no_entry(self) -> None:
        """Requirement: Tasks of an order (only a run names an entry)."""
        analytics = add_task(self.order, "analytics", parent=self.first)
        done = self.client.post(run_journal_url(analytics),
                                {"journal_entry": "CE-3/5"})
        self.assertLess(done.status_code, 500)
        self.assertIsNone(Task.objects.get(pk=analytics.pk).journal_entry)


class RefusedValueTests(RunJournalCase):
    """Requirement: Order page (any other value leads back with the error
    as a message and changes nothing)."""

    VALUES = ("ZZ-1/1", "CE-3", "CE-3/", "/5", "CE-3/0", "CE-3/05",
              "ce-3/5", "CE-3/x", "CE-3/5/6")

    def test_a_value_that_is_refused_leads_back_with_a_message(
            self) -> None:
        """Scenario: A run names an unknown notebook."""
        for value in self.VALUES:
            with self.subTest(value=value):
                done = self.post(self.second, value)
                self.assertRedirects(done, order_url(self.order),
                                     fetch_redirect_response=False)
                self.assertEqual(levels(done), [constants.ERROR])
                self.assertIsNone(self.named(self.second))

    def test_nothing_is_created(self) -> None:
        from journal.models import Entry
        before = Entry.objects.count()
        for value in self.VALUES:
            self.post(self.second, value)
        self.assertEqual(Entry.objects.count(), before)

    def test_the_run_keeps_the_entry_it_names(self) -> None:
        self.post(self.second, "CE-3/5")
        before = Task.objects.get(pk=self.second.pk).history.count()
        for value in self.VALUES:
            self.post(self.second, value)
        self.assertEqual(self.named(self.second), "CE-3/5")
        self.assertEqual(Task.objects.get(pk=self.second.pk).history.count(),
                         before)


class OneRunPerEntryTests(RunJournalCase):
    """Scenario: One run per entry (task-tracker: Order page)."""

    def test_an_entry_another_run_names_is_refused(self) -> None:
        self.post(self.first, "CE-3/5")
        done = self.post(self.second, "CE-3/5")
        self.assertRedirects(done, order_url(self.order),
                             fetch_redirect_response=False)
        self.assertEqual(levels(done), [constants.ERROR])
        self.assertEqual(self.named(self.first), "CE-3/5")
        self.assertIsNone(self.named(self.second))
        self.assertEqual(entries_named("CE-3/5"), 1)

    def test_a_run_of_another_order_may_not_name_it_either(self) -> None:
        other = make_order(self.kl, "Aspirin", started=past(1), stages=1)
        run = run_of(stages_of(other)[0])
        self.post(self.first, "CE-3/5")
        done = self.post(run, "CE-3/5")
        self.assertRedirects(done, order_url(other),
                             fetch_redirect_response=False)
        self.assertEqual(levels(done), [constants.ERROR])
        self.assertIsNone(self.named(run))

    def test_the_same_run_may_name_its_entry_again(self) -> None:
        self.post(self.first, "CE-3/5")
        done = self.post(self.first, "CE-3/5")
        self.assertEqual(levels(done), [constants.SUCCESS])

    def test_an_entry_let_go_may_be_named_by_another_run(self) -> None:
        self.post(self.first, "CE-3/5")
        self.post(self.first, "")
        done = self.post(self.second, "CE-3/5")
        self.assertEqual(levels(done), [constants.SUCCESS])
        self.assertEqual(self.named(self.second), "CE-3/5")

    def test_a_run_that_works_keeps_its_entry(self) -> None:
        """Scenario: One run per entry (an empty value for a `done`
        run)."""
        for status in ("in_progress", "done", "failed"):
            with self.subTest(status=status):
                run = add_run(stages_of(self.order)[0], status=status,
                              journal_entry=f"AE-2/{len(status)}")
                done = self.post(run, "")
                self.assertRedirects(done, order_url(self.order),
                                     fetch_redirect_response=False)
                self.assertEqual(levels(done), [constants.ERROR])
                self.assertEqual(self.named(run), f"AE-2/{len(status)}")
                self.assertEqual(Task.objects.get(pk=run.pk).status, status)

    def test_a_run_that_waits_may_let_go_of_its_entry(self) -> None:
        run = add_run(stages_of(self.order)[0], status="waiting",
                      journal_entry="AE-2/1")
        done = self.post(run, "")
        self.assertEqual(levels(done), [constants.SUCCESS])
        self.assertIsNone(self.named(run))


class ConcurrentRunTests(TransactionTestCase):
    """Two runs name one entry at once: the second answers with an error
    message, never an integrity error (task-tracker: Order page)."""

    TIMEOUT = 20

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL", "Klara", "Lehmann")
        make_notebook("AE-1", self.kl)
        self.first = run_of(make_order(
            self.kl, "Aspirin", started=past(1), stages=1).stages.get())
        self.second = run_of(make_order(
            self.kl, "Aspirin", started=past(1), stages=1).stages.get())

    def test_the_second_run_is_refused_whichever_commits_first(self) -> None:
        from journal.models import Entry
        known = entry_of("AE-1/9")
        self.race(lambda: Entry.objects.select_for_update().get(
            pk=known.pk))

    def test_two_runs_naming_a_new_entry_at_once(self) -> None:
        """The entry does not exist yet: the first names it while it is
        being written, and the second, posted meanwhile, is refused."""
        from journal.models import Entry, Notebook
        self.race(lambda: Entry.objects.create(
            notebook=Notebook.objects.get(code="AE-1"), number=9))

    def race(self, take: Any) -> None:
        """Let the first run name the entry ``take`` gives inside an open
        transaction while the second run's journal form is posted naming
        `AE-1/9`; then check the second is refused with a message."""
        held, release = threading.Event(), threading.Event()
        outcome: dict[str, Any] = {}

        def hold() -> None:
            try:
                with transaction.atomic():
                    entry = take()
                    Task.objects.filter(pk=self.first.pk).update(
                        journal_entry=entry)
                    held.set()
                    release.wait(self.TIMEOUT)
            finally:
                connection.close()

        def post() -> None:
            from django.test import Client
            try:
                client = Client()
                client.force_login(self.kl)
                outcome["response"] = client.post(
                    run_journal_url(self.second),
                    {"journal_entry": "AE-1/9"})
            except BaseException as error:
                outcome["error"] = error
            finally:
                connection.close()

        holder = threading.Thread(target=hold, daemon=True)
        holder.start()
        self.assertTrue(held.wait(self.TIMEOUT))
        poster = threading.Thread(target=post, daemon=True)
        poster.start()
        poster.join(1.0)
        release.set()
        for thread in (holder, poster):
            thread.join(self.TIMEOUT)
            self.assertFalse(thread.is_alive(), "a request is stuck")
        self.assertNotIn("error", outcome, outcome.get("error"))
        self.assertEqual(outcome["response"].status_code, 302)
        self.assertEqual(levels(outcome["response"]), [constants.ERROR])
        self.assertEqual(
            str(Task.objects.get(pk=self.first.pk).journal_entry), "AE-1/9")
        self.assertEqual(entries_named("AE-1/9"), 1)
        self.assertIsNone(Task.objects.get(pk=self.second.pk).journal_entry)


class RunFormOnThePageTests(RunJournalCase):
    """Requirement: Order page (a form per run, for a signed-in user,
    posting `journal_entry` to `/orders/<number>/tasks/<id>/journal/`)."""

    def form_of(self, root: Any, run: Any) -> Any:
        found = root.find("form", action=run_journal_url(run))
        self.assertIsNotNone(found, "the run has no journal form")
        return found

    def test_each_run_has_a_form_of_its_own(self) -> None:
        another = add_run(stages_of(self.order)[0])
        root = page(self.client.get(order_url(self.order)))
        for run in (self.first, another):
            with self.subTest(run=run.pk):
                form = self.form_of(root, run)
                self.assertEqual(form.get("method", "").lower(), "post")
                self.assertIsNotNone(form.find(
                    ("input", "select", "textarea"), name="journal_entry"))

    def test_htmx_journal_error_keeps_value_then_success_shows_the_entry(
            self) -> None:
        run = add_run(stages_of(self.order)[0])
        bad = self.client.post(
            run_journal_url(run), {"journal_entry": "ZZ-1/1"},
            HTTP_HX_REQUEST="true")
        self.assertEqual(bad.status_code, 200)
        root = page(bad)
        self.assertIsNone(root.find("html"))
        outline = root.find(id="task-outline")
        self.assertIsNotNone(outline)
        form = self.form_of(outline, run)
        self.assertEqual(field_value(form, "journal_entry"), "ZZ-1/1")
        self.assertIn("Laborjournal ZZ-1 existiert nicht.", form.text())
        self.assertIsNone(self.named(run))

        saved = self.client.post(
            run_journal_url(run), {"journal_entry": "CE-3/7"},
            HTTP_HX_REQUEST="true")
        self.assertEqual(saved.status_code, 200)
        root = page(saved)
        self.assertIsNone(root.find("html"))
        outline = root.find(id="task-outline")
        self.assertIsNotNone(outline)
        form = self.form_of(outline, run)
        self.assertEqual(field_value(form, "journal_entry"), "CE-3/7")
        self.assertTrue(any(link.get("href") == "/journal/CE-3/"
                            and link.text() == "CE-3/7"
                            for link in journal_links(outline)))
        self.assertEqual(self.named(run), "CE-3/7")

    def test_a_second_run_has_a_form_too(self) -> None:
        added = add_run(stages_of(self.order)[0])
        root = page(self.client.get(order_url(self.order)))
        self.form_of(root, added)

    def test_the_field_holds_the_runs_entry(self) -> None:
        """Requirement: Order page (a form holding the run's entry)."""
        another = add_run(stages_of(self.order)[0])
        self.post(another, "CE-3/5")
        root = page(self.client.get(order_url(self.order)))
        self.assertEqual(
            field_value(self.form_of(root, self.first), "journal_entry"), "")
        self.assertEqual(
            field_value(self.form_of(root, another), "journal_entry"),
            "CE-3/5")

    def test_no_form_without_a_sign_in(self) -> None:
        """Requirement: Order page (for a signed-in user)."""
        self.client.logout()
        root = page(self.client.get(order_url(self.order)))
        self.assertIsNone(root.find("form", action=run_journal_url(
            self.first)))
        self.assertIsNone(root.find(("input", "select", "textarea"),
                                    name="journal_entry"))

    def test_the_form_is_there_whatever_the_state(self) -> None:
        """Requirement: Order page (whatever the order's state)."""
        cancelled = make_order(self.kl, "Aspirin", stages=1, cancelled=True)
        failed = make_order(self.kl, "Aspirin", started=past(1),
                            ended=past(2), stages=1, failed=True)
        for order in (cancelled, failed):
            with self.subTest(order=order.number):
                run = run_of(stages_of(order)[0])
                root = page(self.client.get(order_url(order)))
                self.form_of(root, run)

    def test_the_form_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = page(self.client.get(order_url(self.order)))
        self.form_of(root, self.first)


class RunSequenceTests(RunJournalCase):
    """Requirement: Order record (a stage one of whose runs names a journal
    entry is never removed), Stages put together by hand, Order forms."""

    def remove(self, stage: Any) -> Any:
        forget_messages(self.client)
        return self.client.post(stage_remove_url(stage))

    def test_a_journal_entry_holds_the_stage(self) -> None:
        """Scenario: Empty runs go with their stage (a journal entry holds
        its stage)."""
        self.post(self.second, "AE-1/9")
        done = self.remove(stages_of(self.order)[1])
        self.assertEqual(levels(done), [constants.ERROR])
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         2)

    def test_a_stage_without_an_entry_can_still_go(self) -> None:
        """Requirement: Stages put together by hand (a stage whose runs
        name no entry can be removed, even when an earlier stage names
        one)."""
        self.post(self.first, "AE-1/9")
        done = self.remove(stages_of(self.order)[1])
        self.assertNotIn(constants.ERROR, levels(done))
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         1)
        self.assertEqual(self.named(self.first), "AE-1/9")

    def test_a_stage_may_be_added_after_one_with_a_journal_entry(self) -> None:
        self.post(self.second, "AE-1/9")
        done = add_free_stage(self.client, self.order)
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         3)
        self.assertEqual(self.named(self.second), "AE-1/9")

    def test_a_stage_whose_run_let_go_can_be_removed(self) -> None:
        """Requirement: Order record (a stage one of whose runs names a
        journal entry is never removed: one whose runs name none is)."""
        self.post(self.second, "AE-1/9")
        self.post(self.second, "")
        done = self.remove(stages_of(self.order)[1])
        self.assertNotIn(constants.ERROR, levels(done))
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         1)
        self.assertFalse(Task.objects.filter(pk=self.second.pk).exists())

    def test_a_second_run_that_names_an_entry_holds_its_stage(self) -> None:
        added = add_run(stages_of(self.order)[1])
        self.post(added, "AE-1/9")
        self.assertEqual(levels(self.remove(stages_of(self.order)[1])),
                         [constants.ERROR])
        self.assertEqual(Order.objects.get(pk=self.order.pk).stages.count(),
                         2)

    def test_only_stages_without_entries_can_be_removed(self) -> None:
        planned = make_order(self.kl, "Aspirin", stages=2)
        s1, s2 = stages_of(planned)
        self.post(run_of(s1), "AE-1/9")
        self.assertNotIn(constants.ERROR, levels(self.remove(s2)))
        self.assertEqual(levels(self.remove(s1)), [constants.ERROR])
        self.assertEqual(Order.objects.get(pk=planned.pk).stages.count(), 1)

    def test_a_save_keeps_the_entries(self) -> None:
        """Requirement: Order record (a save that leaves the stages leaves
        what their runs name)."""
        from . import mark_stages_done
        self.post(self.second, "AE-1/9")
        mark_stages_done(self.order, 1)
        done = self.change(self.order, note="Eine Notiz")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.named(self.second), "AE-1/9")
        self.assertEqual(self.named(self.first), None)

    def test_a_posted_sequence_is_ignored_with_or_without_entries(
            self) -> None:
        """Requirement: Order forms (edit form ignores a posted sequence)."""
        self.post(self.first, "AE-1/9")
        done = self.change(self.order, sequence="SEQ-0001")
        self.assertEqual(done.status_code, 302)
        order = Order.objects.get(pk=self.order.pk)
        self.assertIsNone(order.sequence)
        self.assertEqual(order.stages.count(), 2)

        self.create(sequence="SEQ-0002", started="2025-03-01")
        seq_order = Order.objects.exclude(pk=self.order.pk).get()
        second = run_of(stages_of(seq_order)[1])
        self.post(second, "CE-3/5")
        for sequence in ("SEQ-0001", ""):
            with self.subTest(sequence=sequence):
                res = self.change(seq_order, sequence=sequence)
                self.assertEqual(res.status_code, 302)
        seq_order = Order.objects.get(pk=seq_order.pk)
        self.assertEqual(seq_order.sequence.key, "SEQ-0002")
        self.assertEqual(self.named(second), "CE-3/5")

    def test_a_sequence_kept_is_no_change(self) -> None:
        """Requirement: Order record (a save that leaves `sequence` as it
        was leaves the stages as they were)."""
        self.create(sequence="SEQ-0002", started="2025-03-01")
        order = Order.objects.exclude(pk=self.order.pk).get()
        second = run_of(stages_of(order)[1])
        self.post(second, "AE-1/9")
        done = self.change(order, note="Notiz")
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.named(second), "AE-1/9")
        self.assertEqual(Order.objects.get(pk=order.pk).stages.count(), 2)


class DemoRunTests(SeededCase):
    """Scenarios: A run's journal entry, A run names an unknown
    notebook; Requirement: Demo notebooks."""

    def running(self) -> Any:
        return Order.objects.get(sequence__key="SEQ-0002",
                                 started__isnull=False,
                                 ended__isnull=True)

    def open_run(self, order: Any) -> Any:
        """The run of the order's second stage that is open and names no
        entry."""
        return Task.objects.filter(
            stage=stages_of(order)[1], kind="run", status="open",
            journal_entry__isnull=True).order_by("position").first()

    def test_a_runs_journal_entry(self) -> None:
        """Scenario: A run's journal entry."""
        order = self.running()
        run = self.open_run(order)
        self.assertIsNotNone(run)
        self.client.force_login(self.account("klehmann"))
        done = self.client.post(run_journal_url(run),
                                {"journal_entry": "CE-3/5"})
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        root = page(self.client.get(order_url(order)))
        links = [a for a in journal_links(root) if "CE-3/5" in a.text()]
        self.assertEqual([a.get("href") for a in links], ["/journal/CE-3/"])
        self.assertEqual(entries_named("CE-3/5"), 1)
        newest = Task.objects.get(pk=run.pk).history.order_by(
            "-history_id").first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.history_user, self.account("klehmann"))
        self.assertEqual(newest.journal_entry_id,
                         Task.objects.get(pk=run.pk).journal_entry_id)

    def test_a_run_names_an_unknown_notebook(self) -> None:
        """Scenario: A run names an unknown notebook."""
        run = self.open_run(self.running())
        self.client.force_login(self.account("klehmann"))
        for value in ("ZZ-1/1", "CE-3"):
            with self.subTest(value=value):
                forget_messages(self.client)
                done = self.client.post(run_journal_url(run),
                                        {"journal_entry": value})
                self.assertRedirects(done, order_url(self.running()),
                                     fetch_redirect_response=False)
                (message,) = sent_messages(done)
                self.assertEqual(message.level, constants.ERROR)
                if value == "ZZ-1/1":
                    self.assertEqual(message.message,
                                     "Laborjournal ZZ-1 existiert nicht.")
                self.assertIsNone(Task.objects.get(pk=run.pk).journal_entry)

    def test_the_done_run_of_the_first_stage_names_its_entry(self) -> None:
        """Requirement: Demo notebooks (the done run of the first stage of
        the running order of `SEQ-0002` names the entry `CE-3/2`)."""
        first = stages_of(self.running())[0]
        run = Task.objects.get(stage=first, kind="run", status="done")
        self.assertEqual(str(run.journal_entry), "CE-3/2")


class RunModelOnlyTests(TestCase):

    def test_the_field_is_a_one_to_one_link_to_the_entries(self) -> None:
        """Requirement: Tasks of an order (a run may name a journal
        entry, which no other run names)."""
        from django.db.models import PROTECT, OneToOneField
        field = Task._meta.get_field("journal_entry")
        self.assertIsInstance(field, OneToOneField)
        self.assertTrue(field.null)
        self.assertEqual(field.remote_field.on_delete, PROTECT)
        self.assertEqual(field.remote_field.model._meta.label,
                         "journal.Entry")
        self.assertEqual(field.remote_field.related_name, "run")
