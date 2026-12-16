"""Tests of ``manage.py demo_data`` (lab-demo: Demo data command)."""

from decimal import Decimal
import re
from unittest import mock

import pytest
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from . import (BERLIN, frozen, make_category, make_group, make_order,
               make_substance, make_user, page, table)
from .collection_support import (PROCEDURES, SCOPE_ENTRIES, SEQUENCES, STEPS,
                                 author_rows, dump, make_author, make_entry,
                                 make_procedure, make_sequence, make_step)
from .demo_support import (ACCOUNTS, DAY, demo_procedures, lab_records, noon,
                           opening, order_counter, run, seed_once)
from .registry_support import demo_registry
from .widget_support import widget

# Every test runs the command and writes the data set: on demand only.
pytestmark = pytest.mark.demo_data

# IDs the demo collection does not use, for stray records added in tests.
STRAY = "OSDB-0099"
STRAY_SEQUENCE = "SEQ-0099"

EMPTY = {"accounts": 0, "substances": 0, "terms": 0, "articles": 0,
         "orders": 0, "items": 0, "stocks": 0, "movements": 0, "notes": 0,
         "batches": 0, "vessels": 0, "consumption": 0, "parameters": 0}


def demo_marks() -> int:
    from demo.models import DemoMark
    return DemoMark.objects.count()


class FlagOffTests(TestCase):

    def test_flag_off(self) -> None:
        """Scenario: Flag off."""
        for args in ((), ("--replace",)):
            with self.subTest(args=args), frozen(noon(DAY)):
                with self.assertRaises(CommandError) as caught:
                    run(*args, demo=False)
                self.assertIn("ORGSYNDB_DEMO", str(caught.exception))
                self.assertEqual(lab_records(), EMPTY)
                self.assertEqual(demo_marks(), 0)


class RecordsPresentTests(TestCase):

    def test_records_present(self) -> None:
        """Scenario: Records present."""
        make_user("kl", "KL")
        with frozen(noon(DAY)), self.assertRaises(CommandError) as caught:
            run()
        self.assertIn("--replace", str(caught.exception))
        self.assertEqual(lab_records(), {**EMPTY, "accounts": 1})
        self.assertEqual(demo_marks(), 0)

    def test_real_records_are_not_replaced(self) -> None:
        """Scenario: Real records are not replaced."""
        kl = make_user("kl", "KL")
        make_order(kl, substance="CH-0012")
        before = lab_records()
        self.assertEqual((before["accounts"], before["orders"],
                          before["substances"]), (1, 1, 1))
        with frozen(noon(DAY)), self.assertRaises(CommandError):
            run("--replace")
        self.assertEqual(lab_records(), before)
        self.assertEqual(demo_marks(), 0)

    def test_a_substance_alone_is_a_lab_record(self) -> None:
        make_substance("existing")
        before = lab_records()
        self.assertEqual(before["substances"], 1)
        for args in ((), ("--replace",)):
            with self.subTest(args=args), frozen(noon(DAY)), \
                    self.assertRaises(CommandError) as caught:
                run(*args)
            if not args:
                self.assertIn("--replace", str(caught.exception))
            self.assertEqual(lab_records(), before)
        self.assertEqual(demo_marks(), 0)

    def test_a_term_alone_is_a_lab_record(self) -> None:
        make_group("existing")
        before = lab_records()
        self.assertEqual(before["terms"], 1)
        with frozen(noon(DAY)), self.assertRaises(CommandError) as caught:
            run()
        self.assertIn("--replace", str(caught.exception))
        self.assertEqual(lab_records(), before)
        self.assertEqual(demo_marks(), 0)

    def test_an_article_category_alone_is_a_lab_record(self) -> None:
        make_category("Existing").history.all().delete()
        before = lab_records()
        self.assertEqual(before["terms"], 1)
        for args in ((), ("--replace",)):
            with self.subTest(args=args), frozen(noon(DAY)), \
                    self.assertRaises(CommandError) as caught:
                run(*args)
            if not args:
                self.assertIn("--replace", str(caught.exception))
            self.assertEqual(lab_records(), before)
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(lab_records(), before)
        self.assertEqual(demo_marks(), 0)

    def test_surviving_history_counts_as_records(self) -> None:
        from registry.models import Substance
        from tasks.models import Order
        from vocabulary.models import Group
        kl = make_user("kl", "KL")
        make_order(kl, substance="CH-0012").delete()
        kl.delete()
        Substance.objects.all().delete()
        Group.objects.all().delete()
        self.assertEqual(lab_records(), EMPTY)
        histories = Order.history.count()
        self.assertGreater(histories, 0)
        for args in ((), ("--replace",)):
            with self.subTest(args=args), frozen(noon(DAY)), \
                    self.assertRaises(CommandError):
                run(*args)
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(Order.history.count(), histories)
        self.assertEqual(demo_marks(), 0)

    def test_replace_writes_an_empty_database(self) -> None:
        """Requirement: Demo data command (`--replace` on an empty
        database writes the data set, its order counter from zero)."""
        from tasks.models import Counter, Order
        Counter.objects.create(name="order", value=42)
        with frozen(noon(DAY)):
            run("--replace")
        self.assertEqual(lab_records()["accounts"], len(ACCOUNTS))
        self.assertEqual(demo_marks(), 1)
        first = Order.objects.order_by("created_at", "id").first()
        self.assertEqual(first.number, "P-001")

