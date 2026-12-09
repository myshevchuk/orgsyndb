"""The lab's page for entering records after the fact."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def maintenance(request: HttpRequest) -> HttpResponse:
    """Show the lab's maintenance actions and links for signed-in users."""
    return render(request, "inventory/maintenance.html")
