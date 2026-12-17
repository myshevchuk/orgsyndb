"""Delivery note list, detail, page, and form views."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from typing import Any
from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory import bookings
from inventory.bookings import Refused
from inventory.figures import delivery_reversals
from inventory.forms import (CollectForm, DeliveryRows, HistoricalNoteForm,
                             NoteEditForm, OpenForm, ReversalForm)
from inventory.history import history_entries
from inventory.models import (Batch, DeliveryLine, DeliveryNote, Item,
                              Movement, Recipient)
from inventory.numbering import next_note_number
from inventory.previews import (DeliveryPreview, DeliveryRowInput,
                                delivery_preview, item_stock_states)
from inventory.views.common import (DELIVERIES, NOTE_COOKIE,
                                    NOTE_SPLIT_COOKIE, OPEN_DELIVERIES,
                                    deliveries_section, note_url)
from orgsyndb_web.dialogs import (for_dialog, form_page, form_view,
                                  is_subdialog, render_form, saved,
                                  saved_again, show_refusal)
from orgsyndb_web.lists import (SortOrder, SortColumn, htmx_detail_or_redirect,
                                htmx_list_push_url, list_view,
                                parse_positive_int, pick_selected, reset_url,
                                sort_value, split_major, split_share)
from vocabulary.models import label_order, term_id

NOTE_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("number", gettext_lazy("Number"),
               lambda note: sort_value(str(note))),
    SortColumn("date", gettext_lazy("Date"),
               lambda note: sort_value(note.date)),
    SortColumn("recipient", gettext_lazy("Recipient"),
               lambda note: sort_value(
                   note.recipient.shown_label if note.recipient else "")),
    SortColumn("lines", gettext_lazy("Lines"),
               lambda note: sort_value(note.line_count)),
)
NOTE_CLASSES = {
    "number": "col-strong",
    "recipient": "col-strong",
    "lines": "number",
}


def note_states(notes: list[DeliveryNote]) -> dict[int, str]:
    """Return the reversal marks of NOTES by note ID."""
    states = delivery_reversals(
        Movement.objects.filter(delivery_note__in=notes), "delivery_note_id")
    return {note.pk: ("reversed" if note.reversed else "")
            if note.historical else states.get((note.pk,), "")
            for note in notes}


def note_context(note: DeliveryNote, *, state: str | None = None,
                 lines: list[DeliveryLine] | None = None
                 ) -> dict[str, Any]:
    """Return NOTE, its mark and its lines with their deliveries.

    STATE and LINES may supply the note's mark and lines. Each line
    includes its reversal mark and the flags of its own deliveries.
    """
    movements: dict[tuple[int, int | None], list[tuple[Movement, bool]]]
    movements = defaultdict(list)
    for movement in note.movements.filter(
            kind=Movement.Kind.DELIVERY).select_related(
                "user", "reversal").order_by("date", "booked_at", "pk"):
        movements[movement.item_id, movement.batch_id].append(
            (movement, hasattr(movement, "reversal")))
    if lines is None:
        lines = list(note.lines.select_related(
            "item__article__substance", "item__place__parent__parent",
            "batch"))
    shown = []
    for line in lines:
        deliveries = movements.get((line.item_id, line.batch_id), [])
        reversed_count = sum(reversed_ for _, reversed_ in deliveries)
        mark = ""
        if reversed_count:
            mark = ("reversed" if reversed_count == len(deliveries)
                    else "partly")
        shown.append((line, deliveries, mark))
    return {"note": note,
            "state": note_states([note])[note.pk] if state is None else state,
            "lines": shown}


@vary_on_cookie
@vary_on_headers("HX-Request")
def note_list(request: HttpRequest) -> HttpResponse:
    """List the delivery notes, newest date first by default, then newest
    booking first; ``q`` selects those whose number or recipient holds
    the text regardless of case, and ``item`` those with a line of the
    item of that ID. The note ``selected`` names among those listed, else
    the first, is selected, in the view the cookie ``delivery-list-view``
    remembers."""
    q = request.GET.get("q", "").strip()
    chosen = request.GET.get("item", "").strip()
    order = SortOrder.from_query(request.GET, NOTE_COLUMNS, "date",
                                 default_descending=True)
    notes = DeliveryNote.objects.select_related("recipient").annotate(
        line_count=Count("lines")).order_by(*DeliveryNote._meta.ordering)
    chosen_id = parse_positive_int(chosen)
    if chosen_id is not None:
        chosen = str(chosen_id)
        notes = notes.filter(pk__in=DeliveryNote.objects.filter(
            lines__item_id=chosen_id).values("pk"))
    else:
        chosen = ""
    words = q.casefold()
    shown = [note for note in notes
             if not words or words in "\n".join([
                 note.number or "",
                 note.recipient.label if note.recipient else "",
                 note.recipient.label_de if note.recipient else "",
             ]).casefold()]
    shown = order.ordered(shown)
    states = note_states(shown)
    selected_note, selected = pick_selected(
        shown, request.GET.get("selected", ""), lambda note: note.pk)
    filter_pairs: list[tuple[str, str]] = []
    if q:
        filter_pairs.append(("q", q))
    if chosen:
        filter_pairs.append(("item", chosen))
    response = render(request, "inventory/note_list.html", {
        "notes": [(note, states[note.pk]) for note in shown],
        "selected_note": selected_note,
        "selected": selected,
        "order": order,
        "headers": order.headers(DELIVERIES, filter_pairs, selected,
                                 NOTE_CLASSES),
        **(note_context(selected_note, state=states[selected_note.pk],
                        lines=list(selected_note.lines.select_related(
                            "item__article__substance",
                            "item__place__parent__parent", "batch")))
           if selected_note else {}),
        "view": list_view(request, NOTE_COOKIE),
        "major": split_major(request, NOTE_SPLIT_COOKIE, "second"),
        "share": split_share(request, NOTE_COOKIE),
        "section": deliveries_section(DELIVERIES),
        "q": q,
        "chosen": chosen,
        "items": sorted(Item.objects.numbered().with_substance(),
                        key=Item.sort_key),
        "filtered": bool(filter_pairs),
        "reset": reset_url(DELIVERIES, order, selected),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    return htmx_list_push_url(
        request, response,
        f"{DELIVERIES}?{urlencode(pairs)}" if pairs else DELIVERIES)


def note_page(request: HttpRequest, pk: int) -> HttpResponse:
    """Show the delivery note PK with its lines, their movements and its
    history; answer 404 for an unknown ID."""
    note = get_object_or_404(
        DeliveryNote.objects.select_related("recipient").annotate(
            line_count=Count("lines")), pk=pk)
    from_maintenance = (note.historical
                        and request.GET.get("from") == "maintenance")
    return render(request, "inventory/note_page.html", {
        **note_context(note),
        "history": history_entries(note),
        "back_url": "/maintenance/" if from_maintenance else DELIVERIES,
        "back_text": (_("Historical delivery notes") if from_maintenance
                      else _("Delivery notes")),
    })


@vary_on_headers("HX-Request", "HX-Current-URL")
def note_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer an htmx request (``HX-Request: true``) with the details of
    the delivery note PK alone, and any other request with a redirect to
    the list with ``selected`` naming the note. Answer 404 for an
    unknown ID."""
    note = get_object_or_404(
        DeliveryNote.objects.select_related("recipient").annotate(
            line_count=Count("lines")), pk=pk)
    return htmx_detail_or_redirect(
        request, DELIVERIES, note.pk, "inventory/note_list.html#detail",
        lambda: note_context(note))


