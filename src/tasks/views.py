"""The order list, the order page, its actions and its forms."""

import math
from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch, prefetch_related_objects
from django.forms import Form
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext, pgettext_lazy
from django.views.decorators.http import (require_GET, require_POST,
                                          require_http_methods)
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from collection.models import EntrySubstance, Sequence, usable_sequences
from inventory.bookings import (FlaskRestRefused, Rest, close_flasks,
                                confirmation, flask_rests)
from inventory.figures import stock_of
from inventory.models import Article, Batch, Vessel, VesselMovement, shown
from journal.entries import entry_for
from orgsyndb_web import lock
from orgsyndb_web.dialogs import (FORM_TEMPLATE, fixes_choices, form_view,
                                  render_form, saved)
from orgsyndb_web.lists import (SortOrder, SortColumn, clean_choice,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, pick_selected, sort_value,
                                split_major)
from planning.plan import (Plan, Start, OrderPriority,
                           article as planning_article, stocked_intermediates,
                           stocked_substance_ids)
from planning.views import order_section
from registry.models import Substance, substance_id
from tasks.closing import amounts, disposal_warning
from tasks.forms import (ROUTE_SEQUENCE, ROUTE_STEPS, OrderBaseForm,
                         OrderEditForm, OrderForm)
from tasks.history import history_entries
from tasks.models import (FINISHED, OPEN_STATES, ORDER_LEVEL_ONCE,
                          ChecklistItem, Priority, State, Task, Order,
                          Stage, WorkStatus)
from tasks.stages import current_stage, finish_stages
from tasks.task_kinds import (WORK_ACTIONS, editable, stage_actions,
                              task_actions, waiting_for)

ORDERS_URL = "/orders/"
ORDER_COOKIE = "order-list-view"
ORDER_SPLIT_COOKIE = "order-list-split"
PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}
STATE_ORDER = {
    State.RUNNING: 0,
    State.PLANNED: 1,
    State.ENDED: 2,
    State.CANCELLED: 3,
}


def _progress_sort(row: tuple[Order, OrderPriority, str]) -> Any:
    done, total = row[0].stage_counts
    return done / total if total else None


ORDER_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("number", gettext_lazy("No."),
               lambda row: sort_value(row[0].number)),
    SortColumn("product", gettext_lazy("Product"),
               lambda row: sort_value(row[0].substance.shown_name)),
    SortColumn("priority", gettext_lazy("Priority"),
               lambda row: PRIORITY_ORDER.get(row[1].priority, 3)),
    SortColumn("assignee", gettext_lazy("Assignee"),
               lambda row: sort_value(
                   row[0].assignee.initials if row[0].assignee else "")),
    SortColumn("started", gettext_lazy("Started"),
               lambda row: sort_value(row[0].started)),
    SortColumn("ended", pgettext_lazy("date", "Ended"),
               lambda row: sort_value(row[0].ended)),
    SortColumn("progress", gettext_lazy("Progress"), _progress_sort),
    SortColumn("batch", gettext_lazy("Batch"),
               lambda row: sort_value(_first_product_number(row[0]))),
    SortColumn("report", gettext_lazy("Report"),
               lambda row: sort_value(
                   row[0].report_label)),
    SortColumn("qc", gettext_lazy("QC list"),
               lambda row: sort_value(
                   row[0].qc_label)),
    SortColumn("state", gettext_lazy("State"),
               lambda row: STATE_ORDER.get(row[0].state, 4)),
)
ORDER_CLASSES = {"product": "col-strong col-name", "priority": "col-strong"}

STATE_FILTERS = [
    ("active", gettext_lazy("Active")),
    ("planned", gettext_lazy("Planned")),
    ("running", gettext_lazy("Running")),
    ("followup", gettext_lazy("Follow-up")),
    ("ended", pgettext_lazy("state", "Ended")),
    ("cancelled", gettext_lazy("Cancelled")),
    ("all", gettext_lazy("All")),
]
STATE_TESTS: dict[str, Callable[[Order], bool]] = {
    "active": lambda order: order.active,
    "planned": lambda order: order.state == State.PLANNED,
    "running": lambda order: order.state == State.RUNNING,
    "followup": lambda order: order.needs_follow_up,
    "ended": lambda order: order.state == State.ENDED,
    "cancelled": lambda order: order.state == State.CANCELLED,
    "all": lambda order: True,
}


