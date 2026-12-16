"""The lab's procedures, scope entries and synthesis sequences."""

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from decimal import Decimal
from itertools import pairwise
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import (MaxValueValidator, MinValueValidator,
                                    RegexValidator)
from django.db import models, router, transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _, pgettext_lazy

from orgsyndb_web.history import RecordedHistory
from registry.models import Substance
from vocabulary.models import Project, ReactionType

KEY_LENGTH = 50
JOURNAL_ENTRY_ONCE = "collection_procedure_entry_once"
JOURNAL_ENTRY_TAKEN = _("Another procedure names this lab notebook entry.")


class Status(models.TextChoices):
    DRAFT = "draft", _("draft")
    CHECKED = "checked", _("checked")
    WITHDRAWN = "withdrawn", _("Withdrawn")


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
    language = models.CharField(_("Language"), max_length=2, default="de",
                                editable=False)
    reaction_type = models.ForeignKey(
        ReactionType, verbose_name=_("Reaction type"),
        on_delete=models.PROTECT, related_name="procedures")
    general = models.BooleanField(_("General procedure"), default=False)
    journal_entry = models.ForeignKey(
        "journal.Entry", verbose_name=_("Lab notebook entry"), null=True,
        blank=True, on_delete=models.PROTECT, related_name="procedures")
    project = models.ForeignKey(
        Project, verbose_name=_("Project"), null=True, blank=True,
        on_delete=models.PROTECT, related_name="procedures")
    withdrawn = models.BooleanField(_("Withdrawn"), default=False)
    history = RecordedHistory()

    class Meta:
        ordering = ["key"]
        verbose_name = _("procedure")
        verbose_name_plural = _("procedures")
        constraints = [
            models.CheckConstraint(condition=Q(language="de"),
                                   name="collection_procedure_german"),
            models.UniqueConstraint(
                fields=["journal_entry"],
                condition=Q(journal_entry__isnull=False, withdrawn=False),
                name=JOURNAL_ENTRY_ONCE,
                violation_error_message=JOURNAL_ENTRY_TAKEN),
        ]

    def __str__(self) -> str:
        return self.key

    def get_absolute_url(self) -> str:
        return reverse("collection:procedure", args=[self.key])

    @property
    def draft(self) -> "ProcedureRevision | None":
        return next((row for row in self.revisions.all()
                     if not row.checked), None)

    @property
    def shown_revision(self) -> "ProcedureRevision | None":
        rows = list(self.revisions.all())
        return next((row for row in rows if row.checked),
                    rows[0] if rows else None)

    @property
    def shown_title(self) -> str:
        revision = self.shown_revision
        return revision.title if revision is not None else ""

    @property
    def state(self) -> Status:
        if self.withdrawn:
            return Status.WITHDRAWN
        revision = self.shown_revision
        return (Status.CHECKED if revision and revision.checked
                else Status.DRAFT)

    @property
    def state_label(self) -> str:
        return self.state.label


def lock_procedures(ids: Iterable[int], using: str | None = None) -> None:
    """Lock the procedures named by IDS in primary key order."""
    list(Procedure.objects.using(using).filter(pk__in=ids).order_by("pk")
         .select_for_update().only("pk"))


class _ParentMoved(Exception):
    """A stored parent changed while its expected parents were locked."""


SECTIONS = {
    "summary": _("Summary"),
    "procedure": pgettext_lazy("section", "Procedure"),
    "workup": _("Workup and purification"),
    "characterization": _("Characterization"),
    "notes": _("Notes"),
    "hazards": _("Hazards and waste disposal"),
    "references": _("References"),
}
FROZEN = _("A checked revision cannot be changed.")


