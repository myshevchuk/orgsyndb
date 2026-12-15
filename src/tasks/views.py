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
from inventory.bookings import (FlaskRestRefused, close_flasks,
                                confirmation, flask_rests)
from inventory.figures import stock_of
from inventory.forms import vessel_label
from inventory.models import (Article, Batch, Movement, Vessel,
                              VesselMovement, shown)
from journal.entries import entry_for
from orgsyndb_web import lock
from orgsyndb_web.dialogs import (FORM_TEMPLATE, fixes_choices, form_view,
                                  render_form, saved)
from orgsyndb_web.lists import (SortOrder, SortColumn, clean_choice,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, pick_selected, sort_value,
                                split_major)
from planning.plan import OrderPriority, Plan
from planning.views import order_section
from registry.models import Substance, substance_id
from tasks.closing import amounts, disposal_warning
from tasks.composer import PROCEDURE, StageComposerForm
from tasks.forms import (ROUTE_SEQUENCE, ROUTE_STEPS, OrderBaseForm,
                         OrderEditForm, OrderForm)
from tasks.history import history_entries
from tasks.models import (OPEN_STATES, ORDER_LEVEL_ONCE, RUN_ENTRY_STATES,
                          ChecklistItem, Priority, State, Task, Order,
                          Stage, TaskKind, WorkStatus)
from tasks.stages import (append_stage, can_compose, change_stage_order,
                          composition_actions, current_stage, finish_stages)
from tasks.task_kinds import (editable, stage_actions, task_actions,
                              waiting_for, work_action_label)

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
    numbers of its batches and the note."""
    substance = order.substance
    parts = [order.number, substance.name, substance.name_de,
             *(batch.number for batch in made_batches(order)), order.note]
    return "\n".join(parts).casefold()


def made_batches(order: Order, *, product: bool = False) -> list[Batch]:
    """Return ORDER's prefetched batches by ID, only products if PRODUCT."""
    return sorted(
        (batch for run in order.tasks.all() if run.kind == TaskKind.RUN
         for batch in run.batches.all()
         if not product or (batch.substance_id == order.substance_id
                            and run.status != WorkStatus.FAILED)),
        key=lambda batch: batch.pk)


def product_numbers(order: Order) -> str:
    """Return the product batch numbers of ORDER, comma-separated by ID."""
    return ", ".join(batch.number for batch in
                     made_batches(order, product=True))


def _first_product_number(order: Order) -> str:
    """Return ORDER's first product batch number or an empty string."""
    return next((batch.number for batch in
                 made_batches(order, product=True)), "")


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


def _order_plan_info(order: Order) -> tuple[OrderPriority, list[Any]]:
    """Return ORDER's shown priority and matching articles using a scoped
    Plan when its substance has a numbered article, else without Plan."""
    article = (getattr(order.substance, "article", None)
               if order.substance_id else None)
    number = article.article_number if article is not None else None
    if number is not None:
        plan = Plan(timezone.localdate(), article_number=number)
        return plan.order_priority(order), plan.articles_of(order)
    return OrderPriority(order.priority or Priority.MEDIUM, False, None), []


def _order_detail_context(order: Order,
                          shown_priority: OrderPriority | None = None
                         ) -> dict[str, Any]:
    """Return the details-pane context for ORDER."""
    if shown_priority is None:
        shown_priority, _ = _order_plan_info(order)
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
                  .prefetch_related("stages", "tasks__batches"))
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
    """A batch a run made as the order page lists it: the BATCH, the
    amount its FLASK holds, a pair of the amount and its unit, or None
    when it has no flask or the flask holds nothing, and the amounts
    STORED in its stored vessels, such pairs by unit."""

    batch: Batch
    flask: tuple[Decimal, str] | None = None
    stored: list[tuple[Decimal, str]] = field(default_factory=list)


@dataclass(frozen=True)
class ShownStage:
    """The stage identity, procedure and completion shown on an order."""

    id: int
    position: int
    procedure: str
    withdrawn: bool
    number: int | None
    signature: str
    done_on: Any
    name: str = ""


