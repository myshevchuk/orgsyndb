"""Vessel list, page, ledger, and vessel form views."""

from dataclasses import dataclass, replace
from datetime import date
from functools import partial
from typing import Any
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory import bookings
from inventory.bookings import Refused
from inventory.bookings.common import _flask_order, _lock_orders
from inventory.previews import (PreviewLine, transfer_preview,
                                vessel_correction_preview, withdrawal_preview)
from inventory.forms import (DisposalForm, NewVesselForm, TransferForm,
                             VesselCorrectionForm, VesselCreateForm,
                             VesselEditForm, WithdrawalForm, preview_clean,
                             vessel_label)
from inventory.forms.vessels import RunField, RunWithdrawalForm
from inventory.history import history_entries
from inventory.models import (FACTOR, Batch, Item, Vessel, VesselKind,
                              VesselMovement, plain)
from inventory.views.common import (BATCHES, BULK, VESSEL_COOKIE,
                                    VESSEL_SPLIT_COOKIE, VESSELS,
                                    batch_section, batch_url,
                                    vessel_amount_sort, vessel_url)
from orgsyndb_web.dialogs import (dialog_auto_id, form_page, form_view,
                                  is_subdialog, render_form, safe_next, saved)
from orgsyndb_web.lists import (SortOrder, SortColumn, clean_choice,
                                reset_url,
                                htmx_detail_or_redirect, htmx_list_push_url,
                                list_view, parse_positive_int, pick_selected,
                                sort_value,
                                split_major, split_share)
from tasks.models import OPEN_STATES, Task, TaskKind


def _vessel_source_text(batch: Batch) -> str:
    if batch.source == "made" and batch.run_id is not None:
        return batch.run.order.number
    if batch.source == "bought" and batch.supplier:
        return batch.supplier.shown_label
    return ""


VESSEL_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("vessel", gettext_lazy("Vessel"),
               lambda v: sort_value(f"#{v.pk}")),
    SortColumn("name", gettext_lazy("Name"),
               lambda v: sort_value(v.batch.substance.shown_name)),
    SortColumn("kind", gettext_lazy("Kind"),
               lambda v: sort_value(v.kind_label)),
    SortColumn("batch", gettext_lazy("Batch"),
               lambda v: sort_value(str(v.batch))),
    SortColumn("source", gettext_lazy("Source"),
               lambda v: sort_value(_vessel_source_text(v.batch))),
    SortColumn("amount", gettext_lazy("Amount"), vessel_amount_sort),
    SortColumn("location", gettext_lazy("Location"),
               lambda v: sort_value(v.location.path if v.location else "")),
    SortColumn("date", gettext_lazy("Date"),
               lambda v: sort_value(v.batch.date)),
)
VESSEL_CLASSES = {"name": "col-strong", "amount": "number col-strong"}


@dataclass(frozen=True)
class VesselLedgerRow:
    """A movement of a vessel as its page shows it: the ITEM a filling
    filled, or None; the OTHER vessel of a transfer, or None; and
    whether a withdrawal may still be REVERSIBLE."""

    movement: VesselMovement
    item: Item | None
    other: Vessel | None
    reversible: bool


