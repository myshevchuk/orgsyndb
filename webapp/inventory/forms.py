"""The forms of the inventory's bookings and records.

The booking forms validate what a person typed; the bookings in
``inventory.bookings`` then decide, and a refusal they raise is shown at
the field it names by ``orgsyndb_web.dialogs.show_refusal``.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import re
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import F
from django.forms import BaseForm
from django.utils import timezone
from django.utils.formats import date_format, localize_input, number_format
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from inventory.bookings import (NOTE_NUMBER_TAKEN, OPEN, RECIPIENT_REQUIRED,
                                open_deliveries)
from inventory.figures import to_base
from inventory.models import (FACTOR, Article, ArticleCategory, Batch,
                              BatchStock, DeliveryNote, Item, Movement,
                              Recipient, Source, StoragePlace, Supplier, Unit,
                              Vessel)
from inventory.numbering import format_example, matches_number_format
from inventory.summaries import natural
from journal.entries import entry_for, named
from orgsyndb_web.lab_settings import get_setting
from registry.forms import SubstanceKeyField, SubstanceSelect, decimal_field
from tasks.models import TaskStep
from vocabulary.forms import TermChoiceField, TermRecordField, searchable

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
MAX_ROWS = 50
MAX_ROW_INDEX = 999
ROW_PLACEHOLDER = "__n__"
ROW_FIELD = re.compile(r"^(?:item|batch|count)_(0|[1-9][0-9]{0,2})$")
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
    """Return an optional searchable choice of storage places by key,
    labelled by their path."""
    return TermChoiceField(
        queryset=StoragePlace.objects.all(), required=False, empty_label="–",
        label=label, help_text=help_text)


def not_in_future(day: Any) -> None:
    """Refuse a DAY after today."""
    if day and day > timezone.localdate():
        raise forms.ValidationError(_("The date may not lie in the future."))


def _validate_number_format(number: str, setting: str) -> None:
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


def _validate_note_number(number: str, own: int | None = None) -> None:
    """Refuse NUMBER if it mismatches the format or belongs to another note."""
    _validate_number_format(number, "delivery_note_number_format")
    if DeliveryNote.objects.filter(number=number).exclude(pk=own).exists():
        raise ValidationError(NOTE_NUMBER_TAKEN)


@dataclass(frozen=True)
class SubstanceGroup:
    """The heading of the batches of one substance in a batch choice:
    the substance's KEY and its LABEL, its name in the active
    language."""

    key: str
    label: str


class BatchChoices(forms.models.ModelChoiceIterator):
    """The choices of a ``BatchField``: the empty choice, then the
    batches grouped by their substance, each group headed by a
    ``SubstanceGroup``, in the order of the substances' keys."""

    def __iter__(self) -> Iterator[Any]:
        if self.field.empty_label is not None:
            yield "", self.field.empty_label
        groups: dict[str, tuple[SubstanceGroup, list[Any]]] = {}
        for batch in self.queryset.select_related("substance").order_by(
                "substance__key", "pk"):
            substance = batch.substance
            group = groups.setdefault(substance.key, (SubstanceGroup(
                substance.key, substance.shown_name), []))
            group[1].append(self.choice(batch))
        for group, options in groups.values():
            yield group, options


class BatchSelect(forms.Select):
    """A drop-down list whose options are grouped by substance: each
    ``optgroup`` carries its substance's key as ``data-substance``,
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


class ItemSelect(forms.Select):
    """A drop-down list of items whose options carry their substance's
    key as ``data-substance``."""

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
            option["attrs"]["data-substance"] = instance.substance.key
        return option


class ArticleForm(forms.Form):
    """Substance, optional number and optional category of a new article."""

    substance = SubstanceKeyField(exclude_articles=True)
    article_number = forms.CharField(
        label=_("Article no."), max_length=30, required=False,
        widget=ARTICLE_NUMBER, help_text=ARTICLE_NUMBER_HELP)
    category = TermRecordField(ArticleCategory, label=_("Category"),
                               help_text=CATEGORY_HELP)

    def __init__(self, *args: Any, subdialog_url: str | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if subdialog_url:
            self.fields["substance"].subdialog_url = subdialog_url
            self.fields["substance"].subdialog_label = _("New substance")

    def clean_article_number(self) -> str | None:
        """Return the number or None if blank. Refuse a format mismatch."""
        number = self.cleaned_data["article_number"]
        if number:
            _validate_number_format(number, "article_number_format")
        return number or None


class ArticleEditForm(forms.Form):
    """The optional category of an existing article."""

    category = TermRecordField(ArticleCategory, label=_("Category"),
                               help_text=CATEGORY_HELP)

    def __init__(self, *args: Any, article: Article, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if article.category_id is not None:
            self.initial.setdefault("category", article.category.key)


class ArticleKeyField(forms.CharField):
    """A searchable choice of an article by its substance's key."""

    def __init__(self) -> None:
        super().__init__(
            label=_("Article"), max_length=100,
            widget=SubstanceSelect(
                attrs={"data-controller": "searchable-choice"},
                choices=self.choices))

    @staticmethod
    def choices() -> list[tuple[str, str]]:
        """Return headings in article-number and shown-name order."""
        articles = sorted(
            Article.objects.select_related("substance"),
            key=lambda article: (article.article_number is None,
                                 natural(article.article_number or ""),
                                 article.name.casefold(), article.key))
        return [("", ""), *((article.key, article.heading)
                            for article in articles)]

    def clean(self, value: Any) -> Article:
        """Return the article whose substance key is VALUE, or refuse it."""
        key = super().clean(value)
        article = Article.objects.select_related("substance").filter(
            substance__key=key).first()
        if article is None:
            raise ValidationError(
                forms.ChoiceField.default_error_messages["invalid_choice"],
                code="invalid_choice", params={"value": key})
        return article


