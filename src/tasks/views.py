"""The task list, the task page, its actions and its forms."""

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
from orgsyndb_web.lists import (Order, SortColumn, clean_choice,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, pick_selected, sort_value,
                                split_major)
from planning.plan import (Plan, Start, TaskPriority,
                           article as planning_article, stocked_intermediates,
                           stocked_substance_ids)
from planning.views import task_section
from registry.models import Substance, substance_id
from tasks.closing import amounts, disposal_warning
from tasks.forms import (ROUTE_SEQUENCE, ROUTE_STEPS, TaskBaseForm,
                         TaskEditForm, TaskForm)
from tasks.history import history_entries
from tasks.models import (FINISHED, OPEN_STATES, TASK_LEVEL_ONCE,
                          ChecklistItem, Priority, State, Subtask, Task,
                          TaskStep, WorkStatus)
from tasks.steps import current_step, finish_stages
from tasks.subtasks import (WORK_ACTIONS, editable, stage_actions,
                            subtask_actions, waiting_for)

TASKS_URL = "/tasks/"
TASK_COOKIE = "task-list-view"
TASK_SPLIT_COOKIE = "task-list-split"
PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}
STATE_ORDER = {
    State.RUNNING: 0,
    State.PLANNED: 1,
    State.ENDED: 2,
    State.CANCELLED: 3,
}


def _progress_sort(row: tuple[Task, TaskPriority, str]) -> Any:
    done, total = row[0].step_counts
    return done / total if total else None


