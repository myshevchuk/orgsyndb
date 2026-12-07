"""Fixtures and helpers shared by the tests of the main lists (web-app:
Main lists).

The table ``MAIN_LISTS`` states each of the thirteen lists as that
requirement does: its path, its columns by key, its default order, its
details endpoint and its view cookie. Nothing here imports Django.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qsl, quote, unquote, urlsplit

from . import Element

HTMX = {"HTTP_HX_REQUEST": "true"}
LAB = "/lab/"


@dataclass(frozen=True)
class MainList:
    """A main list as the requirement "Main lists" states it.

    KEYS are its columns in the order of the table; UNSORTED the keys
    of those that do not sort; DEFAULT the key of the default column and
    DESCENDING whether it runs descending; COOKIE the name of the view
    cookie and OPENS the view the list opens in without one; DETAILS
    gives the path of the details of the record whose key is its
    argument; COUNT the id of the element that shows the list's count;
    STRONG the keys of the columns whose header and cells are bold, the
    column that names the record first; CAPPED the key of the column
    whose cells hold a name that the screen cuts and a ``title`` shows
    whole, empty for a list without one.
    """

    name: str
    path: str
    keys: tuple[str, ...]
    default: str
    cookie: str
    details: Callable[[str], str]
    count: str
    unsorted: frozenset[str] = frozenset()
    descending: bool = False
    opens: str = "table"
    searches: tuple[str, ...] = ("q",)
    strong: tuple[str, ...] = ()
    capped: str = ""

    @property
    def sorted_keys(self) -> list[str]:
        """The keys of the columns that sort."""
        return [key for key in self.keys if key not in self.unsorted]

    @property
    def layout(self) -> tuple[str, str]:
        """The direction of the outer split and the side that is larger
        by default: the delivery list side by side with the pane larger,
        every other list stacked with the table larger."""
        if self.name == "delivery":
            return "columns", "second"
        return "rows", "first"


def _under(prefix: str, suffix: str = "") -> Callable[[str], str]:
    return lambda key: f"{prefix}{key}/{suffix}"


MAIN_LISTS: dict[str, MainList] = {spec.name: spec for spec in (
    MainList(
        "item", "/lab/inventory/end-products/",
        ("number", "name", "category", "container", "stock", "mean_year",
         "this_year", "coverage", "place", "bulk"),
        "category", "item-list-view",
        _under("/lab/inventory/items/", "detail/"), "item-count",
        strong=("name", "container"), capped="name"),
    MainList(
        "bulk", "/lab/inventory/end-products/bulk/",
        ("article", "vessel", "batch", "source", "amount", "location",
         "date", "fills"),
        "article", "bulk-list-view",
        _under("/lab/inventory/end-products/bulk/"), "bulk-count",
        unsorted=frozenset({"fills"}), strong=("article", "amount"),
        capped="article"),
    MainList(
        "article", "/lab/inventory/end-products/articles/",
        ("number", "name", "category", "introduced", "first_delivery"),
        "number", "article-list-view",
        _under("/lab/inventory/end-products/articles/"), "article-count",
        strong=("name",), capped="name"),
    MainList(
        "delivery", "/lab/inventory/deliveries/",
        ("number", "date", "recipient", "lines"),
        "date", "delivery-list-view",
        _under("/lab/inventory/deliveries/", "detail/"), "note-count",
        descending=True, strong=("number", "recipient")),
    MainList(
        "intermediate", "/lab/inventory/intermediates/",
        ("substance", "amount", "vessels", "location", "source", "age"),
        "substance", "intermediate-list-view",
        _under("/lab/inventory/intermediates/"), "category-count",
        strong=("substance", "amount"), capped="substance"),
    MainList(
        "chemical", "/lab/inventory/chemicals/",
        ("substance", "group", "amount", "vessels", "location",
         "suppliers", "opened"),
        "substance", "chemical-list-view",
        _under("/lab/inventory/chemicals/"), "category-count",
        strong=("substance", "amount"), capped="substance"),
    MainList(
        "batch", "/lab/inventory/batches/",
        ("batch", "name", "article", "source", "notebook", "date",
         "yield", "stock"),
        "date", "batch-list-view",
        _under("/lab/inventory/batches/", "detail/"), "batch-count",
        descending=True, strong=("name", "stock"), capped="name"),
    MainList(
        "vessel", "/lab/inventory/vessels/",
        ("vessel", "name", "kind", "batch", "source", "amount", "location",
         "date"),
        "name", "vessel-list-view",
        _under("/lab/inventory/vessels/", "detail/"), "vessel-count",
        searches=(), strong=("name", "amount")),
    MainList(
        "planning", "/lab/planning/",
        ("article", "runway", "synthesis", "start", "priority", "tasks",
         "actions"),
        "start", "planning-list-view",
        lambda number: f"/lab/planning/{number}/detail/", "planning-count",
        unsorted=frozenset({"actions"}), opens="details", searches=(),
        strong=("article", "start"), capped="article"),
    MainList(
        "task", "/lab/tasks/",
        ("number", "product", "priority", "assignee", "started", "ended",
         "progress", "batch", "report", "qc", "state"),
        "priority", "task-list-view",
        _under("/lab/tasks/", "detail/"), "task-counts",
        strong=("product", "priority"), capped="product"),
    MainList(
        "substance", "/lab/registry/",
        ("name", "short_name", "group", "classes", "formula",
         "molar_mass"),
        "name", "substance-list-view",
        _under("/lab/registry/substances/", "detail/"),
        "substance-count", strong=("name", "formula"), capped="name"),
    MainList(
        "procedure", "/lab/procedures/",
        ("id", "title", "reaction_type", "project", "products",
         "revision", "date", "state"),
        "id", "procedure-list-view",
        _under("/lab/procedures/", "detail/"), "procedure-counts",
        strong=("title", "state"), capped="title"),
    MainList(
        "sequence", "/lab/sequences/",
        ("id", "title", "target", "steps", "state"),
        "id", "sequence-list-view",
        _under("/lab/sequences/", "detail/"), "sequence-counts",
        strong=("title", "state"), capped="title"),
)}

BY_PATH = {spec.path: spec for spec in MAIN_LISTS.values()}


def main_tables(root: Element) -> list[Element]:
    """Every table of the page that carries the class ``main-table``."""
    return root.find_all("table", cls="main-table")


def in_detail_pane(node: Element) -> bool:
    """Whether NODE lies in the details pane ``#item-detail``."""
    found = node.parent
    while found is not None:
        if found.get("id") == "item-detail":
            return True
        found = found.parent
    return False


