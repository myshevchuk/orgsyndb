"""End-product item list, detail, page, consumption, and item form views."""

import bisect
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import date
from functools import cached_property, partial
from typing import Any
from urllib.parse import quote, urlencode

from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.formats import localize_input
from django.utils.text import capfirst
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, pgettext_lazy
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory import bookings
from inventory.chart import chart, quarters_shown
from inventory.figures import (Bulk, Consumption, ConsumptionBatch, bulk,
                               consumption, containers_from, molar_mass,
                               proposed_amount, vessels_by_substance)
from inventory.forms import (ConsumptionForm, CorrectionForm, FillForm,
                             ItemEditForm, ItemForm, ReversalForm,
                             preview_clean)
from inventory.history import history_entries
from inventory.models import (FACTOR, LEVEL_ORDER, ArticleCategory, Item,
                              Level, Movement, StoragePlace, Vessel, plain)
from inventory.previews import (PreviewLine, fill_preview,
                                item_correction_preview, item_stock_states)
from inventory.statistics import Statistics, statistics
from inventory.summaries import natural
from inventory.views.common import (ITEM_SPLIT_COOKIE, LIST, VIEW_COOKIE,
                                    article_url, consumption_url, end_products,
                                    item_url, offered_places, open_vessels,
                                    place_subtree_ids)
from orgsyndb_web.dialogs import (dialog_auto_id, fix_choice, fixes_choices,
                                  form_page, form_view, is_subdialog,
                                  render_form, saved)
from orgsyndb_web.lists import (SortOrder, SortColumn, clean_choice,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, pairs_sort_key, parse_positive_int,
                                pick_selected, sort_value, split_major,
                                split_share)
from planning import plan
from vocabulary.models import term_id


@dataclass(frozen=True)
class Row:
    """An item of the item list with its consumption, its bulk and the
    statistics of its details.
    LOCATION_LABEL and PLACE_LABEL are the text of the storage cells.
    HEAT_MEAN and HEAT_YEAR are the classes of the heat of its mean per
    year and of its current year's consumption, empty without one;
    CATEGORY_START tells whether it is the first row of its category
    after another category's; TINT is the number, 1 to CATEGORY_TINTS,
    of its category's tint, 0 without a category; and SAME_ARTICLE
    tells whether the row before it is of the same article."""

    item: Item
    figures: Consumption
    bulk: Bulk
    statistics: Statistics
    location_label: str
    place_label: str
    heat_mean: str = ""
    heat_year: str = ""
    category_start: bool = False
    tint: int = 0
    same_article: bool = False

    def searched(self) -> str:
        """The text the list's search looks in, folded for a comparison
        regardless of case: the article number, category labels and note,
        and the substance's names and short name."""
        item = self.item
        substance = item.substance
        cat = item.category
        return "\n".join([item.article_number or "",
                          cat.label if cat else "",
                          cat.label_de if cat else "",
                          item.note, substance.name,
                          substance.name_de,
                          substance.short_name]).casefold()


def container_code(item: Item) -> str:
    """The value that names ITEM's container size in the list's filter:
    the size without trailing zeros and the unit's code, as ``2.5 mg``
    or ``10 umol``."""
    return f"{plain(item.size)} {item.unit}"


def place_root(place: StoragePlace) -> StoragePlace:
    """Return the top-level storage location of PLACE."""
    while place.parent_id is not None:
        place = place.parent
    return place


def place_sub_path(place: StoragePlace) -> str:
    """Return the labels below PLACE's top-level location joined by ›.

    Return an empty string when PLACE is itself the top-level location.
    """
    labels = []
    while place.parent_id is not None:
        labels.append(place.shown_label)
        place = place.parent
    return " › ".join(reversed(labels))


def item_place_label(place: StoragePlace | None, show_location: bool) -> str:
    """Return the compartment and box label for PLACE.

    A top-level place shows its label only when SHOW_LOCATION is false.
    A missing place returns an empty string.
    """
    if place is None:
        return ""
    if place.parent_id is None and not show_location:
        return place.shown_label
    return place_sub_path(place)


def location_subtree_ids(value: str) -> set[int]:
    """Return the IDs at or below the top-level location named by VALUE.

    Return an empty set when VALUE does not name a top-level location.
    """
    return place_subtree_ids(value, root_only=True)


