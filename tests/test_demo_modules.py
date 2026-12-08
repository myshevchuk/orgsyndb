"""Tests of the Python demo data modules ``demo.registry`` and
``demo.procedures`` (substance-ids / demo modules contract)."""

from dataclasses import FrozenInstanceError, fields
from unittest import TestCase

from . import DEMO_NOTEBOOKS
from .demo_support import ACCOUNTS


class DemoRegistryModuleTests(TestCase):
    """Contract of ``demo.registry``."""

    def test_demo_term_dataclass_and_constants(self) -> None:
        from demo import registry

        names = [f.name for f in fields(registry.DemoTerm)]
        self.assertEqual(names, ["label", "label_de", "parent"])
        sample = registry.DemoTerm(label="Example", label_de=None, parent=None)
        with self.assertRaises(FrozenInstanceError):
            sample.label = "Changed"  # type: ignore[misc]

        self.assertEqual(
            set(registry.VOCABULARIES),
            {"chemical-classes", "inventory-groups", "projects",
             "reaction-types"})
        vocab_ids: set[int] = set()
        for vocab_name, terms in registry.VOCABULARIES.items():
            with self.subTest(vocabulary=vocab_name):
                self.assertIsInstance(terms, tuple)
                seen_ids: set[int] = set()
                seen_en: set[tuple[int | None, str]] = set()
                seen_de: set[tuple[int | None, str]] = set()
                for term in terms:
                    self.assertIsInstance(term, registry.DemoTerm)
                    if term.parent is not None:
                        self.assertIn(id(term.parent), seen_ids)
                    parent_id = id(term.parent) if term.parent else None
                    en_key = (parent_id, term.label.strip().lower())
                    de_raw = (term.label_de or "").strip() or term.label
                    de_key = (parent_id, de_raw.strip().lower())
                    self.assertNotIn(en_key, seen_en)
                    self.assertNotIn(de_key, seen_de)
                    seen_en.add(en_key)
                    seen_de.add(de_key)
                    seen_ids.add(id(term))
                vocab_ids.update(seen_ids)

        constants = [
            value for name, value in vars(registry).items()
            if not name.startswith("_")
            and isinstance(value, registry.DemoTerm)]
        self.assertEqual(len(constants), len(vocab_ids))
        self.assertEqual({id(t) for t in constants}, vocab_ids)

    def test_dataclass_fields_and_immutability(self) -> None:
        from demo.registry import DemoSubstance, DemoTerm

        names = [f.name for f in fields(DemoSubstance)]
        self.assertEqual(names, [
            "name", "name_de", "short_name", "formula", "smiles",
            "molfile", "cas", "note", "group", "chemical_classes", "mw",
            "mw_override", "article_number"])
        self.assertNotIn("key", names)
        reagents = DemoTerm("Reagents", "Reagenzien", None)
        ketones = DemoTerm("Ketones", "Ketone", None)
        sample = DemoSubstance(
            name="Example", name_de=None, short_name=None, formula=None,
            smiles=None, molfile=None, cas=None, note=None, group=reagents,
            chemical_classes=(ketones,), mw=None, mw_override=False,
            article_number=None)
        with self.assertRaises(FrozenInstanceError):
            sample.name = "Changed"  # type: ignore[misc]

    def test_substances_constants_and_distinct_names(self) -> None:
        from demo import registry

        self.assertIsInstance(registry.SUBSTANCES, tuple)
        self.assertEqual(len(registry.SUBSTANCES), 110)
        for substance in registry.SUBSTANCES:
            self.assertIsInstance(substance, registry.DemoSubstance)
            self.assertIsInstance(substance.chemical_classes, tuple)
            self.assertIsInstance(substance.mw_override, bool)

        constants = [
            value for name, value in vars(registry).items()
            if not name.startswith("_")
            and isinstance(value, registry.DemoSubstance)]
        self.assertEqual(len(constants), len(registry.SUBSTANCES))
        self.assertEqual({id(s) for s in constants},
                         {id(s) for s in registry.SUBSTANCES})

        lower_names = [s.name.lower() for s in registry.SUBSTANCES]
        self.assertEqual(len(lower_names), len(set(lower_names)))

    def test_vocabularies_accounts_and_notebooks(self) -> None:
        from demo import registry

        vocab = registry.VOCABULARIES
        groups = {id(t) for t in vocab["inventory-groups"]}
        classes = {id(t) for t in vocab["chemical-classes"]}
        for substance in registry.SUBSTANCES:
            with self.subTest(substance=substance.name):
                self.assertIsInstance(substance.group, registry.DemoTerm)
                self.assertIn(id(substance.group), groups)
                for cls_term in substance.chemical_classes:
                    self.assertIsInstance(cls_term, registry.DemoTerm)
                    self.assertIn(id(cls_term), classes)

        self.assertEqual(
            registry.ACCOUNTS,
            [{"username": user, "name": ACCOUNTS[user][0]}
             for user in sorted(ACCOUNTS)])
        self.assertEqual(
            registry.NOTEBOOKS,
            [{"code": code, "user": user}
             for code, user in sorted(DEMO_NOTEBOOKS.items())])