class ReplaceTests(TestCase):

    def test_replace_deletes_every_lab_record(self) -> None:
        """Requirement: Demo data command (`--replace` deletes every lab
        record and writes the data set again): notebooks with their
        entries, batches with and without vessels, shares before their
        items and batches, a flask whose movements name each other, the
        histories and procedures."""
        from decimal import Decimal

        from collection.models import Procedure, Sequence
        from inventory.bookings import close_flasks, create_item, transfer
        from inventory.models import (Article, Batch, BatchStock, Item, Vessel,
                                      VesselMovement)
        from journal.models import Entry, Notebook
        from tasks.models import Order

        from . import make_batch, make_vessel, past
        from .journal_support import entry_of
        from .order_support import make_product_batch
        seed_once(DAY)
        before = lab_records()
        histories = Order.history.count()
        entries = Entry.objects.count()
        self.assertGreater(before["stocks"], 0)
        kl = make_user("kl", "KL9")
        # Notebooks and entries.
        stray_book = Notebook.objects.create(code="ZZ-1", user=kl)
        entry_of("AE-1/990")
        entry_of("ZZ-1/1")
        self.assertEqual(Entry.objects.count(), entries + 2)
        # A batch without vessels and one with a vessel.
        loose = make_batch(kl, "CH-0012", number="STRAY-1")
        stored = make_batch(kl, "CH-0012", number="STRAY-2")
        from . import make_place
        shelf = make_place("Shelf", label_de="Regal")
        vessel = make_vessel(kl, stored, location=shelf)
        # A share of an item in a batch.
        shared = make_batch(kl, "CH-0012", number="STRAY-3")
        item = create_item(
            kl, article=Article.objects.get(pk=shared.substance_id),
            size=Decimal("7"), unit="mg", quantity=2, batch=shared)
        self.assertTrue(BatchStock.objects.filter(batch=shared).exists())
        # A flask with a transfer and a remainder written off.
        order = make_order(kl, "CH-0012", stages=1, started=past(1))
        product = make_product_batch(order, "2", "g", flask=True)
        flask = product.vessels.get()
        transfer(kl, flask, amount=Decimal("1.95"), location=shelf)
        close_flasks(kl, order, "ended", None)
        self.assertEqual(VesselMovement.objects.filter(
            vessel__batch=product).count(), 4)
        # A stray procedure.
        make_procedure(STRAY)
        self.assertEqual(Procedure.objects.count(), PROCEDURES + 1)

        with frozen(noon(DAY)):
            out, _err = run("--replace")

        self.assertTrue(out.strip())
        self.assertEqual(lab_records(), before)
        self.assertEqual(Order.history.count(), histories)
        self.assertEqual(demo_marks(), 1)
        self.assertFalse(Notebook.objects.filter(pk=stray_book.pk).exists())
        self.assertEqual(
            sorted(Notebook.objects.values_list("code", flat=True)),
            ["AE-1", "AE-2", "CE-1", "CE-3"])
        self.assertEqual(Entry.objects.count(), entries)
        self.assertFalse(Entry.objects.filter(number=990).exists())
        for batch in (loose, stored, shared, product):
            with self.subTest(batch=batch.number):
                self.assertFalse(Batch.objects.filter(pk=batch.pk).exists())
                self.assertFalse(
                    Vessel.objects.filter(batch_id=batch.pk).exists())
        self.assertFalse(VesselMovement.objects.filter(
            vessel_id=vessel.pk).exists())
        self.assertFalse(
            BatchStock.objects.filter(batch_id=shared.pk).exists())
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())
        self.assertFalse(Order.objects.filter(pk=order.pk).exists())
        self.assertFalse(Procedure.objects.filter(key=STRAY).exists())
        data = demo_procedures()
        self.assertEqual(
            sorted(Procedure.objects.values_list("key", flat=True)),
            sorted(p["id"] for p in data["procedures"]))
        self.assertEqual(
            sorted(Sequence.objects.values_list("key", flat=True)),
            sorted(s["id"] for s in data["sequences"]))

    def test_replace_a_demo_database(self) -> None:
        """Scenario: Replace a demo database."""
        from django.contrib.auth import get_user_model
        from inventory.models import ArticleCategory
        from registry.models import Substance
        from tasks.models import Order
        from vocabulary.models import Group
        seed_once(DAY)
        kl = make_user("kl", "KL9")
        make_order(kl, substance="CH-0012", note="added after seeding")
        make_substance("stray-substance")
        make_group("Stray group")
        make_category("Obsolete")
        with frozen(noon(DAY)):
            run("--replace")
        self.assertFalse(Substance.objects.filter(
            name="stray-substance").exists())
        self.assertFalse(Group.objects.filter(label="Stray group").exists())
        self.assertFalse(ArticleCategory.objects.filter(
            label="Obsolete").exists())
        self.assertEqual(Substance.objects.count(),
                         len(demo_registry().SUBSTANCES))
        users = get_user_model().objects
        self.assertFalse(users.filter(username="kl").exists())
        self.assertEqual(sorted(users.values_list("username", flat=True)),
                         sorted(ACCOUNTS))
        self.assertFalse(Order.objects.filter(
            note="added after seeding").exists())
        first = Order.objects.order_by("created_at", "id").first()
        self.assertEqual(first.number, "P-001")
        self.assertEqual(demo_marks(), 1)

    def test_replace_twice_runs_on_a_seeded_database(self) -> None:
        seed_once(DAY)
        before = lab_records()
        for _ in range(2):
            with frozen(noon(DAY)):
                run("--replace")
            self.assertEqual(lab_records(), before)

    def test_keys_survive_a_replace(self) -> None:
        """Scenario: Keys that survive a replace."""
        from django.contrib.auth import get_user_model
        users = get_user_model().objects
        expected = dict(zip(ACCOUNTS, range(1, len(ACCOUNTS) + 1)))
        seed_once(DAY)
        self.assertEqual(dict(users.values_list("username", "pk")), expected)
        kl = make_user("kl", "KL9")
        self.assertGreater(kl.pk, 5)
        with frozen(noon(DAY)):
            run("--replace")
        self.assertEqual(dict(users.values_list("username", "pk")), expected)
        tb = make_user("tb", "TB9")
        self.assertGreater(tb.pk, 5)

    def test_procedure_ids_continue_after_replace(self) -> None:
        """Scenario: IDs continue after the highest (after
        demo_data --replace)."""
        from django.contrib.auth import get_user_model
        from collection.models import Procedure
        from vocabulary.models import ReactionType

        seed_once(DAY)
        kl = get_user_model().objects.get(username="klehmann")
        self.client.force_login(kl)
        acylation = ReactionType.objects.get(label="Acylation")
        before = self.client.post("/procedures/new/", {
            "title": "Vor Replace",
            "reaction_type": str(acylation.pk),
        })
        self.assertEqual(before.status_code, 302)
        make_procedure("OSDB-0099")

        with frozen(noon(DAY)):
            run("--replace")

        kl = get_user_model().objects.get(username="klehmann")
        self.client.force_login(kl)
        acylation = ReactionType.objects.get(label="Acylation")
        after = self.client.post("/procedures/new/", {
            "title": "Nach Replace",
            "reaction_type": str(acylation.pk),
        })
        self.assertEqual(after.status_code, 302)
        expected = f"OSDB-{PROCEDURES + 1:04d}"
        self.assertTrue(Procedure.objects.filter(key=expected).exists())
        self.assertFalse(Procedure.objects.filter(key="OSDB-0099").exists())

    def test_locks_counter_table_before_checking_records(self) -> None:
        """Requirement: Demo data command takes an exclusive lock on the
        counter table before checking for records."""
        seed_once(DAY)
        with frozen(noon(DAY)), CaptureQueriesContext(connection) as queries:
            run("--if-empty")
        sqls = [q["sql"] for q in queries]
        self.assertFalse(
            any("pg_advisory_xact_lock" in s.lower() for s in sqls))
        lock_pat = re.compile(
            r'LOCK\s+TABLE\s+"?tasks_counter"?\s+IN\s+EXCLUSIVE\s+MODE',
            re.IGNORECASE)
        lock_idx = next(
            (i for i, s in enumerate(sqls) if lock_pat.search(s)), None)
        self.assertIsNotNone(lock_idx, sqls[:10])
        check_idx = next(
            (i for i, s in enumerate(sqls)
             if "accounts_user" in s
             and s.lstrip().upper().startswith("SELECT")),
            None)
        self.assertIsNotNone(check_idx, sqls[:15])
        self.assertLess(lock_idx, check_idx)