@dataclass(frozen=True)
class Filters:
    """The list's filters as the query gives them, each unknown value
    replaced by its default: STATE, a key of ``STATE_TESTS``; PERSON,
    initials, ``none`` or empty; PRIORITY, a priority or empty; and Q,
    the searched text."""

    state: str = "active"
    person: str = ""
    priority: str = ""
    q: str = ""

    @classmethod
    def from_query(cls, query: Any, initials: set[str]) -> "Filters":
        """Return the filters of QUERY, a mapping of GET parameters,
        given the INITIALS of every account."""
        state = query.get("state", "")
        person = query.get("person", "").strip()
        priority = query.get("priority", "")
        return cls(
            state=clean_choice(state, STATE_TESTS, "active"),
            person=("none" if person == "none"
                    else clean_choice(person.upper(), initials)),
            priority=clean_choice(priority, Priority.values),
            q=query.get("q", "").strip())

    def filter_pairs(self) -> list[tuple[str, str]]:
        """Return the non-default active filter pairs."""
        pairs: list[tuple[str, str]] = []
        if self.state != "active":
            pairs.append(("state", self.state))
        if self.person:
            pairs.append(("person", self.person))
        if self.priority:
            pairs.append(("priority", self.priority))
        if self.q:
            pairs.append(("q", self.q))
        return pairs

    def query_string(self) -> str:
        """Return the non-default active filter parameters encoded with a
        leading ``?``, or empty when all filters are at their defaults."""
        pairs = self.filter_pairs()
        return "?" + urlencode(pairs) if pairs else ""


def searched_text(order: Order) -> str:
    """The text the list's search looks in, folded for a comparison
    regardless of case: the number, the substance's names, the
    numbers of its batches and the note. The order's stages and their
    batches are read as prefetched."""
    substance = order.substance
    parts = [order.number, substance.name, substance.name_de,
             *(batch.number for batch in made_batches(order)), order.note]
    return "\n".join(parts).casefold()


def made_batches(order: Order) -> list[Batch]:
    """Return the batches the stages of ORDER made, in the order of their
    IDs, as prefetched with the stages (``stages__batches``)."""
    return sorted((batch for stage in order.stages.all()
                   for batch in stage.batches.all()),
                  key=lambda batch: batch.pk)


def product_numbers(order: Order) -> str:
    """Return the numbers of the product batches of ORDER, the made
    batches of its substance, in the order of their IDs, joined by
    ``, ``; the stages and their batches are read as prefetched."""
    return ", ".join(batch.number for batch in made_batches(order)
                     if batch.substance_id == order.substance_id)


def _first_product_number(order: Order) -> str:
    """Return the number of the first product batch of ORDER, as
    ``product_numbers`` orders them, or ``""`` when it has none."""
    return next((batch.number for batch in made_batches(order)
                 if batch.substance_id == order.substance_id), "")


def selected(orders: list[Order], filters: Filters,
             priorities: Mapping[int, OrderPriority]) -> list[Order]:
    """Return ORDERS matching the person, priority and search filters.

    PRIORITIES maps each order's ID to its displayed priority.
    """
    words = filters.q.casefold()
    return [
        order for order in orders
        if (not filters.person
            or (order.assignee is None if filters.person == "none"
                else order.assignee is not None
                and order.assignee.initials == filters.person))
        and (not filters.priority
             or priorities[order.pk].priority == filters.priority)
        and (not words or words in searched_text(order))]


def _order_detail_context(order: Order,
                          shown_priority: OrderPriority | None = None
                         ) -> dict[str, Any]:
    """Return the details-pane context for ORDER."""
    if shown_priority is None:
        shown_priority = Plan(timezone.localdate()).order_priority(order)
    stages = [
        shown_stage(stage)
        for stage in order.stages.select_related(
            "entry__procedure").order_by("position")
    ]
    return {
        "detail_order": order,
        "detail_shown": shown_priority,
        "detail_batches": list(order.product_batches().order_by("id")),
        "detail_stages": stages,
    }


