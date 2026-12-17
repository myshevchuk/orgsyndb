"""Tests of the collection on the registry's pages: the procedures,
sequences and route tree beside a substance, the copy button, and the
list's filters (lab-registry: Registry pages)."""

from typing import Any

from django.test import TestCase, override_settings

from collection.models import Procedure

from . import Element, demo_substance, make_group, make_substance, page
from .demo_support import SeededCase
from .registry_support import REGISTRY, substance_url
from .widget_support import kv, title_of, widget, widget_grid, widgets


def titles(root: Element) -> list[str | None]:
    """The titles of the widgets of a page."""
    return [title_of(w) for w in widgets(root)]


def rows_under(root: Element, *title: str) -> list[dict[str, Element]]:
    """The body rows of the table of the widget titled TITLE, each as a
    mapping from column header to cell."""
    return widget_grid(widget(root, *title))[1]


def link(item: Element) -> tuple[str | None, str]:
    """The ``href`` and text of the first link of ITEM."""
    first = item.find("a")
    return first.get("href"), first.text()



def hrefs(cell: Element) -> list[str]:
    """The targets of the links in CELL, in order."""
    return [a.get("href") for a in cell.find_all("a")]

class SectionsTests(SeededCase):
    """Scenario: Procedures beside a substance."""

    def get(self, substance: Any) -> Element:
        response = self.client.get(substance_url(substance))
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_made_by_with_yield_and_badge(self) -> None:
        (row,) = rows_under(self.get(demo_substance("Acetylsalicylic acid")),
                            "Hergestellt nach")
        cell = row["Vorschrift"]
        self.assertEqual(hrefs(cell),
                         ["/procedures/OSDB-0002/"])
        self.assertEqual(cell.text(),
                         "OSDB-0002 Aspirin (Acetylsalicylsäure)")
        self.assertEqual(row["Ausbeute"].text(), "75 %")
        badge = row["Status"].find("span", cls="badge")
        self.assertEqual(badge.text(), "Entwurf")
        self.assertIn("badge--draft", badge.classes)

    def test_the_sequences(self) -> None:
        (row,) = rows_under(self.get(demo_substance("Acetylsalicylic acid")),
                            "Synthesewege")
        cell = row["Syntheseweg"]
        self.assertEqual(hrefs(cell),
                         ["/sequences/SEQ-0001/"])
        self.assertTrue(cell.text().startswith("SEQ-0001 "), cell.text())
        self.assertIn("Aspirin", cell.text())

    def test_the_route_tree(self) -> None:
        tree = widget(self.get(demo_substance("Acetylsalicylic acid")),
                      "Herstellungswege").find("ul", cls="route-tree")
        self.assertEqual(
            [a.get("href") for a in tree.find_all("a")
             if a.get("href", "").startswith("/procedures/")],
            ["/procedures/OSDB-0002/", "/procedures/OSDB-0001/"])
        (top,) = [li for li in tree.children
                  if isinstance(li, Element) and li.tag == "li"]
        self.assertIn("route-step", top.classes)
        self.assertIn("OSDB-0002", top.text())
        compounds = [li for li in top.find_all("li")
                     if "route-compound" in li.classes
                     and li.parent.parent is top]
        self.assertEqual([link(li) for li in compounds], [
            (substance_url(demo_substance("Salicylic acid")), "Salicylsäure"),
            (substance_url(demo_substance("Acetic anhydride")),
             "Essigsäureanhydrid")])
        inner = [li for li in compounds[0].find_all("li")
                 if "route-step" in li.classes]
        self.assertEqual(len(inner), 1)
        self.assertIn("OSDB-0001", inner[0].text())
        self.assertIn(" · 80 % · ", inner[0].text())
        self.assertFalse(top.find_all("span", cls="route-more"))

    def test_a_substance_made_and_used(self) -> None:
        root = self.get(demo_substance("Salicylic acid"))
        made = rows_under(root, "Hergestellt nach")
        self.assertEqual([hrefs(r["Vorschrift"]) for r in made],
                         [["/procedures/OSDB-0001/"]])
        self.assertTrue(made[0]["Vorschrift"].text().startswith("OSDB-0001 "))
        used = rows_under(root, "Verwendet in")
        self.assertEqual([hrefs(r["Vorschrift"]) for r in used],
                         [["/procedures/OSDB-0002/"]])
        self.assertTrue(used[0]["Vorschrift"].text().startswith("OSDB-0002 "))
        self.assertEqual(used[0]["Status"].find("span", cls="badge").text(),
                         "Entwurf")
        self.assertNotIn("Herstellungswege", titles(root))

    def test_an_entry_of_a_general_procedure(self) -> None:
        made = rows_under(self.get(demo_substance("1-(Biphenyl-4-yl)ethanol")),
                          "Hergestellt nach")
        self.assertEqual([hrefs(r["Vorschrift"]) for r in made],
                         [["/procedures/OSDB-0005/"],
                          ["/procedures/OSDB-0009/"]])
        self.assertTrue(
            made[0]["Vorschrift"].text().startswith("OSDB-0005 "))
        self.assertTrue(
            made[1]["Vorschrift"].text().startswith("OSDB-0009 "))
        self.assertEqual(made[0]["Ausbeute"].text(), "90 %")
        self.assertEqual(made[1]["Eintrag"].text(), "Eintrag 1")
        self.assertEqual(made[1]["Ausbeute"].text(), "90 %")

    def test_sections_without_items_are_left_out(self) -> None:
        lonely = make_substance("Lonely compound")
        shown = titles(self.get(lonely))
        for name in ("Hergestellt nach", "Verwendet in", "Synthesewege",
                     "Herstellungswege"):
            with self.subTest(section=name):
                self.assertNotIn(name, shown)

    def test_a_withdrawn_procedure_is_left_out(self) -> None:
        Procedure.objects.filter(key="OSDB-0002").update(withdrawn=True)
        shown = titles(self.get(demo_substance("Acetylsalicylic acid")))
        self.assertNotIn("Hergestellt nach", shown)
        self.assertNotIn("Herstellungswege", shown)

    def test_a_checked_procedure_shows_checked_badge_and_shown_title(
            self) -> None:
        """Requirement: Registry pages (shown title is its shown
        revision's title; badge is `Geprüft` when checked, even with a
        newer draft)."""
        from django.utils import timezone
        from .collection_support import make_revision
        proc = Procedure.objects.get(key="OSDB-0001")
        rev1 = proc.revisions.get(number=1)
        rev1.title = "Alt"
        rev1.checked_by = self.account("klehmann")
        rev1.checked_at = timezone.now()
        rev1.save()
        make_revision(proc, number=2, title="Neu")
        (row,) = rows_under(self.get(demo_substance("Salicylic acid")),
                            "Hergestellt nach")
        self.assertEqual(row["Vorschrift"].text(), "OSDB-0001 Alt")
        self.assertEqual(row["Status"].text(), "Geprüft")

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_english_texts(self) -> None:
        root = self.get(demo_substance("1-(Biphenyl-4-yl)ethanol"))
        for name in ("Made by", "Routes"):
            with self.subTest(section=name):
                self.assertIn(name, titles(root))
        made = rows_under(root, "Made by")
        self.assertEqual(made[1]["Entry"].text(), "entry 1")
        self.assertEqual(made[1]["Yield"].text(), "90 %")
        self.assertEqual(made[0]["Status"].find("span", cls="badge").text(),
                         "draft")
        self.assertIn("Used in",
                      titles(self.get(demo_substance("Salicylic acid"))))
        self.assertIn("Sequences",
                      titles(self.get(demo_substance("Acetylsalicylic acid"))))

    def test_the_copy_button(self) -> None:
        cell = kv(widget(self.get(demo_substance("Acetylsalicylic acid")),
                         "Verbindung"))["SMILES"]
        code = cell.find("code", attrs={"data-smiles": True})
        self.assertEqual(code.text(), "CC(=O)Oc1ccccc1C(=O)O")
        (button,) = cell.find_all("button",
                                  attrs={"data-copy-smiles": True})
        self.assertEqual((button.get("type"), button.text()),
                         ("button", "Kopieren"))
        self.assertIn("hidden", button.attrs)
        self.assertEqual(button.get("data-copied"), "Kopiert")
        self.assertEqual(button.get("data-selected"),
                         "Markiert: Strg+C drücken")
        self.assertIs(code.parent, button.parent)


