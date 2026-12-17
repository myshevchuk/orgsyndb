"""Template context shared by the lab pages."""

from dataclasses import dataclass
from typing import Any

from django.http import HttpRequest
from django.utils import translation
from django.utils.functional import Promise, SimpleLazyObject
from django.utils.translation import gettext_lazy as _

from demo import data, models


@dataclass(frozen=True)
class Link:
    """A sidebar link with its section prefixes. By default the URL
    is its sole prefix. An empty tuple marks only an exact match."""

    label: Promise
    url: str
    sections: tuple[str, ...] | None = None


# The eight vocabulary pages, which together form the master data.
VOCABULARIES = tuple(f"/registry/{name}/" for name in (
    "chemical-classes", "reaction-types", "groups", "projects",
    "recipients", "suppliers", "storage-places", "article-categories"))

GROUPS = (
    (_("Lab"), (
        Link(_("Overview"), "/", ()),
        Link(_("Orders"), "/orders/", ("/orders/", "/planning/")),
        Link(_("Lab notebooks"), "/journal/"),
    )),
    (_("Library"), (
        Link(_("Substances"), "/registry/", ("/registry/substances/",)),
        Link(_("Procedures"), "/procedures/",
             ("/procedures/", "/sequences/")),
    )),
    (_("Stock"), (
        Link(_("End products"), "/inventory/end-products/",
             ("/inventory/end-products/", "/inventory/articles/",
              "/inventory/items/")),
        Link(_("Deliveries"), "/inventory/deliveries/open/",
             ("/inventory/deliveries/",)),
        Link(_("Lab stock"), "/inventory/intermediates/",
             ("/inventory/intermediates/", "/inventory/chemicals/")),
        Link(_("Batches"), "/inventory/batches/",
             ("/inventory/batches/", "/inventory/vessels/")),
    )),
    (_("Settings"), (
        Link(_("Master data"), VOCABULARIES[0], VOCABULARIES),
        Link(_("Maintenance"), "/maintenance/", ("/maintenance/",)),
    )),
)


def navigation(path: str, language: str) -> list[dict[str, Any]]:
    """Return the sidebar groups for PATH in LANGUAGE.

    The link to the page is marked with ``page``. When there is no
    exact match, mark the link whose section contains PATH with ``true``.
    """
    links = [link for _, group in GROUPS for link in group]
    current = next((link for link in links if link.url == path), None)
    mark = "page"
    if current is None:
        current = next(
            (link for link in links if path.startswith(
                (link.url,) if link.sections is None else link.sections)),
            None)
        mark = "true"

    with translation.override(language):
        return [
            {"label": str(label),
             "links": [{"url": link.url, "label": str(link.label),
                        "current": mark if link is current else ""}
                       for link in group]}
            for label, group in GROUPS
        ]


def shell(request: HttpRequest) -> dict[str, Any]:
    """Return the sidebar and demo sign-in information for REQUEST."""
    mark = SimpleLazyObject(models.current)
    return {
        "navigation": navigation(request.path, request.LANGUAGE_CODE),
        "demo_mark": mark,
        "demo_accounts": SimpleLazyObject(
            lambda: data.signing_in() if mark else ()),
        "demo_password": SimpleLazyObject(
            lambda: data.PASSWORD if mark else ""),
    }
