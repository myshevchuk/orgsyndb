"""The order list and an order's details in it."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext_lazy, pgettext_lazy
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory.models import Batch
from orgsyndb_web.lists import (SortColumn, SortOrder, clean_choice,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, pick_selected, sort_value,
                                split_major)
from planning.plan import OrderPriority, Plan
from planning.views import order_section
from tasks.models import (PRIORITY_ORDER, Order, Priority, State, TaskKind,
                          WorkStatus)
from tasks.views.outline import order_plan_info, shown_stage




ORDERS_URL = "/orders/"


ORDER_COOKIE = "order-list-view"


ORDER_SPLIT_COOKIE = "order-list-split"


STATE_ORDER = {
    State.RUNNING: 0,
    State.PLANNED: 1,
    State.ENDED: 2,
    State.CANCELLED: 3,
}


def _progress_sort(row: tuple[Order, OrderPriority, str]) -> Any:
    done, total = row[0].stage_counts
    return done / total if total else None


ORDER_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("number", gettext_lazy("No."),
               lambda row: sort_value(row[0].number)),
    SortColumn("product", gettext_lazy("Product"),
               lambda row: sort_value(row[0].substance.shown_name)),
    SortColumn("priority", gettext_lazy("Priority"),
               lambda row: PRIORITY_ORDER.get(row[1].priority, 3)),
    SortColumn("assignee", gettext_lazy("Assignee"),
               lambda row: sort_value(
                   row[0].assignee.initials if row[0].assignee else "")),
    SortColumn("started", gettext_lazy("Started"),
               lambda row: sort_value(row[0].started)),
    SortColumn("ended", pgettext_lazy("date", "Ended"),
               lambda row: sort_value(row[0].ended)),
    SortColumn("progress", gettext_lazy("Progress"), _progress_sort),
    SortColumn("batch", gettext_lazy("Batch"),
               lambda row: sort_value(_first_product_number(row[0]))),
    SortColumn("report", gettext_lazy("Report"),
               lambda row: sort_value(
                   row[0].report_label)),
    SortColumn("qc", gettext_lazy("QC list"),
               lambda row: sort_value(
                   row[0].qc_label)),
    SortColumn("state", gettext_lazy("State"),
               lambda row: STATE_ORDER.get(row[0].state, 4)),
)


ORDER_CLASSES = {"product": "col-strong col-name", "priority": "col-strong"}


STATE_FILTERS = [
    ("active", gettext_lazy("Active")),
    ("planned", gettext_lazy("Planned")),
    ("running", gettext_lazy("Running")),
    ("followup", gettext_lazy("Follow-up")),
    ("ended", pgettext_lazy("state", "Ended")),
    ("cancelled", gettext_lazy("Cancelled")),
    ("all", gettext_lazy("All")),
]


STATE_TESTS: dict[str, Callable[[Order], bool]] = {
    "active": lambda order: order.active,
    "planned": lambda order: order.state == State.PLANNED,
    "running": lambda order: order.state == State.RUNNING,
    "followup": lambda order: order.needs_follow_up,
    "ended": lambda order: order.state == State.ENDED,
    "cancelled": lambda order: order.state == State.CANCELLED,
    "all": lambda order: True,
}


@dataclass(frozen=True)
class Filters:
    """The list's filters as the query gives them, each unknown value
    replaced by its default: STATE, a key of ``STATE_TESTS``; PERSON,
    initials, ``none`` or empty; PRIORITY, a priority or empty; and Q,
    the searched text."""

    state: str = "active"
    person: str = ""
    priority: str = ""
    q: str = ""

    @classmethod
    def from_query(cls, query: Any, initials: set[str]) -> "Filters":
        """Return the filters of QUERY, a mapping of GET parameters,
        given the INITIALS of every account."""
        state = query.get("state", "")
        person = query.get("person", "").strip()
        priority = query.get("priority", "")
        return cls(
            state=clean_choice(state, STATE_TESTS, "active"),
            person=("none" if person == "none"
                    else clean_choice(person.upper(), initials)),
            priority=clean_choice(priority, Priority.values),
            q=query.get("q", "").strip())

    def filter_pairs(self) -> list[tuple[str, str]]:
        """Return the non-default active filter pairs."""
        pairs: list[tuple[str, str]] = []
        if self.state != "active":
            pairs.append(("state", self.state))
        if self.person:
            pairs.append(("person", self.person))
        if self.priority:
            pairs.append(("priority", self.priority))
        if self.q:
            pairs.append(("q", self.q))
        return pairs

    def query_string(self) -> str:
        """Return the non-default active filter parameters encoded with a
        leading ``?``, or empty when all filters are at their defaults."""
        pairs = self.filter_pairs()
        return "?" + urlencode(pairs) if pairs else ""


def searched_text(order: Order) -> str:
    """The text the list's search looks in, folded for a comparison
    regardless of case: the number, the substance's names, the
    numbers of its batches and the note."""
    substance = order.substance
    parts = [order.number, substance.name, substance.name_de,
             *(batch.number for batch in made_batches(order)), order.note]
    return "\n".join(parts).casefold()


def made_batches(order: Order, *, product: bool = False) -> list[Batch]:
    """Return ORDER's prefetched batches by ID, only products if PRODUCT."""
    return sorted(
        (batch for run in order.tasks.all() if run.kind == TaskKind.RUN
         for batch in run.batches.all()
         if not product or (batch.substance_id == order.substance_id
                            and run.status != WorkStatus.FAILED)),
        key=lambda batch: batch.pk)


