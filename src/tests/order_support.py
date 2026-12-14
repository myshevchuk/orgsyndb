"""A test case shared by the tests of the order record, its forms, its
page and its actions (task-tracker): accounts, the demo registry, and
the base collection procedures and sequences, so that ``SEQ-0001`` and
``SEQ-0002`` exist.

Nothing here imports the ``orders`` or ``collection`` package at module
level.
"""

from datetime import date
from typing import Any

from django.test import TestCase

from . import (add_stages, berlin, edit_data, load_demo_registry, make_batch,
               make_demo_accounts, make_demo_notebooks, make_user, make_vessel,
               order_form_data, order_url, run_of, substance_for, ticking)
from .collection_support import seed_base_collection
from .inventory_support import Refusals

NEW = "/orders/new/"
NEW_BATCH = "/inventory/batches/new/"
NOW = berlin(2026, 11, 4, 8)
TODAY_ISO = "2026-11-04"


class OrderCase(TestCase):
    """A database with the accounts ``kl`` and ``ae``, the demo
    registry, the demo accounts, the substance ``aspirin`` and the base
    collection procedures and sequences. ``kl`` is signed in."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.ae = make_user("ae", "AE", "Anna", "Eisele")
        load_demo_registry()
        make_demo_accounts()
        make_demo_notebooks()
        substance_for("Aspirin")
        seed_base_collection()

    def setUp(self) -> None:
        self.client.force_login(self.kl)

    def create(self, **fields: str) -> Any:
        """Post the new-order form with ``fields`` over the defaults of
        ``order_form_data``; return the response."""
        return self.client.post(NEW, order_form_data(**fields))

    def change(self, order: Any, **fields: str) -> Any:
        """Post the edit form of ``order`` as it stands with ``fields``
        replacing values; return the response."""
        data = edit_data(order, **fields)
        if data.get("priority") is None:
            data["priority"] = ""
        if "planned_start" not in fields:
            planned = getattr(order, "planned_start", None)
            data["planned_start"] = planned.isoformat() if planned else ""
        return self.client.post(order_url(order, "edit"), data)

    def only_order(self) -> Any:
        from tasks.models import Order
        return Order.objects.get()


def history_text(root) -> str:
    """The text of the page below the heading of the change history."""
    text = root.text()
    for heading in ("Änderungen", "History"):
        if heading in text:
            return text.split(heading, 1)[1]
    raise AssertionError("the page shows no history")


def make_product_batch(order: Any, amount: str = "5", unit: str = "g",
                       flask: bool = False, **extra: Any) -> Any:
    """A made batch of ``order``'s substance recorded from the first run
    of the order's last stage, which is added when it has none, so that
    it is a product batch of the order (task-tracker "Order record"),
    with one vessel holding ``amount`` of ``unit``, a flask when
    ``flask`` is true and a stored vessel otherwise; return the batch.
    The rows are written as they stand, so the order may be in any
    state. ``extra`` replaces what ``make_batch`` takes."""
    if not order.stages.exists():
        add_stages(order, 1)
    run = run_of(order.stages.order_by("position").last())
    batch = make_batch(order.created_by, **{
        "substance": order.substance, "run": run,
        "journal_entry": run.journal_entry, "source": "made",
        "yield_amount": amount, "yield_unit": unit, **extra})
    make_vessel(order.created_by, batch, unit=unit, amount=amount,
                flask=flask)
    return batch


def radio_value(root: Any, name: str) -> str | None:
    """The value of the checked radio input named ``name``, or None."""
    scope = root.find("main") or root
    radios = scope.find_all("input", name=name, type="radio")
    return next((r.get("value") for r in radios if "checked" in r.attrs),
                None)


def stages_of(order: Any) -> list[Any]:
    """The stages of ``order``, in order."""
    return list(order.stages.order_by("position"))


class StageCase(Refusals, OrderCase):
    """The order case with a clock that stands at 2026-11-04 and ticks,
    for the tests of batches made by a run and of withdrawals into one;
    sequence ``SEQ-0002`` has the stages ``OSDB-0004``, making
    ``4-acetylbiphenyl``, and entry 1 of ``OSDB-0009``, which takes it
    and makes ``1-biphenyl-4-yl-ethanol``."""

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(ticking(NOW))

    def follow(self, sequence: str = "SEQ-0002", **fields: str) -> Any:
        """The only order, made through the form for an order of
        ``sequence`` that started on 2025-03-01 (``fields`` replace the
        form's values), with the sequence's product as its substance."""
        from collection.models import Sequence
        from tasks.models import Order
        target = str(Sequence.objects.get(key=sequence).target_id)
        started = fields.pop("started", "2025-03-01")
        self.create(**{"substance": target, "sequence": sequence, **fields})
        order = Order.objects.get()
        if started:
            order.started = date.fromisoformat(started)
            order.save(update_fields=["started"])
        return order
