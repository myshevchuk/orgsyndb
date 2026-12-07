"""The lab's procedures, scope entries and synthesis sequences."""

from django.conf import settings
from django.core.validators import (MaxValueValidator, MinValueValidator,
                                    RegexValidator)
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from registry.models import Substance
from vocabulary.models import Project, ReactionType, german

KEY_LENGTH = 50


class Status(models.TextChoices):
    DRAFT = "draft", _("draft")
    CHECKED = "checked", _("checked")
    RETIRED = "retired", _("retired")


class Role(models.TextChoices):
    SUBSTRATE = "substrate", _("Substrate")
    PRODUCT = "product", _("Product")


def from_one(name: str) -> models.CheckConstraint:
    """Return the constraint, named NAME, that keeps ``position`` at 1
    or above."""
    return models.CheckConstraint(condition=Q(position__gte=1), name=name)


class Procedure(models.Model):
    """A procedure identified by its OSDB ID.

    A ``general`` procedure has scope entries a step names by their
    position. A specific procedure has one entry. ``journal_entry``
    is the lab notebook entry it was written from and ``project`` the
    project it belongs to, each None for none; no two procedures that
    are not withdrawn name one journal entry.
    """

    key = models.CharField(
        _("ID"), max_length=KEY_LENGTH, unique=True,
        validators=[RegexValidator(
            r"\AOSDB-[0-9]{4}\Z", _("Enter OSDB- and four digits."))])
    title = models.TextField(_("Title"))
    title_de = models.TextField(_("German title"), blank=True)
    status = models.CharField(_("Status"), max_length=10,
                              choices=Status.choices, blank=True)
    reaction_type = models.ForeignKey(
        ReactionType, verbose_name=_("Reaction type"),
        on_delete=models.PROTECT, related_name="procedures")
    general = models.BooleanField(_("General"))
    journal_entry = models.ForeignKey(
        "journal.Entry", verbose_name=_("Lab notebook entry"), null=True,
        blank=True, on_delete=models.PROTECT, related_name="procedures")
    project = models.ForeignKey(
        Project, verbose_name=_("Project"), null=True, blank=True,
        on_delete=models.PROTECT, related_name="procedures")
    withdrawn = models.BooleanField(_("Withdrawn"), default=False)

    class Meta:
        ordering = ["key"]
        verbose_name = _("procedure")
        verbose_name_plural = _("procedures")
        constraints = [
            models.UniqueConstraint(
                fields=["journal_entry"],
                condition=Q(journal_entry__isnull=False, withdrawn=False),
                name="collection_procedure_entry_once",
                violation_error_message=_(
                    "Another procedure names this lab notebook entry.")),
        ]

    def __str__(self) -> str:
        return self.key

    @property
    def shown_title(self) -> str:
        """The title in the active language: ``title_de`` on a German
        site when there is one, else ``title``."""
        return self.title_de if german() and self.title_de else self.title


class ProcedureAuthor(models.Model):
    """An account credited as an author of a procedure, at its
    ``position`` among the procedure's authors, from 1; each account is
    an author of a procedure once."""

    procedure = models.ForeignKey(Procedure, verbose_name=_("procedure"),
                                  on_delete=models.CASCADE,
                                  related_name="authors")
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             verbose_name=_("Account"),
                             on_delete=models.PROTECT, related_name="+")
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["procedure__key", "position"]
        verbose_name = _("procedure author")
        verbose_name_plural = _("procedure authors")
        constraints = [
            models.UniqueConstraint(fields=["procedure", "user"],
                                    name="collection_procedureauthor_once"),
            models.UniqueConstraint(
                fields=["procedure", "position"],
                name="collection_procedureauthor_place"),
            from_one("collection_procedureauthor_position"),
        ]

    def __str__(self) -> str:
        return f"{self.procedure.key} {self.position}"


class ScopeEntry(models.Model):
    """An entry of a procedure's scope, identified within the procedure
    by its ``signature``. Its ``position`` is its place in the procedure,
    starting at 1."""

    procedure = models.ForeignKey(Procedure, verbose_name=_("procedure"),
                                  on_delete=models.CASCADE,
                                  related_name="entries")
    signature = models.TextField(_("Signature"))
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])
    withdrawn = models.BooleanField(_("Withdrawn"), default=False)

    class Meta:
        ordering = ["procedure__key", "position", "pk"]
        verbose_name = _("scope entry")
        verbose_name_plural = _("scope entries")
        constraints = [
            models.UniqueConstraint(fields=["procedure", "signature"],
                                    name="collection_scopeentry_once"),
            from_one("collection_scopeentry_position"),
        ]

    def __str__(self) -> str:
        return f"{self.procedure.key}: {self.signature}"


class EntrySubstance(models.Model):
    """A substance of a scope entry in one ROLE, at its ``position``
    among the entry's substances of that role, from 1; a product may
    have a ``yield_percent``."""

    entry = models.ForeignKey(ScopeEntry, verbose_name=_("scope entry"),
                              on_delete=models.CASCADE,
                              related_name="substances")
    substance = models.ForeignKey(Substance, verbose_name=_("substance"),
                                  on_delete=models.PROTECT,
                                  related_name="+")
    role = models.CharField(_("Role"), max_length=10, choices=Role.choices)
    yield_percent = models.FloatField(
        _("Yield (%)"), null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)])
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["entry", "role", "position"]
        verbose_name = _("substance of a scope entry")
        verbose_name_plural = _("substances of scope entries")
        constraints = [
            models.UniqueConstraint(fields=["entry", "role", "substance"],
                                    name="collection_entrysubstance_once"),
            models.CheckConstraint(
                condition=Q(role="product")
                | Q(role="substrate", yield_percent__isnull=True),
                name="collection_entrysubstance_yield"),
            from_one("collection_entrysubstance_position"),
        ]

    def __str__(self) -> str:
        return f"{self.role} {self.substance_id}"


class Sequence(models.Model):
    """An ordered synthesis sequence for a target substance."""

    key = models.CharField(
        _("ID"), max_length=KEY_LENGTH, unique=True,
        validators=[RegexValidator(
            r"\ASEQ-[0-9]{4}\Z", _("Enter SEQ- and four digits."))])
    title = models.TextField(_("Title"))
    title_de = models.TextField(_("German title"), blank=True)
    target = models.ForeignKey(Substance, verbose_name=_("Target"),
                               on_delete=models.PROTECT, related_name="+")
    withdrawn = models.BooleanField(_("Withdrawn"), default=False)

    class Meta:
        ordering = ["key"]
        verbose_name = _("sequence")
        verbose_name_plural = _("sequences")

    def __str__(self) -> str:
        return self.key

    @property
    def shown_title(self) -> str:
        """The title in the active language: ``title_de`` on a German
        site when there is one, else ``title``."""
        return self.title_de if german() and self.title_de else self.title


class Step(models.Model):
    """A step of a sequence, at its ``position`` from 1, naming the
    scope entry it carries out."""

    sequence = models.ForeignKey(Sequence, verbose_name=_("sequence"),
                                 on_delete=models.CASCADE,
                                 related_name="steps")
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])
    entry = models.ForeignKey(ScopeEntry, verbose_name=_("scope entry"),
                              on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["sequence", "position"]
        verbose_name = _("step")
        verbose_name_plural = _("steps")
        constraints = [
            models.UniqueConstraint(fields=["sequence", "position"],
                                    name="collection_step_once"),
            from_one("collection_step_position"),
        ]

    def __str__(self) -> str:
        return f"{self.sequence.key} {self.position}"
