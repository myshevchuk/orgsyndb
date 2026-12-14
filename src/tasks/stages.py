"""Changes to the ordered stages of an order."""

from datetime import date
from typing import Any

from django.db.models import Q, QuerySet
from django.utils.translation import gettext as _

from collection.models import Sequence, intermediates
from planning.plan import stocked_intermediates
from tasks.models import (ChecklistItem, Task, Order, Stage, TaskKind,
                          WorkStatus, next_position)

EMPTY_RUN = Q(kind=TaskKind.RUN, status=WorkStatus.OPEN, title="", note="",
              assignee__isnull=True, journal_entry__isnull=True,
              batches__isnull=True, withdrawals__isnull=True,
              children__isnull=True, checklist__isnull=True)


def _runs(stages: list[Stage]) -> QuerySet[Task]:
    """Return a queryset of the runs under STAGES."""
    return Task.objects.filter(stage__in=stages, kind=TaskKind.RUN)


class StageChange:
    """Plan an order's stages with the proposed sequence or plain total.

    The stored stages remain in place when the sequence and start stay
    the same. Without a sequence, the total adds or removes plain stages.
    """

    def __init__(self, order: Order, sequence: Sequence | None,
                 total: int | None, start: int = 1,
                 substance: Any = None) -> None:
        self.order = order
        self.sequence = sequence
        self.start = start if sequence is not None else 1
        self.substance = substance
        self.total = total
        self.stored_sequence: Any = None
        self.stored_start = 1
        self.stored: list[Stage] = []
        if order.pk:
            self.stored_sequence, self.stored_start = (
                Order.objects.values_list("sequence_id", "start_step")
                .get(pk=order.pk))
            self.stored = list(order.stages.order_by("position"))

    @property
    def changes_sequence(self) -> bool:
        """Whether the save sets, changes or clears the sequence."""
        return (None if self.sequence is None
                else self.sequence.pk) != self.stored_sequence

    @property
    def replaces(self) -> bool:
        """Whether the save plans the stages anew: it sets, changes or
        clears the sequence, or changes the start step of an order that
        keeps one."""
        return self.changes_sequence or (
            self.sequence is not None and self.start != self.stored_start)

    def planned(self) -> list[int | None]:
        """Return the stages' scope entry IDs in order, or None per plain
        stage."""
        if self.sequence is not None and not self.replaces:
            return [stage.entry_id for stage in self.stored]
        if self.sequence is not None:
            return list(self.sequence.steps.filter(position__gte=self.start)
                        .order_by("position").values_list("entry", flat=True))
        return [None] * (self.total or 0)

    def _plan_errors(self) -> dict[str, str]:
        """Return any field error that prevents replanning the stages.

        A target error belongs to ``sequence``. An out-of-range or unstocked
        start belongs to ``start_step``. Other errors belong to the changed
        field, with ``sequence`` taking precedence.
        """
        by_sequence = self.changes_sequence
        field = "sequence" if by_sequence else "start_step"
        if any(stage.status == WorkStatus.DONE for stage in self.stored):
            return {field: _(
                "The sequence cannot be set, changed or cleared while a "
                "stage is done.") if by_sequence else _(
                "The start step cannot be changed while a stage is done.")}
        runs = _runs(self.stored)
        if runs.filter(Q(batches__isnull=False)
                       | Q(withdrawals__isnull=False)).exists():
            return {field: _(
                "The sequence cannot be set, changed or cleared while a "
                "run of a stage has made a batch or taken a withdrawal.")
                if by_sequence else _(
                "The start step cannot be changed while a run of a stage "
                "has made a batch or taken a withdrawal.")}
        if runs.filter(journal_entry__isnull=False).exists():
            return {field: _(
                "The sequence cannot be set, changed or cleared while a "
                "run of a stage names a lab notebook entry.")
                if by_sequence else _(
                "The start step cannot be changed while a run of a stage "
                "names a lab notebook entry.")}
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
                "The sequence %(key)s makes %(name)s, not the order's "
                "substance.") % {"key": sequence.key,
                                 "name": sequence.target.shown_name}}
        entries = [step.entry for step in sequence.steps.all()]
        count = len(entries)
        if self.start > count:
            return {"start_step": _(
                "The start step may not exceed the %(count)s steps of the "
                "sequence %(key)s.") % {"key": sequence.key,
                                        "count": count}}
        if self.start > 1:
            transitions = intermediates(entries)
            if self.start not in stocked_intermediates(sequence, transitions):
                return {"start_step": _(
                    "Stage %(step)s cannot be chosen: %(name)s is not "
                    "in stock.") % {
                        "step": self.start,
                        "name": transitions[self.start - 2].shown_name}}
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
            runs = _runs(removed)
            if runs.filter(Q(batches__isnull=False)
                           | Q(withdrawals__isnull=False)).exists():
                return {field: _(
                    "A stage whose run made a batch or took a withdrawal "
                    "cannot be removed.")}
            if runs.filter(journal_entry__isnull=False).exists():
                return {field: _(
                    "A stage whose run names a lab notebook entry cannot be "
                    "removed.")}
        if not self.stored or not (self.replaces or removed):
            return {}
        tasks = Task.objects.filter(
            Q(stage__in=self.stored) | Q(parent__stage__in=self.stored))
        checks = ChecklistItem.objects.filter(
            Q(stage__in=self.stored) | Q(task__in=tasks))
        if self.replaces and (
                any(stage.status != WorkStatus.OPEN for stage in self.stored)
                or tasks.exclude(status=WorkStatus.OPEN).exists()
                or checks.filter(done_on__isnull=False).exists()):
            return {field: _(
                "Stages with work already recorded cannot be replanned.")}
        gone = Task.objects.filter(
            Q(stage__in=removed) | Q(parent__stage__in=removed))
        if (any(stage.status != WorkStatus.OPEN for stage in removed)
                or gone.exclude(status=WorkStatus.OPEN).exists()
                or ChecklistItem.objects.filter(
                    Q(stage__in=removed) | Q(task__in=gone),
                    done_on__isnull=False).exists()):
            return {field: _(
                "A stage that is not open or holds recorded work cannot "
                "be removed.")}
        if not count and (tasks.exclude(EMPTY_RUN).exists()
                          or checks.exists()):
            return {field: _(
                "Keep at least one stage for its tasks and checklist.")}
        return {}

    def apply(self, user: Any = None) -> None:
        """Save the validated plan and keep work with its stage position.

        Append work from removed stages to the final stage in the plan.
        The caller holds the order lock and transaction through the save.
        """
        held = {stage.position: stage for stage in self.stored}
        last = None
        for position, entry in enumerate(self.planned(), start=1):
            stage = held.pop(position, None) or Stage(
                order=self.order, position=position)
            added = stage.pk is None
            if added or stage.entry_id != entry:
                stage.entry_id = entry
                if user is not None:
                    stage._history_user = user
                stage.save()
            if added:
                run = Task(order=self.order, stage=stage, kind=TaskKind.RUN)
                if user is not None:
                    run._history_user = user
                run.save()
            last = stage
        if last is not None and held:
            for relation in ("tasks", "checklist"):
                position = next_position(getattr(last, relation).all())
                for stage in held.values():
                    rows = getattr(stage, relation).all()
                    if relation == "tasks":
                        rows = rows.exclude(EMPTY_RUN)
                    for row in rows:
                        row.stage = last
                        row.position = position
                        if user is not None:
                            row._history_user = user
                        row.save(update_fields=["stage", "position"])
                        position += 1
        for gone in held.values():
            if user is not None:
                gone._history_user = user
            gone.delete()


def current_stage(stages: list[Stage]) -> Stage | None:
    """Return the first unfinished stage in the ordered STAGES, if any."""
    return next((stage for stage in stages if not stage.finished), None)


def finish_stages(order: Order, today: date, user: Any) -> None:
    """Mark each unfinished stage of the locked ORDER done on TODAY."""
    for stage in order.stages.all():
        if not stage.finished:
            stage.change_status(WorkStatus.DONE, today, user)