def lot_tables(root: Element) -> list[Element]:
    """The tables of ROOT that carry ``main-table`` and lie in the
    details pane: the lot tables of the category lists."""
    return [grid for grid in main_tables(root) if in_detail_pane(grid)]


def main_table(root: Element) -> Element:
    """The one table of the page's list that carries ``main-table``,
    leaving out the lot tables in its details pane."""
    found = [grid for grid in main_tables(root)
             if not in_detail_pane(grid)]
    assert len(found) == 1, f"{len(found)} list tables carry main-table"
    return found[0]


def outer_split(root: Element) -> Element | None:
    """The outer split of a main list, the one ``div.split--outer``
    that holds the list's table and its details pane; None when the
    page has none."""
    found = root.find_all("div", cls="split--outer")
    assert len(found) <= 1, f"{len(found)} outer splits"
    return found[0] if found else None


def must_outer_split(root: Element) -> Element:
    """The outer split of the page ROOT; fail when it has none."""
    found = outer_split(root)
    assert found is not None, "the page has no outer split"
    return found


def split_panes(split: Element) -> list[Element]:
    """The ``div.split__pane`` children of the split SPLIT, in order."""
    return [child for child in split.children
            if isinstance(child, Element) and child.tag == "div"
            and "split__pane" in child.classes]


def has_ancestor_class(node: Element, cls: str) -> Element | None:
    """The nearest ancestor of NODE that carries the class CLS."""
    found = node.parent
    while found is not None:
        if cls in found.classes:
            return found
        found = found.parent
    return None


