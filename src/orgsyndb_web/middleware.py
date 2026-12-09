"""Activate the configured interface language for each request."""

from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils import translation


class LanguageMiddleware:
    """Set the request and response language to ORGSYNDB_LANGUAGE."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]
                 ) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        language = settings.ORGSYNDB_LANGUAGE
        request.LANGUAGE_CODE = language
        with translation.override(language):
            response = self.get_response(request)
        response.headers.setdefault("Content-Language", language)
        return response