@dataclass(frozen=True)
class ColumnSpec:
    """A column of the item list as the model defines it. KEY is its
    sort key, LABEL its heading and UNIT the text beneath it, both lazy
    strings of the active language, UNIT possibly holding ``%(year)s``
    for the current year. NUMERIC tells whether it right-aligns its
    numbers, STRONG whether it carries ``col-strong``. VALUE gives the
    value that orders a row when the list is sorted by the column, None
    for a row without one. WIDTH is the screen width in rem, or None
    for a column that takes the available space."""

    key: str
    label: Any
    unit: Any
    numeric: bool
    value: Callable[[Row], Any]
    strong: bool = False
    width: int | None = None


COLUMN_MODEL: tuple[ColumnSpec, ...] = (
    ColumnSpec("number", gettext_lazy("Article no."), "", False,
               lambda row: sort_value(row.item.article_number), width=7),
    ColumnSpec("name", gettext_lazy("Name"), "", False,
               lambda row: sort_value(row.item.name), strong=True),
    ColumnSpec("category", gettext_lazy("Category"), "", False,
               lambda row: sort_value(
                   row.item.category.shown_label if row.item.category
                   else ""), width=8),
    ColumnSpec("container", gettext_lazy("Container"), "", True,
               lambda row: row.item.container_order(), strong=True, width=6),
    ColumnSpec("stock", gettext_lazy("Stock"), gettext_lazy("containers"),
               True,
               lambda row: (LEVEL_ORDER[row.figures.level],
                            row.figures.coverage is None,
                            row.figures.coverage or 0), width=5),
    ColumnSpec("mean_year", gettext_lazy("Mean per year"),
               gettext_lazy("containers / year"), True,
               lambda row: row.figures.mean_year, width=7),
    ColumnSpec("this_year", pgettext_lazy("item list", "Delivered"),
               gettext_lazy("%(year)s · containers"), True,
               lambda row: row.figures.this_year, width=7),
    ColumnSpec("coverage", gettext_lazy("Coverage"),
               gettext_lazy("quarters"), True,
               lambda row: row.figures.coverage, width=6),
    ColumnSpec("location", gettext_lazy("Storage location"), "", False,
               lambda row: sort_value(row.location_label), width=9),
    ColumnSpec("place", gettext_lazy("Compartment / Box"), "", False,
               lambda row: sort_value(row.place_label), width=10),
    ColumnSpec("bulk", gettext_lazy("Bulk"), "", False,
               lambda row: pairs_sort_key(row.bulk.amounts), width=7),
)
DEFAULT_SORT = "category"
FILTERS = ("q", "category", "stock", "container", "location", "place")
TIES = ("number", "container")


def active_columns(show_location: bool) -> tuple[ColumnSpec, ...]:
    """Return the item-list columns for the current storage layout."""
    return tuple(spec for spec in COLUMN_MODEL
                 if show_location or spec.key != "location")