def lot_rows(root: Element) -> list[Element]:
    """The rows of ``#lot-rows``, the body of a category list's lot
    table, that carry ``data-item``; fail when the page has none."""
    body = root.find(id="lot-rows")
    assert body is not None, "the page has no #lot-rows"
    return [tr for tr in body.find_all("tr") if "data-item" in tr.attrs]


def lot_keys(root: Element) -> list[str]:
    """The ``data-item`` of every lot row, in page order."""
    return [tr.get("data-item") for tr in lot_rows(root)]


def lot_marked(root: Element) -> list[str]:
    """The ``data-item`` of every lot row that carries ``aria-current``."""
    return [tr.get("data-item") for tr in lot_rows(root)
            if tr.get("aria-current") == "true"]


def lot_pane(root: Element) -> Element:
    """The lot's details ``#lot-detail`` of the page or fragment ROOT;
    fail when it holds none."""
    found = root.find(id="lot-detail")
    assert found is not None, "the page has no #lot-detail"
    return found


def pane_head(scope: Element) -> Element | None:
    """The ``header.pane-head`` of the details pane SCOPE."""
    return scope.find("header", cls="pane-head")


def pane_widgets(scope: Element) -> list[Element]:
    """The widgets in the details pane SCOPE, nested ones included."""
    return scope.find_all(cls="widget")


def head_cells(root: Element) -> list[Element]:
    """The header cells of the main table, in the row of ``#item-head``,
    which is the table's ``thead`` or a row in it."""
    head = root.find(id="item-head")
    assert head is not None, "the page has no #item-head"
    return head.find_all("th")


def body_rows(root: Element) -> list[Element]:
    """The rows of ``#item-rows`` that carry ``data-item``."""
    body = root.find(id="item-rows")
    assert body is not None, "the page has no #item-rows"
    return [tr for tr in body.find_all("tr") if "data-item" in tr.attrs]


def row_keys(root: Element) -> list[str]:
    """The ``data-item`` of every record row, in page order."""
    return [tr.get("data-item") for tr in body_rows(root)]


def pane(root: Element) -> Element | None:
    """The details pane ``#item-detail`` of the page or of a fragment."""
    return root.find(id="item-detail")


def marked(root: Element) -> list[str]:
    """The ``data-item`` of every row that carries ``aria-current``."""
    return [tr.get("data-item") for tr in body_rows(root)
            if tr.get("aria-current") == "true"]


def aria_sorts(root: Element) -> list[str | None]:
    """The ``aria-sort`` of every header cell of the main table."""
    return [th.get("aria-sort") for th in head_cells(root)]


def query_of(href: str) -> dict[str, list[str]]:
    """The query of HREF as a mapping of lists, keeping blanks."""
    found: dict[str, list[str]] = {}
    for name, value in parse_qsl(urlsplit(href).query,
                                 keep_blank_values=True):
        found.setdefault(name, []).append(value)
    return found


def path_of(href: str) -> str:
    """The decoded path of HREF."""
    return unquote(urlsplit(href).path)


def encoded(number: str) -> str:
    """NUMBER as one path segment, as a planning row's ``hx-get`` has
    it."""
    return quote(number, safe="")


def hidden_fields(root: Element) -> dict[str, str]:
    """The hidden fields of the page's filter form ``#filters`` by name,
    the last of a name winning."""
    form = root.find("form", id="filters")
    assert form is not None, "the page has no form #filters"
    return {found.get("name"): found.get("value")
            for found in form.find_all("input", type="hidden")}



def cells(row: Element) -> list[Element]:
    """The cells of ROW."""
    return [cell for cell in row.children
            if isinstance(cell, Element) and cell.tag in ("td", "th")]



def texts_of_links(scope: Element) -> dict[str, str]:
    """The addresses of the links in SCOPE by their text, without an
    arrow that ends it, as ``Gefäßseite öffnen →`` is read; of two links
    with one text, the first."""
    found: dict[str, str] = {}
    for link in scope.find_all("a"):
        found.setdefault(link.text().removesuffix("→").strip(),
                         link.get("href", ""))
    return found