def product_numbers(order: Order) -> str:
    """Return the product batch numbers of ORDER, comma-separated by ID."""
    return ", ".join(batch.number for batch in
                     made_batches(order, product=True))


def _first_product_number(order: Order) -> str:
    """Return ORDER's first product batch number or an empty string."""
    return next((batch.number for batch in
                 made_batches(order, product=True)), "")


def selected(orders: list[Order], filters: Filters,
             priorities: Mapping[int, OrderPriority]) -> list[Order]:
    """Return ORDERS matching the person, priority and search filters.

    PRIORITIES maps each order's ID to its displayed priority.
    """
    words = filters.q.casefold()
    return [
        order for order in orders
        if (not filters.person
            or (order.assignee is None if filters.person == "none"
                else order.assignee is not None
                and order.assignee.initials == filters.person))
        and (not filters.priority
             or priorities[order.pk].priority == filters.priority)
        and (not words or words in searched_text(order))]


def _order_detail_context(order: Order,
                          shown_priority: OrderPriority | None = None
                         ) -> dict[str, Any]:
    """Return the details-pane context for ORDER."""
    if shown_priority is None:
        shown_priority, _ = order_plan_info(order)
    stages = [
        shown_stage(stage)
        for stage in order.stages.select_related(
            "entry__procedure").order_by("position")
    ]
    return {
        "detail_order": order,
        "detail_shown": shown_priority,
        "detail_batches": list(order.product_batches().order_by("id")),
        "detail_stages": stages,
    }


@vary_on_cookie
@vary_on_headers("HX-Request")
def order_list(request: HttpRequest) -> HttpResponse:
    """List the orders the query's filters select, in the requested or
    default order, each with its priority, computed or entered, and the
    counts of planned, running and follow-up orders among those the
    filters other than the state select."""
    accounts = list(get_user_model().objects.order_by("initials"))
    filters = Filters.from_query(request.GET,
                                 {user.initials for user in accounts})
    sort_order = SortOrder.from_query(request.GET, ORDER_COLUMNS, "priority")
    orders = list(Order.objects.select_related("assignee", "substance")
                  .prefetch_related("stages", "tasks__batches"))
    plan = Plan(timezone.localdate())
    priorities = {order.pk: plan.order_priority(order) for order in orders}
    counted = selected(orders, filters, priorities)
    state_test = STATE_TESTS[filters.state]
    shown = sorted((order for order in counted if state_test(order)),
                   key=lambda order: order.sort_key(
                       priorities[order.pk].priority,
                       priorities[order.pk].slack))
    rows = sort_order.ordered([
        (order, priorities[order.pk], product_numbers(order))
        for order in shown
    ])
    chosen, selected_key = pick_selected(
        rows, request.GET.get("selected", ""), lambda row: row[0].number)
    filter_pairs = filters.filter_pairs()
    detail = (_order_detail_context(chosen[0], chosen[1]) if chosen
              else {"detail_order": None, "detail_shown": None,
                    "detail_batches": [], "detail_stages": []})
    response = render(request, "tasks/list.html", {
        "orders": rows,
        **detail,
        "selected": selected_key,
        "sort_order": sort_order,
        "headers": sort_order.headers(
            ORDERS_URL, filter_pairs, selected_key, ORDER_CLASSES),
        "view": list_view(request, ORDER_COOKIE),
        "major": split_major(request, ORDER_SPLIT_COOKIE, "first"),
        "filters": filters,
        "accounts": accounts,
        "state_filters": STATE_FILTERS,
        "priorities": Priority.choices,
        "counts": {
            "planned": sum(t.state == State.PLANNED for t in counted),
            "running": sum(t.state == State.RUNNING for t in counted),
            "followup": sum(t.needs_follow_up for t in counted),
        },
        "section": order_section(ORDERS_URL, plan,
                                 sum(order.active for order in orders)),
    })
    pairs = [*filter_pairs, *sort_order.pairs()]
    if selected_key:
        pairs.append(("selected", selected_key))
    return htmx_list_push_url(
        request, response,
        f"{ORDERS_URL}?{urlencode(pairs)}" if pairs else ORDERS_URL)


@require_GET
@vary_on_headers("HX-Request", "HX-Current-URL")
def order_detail(request: HttpRequest, number: str) -> HttpResponse:
    """Answer a GET htmx request with the details pane of order NUMBER,
    or redirect non-htmx GET requests to the order list with ``selected``
    naming the order. Answer 404 for an unknown number and 405 for
    methods other than GET."""
    order = get_object_or_404(
        Order.objects.select_related("assignee", "substance")
        .prefetch_related("tasks"), number=number)
    return htmx_detail_or_redirect(
        request, ORDERS_URL, order.number, "tasks/list.html#detail",
        lambda: _order_detail_context(order))