TASK_COLUMNS: tuple[SortColumn, ...] = (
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
TASK_CLASSES = {"product": "col-strong col-name", "priority": "col-strong"}

STATE_FILTERS = [
    ("active", gettext_lazy("Active")),
    ("planned", gettext_lazy("Planned")),
    ("running", gettext_lazy("Running")),
    ("followup", gettext_lazy("Follow-up")),
    ("ended", pgettext_lazy("state", "Ended")),
    ("cancelled", gettext_lazy("Cancelled")),
    ("all", gettext_lazy("All")),
]
STATE_TESTS: dict[str, Callable[[Task], bool]] = {
    "active": lambda task: task.active,
    "planned": lambda task: task.state == State.PLANNED,
    "running": lambda task: task.state == State.RUNNING,
    "followup": lambda task: task.needs_follow_up,
    "ended": lambda task: task.state == State.ENDED,
    "cancelled": lambda task: task.state == State.CANCELLED,
    "all": lambda task: True,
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


def searched_text(task: Task) -> str:
    """The text the list's search looks in, folded for a comparison
    regardless of case: the number, the substance's names, the
    numbers of its batches and the note. The task's steps and their
    batches are read as prefetched."""
    substance = task.substance
    parts = [task.number, substance.name, substance.name_de,
             *(batch.number for batch in made_batches(task)), task.note]
    return "\n".join(parts).casefold()


def made_batches(task: Task) -> list[Batch]:
    """Return the batches the steps of TASK made, in the order of their
    IDs, as prefetched with the steps (``steps__batches``)."""
    return sorted((batch for step in task.steps.all()
                   for batch in step.batches.all()),
                  key=lambda batch: batch.pk)


def product_numbers(task: Task) -> str:
    """Return the numbers of the product batches of TASK, the made
    batches of its substance, in the order of their IDs, joined by
    ``, ``; the steps and their batches are read as prefetched."""
    return ", ".join(batch.number for batch in made_batches(task)
                     if batch.substance_id == task.substance_id)


def _first_product_number(task: Task) -> str:
    """Return the number of the first product batch of TASK, as
    ``product_numbers`` orders them, or ``""`` when it has none."""
    return next((batch.number for batch in made_batches(task)
                 if batch.substance_id == task.substance_id), "")


def selected(tasks: list[Task], filters: Filters,
             priorities: Mapping[int, TaskPriority]) -> list[Task]:
    """Return TASKS matching the person, priority and search filters.

    PRIORITIES maps each task's ID to its displayed priority.
    """
    words = filters.q.casefold()
    return [
        task for task in tasks
        if (not filters.person
            or (task.assignee is None if filters.person == "none"
                else task.assignee is not None
                and task.assignee.initials == filters.person))
        and (not filters.priority
             or priorities[task.pk].priority == filters.priority)
        and (not words or words in searched_text(task))]


def _task_detail_context(task: Task,
                         shown_priority: TaskPriority | None = None
                         ) -> dict[str, Any]:
    """Return the details-pane context for TASK."""
    if shown_priority is None:
        shown_priority = Plan(timezone.localdate()).task_priority(task)
    steps = [
        shown_step(step)
        for step in task.steps.select_related(
            "entry__procedure").order_by("position")
    ]
    return {
        "detail_task": task,
        "detail_shown": shown_priority,
        "detail_batches": list(task.product_batches().order_by("id")),
        "detail_steps": steps,
    }


@vary_on_cookie
@vary_on_headers("HX-Request")
def task_list(request: HttpRequest) -> HttpResponse:
    """List the tasks the query's filters select, in the requested or
    default order, each with its priority, computed or entered, and the
    counts of planned, running and follow-up tasks among those the
    filters other than the state select."""
    accounts = list(get_user_model().objects.order_by("initials"))
    filters = Filters.from_query(request.GET,
                                 {user.initials for user in accounts})
    order = Order.from_query(request.GET, TASK_COLUMNS, "priority")
    tasks = list(Task.objects.select_related("assignee", "substance")
                 .prefetch_related("steps__batches", "subtasks"))
    plan = Plan(timezone.localdate())
    priorities = {task.pk: plan.task_priority(task) for task in tasks}
    counted = selected(tasks, filters, priorities)
    state_test = STATE_TESTS[filters.state]
    shown = sorted((task for task in counted if state_test(task)),
                   key=lambda task: task.sort_key(
                       priorities[task.pk].priority,
                       priorities[task.pk].slack))
    rows = order.ordered([(task, priorities[task.pk], product_numbers(task))
                          for task in shown])
    chosen, selected_key = pick_selected(
        rows, request.GET.get("selected", ""), lambda row: row[0].number)
    filter_pairs = filters.filter_pairs()
    detail = (_task_detail_context(chosen[0], chosen[1]) if chosen
              else {"detail_task": None, "detail_shown": None,
                    "detail_batches": [], "detail_steps": []})
    response = render(request, "tasks/list.html", {
        "tasks": rows,
        **detail,
        "selected": selected_key,
        "order": order,
        "headers": order.headers(TASKS_URL, filter_pairs, selected_key,
                                 TASK_CLASSES),
        "view": list_view(request, TASK_COOKIE),
        "major": split_major(request, TASK_SPLIT_COOKIE, "first"),
        "filters": filters,
        "accounts": accounts,
        "state_filters": STATE_FILTERS,
        "priorities": Priority.choices,
        "counts": {
            "planned": sum(t.state == State.PLANNED for t in counted),
            "running": sum(t.state == State.RUNNING for t in counted),
            "followup": sum(t.needs_follow_up for t in counted),
        },
        "section": task_section(TASKS_URL, plan,
                                sum(task.active for task in tasks)),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected_key:
        pairs.append(("selected", selected_key))
    return htmx_list_push_url(
        request, response,
        f"{TASKS_URL}?{urlencode(pairs)}" if pairs else TASKS_URL)


@require_GET
@vary_on_headers("HX-Request", "HX-Current-URL")
def task_detail(request: HttpRequest, number: str) -> HttpResponse:
    """Answer a GET htmx request with the details pane of task NUMBER,
    or redirect non-htmx GET requests to the task list with ``selected``
    naming the task. Answer 404 for an unknown number and 405 for
    methods other than GET."""
    task = get_object_or_404(
        Task.objects.select_related("assignee", "substance")
        .prefetch_related("subtasks"), number=number)
    return htmx_detail_or_redirect(
        request, TASKS_URL, task.number, "tasks/list.html#detail",
        lambda: _task_detail_context(task))


@dataclass(frozen=True)
class MadeBatch:
    """A batch a step made as the task page lists it: the BATCH, the
    amount its FLASK holds, a pair of the amount and its unit, or None
    when it has no flask or the flask holds nothing, and the amounts
    STORED in its stored vessels, such pairs by unit."""

    batch: Batch
    flask: tuple[Decimal, str] | None = None
    stored: list[tuple[Decimal, str]] = field(default_factory=list)


@dataclass(frozen=True)
class Step:
    """A step of a task as its page lists it: its ID and POSITION; its
    PROCEDURE's ID, empty for a step without an entry, and whether the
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


def made_by(step: TaskStep) -> list[MadeBatch]:
    """Return the batches STEP made, in the order of their IDs, each
    with the amount of its flask while that holds one and the amounts of
    its stored vessels."""
    batches = getattr(step, "prefetched_batches", None)
    if batches is None:
        batches = list(step.batches.select_related(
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


def shown_step(step: TaskStep, offer: bool = False,
               offered: list[Vessel] | None = None) -> Step:
    """Return STEP, its entry and procedure read, as its task's page
    lists it, with the batches it made and the withdrawals into it; when
    OFFER, with the open vessels of its substrates, or of any substance
    for a step without an entry, as those offered for a withdrawal."""
    withdrawals = getattr(step, "prefetched_withdrawals", None)
    if withdrawals is None:
        withdrawals = list(step.vessel_movements.filter(
            kind=VesselMovement.Kind.WITHDRAWAL).select_related(
                "vessel__batch", "reversal").order_by("id"))
    records = {
        "id": step.pk, "position": step.position, "done_on": step.done_on,
        "batches": made_by(step),
        "withdrawals": withdrawals,
        "offered": (offered if offered is not None
                    else offered_vessels(step)) if offer else [],
        "journal_entry": step.journal_entry}
    entry = step.entry
    if entry is None:
        return Step(procedure="", withdrawn=False, number=None,
                    signature="", **records)
    procedure = entry.procedure
    return Step(
        procedure=procedure.key,
        withdrawn=entry.withdrawn or procedure.withdrawn,
        number=entry.position if procedure.general and not entry.withdrawn
        else None,
        signature=entry.signature if entry.withdrawn else "", **records)


def offered_vessels(step: TaskStep) -> list[Vessel]:
    """Return the open vessels a withdrawal into STEP may come from:
    those of its substrates, or of any substance for a step without an
    entry, by substance name, substance ID and vessel ID."""
    vessels = Vessel.objects.filter(amount__gt=0).select_related(
        "batch__substance")
    substrates = step.substrates()
    if substrates is not None:
        vessels = vessels.filter(batch__substance__in=substrates)
    return list(vessels)


def _offered_by_step(steps: list[TaskStep]) -> dict[int, list[Vessel]]:
    """Return the open vessels offered for withdrawal for each step in
    STEPS, loading open vessels and entry substrates once."""
    all_open = list(Vessel.objects.filter(amount__gt=0).select_related(
        "batch__substance"))
    entry_ids = {step.entry_id for step in steps if step.entry_id is not None}
    substrates: dict[int, set[int]] = {}
    if entry_ids:
        for entry_id, substance_id in EntrySubstance.objects.filter(
                entry_id__in=entry_ids, role="substrate").values_list(
                    "entry_id", "substance_id"):
            substrates.setdefault(entry_id, set()).add(substance_id)
    offered: dict[int, list[Vessel]] = {}
    for step in steps:
        if step.entry_id is None:
            offered[step.pk] = all_open
        else:
            needed = substrates.get(step.entry_id, set())
            offered[step.pk] = [vessel for vessel in all_open
                                if vessel.batch.substance_id in needed]
    return offered


def outline_context(request: HttpRequest, task: Task) -> dict[str, Any]:
    """Return the outline's stages, subtasks, actions and summary."""
    plan = Plan(timezone.localdate())
    stage_query = TaskStep.objects.select_related(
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
    subtask_query = Subtask.objects.select_related(
        "assignee", "batch", "item__article__substance").prefetch_related(
            Prefetch("checklist", queryset=(
                ChecklistItem.objects.select_related("done_by"))))
    prefetch_related_objects(
        [task], Prefetch("steps", queryset=stage_query),
        Prefetch("subtasks", queryset=subtask_query))
    steps = list(task.steps.all())
    subtasks = list(task.subtasks.all())
    recording = request.user.is_authenticated and task.state in OPEN_STATES
    can_edit = request.user.is_authenticated and editable(task)
    offered = _offered_by_step(steps) if recording else {}
    current = current_step(steps) if task.state in OPEN_STATES else None
    by_stage = defaultdict(list)
    by_parent = defaultdict(list)
    roots = []
    for subtask in subtasks:
        if subtask.step_id:
            by_stage[subtask.step_id].append(subtask)
        elif subtask.parent_id:
            by_parent[subtask.parent_id].append(subtask)
        else:
            roots.append(subtask)

    def shown_subtask(subtask: Subtask) -> dict[str, Any]:
        checks = list(subtask.checklist.all())
        waiting = (current is not None and subtask.at_task_level
                   and subtask.kind in TASK_LEVEL_ONCE
                   and not subtask.finished)
        children = by_parent[subtask.pk]
        return {
            "work": subtask, "anchor": f"subtask-{subtask.pk}",
            "waiting_label": waiting_for(current) if waiting else "",
            "checks": checks,
            "child_counts": _work_counts(children),
            "check_counts": _check_counts(checks),
            "filled": subtask.filled,
            "actions": _work_buttons(subtask_actions(task, subtask))
            if can_edit else [],
            "children": [shown_subtask(child) for child in children],
        }

    stage_items = ChecklistItem.objects.filter(step__task=task).select_related(
        "done_by")
    by_checklist = defaultdict(list)
    for check in stage_items:
        by_checklist[check.step_id].append(check)
    stage_work = []
    allowed = stage_actions(task, steps) if can_edit else {}
    next_work = None
    for step in steps:
        waiting = current is not None and step.position > current.position
        children = by_stage[step.pk]
        stage_work.append({
            "step": shown_step(step, recording, offered.get(step.pk)),
            "record": step, "current": step == current,
            "procedure_title": (step.entry.procedure.shown_title
                                if step.entry_id and not step.entry.withdrawn
                                else ""),
            "waiting_label": waiting_for(current) if waiting else "",
            "actions": _work_buttons(allowed.get(step.pk, [])),
            "subtasks": [shown_subtask(child) for child in children],
            "subtask_counts": _work_counts(children),
            "checks": by_checklist[step.pk],
            "check_counts": _check_counts(by_checklist[step.pk]),
        })
    if current is not None:
        next_work = (current.label, current.get_status_display(),
                     f"stage-{current.pk}")
    open_ids = {row.pk for row in task.open_subtasks}
    if next_work is None and editable(task):
        ordered = [row for step in steps for row in by_stage[step.pk]]
        for root in roots:
            ordered.append(root)
            ordered.extend(by_parent[root.pk])
        first = next((row for row in ordered if row.pk in open_ids), None)
        if first is not None:
            prefix = ("followup-"
                      if task.state == State.ENDED and first.step_id else "")
            next_work = (first.label, first.get_status_display(),
                         f"{prefix}subtask-{first.pk}")
    stage_follow_up = [
        (stage["record"].label, row)
        for stage in stage_work for row in stage["subtasks"]
        if row["work"].pk in open_ids
    ] if task.state == State.ENDED else []
    checks = [*stage_items, *(check for row in subtasks
                              for check in row.checklist.all())]
    stage_counts = _work_counts(steps)
    actions = ([(name, action.label) for name, action in ACTIONS.items()
                if action.applies(task)] if request.user.is_authenticated
               else [])
    return {
        "task": task,
        "recording": recording,
        "work_editable": can_edit,
        "actions": actions,
        "confirm_failure": (
            any(name == "fail" for name, _ in actions)
            and any(batch.flask is not None for stage in stage_work
                    for batch in stage["step"].batches)),

        "stages": stage_work,
        "stage_counts": stage_counts,
        "subtask_counts": _work_counts(subtasks),
        "check_counts": _check_counts(checks),
        "top_subtasks": [shown_subtask(row) for row in roots],
        "follow_up_counts": _work_counts(roots),
        "stage_follow_up": stage_follow_up,
        "next_work": next_work,
        "shown": plan.task_priority(task),
        "articles": plan.articles_of(task),
        "product_batches": list(task.product_batches().order_by("id")),
        "history": history_entries(task),
    }


def _work_counts(rows: list[TaskStep] | list[Subtask]) -> tuple[int, int]:
    """Return finished and total work counts."""
    return sum(row.finished for row in rows), len(rows)


def _check_counts(rows: list[ChecklistItem]) -> tuple[int, int]:
    """Return ticked and total checklist counts."""
    return sum(row.done_on is not None for row in rows), len(rows)


def _work_buttons(actions: list[str]) -> list[tuple[str, Any]]:
    """Return the names and labels of ACTIONS."""
    return [(name, WORK_ACTIONS[name][1]) for name in actions]


def task_page(request: HttpRequest, number: str) -> HttpResponse:
    """Show task NUMBER with its outline, task data and change history."""
    task = get_object_or_404(Task.objects.select_related(
        "assignee", "created_by", "substance", "sequence"), number=number)
    return render(request, "tasks/page.html", outline_context(request, task))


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


def _new_task_context(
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


def task_form(request: HttpRequest, form_class: type[TaskBaseForm],
              task: Task, title: str, initial: dict[str, Any] | None = None,
              *, context_line: str | None = None, width: str | None = None,
              form_kwargs: dict[str, Any] | None = None) -> HttpResponse:
    """Show FORM_CLASS for TASK headed TITLE, with the INITIAL values
    given, or save the posted form and answer the save with a message
    (see ``saved``); a form with errors shows again.

    A posted form is checked and saved in one transaction that holds
    the transaction lock and, for an existing task, its row, so that the
    steps it checks are the steps it changes.
    """
    created = task.pk is None
    extra = form_kwargs or {}
    context: dict[str, Any] = {
        "title": title,
        "context_line": ("" if created else task.number)
        if context_line is None else context_line,
        "cancel": TASKS_URL if created
        else reverse("task", kwargs={"number": task.number}),
    }
    if width:
        context["width"] = width
    template = FORM_TEMPLATE
    if request.method == "POST":
        with transaction.atomic():
            lock.hold()
            if not created:
                task = Task.objects.select_for_update().get(pk=task.pk)
            form = form_class(request.POST, instance=task,
                              user=request.user, **extra)
            stored = None
            if form.is_valid():
                changed = set(form.changed_data) - {"show_all"}
                try:
                    stored = form.save() if created or changed else task
                except FlaskRestRefused as refused:
                    if task.state == State.ENDED:
                        form.add_error("ended", refused)
                    else:
                        context.update(_flask_warning(
                            task, task.state, refused.rests))
                        template = "tasks/closing_form.html"
        if stored is not None:
            return saved(request, _("Task %(number)s saved.")
                         % {"number": stored.number},
                         reverse("task", kwargs={"number": stored.number}),
                         stored, created=created)
    else:
        form = form_class(instance=task, initial=initial, user=request.user,
                          **extra)
    return render_form(request, form, context, template)


@form_view
def task_new(request: HttpRequest) -> HttpResponse:
    """Create a task, made by the signed-in user; ``substance``,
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
    initial, context_line = _new_task_context(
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
    return task_form(
        request, TaskForm, Task(created_by=request.user), _("New task"),
        initial, context_line=context_line, width="wide",
        form_kwargs={
            "usable": usable,
            "starts": starts_by_key,
            "stocked_steps": stocked_by_key,
            "fixed": fixed,
        })


@form_view
def task_edit(request: HttpRequest, number: str) -> HttpResponse:
    """Change the task NUMBER; answer 404 for an unknown number."""
    return task_form(request, TaskEditForm,
                     get_object_or_404(Task, number=number), _("Edit"))


def _start(task: Task) -> str:
    task.started = timezone.localdate()
    return _("Task %(number)s started.")


def _step(task: Task) -> str:
    step = current_step(list(task.steps.all()))
    step.change_status(WorkStatus.DONE, timezone.localdate(), None)
    return _("Step %(done)s of %(total)s of task %(number)s done.")


def _end(task: Task) -> str:
    task.ended = timezone.localdate()
    finish_stages(task, task.ended, None)
    return _("Task %(number)s ended.")


def _fail(task: Task) -> str:
    task.failed = True
    task.ended = timezone.localdate()
    return _("Task %(number)s failed.")


@dataclass(frozen=True)
class Action:
    """A button of the task page: its LABEL, whether it APPLIES to a
    task, the CHANGE it makes to one, which returns the message of the
    change and saves the steps it marks done, the REFUSAL shown when it
    does not apply, and the FIELDS of the task the change sets, the
    only ones it saves; a change that sets none saves no task record.
    CLOSURE gives the resulting state when the action closes the task."""

    label: Any
    applies: Callable[[Task], bool]
    change: Callable[[Task], str]
    refusal: Any
    fields: tuple[str, ...]
    closure: State | None = None


ACTIONS = {
    "start": Action(
        gettext_lazy("Start"), lambda t: t.state == State.PLANNED, _start,
        gettext_lazy("Only a planned task can be started."), ("started",)),
    "step": Action(
        gettext_lazy("Step done"),
        lambda t: (t.state == State.RUNNING
                   and t.steps.exclude(status__in=FINISHED).exists()), _step,
        gettext_lazy("Only a running task with steps left can finish a "
                     "step."), ()),
    "end": Action(
        gettext_lazy("End"),
        lambda t: t.state == State.RUNNING and t.has_product_batch, _end,
        gettext_lazy("Only a running task with a product batch, a batch "
                     "of its substance made by one of its steps, can be "
                     "ended."), ("ended",), closure=State.ENDED),
    "fail": Action(
        gettext_lazy("Failed"),
        lambda t: t.state == State.RUNNING and not t.has_product_batch,
        _fail,
        gettext_lazy("Only a running task without a product batch can "
                     "fail."), ("failed", "ended"), closure=State.FAILED),

}


def _apply_action(user: Any, task: Task, action: Action,
                  confirmed: str | None = None) -> str:
    """Apply ACTION to the locked TASK and return its success message.

    Raise FlaskRestRefused, changing nothing, when the closure ACTION
    makes is refused for the rests of the task's flasks (CONFIRMED being
    the posted ``confirm_flasks``)."""
    movements = (close_flasks(user, task, action.closure, confirmed)
                 if action.closure is not None else [])
    text = action.change(task)
    if action.fields:
        task.save(update_fields=action.fields)
    done, total = task.step_counts
    text = text % {"number": task.number, "done": done, "total": total}
    if movements:
        message = (_("Written off: %(amounts)s.")
                   if action.closure == State.ENDED
                   else _("Disposed: %(amounts)s."))
        text += " " + message % {"amounts": amounts(movements)}
    return text


@login_required
@require_POST
def task_action(request: HttpRequest, number: str, action: str
                ) -> HttpResponse:
    """Apply ACTION to the task NUMBER and return to its page with a
    message.

    The task is read, checked and saved in one transaction, locked on
    PostgreSQL, and only the fields the action sets are written, so
    actions on one task at once neither act on a stale state nor undo
    each other. An end can write off small flask rests. A refusal of
    the action or closure changes nothing and leaves an error message.
    Answer 404 for an unknown task or action, and 405 for other methods.
    """
    if action not in ACTIONS:
        raise Http404
    chosen = ACTIONS[action]
    try:
        with transaction.atomic():
            task = get_object_or_404(Task.objects.select_for_update(),
                                     number=number)
            if not chosen.applies(task):
                messages.error(request, chosen.refusal)
                return redirect("task", number=number)
            text = _apply_action(request.user, task, chosen)
    except FlaskRestRefused as refused:
        messages.error(request, " ".join(refused.messages))
    else:
        messages.success(request, text)
    return redirect("task", number=number)


def _flask_warning(task: Task, state: str, rests: list[Rest]
                   ) -> dict[str, str]:
    """Return the warning and confirmation value for the displayed rests."""
    return {
        "flask_warning": disposal_warning(state, rests),
        "confirm_flasks": confirmation(task, state, rests),
    }


@form_view
@require_http_methods(["GET", "POST"])
def task_fail_confirm(request: HttpRequest, number: str) -> HttpResponse:
    """Show or accept disposal confirmation for failure of task NUMBER.

    A stale confirmation shows the current rests. A task ineligible for
    failure shows a refusal without a submit button.
    """
    action = ACTIONS["fail"]
    target = reverse("task", kwargs={"number": number})
    context = {
        "title": action.label, "context_line": number, "cancel": target,
        "submit": _("Dispose and mark failed"),
    }
    if request.method == "POST":
        try:
            with transaction.atomic():
                task = get_object_or_404(Task.objects.select_for_update(),
                                         number=number)
                if action.applies(task):
                    success = _apply_action(
                        request.user, task, action,
                        request.POST.get("confirm_flasks"))
                else:
                    context["refusal"] = action.refusal
        except FlaskRestRefused as refused:
            context.update(_flask_warning(task, State.FAILED, refused.rests))
        else:
            if "refusal" not in context:
                return saved(request, success, target, task)
    else:
        task = get_object_or_404(Task, number=number)
        if not action.applies(task):
            context["refusal"] = action.refusal
        else:
            rests = flask_rests(task)
            if rests:
                context.update(_flask_warning(task, State.FAILED, rests))
    return render_form(request, Form(), context, "tasks/closing_form.html")


@login_required
@require_POST
def step_journal(request: HttpRequest, step: int) -> HttpResponse:
    """Make the task step STEP name the journal entry the posted
    ``journal_entry`` gives, ``<code>/<number>``, created when it is
    new, or none for an empty value, and return to its task's page with
    a message; the change is recorded in the step's history.

    A value that ``journal.entries.entry_for`` refuses changes nothing
    and leaves its error as the message. The step's task is locked for
    the change, as a task edit locks it, so the edit's rules on steps
    that name an entry hold. Answer 404 for an unknown step, or one
    removed meanwhile, and 405 for a request other than POST.
    """
    found = get_object_or_404(TaskStep.objects.select_related("task"),
                              pk=step)
    value = request.POST.get("journal_entry", "").strip()
    try:
        with transaction.atomic():
            Task.objects.select_for_update().get(pk=found.task_id)
            found = get_object_or_404(
                TaskStep.objects.select_related("task"), pk=step)
            entry = entry_for(value) if value else None
            if found.journal_entry_id != (None if entry is None
                                          else entry.pk):
                found.journal_entry = entry
                found.save(update_fields=["journal_entry"])
    except ValidationError as refused:
        messages.error(request, " ".join(refused.messages))
    else:
        messages.success(request, _("Lab notebook of step %(position)s "
                                    "saved.") % {"position": found.position})
    return redirect("task", number=found.task.number)
