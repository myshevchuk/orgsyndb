"""The forms that create and change orders."""

import copy
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
from functools import cached_property
from typing import Any
from urllib.parse import urlencode

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import transaction
from django.db.models import Q, prefetch_related_objects
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format, number_format
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext, pgettext_lazy

from accounts.forms import AssigneeField
from collection.models import (EntrySubstance, Procedure, Role, Sequence,
                               intermediates, usable_sequences)
from inventory.figures import vessels_by_substance
from inventory.models import Article, Source, StockCategory, Vessel
from inventory.summaries import amounts_by_unit
from orgsyndb_web.dialogs import fix_choice
from orgsyndb_web.forms import PostedData
from planning.plan import Plan
from registry.forms import SubstanceField
from registry.models import Substance, substance_id
from tasks.models import Order, Priority, State, Task, TaskKind
from tasks.stages import StageChange, finish_stages
from tasks.task_kinds import (ANALYTICS_CHECKS, DEFAULT_TASKS,
                              STAGE_DEFAULT_TASKS, add_analytics_checks)
from vocabulary.forms import searchable

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
NUMERIC = forms.NumberInput(attrs={"inputmode": "numeric"})
ROUTE_SEQUENCE = "sequence"
ROUTE_STEPS = "steps"
ROUTE_CHOICES = (
    (ROUTE_SEQUENCE, _("With a route")),
    (ROUTE_STEPS, _("Without a route")),
)
START_RADIOS = "tasks/start_radios.html"


class OrderEndForm(forms.Form):
    """Validate an end date for an order without changing its state."""

    ended = forms.DateField(label=pgettext_lazy("date", "Ended"), widget=DATE)

    def __init__(self, order: Order, data: Any = None) -> None:
        today = timezone.localdate()
        super().__init__(data, initial={"ended": today})
        self.order = order
        attrs = self.fields["ended"].widget.attrs
        attrs["max"] = today.isoformat()
        earliest = order.earliest_end()
        if earliest is not None:
            attrs["min"] = earliest.isoformat()

    def clean_ended(self) -> date:
        """Return the posted end date or raise its validation error."""
        ended = self.cleaned_data["ended"]
        error = self.order.end_date_error(ended)
        if error is not None:
            raise error
        return ended


@dataclass(frozen=True)
class IntermediateStock:
    """The stock link, amounts by unit and batch count for an intermediate."""

    url: str
    amounts: str
    batches: str


@dataclass(frozen=True)
class StartOption:
    """A sequence step and the stock status of its preceding intermediate."""

    number: int
    procedure: Procedure | None
    intermediate: Substance | None
    stock: IntermediateStock | None
    retained: bool = False

    @property
    def feasible(self) -> bool:
        """Return whether this step qualifies as a new start."""
        return self.number == 1 or self.stock is not None

    @property
    def choosable(self) -> bool:
        """Return whether this step can be chosen or kept."""
        return self.feasible or self.retained


def _intermediate_stock(substance: Substance, vessels: list[Vessel]
                        ) -> IntermediateStock:
    """Describe the open VESSELS of SUBSTANCE for a start-step choice."""
    if any(vessel.category == StockCategory.INTERMEDIATES
           for vessel in vessels):
        query = urlencode({"q": substance.shown_name,
                           "selected": substance.pk})
        url = f"{reverse('intermediate_list')}?{query}"
    else:
        url = reverse("substance", args=[substance.pk])
    amounts = " + ".join(f"{number_format(amount)} {unit}"
                         for amount, unit in amounts_by_unit(vessels))
    count = len({vessel.batch_id for vessel in vessels})
    batches = ngettext("%(count)s batch", "%(count)s batches", count)
    return IntermediateStock(url, amounts, batches % {"count": count})


