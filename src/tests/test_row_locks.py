"""Tests of row-lock ordering before validation and at write time
(procedures: Procedure records; task-tracker: Order record;
end-product-inventory: Articles).
"""

import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from decimal import Decimal
from typing import Any, Self
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.messages import constants
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from registry.models import Substance
from vocabulary.models import ReactionType

from . import (forget_messages, make_article, make_category, make_order,
               make_substance, make_vessel, page, sent_messages)
from .collection_support import (CollectionCase, entry_row_fields,
                                 make_author, make_entry,
                                 make_entry_substance, make_procedure,
                                 make_reagent, make_revision, make_sequence,
                                 make_step, option_value, seen_value)
from .inventory_support import InventoryCase
from .order_support import OrderCase, stage_add_url
from .test_order_fixed_choices import posted as fixed_posted

_FOR_UPDATE = re.compile(r"\bFOR\s+(?:NO\s+KEY\s+)?UPDATE\b", re.IGNORECASE)
_OF_TABLE = re.compile(
    r'\bFOR\s+(?:NO\s+KEY\s+)?UPDATE\s+OF\s+"?([A-Za-z0-9_]+)"?',
    re.IGNORECASE,
)
_FROM_TABLE = re.compile(r'\bFROM\s+"?([A-Za-z0-9_]+)"?', re.IGNORECASE)


def for_update_tables(sqls: list[str]) -> list[str]:
    """Return the table name of each ``FOR UPDATE`` statement in SQLS."""
    tables: list[str] = []
    for sql in sqls:
        if not _FOR_UPDATE.search(sql):
            continue
        match = _OF_TABLE.search(sql) or _FROM_TABLE.search(sql)
        if match is not None:
            tables.append(match.group(1))
    return tables


def assert_no_advisory_lock(case: Any, sqls: list[str]) -> None:
    case.assertFalse(
        any("pg_advisory_xact_lock" in sql.lower() for sql in sqls),
        sqls,
    )


class LockedSql(str):
    """A captured SQL string carrying any PKs returned by ``FOR UPDATE``."""

    locked_ids: list[int] | None = None

    def __new__(cls, sql: str, locked_ids: list[int] | None = None) -> Self:
        obj = super().__new__(cls, sql)
        obj.locked_ids = locked_ids
        return obj


@contextmanager
def capture_queries() -> Iterator[list[LockedSql]]:
    """Capture SQL statements along with the PKs locked by ``FOR UPDATE``."""
    records: list[LockedSql] = []
    probing = False

    def wrapper(execute: Any, sql: str, params: Any, many: bool,
                context: dict[str, Any]) -> Any:
        nonlocal probing
        if probing:
            return execute(sql, params, many, context)
        result = execute(sql, params, many, context)
        rendered = context["connection"].ops.last_executed_query(
            context["cursor"], sql, params) or sql
        locked_ids: list[int] | None = None
        if not many and _FOR_UPDATE.search(sql):
            bare = re.sub(
                r"\s+FOR\s+(?:NO\s+KEY\s+)?UPDATE\b.*$",
                "", sql, flags=re.IGNORECASE,
            )
            probing = True
            try:
                with context["connection"].cursor() as cur:
                    cur.execute(bare, params)
                    locked_ids = [row[0] for row in cur.fetchall()]
            finally:
                probing = False
        records.append(LockedSql(rendered, locked_ids))
        return result

    with connection.execute_wrapper(wrapper):
        yield records


def capture_before(fn: Any, method_name: str,
                   action: Callable[[], Any]) -> tuple[Any, list[LockedSql]]:
    """Run ACTION while capturing SQL; return ACTION's result and the
    queries executed before the first call to ``fn.<method_name>``."""
    before: list[LockedSql] = []
    orig = getattr(fn, method_name)

    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not before:
            before.extend(queries)
        return orig(*args, **kwargs)

    with (capture_queries() as queries,
          mock.patch.object(fn, method_name, autospec=True,
                            side_effect=wrapped)):
        result = action()
    return result, before


