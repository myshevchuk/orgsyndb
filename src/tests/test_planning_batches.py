"""Tests of the batches of orders (production-planning: Batches of
orders; task-tracker: Order page; end-product-inventory: Batch page,
Inventory forms)."""

from datetime import date
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

from inventory.models import Batch
from tasks.models import Task

from django.test import override_settings

from . import (add_run, field_value, make_batch, make_order, make_vessel,
               order_url, past, run_of, substance_for)
from .inventory_support import NEW_BATCH, batch_data, batch_url
from .planning_support import PlanningCase

RECORD_DE = "Charge erfassen"
RECORD_EN = "Record batch"


def hrefs(root) -> list[str]:
    return [a.get("href") for a in root.find_all("a")]


class BatchCase(PlanningCase):

    def setUp(self) -> None:
        super().setUp()
        self.item("CH-0012", size="10", unit="umol", quantity=3)

    def running(self, substance: str = "CH-0012", stages: int = 2,
                **over):
        order = make_order(self.kl, substance=substance,
                           started=date(2026, 10, 1), stages=stages, **over)
        for stage in order.stages.all():
            run_of(stage)
        return order

    def order_page(self, order, signed_in: bool = False):
        return self.get(order_url(order), signed_in)

    def batch_page(self, batch):
        return self.get(batch_url(batch))

    def record_links(self, order, signed_in: bool = True):
        root = self.order_page(order, signed_in)
        return [a for a in root.find_all("a")
                if a.text() in (RECORD_DE, RECORD_EN)]


class LinkTests(BatchCase):
    """Requirement: Batches of orders (a batch made by a run belongs to
    that order, and to no other)."""

    def test_an_order_and_its_batch_link_each_other(self) -> None:
        order = self.running()
        batch = make_batch(self.kl, "CH-0012", number="KL0412",
                           run=run_of(order.stages.get(position=2)))
        self.assertIn(batch_url(batch), hrefs(self.order_page(order)))
        self.assertIn(order_url(order), hrefs(self.batch_page(batch)))

    def test_a_batch_without_a_step_links_no_order(self) -> None:
        """Scenario: A batch without a step."""
        order = self.running()
        batch = make_batch(self.kl, "CH-0012", number="KL0412")
        self.assertNotIn(batch_url(batch), hrefs(self.order_page(order)))
        self.assertNotIn(order_url(order), hrefs(self.batch_page(batch)))

    def test_a_batch_without_a_step_stays_unlinked_beside_one_with(
            self) -> None:
        """The link is the step: a batch of the same substance recorded
        without one stays unlinked while the order has a batch of its
        own."""
        order = self.running()
        make_batch(self.kl, "CH-0012", number="KL1",
                   run=run_of(order.stages.get(position=2)))
        loose = make_batch(self.kl, "CH-0012", number="KL2")
        self.assertNotIn(batch_url(loose), hrefs(self.order_page(order)))
        self.assertNotIn(order_url(order), hrefs(self.batch_page(loose)))

    def test_a_batch_belongs_to_the_order_of_its_step_alone(self) -> None:
        order = self.running()
        other = self.running()
        batch = make_batch(self.kl, "CH-0012", number="KL1",
                           run=run_of(other.stages.get(position=1)))
        self.assertNotIn(batch_url(batch), hrefs(self.order_page(order)))
        self.assertNotIn(order_url(order), hrefs(self.batch_page(batch)))
        self.assertIn(order_url(other), hrefs(self.batch_page(batch)))
        self.assertIn(batch_url(batch), hrefs(self.order_page(other)))

    def test_an_intermediate_batch_belongs_to_the_order_too(self) -> None:
        order = self.running()
        batch = make_batch(self.kl, substance=substance_for("Acetophenone"),
                           number="KL1",
                           run=run_of(order.stages.get(position=1)))
        self.assertIn(batch_url(batch), hrefs(self.order_page(order)))
        self.assertIn(order_url(order), hrefs(self.batch_page(batch)))

    def test_several_batches_of_one_step_are_all_linked(self) -> None:
        order = self.running()
        step = order.stages.get(position=2)
        batches = [make_batch(self.kl, "CH-0012", number=f"KL{n}",
                              run=run_of(step)) for n in range(3)]
        found = hrefs(self.order_page(order))
        for batch in batches:
            with self.subTest(batch=batch.number):
                self.assertIn(batch_url(batch), found)

    def test_a_cancelled_orders_batch_stays_linked(self) -> None:
        order = self.running(cancelled=True)
        batch = make_batch(self.kl, "CH-0012", number="KL1",
                           run=run_of(order.stages.get(position=1)))
        self.assertIn(batch_url(batch), hrefs(self.order_page(order)))
        self.assertIn(order_url(order), hrefs(self.batch_page(batch)))

    def test_the_batch_is_listed_under_the_step_that_made_it(self) -> None:
        order = self.running()
        batch = make_batch(self.kl, "CH-0012", number="KL1",
                           run=run_of(order.stages.get(position=2)))
        make_vessel(self.kl, batch, unit="g", amount="2", flask=True)
        root = self.order_page(order)
        first, second = order.stages.order_by("position")
        self.assertNotIn(batch_url(batch),
                         hrefs(root.find(id=f"stage-{first.pk}")))
        self.assertIn(batch_url(batch),
                      hrefs(root.find(id=f"stage-{second.pk}")))


