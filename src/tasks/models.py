"""Tasks: the syntheses of end products the lab follows."""

from datetime import date
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F, Max, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext, pgettext_lazy
from django.utils.translation import gettext_lazy as _

from orgsyndb_web.history import RecordedHistory


class Counter(models.Model):
    """A named counter that only counts up."""

    name = models.CharField(max_length=30, primary_key=True)
    value = models.PositiveBigIntegerField(default=0)

    @classmethod
    def next(cls, name: str) -> int:
        """Add one to the counter NAME and return its new value.

        A counter that does not exist yet starts at zero. The increment
        is one atomic ``UPDATE``, read back in the same transaction, so
        concurrent callers get different values and no value is given
        twice.
        """
        with transaction.atomic():
            counter = cls.objects.filter(name=name)
            if not counter.update(value=F("value") + 1):
                cls.objects.get_or_create(name=name)
                counter.update(value=F("value") + 1)
            return counter.values_list("value", flat=True).get()


class Priority(models.TextChoices):
    HIGH = "high", _("high")
    MEDIUM = "medium", _("medium")
    LOW = "low", _("low")


class State(models.TextChoices):
    PLANNED = "planned", _("Planned")
    RUNNING = "running", _("Running")
    ENDED = "ended", pgettext_lazy("state", "Ended")
    FAILED = "failed", _("Failed")
    CANCELLED = "cancelled", _("Cancelled")


OPEN_STATES = (State.PLANNED, State.RUNNING)
CLOSED_STATES = (State.ENDED, State.FAILED, State.CANCELLED)


PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}
STATE_ORDER = {State.RUNNING: 0, State.PLANNED: 1, State.ENDED: 2,
               State.FAILED: 3, State.CANCELLED: 4}


class WorkStatus(models.TextChoices):
    OPEN = "open", _("Open")
    IN_PROGRESS = "in_progress", _("In progress")
    WAITING = "waiting", _("Waiting")
    DONE = "done", _("Done")
    FAILED = "failed", _("Failed")
    SKIPPED = "skipped", _("Skipped")


FINISHED = (WorkStatus.DONE, WorkStatus.FAILED, WorkStatus.SKIPPED)


class SubtaskKind(models.TextChoices):
    ANALYTICS = "analytics", _("Analytics")
    FILLING = "filling", pgettext_lazy("subtask kind", "Filling")
    REPORT = "report", _("Report")
    QC = "qc", _("QC list")
    OTHER = "other", _("Other")


TASK_LEVEL_ONCE = (SubtaskKind.REPORT, SubtaskKind.QC)


class Work(models.Model):
    """A stage or subtask with a completion date while done."""

    status = models.CharField(_("Status"), max_length=11,
                              choices=WorkStatus.choices,
                              default=WorkStatus.OPEN)
    done_on = models.DateField(_("Done on"), null=True, blank=True)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=(Q(status=WorkStatus.DONE, done_on__isnull=False)
                           | (~Q(status=WorkStatus.DONE)
                              & Q(done_on__isnull=True))),
                name="%(app_label)s_%(class)s_done_date"),
        ]

    @property
    def finished(self) -> bool:
        """Return whether the work is done, failed or skipped."""
        return self.status in FINISHED

    def change_status(self, status: str, today: date, user: Any) -> None:
        """Record STATUS, setting its completion date to TODAY if done."""
        self.status = status
        self.done_on = today if status == WorkStatus.DONE else None
        if user is not None:
            self._history_user = user
        self.save(update_fields=["status", "done_on"])