def _count(form: DeliveryRows, row: int) -> int | None:
    """Return the count posted in ROW of FORM as its field reads it, or
    None when it reads none above zero."""
    try:
        count = form.fields[f"count_{row}"].to_python(
            form.data.get(f"count_{row}"))
    except ValidationError:
        return None
    return count if count is not None and count > 0 else None


def _row_preview(form: DeliveryRows
                 ) -> tuple[DeliveryPreview, dict[int, Item]]:
    """Return FORM's preview and its chosen items keyed by row index."""
    today = timezone.localdate()
    raw_rows: list[tuple[int, int | None, int | None, int | None]] = []
    if form.is_bound:
        for row in form.row_indices:
            raw_rows.append((
                row,
                parse_positive_int(form.data.get(f"item_{row}")),
                parse_positive_int(form.data.get(f"batch_{row}")),
                _count(form, row),
            ))
    else:
        for row in form.row_indices:
            raw_rows.append((
                row,
                parse_positive_int(form.initial.get(f"item_{row}")),
                parse_positive_int(form.initial.get(f"batch_{row}")),
                parse_positive_int(form.initial.get(f"count_{row}")),
            ))
    item_ids = {item_id for _, item_id, _, _ in raw_rows
                if item_id is not None}
    batch_ids = {batch_id for _, _, batch_id, _ in raw_rows
                 if batch_id is not None}
    if item_ids:
        items = {item.pk: item for item in Item.objects.filter(
            pk__in=item_ids, article__article_number__isnull=False
        ).select_related("article__substance")}
        batches = (dict(Batch.objects.filter(
            pk__in=batch_ids).values_list("pk", "substance_id"))
            if batch_ids else {})
        stocks = item_stock_states(items.values(), today)
    else:
        items, batches, stocks = {}, {}, {}
    row_inputs = [
        DeliveryRowInput(
            index=row,
            item_id=item_id if item_id in items else None,
            batch_id=batch_id,
            batch_matches=(
                item_id in items and batch_id is not None
                and batches.get(batch_id) == items[item_id].article_id
            ),
            count=count,
        )
        for row, item_id, batch_id, count in raw_rows
    ]
    try:
        day = form.fields["date"].clean(form["date"].value())
    except ValidationError:
        day = today
    preview = delivery_preview(
        row_inputs, stocks, date=day, today=today,
        historical=isinstance(form, HistoricalNoteForm))
    chosen = {row: items[item_id] for row, item_id, _, _ in raw_rows
              if item_id is not None and item_id in items}
    return preview, chosen


