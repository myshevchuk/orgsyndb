"""Tests of putting stages together by hand on the order page
(task-tracker: Stages put together by hand, Order record, Order page)."""

from typing import Any
from unittest import mock

from django.contrib.messages import constants
from django.db.models import QuerySet
from django.test import override_settings

from collection.models import ScopeEntry
from tasks import views
from tasks.composer import EntryChoice
from tasks.models import ChecklistItem, Order, Stage, Task

from . import (Element, add_task, berlin, demo_substance, forget_messages,
               frozen, make_batch, make_order, make_vessel, make_withdrawal,
               order_form_data, order_url, page, past, run_of, sent_messages,
               stage_items)
from .collection_support import withdraw, withdraw_entry
from .demo_support import SeededCase
from .order_support import (NEW, OrderCase, add_entry_stage, add_free_stage,
                            add_free_stages, composer_data, composer_form,
                            history_text, stage_add_url, stage_down_url,
                            stage_remove_url, stage_up_url, stages_of)
from .test_inventory_dialogs import errors_at

HTMX = {"HTTP_HX_REQUEST": "true"}
CONTROLS = ("Stufe hinzufügen", "Nach oben", "Nach unten", "Entfernen")


def levels(response: Any) -> list[int]:
    return [message.level for message in sent_messages(response)]


def assert_empty_run(case: Any, run: Task) -> None:
    case.assertEqual(
        (run.status, run.title, run.assignee_id, run.note,
         run.journal_entry_id, run.parent_id),
        ("open", "", None, "", None, None))
    case.assertEqual(run.batches.count(), 0)
    case.assertEqual(run.withdrawals.count(), 0)
    case.assertEqual(run.children.count(), 0)
    case.assertEqual(run.checklist.count(), 0)


class DemoComposerTests(SeededCase):
    """Scenario: Putting stages together (with the demo data set)."""

    def test_putting_stages_together(self) -> None:
        """Scenario: Putting stages together."""
        self.client.force_login(self.account("klehmann"))
        product = demo_substance("1-(Biphenyl-4-yl)ethanol")
        done = self.client.post(NEW, order_form_data(
            substance=str(product.pk), route="steps"))
        self.assertEqual(done.status_code, 302)
        order = Order.objects.latest("pk")
        self.assertEqual(order.state, "planned")
        self.assertEqual(order.stages.count(), 0)

        first_page = self.client.get(order_url(order))
        self.assertEqual(first_page.status_code, 200)
        first_root = page(first_page)
        first_text = first_root.text()
        self.assertIn("Dieser Auftrag hat noch keine Stufen.", first_text)
        self.assertIn("Stufe hinzufügen", first_text)
        self.assertIsNotNone(composer_form(first_root, order))
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_first = page(self.client.get(order_url(order))).text()
        self.assertIn("This order has no stages yet.", en_first)
        self.assertIn("Add stage", en_first)

        entry = ScopeEntry.objects.get(procedure__key="OSDB-0009",
                                       position=1)
        added_entry = add_entry_stage(self.client, order, entry)
        self.assertRedirects(added_entry, order_url(order),
                             fetch_redirect_response=False)
        added_free = add_free_stage(self.client, order,
                                    name="Umkristallisation")
        self.assertRedirects(added_free, order_url(order),
                             fetch_redirect_response=False)

        stages = stages_of(order)
        self.assertEqual(len(stages), 2)
        s1, s2 = stages
        self.assertEqual((s1.position, s1.status, s1.entry_id, s1.name),
                         (1, "open", entry.pk, ""))
        self.assertEqual((s2.position, s2.status, s2.entry_id, s2.name),
                         (2, "open", None, "Umkristallisation"))
        for stage in stages:
            (run,) = stage.tasks.filter(kind="run")
            assert_empty_run(self, run)
            self.assertEqual(stage.history.count(), 1)
            self.assertEqual(stage.history.get().history_type, "+")
            self.assertEqual(run.history.count(), 1)

        second_root = page(self.client.get(order_url(order)))
        second_text = second_root.text()
        self.assertNotIn("Dieser Auftrag hat noch keine Stufen.", second_text)
        items = stage_items(second_root)
        self.assertEqual(len(items), 2)
        self.assertIn("OSDB-0009", items[0].text())
        self.assertIn("Eintrag 1", items[0].text())
        self.assertIn("Stufe 2 · Umkristallisation", items[1].text())
        # Composer is below the stages list and set apart from it.
        ol = second_root.find("ol")
        self.assertIsNone(ol.find("form", action=stage_add_url(order)))
        self.assertLess(second_text.index("Stufe 2 · Umkristallisation"),
                        second_text.index("Stufe hinzufügen"))


