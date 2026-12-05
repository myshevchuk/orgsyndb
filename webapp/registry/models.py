"""The registry: the substances the lab's records refer to.

A substance is a compound, or a mixture or solution taken as one. Its
KEY is fixed once it exists; every other field may change. Its chemical
classes are rows of ``SubstanceClass``. A substance that a record refers
to cannot be deleted.
"""

import re
from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from orgsyndb_web.history import RecordedHistory
from orgsyndb_web.lock import LockedQuerySet, LockedWrites, hold
from registry import structures
from vocabulary.models import KEY_PATTERN, ChemicalClass, Group, german

CAS_PATTERN = re.compile(r"^\d{2,7}-\d{2}-\d$")

key_rule = RegexValidator(
    KEY_PATTERN, _("Enter lower-case letters and digits, joined by single "
                   "hyphens, such as cinnamic-acid."))

def cas_rule(value: str) -> None:
    """Refuse VALUE unless it is a CAS number of the form ``140-10-3``
    whose last digit is its check digit: the sum of the other digits,
    from the right, each times its position, modulo 10."""
    if not CAS_PATTERN.match(value):
        raise ValidationError(_("Enter a CAS number such as 140-10-3."),
                              code="invalid")
    digits = [int(digit) for digit in value if digit.isdigit()]
    total = sum(position * digit for position, digit
                in enumerate(reversed(digits[:-1]), start=1))
    if total % 10 != digits[-1]:
        raise ValidationError(_("The check digit of the CAS number does "
                                "not match."), code="invalid")


def molfile_rule(value: str) -> None:
    """Refuse VALUE unless RDKit reads from it a molecule of at least
    one atom (``structures.refusal``)."""
    reason = structures.refusal(value)
    if reason is not None:
        raise ValidationError(reason, code="invalid")


def above_zero(value: Decimal) -> None:
    """Refuse a VALUE of zero or less."""
    if value is not None and value <= 0:
        raise ValidationError(_("The molar mass must be above zero."),
                              code="min_value")