@dataclass(frozen=True)
class ItemFilters:
    """The item list's filter values and resolved sort order.

    Q is the search text, CATEGORY an article category ID, and CONTAINER
    a size and unit as ``container_code`` gives them. STOCK is a stock
    level or empty. LOCATION names a top-level storage location and
    PLACE any storage place. Each admits items at or below that place.
    """

    order: SortOrder
    q: str = ""
    category: str = ""
    stock: str = ""
    container: str = ""
    location: str = ""
    place: str = ""

    @cached_property
    def category_id(self) -> int | None:
        """Return the requested category ID, or None for invalid input."""
        return term_id(self.category)

    @property
    def sort(self) -> str:
        """The active sort column key."""
        return self.order.key

    @property
    def descending(self) -> bool:
        """Whether the active sort order is descending."""
        return self.order.descending

    @classmethod
    def from_query(cls, query: Mapping[str, str],
                   specs: tuple[ColumnSpec, ...]) -> "ItemFilters":
        """Return the filters and sort order from QUERY for columns SPECS."""
        given = {name: query.get(name, "").strip() for name in FILTERS}
        given["stock"] = clean_choice(given["stock"], Level.values)
        return cls(
            **given,
            order=SortOrder.from_query(query, [
                SortColumn(spec.key, spec.label, spec.value) for spec in specs
            ], DEFAULT_SORT),
        )

    @property
    def active(self) -> bool:
        """Whether any filter is in force."""
        return any(getattr(self, name) for name in FILTERS)

    def filter_pairs(self) -> list[tuple[str, str]]:
        """Return the active filter query pairs in canonical order."""
        return [(name, getattr(self, name)) for name in FILTERS
                if getattr(self, name)]

    def admits(self, row: Row, place_ids: set[int] | None) -> bool:
        """Return whether ROW matches the filters and the place IDs.

        PLACE_IDS is the set admitted by the applicable storage filters,
        or None if every place and items without a place are admitted.
        """
        item = row.item
        return ((place_ids is None or item.place_id in place_ids)
                and (not self.category
                     or (self.category_id is not None
                         and item.article.category_id == self.category_id))
                and (not self.container
                     or container_code(item) == self.container)
                and (not self.stock or row.figures.level == self.stock)
                and (not self.q or self.q.casefold() in row.searched()))

    def canonical_query(self, filtered: bool = True,
                        selected: str = "") -> str:
        """Return the canonical query string with active filters when
        FILTERED, non-default order, and SELECTED when given."""
        pairs = self.filter_pairs() if filtered else []
        pairs.extend(self.order.pairs())
        if selected:
            pairs.append(("selected", selected))
        return f"?{urlencode(pairs)}" if pairs else ""

    def ordered(self, rows: list[Row]) -> list[Row]:
        """ROWS, given in the default order, in the order in force: by
        the sort key's value, reversed when descending, rows without one
        after the others; ties keep their order."""
        return self.order.ordered(rows)


@dataclass(frozen=True)
class Column:
    """A column of the item list as a page shows it: the SPEC that
    defines it, its LABEL and UNIT in the active language, the HREF its
    header links to, and ARIA_SORT, ``ascending`` or ``descending`` for
    the column in force, else empty."""

    spec: ColumnSpec
    label: str
    unit: str
    href: str
    aria_sort: str

    @property
    def key(self) -> str:
        """The column's sort key."""
        return self.spec.key

    @property
    def numeric(self) -> bool:
        """Whether the column right-aligns its numbers."""
        return self.spec.numeric

    @property
    def classes(self) -> str:
        """The classes of the column's header and cells: ``col-`` and
        its key, ``number`` for a numeric column and ``col-strong`` for
        a bold column."""
        return " ".join([f"col-{self.key}",
                         *(["number"] if self.numeric else []),
                         *(["col-strong"] if self.spec.strong else [])])


def columns(specs: tuple[ColumnSpec, ...], filters: ItemFilters, year: int,
            selected: str = "",
            ) -> list[Column]:
    """Return the columns SPECS for FILTERS in YEAR.

    Each header links to its next sort direction and names SELECTED
    when an item is selected.
    """
    filter_pairs = filters.filter_pairs()
    return [Column(
        spec=spec, label=str(spec.label),
        unit=str(spec.unit) % {"year": year},
        href=LIST + filters.order.link(spec.key, filter_pairs, selected),
        aria_sort=filters.order.aria_sort(spec.key),
    ) for spec in specs]


def order_text(filters: ItemFilters) -> str:
    """The order FILTERS put the list in, in words: the sorting column
    and the columns that break its ties, each ascending or
    descending."""
    labels = {spec.key: str(spec.label) for spec in COLUMN_MODEL}
    rest = ", ".join(labels[key] for key in TIES if key != filters.sort)
    if filters.descending:
        return _("%(column)s descending, %(rest)s ascending") % {
            "column": labels[filters.sort], "rest": rest}
    return _("%(columns)s ascending") % {
        "columns": ", ".join([labels[filters.sort], rest])}


def heat(value: Any, positives: list[Any]) -> str:
    """The heat class of VALUE among POSITIVES, the values above zero of
    its kind across the inventory in ascending order: ``heat-<n>`` with
    n = 1 + 5B // N, B the values below it and N their number; empty
    for a value of zero or none."""
    if value is None or value <= 0:
        return ""
    below = bisect.bisect_left(positives, value)
    return f"heat-{1 + 5 * below // len(positives)}"


def heated(rows: list[Row]) -> list[Row]:
    """ROWS with the heats of their means per year and of their current
    year's consumption, each counted over ROWS."""
    means = sorted(row.figures.mean_year for row in rows
                   if row.figures.mean_year is not None
                   and row.figures.mean_year > 0)
    years = sorted(row.figures.this_year for row in rows
                   if row.figures.this_year > 0)
    return [replace(row, heat_mean=heat(row.figures.mean_year, means),
                    heat_year=heat(row.figures.this_year, years))
            for row in rows]


