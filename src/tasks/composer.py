"""The form that appends a stage to an order."""

from typing import Any

from django import forms
from django.db.models import Prefetch
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from collection.models import EntrySubstance, Procedure, ScopeEntry
from orgsyndb_web.forms import PostedData
from tasks.models import Order, Stage

PROCEDURE = "procedure"
FREE = "free"


class ProcedureChoice(forms.ModelChoiceField):
    """Offer active procedures by ID and title."""

    def label_from_instance(self, obj: Procedure) -> str:
        """Return the ID and, when available, the title of OBJ."""
        title = obj.shown_title
        return f"{obj.key} · {title}" if title else obj.key


class EntryChoice(forms.ModelChoiceField):
    """Offer scope entries by position and the substances they connect."""

    def label_from_instance(self, obj: ScopeEntry) -> str:
        """Return OBJ's position and its substrates and products by name."""
        label = _("Entry %(number)s") % {"number": obj.position}
        substrates = " + ".join(row.substance.shown_name
                                for row in obj.substrates)
        products = " + ".join(row.substance.shown_name for row in obj.products)
        return f"{label} · {substrates or '–'} → {products or '–'}"


class StageNameForm(forms.Form):
    """Validate the optional name of a free stage."""

    name = Stage._meta.get_field("name").formfield(
        label=pgettext_lazy("stage composer", "Name"))


class StageComposerForm(PostedData, StageNameForm):
    """Validate a procedure entry or the optional name of a free stage."""

    mode = forms.ChoiceField(
        choices=((PROCEDURE, _("From procedure")), (FREE, _("Free stage"))),
        initial=PROCEDURE, widget=forms.RadioSelect)
    procedure = ProcedureChoice(
        queryset=Procedure.objects.filter(withdrawn=False)
        .prefetch_related("revisions"),
        to_field_name="key", label=_("Procedure"), empty_label="–",
        error_messages={"invalid_choice": _("Choose an active procedure."),
                        "required": _("Choose an active procedure.")})
    entry = EntryChoice(
        queryset=ScopeEntry.objects.none(), label=_("Scope entry"),
        empty_label="–", error_messages={
            "invalid_choice": _("Choose an active entry of the procedure."),
            "required": _("Choose an active entry of the procedure."),
        })
    def __init__(self, order: Order, data: Any = None,
                 *, procedure: str | None = None,
                 mode: str = PROCEDURE) -> None:
        super().__init__(data, initial={"procedure": procedure,
                                        "mode": mode},
                         auto_id="stage-composer-%s",
                         use_required_attribute=False)
        if self.is_bound:
            self.drop_posted(("procedure", "entry")
                             if self.data.get("mode") == FREE else ("name",))
            procedure = self.initial["procedure"] = self.data.get(
                "procedure")
        if self["mode"].value() == FREE:
            self.fields["procedure"].required = False
            self.fields["entry"].required = False
        self.fields["procedure"].widget.attrs.update({
            "hx-get": reverse("stage_entries", args=[order.number]),
            "hx-target": "#stage-composer-entry-field",
            "hx-swap": "outerHTML",
            "data-dialog-dependent": "",
        })
        if procedure:
            self.fields["entry"].queryset = ScopeEntry.objects.filter(
                procedure__key=procedure, procedure__withdrawn=False,
                withdrawn=False).prefetch_related(Prefetch(
                    "substances",
                    queryset=EntrySubstance.objects.select_related(
                        "substance")))
