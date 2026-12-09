"""Defaults and state transitions for stages and subtasks."""

from typing import Any

from django.utils.translation import gettext, gettext_lazy as _

from tasks.models import (ChecklistItem, State, Subtask, SubtaskKind, Task,
                          TaskStep, WorkStatus, next_position)
from tasks.steps import current_step

DEFAULT_SUBTASKS = [(kind, kind.label) for kind in (
    SubtaskKind.ANALYTICS, SubtaskKind.FILLING, SubtaskKind.REPORT,
    SubtaskKind.QC,
)]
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


def add_analytics_checks(subtask: Subtask, selected: Any, user: Any) -> None:
    """Append the selected default checks in their standard order."""
    position = next_position(subtask.checklist.all())
    selected = {str(label) for label in selected}
    for label in ANALYTICS_CHECKS:
        if str(label) in selected:
            item = ChecklistItem(subtask=subtask, text=str(label),
                                 position=position)
            item._history_user = user
            item.save()
            position += 1


def editable(task: Task) -> bool:
    """Return whether the task permits subtask and checklist changes."""
    return task.state not in (State.FAILED, State.CANCELLED)


def stage_actions(task: Task, steps: list[TaskStep]) -> dict[int, list[str]]:
    """Return permitted action names by stage ID for the ordered STEPS."""
    if task.state != State.RUNNING:
        return {}
    current = current_step(steps)
    last_finished = next((step for step in reversed(steps)
                          if step.finished), None)
    actions = {}
    if current is not None:
        actions[current.pk] = [
            name for name, (status, _label) in WORK_ACTIONS.items()
            if name != "reopen" and status != current.status
        ]
    if last_finished is not None:
        actions[last_finished.pk] = ["reopen"]
    return actions


def subtask_actions(task: Task, subtask: Subtask) -> list[str]:
    """Return action names that can change SUBTASK on TASK."""
    if not editable(task):
        return []
    return [name for name, (status, _label) in WORK_ACTIONS.items()
            if status != subtask.status]


def waiting_for(stage: TaskStep) -> str:
    """Return the active-language label for work blocked by STAGE."""
    return gettext("Waiting for stage %(position)s") % {
        "position": stage.position}