def headers_of(grid: Element) -> list[str]:
    """The header texts of the table GRID, from its first row, without
    the notes in ``small``."""
    row = next(tr for tr in grid.find_all("tr")
               if tr.closest("table") is grid)
    return [cell.text(lambda node: node.tag == "small")
            for cell in row.find_all(("th", "td"))
            if cell.closest("tr") is row]


def body_of(grid: Element) -> list[Element]:
    """The rows of the table GRID outside its ``thead`` that hold a
    ``td``."""
    return [tr for tr in grid.find_all("tr")
            if tr.closest("table") is grid
            and tr.closest("thead") is None
            and any(isinstance(c, Element) and c.tag == "td"
                    for c in tr.children)]


def is_sortable(grid: Element) -> bool:
    """Whether GRID is marked ``data-sortable``, binds the script's
    sorting to itself and carries an ``id``."""
    return ("data-sortable" in grid.attrs
            and "sortable-table" in (grid.get("data-controller")
                                     or "").split()
            and bool(grid.get("id")))


def record_tables(scope: Element) -> list[Element]:
    """The tables in SCOPE that are not key-value tables: those that
    list records."""
    return [grid for grid in scope.find_all("table")
            if "kv-table" not in grid.classes]


def lists_records(grid: Element) -> bool:
    """Whether the table GRID lists records one per row: it is neither a
    key-value table, nor a consumption table, whose rows are headed by
    row headers, nor a change history, whose rows of one save share
    cells."""
    return not ("kv-table" in grid.classes
                or grid.find("th", attrs={"scope": "row"}) is not None
                or grid.find(("td", "th"), attrs={"rowspan": True})
                is not None
                or in_history(grid))


def in_history(grid: Element) -> bool:
    """Whether the table GRID is the table of a change history widget,
    titled ``Änderungen`` or ``History``."""
    node = grid.parent
    while node is not None:
        if "widget" in node.classes:
            head = node.find(cls="widget__head")
            title = head.find(("h2", "h3")) if head is not None else None
            return title is not None and any(
                name in title.text() for name in ("Änderungen", "History"))
        node = node.parent
    return False


# The id of the lot table in the details of a category list, the one
# table of a pane that is a main table.
LOT_TABLE = "category-lots"


def unsorted_reasons(scope: Element) -> list[str]:
    """What keeps each table in SCOPE that lists records one per row from
    being client-sortable (web-app: Widgets), as a message each; empty
    when every such table is sortable, unique by its ``id``, and an
    auxiliary table, or a main table when it is the lot table
    ``LOT_TABLE`` of a category list."""
    found = []
    ids: dict[str, int] = {}
    for grid in scope.find_all("table"):
        if grid.get("id"):
            ids[grid.get("id")] = ids.get(grid.get("id"), 0) + 1
    for grid in scope.find_all("table"):
        if not lists_records(grid):
            continue
        name = grid.get("id") or "<no id>"
        wanted = "main-table" if name == LOT_TABLE else "aux-table"
        if wanted not in grid.classes or len(
                grid.classes & {"main-table", "aux-table"}) != 1:
            found.append(f"{name}: not only a {wanted}")
        if not is_sortable(grid):
            found.append(f"{name}: not sortable")
        if ids.get(grid.get("id"), 0) > 1:
            found.append(f"{name}: id not unique")
    return found


def must_pane(root: Element) -> Element:
    """The details pane ``#item-detail`` of the page or fragment ROOT;
    fail when it holds none."""
    found = root.find(id="item-detail")
    assert found is not None, "the page has no #item-detail"
    return found


def heading_of(scope: Element) -> Element:
    """The first heading of SCOPE, an ``h2`` or ``h3``; fail when it
    holds none."""
    found = scope.find(("h2", "h3"))
    assert found is not None, "the pane has no heading"
    return found