@dataclass(frozen=True)
class RunStep:
    """One step of a run's four-step ribbon."""

    key: str
    number: int
    label: Any
    done: bool
    next: bool
    status: str


@dataclass(frozen=True)
class ClosingCondition:
    """One condition required before a stage may be closed."""

    label: Any
    met: bool


def _run_task_summary(children: list[Task]) -> str:
    """Return a one-line finished/total count of CHILDREN grouped by kind."""
    totals: dict[str, list[int]] = {}
    for child in children:
        counts = totals.setdefault(child.kind, [0, 0])
        counts[0] += int(child.finished)
        counts[1] += 1
    parts = [f"{TaskKind(kind).label} {done}/{total}"
             for kind, (done, total) in totals.items()]
    return " · ".join(parts)


def _run_steps(run: Task, children: list[Task],
               batches: list[MadeBatch]) -> tuple[list[RunStep], str | None]:
    """Return the four ribbon steps and next-step key of RUN."""
    has_entry = run.journal_entry_id is not None
    booked = [movement for movement in run.prefetched_withdrawals
              if getattr(movement, "reversal", None) is None]
    has_withdrawal = bool(booked)
    tasks_done = all(child.finished for child in children)
    has_batch = bool(batches)
    next_step: str | None = None
    if not run.finished:
        if not has_entry:
            next_step = "journal"
        elif not has_batch:
            next_step = "batch"
        elif not tasks_done:
            next_step = "tasks"
    steps = [
        RunStep(
            "journal", 1, _("Lab notebook"), has_entry,
            next_step == "journal",
            str(run.journal_entry) if has_entry else ""),
        RunStep(
            "withdrawals", 2, _("Withdrawals"), has_withdrawal, False,
            _("%(count)s booked") % {"count": len(booked)}
            if has_withdrawal else ""),
        RunStep(
            "tasks", 3, _("Tasks"), tasks_done, next_step == "tasks",
            _run_task_summary(children)),
        RunStep(
            "batch", 4, _("Record batch"), has_batch, next_step == "batch",
            ", ".join(made.batch.number for made in batches)
            if has_batch else ""),
    ]
    return steps, next_step


def _stage_closing(runs: list[Task]) -> list[ClosingCondition]:
    """Return the three closing conditions evaluated over a stage's RUNS."""
    active = [run for run in runs
              if run.status not in (WorkStatus.FAILED, WorkStatus.SKIPPED)]
    return [
        ClosingCondition(
            _("Lab notebook"),
            any(run.journal_entry_id is not None for run in active)),
        ClosingCondition(
            _("At least 1 batch"),
            any(run.prefetched_batches for run in active)),
        ClosingCondition(
            _("Run done"),
            any(run.status == WorkStatus.DONE and run.prefetched_batches
                for run in runs)),
    ]


def made_by(run: Task) -> list[MadeBatch]:
    """Return RUN's prefetched batches, with flask and stored amounts."""
    found = []
    for batch in run.prefetched_batches:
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


def shown_stage(stage: Stage) -> ShownStage:
    """Return STAGE's display fields, with its procedure if assigned."""
    entry = stage.entry
    records = {"id": stage.pk, "position": stage.position,
               "done_on": stage.done_on}
    if entry is None:
        return ShownStage(procedure="", withdrawn=False, number=None,
                          signature="", name=stage.name, **records)
    procedure = entry.procedure
    return ShownStage(
        procedure=procedure.key,
        withdrawn=entry.withdrawn or procedure.withdrawn,
        number=entry.position if procedure.general and not entry.withdrawn
        else None,
        signature=entry.signature if entry.withdrawn else "", **records)


OfferedVessels = list[tuple[Substance, list[tuple[Vessel, str]]]]