def by_category(rows: list[Row]) -> list[Row]:
    """ROWS, each whose category differs from that of the row before
    marked as starting a category."""
    return [replace(row, category_start=bool(
        index and row.item.article.category_id
        != rows[index - 1].item.article.category_id))
        for index, row in enumerate(rows)]


CATEGORY_TINTS = 6


def grouped(rows: list[Row], categories: list[ArticleCategory]) -> list[Row]:
    """ROWS, each with the tint of its category, the category's place
    in CATEGORIES counted from 1 and taken modulo CATEGORY_TINTS, and
    marked when the row before it is of the same article."""
    tints = {category.pk: index % CATEGORY_TINTS + 1
             for index, category in enumerate(categories)}
    return [replace(row, tint=tints.get(row.item.article.category_id, 0),
                    same_article=bool(
                        index and row.item.article_id
                        == rows[index - 1].item.article_id))
            for index, row in enumerate(rows)]


@dataclass(frozen=True)
class StockEntry:
    """An entry of the stock menu: its LEVEL, empty for every level, its
    LABEL and MEANING, the COUNT of items it lists, the HREF of the list
    it chooses, and whether it is CURRENT."""

    level: str
    label: str
    meaning: str
    count: int
    href: str
    current: bool


MEANINGS = {
    Level.OUT: gettext_lazy("no container left"),
    Level.CRITICAL: gettext_lazy("below half the mean per quarter"),
    Level.LOW: gettext_lazy("below the mean per quarter"),
    Level.WATCH: gettext_lazy("below twice the mean per quarter"),
    Level.OK: gettext_lazy("at least twice the mean per quarter"),
    Level.UNDELIVERED: gettext_lazy("no consumption yet"),
    Level.DORMANT: gettext_lazy(
        "set aside, or nothing delivered this year or last"),
}


def stock_menu(rows: list[Row], filters: ItemFilters, selected: str,
               place_ids: set[int] | None) -> list[StockEntry]:
    """The stock menu's entries: every level, then each level in urgency
    order, each counting the items of ROWS that every filter of FILTERS
    but the level admits, using PLACE_IDS for the storage filters, and
    linking to the list with those filters,
    the order in force, its level and the item SELECTED, an id, unless
    that is empty."""
    others = replace(filters, stock="")
    counts = Counter(row.figures.level for row in rows
                     if others.admits(row, place_ids))

    def entry(level: str, label: str, meaning: str, count: int
              ) -> StockEntry:
        return StockEntry(
            level=level, label=label, meaning=meaning, count=count,
            href=LIST + replace(filters, stock=level).canonical_query(
                selected=selected),
            current=filters.stock == level)

    return [entry("", _("All stock statuses"), "", counts.total()),
            *(entry(level, capfirst(str(level.label)), str(MEANINGS[level]),
                    counts[level]) for level in Level)]


def row_of(item: Item, today: date, vessels: list[Vessel],
           figures: Consumption | None = None, *,
           show_location: bool = False) -> Row:
    """Return ITEM's row as of TODAY, with bulk from open VESSELS.

    Use FIGURES when provided. The place label reflects whether the
    table shows a separate location column. Heat classes are empty.
    """
    if figures is None:
        figures = consumption(item, today)
    return Row(
        item=item, figures=figures, bulk=bulk(item, vessels),
        statistics=statistics(figures, today),
        location_label=(place_root(item.place).shown_label
                        if item.place is not None else ""),
        place_label=item_place_label(item.place, show_location),
    )


