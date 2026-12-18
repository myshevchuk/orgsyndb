"""Renaming a free stage (task-tracker: Stages put together by hand)."""

from collection.models import ScopeEntry
from django.contrib import messages

from tasks.models import Stage

from . import make_order, order_url, page, past, run_of, sent_messages
from .order_support import OrderCase, make_product_batch, stages_of
from .test_inventory_dialogs import errors_at

HTMX = {"HTTP_HX_REQUEST": "true"}


def rename_url(stage: Stage) -> str:
    return order_url(stage.order, f"stages/{stage.pk}/rename")


class StageRenameTests(OrderCase):

    def test_rename_worked_stage_records_history_and_respects_name_limit(
            self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=2)
        free, prescribed = stages_of(order)
        free.name = "Umkristallisation"
        free.save()
        run_of(free, journal_entry="AE-1/9")
        prescribed.entry = ScopeEntry.objects.get(
            procedure__key="OSDB-0009", position=1)
        prescribed.save()

        root = page(self.client.get(order_url(order)))
        self.assertIsNotNone(root.find("form", action=rename_url(free)))
        self.assertIsNone(root.find("form", action=rename_url(prescribed)))
        name = "Umkristallisation aus Ethanol"
        saved = self.client.post(rename_url(free), {"name": name}, **HTMX)
        self.assertEqual(saved.status_code, 200)
        outline = page(saved).find(id="task-outline")
        self.assertIsNotNone(outline)
        self.assertIn(f"Stufe 1 · {name}", outline.text())
        free.refresh_from_db()
        self.assertEqual(free.name, name)
        self.assertEqual(free.history.first().name, name)
        self.assertEqual(free.history.first().history_user, self.kl)

        too_long = self.client.post(rename_url(free), {"name": "X" * 61},
                                    **HTMX)
        self.assertEqual(too_long.status_code, 200)
        self.assertTrue(errors_at(page(too_long), "name"))
        free.refresh_from_db()
        self.assertEqual(free.name, name)

        invalid = self.client.post(rename_url(prescribed), {"name": "X"})
        self.assertRedirects(invalid, order_url(order),
                             fetch_redirect_response=False)
        self.assertEqual([msg.level for msg in sent_messages(invalid)],
                         [messages.ERROR])
        prescribed.refresh_from_db()
        self.assertFalse(prescribed.name)

    def test_free_stage_of_ended_order_can_have_its_name_cleared(self) -> None:
        order = make_order(self.kl, "Aspirin", started=past(1), stages=1,
                           done=1)
        make_product_batch(order)
        order.ended = past(3)
        order.save()
        stage = order.stages.get()
        stage.name = "Umkristallisation"
        stage.save()
        root = page(self.client.get(order_url(order)))
        self.assertIsNotNone(root.find("form", action=rename_url(stage)))
        saved = self.client.post(rename_url(stage), {"name": ""})
        self.assertRedirects(saved, order_url(order),
                             fetch_redirect_response=False)
        stage.refresh_from_db()
        self.assertFalse(stage.name)
        self.assertEqual(stage.status, "done")

    def test_failed_or_cancelled_order_cannot_rename_a_stage(self) -> None:
        for fields in ({"cancelled": True},
                       {"started": past(1), "ended": past(3), "failed": True}):
            with self.subTest(fields=fields):
                order = make_order(self.kl, "Aspirin", stages=1, **fields)
                stage = order.stages.get()
                before = stage.history.count()
                url = rename_url(stage)
                root = page(self.client.get(order_url(order)))
                self.assertIsNone(root.find("form", action=url))
                refused = self.client.post(url, {"name": "X"})
                self.assertRedirects(refused, order_url(order),
                                     fetch_redirect_response=False)
                self.assertEqual([msg.level for msg in sent_messages(refused)],
                                 [messages.ERROR])
                stage.refresh_from_db()
                self.assertFalse(stage.name)
                self.assertEqual(stage.history.count(), before)
