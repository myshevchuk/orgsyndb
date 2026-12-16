"""Static tests of what lab.css prints of widgets (web-app: Widgets,
printing a page from a browser)."""

import re
from pathlib import Path

from django.test import SimpleTestCase

from . import SRC

CSS = SRC / "orgsyndb_web" / "static" / "lab.css"
SITE_CSS = (SRC / "orgsyndb_web" / "static" / "site"
            / "screen.css")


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


def column_width_classes() -> set[str]:
    """The classes that give main-table columns an explicit screen width."""
    text = CSS.read_text(encoding="utf-8")
    return {match[1] for block in screen_blocks(text)
            for names, declarations in rules(block)
            if re.fullmatch(r"\d*\.?\d+rem|calc\(\d+ \* var\(--col\)\)",
                            declarations.get("width", ""))
            for selector in names
            if (match := re.search(r"(?:^|[ >])col\.([\w-]+)$", selector))}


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
        for tag in ("th", "td"):
            found = self.declarations(
                f".main-table {tag}:not(.num):not(.number)")
            with self.subTest(tag=tag):
                self.assertTrue(any(d.get("white-space") == "normal"
                                    for d in found), found)

    def test_main_tables_print_with_auto_layout_and_natural_widths(
            self) -> None:
        tables = {".main-table", "table.main-table", "table"}
        for selectors, declarations in self.printed():
            with self.subTest(selectors=selectors):
                if tables.intersection(selectors):
                    self.assertEqual(declarations.get("table-layout", "auto"),
                                     "auto")
                    self.assertNotIn("min-width", declarations)
                if any(re.search(r"(?:^|[ >])col(?=$|[.\s:#\[])", selector)
                       for selector in selectors):
                    self.assertFalse({"width", "min-width", "max-width"}
                                     & declarations.keys())


class RecordLayoutTests(SimpleTestCase):
    """The record pages' grid is for the screen, so a record prints in
    one column."""

    def test_the_record_grid_is_a_grid_on_the_screen_only(self) -> None:
        text = CSS.read_text(encoding="utf-8")
        for names, declarations in rules(text):
            if ".record-grid" in names:
                with self.subTest(selectors=names):
                    self.assertNotEqual(declarations.get("display"), "grid")
        shown = [declarations for block in screen_blocks(text)
                 for names, declarations in rules(block)
                 if ".record-grid" in names]
        self.assertTrue(any(d.get("display") == "grid" for d in shown),
                        f"no @media screen rule sets .record-grid "
                        f"to display: grid: {shown}")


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

def stripped(path: Path) -> str:
    """The stylesheet at PATH without its comments."""
    return re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"),
                  flags=re.DOTALL)


class PlanningLayoutTests(SimpleTestCase):
    """The rules of the planning page's former markup are gone: its grid,
    its list widget, its inspector and its filter buttons."""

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


class StylesheetWaveCleanupTests(SimpleTestCase):
    """Regression checks for Wave 0.4 and 0.5 stylesheet fixes."""

    def test_dark_scheme_blocks_are_screen_only(self) -> None:
        text = stripped(CSS)
        self.assertNotRegex(
            text, r"@media\s*\(\s*prefers-color-scheme\s*:\s*dark\s*\)")

    def test_record_table_scroll_resets_scrollbar_gutter(self) -> None:
        text = stripped(CSS)
        found = [declarations for block in screen_blocks(text)
                 for names, declarations in rules(block)
                 if "body.lab-frame .record-body .table-scroll" in names]
        self.assertTrue(
            any(d.get("scrollbar-gutter") == "auto" for d in found), found)

    def test_lab_button_sm_and_menu_caret_spacing(self) -> None:
        text = stripped(CSS)
        parsed = rules(text)
        sm = declared(parsed, ".lab-button--sm")
        self.assertTrue(any("--button-height" in d
                            and "--button-font-size" in d for d in sm), sm)
        caret = declared(parsed, ".lab-menu-button::after")
        self.assertTrue(
            any("margin-inline-start" in d for d in caret), caret)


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
