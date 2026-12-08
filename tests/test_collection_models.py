"""Tests of the procedure records (procedures: Procedure records)."""

from typing import Any

from django.apps import apps
from django.db.models import ProtectedError
from django.test import TestCase, override_settings

from registry.models import Substance
from vocabulary.models import Project, ReactionType

from . import make_user, page
from .collection_support import (CollectionCase, accepts, counts, make_entry,
                                 make_entry_substance, make_procedure,
                                 make_sequence, make_step, refuses)
from .demo_support import SeededCase
from .journal_support import entry_of

ADMIN = "/admin/collection/"


class AppTests(TestCase):

    def test_the_app_is_installed(self) -> None:
        """Requirement: Procedure records (the package `collection`)."""
        self.assertIn("collection",
                      [config.label for config in apps.get_app_configs()])
        names = {model.__name__ for model in
                 apps.get_app_config("collection").get_models()
                 if not model.__name__.startswith("Historical")}
        self.assertEqual(
            {"Procedure", "ProcedureRevision", "RevisionAuthor", "Reagent",
             "ScopeEntry", "EntrySubstance", "Sequence", "Step"}, names)


class ProcedureModelTests(CollectionCase):

    def test_a_procedure_holds_its_fields(self) -> None:
        """Requirement: Procedure records (a procedure)."""
        from collection.models import Procedure
        procedure = make_procedure("OSDB-0002", title="Aspirin")
        found = Procedure.objects.get(pk=procedure.pk)
        self.assertEqual(
            (found.key, found.language, found.reaction_type.label),
            ("OSDB-0002", "de", "Acylation"))
        self.assertIs(found.withdrawn, False)
        for gone in ("title", "title_de", "status", "source", "last_import"):
            self.assertFalse(hasattr(found, gone), gone)

    def test_a_procedure_keeps_whether_it_is_general(self) -> None:
        """Requirement: Procedure records (`general`, whether it is a
        general procedure)."""
        from collection.models import Procedure
        for key, general in (("OSDB-0002", False), ("OSDB-0009", True)):
            with self.subTest(general=general):
                made = make_procedure(key, general=general)
                made.full_clean()
                self.assertIs(Procedure.objects.get(pk=made.pk).general,
                              general)

    def test_a_key_is_taken_once(self) -> None:
        """Requirement: Procedure records (`key`, unique)."""
        make_procedure("OSDB-0002")
        refuses(self, lambda: _unsaved_procedure("OSDB-0002"))
        accepts(self, lambda: _unsaved_procedure("OSDB-0003"))

    def test_the_journal_entry_and_the_project_are_optional(self) -> None:
        """Requirement: Procedure records (`journal_entry`, or none;
        `project`, or none)."""
        from collection.models import Procedure
        made = make_procedure("OSDB-0002")
        made.full_clean()
        found = Procedure.objects.get(pk=made.pk)
        self.assertIsNone(found.journal_entry)
        self.assertIsNone(found.project)

    def test_a_procedure_names_a_journal_entry(self) -> None:
        """Requirement: Procedure records (`journal_entry`, the journal
        entry it was written from)."""
        from collection.models import Procedure
        entry = entry_of("AE-1/2")
        made = make_procedure("OSDB-0002", journal_entry=entry)
        made.full_clean()
        self.assertEqual(Procedure.objects.get(pk=made.pk).journal_entry,
                         entry)
        self.assertEqual(list(entry.procedures.all()), [made])

    def test_a_procedure_names_a_project(self) -> None:
        """Requirement: Procedure records (`project`, a term of the
        registry's projects)."""
        from collection.models import Procedure
        project = Project.objects.get(label="First-year practical")
        made = make_procedure("OSDB-0002", project=project)
        made.full_clean()
        self.assertEqual(Procedure.objects.get(pk=made.pk).project,
                         project)
        self.assertEqual(
            Procedure.objects.filter(project=project).count(), 1)

    def test_no_two_procedures_name_one_entry(self) -> None:
        """Requirement: Procedure records (no two procedures that are not
        withdrawn naming one entry)."""
        entry = entry_of("AE-1/2")
        make_procedure("OSDB-0002", journal_entry=entry)
        refuses(self, lambda: _unsaved_procedure(
            "OSDB-0003", journal_entry=entry))
        accepts(self, lambda: _unsaved_procedure(
            "OSDB-0003", journal_entry=entry_of("AE-1/3")))

    def test_a_withdrawn_procedure_shares_its_entry(self) -> None:
        """Requirement: Procedure records (a withdrawn procedure may name
        an entry another procedure names)."""
        entry = entry_of("AE-1/2")
        make_procedure("OSDB-0002", journal_entry=entry, withdrawn=True)
        accepts(self, lambda: _unsaved_procedure(
            "OSDB-0003", journal_entry=entry))
        accepts(self, lambda: _unsaved_procedure(
            "OSDB-0004", journal_entry=entry, withdrawn=True))

    def test_a_withdrawn_procedure_cannot_return_to_a_taken_entry(
            self) -> None:
        """Requirement: Procedure records (no two procedures that are not
        withdrawn naming one entry)."""
        from collection.models import Procedure
        entry = entry_of("AE-1/2")
        gone = make_procedure("OSDB-0002", journal_entry=entry,
                              withdrawn=True)
        make_procedure("OSDB-0003", journal_entry=entry)
        gone = Procedure.objects.get(pk=gone.pk)
        gone.withdrawn = False
        refuses(self, lambda: gone)

    def test_procedures_that_name_no_entry_are_many(self) -> None:
        """Requirement: Procedure records (no entry is no clash)."""
        make_procedure("OSDB-0002", journal_entry=None)
        accepts(self, lambda: _unsaved_procedure(
            "OSDB-0003", journal_entry=None))
        accepts(self, lambda: _unsaved_procedure(
            "OSDB-0004", journal_entry=None))