def link_in(scope: Element) -> Element:
    """The first link in SCOPE; fail when it holds none."""
    found = scope.find("a")
    assert found is not None, f"{scope.text()!r} holds no link"
    return found


def row_for(root: Element, key: str) -> Element:
    """The row of ``#item-rows`` whose ``data-item`` is KEY; fail when
    there is none."""
    found = [tr for tr in body_rows(root) if tr.get("data-item") == key]
    assert len(found) == 1, f"{len(found)} rows hold the record {key}"
    return found[0]


def replaced(case: Any, response: Any) -> str:
    """The ``HX-Replace-Url`` of RESPONSE, which must be a success that
    sets it."""
    case.assertEqual(response.status_code, 200)
    case.assertIn("HX-Replace-Url", response)
    return response["HX-Replace-Url"]


def head_of(root: Element) -> Element:
    """The header ``#item-head`` of the page's main table; fail when it
    holds none."""
    found = root.find(id="item-head")
    assert found is not None, "the page has no #item-head"
    return found


def rows_of(root: Element) -> Element:
    """The body ``#item-rows`` of the page's main table; fail when it
    holds none."""
    found = root.find(id="item-rows")
    assert found is not None, "the page has no #item-rows"
    return found


def key_number(key: str | None) -> Decimal:
    """The number the sort key KEY holds; fail when the cell has no key
    or it is no number."""
    assert key not in (None, ""), "the cell has no sort key"
    assert re.fullmatch(r"-?\d+(?:[.,]\d+)?", key), f"{key!r} is no number"
    return Decimal(key.replace(",", "."))


PROJECTED_MARKS = ("hochgerechnet aus dem laufenden Jahr",
                   "projected from the current year")


def projected_marks(root: Element) -> list[str]:
    """What marks a figure of ROOT as projected: each element that
    carries the class ``projected`` or a ``title`` that explains the
    mark, and each of the mark's texts shown on the page, in either
    language. Empty when the page shows no such mark."""
    found = [f"<{node.tag}> {sorted(node.classes)}"
             for node in root.walk()
             if "projected" in node.classes
             or any(text in (node.get("title") or "")
                    for text in PROJECTED_MARKS)]
    found += [text for text in PROJECTED_MARKS if text in root.text()]
    return found


def filter_name(control: Element) -> str:
    """The name of the filter whose control CONTROL is: the text of the
    ``label.filter-control`` around it without the control's own text,
    without a trailing colon."""
    label = control.parent
    while label is not None and "filter-control" not in label.classes:
        label = label.parent
    assert label is not None, f"{control.get('name')} is in no filter-control"
    return label.text(lambda node: node is control).rstrip(": ")


def unframed_controls(form: Element) -> list[str]:
    """The controls of the filter form FORM that are not the single
    controls of the menu band (lab-menu: Filters as single controls):
    each select that is not inside a ``label.filter-control`` that holds
    the filter's name outside the select, each check box that is not
    inside a ``label.filter-chip``, and each search field that has no
    accessible name. Empty when every control is one."""
    found = []
    for select in form.find_all("select"):
        label = select.parent
        while label is not None and "filter-control" not in label.classes:
            label = label.parent
        if label is None or label.tag != "label" or not label.text(
                lambda node: node is select):
            found.append(f"select {select.get('name')}")
    for box in form.find_all("input", type="checkbox"):
        label = box.parent
        if (label is None or label.tag != "label"
                or "filter-chip" not in label.classes):
            found.append(f"checkbox {box.get('name')}")
    for search in form.find_all("input", type="search"):
        label = search.parent
        if not (search.get("aria-label")
                or (label is not None and label.tag == "label"
                    and label.text())):
            found.append(f"search {search.get('name')}")
    return found


def strong_columns(root: Element) -> tuple[list[str], list[str]]:
    """The texts of the headers of the main table that carry
    ``col-strong``, and the texts of the headers of the columns whose
    cells in the body all carry it."""
    names = [th.text(lambda node: node.tag == "small")
             for th in head_cells(root)]
    rows = [cells(row) for row in body_rows(root)]
    heads = [name for name, th in zip(names, head_cells(root))
             if "col-strong" in th.classes]
    found = [name for index, name in enumerate(names)
             if rows and all("col-strong" in row[index].classes
                             for row in rows)]
    return heads, found


