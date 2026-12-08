"""Tests of the structure images (lab-registry: Structure images) and of
the drawing's place in the change history (web-app: Change history)."""

from typing import Any
from unittest import mock

from registry.models import Substance

from . import demo_substance, make_substance
from .demo_support import SeededCase
from .registry_support import RegistryCase, substance_url
from .structure_support import (ACETONE, ACETONE_WITH_AN_ALIAS, ALIAS,
                                ETHANOL, ETHANOL_AT_THE_ORIGIN,
                                ETHANOL_IN_A_COLUMN, HEADERS, PLAIN, SVG,
                                bonds, named_colours, parsed, tag)
from .test_registry_admin import SUBSTANCES

WHITE = {"#fff", "#ffffff", "white"}
BLACK = {"#000", "#000000", "black"}


def image_path(substance: Any) -> str:
    """The address of the image of ``substance``."""
    return substance_url(substance) + "structure.svg"


def drawn(*, wrapping: bool = True) -> Any:
    """A patch of ``registry.structures.draw`` that records its calls
    and, when ``wrapping``, still draws."""
    from registry import structures
    return mock.patch.object(structures, "draw",
                             wraps=structures.draw if wrapping else None)


class ImageTests(RegistryCase):
    """The answer of ``/registry/substances/<id>/structure.svg``."""

    acetone: Substance

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        cls.acetone = make_substance("Acetone", molfile=ACETONE)

    def test_the_answer_is_an_svg_image_with_both_headers(self) -> None:
        response = self.client.get(image_path(self.acetone))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"].split(";")[0],
                         "image/svg+xml")
        for name, value in HEADERS.items():
            with self.subTest(header=name):
                self.assertEqual(response[name], value)

    def test_the_image_needs_no_sign_in(self) -> None:
        self.assertEqual(
            self.client.get(image_path(self.acetone)).status_code, 200)

    def test_the_body_is_an_svg_document_with_a_view_box(self) -> None:
        root = parsed(self.client.get(image_path(self.acetone)).content)
        self.assertEqual(root.tag, SVG + "svg")
        self.assertTrue(root.get("viewBox"))

    def test_the_drawing_is_black_on_white(self) -> None:
        root = parsed(self.client.get(image_path(self.acetone)).content)
        colours = set(named_colours(root))
        self.assertLessEqual(colours, PLAIN)
        self.assertTrue(colours & BLACK, "nothing is drawn in black")
        self.assertTrue(colours & WHITE, "the background is not white")

    def test_a_substance_without_a_molfile_answers_404(self) -> None:
        self.assertEqual(
            self.client.get(
                image_path(self.records["cinnamic"])).status_code, 404)
        self.assertEqual(
            self.client.get(image_path(self.records["bare"])).status_code, 404)

    def test_an_unknown_or_non_numeric_id_answers_404(self) -> None:
        for bad in (0, 999999, "no-such-substance"):
            with self.subTest(bad=bad):
                self.assertEqual(
                    self.client.get(image_path(bad)).status_code, 404)

    def test_the_answer_is_the_drawing_kept_with_the_substance(self) -> None:
        kept = Substance.objects.get(pk=self.acetone.pk).structure_svg
        self.assertTrue(kept.strip())
        self.assertEqual(
            self.client.get(image_path(self.acetone)).content.decode("utf-8"),
            kept)

    def test_the_drawing_keeps_the_coordinates_of_the_file(self) -> None:
        column = make_substance("Column", molfile=ETHANOL_IN_A_COLUMN)
        found = bonds(parsed(self.client.get(image_path(column)).content))
        self.assertGreaterEqual(len(found), 2)
        for bond in found:
            with self.subTest(bond=bond):
                self.assertLess(abs(bond[0][0] - bond[-1][0]), 0.5)
                self.assertGreater(abs(bond[0][1] - bond[-1][1]), 1)

    def test_atoms_at_the_origin_are_drawn_apart(self) -> None:
        origin = make_substance("Origin", molfile=ETHANOL_AT_THE_ORIGIN)
        found = bonds(parsed(self.client.get(image_path(origin)).content))
        self.assertGreaterEqual(len(found), 2, "the bonds are not drawn")
        for bond in found:
            with self.subTest(bond=bond):
                self.assertGreater(
                    ((bond[0][0] - bond[-1][0]) ** 2
                     + (bond[0][1] - bond[-1][1]) ** 2) ** 0.5, 1)

    def test_text_from_the_molfile_adds_no_element(self) -> None:
        alias = make_substance("Alias", molfile=ACETONE_WITH_AN_ALIAS)
        response = self.client.get(image_path(alias))
        self.assertEqual(response.status_code, 200)
        root = parsed(response.content)
        self.assertEqual([e for e in root.iter() if tag(e) == "script"], [])
        self.assertEqual(root.tag, SVG + "svg")
        self.assertNotIn(ALIAS, response.content.decode("utf-8"))


