"""The vocabularies: chemical classes, groups and projects, each a tree of
terms, and reaction types, a flat list.

Every term has a fixed KEY and a label in English and, optionally, in
German. A term of a tree may be filed under a PARENT of its own
vocabulary, never under itself or under a term filed under it. A term
that a substance or another term refers to cannot be deleted.
"""

from collections.abc import Iterable
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from orgsyndb_web.history import RecordedHistory
from orgsyndb_web.lists import sort_value
from orgsyndb_web.lock import LockedQuerySet, LockedWrites

KEY_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"
key_rule = RegexValidator(
    KEY_PATTERN, _("Enter lower-case letters and digits, joined by single "
                   "hyphens, such as carboxylic-acids."))


def german() -> bool:
    """Whether the active language is German."""
    return (get_language() or "").startswith("de")


class BaseTerm(models.Model):
    """A term of a vocabulary: its KEY, its LABEL on an English site and
    LABEL_DE on a German one."""

    key = models.CharField(_("Key"), max_length=50, unique=True,
                           validators=[key_rule])
    label = models.CharField(_("Label"), max_length=100)
    label_de = models.CharField(_("German label"), max_length=100,
                                blank=True)

    class Meta:
        abstract = True
        ordering = ["key"]

    def __str__(self) -> str:
        return self.key

    @property
    def shown_label(self) -> str:
        """The label in the active language: ``label_de`` on a German
        site when the term has one, else ``label``."""
        return self.label_de if german() and self.label_de else self.label


class Term(LockedWrites, BaseTerm):
    """A term of a registry vocabulary whose saves and deletions take the
    snapshot lock (``orgsyndb_web.lock``)."""

    objects = LockedQuerySet.as_manager()

    class Meta(BaseTerm.Meta):
        abstract = True


PATH_SEPARATOR = " › "


class BaseTreeTerm(BaseTerm):
    """A term that may be filed under a PARENT of its own vocabulary,
    outside the registry snapshot lock.

    Subclasses may set ``MAX_DEPTH`` to cap the number of levels from
    top-level term (depth 1) to leaf.
    """

    MAX_DEPTH: int | None = None

    parent = models.ForeignKey(
        "self", verbose_name=_("Parent"), null=True, blank=True,
        on_delete=models.PROTECT, related_name="children")

    class Meta(BaseTerm.Meta):
        abstract = True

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
        """Refuse a parent that is the term itself or a term filed under
        it, or that would put the term or any term filed under it below
        ``MAX_DEPTH``, with the error at ``parent``."""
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
    of its own vocabulary, taking the snapshot lock."""

    class Meta(Term.Meta):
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

    Siblings sort by ``label_order`` when the term model sets
    ``natural_tree_order = True``, and otherwise in key order. A term
    whose parent is not among TERMS stands at the top, at depth zero;
    flat terms are all at depth zero.
    """
    every = list(terms)
    known = {term.pk for term in every}
    children: dict[Any, list[T]] = {}
    for term in every:
        parent = getattr(term, "parent_id", None)
        children.setdefault(parent if parent in known else None,
                            []).append(term)
    order_key = (
        label_order
        if every and getattr(type(every[0]), "natural_tree_order", False)
        else lambda each: each.key
    )
    found: list[tuple[T, int]] = []

    def visit(parent: Any, depth: int) -> None:
        for term in sorted(children.get(parent, []), key=order_key):
            found.append((term, depth))
            visit(term.pk, depth + 1)

    visit(None, 0)
    return found


def label_order(term: BaseTerm) -> tuple[Any, str]:
    """Return the sort key of TERM: its shown label as the main lists
    order text, digit runs by value, then its key."""
    return sort_value(term.shown_label) or (), term.key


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


def filed_under(model: type[BaseTreeTerm], key: str) -> set[Any]:
    """Return the IDs of MODEL's term with KEY and all its descendants.

    Return an empty set when no term has KEY.
    """
    if "\x00" in key:
        return set()
    term = model.objects.filter(key=key).first()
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