@vary_on_cookie
@vary_on_headers("HX-Request")
def item_list(request: HttpRequest) -> HttpResponse:
    """List the items the query's filters select, with their figures,
    heats and bulk, in the order the query names, in the view the cookie
    ``item-list-view`` remembers, ``details`` or else ``table``. The
    item that ``selected`` names among those listed, else the first one
    listed, is the selected one: its row is marked and its details
    shown, and the list's own links and its filter form name it. The
    answer varies with the cookies."""
    today = timezone.localdate()
    items = sorted(Item.objects.with_substance(), key=Item.sort_key)
    root_ids = {place_root(item.place).pk for item in items if item.place}
    show_location = (len(root_ids) > 1
                     or bool(request.GET.get("location", "").strip()))
    specs = active_columns(show_location)
    filters = ItemFilters.from_query(request.GET, specs)
    location_ids = (location_subtree_ids(filters.location)
                    if filters.location else None)
    place_ids = place_subtree_ids(filters.place) if filters.place else None
    if location_ids and place_ids and location_ids.isdisjoint(place_ids):
        filters = replace(filters, place="")
        place_ids = None
    if location_ids is not None:
        place_ids = (location_ids if place_ids is None
                     else location_ids & place_ids)

    by_substance = vessels_by_substance(open_vessels())
    batch = ConsumptionBatch.load(items)
    rows = heated([
        row_of(item, today, by_substance.get(item.article_id, []),
               batch.consumption(item, today), show_location=show_location)
        for item in items])
    shown = filters.ordered([row for row in rows
                             if filters.admits(row, place_ids)])
    if filters.sort == "category":
        shown = by_category(shown)
    in_use_categories = sorted(
        {item.category for item in items if item.category is not None},
        key=lambda cat: (natural(cat.shown_label), cat.pk))
    shown = grouped(shown, in_use_categories)
    containers = {container_code(item): item.container for item in
                  sorted(items, key=Item.container_order)}
    locations = offered_places(
        (place_root(row.item.place) for row in rows
         if row.item.place is not None and filters.admits(row, None)),
        filters.location,
    ) if show_location else []
    place_candidates = [row.item.place for row in rows
                        if row.item.place is not None
                        and filters.admits(row, location_ids)]
    direct_root_ids = {place.pk for place in place_candidates
                       if place.parent_id is None}
    places = offered_places(
        place_candidates, filters.place,
        include=lambda place: (place.parent_id is not None
                               or (not show_location
                                   and place.pk in direct_root_ids)),
        label=(partial(item_place_label, show_location=False)
               if not show_location or filters.location else None),
    )
    chosen, selected = pick_selected(
        shown, request.GET.get("selected", ""), lambda row: row.item.pk)
    menu = stock_menu(rows, filters, selected, place_ids)
    response = render(request, "inventory/item_list.html", {
        "rows": shown,
        "chosen": chosen,
        "selected": selected,
        "view": list_view(request, VIEW_COOKIE),
        "major": split_major(request, ITEM_SPLIT_COOKIE, "first"),
        "share": split_share(request, VIEW_COOKIE),
        "total": len(rows),
        "filters": filters,
        "columns": columns(specs, filters, today.year, selected),
        "order": order_text(filters),
        "sort_order": filters.order,
        "reset": LIST + filters.canonical_query(filtered=False,
                                                selected=selected),
        "categories": in_use_categories,
        "containers": list(containers.items()),
        "show_location": show_location,
        "locations": locations,
        "places": places,
        "stock_menu": menu,
        "stock_choice": next(entry for entry in menu if entry.current),
        "heats": [f"heat-{n}" for n in range(1, 6)],
        "today": today,
        "section": end_products(LIST),
    })
    return htmx_list_push_url(
        request, response,
        LIST + filters.canonical_query(selected=selected))