def _by_substance(vessels: list[Vessel]) -> OfferedVessels:
    """Return VESSELS, in their order, grouped under their substance,
    each with its label as the filling form offers it."""
    groups: dict[int, tuple[Substance, list[tuple[Vessel, str]]]] = {}
    for vessel in vessels:
        substance = vessel.batch.substance
        groups.setdefault(substance.pk, (substance, []))[1].append(
            (vessel, vessel_label(vessel)))
    return list(groups.values())


def _offered_by_stage(stages: list[Stage]) -> dict[int, OfferedVessels]:
    """Return the open vessels offered for withdrawal for each stage in
    STAGES, grouped by substance, loading open vessels and entry
    substrates once."""
    if not stages:
        return {}
    entry_ids = {stage.entry_id for stage in stages
                 if stage.entry_id is not None}
    substrates: dict[int, set[int]] = {}
    if entry_ids:
        for entry_id, substance_id in EntrySubstance.objects.filter(
                entry_id__in=entry_ids, role="substrate").values_list(
                    "entry_id", "substance_id"):
            substrates.setdefault(entry_id, set()).add(substance_id)
    if any(stage.entry_id is None for stage in stages):
        all_open = list(Vessel.objects.open().with_substance())
    else:
        needed_ids = set().union(*substrates.values()) if substrates else set()
        all_open = (list(Vessel.objects.open().filter(
            batch__substance_id__in=needed_ids).with_substance())
            if needed_ids else [])
    offered: dict[int, OfferedVessels] = {}
    for stage in stages:
        if stage.entry_id is None:
            offered[stage.pk] = _by_substance(all_open)
        else:
            needed = substrates.get(stage.entry_id, set())
            offered[stage.pk] = _by_substance(
                [vessel for vessel in all_open
                 if vessel.batch.substance_id in needed])
    return offered


def _filled_by_task(tasks: list[Task]) -> dict[int, int]:
    """Return filled container counts for filling tasks with a target."""
    targets = [
        (task.pk, task.item_id, task.stage_id,
         timezone.localdate(task.created_at))
        for task in tasks
        if (task.kind == TaskKind.FILLING and task.item_id is not None
            and task.count is not None and task.created_at is not None)
    ]
    if not targets:
        return {}
    item_ids = {item_id for _, item_id, _, _ in targets}
    earliest = min(day for _, _, _, day in targets)
    rows = list(Movement.objects.filter(
        kind=Movement.Kind.FILLING, item_id__in=item_ids,
        reversal__isnull=True, booked_at__date__gte=earliest,
    ).values_list("item_id", "batch__run__stage_id", "booked_at", "count"))
    totals: dict[int, int] = {}
    for pk, item_id, stage_id, since in targets:
        totals[pk] = sum(
            count for m_item, m_stage, booked_at, count in rows
            if m_item == item_id and m_stage == stage_id
            and timezone.localdate(booked_at) >= since
        )
    return totals


