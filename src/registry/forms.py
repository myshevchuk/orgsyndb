"""The forms of the registry's substances, and the field by which other
forms name a substance."""

from functools import partial
from typing import Any

from django import forms
from django.db import transaction
from django.db.models import Q
from django.db.models.functions import Lower, Trim
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext_lazy as _

from inventory.models import plain
from registry import structures
from registry.models import Substance, SubstanceClass, substance_id
from vocabulary.forms import TermChoiceField, TermsChoiceField
from vocabulary.models import ChemicalClass, Group, german

# The largest structure file the substance form takes, in bytes: 1 MB.
MOLFILE_LIMIT = 1_000_000


def substance_choices(
    *, exclude_articles: bool = False, articles_only: bool = False,
) -> list[tuple[str, str]]:
    """Return choices by shown name, case-insensitive, then by ID.

    EXCLUDE_ARTICLES skips substances with an article.
    ARTICLES_ONLY skips substances without one.
    """
    use_de = german()
    substances = Substance.objects.all()
    if exclude_articles:
        substances = substances.filter(article__isnull=True)
    if articles_only:
        substances = substances.filter(article__isnull=False)
    rows = [
        (pk, name_de if use_de and name_de else name, article_number)
        for pk, name, name_de, article_number in
        substances.values_list(
            "pk", "name", "name_de", "article__article_number")
    ]
    rows.sort(key=lambda row: (row[1].casefold(), row[0]))
    return [
        (str(pk), " · ".join(
            part for part in (shown, number, f"ID {pk}") if part))
        for pk, shown, number in rows]


