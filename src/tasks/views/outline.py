"""The order page and the outline of its stages, tasks and checks."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any
from urllib.parse import quote, urlencode

from django.db.models import Prefetch, prefetch_related_objects
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from inventory.figures import stock_of
from inventory.models import Batch, Movement, Vessel, VesselMovement
from planning.plan import OrderPriority, Plan
from tasks.composer import StageNameForm
from tasks.history import history_entries
from tasks.models import (OPEN_STATES, ORDER_LEVEL_ONCE, ChecklistItem, Order,
                          Priority, Stage, State, Task, TaskKind, WorkStatus)
from tasks.stages import can_compose, composition_actions, current_stage
from tasks.task_kinds import (editable, stage_actions, task_actions,
                              waiting_for, work_action_label)




@dataclass(frozen=True)
class OrderArticleLink:
    """An article matched by an order with its forecast and target link."""

    article_number: str
    forecast: Any
    url: str


def order_plan_info(order: Order) -> tuple[OrderPriority, list[Any]]:
    """Return ORDER's shown priority and matching articles using a scoped
    Plan when its substance has a numbered article, else without Plan."""
    article = (getattr(order.substance, "article", None)
               if order.substance_id else None)
    number = article.article_number if article is not None else None
    if number is not None:
        plan = Plan(timezone.localdate(), article_number=number)
        links = []
        for line in plan.articles_of(order):
            if line.forecast is not None:
                params = ([] if plan.row(line.forecast).listed
                          else [("all", "1")])
                params.append(("selected", line.article_number))
                url = f"/planning/?{urlencode(params, quote_via=quote)}"
            else:
                url = f"/inventory/articles/{article.pk}/"
            links.append(OrderArticleLink(
                line.article_number, line.forecast, url))
        return plan.order_priority(order), links
    return OrderPriority(order.priority or Priority.MEDIUM, False, None), []


@dataclass(frozen=True)
class MadeBatch:
    """A batch a run made as the order page lists it: the BATCH, the
    nonempty FLASK, if present, and the amounts STORED in its stored
    vessels, as amount and unit pairs."""

    batch: Batch
    flask: Vessel | None = None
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
    tasks_done = bool(children) and all(child.finished for child in children)
    has_batch = bool(batches)
    next_step: str | None = None
    if not run.finished:
        if not has_entry:
            next_step = "journal"
        elif not has_batch:
            next_step = "batch"
        elif children and not tasks_done:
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
            _run_task_summary(children) if children else _("No tasks")),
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
            flask=flask,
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


def _fill_url(task: Task, filled: int | None,
              flasks: dict[tuple[int, int], MadeBatch]) -> str:
    """Return the filling form URL and available presets for TASK."""
    params = {}
    if task.count is not None:
        remaining = task.count - (filled or 0)
        if remaining > 0:
            params["count"] = remaining
    made = flasks.get((task.stage_id, task.item.article_id))
    if made is not None:
        params["vessel"] = made.flask.pk
    url = reverse("item_fill", args=[task.item_id])
    return f"{url}?{urlencode(params)}" if params else url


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
        request: HttpRequest, order: Order, *,
        choose_stage: int | None = None,
        journal_run: Task | None = None,
        journal_error: tuple[int, str, str] | None = None,
        stage_name_form: tuple[int, StageNameForm] | None = None
        ) -> dict[str, Any]:
    """Return the outline's stages, tasks, actions and summary."""
    from tasks.views.actions import ACTIONS, closing_actions

    shown_priority, articles = order_plan_info(order)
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
                Prefetch("vessels", queryset=Vessel.objects.select_related(
                    "batch").order_by("id"))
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
    current = current_stage(stages) if order.state in OPEN_STATES else None
    by_stage = defaultdict(list)
    by_parent = defaultdict(list)
    roots = []
    batches_by_run = {}
    newest_flasks = {}
    run_numbers: dict[int, int] = defaultdict(int)
    for task in tasks:
        if task.stage_id:
            by_stage[task.stage_id].append(task)
            if task.kind == TaskKind.RUN:
                run_numbers[task.stage_id] += 1
                task.run_number = run_numbers[task.stage_id]
                batches = batches_by_run[task.pk] = made_by(task)
                for made in batches:
                    if made.flask is None:
                        continue
                    key = (task.stage_id, made.batch.substance_id)
                    prior = newest_flasks.get(key)
                    if prior is None or (
                        made.batch.date or date.min, made.batch.pk
                    ) > (prior.batch.date or date.min, prior.batch.pk):
                        newest_flasks[key] = made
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
            batches = batches_by_run[task.pk]
            journal_refused = journal_error and journal_error[0] == task.pk
            steps, next_step = (
                _run_steps(task, children, batches)
                if order.state in OPEN_STATES else ([], None))
            if next_step == "tasks":
                first_open = next(
                    (child for child in children if not child.finished), None)
                next_child_id = first_open.pk if first_open else None
            inline_actions = [(name, label) for name, label in buttons
                              if name == "done"]
            menu_actions = [(name, label) for name, label in buttons
                            if name != "done"]
            records = {
                "tab_label": _("Run %(number)s") % {
                    "number": task.run_number},
                "batches": batches,
                "withdrawals": task.prefetched_withdrawals,
                "journal_input": (journal_error[1] if journal_refused
                                  else str(task.journal_entry or "")),
                "journal_error": journal_error[2] if journal_refused else "",
                "steps": steps,
                "next_step": next_step,
            }
        else:
            inline_actions = [(name, label) for name, label in buttons
                              if name == "done"]
            menu_actions = [(name, label) for name, label in buttons
                            if name != "done"]
            records = {"done_primary": done_primary}
        filled = filled_by_task.get(task.pk)
        return {
            **records,
            "work": task, "anchor": f"task-{task.pk}",
            "waiting_label": waiting_for(current) if waiting else "",
            "checks": checks,
            "child_counts": _work_counts(children),
            "check_counts": _check_counts(checks),
            "filled": filled,
            "fill_url": (_fill_url(task, filled, newest_flasks)
                         if can_edit and not task.finished
                         and task.kind == TaskKind.FILLING and task.item_id
                         else ""),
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
    journal_stage = None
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
        if journal_run is not None and journal_run.stage_id == stage.pk:
            submitted_run = next((run for run in runs
                                  if run["work"].pk == journal_run.pk), None)
            if submitted_run is not None:
                active_run = submitted_run
                journal_stage = stage
        if stage == current and open_run is not None:
            next_anchor = open_run["anchor"]
        stage_buttons = _work_buttons(allowed.get(stage.pk, []), stage=True)
        closing = (_stage_closing(run_tasks)
                   if order.state == State.RUNNING and stage == current
                   else [])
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
            "run_count": ngettext("%(count)s run", "%(count)s runs",
                                  len(runs)) % {"count": len(runs)},
            "name_form": (
                stage_name_form[1]
                if stage_name_form and stage_name_form[0] == stage.pk
                else StageNameForm(initial={"name": stage.name},
                                   auto_id=f"stage-{stage.pk}-%s")
            ) if can_edit and not stage.entry_id else None,
            "other_tasks": [shown_task(child) for child in other_tasks],
            "closing": closing,
            "closing_met": sum(condition.met for condition in closing),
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
    order_work = [task for root in roots
                  for task in (root, *by_parent[root.pk])]
    follow_up_open = editable(order) and (
        bool(stage_follow_up)
        or any(task.pk in open_ids for task in order_work))
    preferred_stage = journal_stage or current
    if preferred_stage is None and stages and not follow_up_open:
        preferred_stage = stages[-1]
    selected_stage = choose_stage or (
        preferred_stage.pk if preferred_stage is not None else None)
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
        "composing": composing,
        "closing_actions": (closing_actions(order)
                            if request.user.is_authenticated else []),
        "selected_stage": selected_stage,
        "choose_stage": choose_stage,
        "stage_counts": stage_counts,
        "task_counts": _work_counts(tasks),
        "check_counts": _check_counts(checks),
        "top_tasks": [shown_task(row) for row in roots],
        "show_follow_up": editable(order) or bool(order_work),
        "follow_up_counts": (sum(task.finished for task in order_work),
                             len(order_work) + len(stage_follow_up)),
        "stage_follow_up": stage_follow_up,
        "next_work": next_work,
        "shown": shown_priority,
        "articles": articles,
        "product_batches": list(order.product_batches().order_by("id")),
        "history": history_entries(order),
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


def outline_response(request: HttpRequest, order: Order, *,
                     dialog_saved: bool = False, **options: Any
                     ) -> HttpResponse:
    """Render the refreshed outline or a full page for a non-htmx post."""
    target_id = (request.htmx.target or "").partition("#")[2]
    return render(request, "tasks/page.html#outline" if request.htmx
                  else "tasks/page.html", {
        **outline_context(request, order, **options),
        "outline_messages": bool(request.htmx),
        "dialog_saved": dialog_saved and target_id == "lab-dialog-body",
    })