@vary_on_cookie
@vary_on_headers("HX-Request")
def order_list(request: HttpRequest) -> HttpResponse:
    """List the orders the query's filters select, in the requested or
    default order, each with its priority, computed or entered, and the
    counts of planned, running and follow-up orders among those the
    filters other than the state select."""
    accounts = list(get_user_model().objects.order_by("initials"))
    filters = Filters.from_query(request.GET,
                                 {user.initials for user in accounts})
    sort_order = SortOrder.from_query(request.GET, ORDER_COLUMNS, "priority")
    orders = list(Order.objects.select_related("assignee", "substance")
                  .prefetch_related("stages__batches", "tasks"))
    plan = Plan(timezone.localdate())
    priorities = {order.pk: plan.order_priority(order) for order in orders}
    counted = selected(orders, filters, priorities)
    state_test = STATE_TESTS[filters.state]
    shown = sorted((order for order in counted if state_test(order)),
                   key=lambda order: order.sort_key(
                       priorities[order.pk].priority,
                       priorities[order.pk].slack))
    rows = sort_order.ordered([
        (order, priorities[order.pk], product_numbers(order))
        for order in shown
    ])
    chosen, selected_key = pick_selected(
        rows, request.GET.get("selected", ""), lambda row: row[0].number)
    filter_pairs = filters.filter_pairs()
    detail = (_order_detail_context(chosen[0], chosen[1]) if chosen
              else {"detail_order": None, "detail_shown": None,
                    "detail_batches": [], "detail_stages": []})
    response = render(request, "tasks/list.html", {
        "orders": rows,
        **detail,
        "selected": selected_key,
        "sort_order": sort_order,
        "headers": sort_order.headers(
            ORDERS_URL, filter_pairs, selected_key, ORDER_CLASSES),
        "view": list_view(request, ORDER_COOKIE),
        "major": split_major(request, ORDER_SPLIT_COOKIE, "first"),
        "filters": filters,
        "accounts": accounts,
        "state_filters": STATE_FILTERS,
        "priorities": Priority.choices,
        "counts": {
            "planned": sum(t.state == State.PLANNED for t in counted),
            "running": sum(t.state == State.RUNNING for t in counted),
            "followup": sum(t.needs_follow_up for t in counted),
        },
        "section": order_section(ORDERS_URL, plan,
                                 sum(order.active for order in orders)),
    })
    pairs = [*filter_pairs, *sort_order.pairs()]
    if selected_key:
        pairs.append(("selected", selected_key))
    return htmx_list_push_url(
        request, response,
        f"{ORDERS_URL}?{urlencode(pairs)}" if pairs else ORDERS_URL)


@require_GET
@vary_on_headers("HX-Request", "HX-Current-URL")
def order_detail(request: HttpRequest, number: str) -> HttpResponse:
    """Answer a GET htmx request with the details pane of order NUMBER,
    or redirect non-htmx GET requests to the order list with ``selected``
    naming the order. Answer 404 for an unknown number and 405 for
    methods other than GET."""
    order = get_object_or_404(
        Order.objects.select_related("assignee", "substance")
        .prefetch_related("tasks"), number=number)
    return htmx_detail_or_redirect(
        request, ORDERS_URL, order.number, "tasks/list.html#detail",
        lambda: _order_detail_context(order))


@dataclass(frozen=True)
class MadeBatch:
    """A batch a stage made as the order page lists it: the BATCH, the
    amount its FLASK holds, a pair of the amount and its unit, or None
    when it has no flask or the flask holds nothing, and the amounts
    STORED in its stored vessels, such pairs by unit."""

    batch: Batch
    flask: tuple[Decimal, str] | None = None
    stored: list[tuple[Decimal, str]] = field(default_factory=list)


@dataclass(frozen=True)
class ShownStage:
    """A stage of an order as its page lists it: its ID and POSITION; its
    PROCEDURE's ID, empty for a stage without an entry, and whether the
    entry or procedure is WITHDRAWN; the NUMBER of its entry, its
    position, for an entry of a general procedure that is not
    withdrawn, else None; the SIGNATURE of its entry when the entry is
    withdrawn, else empty; the day it was DONE_ON, or None; the BATCHES
    it made and the WITHDRAWALS booked into it, in the order of their
    IDs; the open vessels OFFERED for a withdrawal into it, empty unless
    the page offers one; and the JOURNAL_ENTRY it is written down in, or
    None."""

    id: int
    position: int
    procedure: str
    withdrawn: bool
    number: int | None
    signature: str
    done_on: Any
    batches: list[MadeBatch] = field(default_factory=list)
    withdrawals: list[VesselMovement] = field(default_factory=list)
    offered: list[Vessel] = field(default_factory=list)
    journal_entry: Any = None


def made_by(stage: Stage) -> list[MadeBatch]:
    """Return the batches STAGE made, in the order of their IDs, each
    with the amount of its flask while that holds one and the amounts of
    its stored vessels."""
    batches = getattr(stage, "prefetched_batches", None)
    if batches is None:
        batches = list(stage.batches.select_related(
            "substance", "journal_entry__notebook").prefetch_related(
                Prefetch("vessels", queryset=Vessel.objects.order_by("id"))
            ).order_by("id"))
    found = []
    for batch in batches:
        vessels = list(batch.vessels.all())
        flask = next((vessel for vessel in vessels
                      if vessel.flask and vessel.amount > 0), None)
        found.append(MadeBatch(
            batch=batch,
            flask=None if flask is None else (
                shown(flask.amount, flask.unit), flask.unit_label),
            stored=stock_of([vessel for vessel in vessels
                             if not vessel.flask])))
    return found