class RecordLinkTests(BatchCase):
    """Requirement: Order page (`Charge erfassen` while the order is
    planned or running)."""

    def test_the_link_of_each_run_of_a_running_order(self) -> None:
        order = self.running()
        links = self.record_links(order)
        self.assertEqual(
            sorted(a.get("href") for a in links),
            sorted(f"{NEW_BATCH}?run={run.pk}"
                   for run in Task.objects.filter(order=order, kind="run")))
        self.assertEqual({a.text() for a in links}, {RECORD_DE})

    def test_a_stage_with_two_runs_has_a_link_for_each(self) -> None:
        order = self.running(stages=1)
        add_run(order.stages.get())
        self.assertEqual(len(self.record_links(order)), 2)

    def test_a_stage_without_a_run_has_no_link(self) -> None:
        order = make_order(self.kl, substance="CH-0012", stages=2,
                           started=date(2026, 10, 1))
        run_of(order.stages.get(position=2))
        self.assertEqual(len(self.record_links(order)), 1)

    def test_a_planned_order_offers_it_too(self) -> None:
        order = make_order(self.kl, substance="CH-0012", stages=1)
        run_of(order.stages.get())
        self.assertEqual(len(self.record_links(order)), 1)

    def test_the_english_label(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        links = self.record_links(self.running())
        self.assertEqual({a.text() for a in links}, {RECORD_EN})

    def test_the_link_needs_a_signed_in_user(self) -> None:
        self.assertEqual(self.record_links(self.running(),
                                           signed_in=False), [])

    def test_an_order_that_is_not_planned_or_running_offers_none(self) -> None:
        for fields in ({"ended": date(2026, 10, 30)},
                       {"cancelled": True},
                       {"ended": date(2026, 10, 30), "failed": True}):
            with self.subTest(**fields):
                order = self.running(**fields)
                self.assertEqual(self.record_links(order), [])

    def test_an_order_without_runs_offers_none(self) -> None:
        order = make_order(self.kl, substance="CH-0012",
                           started=date(2026, 10, 1))
        self.assertEqual(self.record_links(order), [])


class BatchFromARunTests(BatchCase):

    def test_a_batch_from_an_orders_run(self) -> None:
        """Scenario: A batch from an order's step."""
        order = self.running("CH-0012", stages=2)
        last = run_of(order.stages.get(position=2))
        root = self.order_page(order, signed_in=True)
        workspace = root.find(id=f"stage-{last.stage_id}")
        links = [a for a in workspace.find_all("a")
                 if a.text() == RECORD_DE]
        self.assertEqual([a.get("href") for a in links],
                         [f"{NEW_BATCH}?run={last.pk}"])
        href = links[0].get("href")
        form = self.get(href)
        self.assertEqual(field_value(form, "substance"),
                         str(order.substance_id))
        done = self.client.post(href, batch_data(
            substance=field_value(form, "substance"), number="KL0412",
            run=field_value(form, "run"), amount="2", unit="g"))
        self.assertEqual(done.status_code, 302)
        batch = Batch.objects.get()
        self.assertEqual(
            (batch.number, batch.substance, batch.source, batch.run),
            ("KL0412", order.substance, "made", last))
        flask = batch.vessels.get()
        self.assertEqual((flask.flask, flask.amount),
                         (True, Decimal("2000")))
        self.assertIn(batch_url(batch), hrefs(self.order_page(order)))
        self.assertIn(order_url(order), hrefs(self.batch_page(batch)))

    def test_the_query_of_the_link_fills_the_form(self) -> None:
        order = self.running("CH-0012", stages=1)
        run = run_of(order.stages.get())
        parts = urlsplit(self.record_links(order)[0].get("href"))
        self.assertEqual(parts.path, NEW_BATCH)
        self.assertEqual(parse_qs(parts.query), {"run": [str(run.pk)]})

    def test_a_batch_from_a_run_of_a_planned_order(self) -> None:
        order = make_order(self.kl, substance="CH-0012", stages=1)
        run = run_of(order.stages.get())
        self.client.force_login(self.kl)
        done = self.client.post(
            f"{NEW_BATCH}?run={run.pk}", batch_data(
                run=str(run.pk), amount="1", unit="g", number="KL1"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Batch.objects.get().run, run)

    def test_the_run_of_the_address_is_the_batchs(self) -> None:
        """`?run=<id>` records a batch made by that run, whatever run
        the posted input names."""
        order = make_order(self.kl, substance="CH-0012", stages=2)
        first, second = (run_of(stage)
                         for stage in order.stages.order_by("position"))
        self.client.force_login(self.kl)
        done = self.client.post(
            f"{NEW_BATCH}?run={first.pk}", batch_data(
                run=str(second.pk), amount="1", unit="g", number="KL1"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Batch.objects.get().run, first)

    def test_the_form_of_an_ended_orders_run_is_refused(self) -> None:
        order = make_order(self.kl, substance="CH-0012", stages=1,
                           started=past(1), ended=past(2))
        run = run_of(order.stages.get())
        self.client.force_login(self.kl)
        done = self.client.post(
            f"{NEW_BATCH}?run={run.pk}", batch_data(
                run=str(run.pk), amount="1", unit="g", number="KL1"))
        self.assertEqual(done.status_code, 200)
        self.assertEqual(Batch.objects.count(), 0)
