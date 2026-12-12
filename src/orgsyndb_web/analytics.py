"""The lab's analytics page."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def analytics(request: HttpRequest) -> HttpResponse:
    """Show the analytics page, which says what the section will hold."""
    return render(request, "orgsyndb_web/analytics.html")
