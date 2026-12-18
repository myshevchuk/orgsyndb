"""Forms for task details and ordered checklist items."""

from typing import Any

from django import forms
from django.contrib.auth import get_user_model
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.utils.translation import gettext_lazy as _

from accounts.forms import AssigneeField
from inventory.models import Item
from orgsyndb_web.forms import PostedData
from tasks.models import (ORDER_LEVEL_ONCE, ChecklistItem, Task, TaskKind,
                          Stage, next_position)
from tasks.task_kinds import ANALYTICS_CHECKS
from vocabulary.forms import searchable


KIND_FIELDS = {
    TaskKind.ANALYTICS: {"batch", "reference", "analytics_checks"},
    TaskKind.FILLING: {"item", "count"},
    TaskKind.REPORT: {"reference"},
}


class TaskForm(PostedData, forms.ModelForm):
    """Edit a task under the parent fixed by the view."""

    kind = forms.ChoiceField(label=_("Task kind"), widget=forms.RadioSelect)
    assignee = AssigneeField(
        queryset=get_user_model().objects.order_by("initials"),
        required=False, label=_("Assignee"), empty_label="–")
    analytics_checks = forms.MultipleChoiceField(
        label=_("Default checklist"), required=False,
        widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Task
        fields = ["kind", "title", "batch", "reference", "item", "count",
                  "analytics_checks", "assignee", "note"]
        widgets = {
            "batch": searchable(),
            "item": searchable(),
            "note": forms.Textarea(attrs={"rows": 2}),
            "count": forms.NumberInput(attrs={"inputmode": "numeric"}),
        }

    def __init__(self, *args: Any, new_run: bool = False,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        task = self.instance
        allowed = task.allowed_kinds
        if not task.pk and task.at_order_level:
            taken = set(task.order.tasks.filter(
                kind__in=ORDER_LEVEL_ONCE, stage=None, parent=None,
            ).values_list("kind", flat=True))
            allowed = [(kind, label) for kind, label in allowed
                       if kind not in taken]
        if not task.pk and not new_run:
            allowed = [(kind, label) for kind, label in allowed
                       if kind != TaskKind.RUN]
        self.fields["kind"].choices = allowed
        start = allowed[0][0]
        self.fields["kind"].initial = start
        if task.pk or new_run:
            self.fields.pop("kind")
            if new_run:
                task.kind = TaskKind.RUN
            kind = task.kind
        else:
            kind = self["kind"].value()
        self.shown_kind = kind if kind in dict(allowed) else start
        self.fields["batch"].queryset = task.analytics_batches().order_by(
            "number").select_related("substance")
        self.fields["item"].queryset = Item.objects.filter(
            article_id=task.order.substance_id).select_related(
                "article__substance").order_by("size", "id")
        for name in ("batch", "item"):
            self.fields[name].empty_label = "–"
        self.fields["count"].help_text = _(
            "Progress counts containers filled from this stage's runs.")
        if task.pk or new_run:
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
            self.drop_posted(set().union(*KIND_FIELDS.values())
                             - KIND_FIELDS.get(kind, set()))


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


def checklist_formset(parent: Stage | Task, data: Any = None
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
