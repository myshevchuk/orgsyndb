"""Tests of the bookings against a closing order (end-product-inventory:
Vessels, Inventory forms; task-tracker: Order record, Orders in the admin;
the design's "Bookings against a closing order").

The first classes check that a booking prepared while the order was
open and stored after it closed is refused. The last ones overlap a
booking with a closure through two connections.
"""

import threading
from datetime import date
from decimal import Decimal
from typing import Any, Callable
from unittest import mock

from django.db import close_old_connections, connection, transaction
from django.test import Client, TransactionTestCase

from inventory.bookings import (correct_vessel, fill, record_batch, reverse,
                                reverse_withdrawal, transfer, withdraw)
from inventory.models import Batch, Item, Vessel, VesselMovement
from tasks.models import Order, Stage

from . import (make_item, make_order, make_place, make_user, order_url, past,
               run_of, sent_messages, substance_for)
from .inventory_support import NEW_BATCH, TODAY, InventoryCase, batch_data
from .inventory_support import snapshot as inventory_snapshot
from .order_support import make_product_batch

CLOSINGS = {"ended": {"ended": past(1)},
            "failed": {"ended": past(1), "failed": True},
            "cancelled": {"cancelled": True}}


def close(order: Order, how: str) -> None:
    """Close ORDER the way HOW says, without writing its flasks off, as a
    closure that committed between a booking's preparation and its
    storing leaves it."""
    Order.objects.filter(pk=order.pk).update(**CLOSINGS[how])


class PreparedWhileOpenTests(InventoryCase):
    """Requirement: Vessels (recording a batch from a step and every
    booking on a flask check the order's state in the transaction that
    books, so one prepared while the order was open and stored after it
    closed is refused and changes nothing)."""

    def setUp(self) -> None:
        super().setUp()
        self.order = make_order(self.kl, "CH-0012", stages=2, started=past(1))
        self.step = self.order.stages.get(position=2)
        self.flask = make_product_batch(self.order, "2", "g", flask=True
                                        ).vessels.get()
        self.stocked = self.item("CH-0012", size="10", unit="umol",
                                 quantity=0)
        self.other = make_order(self.kl, "Aspirin", stages=1,
                                started=past(1))

    def prepared_flask(self) -> Vessel:
        """The flask as a caller read it while the order was open, its
        batch, step and order cached."""
        flask = Vessel.objects.select_related(
            "batch__run__order").get(pk=self.flask.pk)
        self.assertEqual(flask.batch.run.order.state, "running")
        return flask

    def test_a_batch_prepared_while_the_order_was_open_is_refused(
            self) -> None:
        for how in CLOSINGS:
            with self.subTest(how=how):
                order = make_order(self.kl, "CH-0012", stages=1,
                                   started=past(1))
                step = Stage.objects.select_related("order").get(
                    order=order)
                self.assertEqual(step.order.state, "running")
                close(order, how)
                with self.refusing():
                    record_batch(
                        self.kl, substance=order.substance,
                        number=f"K-{how}", run=run_of(step),
                        amount=Decimal("1"), unit="g")
        self.assertEqual(Batch.objects.count(), 1)

    def test_a_batch_form_opened_while_the_order_was_open(self) -> None:
        """The form is shown while the order runs, the order then ends, and
        the post is refused."""
        from . import context_form, field_value, page
        self.client.force_login(self.kl)
        order = make_order(self.kl, "CH-0012", stages=1, started=past(1))
        step = order.stages.get()
        run = run_of(step)
        url = f"{NEW_BATCH}?run={run.pk}"
        root = page(self.client.get(url))
        self.assertEqual(field_value(root, "substance"),
                         str(order.substance_id))
        close(order, "ended")
        before = inventory_snapshot()
        done = self.client.post(url, batch_data(
            run=str(run.pk), amount="1", unit="g", number="K-1"))
        self.assertEqual(done.status_code, 200)
        self.assertTrue(context_form(done).errors)
        self.assertEqual(inventory_snapshot(), before)

    def test_bookings_on_a_flask_prepared_while_the_order_was_open_are_refused(
            self) -> None:
        for how in CLOSINGS:
            Order.objects.filter(pk=self.order.pk).update(
                ended=None, failed=False, cancelled=False)
            flask = self.prepared_flask()
            close(self.order, how)
            self.assertEqual(Vessel.objects.get(pk=flask.pk).amount,
                             Decimal("2000"))
            attempts: dict[str, Callable[[], Any]] = {
                "fill": lambda: fill(self.kl, self.stocked, count=1,
                                     vessel=flask),
                "withdraw": lambda: withdraw(
                    self.kl, flask, run=run_of(self.other.stages.get()),
                    amount=Decimal("0.5")),
                "transfer": lambda: transfer(
                    self.kl, flask, amount=Decimal("1"),
                    location=make_place("Shelf")),
                "correct": lambda: correct_vessel(
                    self.kl, flask, amount=Decimal("1"), note="x"),
            }
            for name, attempt in attempts.items():
                with self.subTest(how=how, booking=name), self.refusing():
                    attempt()

    def test_a_reversal_prepared_while_the_order_was_open_is_refused(
            self) -> None:
        filling = fill(self.kl, self.stocked, count=1, vessel=self.flask)
        taken = withdraw(self.kl, self.flask,
                         run=run_of(self.other.stages.get()),
                         amount=Decimal("0.5"))
        close(self.order, "ended")
        with self.refusing():
            reverse(self.kl, filling, note="doppelt")
        with self.refusing():
            reverse_withdrawal(self.kl, taken)
        self.assertEqual(Item.objects.get(pk=self.stocked.pk).quantity, 1)

    def test_a_stored_vessel_of_the_closed_order_is_not_affected(
            self) -> None:
        batch = self.flask.batch
        from . import make_vessel
        stored = make_vessel(self.kl, batch, unit="g", amount="1",
                             location="Shelf")
        close(self.order, "ended")
        fill(self.kl, self.stocked, count=1, vessel=stored)
        correct_vessel(self.kl, stored, amount=Decimal("0.5"), note="x")
        self.assertEqual(Vessel.objects.get(pk=stored.pk).amount,
                         Decimal("500"))


