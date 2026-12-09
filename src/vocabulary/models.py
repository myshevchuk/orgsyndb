"""The vocabularies: chemical classes, groups and projects, each a tree of
terms, and reaction types, a flat list.

Every term has an English label and an optional German label. A tree
term may belong to a parent of its own vocabulary. A referenced term
cannot be deleted.
"""

import re
from collections.abc import Iterable
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models, router
from django.db.models import F, Value
from django.db.models.functions import Coalesce, Lower, NullIf, Trim
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from orgsyndb_web.history import RecordedHistory
from orgsyndb_web.lists import sort_value
from orgsyndb_web.lock import LockedQuerySet, LockedWrites


def german() -> bool:
    """Whether the active language is German."""
    return (get_language() or "").startswith("de")


def _english_label(label: str | Value = "label") -> Lower:
    return Lower(Trim(label))


def _german_label(label: str | Value = "label",
                  label_de: str | Value = "label_de") -> Lower:
    return Lower(Coalesce(NullIf(Trim(label_de), Value("")), Trim(label)))


def _unique_labels(*, tree: bool = False) -> list[models.UniqueConstraint]:
    parent = (F("parent"),) if tree else ()
    return [
        models.UniqueConstraint(
            expression, *parent, nulls_distinct=False if tree else None,
            name=f"%(app_label)s_%(class)s_{language}_label_unique",
        )
        for language, expression in (
            ("en", _english_label()), ("de", _german_label()))
    ]


class BaseTerm(models.Model):
    """Store the English and optional German labels of a vocabulary term."""

    label = models.CharField(_("Label"), max_length=100)
    label_de = models.CharField(_("German label"), max_length=100,
                                blank=True)

    class Meta:
        abstract = True
        ordering = ["label", "id"]
        constraints = _unique_labels()

    def __str__(self) -> str:
        return self.shown_label

    @property
    def shown_label(self) -> str:
        """Return the German label in German when present, else English."""
        if german() and self.label_de and self.label_de.strip(" "):
            return self.label_de
        return self.label

    def clean(self) -> None:
        """Raise field errors for labels that match a sibling's label."""
        super().clean()
        if not isinstance(self.label, str) or not isinstance(
                self.label_de, str):
            return
        model = type(self)
        using = router.db_for_write(model, instance=self)
        siblings = model.objects.using(using)
        if isinstance(self, BaseTreeTerm):
            siblings = siblings.filter(parent_id=self.parent_id)
        if not self._state.adding:
            siblings = siblings.exclude(pk=self.pk)

        english = Value(self.label)
        german_label = Value(self.label_de)
        german_field = "label_de" if self.label_de.strip(" ") else "label"
        errors: dict[str, ValidationError] = {}
        for field, stored, entered in (
            ("label", _english_label(), _english_label(english)),
            (german_field, _german_label(),
             _german_label(english, german_label)),
        ):
            if field in errors:
                continue
            match = siblings.alias(shown=stored).filter(shown=entered).first()
            if match is not None:
                errors[field] = ValidationError(
                    _('The label duplicates the term "%(term)s".'),
                    code="duplicate_label", params={"term": str(match)})
        if errors:
            raise ValidationError(errors)


class Term(LockedWrites, BaseTerm):
    """A term of a registry vocabulary whose saves and deletions take the
    transaction lock."""

    objects = LockedQuerySet.as_manager()

    class Meta(BaseTerm.Meta):
        abstract = True


PATH_SEPARATOR = " › "


class BaseTreeTerm(BaseTerm):
    """A term that may be filed under a PARENT of its own vocabulary.

    Subclasses may set ``MAX_DEPTH`` to cap the number of levels from
    top-level term (depth 1) to leaf.
    """

    MAX_DEPTH: int | None = None

    parent = models.ForeignKey(
        "self", verbose_name=_("Parent"), null=True, blank=True,
        on_delete=models.PROTECT, related_name="children")

    class Meta(BaseTerm.Meta):
        abstract = True
        constraints = _unique_labels(tree=True)

    @property
    def path(self) -> str:
        """The shown labels of the term's ancestors and itself,
        outermost first, joined by `` › ``."""
        parts: list[str] = []
        seen: set[Any] = set()
        current: Any = self
        while current is not None and current.pk not in seen:
            if current.pk is not None:
                seen.add(current.pk)
            parts.append(current.shown_label)
            current = current.parent
        return PATH_SEPARATOR.join(reversed(parts))

    def clean(self) -> None:
        """Validate sibling labels, ancestry and the tree depth limit.

        Raise field errors. A parent cannot be this term or a descendant,
        and the subtree cannot extend below ``MAX_DEPTH``.
        """
        super().clean()
        if self.parent_id is None:
            return
        if self.pk is not None and self.parent_id in {
                self.pk, *descendant_ids(self)}:
            raise ValidationError({"parent": _(
                "A term cannot be filed under itself or under a term "
                "filed under it.")})
        if self.MAX_DEPTH is not None:
            parent_depth = term_depth(type(self), self.parent_id)
            height = subtree_height(self)
            if parent_depth + height > self.MAX_DEPTH:
                raise ValidationError({"parent": _(
                    "Storage places may be nested at most %(depth)s levels "
                    "deep.") % {"depth": self.MAX_DEPTH}})


