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
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import translation

from orgsyndb_web import schema_diagram as sd
from vocabulary.models import (ChemicalClass, Group, Project, ReactionType,
                               Term)

from . import (field_value, make_article, make_category, make_substance,
               make_user, page, table)
from . import navigation_support as ns
from .inventory_support import (ARTICLES, LIST, NEW_ARTICLE, NEW_ITEM,
                                FormCase, InventoryCase, fresh, item_data)
from .registry_support import REGISTRY, term_url
from .test_inventory_dialogs import HTMX
from .widget_support import history_entries, kv

VOCABULARY = "article-categories"
ADMIN_CATEGORIES = "/admin/inventory/articlecategory/"


def _category_model() -> type[Any]:
    from inventory.models import ArticleCategory
    return ArticleCategory


def _errors(**fields: Any) -> dict[str, list[str]]:
    """Return ``full_clean`` errors for an unsaved ``ArticleCategory``
    with FIELDS over a valid label."""
    term = _category_model()(**{"label": "Term", **fields})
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
        names = {f.name for f in ArticleCategory._meta.get_fields()}
        history_names = {
            f.name for f in ArticleCategory.history.model._meta.get_fields()}
        self.assertNotIn("key", names)
        self.assertNotIn("key", history_names)
        self.assertNotIn("parent", names)
        self.assertEqual(ArticleCategory._meta.ordering, ["label", "id"])
        esters = ArticleCategory.objects.create(
            label="Esters", label_de="Ester")
        plain = ArticleCategory.objects.create(label="Acids")
        self.assertEqual(
            list(ArticleCategory.objects.values_list("label", flat=True)),
            ["Acids", "Esters"])
        with translation.override("de"):
            self.assertEqual(esters.shown_label, "Ester")
            self.assertEqual(str(esters), "Ester")
            self.assertEqual(plain.shown_label, "Acids")
            self.assertEqual(str(plain), "Acids")
        with translation.override("en"):
            self.assertEqual(esters.shown_label, "Esters")
            self.assertEqual(str(esters), "Esters")
            self.assertEqual(plain.shown_label, "Acids")
            self.assertEqual(str(plain), "Acids")

    def test_label_validation_and_duplicate_siblings(self) -> None:
        ArticleCategory = _category_model()
        self.assertNotIn("label", _errors(label="l" * 100))
        self.assertIn("label", _errors(label="l" * 101))
        self.assertIn("label", _errors(label=""))
        self.assertEqual(_errors(label_de=""), {})
        self.assertNotIn("label_de", _errors(label_de="l" * 100))
        self.assertIn("label_de", _errors(label_de="l" * 101))

        taken = ArticleCategory.objects.create(
            label="Taken", label_de="Vergeben")
        err = _errors(label="  taken ", label_de="Andere")
        self.assertIn("label", err)
        self.assertNotIn("label_de", err)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ArticleCategory.objects.create(label=" TAKEN ", label_de="Andere")

        err_de = _errors(label="Other", label_de="  vergeben ")
        self.assertIn("label_de", err_de)
        self.assertNotIn("label", err_de)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ArticleCategory.objects.create(
                label="Other", label_de=" VERGEBEN ")

        err_fallback = _errors(label="vergeben", label_de="   ")
        self.assertIn("label", err_fallback)
        self.assertNotIn("label_de", err_fallback)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ArticleCategory.objects.create(label="vergeben", label_de="   ")

        taken.label = "Taken "
        taken.full_clean()
        taken.save()

    def test_history_recorded(self) -> None:
        kl = make_user("kl", "KL")
        ArticleCategory = _category_model()
        term = ArticleCategory(label="Esters", label_de="Ester")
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
        esters = make_category("Esters", label_de="Ester")
        unused = make_category("Unused")
        article = make_article(make_substance("a"), "A-1", esters)
        self.assertEqual(list(esters.articles.all()), [article])
        with self.assertRaises(ProtectedError):
            esters.delete()
        self.assertTrue(ArticleCategory.objects.filter(pk=esters.pk).exists())
        unused.delete()
        self.assertFalse(ArticleCategory.objects.filter(pk=unused.pk).exists())