def outline_context(
        request: HttpRequest, order: Order,
        composer: StageComposerForm | None = None, *,
        include_history: bool = True) -> dict[str, Any]:
    """Return the outline's stages, tasks, actions and summary."""
    shown_priority, articles = _order_plan_info(order)
    stage_query = Stage.objects.select_related(
        "entry__procedure").prefetch_related(
            "entry__procedure__revisions").order_by("position")
    task_query = Task.objects.select_related(
        "assignee", "batch", "item__article__substance",
        "journal_entry__notebook").prefetch_related(
        Prefetch("checklist", queryset=(
            ChecklistItem.objects.select_related("done_by"))),
        Prefetch(
            "batches",
            queryset=Batch.objects.select_related(
                "substance", "journal_entry__notebook").prefetch_related(
                Prefetch("vessels", queryset=Vessel.objects.order_by("id"))
            ).order_by("id"),
            to_attr="prefetched_batches",
        ),
        Prefetch(
            "withdrawals",
            queryset=VesselMovement.objects.select_related(
                "vessel__batch", "reversal").order_by("id"),
            to_attr="prefetched_withdrawals",
        ),
    )
    prefetch_related_objects(
        [order], Prefetch("stages", queryset=stage_query),
        Prefetch("tasks", queryset=task_query))
    stages = list(order.stages.all())
    tasks = list(order.tasks.all())
    filled_by_task = _filled_by_task(tasks)
    recording = request.user.is_authenticated and order.state in OPEN_STATES
    can_edit = request.user.is_authenticated and editable(order)
    composing = request.user.is_authenticated and can_compose(order)
    arrangement = composition_actions(order, stages) if composing else {}
    offered = _offered_by_stage(stages) if recording else {}
    current = current_stage(stages) if order.state in OPEN_STATES else None
    by_stage = defaultdict(list)
    by_parent = defaultdict(list)
    roots = []
    run_numbers: dict[int, int] = defaultdict(int)
    for task in tasks:
        if task.stage_id:
            by_stage[task.stage_id].append(task)
            if task.kind == TaskKind.RUN:
                run_numbers[task.stage_id] += 1
                task.run_number = run_numbers[task.stage_id]
        elif task.parent_id:
            by_parent[task.parent_id].append(task)
        else:
            roots.append(task)

    def shown_task(task: Task, *, done_primary: bool = False
                   ) -> dict[str, Any]:
        checks = list(task.checklist.all())
        waiting = (current is not None and task.at_order_level
                   and task.kind in ORDER_LEVEL_ONCE
                   and not task.finished)
        children = by_parent[task.pk]
        is_run = task.kind == TaskKind.RUN
        buttons = (_work_buttons(task_actions(order, task), run=is_run)
                   if can_edit else [])
        records: dict[str, Any] = {}
        next_child_id: int | None = None
        if is_run:
            batches = made_by(task)
            steps, next_step = (
                _run_steps(task, children, batches)
                if order.state in OPEN_STATES else ([], None))
            if next_step == "tasks":
                first_open = next(
                    (child for child in children if not child.finished), None)
                next_child_id = first_open.pk if first_open else None
            inline_actions = [(name, label) for name, label in buttons
                              if name in ("done", "fail")]
            menu_actions = [(name, label) for name, label in buttons
                            if name not in ("done", "fail")]
            records = {
                "tab_label": _("Run %(number)s") % {
                    "number": task.run_number},
                "batches": batches,
                "withdrawals": task.prefetched_withdrawals,
                "offered": offered.get(task.stage_id, []),
                "steps": steps,
                "next_step": next_step,
                "done_primary": not task.finished and next_step is None,
            }
        else:
            inline_actions = [(name, label) for name, label in buttons
                              if name == "done"]
            menu_actions = [(name, label) for name, label in buttons
                            if name != "done"]
            records = {"done_primary": done_primary}
        return {
            **records,
            "work": task, "anchor": f"task-{task.pk}",
            "waiting_label": waiting_for(current) if waiting else "",
            "checks": checks,
            "child_counts": _work_counts(children),
            "check_counts": _check_counts(checks),
            "filled": filled_by_task.get(task.pk),
            "actions": buttons,
            "inline_actions": inline_actions,
            "menu_actions": menu_actions,
            "children": [
                shown_task(child, done_primary=child.pk == next_child_id)
                for child in children
            ],
        }

    stage_items = ChecklistItem.objects.filter(
        stage__order=order).select_related("done_by")
    by_checklist = defaultdict(list)
    for check in stage_items:
        by_checklist[check.stage_id].append(check)
    stage_work = []
    allowed = stage_actions(order, stages) if can_edit else {}
    next_work = None
    next_anchor = f"stage-{current.pk}" if current is not None else ""
    for stage in stages:
        waiting = current is not None and stage.position > current.position
        children = by_stage[stage.pk]
        run_tasks = [child for child in children if child.kind == TaskKind.RUN]
        other_tasks = [child for child in children
                       if child.kind != TaskKind.RUN]
        runs = [shown_task(child) for child in run_tasks]
        open_run = next((run for run in runs if not run["work"].finished),
                        None)
        active_run = open_run or (runs[-1] if runs else None)
        if stage == current and open_run is not None:
            next_anchor = open_run["anchor"]
        stage_buttons = _work_buttons(allowed.get(stage.pk, []), stage=True)
        stage_work.append({
            "stage": shown_stage(stage),
            "record": stage, "current": stage == current,
            "composition_actions": arrangement.get(stage.pk, []),
            "procedure_title": (stage.entry.procedure.shown_title
                                if stage.entry_id and not stage.entry.withdrawn
                                else ""),
            "waiting_label": waiting_for(current) if waiting else "",
            "actions": stage_buttons,
            "close_actions": [(name, label) for name, label in stage_buttons
                              if name == "done"],
            "menu_actions": [(name, label) for name, label in stage_buttons
                             if name != "done"],
            "runs": runs,
            "active_run_id": active_run["work"].pk if active_run else None,
            "other_tasks": [shown_task(child) for child in other_tasks],
            "closing": (_stage_closing(run_tasks)
                        if order.state == State.RUNNING and stage == current
                        else []),
            "task_counts": _work_counts([
                *children, *(task for child in children
                             for task in by_parent[child.pk])]),
            "checks": by_checklist[stage.pk],
            "check_counts": _check_counts(by_checklist[stage.pk]),
        })
    if current is not None:
        next_work = (current.label, current.get_status_display(),
                     next_anchor)
    ended = order.state == State.ENDED
    open_ids = {row.pk for row in order.open_tasks
                if not ended or row.kind != TaskKind.RUN}
    stage_tasks = [row for stage in stages for row in by_stage[stage.pk]]
    stage_task_ids = {row.pk for row in stage_tasks}
    stage_task_ids.update(child.pk for row in stage_tasks
                          for child in by_parent[row.pk])
    if next_work is None and editable(order):
        ordered = [row for parent in (*stage_tasks, *roots)
                   for row in (parent, *by_parent[parent.pk])]
        first = next((row for row in ordered if row.pk in open_ids), None)
        if first is not None:
            prefix = ("followup-"
                      if ended and first.pk in stage_task_ids else "")
            next_work = (first.label, first.get_status_display(),
                         f"{prefix}task-{first.pk}")
    stage_follow_up = []
    if ended:
        for stage in stages:
            for task in by_stage[stage.pk]:
                for work in (task, *by_parent[task.pk]):
                    if work.pk in open_ids:
                        stage_follow_up.append((stage.label, shown_task(work)))
    checks = [*stage_items, *(check for row in tasks
                              for check in row.checklist.all())]
    stage_counts = _work_counts(stages)
    actions = ([(name, ACTIONS[name].label) for name in ("start", "end")
                if ACTIONS[name].applies(order)]
               if request.user.is_authenticated else [])
    return {
        "order": order,
        "recording": recording,
        "work_editable": can_edit,
        "actions": actions,
        "stages": stage_work,
        "composer": (composer if composer is not None
                     else StageComposerForm(order) if composing else None),
        "stage_counts": stage_counts,
        "task_counts": _work_counts(tasks),
        "check_counts": _check_counts(checks),
        "top_tasks": [shown_task(row) for row in roots],
        "follow_up_counts": _work_counts(roots),
        "stage_follow_up": stage_follow_up,
        "next_work": next_work,
        "shown": shown_priority,
        "articles": articles,
        "product_batches": list(order.product_batches().order_by("id")),
        "history": history_entries(order) if include_history else [],
    }


