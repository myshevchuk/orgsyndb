"""The forms of items: creating and editing one, filling it,
correcting its count and entering its consumption."""

from decimal import Decimal
from typing import Any

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from inventory.forms.articles import ArticleField
from inventory.forms.common import (DATE, NOTE, NUMERIC, STOCKED_ON_HELP,
                                    UNKNOWN, BatchField, MetadataForm,
                                    place_field, vessel_label)
from inventory.models import Batch, BatchStock, Item, Vessel, not_in_future
from orgsyndb_web.forms import PostedData
from registry.forms import decimal_field
from vocabulary.forms import searchable


class ItemForm(forms.ModelForm):
    """A new item of an existing article with its opening count.

    The size must be above zero and have at most three decimal places.
    The count is of the chosen batch of the article's substance, or of
    unknown batch when no batch is chosen.
    """

    article = ArticleField()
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
            self.initial["place"] = self.instance.place_id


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


class ConsumptionForm(PostedData, forms.Form):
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
            self.set_posted({name: str(value)
                             for name, value in pinned.items()})