class DemoProceduresModuleTests(TestCase):
    """Contract of ``demo.procedures``."""

    def test_procedures_and_sequences_reference_demo_substances(self) -> None:
        from demo import procedures, registry

        known = {id(s) for s in registry.SUBSTANCES}
        reaction_types = {
            id(t) for t in registry.VOCABULARIES["reaction-types"]
        }
        projects = {id(t) for t in registry.VOCABULARIES["projects"]}
        self.assertEqual(len(procedures.PROCEDURES), 30)
        for proc in procedures.PROCEDURES:
            with self.subTest(procedure=proc["id"]):
                self.assertIsInstance(
                    proc["reaction_type"], registry.DemoTerm)
                self.assertIn(id(proc["reaction_type"]), reaction_types)
                if proc.get("project") is not None:
                    self.assertIsInstance(proc["project"], registry.DemoTerm)
                    self.assertIn(id(proc["project"]), projects)
                for reagent in proc.get("reagents", []):
                    sub = reagent["substance"]
                    self.assertIsInstance(sub, registry.DemoSubstance)
                    self.assertIn(id(sub), known)
                for entry in proc["entries"]:
                    for substrate in entry["substrates"]:
                        self.assertIsInstance(
                            substrate, registry.DemoSubstance)
                        self.assertIn(id(substrate), known)
                    for product in entry["products"]:
                        self.assertNotIn("compound", product)
                        sub = product["substance"]
                        self.assertIsInstance(sub, registry.DemoSubstance)
                        self.assertIn(id(sub), known)
                    if "signature" in entry:
                        self.assertIsInstance(entry["signature"], str)

        self.assertEqual(len(procedures.SEQUENCES), 6)
        for seq in procedures.SEQUENCES:
            with self.subTest(sequence=seq["id"]):
                self.assertIsInstance(
                    seq["target"], registry.DemoSubstance)
                self.assertIn(id(seq["target"]), known)

    def test_representative_entries_and_sequences(self) -> None:
        from demo import procedures

        by_id = {p["id"]: p for p in procedures.PROCEDURES}
        osdb1 = by_id["OSDB-0001"]
        self.assertEqual(osdb1["reaction_type"].label, "Hydrolysis")
        self.assertEqual(osdb1["project"].label, "First-year practical")
        self.assertEqual(
            osdb1["reagents"][0]["substance"].name, "Methyl salicylate")
        self.assertEqual(
            [p["substance"].name for p in osdb1["entries"][0]["products"]],
            ["Salicylic acid"])
        osdb4 = by_id["OSDB-0004"]
        self.assertEqual(
            osdb4["reagents"][0]["substance"].name, "4′-Bromoacetophenone")
        seq1 = next(s for s in procedures.SEQUENCES if s["id"] == "SEQ-0001")
        self.assertEqual(seq1["target"].name, "Acetylsalicylic acid")
