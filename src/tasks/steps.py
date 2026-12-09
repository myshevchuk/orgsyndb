"""Changes to the ordered stages of a task."""

from datetime import date
from typing import Any

from django.db.models import Q
from django.utils.translation import gettext as _

from collection.models import Sequence
from tasks.models import (ChecklistItem, Subtask, Task, TaskStep, WorkStatus,
                          next_position)


class StepChange:
    """Plan a task's stages with the proposed sequence or plain total.

    The stored stages remain in place when the sequence and start stay
    the same. Without a sequence, the total adds or removes plain stages.
    """

    def __init__(self, task: Task, sequence: Sequence | None,
                 total: int | None, start: int = 1,
                 substance: Any = None) -> None:
        self.task = task
        self.sequence = sequence
        self.start = start if sequence is not None else 1
        self.substance = substance
        self.total = total
        self.stored_sequence: Any = None
        self.stored_start = 1
        self.stored: list[TaskStep] = []
        if task.pk:
            self.stored_sequence, self.stored_start = (
                Task.objects.values_list("sequence_id", "start_step")
                .get(pk=task.pk))
            self.stored = list(task.steps.order_by("position"))

    @property
    def changes_sequence(self) -> bool:
        """Whether the save sets, changes or clears the sequence."""
        return (None if self.sequence is None
                else self.sequence.pk) != self.stored_sequence

    @property
    def replaces(self) -> bool:
        """Whether the save plans the steps anew: it sets, changes or
        clears the sequence, or changes the start step of a task that
        keeps one."""
        return self.changes_sequence or (
            self.sequence is not None and self.start != self.stored_start)

    def planned(self) -> list[int | None]:
        """Return the steps' scope entry IDs in order, or None per plain
        step."""
        if self.sequence is not None and not self.replaces:
            return [step.entry_id for step in self.stored]
        if self.sequence is not None:
            return list(self.sequence.steps.filter(position__gte=self.start)
                        .order_by("position").values_list("entry", flat=True))
        return [None] * (self.total or 0)

    def _plan_errors(self) -> dict[str, str]:
        """Return the errors that refuse planning the steps anew, at the
        field the save changes: ``sequence`` when it sets, changes or
        clears the sequence, else ``start_step``; an error of the
        sequence's target is always at ``sequence``."""
        by_sequence = self.changes_sequence
        field = "sequence" if by_sequence else "start_step"
        if any(step.status == WorkStatus.DONE for step in self.stored):
            return {field: _(
                "The sequence cannot be set, changed or cleared while a "
                "step is done.") if by_sequence else _(
                "The start step cannot be changed while a step is done.")}
        if any(step.batches.exists() or step.vessel_movements.exists()
               for step in self.stored):
            return {field: _(
                "The sequence cannot be set, changed or cleared while a "
                "step has made a batch or taken a withdrawal.")
                if by_sequence else _(
                "The start step cannot be changed while a step has made "
                "a batch or taken a withdrawal.")}
        if any(step.journal_entry_id is not None for step in self.stored):
            return {field: _(
                "The sequence cannot be set, changed or cleared while a "
                "step names a lab notebook entry.") if by_sequence else _(
                "The start step cannot be changed while a step names a "
                "lab notebook entry.")}
        sequence = self.sequence
        if sequence is None:
            return {}
        if sequence.unusable_reason:
            return {field: _(
                "The sequence %(key)s is not usable.") % {
                    "key": sequence.key}}
        if self.substance is not None \
                and sequence.target_id != self.substance.pk:
            return {"sequence": _(
                "The sequence %(key)s makes %(name)s, not the task's "
                "substance.") % {"key": sequence.key,
                                 "name": sequence.target.shown_name}}
        count = sequence.steps.count()
        if self.start > count:
            return {"start_step": _(
                "The start step may not exceed the %(count)s steps of the "
                "sequence %(key)s.") % {"key": sequence.key,
                                        "count": count}}
        return {}

    def errors(self) -> dict[str, str]:
        """Return field errors for an invalid plan or protected stage work."""
        errors = self._plan_errors() if self.replaces else {}
        if errors:
            return errors
        count = len(self.planned())
        removed = self.stored[count:]
        if self.replaces:
            field = "sequence" if self.changes_sequence else "start_step"
        else:
            field = "steps_total"
            if any(step.batches.exists() or step.vessel_movements.exists()
                   for step in removed):
                return {field: _(
                    "A step that made a batch or took a withdrawal cannot "
                    "be removed.")}
            if any(step.journal_entry_id is not None for step in removed):
                return {field: _(
                    "A step that names a lab notebook entry cannot be "
                    "removed.")}
        if not self.stored or not (self.replaces or removed):
            return {}
        subtasks = Subtask.objects.filter(step__in=self.stored)
        checks = ChecklistItem.objects.filter(
            Q(step__in=self.stored) | Q(subtask__in=subtasks))
        if self.replaces and (
                any(step.status != WorkStatus.OPEN for step in self.stored)
                or subtasks.exclude(status=WorkStatus.OPEN).exists()
                or checks.filter(done_on__isnull=False).exists()):
            return {field: _(
                "Stages with work already recorded cannot be replanned.")}
        gone = Subtask.objects.filter(step__in=removed)
        if (any(step.status != WorkStatus.OPEN for step in removed)
                or gone.exclude(status=WorkStatus.OPEN).exists()
                or ChecklistItem.objects.filter(
                    Q(step__in=removed) | Q(subtask__in=gone),
                    done_on__isnull=False).exists()):
            return {field: _(
                "A stage that is not open or holds recorded work cannot "
                "be removed.")}
        if not count and (subtasks.exists() or checks.exists()):
            return {field: _(
                "Keep at least one stage for its subtasks and checklist.")}
        return {}

    def apply(self, user: Any = None) -> None:
        """Save the validated plan and keep work with its stage position.

        Append work from removed stages to the final stage in the plan.
        The caller holds the task lock and transaction through the save.
        """
        held = {step.position: step for step in self.stored}
        last = None
        for position, entry in enumerate(self.planned(), start=1):
            step = held.pop(position, None) or TaskStep(
                task=self.task, position=position)
            if step.pk is None or step.entry_id != entry:
                step.entry_id = entry
                if user is not None:
                    step._history_user = user
                step.save()
            last = step
        if last is not None and held:
            for relation in ("subtasks", "checklist"):
                position = next_position(getattr(last, relation).all())
                for step in held.values():
                    for row in getattr(step, relation).all():
                        row.step = last
                        row.position = position
                        if user is not None:
                            row._history_user = user
                        row.save(update_fields=["step", "position"])
                        position += 1
        for gone in held.values():
            if user is not None:
                gone._history_user = user
            gone.delete()


def current_step(steps: list[TaskStep]) -> TaskStep | None:
    """Return the first unfinished stage in the ordered STEPS, if any."""
    return next((step for step in steps if not step.finished), None)


def finish_stages(task: Task, today: date, user: Any) -> None:
    """Mark each unfinished stage of the locked TASK done on TODAY."""
    for step in task.steps.all():
        if not step.finished:
            step.change_status(WorkStatus.DONE, today, user)
