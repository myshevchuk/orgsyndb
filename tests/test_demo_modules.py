"""Tests of the Python demo data modules ``demo.registry`` and
``demo.procedures`` (substance-ids / demo modules contract)."""

from dataclasses import FrozenInstanceError, fields
from unittest import TestCase

from . import DEMO_NOTEBOOKS
from .demo_support import ACCOUNTS


class DemoRegistryModuleTests(TestCase):
    """Contract of ``demo.registry``."""

    def test_dataclass_fields_and_immutability(self) -> None:
        from demo.registry import DemoSubstance

        names = [f.name for f in fields(DemoSubstance)]
        self.assertEqual(names, [
            "name", "name_de", "short_name", "formula", "smiles",
            "molfile", "cas", "note", "group", "chemical_classes", "mw",
            "mw_override", "article_number"])
        self.assertNotIn("key", names)
        sample = DemoSubstance(
            name="Example", name_de=None, short_name=None, formula=None,
            smiles=None, molfile=None, cas=None, note=None, group="reagents",
            chemical_classes=("ketones",), mw=None, mw_override=False,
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
        groups = {t["key"] for t in vocab["inventory-groups"]}
        classes = {t["key"] for t in vocab["chemical-classes"]}
        for substance in registry.SUBSTANCES:
            with self.subTest(substance=substance.name):
                self.assertIn(substance.group, groups)
                self.assertTrue(set(substance.chemical_classes) <= classes)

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
        self.assertEqual(len(procedures.PROCEDURES), 30)
        for proc in procedures.PROCEDURES:
            with self.subTest(procedure=proc["id"]):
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