class ItemForm(forms.ModelForm):
    """A new item of an existing article with its opening count.

    The size must be above zero and have at most three decimal places.
    The count is of the chosen batch of the article's substance, or of
    unknown batch when no batch is chosen.
    """

    article = ArticleKeyField()
    size = decimal_field(_("Size"), max_digits=10, decimal_places=3)
    quantity = forms.IntegerField(label=_("Opening count"), min_value=0,
                                  widget=NUMERIC)
    batch = BatchField(
        queryset=Batch.objects.all(), follows="article", label=_("Batch"),
        empty_label=UNKNOWN,
        help_text=_("The batch the opening count is of; left empty, it is "
                    "of unknown batch."))
    place = place_field(_("Storage place"))

    class Meta:
        model = Item
        fields = ["size", "unit", "quantity", "stocked_on", "place", "note"]
        widgets = {
            "stocked_on": DATE,
            "note": NOTE,
        }
        help_texts = {"stocked_on": STOCKED_ON_HELP}

    field_order = ["article", "size", "unit", "quantity", "stocked_on",
                   "batch", "place", "note"]
    unit_pairs = {"size": "unit"}
    sections = (
        (_("Size & opening count"), ("size", "unit", "quantity",
                                     "stocked_on")),
        (_("Assignment & storage"), ("batch", "place", "note")),
    )
    rows = (("size", "unit", "quantity"),)

    def __init__(self, *args: Any, subdialog_url: str | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if subdialog_url:
            self.fields["article"].subdialog_url = subdialog_url
            self.fields["article"].subdialog_label = _("New article")

    def clean_size(self) -> Decimal:
        """Return the size; refuse one of zero or less."""
        size = self.cleaned_data["size"]
        if size <= 0:
            raise forms.ValidationError(_("The size must be above zero."))
        return size

    def clean(self) -> dict[str, Any]:
        """Refuse a batch of another substance than the one named, at the
        batch."""
        cleaned = super().clean()
        batch, article = cleaned.get("batch"), cleaned.get("article")
        if batch is not None and article is not None \
                and batch.substance_id != article.pk:
            self.add_error("batch", _("The batch is of another substance."))
        return cleaned

    def validate_unique(self) -> None:
        """Leave the identity of article, size and unit to the booking,
        which refuses it at the size."""


class MetadataForm(forms.ModelForm):
    """A form of the fields of a record that may change, which saves
    those fields alone, so that a count, an amount or a state a booking
    changed after the record was loaded stays as the booking left it."""

    def save(self, commit: bool = True) -> Any:
        """Return the record with the form's values; with COMMIT, save
        the form's fields of it and no other."""
        record = super().save(commit=False)
        if commit:
            record.save(update_fields=self._meta.fields)
        return record


class ItemEditForm(MetadataForm):
    """The status, stock entry, storage place and note of an item."""

    place = place_field(_("Storage place"))

    class Meta:
        model = Item
        fields = ["status", "stocked_on", "place", "note"]
        widgets = {
            "stocked_on": DATE,
            "note": NOTE,
        }
        help_texts = {
            "status": _("A size not needed or being discontinued is "
                        "dormant: planning leaves it out."),
            "stocked_on": _("The day the item entered the end-product "
                            "stock; it is new in that calendar year."),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance.place_id is not None:
            self.initial["place"] = self.instance.place.key


class ArticleNumberForm(forms.Form):
    """The article number of an article that has none, required; the
    form does not save it."""

    article_number = forms.CharField(
        label=_("Article no."), max_length=30, widget=ARTICLE_NUMBER,
        help_text=_("Entered once, when the article is first delivered; "
                    "fixed from then on, and saved on the article for "
                    "every size of it."))

    def __init__(self, *args: Any, suggestion: str | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        mark_suggested(self, "article_number", suggestion)

    def clean_article_number(self) -> str:
        """Return the number or raise ValidationError for a format mismatch."""
        number = self.cleaned_data["article_number"]
        _validate_number_format(number, "article_number_format")
        return number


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


def _posted_row_indices(data: Any) -> list[int]:
    """Return sorted unique row indices named in DATA, up to MAX_ROWS.

    Return ``[0]`` when DATA names no row field.
    """
    found = sorted({int(match.group(1)) for key in data
                    if (match := ROW_FIELD.match(key))})
    return found[:MAX_ROWS] if found else [0]


class DeliveryRows(DeliveryForm):
    """Delivery rows added on demand with a numbered item, batch and count.

    A bound form holds the rows named by its posted ``item_<n>``,
    ``batch_<n>`` and ``count_<n>`` fields in order of ``n``, up to
    ``MAX_ROWS`` with ``0 <= n <= MAX_ROW_INDEX``, defaulting to row 0.
    An unbound form holds one empty row, or one row per offered item ID in
    PREFILL, deduplicated in order, up to ``MAX_ROWS``.
    """

    duplicate_row = _("The item and batch are already in the booking.")
    empty_rows = _("Enter at least one delivery.")
    max_rows = MAX_ROWS
    max_row_index = MAX_ROW_INDEX
    row_placeholder = ROW_PLACEHOLDER

    def __init__(self, *args: Any, prefill: Sequence[str] = (),
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._items_queryset = Item.objects.filter(
            article__article_number__isnull=False).select_related(
                "article__substance", "place__parent__parent")
        self._batches_queryset = Batch.objects.filter(
            substance_id__in=self._items_queryset.values("article_id"))
        if self.is_bound:
            self.row_indices = _posted_row_indices(self.data)
        else:
            chosen = self._prefill_ids(prefill)
            self.row_indices = list(range(len(chosen))) if chosen else [0]
            for row, pk in enumerate(chosen):
                self.initial[f"item_{row}"] = pk
        for row in self.row_indices:
            item_f, batch_f, count_f = self._make_row_fields(
                str(row), row + 1)
            self.fields[f"item_{row}"] = item_f
            self.fields[f"batch_{row}"] = batch_f
            self.fields[f"count_{row}"] = count_f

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
                    if len(chosen) == MAX_ROWS:
                        break
        return chosen

    def _make_row_fields(self, suffix: str, label_row: int | str
                         ) -> tuple[ItemChoiceField, BatchField,
                                    forms.IntegerField]:
        """Return the item, batch and count fields for row SUFFIX."""
        return (
            ItemChoiceField(
                queryset=self._items_queryset, required=False,
                label=_("Item"), empty_label="", widget=ItemSelect(attrs={
                    "aria-label": _("Item %(row)s") % {"row": label_row},
                    "data-controller": "searchable-choice"})),
            BatchField(
                queryset=self._batches_queryset, follows=f"item_{suffix}",
                label=_("Batch"),
                aria_label=_("Batch %(row)s") % {"row": label_row}),
            forms.IntegerField(
                label=_("Count"), required=False, min_value=1,
                widget=forms.NumberInput(attrs={
                    "aria-label": _("Count %(row)s") % {"row": label_row},
                    "inputmode": "numeric"})),
        )

    @property
    def can_add_row(self) -> bool:
        """Whether another row can be added within row and index limits."""
        return (len(self.row_indices) < MAX_ROWS
                and self.row_indices[-1] < MAX_ROW_INDEX)

    @property
    def can_remove_row(self) -> bool:
        """Whether the form currently holds more than one row."""
        return len(self.row_indices) > 1

    @property
    def next_row_index(self) -> int:
        """The row index assigned to the next row added."""
        return self.row_indices[-1] + 1

    def rows(self) -> list[tuple[int, forms.BoundField, forms.BoundField,
                                 forms.BoundField]]:
        """Return each row's index and bound item, batch and count fields."""
        return [(row, self[f"item_{row}"], self[f"batch_{row}"],
                 self[f"count_{row}"]) for row in self.row_indices]

    def template_row(self) -> tuple[forms.BoundField, forms.BoundField,
                                    forms.BoundField]:
        """Return unbound fields for the ``<template>`` row using
        ``ROW_PLACEHOLDER`` as the row index."""
        item_f, batch_f, count_f = self._make_row_fields(
            ROW_PLACEHOLDER, ROW_PLACEHOLDER)
        return (
            forms.BoundField(self, item_f, f"item_{ROW_PLACEHOLDER}"),
            forms.BoundField(self, batch_f, f"batch_{ROW_PLACEHOLDER}"),
            forms.BoundField(self, count_f, f"count_{ROW_PLACEHOLDER}"),
        )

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
            self.initial["recipient"] = self.instance.recipient.key

    def clean_number(self) -> str:
        """Return the number and refuse a mismatch or another note's number."""
        number = self.cleaned_data["number"]
        _validate_note_number(number, self.instance.pk)
        return number


class ReversalForm(forms.Form):
    """The note a reversal needs."""

    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           widget=NOTE)


class FillForm(forms.Form):
    """A filling of an item from one of the open vessels of its
    substance. The amount, in the vessel's unit, may be left empty to
    take the proposal."""

    count = forms.IntegerField(label=_("Count"), min_value=1, widget=NUMERIC)
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])
    vessel = forms.ModelChoiceField(queryset=Vessel.objects.none(),
                                    label=_("Vessel"), empty_label="–",
                                    widget=searchable())
    amount = decimal_field(_("Amount taken"), required=False,
                           help_text=_("In the unit of the vessel; left "
                                       "empty, the proposed amount is "
                                       "taken."))
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           required=False, widget=NOTE)

    def __init__(self, *args: Any, item: Item, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        vessel = self.fields["vessel"]
        vessel.queryset = Vessel.objects.filter(
            batch__substance_id=item.article_id, amount__gt=0
            ).select_related(
                "batch__substance__article", "location__parent__parent"
            ).order_by("batch__date", "id")
        vessel.label_from_instance = vessel_label
        self.fields["date"].initial = timezone.localdate()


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


class CorrectionForm(forms.Form):
    """The count of one share of an item's containers after counting,
    with a note.

    The share is the one of unknown batch, which the empty choice of
    ``batch`` stands for and which is chosen by default, or one of the
    batches of ITEM's substance. Each choice shows the containers the
    item holds of it; a batch of another substance is refused at the
    batch.
    """

    count = forms.IntegerField(label=_("Count"), min_value=0, widget=NUMERIC)
    batch = forms.ModelChoiceField(
        queryset=Batch.objects.none(), required=False, label=_("Batch"),
        widget=searchable())
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           widget=NOTE)

    def __init__(self, *args: Any, item: Item, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        held = {stock.batch_id: stock.quantity
                for stock in BatchStock.objects.filter(item=item)}
        batch = self.fields["batch"]
        batch.queryset = Batch.objects.filter(
            substance_id=item.article_id).select_related("substance")
        batch.empty_label = f"{UNKNOWN} · {held.get(None, 0)}"
        batch.label_from_instance = lambda obj: \
            f"{obj} · {held.get(obj.pk, 0)}"
        self.fields["count"].initial = held.get(None, 0)
        self.fields["date"].initial = timezone.localdate()


class ConsumptionForm(forms.Form):
    """An entered consumption value of a quarter; left empty, it removes
    the quarter's value.

    FIXED, a pair of year and quarter, makes the form one for that
    quarter: its year and quarter are hidden fields, and a bound form
    takes them from FIXED whatever the data holds. STORED is the quarter's
    stored count, which the count starts at, or None.
    """

    year = forms.IntegerField(label=_("Year"), min_value=1, max_value=9999,
                              widget=NUMERIC)
    quarter = forms.TypedChoiceField(
        label=_("Quarter"), coerce=int,
        choices=[("", "")] + [(q, f"Q{q}") for q in range(1, 5)])
    count = forms.IntegerField(
        label=_("Count"), min_value=0, required=False, widget=NUMERIC,
        help_text=_("Left empty, the quarter's value is removed."))

    def __init__(self, *args: Any, fixed: tuple[int, int] | None = None,
                 stored: int | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["year"].initial = timezone.localdate().year
        if fixed is None:
            return
        pinned = {"year": fixed[0], "quarter": fixed[1]}
        for name, value in pinned.items():
            self.fields[name].widget = forms.HiddenInput()
            self.fields[name].initial = value
        self.fields["count"].initial = stored
        if self.is_bound:
            self.data = self.data.copy()
            for name, value in pinned.items():
                self.data[name] = str(value)


class EntryField(forms.CharField):
    """A lab notebook entry written ``<code>/<number>``, such as
    ``AE-2/8``. The cleaned value is the text stripped, empty for none;
    text that names no entry of a notebook the application has is an
    error at the field. Cleaning creates no entry."""

    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("label", _("Lab notebook"))
        kwargs.setdefault("required", False)
        kwargs.setdefault("max_length", 30)
        kwargs.setdefault("widget", forms.TextInput(attrs={
            "autocomplete": "off", "placeholder": "AE-2/8"}))
        kwargs.setdefault("help_text", _(
            "The entry the batch is written down in, as <code>/<number>; "
            "it is created when it is first named."))
        super().__init__(**kwargs)

    def clean(self, value: Any) -> str:
        """Return the entry VALUE names as text; refuse one that
        ``journal.entries.named`` refuses."""
        text = super().clean(value)
        if text:
            try:
                named(text)
            except ValidationError as error:
                raise forms.ValidationError(error.messages) from error
        return text


def number_holder(number: str, own: int | None = None) -> Batch | None:
    """Return the made batch other than the one with ID OWN that has
    NUMBER regardless of case, or None."""
    return Batch.objects.filter(
        source=Source.MADE, number_key=number.casefold()
    ).exclude(pk=own).first() if number else None


class BatchNumberConfirmation(BaseForm):
    """Require confirmation of a made batch number outside USER's format."""

    def __init__(self, *args: Any, user: Any = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.user = user
        self.number_warning = ""
        self.confirm_number_value = ""

    def is_valid(self) -> bool:
        """Require a valid submission and confirmation of any warning."""
        self.number_warning = ""
        self.confirm_number_value = ""
        if not super().is_valid():
            return False
        number = self.cleaned_data.get("number")
        source = self.cleaned_data.get("source", Source.MADE)
        if not number or source != Source.MADE:
            return True
        if isinstance(self, forms.ModelForm) and not self.has_changed():
            return True
        if number == (self.data.get("confirm_number") or "").strip():
            return True
        template = get_setting("batch_number_format", user=self.user)
        initials = getattr(self.user, "initials", "")
        if matches_number_format(template, number, initials=initials,
                                 allow_initials=True):
            return True
        example = format_example(template, initials=initials,
                                 allow_initials=True)
        if example is None:
            return True
        self.number_warning = _(
            "The batch number does not match the expected format "
            "(e.g. %(example)s). Save again to confirm."
        ) % {"example": example}
        self.confirm_number_value = number
        return False


class BatchForm(BatchNumberConfirmation, forms.Form):
    """A new batch of a substance named by its key, made in the lab
    unless the source chosen says bought. GOODS_RECEIPT fixes the source
    to bought and omits the source choice and the made-only fields.

    The amount, in the unit chosen, opens the batch's first vessel at
    the location given. NO_VESSEL omits the vessel fields for batches
    without a step. ARTICLES_ONLY requires a substance with an article.
    For a batch made by the task STEP the form
    holds the step as a hidden field and the step's journal entry, when
    the step names one, in a field that cannot be changed, and the
    amount, its yield, is required; its source is a hidden ``made`` and
    it has no bought-only fields.

    A bound form ignores the posted fields of the source not chosen
    (SOURCE_FIELDS), so they are neither validated nor saved.
    """

    SOURCE_FIELDS = {
        Source.MADE: ("number", "journal_entry"),
        Source.BOUGHT: ("supplier", "supplier_article_number",
                        "supplier_batch"),
    }
    mode_field = "source"
    mode_branches = tuple(SOURCE_FIELDS.items())
    sections = (
        (_("First vessel & notes"), ("date", "amount", "unit", "location",
                                     "note")),
    )
    rows = (
        ("number", "journal_entry"),
        ("supplier_article_number", "supplier_batch"),
        ("date", "amount", "unit"),
    )

    substance = SubstanceKeyField()
    source = forms.ChoiceField(label=_("Source"), choices=Source.choices,
                               required=False, initial=Source.MADE,
                               widget=forms.RadioSelect)
    number = forms.CharField(label=_("Batch"), max_length=30,
                             required=False)
    journal_entry = EntryField()
    date = forms.DateField(label=_("Date"), widget=DATE, required=False,
                           validators=[not_in_future])
    supplier = TermRecordField(Supplier, label=_("Supplier"))
    supplier_article_number = forms.CharField(
        label=_("Supplier's article no."), max_length=50, required=False)
    supplier_batch = forms.CharField(label=_("Supplier's batch"),
                                     max_length=50, required=False)
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           required=False, widget=NOTE)
    amount = decimal_field(
        _("Amount"), required=False,
        help_text=_("Opens the batch's first vessel."))
    unit = forms.ChoiceField(label=_("Unit"), choices=Unit.choices,
                             required=False)
    unit_pairs = {"amount": "unit"}
    location = place_field(
        _("Location"),
        help_text=_("Where the first vessel is stored; left empty for a "
                    "batch made by a step, the amount stays in its "
                    "flask."))

    def __init__(self, *args: Any, step: TaskStep | None = None,
                 suggestion: str | None = None, articles_only: bool = False,
                 no_vessel: bool = False, goods_receipt: bool = False,
                 substance_subdialog_url: str = "",
                 supplier_subdialog_url: str = "", **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if articles_only:
            self.fields["substance"] = SubstanceKeyField(articles_only=True)
        self.goods_receipt = goods_receipt
        if goods_receipt:
            for name in ("source", "number", "journal_entry"):
                del self.fields[name]
        elif step is not None:
            self.fields["source"].widget = forms.HiddenInput()
            self.fields["number"].width_hint = "code"
            mark_suggested(self, "number", suggestion)
            for name in self.SOURCE_FIELDS[Source.BOUGHT]:
                del self.fields[name]
        else:
            self.fields["number"].width_hint = "code"
            mark_suggested(self, "number", suggestion, clear_source="source",
                           clear_when=Source.BOUGHT)
            if self.is_bound:
                active = (self.data.get(self.add_prefix("source"))
                          or Source.MADE)
                if active in self.SOURCE_FIELDS:
                    for choice, names in self.SOURCE_FIELDS.items():
                        if choice != active:
                            self.data = self.data.copy()
                            for name in names:
                                self.data.pop(self.add_prefix(name), None)
        self.step = step
        self.fields["date"].initial = timezone.localdate()
        self.fields["unit"].initial = Unit.MG
        if step is None:
            if no_vessel:
                for name in ("amount", "unit", "location"):
                    del self.fields[name]
                self.sections = (("", ("date", "note")),)
            self.fields["substance"].subdialog_url = substance_subdialog_url
            self.fields["substance"].subdialog_label = _("New substance")
            self.fields["supplier"].subdialog_url = supplier_subdialog_url
            self.fields["supplier"].subdialog_label = _("New supplier")
            return
        self.fields["step"] = forms.IntegerField(
            widget=forms.HiddenInput, required=False, initial=step.pk)
        self.fields["amount"].help_text = _(
            "The yield. It waits in the batch's flask unless a location "
            "is given.")
        if step.journal_entry_id is not None:
            field = self.fields["journal_entry"]
            field.disabled = True
            field.initial = str(step.journal_entry)
            field.help_text = _("The entry of the step.")

    def clean_source(self) -> str:
        """Return the source chosen, ``made`` when none is."""
        return self.cleaned_data.get("source") or Source.MADE

    def clean(self) -> dict[str, Any]:
        """Check booking prerequisites before offering number confirmation."""
        cleaned = super().clean()
        if self.goods_receipt:
            cleaned["source"] = Source.BOUGHT
        if cleaned.get("source") == Source.MADE:
            number = cleaned.get("number")
            if number == "":
                self.add_error("number", _("A made batch needs a number."))
            if number and (holder := number_holder(number)) is not None:
                self.add_error("number", ValidationError(
                    _("Batch %(batch)s has this number."),
                    params={"batch": holder}))
        if self.step is not None:
            self._check_step(self.step, cleaned)
        self._check_amount(cleaned.get("amount"), cleaned.get("unit"))
        return cleaned

    def _check_step(self, step: TaskStep, data: dict[str, Any]) -> None:
        """Require an open task and a made batch of a product of STEP."""
        if data.get("source") == Source.BOUGHT:
            self.add_error("source", _(
                "A batch made by a task step is made in the lab."))
        substance = data.get("substance")
        if substance is not None and substance not in step.products():
            self.add_error("substance", ValidationError(
                _("Step %(position)s of task %(number)s does not make "
                  "%(substance)s."), params={
                    "position": step.position, "number": step.task.number,
                    "substance": substance.key}))
        if step.task.state not in OPEN:
            self.add_error("step", ValidationError(
                _("Task %(number)s is neither planned nor running."),
                params={"number": step.task.number}))

    def _check_amount(self, amount: Decimal | None, unit: str | None) -> None:
        """Check the opening amount and require a positive yield for a step."""
        if amount is None:
            if self.step is not None and "amount" not in self.errors:
                self.add_error("amount", _("Enter the yield."))
            return
        if not unit:
            if "unit" not in self.errors:
                self.add_error("unit", _("Choose the unit of the amount."))
            return
        base = to_base(amount, unit)
        if self.step is not None and base <= 0:
            self.add_error("amount", _("The yield must be above zero."))
        elif base < 0:
            self.add_error("amount", _("The amount may not be negative."))
        else:
            try:
                Vessel._meta.get_field("amount").clean(base, None)
            except ValidationError as error:
                self.add_error("amount", error)


class BatchEditForm(BatchNumberConfirmation, forms.ModelForm):
    """The fields of a batch that may change: for a made batch its
    number, journal entry and yield, for a bought one the supplier, the
    supplier's article number and the supplier's batch, and for both the
    date and the note.

    The yield is given in YIELD_UNIT; ``save`` stores it in that unit's
    base unit. A number another made batch has regardless of case is
    refused at the number.
    """

    journal_entry = EntryField()
    supplier = TermRecordField(Supplier, label=_("Supplier"))
    yield_amount = decimal_field(_("Yield"), required=False, min_value=0)
    yield_unit = forms.ChoiceField(label=_("Unit"), choices=Unit.choices,
                                   required=False)
    unit_pairs = {"yield_amount": "yield_unit"}

    class Meta:
        model = Batch
        fields = ["number", "supplier", "supplier_article_number",
                  "supplier_batch", "date", "note"]
        widgets = {"date": DATE, "note": NOTE}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        batch = self.instance
        if batch.source == Source.MADE:
            for name in ("supplier", "supplier_article_number",
                         "supplier_batch"):
                del self.fields[name]
            self.initial["journal_entry"] = str(batch.journal_entry) \
                if batch.journal_entry_id else ""
            self.initial["yield_amount"] = (
                (batch.yield_amount / FACTOR[batch.yield_unit]).normalize()
                if batch.yield_amount is not None else None)
            self.initial["yield_unit"] = batch.yield_unit or Unit.G
        else:
            for name in ("number", "journal_entry", "yield_amount",
                         "yield_unit"):
                del self.fields[name]
            if batch.supplier_id is not None:
                self.initial["supplier"] = batch.supplier.key

    def clean_number(self) -> str:
        """Return the number stripped; refuse one another made batch has
        regardless of case, naming that batch."""
        number = self.cleaned_data["number"].strip()
        holder = number_holder(number, self.instance.pk)
        if holder is not None:
            raise forms.ValidationError(
                _("Batch %(batch)s has this number."),
                params={"batch": holder})
        return number

    def clean(self) -> dict[str, Any]:
        """Set the yield of a made batch from the amount and unit
        entered, none for an empty amount; a submission that names
        neither field leaves the yield as it is. An amount without a
        unit is an error at the unit, and one that is not above zero an
        error at the amount."""
        cleaned = super().clean()
        if self.instance.source != Source.MADE or not (
                {"yield_amount", "yield_unit"} & set(self.data)):
            return cleaned
        amount = cleaned.get("yield_amount")
        unit = cleaned.get("yield_unit")
        if "yield_amount" in self.errors or "yield_unit" in self.errors:
            return cleaned
        if amount is None:
            self.instance.yield_amount, self.instance.yield_unit = None, ""
        elif not unit:
            self.add_error("yield_unit", _("Choose the unit of the yield."))
        elif amount <= 0 or to_base(amount, unit) <= 0:
            self.add_error("yield_amount", _("The yield must be above zero."))
        else:
            self.instance.yield_amount = to_base(amount, unit)
            self.instance.yield_unit = unit
        return cleaned

    def save(self, commit: bool = True) -> Batch:
        """Return the batch with the form's values; with COMMIT, save
        the form's fields of it and no other. The journal entry, given
        as text, is the entry ``journal.entries.entry_for`` returns."""
        batch = super().save(commit=False)
        if commit:
            fields = [name for name in self._meta.fields
                      if name in self.fields]
            if "journal_entry" in self.fields:
                text = self.cleaned_data["journal_entry"]
                batch.journal_entry = entry_for(text) if text else None
                fields.append("journal_entry")
            if batch.source == Source.MADE and (
                    {"yield_amount", "yield_unit"} & set(self.data)):
                fields += ["yield_amount", "yield_unit"]
            batch.save(update_fields=fields)
        return batch


class NewVesselForm(forms.Form):
    """A new stored vessel of a batch: its opening amount in the unit
    chosen, its location and its note."""

    amount = decimal_field(_("Amount"), min_value=0)
    unit = forms.ChoiceField(label=_("Unit"), choices=Unit.choices)
    unit_pairs = {"amount": "unit"}
    location = place_field(_("Location"))
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           required=False, widget=NOTE)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["unit"].initial = Unit.MG


class VesselSourceSelect(forms.Select):
    """A vessel select whose options carry their displayed units."""

    def create_option(self, name: str, value: Any, label: Any,
                      selected: bool, index: int, subindex: int | None = None,
                      attrs: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return the option with its vessel's unit as data-unit."""
        option = super().create_option(name, value, label, selected, index,
                                       subindex, attrs)
        if value:
            option["attrs"]["data-unit"] = value.instance.unit_label
        return option


class VesselSourceChoices(forms.models.ModelChoiceIterator):
    """List source vessels by shown substance name, batch date and ID."""

    def __iter__(self) -> Iterator[Any]:
        if self.field.empty_label is not None:
            yield "", self.field.empty_label
        for vessel in sorted(self.queryset, key=lambda vessel: (
                vessel.batch.substance.shown_name.casefold(),
                vessel.batch.date is None, vessel.batch.date or date.min,
                vessel.pk)):
            yield self.choice(vessel)


class VesselSourceField(forms.ModelChoiceField):
    """A searchable choice of an open vessel by its ID."""

    iterator = VesselSourceChoices

    def label_from_instance(self, obj: Vessel) -> str:
        """Return the substance name and vessel label for OBJ."""
        return f"{obj.batch.substance.shown_name} · {vessel_label(obj)}"


class VesselBatchField(forms.ModelChoiceField):
    """A choice of a batch by its ID, with its substance in the label."""

    def label_from_instance(self, obj: Batch) -> str:
        """Return the batch label and substance name for OBJ."""
        return f"{obj} · {obj.substance.shown_name}"


class VesselCreateForm(forms.Form):
    """A transfer into a new stored vessel or an opening of new stock.

    SCOPE set to bulk requires an article for the source or batch.
    MODE sets the initial mode when valid. Otherwise an open source
    makes transfer the default. Only fields of the chosen mode are
    validated.
    """

    TRANSFER = "transfer"
    OPENING = "opening"
    MODE_FIELDS = {TRANSFER: ("source", "date"), OPENING: ("batch", "unit")}
    mode_field = "mode"
    mode_branches = (
        (TRANSFER, ("source", "date")),
        (OPENING, ("batch",)),
    )
    sections = (
        (_("Target vessel"), ("amount", "unit", "location", "note")),
    )
    rows = (("amount", "location"),)

    mode = forms.ChoiceField(label=_("Mode"), choices=[
        (TRANSFER, _("Transfer from vessel / flask")),
        (OPENING, _("New stock for existing batch")),
    ], widget=forms.RadioSelect)
    source = VesselSourceField(
        queryset=Vessel.objects.none(), label=_("Source vessel"),
        required=False, empty_label="–",
        widget=searchable(VesselSourceSelect()))
    batch = VesselBatchField(
        queryset=Batch.objects.none(), label=_("Batch"), required=False,
        empty_label="–", widget=searchable())
    amount = decimal_field(_("Amount"))
    unit = forms.ChoiceField(label=_("Unit"), choices=Unit.choices,
                             required=False, initial=Unit.MG)
    unit_pairs = {"amount": "unit"}
    has_vessel_unit = True
    location = place_field(_("Location"))
    date = forms.DateField(label=_("Date"), widget=DATE, required=False,
                           validators=[not_in_future],
                           initial=timezone.localdate)
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           required=False, widget=NOTE)

    def __init__(self, *args: Any, scope: str = "", mode: str = "",
                 batch_subdialog_url: str = "", **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        sources = Vessel.objects.open().with_substance()
        batches = Batch.objects.select_related("substance")
        if scope == "bulk":
            sources = sources.filter(batch__substance__article__isnull=False)
            batches = batches.filter(substance__article__isnull=False)
        self.fields["source"].queryset = sources
        batch = self.fields["batch"]
        batch.queryset = batches.order_by(F("date").desc(nulls_last=True),
                                          "-pk")
        batch.subdialog_url = batch_subdialog_url
        batch.subdialog_label = _("New batch")
        if not self.is_bound:
            self.initial["mode"] = mode if mode in self.MODE_FIELDS else (
                self.TRANSFER if sources.exists() else self.OPENING)
        self.fields["unit"].show_when = ("mode", self.OPENING)
        active = self.mode_value
        for choice, names in self.MODE_FIELDS.items():
            if (self.is_bound and active in self.MODE_FIELDS
                    and active != choice):
                self.data = self.data.copy()
                for name in names:
                    self.data.pop(self.add_prefix(name), None)

    @property
    def mode_value(self) -> str:
        """Return the bound or initial mode as displayed by the form."""
        return str(self["mode"].value() or "")

    @property
    def transfer_unit_label(self) -> str:
        """Return the selected source's unit label, or an empty string."""
        if self.mode_value != self.TRANSFER:
            return ""
        try:
            source = self.fields["source"].to_python(self["source"].value())
        except ValidationError:
            return ""
        return str(source.unit_label) if source is not None else ""

    def clean(self) -> dict[str, Any]:
        """Require the active mode's fields and a nonnegative opening."""
        cleaned = super().clean()
        mode = cleaned.get("mode")
        for name in self.MODE_FIELDS.get(mode, ()):
            if name in cleaned and not cleaned[name]:
                self.add_error(name, ValidationError(
                    self.fields[name].error_messages["required"],
                    code="required"))
        amount = cleaned.get("amount")
        if mode == self.OPENING and amount is not None and amount < 0:
            self.add_error("amount", _("The amount may not be negative."))
        return cleaned


class StepField(forms.ModelChoiceField):
    """A choice among the steps of the tasks that are planned or
    running, each shown as its task's number and product and the step's
    label (``TaskStep.label``), marked as a searchable choice."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(
            queryset=TaskStep.objects.filter(
                task__cancelled=False, task__failed=False,
                task__ended__isnull=True).select_related(
                    "task__substance", "entry__procedure").order_by(
                        "task_id", "position"),
            **kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: Any) -> str:
        task = obj.task
        return f"{task.number} {task.substance.shown_name} · {obj.label}"


class WithdrawalForm(forms.Form):
    """An amount taken from a vessel into a step of a task that is
    planned or running, in the vessel's unit."""

    step = StepField(label=_("Task step"), empty_label="–")
    amount = decimal_field(_("Amount taken"))
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["date"].initial = timezone.localdate()


class DisposalForm(forms.Form):
    """An amount to dispose of in the flask's unit, with a date and reason."""

    amount = decimal_field(_("Amount"))
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])
    note = forms.CharField(label=_("Reason"), widget=NOTE)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["date"].initial = timezone.localdate()


class TransferForm(forms.Form):
    """A transfer of an amount, in the unit of the source vessel, into a
    stored vessel of the same batch chosen in TARGET, or into a new
    vessel at LOCATION. Exactly one of the two is given."""

    amount = decimal_field(_("Amount"))
    target = forms.ModelChoiceField(
        queryset=Vessel.objects.none(), required=False,
        label=_("Target vessel"), empty_label="–", widget=searchable())
    location = place_field(_("Location of a new vessel"))
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           required=False, widget=NOTE)

    def __init__(self, *args: Any, source: Vessel, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        target = self.fields["target"]
        target.queryset = Vessel.objects.filter(
            batch_id=source.batch_id, flask=False).exclude(
                pk=source.pk).select_related(
                    "batch", "location__parent__parent").order_by("id")
        target.label_from_instance = vessel_label
        self.fields["date"].initial = timezone.localdate()

    def clean(self) -> dict[str, Any]:
        """Refuse a transfer that names neither a target vessel nor a
        location, and one that names both."""
        cleaned = super().clean()
        if "target" in self.errors or "location" in self.errors:
            return cleaned
        if cleaned.get("target") is None and not cleaned.get("location"):
            self.add_error("target", _(
                "Choose a vessel, or enter the location of a new one."))
        elif cleaned.get("target") is not None and cleaned.get("location"):
            self.add_error("location", _(
                "Leave the location empty when a vessel is chosen."))
        return cleaned


class VesselEditForm(MetadataForm):
    """The fields of a vessel that may change: its location, its note
    and, for a vessel of a bought batch, the day it was opened, empty
    for a sealed one and never after today."""

    location = place_field(_("Location"))

    class Meta:
        model = Vessel
        fields = ["location", "opened_on", "note"]
        widgets = {"opened_on": DATE, "note": NOTE}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance.location_id is not None:
            self.initial["location"] = self.instance.location.key
        if self.instance.batch.source != Source.BOUGHT:
            del self.fields["opened_on"]
        else:
            self.fields["opened_on"].validators.append(not_in_future)

    def save(self, commit: bool = True) -> Any:
        """Return the vessel with the form's values; with COMMIT, save
        the fields the form offers and no other."""
        vessel = forms.ModelForm.save(self, commit=False)
        if commit:
            vessel.save(update_fields=list(self.fields))
        return vessel


class VesselCorrectionForm(forms.Form):
    """A vessel's amount after weighing, in its unit, with a note."""

    amount = decimal_field(_("Amount"), min_value=0)
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])
    note = forms.CharField(label=pgettext_lazy("inventory", "Note"),
                           widget=NOTE)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["date"].initial = timezone.localdate()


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
