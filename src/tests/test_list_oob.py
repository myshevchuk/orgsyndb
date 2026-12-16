"""Tests of the ``list_oob`` tag, which names the parts a main list's
requests morph out of band (web-app: Main lists)."""

from unittest import TestCase

from orgsyndb_web.templatetags.lab import list_oob


class ListOobTests(TestCase):
    def test_count_head_and_pane_come_first(self) -> None:
        self.assertEqual(
            list_oob("vessel-count", "filters"),
            "#vessel-count:outerMorph,#item-head:outerMorph,"
            "#item-detail:outerMorph,#filters:outerMorph")

    def test_without_extras_names_the_three_shared_parts(self) -> None:
        self.assertEqual(
            list_oob("note-count"),
            "#note-count:outerMorph,#item-head:outerMorph,"
            "#item-detail:outerMorph")
