"""Tests of the procedure records, revisions, authors, reagents, IDs,
usable sequences and read-only admin (procedures: Procedure records)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from typing import Any
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connections, transaction
from django.db.models import ProtectedError
from django.test import Client, TransactionTestCase
from django.utils import timezone

from registry.models import Substance
from vocabulary.models import ReactionType

from . import berlin, make_demo_accounts, make_user, page, ticking
from .collection_support import (CollectionCase, accepts, entry_row_fields,
                                 make_author, make_entry, make_entry_substance,
                                 make_procedure, make_reagent, make_revision,
                                 make_sequence, make_step, option_value,
                                 refuses)

ADMIN = "/admin/collection/"


class RevisionModelTests(CollectionCase):
    """Requirement: Procedure records (revisions, draft uniqueness,
    frozen checked revisions, state and shown revision)."""

    def setUp(self) -> None:
        super().setUp()
        self.procedure = make_procedure("OSDB-0002", revision=False)
        self.kl = get_user_model().objects.get(username="klehmann")
        self.as_user = get_user_model().objects.get(username="aschmidt")

    def test_revision_holds_its_fields(self) -> None:
        """Requirement: Procedure records (a revision)."""
        from collection.models import ProcedureRevision
        now = timezone.now()
        rev = ProcedureRevision.objects.create(
            procedure=self.procedure,
            number=1,
            title="Aspirin",
            scale="25 mmol",
            working_time=2.5,
            inert_atmosphere=True,
            summary="Kurz",
            workup="Aufarbeiten",
            characterization="NMR",
            notes="Notiz",
            hazards="Gefahr",
            references="Lit",
            checked_by=self.kl,
            checked_at=now,
        )
        found = ProcedureRevision.objects.get(pk=rev.pk)
        self.assertEqual(found.procedure, self.procedure)
        self.assertEqual(found.number, 1)
        self.assertEqual(found.title, "Aspirin")
        self.assertEqual(found.scale, "25 mmol")
        self.assertEqual(float(found.working_time), 2.5)
        self.assertIs(found.inert_atmosphere, True)
        self.assertEqual(
            (found.summary, found.workup,
             found.characterization, found.notes, found.hazards,
             found.references),
            ("Kurz", "Aufarbeiten", "NMR", "Notiz", "Gefahr", "Lit"))
        self.assertEqual(found.checked_by, self.kl)
        self.assertEqual(found.checked_at, now)
        self.assertIsNotNone(found.edited_at)

    def test_revision_validation_rules(self) -> None:
        """Requirement: Procedure records (revision number >= 1, unique
        within procedure, working_time >= 0 or none, checked_by and
        checked_at both set or both none)."""
        from collection.models import ProcedureRevision
        now = timezone.now()
        refuses(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=0, title="Zero"))
        refuses(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=1, title="Neg", working_time=-1))
        accepts(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=1, title="ZeroHours",
            working_time=0))
        refuses(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=2, title="Dup",
            checked_by=self.kl, checked_at=None))
        refuses(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=2, title="Dup",
            checked_by=None, checked_at=now))
        refuses(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=1, title="SameNumber"))

    def test_one_draft(self) -> None:
        """Scenario: One draft."""
        from collection.models import ProcedureRevision
        make_revision(self.procedure, number=1, title="Erster Entwurf")
        with transaction.atomic(), self.assertRaises(IntegrityError):
            ProcedureRevision.objects.create(
                procedure=self.procedure, number=2, title="Zweiter Entwurf")
        self.assertEqual(self.procedure.revisions.count(), 1)
        self.assertEqual(
            self.procedure.revisions.get().title, "Erster Entwurf")

    def test_draft_must_be_numbered_above_checked_revisions(self) -> None:
        """Requirement: Procedure records (a procedure's draft is
        numbered above every checked revision of the procedure)."""
        from collection.models import ProcedureRevision
        make_revision(
            self.procedure, number=2, title="Checked 2",
            checked_by=self.kl, checked_at=timezone.now())
        refuses(self, lambda: ProcedureRevision(
            procedure=self.procedure, number=1, title="Lower draft"))

    def test_a_checked_revision_is_frozen(self) -> None:
        """Scenario: A checked revision is frozen."""
        from collection.models import ProcedureRevision
        rev = make_revision(
            self.procedure, number=1, title="Fest",
            checked_by=self.kl, checked_at=timezone.now())
        rev.title = "Geändert"
        with self.assertRaises(Exception):
            rev.save()
        self.assertEqual(
            ProcedureRevision.objects.get(pk=rev.pk).title, "Fest")

    def test_a_checked_revision_is_not_deleted(self) -> None:
        """Deleting a stale unchecked instance of a checked revision
        raises and keeps the revision and its rows."""
        from collection.models import (
            ProcedureRevision, Reagent, RevisionAuthor,
        )
        rev = make_revision(self.procedure, number=1, title="Fest")
        author = make_author(rev, "klehmann", position=1)
        reagent = make_reagent(
            rev, "Salicylic acid", position=1, amount=Decimal("1.0"),
            unit="g")
        checked = ProcedureRevision.objects.get(pk=rev.pk)
        checked.checked_by = self.kl
        checked.checked_at = timezone.now()
        checked.save()
        self.assertIsNone(rev.checked_by_id)

        with self.assertRaises(ValidationError):
            rev.delete()
        self.assertTrue(
            ProcedureRevision.objects.filter(pk=rev.pk).exists())
        self.assertTrue(
            RevisionAuthor.objects.filter(pk=author.pk).exists())
        self.assertTrue(Reagent.objects.filter(pk=reagent.pk).exists())

    def test_rows_of_a_checked_revision(self) -> None:
        """Scenario: Rows of a checked revision."""
        from collection.models import Reagent, RevisionAuthor
        rev = make_revision(self.procedure, number=1, title="Fest")
        author = make_author(rev, "klehmann", position=1)
        reagent = make_reagent(
            rev, "Salicylic acid", position=1, amount=Decimal("1.0"),
            unit="g")
        rev.checked_by = self.as_user
        rev.checked_at = timezone.now()
        rev.save()

        reagent.amount = Decimal("2.0")
        with self.assertRaises(Exception):
            reagent.save()
        with self.assertRaises(Exception):
            author.delete()
        with self.assertRaises(Exception):
            make_author(rev, "aschmidt", position=2)
        with self.assertRaises(Exception):
            make_reagent(rev, "Acetic anhydride", position=2,
                         amount=Decimal("3.0"), unit="g")
        with self.assertRaises(Exception):
            reagent.delete()

        self.assertEqual(
            Reagent.objects.get(pk=reagent.pk).amount, Decimal("1.0"))
        self.assertEqual(
            [a.user.username for a in RevisionAuthor.objects.filter(
                revision=rev).order_by("position")],
            ["klehmann"])

    def test_state_and_shown_revision(self) -> None:
        """Scenario: State and shown revision."""
        from collection.models import Procedure
        rev1 = make_revision(self.procedure, number=1, title="Alt")
        self.assertEqual(self.procedure.state, "draft")
        self.assertEqual(self.procedure.shown_revision, rev1)
        self.assertEqual(self.procedure.shown_title, "Alt")

        rev1.checked_by = self.kl
        rev1.checked_at = timezone.now()
        rev1.save()
        rev2 = make_revision(self.procedure, number=2, title="Neu")

        found = Procedure.objects.get(pk=self.procedure.pk)
        self.assertEqual(found.state, "checked")
        self.assertEqual(found.shown_revision, rev1)
        self.assertEqual(found.shown_title, "Alt")

        found.withdrawn = True
        found.save()
        found = Procedure.objects.get(pk=self.procedure.pk)
        self.assertEqual(found.state, "withdrawn")
        self.assertEqual(found.shown_revision, rev1)
        self.assertEqual(found.shown_title, "Alt")

        found.withdrawn = False
        found.save()
        rev2.checked_by = self.as_user
        rev2.checked_at = timezone.now()
        rev2.save()
        found = Procedure.objects.get(pk=self.procedure.pk)
        self.assertEqual(found.shown_revision, rev2)
        self.assertEqual(found.shown_title, "Neu")


class RevisionAuthorModelTests(CollectionCase):
    """Requirement: Procedure records (a revision author: `revision`,
    `user`, `position` from 1, each account once per revision)."""

    def setUp(self) -> None:
        super().setUp()
        self.proc = make_procedure("OSDB-0002")
        self.rev = self.proc.revisions.get()
        self.kl = get_user_model().objects.get(username="klehmann")

    def row(self, **fields: Any) -> Any:
        from collection.models import RevisionAuthor
        values = {"revision": self.rev, "user": self.kl, "position": 1}
        return RevisionAuthor(**{**values, **fields})

    def test_a_row_holds_its_fields(self) -> None:
        from collection.models import RevisionAuthor
        made = make_author(self.rev, "klehmann", 1)
        found = RevisionAuthor.objects.get(pk=made.pk)
        self.assertEqual((found.revision, found.user, found.position),
                         (self.rev, self.kl, 1))

    def test_a_revision_lists_its_authors_in_order(self) -> None:
        make_author(self.rev, "aschmidt", 2)
        make_author(self.rev, "klehmann", 1)
        self.assertEqual(
            [row.user.username
             for row in self.rev.authors.order_by("position")],
            ["klehmann", "aschmidt"])

    def test_revision_and_account_are_required(self) -> None:
        refuses(self, lambda: self.row(revision=None))
        refuses(self, lambda: self.row(user=None))

    def test_one_account_can_author_two_revisions(self) -> None:
        make_author(self.rev, "klehmann", position=1)
        self.rev.checked_by = get_user_model().objects.get(username="tbauer")
        self.rev.checked_at = timezone.now()
        self.rev.save()
        second = make_revision(self.proc, number=2)
        accepts(self, lambda: self.row(revision=second))
        self.assertEqual(
            [revision.authors.get().user for revision in (self.rev, second)],
            [self.kl, self.kl])

    def test_position_and_uniqueness_constraints(self) -> None:
        refuses(self, lambda: self.row(position=0))
        accepts(self, lambda: self.row(position=1))
        refuses(self, lambda: self.row(position=2))
        other_user = get_user_model().objects.get(username="aschmidt")
        refuses(self, lambda: self.row(user=other_user, position=1))
        accepts(self, lambda: self.row(user=other_user, position=2))


class ReagentModelTests(CollectionCase):
    """Requirement: Procedure records (a reagent: `revision`, `position`
    from 1 unique within revision, `substance`, `amount` > 0 or none,
    `unit` set exactly when `amount` is, `note`)."""

    def setUp(self) -> None:
        super().setUp()
        self.rev = make_procedure("OSDB-0002").revisions.get()
        self.acid = Substance.objects.get(name="Salicylic acid")

    def row(self, **fields: Any) -> Any:
        from collection.models import Reagent
        values = {"revision": self.rev, "position": 1, "substance": self.acid,
                  "amount": Decimal("1.5"), "unit": "g", "note": ""}
        return Reagent(**{**values, **fields})

    def test_all_units_and_optional_amount_are_accepted(self) -> None:
        units = ("mg", "g", "kg", "µL", "mL", "L", "mmol", "mol")
        for pos, unit in enumerate(units, 1):
            with self.subTest(unit=unit):
                accepts(self, lambda p=pos, u=unit: self.row(
                    position=p, amount=Decimal("2.5"), unit=u))
        accepts(self, lambda: self.row(
            position=len(units) + 1, amount=None, unit="",
            note="nach Bedarf"))

    def test_invalid_amounts_units_and_positions_are_refused(self) -> None:
        refuses(self, lambda: self.row(position=0))
        refuses(self, lambda: self.row(amount=Decimal("0"), unit="g"))
        refuses(self, lambda: self.row(amount=Decimal("-1"), unit="g"))
        refuses(self, lambda: self.row(amount=Decimal("1"), unit=""))
        refuses(self, lambda: self.row(amount=None, unit="g"))
        refuses(self, lambda: self.row(amount=Decimal("1"), unit="oz"))
        accepts(self, lambda: self.row(position=1))
        refuses(self, lambda: self.row(position=1))


class ScopeEntryRulesTests(CollectionCase):
    """Requirement: Procedure records (specific procedure has at most one
    scope entry; new entry position never reuses withdrawn positions)."""

    def test_specific_procedure_allows_at_most_one_entry(self) -> None:
        proc = make_procedure("OSDB-0002", general=False)
        make_entry(proc, "a >> b", position=1)
        from collection.models import ScopeEntry
        refuses(self, lambda: ScopeEntry(
            procedure=proc, signature="c >> d", position=2))

    def test_new_entry_takes_next_position_past_withdrawn_entries(
            self) -> None:
        kl = get_user_model().objects.get(username="klehmann")
        self.client.force_login(kl)
        proc = make_procedure("OSDB-0009", general=True)
        e1 = make_entry(proc, "a >> b", position=1)
        e2 = make_entry(proc, "c >> d", position=2, withdrawn=True)
        self.assertEqual((e1.position, e2.position), (1, 2))
        url = f"/procedures/{proc.key}/entries/new/"
        resp = self.client.get(url)
        form_root = page(resp) if resp.status_code == 200 else None
        prod_field, yield_field = entry_row_fields(form_root)
        sub_val = str(Substance.objects.get(name="Salicylic acid").pk)
        prod_val = str(Substance.objects.get(name="Acetylsalicylic acid").pk)
        done = self.client.post(url, {
            "signature": "e >> f",
            "substrates": [sub_val],
            prod_field: prod_val,
            yield_field: "75",
        })
        self.assertEqual(done.status_code, 302)
        created = proc.entries.get(signature="e >> f")
        self.assertEqual(created.position, 3)


class UsableSequenceTests(CollectionCase):
    """Scenario: A usable sequence."""

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.client.force_login(self.kl)

        self.p1 = make_procedure("OSDB-0001")
        self.e1 = make_entry(self.p1, "methyl salicylate >> salicylic acid", 1)
        make_entry_substance(self.e1, "Methyl salicylate", "substrate", 1)
        make_entry_substance(self.e1, "Salicylic acid", "product", 1,
                             yield_percent=80)

        self.p2 = make_procedure("OSDB-0002")
        self.e2 = make_entry(
            self.p2, "salicylic acid >> acetylsalicylic acid", 1)
        make_entry_substance(self.e2, "Salicylic acid", "substrate", 1)
        make_entry_substance(self.e2, "Acetylsalicylic acid", "product", 1,
                             yield_percent=75)

        self.seq = make_sequence("SEQ-0001", target="Acetylsalicylic acid")

    def offered_on_new_order(self) -> set[str]:
        select = page(self.client.get("/orders/new/")).find(
            "select", name="sequence")
        return {o.get("value") for o in select.find_all("option")
                if o.get("value")}

    def test_a_usable_sequence(self) -> None:
        """Scenario: A usable sequence."""
        # No steps -> not usable
        self.assertNotIn("SEQ-0001", self.offered_on_new_order())
        self.assertIn("Nicht verwendbar", page(self.client.get(
            "/sequences/SEQ-0001/")).text())

        # Step whose entry does not make target -> not usable
        s1 = make_step(self.seq, self.e1, position=1)
        self.assertNotIn("SEQ-0001", self.offered_on_new_order())
        self.assertIn("Nicht verwendbar", page(self.client.get(
            "/sequences/SEQ-0001/")).text())

        # Complete steps -> usable
        make_step(self.seq, self.e2, position=2)
        self.assertIn("SEQ-0001", self.offered_on_new_order())
        self.assertNotIn("Nicht verwendbar", page(self.client.get(
            "/sequences/SEQ-0001/")).text())

        # Procedure withdrawn -> not usable
        self.p1.withdrawn = True
        self.p1.save()
        self.assertNotIn("SEQ-0001", self.offered_on_new_order())
        self.assertIn("Nicht verwendbar", page(self.client.get(
            "/sequences/SEQ-0001/")).text())

        # Restored, then entry withdrawn -> not usable
        self.p1.withdrawn = False
        self.p1.save()
        self.assertIn("SEQ-0001", self.offered_on_new_order())
        s1.entry.withdrawn = True
        s1.entry.save()
        self.assertNotIn("SEQ-0001", self.offered_on_new_order())


class IdAllocationTests(CollectionCase):
    """Requirement: Procedure records (next free OSDB- or SEQ- number
    under the counter row, withdrawn included)."""

    def setUp(self) -> None:
        super().setUp()
        self.kl = get_user_model().objects.get(username="klehmann")
        self.client.force_login(self.kl)
        self.reaction = ReactionType.objects.get(label="Acylation")

    def _new_proc_post(self, title: str) -> Any:
        resp = self.client.get("/procedures/new/")
        root = page(resp) if resp.status_code == 200 else None
        rt_val = option_value(root, "reaction_type", self.reaction.pk)
        self.assertEqual(rt_val, str(self.reaction.pk))
        return self.client.post("/procedures/new/", {
            "title": title,
            "reaction_type": rt_val,
        })

    def test_procedure_ids_start_at_0001_and_never_reuse(self) -> None:
        from collection.models import Procedure
        done = self._new_proc_post("Erste")
        self.assertEqual(done.status_code, 302)
        self.assertTrue(Procedure.objects.filter(key="OSDB-0001").exists())

        make_procedure("OSDB-0030", withdrawn=True)
        done = self._new_proc_post("Nächste")
        self.assertEqual(done.status_code, 302)
        self.assertTrue(Procedure.objects.filter(key="OSDB-0031").exists())

    def test_sequence_ids_start_at_0001_and_never_reuse(self) -> None:
        from collection.models import Sequence
        asa = str(Substance.objects.get(name="Acetylsalicylic acid").pk)
        done = self.client.post("/sequences/new/", {
            "title": "Erster Weg",
            "target": asa,
        })
        self.assertEqual(done.status_code, 302)
        self.assertTrue(Sequence.objects.filter(key="SEQ-0001").exists())

        make_sequence("SEQ-0006", target="(E)-Cinnamic acid", withdrawn=True)
        done = self.client.post("/sequences/new/", {
            "title": "Nächster Weg",
            "target": asa,
        })
        self.assertEqual(done.status_code, 302)
        self.assertTrue(Sequence.objects.filter(key="SEQ-0007").exists())

    def test_ids_continue_after_the_highest(self) -> None:
        """Scenario: IDs continue after the highest."""
        from collection.models import Procedure, Sequence
        make_procedure("OSDB-0041", withdrawn=True)
        self.assertEqual(self._new_proc_post("Nach 41").status_code, 302)
        self.assertTrue(Procedure.objects.filter(key="OSDB-0042").exists())

        make_procedure("OSDB-0050")
        self.assertEqual(self._new_proc_post("Nach 50").status_code, 302)
        self.assertTrue(Procedure.objects.filter(key="OSDB-0051").exists())

        asa = str(Substance.objects.get(name="Acetylsalicylic acid").pk)
        make_sequence("SEQ-0007", target="(E)-Cinnamic acid", withdrawn=True)
        done = self.client.post("/sequences/new/", {
            "title": "Nach 7",
            "target": asa,
        })
        self.assertEqual(done.status_code, 302)
        self.assertTrue(Sequence.objects.filter(key="SEQ-0008").exists())

    def test_exhaustion_at_9999_raises(self) -> None:
        """Requirement: Procedure records (exhaustion above 9999)."""
        from collection.models import Procedure, Sequence

        make_procedure("OSDB-9999")
        resp = self._new_proc_post("Zu viele")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Es sind keine weiteren IDs verfügbar.",
                      page(resp).text())
        self.assertEqual(Procedure.objects.count(), 1)

        make_sequence("SEQ-9999", target="Acetylsalicylic acid")
        asa = str(Substance.objects.get(name="Acetylsalicylic acid").pk)
        seq_resp = self.client.post("/sequences/new/", {
            "title": "Zu viele Wege",
            "target": asa,
        })
        self.assertEqual(seq_resp.status_code, 200)
        self.assertIn("Es sind keine weiteren IDs verfügbar.",
                      page(seq_resp).text())
        self.assertEqual(Sequence.objects.count(), 1)


class ConcurrentIdAllocationTests(TransactionTestCase):
    """Scenario: Two procedures created at once."""

    def setUp(self) -> None:
        self.kl, *_ = make_demo_accounts()
        self.reaction = ReactionType.objects.create(label="Acylation")
        from . import make_substance
        self.asa = make_substance("Acetylsalicylic acid")

    def _post_pair(
        self, form_cls: type[Any], url: str,
        payloads: tuple[dict[str, str], dict[str, str]],
    ) -> list[int]:
        """Submit two concurrent POSTs synchronized after ``form_cls.clean``
        and return their HTTP status codes."""
        barrier = Barrier(2, timeout=5)
        orig_clean = form_cls.clean

        def wait_clean(form_self: Any) -> dict[str, Any]:
            cleaned = orig_clean(form_self)
            barrier.wait()
            return cleaned

        def create(payload: dict[str, str]) -> int:
            try:
                client = Client()
                client.force_login(self.kl)
                return client.post(url, payload).status_code
            finally:
                connections.close_all()

        with mock.patch.object(
                form_cls, "clean", autospec=True, side_effect=wait_clean):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(create, payloads[0])
                second = pool.submit(create, payloads[1])
                return [first.result(timeout=10), second.result(timeout=10)]

    def test_two_procedures_created_at_once(self) -> None:
        """Scenario: Two procedures created at once."""
        from collection.forms import NewProcedureForm
        from collection.models import Procedure
        from tasks.models import Counter

        make_procedure("OSDB-0005")
        self.assertFalse(Counter.objects.filter(name="procedure").exists())
        statuses = self._post_pair(
            NewProcedureForm, "/procedures/new/",
            ({"title": "Gleichzeitig 1",
              "reaction_type": str(self.reaction.pk)},
             {"title": "Gleichzeitig 2",
              "reaction_type": str(self.reaction.pk)}))
        self.assertEqual(statuses, [302, 302])
        self.assertEqual(
            list(Procedure.objects.order_by("key")
                 .values_list("key", flat=True)),
            ["OSDB-0005", "OSDB-0006", "OSDB-0007"])
        self.assertTrue(Counter.objects.filter(name="procedure").exists())

    def test_two_procedures_created_at_once_with_existing_counter(
            self) -> None:
        """Two concurrent procedure creates serialize on an existing
        counter row and receive consecutive IDs."""
        from collection.forms import NewProcedureForm
        from collection.models import Procedure
        from tasks.models import Counter

        make_procedure("OSDB-0005")
        Counter.objects.create(name="procedure", value=2)
        statuses = self._post_pair(
            NewProcedureForm, "/procedures/new/",
            ({"title": "Vorhanden 1",
              "reaction_type": str(self.reaction.pk)},
             {"title": "Vorhanden 2",
              "reaction_type": str(self.reaction.pk)}))
        self.assertEqual(statuses, [302, 302])
        self.assertEqual(
            list(Procedure.objects.order_by("key")
                 .values_list("key", flat=True)),
            ["OSDB-0005", "OSDB-0006", "OSDB-0007"])

    def test_two_sequences_created_at_once(self) -> None:
        """Requirement: Procedure records (two sequences created at the same
        time never receive the same ID)."""
        from collection.forms import SequenceForm
        from collection.models import Sequence
        from tasks.models import Counter

        make_sequence("SEQ-0003", target=self.asa)
        self.assertFalse(Counter.objects.filter(name="sequence").exists())
        statuses = self._post_pair(
            SequenceForm, "/sequences/new/",
            ({"title": "Weg 1", "target": str(self.asa.pk)},
             {"title": "Weg 2", "target": str(self.asa.pk)}))
        self.assertEqual(statuses, [302, 302])
        self.assertEqual(
            list(Sequence.objects.order_by("key")
                 .values_list("key", flat=True)),
            ["SEQ-0003", "SEQ-0004", "SEQ-0005"])
        self.assertTrue(Counter.objects.filter(name="sequence").exists())

    def test_two_sequences_created_at_once_with_existing_counter(
            self) -> None:
        """Two concurrent sequence creates serialize on an existing
        counter row and receive consecutive IDs."""
        from collection.forms import SequenceForm
        from collection.models import Sequence
        from tasks.models import Counter

        make_sequence("SEQ-0003", target=self.asa)
        Counter.objects.create(name="sequence", value=1)
        statuses = self._post_pair(
            SequenceForm, "/sequences/new/",
            ({"title": "Weg vorhanden 1", "target": str(self.asa.pk)},
             {"title": "Weg vorhanden 2", "target": str(self.asa.pk)}))
        self.assertEqual(statuses, [302, 302])
        self.assertEqual(
            list(Sequence.objects.order_by("key")
                 .values_list("key", flat=True)),
            ["SEQ-0003", "SEQ-0004", "SEQ-0005"])


class RevisionProtectionTests(CollectionCase):
    """Requirement: Procedure records (accounts and substances named by
    revisions, authors or reagents cannot be deleted)."""

    def test_accounts_and_substances_in_use_stay(self) -> None:
        User = get_user_model()
        kl = User.objects.get(username="klehmann")
        aschmidt = User.objects.get(username="aschmidt")
        proc = make_procedure("OSDB-0002")
        rev = proc.revisions.get()
        make_author(rev, "klehmann", position=1)
        make_reagent(rev, "Salicylic acid", position=1,
                     amount=Decimal("1.0"), unit="g")
        rev.checked_by = aschmidt
        rev.checked_at = timezone.now()
        rev.save()

        for record in (kl, aschmidt, Substance.objects.get(
                name="Salicylic acid")):
            with self.subTest(record=str(record)):
                with self.assertRaises(ProtectedError):
                    record.delete()


class RevisionAdminTests(CollectionCase):
    """Scenario: Read-only in the admin (procedures, revisions and
    sequences)."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True,
                               is_superuser=True)
        self.client.force_login(self.staff)
        self.procedure = make_procedure("OSDB-0002")
        self.revision = self.procedure.revisions.get()
        self.sequence = make_sequence("SEQ-0001")

    def test_read_only_in_the_admin(self) -> None:
        """Scenario: Read-only in the admin."""
        for model, record in (
                ("procedure", self.procedure),
                ("procedurerevision", self.revision),
                ("sequence", self.sequence)):
            with self.subTest(model=model):
                self.assertEqual(
                    self.client.get(f"{ADMIN}{model}/").status_code, 200)
                change = self.client.get(
                    f"{ADMIN}{model}/{record.pk}/change/")
                self.assertEqual(change.status_code, 200)
                root = page(change)
                names = {e.get("name") for e in root.find_all(
                    ("input", "select", "textarea"))
                    if e.get("name") and e.get("name") != "csrfmiddlewaretoken"}
                fields = {f.name for f in type(record)._meta.fields}
                self.assertFalse(names & fields, names)
                for name in ("_save", "_continue", "_addanother"):
                    self.assertNotIn(name, names)
                self.assertEqual(
                    self.client.get(f"{ADMIN}{model}/add/").status_code, 403)
                self.assertEqual(
                    self.client.post(f"{ADMIN}{model}/add/", {}).status_code,
                    403)
                self.assertEqual(
                    self.client.post(
                        f"{ADMIN}{model}/{record.pk}/delete/",
                        {"post": "yes"}).status_code, 403)