def _start_options(sequences: list[Sequence]) -> dict[str, list[StartOption]]:
    """Return each sequence's steps and their intermediate stock status."""
    entries = {seq.key: [step.entry for step in seq.steps.all()]
               for seq in sequences}
    preceding = {key: [None, *intermediates(steps)]
                 for key, steps in entries.items()}
    substances = {sub.pk: sub for route in preceding.values()
                  for sub in route if sub is not None}
    vessels = Vessel.objects.open().filter(
        batch__substance_id__in=substances
    ).select_related("batch__substance__article")
    stock = {pk: _intermediate_stock(substances[pk], group)
             for pk, group in vessels_by_substance(vessels).items()}
    prefetch_related_objects(
        [entry.procedure for steps in entries.values() for entry in steps],
        "revisions")
    return {
        key: [StartOption(number, entry.procedure, sub,
                          stock.get(sub.pk) if sub is not None else None)
              for number, (entry, sub) in enumerate(
                  zip(steps, preceding[key]), start=1)]
        for key, steps in entries.items()
    }


def _stock_start(steps: list[StartOption]) -> int | None:
    """Return the last feasible start in STEPS, or None without steps."""
    return max((step.number for step in steps if step.feasible), default=None)


def lab_made_substance_ids() -> set[str]:
    """Return IDs of lab-made substances as strings.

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
    """A sequence drop-down whose options carry the target's ID."""

    def create_option(self, name: str, value: Any, label: Any,
                      selected: bool, index: int, subindex: int | None = None,
                      attrs: dict[str, Any] | None = None
                      ) -> dict[str, Any]:
        """Return the option dict with its target's ID in data-substance."""
        option = super().create_option(name, value, label, selected, index,
                                       subindex, attrs)
        instance = getattr(value, "instance", None)
        if instance is not None:
            option["attrs"]["data-substance"] = str(instance.target_id)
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


