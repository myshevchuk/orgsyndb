"""Changes to the ordered stages of an order."""

from datetime import date
from typing import Any

from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils.translation import gettext as _

from collection.models import ScopeEntry, Sequence, intermediates
from planning.plan import stocked_intermediates
from registry.models import Substance
from tasks.models import (OPEN_STATES, ChecklistItem, Order, Stage, State,
                          Task, TaskKind, WorkStatus, next_position)

EMPTY_RUN = Q(kind=TaskKind.RUN, status=WorkStatus.OPEN, title="", note="",
              assignee__isnull=True, journal_entry__isnull=True,
              batches__isnull=True, withdrawals__isnull=True,
              children__isnull=True, checklist__isnull=True)


def _runs(stages: list[Stage]) -> QuerySet[Task]:
    """Return a queryset of the runs under STAGES."""
    return Task.objects.filter(stage__in=stages, kind=TaskKind.RUN)


class StageChange:
    """Plan the stages of a new sequence order or a changed start step."""

    def __init__(self, order: Order, sequence: Sequence | None,
                 *, start: int = 1, substance: Substance | None = None
                 ) -> None:
        self.order = order
        self.sequence = sequence
        self.start = start if sequence is not None else 1
        self.substance = substance
        self.stored: list[Stage] = []
        self.field = "start_step" if order.pk else "sequence"
        stored_order = (
            Order.objects.only("start_step", "started", "ended", "cancelled",
                               "failed").get(pk=order.pk)
            if sequence is not None and order.pk is not None else None)
        self.planned = (stored_order is None
                        or stored_order.state == State.PLANNED)
        self.replaces = sequence is not None and (
            stored_order is None or self.start != stored_order.start_step)
        if self.replaces and stored_order is not None and self.planned:
            self.stored = list(order.stages.order_by("position"))

    def _plan_errors(self, sequence: Sequence) -> dict[str, str]:
        """Return field errors for a sequence or its proposed start."""
        if sequence.unusable_reason:
            return {self.field: _(
                "The sequence %(key)s is not usable.") % {
                    "key": sequence.key}}
        if self.substance is not None \
                and sequence.target_id != self.substance.pk:
            return {self.field: _(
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
        if not self.replaces:
            return {}
        if not self.planned:
            return {"start_step": _(
                "The start step can only change while the order is planned.")}
        if any(stage.status == WorkStatus.DONE for stage in self.stored):
            return {"start_step": _(
                "The start step cannot be changed while a stage is done.")}
        runs = _runs(self.stored)
        if runs.filter(Q(batches__isnull=False)
                       | Q(withdrawals__isnull=False)).exists():
            return {"start_step": _(
                "The start step cannot be changed while a run of a stage "
                "has made a batch or taken a withdrawal.")}
        if runs.filter(journal_entry__isnull=False).exists():
            return {"start_step": _(
                "The start step cannot be changed while a run of a stage "
                "names a lab notebook entry.")}
        errors = self._plan_errors(self.sequence)
        if errors or not self.stored:
            return errors
        tasks = Task.objects.filter(
            Q(stage__in=self.stored) | Q(parent__stage__in=self.stored))
        if (any(stage.status != WorkStatus.OPEN for stage in self.stored)
                or tasks.exclude(status=WorkStatus.OPEN).exists()
                or ChecklistItem.objects.filter(
                    Q(stage__in=self.stored) | Q(task__in=tasks),
                    done_on__isnull=False).exists()):
            return {"start_step": _(
                "Stages with work already recorded cannot be replanned.")}
        return {}

    def apply(self, user: Any = None) -> None:
        """Save the validated plan and keep work with its stage position.

        Append work from removed stages to the final stage in the plan.
        The caller holds the order lock and transaction through the save.
        """
        if not self.replaces:
            return
        held = {stage.position: stage for stage in self.stored}
        entries = self.sequence.steps.filter(position__gte=self.start)
        last = None
        for position, entry_id in enumerate(entries.order_by("position")
                                           .values_list("entry", flat=True),
                                           start=1):
            stage = held.pop(position, None)
            if stage is None:
                stage = _add_stage(self.order, position, user,
                                   entry_id=entry_id)
            elif stage.entry_id != entry_id:
                stage.entry_id = entry_id
                stage._history_user = user
                stage.save(update_fields=["entry"])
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


def _add_stage(order: Order, position: int, user: Any,
               *, entry_id: int | None, name: str = "") -> Stage:
    """Create a stage at POSITION and its empty run, credited to USER."""
    stage = Stage(order=order, position=position, entry_id=entry_id,
                  name=name)
    stage._history_user = user
    stage.save()
    run = Task(order=order, stage=stage, kind=TaskKind.RUN)
    run._history_user = user
    run.save()
    return stage


def append_stage(order: Order, user: Any, *, entry: ScopeEntry | None = None,
                 name: str = "") -> Stage:
    """Append a stage with an empty run to a locked order.

    ENTRY, when supplied, is a validated scope entry and takes precedence
    over NAME. USER is recorded in the stage and run history.
    """
    return _add_stage(order, next_position(order.stages.all()), user,
                      entry_id=entry.pk if entry else None,
                      name="" if entry else name)


def can_compose(order: Order) -> bool:
    """Return whether ORDER is planned or running and has no sequence."""
    return order.sequence_id is None and order.state in OPEN_STATES


def composition_actions(order: Order, stages: list[Stage]
                        ) -> dict[int, list[str]]:
    """Return move and removal controls for ORDER's untouched suffix.

    STAGES lists all stages by position. Any stage with recorded work
    locks itself and the stages before it.
    """
    if not stages or not can_compose(order):
        return {}
    touched = set(order.stages.filter(
        ~Q(status=WorkStatus.OPEN)
        | Exists(Stage.history.model.objects.filter(id=OuterRef("pk"))
                 .exclude(status=WorkStatus.OPEN))
        | Exists(Task.objects.filter(stage_id=OuterRef("pk"))
                 .exclude(EMPTY_RUN))
        | Exists(ChecklistItem.objects.filter(stage_id=OuterRef("pk")))
    ).order_by().values_list("pk", flat=True))
    actions = {}
    for index in range(len(stages) - 1, -1, -1):
        stage = stages[index]
        if stage.pk in touched:
            break
        allowed = []
        if index and stages[index - 1].pk not in touched:
            allowed.append("up")
        if index < len(stages) - 1:
            allowed.append("down")
        actions[stage.pk] = [*allowed, "remove"]
    return actions


def change_stage_order(order: Order, stages: list[Stage], stage: Stage,
                       action: str, user: Any) -> None:
    """Move or remove STAGE and record every changed position.

    The caller holds ORDER's row lock in a transaction. STAGES contains
    all its stages by position. Raise ValidationError if ACTION is
    unavailable or would leave a running order without stages.
    """
    if action not in composition_actions(order, stages).get(stage.pk, []):
        raise ValidationError(_("This action is unavailable for this work."))
    index = stages.index(stage)
    stage._history_user = user
    if action == "remove":
        if order.state == State.RUNNING and len(stages) == 1:
            raise ValidationError(
                _("A running order needs at least one stage."))
        stage.delete()
        for later in stages[index + 1:]:
            later.position -= 1
            later._history_user = user
            later.save(update_fields=["position"])
    else:
        other = stages[index + (-1 if action == "up" else 1)]
        # Free the position without writing it to the stage's history.
        order.stages.filter(pk=stage.pk).update(
            position=stages[-1].position + 1)
        stage.position, other.position = other.position, stage.position
        other._history_user = user
        other.save(update_fields=["position"])
        stage.save(update_fields=["position"])


def current_stage(stages: list[Stage]) -> Stage | None:
    """Return the first unfinished stage in the ordered STAGES, if any."""
    return next((stage for stage in stages if not stage.finished), None)


def finish_stages(order: Order, ended: date, user: Any) -> None:
    """Mark each unfinished stage of the locked ORDER done on ENDED."""
    for stage in order.stages.all():
        if not stage.finished:
            stage.change_status(WorkStatus.DONE, ended, user)