class ProcedureRevision(models.Model):
    """The text and reviewed details of one numbered procedure revision."""

    procedure = models.ForeignKey(
        Procedure, verbose_name=_("procedure"), on_delete=models.CASCADE,
        related_name="revisions")
    number = models.PositiveIntegerField(
        _("Revision"), validators=[MinValueValidator(1)])
    title = models.TextField(_("Title"))
    scale = models.TextField(_("Scale"), blank=True)
    working_time = models.DecimalField(
        _("Working time"), max_digits=10, decimal_places=3,
        null=True, blank=True, validators=[MinValueValidator(0)])
    inert_atmosphere = models.BooleanField(_("Inert atmosphere"),
                                           default=False)
    summary = models.TextField(SECTIONS["summary"], blank=True)
    procedure_text = models.TextField(SECTIONS["procedure"], blank=True)
    workup = models.TextField(SECTIONS["workup"], blank=True)
    characterization = models.TextField(SECTIONS["characterization"],
                                        blank=True)
    notes = models.TextField(SECTIONS["notes"], blank=True)
    hazards = models.TextField(SECTIONS["hazards"], blank=True)
    references = models.TextField(SECTIONS["references"], blank=True)
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("Checked by"),
        on_delete=models.PROTECT, related_name="+", null=True, blank=True)
    checked_at = models.DateTimeField(_("Checked at"), null=True, blank=True)
    edited_at = models.DateTimeField(_("Edited at"), default=timezone.now,
                                     editable=False)
    history = RecordedHistory()

    class Meta:
        ordering = ["-number"]
        verbose_name = _("procedure revision")
        verbose_name_plural = _("procedure revisions")
        constraints = [
            models.UniqueConstraint(fields=["procedure", "number"],
                                    name="collection_revision_number"),
            models.UniqueConstraint(fields=["procedure"],
                                    condition=Q(checked_by__isnull=True),
                                    name="collection_revision_one_draft"),
            models.CheckConstraint(condition=Q(number__gte=1),
                                   name="collection_revision_from_one"),
            models.CheckConstraint(condition=Q(working_time__gte=0)
                                   | Q(working_time__isnull=True),
                                   name="collection_revision_working_time"),
            models.CheckConstraint(
                condition=Q(checked_by__isnull=True, checked_at__isnull=True)
                | Q(checked_by__isnull=False, checked_at__isnull=False),
                name="collection_revision_check"),
        ]

    def __str__(self) -> str:
        return f"{self.procedure.key} · {self.number}"

    def get_absolute_url(self) -> str:
        return reverse("collection:revision",
                       args=[self.procedure.key, self.number])

    @property
    def checked(self) -> bool:
        return self.checked_by_id is not None

    def clean(self) -> None:
        super().clean()
        if self.procedure_id and self.number is not None:
            others = self.procedure.revisions.exclude(pk=self.pk)
            if ((not self.checked and others.filter(
                    checked_by__isnull=False,
                    number__gte=self.number).exists())
                    or (self.checked and others.filter(
                        checked_by__isnull=True, number__lte=self.number
                    ).exists())):
                raise ValidationError(
                    _("The draft must follow all checked revisions."))

    @contextmanager
    def _draft_write(self, using: str) -> Iterator[None]:
        """Lock the revision's procedures and refuse a checked stored row."""
        stored = type(self).objects.using(using).filter(pk=self.pk)
        while True:
            try:
                with transaction.atomic(using=using):
                    parent = stored.values_list(
                        "procedure_id", flat=True).first()
                    lock_procedures({parent, self.procedure_id} - {None},
                                    using)
                    current = stored.values_list(
                        "procedure_id", "checked_by_id").first()
                    if (current[0] if current else None) != parent:
                        raise _ParentMoved
                    if current and current[1] is not None:
                        raise ValidationError(FROZEN)
                    yield
                    return
            except _ParentMoved:
                continue

    def save(self, *, using: str | None = None, **kwargs: Any) -> None:
        """Save a revision and update its edit time, or refuse a frozen row."""
        using = using or router.db_for_write(type(self), instance=self)
        with self._draft_write(using):
            self.clean()
            self.edited_at = timezone.now()
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = {*kwargs["update_fields"],
                                           "edited_at"}
            super().save(using=using, **kwargs)

    def delete(self, using: str | None = None, keep_parents: bool = False
               ) -> tuple[int, dict[str, int]]:
        """Delete the revision and its rows, or refuse a frozen revision."""
        using = using or router.db_for_write(type(self), instance=self)
        with self._draft_write(using):
            return super().delete(using=using, keep_parents=keep_parents)


