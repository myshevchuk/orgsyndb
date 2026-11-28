"""Static tests of what lab.css prints of widgets (web-app: Widgets,
printing a page from a browser)."""

import re
from pathlib import Path

from django.test import SimpleTestCase

from . import REPO

CSS = REPO / "webapp" / "orgsyndb_web" / "static" / "lab.css"
SITE_CSS = REPO / "site" / "assets" / "css" / "screen.css"


def balanced(text: str, start: int) -> tuple[str, int]:
    """The text inside the braces that open at or after ``start``, and
    the index after the closing brace."""
    opening = text.index("{", start)
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[opening + 1:index], index + 1
    raise AssertionError("unbalanced braces in lab.css")


def print_blocks(text: str) -> list[str]:
    """The contents of the stylesheet's ``@media print`` blocks."""
    blocks, position = [], 0
    for found in re.finditer(r"@media\s+print\s*\{", text):
        if found.start() < position:
            continue
        body, position = balanced(text, found.start())
        blocks.append(body)
    return blocks


def screen_blocks(text: str) -> list[str]:
    """The contents of the stylesheet's ``@media screen`` blocks."""
    blocks, position = [], 0
    for found in re.finditer(r"@media\s+screen\s*\{", text):
        if found.start() < position:
            continue
        body, position = balanced(text, found.start())
        blocks.append(body)
    return blocks


def rules(block: str) -> list[tuple[list[str], dict[str, str]]]:
    """The style rules directly in ``block``, each as its selectors,
    with white space made single and the space around ``>`` kept
    single, and its declarations."""
    found, position = [], 0
    block = re.sub(r"/\*.*?\*/", "", block, flags=re.DOTALL)
    while "{" in block[position:]:
        opening = block.index("{", position)
        selector = block[position:opening].strip()
        body, position = balanced(block, opening)
        if selector.startswith("@"):
            continue
        names = [re.sub(r"\s*>\s*", " > ", " ".join(one.split()))
                 for one in selector.split(",")]
        declarations = {}
        for declaration in body.split(";"):
            if ":" in declaration:
                name, value = declaration.split(":", 1)
                declarations[name.strip()] = " ".join(value.split())
        found.append((names, declarations))
    return found


class PrintRuleTests(SimpleTestCase):

    def printed(self) -> list[tuple[list[str], dict[str, str]]]:
        blocks = print_blocks(CSS.read_text(encoding="utf-8"))
        self.assertTrue(blocks, "lab.css has no @media print block")
        return [rule for block in blocks for rule in rules(block)]

    def declarations(self, selector: str) -> list[dict[str, str]]:
        return [declared for names, declared in self.printed()
                if selector in names]

    def test_a_closed_widget_prints_its_content(self) -> None:
        found = self.declarations("details.widget::details-content")
        self.assertTrue(found, "the print block has no rule for "
                        "details.widget::details-content")
        self.assertTrue(any(d.get("content-visibility") == "visible"
                            for d in found), found)

    def test_the_sort_buttons_print_so_that_the_headers_do(self) -> None:
        """print.css hides every button; the headers' buttons come back."""
        found = self.declarations("th > button.sort-header")
        self.assertTrue(found, "the print block has no rule for "
                        "th > button.sort-header")
        shown = [d for d in found if d.get("display", "none") != "none"]
        self.assertTrue(shown, f"no rule shows the buttons: {found}")

    def test_main_table_text_cells_wrap_on_paper(self) -> None:
        """print-layout "Wide tables": only number cells keep one line."""
        found = self.declarations(".main-table td:not(.num):not(.number)")
        self.assertTrue(any(d.get("white-space") == "normal"
                            for d in found), found)


class ScreenOnlyLayoutTests(SimpleTestCase):
    """A layout grid for the screen leaves the print layout alone."""

    def test_the_item_grid_is_a_grid_on_the_screen_only(self) -> None:
        text = CSS.read_text(encoding="utf-8")
        for names, declarations in rules(text):
            if ".item-grid" in names:
                with self.subTest(selectors=names):
                    self.assertNotEqual(declarations.get("display"), "grid")


