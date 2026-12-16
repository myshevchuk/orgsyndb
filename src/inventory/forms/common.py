"""The widgets, fields and helpers that the inventory's forms share."""

from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseForm
from django.utils.formats import localize_input, number_format
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from inventory.models import StoragePlace, Vessel
from inventory.numbering import format_example, matches_number_format
from orgsyndb_web.lab_settings import get_setting
from vocabulary.forms import TermChoiceField


DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


NUMERIC = forms.NumberInput(attrs={"inputmode": "numeric"})


ARTICLE_NUMBER = forms.TextInput(attrs={"autocomplete": "off"})


STOCKED_ON_HELP = _("The day the item entered the end-product stock; "
                    "left empty, the opening count sets it when it is "
                    "above zero.")


ARTICLE_NUMBER_HELP = _("The number of the article's delivery notes; "
                        "left empty until it is first delivered. Saved "
                        "on the article, for every size of it.")


CATEGORY_HELP = _("Saved on the article, for every size of it.")


NOTE = forms.Textarea(attrs={"rows": 3})


UNKNOWN = _("unknown")


def mark_suggested(
    form: BaseForm, field_name: str, suggestion: str | None, *,
    clear_source: str = "", clear_when: str = "",
) -> None:
    """Set SUGGESTION as the locked initial value of an unbound field.

    With CLEAR_SOURCE, let the form clear the locked value while the
    named control equals CLEAR_WHEN. Bound forms and empty suggestions
    leave the field editable.
    """
    if form.is_bound or not suggestion:
        return
    form.initial[field_name] = suggestion
    field = form.fields[field_name]
    attrs = field.widget.attrs
    attrs.update({
        "readonly": "readonly",
        "data-suggested-number-target": "input",
    })
    css_class = attrs.get("class", "")
    attrs["class"] = f"{css_class} lab-suggested-number__input".strip()
    field.suggested_source = (form.add_prefix(clear_source)
                              if clear_source else "")
    field.suggested_clear_when = clear_when


def place_field(label: Any, *, help_text: Any = "") -> TermChoiceField:
    """Return an optional searchable choice of storage places by ID,
    labelled by their path."""
    return TermChoiceField(
        queryset=StoragePlace.objects.all(), required=False, empty_label="–",
        label=label, help_text=help_text)


def validate_number_format(number: str, setting: str) -> None:
    """Raise ValidationError if NUMBER fails the format named by SETTING."""
    template = get_setting(setting)
    if matches_number_format(template, number):
        return
    example = format_example(template)
    if example is None:
        raise ValidationError(_("Enter a number in the configured format."))
    raise ValidationError(
        _("Enter a number in the expected format (e.g. %(example)s)."),
        params={"example": example})


@dataclass(frozen=True)
class SubstanceGroup:
    """The heading of the batches of one substance in a batch choice:
    the substance's ID and its LABEL, its name in the active
    language."""

    id: str
    label: str


class BatchChoices(forms.models.ModelChoiceIterator):
    """The choices of a ``BatchField``: the empty choice, then the
    batches grouped by their substance, each group headed by a
    ``SubstanceGroup``, by substance name and ID."""

    def __iter__(self) -> Iterator[Any]:
        if self.field.empty_label is not None:
            yield "", self.field.empty_label
        groups: dict[int, tuple[SubstanceGroup, list[Any]]] = {}
        for batch in self.queryset.select_related("substance").order_by(
                "substance__name", "substance_id", "pk"):
            substance = batch.substance
            group = groups.setdefault(substance.pk, (SubstanceGroup(
                str(substance.pk), substance.shown_name), []))
            group[1].append(self.choice(batch))
        for group, options in groups.values():
            yield group, options


class BatchSelect(forms.Select):
    """A drop-down list whose options are grouped by substance: each
    ``optgroup`` carries its substance's ID as ``data-substance``,
    which the page's script reads (``lab.js``)."""

    template_name = "inventory/batch_select.html"


class BatchField(forms.ModelChoiceField):
    """A choice among batches, grouped by their substance and shown as
    ``Batch.__str__`` shows them. FOR names the control whose substance
    the batch must belong to, which the page's script reads to offer
    that substance's batches alone; the form checks the match itself."""

    iterator = BatchChoices

    def __init__(self, *, queryset: Any, follows: str, label: Any,
                 required: bool = False, empty_label: Any = "",
                 aria_label: Any = None, **kwargs: Any) -> None:
        attrs = {
            "data-batch-for": follows,
            "data-controller": "batch-narrow searchable-choice",
        }
        if aria_label:
            attrs["aria-label"] = aria_label
        super().__init__(queryset=queryset, required=required, label=label,
                         empty_label=empty_label, to_field_name=None,
                         widget=BatchSelect(attrs=attrs), **kwargs)


class MetadataForm(forms.ModelForm):
    """A form of the fields of a record that may change, which saves
    those fields alone, so that a count, an amount or a state a booking
    changed after the record was loaded stays as the booking left it."""

    def save(self, commit: bool = True) -> Any:
        """Return the record with the form's values; with COMMIT, save
        the form's fields of it and no other."""
        record = super().save(commit=False)
        if commit:
            record.save(update_fields=[
                field for field in self._meta.fields if field in self.fields
            ])
        return record


class ReversalForm(forms.Form):
    """The note a reversal needs."""

    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           widget=NOTE)


def vessel_label(vessel: Vessel) -> str:
    """Return VESSEL's label for a vessel choice.

    The label joins the vessel, its kind, the flask mark when applicable,
    its location where set, and its amount with `` · ``.
    """
    parts = [str(vessel), str(vessel.kind_label),
             str(_("Flask")) if vessel.flask else "",
             vessel.location.path if vessel.location else "",
             f"{number_format(vessel.shown_amount)} {vessel.unit_label}"]
    return " · ".join(part for part in parts if part)


def _initial_data(form: forms.Form) -> dict[str, str]:
    """Return FORM's initial values formatted as POST data strings."""
    data: dict[str, str] = {}
    for name, field in form.fields.items():
        value = form.get_initial_for_field(field, name)
        if value is None:
            data[name] = ""
        elif isinstance(value, Decimal):
            data[name] = str(localize_input(value))
        else:
            data[name] = str(value)
    return data


def preview_clean(form: forms.Form, **init_kwargs: Any
                  ) -> tuple[dict[str, Any], set[str]]:
    """Clean a copy of FORM's data (or initial values when unbound) and
    return ``(cleaned_data, error_fields)`` without mutating FORM."""
    data = form.data if form.is_bound else _initial_data(form)
    probe = type(form)(data, **init_kwargs)
    probe.is_valid()
    return dict(probe.cleaned_data), set(probe.errors)