class AtStartTests(TestCase):

    def test_flag_off_changes_nothing(self) -> None:
        """Scenario: At start (flag off)."""
        with frozen(noon(DAY)):
            out, _err = run("--if-empty", demo=False)
        self.assertTrue(out.strip())
        self.assertEqual(lab_records(), EMPTY)
        self.assertEqual(demo_marks(), 0)

    def test_records_present_changes_nothing(self) -> None:
        """Scenario: At start (records present)."""
        make_user("kl", "KL")
        with frozen(noon(DAY)):
            out, _err = run("--if-empty")
        self.assertTrue(out.strip())
        self.assertEqual(lab_records(), {**EMPTY, "accounts": 1})
        self.assertEqual(demo_marks(), 0)

    def test_empty_database_is_seeded(self) -> None:
        """Scenario: At start (empty)."""
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(lab_records()["accounts"], len(ACCOUNTS))
        self.assertEqual(demo_marks(), 1)

    def test_a_demo_database_is_left_alone(self) -> None:
        seed_once(DAY)
        before = lab_records()
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(lab_records(), before)


class OptionsTogetherTests(TestCase):

    def test_options_together(self) -> None:
        """Scenario: Options together."""
        with frozen(noon(DAY)), self.assertRaises(CommandError):
            run("--replace", "--if-empty")
        self.assertEqual(lab_records(), EMPTY)