class ComposerOrderCase(OrderCase):
    """OrderCase helpers for composer unit tests."""

    def add_free(self, order: Order, name: str = "", **kw: Any) -> Any:
        forget_messages(self.client)
        return add_free_stage(self.client, order, name=name, **kw)

    def post_stage(self, url: str) -> Any:
        forget_messages(self.client)
        return self.client.post(url)

    def assert_stage_controls(self, root: Element, stage: Stage,
                              *offered: str) -> None:
        stage_panel = root.find(id=f"stage-{stage.pk}")
        assert stage_panel is not None
        for action, url, label in (
                ("up", stage_up_url(stage), "Nach oben"),
                ("down", stage_down_url(stage), "Nach unten"),
                ("remove", stage_remove_url(stage), "Entfernen")):
            with self.subTest(stage=stage.position, action=action):
                form_id = f"stage-{stage.pk}-{action}"
                forms = root.find_all("form", action=url)
                buttons = root.find_all("button", form=form_id)
                labelled = stage_panel.find_all("button", attrs={
                    "aria-label": label})
                if action not in offered:
                    self.assertEqual(forms, [])
                    self.assertEqual(buttons, [])
                    self.assertEqual(labelled, [])
                    continue
                self.assertEqual(len(forms), 1)
                self.assertEqual(len(buttons), 1)
                self.assertEqual(buttons, labelled)
                self.assertEqual(forms[0].get("method"), "post")
                self.assertEqual(forms[0].get("id"), form_id)
                self.assertEqual(buttons[0].get("type"), "submit")
                self.assertNotIn("disabled", buttons[0].attrs)
                self.assertNotEqual(buttons[0].get("aria-disabled"), "true")