class RevisionRow(models.Model):
    """A row whose writes are allowed only while its revision is a draft."""

    class Meta:
        abstract = True

    @contextmanager
    def _draft_write(self, using: str) -> Iterator[None]:
        """Lock both drafts through the write and set their edit times."""
        stored = type(self).objects.using(using).filter(pk=self.pk)
        parent_id = stored.values_list("revision_id", flat=True)
        while True:
            try:
                with transaction.atomic(using=using):
                    before = parent_id.first()
                    revisions = ProcedureRevision.objects.using(using).filter(
                        pk__in={before, self.revision_id} - {None})
                    parents = dict(revisions.values_list("pk", "procedure_id"))
                    lock_procedures(parents.values(), using)
                    current = dict(
                        revisions.values_list("pk", "procedure_id"))
                    if current != parents:
                        raise _ParentMoved
                    locked = list(revisions.order_by("pk").select_for_update()
                                  .only("checked_by"))
                    if parent_id.first() != before:
                        raise _ParentMoved
                    if any(revision.checked for revision in locked):
                        raise ValidationError(FROZEN)
                    yield
                    now = timezone.now()
                    revisions.update(edited_at=now)
                    if "revision" in self._state.fields_cache:
                        self.revision.edited_at = now
                    return
            except _ParentMoved:
                continue

    def save(self, *, using: str | None = None, **kwargs: Any) -> None:
        using = using or router.db_for_write(type(self), instance=self)
        with self._draft_write(using):
            super().save(using=using, **kwargs)

    def delete(self, using: str | None = None, keep_parents: bool = False
               ) -> tuple[int, dict[str, int]]:
        using = using or router.db_for_write(type(self), instance=self)
        with self._draft_write(using):
            return super().delete(using=using, keep_parents=keep_parents)


class RevisionAuthor(RevisionRow):
    """An account credited at a position in the revision's author list."""

    revision = models.ForeignKey(
        ProcedureRevision, verbose_name=_("procedure revision"),
        on_delete=models.CASCADE, related_name="authors")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("Account"),
        on_delete=models.PROTECT, related_name="+")
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])
    history = RecordedHistory()

    class Meta:
        ordering = ["position"]
        verbose_name = _("revision author")
        verbose_name_plural = _("revision authors")
        constraints = [
            models.UniqueConstraint(fields=["revision", "user"],
                                    name="collection_revisionauthor_once"),
            models.UniqueConstraint(fields=["revision", "position"],
                                    name="collection_revisionauthor_place"),
            from_one("collection_revisionauthor_position"),
        ]

    def __str__(self) -> str:
        return str(self.user)


class ReagentUnit(models.TextChoices):
    MG = "mg", "mg"
    G = "g", "g"
    KG = "kg", "kg"
    MICROLITRE = "µL", "µL"
    ML = "mL", "mL"
    L = "L", "L"
    MMOL = "mmol", "mmol"
    MOL = "mol", "mol"


