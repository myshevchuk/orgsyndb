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
               order_form_data, order_url, page, run_of, substance_for,
               ticking)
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


def stage_add_url(order: Any) -> str:
    return order_url(order, "stages/add")


def stage_up_url(stage: Any) -> str:
    return order_url(stage.order, f"stages/{stage.pk}/up")


def stage_down_url(stage: Any) -> str:
    return order_url(stage.order, f"stages/{stage.pk}/down")


def stage_remove_url(stage: Any) -> str:
    return order_url(stage.order, f"stages/{stage.pk}/remove")


def composer_form(root: Any, order: Any) -> Any:
    """The stage-composer form on ``root``, or None."""
    return root.find("form", action=stage_add_url(order))


def _label_text(form: Any, control: Any) -> str:
    """The text of the label belonging to ``control`` inside ``form``."""
    parts = []
    cid = control.get("id")
    if cid:
        for lbl in form.find_all("label", attrs={"for": cid}):
            parts.append(lbl.text())
    parent_lbl = control.closest("label")
    if parent_lbl is not None:
        parts.append(parent_lbl.text())
    return " ".join(parts)


def _match_option(select: Any, *needles: str) -> str | None:
    for opt in select.find_all("option"):
        val = opt.get("value", "")
        if not val:
            continue
        text = opt.text()
        if any(needle in text or val == needle for needle in needles):
            return val
    return None


def _composer_mode(form: Any, entry: Any) -> tuple[str | None, str | None]:
    """The mode field name and value for free or procedure stages."""
    labels = (("Aus Vorschrift", "From procedure") if entry is not None
              else ("Freie Stufe", "Free stage"))
    for radio in form.find_all("input", type="radio"):
        text = _label_text(form, radio)
        if any(label in text for label in labels):
            return radio.get("name"), radio.get("value")
    for select in form.find_all("select"):
        val = _match_option(select, *labels)
        if val is not None:
            return select.get("name"), val
    return None, None


def _composer_selects(form: Any, mode_name: str | None) -> tuple[Any, Any]:
    """The procedure and entry selects inside ``form``."""
    selects = [s for s in form.find_all("select")
               if s.get("name") and s.get("name") != mode_name]
    proc_select = next(
        (s for s in selects
         if any(w in _label_text(form, s)
                for w in ("Vorschrift", "Procedure"))
         or any("OSDB-" in o.text() for o in s.find_all("option"))),
        selects[0] if selects else None,
    )
    entry_select = next(
        (s for s in selects if s is not proc_select), None)
    return proc_select, entry_select


def composer_data(root: Any, order: Any, *, entry: Any = None,
                  name: str = "", client: Any = None) -> dict[str, str]:
    """POST payload for ``/orders/<number>/stages/add/``, discovered from
    the rendered composer form on ``root`` when present."""
    form = composer_form(root, order)
    if form is None:
        if entry is None:
            return {"mode": "free", "name": name}
        return {"mode": "procedure", "procedure": entry.procedure.key,
                "entry": str(entry.pk)}
    data: dict[str, str] = {}
    mode_name, mode_val = _composer_mode(form, entry)
    if mode_name is not None and mode_val is not None:
        data[mode_name] = mode_val
    if entry is None:
        name_input = next(
            (inp for inp in form.find_all("input")
             if inp.get("type", "text") in ("text", "")
             and (any(w in _label_text(form, inp)
                      for w in ("Bezeichnung", "Name"))
                  or inp.get("name") == "name"
                  or inp.get("maxlength") == "60")),
            None,
        )
        data[name_input.get("name") if name_input is not None
             else "name"] = name
        return data
    proc_select, entry_select = _composer_selects(form, mode_name)
    proc_val = None
    if proc_select is not None:
        proc_name = proc_select.get("name")
        proc_val = _match_option(
            proc_select, entry.procedure.key, str(entry.procedure_id))
        if proc_val is None:
            sample = next((o.get("value", "") for o in
                           proc_select.find_all("option") if o.get("value")),
                          "")
            proc_val = (str(entry.procedure_id) if sample.isdigit()
                        else entry.procedure.key)
        data[proc_name] = proc_val
    if entry_select is not None:
        entry_name = entry_select.get("name")
        entry_val = _match_option(
            entry_select, str(entry.pk), f"Eintrag {entry.position}",
            f"Entry {entry.position}")
        if (entry_val is None and client is not None
                and proc_select is not None):
            hx_url = proc_select.get("hx-get") or entry_select.get("hx-get")
            if hx_url:
                frag = page(client.get(
                    hx_url, {proc_select.get("name"): proc_val},
                    HTTP_HX_REQUEST="true"))
                frag_select = frag.find("select") or frag
                entry_val = _match_option(
                    frag_select, str(entry.pk), f"Eintrag {entry.position}",
                    f"Entry {entry.position}")
        data[entry_name] = entry_val if entry_val is not None else str(
            entry.pk)
    return data


def add_free_stage(client: Any, order: Any, name: str = "", *,
                   htmx: bool = False) -> Any:
    """Post a free stage to ``order`` via the composer endpoint."""
    root = page(client.get(order_url(order)))
    data = composer_data(root, order, name=name)
    headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
    return client.post(stage_add_url(order), data, **headers)


def add_entry_stage(client: Any, order: Any, entry: Any, *,
                    htmx: bool = False) -> Any:
    """Post a procedure scope-entry stage to ``order`` via the composer."""
    root = page(client.get(order_url(order)))
    data = composer_data(root, order, entry=entry, client=client)
    headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
    return client.post(stage_add_url(order), data, **headers)


def add_free_stages(client: Any, order: Any, count: int,
                    *names: str) -> None:
    """Append ``count`` free stages to ``order`` via the composer view."""
    for index in range(count):
        name = names[index] if index < len(names) else ""
        response = add_free_stage(client, order, name=name)
        assert response.status_code == 302, (
            f"adding free stage {index + 1} gave {response.status_code}")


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