class DrawingTests(RegistryCase):
    """When the lab draws, and what it keeps."""

    def test_drawn_when_saved(self) -> None:
        """Scenario: Drawn when saved."""
        with drawn() as draw:
            acetone = make_substance("Acetone", molfile=ACETONE)
            first = self.client.get(image_path(acetone)).content
            second = self.client.get(image_path(acetone)).content
            make_substance("Acetone", molfile=ETHANOL)
            third = self.client.get(image_path(acetone)).content
        self.assertEqual(draw.call_count, 2)
        self.assertTrue(first.strip())
        self.assertEqual(first, second)
        self.assertNotEqual(third, first)

    def test_a_request_does_not_draw(self) -> None:
        acetone = make_substance("Acetone", molfile=ACETONE)
        kept = acetone.structure_svg
        with drawn(wrapping=False) as draw:
            draw.side_effect = AssertionError("RDKit drew on a request")
            response = self.client.get(image_path(acetone))
            page = self.client.get(substance_url(acetone))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode("utf-8"), kept)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(draw.call_count, 0)

    def test_a_substance_without_a_molfile_is_not_drawn(self) -> None:
        with drawn() as draw:
            made = make_substance("Plain")
            made.note = "changed"
            made.save()
        self.assertEqual(draw.call_count, 0)
        self.assertEqual(Substance.objects.get(pk=made.pk).structure_svg, "")

    def test_the_drawing_follows_the_molfile(self) -> None:
        made = make_substance("Acetone", molfile=ACETONE)
        first = Substance.objects.get(pk=made.pk).structure_svg
        make_substance("Acetone", molfile=ETHANOL)
        self.assertNotEqual(
            Substance.objects.get(pk=made.pk).structure_svg, first)

    def test_a_removed_molfile_removes_the_drawing(self) -> None:
        acetone = make_substance("Acetone", molfile=ACETONE)
        make_substance("Acetone", molfile="")
        found = Substance.objects.get(pk=acetone.pk)
        self.assertEqual((found.molfile, found.structure_svg), ("", ""))
        self.assertEqual(
            self.client.get(image_path(found)).status_code, 404)

    def test_the_molfile_and_the_drawing_are_fields_of_the_substance(
            self) -> None:
        from django.db import models
        molfile = Substance._meta.get_field("molfile")
        drawing = Substance._meta.get_field("structure_svg")
        for field in (molfile, drawing):
            with self.subTest(field=field.name):
                self.assertIsInstance(field, models.TextField)
                self.assertTrue(field.blank)
        self.assertTrue(molfile.editable)
        self.assertFalse(drawing.editable)
        self.assertEqual(make_substance("Bare").molfile, "")

    def test_the_drawing_is_not_in_the_history(self) -> None:
        """Requirement: Change history (the cached drawing is left out of
        the copy)."""
        names = {f.name for f in Substance.history.model._meta.get_fields()}
        self.assertIn("molfile", names)
        self.assertNotIn("structure_svg", names)
        made = make_substance("Acetone", molfile=ACETONE)
        newest = made.history.order_by("-history_id").first()
        self.assertEqual(newest.molfile, ACETONE)
        self.assertFalse(hasattr(newest, "structure_svg"))


