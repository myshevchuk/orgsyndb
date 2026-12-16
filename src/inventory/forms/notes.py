"""The forms of delivery notes: booking open deliveries, collecting
them on a note, entering a past note and editing one."""

from collections.abc import Sequence
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.formats import date_format, number_format
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from inventory.bookings import (NOTE_NUMBER_TAKEN, RECIPIENT_REQUIRED,
                                open_deliveries)
from inventory.forms.common import (DATE, NOTE, BatchField, MetadataForm,
                                    mark_suggested, validate_number_format)
from inventory.models import (Batch, DeliveryNote, Item, Movement, Recipient,
                              not_in_future)
from orgsyndb_web.forms import DynamicRowForm
from vocabulary.forms import TermRecordField


def _validate_note_number(number: str, own: int | None = None) -> None:
    """Refuse NUMBER if it mismatches the format or belongs to another note."""
    validate_number_format(number, "delivery_note_number_format")
    if DeliveryNote.objects.filter(number=number).exclude(pk=own).exists():
        raise ValidationError(NOTE_NUMBER_TAKEN)


class ItemSelect(forms.Select):
    """A drop-down list of items whose options carry their substance's
    ID as ``data-substance``."""

    def create_option(self, name: str, value: Any, label: Any,
                      selected: bool, index: int, subindex: int | None = None,
                      attrs: dict[str, Any] | None = None
                      ) -> dict[str, Any]:
        """Return the option as the base class does, with the substance
        of an item's option as ``data-substance``."""
        option = super().create_option(name, value, label, selected, index,
                                       subindex, attrs)
        instance = getattr(value, "instance", None)
        if instance is not None:
            option["attrs"]["data-substance"] = str(instance.article_id)
        return option


class ItemChoiceField(forms.ModelChoiceField):
    """A choice among the items of ``end-products``, each shown as its
    article number, container and name, and where it is kept."""

    def label_from_instance(self, obj: Any) -> str:
        return _item_label(obj)


def _item_label(item: Item) -> str:
    """Return the label of ITEM in a delivery form."""
    parts = [item.article_number, item.container, item.name,
             item.place.path if item.place else ""]
    return " · ".join(part for part in parts if part)


class DeliveryForm(forms.Form):
    """The date and note of a delivery booking."""

    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future],
                           initial=timezone.localdate)
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           required=False, widget=NOTE)

    def head(self) -> list[forms.BoundField]:
        """Return the bound fields that apply to the whole booking."""
        return [self[name] for name in self.field_order]