def shown_stage(stage: Stage, offer: bool = False,
                offered: list[Vessel] | None = None) -> ShownStage:
    """Return STAGE, its entry and procedure read, as its order's page
    lists it, with the batches it made and the withdrawals into it; when
    OFFER, with the open vessels of its substrates, or of any substance
    for a stage without an entry, as those offered for a withdrawal."""
    withdrawals = getattr(stage, "prefetched_withdrawals", None)
    if withdrawals is None:
        withdrawals = list(stage.vessel_movements.filter(
            kind=VesselMovement.Kind.WITHDRAWAL).select_related(
                "vessel__batch", "reversal").order_by("id"))
    records = {
        "id": stage.pk, "position": stage.position, "done_on": stage.done_on,
        "batches": made_by(stage),
        "withdrawals": withdrawals,
        "offered": (offered if offered is not None
                    else offered_vessels(stage)) if offer else [],
        "journal_entry": stage.journal_entry}
    entry = stage.entry
    if entry is None:
        return ShownStage(procedure="", withdrawn=False, number=None,
                          signature="", **records)
    procedure = entry.procedure
    return ShownStage(
        procedure=procedure.key,
        withdrawn=entry.withdrawn or procedure.withdrawn,
        number=entry.position if procedure.general and not entry.withdrawn
        else None,
        signature=entry.signature if entry.withdrawn else "", **records)


def offered_vessels(stage: Stage) -> list[Vessel]:
    """Return the open vessels a withdrawal into STAGE may come from:
    those of its substrates, or of any substance for a stage without an
    entry, by substance name, substance ID and vessel ID."""
    vessels = Vessel.objects.filter(amount__gt=0).select_related(
        "batch__substance")
    substrates = stage.substrates()
    if substrates is not None:
        vessels = vessels.filter(batch__substance__in=substrates)
    return list(vessels)


def _offered_by_stage(stages: list[Stage]) -> dict[int, list[Vessel]]:
    """Return the open vessels offered for withdrawal for each stage in
    STAGES, loading open vessels and entry substrates once."""
    all_open = list(Vessel.objects.filter(amount__gt=0).select_related(
        "batch__substance"))
    entry_ids = {stage.entry_id for stage in stages
                 if stage.entry_id is not None}
    substrates: dict[int, set[int]] = {}
    if entry_ids:
        for entry_id, substance_id in EntrySubstance.objects.filter(
                entry_id__in=entry_ids, role="substrate").values_list(
                    "entry_id", "substance_id"):
            substrates.setdefault(entry_id, set()).add(substance_id)
    offered: dict[int, list[Vessel]] = {}
    for stage in stages:
        if stage.entry_id is None:
            offered[stage.pk] = all_open
        else:
            needed = substrates.get(stage.entry_id, set())
            offered[stage.pk] = [vessel for vessel in all_open
                                 if vessel.batch.substance_id in needed]
    return offered