class OrderBaseForm(PostedData, forms.ModelForm):
    """Shared fields, validation and save logic of the order forms.

    The substance is named by its ID. When lab-made substances exist,
    the picker starts with them and offers a toggle to show all choices.
    ``start_step`` is the sequence's step the order starts at, or 1 for
    an order without a sequence.
    The rules of the stages are those of
    ``tasks.stages.StageChange``, whose errors the form shows at their
    fields.

    USER is recorded in the history of the stage changes.
    """

    substance = SubstanceField()
    assignee = AssigneeField(
        queryset=get_user_model().objects.order_by("initials"),
        required=False, label=_("Assignee"), empty_label="–")
    start_step = forms.IntegerField(
        label=_("Start at step"), required=False, min_value=1,
        widget=NUMERIC,
        help_text=_("The step of the sequence the order starts at; the "
                    "steps before it are taken from stock."))

    class Meta:
        model = Order
        fields = ["substance", "priority", "assignee", "planned_start",
                  "started", "start_step", "note"]
        widgets = {
            "planned_start": DATE,
            "started": DATE,
            "note": forms.Textarea(attrs={"rows": 4}),
        }
        help_texts = {
            "priority": _("Automatic follows the forecast; a choice "
                          "takes precedence."),
        }

    def __init__(self, *args: Any, user: Any = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["priority"].choices = [("", _("automatic")),
                                            *Priority.choices]
        self._set_up_fields()
        self._posted = self.data
        self._prepare_bound_data()
        self.user = user
        if "substance" in self.fields:
            lab_made = lab_made_substance_ids()
            if lab_made:
                self._set_up_substance_filter(lab_made)
        self.stages: StageChange | None = None

    def _set_up_fields(self) -> None:
        """Set up fields before configuring bound data and choices."""
        if "start_step" in self.fields:
            self.fields["start_step"].layout_template = "tasks/start_step.html"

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
                self.set_posted({"show_all": "on"})
            else:
                self.initial["show_all"] = True

    def clean(self) -> dict[str, Any]:
        """Validate the proposed stage plan and attach its field errors.

        A blank start keeps the stored step on edit and takes step 1 on
        creation.
        """
        cleaned = super().clean()
        if "sequence" in self.errors or "start_step" in self.errors:
            return cleaned
        order = self.instance
        sequence = (order.sequence if order.pk
                    else cleaned.get("sequence"))
        start = ((cleaned.get("start_step") or order.start_step)
                 if sequence else 1)
        if "start_step" in self.fields:
            cleaned["start_step"] = start
        self.stages = StageChange(
            order, sequence, start=start,
            substance=(order.substance if order.pk and sequence
                       else cleaned.get("substance")))
        for field, error in self.stages.errors().items():
            self.add_error(field, error)
        return cleaned

    def _choosable_start(self, value: str | int | None) -> int | None:
        """Return VALUE as a step number when the form offers it."""
        try:
            number = self.fields["start_step"].to_python(value)
        except ValidationError:
            return None
        return number if any(step.choosable and step.number == number
                             for step in self.start_steps) else None

    def save(self, commit: bool = True) -> Order:
        """Save the order with its plan when COMMIT is true.

        The caller holds the lock on an existing order from validation
        through the save. Replanning moves the work of removed stages to
        the new last stage. An ended order's unfinished stages take its
        end date.
        """
        if not commit:
            return super().save(commit=False)
        with transaction.atomic():
            order = super().save()
            self.stages.apply(self.user)
            if order.state == State.ENDED:
                finish_stages(order, order.ended, self.user)
        return order


class OrderForm(OrderBaseForm):
    """Create an order with a sequence or without stages.

    In sequence mode, an empty substance takes the chosen sequence's
    target. A missing sequence or an infeasible start gives a field error.
    In steps mode, the sequence, start step and stage defaults are ignored.
    """

    mode_field = "route"
    mode_branches = (
        (ROUTE_SEQUENCE, ("sequence", "start_step")),
        (ROUTE_STEPS, ()),
    )
    sections = (
        (_("Organisation"), ("priority", "assignee", "planned_start", "note")),
        (None, ("defaults",)),
    )
    rows = (("priority", "assignee", "planned_start"),)
    stage_defaults = STAGE_DEFAULT_TASKS

    route = forms.ChoiceField(
        label=_("Synthesis planning"), choices=ROUTE_CHOICES,
        initial=ROUTE_SEQUENCE, widget=forms.RadioSelect)

    sequence = SequenceField(
        queryset=Sequence.objects.order_by("key"), to_field_name="key",
        required=False, label=_("Sequence"), empty_label="–")

    defaults = forms.MultipleChoiceField(
        label=_("Default tasks"), required=False,
        choices=DEFAULT_TASKS, widget=forms.CheckboxSelectMultiple)

    class Meta(OrderBaseForm.Meta):
        fields = ["substance", "route", "sequence", "start_step",
                  "priority", "assignee", "planned_start", "note",
                  "defaults"]
        widgets = {
            "planned_start": DATE,
            "note": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args: Any,
                 plan: Plan | None = None,
                 fixed: dict[str, str] | None = None,
                 usable: list[Sequence] | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.plan = plan
        self._usable = list(usable_sequences()) if usable is None else usable
        self.fields["substance"].subdialog_url = "/registry/substances/new/"
        self.fields["substance"].subdialog_label = _("New substance")
        self.fields["priority"].width_hint = "priority"
        self.fields["defaults"].layout_template = "tasks/default_tasks.html"
        planned_start = self.fields["planned_start"]
        planned_start.layout_template = "tasks/planned_start.html"
        # Django then describes the field by its help and, on an error,
        # by the error list.
        planned_start.help_text = self.planned_start_help
        self._fix(fixed or {})
        if not self.is_bound:
            requested = (kwargs.get("initial") or {}).get("start_step")
            self.initial["start_step"] = (self._choosable_start(requested)
                                          or _stock_start(self.start_steps))
            pk = substance_id(self["substance"].value() or "")
            has_article = pk is not None and Article.objects.filter(
                substance_id=pk).exists()
            self.initial.setdefault("defaults", [
                kind for kind, _label in DEFAULT_TASKS
                if has_article or kind not in (
                    TaskKind.FILLING, TaskKind.QC)
            ])

    def _fix(self, fixed: dict[str, str]) -> None:
        """Fix the substance and sequence FIXED names.

        A fixed sequence fixes the route to ``sequence``. A fixed substance
        limits the offered sequences to those that make it.
        """
        self._offered_sequences = self._usable
        sequence = None
        if "sequence" in fixed:
            sequence = fix_choice(self, "sequence", fixed["sequence"])
        if sequence is not None:
            fix_choice(self, "route", ROUTE_SEQUENCE)
            self.data = self._posted
            self._prepare_bound_data(ROUTE_SEQUENCE)
            self._offered_sequences = [seq for seq in self._usable
                                       if seq.pk == sequence.pk]
        substance = None
        if "substance" in fixed:
            substance = fix_choice(self, "substance", fixed["substance"])
        if substance is not None:
            self.fields.pop("show_all", None)
            self.has_substance_filter = False
        if substance is not None and sequence is None:
            self._offered_sequences = [
                seq for seq in self._usable if seq.target_id == substance.pk]
        if sequence is None:
            field = self.fields["sequence"]
            shown = copy.copy(field)
            shown.queryset = Sequence.objects.filter(
                pk__in=[seq.pk for seq in self._offered_sequences]
            ).select_related("target").order_by("key")
            field.widget.choices = shown.choices

    def _prepare_bound_data(self, route: str | None = None) -> None:
        """Normalize the POST for ROUTE or for the posted route."""
        if not self.is_bound:
            return
        active = route or self.data.get(self.add_prefix("route"))
        if active == ROUTE_STEPS:
            self.drop_posted(("sequence", "start_step"))
        elif active == ROUTE_SEQUENCE and not (
                self.data.get(self.add_prefix("substance")) or "").strip():
            seq_key = (
                self.data.get(self.add_prefix("sequence")) or "").strip()
            if seq_key:
                target_id = Sequence.objects.filter(
                    key=seq_key).values_list("target_id", flat=True).first()
                if target_id is not None:
                    self.set_posted({"substance": str(target_id)})

    @cached_property
    def _start_routes(self) -> dict[str, list[StartOption]]:
        """Return the start choices of every sequence offered by the form."""
        return _start_options(self._offered_sequences)

    @property
    def start_steps(self) -> list[StartOption]:
        """Return the chosen sequence's steps, or an empty list."""
        return self._start_routes.get(self["sequence"].value(), [])

    @property
    def chosen_start(self) -> int | None:
        """Return the selected step when it is a feasible start, else the
        shown sequence's start from stock, or None without steps."""
        chosen = self._choosable_start(self["start_step"].value() or 1)
        if chosen is None and self.start_steps:
            return _stock_start(self.start_steps)
        return chosen

    @property
    def start_radios_by_sequence(self) -> dict[str, str]:
        """Return radio rows with each sequence's stock start checked."""
        if self.fields["sequence"].disabled:
            return {}
        return {
            key: render_to_string(START_RADIOS, {
                "field": self["start_step"], "steps": steps,
                "chosen": _stock_start(steps), "alternate": True,
            })
            for key, steps in self._start_routes.items()
        }

    @property
    def without_route(self) -> bool:
        """Return whether the form shows the mode that creates no stages."""
        return self["route"].value() == ROUTE_STEPS

    @property
    def default_task_summary(self) -> str:
        """Return the labels of the defaults selected in the current mode."""
        selected = self["defaults"].value() or []
        return ", ".join(str(label) for kind, label in DEFAULT_TASKS
                         if kind in selected and not (
                             self.without_route
                             and kind in self.stage_defaults))

    @cached_property
    def forecast_start_help(self) -> dict[str, str]:
        """Return the localized latest-start help by substance ID."""
        plan = self.plan or Plan(timezone.localdate())
        help_by_substance = {}
        for found in plan.forecasts():
            if found.latest_start is not None:
                date = date_format(found.latest_start)
                help_by_substance[str(found.substance.pk)] = _(
                    "Latest start by the forecast: %(date)s") % {"date": date}
        return help_by_substance

    @property
    def planned_start_help(self) -> str:
        """Return the current substance's latest start help, if available."""
        return self.forecast_start_help.get(
            str(self["substance"].value()), "")

    def clean(self) -> dict[str, Any]:
        """Require a sequence in sequence mode and validate the stages."""
        cleaned = super().clean()
        if (cleaned.get("route") == ROUTE_SEQUENCE
                and not cleaned.get("sequence")
                and "sequence" not in self.errors):
            self.add_error("sequence", _("Choose a sequence."))
        return cleaned

    def save(self, commit: bool = True) -> Order:
        """Save the new order and create its selected default tasks."""
        if not commit:
            return super().save(commit=False)
        with transaction.atomic():
            order = super().save()
            last = order.stages.order_by("position").last()
            selected = self.cleaned_data["defaults"]
            for kind, _label in DEFAULT_TASKS:
                if kind not in selected or (
                        kind in self.stage_defaults and last is None):
                    continue
                task = Task(
                    order=order, kind=kind,
                    stage=last if kind == TaskKind.FILLING else None,
                    parent=last.tasks.get(kind=TaskKind.RUN)
                    if kind == TaskKind.ANALYTICS else None)
                task._history_user = self.user
                task.save()
                if kind == TaskKind.ANALYTICS:
                    add_analytics_checks(task, ANALYTICS_CHECKS, self.user)
        return order


class OrderEditForm(OrderBaseForm):
    """Edit the fields available for the order's current state.

    A planned order keeps its planned start and, with a sequence, can
    choose a start step. An order outside planning can correct its actual
    start and must keep it once set. Substance is editable on an order
    without a sequence until a run makes a batch or a filling task names
    an item.
    """

    class Meta(OrderBaseForm.Meta):
        fields = ["substance", "priority", "assignee", "planned_start",
                  "started", "ended", "start_step", "note"]
        widgets = {**OrderBaseForm.Meta.widgets, "ended": DATE}

    def _set_up_fields(self) -> None:
        """Keep the fields the stored order allows the user to edit."""
        order = self.instance
        planned = order.state == State.PLANNED
        if not planned or order.sequence_id is None:
            self.fields.pop("start_step")
        if (order.sequence_id or order.batches().exists()
                or order.has_filling_item):
            self.fields.pop("substance")
        self.fields.pop("started" if planned else "planned_start")
        if not planned:
            self.fields["started"].required = order.started is not None
        if order.state == State.ENDED:
            self.fields["ended"].required = True
            self.fields["ended"].widget.attrs["max"] = (
                timezone.localdate().isoformat())
        else:
            self.fields.pop("ended")
        super()._set_up_fields()

    def _prepare_bound_data(self) -> None:
        """Keep the saved dates whose fields the post omits."""
        if not self.is_bound:
            return
        for field in ("started", "ended"):
            value = getattr(self.instance, field)
            if (value and field in self.fields
                    and self.add_prefix(field) not in self.data):
                self.set_posted({field: value.isoformat()})

    @cached_property
    def start_steps(self) -> list[StartOption]:
        """Return the sequence's current steps and retain the saved start."""
        order = self.instance
        sequence = order.sequence
        steps = _start_options([sequence])[sequence.key]
        index = order.start_step - 1
        if index < len(steps):
            steps[index] = replace(steps[index], retained=True)
        else:
            stage = order.stages.select_related(
                "entry__procedure").order_by("position").first()
            procedure = (stage.entry.procedure
                         if stage is not None and stage.entry_id else None)
            steps.append(StartOption(order.start_step, procedure, None, None,
                                     retained=True))
        return steps

    @property
    def chosen_start(self) -> int:
        """Return the posted choice if offered, or the stored step."""
        return (self._choosable_start(self["start_step"].value())
                or self.initial["start_step"])

    def _update_errors(self, errors: ValidationError) -> None:
        """Attach model errors to visible fields or to the form as a whole."""
        if hasattr(errors, "error_dict"):
            visible = defaultdict(list)
            for name, problems in errors.error_dict.items():
                for problem in problems:
                    field = name
                    if (problem.code == "end_before_start"
                            and "ended" not in self.changed_data):
                        field = "started"
                    visible[field if field in self.fields else NON_FIELD_ERRORS
                            ].append(problem)
            errors = ValidationError(visible)
        super()._update_errors(errors)
