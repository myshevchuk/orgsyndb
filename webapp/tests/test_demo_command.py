"""Tests of ``manage.py demo_data`` (lab-demo: Demo data command)."""

from unittest import mock

import pytest
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from . import (BERLIN, frozen, make_category, make_group, make_substance,
               make_task, make_user)
from .collection_support import (PROCEDURES, SCOPE_ENTRIES, SEQUENCES, STEPS,
                                 TOKEN, copy_procedure,
                                 demo_collection, ids_of, import_collection,
                                 issue_ids, issued_keys, issued_to,
                                 make_import, make_token, manifest, post,
                                 request_id)
from .demo_support import (ACCOUNTS, DAY, lab_records, noon, opening, run,
                           seed_once, task_counter)
from .registry_support import demo_registry

# Every test runs the command and writes the data set: on demand only.
pytestmark = pytest.mark.demo_data

# An ID the demo collection does not use, for the procedures and issued IDs
# that the tests add to it.
STRAY = "OSDB-0990"
ISSUED = "OSDB-0995"

EMPTY = {"accounts": 0, "substances": 0, "terms": 0, "articles": 0,
         "tasks": 0, "items": 0, "stocks": 0, "movements": 0, "notes": 0,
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
        make_task(kl, substance="CH-0012")
        before = lab_records()
        self.assertEqual((before["accounts"], before["tasks"],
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
        make_category("existing", "Existing").history.all().delete()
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
        from tasks.models import Task
        from vocabulary.models import Group
        kl = make_user("kl", "KL")
        make_task(kl, substance="CH-0012").delete()
        kl.delete()
        Substance.objects.all().delete()
        Group.objects.all().delete()
        self.assertEqual(lab_records(), EMPTY)
        histories = Task.history.count()
        self.assertGreater(histories, 0)
        for args in ((), ("--replace",)):
            with self.subTest(args=args), frozen(noon(DAY)), \
                    self.assertRaises(CommandError):
                run(*args)
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(Task.history.count(), histories)
        self.assertEqual(demo_marks(), 0)

    def test_replace_writes_an_empty_database(self) -> None:
        """Requirement: Demo data command (`--replace` on an empty
        database writes the data set, its task counter from zero)."""
        from tasks.models import Counter, Task
        Counter.objects.create(name="task", value=42)
        with frozen(noon(DAY)):
            run("--replace")
        self.assertEqual(lab_records()["accounts"], len(ACCOUNTS))
        self.assertEqual(demo_marks(), 1)
        first = Task.objects.order_by("created_at", "id").first()
        self.assertEqual(first.number, "T-001")

class ReplaceTests(TestCase):

    def test_replace_deletes_every_lab_record(self) -> None:
        """Requirement: Demo data command (`--replace` deletes every lab
        record and writes the data set again): notebooks with their
        entries, batches with and without vessels, shares before their
        items and batches, a flask whose movements name each other, the
        histories, an import, accounts with their access tokens and
        issued IDs; the next ID lies above the data set's own.
        Scenario: Replacing after an import."""
        from decimal import Decimal

        from collection.models import Import, Procedure, Sequence
        from inventory.bookings import create_item, transfer, \
            write_off_flasks
        from inventory.models import (Article, Batch, BatchStock, Item, Vessel,
                                      VesselMovement)
        from journal.models import Entry, Notebook
        from registry import snapshot
        from registry.models import Substance
        from tasks.models import Task

        from . import make_batch, make_vessel, past
        from .journal_support import entry_of
        from .task_support import make_product_batch
        seed_once(DAY)
        before = lab_records()
        histories = Task.history.count()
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
        shelf = make_place("shelf", "Shelf", label_de="Regal")
        vessel = make_vessel(kl, stored, location=shelf)
        # A share of an item in a batch.
        shared = make_batch(kl, "CH-0012", number="STRAY-3")
        item = create_item(
            kl, article=Article.objects.get(pk=shared.substance_id),
            size=Decimal("7"), unit="mg", quantity=2, batch=shared)
        self.assertTrue(BatchStock.objects.filter(batch=shared).exists())
        # A flask with a transfer and a remainder written off.
        task = make_task(kl, "CH-0012", steps=1, started=past(1))
        product = make_product_batch(task, "2", "g", flask=True)
        flask = product.vessels.get()
        transfer(kl, flask, amount=Decimal("1.5"), location=shelf)
        write_off_flasks(kl, task)
        self.assertEqual(VesselMovement.objects.filter(
            vessel__batch=product).count(), 4)
        # A later import, issued IDs and access tokens.
        later = import_collection(with_extra_procedure())
        self.assertEqual(snapshot.build()["import"]["id"], later.pk)
        self.assertEqual(Procedure.objects.count(), PROCEDURES + 1)
        issue_ids(ISSUED)
        done = request_id(self.client, "procedure",
                          make_token("klehmann"))
        self.assertEqual(done.status_code, 201, done.content)
        make_token("tbauer", "Server")
        self.assertEqual(tokens(), 2)
        self.assertEqual(len(issued_keys()), len(demo_ids()) + 1 + 1 + 1)

        with frozen(noon(DAY)):
            out, _err = run("--replace")

        self.assertTrue(out.strip())
        self.assertEqual(lab_records(), before)
        self.assertEqual(Task.history.count(), histories)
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
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())
        (own,) = Import.objects.all()
        self.assertEqual(own.release, "demo")
        self.assertNotEqual(own.pk, later.pk)
        self.assertEqual(snapshot.build()["import"]["id"], own.pk)
        self.assertEqual(
            sorted(Procedure.objects.values_list("key", flat=True)),
            sorted(p["id"] for p in demo_collection()["procedures"]))
        self.assertEqual(
            sorted(Sequence.objects.values_list("key", flat=True)),
            sorted(s["id"] for s in demo_collection()["sequences"]))
        self.assertEqual(issued_keys(), demo_ids())
        self.assertEqual(
            sorted(key for key in issued_keys() if issued_to(key)), [])
        self.assertEqual(tokens(), 0)
        done = request_id(self.client, "procedure",
                          make_token("klehmann"))
        last = max(int(key.removeprefix("OSDB-")) for key in demo_ids()
                   if key.startswith("OSDB-"))
        self.assertEqual(done.json(), {"id": f"OSDB-{last + 1:04d}"})

    def test_replace_a_demo_database(self) -> None:
        """Scenario: Replace a demo database."""
        from django.contrib.auth import get_user_model
        from inventory.models import ArticleCategory
        from registry.models import Substance
        from tasks.models import Task
        from vocabulary.models import Group
        seed_once(DAY)
        kl = make_user("kl", "KL9")
        make_task(kl, substance="CH-0012", note="added after seeding")
        make_substance("stray-substance")
        make_group("stray-group")
        make_category("obsolete", "Obsolete")
        with frozen(noon(DAY)):
            run("--replace")
        self.assertFalse(Substance.objects.filter(
            key="stray-substance").exists())
        self.assertFalse(Group.objects.filter(key="stray-group").exists())
        self.assertFalse(ArticleCategory.objects.filter(
            key="obsolete").exists())
        self.assertEqual(Substance.objects.count(),
                         len(demo_registry()["substances"]))
        users = get_user_model().objects
        self.assertFalse(users.filter(username="kl").exists())
        self.assertEqual(sorted(users.values_list("username", flat=True)),
                         sorted(ACCOUNTS))
        self.assertFalse(Task.objects.filter(
            note="added after seeding").exists())
        first = Task.objects.order_by("created_at", "id").first()
        self.assertEqual(first.number, "T-001")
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
        self.assertEqual(task_counter(), 0)

    def test_failure_under_replace(self) -> None:
        """Scenario: Failure changes nothing (replace)."""
        from tasks.models import Task
        seed_once(DAY)
        before = lab_records()
        histories = Task.history.count()
        counter = task_counter()
        with frozen(noon(DAY)), self.failing_notes(), \
                self.assertRaises(CommandError):
            run("--replace")
        self.assertEqual(lab_records(), before)
        self.assertEqual(Task.history.count(), histories)
        self.assertEqual(task_counter(), counter)
        self.assertEqual(demo_marks(), 1)


class StderrTests(TestCase):

    def test_the_data_set_is_written_without_a_warning(self) -> None:
        _out, err = seed_once(DAY)
        self.assertEqual(err.strip(), "")
        self.assertEqual(lab_records()["accounts"], len(ACCOUNTS))
        self.assertEqual(demo_marks(), 1)


def imported_rows() -> dict[str, int]:
    """The rows of the collection import the database holds."""
    from .collection_support import counts
    return counts()


def with_extra_procedure() -> dict:
    """The demo collection with one more procedure, which the demo
    manifest lacks."""
    data = demo_collection()
    data["procedures"].append(
        copy_procedure(data, "OSDB-0008", STRAY))
    return data


class DataSetImportTests(TestCase):
    """The data set records an accepted import of the demo collection
    (lab-demo: Demo data command)."""

    def test_the_data_sets_import(self) -> None:
        """Scenario: The data set's import."""
        from collection.models import Import, Procedure, Sequence
        with frozen(noon(DAY)):
            out, _err = run()
        self.assertTrue(out.strip())
        (own,) = Import.objects.all()
        self.assertEqual((own.outcome, own.release, own.trigger),
                         ("accepted", "demo", "catch-up"))
        procedures = set(Procedure.objects.values_list("key", flat=True))
        sequences = set(Sequence.objects.values_list("key", flat=True))
        self.assertLessEqual(
            {f"OSDB-{number:04d}" for number in range(1, 10)}, procedures)
        self.assertLessEqual({"SEQ-0001", "SEQ-0002"}, sequences)
        self.assertEqual(
            procedures,
            {p["id"] for p in demo_collection()["procedures"]})
        self.assertEqual(
            sequences, {s["id"] for s in demo_collection()["sequences"]})
        self.assertFalse(Procedure.objects.filter(withdrawn=True).exists())
        self.assertFalse(Sequence.objects.filter(withdrawn=True).exists())

    def test_the_import_is_the_manifest_applied(self) -> None:
        """Requirement: Demo data command (the import is recorded as the
        manifest view applies one: with the commit of forty zeros, no
        base, the current snapshot's digest, and the language of the
        demo texts)."""
        from collection.models import Import
        from registry import snapshot
        seed_once(DAY)
        (own,) = Import.objects.all()
        self.assertEqual(own.commit, "0" * 40)
        self.assertIsNone(own.base)
        self.assertEqual(own.snapshot, snapshot.build()["digest"])
        self.assertEqual(own.language, "de")
        self.assertEqual(snapshot.build()["import"]["id"], own.pk)
        self.assertEqual(
            {name: imported_rows()[name]
             for name in ("Procedure", "ScopeEntry", "Sequence", "Step")},
            {"Procedure": PROCEDURES, "ScopeEntry": SCOPE_ENTRIES,
             "Sequence": SEQUENCES, "Step": STEPS})

    def test_the_data_sets_import_has_no_pusher(self) -> None:
        """Scenario: The pusher (the demo data command's import has
        none)."""
        from collection.models import Import
        seed_once(DAY)
        (own,) = Import.objects.all()
        self.assertTrue(hasattr(own, "pushed_by"),
                        "the import has no pushed_by")
        self.assertIsNone(own.pushed_by)

    def test_the_rows_are_the_manifests(self) -> None:
        """Requirement: Demo data command (the rows `webapp/demo/
        manifest.json` describes, general procedures marked)."""
        from collection.models import Procedure
        seed_once(DAY)
        for body in demo_collection()["procedures"]:
            with self.subTest(id=body["id"]):
                row = Procedure.objects.get(key=body["id"])
                self.assertEqual(row.general, body["general"])
                self.assertEqual(row.title, body["title"])
                self.assertEqual(row.status, body["status"])
                self.assertEqual(row.entries.count(), len(body["entries"]))

    def test_the_import_is_recorded_on_the_opening_day(self) -> None:
        """Requirement: Demo data command (on `O`, after the
        registry)."""
        from collection.models import Import
        from registry.models import Substance
        seed_once(DAY)
        (own,) = Import.objects.all()
        self.assertEqual(own.received_at.astimezone(BERLIN).date(),
                         opening(DAY))
        created = Substance.history.filter(history_type="+").order_by(
            "history_date").first().history_date
        self.assertGreaterEqual(own.received_at, created)

@override_settings(ORGSYNDB_BUILDER_TOKEN=TOKEN)
class ImportedRowsTests(TestCase):
    """The collection's imports are lab records (lab-demo: Demo data
    command)."""

    def test_the_collection_is_built_after_the_data_sets_import(
            self) -> None:
        """Requirement: Demo data command (the builder's next cycle
        builds with the data set's import as its base)."""
        from collection.models import Import
        seed_once(DAY)
        (own,) = Import.objects.all()
        stale = post(self.client, manifest())
        self.assertEqual(stale.status_code, 409, stale.content)
        done = post(self.client, manifest(base=own.pk))
        self.assertEqual(done.json()["outcome"], "accepted", done.content)
        self.assertEqual(Import.objects.get(pk=done.json()["import"]).base,
                         own)

    def test_a_database_holding_an_import_has_lab_records(self) -> None:
        """Requirement: Demo data command (the imports are lab
        records)."""
        make_import()
        with frozen(noon(DAY)), self.assertRaises(CommandError) as caught:
            run()
        self.assertIn("--replace", str(caught.exception))
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(lab_records(), EMPTY)
        self.assertEqual(imported_rows()["Import"], 1)
        self.assertEqual(demo_marks(), 0)

    def test_a_failed_replacement_keeps_the_imported_rows(self) -> None:
        """Scenario: Failure changes nothing (replace, with an
        import)."""
        from inventory import bookings
        from registry import snapshot
        seed_once(DAY)
        import_collection(with_extra_procedure())
        before = imported_rows()
        latest = snapshot.build()["import"]
        real = bookings.book_historical_note
        calls = {"count": 0}

        def book_historical_note(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] > 5:
                raise bookings.Refused("refused by the test")
            return real(*args, **kwargs)

        with frozen(noon(DAY)), mock.patch(
                "inventory.bookings.book_historical_note",
                side_effect=book_historical_note), \
                self.assertRaises(CommandError):
            run("--replace")
        self.assertEqual(imported_rows(), before)
        self.assertEqual(snapshot.build()["import"], latest)


def demo_ids() -> list[str]:
    """The IDs of the demo collection, in order."""
    return sorted(ids_of(demo_collection()))


def tokens() -> int:
    from accounts.models import AccessToken
    return AccessToken.objects.count()


@override_settings(ORGSYNDB_BUILDER_TOKEN=TOKEN)
class IssuedIdTests(TestCase):
    """The issued IDs and access tokens are lab records (lab-demo: Demo
    data command)."""

    def test_the_data_set_adopts_its_ids(self) -> None:
        """Scenario: The data set's import (its IDs are adopted, to no
        account)."""
        seed_once(DAY)
        self.assertEqual(issued_keys(), demo_ids())
        self.assertEqual(
            sorted(key for key in issued_keys() if issued_to(key)), [])

    def test_issued_ids_alone_are_lab_records(self) -> None:
        """Requirement: Demo data command (issued IDs are lab
        records)."""
        issue_ids(ISSUED)
        with frozen(noon(DAY)), self.assertRaises(CommandError) as caught:
            run()
        self.assertIn("--replace", str(caught.exception))
        with frozen(noon(DAY)), self.assertRaises(CommandError):
            run("--replace")
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(issued_keys(), [ISSUED])
        self.assertEqual(lab_records(), EMPTY)
        self.assertEqual(demo_marks(), 0)

    def test_a_failed_replacement_keeps_them(self) -> None:
        """Scenario: Failure changes nothing (replace, with issued IDs
        and tokens)."""
        from inventory import bookings
        seed_once(DAY)
        issue_ids(ISSUED)
        make_token("klehmann")
        before = (issued_keys(), tokens())
        real = bookings.book_historical_note
        calls = {"count": 0}

        def book_historical_note(*args, **kwargs):
            calls["count"] += 1
            if calls["count"] > 5:
                raise bookings.Refused("refused by the test")
            return real(*args, **kwargs)

        with frozen(noon(DAY)), mock.patch(
                "inventory.bookings.book_historical_note",
                side_effect=book_historical_note), \
                self.assertRaises(CommandError):
            run("--replace")
        self.assertEqual((issued_keys(), tokens()), before)


class SummaryTests(TestCase):

    def test_success_prints_what_was_written(self) -> None:
        from inventory.models import DeliveryNote, Item
        from registry.models import Substance
        from tasks.models import Task
        out, _err = seed_once(DAY)
        for count in (len(ACCOUNTS), Substance.objects.count(),
                      Item.objects.count(), DeliveryNote.objects.count(),
                      Task.objects.count()):
            with self.subTest(count=count):
                self.assertRegex(out, rf"(?<!\d){count}(?!\d)")