def _work_counts(rows: list[Stage] | list[Task]) -> tuple[int, int]:
    """Return finished and total work counts."""
    return sum(row.finished for row in rows), len(rows)


def _check_counts(rows: list[ChecklistItem]) -> tuple[int, int]:
    """Return ticked and total checklist counts."""
    return sum(row.done_on is not None for row in rows), len(rows)


def _work_buttons(actions: list[str], *, stage: bool = False,
                  run: bool = False) -> list[tuple[str, Any]]:
    """Return the names and labels of ACTIONS for a stage, run or task."""
    return [(name, work_action_label(name, stage=stage, run=run))
            for name in actions]


def order_page(request: HttpRequest, number: str) -> HttpResponse:
    """Show order NUMBER with its outline, order data and change history."""
    order = get_object_or_404(Order.objects.select_related(
        "assignee", "created_by", "substance__article", "sequence"),
        number=number)
    return render(request, "tasks/page.html", outline_context(request, order))


def _composition_response(request: HttpRequest, order: Order,
                          form: StageComposerForm | None = None
                          ) -> HttpResponse:
    """Return the outline on htmx, the page with field errors, or a
    redirect."""
    htmx = request.headers.get("HX-Request") == "true"
    if htmx or form is not None:
        context = outline_context(request, order, form,
                                  include_history=not htmx)
        context["outline_messages"] = htmx
        template = "tasks/page.html#outline" if htmx else "tasks/page.html"
        return render(request, template, context)
    return redirect("order", number=order.number)


