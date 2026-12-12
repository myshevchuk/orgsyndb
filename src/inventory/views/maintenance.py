"""The lab's page for entering records after the fact."""

from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from inventory.models import DeliveryNote
from inventory.views.notes import note_states


def maintenance(request: HttpRequest) -> HttpResponse:
    """Show the historical delivery notes, newest first, each with its
    number of rows and its reversal mark, and to a signed-in user the
    action that opens the historical delivery note form."""
    notes = list(DeliveryNote.objects.filter(historical=True)
                 .select_related("recipient")
                 .annotate(line_count=Count("lines"))
                 .order_by(*DeliveryNote._meta.ordering))
    states = note_states(notes)
    return render(request, "inventory/maintenance.html", {
        "notes": [(note, states[note.pk]) for note in notes]})