def outline_context(request: HttpRequest, order: Order) -> dict[str, Any]:
    """Return the outline's stages, tasks, actions and summary."""
    plan = Plan(timezone.localdate())
    stage_query = Stage.objects.select_related(
        "entry__procedure", "journal_entry__notebook").prefetch_related(
        "entry__procedure__revisions",
        Prefetch(
            "batches",
            queryset=Batch.objects.select_related(
                "substance", "journal_entry__notebook").prefetch_related(
                Prefetch("vessels", queryset=Vessel.objects.order_by("id"))
            ).order_by("id"),
            to_attr="prefetched_batches",
        ),
        Prefetch(
            "vessel_movements",
            queryset=VesselMovement.objects.filter(
                kind=VesselMovement.Kind.WITHDRAWAL).select_related(
                "vessel__batch", "reversal").order_by("id"),
            to_attr="prefetched_withdrawals",
        ),
    ).order_by("position")
    task_query = Task.objects.select_related(
        "assignee", "batch", "item__article__substance").prefetch_related(
            Prefetch("checklist", queryset=(
                ChecklistItem.objects.select_related("done_by"))))
    prefetch_related_objects(
        [order], Prefetch("stages", queryset=stage_query),
        Prefetch("tasks", queryset=task_query))
    stages = list(order.stages.all())
    tasks = list(order.tasks.all())
    recording = request.user.is_authenticated and order.state in OPEN_STATES
    can_edit = request.user.is_authenticated and editable(order)
    offered = _offered_by_stage(stages) if recording else {}
    current = current_stage(stages) if order.state in OPEN_STATES else None
    by_stage = defaultdict(list)
    by_parent = defaultdict(list)
    roots = []
    for task in tasks:
        if task.stage_id:
            by_stage[task.stage_id].append(task)
        elif task.parent_id:
            by_parent[task.parent_id].append(task)
        else:
            roots.append(task)

    def shown_task(task: Task) -> dict[str, Any]:
        checks = list(task.checklist.all())
        waiting = (current is not None and task.at_order_level
                   and task.kind in ORDER_LEVEL_ONCE
                   and not task.finished)
        children = by_parent[task.pk]
        return {
            "work": task, "anchor": f"task-{task.pk}",
            "waiting_label": waiting_for(current) if waiting else "",
            "checks": checks,
            "child_counts": _work_counts(children),
            "check_counts": _check_counts(checks),
            "filled": task.filled,
            "actions": _work_buttons(task_actions(order, task))
            if can_edit else [],
            "children": [shown_task(child) for child in children],
        }

    stage_items = ChecklistItem.objects.filter(
        stage__order=order).select_related("done_by")
    by_checklist = defaultdict(list)
    for check in stage_items:
        by_checklist[check.stage_id].append(check)
    stage_work = []
    allowed = stage_actions(order, stages) if can_edit else {}
    next_work = None
    for stage in stages:
        waiting = current is not None and stage.position > current.position
        children = by_stage[stage.pk]
        stage_work.append({
            "stage": shown_stage(stage, recording, offered.get(stage.pk)),
            "record": stage, "current": stage == current,
            "procedure_title": (stage.entry.procedure.shown_title
                                if stage.entry_id and not stage.entry.withdrawn
                                else ""),
            "waiting_label": waiting_for(current) if waiting else "",
            "actions": _work_buttons(allowed.get(stage.pk, [])),
            "tasks": [shown_task(child) for child in children],
            "task_counts": _work_counts(children),
            "checks": by_checklist[stage.pk],
            "check_counts": _check_counts(by_checklist[stage.pk]),
        })
    if current is not None:
        next_work = (current.label, current.get_status_display(),
                     f"stage-{current.pk}")
    open_ids = {row.pk for row in order.open_tasks}
    if next_work is None and editable(order):
        ordered = [row for stage in stages for row in by_stage[stage.pk]]
        for root in roots:
            ordered.append(root)
            ordered.extend(by_parent[root.pk])
        first = next((row for row in ordered if row.pk in open_ids), None)
        if first is not None:
            prefix = ("followup-"
                      if order.state == State.ENDED and first.stage_id else "")
            next_work = (first.label, first.get_status_display(),
                         f"{prefix}task-{first.pk}")
    stage_follow_up = [
        (stage["record"].label, row)
        for stage in stage_work for row in stage["tasks"]
        if row["work"].pk in open_ids
    ] if order.state == State.ENDED else []
    checks = [*stage_items, *(check for row in tasks
                              for check in row.checklist.all())]
    stage_counts = _work_counts(stages)
    actions = ([(name, action.label) for name, action in ACTIONS.items()
                if action.applies(order)] if request.user.is_authenticated
               else [])
    return {
        "order": order,
        "recording": recording,
        "work_editable": can_edit,
        "actions": actions,
        "confirm_failure": (
            any(name == "fail" for name, _ in actions)
            and any(batch.flask is not None for stage in stage_work
                    for batch in stage["stage"].batches)),

        "stages": stage_work,
        "stage_counts": stage_counts,
        "task_counts": _work_counts(tasks),
        "check_counts": _check_counts(checks),
        "top_tasks": [shown_task(row) for row in roots],
        "follow_up_counts": _work_counts(roots),
        "stage_follow_up": stage_follow_up,
        "next_work": next_work,
        "shown": plan.order_priority(order),
        "articles": plan.articles_of(order),
        "product_batches": list(order.product_batches().order_by("id")),
        "history": history_entries(order),
    }


def _work_counts(rows: list[Stage] | list[Task]) -> tuple[int, int]:
    """Return finished and total work counts."""
    return sum(row.finished for row in rows), len(rows)


def _check_counts(rows: list[ChecklistItem]) -> tuple[int, int]:
    """Return ticked and total checklist counts."""
    return sum(row.done_on is not None for row in rows), len(rows)


def _work_buttons(actions: list[str]) -> list[tuple[str, Any]]:
    """Return the names and labels of ACTIONS."""
    return [(name, WORK_ACTIONS[name][1]) for name in actions]


def order_page(request: HttpRequest, number: str) -> HttpResponse:
    """Show order NUMBER with its outline, order data and change history."""
    order = get_object_or_404(Order.objects.select_related(
        "assignee", "created_by", "substance", "sequence"), number=number)
    return render(request, "tasks/page.html", outline_context(request, order))


