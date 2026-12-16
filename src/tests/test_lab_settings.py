"""Tests of the lab's application settings and numbering formats."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, connections, transaction
from django.db.models.signals import pre_save
from django.test import TestCase, TransactionTestCase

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

    def test_batch_format_uses_personal_then_global_then_default(
            self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting
        from orgsyndb_web.models import Setting

        key = "batch_number_format"
        kl = make_user("kl", "KL")
        ae = make_user("ae", "AE")
        default = "{initials}{n:04d}"
        self.assertEqual(get_setting(key, user=kl), default)
        personal = set_setting(key, "KL-{n:03d}", target_user=kl)
        self.assertEqual(get_setting(key, user=kl), "KL-{n:03d}")
        self.assertEqual(get_setting(key, user=ae), default)

        global_setting = set_setting(key, "LAB-{n:04d}")
        self.assertEqual(get_setting(key, user=kl), "KL-{n:03d}")
        self.assertEqual(get_setting(key, user=ae), "LAB-{n:04d}")
        self.assertEqual(get_setting(key), "LAB-{n:04d}")

        Setting.objects.filter(pk=personal.pk).update(value="")
        self.assertEqual(get_setting(key, user=kl), "LAB-{n:04d}")
        Setting.objects.filter(pk=global_setting.pk).update(value="")
        self.assertEqual(get_setting(key, user=kl), default)

    def test_global_settings_refuse_personal_overrides(self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting
        from orgsyndb_web.models import Setting

        kl = make_user("kl", "KL")
        for key, value, personal in (
                ("article_number_format", "LAB-{n:04d}", "KL-{n:03d}"),
                ("delivery_note_number_format", "LAB-{n:04d}",
                 "KL-{n:03d}"),
                ("flask_remainder_percent", "7.5", "2")):
            with self.subTest(key=key):
                global_setting = set_setting(key, value)
                with self.assertRaises(ValueError):
                    set_setting(key, personal, target_user=kl)
                self.assertEqual(list(Setting.objects.filter(key=key)),
                                 [global_setting])
                self.assertEqual(get_setting(key, user=kl), value)

    def test_setting_keys_are_unique_within_each_scope(self) -> None:
        from orgsyndb_web.models import Setting

        key = "batch_number_format"
        kl = make_user("kl", "KL")
        ae = make_user("ae", "AE")
        for user in (None, kl, ae):
            with self.subTest(user=user):
                Setting.objects.create(key=key, user=user, value="B-{n}")
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Setting.objects.create(key=key, user=user, value="C-{n}")
        for user in (None, kl):
            Setting.objects.create(key="another_setting", user=user,
                                   value="A-{n}")
        self.assertEqual(Setting.objects.filter(key=key).count(), 3)

    def test_personal_setting_history_names_the_editor(self) -> None:
        from orgsyndb_web.lab_settings import get_setting, set_setting

        key = "batch_number_format"
        kl = make_user("kl", "KL")
        ae = make_user("ae", "AE")
        personal = set_setting(key, "KL-{n}", user=kl, target_user=kl)
        updated = set_setting(key, "B-{n}", user=ae, target_user=kl)
        self.assertEqual(updated.pk, personal.pk)
        self.assertEqual(updated.user, kl)
        self.assertEqual(get_setting(key, user=kl), "B-{n}")
        self.assertCountEqual(
            updated.history.values_list("history_type", "value", "user_id",
                                        "history_user_id"),
            [("+", "KL-{n}", kl.pk, kl.pk), ("~", "B-{n}", kl.pk, ae.pk)])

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

    def test_flask_remainder_percent_default_override_and_validation(
            self) -> None:
        """Scenario: The flask remainder share, plus boundary and
        decimal-place checks."""
        from orgsyndb_web.lab_settings import get_setting, set_setting
        from orgsyndb_web.models import Setting

        key = "flask_remainder_percent"
        self.assertEqual(get_setting(key), "5")

        kl = make_user("kl", "KL")
        set_setting(key, "2.5", user=kl)
        self.assertEqual(get_setting(key), "2.5")
        stored = Setting.objects.get(key=key)
        self.assertCountEqual(
            stored.history.values_list("history_type", "value",
                                       "history_user_id"),
            [("+", "2.5", kl.pk)],
        )

        for valid in ("0", "100", "0.00", "12.34", "100.0"):
            with self.subTest(valid=valid):
                set_setting(key, valid, user=kl)
                self.assertEqual(get_setting(key), valid)

        set_setting(key, "2.5", user=kl)
        for invalid in ("-1", "101", "fünf", "1.234", "-0.01", "100.01", "",
                        " 5", "NaN", "inf"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValidationError):
                    set_setting(key, invalid)
                self.assertEqual(get_setting(key), "2.5")

    def test_setting_history_is_recorded_history(self) -> None:
        """Requirement: Setting keeps its history with RecordedHistory."""
        from datetime import timedelta

        from orgsyndb_web.lab_settings import set_setting
        from orgsyndb_web.models import Setting

        self.assertEqual(Setting.history.model._meta.ordering,
                         ("-history_id",))
        self.assertEqual(Setting.history.model._meta.get_latest_by,
                         "history_id")

        kl = make_user("kl", "KL")
        setting = set_setting("article_number_format", "A-{n:03d}", user=kl)
        first = setting.history.get()
        set_setting("article_number_format", "B-{n:03d}", user=kl)
        second = setting.history.order_by("-history_id").first()
        Setting.history.filter(history_id=second.history_id).update(
            history_date=first.history_date - timedelta(days=1))
        self.assertEqual(setting.history.first().history_id,
                         second.history_id)


class ConcurrentSettingsTests(TransactionTestCase):

    def assert_concurrent_first_writes(self, *, personal: bool) -> None:
        from orgsyndb_web.lab_settings import set_setting
        from orgsyndb_web.models import Setting

        if connection.vendor != "postgresql":
            self.skipTest("Concurrent first writes require PostgreSQL")
        key = "batch_number_format"
        kl = make_user("kl", "KL")
        ae = make_user("ae", "AE")
        target = kl if personal else None
        # Both writers must reach the insert before either creates the row.
        before_insert = Barrier(2, timeout=10)

        def wait_before_insert(sender: type[Setting], instance: Setting,
                               **kwargs: Any) -> None:
            if instance._state.adding and instance.key == key:
                before_insert.wait()

        def write(value: str, user: Any) -> int:
            try:
                return set_setting(key, value, user=user,
                                   target_user=target).pk
            finally:
                connections.close_all()

        pre_save.connect(wait_before_insert, sender=Setting)
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(write, "FIRST-{n}", kl)
                second = pool.submit(write, "SECOND-{n}", ae)
                ids = [first.result(timeout=15), second.result(timeout=15)]
        finally:
            pre_save.disconnect(wait_before_insert, sender=Setting)

        stored = Setting.objects.get(key=key)
        self.assertEqual(ids, [stored.pk, stored.pk])
        self.assertEqual(stored.user, target)
        self.assertCountEqual(
            stored.history.values_list("value", "history_user_id"),
            [("FIRST-{n}", kl.pk), ("SECOND-{n}", ae.pk)])
        self.assertEqual(stored.history.get(history_type="~").value,
                         stored.value)

    def test_concurrent_first_global_writes_keep_one_row(self) -> None:
        self.assert_concurrent_first_writes(personal=False)

    def test_concurrent_first_personal_writes_keep_one_row(self) -> None:
        self.assert_concurrent_first_writes(personal=True)