class SubstanceLayoutTests(SimpleTestCase):
    """The substance page's grid is for the screen, and the page's
    structure figure has no rule of its own outside its widget."""

    def test_the_substance_grid_is_a_grid_on_the_screen_only(self) -> None:
        text = CSS.read_text(encoding="utf-8")
        for names, declarations in rules(text):
            if ".substance-grid" in names:
                with self.subTest(selectors=names):
                    self.assertNotEqual(declarations.get("display"), "grid")
        shown = [declarations for block in screen_blocks(text)
                 for names, declarations in rules(block)
                 if ".substance-grid" in names]
        self.assertTrue(any(d.get("display") == "grid" for d in shown),
                        f"no @media screen rule sets .substance-grid "
                        f"to display: grid: {shown}")

    def test_no_rule_styles_a_figure_directly_in_main(self) -> None:
        text = re.sub(r"/\*.*?\*/", "",
                      CSS.read_text(encoding="utf-8"), flags=re.DOTALL)
        self.assertIsNone(re.search(r"main\s*>\s*\.structure", text))


class OverviewLayoutTests(SimpleTestCase):
    """The overview's grid is for the screen, and the rules of the
    overview's former markup are gone."""

    def test_the_overview_grid_is_a_grid_on_the_screen_only(self) -> None:
        text = CSS.read_text(encoding="utf-8")
        for names, declarations in rules(text):
            if ".overview-grid" in names:
                with self.subTest(selectors=names):
                    self.assertNotEqual(declarations.get("display"), "grid")
        shown = [declarations for block in screen_blocks(text)
                 for names, declarations in rules(block)
                 if ".overview-grid" in names]
        self.assertTrue(any(d.get("display") == "grid" for d in shown),
                        f"no @media screen rule sets .overview-grid "
                        f"to display: grid: {shown}")

    def test_no_rule_styles_the_former_overview_markup(self) -> None:
        text = re.sub(r"/\*.*?\*/", "",
                      CSS.read_text(encoding="utf-8"), flags=re.DOTALL)
        for name in (".overview-part", ".overview-stock", ".overview-next",
                     ".overview-months", ".lab-figures", ".overview-list",
                     ".deliveries-chart figcaption"):
            with self.subTest(selector=name):
                self.assertNotIn(name, text)


def stripped(path: Path) -> str:
    """The stylesheet at PATH without its comments."""
    return re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"),
                  flags=re.DOTALL)


class PlanningLayoutTests(SimpleTestCase):
    """The rules of the planning page's former markup are gone: its grid,
    its list widget, its inspector and its filter buttons."""

    def test_no_rule_styles_the_former_planning_markup(self) -> None:
        text = stripped(CSS)
        for name in (".lab-parameters", ".planning-cell", ".planning-grid",
                     ".planning-list", ".planning-inspector",
                     ".planning-block", ".planning-filter",
                     ".planning-select", ".planning-table",
                     ".planning-status", ".planning-no-match"):
            with self.subTest(selector=name):
                self.assertNotIn(name, text)


