"""A NUL in a group or chemical class filter is an unknown key."""

from . import make_group, make_substance, make_vessel, page
from .main_lists_support import row_keys
from .registry_support import REGISTRY, RegistryCase

INTERMEDIATES = "/inventory/intermediates/"
CHEMICALS = "/inventory/chemicals/"


class NullListFilterTests(RegistryCase):

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        make_vessel(cls.kl, substance=cls.records["acetophenone"])
        cls.chemical = make_substance(
            "Acetone", group=make_group("reagents"), classes=["ketones"])
        make_vessel(cls.kl, substance=cls.chemical, source="bought")

    def setUp(self) -> None:
        self.client.force_login(self.kl)
        self.client.raise_request_exception = False

    def assert_unknown_filter(self, url: str, field: str, key: str,
                              record: str) -> None:
        valid = self.client.get(f"{url}?{field}={key}")
        self.assertEqual(valid.status_code, 200)
        self.assertIn(record, row_keys(page(valid)))
        for value in ("%00", f"{key}%00"):
            with self.subTest(value=value):
                response = self.client.get(f"{url}?{field}={value}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(row_keys(page(response)), [])

    def test_registry_group_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            REGISTRY, "group", "intermediates",
            str(self.records["acetophenone"].pk))

    def test_registry_class_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            REGISTRY, "class", "aryl-ketones",
            str(self.records["acetophenone"].pk))

    def test_intermediates_class_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            INTERMEDIATES, "class", "aryl-ketones",
            str(self.records["acetophenone"].pk))

    def test_chemicals_group_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            CHEMICALS, "group", "reagents", str(self.chemical.pk))
