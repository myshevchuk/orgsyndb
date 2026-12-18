"""The forms of vessels: creating one, withdrawing from it, disposing
of it, transferring between vessels, editing and correcting one."""

from collections.abc import Iterator
from datetime import date
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from collection.models import EntrySubstance, Role
from inventory.forms.common import (DATE, NOTE, MetadataForm, place_field,
                                    vessel_label)
from inventory.models import (Batch, Source, Unit, Vessel, VesselQuerySet,
                              not_in_future)
from orgsyndb_web.forms import PostedData
from registry.forms import decimal_field
from tasks.models import Task, TaskKind
from vocabulary.forms import searchable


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


class VesselCreateForm(PostedData, forms.Form):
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
                self.drop_posted(names)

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


class RunField(forms.ModelChoiceField):
    """A searchable choice among runs of planned or running orders."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(
            queryset=Task.objects.filter(
                kind=TaskKind.RUN,
                order__cancelled=False, order__failed=False,
                order__ended__isnull=True).with_run_numbers().select_related(
                    "order__substance", "stage__entry__procedure").order_by(
                        "order_id", "stage__position", "position", "pk"),
            **kwargs)
        searchable(self.widget)

    @staticmethod
    def label_from_instance(obj: Task) -> str:
        order = obj.order
        return (f"{order.number} {order.substance.shown_name} · "
                f"{obj.run_context}")


class WithdrawalAmountForm(forms.Form):
    """Validate the amount and date of a withdrawal."""

    amount = decimal_field(_("Amount taken"))
    date = forms.DateField(label=_("Date"), widget=DATE,
                           validators=[not_in_future])

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["date"].initial = timezone.localdate()


class WithdrawalForm(WithdrawalAmountForm):
    """Choose the run receiving a withdrawal from a fixed vessel."""

    field_order = ("run", "amount", "date")
    run = RunField(label=_("Run"), empty_label="–")


class RunWithdrawalForm(WithdrawalAmountForm):
    """Choose the source vessel for a withdrawal into a fixed run."""

    vessel = forms.ModelChoiceField(
        queryset=Vessel.objects.none(), label=_("Vessel"),
        error_messages={"invalid_choice": _(
            "Choose a vessel offered for this run.")})

    def __init__(self, *args: Any, run: Task, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["vessel"].queryset = self.offered_vessels(run)

    @staticmethod
    def offered_vessels(run: Task) -> VesselQuerySet:
        """Return the open vessels the stage of RUN can withdraw from."""
        vessels = Vessel.objects.open().with_substance()
        if run.stage.entry_id:
            substrates = EntrySubstance.objects.filter(
                entry_id=run.stage.entry_id, role=Role.SUBSTRATE
            ).values("substance_id")
            vessels = vessels.filter(batch__substance_id__in=substrates)
        return vessels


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
            self.initial["location"] = self.instance.location_id
        if self.instance.batch.source != Source.BOUGHT:
            del self.fields["opened_on"]
        else:
            self.fields["opened_on"].validators.append(not_in_future)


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