class NoteFields(DeliveryForm):
    """The shared fields of a new delivery note."""

    number = forms.CharField(label=_("Number"), max_length=30)
    recipient = TermRecordField(Recipient, label=_("Recipient"))
    field_order = ("number", "date", "recipient", "note")

    def __init__(self, *args: Any, suggestion: str | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        mark_suggested(self, "number", suggestion)

    def clean_number(self) -> str:
        """Return the number and refuse a format mismatch or number in use."""
        number = self.cleaned_data["number"]
        _validate_note_number(number)
        return number


class DeliveryRows(DynamicRowForm, DeliveryForm):
    """Delivery rows added on demand with a numbered item, batch and count.

    A bound form holds the rows named by its posted ``item_<n>``,
    ``batch_<n>`` and ``count_<n>`` fields in order of ``n``, up to
    ``max_rows`` (see ``DynamicRowForm``), defaulting to row 0. An
    unbound form holds one empty row, or one row per offered item ID in
    PREFILL, deduplicated in order, up to ``max_rows``.
    """

    duplicate_row = _("The item and batch are already in the booking.")
    empty_rows = _("Enter at least one delivery.")
    row_names = ("item", "batch", "count")

    def __init__(self, *args: Any, prefill: Sequence[str] = (),
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._items_queryset = Item.objects.filter(
            article__article_number__isnull=False).select_related(
                "article__substance", "place__parent__parent")
        self._batches_queryset = Batch.objects.filter(
            substance_id__in=self._items_queryset.values("article_id"))
        if self.is_bound:
            self.add_rows(self.posted_row_indices()[:self.max_rows])
        else:
            chosen = self._prefill_ids(prefill)
            self.add_rows(list(range(len(chosen))) or [0])
            for row, pk in enumerate(chosen):
                self.initial[f"item_{row}"] = pk

    def _prefill_ids(self, prefill: Sequence[str]) -> list[int]:
        """Return offered item IDs from PREFILL in order, deduplicated."""
        if not prefill:
            return []
        offered = set(self._items_queryset.values_list("pk", flat=True))
        chosen: list[int] = []
        for value in prefill:
            if value.isascii() and value.isdigit():
                pk = int(value)
                if pk in offered and pk not in chosen:
                    chosen.append(pk)
                    if len(chosen) == self.max_rows:
                        break
        return chosen

    def make_row_fields(self, index: int | str) -> dict[str, forms.Field]:
        """Return the item, batch and count fields for row INDEX."""
        label_row = self.row_label(index)
        return {
            "item": ItemChoiceField(
                queryset=self._items_queryset, required=False,
                label=_("Item"), empty_label="", widget=ItemSelect(attrs={
                    "aria-label": _("Item %(row)s") % {"row": label_row},
                    "data-controller": "searchable-choice"})),
            "batch": BatchField(
                queryset=self._batches_queryset, follows=f"item_{index}",
                label=_("Batch"),
                aria_label=_("Batch %(row)s") % {"row": label_row}),
            "count": forms.IntegerField(
                label=_("Count"), required=False, min_value=1,
                widget=forms.NumberInput(attrs={
                    "aria-label": _("Count %(row)s") % {"row": label_row},
                    "inputmode": "numeric"})),
        }

    def clean(self) -> dict[str, Any]:
        """Collect the rows that hold a line into ``lines``, triples of
        an item, a batch and a count, and ``rows``, the row of each line.

        Refuse a row that lacks its item, its batch or its count, at the
        field missing; a batch of another substance than the item's and
        an item with a batch twice, at the batch; and a booking without
        lines.
        """
        cleaned = super().clean()
        lines, rows, seen = [], [], set()
        for row in self.row_indices:
            names = [f"{kind}_{row}" for kind in ("item", "batch", "count")]
            item, batch, count = (cleaned.get(name) for name in names)
            if any(name in self.errors for name in names):
                continue
            if item is None and batch is None and count is None:
                if any(self.data.get(name) for name in names):
                    self.add_error(names[0], _("Choose an item."))
                continue
            if item is None:
                self.add_error(names[0], _("Choose an item."))
                if batch is None:
                    self.add_error(names[1], _("Choose a batch."))
                if count is None:
                    self.add_error(names[2], _("Enter a count."))
                continue
            if count is None:
                self.add_error(names[2], _("Enter a count."))
            if batch is None:
                self.add_error(names[1], _("Choose a batch."))
            elif batch.substance_id != item.article_id:
                self.add_error(names[1],
                               _("The batch is of another substance."))
            elif (item.pk, batch.pk) in seen:
                self.add_error(names[1], self.duplicate_row)
            elif count is not None:
                seen.add((item.pk, batch.pk))
                lines.append((item, batch, count))
                rows.append(row)
        if not lines and not self.errors:
            raise forms.ValidationError(self.empty_rows)
        cleaned["lines"], cleaned["rows"] = lines, rows
        return cleaned


class HistoricalNoteForm(DeliveryRows, NoteFields):
    """A historical delivery note with rows of items, batches and counts."""

    duplicate_row = _("The item and batch are already in the note.")
    empty_rows = _("A delivery note needs at least one line.")


class OpenForm(DeliveryRows):
    """A booking of deliveries to a recipient or for own use."""

    recipient = TermRecordField(Recipient, label=_("Recipient"))
    own_use = forms.BooleanField(label=_("Own use"), required=False)
    field_order = ("date", "recipient", "own_use", "note")

    def clean(self) -> dict[str, Any]:
        """Require exactly one of a recipient or own use."""
        cleaned = self.cleaned_data
        if ("recipient" in cleaned
                and bool(cleaned["recipient"]) == cleaned["own_use"]):
            self.add_error("recipient", RECIPIENT_REQUIRED)
        return super().clean()


class OpenDeliveryChoice(forms.ModelMultipleChoiceField):
    """Checkboxes for the open deliveries available for collection."""

    def label_from_instance(self, obj: Movement) -> str:
        return (f"{date_format(obj.date)} · {_item_label(obj.item)} · "
                f"{obj.batch} · {number_format(obj.count)}")


class CollectForm(NoteFields):
    """A current delivery note with a choice of open deliveries."""

    recipient = None
    field_order = ("number", "date", "note")
    delivery = OpenDeliveryChoice(
        queryset=Movement.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        label=_("Open deliveries"), required=False,
        error_messages={
            "invalid_choice": _(
                "Some selected deliveries are no longer open."),
            "invalid_pk_value": _(
                "Some selected deliveries are no longer open."),
        })

    def __init__(self, *args: Any, recipient: Recipient | None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        queryset = open_deliveries().filter(recipient=recipient) \
            if recipient is not None else open_deliveries().none()
        self.fields["delivery"].queryset = queryset.select_related(
            "item__article__substance", "item__place__parent__parent", "batch"
        ).order_by("date", "booked_at", "pk")
        if not self.is_bound:
            self.initial["delivery"] = [
                movement.pk for movement in self.fields["delivery"].queryset]

    def clean(self) -> dict[str, Any]:
        """Return the cleaned fields and require a selection."""
        cleaned = super().clean()
        if "delivery" in cleaned and not cleaned["delivery"]:
            raise forms.ValidationError(
                _("Select at least one open delivery."))
        return cleaned


class NoteEditForm(MetadataForm):
    """The fields of a delivery note that may change: its number,
    recipient and note. The number is required."""

    number = forms.CharField(label=_("Number"), max_length=30)
    recipient = TermRecordField(Recipient, label=_("Recipient"))

    class Meta:
        model = DeliveryNote
        fields = ["number", "recipient", "note"]
        widgets = {"note": NOTE}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance.recipient_id is not None:
            self.initial["recipient"] = self.instance.recipient_id

    def clean_number(self) -> str:
        """Return the number and refuse a mismatch or another note's number."""
        number = self.cleaned_data["number"]
        _validate_note_number(number, self.instance.pk)
        return number