@login_required
@require_GET
def stage_entries(request: HttpRequest, number: str) -> HttpResponse:
    """Return the entry field for order NUMBER's selected procedure.

    Answer 404 if NUMBER is unknown or its stages cannot be edited.
    """
    order = get_object_or_404(Order, number=number)
    if not can_compose(order):
        raise Http404
    form = StageComposerForm(order, procedure=request.GET.get("procedure"))
    return render(request, "tasks/stage_composer.html#entry", {"form": form})


@login_required
@require_POST
def stage_add(request: HttpRequest, number: str) -> HttpResponse:
    """Append a stage to order NUMBER or show why the request was refused."""
    form = None
    with transaction.atomic():
        if request.POST.get("mode") == PROCEDURE:
            lock.hold()
        order = get_object_or_404(Order.objects.select_for_update(),
                                  number=number)
        if not can_compose(order):
            messages.error(request, _("This order's stages cannot change."))
        else:
            posted = StageComposerForm(order, request.POST)
            if posted.is_valid():
                append_stage(order, request.user,
                             entry=posted.cleaned_data["entry"],
                             name=posted.cleaned_data["name"])
                if request.headers.get("HX-Request") == "true":
                    form = StageComposerForm(
                        order, mode=posted.cleaned_data["mode"])
            elif "name" in posted.errors:
                form = posted
            else:
                messages.error(request, " ".join(dict.fromkeys(
                    error for errors in posted.errors.values()
                    for error in errors)))
                if request.headers.get("HX-Request") == "true":
                    form = posted
    return _composition_response(request, order, form)


@login_required
@require_POST
def stage_arrange(request: HttpRequest, number: str, pk: int, action: str
                  ) -> HttpResponse:
    """Apply a move or removal to an order's own stage, or report a refusal."""
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(),
                                  number=number)
        stages = list(order.stages.all())
        stage = next((stage for stage in stages if stage.pk == pk), None)
        if stage is None:
            raise Http404
        try:
            change_stage_order(order, stages, stage, action, request.user)
        except ValidationError as refused:
            messages.error(request, " ".join(refused.messages))
    return _composition_response(request, order)


def _article_context_line(substance: Substance, plan: Plan) -> str:
    """Return the context line for SUBSTANCE when it has an article,
    including forecast runway and latest start when available."""
    article_obj = Article.objects.filter(substance_id=substance.pk).first()
    if article_obj is None:
        return ""
    if not article_obj.article_number:
        return substance.shown_name
    parts = [f"{article_obj.article_number} · {substance.shown_name}"]
    found = plan.forecast(article_obj.article_number)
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
    plan: Plan,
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
        initial["start_step"] = raw_start or None

    context_line = ""
    if queried_substance is not None:
        context_line = _article_context_line(queried_substance, plan)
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
    template = FORM_TEMPLATE if created else "tasks/edit_form.html"
    if request.method == "POST":
        with transaction.atomic():
            lock.hold()
            if not created:
                order = Order.objects.select_for_update().get(pk=order.pk)
                context["closing_actions"] = _closing_actions(order)
            form = form_class(request.POST, instance=order,
                              user=request.user, **extra)
            stored = None
            if form.is_valid():
                changed = set(form.changed_data) - {"show_all"}
                stored = form.save() if created or changed else order
        if stored is not None:
            return saved(request, _("Order %(number)s saved.")
                         % {"number": stored.number},
                         reverse("order", kwargs={"number": stored.number}),
                         stored, created=created)
    else:
        if not created:
            context["closing_actions"] = _closing_actions(order)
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
    plan = Plan(timezone.localdate())
    initial, context_line = _new_order_context(request.GET, usable, plan)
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
            "plan": plan,
            "fixed": fixed,
        })