class FailureTests(TestCase):

    def failing_notes(self) -> mock._patch:
        """A patch that lets the first five delivery notes be booked and
        refuses the sixth."""
        from inventory import bookings
        real = bookings.book_historical_note
        calls = {"count": 0}

        def book_historical_note(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] > 5:
                raise bookings.Refused("refused by the test")
            return real(*args, **kwargs)

        return mock.patch("inventory.bookings.book_historical_note",
                          side_effect=book_historical_note)

    def test_failure_on_an_empty_database(self) -> None:
        """Scenario: Failure changes nothing (empty database)."""
        with frozen(noon(DAY)), self.failing_notes(), \
                self.assertRaises(CommandError):
            run()
        self.assertEqual(lab_records(), EMPTY)
        self.assertEqual(demo_marks(), 0)
        self.assertEqual(order_counter(), 0)

    def test_failure_under_replace(self) -> None:
        """Scenario: Failure changes nothing (replace)."""
        from collection.models import Procedure, Sequence
        from tasks.models import Order
        seed_once(DAY)
        stray_proc = make_procedure(STRAY)
        stray_entry = make_entry(stray_proc, "methyl-salicylate >> aspirin")
        make_author(stray_proc.revisions.get(), "klehmann")
        stray_seq = make_sequence(STRAY_SEQUENCE)
        make_step(stray_seq, stray_entry)
        self.assertTrue(Procedure.objects.filter(key=STRAY).exists())
        self.assertTrue(Sequence.objects.filter(key=STRAY_SEQUENCE).exists())
        before = lab_records()
        collection_before = dump()
        authors_before = author_rows()
        histories = Order.history.count()
        counter = order_counter()
        with frozen(noon(DAY)), self.failing_notes(), \
                self.assertRaises(CommandError):
            run("--replace")
        self.assertTrue(Procedure.objects.filter(key=STRAY).exists())
        self.assertTrue(Sequence.objects.filter(key=STRAY_SEQUENCE).exists())
        self.assertEqual(dump(), collection_before)
        self.assertEqual(author_rows(), authors_before)
        self.assertEqual(lab_records(), before)
        self.assertEqual(Order.history.count(), histories)
        self.assertEqual(order_counter(), counter)
        self.assertEqual(demo_marks(), 1)