class Reagent(RevisionRow):
    """A substance and its optional quantity and note in a revision."""

    revision = models.ForeignKey(
        ProcedureRevision, verbose_name=_("procedure revision"),
        on_delete=models.CASCADE, related_name="reagents")
    position = models.PositiveIntegerField(
        _("Position"), validators=[MinValueValidator(1)])
    substance = models.ForeignKey(
        Substance, verbose_name=_("Substance"),
        on_delete=models.PROTECT, related_name="+")
    amount = models.DecimalField(
        _("Amount"), max_digits=18, decimal_places=9, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.000000001"))])
    unit = models.CharField(_("Unit"), max_length=4, blank=True,
                            choices=ReagentUnit.choices)
    note = models.TextField(_("Note"), blank=True)
    history = RecordedHistory()

    class Meta:
        ordering = ["position"]
        verbose_name = _("reagent")
        verbose_name_plural = _("reagents")
        constraints = [
            models.UniqueConstraint(fields=["revision", "position"],
                                    name="collection_reagent_place"),
            from_one("collection_reagent_position"),
            models.CheckConstraint(
                condition=Q(amount__isnull=True, unit="")
                | (Q(amount__isnull=False, amount__gt=0)
                   & Q(*(("unit", unit) for unit in ReagentUnit.values),
                       _connector=Q.OR)),
                name="collection_reagent_amount_unit"),
        ]

    @property
    def mmol(self) -> Decimal | None:
        """Return the quantity in mmol if the amount and unit determine it."""
        if self.amount is None:
            return None
        amount = Decimal(self.amount)
        if self.unit == ReagentUnit.MMOL:
            return amount
        if self.unit == ReagentUnit.MOL:
            return amount * 1000
        mass_factor = {"mg": 1, "g": 1000, "kg": 1000000}.get(self.unit)
        if mass_factor and self.substance.mw:
            return amount * mass_factor / self.substance.mw
        return None

    def __str__(self) -> str:
        return self.substance.shown_name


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
    history = RecordedHistory()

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

    def clean(self) -> None:
        super().clean()
        if (self.procedure_id and not self.procedure.general
                and not self.withdrawn
                and self.procedure.entries.filter(withdrawn=False)
                .exclude(pk=self.pk).exists()):
            raise ValidationError(
                _("A specific procedure can have only one scope entry that "
                  "is not withdrawn."))

    @property
    def in_use(self) -> bool:
        from tasks.models import Stage

        return (Step.objects.filter(entry=self).exists()
                or Stage.objects.filter(entry=self).exists())

    @property
    def substrates(self) -> list["EntrySubstance"]:
        return [row for row in self.substances.all()
                if row.role == Role.SUBSTRATE]

    @property
    def products(self) -> list["EntrySubstance"]:
        return [row for row in self.substances.all()
                if row.role == Role.PRODUCT]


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
    history = RecordedHistory()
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
    target = models.ForeignKey(Substance, verbose_name=_("Target"),
                               on_delete=models.PROTECT, related_name="+")
    withdrawn = models.BooleanField(_("Withdrawn"), default=False)
    history = RecordedHistory()

    class Meta:
        ordering = ["key"]
        verbose_name = _("sequence")
        verbose_name_plural = _("sequences")

    def __str__(self) -> str:
        return self.key

    def get_absolute_url(self) -> str:
        return reverse("collection:sequence", args=[self.key])

    @property
    def shown_title(self) -> str:
        return self.title

    @property
    def unusable_reason(self) -> str:
        if self.withdrawn:
            return _("Withdrawn")
        entries = [step.entry for step in self.steps.all()]
        if not entries:
            return _("The sequence has no steps.")
        if any(entry.withdrawn or entry.procedure.withdrawn
               for entry in entries):
            return _("A step uses a withdrawn procedure or scope entry.")
        if any(item is None for item in intermediates(entries)):
            return BROKEN_CHAIN
        if not makes(entries[-1], self.target_id):
            return WRONG_TARGET
        return ""


BROKEN_CHAIN = _("The preceding step makes none of this step's substrates.")
WRONG_TARGET = _("The last step does not make the target.")


def makes(entry: ScopeEntry, substance_id: int) -> bool:
    """Tell whether ENTRY makes the given substance."""
    return any(row.substance_id == substance_id for row in entry.products)


def intermediates(entries: list[ScopeEntry]) -> list[Substance | None]:
    """Return each transition's first shared substance, or None if absent."""
    found = []
    for before, after in pairwise(entries):
        substrates = {row.substance_id for row in after.substrates}
        found.append(next((row.substance for row in before.products
                           if row.substance_id in substrates), None))
    return found


def usable_sequences() -> list[Sequence]:
    """Return usable sequences in ID order with their steps and substances."""
    steps = Step.objects.select_related("entry__procedure").prefetch_related(
        models.Prefetch("entry__substances", queryset=(
            EntrySubstance.objects.select_related("substance"))))
    sequences = Sequence.objects.filter(withdrawn=False).select_related(
        "target").prefetch_related(models.Prefetch("steps", queryset=steps))
    return [sequence for sequence in sequences if not sequence.unusable_reason]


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
    history = RecordedHistory()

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


def scope_entry_id(value: str) -> int | None:
    """Return VALUE as a positive scope entry ID, or None."""
    try:
        pk = int(value)
    except ValueError:
        return None
    return pk if 0 < pk < 2**63 else None


def lock_entry_procedures(ids: Iterable[int] = (), *,
                          sequence: Sequence | None = None) -> None:
    """Lock procedures of entries in IDS or already used by SEQUENCE."""
    entries = Q(pk__in=ids)
    if sequence is not None:
        entries |= Q(pk__in=sequence.steps.values("entry_id"))
    lock_procedures(ScopeEntry.objects.filter(entries).values("procedure_id"))
