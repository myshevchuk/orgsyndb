"""Formula and molar mass derived from a substance's stored structure."""

from decimal import Decimal
from unittest import TestCase

from registry import structures
from registry.models import Substance

from . import context_form, make_substance, page, test_registry_structures
from .registry_support import NEW_SUBSTANCE, substance_url
from .structure_support import upload, v2000
from .test_registry_forms import FormCase, substance_data
from .test_registry_structures import SUBSTANCES

FORMULA = "C9H8O2"
DERIVED_MW = Decimal("148.16")
TYPED_FORMULA = "C9H9O2"
TYPED_MW = Decimal("150")
WILDCARD = v2000("wildcard", [(0.0, 0.0, "*")], [])


def cinnamic_molfile() -> str:
    """The molfile of ``(E)-Cinnamic acid`` from the demo module."""
    from demo import registry
    return next(s.molfile for s in registry.SUBSTANCES
                if s.name == "(E)-Cinnamic acid")


class StructureDerivationTests(TestCase):

    def test_derives_the_formula_and_average_mass_of_cinnamic_acid(
            self) -> None:
        self.assertTrue(hasattr(structures, "derived"))
        self.assertEqual(
            structures.derived(cinnamic_molfile()), (FORMULA, DERIVED_MW))


class SubstanceFormDerivationTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        # Clear cinnamic's formula so uploading a C9H8O2 molfile does not
        # trip the duplicate-warning step while testing derivation.
        cinnamic = self.records["cinnamic"]
        cinnamic.formula = ""
        cinnamic.save()

    def new_data(self, molfile: str, **fields) -> dict:
        return substance_data(self.get(NEW_SUBSTANCE), formula=TYPED_FORMULA,
                              mw=str(TYPED_MW), molfile=upload(molfile),
                              **fields)

    def test_upload_replaces_typed_formula_and_mass(self) -> None:
        response = self.client.post(
            NEW_SUBSTANCE, self.new_data(cinnamic_molfile()))
        substance = Substance.objects.get(name="Ethyl acetate")
        self.assertRedirects(response, substance_url(substance),
                             fetch_redirect_response=False)
        self.assertEqual((substance.formula, substance.mw),
                         (FORMULA, DERIVED_MW))
        self.assertFalse(substance.mw_override)

    def test_override_keeps_typed_mass_and_removal_clears_the_flag(
            self) -> None:
        response = self.client.post(
            NEW_SUBSTANCE,
            self.new_data(cinnamic_molfile(), mw_override="on"))
        substance = Substance.objects.get(name="Ethyl acetate")
        self.assertRedirects(response, substance_url(substance),
                             fetch_redirect_response=False)

        with self.subTest(save="override"):
            self.assertEqual((substance.formula, substance.mw),
                             (FORMULA, TYPED_MW))
            self.assertTrue(substance.mw_override)

        # The stored flag is cleared even when the removal still submits it.
        edit = substance_url(substance, "edit")
        data = substance_data(
            self.get(edit), mw="150", mw_override="on", remove_structure="on",
            formula=FORMULA)
        response = self.client.post(edit, data)
        self.assertRedirects(response, substance_url(substance),
                             fetch_redirect_response=False)
        substance.refresh_from_db()
        self.assertEqual(substance.molfile, "")
        self.assertEqual((substance.formula, substance.mw),
                         (FORMULA, TYPED_MW))
        self.assertFalse(substance.mw_override)

    def test_unchecking_the_override_derives_mass_again(self) -> None:
        substance = make_substance(
            "Drawn", group=self.records["acetophenone"].group,
            molfile=cinnamic_molfile())
        substance.mw = TYPED_MW
        substance.mw_override = True
        substance.save()
        substance.refresh_from_db()
        self.assertEqual(substance.mw, TYPED_MW)
        response = self.client.post(
            substance_url(substance, "edit"),
            substance_data(self.get(NEW_SUBSTANCE), name="Drawn",
                           formula=TYPED_FORMULA, mw=str(TYPED_MW)))
        self.assertRedirects(response, substance_url(substance),
                             fetch_redirect_response=False)
        substance.refresh_from_db()
        self.assertEqual((substance.formula, substance.mw),
                         (FORMULA, DERIVED_MW))
        self.assertFalse(substance.mw_override)

    def test_removing_the_structure_keeps_the_derived_formula(self) -> None:
        """Scenario: Formula and molar mass from the structure, step 4,
        posted without the formula and mass fields the browser keeps
        disabled."""
        substance = make_substance(
            "Drawn", group=self.records["acetophenone"].group,
            molfile=cinnamic_molfile())
        edit = substance_url(substance, "edit")
        data = substance_data(
            self.get(edit), name="Drawn", remove_structure="on")
        del data["formula"], data["mw"]
        response = self.client.post(edit, data)
        self.assertRedirects(response, substance_url(substance),
                             fetch_redirect_response=False)
        substance.refresh_from_db()
        self.assertEqual((substance.molfile, substance.formula,
                          substance.mw), ("", FORMULA, DERIVED_MW))
        response = self.client.post(
            edit, substance_data(self.get(edit), name="Drawn",
                                 formula=FORMULA, mw="148,2"))
        substance.refresh_from_db()
        self.assertEqual((substance.formula, substance.mw),
                         (FORMULA, Decimal("148.2")))
        self.assertFalse(substance.mw_override)

    def test_wildcard_upload_requires_the_mass_override(self) -> None:
        response = self.client.post(NEW_SUBSTANCE, self.new_data(WILDCARD))
        with self.subTest(override=False):
            self.assertEqual(response.status_code, 200)
            self.assertIn("molfile", context_form(response).errors)
            self.assertFalse(
                Substance.objects.filter(name="Ethyl acetate").exists())

        response = self.client.post(
            NEW_SUBSTANCE, self.new_data(WILDCARD, name="Wildcard",
                                         mw_override="on"))
        substance = Substance.objects.get(name="Wildcard")
        self.assertRedirects(response, substance_url(substance),
                             fetch_redirect_response=False)
        self.assertEqual((substance.molfile, substance.mw),
                         (WILDCARD, TYPED_MW))
        self.assertTrue(substance.mw_override)

    def test_a_kept_structure_locks_formula_and_locks_mass_without_override(
            self) -> None:
        substance = make_substance(
            "Drawn", molfile=cinnamic_molfile(), mw=TYPED_MW)
        edit = substance_url(substance, "edit")
        for override in (False, True):
            with self.subTest(override=override):
                substance.mw_override = override
                substance.save()
                root = page(self.client.get(edit))
                formula = root.find("input", name="formula")
                mass = root.find("input", name="mw")
                control = root.find("input", name="mw_override")
                self.assertIsNotNone(formula)
                self.assertIsNotNone(mass)
                locked = {"readonly", "disabled"}
                self.assertTrue(locked & formula.attrs.keys())
                self.assertEqual(
                    bool(locked & mass.attrs.keys()), not override)
                self.assertIn("aus der Strukturformel", root.text())
                self.assertIsNotNone(control)
                self.assertEqual(control.get("type"), "checkbox")
                self.assertEqual("checked" in control.attrs, override)
                self.assertIn("Molmasse abweichend von der Strukturformel",
                              root.text())


class AdminSubstanceDerivationTests(FormCase):

    def test_admin_derives_values_and_honors_the_mass_override(self) -> None:
        self.client.force_login(self.staff)
        molfile = cinnamic_molfile()
        for override in (False, True):
            with self.subTest(override=override):
                name = "Admin override" if override else "Admin derived"
                data = test_registry_structures.AdminStructureTests.data(
                    self, name=name, molfile=molfile,
                    formula=TYPED_FORMULA, mw=str(TYPED_MW))
                if override:
                    data["mw_override"] = "on"
                response = self.client.post(SUBSTANCES + "add/", data)
                self.assertEqual(response.status_code, 302)
                substance = Substance.objects.get(name=name)
                self.assertEqual(
                    (substance.formula, substance.mw),
                    (FORMULA, TYPED_MW if override else DERIVED_MW))
                self.assertIs(substance.mw_override, override)
