"""Tests of the article categories vocabulary (end-product-inventory:
Article categories, Articles, Item list, Inventory forms, Article list;
lab-registry: Registry pages, Registry forms; database-diagram: Tables
and columns).
"""

import json
import unittest
from typing import Any
from unittest import mock

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase
from django.utils import translation

from orgsyndb_web import schema_diagram as sd
from registry import snapshot
from vocabulary.models import (ChemicalClass, Group, Project, ReactionType,
                               Term)

from . import (field_value, make_article, make_category, make_substance,
               make_user, page, table)
from . import navigation_support as ns
from .collection_support import accept
from .inventory_support import (ARTICLES, LIST, NEW_ITEM, FormCase,
                                InventoryCase, fresh, item_data, item_url)
from .registry_support import REGISTRY, term_url
from .test_inventory_dialogs import HTMX
from .widget_support import history_entries, kv

VOCABULARY = "article-categories"
ADMIN_CATEGORIES = "/lab/admin/inventory/articlecategory/"


def _category_model() -> type[Any]:
    from inventory.models import ArticleCategory
    return ArticleCategory


def _errors(**fields: Any) -> dict[str, list[str]]:
    """Return ``full_clean`` errors for an unsaved ``ArticleCategory``
    with FIELDS over a valid key and label."""
    term = _category_model()(**{"key": "term", "label": "Term", **fields})
    try:
        term.full_clean()
    except ValidationError as error:
        return error.message_dict
    return {}


def _select_options(root: Any, name: str) -> list[tuple[str, str]]:
    """Return ``(value, text)`` pairs for every option of select NAME."""
    select = root.find("select", name=name)
    assert select is not None, f"missing select {name}"
    return [(o.get("value"), o.text()) for o in select.find_all("option")]