def _article_context_line(substance: Substance) -> str:
    """Return the context line for SUBSTANCE when it has an article,
    including forecast runway and latest start when available."""
    article_obj = Article.objects.filter(substance_id=substance.pk).first()
    if article_obj is None:
        return ""
    if not article_obj.article_number:
        return substance.shown_name
    parts = [f"{article_obj.article_number} · {substance.shown_name}"]
    found = planning_article(article_obj.article_number, timezone.localdate())
    if found is not None:
        if found.runway is not None:
            count = math.floor(found.runway)
            runway_days = ngettext(
                "%(count)s day", "%(count)s days", count
            ) % {"count": count}
            parts.append(_("Runway %(days)s") % {"days": runway_days})
        if found.latest_start is not None:
            parts.append(_("Latest start %(date)s") % {
                "date": date_format(found.latest_start)})
    return " · ".join(parts)


def _new_order_context(
    query: Any,
    usable: list[Sequence],
    starts_by_key: dict[str, Start],
) -> tuple[dict[str, Any], str]:
    """Return initial form values and the heading context line from QUERY."""
    raw_substance = query.get("substance", "").strip()
    raw_sequence = query.get("sequence", "").strip()
    raw_start = query.get("start_step", "").strip()

    queried_substance = None
    if raw_substance:
        pk = substance_id(raw_substance)
        if pk is not None:
            queried_substance = Substance.objects.filter(pk=pk).first()

    usable_by_key = {seq.key: seq for seq in usable}
    candidate = usable_by_key.get(raw_sequence)
    if candidate is not None and (
        (queried_substance is not None
         and candidate.target_id == queried_substance.pk)
        or not raw_substance
    ):
        counted_sequence = candidate
    else:
        counted_sequence = None

    initial: dict[str, Any] = {}
    if queried_substance is not None:
        initial["substance"] = str(queried_substance.pk)
    elif raw_substance:
        initial["substance"] = raw_substance
    elif counted_sequence is not None:
        initial["substance"] = str(counted_sequence.target_id)

    if counted_sequence is not None:
        chosen_sequence = counted_sequence
        initial["route"] = ROUTE_SEQUENCE
    elif queried_substance is not None:
        matching = [seq for seq in usable
                    if seq.target_id == queried_substance.pk]
        if matching:
            chosen_sequence = matching[0]
            initial["route"] = ROUTE_SEQUENCE
        else:
            chosen_sequence = None
            initial["route"] = ROUTE_STEPS
    elif raw_substance:
        chosen_sequence = None
        initial["route"] = ROUTE_STEPS
    else:
        chosen_sequence = None
        initial["route"] = ROUTE_SEQUENCE

    if chosen_sequence is not None:
        initial["sequence"] = chosen_sequence.key
    if raw_start:
        initial["start_step"] = raw_start
    elif chosen_sequence is not None:
        initial["start_step"] = starts_by_key[chosen_sequence.key].step

    context_line = ""
    if queried_substance is not None:
        context_line = _article_context_line(queried_substance)
    elif not raw_substance and counted_sequence is not None:
        context_line = f"{counted_sequence.key} · {counted_sequence.title}"
    return initial, context_line


def order_form(request: HttpRequest, form_class: type[OrderBaseForm],
               order: Order, title: str, initial: dict[str, Any] | None = None,
               *, context_line: str | None = None, width: str | None = None,
               form_kwargs: dict[str, Any] | None = None) -> HttpResponse:
    """Show FORM_CLASS for ORDER headed TITLE, with the INITIAL values
    given, or save the posted form and answer the save with a message
    (see ``saved``); a form with errors shows again.

    A posted form is checked and saved in one transaction that holds
    the transaction lock and, for an existing order, its row, so that the
    stages it checks are the stages it changes.
    """
    created = order.pk is None
    extra = form_kwargs or {}
    context: dict[str, Any] = {
        "title": title,
        "context_line": ("" if created else order.number)
        if context_line is None else context_line,
        "cancel": ORDERS_URL if created
        else reverse("order", kwargs={"number": order.number}),
    }
    if width:
        context["width"] = width
    template = FORM_TEMPLATE
    if request.method == "POST":
        with transaction.atomic():
            lock.hold()
            if not created:
                order = Order.objects.select_for_update().get(pk=order.pk)
            form = form_class(request.POST, instance=order,
                              user=request.user, **extra)
            stored = None
            if form.is_valid():
                changed = set(form.changed_data) - {"show_all"}
                try:
                    stored = form.save() if created or changed else order
                except FlaskRestRefused as refused:
                    if order.state == State.ENDED:
                        form.add_error("ended", refused)
                    else:
                        context.update(_flask_warning(
                            order, order.state, refused.rests))
                        template = "tasks/closing_form.html"
        if stored is not None:
            return saved(request, _("Order %(number)s saved.")
                         % {"number": stored.number},
                         reverse("order", kwargs={"number": stored.number}),
                         stored, created=created)
    else:
        form = form_class(instance=order, initial=initial, user=request.user,
                          **extra)
    return render_form(request, form, context, template)