class FilterTests(TestCase):
    """Scenario: Filters of the list."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.purchased = make_group("Purchased")
        cls.synthesised = make_group("Synthesised")
        cls.final = make_group("Final products", parent=cls.synthesised)
        cls.a = make_substance("a", group=cls.final)
        cls.b = make_substance("b", group=cls.synthesised)
        cls.c = make_substance("c", group=cls.purchased)

    def listed(self, query: str) -> list[str]:
        response = self.client.get(f"{REGISTRY}?{query}")
        self.assertEqual(response.status_code, 200)
        main = page(response).find("main")
        return sorted(a.get("href").rstrip("/").rsplit("/", 1)[1]
                      for row in main.find(id="item-rows").find_all("tr")
                      if row.get("data-item") is not None
                      for a in row.find_all("a"))

    def test_a_group_takes_the_groups_below(self) -> None:
        self.assertEqual(self.listed(f"group={self.synthesised.pk}"),
                         sorted([str(self.a.pk), str(self.b.pk)]))
        self.assertEqual(self.listed(f"group={self.final.pk}"),
                         [str(self.a.pk)])
        self.assertEqual(self.listed("group=nope"), [])
        self.assertEqual(self.listed("group=999999"), [])
        self.assertEqual(self.listed("group="),
                         sorted([str(self.a.pk), str(self.b.pk),
                                 str(self.c.pk)]))

    def test_a_class_takes_the_classes_below(self) -> None:
        from . import make_class
        carbonyl = make_class("Carbonyl compounds")
        ketones = make_class("Ketones", parent=carbonyl)
        d = make_substance("d", classes=[ketones])
        e = make_substance("e", classes=[carbonyl])
        self.assertEqual(self.listed(f"class={carbonyl.pk}"),
                         sorted([str(d.pk), str(e.pk)]))
        self.assertEqual(self.listed(f"class={ketones.pk}"), [str(d.pk)])
        self.assertEqual(self.listed("class=nope"), [])
        self.assertEqual(self.listed("class=999999"), [])

    def test_the_filters_and_the_search_narrow_together(self) -> None:
        self.assertEqual(self.listed(f"group={self.synthesised.pk}&q=a"),
                         [str(self.a.pk)])

    def test_the_form_keeps_its_values(self) -> None:
        response = self.client.get(
            f"{REGISTRY}?group={self.final.pk}&q=a")
        form = page(response).find("main").find("form")
        chosen = form.find("select", name="group").find(
            "option", attrs={"selected": True})
        self.assertEqual(chosen.get("value"), str(self.final.pk))
        self.assertEqual(form.find("input", name="q").get("value"), "a")

    def test_the_choices(self) -> None:
        form = page(self.client.get(REGISTRY)).find("main").find("form")
        labels = {select.get("name"):
                  select.parent.text().split()[0].rstrip(":")
                  for select in form.find_all("select")}
        self.assertEqual(labels, {"group": "Bestandsgruppe",
                                  "class": "Stoffklasse"})
        values = [o.get("value") for o in
                  form.find("select", name="group").find_all("option")]
        self.assertEqual(
            values,
            ["", str(self.purchased.pk), str(self.synthesised.pk),
             str(self.final.pk)])
