"""Tests of the lab's application settings and numbering formats."""

from django.core.exceptions import ValidationError
from django.test import TestCase

from . import make_user


class LabSettingsTests(TestCase):

    def test_numbering_defaults(self) -> None:
        from orgsyndb_web.lab_settings import get_setting

        defaults = {
            "article_number_format": "CH-{n:04d}",
            "delivery_note_number_format": "LS-{n:03d}",
            "batch_number_format": "{initials}{n:04d}",
        }
        for key, default in defaults.items():
            with self.subTest(key=key):
                self.assertEqual(get_setting(key), default)

    def test_an_override_is_saved_with_its_history_user(self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting
        from orgsyndb_web.models import Setting

        key = "delivery_note_number_format"
        user = make_user("kl", "KL")
        created = set_setting(key, "DN-{n:04d}", user=user)
        stored = Setting.objects.get(key=key)
        self.assertEqual(created, stored)
        self.assertEqual(stored.value, "DN-{n:04d}")
        self.assertEqual(get_setting(key), "DN-{n:04d}")

        editor = make_user("ae", "AE")
        updated = set_setting(key, "D-{n}", user=editor)
        self.assertEqual(updated, stored)
        stored.refresh_from_db()
        self.assertEqual(stored.value, "D-{n}")
        self.assertEqual(get_setting(key), "D-{n}")
        self.assertCountEqual(
            stored.history.values_list("history_type", "value",
                                       "history_user_id"),
            [("+", "DN-{n:04d}", user.pk), ("~", "D-{n}", editor.pk)],
        )

    def test_an_empty_stored_value_uses_the_default(self) -> None:
        from orgsyndb_web.lab_settings import get_setting
        from orgsyndb_web.models import Setting

        key = "article_number_format"
        Setting.objects.create(key=key, value="")
        self.assertEqual(get_setting(key), "CH-{n:04d}")

    def test_unknown_keys_are_refused(self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting

        with self.assertRaises(KeyError):
            get_setting("unknown_number_format")
        with self.assertRaises(KeyError):
            set_setting("unknown_number_format", "X-{n}")

    def test_invalid_formats_are_refused_without_changing_the_setting(
            self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting

        key = "article_number_format"
        set_setting(key, "A-{n:03d}")
        cases = {
            "empty": "",
            "leading space": " A-{n}",
            "trailing space": "A-{n} ",
            "control character": "A\t-{n}",
            "no counter": "A-100",
            "two counters": "{n}-A-{n:02d}",
            "width zero": "A-{n:00d}",
            "width eleven": "A-{n:011d}",
            "unknown placeholder": "A-{other}-{n}",
            "unclosed brace": "A-{n}-{",
            "unopened brace": "A-}-{n}",
            "minimum length over thirty": "A" * 28 + "{n:04d}",
        }
        for case, template in cases.items():
            with self.subTest(case=case):
                with self.assertRaises(ValidationError):
                    set_setting(key, template)
                self.assertEqual(get_setting(key), "A-{n:03d}")

    def test_initials_are_allowed_once_and_only_in_batch_formats(self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting

        for key in ("article_number_format", "delivery_note_number_format"):
            with self.subTest(key=key), self.assertRaises(ValidationError):
                set_setting(key, "{initials}-{n:03d}")

        key = "batch_number_format"
        set_setting(key, "B-{n:01d}-{initials}")
        self.assertEqual(get_setting(key), "B-{n:01d}-{initials}")
        with self.assertRaises(ValidationError):
            set_setting(key, "{initials}-{n}-{initials}")

    def test_a_counter_width_of_ten_and_length_of_thirty_are_allowed(
            self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting

        key = "article_number_format"
        template = "A" * 20 + "{n:010d}"
        set_setting(key, template)
        self.assertEqual(get_setting(key), template)
