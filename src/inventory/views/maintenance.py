"""The lab's maintenance section and historical delivery note list."""

from urllib.parse import urlencode

from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory.models import DeliveryNote
from inventory.views.notes import (NOTE_CLASSES, NOTE_COLUMNS, note_context,
                                   note_states)
from orgsyndb_web.lists import (SortOrder, htmx_detail_or_redirect,
                                htmx_list_push_url, list_view, pick_selected,
                                reset_url, section, split_major, split_share)
from vocabulary.models import label_order, term_id

MAINTENANCE = "/maintenance/"
HISTORICAL_COOKIE = "historical-note-list-view"
HISTORICAL_SPLIT_COOKIE = "historical-note-list-split"


@vary_on_cookie
@vary_on_headers("HX-Request")
def maintenance(request: HttpRequest) -> HttpResponse:
    """List the historical delivery notes as a main list, newest first.

    ``q`` filters by number or recipient label regardless of case;
    ``recipient`` filters by a recipient's ID.
    """
    q = request.GET.get("q", "").strip()
    recipient = request.GET.get("recipient", "").strip()
    order = SortOrder.from_query(request.GET, NOTE_COLUMNS, "date",
                                 default_descending=True)
    all_notes = list(
        DeliveryNote.objects.filter(historical=True)
        .select_related("recipient")
        .annotate(line_count=Count("lines"))
        .order_by(*DeliveryNote._meta.ordering))
    recipients_by_id = {note.recipient_id: note.recipient
                        for note in all_notes if note.recipient is not None}
    recipients = sorted(recipients_by_id.values(), key=label_order)
    recipient_id = term_id(recipient) if recipient else None
    words = q.casefold()
    shown = [
        note for note in all_notes
        if (not recipient or (recipient_id is not None
                              and note.recipient_id == recipient_id))
        and (not words or words in "\n".join((
            note.number or "",
            note.recipient.label if note.recipient else "",
            note.recipient.label_de if note.recipient else "",
        )).casefold())
    ]
    shown = order.ordered(shown)
    states = note_states(shown)
    selected_note, selected = pick_selected(
        shown, request.GET.get("selected", ""), lambda note: note.pk)
    filter_pairs: list[tuple[str, str]] = []
    if q:
        filter_pairs.append(("q", q))
    if recipient:
        filter_pairs.append(("recipient", recipient))
    detail = (note_context(selected_note, state=states[selected_note.pk],
                           lines=list(selected_note.lines.select_related(
                               "item__article__substance",
                               "item__place__parent__parent", "batch")))
              if selected_note else {})
    response = render(request, "inventory/maintenance.html", {
        "notes": [(note, states[note.pk]) for note in shown],
        "selected_note": selected_note,
        "selected": selected,
        "order": order,
        "headers": order.headers(MAINTENANCE, filter_pairs, selected,
                                 NOTE_CLASSES),
        **detail,
        "view": list_view(request, HISTORICAL_COOKIE),
        "major": split_major(request, HISTORICAL_SPLIT_COOKIE, "second"),
        "share": split_share(request, HISTORICAL_COOKIE),
        "section": section(_("Maintenance"), MAINTENANCE, (
            (MAINTENANCE, _("Historical delivery notes"), len(all_notes)),)),
        "q": q,
        "recipient": recipient,
        "recipient_id": recipient_id,
        "recipients": recipients,
        "recipient_unknown": (bool(recipient)
                              and recipient_id not in recipients_by_id),
        "filtered": bool(filter_pairs),
        "reset": reset_url(MAINTENANCE, order, selected),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    return htmx_list_push_url(
        request, response,
        f"{MAINTENANCE}?{urlencode(pairs)}" if pairs else MAINTENANCE)


@vary_on_headers("HX-Request", "HX-Current-URL")
def maintenance_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer an htmx request with the historical delivery note PK's
    details pane, or redirect to ``/maintenance/?selected=<pk>``; answer
    404 when PK names no historical delivery note."""
    note = get_object_or_404(
        DeliveryNote.objects.filter(historical=True)
        .select_related("recipient")
        .annotate(line_count=Count("lines")), pk=pk)
    return htmx_detail_or_redirect(
        request, MAINTENANCE, note.pk, "inventory/maintenance.html#detail",
        lambda: note_context(note))
