"""Batch list, page, and batch form views."""

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from django.db import IntegrityError, transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory import bookings
from inventory.bookings import Refused
from inventory.figures import delivery_reversals, newest_first, open_amounts
from inventory.forms import BatchEditForm, BatchForm
from inventory.history import history_entries
from inventory.models import (Batch, Item, Movement, Source,
                              VesselMovement)
from inventory.numbering import next_batch_number
from inventory.views.common import (BATCH_COOKIE, BATCH_SPLIT_COOKIE, BATCHES,
                                    batch_section, batch_source_text,
                                    batch_url)
from journal.entries import entry_for
from orgsyndb_web.dialogs import (dialog_auto_id, fix_choice, fixes_choices,
                                  form_page, form_view, is_subdialog,
                                  safe_next, saved)
from orgsyndb_web.lists import (SortOrder, SortColumn, amount_sort_key,
                                reset_url,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, pairs_sort_key, parse_positive_int,
                                pick_selected, sort_value, split_major,
                                split_share)
from tasks.models import Order, Task, TaskKind


def _yield_sort(batch: Batch) -> Any:
    if batch.yield_amount is None:
        return None
    return amount_sort_key(batch.shown_yield, batch.yield_unit)


BATCH_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("batch", gettext_lazy("Batch"),
               lambda row: sort_value(str(row[0]))),
    SortColumn("name", gettext_lazy("Name"),
               lambda row: sort_value(row[0].substance.shown_name)),
    SortColumn("article", gettext_lazy("Article no."),
               lambda row: sort_value(row[0].article_number)),
    SortColumn("source", gettext_lazy("Source"),
               lambda row: sort_value(batch_source_text(row[0]))),
    SortColumn("notebook", gettext_lazy("Lab notebook"),
               lambda row: sort_value(
                   str(row[0].journal_entry)
                   if row[0].journal_entry else "")),
    SortColumn("date", gettext_lazy("Date"),
               lambda row: sort_value(row[0].date)),
    SortColumn("yield", gettext_lazy("Yield"),
               lambda row: _yield_sort(row[0])),
    SortColumn("stock", gettext_lazy("Stock"),
               lambda row: pairs_sort_key(row[1])),
)
BATCH_CLASSES = {
    "name": "col-strong col-name",
    "yield": "number",
    "stock": "number col-strong",
}


def _batch_detail_context(batch: Batch) -> dict[str, Any]:
    vessels = sorted(batch.vessels.open().with_substance(),
                     key=lambda vessel: vessel.pk)
    return {"detail_batch": batch, "detail_vessels": vessels}


@dataclass(frozen=True)
class FillingRow:
    """A filling from a batch's vessel as the batch's page shows it: the
    vessel's MOVEMENT, the ITEM it filled, and whether the filling is
    REVERSED."""

    movement: VesselMovement
    item: Item
    reversed: bool