@vary_on_headers("HX-Request", "HX-Current-URL")
def item_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer an htmx request (``HX-Request: true``) with the details of
    the item PK alone, and any other request with a redirect to the list
    with ``selected`` naming the item. Answer 404 for an unknown ID."""
    item = get_object_or_404(Item.objects.with_substance(), pk=pk)

    def detail_context() -> dict[str, Any]:
        today = timezone.localdate()
        return {
            "chosen": row_of(item, today, open_vessels(item)),
            "today": today,
        }

    return htmx_detail_or_redirect(
        request, LIST, item.pk, "inventory/item_list.html#detail",
        detail_context)


@dataclass(frozen=True)
class LedgerRow:
    """A movement as a ledger shows it: whether it is reversed, and
    whether it may still be reversed."""

    movement: Movement
    reversed: bool
    reversible: bool


@dataclass(frozen=True)
class QuarterRow:
    """A quarter of the chart's table: its entered value, ``stored``
    telling whether there is one, its deliveries and their sum, its own
    use, and the path of the consumption form if the table offers one."""

    year: int
    quarter: int
    entered: int
    delivered: int
    total: int
    own_use: int
    stored: bool = False
    href: str | None = None


def consumption_section(item: Item, today: date, links: bool,
                        figures: Consumption | None = None
                        ) -> dict[str, Any]:
    """Return the context of the template ``inventory/consumption.html``
    for ITEM as of TODAY: ``figures``, its consumption (see
    ``inventory.figures.consumption``), ``chart``, and ``quarters``, a
    ``QuarterRow`` for each quarter the chart draws, with ``links``
    telling whether any row has a link.

    A row has the path of the consumption form for its quarter when
    LINKS is true, the item has an article number, the quarter has begun
    and the item has no line of a historical delivery note in it that is
    not reversed; the quarter then takes an entered value (see
    ``bookings.enter_consumption``).
    """
    if figures is None:
        figures = consumption(item, today)
    open_for_links = links and item.article_number is not None
    held = bookings.held_quarters(item) if open_for_links else set()
    rows = []
    for year, quarter in quarters_shown(today.year):
        key = (year, quarter)
        takes = (open_for_links and bookings.has_begun(year, quarter, today)
                 and key not in held)
        rows.append(QuarterRow(
            year=year, quarter=quarter,
            entered=figures.entered.get(key, 0),
            delivered=figures.delivered.get(key, 0),
            own_use=figures.own_use.get(key, 0),
            total=figures.total(key), stored=key in figures.entered,
            href=consumption_url(item, year, quarter) if takes else None))
    return {"figures": figures, "chart": chart(figures, today.year),
            "quarters": rows, "links": any(row.href for row in rows)}


def item_page(request: HttpRequest, pk: int) -> HttpResponse:
    """Show the item PK with its figures, containers by batch, chart,
    movements, bulk, forecast and history; answer 404 for an unknown
    ID. The back link leads to the item's article page.

    The containers by batch are the shares above zero: ``stocks`` those
    of a batch, and ``unknown`` the containers of unknown batch.
    """
    item = get_object_or_404(Item.objects.with_substance(), pk=pk)
    today = timezone.localdate()
    movements = item.movements.select_related(
        "user", "delivery_note__recipient", "recipient", "reversal",
        "batch").order_by("-id")
    ledger = []
    for movement in movements:
        done = hasattr(movement, "reversal")
        ledger.append(LedgerRow(movement=movement, reversed=done,
                                reversible=movement.reversible
                                and not done))
    mass = molar_mass(item)
    found = plan.article(item.article_number, today) \
        if item.article_number is not None else None
    entry = found.entry(item) if found else None
    vessels = open_vessels(item)
    held = [stock for stock in item.stocks.select_related("batch")
            if stock.quantity]
    return render(request, "inventory/item_page.html", {
        "item": item,
        "article_url": article_url(item.article),
        "today": today,
        "stocks": [stock for stock in held if stock.batch_id is not None],
        "unknown": sum(stock.quantity for stock in held
                       if stock.batch_id is None),
        **consumption_section(item, today, request.user.is_authenticated,
                              figures=entry.figures if entry else None),
        "ledger": ledger,
        "vessels": [(vessel, containers_from(vessel, item, mass))
                    for vessel in vessels],
        "bulk": bulk(item, vessels),
        "forecast": found,
        "entry": entry,
        "history": history_entries(item),
    })


@form_view
@vary_on_headers("HX-Target")
def item_new(request: HttpRequest) -> HttpResponse:
    """Create an item of an existing article with its opening count.

    The article query parameter selects a choice when it matches one;
    with ``fixed=1`` it fixes the article and its batches.
    """
    subdialog_url = None
    if not is_subdialog(request):
        next_path = quote(request.get_full_path(), safe="")
        subdialog_url = f"{LIST}new-article/?next={next_path}"
    form = ItemForm(
        request.POST if request.method == "POST" else None,
        initial={"article": request.GET.get("article", "")},
        auto_id=dialog_auto_id(request), subdialog_url=subdialog_url)
    context = {"title": _("New item"), "cancel": LIST, "width": "wide"}
    article = fixes_choices(request) and fix_choice(
        form, "article", request.GET.get("article", ""))
    if article:
        batches = form.fields["batch"]
        batches.queryset = batches.queryset.filter(substance_id=article.pk)
        context["context_line"] = article.heading

    def book(data: dict[str, Any]) -> HttpResponse:
        item = bookings.create_item(request.user, **data)
        return saved(request, _("Item %(item)s created.") % {"item": item},
                     item_url(item), item, created=True)

    return form_page(request, form, book, context)


@form_view
def item_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Change the state, stock entry, location and note of the item PK."""
    item = get_object_or_404(Item.objects.with_substance(), pk=pk)

    def book(data: dict[str, Any]) -> HttpResponse:
        stored = item
        if form.has_changed():
            with transaction.atomic():
                form.instance._history_user = request.user
                form.save()
            stored = Item.objects.with_substance().get(pk=item.pk)
        return saved(request, _("Item %(item)s saved.") % {"item": stored},
                     item_url(stored), stored)

    form = ItemEditForm(request.POST if request.method == "POST" else None,
                        instance=item)
    return form_page(
        request, form, book,
        {"title": _("Edit"), "context_line": str(item),
         "cancel": item_url(item)})


