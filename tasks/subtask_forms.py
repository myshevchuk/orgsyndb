"""Forms for subtask details and ordered checklist items."""

from typing import Any

from django import forms
from django.contrib.auth import get_user_model
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.utils.translation import gettext_lazy as _

from accounts.forms import AssigneeField
from inventory.models import Item
from tasks.models import (TASK_LEVEL_ONCE, ChecklistItem, Subtask, SubtaskKind,
                          TaskStep, next_position)
from tasks.subtasks import ANALYTICS_CHECKS
from vocabulary.forms import searchable


KIND_FIELDS = {
    SubtaskKind.ANALYTICS: {"batch", "reference", "analytics_checks"},
    SubtaskKind.FILLING: {"item", "count"},
    SubtaskKind.REPORT: {"reference"},
}


class SubtaskForm(forms.ModelForm):
    """Edit a subtask under the parent fixed by the view."""

    kind = forms.ChoiceField(label=_("Subtask kind"), widget=forms.RadioSelect)
    assignee = AssigneeField(
        queryset=get_user_model().objects.order_by("initials"),
        required=False, label=_("Assignee"), empty_label="–")
    analytics_checks = forms.MultipleChoiceField(
        label=_("Default checklist"), required=False,
        widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Subtask
        fields = ["kind", "title", "batch", "reference", "item", "count",
                  "analytics_checks", "assignee", "note"]
        widgets = {
            "batch": searchable(),
            "item": searchable(),
            "note": forms.Textarea(attrs={"rows": 2}),
            "count": forms.NumberInput(attrs={"inputmode": "numeric"}),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        subtask = self.instance
        allowed = subtask.allowed_kinds
        if not subtask.pk and subtask.at_task_level:
            taken = set(subtask.task.subtasks.filter(
                kind__in=TASK_LEVEL_ONCE, step=None, parent=None,
            ).values_list("kind", flat=True))
            allowed = [(kind, label) for kind, label in allowed
                       if kind not in taken]
        self.fields["kind"].choices = allowed
        self.fields["kind"].initial = SubtaskKind.ANALYTICS
        if subtask.pk:
            self.fields.pop("kind")
            kind = subtask.kind
        else:
            kind = self["kind"].value()
        self.shown_kind = kind if kind in dict(allowed) else (
            SubtaskKind.ANALYTICS)
        self.fields["batch"].queryset = subtask.task.batches().order_by(
            "number").select_related("substance")
        self.fields["item"].queryset = Item.objects.filter(
            article_id=subtask.task.substance_id).select_related(
                "article__substance").order_by("size", "id")
        for name in ("batch", "item"):
            self.fields[name].empty_label = "–"
        self.fields["count"].help_text = _(
            "Progress counts the containers filled from this stage's batches.")
        if subtask.pk:
            self.fields.pop("analytics_checks")
            keep = KIND_FIELDS.get(kind, set())
            for name in {"batch", "reference", "item", "count"} - keep:
                self.fields.pop(name)
        else:
            choices = [(str(label), label) for label in ANALYTICS_CHECKS]
            self.fields["analytics_checks"].choices = choices
            self.fields["analytics_checks"].initial = [
                value for value, _label in choices]
            self._prepare_bound_data(kind)

    def _prepare_bound_data(self, kind: str) -> None:
        """Ignore values submitted for fields outside the selected kind."""
        if self.is_bound:
            self.data = self.data.copy()
            active = KIND_FIELDS.get(kind, set())
            for name in set().union(*KIND_FIELDS.values()) - active:
                self.data.pop(self.add_prefix(name), None)


class ChecklistFormSet(BaseInlineFormSet):
    """Edit scoped checklist rows without changing their ticks."""

    def clean(self) -> None:
        """Require initial rows to identify existing checks of this parent."""
        super().clean()
        if any(self.errors):
            return
        expected = set(self.get_queryset().values_list("pk", flat=True))
        submitted = [form.instance.pk for form in self.initial_forms]
        if len(submitted) != len(expected) or set(submitted) != expected:
            raise forms.ValidationError(_(
                "The checklist changed. Open the form again."))


def checklist_formset(parent: TaskStep | Subtask, data: Any = None
                      ) -> ChecklistFormSet:
    """Return a checklist editor scoped to PARENT and bound to DATA."""
    factory = inlineformset_factory(
        type(parent), ChecklistItem, formset=ChecklistFormSet,
        fields=("text",), widgets={"text": forms.Textarea(attrs={"rows": 1})},
        can_delete=True, extra=1)
    return factory(data, instance=parent, prefix="checks")


def save_checklist(checks: ChecklistFormSet, user: Any) -> None:
    """Save validated CHECKS as USER, appending new checks in form order."""
    existing = checks.save(commit=False)
    for check in checks.deleted_objects:
        check._history_user = user
        check.delete()
    position = next_position(checks.instance.checklist.all())
    for check in existing:
        if check.pk is None:
            check.position = position
            position += 1
        check._history_user = user
        check.save()