class TableStyleTests(SimpleTestCase):
    """Two table styles, ``main-table`` and ``aux-table`` (web-app: Main
    lists, "Table styles")."""

    REMOVED = ("inventory-table", "item-table", "task-table",
               "widget-table", "detail-table", "planning-table")

    def test_both_styles_have_their_rules(self) -> None:
        text = stripped(CSS)
        for name in (".main-table", ".aux-table"):
            with self.subTest(selector=name):
                self.assertRegex(text, rf"(?<![\w-]){re.escape(name)}\b")

    def test_the_main_table_has_a_strong_modifier_and_no_fill_one(
            self) -> None:
        text = stripped(CSS)
        self.assertRegex(text, r"\.col-strong\b")
        for name in (".col-fill", ".col-note"):
            with self.subTest(selector=name):
                self.assertNotRegex(text, rf"{re.escape(name)}\b")

    def test_the_removed_table_classes_are_styled_no_more(self) -> None:
        text = stripped(CSS)
        for name in self.REMOVED:
            with self.subTest(selector=name):
                self.assertNotRegex(text, rf"(?<![\w-]){name}\b")

    def test_no_rule_names_the_movements_table_by_its_id(self) -> None:
        self.assertNotIn("#movements", stripped(CSS))

    def test_the_key_value_table_and_the_sort_button_stay_in_the_lab(
            self) -> None:
        text = stripped(CSS)
        self.assertRegex(text, r"(?<![\w-])\.kv-table\b")
        self.assertRegex(text, r"button\.sort-header")

    def test_the_site_stylesheet_holds_no_lab_table_rules(self) -> None:
        text = stripped(SITE_CSS)
        for name in (".widget-table", ".kv-table", "sort-header"):
            with self.subTest(selector=name):
                self.assertNotIn(name, text)

    def test_the_sort_buttons_print_so_that_the_headers_do(self) -> None:
        """The print rule for the headers' buttons outlives the table
        classes it once sat beside."""
        text = stripped(CSS)
        self.assertRegex(text, r"th\s*>\s*button\.sort-header")


class SplitStyleTests(SimpleTestCase):
    """The split element's rules: the golden ratio, the screen, the
    paper, and the families of rules the split replaces (web-app: Main
    lists; design: split layouts)."""

    REMOVED = (".item-layout", ".split-detail-", ".split-vessel-",
               ".split-movements-", ".detail-figures", ".detail-location",
               ".detail-lots")

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.text = stripped(CSS)

    def rule_bodies(self) -> list[tuple[str, str]]:
        """Each style rule of the stylesheet, inside at-rules or not, as
        its selector and its body."""
        return [(" ".join(found.group(1).split()), found.group(2))
                for found in re.finditer(r"([^{}]+)\{([^{}]*)\}", self.text)
                if not found.group(1).strip().startswith("@")]

    def tracks(self, major: str, axis: str) -> list[str]:
        """The values of ``grid-template-<axis>`` in the rules for a split
        whose larger side is MAJOR, with ``minmax(0, x)`` read as ``x``."""
        found = []
        for selector, body in self.rule_bodies():
            if ".split" not in selector or not re.search(
                    rf"\[data-major=[\"']?{major}[\"']?\]", selector):
                continue
            for value in re.findall(
                    rf"grid-template-{axis}\s*:\s*([^;}}]+)", body):
                value = re.sub(r"minmax\(\s*0(?:px)?\s*,\s*([^)]+)\)",
                               r"\1", value)
                found.append(" ".join(value.split()))
        return found

    def test_no_rule_names_the_removed_layouts(self) -> None:
        for name in self.REMOVED:
            with self.subTest(name=name):
                self.assertNotIn(name, self.text)

    def test_the_larger_side_takes_the_golden_ratio(self) -> None:
        for axis in ("rows", "columns"):
            for major, wanted in (("first", "1.618fr 1fr"),
                                  ("second", "1fr 1.618fr")):
                with self.subTest(axis=axis, major=major):
                    self.assertIn(wanted, self.tracks(major, axis))

    def test_the_split_is_a_grid_on_the_screen_only(self) -> None:
        for names, declarations in rules(self.text):
            if any(name.startswith(".split") for name in names):
                with self.subTest(selectors=names):
                    self.assertNotEqual(declarations.get("display"), "grid")
        shown = [declarations for block in screen_blocks(self.text)
                 for names, declarations in rules(block)
                 if any(name.startswith(".split") for name in names)]
        self.assertTrue(any(d.get("display") == "grid" for d in shown),
                        f"no @media screen rule makes a split a grid: "
                        f"{shown}")

    def test_the_panes_stay_off_paper(self) -> None:
        """The details pane of a main list does not print: it is hidden
        outside the screen rules that show it."""
        hidden = [declarations for names, declarations
                  in rules(self.text)
                  if "#item-detail" in names
                  and declarations.get("display") == "none"]
        self.assertTrue(hidden, "no rule hides #item-detail on paper")