@vary_on_cookie
@vary_on_headers("HX-Request")
def vessel_list(request: HttpRequest) -> HttpResponse:
    """List the open vessels of every substance, and the used-up ones
    too with ``empty=1``, by the substance's name regardless of case by
    default, then by their batch's date, oldest first and vessels
    without one last, then by ID. ``kind`` names one of ``VesselKind``
    and lists the vessels of that kind. ``flask=1`` restricts the list
    to flasks."""
    empty = request.GET.get("empty") == "1"
    flask = request.GET.get("flask") == "1"
    kind = clean_choice(request.GET.get("kind", ""), VesselKind.values)
    order = SortOrder.from_query(request.GET, VESSEL_COLUMNS, "name")
    vessels = Vessel.objects.with_substance().select_related(
        "batch__run__order", "batch__supplier")
    if not empty:
        vessels = vessels.open()
    found = sorted((vessel for vessel in vessels
                    if (not kind or vessel.kind == kind)
                    and (not flask or vessel.flask)),
                   key=lambda vessel: (
                       vessel.batch.substance.shown_name.casefold(),
                       vessel.batch.date is None,
                       vessel.batch.date or date.min, vessel.pk))
    found = order.ordered(found)
    chosen, selected = pick_selected(
        found, request.GET.get("selected", ""), lambda vessel: vessel.pk)
    filter_pairs: list[tuple[str, str]] = []
    if kind:
        filter_pairs.append(("kind", kind))
    if flask:
        filter_pairs.append(("flask", "1"))
    if empty:
        filter_pairs.append(("empty", "1"))
    response = render(request, "inventory/vessel_list.html", {
        "vessels": found,
        "detail_vessel": chosen,
        "ledger": vessel_ledger(chosen, 5) if chosen else [],
        "selected": selected,
        "order": order,
        "headers": order.headers(VESSELS, filter_pairs, selected,
                                 VESSEL_CLASSES),
        "view": list_view(request, VESSEL_COOKIE),
        "major": split_major(request, VESSEL_SPLIT_COOKIE, "first"),
        "share": split_share(request, VESSEL_COOKIE),
        "empty": empty,
        "flask": flask,
        "kind": kind,
        "kinds": VesselKind.choices,
        "section": batch_section(VESSELS),
        "filtered": bool(filter_pairs),
        "reset": reset_url(VESSELS, order, selected),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    return htmx_list_push_url(
        request, response,
        f"{VESSELS}?{urlencode(pairs)}" if pairs else VESSELS)


@vary_on_headers("HX-Request", "HX-Current-URL")
def vessel_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer an htmx request with the details pane of vessel PK alone,
    or redirect non-htmx requests to the vessel list with ``selected``
    naming the vessel. Answer 404 for an unknown ID."""
    vessel = get_object_or_404(
        Vessel.objects.with_substance().select_related(
            "batch__run__order", "batch__supplier"), pk=pk)
    return htmx_detail_or_redirect(
        request, VESSELS, vessel.pk, "inventory/vessel_list.html#detail",
        lambda: {"detail_vessel": vessel, "ledger": vessel_ledger(vessel, 5)})


def vessel_page(request: HttpRequest, pk: int) -> HttpResponse:
    """Show the vessel PK with its batch, its movements and its history;
    answer 404 for an unknown ID."""
    vessel = get_object_or_404(
        Vessel.objects.with_substance().select_related(
            "batch__supplier", "batch__run__order"), pk=pk)
    return render(request, "inventory/vessel_page.html", {
        "vessel": vessel,
        "ledger": vessel_ledger(vessel),
        "history": history_entries(vessel),
    })


def vessel_ledger(vessel: Vessel, limit: int | None = None
                  ) -> list[VesselLedgerRow]:
    """Return the movements of VESSEL, newest first, the LIMIT newest
    alone when it is given, each with the item it filled, the other
    vessel of a transfer and whether it can be reversed."""
    movements = vessel.movements.select_related(
        "user", "item_movement__item__article", "reverses", "reversal",
        "transfer__vessel__batch",
        "transferred__vessel__batch").prefetch_related(
            Prefetch("run", queryset=Task.objects.with_run_numbers(
            ).select_related("order", "stage__entry__procedure"))
        ).order_by("-id")
    if limit is not None:
        movements = movements[:limit]
    rows = []
    for movement in movements:
        other = None
        if movement.kind == VesselMovement.Kind.TRANSFER_IN:
            other = movement.transfer.vessel
        elif movement.kind == VesselMovement.Kind.TRANSFER_OUT \
                and hasattr(movement, "transferred"):
            other = movement.transferred.vessel
        rows.append(VesselLedgerRow(
            movement=movement,
            item=movement.item_movement.item
            if hasattr(movement, "item_movement") else None,
            other=other,
            reversible=movement.kind == VesselMovement.Kind.WITHDRAWAL
            and not hasattr(movement, "reversal")))
    return rows


@form_view
@vary_on_headers("HX-Target")
def vessel_create(request: HttpRequest) -> HttpResponse:
    """Book a transfer into a new stored vessel or open new stock.

    The bulk scope admits only substances with articles. A safe local
    next path sets the cancel link and page redirect. A booking refusal
    leaves the form open with the errors by their fields.
    """
    scope = request.GET.get("scope", "")
    return_to = safe_next(request)
    batch_subdialog_url = ""
    if not is_subdialog(request):
        params = {"no_vessel": "1", "next": request.get_full_path()}
        if scope == "bulk":
            params["scope"] = scope
        batch_subdialog_url = f"{BATCHES}new/?{urlencode(params)}"

    posted = request.method == "POST"
    form = VesselCreateForm(
        request.POST if posted else None, scope=scope,
        mode=request.GET.get("mode", ""), auto_id=dialog_auto_id(request),
        batch_subdialog_url=batch_subdialog_url)

    def book(data: dict[str, Any]) -> HttpResponse:
        fields = {name: data[name] for name in ("amount", "location", "note")}
        if data["mode"] == VesselCreateForm.TRANSFER:
            source = data["source"]
            try:
                _out, into = bookings.transfer(
                    request.user, source, target=None, date=data["date"],
                    **fields)
            except Refused as refused:
                errors = getattr(refused, "error_dict", {})
                if "vessel" not in errors:
                    raise
                raise ValidationError({
                    "source" if name == "vessel" else name: field_errors
                    for name, field_errors in errors.items()
                }) from refused
            vessel = into.vessel
            message = _("Transfer from %(vessel)s booked.") % {
                "vessel": source}
        else:
            vessel = bookings.open_vessel(
                request.user, data["batch"], unit=data["unit"], **fields)
            message = _("Vessel %(vessel)s opened.") % {"vessel": vessel}
        return saved(request, message, return_to or vessel_url(vessel),
                     vessel, created=True)

    return form_page(request, form, book, {
        "title": _("New vessel"), "width": "wide",
        "cancel": return_to or (BULK if scope == "bulk" else VESSELS),
    })


@form_view
def vessel_new(request: HttpRequest, pk: int) -> HttpResponse:
    """Open a stored vessel of the batch PK with its opening amount,
    booked by the signed-in user; answer 404 for an unknown batch."""
    batch = get_object_or_404(Batch, pk=pk)

    def book(data: dict[str, Any]) -> HttpResponse:
        vessel = bookings.open_vessel(request.user, batch, **data)
        return saved(request, _("Vessel %(vessel)s opened.")
                     % {"vessel": vessel}, batch_url(batch), vessel)

    return form_page(
        request,
        NewVesselForm(request.POST if request.method == "POST" else None),
        book,
        {"title": _("New vessel"), "context_line": str(batch),
         "cancel": batch_url(batch)})


PREVIEW_TEMPLATE = "inventory/booking_preview.html"


def _taking_preview_lines(vessel: Vessel, form: DisposalForm,
                          *, available: bool = True) -> list[PreviewLine]:
    """Return the preview for disposing of an amount from VESSEL."""
    if not available:
        return withdrawal_preview(vessel, amount=None)
    cleaned, errors = preview_clean(form)
    amount = cleaned.get("amount") if "amount" not in errors else None
    return withdrawal_preview(vessel, amount=amount)


def _withdrawal_preview_lines(vessel: Vessel, cleaned: dict[str, Any],
                              *, run: Task | None = None
                              ) -> list[PreviewLine]:
    """Return the preview for withdrawing from VESSEL the amount in
    CLEANED: its amounts under its substance's name and, for RUN or
    else the run in CLEANED, when either is given, the run as the run
    choice offers it with the journal entry it names."""
    amount = cleaned.get("amount")
    named = f"{vessel.batch.substance.shown_name} · {vessel}"
    lines = [replace(line, label=named)
             for line in withdrawal_preview(vessel, amount=amount)]
    run = run or cleaned.get("run")
    if run is not None:
        shown = RunField.label_from_instance(run)
        if run.journal_entry is not None:
            shown = f"{shown} · {run.journal_entry}"
        lines.append(PreviewLine(label=_("Run"), before=shown))
    return lines


def _transfer_preview_lines(vessel: Vessel, form: TransferForm
                            ) -> list[PreviewLine]:
    """Return the booking preview lines for transferring from VESSEL."""
    cleaned, errors = preview_clean(form, source=vessel)
    amount = cleaned.get("amount") if "amount" not in errors else None
    if "target" in errors or "location" in errors:
        target, location = None, None
    else:
        target = cleaned.get("target")
        location = cleaned.get("location")
    # TransferForm reports a missing destination on the target field.
    destination_missing = not (form["target"].value()
                               or form["location"].value())
    return transfer_preview(
        vessel, amount=amount, target=target, location=location,
        destination_missing=destination_missing)


def _vessel_correct_preview_lines(vessel: Vessel,
                                  form: VesselCorrectionForm
                                  ) -> list[PreviewLine]:
    """Return the booking preview lines for correcting VESSEL's amount."""
    cleaned, errors = preview_clean(form)
    amount = cleaned.get("amount") if "amount" not in errors else None
    return vessel_correction_preview(
        vessel, amount=amount, closed_ok=bookings.takes_bookings(vessel))


@form_view
def vessel_withdraw(request: HttpRequest, pk: int) -> HttpResponse:
    """Book a withdrawal from the vessel PK into an order run, chosen in
    the form or filled in from ``run`` in the query; answer 404 for an
    unknown vessel. Posting with ``preview`` answers the preview alone."""
    vessel = get_object_or_404(Vessel.objects.with_substance(), pk=pk)
    substance = vessel.batch.substance
    form = WithdrawalForm(request.POST if request.method == "POST" else None,
                          initial={"run": request.GET.get("run", "")})

    def preview_lines() -> list[PreviewLine]:
        return _withdrawal_preview_lines(vessel, preview_clean(form)[0])

    if request.method == "POST" and "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": preview_lines(),
            "oob": True,
        })

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.withdraw(request.user, vessel, run=data["run"],
                          amount=data["amount"], date=data["date"])
        return saved(request, _("Withdrawal from %(vessel)s booked.")
                     % {"vessel": vessel}, vessel_url(vessel), vessel)

    return form_page(
        request, form, book,
        {"title": _("Withdraw"),
         "context_line": format_html(
             '<a href="/registry/substances/{}/">{}</a> · {}',
             substance.pk, substance.shown_name, vessel_label(vessel)),
         "cancel": vessel_url(vessel), "unit": vessel.unit_label,
         "preview_template": PREVIEW_TEMPLATE,
         "preview_lines": preview_lines})


