"""A NUL in a group or chemical class filter is an unknown ID."""

from . import demo_term, make_group, make_substance, make_vessel, page
from .main_lists_support import row_keys
from .registry_support import REGISTRY, RegistryCase

INTERMEDIATES = "/inventory/intermediates/"
CHEMICALS = "/inventory/chemicals/"


class NullListFilterTests(RegistryCase):

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        make_vessel(cls.kl, substance=cls.records["acetophenone"])
        cls.reagents = demo_term("groups", "Reagents")
        cls.chemical = make_substance(
            "Acetone", group=cls.reagents,
            classes=[demo_term("chemical-classes", "Ketones")])
        make_vessel(cls.kl, substance=cls.chemical, source="bought")

    def setUp(self) -> None:
        self.client.force_login(self.kl)
        self.client.raise_request_exception = False

    def assert_unknown_filter(self, url: str, field: str, term_id: str,
                              record: str) -> None:
        valid = self.client.get(f"{url}?{field}={term_id}")
        self.assertEqual(valid.status_code, 200)
        self.assertIn(record, row_keys(page(valid)))
        for value in ("%00", f"{term_id}%00"):
            with self.subTest(value=value):
                response = self.client.get(f"{url}?{field}={value}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(row_keys(page(response)), [])

    def test_registry_group_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            REGISTRY, "group", str(demo_term("groups", "Intermediates").pk),
            str(self.records["acetophenone"].pk))

    def test_registry_class_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            REGISTRY, "class",
            str(demo_term("chemical-classes", "Aryl ketones").pk),
            str(self.records["acetophenone"].pk))

    def test_intermediates_class_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            INTERMEDIATES, "class",
            str(demo_term("chemical-classes", "Aryl ketones").pk),
            str(self.records["acetophenone"].pk))

    def test_chemicals_group_filter_treats_nul_as_unknown(self) -> None:
        self.assert_unknown_filter(
            CHEMICALS, "group", str(self.reagents.pk), str(self.chemical.pk))