def _assert_locked_id_order(case: Any, sqls: list[str], table: str,
                            expected_ids: list[int]) -> None:
    """Assert TABLE ``FOR UPDATE`` locks cover exactly EXPECTED_IDS in
    ascending ID order."""
    table_sqls = [
        sql for sql in sqls
        if _FOR_UPDATE.search(sql) and f'"{table}"' in sql
    ]
    case.assertTrue(table_sqls, sqls)
    if len(table_sqls) == 1 and len(expected_ids) > 1:
        case.assertRegex(
            table_sqls[0],
            rf'ORDER\s+BY\s+"{table}"\."id"(?:\s+ASC)?\b',
            table_sqls[0],
        )
    ids: list[int] = []
    for sql in table_sqls:
        locked = getattr(sql, "locked_ids", None)
        if locked is not None:
            ids.extend(locked)
            continue
        match = re.search(rf'"{table}"\."id"\s*=\s*(\d+)', sql)
        if match is not None:
            ids.append(int(match.group(1)))
            continue
        in_match = re.search(
            rf'"{table}"\."id"\s+IN\s*\(([\d,\s]+)\)', sql)
        if in_match is not None:
            ids.extend(int(part) for part in in_match.group(1).split(","))
    case.assertEqual(ids, sorted(expected_ids), table_sqls)


def assert_procedure_id_order(case: Any, sqls: list[str],
                              expected_ids: list[int]) -> None:
    """Assert ``collection_procedure`` ``FOR UPDATE`` locks cover
    exactly EXPECTED_IDS in ascending ID order."""
    _assert_locked_id_order(case, sqls, "collection_procedure", expected_ids)