@form_view
def run_withdraw(request: HttpRequest) -> HttpResponse:
    """Show, preview or book a withdrawal into the run named by the query."""
    ident = parse_positive_int(request.GET.get("run"))
    if ident is None:
        raise Http404
    run = get_object_or_404(
        Task.objects.with_run_numbers().select_related(
            "order__substance", "stage__entry__procedure",
            "journal_entry__notebook"), pk=ident, kind=TaskKind.RUN)
    target = reverse("order", args=[run.order.number])
    form = RunWithdrawalForm(
        request.POST if request.method == "POST" else None,
        run=run, auto_id=dialog_auto_id(request))
    template = "inventory/run_withdrawal.html"
    context = {
        "title": _("Book withdrawal"), "cancel": target,
        "context_line": RunField.label_from_instance(run),
    }
    if run.order.state not in OPEN_STATES:
        context["refusal"] = _("Only a planned or running order can "
                               "receive withdrawals.")
        return render_form(request, form, context, template)

    if form.is_bound:
        form.full_clean()
    cleaned = getattr(form, "cleaned_data", {})
    selected = cleaned.get("vessel")
    lines = (_withdrawal_preview_lines(selected, cleaned, run=run)
             if selected else [])
    if "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": lines, "oob": True,
        })

    def book(data: dict[str, Any]) -> HttpResponse:
        vessel = data["vessel"]
        with transaction.atomic():
            source = _flask_order(vessel)
            _lock_orders([run.order_id] if source is None
                         else [run.order_id, source])
            stored = Task.objects.filter(pk=run.pk, kind=TaskKind.RUN
                                         ).select_related("stage").first()
            if stored is not None and not RunWithdrawalForm.offered_vessels(
                    stored).filter(pk=vessel.pk).exists():
                raise Refused({
                    "vessel": form.fields["vessel"].error_messages[
                        "invalid_choice"]})
            bookings.withdraw(request.user, vessel, run=run,
                              amount=data["amount"], date=data["date"])
        return saved(request, _("Withdrawal from %(vessel)s booked.")
                     % {"vessel": vessel}, target, vessel)

    def vessels() -> list[Vessel]:
        return sorted(form.fields["vessel"].queryset, key=lambda vessel: (
            vessel.batch.substance.shown_name.casefold(),
            str(vessel.batch).casefold(), vessel.pk))

    context.update({
        "vessels": vessels,
        "selected_vessel": selected,
        "preview_lines": lines,
    })
    return form_page(request, form, book, context, template)