@form_view
def order_edit(request: HttpRequest, number: str) -> HttpResponse:
    """Change the order NUMBER; answer 404 for an unknown number."""
    order = get_object_or_404(Order.objects.select_related("sequence"),
                              number=number)
    context_line = (f"{order.number} · {order.sequence.key}"
                    if order.sequence_id else order.number)
    return order_form(request, OrderEditForm, order, _("Edit"),
                      context_line=context_line)


def _start(order: Order) -> str:
    order.started = timezone.localdate()
    return _("Order %(number)s started.")


def _end(order: Order) -> str:
    order.ended = timezone.localdate()
    finish_stages(order, order.ended, getattr(order, "_history_user", None))
    return _("Order %(number)s ended.")


def _fail(order: Order) -> str:
    order.failed = True
    order.ended = timezone.localdate()
    return _("Order %(number)s failed.")


def _cancel(order: Order) -> str:
    """Cancel ORDER and return the success message pattern."""
    order.cancelled = True
    return _("Order %(number)s cancelled.")


@dataclass(frozen=True)
class Action:
    """A state change offered on the order page or its edit dialog.

    LABEL names the action. APPLIES tests eligibility and REFUSAL
    explains ineligibility. CHANGE updates FIELDS and returns a success
    message pattern. CLOSURE gives the resulting state for flask booking.
    """

    label: Any
    applies: Callable[[Order], bool]
    change: Callable[[Order], str]
    refusal: Any
    fields: tuple[str, ...]
    closure: State | None = None


ACTIONS = {
    "start": Action(
        gettext_lazy("Start"),
        lambda t: t.state == State.PLANNED and t.stages.exists(), _start,
        gettext_lazy("Only a planned order can be started."), ("started",)),
    "end": Action(
        gettext_lazy("End"),
        lambda t: t.state == State.RUNNING and t.has_product_batch, _end,
        gettext_lazy("Only a running order with a product batch, a batch of "
                     "its substance made by a run that has not failed, can "
                     "be ended."), ("ended",), closure=State.ENDED),
    "fail": Action(
        gettext_lazy("Failed"),
        lambda t: t.state == State.RUNNING and not t.has_product_batch,
        _fail,
        gettext_lazy("Only a running order without a product batch can "
                     "fail."), ("failed", "ended"), closure=State.FAILED),
    "cancel": Action(
        pgettext_lazy("order action", "Cancel"),
        lambda t: t.state in OPEN_STATES, _cancel,
        gettext_lazy("Only a planned or running order can be cancelled."),
        ("cancelled",), closure=State.CANCELLED),
}

ORDER_CONFIRMATIONS = {
    "cancel": (
        gettext_lazy("Cancel order %(number)s?"),
        pgettext_lazy("order action", "Cancel"),
        gettext_lazy("Dispose and cancel"),
    ),
    "fail": (
        gettext_lazy("Mark order %(number)s failed?"),
        gettext_lazy("Mark failed"),
        gettext_lazy("Dispose and mark failed"),
    ),
}


def _closing_actions(order: Order) -> list[tuple[str, Any]]:
    """Return confirmation links and labels for actions that apply to ORDER."""
    return [(reverse(f"order_{name}_confirm", args=[order.number]),
             ACTIONS[name].label)
            for name in ORDER_CONFIRMATIONS if ACTIONS[name].applies(order)]