def _unsaved_procedure(key: str, **fields: Any) -> Any:
    from collection.models import Procedure
    values = {"key": key,
              "reaction_type": ReactionType.objects.get(label="Acylation"),
              "general": False}
    return Procedure(**{**values, **fields})


class EntryModelTests(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.procedure = make_procedure("OSDB-0009")

    def test_an_entry_holds_its_fields(self) -> None:
        """Requirement: Procedure records (a scope entry)."""
        from collection.models import ScopeEntry
        entry = make_entry(self.procedure, "a >> b", 2)
        found = ScopeEntry.objects.get(pk=entry.pk)
        self.assertEqual((found.procedure, found.signature, found.position),
                         (self.procedure, "a >> b", 2))
        self.assertIs(found.withdrawn, False)

    def test_a_signature_is_unique_within_its_procedure(self) -> None:
        """Requirement: Procedure records (`signature`, unique within
        the procedure)."""
        from collection.models import ScopeEntry
        make_entry(self.procedure, "a >> b", 1)
        refuses(self, lambda: ScopeEntry(procedure=self.procedure,
                                         signature="a >> b", position=2))
        other = make_procedure("OSDB-0002")
        accepts(self, lambda: ScopeEntry(procedure=other,
                                         signature="a >> b", position=1))

    def test_a_withdrawn_entry_keeps_its_signature(self) -> None:
        """Requirement: Procedure records (`signature`, unique within
        the procedure, withdrawn entries included)."""
        from collection.models import ScopeEntry
        make_entry(self.procedure, "a >> b", 1, withdrawn=True)
        refuses(self, lambda: ScopeEntry(procedure=self.procedure,
                                         signature="a >> b", position=2))

    def test_a_position_counts_from_1(self) -> None:
        """Requirement: Procedure records (`position`, from 1)."""
        from collection.models import ScopeEntry
        refuses(self, lambda: ScopeEntry(procedure=self.procedure,
                                         signature="a >> b", position=0))
        accepts(self, lambda: ScopeEntry(procedure=self.procedure,
                                         signature="a >> b", position=1))


class EntrySubstanceModelTests(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.entry = make_entry(make_procedure("OSDB-0002"), "a >> b")
        self.acid = Substance.objects.get(name="Salicylic acid")

    def row(self, **fields: Any) -> Any:
        from collection.models import EntrySubstance
        values = {"entry": self.entry, "substance": self.acid,
                  "role": "substrate", "position": 1}
        return EntrySubstance(**{**values, **fields})

    def test_a_row_holds_its_fields(self) -> None:
        """Requirement: Imported rows (an entry substance)."""
        from collection.models import EntrySubstance
        made = make_entry_substance(self.entry, "Acetylsalicylic acid",
                                    "product", 1, yield_percent=75)
        found = EntrySubstance.objects.get(pk=made.pk)
        self.assertEqual((found.entry, found.substance.name, found.role,
                          found.position, found.yield_percent),
                         (self.entry, "Acetylsalicylic acid", "product", 1,
                          75))

    def test_a_role_is_substrate_or_product(self) -> None:
        """Requirement: Imported rows (`role`, `substrate` or
        `product`)."""
        accepts(self, lambda: self.row(role="substrate"))
        accepts(self, lambda: self.row(role="product"))
        refuses(self, lambda: self.row(role="catalyst"))

    def test_a_yield_is_for_a_product_only(self) -> None:
        """Requirement: Imported rows (`yield_percent`, for a product
        only, which may be none)."""
        accepts(self, lambda: self.row(role="product", yield_percent=90))
        accepts(self, lambda: self.row(
            role="product", yield_percent=None,
            substance=Substance.objects.get(name="Acetic anhydride")))
        refuses(self, lambda: self.row(role="substrate", yield_percent=90))

    def test_a_substance_is_taken_once_per_role(self) -> None:
        """Requirement: Imported rows (each substance once per role)."""
        make_entry_substance(self.entry, "Salicylic acid", "substrate", 1)
        refuses(self, lambda: self.row(role="substrate", position=2))
        accepts(self, lambda: self.row(
            role="substrate", position=2,
            substance=Substance.objects.get(name="Acetic anhydride")))

    def test_a_position_counts_from_1(self) -> None:
        """Requirement: Imported rows (`position`, from 1)."""
        refuses(self, lambda: self.row(position=0))
        accepts(self, lambda: self.row(position=1))


class SequenceModelTests(CollectionCase):

    def test_a_sequence_holds_its_fields(self) -> None:
        """Requirement: Procedure records (a sequence)."""
        from collection.models import Sequence
        made = make_sequence("SEQ-0001")
        found = Sequence.objects.get(pk=made.pk)
        self.assertEqual((found.key, found.title, found.target.name),
                         ("SEQ-0001", "Aspirin from wintergreen",
                          "Acetylsalicylic acid"))
        self.assertIs(found.withdrawn, False)
        self.assertFalse(hasattr(found, "title_de"))
        self.assertFalse(hasattr(found, "last_import"))
        for language in ("de", "en"):
            with self.subTest(language=language):
                with override_settings(ORGSYNDB_LANGUAGE=language):
                    self.assertEqual(found.shown_title,
                                     "Aspirin from wintergreen")

    def test_a_key_is_taken_once(self) -> None:
        """Requirement: Procedure records (`key`, unique)."""
        from collection.models import Sequence
        make_sequence("SEQ-0001")
        refuses(self, lambda: Sequence(
            key="SEQ-0001", title="Again",
            target=Substance.objects.get(name="(E)-Cinnamic acid")))


class StepModelTests(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        procedure = make_procedure("OSDB-0002")
        self.entry = make_entry(procedure)
        self.sequence = make_sequence("SEQ-0001")
        self.other = make_sequence("SEQ-0002", target="(E)-Cinnamic acid")

    def test_a_step_holds_its_fields(self) -> None:
        """Requirement: Procedure records (a step)."""
        from collection.models import Step
        made = make_step(self.sequence, self.entry, 1)
        found = Step.objects.get(pk=made.pk)
        self.assertEqual((found.sequence, found.entry, found.position),
                         (self.sequence, self.entry, 1))

    def test_a_position_is_unique_within_its_sequence(self) -> None:
        """Requirement: Procedure records (`position`, from 1, unique
        within the sequence)."""
        from collection.models import Step
        make_step(self.sequence, self.entry, 1)
        refuses(self, lambda: Step(sequence=self.sequence,
                                   entry=self.entry, position=1))
        accepts(self, lambda: Step(sequence=self.other, entry=self.entry,
                                   position=1))
        accepts(self, lambda: Step(sequence=self.sequence,
                                   entry=self.entry, position=2))

    def test_a_position_counts_from_1(self) -> None:
        """Requirement: Procedure records (`position`, from 1)."""
        from collection.models import Step
        refuses(self, lambda: Step(sequence=self.sequence,
                                   entry=self.entry, position=0))


class ProtectedTests(CollectionCase):

    def setUp(self) -> None:
        super().setUp()
        self.procedure = make_procedure("OSDB-0002")
        self.entry = make_entry(self.procedure)
        make_entry_substance(self.entry, "Salicylic acid", "substrate", 1)
        make_entry_substance(self.entry, "Acetylsalicylic acid", "product",
                             1, yield_percent=75)
        self.sequence = make_sequence("SEQ-0001", target="(E)-Cinnamic acid")
        make_step(self.sequence, self.entry)

    def refused_deletion(self, record: Any) -> None:
        model = type(record)
        with self.assertRaises(ProtectedError):
            record.delete()
        self.assertTrue(model.objects.filter(pk=record.pk).exists())

    def test_a_substance_named_as_a_substrate_stays(self) -> None:
        """Requirement: Procedure records (a substance that a row names
        cannot be deleted)."""
        self.refused_deletion(Substance.objects.get(name="Salicylic acid"))

    def test_a_substance_named_as_a_product_stays(self) -> None:
        """Requirement: Procedure records (a substance that a row names
        cannot be deleted)."""
        self.refused_deletion(
            Substance.objects.get(name="Acetylsalicylic acid"))

    def test_a_substance_named_as_a_target_stays(self) -> None:
        """Requirement: Procedure records (a substance that a row names
        cannot be deleted)."""
        self.refused_deletion(Substance.objects.get(name="(E)-Cinnamic acid"))

    def test_a_reaction_type_in_use_stays(self) -> None:
        """Requirement: Procedure records (a reaction type that a row
        names cannot be deleted)."""
        self.refused_deletion(ReactionType.objects.get(label="Acylation"))

    def test_an_entry_a_step_names_stays(self) -> None:
        """Requirement: Procedure records (a scope entry that a row names
        cannot be deleted)."""
        self.refused_deletion(self.entry)

    def test_a_journal_entry_a_procedure_names_stays(self) -> None:
        """Requirement: Procedure records (a journal entry that a row
        names cannot be deleted)."""
        entry = entry_of("AE-1/2")
        make_procedure("OSDB-0003", journal_entry=entry)
        self.refused_deletion(entry)

    def test_a_project_a_procedure_names_stays(self) -> None:
        """Requirement: Procedure records (a project that a row names
        cannot be deleted)."""
        project = Project.objects.get(label="Biaryls")
        make_procedure("OSDB-0003", project=project)
        self.refused_deletion(project)

    def test_what_no_row_names_can_be_deleted(self) -> None:
        """Requirement: Procedure records (only what a row names is
        kept)."""
        Substance.objects.get(name="Acetic anhydride").delete()
        ReactionType.objects.get(label="Reduction").delete()
        Project.objects.get(label="Cinnamates").delete()
        self.assertFalse(Substance.objects.filter(
            name="Acetic anhydride").exists())
        self.assertFalse(Project.objects.filter(label="Cinnamates").exists())


class SubstanceInUseTests(SeededCase):

    def test_a_substance_in_use(self) -> None:
        """Scenario: A substance in use."""
        from collection.models import EntrySubstance
        from . import demo_substance
        anhydride = demo_substance("Acetic anhydride")
        self.assertTrue(EntrySubstance.objects.filter(
            substance=anhydride, role="substrate").exists())
        with self.assertRaises(ProtectedError):
            anhydride.delete()
        self.assertTrue(Substance.objects.filter(pk=anhydride.pk).exists())


class AdminTests(CollectionCase):
    """Requirement: Procedure records (the admin lists procedures and
    sequences for staff, read-only)."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True,
                               is_superuser=True)
        self.client.force_login(self.staff)
        procedure = make_procedure("OSDB-0002")
        self.records = {
            "procedure": procedure,
            "procedurerevision": procedure.revisions.get(),
            "sequence": make_sequence("SEQ-0001")}

    def controls(self, response: Any) -> set[str]:
        """The names of the controls a page submits, but for the
        CSRF token."""
        root = page(response)
        return {e.get("name") for e in
                root.find_all(("input", "select", "textarea"))
                if e.get("name") and e.get("name") != "csrfmiddlewaretoken"}

    def test_staff_see_the_lists(self) -> None:
        for model in self.records:
            with self.subTest(model=model):
                done = self.client.get(f"{ADMIN}{model}/")
                self.assertEqual(done.status_code, 200)
        self.assertIn("OSDB-0002", self.client.get(
            f"{ADMIN}procedure/").content.decode())
        self.assertIn("SEQ-0001", self.client.get(
            f"{ADMIN}sequence/").content.decode())

    def test_users_who_are_not_staff_are_kept_out(self) -> None:
        self.client.force_login(make_user("kl", "KL"))
        for model in self.records:
            with self.subTest(model=model):
                done = self.client.get(f"{ADMIN}{model}/")
                self.assertIn(done.status_code, (302, 403))
                if done.status_code == 302:
                    self.assertTrue(done["Location"].startswith(
                        "/admin/login/"))

    def test_read_only_in_the_admin(self) -> None:
        """Scenario: Read-only in the admin."""
        for model, record in self.records.items():
            with self.subTest(model=model):
                change = f"{ADMIN}{model}/{record.pk}/change/"
                done = self.client.get(change)
                self.assertEqual(done.status_code, 200)
                root = page(done)
                names = self.controls(done)
                fields = {f.name for f in type(record)._meta.fields}
                self.assertFalse(names & fields, names)
                for name in ("_save", "_continue", "_addanother"):
                    self.assertNotIn(name, names)
                self.assertIsNone(root.find("input", name="_save"))
                self.assertEqual(self.client.get(
                    f"{ADMIN}{model}/add/").status_code, 403)
                self.assertEqual(self.client.post(
                    f"{ADMIN}{model}/add/", {}).status_code, 403)
                self.assertEqual(self.client.post(
                    f"{ADMIN}{model}/{record.pk}/delete/",
                    {"post": "yes"}).status_code, 403)
                self.assertTrue(type(record).objects.filter(
                    pk=record.pk).exists())

    def test_a_posted_change_is_refused(self) -> None:
        """Requirement: Procedure records (no way to change one)."""
        procedure = self.records["procedure"]
        done = self.client.post(
            f"{ADMIN}procedure/{procedure.pk}/change/",
            {"key": "OSDB-0002", "withdrawn": "on"})
        self.assertEqual(done.status_code, 403)
        procedure.refresh_from_db()
        self.assertFalse(procedure.withdrawn)
        self.assertEqual(counts()["Procedure"], 1)