@form_view
def vessel_dispose(request: HttpRequest, pk: int) -> HttpResponse:
    """Book a disposal from flask PK or render its form or preview.

    A refusal appears on the form. An unknown vessel returns 404.
    """
    vessel = get_object_or_404(
        Vessel.objects.select_related("batch__run__order"), pk=pk)
    form = DisposalForm(
        request.POST if request.method == "POST" else None,
        initial={"amount": plain(vessel.amount / FACTOR[vessel.unit])})
    available = vessel.can_dispose
    preview_lines = partial(_taking_preview_lines, vessel, form,
                            available=available)
    if request.method == "POST" and "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": preview_lines(), "oob": True})

    target = vessel_url(vessel)
    context = {
        "title": _("Dispose"), "context_line": str(vessel),
        "cancel": target, "unit": vessel.unit_label,
        "preview_template": PREVIEW_TEMPLATE, "preview_lines": preview_lines,
    }

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.dispose(request.user, vessel, data["amount"], data["date"],
                         data["note"])
        return saved(request, _("Disposal from %(vessel)s booked.")
                     % {"vessel": vessel}, target, vessel)

    if not form.is_bound and not available:
        form.cleaned_data = {}
        form.add_error(None, _(
            "Disposal requires a nonempty flask that takes bookings."))
        return render_form(request, form, context)
    return form_page(request, form, book, context)