class AdminStructureTests(RegistryCase):
    """The admin saves a substance with a molfile as the forms do and
    does not show the drawing."""

    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.staff)

    def data(self, **over: Any) -> dict[str, str]:
        """The admin's form for a new substance, as ``test_lock`` fills
        it."""
        from vocabulary.models import ChemicalClass, Group
        data = {
            "name": "Admin made", "name_de": "",
            "short_name": "", "group": str(Group.objects.get(
                label="Reagents").pk), "formula": "", "mw": "",
            "smiles": "", "molfile": ACETONE, "cas": "", "note": "",
            "classes-TOTAL_FORMS": "1", "classes-INITIAL_FORMS": "0",
            "classes-MIN_NUM_FORMS": "0", "classes-MAX_NUM_FORMS": "1000",
            "classes-0-id": "", "classes-0-substance": "",
            "classes-0-chemical_class": str(ChemicalClass.objects.get(
                label="Ketones").pk)}
        data.update(over)
        return data

    def test_a_substance_saved_in_the_admin_is_drawn(self) -> None:
        with drawn() as draw:
            done = self.client.post(SUBSTANCES + "add/", self.data())
        self.assertEqual(done.status_code, 302)
        self.assertEqual(draw.call_count, 1)
        found = Substance.objects.get(name="Admin made")
        self.assertEqual(found.molfile, ACETONE)
        self.assertEqual(
            self.client.get(image_path(found)).status_code, 200)

    def test_the_drawing_is_not_shown(self) -> None:
        found = make_substance("Acetone", molfile=ACETONE)
        text = self.client.get(
            f"{SUBSTANCES}{found.pk}/change/").content.decode("utf-8")
        self.assertNotIn('name="structure_svg"', text)


class DemoStructureTests(SeededCase):
    """Scenario: The demo's structure."""

    def test_the_demos_image(self) -> None:
        iso = demo_substance("Isopentyl acetate")
        response = self.client.get(image_path(iso))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"].split(";")[0],
                         "image/svg+xml")
        for name, value in HEADERS.items():
            with self.subTest(header=name):
                self.assertEqual(response[name], value)
        root = parsed(response.content)
        self.assertEqual(root.tag, SVG + "svg")
        self.assertTrue(root.get("viewBox"))
        self.assertLessEqual(set(named_colours(root)), PLAIN)

    def test_no_image_without_a_molfile_and_for_an_unknown_id(self) -> None:
        new = demo_substance("New compound 7")
        for target in (new, 0, "no-such-substance"):
            with self.subTest(target=target):
                self.assertEqual(
                    self.client.get(image_path(target)).status_code, 404)

    def test_the_image_needs_no_sign_in(self) -> None:
        iso = demo_substance("Isopentyl acetate")
        self.assertEqual(
            self.client.get(image_path(iso)).status_code, 200)

    def test_every_substance_with_a_smiles_has_a_molfile(self) -> None:
        with_smiles = Substance.objects.exclude(smiles="")
        self.assertGreater(with_smiles.count(), 1)
        for found in with_smiles:
            with self.subTest(substance=found.name):
                self.assertTrue(found.molfile.strip())
                self.assertEqual(
                    self.client.get(image_path(found)).status_code, 200)

    def test_the_substance_without_a_smiles_has_no_molfile(self) -> None:
        found = demo_substance("New compound 7")
        self.assertEqual((found.smiles, found.molfile), ("", ""))

    def test_rdkit_reads_each_molfile_as_the_substances_formula(self) -> None:
        from rdkit import Chem
        from rdkit.Chem import rdMolDescriptors
        for found in Substance.objects.exclude(smiles=""):
            with self.subTest(substance=found.name):
                molecule = Chem.MolFromMolBlock(found.molfile)
                self.assertIsNotNone(molecule)
                self.assertEqual(
                    rdMolDescriptors.CalcMolFormula(molecule),
                    found.formula)