WIDE = re.compile(r"@media\s+(?:screen\s+and\s+)?\(\s*min-width\s*:\s*"
                  r"56\.25rem\s*\)\s*\{")
LENGTH = re.compile(r"(\d*\.?\d+)(px|rem|em)?")


def wide_blocks(text: str) -> list[str]:
    """The contents of the stylesheet's blocks for windows of at least
    900 px, ``@media (min-width: 56.25rem)``."""
    blocks, position = [], 0
    for found in WIDE.finditer(text):
        if found.start() < position:
            continue
        body, position = balanced(text, found.start())
        blocks.append(body)
    return blocks


def declared(found: list[tuple[list[str], dict[str, str]]],
             selector: str) -> list[dict[str, str]]:
    """The declarations of the rules in FOUND that name SELECTOR."""
    return [declarations for names, declarations in found
            if selector in names]


def pixels(value: str) -> float | None:
    """VALUE, a length in px, rem or em or a bare number, in px, or None
    when it is anything else, such as a percentage."""
    match = LENGTH.fullmatch(value.strip())
    if match is None:
        return None
    return float(match.group(1)) * (16 if match.group(2) in ("rem", "em")
                                    else 1)


class MenuBandStyleTests(SimpleTestCase):
    """The menu band's rules (lab-menu design: The menu band, Filters as
    single controls, One header height): fixed heights from 900 px, the
    square count badge, and the rules of the old markup gone."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.text = stripped(CSS)

    def test_the_band_rows_have_fixed_heights_from_900_px(self) -> None:
        wide = [rule for block in wide_blocks(self.text)
                for rule in rules(block)]
        for selector in (".menu-band__top", ".menu-band__tools"):
            with self.subTest(selector=selector):
                heights = [d["height"] for d in declared(wide, selector)
                           if "height" in d]
                self.assertTrue(heights, f"no rule of the 900 px block "
                                f"gives {selector} a height")
                for height in heights:
                    self.assertIsNotNone(pixels(height), height)
                    self.assertGreater(pixels(height), 0)

    def test_the_band_rows_may_wrap_below_900_px(self) -> None:
        for selector in (".menu-band__top", ".menu-band__tools"):
            with self.subTest(selector=selector):
                found = declared(rules(self.text), selector)
                self.assertTrue(found, f"no rule styles {selector}")
                self.assertEqual([d["height"] for d in found
                                  if "height" in d], [])

    def test_the_count_is_a_muted_number_without_a_frame(self) -> None:
        """The owner's badge style A: a muted number beside the tab's
        label, with neither border nor fill, on every tab."""
        found = declared(rules(self.text), ".menu-count")
        found += [d for block in screen_blocks(self.text)
                  for d in declared(rules(block), ".menu-count")]
        self.assertTrue(found, "no rule styles .menu-count")
        merged = {name: value for d in found for name, value in d.items()}
        for name in ("border", "border-width", "background",
                     "background-color"):
            with self.subTest(declaration=name):
                self.assertIn(merged.get(name, "none").split(" ")[0],
                              ("none", "0", "transparent"), merged)
        self.assertEqual(merged.get("color"), "var(--muted)", merged)

    def test_no_rule_styles_the_old_tabs_layers_or_popover(self) -> None:
        for name in (".section-tabs", ".lab-layers", ".lab-layer-count",
                     "more-filters"):
            with self.subTest(name=name):
                self.assertFalse(name in self.text,
                                 f"lab.css still names {name}")