class StderrTests(TestCase):

    def test_the_data_set_is_written_without_a_warning(self) -> None:
        _out, err = seed_once(DAY)
        self.assertEqual(err.strip(), "")
        self.assertEqual(lab_records()["accounts"], len(ACCOUNTS))
        self.assertEqual(demo_marks(), 1)


def collection_counts() -> dict[str, int]:
    """The rows of the collection the database holds."""
    from .collection_support import counts
    return counts()


class DataSetProceduresTests(TestCase):
    """The data set writes the demo procedures and sequences from
    ``demo/procedures.json`` (lab-demo: Demo data command)."""

    def test_the_data_sets_procedures(self) -> None:
        """Scenario: The data set's procedures."""
        from collection.models import Procedure, Sequence
        from .collection_support import (authors_of, entries_of, journal_of,
                                         steps_of, substances_of)

        data = demo_procedures()
        with frozen(noon(DAY)):
            out, _err = run()
        self.assertTrue(out.strip())
        self.assertEqual(len(data["procedures"]), PROCEDURES)
        self.assertEqual(
            sum(len(p["entries"]) for p in data["procedures"]),
            SCOPE_ENTRIES)
        self.assertEqual(len(data["sequences"]), SEQUENCES)
        self.assertEqual(
            sum(len(s["steps"]) for s in data["sequences"]), STEPS)
        counts_now = collection_counts()
        self.assertEqual(
            counts_now,
            {**counts_now, "Procedure": PROCEDURES,
             "ProcedureRevision": PROCEDURES, "ScopeEntry": SCOPE_ENTRIES,
             "Sequence": SEQUENCES, "Step": STEPS})
        self.assertFalse(Procedure.objects.filter(withdrawn=True).exists())
        self.assertFalse(Sequence.objects.filter(withdrawn=True).exists())
        sections = ("summary", "procedure", "workup", "characterization",
                    "notes", "hazards", "references")
        for body in data["procedures"]:
            with self.subTest(id=body["id"]):
                row = Procedure.objects.get(key=body["id"])
                self.assertEqual(row.general, body["general"])
                self.assertEqual(row.reaction_type.label,
                                 body["reaction_type"].label)
                self.assertEqual(row.language, "de")
                self.assertEqual(row.state, "draft")
                rev = row.revisions.get()
                self.assertEqual(rev.number, 1)
                self.assertIsNone(rev.checked_by)
                self.assertIsNone(rev.checked_at)
                self.assertEqual(rev.title, body["title"])
                self.assertEqual(rev.scale, body.get("scale", ""))
                if body.get("working_time") is None:
                    self.assertIsNone(rev.working_time)
                else:
                    self.assertEqual(float(rev.working_time),
                                     float(body["working_time"]))
                self.assertEqual(rev.inert_atmosphere,
                                 bool(body.get("inert_atmosphere", False)))
                self.assertTrue(rev.summary.strip(),
                                f"{body['id']} empty summary")
                self.assertTrue(rev.procedure_text.strip(),
                                f"{body['id']} empty procedure")
                for section in sections:
                    self.assertEqual(
                        getattr(rev, "procedure_text" if section == "procedure"
                                else section),
                        body.get("sections", {}).get(section, ""))
                self.assertEqual(
                    authors_of(body["id"]), body.get("authors", []))
                proj = body.get("project")
                self.assertEqual(
                    journal_of(body["id"]),
                    (body.get("notebook"),
                     None if proj is None else proj.label))
                reagent_specs = body.get("reagents", [])
                self.assertTrue(reagent_specs, f"{body['id']} has no reagents")
                reagent_rows = list(rev.reagents.order_by("position"))
                self.assertEqual(len(reagent_rows), len(reagent_specs))
                for reagent, spec in zip(reagent_rows, reagent_specs):
                    self.assertIn("unit", spec)
                    self.assertIn("note", spec)
                    self.assertEqual(reagent.substance.name,
                                     spec["substance"].name)
                    if spec.get("amount") is None:
                        self.assertIsNone(reagent.amount)
                        self.assertEqual(reagent.unit, "")
                    else:
                        self.assertEqual(
                            reagent.amount, Decimal(str(spec["amount"])))
                        self.assertEqual(reagent.unit, spec["unit"])
                    self.assertEqual(reagent.note, spec.get("note", ""))
                entries = entries_of(body["id"])
                self.assertEqual(len(entries), len(body["entries"]))
                for entry_row, entry_spec in zip(entries, body["entries"]):
                    self.assertTrue(entry_row.signature)
                    if "signature" in entry_spec:
                        self.assertEqual(
                            entry_row.signature, entry_spec["signature"])
                    self.assertEqual(
                        [k for k, _y in substances_of(entry_row, "substrate")],
                        [s.name for s in entry_spec["substrates"]])
                    self.assertEqual(
                        substances_of(entry_row, "product"),
                        [(p["substance"].name, p.get("yield_percent"))
                         for p in entry_spec["products"]])
        osdb4 = Procedure.objects.get(key="OSDB-0004").revisions.get()
        self.assertIn(
            "Entionisiertes Wasser (20 mL) zugeben und rühren, bis sich "
            "beide Salze gelöst haben.", " ".join(osdb4.procedure_text.split()))
        self.assertEqual(osdb4.scale, "10 mmol")
        self.assertEqual(float(osdb4.working_time), 6.0)
        self.assertIs(osdb4.inert_atmosphere, True)
        r4 = osdb4.reagents.order_by("position").first()
        self.assertEqual(
            (r4.substance.name, r4.amount, r4.unit, r4.note),
            ("4′-Bromoacetophenone", Decimal("1.99"), "g",
             "im Mörser fein gepulvert"))
        osdb4_page = self.client.get("/procedures/OSDB-0004/")
        self.assertEqual(osdb4_page.status_code, 200)
        _hdr, r_rows = table(widget(page(osdb4_page), "Reagenzien"))
        self.assertEqual(r_rows[0]["mmol"].text(), "10,0")
        self.assertEqual(r_rows[0]["Äquiv."].text(), "1,0")

        osdb1 = Procedure.objects.get(key="OSDB-0001").revisions.get()
        r1 = osdb1.reagents.order_by("position").first()
        self.assertEqual(
            (r1.substance.name, r1.amount, r1.unit, r1.note),
            ("Methyl salicylate", Decimal("7.61"), "g", "6,48 mL"))

        osdb9 = Procedure.objects.get(key="OSDB-0009").revisions.get()
        self.assertIn(
            "Etwas Keton kann wieder auskristallisieren; das schadet nicht.",
            " ".join(osdb9.procedure_text.split()))
        r9 = osdb9.reagents.order_by("position")[3]
        self.assertEqual(
            (r9.substance.name, r9.amount, r9.unit, r9.note),
            ("Ethyl acetate", None, "",
             "2 × 30 mL und etwas zum Umkristallisieren und für DC"))
        for seq in data["sequences"]:
            with self.subTest(id=seq["id"]):
                row = Sequence.objects.get(key=seq["id"])
                self.assertEqual(row.target.name, seq["target"].name)
                self.assertEqual(
                    steps_of(seq["id"]),
                    [(s["procedure"], s["entry"] or 1) for s in seq["steps"]])

    def test_seeded_references_use_markdown_emphasis(self) -> None:
        from collection.models import ProcedureRevision

        seed_once(DAY)
        for key in ("OSDB-0001", "OSDB-0003", "OSDB-0004", "OSDB-0007"):
            with self.subTest(procedure=key):
                revision = ProcedureRevision.objects.get(procedure__key=key)
                self.assertNotRegex(
                    revision.references, r"(?<!\S)/[^/\n]+/(?=[\s,.;:]|$)")
        root = page(self.client.get("/procedures/OSDB-0001/"))
        heading = next(h for h in root.find_all(("h2", "h3"))
                       if h.text() == "Literatur")
        self.assertIn(
            "Vogel's Textbook of Practical Organic Chemistry",
            [title.text() for title in heading.parent.find_all("em")])

    def test_replacing_removes_other_procedures(self) -> None:
        """Scenario: Replacing removes other procedures."""
        from collection.models import Procedure, Sequence
        seed_once(DAY)
        data = demo_procedures()
        make_procedure(STRAY)
        make_sequence(STRAY_SEQUENCE)
        self.assertTrue(Procedure.objects.filter(key=STRAY).exists())
        self.assertTrue(Sequence.objects.filter(key=STRAY_SEQUENCE).exists())
        with frozen(noon(DAY)):
            run("--replace")
        self.assertFalse(Procedure.objects.filter(key=STRAY).exists())
        self.assertFalse(Sequence.objects.filter(key=STRAY_SEQUENCE).exists())
        self.assertEqual(
            set(Procedure.objects.values_list("key", flat=True)),
            {p["id"] for p in data["procedures"]})
        self.assertEqual(
            set(Sequence.objects.values_list("key", flat=True)),
            {s["id"] for s in data["sequences"]})

    def test_a_database_holding_a_procedure_has_lab_records(self) -> None:
        """Requirement: Demo data command (procedures are lab records).

        ``Procedure.reaction_type`` is a non-nullable foreign key to
        ``ReactionType``, and ``demo.seed.holds_records`` also checks
        ``ReactionType`` (in ``TERMS``), so a ``Procedure`` cannot be
        created in PostgreSQL without that single required reaction type
        already triggering the guard.
        """
        from vocabulary.models import ReactionType
        ReactionType.objects.get_or_create(label="Acylation")
        make_procedure(STRAY)
        with frozen(noon(DAY)), self.assertRaises(CommandError) as caught:
            run()
        self.assertIn("--replace", str(caught.exception))
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(lab_records()["accounts"], 0)
        self.assertEqual(lab_records()["terms"], 1)
        self.assertEqual(collection_counts()["Procedure"], 1)
        self.assertEqual(demo_marks(), 0)


class SummaryTests(TestCase):

    def test_success_prints_what_was_written(self) -> None:
        from inventory.models import DeliveryNote, Item
        from registry.models import Substance
        from tasks.models import Order
        out, _err = seed_once(DAY)
        for count in (len(ACCOUNTS), Substance.objects.count(),
                      Item.objects.count(), DeliveryNote.objects.count(),
                      Order.objects.count()):
            with self.subTest(count=count):
                self.assertRegex(out, rf"(?<!\d){count}(?!\d)")