class MoveAndRemoveTests(ComposerOrderCase):
    """Moving and removing untouched stages and the locked prefix."""

    def test_moving_and_removing_untouched_stages(self) -> None:
        """Scenario: Moving and removing untouched stages."""
        order = make_order(self.kl, "Aspirin", started=past(1))
        add_free_stages(self.client, order, 3, "Erste", "Zweite", "Dritte")
        s1, s2, s3 = stages_of(order)
        run_of(s1, journal_entry="AE-1/9")

        up1 = self.post_stage(stage_up_url(s3))
        self.assertRedirects(up1, order_url(order),
                             fetch_redirect_response=False)
        self.assertNotIn(constants.ERROR, levels(up1))
        self.assertEqual([s.pk for s in stages_of(order)],
                         [s1.pk, s3.pk, s2.pk])
        self.assertEqual([s.position for s in stages_of(order)], [1, 2, 3])

        up2 = self.post_stage(stage_up_url(s3))
        self.assertRedirects(up2, order_url(order),
                             fetch_redirect_response=False)
        self.assertEqual(levels(up2), [constants.ERROR])
        self.assertEqual([s.pk for s in stages_of(order)],
                         [s1.pk, s3.pk, s2.pk])

        s2_run_pk = s2.tasks.get(kind="run").pk
        rem1 = self.post_stage(stage_remove_url(s2))
        self.assertRedirects(rem1, order_url(order),
                             fetch_redirect_response=False)
        self.assertNotIn(constants.ERROR, levels(rem1))
        self.assertEqual([s.pk for s in stages_of(order)], [s1.pk, s3.pk])
        self.assertFalse(Task.objects.filter(pk=s2_run_pk).exists())

        rem2 = self.post_stage(stage_remove_url(s1))
        self.assertRedirects(rem2, order_url(order),
                             fetch_redirect_response=False)
        self.assertEqual(levels(rem2), [constants.ERROR])
        self.assertEqual([s.pk for s in stages_of(order)], [s1.pk, s3.pk])

    def test_work_on_a_later_stage_locks_the_earlier_ones(self) -> None:
        """Scenario: Work on a later stage locks the earlier ones."""
        order = make_order(self.kl, "Aspirin", started=past(1))
        add_free_stages(self.client, order, 4)
        s1, s2, s3, s4 = stages_of(order)
        run_of(s2, journal_entry="AE-1/9")

        root = page(self.client.get(order_url(order)))
        self.assert_stage_controls(root, s1)
        self.assert_stage_controls(root, s2)
        self.assert_stage_controls(root, s3, "down", "remove")
        self.assert_stage_controls(root, s4, "up", "remove")

        rem1 = self.post_stage(stage_remove_url(s1))
        self.assertEqual(levels(rem1), [constants.ERROR])
        self.assertEqual([s.pk for s in stages_of(order)],
                         [s1.pk, s2.pk, s3.pk, s4.pk])

        rem3 = self.post_stage(stage_remove_url(s3))
        self.assertNotIn(constants.ERROR, levels(rem3))
        self.assertEqual([s.pk for s in stages_of(order)],
                         [s1.pk, s2.pk, s4.pk])

    def test_a_reopened_stage_stays_in_place(self) -> None:
        """Scenario: A reopened stage stays in place."""
        order = make_order(self.kl, "Aspirin", started=past(1))
        add_free_stages(self.client, order, 2)
        s1, s2 = stages_of(order)
        self.client.post(order_url(order, f"stages/{s1.pk}/skip"))
        self.client.post(order_url(order, f"stages/{s1.pk}/reopen"))
        s1.refresh_from_db()
        self.assertEqual(s1.status, "open")

        refused = self.post_stage(stage_remove_url(s1))
        self.assertEqual(levels(refused), [constants.ERROR])
        self.assertEqual([s.pk for s in stages_of(order)], [s1.pk, s2.pk])
        # The stage after the reopened one cannot move above it, but can
        # still be removed.
        self.assertEqual(levels(self.post_stage(stage_up_url(s2))),
                         [constants.ERROR])
        self.assertNotIn(constants.ERROR,
                         levels(self.post_stage(stage_remove_url(s2))))
        self.assertEqual([s.pk for s in stages_of(order)], [s1.pk])

    def test_every_non_open_history_status_locks_stage(self) -> None:
        for status in ("in_progress", "waiting", "failed", "done", "skipped"):
            with self.subTest(status=status):
                Order.objects.all().delete()
                order = make_order(self.kl, "Aspirin", started=past(1))
                add_free_stages(self.client, order, 2)
                s1, _s2 = stages_of(order)
                s1.change_status(status, past(1), self.kl)
                s1.change_status("open", past(1), self.kl)
                self.assertEqual(levels(self.post_stage(stage_remove_url(s1))),
                                 [constants.ERROR])
                self.assertEqual(order.stages.count(), 2)

    def test_empty_runs_go_with_their_stage(self) -> None:
        """Scenario: Empty runs go with their stage."""
        order = make_order(self.kl, "Aspirin")
        add_free_stages(self.client, order, 3)
        _s1, s2, s3 = stages_of(order)
        run_of(s2, journal_entry="AE-1/9")
        run3_pk = s3.tasks.get(kind="run").pk

        removed = self.post_stage(stage_remove_url(s3))
        self.assertNotIn(constants.ERROR, levels(removed))
        self.assertEqual(order.stages.count(), 2)
        self.assertFalse(Task.objects.filter(pk=run3_pk).exists())

        refused = self.post_stage(stage_remove_url(s2))
        self.assertEqual(levels(refused), [constants.ERROR])
        self.assertEqual(order.stages.count(), 2)

    def test_a_running_order_keeps_a_stage(self) -> None:
        """Scenario: A running order keeps a stage."""
        order = make_order(self.kl, "Aspirin", started=past(1))
        add_free_stages(self.client, order, 1)
        (stage,) = stages_of(order)
        refused = self.post_stage(stage_remove_url(stage))
        self.assertRedirects(refused, order_url(order),
                             fetch_redirect_response=False)
        self.assertEqual(levels(refused), [constants.ERROR])
        self.assertEqual(order.stages.count(), 1)

    def test_a_planned_order_may_drop_its_last_stage(self) -> None:
        order = make_order(self.kl, "Aspirin")
        add_free_stages(self.client, order, 1)
        (stage,) = stages_of(order)
        removed = self.post_stage(stage_remove_url(stage))
        self.assertNotIn(constants.ERROR, levels(removed))
        self.assertEqual(order.stages.count(), 0)
        self.assertIn("Dieser Auftrag hat noch keine Stufen.",
                      page(self.client.get(order_url(order))).text())

    def test_moving_down_and_controls_offered(self) -> None:
        order = make_order(self.kl, "Aspirin")
        add_free_stages(self.client, order, 3, "A", "B", "C")
        s1, s2, s3 = stages_of(order)
        root = page(self.client.get(order_url(order)))
        self.assert_stage_controls(root, s1, "down", "remove")
        self.assert_stage_controls(root, s2, "up", "down", "remove")
        self.assert_stage_controls(root, s3, "up", "remove")

        down = self.post_stage(stage_down_url(s1))
        self.assertNotIn(constants.ERROR, levels(down))
        self.assertEqual([s.name for s in stages_of(order)], ["B", "A", "C"])
        self.assertEqual(levels(self.post_stage(stage_down_url(s3))),
                         [constants.ERROR])

    def test_move_and_remove_history_records_dense_positions(self) -> None:
        """Requirement: Order record, Order page (swap records both stages'
        new positions without temporary positions; removal records deleted
        and renumbered stages)."""
        order = make_order(self.kl, "Aspirin")
        with frozen(berlin(2026, 11, 1)):
            add_free_stages(self.client, order, 3, "A", "B", "C")
        s1, s2, s3 = stages_of(order)
        with frozen(berlin(2026, 11, 2)):
            self.post_stage(stage_down_url(s1))
        # No temporary position outside [1, 2, 3] was recorded.
        positions = set(Stage.history.filter(order_id=order.pk).values_list(
            "position", flat=True))
        self.assertEqual(positions, {1, 2, 3})
        self.assertEqual(
            (s1.history.first().position, s2.history.first().position),
            (2, 1))
        self.assertEqual(s1.history.first().history_user, self.kl)

        with frozen(berlin(2026, 11, 3)):
            self.post_stage(stage_remove_url(s2))
        self.assertEqual([s.position for s in stages_of(order)], [1, 2])
        self.assertEqual([s.pk for s in stages_of(order)], [s1.pk, s3.pk])
        self.assertEqual(
            Stage.history.filter(id=s2.pk).first().history_type, "-")
        self.assertEqual(s1.history.first().position, 1)
        self.assertEqual(s3.history.first().position, 2)
        text = history_text(page(self.client.get(order_url(order))))
        self.assertIn("Stufe 1 entfernt", text)

    def test_untouched_check_covers_tasks_and_checklists(self) -> None:
        """Requirement: Stages put together by hand (every condition making
        a stage not untouched)."""
        cases = {
            "stage checklist item": lambda s: ChecklistItem.objects.create(
                stage=s, text="Check", position=1),
            "stage non-run task": lambda s: add_task(
                s.order, "analytics", stage=s),
            "run title": lambda s: Task.objects.filter(
                pk=run_of(s).pk).update(title="Vorversuch"),
            "run assignee": lambda s: Task.objects.filter(
                pk=run_of(s).pk).update(assignee=self.ae),
            "run note": lambda s: Task.objects.filter(
                pk=run_of(s).pk).update(note="Notiz"),
            "run entry": lambda s: run_of(s, journal_entry="AE-1/9"),
            "run batch": lambda s: make_batch(
                self.kl, substance=s.order.substance, run=run_of(s)),
            "run withdrawal": lambda s: make_withdrawal(
                self.kl, make_vessel(self.kl, substance=s.order.substance),
                run_of(s), "1"),
            "run child task": lambda s: add_task(
                s.order, "other", parent=run_of(s), title="Child"),
            "run checklist item": lambda s: ChecklistItem.objects.create(
                task=run_of(s), text="1H-NMR", position=1),
            "run waiting": lambda s: Task.objects.filter(
                pk=run_of(s).pk).update(status="waiting"),
        }
        for label, dirty in cases.items():
            with self.subTest(condition=label):
                order = make_order(self.kl, "Aspirin")
                add_free_stages(self.client, order, 1)
                (stage,) = stages_of(order)
                dirty(stage)
                refused = self.post_stage(stage_remove_url(stage))
                self.assertEqual(levels(refused), [constants.ERROR])
                self.assertEqual(order.stages.count(), 1)


