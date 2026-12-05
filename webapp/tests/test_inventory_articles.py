"""Tests of the articles (end-product-inventory: Articles)."""

from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from inventory.models import Article

from . import (make_article, make_category, make_item, make_substance,
               make_user)

from .inventory_support import InventoryCase, fresh


def errors(**fields: Any) -> dict[str, list[str]]:
    """The errors of ``full_clean`` for an unsaved article of a new
    substance with ``fields``."""
    article = Article(**{"substance": make_substance("probe"), **fields})
    try:
        article.full_clean()
    except ValidationError as error:
        return error.message_dict
    return {}


class FieldTests(TestCase):

    def test_the_table(self) -> None:
        self.assertEqual(Article._meta.db_table, "inventory_article")

    def test_the_substance_is_the_primary_key(self) -> None:
        field = Article._meta.get_field("substance")
        self.assertTrue(field.primary_key)
        self.assertTrue(field.one_to_one)
        self.assertEqual(Article._meta.pk.name, "substance")
        self.assertEqual(field.related_model._meta.label,
                         "registry.Substance")

    def test_an_article_is_one_substance(self) -> None:
        substance = make_substance("a")
        article = make_article(substance, "A-1")
        self.assertEqual(article.pk, substance.pk)
        self.assertEqual(Article.objects.get(pk=substance.pk), article)

    def test_a_substance_has_at_most_one_article(self) -> None:
        substance = make_substance("a")
        make_article(substance, "A-1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Article.objects.create(substance=substance,
                                   article_number="A-2")

    def test_a_substance_need_not_be_an_article(self) -> None:
        make_substance("a")
        self.assertFalse(Article.objects.exists())

    def test_an_article_keeps_its_fields(self) -> None:
        acids = make_category("acids", "Acids", label_de="Säuren")
        article = make_article(make_substance("a"), "CH-0012", acids)
        found = Article.objects.get(pk=article.pk)
        self.assertEqual((found.article_number, found.category),
                         ("CH-0012", acids))

    def test_the_number_has_at_most_30_characters(self) -> None:
        self.assertNotIn("article_number",
                         errors(article_number="A" * 30))
        self.assertIn("article_number", errors(article_number="A" * 31))

    def test_the_number_and_the_category_are_optional(self) -> None:
        self.assertEqual(errors(), {})
        self.assertEqual(errors(article_number=None, category=None), {})


class NumberTests(TestCase):

    def test_a_number_is_unique_among_articles(self) -> None:
        make_article(make_substance("a"), "CH-0012")
        self.assertTrue(errors(article_number="CH-0012"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Article.objects.create(substance=make_substance("b"),
                                   article_number="CH-0012")

    def test_articles_without_a_number_do_not_conflict(self) -> None:
        make_article(make_substance("a"))
        make_article(make_substance("b"))
        self.assertEqual(Article.objects.filter(
            article_number__isnull=True).count(), 2)

    def test_an_article_has_none_until_it_is_given_one(self) -> None:
        article = make_article(make_substance("a"))
        self.assertIsNone(article.article_number)
        article.article_number = "CH-0021"
        article.save()
        self.assertEqual(Article.objects.get(pk=article.pk)
                         .article_number, "CH-0021")


class DeletionTests(TestCase):

    def test_an_article_with_items_cannot_be_deleted(self) -> None:
        kl = make_user("kl", "KL")
        item = make_item(kl, "CH-0012")
        with self.assertRaises(ProtectedError):
            item.article.delete()
        self.assertTrue(Article.objects.exists())

    def test_an_article_without_items_can_be_deleted(self) -> None:
        article = make_article(make_substance("a"), "A-1")
        article.delete()
        self.assertFalse(Article.objects.exists())


class HistoryTests(TestCase):

    def test_creation_and_changes_are_kept(self) -> None:
        kl = make_user("kl", "KL")
        article = Article(substance=make_substance("a"))
        article._history_user = kl
        article.save()
        acids = make_category("acids", "Acids", label_de="Säuren")
        article.article_number = "CH-0021"
        article.category = acids
        article._history_user = kl
        article.save()
        records = list(article.history.order_by("history_id"))
        self.assertEqual([r.history_type for r in records], ["+", "~"])
        self.assertEqual(records[0].history_user, kl)
        self.assertIsNone(records[0].article_number)
        self.assertEqual(records[1].article_number, "CH-0021")
        self.assertEqual(records[1].category, acids)


class CreateArticleTests(InventoryCase):

    def test_creation_normalizes_blank_number_and_records_user(self) -> None:
        from inventory.bookings import create_article

        substance = make_substance("fresh")
        category = make_category("acids")
        article = create_article(self.kl, substance=substance,
                                 article_number="", category=category)
        self.assertEqual(article.pk, substance.pk)
        stored = fresh(article)
        self.assertIsNone(stored.article_number)
        self.assertEqual(stored.category, category)
        history = article.history.get()
        self.assertEqual((history.history_type, history.history_user),
                         ("+", self.kl))

    def test_creation_refuses_an_existing_article_or_taken_number(self) -> None:
        from inventory.bookings import create_article

        existing = make_substance("existing")
        make_article(existing, "CH-0001")
        with self.refusing("substance"):
            create_article(self.kl, substance=existing,
                           article_number="CH-0002")

        new = make_substance("fresh")
        with self.refusing("article_number"):
            create_article(self.kl, substance=new,
                           article_number="CH-0001")
        with self.refusing("article_number"):
            create_article(self.kl, substance=new,
                           article_number="CH-" + "0" * 28)

        article = create_article(self.kl, substance=new,
                                 article_number="CH-" + "1" * 27)
        self.assertEqual(fresh(article).article_number, "CH-" + "1" * 27)