class Task(models.Model):
    """A synthesis of a substance with its stages and follow-up work.

    A task's number, ``T-`` and at least three digits, is assigned when
    it is first saved and never given again. Its state follows from its
    dates and its cancelled and failed flags; see ``state``. A task
    that is ended and has not failed has a product batch; see
    ``product_batches`` and ``clean``. Its steps are the
    ``TaskStep`` rows of ``steps``, which ``tasks.steps`` gives it from
    its ``sequence``, an imported sequence, from the sequence's step
    ``start_step`` on, or as plain steps; ``start_step`` is 1 for a task
    without a sequence. A task that follows a sequence makes the
    sequence's target; see ``clean``.
    """

    number = models.CharField(_("No."), max_length=20, unique=True,
                              editable=False)
    substance = models.ForeignKey(
        "registry.Substance", verbose_name=_("Substance"),
        on_delete=models.PROTECT, related_name="tasks")
    priority = models.CharField(_("Priority"), max_length=6,
                                choices=Priority.choices,
                                default=Priority.MEDIUM)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("Assignee"),
        on_delete=models.PROTECT, null=True, blank=True,
        related_name="assigned_tasks")
    started = models.DateField(_("Started"), null=True, blank=True)
    ended = models.DateField(pgettext_lazy("date", "Ended"), null=True,
                             blank=True)
    sequence = models.ForeignKey(
        "collection.Sequence", verbose_name=_("Sequence"),
        on_delete=models.PROTECT, null=True, blank=True,
        related_name="tasks")
    start_step = models.PositiveIntegerField(
        _("Start at step"), default=1, validators=[MinValueValidator(1)])
    cancelled = models.BooleanField(_("Cancelled"), default=False)
    failed = models.BooleanField(_("Failed"), default=False)
    note = models.TextField(_("Note"), blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("Created by"),
        on_delete=models.PROTECT, related_name="created_tasks")
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    history = RecordedHistory()

    class Meta:
        ordering = ["id"]
        verbose_name = _("task")
        verbose_name_plural = _("tasks")

    def __str__(self) -> str:
        return f"{self.number} {self.substance.shown_name}"

    @property
    def state(self) -> str:
        """``cancelled`` when that flag is on, else ``failed`` when that
        flag is on, else ``ended`` with an end date, ``running`` with a
        start date, and ``planned`` without either."""
        if self.cancelled:
            return State.CANCELLED
        if self.failed:
            return State.FAILED
        if self.ended:
            return State.ENDED
        if self.started:
            return State.RUNNING
        return State.PLANNED

    @property
    def state_label(self) -> str:
        """The state as the active language names it."""
        return State(self.state).label

    @property
    def needs_follow_up(self) -> bool:
        """Return whether an ended task still has an open subtask."""
        return self.state == State.ENDED and bool(self.open_subtasks)

    @property
    def open_subtasks(self) -> list["Subtask"]:
        """Return unfinished subtasks whose parent subtask is unfinished."""
        subtasks = list(self.subtasks.all()) if self.pk else []
        finished = {subtask.pk for subtask in subtasks if subtask.finished}
        return [subtask for subtask in subtasks
                if not subtask.finished and subtask.parent_id not in finished]

    @property
    def subtask_counts(self) -> tuple[int, int]:
        """Return the number of finished subtasks and the total."""
        subtasks = list(self.subtasks.all()) if self.pk else []
        return sum(subtask.finished for subtask in subtasks), len(subtasks)

    def follow_up_cell(self, kind: SubtaskKind) -> str | None:
        """Return the task-level KIND's completion label, or None."""
        matches = [subtask for subtask in self.subtasks.all()
                   if not subtask.step_id and not subtask.parent_id
                   and subtask.kind == kind]
        if not matches:
            return None
        return (gettext("yes") if all(subtask.status == WorkStatus.DONE
                                      for subtask in matches)
                else gettext("no"))

    @property
    def report_label(self) -> str | None:
        """Return the report column's value, or None without a report."""
        return self.follow_up_cell(SubtaskKind.REPORT)

    @property
    def qc_label(self) -> str | None:
        """Return the QC column's value, or None without a QC subtask."""
        return self.follow_up_cell(SubtaskKind.QC)

    @property
    def step_counts(self) -> tuple[int, int]:
        """The number of the task's steps done and the number of its
        steps, read from its step rows."""
        steps = list(self.steps.all()) if self.pk else []
        return (sum(step.status == WorkStatus.DONE for step in steps),
                len(steps))

    @property
    def progress(self) -> int | None:
        """The steps done as a whole percentage of the steps, rounded
        down; None without steps."""
        done, total = self.step_counts
        return done * 100 // total if total else None

    @property
    def active(self) -> bool:
        """Whether the task is planned, running, or ended and needing
        follow-up."""
        return self.state in OPEN_STATES or self.needs_follow_up

    def batches(self) -> Any:
        """The batches the task's steps made, as a queryset."""
        from inventory.models import Batch
        return Batch.objects.filter(task_step__task=self)

    def product_batches(self) -> Any:
        """The task's batches whose substance is the task's, as a
        queryset; empty for a task that is not saved."""
        return self.batches().filter(substance_id=self.substance_id)

    @property
    def has_product_batch(self) -> bool:
        """Whether a step of the task made a batch of its substance."""
        return self.pk is not None and self.product_batches().exists()

    def clean(self) -> None:
        """Check the rules that tie the dates, the batches and the
        substance together.

        Neither date may lie after today, and an end needs a start and
        may not precede it. A failed task has no product batch. A task
        that is ended, neither cancelled nor failed, has one
        (``has_product_batch``). A saved task with a sequence whose
        substance differs from the stored one has the sequence's target
        as its substance, and a saved task one of whose steps made a
        batch keeps its substance. Raise ValidationError with the errors
        by field. The rules of the steps, among them the target of a
        sequence set or changed, are ``tasks.steps.StepChange``'s. An
        item named by a filling subtask also fixes the substance.
        """
        errors: dict[str, str] = {}
        today = timezone.localdate()
        if self.started and self.started > today:
            errors["started"] = _("The start may not lie in the future.")
        if self.ended:
            if self.ended > today:
                errors["ended"] = _("The end may not lie in the future.")
            elif not self.started:
                errors["ended"] = _("An end needs a start.")
            elif self.ended < self.started:
                errors["ended"] = _("The end may not precede the start.")
        if self.substance_id is not None:
            if self.failed and self.has_product_batch:
                errors["failed"] = _(
                    "A task with a product batch has not failed.")
            elif self.state == State.ENDED and "ended" not in errors \
                    and not self.has_product_batch:
                errors["ended"] = _(
                    "Record a batch of the product from a step before "
                    "ending the task.")
        if self.pk is not None and self.substance_id is not None:
            stored = Task.objects.filter(pk=self.pk).values_list(
                "substance_id", flat=True).first()
            if stored is not None and stored != self.substance_id:
                if (self.sequence_id is not None
                        and self.sequence.target_id != self.substance_id):
                    errors["substance"] = _(
                        "A task of the sequence %(key)s makes its target, "
                        "%(name)s.") % {
                            "key": self.sequence.key,
                            "name": self.sequence.target.shown_name}
                elif self.batches().exists():
                    errors["substance"] = _(
                        "The substance cannot change once a step has made a "
                        "batch.")
                elif self.subtasks.filter(
                        kind=SubtaskKind.FILLING, item__isnull=False).exists():
                    errors["substance"] = _(
                        "The substance cannot change while a filling subtask "
                        "names an item.")
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the task, giving a new task the next number.

        The number comes from the ``task`` counter, incremented in the
        transaction that inserts the task.
        """
        with transaction.atomic():
            if self._state.adding and not self.number:
                self.number = f"T-{Counter.next('task'):03d}"
            super().save(*args, **kwargs)

    def sort_key(self, priority: str, slack: float | None
                 ) -> tuple[Any, ...]:
        """The task's place in the list, given the PRIORITY it is listed
        with and its SLACK in days or None: by priority, high first, then
        by slack, smallest first and tasks without one last, then by
        state, running, planned, ended, cancelled, then by start date,
        earliest first and tasks without one last, then by number."""
        return (PRIORITY_ORDER.get(priority, len(PRIORITY_ORDER)),
                slack is None, slack or 0, STATE_ORDER[self.state],
                self.started is None, self.started or date.min,
                self.serial)

    @property
    def serial(self) -> int:
        """The counter value of the task's number; 0 before the number is
        assigned."""
        digits = self.number.removeprefix("T-")
        return int(digits) if digits.isdigit() else 0


class TaskStep(Work):
    """A step of a task, at its ``position`` from 1.

    ``entry`` is the scope entry the step carries out, or None for a
    step without a scope entry.
    ``done_on`` is the day it was done, or None while it is not; and
    ``journal_entry`` is the lab notebook entry it is written down in,
    or None.
    """

    task = models.ForeignKey(Task, verbose_name=_("task"),
                             on_delete=models.CASCADE, related_name="steps")
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])
    entry = models.ForeignKey(
        "collection.ScopeEntry", verbose_name=_("scope entry"),
        on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    journal_entry = models.ForeignKey(
        "journal.Entry", verbose_name=_("Lab notebook"), null=True,
        blank=True, on_delete=models.PROTECT, related_name="task_steps")

    history = RecordedHistory()

    class Meta:
        ordering = ["task", "position"]
        verbose_name = _("task step")
        verbose_name_plural = _("task steps")
        constraints = Work.Meta.constraints + [
            models.UniqueConstraint(fields=["task", "position"],
                                    name="tasks_taskstep_once"),
            models.CheckConstraint(condition=models.Q(position__gte=1),
                                   name="tasks_taskstep_position"),
        ]

    def __str__(self) -> str:
        return f"{self.task.number} {self.position}"

    @property
    def label(self) -> str:
        """The step in the active language as ``Step <n>``, its position,
        followed for a step with an entry by its procedure's ID."""
        shown = gettext("Step %(position)s") % {"position": self.position}
        if self.entry_id is None:
            return shown
        return f"{shown} · {self.entry.procedure.key}"

    def products(self) -> list[Any]:
        """Return the substances the step makes: its entry's products in
        their order, or, for a step without an entry, its task's
        substance."""
        if self.entry_id is None:
            return [self.task.substance]
        return [row.substance for row in self.entry.substances.filter(
            role="product").select_related("substance").order_by(
                "position")]

    def substrates(self) -> list[Any] | None:
        """Return the substances the step takes: its entry's substrates
        in their order, or None for a step without an entry, which may
        take any."""
        if self.entry_id is None:
            return None
        return [row.substance for row in self.entry.substances.filter(
            role="substrate").select_related("substance").order_by(
                "position")]


