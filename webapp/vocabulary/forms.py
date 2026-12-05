"""The forms of the vocabularies' terms, and the choice fields that offer
terms in the order of their vocabulary's page."""

from collections.abc import Iterator
from typing import Any

from django import forms
from django.forms.models import ModelChoiceIterator, ModelChoiceIteratorValue

from vocabulary.models import (BaseTerm, descendants, is_tree, label_order,
                               subtree_height, tree_order)

# The indent of a term's label per level of depth in a choice.
INDENT = " "
# The separator between ancestor labels in a term's path label.
PATH_SEPARATOR = " › "


def searchable(widget: forms.Widget | None = None) -> forms.Widget:
    """Return WIDGET (a new ``Select`` when None) with
    ``searchable-choice`` appended to its ``data-controller``
    attribute."""
    target = forms.Select() if widget is None else widget
    controllers = (target.attrs.get("data-controller") or "").split()
    if "searchable-choice" not in controllers:
        controllers.append("searchable-choice")
        target.attrs["data-controller"] = " ".join(controllers)
    return target


class PathTreeIterator(ModelChoiceIterator):
    """The choices of a term field in tree order, each label prefixed
    with the labels of its ancestors, outermost first, joined by
    ``PATH_SEPARATOR``."""

    def __iter__(self) -> Any:
        if self.field.empty_label is not None:
            yield ("", self.field.empty_label)
        terms = list(self.queryset)
        by_id = {term.pk: term for term in terms}
        for term, _depth in tree_order(terms):
            parts: list[str] = []
            seen: set[int] = set()
            current: Any = term
            while current is not None and current.pk not in seen:
                seen.add(current.pk)
                parts.append(self.field.label_from_instance(current))
                current = by_id.get(getattr(current, "parent_id", None))
            yield (ModelChoiceIteratorValue(self.field.prepare_value(term),
                                            term),
                   PATH_SEPARATOR.join(reversed(parts)))


class TermChoiceField(forms.ModelChoiceField):
    """A choice of one term by its key, offered in tree order by its
    path of labels in the active language, marked as a searchable
    choice."""

    iterator = PathTreeIterator

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(to_field_name="key", **kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: Any) -> str:
        return obj.shown_label


class TermsChoiceField(forms.ModelMultipleChoiceField):
    """A choice of several terms by their keys, offered in tree order,
    each labelled with its ancestors' labels in the active language."""

    iterator = PathTreeIterator

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(to_field_name="key", **kwargs)

    def label_from_instance(self, obj: Any) -> str:
        return obj.shown_label


class ShownLabelChoices(ModelChoiceIterator):
    """The choices of a ``TermRecordField``, ordered by shown label
    regardless of case and then by key."""

    def __iter__(self) -> Iterator[Any]:
        if self.field.empty_label is not None:
            yield "", self.field.empty_label
        ordered = sorted(self.queryset, key=label_order)
        for term in ordered:
            yield self.choice(term)


class TermRecordField(forms.ModelChoiceField):
    """A choice among terms of a ``BaseTerm`` model by key, offered by
    shown label in the active language, marked as a searchable choice."""

    iterator = ShownLabelChoices

    def __init__(self, model: type[BaseTerm], **kwargs: Any) -> None:
        kwargs.setdefault("queryset", model.objects.all())
        kwargs.setdefault("required", False)
        kwargs.setdefault("empty_label", "–")
        super().__init__(to_field_name="key", **kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: Any) -> str:
        return obj.shown_label


def term_form(model: type[BaseTerm], instance: BaseTerm | None = None,
              data: Any = None, *,
              auto_id: str | None = None) -> forms.ModelForm:
    """Return the form of a new term of MODEL, or of INSTANCE, bound to
    DATA when given. AUTO_ID overrides the field ID pattern when given.

    The key is entered on the new form only and is fixed afterwards. The
    parent of a tree's term is a choice of its vocabulary's terms, the
    term itself and those filed under it left out, or none.
    """
    fields = ["label", "label_de"]
    if instance is None:
        fields.insert(0, "key")
    if is_tree(model):
        fields.append("parent")

    options = {} if auto_id is None else {"auto_id": auto_id}
    form = forms.modelform_factory(model, fields=fields)(
        data, instance=instance, **options)
    if is_tree(model):
        terms = model.objects.all()
        if instance is not None:
            terms = terms.exclude(pk__in=[
                instance.pk, *(term.pk for term in descendants(instance))])
        max_depth = getattr(model, "MAX_DEPTH", None)
        if max_depth is not None:
            height = subtree_height(instance) if instance is not None else 1
            limit = max_depth - height
            allowed = [term.pk for term, depth in tree_order(terms)
                       if depth + 1 <= limit]
            terms = terms.filter(pk__in=allowed)
        parent = form.fields["parent"]
        form.fields["parent"] = TermChoiceField(
            queryset=terms, required=False, empty_label="–",
            label=parent.label, help_text=parent.help_text)
        if instance is not None and instance.parent is not None:
            form.initial["parent"] = instance.parent.key
    return form