def _apply_action(user: Any, order: Order, action: Action,
                  confirmed: str | None = None, *,
                  require_confirmation: bool = False) -> str:
    """Apply ACTION to the locked ORDER and return its success message.

    Raise FlaskRestRefused, changing nothing, when the closure ACTION
    makes is refused for the rests of the order's flasks. CONFIRMED is
    the posted token. REQUIRE_CONFIRMATION also checks it for empty flasks.
    """
    movements = (close_flasks(
        user, order, action.closure, confirmed,
        require_confirmation=require_confirmation)
                 if action.closure is not None else [])
    order._history_user = user
    text = action.change(order)
    order.save(update_fields=action.fields)
    text = text % {"number": order.number}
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
                stageless = (action == "start"
                             and order.state == State.PLANNED)
                refusal = (_("An order without stages cannot start.")
                           if stageless else chosen.refusal)
                messages.error(request, refusal)
                return redirect("order", number=number)
            text = _apply_action(request.user, order, chosen)
    except FlaskRestRefused as refused:
        messages.error(request, " ".join(refused.messages))
    else:
        messages.success(request, text)
    return redirect("order", number=number)


@form_view
@require_http_methods(["GET", "POST"])
def order_confirm(request: HttpRequest, number: str, action: str
                  ) -> HttpResponse:
    """Show or accept confirmation of ACTION for order NUMBER.

    A POST checks the action and current flask amounts under the order
    lock. A missing or stale token shows the current rests and a fresh
    token. An ineligible order shows the refusal without a submit button.
    """
    chosen = ACTIONS[action]
    question, submit, dispose = ORDER_CONFIRMATIONS[action]
    target = reverse("order", kwargs={"number": number})
    context = {
        "title": question % {"number": number},
        "cancel": target,
    }
    with transaction.atomic():
        posted = request.method == "POST"
        orders = Order.objects.select_for_update() if posted else Order.objects
        order = get_object_or_404(orders, number=number)
        if not chosen.applies(order):
            context["refusal"] = chosen.refusal
        else:
            if posted:
                try:
                    success = _apply_action(
                        request.user, order, chosen,
                        request.POST.get("confirm_flasks"),
                        require_confirmation=True)
                except FlaskRestRefused as refused:
                    rests = refused.rests
                    if not rests:
                        context["confirmation_error"] = refused.messages[0]
                else:
                    return saved(request, success, target, order)
            else:
                rests = flask_rests(order)
            context["confirm_flasks"] = confirmation(
                order, chosen.closure, rests)
            context["submit"] = dispose if rests else submit
            context["submit_class"] = "lab-button--danger"
            if rests:
                context["flask_warning"] = disposal_warning(
                    chosen.closure, rests)
    return render_form(request, Form(), context, "tasks/closing_form.html")


@login_required
@require_POST
def run_journal(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Set a run's journal entry and redirect to its order with a message.

    Accept a notebook entry code and number or an empty value. Refuse
    invalid entries, entries another run names, and clearing an entry
    required by the run's status. An unknown run or order answers 404.
    """
    value = request.POST.get("journal_entry", "").strip()
    try:
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(),
                                      number=number)
            run = get_object_or_404(order.tasks, pk=pk, kind=TaskKind.RUN)
            if not value and run.status in RUN_ENTRY_STATES:
                raise ValidationError(_(
                    "This run needs a lab notebook entry."))
            entry = entry_for(value) if value else None
            if run.journal_entry_id != (entry.pk if entry else None):
                run.journal_entry = entry
                run._history_user = request.user
                run.save(update_fields=["journal_entry"])
    except ValidationError as refused:
        messages.error(request, " ".join(refused.messages))
    else:
        messages.success(request, _("Lab notebook of %(run)s saved.")
                         % {"run": run.label})
    return redirect("order", number=number)