@form_view
def order_new(request: HttpRequest) -> HttpResponse:
    """Create an order, made by the signed-in user; ``substance``,
    ``sequence`` and ``start_step`` in the query prefill the form,
    choose its default route and start from stock, and name its context.
    With ``fixed=1`` the substance filled in, and the sequence when the
    query's counts, are fixed."""
    usable = usable_sequences()
    stocked = stocked_substance_ids()
    stocked_by_key = {
        seq.key: stocked_intermediates(seq, stocked=stocked)
        for seq in usable
    }
    starts_by_key = {
        seq.key: (
            Start(seq, max(by_step), by_step[max(by_step)])
            if (by_step := stocked_by_key[seq.key])
            else Start(seq, 1, None)
        )
        for seq in usable
    }
    initial, context_line = _new_order_context(
        request.GET, usable, starts_by_key)
    fixed = {}
    if fixes_choices(request):
        if "substance" in initial:
            fixed["substance"] = initial["substance"]
            named = Substance.objects.filter(
                pk=substance_id(initial["substance"])).first()
            if not context_line and named is not None:
                context_line = named.shown_name
        queried = request.GET.get("sequence", "").strip()
        if queried and initial.get("sequence") == queried:
            fixed["sequence"] = queried
    return order_form(
        request, OrderForm, Order(created_by=request.user), _("New order"),
        initial, context_line=context_line, width="wide",
        form_kwargs={
            "usable": usable,
            "starts": starts_by_key,
            "stocked_steps": stocked_by_key,
            "fixed": fixed,
        })


@form_view
def order_edit(request: HttpRequest, number: str) -> HttpResponse:
    """Change the order NUMBER; answer 404 for an unknown number."""
    return order_form(request, OrderEditForm,
                      get_object_or_404(Order, number=number), _("Edit"))


def _start(order: Order) -> str:
    order.started = timezone.localdate()
    return _("Order %(number)s started.")


def _stage(order: Order) -> str:
    stage = current_stage(list(order.stages.all()))
    stage.change_status(WorkStatus.DONE, timezone.localdate(), None)
    return _("Stage %(done)s of %(total)s of order %(number)s done.")


def _end(order: Order) -> str:
    order.ended = timezone.localdate()
    finish_stages(order, order.ended, None)
    return _("Order %(number)s ended.")


def _fail(order: Order) -> str:
    order.failed = True
    order.ended = timezone.localdate()
    return _("Order %(number)s failed.")


@dataclass(frozen=True)
class Action:
    """A button of the order page: its LABEL, whether it APPLIES to a
    order, the CHANGE it makes to one, which returns the message of the
    change and saves the stages it marks done, the REFUSAL shown when it
    does not apply, and the FIELDS of the order the change sets, the
    only ones it saves; a change that sets none saves no order record.
    CLOSURE gives the resulting state when the action closes the order."""

    label: Any
    applies: Callable[[Order], bool]
    change: Callable[[Order], str]
    refusal: Any
    fields: tuple[str, ...]
    closure: State | None = None


ACTIONS = {
    "start": Action(
        gettext_lazy("Start"), lambda t: t.state == State.PLANNED, _start,
        gettext_lazy("Only a planned order can be started."), ("started",)),
    "step": Action(
        gettext_lazy("Stage done"),
        lambda t: (t.state == State.RUNNING
                   and t.stages.exclude(status__in=FINISHED).exists()), _stage,
        gettext_lazy("Only a running order with stages left can finish a "
                     "stage."), ()),
    "end": Action(
        gettext_lazy("End"),
        lambda t: t.state == State.RUNNING and t.has_product_batch, _end,
        gettext_lazy("Only a running order with a product batch, a batch "
                     "of its substance made by one of its stages, can be "
                     "ended."), ("ended",), closure=State.ENDED),
    "fail": Action(
        gettext_lazy("Failed"),
        lambda t: t.state == State.RUNNING and not t.has_product_batch,
        _fail,
        gettext_lazy("Only a running order without a product batch can "
                     "fail."), ("failed", "ended"), closure=State.FAILED),

}