def next_position(siblings: models.QuerySet[Any]) -> int:
    """Return the position after the last of SIBLINGS."""
    return (siblings.aggregate(last=Max("position"))["last"] or 0) + 1


class Subtask(Work):
    """Work belonging to a task, one of its stages or a root subtask."""

    task = models.ForeignKey(Task, on_delete=models.CASCADE,
                             related_name="subtasks")
    step = models.ForeignKey(TaskStep, on_delete=models.CASCADE,
                             related_name="subtasks", null=True, blank=True)
    parent = models.ForeignKey("self", on_delete=models.CASCADE,
                               related_name="children", null=True, blank=True)
    kind = models.CharField(_("Subtask kind"), max_length=9,
                            choices=SubtaskKind.choices)
    title = models.CharField(_("Title"), max_length=200, blank=True)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        verbose_name=_("Assignee"), null=True, blank=True,
        related_name="assigned_subtasks")
    note = models.TextField(_("Note"), blank=True)
    position = models.PositiveIntegerField(_("Position"), default=0,
                                           editable=False)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.PROTECT, verbose_name=_("Batch"),
        related_name="+", null=True, blank=True)
    reference = models.CharField(_("Reference"), max_length=255, blank=True)
    item = models.ForeignKey(
        "inventory.Item", on_delete=models.PROTECT,
        verbose_name=_("Target item"), related_name="+", null=True,
        blank=True)
    count = models.PositiveIntegerField(
        _("Number of containers"), validators=[MinValueValidator(1)],
        null=True, blank=True)

    history = RecordedHistory()

    class Meta:
        ordering = ["position", "id"]
        verbose_name = _("subtask")
        verbose_name_plural = _("subtasks")
        constraints = Work.Meta.constraints + [
            models.CheckConstraint(
                condition=Q(step__isnull=True) | Q(parent__isnull=True),
                name="tasks_subtask_one_parent"),
            models.UniqueConstraint(
                fields=["task", "kind"],
                condition=Q(step__isnull=True, parent__isnull=True,
                            kind__in=TASK_LEVEL_ONCE),
                name="tasks_subtask_one_task_kind"),
        ]

    def __str__(self) -> str:
        return self.label

    @property
    def label(self) -> str:
        """Return the title or the kind's label in the active language."""
        return self.title or self.get_kind_display()

    @property
    def at_task_level(self) -> bool:
        """Return whether the subtask belongs directly to the task."""
        return self.step_id is None and self.parent_id is None

    @property
    def allowed_kinds(self) -> list[tuple[str, str]]:
        """Return the kind choices for this subtask's parent."""
        return [(kind, label) for kind, label in SubtaskKind.choices
                if (kind != SubtaskKind.QC or self.at_task_level)
                and (kind != SubtaskKind.FILLING or self.step_id is not None)]

    def clean(self) -> None:
        """Validate placement and the fields allowed for the subtask's kind."""
        from inventory.models import Batch, Item

        errors = {}
        if self.step_id and not TaskStep.objects.filter(
                pk=self.step_id, task_id=self.task_id).exists():
            errors["step"] = _("Choose a stage of this task.")
        if self.parent_id and not Subtask.objects.filter(
                pk=self.parent_id, task_id=self.task_id, step=None,
                parent=None).exclude(pk=self.pk).exists():
            errors["parent"] = _("Choose a task-level subtask of this task.")
        if self.kind not in dict(self.allowed_kinds):
            errors["kind"] = _("This kind cannot be used under this parent.")
        if self.kind == SubtaskKind.OTHER and not self.title.strip():
            errors["title"] = _("Enter a title.")
        if self.at_task_level and self.kind in TASK_LEVEL_ONCE:
            if self.task_id and Subtask.objects.filter(
                    task_id=self.task_id, kind=self.kind, step=None,
                    parent=None).exclude(pk=self.pk).exists():
                errors["kind"] = _(
                    "The task already has a subtask of this kind.")
        if self.batch_id and (
                self.kind != SubtaskKind.ANALYTICS
                or not Batch.objects.filter(
                    pk=self.batch_id, task_step__task_id=self.task_id,
                    task_step__isnull=False).exists()):
            errors["batch"] = _("Choose a batch of this task for analytics.")
        if self.reference and self.kind not in (
                SubtaskKind.ANALYTICS, SubtaskKind.REPORT):
            errors["reference"] = _(
                "Only analytics and reports use a reference.")
        if self.item_id and (self.kind != SubtaskKind.FILLING
                             or not Item.objects.filter(
                                 pk=self.item_id,
                                 article__substance__tasks__pk=self.task_id,
                             ).exists()):
            errors["item"] = _("Choose an item of the task's substance.")
        if self.count is not None and self.kind != SubtaskKind.FILLING:
            errors["count"] = _("Only filling uses a container count.")
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the subtask, appending it if no position was assigned."""
        with transaction.atomic():
            if self._state.adding and not self.position:
                Task.objects.select_for_update().get(pk=self.task_id)
                self.position = next_position(Subtask.objects.filter(
                    task_id=self.task_id, step_id=self.step_id,
                    parent_id=self.parent_id))
            super().save(*args, **kwargs)

    @property
    def filled(self) -> int | None:
        """Return the filled containers, or None without a filling target."""
        if (self.kind != SubtaskKind.FILLING or self.item_id is None
                or self.count is None or self.created_at is None):
            return None
        from inventory.models import Movement
        return Movement.objects.filter(
            kind=Movement.Kind.FILLING, item_id=self.item_id,
            batch__task_step_id=self.step_id, reversal__isnull=True,
            booked_at__date__gte=timezone.localdate(self.created_at),
        ).aggregate(total=Sum("count"))["total"] or 0


class ChecklistItem(models.Model):
    """An ordered check on a stage or subtask, with its tick and account."""

    step = models.ForeignKey(TaskStep, on_delete=models.CASCADE, null=True,
                             blank=True, related_name="checklist")
    subtask = models.ForeignKey(Subtask, on_delete=models.CASCADE, null=True,
                                blank=True, related_name="checklist")
    text = models.CharField(_("Checklist item"), max_length=255)
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])
    done_on = models.DateField(_("Done on"), null=True, blank=True)
    done_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, verbose_name=_("Done by"), related_name="+")

    history = RecordedHistory()

    class Meta:
        ordering = ["position", "id"]
        verbose_name = _("checklist item")
        verbose_name_plural = _("checklist items")
        constraints = [
            models.CheckConstraint(
                condition=(Q(step__isnull=False, subtask__isnull=True)
                           | Q(step__isnull=True, subtask__isnull=False)),
                name="tasks_checklistitem_one_parent"),
            models.CheckConstraint(
                condition=Q(done_on__isnull=True, done_by__isnull=True)
                | Q(done_on__isnull=False, done_by__isnull=False),
                name="tasks_checklistitem_tick_account"),
        ]

    def __str__(self) -> str:
        return self.text

    @transaction.atomic
    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the check and its historical record atomically."""
        super().save(*args, **kwargs)

    def toggle(self, today: date, user: Any) -> None:
        """Tick on TODAY as USER, or clear the existing tick."""
        ticked = self.done_on is not None
        self.done_on = None if ticked else today
        self.done_by = None if ticked else user
        self._history_user = user
        self.save(update_fields=["done_on", "done_by"])