def _preview_summary(preview: DeliveryPreview) -> str:
    """Return the localized row and container sum text for PREVIEW."""
    rows_text = ngettext(
        "%(count)s row", "%(count)s rows", preview.row_count
    ) % {"count": preview.row_count}
    containers_text = ngettext(
        "%(count)s container", "%(count)s containers", preview.container_sum
    ) % {"count": preview.container_sum}
    return f"{rows_text} · {containers_text}"


def _note_form_context(request: HttpRequest, form: DeliveryRows,
                       context: dict[str, Any], action: str
                       ) -> dict[str, Any]:
    """Return CONTEXT with FORM's preview and auxiliary links."""
    preview, chosen = _row_preview(form)
    new_batch = reverse("batch_new")
    batch_urls = {
        row: f"{new_batch}?" + urlencode({
            "substance": item.article_id, "next": action,
        })
        for row, item in chosen.items()
    }
    if isinstance(form, OpenForm) and not is_subdialog(request):
        recipient = form.fields["recipient"]
        recipient.subdialog_url = reverse(
            "term_new", kwargs={"vocabulary": "recipients"},
            query={"next": action})
        recipient.subdialog_label = _("New recipient")
    return {
        **context,
        "action": action,
        "new_batch": new_batch,
        "preview": preview,
        "row_sum": _preview_summary(preview),
        "row_entries": [((index, *fields), cell, batch_urls.get(index))
                        for (index, fields), cell
                        in zip(form.rows, preview.rows)],
    }