class ProcedureAndSequenceLockTests(CollectionCase):
    """Scenario: Writes lock in one order (procedure and sequence forms
    and actions)."""

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.tb = get_user_model().objects.get(username="tbauer")
        self.client.force_login(self.kl)

    def test_procedure_forms_lock_procedure_before_validation(self) -> None:
        """Scenario: Writes lock in one order (procedure forms)."""
        from collection.forms import (AuthorsForm, ClassificationForm,
                                      DetailsForm, ReagentsForm, ScopeForm,
                                      SectionForm)
        from django import forms

        proc = make_procedure("OSDB-0031", title="Alt")
        rev = proc.revisions.get()
        make_author(rev, "klehmann", position=1)
        seen = seen_value(page(self.client.get(
            f"/procedures/{proc.key}/revisions/1/sections/summary/")))
        salicylic = Substance.objects.get(name="Salicylic acid")
        ester = ReactionType.objects.get(label="Esterification")

        cases = [
            (SectionForm, "full_clean",
             f"/procedures/{proc.key}/revisions/1/sections/summary/",
             {"text": "Kurz", "seen": seen}),
            (DetailsForm, "full_clean",
             f"/procedures/{proc.key}/revisions/1/details/",
             {"title": "Neu", "scale": "10 mmol", "working_time": "",
              "seen": seen}),
            (AuthorsForm, "full_clean",
             f"/procedures/{proc.key}/revisions/1/authors/",
             {"authors": [str(self.kl.pk)], "seen": seen}),
            (ReagentsForm, "full_clean",
             f"/procedures/{proc.key}/revisions/1/reagents/",
             {"substance_0": str(salicylic.pk), "amount_0": "1",
              "unit_0": "g", "note_0": "", "seen": seen}),
            (ClassificationForm, "full_clean",
             f"/procedures/{proc.key}/classification/",
             {"reaction_type": str(ester.pk)}),
        ]
        for form_cls, method, url, payload in cases:
            with self.subTest(url=url):
                if "seen" in payload:
                    rev.refresh_from_db()
                    payload = {**payload, "seen": rev.edited_at.isoformat()}
                resp, before = capture_before(
                    form_cls, method,
                    lambda u=url, p=payload: self.client.post(u, p))
                self.assertEqual(resp.status_code, 302)
                assert_no_advisory_lock(self, before)
                self.assertEqual(
                    for_update_tables(before), ["collection_procedure"])

        # Scope new and edit
        new_url = f"/procedures/{proc.key}/entries/new/"
        root = page(self.client.get(new_url))
        prod_field, yield_field = entry_row_fields(root)
        asa = Substance.objects.get(name="Acetylsalicylic acid")
        resp, before = capture_before(
            ScopeForm, "full_clean",
            lambda: self.client.post(new_url, {
                "signature": "a >> b",
                "substrates": [str(salicylic.pk)],
                prod_field: str(asa.pk),
                yield_field: "80",
            }))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        self.assertEqual(for_update_tables(before), ["collection_procedure"])

        entry = proc.entries.get()
        edit_url = f"/procedures/{proc.key}/entries/{entry.pk}/"
        resp, before = capture_before(
            ScopeForm, "full_clean",
            lambda: self.client.post(edit_url, {
                "signature": "a >> b2",
                "substrates": [str(salicylic.pk)],
                prod_field: str(asa.pk),
                yield_field: "85",
            }))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        self.assertEqual(for_update_tables(before), ["collection_procedure"])

        # Withdraw entry and withdraw procedure
        for w_url in (f"/procedures/{proc.key}/entries/{entry.pk}/withdraw/",
                      f"/procedures/{proc.key}/withdraw/"):
            with self.subTest(url=w_url):
                resp, before = capture_before(
                    forms.Form, "full_clean",
                    lambda u=w_url: self.client.post(u, {}))
                self.assertEqual(resp.status_code, 302)
                assert_no_advisory_lock(self, before)
                self.assertEqual(
                    for_update_tables(before), ["collection_procedure"])

    def test_check_draft_new_and_restore_lock_procedure(self) -> None:
        """Scenario: Writes lock in one order (`check`, `draft_new`,
        `restore`)."""
        proc = make_procedure("OSDB-0031", title="Alt")
        rev = proc.revisions.get()
        make_author(rev, "klehmann", position=1)

        self.client.force_login(self.tb)
        with CaptureQueriesContext(connection) as queries:
            done = self.client.post(
                f"/procedures/{proc.key}/revisions/1/check/",
                {"seen": rev.edited_at.isoformat()})
        self.assertEqual(done.status_code, 302)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        locks = for_update_tables(sqls)
        self.assertTrue(locks and locks[0] == "collection_procedure", sqls)
        lock_idx = next(
            i for i, s in enumerate(sqls)
            if _FOR_UPDATE.search(s) and '"collection_procedure"' in s)
        rev_idx = next(
            i for i, s in enumerate(sqls)
            if '"collection_procedurerevision"' in s)
        self.assertLess(lock_idx, rev_idx)

        self.client.force_login(self.kl)
        with CaptureQueriesContext(connection) as queries:
            done = self.client.post(f"/procedures/{proc.key}/draft/new/")
        self.assertEqual(done.status_code, 302)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        locks = for_update_tables(sqls)
        self.assertTrue(locks and locks[0] == "collection_procedure", sqls)
        lock_idx = next(
            i for i, s in enumerate(sqls)
            if _FOR_UPDATE.search(s) and '"collection_procedure"' in s)
        rev_idx = next(
            i for i, s in enumerate(sqls)
            if '"collection_procedurerevision"' in s)
        self.assertLess(lock_idx, rev_idx)

        proc.withdrawn = True
        proc.save()
        with CaptureQueriesContext(connection) as queries:
            done = self.client.post(f"/procedures/{proc.key}/restore/", {})
        self.assertEqual(done.status_code, 302)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        locks = for_update_tables(sqls)
        self.assertTrue(locks and locks[0] == "collection_procedure", sqls)

    def test_sequence_forms_and_actions_lock_sequence_first(self) -> None:
        """Scenario: Writes lock in one order (sequence edit, withdraw,
        restore, and sequence steps with ascending procedure IDs)."""
        from collection.forms import SequenceForm, StepsForm
        from django import forms

        # Create higher key first so ID order != key order.
        salicylic = Substance.objects.get(name="Salicylic acid")
        asa = Substance.objects.get(name="Acetylsalicylic acid")
        p_high_key = make_procedure("OSDB-0090", general=False)
        e_high = make_entry(p_high_key, "a >> b", position=1)
        make_entry_substance(e_high, salicylic, "product")
        p_low_key = make_procedure("OSDB-0010", general=False)
        e_low = make_entry(p_low_key, "b >> c", position=1)
        make_entry_substance(e_low, salicylic, "substrate")
        make_entry_substance(e_low, asa, "product")
        p_stored = make_procedure("OSDB-0050", general=False)
        e_stored = make_entry(p_stored, "x >> y", position=1)
        make_entry_substance(e_stored, asa, "product")
        p_unused = make_procedure("OSDB-0070", general=False)
        make_entry(p_unused, "u >> v", position=1)
        seq = make_sequence("SEQ-0001", target=asa)
        make_step(seq, e_stored, position=1)

        resp, before = capture_before(
            SequenceForm, "full_clean",
            lambda: self.client.post(f"/sequences/{seq.key}/edit/", {
                "title": "Neu", "target": str(asa.pk),
            }))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        self.assertEqual(for_update_tables(before), ["collection_sequence"])

        # Sequence steps locks sequence, then stored & posted procedures by ID.
        resp, before = capture_before(
            StepsForm, "__init__",
            lambda: self.client.post(f"/sequences/{seq.key}/steps/", {
                "entry_0": str(e_high.pk),
                "entry_1": str(e_low.pk),
            }))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        tables = for_update_tables(before)
        self.assertEqual(tables[0], "collection_sequence")
        self.assertTrue(
            all(t == "collection_procedure" for t in tables[1:]), tables)
        self.assertGreaterEqual(len(tables), 2)
        assert_procedure_id_order(
            self, before, [p_high_key.pk, p_low_key.pk, p_stored.pk])

        # Out-of-range / invalid entry IDs are skipped safely first.
        resp, before = capture_before(
            StepsForm, "__init__",
            lambda: self.client.post(f"/sequences/{seq.key}/steps/", {
                "entry_0": "99999999999999999999",
                "entry_1": "bogus",
            }))
        self.assertEqual(resp.status_code, 200)
        tables = for_update_tables(before)
        self.assertEqual(tables[0], "collection_sequence")
        assert_procedure_id_order(
            self, before, [p_high_key.pk, p_low_key.pk])

        resp, before = capture_before(
            forms.Form, "full_clean",
            lambda: self.client.post(f"/sequences/{seq.key}/withdraw/", {}))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(for_update_tables(before), ["collection_sequence"])

        with CaptureQueriesContext(connection) as queries:
            resp = self.client.post(f"/sequences/{seq.key}/restore/", {})
        self.assertEqual(resp.status_code, 302)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        locks = for_update_tables(sqls)
        self.assertTrue(locks and locks[0] == "collection_sequence", sqls)