class ModelTests(TestCase):
    """Tests of ``BaseTerm``, ``Term``, ``ArticleCategory`` and
    ``Article.category`` (task 1.1)."""

    def test_baseterm_and_term_split(self) -> None:
        from orgsyndb_web.lock import LockedWrites
        from vocabulary.models import BaseTerm
        ArticleCategory = _category_model()
        self.assertTrue(BaseTerm._meta.abstract)
        self.assertFalse(issubclass(BaseTerm, LockedWrites))
        self.assertTrue(issubclass(Term, BaseTerm))
        self.assertTrue(issubclass(Term, LockedWrites))
        self.assertTrue(issubclass(ArticleCategory, BaseTerm))
        self.assertFalse(issubclass(ArticleCategory, Term))
        self.assertFalse(issubclass(ArticleCategory, LockedWrites))
        for model in (ChemicalClass, Group, Project, ReactionType):
            with self.subTest(model=model.__name__):
                self.assertTrue(issubclass(model, Term))

    def test_fields_table_and_shown_label(self) -> None:
        ArticleCategory = _category_model()
        self.assertEqual(ArticleCategory._meta.db_table,
                         "inventory_articlecategory")
        self.assertNotIn("parent",
                         {f.name for f in ArticleCategory._meta.get_fields()})
        self.assertEqual(ArticleCategory._meta.ordering, ["key"])
        esters = ArticleCategory.objects.create(
            key="esters", label="Esters", label_de="Ester")
        plain = ArticleCategory.objects.create(key="acids", label="Acids")
        self.assertEqual(str(esters), "esters")
        self.assertEqual(
            list(ArticleCategory.objects.values_list("key", flat=True)),
            ["acids", "esters"])
        with translation.override("de"):
            self.assertEqual(esters.shown_label, "Ester")
            self.assertEqual(plain.shown_label, "Acids")
        with translation.override("en"):
            self.assertEqual(esters.shown_label, "Esters")
            self.assertEqual(plain.shown_label, "Acids")

    def test_key_and_label_validation(self) -> None:
        ArticleCategory = _category_model()
        for key in ("a", "esters", "carboxylic-acids", "a1-b2"):
            with self.subTest(valid_key=key):
                self.assertNotIn("key", _errors(key=key))
        for key in ("", "Esters", "two words", "-a", "a-", "a--b", "a_b",
                    "ä", "k" * 51):
            with self.subTest(bad_key=key):
                self.assertIn("key", _errors(key=key))
        self.assertNotIn("key", _errors(key="k" * 50))
        self.assertNotIn("label", _errors(label="l" * 100))
        self.assertIn("label", _errors(label="l" * 101))
        self.assertIn("label", _errors(label=""))
        self.assertEqual(_errors(label_de=""), {})
        self.assertNotIn("label_de", _errors(label_de="l" * 100))
        self.assertIn("label_de", _errors(label_de="l" * 101))
        ArticleCategory.objects.create(key="taken", label="Taken")
        self.assertIn("key", _errors(key="taken"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            ArticleCategory.objects.create(key="taken", label="Two")

    def test_history_recorded(self) -> None:
        kl = make_user("kl", "KL")
        ArticleCategory = _category_model()
        term = ArticleCategory(key="esters", label="Esters", label_de="Ester")
        term._history_user = kl
        term.save()
        term.label_de = "Ester (alt)"
        term._history_user = kl
        term.save()
        records = list(term.history.order_by("history_id"))
        self.assertEqual([r.history_type for r in records], ["+", "~"])
        self.assertEqual([r.label_de for r in records],
                         ["Ester", "Ester (alt)"])
        self.assertEqual(records[-1].history_user, kl)

    def test_article_category_foreign_key_and_protection(self) -> None:
        from inventory.models import Article
        ArticleCategory = _category_model()
        field = Article._meta.get_field("category")
        self.assertIs(field.related_model, ArticleCategory)
        self.assertTrue(field.null)
        self.assertTrue(field.blank)
        self.assertEqual(field.remote_field.on_delete.__name__, "PROTECT")
        self.assertEqual(field.remote_field.related_name, "articles")
        esters = make_category("esters", "Esters", label_de="Ester")
        unused = make_category("unused", "Unused")
        article = make_article(make_substance("a"), "A-1", esters)
        self.assertEqual(list(esters.articles.all()), [article])
        with self.assertRaises(ProtectedError):
            esters.delete()
        self.assertTrue(ArticleCategory.objects.filter(key="esters").exists())
        unused.delete()
        self.assertFalse(ArticleCategory.objects.filter(key="unused").exists())

    def test_not_in_registry_snapshot(self) -> None:
        make_category("esters", "Esters", label_de="Ester")
        built = snapshot.build()
        self.assertEqual(set(built["vocabularies"]), {
            "chemical-classes", "inventory-groups", "projects",
            "reaction-types"})


class LockTests(TransactionTestCase):
    """Saving or deleting ``ArticleCategory`` takes no snapshot lock."""

    def test_article_category_writes_take_no_snapshot_lock(self) -> None:
        ArticleCategory = _category_model()
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            term = ArticleCategory.objects.create(key="esters", label="Esters")
            term.label = "Changed"
            term.save()
            ArticleCategory.objects.filter(pk=term.pk).update(label="Bulk")
            term.delete()
            ArticleCategory.objects.create(key="more", label="More")
            ArticleCategory.objects.filter(key="more").delete()
        hold.assert_not_called()

        with mock.patch("orgsyndb_web.lock.hold") as hold:
            reaction = ReactionType.objects.create(key="esterification",
                                                   label="Esterification")
            reaction.delete()
        self.assertGreaterEqual(hold.call_count, 2)


class RegistryPageAndFormTests(FormCase):
    """Tests of ``/lab/registry/article-categories/``, its term forms and
    its menu entry (task 1.2)."""

    def test_the_article_categories_page(self) -> None:
        """Scenario: The article categories' page."""
        esters = make_category("esters", "Esters", label_de="Ester")
        make_category("acids", "Acids", label_de="Säuren")
        make_article(self.cinnamic, "CH-0012", esters)
        make_article(make_substance("aspirin", "Aspirin"), "CH-0010", esters)

        self.client.logout()
        root = page(self.client.get(term_url(VOCABULARY)))
        self.assertEqual(root.find("h1").text(), "Artikelkategorien")
        header, rows = table(root)
        self.assertEqual(header, [
            "Schlüssel", "Bezeichnung", "Bezeichnung deutsch", "Verwendet"])
        self.assertNotIn("Oberbegriff", header)
        self.assertEqual([r["Schlüssel"].text() for r in rows],
                         ["acids", "esters"])
        self.assertEqual(
            [(r["Bezeichnung"].text(), r["Bezeichnung deutsch"].text(),
              r["Verwendet"].text()) for r in rows],
            [("Acids", "Säuren", "0"), ("Esters", "Ester", "2")])
        self.assertFalse([a for a in root.find_all("a")
                          if a.text() == "Neuer Begriff"])
        self.assertNotIn(REGISTRY, [a.get("href") for a in
                                    root.find("main").find_all("a")])

        self.client.force_login(self.kl)
        signed = page(self.client.get(term_url(VOCABULARY)))
        new_links = [a for a in signed.find_all("a")
                     if a.text() == "Neuer Begriff"]
        self.assertEqual([a.get("href") for a in new_links],
                         [term_url(VOCABULARY, "new")])
        _, signed_rows = table(signed)
        for row in signed_rows:
            key = row["Schlüssel"].text()
            self.assertEqual(
                [a.get("href") for a in row["Schlüssel"].find_all("a")],
                [term_url(VOCABULARY, key, "edit")])

        accept(language="en")
        en_root = page(self.client.get(term_url(VOCABULARY)))
        self.assertEqual(en_root.find("h1").text(), "Article categories")
        en_header, _ = table(en_root)
        self.assertEqual(en_header, [
            "Key", "Label", "German label", "In use"])
        self.assertTrue([a for a in en_root.find_all("a")
                         if a.text() == "New term"])

    def test_term_forms_create_and_edit(self) -> None:
        ArticleCategory = _category_model()
        new_url = term_url(VOCABULARY, "new")
        self.client.logout()
        self.assertEqual(self.client.get(new_url).status_code, 302)
        self.assertEqual(
            self.client.post(new_url, {"key": "x", "label": "X"}).status_code,
            302)
        self.assertFalse(ArticleCategory.objects.exists())

        self.client.force_login(self.kl)
        new_root = page(self.client.get(new_url))
        form = new_root.find("input", name="key").closest("form")
        controls = {c.get("name") for c in form.find_all(
            ("input", "select", "textarea")) if c.get("name")
            and c.get("name") != "csrfmiddlewaretoken"}
        self.assertEqual(controls, {"key", "label", "label_de"})

        self.refused(self.client.post(new_url, {
            "key": "Bad Key", "label": "Bad"}), "key")
        self.refused(self.client.post(new_url, {
            "key": "esters", "label": ""}), "label")
        self.assertFalse(ArticleCategory.objects.exists())

        done = self.client.post(new_url, {
            "key": "esters", "label": "Esters", "label_de": ""})
        self.assertRedirects(done, term_url(VOCABULARY),
                             fetch_redirect_response=False)
        created = ArticleCategory.objects.get(key="esters")
        self.assertEqual(created.history.get().history_type, "+")
        self.assertEqual(created.history.get().history_user, self.kl)

        edit_url = term_url(VOCABULARY, "esters", "edit")
        edit_root = page(self.client.get(edit_url))
        self.assertIsNone(edit_root.find("input", name="key"))
        self.assertIsNone(edit_root.find("select", name="parent"))
        done = self.client.post(edit_url, {
            "key": "other", "label": "Esters", "label_de": "Ester"})
        self.assertRedirects(done, term_url(VOCABULARY),
                             fetch_redirect_response=False)
        created.refresh_from_db()
        self.assertEqual((created.key, created.label_de), ("esters", "Ester"))
        self.assertEqual(
            created.history.order_by("-history_id").first().history_type, "~")

    def test_term_dialog_save(self) -> None:
        ArticleCategory = _category_model()
        done = self.client.post(
            term_url(VOCABULARY, "new"),
            {"key": "acids", "label": "Acids", "label_de": "Säuren"},
            **HTMX)
        self.assertEqual(done.status_code, 204)
        saved = json.loads(done["HX-Trigger"])["lab-saved"]
        self.assertEqual(saved["articlecategory"],
                         ArticleCategory.objects.get(key="acids").pk)

    def test_stammdaten_menu_entry(self) -> None:
        make_category("esters", "Esters", label_de="Ester")
        for language, group_name in (("de", "Stammdaten"),
                                     ("en", "Master data")):
            accept(language=language)
            root = page(self.client.get(term_url(VOCABULARY)))
            groups = dict(ns.shown(root))
            entries = [href for href, _ in groups[group_name]]
            self.assertIn(term_url(VOCABULARY), entries)
            self.assertGreater(entries.index(term_url(VOCABULARY)),
                               entries.index("/lab/registry/reaction-types/"))

        accept(language="de")
        self.assertEqual(
            ns.marks(self.client.get(term_url(VOCABULARY))),
            {term_url(VOCABULARY): "page"})
        for sub in (term_url(VOCABULARY, "new"),
                    term_url(VOCABULARY, "esters", "edit")):
            with self.subTest(path=sub):
                self.assertEqual(
                    ns.marks(self.client.get(sub)),
                    {term_url(VOCABULARY): "true"})


class AdminTests(InventoryCase):
    """Tests of ``ArticleCategory`` in the admin (tasks 1.1, 1.2)."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        self.client.force_login(self.staff)

    def test_category_named_by_article_protected_in_admin(self) -> None:
        """Scenario: A category named by an article (admin deletion)."""
        ArticleCategory = _category_model()
        esters = make_category("esters", "Esters", label_de="Ester")
        unused = make_category("unused", "Unused")
        make_article(make_substance("cinnamic-acid", "(E)-Cinnamic acid",
                                    name_de="(E)-Zimtsäure"),
                     "CH-0012", esters)
        done = self.client.post(f"{ADMIN_CATEGORIES}{esters.pk}/delete/",
                                {"post": "yes"})
        self.assertEqual(done.status_code, 200)
        text = done.content.decode("utf-8")
        self.assertTrue("CH-0012" in text or "cinnamic-acid" in text, text)
        self.assertTrue(ArticleCategory.objects.filter(key="esters").exists())
        deleted = self.client.post(f"{ADMIN_CATEGORIES}{unused.pk}/delete/",
                                   {"post": "yes"})
        self.assertEqual(deleted.status_code, 302)
        self.assertFalse(ArticleCategory.objects.filter(key="unused").exists())

    def test_category_admin_lists_searches_and_keeps_key_readonly(
            self) -> None:
        ArticleCategory = _category_model()
        esters = make_category("esters", "Fatty esters",
                               label_de="Fettsäureester")
        make_category("acids", "Acids", label_de="Säuren")
        for query in ("fatty", "fettsäure"):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{ADMIN_CATEGORIES}?q={query}").content.decode("utf-8")
                self.assertIn("esters", text)
                self.assertNotIn("acids", text)
        change = page(self.client.get(
            f"{ADMIN_CATEGORIES}{esters.pk}/change/"))
        editable = {e.get("name") for e in change.find_all(
            ("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in (
                "submit", "hidden", "button")}
        self.assertIn("label", editable)
        self.assertNotIn("key", editable)
        self.assertEqual(
            self.client.get(
                f"{ADMIN_CATEGORIES}{esters.pk}/history/").status_code, 200)
        self.assertEqual(
            self.client.post(f"{ADMIN_CATEGORIES}add/", {
                "key": "salts", "label": "Salts", "label_de": "Salze",
            }).status_code, 302)
        self.assertTrue(ArticleCategory.objects.filter(key="salts").exists())


class ItemFormCategoryTests(FormCase):
    """Tests of the category choice on new-item and edit forms (task 2.1)."""

    def test_categories_offered_on_new_item_form(self) -> None:
        """Scenario: Categories offered on the new-item form."""
        make_category("esters", "Esters", label_de="Ester")
        make_category("acids", "Acids", label_de="Säuren")
        root = page(self.client.get(NEW_ITEM))
        self.assertIsNone(root.find("datalist", id="categories"))
        select = root.find("select", name="category")
        self.assertIsNotNone(select)
        self.assertIn("searchable-choice",
                      (select.get("data-controller") or "").split())
        self.assertEqual(_select_options(root, "category"),
                         [("", "–"), ("esters", "Ester"), ("acids", "Säuren")])

        accept(language="en")
        en_root = page(self.client.get(NEW_ITEM))
        self.assertEqual(_select_options(en_root, "category"),
                         [("", "–"), ("acids", "Acids"), ("esters", "Esters")])

        from inventory.models import Article, Item
        response = self.client.post(
            NEW_ITEM, item_data(category="no-such-category"))
        self.refused(response, "category")
        self.assertFalse(Item.objects.exists())
        self.assertFalse(Article.objects.exists())

    def test_new_item_empty_category_keeps_existing_articles_category(
            self) -> None:
        from inventory.models import Article
        acids = make_category("acids", "Acids", label_de="Säuren")
        esters = make_category("esters", "Esters", label_de="Ester")
        make_article(self.cinnamic, "CH-0012", acids)
        done = self.client.post(
            NEW_ITEM, item_data(size="50", article_number="", category=""))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Article.objects.get(pk=self.cinnamic.pk).category,
                         acids)
        done = self.client.post(
            NEW_ITEM, item_data(size="100", article_number="",
                                category="esters"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Article.objects.get(pk=self.cinnamic.pk).category,
                         esters)

    def test_category_chosen_and_cleared_on_edit_form(self) -> None:
        """Scenario: Category chosen and cleared on the edit form."""
        acids = make_category("acids", "Acids", label_de="Säuren")
        make_category("esters", "Esters", label_de="Ester")
        small = self.item("CH-0012", size="50", unit="umol", category=acids)
        large = self.item("CH-0012", size="100", unit="umol")

        root = page(self.client.get(item_url(small, "edit")))
        select = root.find("select", name="category")
        self.assertIsNotNone(select)
        self.assertIn("searchable-choice",
                      (select.get("data-controller") or "").split())
        self.assertEqual(_select_options(root, "category")[0], ("", "–"))
        self.assertEqual(field_value(root, "category"), "acids")

        bad = self.client.post(item_url(small, "edit"), {
            "category": "no-such-category", "status": "active", "note": ""})
        self.refused(bad, "category")
        self.assertEqual(fresh(small).article.category, acids)

        self.client.post(item_url(small, "edit"), {
            "category": "esters", "status": "active", "note": ""})
        _, rows = table(page(self.client.get(LIST)))
        self.assertEqual([r["Kategorie"].text() for r in rows],
                         ["Ester", "Ester"])

        self.client.post(item_url(large, "edit"), {
            "category": "", "status": "active", "note": ""})
        _, rows = table(page(self.client.get(LIST)))
        self.assertEqual([r["Kategorie"].text() for r in rows], ["", ""])
        self.assertIsNone(fresh(small).article.category)
        self.assertEqual(kv(page(self.client.get(
            "/lab/inventory/articles/cinnamic-acid/")))["Kategorie"].text(),
            "–")


class ListAndHistoryCategoryTests(InventoryCase):
    """Tests of list display, filtering, ordering, search and article
    change history with ``ArticleCategory`` (task 2.2)."""

    def test_category_named_by_article_on_german_and_english_pages(
            self) -> None:
        """Scenario: A category named by an article (lists and article
        page)."""
        esters = make_category("esters", "Esters", label_de="Ester")
        acids = make_category("acids", "Acids", label_de="Säuren")
        self.item("CH-0012", category=esters)
        self.item("CH-0010", category=acids)

        _, item_rows = table(page(self.client.get(LIST)))
        self.assertEqual(
            {r["Artikelnr."].text(): r["Kategorie"].text() for r in item_rows},
            {"CH-0012": "Ester", "CH-0010": "Säuren"})
        cinnamic = "/lab/inventory/articles/cinnamic-acid/"
        self.assertEqual(
            kv(page(self.client.get(cinnamic)))["Kategorie"].text(),
            "Ester")

        _, filtered = table(page(self.client.get(f"{LIST}?category=esters")))
        self.assertEqual([r["Artikelnr."].text() for r in filtered],
                         ["CH-0012"])
        _, article_filtered = table(
            page(self.client.get(f"{ARTICLES}?category=esters")))
        self.assertEqual([r["Artikelnr."].text() for r in article_filtered],
                         ["CH-0012"])

        accept(language="en")
        _, en_rows = table(page(self.client.get(LIST)))
        self.assertEqual(
            {r["Article no."].text(): r["Category"].text() for r in en_rows},
            {"CH-0012": "Esters", "CH-0010": "Acids"})
        self.assertEqual(
            kv(page(self.client.get(
                "/lab/inventory/articles/cinnamic-acid/")))["Category"].text(),
            "Esters")

    def test_item_list_sort_and_search_by_shown_label(self) -> None:
        """Scenario: By category first; search and offered categories."""
        esters = make_category("esters", "Esters", label_de="Ester")
        acids = make_category("acids", "Acids", label_de="Säuren")
        charge_10 = make_category("charge-10", "Charge 10")
        charge_2 = make_category("charge-2", "Charge 2")
        make_category("unused", "Unused", label_de="Unbenutzt")
        self.item("A-2", category=esters)
        self.item("A-1", category=acids)
        self.item("A-3", category=esters)
        self.item("A-5", category=charge_10)
        self.item("A-6", category=charge_2)
        self.item("A-4")

        def articles(query: str = "") -> list[str]:
            _, rows = table(page(self.client.get(LIST + query)))
            return [(r.get("Artikelnr.") or r["Article no."]).text()
                    for r in rows]

        self.assertEqual(articles(),
                         ["A-6", "A-5", "A-2", "A-3", "A-1", "A-4"])
        self.assertEqual(articles("?sort=category&dir=desc"),
                         ["A-1", "A-2", "A-3", "A-5", "A-6", "A-4"])
        self.assertEqual(articles("?q=ester"), ["A-2", "A-3"])
        self.assertEqual(articles("?q=acids"), ["A-1"])
        self.assertEqual(articles("?q=säur"), ["A-1"])

        offered = _select_options(page(self.client.get(LIST)), "category")
        self.assertEqual(offered[0], ("", "Alle Kategorien"))
        self.assertEqual(set(offered[1:]), {
            ("charge-2", "Charge 2"), ("charge-10", "Charge 10"),
            ("esters", "Ester"), ("acids", "Säuren")})
        self.assertLess(offered.index(("esters", "Ester")),
                        offered.index(("acids", "Säuren")))

        accept(language="en")
        self.assertEqual(articles(),
                         ["A-1", "A-6", "A-5", "A-2", "A-3", "A-4"])
        self.assertEqual(articles("?sort=category&dir=desc"),
                         ["A-2", "A-3", "A-5", "A-6", "A-1", "A-4"])
        en_offered = _select_options(page(self.client.get(LIST)), "category")
        self.assertLess(en_offered.index(("acids", "Acids")),
                        en_offered.index(("esters", "Esters")))

    def test_article_list_sort_and_search_by_shown_label(self) -> None:
        esters = make_category("esters", "Esters", label_de="Ester")
        acids = make_category("acids", "Acids", label_de="Säuren")
        charge_10 = make_category("charge-10", "Charge 10")
        charge_2 = make_category("charge-2", "Charge 2")
        make_category("unused", "Unused", label_de="Unbenutzt")
        self.item("A-2", category=esters)
        self.item("A-1", category=acids)
        self.item("A-5", category=charge_10)
        self.item("A-6", category=charge_2)
        self.item("A-4")

        def articles(query: str = "") -> list[str]:
            _, rows = table(page(self.client.get(ARTICLES + query)))
            return [(r.get("Artikelnr.") or r["Article no."]).text()
                    for r in rows]

        self.assertEqual(articles("?sort=category"),
                         ["A-6", "A-5", "A-2", "A-1", "A-4"])
        self.assertEqual(articles("?sort=category&dir=desc"),
                         ["A-1", "A-2", "A-5", "A-6", "A-4"])
        self.assertEqual(articles("?q=acids"), ["A-1"])
        self.assertEqual(articles("?q=säur"), ["A-1"])
        offered = _select_options(page(self.client.get(ARTICLES)), "category")
        self.assertEqual(offered[0], ("", "Alle Kategorien"))
        self.assertEqual(set(offered[1:]), {
            ("charge-2", "Charge 2"), ("charge-10", "Charge 10"),
            ("esters", "Ester"), ("acids", "Säuren")})
        self.assertLess(offered.index(("esters", "Ester")),
                        offered.index(("acids", "Säuren")))

    def test_category_in_change_history(self) -> None:
        """Scenario: A category in the change history."""
        esters = make_category("esters", "Esters", label_de="Ester")
        acids = make_category("acids", "Acids", label_de="Säuren")
        article = make_article(
            make_substance("cinnamic-acid", "(E)-Cinnamic acid",
                           name_de="(E)-Zimtsäure"),
            "CH-0012", esters, user=self.kl)
        article.category = acids
        article._history_user = self.ae
        article.save()
        esters.label_de = "Ester (alt)"
        esters.save()

        first = history_entries(page(self.client.get(
            "/lab/inventory/articles/cinnamic-acid/")))
        self.assertIn("Kategorie", first[0].changes[0])
        self.assertIn("Ester (alt)", first[0].changes[0])
        self.assertIn("Säuren", first[0].changes[0])
        self.assertLess(first[0].changes[0].index("Ester (alt)"),
                        first[0].changes[0].index("Säuren"))

        accept(language="en")
        en_first = history_entries(page(self.client.get(
            "/lab/inventory/articles/cinnamic-acid/")))
        self.assertIn("Esters", en_first[0].changes[0])
        self.assertIn("Acids", en_first[0].changes[0])
        self.assertLess(en_first[0].changes[0].index("Esters"),
                        en_first[0].changes[0].index("Acids"))

        esters.delete()
        accept(language="de")
        second = history_entries(page(self.client.get(
            "/lab/inventory/articles/cinnamic-acid/")))
        self.assertIn("–", second[0].changes[0])
        self.assertIn("Säuren", second[0].changes[0])
        self.assertLess(second[0].changes[0].index("–"),
                        second[0].changes[0].index("Säuren"))


class DiagramTests(unittest.TestCase):
    """Tests of ``inventory_articlecategory`` and
    ``inventory_article.category_id`` in the diagram (task 3.2)."""

    def test_article_category_table_and_article_fk_in_diagram(self) -> None:
        schema = sd.collect()
        tables = {t.name: t for t in schema.tables}
        self.assertIn("inventory_articlecategory", tables)
        cat_table = tables["inventory_articlecategory"]
        self.assertEqual([c.name for c in cat_table.columns],
                         ["id", "key", "label", "label_de"])
        self.assertEqual(cat_table.history,
                         "inventory_historicalarticlecategory")
        article_cols = {c.name: c for c in tables["inventory_article"].columns}
        cat_fk = article_cols["category_id"]
        self.assertEqual((cat_fk.key, cat_fk.type, cat_fk.nullable,
                          cat_fk.ref, cat_fk.on_delete),
                         ("FK", "bigint", True, "inventory_articlecategory",
                          "PROTECT"))
