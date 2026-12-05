"""The forms of the registry's substances, and the field by which other
forms name a substance."""

from functools import partial
from typing import Any

from django import forms
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from inventory.models import plain
from registry import structures
from registry.models import Substance, SubstanceClass
from vocabulary.forms import TermChoiceField, TermsChoiceField
from vocabulary.models import ChemicalClass, Group, german

# The largest structure file the substance form takes, in bytes: 1 MB.
MOLFILE_LIMIT = 1_000_000


def _substance_choices(
    exclude_articles: bool, articles_only: bool,
) -> list[tuple[str, str]]:
    """Return substance choices ordered by shown name, with an empty
    choice first. EXCLUDE_ARTICLES skips substances with an article.
    ARTICLES_ONLY skips substances without one.
    """
    use_de = german()
    substances = Substance.objects.all()
    if exclude_articles:
        substances = substances.filter(article__isnull=True)
    if articles_only:
        substances = substances.filter(article__isnull=False)
    rows = [
        (key, name_de if use_de and name_de else name, article_number)
        for key, name, name_de, article_number in
        substances.values_list(
            "key", "name", "name_de", "article__article_number")
    ]
    rows.sort(key=lambda row: (row[1].casefold(), row[0]))
    return [("", ""), *(
        (key, " · ".join(part for part in (shown, number, key) if part))
        for key, shown, number in rows)]


class SubstanceSelect(forms.Select):
    """A drop-down list of substances whose non-empty options carry
    their substance's key as ``data-substance``. LAB_MADE_KEYS also
    gives the matching options a ``data-lab-made`` marker.
    """

    def __init__(self, *args: Any, lab_made_keys: set[str] | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.lab_made_keys = frozenset(lab_made_keys or ())

    def use_required_attribute(self, initial: Any) -> bool:
        """Return whether ``required`` applies without evaluating the
        choices; the list always starts with an empty option."""
        return super(forms.Select, self).use_required_attribute(initial)

    def create_option(self, name: str, value: Any, label: Any,
                      selected: bool, index: int, subindex: int | None = None,
                      attrs: dict[str, Any] | None = None
                      ) -> dict[str, Any]:
        """Return the option with its key and, where marked, its lab origin."""
        option = super().create_option(name, value, label, selected, index,
                                       subindex, attrs)
        if value:
            option["attrs"]["data-substance"] = str(value)
            if str(value) in self.lab_made_keys:
                option["attrs"]["data-lab-made"] = "1"
        return option


class SubstanceKeyField(forms.CharField):
    """A choice of a substance by its key.

    The choices are searchable and ordered by shown name regardless of
    case. With EXCLUDE_ARTICLES, the field omits and refuses substances
    with an article. With ARTICLES_ONLY, it requires one. LAB_MADE_KEYS
    marks picker options for display without restricting validation.
    The cleaned value is the substance, or None for an empty optional
    field. An unknown key is an error at the field.
    """

    def __init__(self, *, exclude_articles: bool = False,
                 articles_only: bool = False,
                 lab_made_keys: set[str] | None = None,
                 **kwargs: Any) -> None:
        self.exclude_articles = exclude_articles
        self.articles_only = articles_only
        kwargs.setdefault("label", _("Substance"))
        kwargs.setdefault("max_length", 100)
        kwargs.setdefault("widget", SubstanceSelect(
            attrs={"data-controller": "searchable-choice"},
            choices=partial(_substance_choices, exclude_articles,
                            articles_only),
            lab_made_keys=lab_made_keys))
        super().__init__(**kwargs)
        if lab_made_keys:
            self.widget.attrs["data-substance-filter-target"] = "select"

    def prepare_value(self, value: Any) -> Any:
        """Return VALUE as the field shows it: a substance, or the ID of
        one, by its key, and any other value as it is."""
        if isinstance(value, Substance):
            return value.key
        if isinstance(value, int):
            return Substance.objects.filter(pk=value).values_list(
                "key", flat=True).first() or ""
        return super().prepare_value(value)

    def clean(self, value: Any) -> Substance | None:
        """Return the substance whose key VALUE is, stripped; None for an
        empty value of an optional field."""
        key = super().clean(value)
        if not key:
            return None
        found = Substance.objects.filter(key=key.strip()).first()
        if found is None:
            raise forms.ValidationError(
                _("No substance has the key %(key)s."),
                code="invalid_choice", params={"key": key})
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

    The key is entered when the substance is created and is fixed
    afterwards: the form of an existing substance has no key. The
    inventory group and the classes are offered in the order of their
    vocabularies' pages. Saving replaces the substance's classes by
    those chosen.

    The structure is a molfile chosen as a file, which replaces the
    substance's molfile with its line endings made LF; on the form of a
    substance with a molfile, the box ``remove_structure`` removes it
    instead. With neither, the molfile stays. A file larger than
    ``MOLFILE_LIMIT`` bytes, not UTF-8 text, or one RDKit cannot draw
    (``structures.refusal``), and a file chosen with the box checked,
    are errors at ``molfile``.
    """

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
        fields = ["key", "name", "name_de", "short_name", "group", "formula",
                  "mw", "smiles", "cas", "note"]
        widgets = {"smiles": forms.TextInput,
                   "note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.instance.molfile:
            del self.fields["remove_structure"]
        if self.instance.pk is not None:
            del self.fields["key"]
            if self.instance.mw is not None:
                self.initial["mw"] = plain(self.instance.mw)
            self.initial["group"] = self.instance.group.key
            self.initial["chemical_classes"] = list(
                self.instance.chemical_classes.values_list("key",
                                                           flat=True))
        order = ["key", "name", "name_de", "short_name", "group",
                 "chemical_classes", "formula", "mw", "smiles", "cas",
                 "note", "molfile", "remove_structure"]
        self.order_fields(order)

    def clean_molfile(self) -> str | None:
        """Return the text of the chosen structure file with LF line
        endings, or None when no file was chosen; refuse a file larger
        than ``MOLFILE_LIMIT`` bytes, one that is not UTF-8 text, and
        one RDKit cannot draw."""
        chosen = self.cleaned_data.get("molfile")
        if chosen is None:
            return None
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
        reason = structures.refusal(text)
        if reason is not None:
            raise forms.ValidationError(reason, code="invalid")
        return text

    def clean(self) -> dict[str, Any]:
        """Return the cleaned data; refuse a structure file chosen while
        the box that removes the structure is checked."""
        cleaned = super().clean()
        if cleaned.get("molfile") and cleaned.get("remove_structure"):
            self.add_error("molfile", forms.ValidationError(
                _("Choose a file or remove the structure, not both."),
                code="conflict"))
        return cleaned

    def save(self, commit: bool = True) -> Substance:
        """Return the substance with the form's values and its molfile
        replaced or removed as the form chose; with COMMIT, save it with
        exactly the classes checked, which draws its structure."""
        substance = super().save(commit=False)
        if self.cleaned_data.get("molfile"):
            substance.molfile = self.cleaned_data["molfile"]
        elif self.cleaned_data.get("remove_structure"):
            substance.molfile = ""
        if commit:
            with transaction.atomic():
                substance.save()
                chosen = set(self.cleaned_data["chemical_classes"])
                substance.classes.exclude(
                    chemical_class__in=chosen).delete()
                held = set(substance.chemical_classes.all())
                for term in sorted(chosen - held, key=lambda term: term.key):
                    SubstanceClass.objects.create(substance=substance,
                                                  chemical_class=term)
        return substance