def proposed(request: HttpRequest, form: FillForm, item: Item) -> FillForm:
    """Return the valid FORM of ITEM again with the amount set to the
    proposal, or FORM with an error where none can be made."""
    vessel = form.cleaned_data["vessel"]
    base = proposed_amount(item, form.cleaned_data["count"], vessel)
    if base is None:
        form.add_error("amount", _(
            "Without a molar mass of the substance, enter the amount "
            "taken."))
        return form
    data = request.POST.copy()
    data["amount"] = localize_input(plain(base / FACTOR[vessel.unit]))
    again = FillForm(data, item=item)
    again.is_valid()
    return again


PREVIEW_TEMPLATE = "inventory/booking_preview.html"


def _fill_preview_lines(item: Item, form: FillForm) -> list[PreviewLine]:
    """Return the booking preview lines for FORM on ITEM."""
    cleaned, errors = preview_clean(form, item=item)
    stock = item_stock_states([item], timezone.localdate())[item.pk]
    return fill_preview(
        item,
        stock,
        count=cleaned.get("count") if "count" not in errors else None,
        vessel=cleaned.get("vessel") if "vessel" not in errors else None,
        amount=cleaned.get("amount") if "amount" not in errors else None,
        amount_error="amount" in errors,
    )


def _item_correction_preview_lines(item: Item, form: CorrectionForm
                                   ) -> list[PreviewLine]:
    """Return the booking preview lines for FORM on ITEM."""
    cleaned, errors = preview_clean(form, item=item)
    stock = item_stock_states([item], timezone.localdate())[item.pk]
    return item_correction_preview(
        stock,
        batch=cleaned.get("batch") if "batch" not in errors else None,
        batch_valid="batch" not in errors,
        count=cleaned.get("count") if "count" not in errors else None,
    )


def fill_context(item: Item, preview_lines: list[PreviewLine]
                 | Callable[[], list[PreviewLine]]) -> dict[str, Any]:
    """Return the context of the filling form of ITEM with its booking
    PREVIEW_LINES, or a callable the template calls for them."""
    return {"title": _("Fill"), "context_line": str(item),
            "cancel": item_url(item), "propose": True,
            "preview_template": PREVIEW_TEMPLATE,
            "preview_lines": preview_lines}


@form_view
def item_fill(request: HttpRequest, pk: int) -> HttpResponse:
    """Book a filling of the item PK from a vessel of its substance;
    ``vessel`` in the query chooses that vessel when the form offers it.
    A positive integer ``count`` presets the count on a GET.

    The button ``propose`` books nothing: it shows the form again with
    the amount set to the proposal for the count and vessel entered, or
    an error at the amount when there is no molar mass to convert with.
    Posting with ``preview`` answers the booking preview alone and books
    nothing.
    """
    item = get_object_or_404(Item.objects.with_substance(), pk=pk)
    form = FillForm(request.POST if request.method == "POST" else None,
                    item=item)
    count = parse_positive_int(request.GET.get("count"))
    if not form.is_bound and count is not None:
        form.initial["count"] = count
    wanted = parse_positive_int(request.GET.get("vessel", ""))
    if not form.is_bound and wanted is not None and form.fields[
            "vessel"].queryset.filter(pk=wanted).exists():
        form.initial["vessel"] = wanted
    if request.method == "POST" and "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": _fill_preview_lines(item, form),
            "oob": True,
        })
    if request.method == "POST" and "propose" in request.POST:
        if form.is_valid():
            form = proposed(request, form, item)
        return render_form(
            request, form,
            fill_context(item, _fill_preview_lines(item, form)))

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.fill(request.user, item, **data)
        return saved(request, _("Filling of %(item)s booked.")
                     % {"item": item}, item_url(item), item)

    return form_page(
        request, form, book,
        fill_context(item, partial(_fill_preview_lines, item, form)))


