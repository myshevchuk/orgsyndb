"""The forms that create and change tasks."""

from typing import Any

from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from collection.models import EntrySubstance, Role, Sequence
from inventory.bookings import close_flasks
from inventory.models import Source
from registry.forms import SubstanceKeyField
from registry.models import Substance
from tasks.closing import CLOSED
from tasks.models import Task
from tasks.steps import StepChange
from vocabulary.forms import searchable
from vocabulary.models import Group, descendants

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
NUMERIC = forms.NumberInput(attrs={"inputmode": "numeric"})


def lab_made_substance_keys() -> set[str]:
    """Return keys of in-house substances for the default task choices.

    This covers the synthesised group and its descendants, articles,
    products of non-withdrawn entries and procedures, and substances
    with made batches.
    """
    root = Group.objects.filter(key="synthesised").first()
    groups = [root, *descendants(root)] if root is not None else []
    products = EntrySubstance.objects.filter(
        role=Role.PRODUCT, entry__withdrawn=False,
        entry__procedure__withdrawn=False).values("substance_id")
    return set(Substance.objects.filter(
        Q(group__in=groups) | Q(article__isnull=False)
        | Q(pk__in=products) | Q(batches__source=Source.MADE)
    ).order_by().values_list("key", flat=True).distinct())


class AssigneeField(forms.ModelChoiceField):
    """A choice among every account, each shown as its initials and
    display name, marked as a searchable choice."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: Any) -> str:
        return f"{obj.initials} – {obj.display_name}"


class SequenceField(forms.ModelChoiceField):
    """A choice of a sequence by its key, each shown as its ID and its
    title in the active language, marked as a searchable choice."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: Any) -> str:
        title = obj.title_de if get_language() == "de" and obj.title_de \
            else obj.title
        return f"{obj.key} – {title}"


class TaskForm(forms.ModelForm):
    """The fields of a new task, and the steps it has.

    The substance is named by its key. When lab-made substances exist,
    the picker starts with them and offers a toggle to show all choices.
    The sequence is one of the collection's sequences that are not
    withdrawn, or the one the task already has. ``start_step`` is the
    sequence's step the task starts at, 1 when left empty, and is stored
    as 1 without a sequence.
    ``steps_total`` sets the number of plain steps of a task without a
    sequence, and ``steps_done`` marks the first that
    many steps done; both are left empty as none. The rules of the
    steps are those of ``tasks.steps.StepChange``, whose errors the
    form shows at their fields.

    USER is the account that makes the save and books any flask rests.
    """

    substance = SubstanceKeyField()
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
    steps_done = forms.IntegerField(label=_("Steps done"), required=False,
                                    min_value=0, widget=NUMERIC)

    class Meta:
        model = Task
        fields = ["substance", "priority", "assignee", "started", "ended",
                  "sequence", "start_step", "steps_total", "steps_done",
                  "report", "qc_list", "note"]
        widgets = {
            "started": DATE,
            "ended": DATE,
            "note": forms.Textarea(attrs={"rows": 4}),
        }
        help_texts = {
            "priority": _("Applies while no forecast computes the "
                          "priority."),
        }

    def __init__(self, *args: Any, user: Any = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.user = user
        task = self.instance
        self._was_open = task.pk is not None and task.state not in CLOSED
        lab_made = lab_made_substance_keys()
        if lab_made:
            self._set_up_substance_filter(lab_made)
        self.fields["sequence"].queryset = Sequence.objects.filter(
            Q(withdrawn=False) | Q(pk=task.sequence_id)).order_by("key")
        if task.sequence_id is not None:
            self.initial["sequence"] = task.sequence.key
        if task.pk:
            done, total = task.step_counts
            self.initial.setdefault("steps_total", total or None)
            self.initial.setdefault("steps_done", done)
        self.steps: StepChange | None = None

    def _set_up_substance_filter(self, lab_made: set[str]) -> None:
        """Mark LAB_MADE choices and show all for a commercial selection."""
        self.has_substance_filter = True
        self.fields["substance"] = SubstanceKeyField(lab_made_keys=lab_made)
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
            if self._was_open and self.instance.state in CLOSED:
                close_flasks(
                    self.user, self.instance, self.instance.state,
                    self.data.get(self.add_prefix("confirm_flasks")))
            task = super().save()
            self.steps.apply(timezone.localdate())
        return task


class TaskEditForm(TaskForm):
    """The fields of an existing task, among them its cancelled and
    failed flags."""

    class Meta(TaskForm.Meta):
        fields = [*TaskForm.Meta.fields[:-1], "cancelled", "failed", "note"]