# ---------------------------------------------------------------------------
# The menu band (lab-menu design: The menu band)

ITEMS = "/lab/inventory/end-products/"
BULK = "/lab/inventory/end-products/bulk/"
ARTICLES = "/lab/inventory/end-products/articles/"
DELIVERIES = "/lab/inventory/deliveries/"
INTERMEDIATES = "/lab/inventory/intermediates/"
CHEMICALS = "/lab/inventory/chemicals/"
BATCHES = "/lab/inventory/batches/"
VESSELS = "/lab/inventory/vessels/"
PLANNING = "/lab/planning/"
TASKS = "/lab/tasks/"
PROCEDURES = "/lab/procedures/"
SEQUENCES = "/lab/sequences/"
SUBSTANCES = "/lab/registry/"

# Each section of the band: the label of its ``nav.menu-tabs`` and its
# tabs by label and address, in order, in German and in English.
SECTIONS: dict[str, dict[str, tuple[str, list[tuple[str, str]]]]] = {
    "de": {
        "synthesis": ("Synthese", [("Planung", PLANNING),
                                   ("Aufgaben", TASKS)]),
        "procedures": ("Vorschriften", [("Vorschriften", PROCEDURES),
                                        ("Synthesewege", SEQUENCES)]),
        "end": ("Endprodukte", [("Gebinde", ITEMS), ("Bulk", BULK),
                                ("Artikel", ARTICLES),
                                ("Lieferungen", DELIVERIES)]),
        "lab": ("Laborlager", [("Zwischenprodukte", INTERMEDIATES),
                               ("Handelschemikalien", CHEMICALS),
                               ("Chargen", BATCHES),
                               ("Alle Gefäße", VESSELS)]),
        "substances": ("Substanzen", [("Substanzen", SUBSTANCES)]),
    },
    "en": {
        "synthesis": ("Synthesis", [("Planning", PLANNING),
                                    ("Tasks", TASKS)]),
        "procedures": ("Procedures", [("Procedures", PROCEDURES),
                                      ("Sequences", SEQUENCES)]),
        "end": ("End products", [("Containers", ITEMS), ("Bulk", BULK),
                                 ("Articles", ARTICLES),
                                 ("Deliveries", DELIVERIES)]),
        "lab": ("Lab stock", [("Intermediates", INTERMEDIATES),
                              ("Commercial chemicals", CHEMICALS),
                              ("Batches", BATCHES),
                              ("All vessels", VESSELS)]),
        "substances": ("Substances", [("Substances", SUBSTANCES)]),
    },
}
# The section of each main list.
SECTION_OF = {"item": "end", "bulk": "end", "article": "end",
              "delivery": "end",
              "intermediate": "lab", "chemical": "lab", "batch": "lab",
              "vessel": "lab", "planning": "synthesis",
              "task": "synthesis", "substance": "substances",
              "procedure": "procedures", "sequence": "procedures"}
