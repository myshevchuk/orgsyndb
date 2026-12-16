"""The forms of batches and the checks of their numbers."""

from decimal import Decimal
from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseForm
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from inventory.figures import to_base
from inventory.forms.common import DATE, NOTE, mark_suggested, place_field
from inventory.models import (FACTOR, Batch, Source, Supplier, Unit, Vessel,
                              not_in_future)
from inventory.numbering import format_example, matches_number_format
from journal.entries import entry_for, named
from orgsyndb_web.forms import PostedData
from orgsyndb_web.lab_settings import get_setting
from registry.forms import SubstanceField, decimal_field
from tasks.models import OPEN_STATES, Task
from vocabulary.forms import TermRecordField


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


class BatchForm(PostedData, BatchNumberConfirmation, forms.Form):
    """A new batch of a substance named by its ID, made in the lab
    unless the source chosen says bought. GOODS_RECEIPT fixes the source
    to bought and omits the source choice and the made-only fields.

    The amount, in the unit chosen, opens the batch's first vessel at
    the location given. NO_VESSEL omits the vessel fields for batches
    without a run. ARTICLES_ONLY requires a substance with an article.
    For a batch made by the order RUN the form
    holds the run as a hidden field and the run's journal entry, when
    the run names one, in a field that cannot be changed, and the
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

    substance = SubstanceField()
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
                    "batch made by a run, the amount stays in its "
                    "flask."))

    def __init__(self, *args: Any, run: Task | None = None,
                 suggestion: str | None = None, articles_only: bool = False,
                 no_vessel: bool = False, goods_receipt: bool = False,
                 substance_subdialog_url: str = "",
                 supplier_subdialog_url: str = "", **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if articles_only:
            self.fields["substance"] = SubstanceField(articles_only=True)
        self.goods_receipt = goods_receipt
        if goods_receipt:
            for name in ("source", "number", "journal_entry"):
                del self.fields[name]
        elif run is not None:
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
                            self.drop_posted(names)
        self.run = run
        self.fields["date"].initial = timezone.localdate()
        self.fields["unit"].initial = Unit.MG
        if run is None:
            if no_vessel:
                for name in ("amount", "unit", "location"):
                    del self.fields[name]
                self.sections = (("", ("date", "note")),)
            self.fields["substance"].subdialog_url = substance_subdialog_url
            self.fields["substance"].subdialog_label = _("New substance")
            self.fields["supplier"].subdialog_url = supplier_subdialog_url
            self.fields["supplier"].subdialog_label = _("New supplier")
            return
        self.fields["run"] = forms.IntegerField(
            widget=forms.HiddenInput, required=False, initial=run.pk)
        self.fields["amount"].help_text = _(
            "The yield. It waits in the batch's flask unless a location "
            "is given.")
        if run.journal_entry_id is not None:
            field = self.fields["journal_entry"]
            field.disabled = True
            field.initial = str(run.journal_entry)
            field.help_text = _("The entry of the run.")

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
        if self.run is not None:
            self._check_run(self.run, cleaned)
        self._check_amount(cleaned.get("amount"), cleaned.get("unit"))
        return cleaned

    def _check_run(self, run: Task, data: dict[str, Any]) -> None:
        """Require an open order and a made batch of a product of RUN."""
        stage = run.stage
        if data.get("source") == Source.BOUGHT:
            self.add_error("source", _(
                "A batch made by a run is made in the lab."))
        substance = data.get("substance")
        if substance is not None and substance not in stage.products():
            self.add_error("substance", ValidationError(
                _("Stage %(position)s of order %(number)s does not make "
                  "%(substance)s."), params={
                    "position": stage.position, "number": run.order.number,
                    "substance": substance}))
        if run.order.state not in OPEN_STATES:
            self.add_error("run", ValidationError(
                _("Order %(number)s is neither planned nor running."),
                params={"number": run.order.number}))

    def _check_amount(self, amount: Decimal | None, unit: str | None) -> None:
        """Validate the amount and require a positive yield for a run."""
        if amount is None:
            if self.run is not None and "amount" not in self.errors:
                self.add_error("amount", _("Enter the yield."))
            return
        if not unit:
            if "unit" not in self.errors:
                self.add_error("unit", _("Choose the unit of the amount."))
            return
        base = to_base(amount, unit)
        if self.run is not None and base <= 0:
            self.add_error("amount", _("The yield must be above zero."))
        elif base < 0:
            self.add_error("amount", _("The amount may not be negative."))
        else:
            try:
                Vessel._meta.get_field("amount").clean(base, None)
            except ValidationError as error:
                self.add_error("amount", error)


class UniqueBatchNumber:
    """Validate a batch number on a form bound to a batch."""

    cleaned_data: dict[str, Any]
    instance: Batch

    def clean_number(self) -> str:
        """Return the stripped number or raise ValidationError.

        The error names the other made batch with the same number
        regardless of case.
        """
        number = self.cleaned_data["number"].strip()
        holder = number_holder(number, self.instance.pk)
        if holder is not None:
            raise ValidationError(
                _("Batch %(batch)s has this number."),
                params={"batch": holder})
        return number


class BatchEditForm(UniqueBatchNumber, BatchNumberConfirmation,
                    forms.ModelForm):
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
                self.initial["supplier"] = batch.supplier_id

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
