"""Defaults and state transitions for stages and tasks."""

from typing import Any

from django.utils.translation import gettext, gettext_lazy as _

from tasks.models import (OPEN_STATES, RUN_ENTRY_STATES, ChecklistItem,
                          State, Task,
                          TaskKind, Order, Stage, WorkStatus, next_position)
from tasks.stages import current_stage

DEFAULT_TASKS = [(kind, kind.label) for kind in (
    TaskKind.ANALYTICS, TaskKind.FILLING, TaskKind.REPORT,
    TaskKind.QC,
)]
STAGE_DEFAULT_TASKS = frozenset((TaskKind.ANALYTICS, TaskKind.FILLING))
ANALYTICS_CHECKS = (
    "1H-NMR", "13C-NMR", "LC-MS / HPLC", _("Purity confirmed"),
)
WORK_ACTIONS = {
    "start": (WorkStatus.IN_PROGRESS, _("Start")),
    "wait": (WorkStatus.WAITING, _("Wait")),
    "done": (WorkStatus.DONE, WorkStatus.DONE.label),
    "fail": (WorkStatus.FAILED, WorkStatus.FAILED.label),
    "skip": (WorkStatus.SKIPPED, _("Skip")),
    "reopen": (WorkStatus.OPEN, _("Reopen")),
}
STAGE_DONE_LABEL = _("Close stage")
RUN_DONE_LABEL = _("Close run")


def work_action_label(name: str, *, stage: bool = False,
                      run: bool = False) -> Any:
    """Return the button label for action NAME on a stage, run or task."""
    if name == "done":
        if stage:
            return STAGE_DONE_LABEL
        if run:
            return RUN_DONE_LABEL
    return WORK_ACTIONS[name][1]


def add_analytics_checks(task: Task, selected: Any, user: Any) -> None:
    """Append the selected default checks in their standard order."""
    position = next_position(task.checklist.all())
    selected = {str(label) for label in selected}
    for label in ANALYTICS_CHECKS:
        if str(label) in selected:
            item = ChecklistItem(task=task, text=str(label),
                                 position=position)
            item._history_user = user
            item.save()
            position += 1


def editable(order: Order) -> bool:
    """Return whether the order permits task and checklist changes."""
    return order.state not in (State.FAILED, State.CANCELLED)


def stage_actions(order: Order, stages: list[Stage]) -> dict[int, list[str]]:
    """Return permitted action names by stage ID for the ordered STAGES."""
    if order.state != State.RUNNING:
        return {}
    current = current_stage(stages)
    last_finished = next((stage for stage in reversed(stages)
                          if stage.finished), None)
    actions = {}
    if current is not None:
        can_finish = current.can_finish()
        routine = (order.sequence_id is not None
                   and hasattr(order.substance, "article"))
        actions[current.pk] = [
            name for name, (status, _label) in WORK_ACTIONS.items()
            if name != "reopen" and status != current.status
            and (name != "fail" or not routine)
            and (name != "done" or can_finish)
        ]
    if last_finished is not None:
        actions[last_finished.pk] = ["reopen"]
    return actions


def task_actions(order: Order, task: Task) -> list[str]:
    """Return action names that can change TASK on ORDER: none while the
    order is failed or cancelled, and none on a run once the order is
    neither planned nor running."""
    if not editable(order) or (task.kind == TaskKind.RUN
                               and order.state not in OPEN_STATES):
        return []
    return [name for name, (status, _label) in WORK_ACTIONS.items()
            if status != task.status
            and (task.kind != TaskKind.RUN or task.journal_entry_id
                 or status not in RUN_ENTRY_STATES)]


def waiting_for(stage: Stage) -> str:
    """Return the active-language label for work blocked by STAGE."""
    return gettext("Waiting for stage %(position)s") % {
        "position": stage.position}
