"""The forms that create and change tasks."""

import copy
import json
from typing import Any

from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from accounts.forms import AssigneeField
from collection.models import (EntrySubstance, Role, Sequence,
                               usable_sequences)
from inventory.bookings import close_flasks
from inventory.models import Source
from planning.plan import (Start, stocked_intermediates,
                           stocked_substance_ids)
from registry.forms import SubstanceField
from registry.models import Substance
from tasks.models import CLOSED_STATES, Task
from tasks.steps import StepChange
from vocabulary.forms import searchable

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
NUMERIC = forms.NumberInput(attrs={"inputmode": "numeric"})
ROUTE_SEQUENCE = "sequence"
ROUTE_STEPS = "steps"
ROUTE_CHOICES = (
    (ROUTE_SEQUENCE, _("With a route")),
    (ROUTE_STEPS, _("Without a route")),
)
ROUTE_FIELDS = {
    ROUTE_SEQUENCE: ("sequence", "start_step"),
    ROUTE_STEPS: ("steps_total",),
}
STOCK_NOTE_TEMPLATE = _("Start at step {step}: {name} in stock")


def lab_made_substance_ids() -> set[str]:
    """Return IDs as text for in-house substances for the default task choices.

    A substance qualifies through an article, a product of a non-withdrawn
    entry of a non-withdrawn procedure, or a made batch.
    """
    products = EntrySubstance.objects.filter(
        role=Role.PRODUCT, entry__withdrawn=False,
        entry__procedure__withdrawn=False).values("substance_id")
    return {str(pk) for pk in Substance.objects.filter(
        Q(article__isnull=False)
        | Q(pk__in=products) | Q(batches__source=Source.MADE)
    ).order_by().values_list("pk", flat=True).distinct()}