class SubstanceSelect(forms.Select):
    """A drop-down list of substances whose non-empty options carry
    their substance's ID as ``data-substance``. LAB_MADE_IDS also
    gives the matching options a ``data-lab-made`` marker.
    """

    def __init__(self, *args: Any, lab_made_ids: set[str] | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.lab_made_ids = frozenset(lab_made_ids or ())

    def use_required_attribute(self, initial: Any) -> bool:
        """Return whether ``required`` applies without evaluating the
        choices; the list always starts with an empty option."""
        return super(forms.Select, self).use_required_attribute(initial)

    def create_option(self, name: str, value: Any, label: Any,
                      selected: bool, index: int, subindex: int | None = None,
                      attrs: dict[str, Any] | None = None
                      ) -> dict[str, Any]:
        """Add the substance ID and any lab-made marker to the option."""
        option = super().create_option(name, value, label, selected, index,
                                       subindex, attrs)
        if value:
            option["attrs"]["data-substance"] = str(value)
            if str(value) in self.lab_made_ids:
                option["attrs"]["data-lab-made"] = "1"
        return option


class SubstanceField(forms.CharField):
    """A choice of a substance by its ID.

    The choices are searchable and ordered by shown name regardless of
    case. With EXCLUDE_ARTICLES, the field omits and refuses substances
    with an article. With ARTICLES_ONLY, it requires one. LAB_MADE_IDS
    marks picker options for display without restricting validation.
    The cleaned value is the substance, or None for an empty optional
    field. An unknown ID is an error at the field.
    """

    def __init__(self, *, exclude_articles: bool = False,
                 articles_only: bool = False,
                 lab_made_ids: set[str] | None = None,
                 **kwargs: Any) -> None:
        self.exclude_articles = exclude_articles
        self.articles_only = articles_only
        kwargs.setdefault("label", _("Substance"))
        kwargs.setdefault("max_length", 100)
        kwargs.setdefault("widget", SubstanceSelect(
            attrs={"data-controller": "searchable-choice"},
            choices=partial(self.choices, exclude_articles, articles_only),
            lab_made_ids=lab_made_ids))
        super().__init__(**kwargs)
        if lab_made_ids:
            self.widget.attrs["data-substance-filter-target"] = "select"

    @staticmethod
    def choices(exclude_articles: bool, articles_only: bool
                ) -> list[tuple[str, str]]:
        """Return the matching choices preceded by a blank option."""
        return [("", ""), *substance_choices(
            exclude_articles=exclude_articles, articles_only=articles_only)]

    def prepare_value(self, value: Any) -> Any:
        """Return the ID of a substance as text, or VALUE unchanged."""
        if isinstance(value, Substance):
            return str(value.pk) if value.pk is not None else ""
        if isinstance(value, int):
            return str(value)
        return super().prepare_value(value)

    def has_changed(self, initial: Any, data: Any) -> bool:
        """Compare a posted ID with the ID shown for INITIAL."""
        return super().has_changed(self.prepare_value(initial), data)

    def clean(self, value: Any) -> Substance | None:
        """Return the substance with ID VALUE, or None for an empty choice.

        Refuse an unknown ID or a substance excluded by the field.
        """
        value = super().clean(value)
        if not value:
            return None
        found = Substance.objects.filter(pk=substance_id(value)).first()
        if found is None:
            raise forms.ValidationError(
                _("No substance has the ID %(id)s."),
                code="invalid_choice", params={"id": value})
        if self.exclude_articles and hasattr(found, "article"):
            raise forms.ValidationError(
                _("This substance already has an article."),
                code="invalid_choice")
        if self.articles_only and not hasattr(found, "article"):
            raise forms.ValidationError(
                _("This substance has no article."), code="invalid_choice")
        return found


def decimal_field(label: Any, **kwargs: Any) -> forms.DecimalField:
    """Return a decimal field that reads and shows the decimal separator
    of the active language and accepts a decimal point too."""
    kwargs.setdefault("max_digits", 18)
    return forms.DecimalField(label=label, localize=True,
                              widget=forms.TextInput(
                                  attrs={"inputmode": "decimal"}),
                              **kwargs)


class SubstanceForm(forms.ModelForm):
    """A substance with its chemical classes, at least one of them.

    The inventory group and the classes are offered in the order of their
    vocabularies' pages. Saving replaces the substance's classes by
    those chosen.

    The structure is a molfile chosen as a file, which replaces the
    substance's molfile with its line endings made LF; on the form of a
    substance with a molfile, the box ``remove_structure`` removes it
    instead. With neither, the molfile stays. A file larger than
    ``MOLFILE_LIMIT`` bytes, not UTF-8 text, or one RDKit cannot draw
    or derive a positive mass from, and a file chosen with the remove
    box checked, are errors at ``molfile``. While a structure is kept
    or given, the formula and mass come from it. The override allows
    a typed mass and a structure with no positive mass. A save that
    introduces a shared name, CAS number or formula requires confirmation.
    """

    tracks_structure = True
    pending_molfile = ""

    group = TermChoiceField(queryset=Group.objects.all(),
                            label=_("Inventory group"), empty_label="–")
    chemical_classes = TermsChoiceField(
        queryset=ChemicalClass.objects.all(), label=_("Chemical classes"),
        widget=forms.SelectMultiple(
            attrs={"data-controller": "searchable-choice"}),
        error_messages={"required": _("Choose at least one class.")})
    mw = decimal_field(_("Molar mass"), required=False, max_digits=10,
                       decimal_places=3, help_text=_("In g/mol."))
    molfile = forms.FileField(label=_("Structure (molfile)"),
                              required=False, widget=forms.FileInput)
    remove_structure = forms.BooleanField(label=_("Remove structure"),
                                          required=False)

    class Meta:
        model = Substance
        fields = ["name", "name_de", "short_name", "group", "formula",
                  "mw", "mw_override", "smiles", "cas", "note", "molfile"]
        widgets = {"smiles": forms.TextInput,
                   "note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.has_stored_structure = bool(self.instance.molfile)
        if not self.has_stored_structure:
            del self.fields["remove_structure"]
        if self.instance.pk is not None:
            if self.instance.mw is not None:
                self.initial["mw"] = plain(self.instance.mw)
            self.initial["chemical_classes"] = list(
                self.instance.chemical_classes.values_list("pk", flat=True))
        order = ["name", "name_de", "short_name", "group",
                 "chemical_classes", "formula", "mw", "smiles", "cas",
                 "note", "molfile", "remove_structure", "mw_override"]
        self.order_fields(order)

        self.removing_structure = (self.has_stored_structure
                                   and bool(self["remove_structure"].value()))
        has_upload = self.is_bound and bool(
            self["molfile"].data or self._pending())
        has_structure = (has_upload or self.has_stored_structure) \
            and not self.removing_structure
        override = has_structure and bool(self["mw_override"].value())
        self.fields["formula"].disabled = has_structure
        self.fields["mw"].disabled = has_structure and not override
        self.fields["mw_override"].disabled = not has_structure
        for name in ("formula", "mw"):
            self.fields[name].structure_help = _("From the structure")
        for name in ("formula", "mw", "molfile", "remove_structure",
                     "mw_override"):
            if name in self.fields:
                self.fields[name].widget.attrs[
                    "data-structure-values-target"] = name

        if self.is_bound and self.removing_structure:
            missing = [name for name in ("formula", "mw")
                       if self.add_prefix(name) not in self.data]
            if missing:
                self.data = self.data.copy()
                for name in missing:
                    self.data[self.add_prefix(name)] = (
                        self.initial.get(name) or "")

    def clean_molfile(self) -> str:
        """Return the chosen file as LF text or the retained structure.

        Return an empty string when the structure is removed or absent.
        Refuse an empty file, a file larger than MOLFILE_LIMIT bytes,
        invalid UTF-8, or a file chosen while the remove box is checked.
        """
        chosen = self.cleaned_data.get("molfile")
        if chosen is None and not self.removing_structure:
            pending = self._pending()
            if len(pending.encode("utf-8")) > MOLFILE_LIMIT:
                raise forms.ValidationError(
                    _("The file is larger than 1 MB."), code="too_large")
            if pending:
                return structures.lf(pending)
        if chosen is None or isinstance(chosen, str):
            return "" if self.removing_structure else chosen or ""
        if self.removing_structure:
            raise forms.ValidationError(
                _("Choose a file or remove the structure, not both."),
                code="conflict")
        if chosen.size > MOLFILE_LIMIT:
            raise forms.ValidationError(
                _("The file is larger than 1 MB."), code="too_large")
        try:
            text = structures.lf(b"".join(chosen.chunks()).decode(
                "utf-8-sig"))
        except UnicodeDecodeError as error:
            raise forms.ValidationError(
                _("The file is not UTF-8 text."), code="encoding") \
                from error
        if not text:
            raise forms.ValidationError(structures.refusal(text),
                                        code="invalid")
        return text

    def _pending(self) -> str:
        """Return the structure text a duplicate warning carried over from
        an earlier post, or an empty string."""
        return self.data.get(self.add_prefix("pending_molfile"), "") \
            if self.is_bound else ""

    def _post_clean(self) -> None:
        """Require confirmation for duplicates after model validation.

        While the warning shows, ``pending_molfile`` holds a newly given
        structure, which the shown form posts back since a browser does
        not keep a chosen file.
        """
        stored = (self.instance.name, self.instance.name_de,
                  self.instance.cas, self.instance.formula)
        stored_molfile = self.instance.molfile
        super()._post_clean()
        if self.errors:
            return
        confirm = forms.BooleanField(label=_("Save anyway"), required=False)
        if confirm.widget.value_from_datadict(
                self.data, self.files, self.add_prefix("save_anyway")):
            return
        matches = self._duplicates(stored)
        if matches:
            self.fields["save_anyway"] = confirm
            if self.instance.molfile != stored_molfile:
                self.pending_molfile = self.instance.molfile
            links = format_html_join(
                "", '<li><a href="{}">{} · ID {}</a> ({})</li>',
                ((reverse("substance", args=[found.pk]), found.shown_name,
                  found.pk, ", ".join(str(label) for label in labels))
                 for found, labels in matches))
            self.add_error(None, format_html(
                "{}<ul>{}</ul>", _("Possible duplicate"), links))

    def _duplicates(
        self, stored: tuple[str, str, str, str],
    ) -> list[tuple[Substance, list[Any]]]:
        """Return each match and its shared values changed from STORED."""
        record = self.instance
        old_name, old_name_de, old_cas, old_formula = stored
        names = {
            name.strip().casefold()
            for name, old in ((record.name, old_name),
                              (record.name_de, old_name_de))
            if name.strip().casefold() != old.strip().casefold()
        } - {""}
        cas = record.cas if record.cas != old_cas else ""
        formula = (structures.derived(record.molfile)[0] if record.molfile
                   else record.formula)
        if formula == old_formula:
            formula = ""
        if not (names or cas or formula):
            return []

        lower_names = {
            name.strip().lower()
            for name, old in ((record.name, old_name),
                              (record.name_de, old_name_de))
            if name.strip().casefold() != old.strip().casefold()
        } - {""}
        condition = Q()
        if lower_names:
            condition |= (Q(_norm_name__in=lower_names)
                          | Q(_norm_name_de__in=lower_names))
        if cas:
            condition |= Q(cas=cas)
        if formula:
            condition |= Q(formula=formula)
        others = Substance.objects.exclude(pk=record.pk)
        if lower_names:
            others = others.annotate(
                _norm_name=Lower(Trim("name")),
                _norm_name_de=Lower(Trim("name_de")))
        others = others.filter(condition).only(
            "name", "name_de", "cas", "formula")
        matches = []
        for found in others:
            labels = []
            if names.intersection((found.name.strip().casefold(),
                                   found.name_de.strip().casefold())):
                labels.append(_("Name"))
            if cas and cas == found.cas:
                labels.append(_("CAS number"))
            if formula and formula == found.formula:
                labels.append(_("Formula"))
            if labels:
                matches.append((found, labels))
        return matches

    def save(self, commit: bool = True) -> Substance:
        """Return the substance with the form's values and its molfile
        replaced or removed as the form chose; with COMMIT, save it with
        exactly the classes checked, which draws its structure."""
        substance = super().save(commit=False)
        if commit:
            with transaction.atomic():
                substance.save()
                chosen = set(self.cleaned_data["chemical_classes"])
                substance.classes.exclude(
                    chemical_class__in=chosen).delete()
                held = set(substance.chemical_classes.all())
                for term in sorted(chosen - held, key=lambda term: term.pk):
                    SubstanceClass.objects.create(substance=substance,
                                                  chemical_class=term)
        return substance
