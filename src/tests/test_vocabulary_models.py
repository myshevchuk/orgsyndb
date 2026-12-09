"""Tests of the vocabularies' records (lab-registry: Vocabularies)."""

from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import translation

from vocabulary.models import (ChemicalClass, Group, Project, ReactionType,
                               tree_order)

from . import make_class, make_group, make_substance, make_user

TREES = [ChemicalClass, Group, Project]
ALL = [ChemicalClass, Group, Project, ReactionType]
TABLES = {ChemicalClass: "vocabulary_chemicalclass",
          Group: "vocabulary_group", Project: "vocabulary_project",
          ReactionType: "vocabulary_reactiontype"}


def errors(model: Any, **fields: Any) -> dict[str, list[str]]:
    """The errors of ``full_clean`` for an unsaved term of ``model``
    with ``fields`` over a valid label."""
    term = model(**{"label": "Term", **fields})
    try:
        term.full_clean()
    except ValidationError as error:
        return error.message_dict
    return {}


class TermFieldTests(TestCase):

    def test_the_four_vocabularies_have_their_tables(self) -> None:
        for model, table in TABLES.items():
            with self.subTest(model=model.__name__):
                self.assertEqual(model._meta.db_table, table)

    def test_a_term_has_two_labels_and_no_key(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                names = {field.name for field in model._meta.get_fields()}
                history_names = {
                    field.name
                    for field in model.history.model._meta.get_fields()
                }
                self.assertNotIn("key", names)
                self.assertNotIn("key", history_names)
                term = model.objects.create(
                    label="Aldehydes", label_de="Aldehyde")
                term.refresh_from_db()
                self.assertEqual(
                    (term.label, term.label_de), ("Aldehydes", "Aldehyde"))

    def test_the_german_label_is_optional(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                self.assertEqual(errors(model), {})
                self.assertEqual(errors(model, label_de=""), {})

    def test_str_is_the_shown_label(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                german = model.objects.create(
                    label="Aldehydes", label_de="Aldehyde")
                english_only = model.objects.create(
                    label="Alcohols", label_de="   ")
                self.assertEqual(str(german), "Aldehyde")
                self.assertEqual(str(english_only), "Alcohols")
                with translation.override("en"):
                    self.assertEqual(str(german), "Aldehydes")
                    self.assertEqual(str(english_only), "Alcohols")

    def test_the_trees_have_a_parent_of_their_own_vocabulary(self) -> None:
        for model in TREES:
            with self.subTest(model=model.__name__):
                field = model._meta.get_field("parent")
                self.assertIs(field.related_model, model)
                self.assertTrue(field.null)
                self.assertTrue(field.blank)

    def test_the_reaction_types_are_a_flat_list(self) -> None:
        names = {field.name for field in ReactionType._meta.get_fields()}
        self.assertNotIn("parent", names)

    def test_a_term_has_no_parent_by_default(self) -> None:
        for model in TREES:
            with self.subTest(model=model.__name__):
                self.assertIsNone(model.objects.create(label="Top").parent)

    def test_the_label_is_required_and_has_at_most_100_characters(
            self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                self.assertNotIn("label", errors(model, label="l" * 100))
                self.assertIn("label", errors(model, label="l" * 101))
                self.assertIn("label", errors(model, label=""))

    def test_the_german_label_has_at_most_100_characters(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                self.assertNotIn("label_de",
                                 errors(model, label_de="l" * 100))
                self.assertIn("label_de",
                              errors(model, label_de="l" * 101))


class DuplicateSiblingTests(TestCase):
    """Duplicate labels among siblings are refused in both languages, by
    validation and by the database."""

    def test_duplicate_english_sibling_is_refused_in_all_vocabularies(
            self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                model.objects.create(label="Oxidation", label_de="Oxidation")
                err = errors(model, label="  oxidation ", label_de="Neu")
                self.assertIn("label", err)
                self.assertNotIn("label_de", err)
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(label=" OXIDATION ", label_de="Neu")

    def test_duplicate_german_sibling_marks_label_de(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                model.objects.create(label="Alpha", label_de="Besser")
                err = errors(model, label="Gamma", label_de="  besser ")
                self.assertIn("label_de", err)
                self.assertNotIn("label", err)
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(label="Delta", label_de=" BESSER ")

    def test_duplicate_german_fallback_marks_label(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                model.objects.create(label="Alpha", label_de="AK Weber")
                for blank_de in ("", "   "):
                    err = errors(model, label="ak weber", label_de=blank_de)
                    self.assertIn("label", err)
                    self.assertNotIn("label_de", err)
                    with self.assertRaises(IntegrityError), \
                            transaction.atomic():
                        model.objects.create(
                            label=" ak weber ", label_de=blank_de)

    def test_existing_blank_german_fallback_collides_with_new_german_label(
            self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                model.objects.create(label="AK Weber", label_de="   ")
                err = errors(model, label="Weber lab", label_de="ak weber")
                self.assertIn("label_de", err)
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(
                        label="Weber lab", label_de="ak weber")

    def test_case_uses_database_lower_for_german_sharp_s(self) -> None:
        model = ReactionType
        model.objects.create(label="Straße")
        other = model(label="STRASSE")
        other.full_clean()
        other.save()
        self.assertEqual(model.objects.count(), 2)

    def test_same_label_is_allowed_under_different_parents_or_vocabularies(
            self) -> None:
        for model in ALL:
            model.objects.create(label="Shared", label_de="Geteilt")
        self.assertEqual(sum(model.objects.filter(label="Shared").count()
                             for model in ALL), len(ALL))
        for model in TREES:
            with self.subTest(model=model.__name__):
                first = model.objects.create(label="Parent A")
                second = model.objects.create(label="Parent B")
                model.objects.create(label="Child", parent=first)
                model.objects.create(label="Child", parent=second)

    def test_editing_self_with_padding_succeeds(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                term = model.objects.create(label="Oxidation")
                term.label = "Oxidation "
                term.label_de = "Oxidationen"
                term.full_clean()
                term.save()

    def test_siblings_order_by_shown_label_then_id(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                b = model.objects.create(label="Eta", label_de="Beta 2")
                a10 = model.objects.create(label="Theta", label_de="Alpha 10")
                a2 = model.objects.create(label="Zeta", label_de="Alpha 2")
                with translation.override("de"):
                    self.assertEqual(
                        [term for term, _ in tree_order(model.objects.all())],
                        [a2, a10, b])
                with translation.override("en"):
                    self.assertEqual(
                        [term for term, _ in tree_order(model.objects.all())],
                        [b, a10, a2])

    def test_equal_sort_keys_order_by_id(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                earlier = model.objects.create(label="Box 2")
                later = model.objects.create(label="Box 02")
                self.assertEqual(
                    [term for term, _ in tree_order([later, earlier])],
                    [earlier, later])


class TermProtectionTests(TestCase):

    def test_a_term_with_children_cannot_be_deleted(self) -> None:
        for model in TREES:
            with self.subTest(model=model.__name__):
                parent = model.objects.create(label="Top")
                child = model.objects.create(label="Sub", parent=parent)
                with self.assertRaises(ProtectedError):
                    parent.delete()
                self.assertTrue(model.objects.filter(pk=parent.pk).exists())
                child.delete()
                parent.delete()

    def test_a_group_of_a_substance_cannot_be_deleted(self) -> None:
        group = make_group("Reagents")
        make_substance("Acetone", group=group)
        with self.assertRaises(ProtectedError):
            group.delete()
        self.assertTrue(Group.objects.filter(pk=group.pk).exists())

    def test_a_chemical_class_of_a_substance_cannot_be_deleted(
            self) -> None:
        term = make_class("Ketones")
        make_substance("Acetone", classes=[term])
        with self.assertRaises(ProtectedError):
            term.delete()
        self.assertTrue(ChemicalClass.objects.filter(pk=term.pk).exists())

    def test_a_term_in_no_use_can_be_deleted(self) -> None:
        for model in ALL:
            with self.subTest(model=model.__name__):
                term = model.objects.create(label="Free")
                term.delete()
                self.assertFalse(model.objects.filter(pk=term.pk).exists())


class TermHistoryTests(TestCase):

    def test_each_vocabulary_keeps_a_history(self) -> None:
        kl = make_user("kl", "KL")
        for model in ALL:
            with self.subTest(model=model.__name__):
                term = model(label="Top")
                term._history_user = kl
                term.save()
                term.label = "Changed"
                term._history_user = kl
                term.save()
                records = list(term.history.order_by("history_id"))
                self.assertEqual([r.history_type for r in records],
                                 ["+", "~"])
                self.assertEqual([r.label for r in records],
                                 ["Top", "Changed"])
                self.assertEqual(records[-1].history_user, kl)
