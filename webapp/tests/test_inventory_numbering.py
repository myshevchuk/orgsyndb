"""Tests of the suggested article number (end-product-inventory:
Inventory forms, the article number form)."""

from unittest import TestCase

from inventory.numbering import next_number


class NextNumberTests(TestCase):

    def test_the_highest_number_plus_one(self) -> None:
        self.assertEqual(next_number(["CH-0029", "CH-0030", "NV-0007"]),
                         "CH-0031")

    def test_the_width_is_kept(self) -> None:
        self.assertEqual(next_number(["AB-099"]), "AB-100")

    def test_the_width_grows_when_it_must(self) -> None:
        self.assertEqual(next_number(["AB-999"]), "AB-1000")

    def test_other_forms_are_ignored(self) -> None:
        self.assertEqual(next_number(["Sonder", "12-34", "AB-12x",
                                      "AB-012"]), "AB-013")

    def test_none_without_a_number_of_that_form(self) -> None:
        self.assertIsNone(next_number([]))
        self.assertIsNone(next_number(["Sonder"]))

    def test_a_tie_takes_the_last_prefix(self) -> None:
        self.assertEqual(next_number(["CD-010", "AB-010"]), "CD-011")
