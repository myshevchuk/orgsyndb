"""Forms for procedure revisions, scope entries and synthesis sequences."""

import re
from collections.abc import Callable
from decimal import Decimal
from functools import partial
from typing import Any

from django import forms
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from accounts.forms import AssigneeField
from accounts.models import User
from collection.models import (
    BROKEN_CHAIN, WRONG_TARGET, Procedure, ProcedureRevision, ReagentUnit,
    ScopeEntry, Sequence, intermediates, makes,
)
from journal.models import Entry
from registry.forms import (SubstanceField, SubstanceSelect, decimal_field,
                            substance_choices)
from registry.models import Substance
from vocabulary.forms import TermRecordField, searchable
from vocabulary.models import Project, ReactionType

DETAILS = ("title", "scale", "working_time", "inert_atmosphere")


def section_field(section: str) -> str:
    """Return the model field for the public SECTION name."""
    return "procedure_text" if section == "procedure" else section


class ClassificationForm(forms.Form):
    reaction_type = TermRecordField(
        ReactionType, required=True, label=_("Reaction type"), empty_label="")
    project = TermRecordField(Project, label=_("Project"))
    journal_entry = forms.ModelChoiceField(
        Entry.objects.none(), label=_("Lab notebook entry"), required=False,
        empty_label="–", widget=searchable())

    def __init__(self, *args: Any, procedure: Procedure | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        taken = Procedure.objects.filter(
            withdrawn=False, journal_entry__isnull=False)
        if procedure is not None:
            taken = taken.exclude(pk=procedure.pk)
            self.initial.update(
                reaction_type=procedure.reaction_type.key,
                project=procedure.project.key if procedure.project else "",
                journal_entry=procedure.journal_entry_id)
        self.fields["journal_entry"].queryset = Entry.objects.exclude(
            pk__in=taken.values("journal_entry_id")).select_related("notebook")


class NewProcedureForm(ClassificationForm):
    title = forms.CharField(label=_("Title"))
    general = forms.BooleanField(label=_("General procedure"), required=False)
    field_order = ("title", "reaction_type", "general", "project",
                   "journal_entry")


class DraftForm(forms.Form):
    seen = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args: Any, revision: ProcedureRevision,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.revision = revision
        self.initial["seen"] = revision.edited_at.isoformat()


class DetailsForm(DraftForm):
    title = forms.CharField(label=_("Title"))
    scale = forms.CharField(label=_("Scale"), required=False)
    working_time = decimal_field(
        _("Working time (h)"), required=False, min_value=0,
        max_digits=10, decimal_places=3)
    inert_atmosphere = forms.BooleanField(
        label=_("Inert atmosphere"), required=False)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.initial.update({name: getattr(self.revision, name)
                             for name in DETAILS})


class SectionForm(DraftForm):
    """One section of a draft; ``Vorschau`` alone renders it, so the
    form sends nothing while the text is edited."""

    preview_on_button = True
    text = forms.CharField(required=False, strip=False, widget=forms.Textarea)

    def __init__(self, *args: Any, section: str, heading: Any,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["text"].label = heading
        self.initial["text"] = getattr(self.revision, section_field(section))


class AuthorChoice(forms.ModelMultipleChoiceField):
    label_from_instance = AssigneeField.label_from_instance

    def clean(self, value: Any) -> list[User]:
        """Return the validated accounts in their submitted order."""
        users = super().clean(value)
        by_id = {str(user.pk): user for user in users}
        return [by_id[pk] for pk in dict.fromkeys(map(str, value))]


class AuthorsForm(DraftForm):
    authors = AuthorChoice(
        User.objects.order_by("initials"), label=_("Authors"),
        widget=searchable(forms.SelectMultiple()))

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.initial["authors"] = list(self.revision.authors.values_list(
            "user_id", flat=True))
        selected = self.data.getlist("authors") if self.is_bound else (
            self.initial["authors"])
        self.fields["authors"].widget.attrs["data-selected-order"] = (
            ",".join(map(str, selected)))


class RowForm(forms.Form):
    """Build ordered repeatable fields from posted indices or stored rows."""

    row_placeholder = "__n__"
    max_row_index = 999
    max_rows = 50
    row_fields: dict[str, Callable[[], forms.Field]]

    def __init__(self, *args: Any, stored_rows: list[dict[str, Any]],
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.stored_rows = stored_rows
        if self.is_bound:
            pattern = re.compile(
                rf"(?:{'|'.join(self.row_fields)})_([0-9]{{1,3}})\Z")
            indices = {int(match[1]) for name in self.data
                       if (match := pattern.fullmatch(name))}
            self.row_indices = sorted(indices) or [0]
        else:
            self.row_indices = list(range(len(stored_rows))) or [0]
        for index in self.row_indices:
            values = stored_rows[index] if index < len(stored_rows) else {}
            for name, field in self._row_fields(index).items():
                self.fields[f"{name}_{index}"] = field
                self.initial[f"{name}_{index}"] = values.get(name)

    def _row_fields(self, index: int | str) -> dict[str, forms.Field]:
        label = index + 1 if isinstance(index, int) else index
        fields = {name: make() for name, make in self.row_fields.items()}
        for field in fields.values():
            field.widget.attrs["aria-label"] = f"{field.label} {label}"
        return fields

    @property
    def single_fields(self) -> list[forms.BoundField]:
        row_names = {f"{name}_{index}" for name in self.row_fields
                     for index in self.row_indices}
        return [self[name] for name in self.fields if name not in row_names]

    @property
    def rows(self) -> list[tuple[int, list[forms.BoundField]]]:
        return [(index, [self[f"{name}_{index}"] for name in self.row_fields])
                for index in self.row_indices]

    @property
    def template_row(self) -> tuple[str, list[forms.BoundField]]:
        index = self.row_placeholder
        return index, [forms.BoundField(self, field, f"{name}_{index}")
                       for name, field in self._row_fields(index).items()]

    @property
    def next_row_index(self) -> int:
        return max(self.row_indices, default=-1) + 1

    @property
    def column_labels(self) -> list[Any]:
        return [self[f"{name}_{self.row_indices[0]}"].label
                for name in self.row_fields]

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        if len(self.row_indices) > max(self.max_rows, len(self.stored_rows)):
            raise forms.ValidationError(_("Too many rows."))
        return cleaned

    def active_rows(self, cleaned: dict[str, Any]
                    ) -> list[tuple[int, dict[str, Any]]]:
        """Return valid rows with a value in their leading choice field."""
        leading = next(iter(self.row_fields))
        rows = []
        for index in self.row_indices:
            column = f"{leading}_{index}"
            names = {name: f"{name}_{index}" for name in self.row_fields}
            if not self.data.get(column):
                for field in names.values():
                    self.errors.pop(field, None)
                continue
            if not any(field in self.errors for field in names.values()):
                rows.append((index, {name: cleaned[field]
                                     for name, field in names.items()}))
        return rows


class ReagentsForm(RowForm, DraftForm):
    row_fields = {
        "substance": partial(SubstanceField, required=False),
        "amount": partial(
            decimal_field, _("Amount"), required=False, decimal_places=9,
            min_value=Decimal("0.000000001")),
        "unit": partial(forms.ChoiceField, label=_("Unit"), required=False,
                        choices=[("", "–"), *ReagentUnit.choices]),
        "note": partial(forms.CharField, label=_("Note"), required=False),
    }

    def __init__(self, *args: Any, revision: ProcedureRevision,
                 **kwargs: Any) -> None:
        stored = [dict(substance=row.substance_id, amount=row.amount,
                       unit=row.unit, note=row.note)
                  for row in revision.reagents.select_related("substance")]
        super().__init__(*args, revision=revision, stored_rows=stored,
                         **kwargs)

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        cleaned["reagents"] = []
        for index, row in self.active_rows(cleaned):
            if row["amount"] is not None and not row["unit"]:
                self.add_error(f"unit_{index}", _("Choose a unit."))
            elif row["amount"] is None and row["unit"]:
                self.add_error(f"amount_{index}", _("Enter an amount."))
            else:
                cleaned["reagents"].append(row)
        return cleaned


class SubstrateSelect(SubstanceSelect, forms.SelectMultiple):
    """A multiple choice of substrates, each marked with its ID."""


class ScopeForm(RowForm):
    signature = forms.CharField(label=_("Signature"))
    substrates = forms.ModelMultipleChoiceField(
        Substance.objects.all(), label=_("Substrates"), required=False,
        widget=SubstrateSelect(attrs={"data-controller": "searchable-choice"}))

    row_fields = {
        "product": partial(SubstanceField, label=_("Product"),
                           required=False),
        "yield": partial(decimal_field, _("Yield (%)"), required=False,
                         min_value=0, max_value=100),
    }

    def __init__(self, *args: Any, procedure: Procedure,
                 entry: ScopeEntry | None = None, **kwargs: Any) -> None:
        self.procedure = procedure
        self.entry = entry
        stored = []
        if entry:
            stored = [{"product": row.substance_id,
                       "yield": row.yield_percent}
                      for row in entry.products]
        super().__init__(*args, stored_rows=stored, **kwargs)
        self.fields["substrates"].widget.choices = substance_choices
        if entry:
            self.initial.update(signature=entry.signature,
                                substrates=[row.substance_id
                                            for row in entry.substrates])

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        others = self.procedure.entries.exclude(
            pk=self.entry.pk if self.entry else None)
        signature = cleaned.get("signature")
        if signature and others.filter(signature=signature).exists():
            self.add_error("signature", _("This signature is already used."))
        substrates = set(cleaned.get("substrates", ()))
        seen = set()
        cleaned["products"] = []
        for index, row in self.active_rows(cleaned):
            product = row["product"]
            if product in substrates:
                self.add_error(f"product_{index}", _(
                    "A substance cannot be both a substrate and a product."))
            elif product in seen:
                self.add_error(f"product_{index}", _(
                    "This substance is already a product."))
            else:
                cleaned["products"].append(row)
                seen.add(product)
        return cleaned


class SequenceForm(forms.Form):
    title = forms.CharField(label=_("Title"))
    target = SubstanceField(label=_("Target"))

    def __init__(self, *args: Any, sequence: Sequence | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.sequence = sequence
        if sequence:
            self.initial.update(title=sequence.title, target=sequence.target)

    def clean_target(self) -> Substance:
        target = self.cleaned_data["target"]
        if self.sequence and target.pk != self.sequence.target_id:
            last = self.sequence.steps.order_by("position").last()
            if last and not makes(last.entry, target.pk):
                raise forms.ValidationError(WRONG_TARGET)
        return target


class ScopeChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj: ScopeEntry) -> str:
        procedure = obj.procedure
        label = f"{procedure.key} {procedure.shown_title}"
        if procedure.general:
            label += " · " + (_("Entry %(position)s")
                              % {"position": obj.position})
        return label


class StepsForm(RowForm):
    row_fields = {"entry": ScopeChoice}

    def __init__(self, *args: Any, sequence: Sequence, **kwargs: Any) -> None:
        self.sequence = sequence
        super().__init__(*args, stored_rows=[
            {"entry": step.entry_id} for step in sequence.steps.all()],
            **kwargs)

    def _row_fields(self, index: int | str) -> dict[str, forms.Field]:
        current = None
        if isinstance(index, int) and index < len(self.stored_rows):
            current = self.stored_rows[index]["entry"]
        offered = ScopeEntry.objects.filter(
            Q(withdrawn=False, procedure__withdrawn=False) | Q(pk=current)
        ).select_related("procedure").prefetch_related("procedure__revisions")
        row = index + 1 if isinstance(index, int) else index
        return {"entry": ScopeChoice(
            offered, label=_("Scope entry"), required=False, empty_label="–",
            widget=searchable(forms.Select(attrs={
                "aria-label": _("Scope entry %(row)s") % {"row": row}})))}

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        rows = self.active_rows(cleaned)
        entries = cleaned["entries"] = [row["entry"] for _, row in rows]
        if self.errors:
            return cleaned
        for (index, _), intermediate in zip(rows[1:], intermediates(entries)):
            if intermediate is None:
                self.add_error(f"entry_{index}", BROKEN_CHAIN)
        if entries and not makes(entries[-1], self.sequence.target_id):
            self.add_error(f"entry_{rows[-1][0]}", WRONG_TARGET)
        return cleaned