@form_view
def item_correct(request: HttpRequest, pk: int) -> HttpResponse:
    """Set the count of one share of the item PK after counting: the
    share of the batch chosen, or of unknown batch.

    Posting with ``preview`` answers the booking preview alone and books
    nothing.
    """
    item = get_object_or_404(Item.objects.with_substance(), pk=pk)
    form = CorrectionForm(request.POST if request.method == "POST" else None,
                          item=item)
    if request.method == "POST" and "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": _item_correction_preview_lines(item, form),
            "oob": True,
        })

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.correct(request.user, item, **data)
        return saved(request, _("Count of %(item)s corrected.")
                     % {"item": item}, item_url(item), item)

    return form_page(
        request, form, book,
        {"title": _("Correct count"), "context_line": str(item),
         "cancel": item_url(item), "preview_template": PREVIEW_TEMPLATE,
         "preview_lines": partial(
             _item_correction_preview_lines, item, form)})


@form_view
def movement_reverse(request: HttpRequest, pk: int, movement: int
                     ) -> HttpResponse:
    """Reverse the delivery or filling MOVEMENT of the item PK."""
    item = get_object_or_404(Item, pk=pk)
    chosen = get_object_or_404(Movement, pk=movement, item=item)

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.reverse(request.user, chosen, note=data["note"])
        return saved(request, _("%(kind)s of %(item)s reversed.")
                     % {"kind": chosen.get_kind_display(), "item": item},
                     item_url(item), item)

    return form_page(
        request,
        ReversalForm(request.POST if request.method == "POST" else None), book,
        {"title": _("Reverse: %(kind)s of %(count)s, %(date)s") % {
            "kind": chosen.get_kind_display(), "count": chosen.count,
            "date": localize_input(chosen.date)},
         "context_line": str(item), "cancel": item_url(item)})


def fixed_quarter(request: HttpRequest, today: date
                  ) -> tuple[int, int] | None:
    """Return the year and quarter that the query of REQUEST, ``year``
    and ``quarter``, names as a quarter that has begun by TODAY; None
    when either is missing, not a whole number, outside 1 to 9999 and 1
    to 4, or when the quarter has not begun."""
    values = [request.GET.get(name, "") for name in ("year", "quarter")]
    if not all(value.isascii() and value.isdigit() and len(value) <= 4
               for value in values):
        return None
    year, quarter = map(int, values)
    if not (1 <= year <= 9999 and 1 <= quarter <= 4
            and bookings.has_begun(year, quarter, today)):
        return None
    return year, quarter


@form_view
def item_consumption(request: HttpRequest, pk: int) -> HttpResponse:
    """Enter the consumption of a quarter of the item PK, or remove it
    with an empty count.

    A query ``year=<year>&quarter=<quarter>`` naming a quarter that has
    begun fixes the form to that quarter (see ``fixed_quarter``), which
    shows the quarter's stored count, if any, as the value a save
    replaces; any other query leaves the year and quarter to choose.
    The form shows the item's consumption beside its fields
    (``consumption_section``).
    """
    item = get_object_or_404(Item, pk=pk)
    today = timezone.localdate()
    fixed = fixed_quarter(request, today)
    stored = None if fixed is None else item.entered_consumption.filter(
        year=fixed[0], quarter=fixed[1]).values_list(
            "count", flat=True).first()

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.enter_consumption(request.user, item, **data)
        return saved(request, _("Consumption of %(item)s saved.")
                     % {"item": item}, item_url(item), item)

    return form_page(
        request,
        ConsumptionForm(request.POST if request.method == "POST" else None,
                        fixed=fixed, stored=stored),
        book,
        {"title": _("Enter consumption"), "context_line": str(item),
         "width": "sheet", "cancel": item_url(item), "fixed": fixed,
         "stored": stored, **consumption_section(item, today, True)},
        template="inventory/consumption_form.html")