class SequenceSelect(forms.Select):
    """A sequence drop-down whose options carry target and stock data.

    Each option carries ``data-substance`` (its target substance ID) and,
    when ``starts`` is populated, ``data-start-step``, optional
    ``data-intermediate`` and optional ``data-stocked-steps`` JSON.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.starts: dict[str, Start] = {}
        self.stocked_steps: dict[str, dict[str, str]] = {}

    def create_option(self, name: str, value: Any, label: Any,
                      selected: bool, index: int, subindex: int | None = None,
                      attrs: dict[str, Any] | None = None
                      ) -> dict[str, Any]:
        """Return the option dict with target and stock-start attributes."""
        option = super().create_option(name, value, label, selected, index,
                                       subindex, attrs)
        instance = getattr(value, "instance", None)
        if instance is not None:
            option["attrs"]["data-substance"] = str(instance.target_id)
            if instance.key in self.starts:
                start = self.starts[instance.key]
                option["attrs"]["data-start-step"] = str(start.step)
                if start.intermediate is not None:
                    option["attrs"]["data-intermediate"] = (
                        start.intermediate.shown_name)
            stocked = self.stocked_steps.get(instance.key)
            if stocked:
                option["attrs"]["data-stocked-steps"] = json.dumps(
                    stocked, ensure_ascii=False)
        return option


class SequenceField(forms.ModelChoiceField):
    """A choice of a sequence by its key, each shown as its ID and its
    title, marked as a searchable choice."""

    widget = SequenceSelect

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: Any) -> str:
        return f"{obj.key} – {obj.title}"


class TaskBaseForm(forms.ModelForm):
    """Shared fields, validation and save logic of the task forms.

    The substance is named by its ID. When lab-made substances exist,
    the picker starts with them and offers a toggle to show all choices.
    The sequence is one of the collection's usable sequences or the one
    the task already has. ``start_step`` is the sequence's step the task
    starts at, 1 when left empty, and is stored as 1 without a sequence.
    ``steps_total`` sets the number of plain steps of a task without a
    sequence. The rules of the steps are those of
    ``tasks.steps.StepChange``, whose errors the form shows at their
    fields.

    USER is the account that makes the save and books any flask rests.
    """

    substance = SubstanceField()
    assignee = AssigneeField(
        queryset=get_user_model().objects.order_by("initials"),
        required=False, label=_("Assignee"), empty_label="–")
    sequence = SequenceField(
        queryset=Sequence.objects.none(), to_field_name="key",
        required=False, label=_("Sequence"), empty_label="–",
        help_text=_("A synthesis sequence of the collection; its steps "
                    "become the task's steps."))
    start_step = forms.IntegerField(
        label=_("Start at step"), required=False, min_value=1,
        widget=NUMERIC,
        help_text=_("The step of the sequence the task starts at; the "
                    "steps before it are taken from stock."))
    steps_total = forms.IntegerField(
        label=_("Steps total"), required=False, min_value=1,
        widget=NUMERIC,
        help_text=_("The number of steps of a task without a sequence."))

    class Meta:
        model = Task
        fields = ["substance", "priority", "assignee", "started", "ended",
                  "sequence", "start_step", "steps_total", "report",
                  "qc_list", "note"]
        widgets = {
            "started": DATE,
            "ended": DATE,
            "note": forms.Textarea(attrs={"rows": 4}),
        }
        help_texts = {
            "priority": _("Applies while no forecast computes the "
                          "priority."),
        }

    def __init__(self, *args: Any, user: Any = None,
                 usable: list[Sequence] | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._prepare_bound_data()
        self.user = user
        task = self.instance
        self._was_open = (task.pk is not None
                          and task.state not in CLOSED_STATES)
        lab_made = lab_made_substance_ids()
        if lab_made:
            self._set_up_substance_filter(lab_made)
        self._usable = list(usable_sequences()) if usable is None else usable
        usable_pks = [sequence.pk for sequence in self._usable]
        # Any sequence is accepted, so that an unusable one is refused
        # with its reason; only the usable ones and the task's own are
        # offered.
        field = self.fields["sequence"]
        field.queryset = Sequence.objects.order_by("key")
        shown = copy.copy(field)
        shown.queryset = Sequence.objects.filter(
            Q(pk__in=usable_pks) | Q(pk=task.sequence_id)
        ).select_related("target").order_by("key")
        field.widget.choices = shown.choices
        if task.sequence_id is not None:
            self.initial["sequence"] = task.sequence.key
        if task.pk:
            done, total = task.step_counts
            self.initial.setdefault("steps_total", total or None)
            if "steps_done" in self.fields:
                self.initial.setdefault("steps_done", done)
        self.steps: StepChange | None = None

    def _prepare_bound_data(self) -> None:
        """Adjust bound POST data before field cleaning, if needed."""

    def _set_up_substance_filter(self, lab_made: set[str]) -> None:
        """Mark LAB_MADE choices and show all for a commercial selection."""
        self.has_substance_filter = True
        self.fields["substance"] = SubstanceField(lab_made_ids=lab_made)
        self.fields["show_all"] = forms.BooleanField(
            label=_("Show all substances"), required=False,
            widget=forms.CheckboxInput(
                attrs={"data-substance-filter-target": "toggle"}))
        self.order_fields(["substance", "show_all"])
        substance = self["substance"].value()
        if substance and substance not in lab_made:
            if self.is_bound:
                self.data = self.data.copy()
                self.data[self.add_prefix("show_all")] = "on"
            else:
                self.initial["show_all"] = True

    def clean(self) -> dict[str, Any]:
        """Check the change of the steps the form makes, adding its
        errors at their fields; a start step left empty or given without
        a sequence becomes 1."""
        cleaned = super().clean()
        if any(name in self.errors for name in (
                "sequence", "start_step", "steps_total", "steps_done")):
            return cleaned
        if cleaned.get("sequence") is None \
                or cleaned.get("start_step") is None:
            cleaned["start_step"] = 1
        self.steps = StepChange(self.instance, cleaned.get("sequence"),
                                cleaned.get("steps_total"),
                                cleaned.get("steps_done") or 0,
                                start=cleaned["start_step"],
                                substance=cleaned.get("substance"))
        for field, error in self.steps.errors().items():
            self.add_error(field, error)
        return cleaned

    def save(self, commit: bool = True) -> Task:
        """Save the task and, when COMMIT, give it its steps, both in one
        transaction; the steps done the form marks newly take today.

        For an existing task the caller holds its row lock from validation
        through save. A closure books the flask rests or raises
        FlaskRestRefused without saving."""
        if not commit:
            return super().save(commit=False)
        with transaction.atomic():
            if self._was_open and self.instance.state in CLOSED_STATES:
                close_flasks(
                    self.user, self.instance, self.instance.state,
                    self.data.get(self.add_prefix("confirm_flasks")))
            task = super().save()
            self.steps.apply(timezone.localdate())
        return task


class TaskForm(TaskBaseForm):
    """The context-aware new-task form with route mode selection.

    Chooses via ``route`` between ``sequence`` (sequence and start step;
    ``steps_total`` ignored) and ``steps`` (``steps_total``; sequence
    and start step ignored). In ``sequence`` mode an empty substance
    takes the chosen sequence's target, and a missing sequence is an
    error. Sequence options carry target and start-from-stock data
    attributes for client-side narrowing and stock notes.
    """

    mode_field = "route"
    mode_branches = (
        (ROUTE_SEQUENCE, ("sequence", "start_step")),
        (ROUTE_STEPS, ("steps_total",)),
    )
    sections = (
        (_("Organisation"), ("priority", "assignee", "started", "note")),
    )
    rows = (
        ("sequence", "start_step"),
        ("priority", "assignee", "started"),
    )
    branch_note_template = "tasks/stock_note.html"

    route = forms.ChoiceField(
        label=_("Synthesis planning"), choices=ROUTE_CHOICES,
        initial=ROUTE_SEQUENCE, widget=forms.RadioSelect)

    class Meta(TaskBaseForm.Meta):
        fields = ["substance", "route", "sequence", "start_step",
                  "steps_total", "priority", "assignee", "started", "note"]
        widgets = {
            "started": DATE,
            "note": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args: Any,
                 starts: dict[str, Start] | None = None,
                 stocked_steps: dict[str, dict[int, Any]] | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["substance"].subdialog_url = "/registry/substances/new/"
        self.fields["substance"].subdialog_label = _("New substance")
        self.fields["priority"].width_hint = "priority"
        for name in ("sequence", "start_step", "steps_total"):
            self.fields[name].help_text = ""

        if stocked_steps is None:
            stocked = stocked_substance_ids()
            stocked_steps = {
                seq.key: stocked_intermediates(seq, stocked=stocked)
                for seq in self._usable
            }
        if starts is None:
            starts = {
                seq.key: (
                    Start(seq, max(by_step), by_step[max(by_step)])
                    if (by_step := stocked_steps[seq.key])
                    else Start(seq, 1, None)
                )
                for seq in self._usable
            }
        widget = self.fields["sequence"].widget
        widget.starts = starts
        widget.stocked_steps = {
            key: {str(step): sub.shown_name for step, sub in by_step.items()}
            for key, by_step in stocked_steps.items() if by_step
        }
        self.stock_note_template = str(STOCK_NOTE_TEMPLATE)
        self.stock_note = self._stock_note(stocked_steps)

    def _prepare_bound_data(self) -> None:
        """Drop inactive route fields and fill an empty substance from
        the chosen sequence's target in sequence mode."""
        if not self.is_bound:
            return
        active = self.data.get(self.add_prefix("route"))
        if active not in ROUTE_FIELDS:
            return
        self.data = self.data.copy()
        for choice, names in ROUTE_FIELDS.items():
            if choice != active:
                for name in names:
                    self.data.pop(self.add_prefix(name), None)
        if active == ROUTE_SEQUENCE and not (
                self.data.get(self.add_prefix("substance")) or "").strip():
            seq_key = (
                self.data.get(self.add_prefix("sequence")) or "").strip()
            if seq_key:
                target_id = Sequence.objects.filter(
                    key=seq_key).values_list("target_id", flat=True).first()
                if target_id is not None:
                    self.data[self.add_prefix("substance")] = str(target_id)

    def _stock_note(self, stocked_steps: dict[str, dict[int, Any]]) -> str:
        """Return the stock note for the shown sequence and start step."""
        seq_key = self["sequence"].value() or ""
        raw_step = self["start_step"].value()
        try:
            step_num = int(raw_step) if raw_step not in (None, "") else 1
        except (TypeError, ValueError):
            return ""
        if step_num <= 1:
            return ""
        intermediate = stocked_steps.get(seq_key, {}).get(step_num)
        if intermediate is None:
            return ""
        return self.stock_note_template.format(
            step=step_num, name=intermediate.shown_name)

    def clean(self) -> dict[str, Any]:
        """Require a sequence in sequence mode and validate the steps."""
        cleaned = super().clean()
        if (cleaned.get("route") == ROUTE_SEQUENCE
                and not cleaned.get("sequence")
                and "sequence" not in self.errors):
            self.add_error("sequence", _("Choose a sequence."))
        return cleaned


class TaskEditForm(TaskBaseForm):
    """The fields of an existing task, among them its end date, steps
    done, report, QC list, cancelled and failed flags."""

    steps_done = forms.IntegerField(label=_("Steps done"), required=False,
                                    min_value=0, widget=NUMERIC)

    class Meta(TaskBaseForm.Meta):
        fields = ["substance", "priority", "assignee", "started", "ended",
                  "sequence", "start_step", "steps_total", "steps_done",
                  "report", "qc_list", "cancelled", "failed", "note"]