class OrderAndStageLockTests(OrderCase):
    """Scenario: Writes lock in one order (new order posted and fixed,
    order edit changing start step, adding a stage with a scope entry)."""

    def setUp(self) -> None:
        super().setUp()
        # Build a usable sequence whose procedures have key order != ID order.
        self.p_first = make_procedure("OSDB-0090", general=False)
        e1 = make_entry(self.p_first, "a >> b", position=1)
        make_entry_substance(e1, "Methyl salicylate", "substrate", 1)
        make_entry_substance(e1, "Salicylic acid", "product", 1,
                             yield_percent=80)

        self.p_second = make_procedure("OSDB-0010", general=False)
        e2 = make_entry(self.p_second, "b >> c", position=1)
        make_entry_substance(e2, "Salicylic acid", "substrate", 1)
        make_entry_substance(e2, "Acetylsalicylic acid", "product", 1,
                             yield_percent=75)

        self.asa = Substance.objects.get(name="Acetylsalicylic acid")
        self.seq = make_sequence("SEQ-0090", target=self.asa)
        make_step(self.seq, e1, position=1)
        make_step(self.seq, e2, position=2)
        make_vessel(
            self.kl, substance=Substance.objects.get(name="Salicylic acid"),
            amount="1")

    def test_new_order_with_posted_sequence_locks_in_order(self) -> None:
        """Scenario: Writes lock in one order (new order with posted
        sequence)."""
        from tasks.forms import OrderForm

        resp, before = capture_before(
            OrderForm, "full_clean",
            lambda: self.create(
                substance=str(self.asa.pk), route="sequence",
                sequence=self.seq.key, start_step="1"))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        tables = for_update_tables(before)
        self.assertEqual(tables[0], "collection_sequence")
        self.assertTrue(
            all(t == "collection_procedure" for t in tables[1:]), tables)
        self.assertGreaterEqual(len(tables), 2)
        assert_procedure_id_order(
            self, before, [self.p_first.pk, self.p_second.pk])

    def test_new_order_with_fixed_sequence_locks_in_order(self) -> None:
        """Scenario: Writes lock in one order (new order with sequence
        fixed by the query)."""
        from tasks.forms import OrderForm

        resp, before = capture_before(
            OrderForm, "full_clean",
            lambda: self.client.post(
                f"/orders/new/?sequence={self.seq.key}&fixed=1",
                fixed_posted(start_step="2")))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        tables = for_update_tables(before)
        self.assertEqual(tables[0], "collection_sequence")
        self.assertTrue(
            all(t == "collection_procedure" for t in tables[1:]), tables)
        self.assertGreaterEqual(len(tables), 2)
        assert_procedure_id_order(
            self, before, [self.p_first.pk, self.p_second.pk])

    def test_order_edit_changing_start_step_locks_in_order(self) -> None:
        """Scenario: Writes lock in one order (order edit changing start
        step)."""
        from tasks.forms import OrderEditForm

        self.create(
            substance=str(self.asa.pk), route="sequence",
            sequence=self.seq.key, start_step="1")
        order = self.only_order()
        resp, before = capture_before(
            OrderEditForm, "full_clean",
            lambda: self.change(order, start_step="2"))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        tables = for_update_tables(before)
        self.assertEqual(tables[:2], ["tasks_order", "collection_sequence"])
        self.assertTrue(
            all(t == "collection_procedure" for t in tables[2:]), tables)
        self.assertGreaterEqual(len(tables), 3)
        assert_procedure_id_order(
            self, before, [self.p_first.pk, self.p_second.pk])

    def test_stage_add_with_entry_locks_order_then_procedure(self) -> None:
        """Scenario: Writes lock in one order (adding a stage with a scope
        entry)."""
        from tasks.composer import StageComposerForm

        order = make_order(self.kl, "Aspirin")
        entry = self.p_first.entries.get()
        resp, before = capture_before(
            StageComposerForm, "full_clean",
            lambda: self.client.post(stage_add_url(order), {
                "mode": "procedure",
                "procedure": self.p_first.key,
                "entry": str(entry.pk),
            }))
        self.assertEqual(resp.status_code, 302)
        assert_no_advisory_lock(self, before)
        self.assertEqual(
            for_update_tables(before),
            ["tasks_order", "collection_procedure"])

        # Malformed and out-of-range entry IDs are skipped safely.
        stages_before = list(order.stages.order_by("position").values_list(
            "pk", "entry_id", "position"))
        expected_error = str(
            StageComposerForm.base_fields["entry"]
            .error_messages["invalid_choice"])
        for bad in ("abc", "-1", "0", "99999999999999999999"):
            with self.subTest(entry=bad):
                forget_messages(self.client)
                resp, before = capture_before(
                    StageComposerForm, "full_clean",
                    lambda val=bad: self.client.post(stage_add_url(order), {
                        "mode": "procedure",
                        "procedure": self.p_first.key,
                        "entry": val,
                    }))
                self.assertEqual(resp.status_code, 302)
                self.assertEqual(for_update_tables(before), ["tasks_order"])
                (message,) = sent_messages(resp)
                self.assertEqual(message.level, constants.ERROR)
                self.assertEqual(str(message), expected_error)
                self.assertEqual(
                    list(order.stages.order_by("position").values_list(
                        "pk", "entry_id", "position")),
                    stages_before)