class OverlapTests(TransactionTestCase):
    """Two connections overlap a booking with a closure, either winning
    (Vessels: this holds for bookings and closures that overlap)."""

    TIMEOUT = 20

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL", "Klara", "Lehmann")
        self.boss = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)
        self.cinnamic = substance_for("CH-0012")
        self.order = make_order(self.kl, self.cinnamic, stages=2,
                                started=past(1))
        self.step = self.order.stages.get(position=2)

    # -- plumbing ----------------------------------------------------

    def run_in_thread(self, work: Callable[[], Any]
                      ) -> tuple[threading.Thread, dict[str, Any]]:
        """Run WORK in a thread of its own, with its own connection, and
        return the thread and a dict that gets its ``result`` or its
        ``error``."""
        outcome: dict[str, Any] = {"done": threading.Event()}

        def target() -> None:
            try:
                outcome["result"] = work()
            except BaseException as error:
                outcome["error"] = error
            finally:
                connection.close()
                outcome["done"].set()

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return thread, outcome

    def holding(self, booking: Callable[[], Any]
                ) -> tuple[threading.Event, threading.Event,
                           threading.Thread, dict[str, Any]]:
        """Run BOOKING in a transaction that stays open until the
        returned ``release`` event is set; the ``held`` event is set once
        BOOKING has run."""
        held, release = threading.Event(), threading.Event()

        def work() -> Any:
            with transaction.atomic():
                result = booking()
                held.set()
                release.wait(self.TIMEOUT)
            return result

        thread, outcome = self.run_in_thread(work)
        return held, release, thread, outcome

    def end(self, order: Order) -> Any:
        """The response to the end action of ORDER, posted by a client of
        its own."""
        client = Client()
        client.force_login(self.kl)
        try:
            return client.post(order_url(order, "end"))
        finally:
            close_old_connections()

    def blocked(self, outcome: dict[str, Any]) -> bool:
        """Whether the thread of OUTCOME is still waiting after a moment
        in which a request that took no lock would have finished."""
        return not outcome["done"].wait(1.0)

    # -- a booking first, the closure second ----------------------------

    def test_a_batch_recording_committed_first_is_seen_by_the_closure(
            self) -> None:
        held, release, booker, booked = self.holding(
            lambda: record_batch(
                self.kl, substance=self.cinnamic, number="KL0412",
                run=run_of(self.step), amount=Decimal("2"), unit="g"))
        self.assertTrue(held.wait(self.TIMEOUT))
        closer, closed = self.run_in_thread(lambda: self.end(self.order))
        self.assertTrue(self.blocked(closed), "the closure did not wait")
        release.set()
        booker.join(self.TIMEOUT)
        closer.join(self.TIMEOUT)
        self.assertNotIn("error", booked, booked.get("error"))
        self.assertNotIn("error", closed, closed.get("error"))
        self.assertEqual(closed["result"].status_code, 302)
        order = Order.objects.get(pk=self.order.pk)
        self.assertEqual(order.state, "running")
        flask = Batch.objects.get(number="KL0412").vessels.get()
        self.assertEqual(flask.amount, Decimal("2000"))
        self.assertEqual(flask.movements.count(), 1)
        text = " ".join(m.message for m in sent_messages(closed["result"]))
        self.assertIn("KL0412", text)

    def test_a_flask_booking_committed_first_leaves_the_closure_the_rest(
            self) -> None:
        flask = make_product_batch(self.order, "2", "g", flask=True
                                   ).vessels.get()
        item = make_item(self.kl, "CH-0012", size="10", unit="umol",
                         quantity=0)
        held, release, booker, booked = self.holding(
            lambda: fill(self.kl, item, count=1, vessel=flask,
                         amount=Decimal("1.95")))
        self.assertTrue(held.wait(self.TIMEOUT))
        closer, closed = self.run_in_thread(lambda: self.end(self.order))
        self.assertTrue(self.blocked(closed), "the closure did not wait")
        release.set()
        booker.join(self.TIMEOUT)
        closer.join(self.TIMEOUT)
        self.assertNotIn("error", booked, booked.get("error"))
        self.assertNotIn("error", closed, closed.get("error"))
        self.assertEqual(Order.objects.get(pk=self.order.pk).state, "ended")
        self.assertEqual(Item.objects.get(pk=item.pk).quantity, 1)
        remainder = VesselMovement.objects.get(vessel=flask,
                                               kind="remainder")
        self.assertEqual(remainder.amount, Decimal("50"))
        self.assertEqual(Vessel.objects.get(pk=flask.pk).amount, 0)

    # -- the closure first, the booking second --------------------------

    def hold_closure(self, order: Order) -> tuple[
            threading.Event, threading.Event, threading.Thread,
            dict[str, Any]]:
        """Start the end action of ORDER and hold its transaction open at
        its first remainder; return the ``held`` and ``release``
        events."""
        held, release = threading.Event(), threading.Event()
        real_save = VesselMovement.save

        def save(movement: VesselMovement, *args: Any, **kwargs: Any
                 ) -> Any:
            if movement.kind == VesselMovement.Kind.REMAINDER \
                    and not held.is_set():
                held.set()
                release.wait(self.TIMEOUT)
            return real_save(movement, *args, **kwargs)

        patcher = mock.patch.object(VesselMovement, "save", save)
        patcher.start()
        self.addCleanup(patcher.stop)
        thread, outcome = self.run_in_thread(lambda: self.end(order))
        return held, release, thread, outcome

    def test_a_batch_recording_after_the_closure_is_refused(self) -> None:
        flask = make_product_batch(self.order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        held, release, closer, closed = self.hold_closure(self.order)
        self.assertTrue(held.wait(self.TIMEOUT))
        before = Batch.objects.count()
        booker, booked = self.run_in_thread(lambda: record_batch(
            self.kl, substance=self.cinnamic, number="KL0413",
            run=run_of(self.step), amount=Decimal("1"), unit="g"))
        self.assertTrue(self.blocked(booked), "the booking did not wait")
        release.set()
        closer.join(self.TIMEOUT)
        booker.join(self.TIMEOUT)
        self.assertNotIn("error", closed, closed.get("error"))
        self.assertEqual(closed["result"].status_code, 302)
        self.assertEqual(Order.objects.get(pk=self.order.pk).state, "ended")
        from inventory.bookings import Refused
        self.assertIsInstance(booked.get("error"), Refused)
        self.assertEqual(Batch.objects.count(), before)

    def test_a_flask_booking_after_the_closure_is_refused(self) -> None:
        flask = make_product_batch(self.order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        item = make_item(self.kl, "CH-0012", size="10", unit="umol",
                         quantity=0)
        held, release, closer, closed = self.hold_closure(self.order)
        self.assertTrue(held.wait(self.TIMEOUT))
        booker, booked = self.run_in_thread(lambda: fill(
            self.kl, item, count=1, vessel=flask, amount=Decimal("0.01")))
        self.assertTrue(self.blocked(booked), "the booking did not wait")
        release.set()
        closer.join(self.TIMEOUT)
        booker.join(self.TIMEOUT)
        from inventory.bookings import Refused
        self.assertIsInstance(booked.get("error"), Refused)
        self.assertEqual(Item.objects.get(pk=item.pk).quantity, 0)
        self.assertEqual(Vessel.objects.get(pk=flask.pk).amount, 0)

    def test_a_flask_correction_after_the_closure_is_refused(self) -> None:
        flask = make_product_batch(self.order, "2", "g", flask=True
                                   ).vessels.get()
        transfer(self.kl, flask, amount=Decimal("1.95"),
                 location=make_place("Shelf"))
        held, release, closer, closed = self.hold_closure(self.order)
        self.assertTrue(held.wait(self.TIMEOUT))
        booker, booked = self.run_in_thread(lambda: correct_vessel(
            self.kl, flask, amount=Decimal("1"), note="nachgewogen"))
        self.assertTrue(self.blocked(booked), "the booking did not wait")
        release.set()
        closer.join(self.TIMEOUT)
        booker.join(self.TIMEOUT)
        from inventory.bookings import Refused
        self.assertIsInstance(booked.get("error"), Refused)
        self.assertEqual(Vessel.objects.get(pk=flask.pk).amount, 0)

    # -- the admin loses to a batch that committed first -----------------

    def admin_post(self, order: Order, **over: Any) -> Any:
        """The response to the admin's change form of ORDER posted as it
        stands with OVER applied, by a client of its own."""
        client = Client()
        client.force_login(self.boss)
        url = f"/admin/tasks/order/{order.pk}/change/"
        try:
            page = client.get(url)
            form = page.context["adminform"].form
            data: dict[str, Any] = {}
            for name in form.fields:
                value = form[name].value()
                if value is True:
                    data[name] = "on"
                elif value is None:
                    data[name] = ""
                elif value is not False:
                    data[name] = (value.isoformat()
                                  if isinstance(value, date) else value)
            data.update({"stages-TOTAL_FORMS": "0",
                         "stages-INITIAL_FORMS": "0",
                         "stages-MIN_NUM_FORMS": "0",
                         "stages-MAX_NUM_FORMS": "1000"})
            data.update(over)
            return client.post(url, data)
        finally:
            close_old_connections()

    def test_an_admin_failure_loses_to_a_batch_that_committed_first(
            self) -> None:
        held, release, booker, booked = self.holding(
            lambda: record_batch(
                self.kl, substance=self.cinnamic, number="KL0412",
                run=run_of(self.step), amount=Decimal("2"), unit="g"))
        self.assertTrue(held.wait(self.TIMEOUT))
        closer, closed = self.run_in_thread(lambda: self.admin_post(
            self.order, ended=TODAY.isoformat(), failed="on"))
        self.assertTrue(self.blocked(closed), "the admin did not wait")
        release.set()
        booker.join(self.TIMEOUT)
        closer.join(self.TIMEOUT)
        self.assertNotIn("error", closed, closed.get("error"))
        response = closed["result"]
        self.assertEqual(response.status_code, 200)
        errors = response.context["adminform"].form.errors
        self.assertTrue({"failed", "ended"} & set(errors), sorted(errors))
        order = Order.objects.get(pk=self.order.pk)
        self.assertEqual((order.state, order.failed), ("running", False))
        flask = Batch.objects.get(number="KL0412").vessels.get()
        self.assertEqual(flask.amount, Decimal("2000"))

    def test_an_admin_substance_change_loses_to_a_batch_that_committed_first(
            self) -> None:
        other = substance_for("Aspirin")
        held, release, booker, booked = self.holding(
            lambda: record_batch(
                self.kl, substance=self.cinnamic, number="KL0412",
                run=run_of(self.step), amount=Decimal("2"), unit="g"))
        self.assertTrue(held.wait(self.TIMEOUT))
        changer, changed = self.run_in_thread(lambda: self.admin_post(
            self.order, substance=other.pk))
        self.assertTrue(self.blocked(changed), "the admin did not wait")
        release.set()
        booker.join(self.TIMEOUT)
        changer.join(self.TIMEOUT)
        self.assertNotIn("error", changed, changed.get("error"))
        response = changed["result"]
        self.assertEqual(response.status_code, 200)
        self.assertIn("substance", response.context["adminform"].form.errors)
        self.assertEqual(Order.objects.get(pk=self.order.pk).substance,
                         self.cinnamic)