@vary_on_cookie
@vary_on_headers("HX-Request")
def batch_list(request: HttpRequest) -> HttpResponse:
    """List the batches of every substance, newest date first by default
    and undated ones last, then newest recorded first, each with the
    amount in its open vessels; ``q`` selects those in whose number,
    supplier's batch number or supplier, or in whose substance's names,
    the text is found regardless of case."""
    q = request.GET.get("q", "").strip()
    order = SortOrder.from_query(request.GET, BATCH_COLUMNS, "date",
                                 default_descending=True)
    words = q.casefold()
    found = []
    for batch in Batch.objects.select_related(
            "substance__article", "run__order",
            "journal_entry__notebook", "supplier"):
        substance = batch.substance
        text = "\n".join([
            batch.number, batch.supplier_batch,
            batch.supplier.label if batch.supplier else "",
            batch.supplier.label_de if batch.supplier else "",
            substance.name, substance.name_de,
        ]).casefold()
        if not words or words in text:
            found.append(batch)
    found = newest_first(found)
    stock = open_amounts(found)
    rows = order.ordered([(batch, stock[batch.pk]) for batch in found])
    chosen, selected = pick_selected(
        rows, request.GET.get("selected", ""), lambda row: row[0].pk)
    filter_pairs = [("q", q)] if q else []
    detail = _batch_detail_context(chosen[0]) if chosen else {
        "detail_batch": None, "detail_vessels": []}
    response = render(request, "inventory/batch_list.html", {
        "rows": rows,
        **detail,
        "selected": selected,
        "order": order,
        "headers": order.headers(BATCHES, filter_pairs, selected,
                                 BATCH_CLASSES),
        "view": list_view(request, BATCH_COOKIE),
        "major": split_major(request, BATCH_SPLIT_COOKIE, "first"),
        "share": split_share(request, BATCH_COOKIE),
        "q": q,
        "section": batch_section(BATCHES),
        "filtered": bool(filter_pairs),
        "reset": reset_url(BATCHES, order, selected),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    return htmx_list_push_url(
        request, response,
        f"{BATCHES}?{urlencode(pairs)}" if pairs else BATCHES)


@vary_on_headers("HX-Request", "HX-Current-URL")
def batch_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer an htmx request with the details pane of batch PK alone,
    or redirect non-htmx requests to the batch list with ``selected``
    naming the batch. Answer 404 for an unknown ID."""
    batch = get_object_or_404(Batch.objects.select_related(
        "substance__article", "journal_entry__notebook",
        "run__order", "supplier"), pk=pk)
    return htmx_detail_or_redirect(
        request, BATCHES, batch.pk, "inventory/batch_list.html#detail",
        lambda: _batch_detail_context(batch))


def batch_page(request: HttpRequest, pk: int) -> HttpResponse:
    """Show the batch PK with its vessels, fillings, container shares,
    deliveries and history; answer 404 for an unknown ID."""
    batch = get_object_or_404(Batch.objects.select_related(
        "substance__article", "journal_entry__notebook",
        "run__order", "run__stage__entry__procedure", "supplier"), pk=pk)
    vessels = sorted(batch.vessels.with_substance(),
                     key=lambda vessel: (not vessel.amount > 0, vessel.pk))
    fillings = VesselMovement.objects.filter(
        vessel__batch=batch, kind=VesselMovement.Kind.FILLING
        ).select_related("vessel", "item_movement__item__article",
                         "item_movement__reversal").order_by("-id")
    states = delivery_reversals(Movement.objects.filter(batch=batch),
                                "delivery_note_id", "item_id")
    lines = batch.delivery_lines.select_related(
        "delivery_note__recipient", "item__article__substance").order_by(
            "-delivery_note__date", "-delivery_note__created_at",
            "-delivery_note_id", "-id")
    return render(request, "inventory/batch_page.html", {
        "batch": batch,
        "vessels": vessels,
        "fillings": [FillingRow(
            movement=movement, item=movement.item_movement.item,
            reversed=hasattr(movement.item_movement, "reversal"))
            for movement in fillings if hasattr(movement, "item_movement")],
        "stocks": batch.stocks.filter(quantity__gt=0).select_related(
            "item__article__substance"),
        "lines": [(line, ("reversed" if line.delivery_note.reversed else "")
                   if line.delivery_note.historical else states.get(
                       (line.delivery_note_id, line.item_id), ""))
                  for line in lines],
        "history": history_entries(batch),
    })


def chosen_run(request: HttpRequest) -> Task | None:
    """Return the order run whose ID the query's ``run`` names, or, when
    the query has none, the posted ``run``; None when neither names one.
    Answer 404 for an unknown or malformed ID."""
    value = request.GET.get("run", "") or request.POST.get("run", "")
    if not value:
        return None
    run_id = parse_positive_int(value)
    if run_id is None:
        raise Http404
    return get_object_or_404(Task.objects.select_related(
        "order__substance", "stage__entry__procedure",
        "journal_entry__notebook"),
        pk=run_id, kind=TaskKind.RUN)


def run_initial(run: Task) -> dict[str, Any]:
    """Return the values the new-batch form takes from RUN: the first
    product of the run's stage, made in the lab, today."""
    products = run.stage.products()
    return {"substance": products[0].pk if products else "",
            "source": Source.MADE, "date": timezone.localdate()}


@form_view
@vary_on_headers("HX-Target")
def batch_new(request: HttpRequest) -> HttpResponse:
    """Record a batch, booked by the signed-in user; ``substance`` in the
    query fills in the substance's ID.

    The query ``source=bought`` with no query run opens a goods receipt
    for a bought batch. Otherwise, ``run`` in the query or posted makes
    the batch one made by that order run and fills in the form from it
    (``run_initial``). The amount is then its yield. An unknown run
    answers 404.

    Scope bulk requires an article for the substance. The query
    ``no_vessel=1`` omits the opening vessel outside order runs. A safe
    local ``next`` path sets the page return URL. Outside order runs,
    ``fixed=1`` fixes the substance the query names.
    """
    goods_receipt = (request.GET.get("source") == Source.BOUGHT
                     and not request.GET.get("run"))
    run = None if goods_receipt else chosen_run(request)
    return_to = safe_next(request)

    def book(data: dict[str, Any]) -> HttpResponse:
        amount = data.get("amount")
        with transaction.atomic():
            if run is not None:
                Order.objects.select_for_update().get(pk=run.order_id)
            text = data.get("journal_entry")
            batch = bookings.record_batch(
                request.user, substance=data["substance"],
                source=data["source"], number=data.get("number", ""),
                journal_entry=entry_for(text) if text else None,
                run=run, date=data["date"],
                supplier=data.get("supplier"),
                supplier_article_number=data.get(
                    "supplier_article_number", ""),
                supplier_batch=data.get("supplier_batch", ""),
                note=data["note"],
                amount=amount, unit=data["unit"] if amount is not None
                else "", location=data.get("location"))
        return saved(
            request, _("Batch %(batch)s recorded.") % {"batch": batch},
            return_to or batch_url(batch), batch, created=True,
            extra={"key": str(batch.pk), "label": str(batch),
                   "option_label": f"{batch} · {batch.substance.shown_name}",
                   "substance": str(batch.substance_id),
                   "substance_label": batch.substance.shown_name})

    if run is not None:
        initial = run_initial(run)
    else:
        initial = {"substance": request.GET.get("substance", "")}
    posted = request.method == "POST"
    if run is not None:
        title = _("New batch of %(order)s, %(run)s") % {
            "order": run.order.number, "run": run.run_context}
    elif goods_receipt:
        title = _("Goods receipt")
    else:
        title = _("New batch")
    articles_only = request.GET.get("scope") == "bulk"
    subdialogs = {}
    if run is None and not is_subdialog(request):
        query = urlencode({"next": request.get_full_path()})
        subdialogs = {
            "supplier_subdialog_url": f"/registry/suppliers/new/?{query}",
        }
        if not articles_only:
            subdialogs["substance_subdialog_url"] = (
                f"/registry/substances/new/?{query}")
    suggestion = (next_batch_number(request.user)
                  if not posted and not goods_receipt
                  else None)
    form = BatchForm(request.POST if posted else None, initial=initial,
                     run=run, auto_id=dialog_auto_id(request),
                     suggestion=suggestion, user=request.user,
                     articles_only=articles_only,
                     goods_receipt=goods_receipt,
                     no_vessel=request.GET.get("no_vessel") == "1",
                     **subdialogs)
    context = {"title": title, "cancel": return_to or BATCHES,
               "width": "wide"}
    substance = (not request.GET.get("run") and fixes_choices(request)
                 and fix_choice(
                     form, "substance", request.GET.get("substance", "")))
    if substance:
        context["context_line"] = substance.shown_name
    return form_page(request, form, book, context)


@form_view
def batch_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Change the batch PK: its number, journal entry and yield when
    made, its supplier's fields when bought, and its date and note;
    answer 404 for an unknown batch."""
    batch = get_object_or_404(Batch.objects.select_related(
        "journal_entry__notebook", "supplier"), pk=pk)

    def book(data: dict[str, Any]) -> HttpResponse:
        try:
            if form.has_changed():
                with transaction.atomic():
                    form.instance._history_user = request.user
                    form.save()
        except IntegrityError as error:
            diag = getattr(error.__cause__, "diag", None)
            if (getattr(diag, "constraint_name", None)
                    == "inventory_batch_number_once"):
                raise Refused({"number": _(
                    "Another made batch has this number.")}) from error
            raise
        return saved(request, _("Batch %(batch)s saved.")
                     % {"batch": form.instance}, batch_url(batch), batch)

    form = BatchEditForm(request.POST if request.method == "POST" else None,
                         instance=batch, user=request.user)
    return form_page(request, form, book,
                     {"title": _("Edit"), "context_line": str(batch),
                      "width": "wide", "cancel": batch_url(batch)})