@login_required
@require_POST
def vessel_movement_reverse(request: HttpRequest, pk: int
                            ) -> HttpResponse:
    """Reverse the withdrawal PK and return to its vessel's page with a
    message; a refusal leaves an error message. Answer 404 for an
    unknown movement and 405 for a request other than POST."""
    movement = get_object_or_404(
        VesselMovement.objects.select_related("vessel__batch"), pk=pk)
    vessel = movement.vessel
    try:
        bookings.reverse_withdrawal(request.user, movement)
    except Refused as refused:
        messages.error(request, " ".join(refused.messages))
        return redirect(vessel_url(vessel))
    return saved(request, _("Withdrawal from %(vessel)s reversed.")
                 % {"vessel": vessel}, vessel_url(vessel))


@form_view
def vessel_transfer(request: HttpRequest, pk: int) -> HttpResponse:
    """Transfer an amount from the vessel PK into another stored vessel
    of its batch or into a new one; answer 404 for an unknown vessel.
    Posting with ``preview`` answers the preview alone."""
    vessel = get_object_or_404(Vessel.objects.select_related(
        "batch__substance"), pk=pk)
    form = TransferForm(request.POST if request.method == "POST" else None,
                        source=vessel)
    if request.method == "POST" and "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": _transfer_preview_lines(vessel, form),
            "oob": True,
        })

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.transfer(request.user, vessel, **data)
        return saved(request, _("Transfer from %(vessel)s booked.")
                     % {"vessel": vessel}, vessel_url(vessel), vessel)

    return form_page(
        request, form, book,
        {"title": _("Transfer"), "context_line": str(vessel),
         "cancel": vessel_url(vessel), "unit": vessel.unit_label,
         "preview_template": PREVIEW_TEMPLATE,
         "preview_lines": partial(_transfer_preview_lines, vessel, form)})


@form_view
def vessel_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Change the location and note of the vessel PK; answer 404 for an
    unknown vessel."""
    vessel = get_object_or_404(
        Vessel.objects.select_related("batch", "location"), pk=pk)

    def book(data: dict[str, Any]) -> HttpResponse:
        if form.has_changed():
            form.instance._history_user = request.user
            form.save()
        return saved(request, _("Vessel %(vessel)s saved.")
                     % {"vessel": vessel}, vessel_url(vessel), vessel)

    form = VesselEditForm(request.POST if request.method == "POST" else None,
                          instance=vessel)
    return form_page(request, form, book,
                     {"title": _("Edit"), "context_line": str(vessel),
                      "cancel": vessel_url(vessel)})


@form_view
def vessel_correct(request: HttpRequest, pk: int) -> HttpResponse:
    """Set the amount of the vessel PK after weighing; answer 404 for an
    unknown vessel. Posting with ``preview`` answers the preview alone."""
    vessel = get_object_or_404(Vessel.objects.select_related("batch"),
                               pk=pk)
    form = VesselCorrectionForm(
        request.POST if request.method == "POST" else None,
        initial={"amount": vessel.shown_amount})
    if request.method == "POST" and "preview" in request.POST:
        return render(request, PREVIEW_TEMPLATE, {
            "preview_lines": _vessel_correct_preview_lines(vessel, form),
            "oob": True,
        })

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.correct_vessel(request.user, vessel, **data)
        return saved(request, _("Amount of %(vessel)s corrected.")
                     % {"vessel": vessel}, vessel_url(vessel), vessel)

    return form_page(
        request, form, book,
        {"title": _("Correct"), "context_line": str(vessel),
         "cancel": vessel_url(vessel), "unit": vessel.unit_label,
         "preview_template": PREVIEW_TEMPLATE,
         "preview_lines": partial(
             _vessel_correct_preview_lines, vessel, form)})