class TreeTerm(Term, BaseTreeTerm):
    """A term of a registry vocabulary that may be filed under a PARENT
    of its own vocabulary. Saves and deletions take the transaction lock."""

    class Meta(BaseTreeTerm.Meta):
        abstract = True


class ChemicalClass(TreeTerm):
    """A chemical class, such as the carboxylic acids, which a substance
    belongs to."""

    history = RecordedHistory()

    class Meta(TreeTerm.Meta):
        verbose_name = _("chemical class")
        verbose_name_plural = _("chemical classes")


class Group(TreeTerm):
    """A group of the inventory, such as the final products, which a
    substance is filed in."""

    history = RecordedHistory()

    class Meta(TreeTerm.Meta):
        verbose_name = _("inventory group")
        verbose_name_plural = _("inventory groups")


class Project(TreeTerm):
    """A project of the lab, such as a course it teaches."""

    history = RecordedHistory()

    class Meta(TreeTerm.Meta):
        verbose_name = _("project")
        verbose_name_plural = _("projects")


class ReactionType(Term):
    """A type of reaction, such as an esterification."""

    history = RecordedHistory()

    class Meta(Term.Meta):
        verbose_name = _("reaction type")
        verbose_name_plural = _("reaction types")


def is_tree(model: type[BaseTerm]) -> bool:
    """Whether the terms of MODEL may have a parent."""
    return issubclass(model, BaseTreeTerm)


def tree_order[T: BaseTerm](terms: Iterable[T]) -> list[tuple[T, int]]:
    """Return TERMS each with its depth, a parent before the terms filed
    under it and those before its next sibling.

    Siblings sort by shown label and ID. A term whose parent is absent
    from TERMS is at depth zero, as are all flat terms.
    """
    every = list(terms)
    known = {term.pk for term in every}
    children: dict[Any, list[T]] = {}
    for term in every:
        parent = getattr(term, "parent_id", None)
        children.setdefault(parent if parent in known else None,
                            []).append(term)
    found: list[tuple[T, int]] = []

    def visit(parent: Any, depth: int) -> None:
        for term in sorted(children.get(parent, []), key=label_order):
            found.append((term, depth))
            visit(term.pk, depth + 1)

    visit(None, 0)
    return found


def label_order(term: BaseTerm) -> tuple[Any, int]:
    """Return the sort key of TERM: its shown label as the main lists
    order text, digit runs by value, then its ID."""
    return sort_value(term.shown_label) or (), term.pk


def descendant_ids(term: BaseTreeTerm) -> set[Any]:
    """Return the IDs of terms filed under TERM at any depth."""
    pairs = dict(type(term).objects.values_list("pk", "parent_id"))
    found: set[Any] = set()
    frontier = {term.pk}
    while frontier:
        below = {pk for pk, parent in pairs.items() if parent in frontier
                 and pk not in found and pk != term.pk}
        found.update(below)
        frontier = below
    return found


def descendants(term: BaseTreeTerm) -> list[Any]:
    """Return the terms filed under TERM, at any depth."""
    return list(type(term).objects.filter(pk__in=descendant_ids(term)))


def term_id(value: str) -> int | None:
    """Return VALUE as a decimal term ID, or None for invalid input."""
    if not re.fullmatch(r"[0-9]+", value):
        return None
    try:
        return int(value)
    except ValueError:
        return None


def filed_under(model: type[BaseTreeTerm], pk: int | None) -> set[int]:
    """Return the IDs of MODEL's term PK and all its descendants.

    Return an empty set if PK names no term.
    """
    if pk is None:
        return set()
    term = model.objects.filter(pk=pk).first()
    return set() if term is None else {term.pk, *descendant_ids(term)}


def term_depth(model: type[BaseTreeTerm], pk: Any) -> int:
    """Return the depth of the term PK of MODEL, counting roots as 1."""
    pairs = dict(model.objects.values_list("pk", "parent_id"))
    depth = 0
    seen: set[Any] = set()
    current = pk
    while current is not None and current not in seen:
        seen.add(current)
        depth += 1
        current = pairs.get(current)
    return depth


def subtree_height(term: BaseTreeTerm) -> int:
    """Return the height of TERM's subtree in levels: 1 for a leaf or
    unsaved term, 2 when it has children with no children of their own,
    and so on."""
    if term.pk is None:
        return 1
    model = type(term)
    pairs = dict(model.objects.values_list("pk", "parent_id"))
    height = 0
    seen: set[Any] = set()
    frontier = {term.pk}
    while frontier:
        height += 1
        seen.update(frontier)
        frontier = {pk for pk, parent in pairs.items()
                    if parent in frontier and pk not in seen}
    return height