class Substance(LockedWrites, models.Model):
    """A substance of the registry: a compound, or a mixture or solution
    taken as one, which articles, batches and tasks refer to. Its saves and
    deletions take the lock (``orgsyndb_web.lock``)."""

    objects = LockedQuerySet.as_manager()

    key = models.CharField(_("Key"), max_length=100, unique=True,
                           validators=[key_rule])
    name = models.CharField(_("Name"), max_length=200)
    name_de = models.CharField(_("German name"), max_length=200,
                               blank=True)
    short_name = models.CharField(_("Short name"), max_length=50,
                                  blank=True)
    group = models.ForeignKey(Group, verbose_name=_("Inventory group"),
                              on_delete=models.PROTECT,
                              related_name="substances")
    chemical_classes = models.ManyToManyField(
        ChemicalClass, verbose_name=_("Chemical classes"),
        through="SubstanceClass", related_name="substances")
    formula = models.CharField(_("Formula"), max_length=100, blank=True)
    mw = models.DecimalField(
        _("Molar mass"), max_digits=10, decimal_places=3, null=True,
        blank=True, validators=[above_zero],
        help_text=_("In g/mol."))
    mw_override = models.BooleanField(
        _("Molar mass differs from the structure"), default=False)
    smiles = models.TextField(_("SMILES"), blank=True)
    molfile = models.TextField(_("Molfile"), blank=True,
                               validators=[molfile_rule])
    # The drawing of the molfile, kept so that no request draws it.
    structure_svg = models.TextField(blank=True, editable=False)
    cas = models.CharField(_("CAS number"), max_length=12, blank=True,
                           validators=[cas_rule])
    note = models.TextField(_("Note"), blank=True)

    history = RecordedHistory(excluded_fields=["structure_svg"])

    class Meta:
        ordering = ["key"]
        verbose_name = _("substance")
        verbose_name_plural = _("substances")
        constraints = [
            models.UniqueConstraint(
                fields=["cas"], condition=~Q(cas=""),
                name="registry_substance_cas_once",
                violation_error_code="unique",
                violation_error_message=_(
                    "Another substance has this CAS number.")),
        ]

    def __str__(self) -> str:
        return self.key

    def clean(self) -> None:
        """Refuse a structure with no positive mass unless overridden."""
        super().clean()
        if self.molfile and not self.mw_override:
            try:
                mass = structures.derived(self.molfile)[1]
            except ValueError:
                return  # The molfile field validates the structure.
            if mass is None:
                raise ValidationError({"molfile": structures.NO_MOLAR_MASS})

    def _derive_fields(self, molfile: str, override: bool) -> set[str]:
        """Set the fields derived from MOLFILE and return their names.

        OVERRIDE preserves the supplied mass. Raise ValueError for an
        unreadable structure or one with no mass and no override.
        """
        if not molfile:
            self.mw_override = False
            return {"mw_override"}
        formula, mass = structures.derived(molfile)
        if not override and mass is None:
            raise ValueError(str(structures.NO_MOLAR_MASS))
        self.formula = formula
        if override:
            return {"formula"}
        self.mw = mass
        return {"formula", "mw"}

    def save(self, *args: Any, update_fields: Iterable[str] | None = None,
             **kwargs: Any) -> None:
        """Save with the formula and mass set from the stored structure.

        A mass override keeps the supplied mass. Without a structure,
        keep both supplied values and clear the override. Writing the
        molfile normalizes its line endings to LF and updates the drawing.
        Raise ValueError when RDKit cannot draw the molfile or cannot
        derive a positive mass and the override is off.
        """
        if update_fields is None:
            self.molfile = structures.lf(self.molfile)
            self._derive_fields(self.molfile, self.mw_override)
            self.structure_svg = structures.draw(self.molfile) \
                if self.molfile else ""
            super().save(*args, **kwargs)
            return
        fields = set(update_fields)
        if not fields:
            return
        with transaction.atomic():
            hold()
            stored = Substance.objects.filter(pk=self.pk).values(
                "molfile", "mw_override").first()
            molfile = self.molfile if stored is None or "molfile" in fields \
                else stored["molfile"]
            override = (self.mw_override
                        if stored is None or "mw_override" in fields
                        else stored["mw_override"])
            if "molfile" in fields:
                self.molfile = molfile = structures.lf(molfile)
                self.structure_svg = (structures.draw(molfile)
                                      if molfile else "")
                fields.add("structure_svg")
            fields.update(self._derive_fields(molfile, override))
            super().save(*args, update_fields=fields, **kwargs)

    @property
    def shown_name(self) -> str:
        """The name in the active language: ``name_de`` on a German site
        when the substance has one, else ``name``."""
        return self.name_de if german() and self.name_de else self.name

    @property
    def article_number(self) -> str | None:
        """The number of the substance's article, or None when it has no
        article or its article has no number."""
        try:
            return self.article.article_number
        except ObjectDoesNotExist:
            return None


class SubstanceClass(LockedWrites, models.Model):
    """A chemical class of a substance: one row per substance and
    class. Its change history records each class given to or taken from
    a substance, and who did it."""

    objects = LockedQuerySet.as_manager()

    substance = models.ForeignKey(Substance, verbose_name=_("substance"),
                                  on_delete=models.CASCADE,
                                  related_name="classes")
    chemical_class = models.ForeignKey(
        ChemicalClass, verbose_name=_("chemical class"),
        on_delete=models.PROTECT, related_name="substance_classes")

    history = RecordedHistory()

    class Meta:
        ordering = ["substance__key", "chemical_class__key"]
        verbose_name = _("chemical class of a substance")
        verbose_name_plural = _("chemical classes of substances")
        constraints = [
            models.UniqueConstraint(fields=["substance", "chemical_class"],
                                    name="registry_substanceclass_once"),
        ]

    def __str__(self) -> str:
        return f"{self.substance.key}: {self.chemical_class.key}"