class RevisionModelLockTests(CollectionCase):
    """Requirement: Procedure records (`ProcedureRevision` locks procedure;
    `RevisionRow` locks procedure before revision)."""

    def setUp(self) -> None:
        super().setUp()
        self.proc = make_procedure("OSDB-0090")
        self.rev = self.proc.revisions.get()
        self.other = make_procedure("OSDB-0010")
        self.other_rev = self.other.revisions.get()

    def test_procedure_revision_save_and_delete_lock_procedure(self) -> None:
        from collection.models import ProcedureRevision

        _, before = capture_before(
            ProcedureRevision, "clean",
            lambda: setattr(self.rev, "title", "Geändert") or self.rev.save())
        assert_no_advisory_lock(self, before)
        self.assertEqual(for_update_tables(before), ["collection_procedure"])

        with CaptureQueriesContext(connection) as queries:
            self.rev.delete()
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        locks = for_update_tables(sqls)
        self.assertTrue(locks and locks[0] == "collection_procedure", sqls)

    def test_revision_row_locks_procedure_before_revision(self) -> None:
        from collection.models import Reagent, RevisionAuthor

        salicylic = Substance.objects.get(name="Salicylic acid")
        for create, mutate in (
                (lambda: make_author(self.rev, "klehmann", position=1),
                 lambda row: setattr(row, "position", 2) or row.save()),
                (lambda: make_reagent(
                    self.rev, salicylic, position=1,
                    amount=Decimal("1.0"), unit="g"),
                 lambda row: setattr(row, "amount", Decimal("2.0"))
                 or row.save()),
        ):
            with self.subTest(model=create):
                with CaptureQueriesContext(connection) as queries:
                    row = create()
                sqls = [q["sql"] for q in queries]
                assert_no_advisory_lock(self, sqls)
                self.assertEqual(
                    for_update_tables(sqls),
                    ["collection_procedure", "collection_procedurerevision"])

                with CaptureQueriesContext(connection) as queries:
                    mutate(row)
                sqls = [q["sql"] for q in queries]
                assert_no_advisory_lock(self, sqls)
                self.assertEqual(
                    for_update_tables(sqls),
                    ["collection_procedure", "collection_procedurerevision"])

                with CaptureQueriesContext(connection) as queries:
                    row.delete()
                sqls = [q["sql"] for q in queries]
                assert_no_advisory_lock(self, sqls)
                self.assertEqual(
                    for_update_tables(sqls),
                    ["collection_procedure", "collection_procedurerevision"])

    def test_moving_revision_row_locks_procedures_then_revisions_by_id(
            self) -> None:
        """Moving a revision row locks both procedures then both revisions
        in ascending ID order."""
        salicylic = Substance.objects.get(name="Salicylic acid")
        row = make_reagent(
            self.other_rev, salicylic, position=1,
            amount=Decimal("1.0"), unit="g")
        row.revision = self.rev
        with capture_queries() as sqls:
            row.save()
        assert_no_advisory_lock(self, sqls)
        tables = for_update_tables(sqls)
        first_rev = tables.index("collection_procedurerevision")
        self.assertTrue(
            all(t == "collection_procedure" for t in tables[:first_rev]),
            tables)
        self.assertTrue(
            all(t == "collection_procedurerevision"
                for t in tables[first_rev:]),
            tables)
        assert_procedure_id_order(self, sqls, [self.proc.pk, self.other.pk])
        _assert_locked_id_order(
            self, sqls, "collection_procedurerevision",
            [self.other_rev.pk, self.rev.pk])