# The text of each list's hidden ``h1``, in German and in English.
HEADINGS = {
    "de": {"item": "Endprodukte", "bulk": "Endprodukte",
           "article": "Endprodukte", "delivery": "Endprodukte",
           "intermediate": "Zwischenprodukte",
           "chemical": "Handelschemikalien", "batch": "Chargen",
           "vessel": "Gefäße", "planning": "Planung", "task": "Aufgaben",
           "substance": "Substanzen", "procedure": "Vorschriften",
           "sequence": "Synthesewege"},
    "en": {"item": "End products", "bulk": "End products",
           "article": "End products", "delivery": "End products",
           "intermediate": "Intermediates",
           "chemical": "Commercial chemicals", "batch": "Batches",
           "vessel": "Vessels", "planning": "Planning", "task": "Tasks",
           "substance": "Substances", "procedure": "Procedures",
           "sequence": "Sequences"},
}
# The primary actions a signed-in user sees in the band, by list, in
# German and in English; a list that has none is left out.
ACTIONS = {
    "de": {"item": ["Auswahl abgeben", "Neues Gebinde"],
           "bulk": ["Neues Gefäß"], "article": ["Neuer Artikel"],
           "delivery": ["Neuer Lieferschein"],
           "intermediate": ["Neue Charge"], "chemical": ["Wareneingang"],
           "batch": ["Neue Charge"], "vessel": ["Neues Gefäß"],
           "task": ["Neue Aufgabe"], "substance": ["Neue Substanz"],
           "procedure": ["Neue Vorschrift"],
           "sequence": ["Neuer Syntheseweg"]},
    "en": {"item": ["Deliver selection", "New item"],
           "bulk": ["New vessel"], "article": ["New article"],
           "delivery": ["New delivery note"],
           "intermediate": ["New batch"], "chemical": ["Goods receipt"],
           "batch": ["New batch"], "vessel": ["New vessel"],
           "task": ["New task"], "substance": ["New substance"],
           "procedure": ["New procedure"],
           "sequence": ["New sequence"]},
}
# A request that narrows each list: it lists fewer rows than the list
# without filters, which the demo data set gives every list.
NARROWING = {"item": "?q=zzzz", "bulk": "?q=zzzz", "article": "?q=zzzz",
             "delivery": "?q=zzzz",
             "intermediate": "?q=zzzz", "chemical": "?q=zzzz",
             "batch": "?q=zzzz", "vessel": "?flask=1",
             "planning": "?show=late", "task": "?q=zzzz",
             "substance": "?q=zzzz", "procedure": "?q=zzzz",
             "sequence": "?q=zzzz"}
# The lists that have a search field.
SEARCHED = ("item", "bulk", "article", "delivery", "intermediate", "chemical",
            "batch", "task", "substance", "procedure", "sequence")


def band(root: Element) -> Element:
    """The one ``div.menu-band`` of the page ROOT; fail when it has none
    or several."""
    found = root.find_all("div", cls="menu-band")
    assert len(found) == 1, f"{len(found)} menu bands"
    return found[0]


def band_part(root: Element, name: str) -> Element:
    """The one ``div.menu-band__<name>`` of the page ROOT's band."""
    found = band(root).find_all("div", cls=f"menu-band__{name}")
    assert len(found) == 1, f"{len(found)} menu-band__{name}"
    return found[0]


def band_nav(root: Element) -> Element:
    """The one ``nav.menu-tabs`` of the page ROOT's band."""
    found = band(root).find_all("nav", cls="menu-tabs")
    assert len(found) == 1, f"{len(found)} nav.menu-tabs"
    return found[0]


def count_of(tab: Element) -> int:
    """The number in the ``span.menu-count`` of the tab TAB."""
    badges = tab.find_all("span", cls="menu-count")
    assert len(badges) == 1, f"{tab.text()!r} holds {len(badges)} badges"
    assert re.fullmatch(r"\d+", badges[0].text()), badges[0].text()
    return int(badges[0].text())


def tab_label(tab: Element) -> str:
    """The label of the tab TAB without its count."""
    return tab.text(lambda node: "menu-count" in node.classes)


def band_tabs(root: Element) -> list[tuple[str, str, int, str | None]]:
    """The tabs of the band of ROOT in order, each as its label, its
    address, its count and its ``aria-current``."""
    return [(tab_label(tab), path_of(tab.get("href") or ""), count_of(tab),
             tab.get("aria-current"))
            for tab in band_nav(root).find_all("a")]


def band_controls(root: Element) -> list[Element]:
    """The controls of the band's tools in page order: the selects, the
    search fields, the check boxes and the radio buttons, without the
    hidden fields."""
    return [node for node in band_part(root, "tools").walk()
            if node.tag == "select"
            or node.tag == "input" and node.get("type") not in (
                "hidden", "submit")]


def band_actions(root: Element) -> list[Element]:
    """The links and buttons of the band's action part, in order."""
    return band_part(root, "actions").find_all(("a", "button"))
