"""Tests of atomic row-locked writes and queryset deletes for lab records
(lab-registry: Registry; lab-journal: Notebooks and entries;
end-product-inventory: Articles).
"""

from concurrent.futures import ThreadPoolExecutor
import re
from typing import Any
from unittest import mock

from django.core.exceptions import ValidationError
from django.db import connection, connections, transaction
from django.db.models.query import QuerySet
from django.db.models.signals import post_delete, post_save
from django.test import TransactionTestCase
from django.test.utils import CaptureQueriesContext

from . import (make_article, make_category, make_group, make_item,
               make_substance, make_user, page)
from .registry_support import NEW_SUBSTANCE
from .test_registry_forms import substance_data
from .test_row_locks import assert_no_advisory_lock, for_update_tables

_FOR_UPDATE = re.compile(r"\bFOR\s+(?:NO\s+KEY\s+)?UPDATE\b", re.IGNORECASE)


class AtomicWritesTests(TransactionTestCase):
    """Requirement: Every save and delete of accounts, vocabulary terms,
    substances, substance classes, notebooks and articles runs in a
    transaction under the row's lock."""

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL", "Klara", "Lehmann")
        self.staff = make_user(
            "boss", "BO", is_staff=True, is_superuser=True)

    def _capture_atomic(self, model: type, action: Any) -> list[str]:
        seen_atomic: list[bool] = []

        def on_signal(**kwargs: Any) -> None:
            seen_atomic.append(connection.in_atomic_block)

        post_save.connect(on_signal, sender=model, weak=False)
        post_delete.connect(on_signal, sender=model, weak=False)
        try:
            with CaptureQueriesContext(connection) as queries:
                action()
        finally:
            post_save.disconnect(on_signal, sender=model)
            post_delete.disconnect(on_signal, sender=model)
        self.assertTrue(seen_atomic and all(seen_atomic), seen_atomic)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        return sqls

    def _assert_locks_before_write(
            self, sqls: list[str], table: str, op: str) -> None:
        lock_idx = next(
            (i for i, s in enumerate(sqls)
             if _FOR_UPDATE.search(s) and f'"{table}"' in s),
            None,
        )
        self.assertIsNotNone(lock_idx, sqls)
        write_idx = next(
            (i for i, s in enumerate(sqls)
             if s.lstrip().upper().startswith(op) and f'"{table}"' in s),
            None,
        )
        self.assertIsNotNone(write_idx, sqls)
        self.assertLess(lock_idx, write_idx)

    def test_account_manager_keeps_its_name_and_explicit_pk_create(
            self) -> None:
        from accounts.models import AccountManager, User
        from inventory.models import Article

        self.assertIsInstance(User.objects, AccountManager)
        explicit = User(pk=9001, username="explicit", initials="EX")
        self._capture_atomic(User, explicit.save)
        self.assertTrue(User.objects.filter(pk=9001).exists())

        sub = make_substance("WithPK")
        article = Article(substance=sub, article_number="CH-9090")
        self._capture_atomic(Article, article.save)
        self.assertTrue(Article.objects.filter(pk=sub.pk).exists())

    def test_save_and_delete_lock_existing_rows_in_transaction(self) -> None:
        from accounts.models import User
        from inventory.models import Article
        from journal.models import Notebook
        from registry.models import Substance, SubstanceClass
        from vocabulary.models import (ChemicalClass, Group, Project,
                                       ReactionType)

        group = make_group("Reagents")
        chem = ChemicalClass.objects.create(label="Ketones")
        cases: list[tuple[type, Any, Any]] = [
            (User,
             lambda: User.objects.create(username="temp", initials="TM"),
             lambda u: setattr(u, "last_name", "Neu") or u.save()),
            (ChemicalClass,
             lambda: ChemicalClass.objects.create(label="Aldehydes"),
             lambda t: setattr(t, "label", "Aldehydes 2") or t.save()),
            (Group,
             lambda: Group.objects.create(label="Solvents"),
             lambda t: setattr(t, "label", "Solvents 2") or t.save()),
            (Project,
             lambda: Project.objects.create(label="Beta"),
             lambda t: setattr(t, "label", "Beta 2") or t.save()),
            (ReactionType,
             lambda: ReactionType.objects.create(label="Oxidation"),
             lambda t: setattr(t, "label", "Oxidation 2") or t.save()),
            (Substance,
             lambda: Substance.objects.create(name="Benzene", group=group),
             lambda s: setattr(s, "note", "updated") or s.save()),
            (SubstanceClass,
             lambda: SubstanceClass.objects.create(
                 substance=Substance.objects.create(
                     name="Acetone", group=group),
                 chemical_class=chem),
             lambda sc: sc.save()),
            (Notebook,
             lambda: Notebook.objects.create(code="ZZ-1", user=self.kl),
             lambda n: setattr(n, "note", "updated") or n.save()),
            (Article,
             lambda: Article.objects.create(
                 substance=make_substance("Stocked")),
             lambda a: setattr(a, "article_number", "CH-8001") or a.save()),
        ]
        for model, create, mutate in cases:
            with self.subTest(model=model.__name__):
                table = model._meta.db_table
                created: list[Any] = []
                self._capture_atomic(model, lambda: created.append(create()))
                row = created[0]
                save_sqls = self._capture_atomic(model, lambda: mutate(row))
                self._assert_locks_before_write(save_sqls, table, "UPDATE")
                row_pk = row.pk
                del_sqls = self._capture_atomic(model, row.delete)
                self._assert_locks_before_write(del_sqls, table, "DELETE")
                self.assertFalse(model.objects.filter(pk=row_pk).exists())

    def test_delete_of_already_deleted_row_is_a_noop(self) -> None:
        """Deleting an instance whose row is already gone writes no
        history and returns ``(0, {})``."""
        from vocabulary.models import Project

        keeper = Project.objects.create(label="Keeper")
        gone = Project.objects.create(label="Gone")
        gone_pk = gone.pk
        Project.objects.filter(pk=gone_pk).delete()
        history_before = Project.history.filter(id=gone_pk).count()
        self.assertEqual(
            Project.history.filter(id=gone_pk, history_type="-").count(), 1)

        result = gone.delete()

        self.assertEqual(result, (0, {}))
        self.assertEqual(
            Project.history.filter(id=gone_pk).count(), history_before)
        self.assertEqual(
            Project.history.filter(id=gone_pk, history_type="-").count(), 1)
        self.assertTrue(Project.objects.filter(pk=keeper.pk).exists())

    def test_notebook_save_reads_stored_code_under_row_lock(self) -> None:
        from journal.models import Notebook

        book = Notebook.objects.create(code="AE-1", user=self.kl)
        book.note = "Geändert"
        with CaptureQueriesContext(connection) as queries:
            book.save()
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        table = Notebook._meta.db_table
        lock_idx = next(
            (i for i, s in enumerate(sqls)
             if _FOR_UPDATE.search(s) and f'"{table}"' in s),
            None,
        )
        self.assertIsNotNone(lock_idx, sqls)
        code_read_idx = next(
            (i for i, s in enumerate(sqls)
             if f'"{table}"."code"' in s
             and s.lstrip().upper().startswith("SELECT")),
            None,
        )
        self.assertIsNotNone(code_read_idx, sqls)
        self.assertLessEqual(lock_idx, code_read_idx)

        book.code = "AE-9"
        with CaptureQueriesContext(connection) as queries:
            with self.assertRaises(ValidationError):
                book.save()
        self.assertIn(table, for_update_tables([q["sql"] for q in queries]))
        self.assertEqual(Notebook.objects.get(pk=book.pk).code, "AE-1")

    def test_substance_partial_save_reads_stored_row_under_row_lock(
            self) -> None:
        from registry.models import Substance
        from .test_substance_derivation import cinnamic_molfile

        group = make_group("Reagents")
        sub = Substance.objects.create(name="Partial", group=group)
        other = Substance.objects.get(pk=sub.pk)
        other.molfile = cinnamic_molfile()
        other.save()

        sub.note = "Notiz"
        with CaptureQueriesContext(connection) as queries:
            sub.save(update_fields=["note"])
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        table = Substance._meta.db_table
        lock_idx = next(
            (i for i, s in enumerate(sqls)
             if _FOR_UPDATE.search(s) and f'"{table}"' in s),
            None,
        )
        self.assertIsNotNone(lock_idx, sqls)
        stored_read_idx = next(
            (i for i, s in enumerate(sqls)
             if '"molfile"' in s and '"mw_override"' in s
             and s.lstrip().upper().startswith("SELECT")),
            None,
        )
        self.assertIsNotNone(stored_read_idx, sqls)
        self.assertLessEqual(lock_idx, stored_read_idx)

        sub.refresh_from_db()
        self.assertEqual(sub.note, "Notiz")
        self.assertEqual(sub.formula, "C9H8O2")

    def test_substance_and_classes_save_in_one_transaction(self) -> None:
        """Substance and its chemical classes commit together and roll
        back together when saving a class fails."""
        from registry.models import Substance, SubstanceClass
        from vocabulary.models import ChemicalClass

        make_group("Reagents")
        ketones = ChemicalClass.objects.create(label="Ketones")
        self.client.force_login(self.kl)
        data = substance_data(page(self.client.get(NEW_SUBSTANCE)))
        data["chemical_classes"] = [str(ketones.pk)]

        events: list[str] = []

        def saved_substance(**kwargs: Any) -> None:
            events.append("substance")
            transaction.on_commit(lambda: events.append("substance-commit"))

        def saved_class(**kwargs: Any) -> None:
            events.append("class")
            transaction.on_commit(lambda: events.append("class-commit"))

        post_save.connect(saved_substance, sender=Substance, weak=False)
        post_save.connect(saved_class, sender=SubstanceClass, weak=False)
        try:
            done = self.client.post(NEW_SUBSTANCE, data)
        finally:
            post_save.disconnect(saved_substance, sender=Substance)
            post_save.disconnect(saved_class, sender=SubstanceClass)
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            events,
            ["substance", "class", "substance-commit", "class-commit"])

        rollback_data = substance_data(
            page(self.client.get(NEW_SUBSTANCE)), name="Rollback substance")
        rollback_data["chemical_classes"] = [str(ketones.pk)]
        with mock.patch.object(
                SubstanceClass, "save", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                self.client.post(NEW_SUBSTANCE, rollback_data)
        self.assertFalse(
            Substance.objects.filter(name="Rollback substance").exists())


class QuerysetDeleteTests(TransactionTestCase):
    """Requirement: Queryset deletes lock matching rows in ascending ID
    order through the base manager, including outer-join querysets."""

    def setUp(self) -> None:
        self.kl = make_user("kl", "KL", "Klara", "Lehmann")
        self.staff = make_user(
            "boss", "BO", is_staff=True, is_superuser=True)

    def test_article_admin_list_bulk_delete_locks_and_deletes(self) -> None:
        from inventory.models import Article

        first = make_article(make_substance("Bare"), "CH-9101")
        second = make_article(
            make_substance("Categorized"), "CH-9102",
            category=make_category("Solvents"))
        self.client.force_login(self.staff)
        with CaptureQueriesContext(connection) as queries:
            done = self.client.post("/admin/inventory/article/", {
                "action": "delete_selected",
                "_selected_action": [str(second.pk), str(first.pk)],
                "post": "yes",
            })
        self.assertEqual(done.status_code, 302)
        self.assertFalse(
            Article.objects.filter(pk__in=[first.pk, second.pk]).exists())
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        self.assertIn("inventory_article", for_update_tables(sqls))

    def test_article_outer_join_queryset_delete_works_and_locks(self) -> None:
        from inventory.models import Article

        first = make_article(make_substance("First"), "CH-9201")
        second = make_article(
            make_substance("Second"), "CH-9202",
            category=make_category("Acids"))
        with CaptureQueriesContext(connection) as queries:
            Article.objects.select_related(
                "substance", "category",
            ).filter(pk__in=[second.pk, first.pk]).delete()
        self.assertFalse(
            Article.objects.filter(pk__in=[first.pk, second.pk]).exists())
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        lock_sqls = [
            s for s in sqls
            if _FOR_UPDATE.search(s) and '"inventory_article"' in s
        ]
        self.assertEqual(len(lock_sqls), 1, sqls)
        self.assertRegex(
            lock_sqls[0],
            r'ORDER\s+BY\s+"inventory_article"\."substance_id"(?:\s+ASC)?\b')

    def test_article_admin_bulk_delete_refuses_article_with_items(
            self) -> None:
        from inventory.models import Article

        item = make_item(self.kl, "CH-0012")
        self.client.force_login(self.staff)
        self.client.post("/admin/inventory/article/", {
            "action": "delete_selected",
            "_selected_action": [str(item.article.pk)],
            "post": "yes",
        })
        self.assertTrue(Article.objects.filter(pk=item.article.pk).exists())

    def test_project_admin_bulk_delete_locks_and_deletes(self) -> None:
        """Confirmed delete_selected POST removes the project under its
        row lock."""
        from vocabulary.models import Project

        spare = Project.objects.create(label="Spare")
        self.client.force_login(self.staff)
        with CaptureQueriesContext(connection) as queries:
            done = self.client.post("/admin/vocabulary/project/", {
                "action": "delete_selected",
                "_selected_action": [str(spare.pk)],
                "post": "yes",
            })
        self.assertEqual(done.status_code, 302)
        self.assertFalse(Project.objects.filter(pk=spare.pk).exists())
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        self.assertIn("vocabulary_project", for_update_tables(sqls))

    def test_queryset_delete_reapplies_filter_after_locking(self) -> None:
        """A row modified by another connection to stop matching the
        queryset's filter before its lock is granted is not deleted."""
        from inventory.models import Article

        changed = make_article(make_substance("NowNumbered"))
        matching = make_article(make_substance("StillUnnumbered"))
        orig_sfu = QuerySet.select_for_update
        triggered = False

        def change_before_lock(qs_self: QuerySet[Any], *args: Any,
                               **kwargs: Any) -> QuerySet[Any]:
            nonlocal triggered
            if not triggered and qs_self.model is Article:
                triggered = True

                def assign_number() -> None:
                    try:
                        other = Article.objects.get(pk=changed.pk)
                        other.article_number = "CH-9999"
                        other.save()
                    finally:
                        connections.close_all()

                with ThreadPoolExecutor(max_workers=1) as pool:
                    pool.submit(assign_number).result(timeout=10)
            return orig_sfu(qs_self, *args, **kwargs)

        with mock.patch.object(
                QuerySet, "select_for_update", autospec=True,
                side_effect=change_before_lock):
            deleted = Article.objects.filter(
                article_number__isnull=True).delete()

        self.assertTrue(triggered)
        self.assertEqual(deleted, (1, {"inventory.Article": 1}))
        self.assertTrue(Article.objects.filter(pk=changed.pk).exists())
        self.assertEqual(
            Article.objects.get(pk=changed.pk).article_number, "CH-9999")
        self.assertFalse(Article.objects.filter(pk=matching.pk).exists())

    def test_tree_deletes_work_with_outer_joins_and_lock(self) -> None:
        from vocabulary.models import ChemicalClass, Group, Project

        for model in (ChemicalClass, Group, Project):
            with self.subTest(model=model.__name__):
                parent = model.objects.create(label="Parent")
                leaf_a = model.objects.create(label="Leaf A", parent=parent)
                leaf_b = model.objects.create(label="Leaf B", parent=parent)
                with CaptureQueriesContext(connection) as queries:
                    model.objects.filter(children__isnull=True).delete()
                self.assertFalse(
                    model.objects.filter(
                        pk__in=[leaf_a.pk, leaf_b.pk]).exists())
                self.assertTrue(model.objects.filter(pk=parent.pk).exists())
                sqls = [q["sql"] for q in queries]
                assert_no_advisory_lock(self, sqls)
                table = model._meta.db_table
                lock_sqls = [
                    s for s in sqls
                    if _FOR_UPDATE.search(s) and f'"{table}"' in s
                ]
                self.assertEqual(len(lock_sqls), 1, sqls)
                self.assertRegex(
                    lock_sqls[0],
                    rf'ORDER\s+BY\s+"{table}"\."id"(?:\s+ASC)?\b')

    def test_other_mixin_queryset_deletes_lock_in_ascending_id_order(
            self) -> None:
        from accounts.models import User
        from journal.models import Notebook
        from registry.models import Substance, SubstanceClass
        from vocabulary.models import ChemicalClass, ReactionType

        group = make_group("Reagents")
        chem = ChemicalClass.objects.create(label="Esters")
        u1 = make_user("u1", "U1")
        u2 = make_user("u2", "U2")
        r1 = ReactionType.objects.create(label="R1")
        r2 = ReactionType.objects.create(label="R2")
        s1 = Substance.objects.create(name="S1", group=group)
        s2 = Substance.objects.create(name="S2", group=group)
        sc1 = SubstanceClass.objects.create(substance=s1, chemical_class=chem)
        sc2 = SubstanceClass.objects.create(substance=s2, chemical_class=chem)
        n1 = Notebook.objects.create(code="N-1", user=self.kl)
        n2 = Notebook.objects.create(code="N-2", user=self.kl)

        for model, rows in (
                (SubstanceClass, [sc1, sc2]),
                (Substance, [s1, s2]),
                (ReactionType, [r1, r2]),
                (Notebook, [n1, n2]),
                (User, [u1, u2]),
        ):
            with self.subTest(model=model.__name__):
                pks = [row.pk for row in rows]
                with CaptureQueriesContext(connection) as queries:
                    model.objects.filter(pk__in=pks).delete()
                self.assertFalse(model.objects.filter(pk__in=pks).exists())
                sqls = [q["sql"] for q in queries]
                assert_no_advisory_lock(self, sqls)
                table = model._meta.db_table
                lock_sqls = [
                    s for s in sqls
                    if _FOR_UPDATE.search(s) and f'"{table}"' in s
                ]
                self.assertEqual(len(lock_sqls), 1, sqls)
                self.assertRegex(
                    lock_sqls[0],
                    rf'ORDER\s+BY\s+"{table}"\."id"(?:\s+ASC)?\b')