def _delivery_form(
    request: HttpRequest,
    form_class: type[DeliveryRows],
    book: Callable[[dict[str, Any], Callable[[], HttpResponse]], HttpResponse],
    context: dict[str, Any], *,
    suggest_number: Callable[[], str | None] | None = None,
) -> HttpResponse:
    """Serve the delivery form, its row preview, or its booking response."""
    def unbound_form(prefill: Sequence[str] = ()) -> DeliveryRows:
        if suggest_number is None:
            return form_class(prefill=prefill)
        return form_class(prefill=prefill, suggestion=suggest_number())

    def fresh_form() -> HttpResponse:
        empty = unbound_form()
        return render_form(
            request, empty,
            _note_form_context(request, empty, context, request.path),
            "inventory/note_form.html")

    if request.method == "POST":
        if "preview" in request.POST:
            form = form_class(request.POST)
            preview, _chosen = _row_preview(form)
            return render(request, "inventory/note_form.html#preview", {
                "preview": preview,
                "row_sum": _preview_summary(preview),
            })
        form = form_class(request.POST)
        if form.is_valid():
            try:
                return book(form.cleaned_data, fresh_form)
            except ValidationError as refused:
                show_refusal(form, refused, form.cleaned_data.get("rows"))
    else:
        form = unbound_form(request.GET.getlist("item"))
    return render_form(
        request, form, _note_form_context(
            request, form, context, request.get_full_path()),
        "inventory/note_form.html")


@form_view
def note_historical(request: HttpRequest) -> HttpResponse:
    """Record a historical delivery note for the signed-in user.

    On GET, each eligible ``item`` in the query prefills one row.
    """
    def book(data: dict[str, Any], fresh: Callable[[], HttpResponse]
             ) -> HttpResponse:
        note = bookings.book_historical_note(
            request.user, date=data["date"], lines=data["lines"],
            number=data["number"], recipient=data["recipient"],
            note=data["note"])
        text = _("Delivery note %(note)s booked.") % {"note": note}
        if "again" in request.POST:
            return saved_again(request, text, fresh, note, created=True)
        return saved(request, text, note_url(note), note, created=True)

    return _delivery_form(
        request, HistoricalNoteForm, book,
        {"title": _("Historical delivery note"),
         "cancel": reverse("maintenance"), "width": "sheet"},
        suggest_number=next_note_number)


def open_list(request: HttpRequest) -> HttpResponse:
    """List open deliveries by recipient, then by date and booking."""
    deliveries = bookings.open_deliveries().select_related(
        "item__article__substance", "batch", "user", "recipient"
    ).order_by("date", "booked_at", "pk")
    by_id: dict[int, Recipient] = {}
    groups: dict[int, list[Movement]] = defaultdict(list)
    for delivery in deliveries:
        if delivery.recipient is None:
            continue
        by_id[delivery.recipient_id] = delivery.recipient
        groups[delivery.recipient_id].append(delivery)
    ordered = sorted(by_id.values(), key=label_order)
    return render(request, "inventory/open_list.html", {
        "groups": [(recipient, groups[recipient.pk]) for recipient in ordered],
        "open_count": sum(len(ds) for ds in groups.values()),
        "section": deliveries_section(OPEN_DELIVERIES),
    })


@form_view
@vary_on_headers("HX-Target")
def open_new(request: HttpRequest) -> HttpResponse:
    """Book deliveries to a recipient or for own use.

    Each ``item`` in the query puts that item into a row of its own.
    """
    def book(data: dict[str, Any], fresh: Callable[[], HttpResponse]
             ) -> HttpResponse:
        deliveries = bookings.book_open(
            request.user, date=data["date"], lines=data["lines"],
            recipient=data["recipient"], own_use=data["own_use"],
            note=data["note"])
        count = len(deliveries)
        if data["own_use"]:
            text = ngettext(
                "%(count)s delivery for own use booked.",
                "%(count)s deliveries for own use booked.", count
            ) % {"count": count}
        else:
            text = ngettext(
                "%(count)s open delivery booked.",
                "%(count)s open deliveries booked.", count
            ) % {"count": count}
        if "again" in request.POST:
            return saved_again(request, text, fresh)
        return saved(request, text, OPEN_DELIVERIES)

    return _delivery_form(
        request, OpenForm, book,
        {"title": _("Book delivery"), "cancel": OPEN_DELIVERIES,
         "width": "sheet", "preview_on_date_change": True})