class LockTests(TransactionTestCase):
    """Saving or deleting ``ArticleCategory`` takes no snapshot lock."""

    def test_article_category_writes_take_no_snapshot_lock(self) -> None:
        ArticleCategory = _category_model()
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            term = ArticleCategory.objects.create(label="Esters")
            term.label = "Changed"
            term.save()
            ArticleCategory.objects.filter(pk=term.pk).update(label="Bulk")
            term.delete()
            ArticleCategory.objects.create(label="More")
            ArticleCategory.objects.filter(label="More").delete()
        hold.assert_not_called()

        with mock.patch("orgsyndb_web.lock.hold") as hold:
            reaction = ReactionType.objects.create(label="Esterification")
            reaction.delete()
        self.assertGreaterEqual(hold.call_count, 2)


class RegistryPageAndFormTests(FormCase):
    """Tests of ``/registry/article-categories/``, its term forms and
    its menu entry (task 1.2)."""

    def test_the_article_categories_page(self) -> None:
        """Scenario: The article categories' page."""
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        make_article(self.cinnamic, "CH-0012", esters)
        make_article(make_substance("Aspirin"), "CH-0010", esters)

        self.client.logout()
        root = page(self.client.get(term_url(VOCABULARY)))
        self.assertEqual(root.find("h1").text(), "Artikelkategorien")
        header, rows = table(root)
        self.assertEqual(
            header, ["Bezeichnung", "Bezeichnung deutsch", "Verwendet"])
        self.assertNotIn("Schlüssel", header)
        self.assertNotIn("Oberbegriff", header)
        self.assertEqual(
            [(r["Bezeichnung"].text(), r["Bezeichnung deutsch"].text(),
              r["Verwendet"].text()) for r in rows],
            [("Esters", "Ester", "2"), ("Acids", "Säuren", "0")])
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
        self.assertEqual(
            [a.get("href") for r in signed_rows
             for a in r["Bezeichnung"].find_all("a")],
            [term_url(VOCABULARY, esters, "edit"),
             term_url(VOCABULARY, acids, "edit")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(term_url(VOCABULARY)))
        self.assertEqual(en_root.find("h1").text(), "Article categories")
        en_header, en_rows = table(en_root)
        self.assertEqual(en_header, ["Label", "German label", "In use"])
        self.assertEqual(
            [r["Label"].text() for r in en_rows], ["Acids", "Esters"])
        self.assertTrue([a for a in en_root.find_all("a")
                         if a.text() == "New term"])

    def test_term_forms_create_and_edit(self) -> None:
        ArticleCategory = _category_model()
        new_url = term_url(VOCABULARY, "new")
        self.client.logout()
        self.assertEqual(self.client.get(new_url).status_code, 302)
        self.assertEqual(
            self.client.post(new_url, {"label": "X"}).status_code, 302)
        self.assertFalse(ArticleCategory.objects.exists())

        self.client.force_login(self.kl)
        new_root = page(self.client.get(new_url))
        form = new_root.find("input", name="label").closest("form")
        controls = {c.get("name") for c in form.find_all(
            ("input", "select", "textarea")) if c.get("name")
            and c.get("name") != "csrfmiddlewaretoken"}
        self.assertEqual(controls, {"label", "label_de"})

        self.refused(self.client.post(new_url, {"label": ""}), "label")
        self.assertFalse(ArticleCategory.objects.exists())

        done = self.client.post(new_url, {"label": "Esters", "label_de": ""})
        self.assertRedirects(done, term_url(VOCABULARY),
                             fetch_redirect_response=False)
        created = ArticleCategory.objects.get(label="Esters")
        self.assertEqual(created.history.get().history_type, "+")
        self.assertEqual(created.history.get().history_user, self.kl)

        self.refused(self.client.post(new_url, {
            "label": " esters ", "label_de": ""}), "label")

        self.assertEqual(
            self.client.get(
                term_url(VOCABULARY, "esters", "edit")).status_code,
            404)
        self.assertEqual(
            self.client.get(term_url(VOCABULARY, 999999, "edit")).status_code,
            404)

        edit_url = term_url(VOCABULARY, created, "edit")
        edit_root = page(self.client.get(edit_url))
        self.assertIsNone(edit_root.find("input", name="key"))
        self.assertIsNone(edit_root.find("select", name="parent"))
        done = self.client.post(edit_url, {
            "label": "Esters", "label_de": "Ester"})
        self.assertRedirects(done, term_url(VOCABULARY),
                             fetch_redirect_response=False)
        created.refresh_from_db()
        self.assertEqual((created.label, created.label_de),
                         ("Esters", "Ester"))
        self.assertEqual(
            created.history.order_by("-history_id").first().history_type, "~")

        other = make_category("Acids", label_de="Säuren")
        self.refused(self.client.post(
            term_url(VOCABULARY, other, "edit"),
            {"label": "Acids", "label_de": "ESTER"}), "label_de")

    def test_term_dialog_save(self) -> None:
        ArticleCategory = _category_model()
        done = self.client.post(
            term_url(VOCABULARY, "new"),
            {"label": "Acids", "label_de": "Säuren"},
            **HTMX)
        self.assertEqual(done.status_code, 204)
        saved = json.loads(done["HX-Trigger"])["lab-saved"]
        created = ArticleCategory.objects.get(label="Acids")
        self.assertEqual(saved["key"], str(created.pk))
        self.assertEqual(saved["label"], "Säuren")
        self.assertEqual(saved["articlecategory"], created.pk)

    def test_stammdaten_menu_entry(self) -> None:
        esters = make_category("Esters", label_de="Ester")
        for language, group_name in (("de", "Stammdaten"),
                                     ("en", "Master data")):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            root = page(self.client.get(term_url(VOCABULARY)))
            groups = dict(ns.shown(root))
            entries = [href for href, _ in groups[group_name]]
            self.assertIn(term_url(VOCABULARY), entries)
            self.assertGreater(entries.index(term_url(VOCABULARY)),
                               entries.index("/registry/reaction-types/"))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        self.assertEqual(
            ns.marks(self.client.get(term_url(VOCABULARY))),
            {term_url(VOCABULARY): "page"})
        for sub in (term_url(VOCABULARY, "new"),
                    term_url(VOCABULARY, esters, "edit")):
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
        esters = make_category("Esters", label_de="Ester")
        unused = make_category("Unused")
        make_article(make_substance("(E)-Cinnamic acid",
                                    name_de="(E)-Zimtsäure"),
                     "CH-0012", esters)
        done = self.client.post(f"{ADMIN_CATEGORIES}{esters.pk}/delete/",
                                {"post": "yes"})
        self.assertEqual(done.status_code, 200)
        text = done.content.decode("utf-8")
        self.assertTrue("CH-0012" in text or "(E)-Cinnamic acid" in text
                        or "(E)-Zimtsäure" in text, text)
        self.assertTrue(ArticleCategory.objects.filter(pk=esters.pk).exists())
        deleted = self.client.post(f"{ADMIN_CATEGORIES}{unused.pk}/delete/",
                                   {"post": "yes"})
        self.assertEqual(deleted.status_code, 302)
        self.assertFalse(ArticleCategory.objects.filter(pk=unused.pk).exists())

    def test_category_admin_lists_searches_and_has_no_key(self) -> None:
        ArticleCategory = _category_model()
        esters = make_category("Fatty esters", label_de="Fettsäureester")
        make_category("Acids", label_de="Säuren")
        for query in ("fatty", "fettsäure"):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{ADMIN_CATEGORIES}?q={query}").content.decode("utf-8")
                self.assertIn("Fatty esters", text)
                self.assertNotIn("Acids", text)
        change = self.client.get(f"{ADMIN_CATEGORIES}{esters.pk}/change/")
        change_root = page(change)
        editable = {e.get("name") for e in change_root.find_all(
            ("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in (
                "submit", "hidden", "button")}
        self.assertIn("label", editable)
        self.assertNotIn("key", editable)
        self.assertNotIn("Key:", change.content.decode("utf-8"))
        self.assertEqual(
            self.client.get(
                f"{ADMIN_CATEGORIES}{esters.pk}/history/").status_code, 200)
        self.assertEqual(
            self.client.post(f"{ADMIN_CATEGORIES}add/", {
                "label": "Salts", "label_de": "Salze",
            }).status_code, 302)
        self.assertTrue(ArticleCategory.objects.filter(label="Salts").exists())

        dup = self.client.post(f"{ADMIN_CATEGORIES}add/", {
            "label": "SALTS", "label_de": "Andere",
        })
        self.assertEqual(dup.status_code, 200)
        self.assertIn("errors", page(dup).find(cls="field-label").classes)
        dup_de = self.client.post(f"{ADMIN_CATEGORIES}add/", {
            "label": "Other", "label_de": "salze",
        })
        self.assertEqual(dup_de.status_code, 200)
        self.assertIn(
            "errors", page(dup_de).find(cls="field-label_de").classes)


class ArticleFormCategoryTests(FormCase):
    """The category choices on article creation and editing."""

    def test_categories_offered_on_new_article_form(self) -> None:
        """Scenario: Categories offered on the new-article form."""
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        root = page(self.client.get(NEW_ARTICLE))
        self.assertIsNone(root.find("datalist", id="categories"))
        select = root.find("select", name="category")
        self.assertIsNotNone(select)
        self.assertIn("searchable-choice",
                      (select.get("data-controller") or "").split())
        self.assertEqual(_select_options(root, "category"),
                         [("", "–"), (str(esters.pk), "Ester"),
                          (str(acids.pk), "Säuren")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(NEW_ARTICLE))
        self.assertEqual(_select_options(en_root, "category"),
                         [("", "–"), (str(acids.pk), "Acids"),
                          (str(esters.pk), "Esters")])

        from inventory.models import Article, Item
        for bad_val in ("no-such-category", "999999"):
            with self.subTest(category=bad_val):
                response = self.client.post(
                    NEW_ARTICLE, {"substance": str(self.cinnamic.pk),
                                  "category": bad_val})
                self.refused(response, "category")
        self.assertFalse(Item.objects.exists())
        self.assertFalse(Article.objects.exists())

    def test_new_item_keeps_its_articles_category(self) -> None:
        acids = make_category("Acids", label_de="Säuren")
        article = make_article(self.cinnamic, "CH-0012", acids)
        done = self.client.post(NEW_ITEM, item_data(size="50"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(fresh(article).category, acids)

    def test_category_chosen_and_cleared_on_edit_form(self) -> None:
        """Scenario: Category chosen and cleared on the edit form."""
        acids = make_category("Acids", label_de="Säuren")
        esters = make_category("Esters", label_de="Ester")
        small = self.item("CH-0012", size="50", unit="umol", category=acids)
        self.item("CH-0012", size="100", unit="umol")
        article_url = f"/inventory/articles/{small.article.substance_id}/"
        url = f"{article_url}edit/"

        root = page(self.client.get(url))
        select = root.find("select", name="category")
        self.assertIsNotNone(select)
        self.assertIn("searchable-choice",
                      (select.get("data-controller") or "").split())
        self.assertEqual(_select_options(root, "category")[0], ("", "–"))
        self.assertEqual(field_value(root, "category"), str(acids.pk))

        for bad_val in ("no-such-category", "999999"):
            bad = self.client.post(url, {"category": bad_val})
            self.refused(bad, "category")
            self.assertEqual(fresh(small).article.category, acids)

        done = self.client.post(url, {"category": str(esters.pk)})
        self.assertRedirects(done, article_url,
                             fetch_redirect_response=False)
        history = fresh(small).article.history.first()
        self.assertEqual(history.history_user, self.kl)
        self.assertEqual(history.category, esters)
        _, rows = table(page(self.client.get(LIST)))
        self.assertEqual([r["Kategorie"].text() for r in rows],
                         ["Ester", "Ester"])

        self.client.post(url, {"category": ""})
        _, rows = table(page(self.client.get(LIST)))
        self.assertEqual([r["Kategorie"].text() for r in rows], ["", ""])
        self.assertIsNone(fresh(small).article.category)
        self.assertEqual(kv(page(self.client.get(
            article_url)))["Kategorie"].text(),
            "–")


class ListAndHistoryCategoryTests(InventoryCase):
    """Tests of list display, filtering, ordering, search and article
    change history with ``ArticleCategory`` (task 2.2)."""

    def test_category_named_by_article_on_german_and_english_pages(
            self) -> None:
        """Scenario: A category named by an article (lists and article
        page)."""
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        item = self.item("CH-0012", category=esters)
        self.item("CH-0010", category=acids)

        _, item_rows = table(page(self.client.get(LIST)))
        self.assertEqual(
            {r["Artikelnr."].text(): r["Kategorie"].text() for r in item_rows},
            {"CH-0012": "Ester", "CH-0010": "Säuren"})
        cinnamic = f"/inventory/articles/{item.article.substance_id}/"
        self.assertEqual(
            kv(page(self.client.get(cinnamic)))["Kategorie"].text(),
            "Ester")

        _, filtered = table(page(self.client.get(
            f"{LIST}?category={esters.pk}")))
        self.assertEqual([r["Artikelnr."].text() for r in filtered],
                         ["CH-0012"])
        _, article_filtered = table(page(self.client.get(
            f"{ARTICLES}?category={esters.pk}")))
        self.assertEqual([r["Artikelnr."].text() for r in article_filtered],
                         ["CH-0012"])

        for bad_val in ("esters", "999999"):
            with self.subTest(category=bad_val):
                _, empty_items = table(page(self.client.get(
                    f"{LIST}?category={bad_val}")))
                self.assertEqual(empty_items, [])
                _, empty_articles = table(page(self.client.get(
                    f"{ARTICLES}?category={bad_val}")))
                self.assertEqual(empty_articles, [])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        _, en_rows = table(page(self.client.get(LIST)))
        self.assertEqual(
            {r["Article no."].text(): r["Category"].text() for r in en_rows},
            {"CH-0012": "Esters", "CH-0010": "Acids"})
        self.assertEqual(
            kv(page(self.client.get(cinnamic)))["Category"].text(),
            "Esters")

    def test_item_list_sort_and_search_by_shown_label(self) -> None:
        """Scenario: By category first; search and offered categories."""
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        charge_10 = make_category("Charge 10")
        charge_2 = make_category("Charge 2")
        make_category("Unused", label_de="Unbenutzt")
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
            (str(charge_2.pk), "Charge 2"), (str(charge_10.pk), "Charge 10"),
            (str(esters.pk), "Ester"), (str(acids.pk), "Säuren")})
        self.assertLess(offered.index((str(esters.pk), "Ester")),
                        offered.index((str(acids.pk), "Säuren")))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(articles(),
                         ["A-1", "A-6", "A-5", "A-2", "A-3", "A-4"])
        self.assertEqual(articles("?sort=category&dir=desc"),
                         ["A-2", "A-3", "A-5", "A-6", "A-1", "A-4"])
        en_offered = _select_options(page(self.client.get(LIST)), "category")
        self.assertLess(en_offered.index((str(acids.pk), "Acids")),
                        en_offered.index((str(esters.pk), "Esters")))

    def test_article_list_sort_and_search_by_shown_label(self) -> None:
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        charge_10 = make_category("Charge 10")
        charge_2 = make_category("Charge 2")
        make_category("Unused", label_de="Unbenutzt")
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
            (str(charge_2.pk), "Charge 2"), (str(charge_10.pk), "Charge 10"),
            (str(esters.pk), "Ester"), (str(acids.pk), "Säuren")})
        self.assertLess(offered.index((str(esters.pk), "Ester")),
                        offered.index((str(acids.pk), "Säuren")))

    def test_category_in_change_history(self) -> None:
        """Scenario: A category in the change history."""
        esters = make_category("Esters", label_de="Ester")
        acids = make_category("Acids", label_de="Säuren")
        article = make_article(
            make_substance("(E)-Cinnamic acid", name_de="(E)-Zimtsäure"),
            "CH-0012", esters, user=self.kl)
        article.category = acids
        article._history_user = self.ae
        article.save()
        esters.label_de = "Ester (alt)"
        esters.save()

        article_url = f"/inventory/articles/{article.substance_id}/"
        first = history_entries(page(self.client.get(article_url)))
        self.assertIn("Kategorie", first[0].changes[0])
        self.assertIn("Ester (alt)", first[0].changes[0])
        self.assertIn("Säuren", first[0].changes[0])
        self.assertLess(first[0].changes[0].index("Ester (alt)"),
                        first[0].changes[0].index("Säuren"))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_first = history_entries(page(self.client.get(article_url)))
        self.assertIn("Esters", en_first[0].changes[0])
        self.assertIn("Acids", en_first[0].changes[0])
        self.assertLess(en_first[0].changes[0].index("Esters"),
                        en_first[0].changes[0].index("Acids"))

        esters.delete()
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        second = history_entries(page(self.client.get(article_url)))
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
                         ["id", "label", "label_de"])
        self.assertEqual(cat_table.history,
                         "inventory_historicalarticlecategory")
        article_cols = {c.name: c for c in tables["inventory_article"].columns}
        cat_fk = article_cols["category_id"]
        self.assertEqual((cat_fk.key, cat_fk.type, cat_fk.nullable,
                          cat_fk.ref, cat_fk.on_delete),
                         ("FK", "bigint", True, "inventory_articlecategory",
                          "PROTECT"))
