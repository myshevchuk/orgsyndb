"""Tests of configurable article, delivery note and batch numbering."""

from unittest import TestCase

from inventory.models import DeliveryNote

from . import make_article, make_substance, make_user
from .inventory_support import TODAY, InventoryCase


class NumberFormatTests(TestCase):

    def test_strict_matching_accepts_any_width_of_ascii_digits(self) -> None:
        from inventory.numbering import matches_number_format

        for value in ("LS-001", "LS-1", "LS-12345"):
            with self.subTest(value=value):
                self.assertTrue(matches_number_format("LS-{n:03d}", value))
        for value in ("ls-001", "LS-", "LS-2026-001", "LS-１２",
                      "LS-١", "LS-1١"):
            with self.subTest(value=value):
                self.assertFalse(matches_number_format("LS-{n:03d}", value))

    def test_strict_matching_requires_the_exact_suffix(self) -> None:
        from inventory.numbering import matches_number_format

        template = "Lab-{n}-A"
        self.assertTrue(matches_number_format(template, "Lab-1-A"))
        for value in ("lab-1-A", "Lab-1-a", "Lab-1", "Lab--A",
                      "Lab-1-A-extra"):
            with self.subTest(value=value):
                self.assertFalse(matches_number_format(template, value))

    def test_strict_matching_uses_trimmed_initials_when_allowed(self) -> None:
        from inventory.numbering import matches_number_format

        template = "B-{n:04d}-{initials}"
        self.assertTrue(matches_number_format(
            template, "B-1-KL", initials=" KL ", allow_initials=True))
        self.assertFalse(matches_number_format(
            template, "B-1-kl", initials="KL", allow_initials=True))
        self.assertFalse(matches_number_format(
            template, "B-1-", initials="  ", allow_initials=True))
        self.assertFalse(matches_number_format(
            template, "B-1-KL", initials="KL"))
        self.assertFalse(matches_number_format("B-without-counter", "B-1"))

    def test_format_examples_use_the_first_number(self) -> None:
        from inventory.numbering import format_example

        for template, example in (("CH-{n:04d}", "CH-0001"),
                                  ("LS-{n:03d}", "LS-001"),
                                  ("B-{n}-A", "B-1-A")):
            with self.subTest(template=template):
                self.assertEqual(format_example(template), example)
        template = "{initials}{n:04d}"
        self.assertEqual(format_example(
            template, initials=" KL ", allow_initials=True), "KL0001")
        self.assertIsNone(format_example(template, allow_initials=True))
        self.assertIsNone(format_example(template, initials="KL"))
        self.assertIsNone(format_example("B-without-counter"))

    def test_the_first_number_when_none_match(self) -> None:
        from inventory.numbering import next_in_format

        self.assertEqual(next_in_format("CH-{n:04d}", []), "CH-0001")
        self.assertEqual(next_in_format(
            "CH-{n:04d}", ["NV-0042", "CH-001x", "CH-９"]), "CH-0001")

    def test_the_highest_number_plus_one_uses_the_widest_match(self) -> None:
        from inventory.numbering import next_in_format

        self.assertEqual(next_in_format(
            "AB-{n:02d}", ["AB-0007", "AB-99", "CD-000200"]), "AB-0100")

    def test_the_width_grows_when_it_must(self) -> None:
        from inventory.numbering import next_in_format

        self.assertEqual(next_in_format("AB-{n:03d}", ["AB-999"]),
                         "AB-1000")

    def test_null_and_empty_numbers_are_ignored(self) -> None:
        from inventory.numbering import next_in_format

        self.assertEqual(next_in_format("AB-{n}", [None, "", "AB-8"]),
                         "AB-9")

    def test_prefix_and_suffix_match_by_casefold(self) -> None:
        from inventory.numbering import next_in_format

        for template, existing, expected in (
                ("Maß-{n:03d}-SS", "MASS-012-ß", "Maß-013-SS"),
                ("MASS-{n:03d}-ß", "Maß-012-ss", "MASS-013-ß")):
            with self.subTest(template=template):
                self.assertEqual(next_in_format(template, [existing]),
                                 expected)

    def test_user_initials_are_trimmed_and_used_in_matching(self) -> None:
        from inventory.numbering import next_in_format

        self.assertEqual(next_in_format(
            "{initials}{n:03d}", ["kl004", "AE099"], initials=" KL ",
            allow_initials=True), "KL005")

    def test_a_format_requiring_initials_cannot_suggest_without_them(
            self) -> None:
        from inventory.numbering import next_in_format

        for initials in ("", "  "):
            with self.subTest(initials=initials):
                self.assertIsNone(next_in_format(
                    "{initials}{n:04d}", [], initials=initials,
                    allow_initials=True))

    def test_the_next_number_must_fit_the_length_limit(self) -> None:
        from inventory.numbering import next_in_format

        prefix = "A" * 28
        template = prefix + "{n:02d}"
        self.assertEqual(next_in_format(template, [prefix + "98"]),
                         prefix + "99")
        self.assertIsNone(next_in_format(template, [prefix + "99"]))

    def test_an_invalid_format_cannot_suggest_a_number(self) -> None:
        from inventory.numbering import next_in_format

        self.assertIsNone(next_in_format("AB-without-counter", []))


class NumberSuggestionTests(InventoryCase):

    def test_article_numbers_follow_the_configured_format(self) -> None:
        from inventory.numbering import next_article_number
        from orgsyndb_web.lab_settings import set_setting

        make_article(make_substance("(E)-Cinnamic acid"), "CH-0030")
        make_article(make_substance("unnumbered"))
        self.assertEqual(next_article_number(), "CH-0031")
        set_setting("article_number_format", "ART-{n:03d}")
        self.assertEqual(next_article_number(), "ART-001")

    def test_note_numbers_ignore_unnumbered_notes(self) -> None:
        from inventory.numbering import next_note_number
        from orgsyndb_web.lab_settings import set_setting

        for number in (None, "", "LS-014", "ARCHIVE-099"):
            DeliveryNote.objects.create(number=number, date=TODAY,
                                        created_by=self.kl)
        self.assertEqual(next_note_number(), "LS-015")
        set_setting("delivery_note_number_format", "DN-{n:04d}")
        self.assertEqual(next_note_number(), "DN-0001")

    def test_batch_numbers_follow_the_users_initials(self) -> None:
        from inventory.numbering import next_batch_number

        self.batch(number="KL0412")
        self.batch(number="AE0900")
        self.batch(source="bought", supplier_batch="KL9999")
        self.assertEqual(next_batch_number(self.kl), "KL0413")

    def test_batch_numbers_follow_the_personal_format_when_set(self) -> None:
        from inventory.numbering import next_batch_number
        from orgsyndb_web.lab_settings import set_setting

        set_setting("batch_number_format", "LAB-{n:04d}")
        set_setting("batch_number_format", "{initials}-{n:03d}",
                    target_user=self.kl)
        self.batch(number="KL-012")
        self.batch(number="LAB-0042")
        self.assertEqual(next_batch_number(self.kl), "KL-013")
        self.assertEqual(next_batch_number(self.ae), "LAB-0043")

    def test_a_batch_number_without_initials_depends_on_the_format(
            self) -> None:
        from inventory.numbering import next_batch_number
        from orgsyndb_web.lab_settings import set_setting

        user = make_user("no-initials", "")
        self.assertIsNone(next_batch_number(user))
        set_setting("batch_number_format", "B-{n:03d}")
        self.batch(number="B-012")
        self.assertEqual(next_batch_number(user), "B-013")