def _collect_start(request: HttpRequest, title: str,
                   counts: dict[int, int],
                   recipients: dict[int, Recipient]) -> HttpResponse:
    """Answer REQUEST with the first state of the collection flow.

    With RECIPIENTS, the recipients with open deliveries by ID, the
    page lists each with its number of open deliveries from COUNTS and
    a link to its collection form; without any, it says there are none
    and links to the open-delivery form. Both are titled TITLE.
    """
    dialog = for_dialog(request)
    choices = [
        (recipient, counts[recipient.pk],
         reverse("note_new", query={"recipient": recipient.pk}))
        for recipient in sorted(recipients.values(), key=label_order)]
    return render(
        request, "inventory/note_start.html#form" if dialog
        else "inventory/note_start.html",
        {"title": title, "dialog": dialog, "cancel": DELIVERIES,
         "choices": choices})


@form_view
def note_new(request: HttpRequest) -> HttpResponse:
    """Make a delivery note from the open deliveries of one recipient.

    The query's ``recipient`` names the recipient by ID. A GET, or a
    POST without ``recipient``, naming no recipient with open
    deliveries shows the collection form of the only recipient that has
    any, else a choice of those recipients, else a note that there are
    none. A POST naming a recipient collects its chosen deliveries and
    shows a refusal on the form when the recipient is unknown or a
    chosen delivery is no longer open to it.
    """
    value = request.GET.get("recipient", "")
    pk = term_id(value.strip())
    posted = request.method == "POST" and bool(value)
    title = _("New delivery note")
    if posted:
        recipient = Recipient.objects.filter(pk=pk).first()
    else:
        counts = dict(bookings.open_deliveries().filter(
            recipient__isnull=False).values("recipient_id").annotate(
                count=Count("pk")).values_list("recipient_id", "count"))
        recipients = Recipient.objects.in_bulk(counts)
        recipient = recipients.get(pk)
        if recipient is None:
            if len(recipients) != 1:
                return _collect_start(request, title, counts, recipients)
            (recipient,) = recipients.values()
        value = str(recipient.pk)

    form = CollectForm(
        request.POST if posted else None, recipient=recipient,
        suggestion=None if posted else next_note_number())

    def book(data: dict[str, Any]) -> HttpResponse:
        note = bookings.collect_note(
            request.user, recipient=recipient,
            deliveries=list(data["delivery"]), date=data["date"],
            number=data["number"], note=data["note"])
        return saved(request, _("Delivery note %(note)s booked.")
                     % {"note": note}, note_url(note), note, created=True)

    shown = recipient.shown_label if recipient is not None else value
    return form_page(request, form, book,
                     {"title": title,
                      "context_line": f"{_('Recipient')}: {shown}",
                      "width": "sheet",
                      "action": reverse("note_new",
                                        query={"recipient": value}),
                      "cancel": OPEN_DELIVERIES},
                     "inventory/collect_form.html")


@form_view
def note_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Change the number, recipient and note of the delivery note PK."""
    note = get_object_or_404(
        DeliveryNote.objects.select_related("recipient"), pk=pk)

    def book(data: dict[str, Any]) -> HttpResponse:
        try:
            if form.has_changed():
                with transaction.atomic():
                    form.instance._history_user = request.user
                    form.save()
        except IntegrityError as error:
            diag = getattr(error.__cause__, "diag", None)
            if (getattr(diag, "constraint_name", None)
                    == "inventory_deliverynote_number_key"):
                raise Refused({"number": _(
                    "Another delivery note has this number.")}) from error
            raise
        return saved(request, _("Delivery note %(note)s saved.")
                     % {"note": note}, note_url(note), note)

    form = NoteEditForm(request.POST if request.method == "POST" else None,
                        instance=note)
    return form_page(request, form, book,
                     {"title": _("Edit"), "context_line": str(note),
                      "cancel": note_url(note)})


@form_view
def note_reverse(request: HttpRequest, pk: int) -> HttpResponse:
    """Mark the historical delivery note PK reversed."""
    note = get_object_or_404(
        DeliveryNote.objects.select_related("recipient"), pk=pk)

    def book(data: dict[str, Any]) -> HttpResponse:
        bookings.reverse_historical(request.user, note, note=data["note"])
        return saved(request, _("Delivery note %(note)s reversed.")
                     % {"note": note}, note_url(note), note)

    return form_page(
        request,
        ReversalForm(request.POST if request.method == "POST" else None), book,
        {"title": _("Reverse"), "context_line": str(note),
         "cancel": note_url(note)})