def _apply_action(user: Any, order: Order, action: Action,
                  confirmed: str | None = None) -> str:
    """Apply ACTION to the locked ORDER and return its success message.

    Raise FlaskRestRefused, changing nothing, when the closure ACTION
    makes is refused for the rests of the order's flasks (CONFIRMED being
    the posted ``confirm_flasks``)."""
    movements = (close_flasks(user, order, action.closure, confirmed)
                 if action.closure is not None else [])
    text = action.change(order)
    if action.fields:
        order.save(update_fields=action.fields)
    done, total = order.stage_counts
    text = text % {"number": order.number, "done": done, "total": total}
    if movements:
        message = (_("Written off: %(amounts)s.")
                   if action.closure == State.ENDED
                   else _("Disposed: %(amounts)s."))
        text += " " + message % {"amounts": amounts(movements)}
    return text


@login_required
@require_POST
def order_action(request: HttpRequest, number: str, action: str
                ) -> HttpResponse:
    """Apply ACTION to the order NUMBER and return to its page with a
    message.

    The order is read, checked and saved in one transaction, locked on
    PostgreSQL, and only the fields the action sets are written, so
    actions on one order at once neither act on a stale state nor undo
    each other. An end can write off small flask rests. A refusal of
    the action or closure changes nothing and leaves an error message.
    Answer 404 for an unknown order or action, and 405 for other methods.
    """
    if action not in ACTIONS:
        raise Http404
    chosen = ACTIONS[action]
    try:
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(),
                                      number=number)
            if not chosen.applies(order):
                messages.error(request, chosen.refusal)
                return redirect("order", number=number)
            text = _apply_action(request.user, order, chosen)
    except FlaskRestRefused as refused:
        messages.error(request, " ".join(refused.messages))
    else:
        messages.success(request, text)
    return redirect("order", number=number)


def _flask_warning(order: Order, state: str, rests: list[Rest]
                   ) -> dict[str, str]:
    """Return the warning and confirmation value for the displayed rests."""
    return {
        "flask_warning": disposal_warning(state, rests),
        "confirm_flasks": confirmation(order, state, rests),
    }


@form_view
@require_http_methods(["GET", "POST"])
def order_fail_confirm(request: HttpRequest, number: str) -> HttpResponse:
    """Show or accept disposal confirmation for failure of order NUMBER.

    A stale confirmation shows the current rests. An order ineligible for
    failure shows a refusal without a submit button.
    """
    action = ACTIONS["fail"]
    target = reverse("order", kwargs={"number": number})
    context = {
        "title": action.label, "context_line": number, "cancel": target,
        "submit": _("Dispose and mark failed"),
    }
    if request.method == "POST":
        try:
            with transaction.atomic():
                order = get_object_or_404(Order.objects.select_for_update(),
                                          number=number)
                if action.applies(order):
                    success = _apply_action(
                        request.user, order, action,
                        request.POST.get("confirm_flasks"))
                else:
                    context["refusal"] = action.refusal
        except FlaskRestRefused as refused:
            context.update(_flask_warning(order, State.FAILED, refused.rests))
        else:
            if "refusal" not in context:
                return saved(request, success, target, order)
    else:
        order = get_object_or_404(Order, number=number)
        if not action.applies(order):
            context["refusal"] = action.refusal
        else:
            rests = flask_rests(order)
            if rests:
                context.update(_flask_warning(order, State.FAILED, rests))
    return render_form(request, Form(), context, "tasks/closing_form.html")


@login_required
@require_POST
def stage_journal(request: HttpRequest, stage: int) -> HttpResponse:
    """Make the order stage STAGE name the journal entry the posted
    ``journal_entry`` gives, ``<code>/<number>``, created when it is
    new, or none for an empty value, and return to its order's page with
    a message; the change is recorded in the stage's history.

    A value that ``journal.entries.entry_for`` refuses changes nothing
    and leaves its error as the message. The stage's order is locked for
    the change, as an order edit locks it, so the edit's rules on stages
    that name an entry hold. Answer 404 for an unknown stage, or one
    removed meanwhile, and 405 for a request other than POST.
    """
    found = get_object_or_404(Stage.objects.select_related("order"),
                              pk=stage)
    value = request.POST.get("journal_entry", "").strip()
    try:
        with transaction.atomic():
            Order.objects.select_for_update().get(pk=found.order_id)
            found = get_object_or_404(
                Stage.objects.select_related("order"), pk=stage)
            entry = entry_for(value) if value else None
            if found.journal_entry_id != (None if entry is None
                                          else entry.pk):
                found.journal_entry = entry
                found.save(update_fields=["journal_entry"])
    except ValidationError as refused:
        messages.error(request, " ".join(refused.messages))
    else:
        messages.success(request, _("Lab notebook of stage %(position)s "
                                    "saved.") % {"position": found.position})
    return redirect("order", number=found.order.number)