class AccessAndScopeTests(ComposerOrderCase):
    """Availability, validation, htmx responses and locks."""

    def test_not_on_an_order_with_a_sequence(self) -> None:
        """Scenario: Not on an order with a sequence."""
        self.create(sequence="SEQ-0001")
        sequenced = self.only_order()
        scratch = make_order(self.kl, "Aspirin")
        payload = composer_data(
            page(self.client.get(order_url(scratch))), scratch, name="Frei")

        root = page(self.client.get(order_url(sequenced)))
        text = root.text()
        for word in CONTROLS:
            self.assertNotIn(word, text)
        self.assertIsNone(composer_form(root, sequenced))
        first, second = stages_of(sequenced)
        for stage in (first, second):
            self.assert_stage_controls(root, stage)

        refused = self.client.post(stage_add_url(sequenced), payload)
        self.assertRedirects(refused, order_url(sequenced),
                             fetch_redirect_response=False)
        self.assertEqual(levels(refused), [constants.ERROR])
        self.assertEqual(sequenced.stages.count(), 2)

        for url in (stage_down_url(first), stage_remove_url(first)):
            with self.subTest(url=url):
                res = self.post_stage(url)
                self.assertEqual(levels(res), [constants.ERROR])
                self.assertEqual(sequenced.stages.count(), 2)

    def test_not_on_ended_failed_or_cancelled_orders(self) -> None:
        scratch = make_order(self.kl, "Aspirin")
        payload = composer_data(
            page(self.client.get(order_url(scratch))), scratch, name="Frei")
        for flags in (
                {"started": past(2), "ended": past(1), "done": 2},
                {"started": past(2), "ended": past(1), "failed": True},
                {"cancelled": True}):
            with self.subTest(flags=flags):
                order = make_order(self.kl, "Aspirin",
                                   stages=flags.get("done", 2),
                                   **{k: v for k, v in flags.items()
                                      if k != "done"})
                root = page(self.client.get(order_url(order)))
                for word in CONTROLS:
                    self.assertNotIn(word, root.text())
                self.assertIsNone(composer_form(root, order))
                first, second = stages_of(order)
                for stage in (first, second):
                    self.assert_stage_controls(root, stage)
                for url, data in (
                        (stage_add_url(order), payload),
                        (stage_down_url(first), {}),
                        (stage_remove_url(second), {})):
                    forget_messages(self.client)
                    res = self.client.post(url, data)
                    self.assertEqual(levels(res), [constants.ERROR])
                self.assertEqual(order.stages.count(), 2)

    def test_not_for_visitors(self) -> None:
        order = make_order(self.kl, "Aspirin", stages=2)
        s1, s2 = stages_of(order)
        self.client.logout()
        root = page(self.client.get(order_url(order)))
        for word in CONTROLS:
            self.assertNotIn(word, root.text())
        self.assertIsNone(composer_form(root, order))
        for stage in (s1, s2):
            self.assert_stage_controls(root, stage)
        for url in (stage_add_url(order), stage_up_url(s2),
                    stage_down_url(s1), stage_remove_url(s2)):
            res = self.client.post(url)
            self.assertEqual(res.status_code, 302)
            self.assertTrue(res["Location"].startswith("/accounts/login/"))
        self.assertEqual(order.stages.count(), 2)

    def test_composer_offers_only_active_procedures_and_entries(self) -> None:
        """Requirement: Stages put together by hand (non-withdrawn procedures
        and entries, refusing withdrawn ones)."""
        withdraw("OSDB-0006")
        withdraw_entry("OSDB-0009", position=2)
        order = make_order(self.kl, "Aspirin")
        root = page(self.client.get(order_url(order)))
        form = composer_form(root, order)
        self.assertIsNotNone(form)
        form_text = form.text()
        self.assertIn("OSDB-0009", form_text)
        self.assertIn("Sekundäre Benzylalkohole", form_text)
        self.assertNotIn("OSDB-0006", form_text)
        self.assertNotIn("Dibenzylidenaceton", form_text)

        # Check active vs withdrawn entries (direct or htmx).
        entry2 = ScopeEntry.objects.get(procedure__key="OSDB-0009", position=2)
        proc_select = next(
            (s for s in form.find_all("select")
             if any("OSDB-0009" in o.text() for o in s.find_all("option"))),
            None)
        self.assertIsNotNone(proc_select)
        proc_val = next(o.get("value") for o in proc_select.find_all("option")
                        if "OSDB-0009" in o.text())
        hx_url = proc_select.get("hx-get")
        if hx_url:
            entry_text = page(self.client.get(
                hx_url, {proc_select.get("name"): proc_val}, **HTMX)).text()
        else:
            entry_text = form_text
        self.assertIn("Eintrag 1", entry_text)
        self.assertIn("4-Acetylbiphenyl", entry_text)
        self.assertNotIn("Eintrag 2", entry_text)

        withdrawn_proc_entry = ScopeEntry.objects.get(
            procedure__key="OSDB-0006", position=1)
        for bad in (withdrawn_proc_entry, entry2):
            with self.subTest(entry=bad.pk):
                forget_messages(self.client)
                data = composer_data(root, order, entry=bad,
                                     client=self.client)
                res = self.client.post(stage_add_url(order), data)
                self.assertEqual(levels(res), [constants.ERROR])
                self.assertEqual(order.stages.count(), 0)

    def test_procedure_append_locks_collection_before_order_and_entry(
            self) -> None:
        order = make_order(self.kl, "Aspirin")
        entry = ScopeEntry.objects.get(procedure__key="OSDB-0009", position=1)
        calls = []
        hold = views.lock.hold
        get = QuerySet.get
        validate_entry = EntryChoice.clean

        def lock_collection() -> None:
            hold()
            calls.append("collection lock")

        def get_row(queryset: QuerySet, *args: Any, **kwargs: Any) -> Any:
            row = get(queryset, *args, **kwargs)
            if queryset.model is Order and queryset.query.select_for_update:
                calls.append("order row lock")
            return row

        def clean_entry(field: EntryChoice, value: str) -> Any:
            calls.append("entry validation")
            return validate_entry(field, value)

        with (mock.patch.object(views.lock, "hold", side_effect=lock_collection),
              mock.patch.object(QuerySet, "get", autospec=True,
                                side_effect=get_row),
              mock.patch.object(EntryChoice, "clean", autospec=True,
                                side_effect=clean_entry)):
            response = self.client.post(stage_add_url(order), {
                "mode": "procedure", "procedure": entry.procedure.key,
                "entry": str(entry.pk),
            })

        self.assertRedirects(response, order_url(order),
                             fetch_redirect_response=False)
        # Saving the new run can lock the already-held row for its position.
        self.assertEqual(calls[:3], ["collection lock", "order row lock",
                                     "entry validation"])
        self.assertEqual(order.stages.get().entry, entry)

    def test_missing_procedure_reports_one_specific_error(self) -> None:
        order = make_order(self.kl, "Aspirin")
        response = self.client.post(stage_add_url(order), {"mode": "procedure"})

        self.assertRedirects(response, order_url(order),
                             fetch_redirect_response=False)
        (message,) = sent_messages(response)
        self.assertEqual(message.level, constants.ERROR)
        self.assertIn("Wählen Sie eine Vorschrift", str(message))
        self.assertNotIn("Dieses Feld ist zwingend erforderlich", str(message))
        self.assertFalse(order.stages.exists())

    def test_free_stage_name_length_and_field_error(self) -> None:
        order = make_order(self.kl, "Aspirin")
        ok = self.add_free(order, name="A" * 60)
        self.assertEqual(ok.status_code, 302)
        self.assertEqual(order.stages.get().name, "A" * 60)

        bad = self.add_free(order, name="B" * 61)
        self.assertEqual(bad.status_code, 200)
        self.assertEqual(order.stages.count(), 1)
        bad_root = page(bad)
        form = composer_form(bad_root, order)
        self.assertIsNotNone(form)
        name_input = next(
            inp for inp in form.find_all("input")
            if inp.get("type", "text") in ("text", "")
            and inp.get("name"))
        self.assertTrue(errors_at(bad_root, name_input.get("name")))

    def test_htmx_requests_return_refreshed_outline(self) -> None:
        order = make_order(self.kl, "Aspirin")
        added = self.add_free(order, name="Erste", htmx=True)
        self.assertEqual(added.status_code, 200)
        added_root = page(added)
        self.assertEqual(added_root.find_all("html"), [])
        self.assertIsNotNone(added_root.find(id="task-outline"))
        self.assertIn("Stufe 1 · Erste", added_root.text())

        self.add_free(order, name="Zweite")
        s1, s2 = stages_of(order)
        moved = self.client.post(stage_up_url(s2), **HTMX)
        self.assertEqual(moved.status_code, 200)
        self.assertEqual(page(moved).find_all("html"), [])
        self.assertEqual([s.pk for s in stages_of(order)], [s2.pk, s1.pk])

        removed = self.client.post(stage_remove_url(s1), **HTMX)
        self.assertEqual(removed.status_code, 200)
        self.assertEqual(order.stages.count(), 1)

        # Refusal under htmx returns outline with error message.
        self.client.post(order_url(order, "start"))
        refused = self.client.post(stage_remove_url(s2), **HTMX)
        self.assertEqual(refused.status_code, 200)
        self.assertIn("lab-message--error", refused.content.decode())
        self.assertEqual(order.stages.count(), 1)

    def test_wrong_order_stage_404_and_get_405(self) -> None:
        order = make_order(self.kl, "Aspirin")
        other = make_order(self.kl, "Aspirin", stages=1)
        foreign = other.stages.get()
        for suffix in ("up", "down", "remove"):
            self.assertEqual(
                self.client.post(
                    order_url(order, f"stages/{foreign.pk}/{suffix}")
                ).status_code, 404)
        add_free_stages(self.client, order, 1)
        own = order.stages.get()
        for url in (stage_add_url(order), stage_up_url(own),
                    stage_down_url(own), stage_remove_url(own)):
            self.assertEqual(self.client.get(url).status_code, 405)