class ArticleBookingLockTests(InventoryCase):
    """Requirement: Article bookings (`set_category` locks the article)."""

    def test_set_category_locks_article(self) -> None:
        """``set_category`` reads the article ``FOR UPDATE`` on both
        changed and unchanged categories."""
        from inventory.bookings import set_category

        article = make_article(make_substance("CatTest"), "CH-9001")
        acids = make_category("Acids", label_de="Säuren")
        with CaptureQueriesContext(connection) as queries:
            updated = set_category(self.kl, article, acids)
        self.assertEqual(updated.category, acids)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        reads = [
            s for s in sqls
            if s.lstrip().upper().startswith("SELECT")
            and '"inventory_article"' in s
        ]
        self.assertTrue(reads, sqls)
        self.assertRegex(reads[0], _FOR_UPDATE)
        self.assertIn("inventory_article", for_update_tables(sqls))

        history_before = article.history.count()
        with CaptureQueriesContext(connection) as queries:
            unchanged = set_category(self.kl, article, acids)
        self.assertEqual(unchanged.category, acids)
        sqls = [q["sql"] for q in queries]
        assert_no_advisory_lock(self, sqls)
        reads = [
            s for s in sqls
            if s.lstrip().upper().startswith("SELECT")
            and '"inventory_article"' in s
        ]
        self.assertTrue(reads, sqls)
        self.assertRegex(reads[0], _FOR_UPDATE)
        self.assertIn("inventory_article", for_update_tables(sqls))
        self.assertFalse(
            any(s.lstrip().upper().startswith("UPDATE")
                and '"inventory_article"' in s for s in sqls),
            sqls,
        )
        self.assertEqual(article.history.count(), history_before)
