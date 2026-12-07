"""Template context shared by the lab pages."""

from dataclasses import dataclass
from typing import Any

from django.http import HttpRequest
from django.utils import translation
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

from demo import data, models


@dataclass(frozen=True)
class Link:
    """A sidebar link with its section prefixes. By default the URL
    is its sole prefix. An empty tuple marks only an exact match."""

    label: Promise
    url: str
    sections: tuple[str, ...] | None = None


GROUPS = (
    (_("Lab"), (
        Link(_("Overview"), "/lab/", ()),
        Link(_("Synthesis"), "/lab/planning/",
             ("/lab/planning/", "/lab/tasks/")),
        Link(_("Procedures"), "/lab/procedures/",
             ("/lab/procedures/", "/lab/sequences/")),
        Link(_("Maintenance"), "/lab/maintenance/", ()),
    )),
    (_("Stock"), (
        Link(_("End products"), "/lab/inventory/end-products/",
             ("/lab/inventory/end-products/", "/lab/inventory/deliveries/",
              "/lab/inventory/items/")),
        Link(_("Lab stock"), "/lab/inventory/intermediates/",
             ("/lab/inventory/intermediates/", "/lab/inventory/chemicals/",
              "/lab/inventory/batches/", "/lab/inventory/vessels/")),
        Link(_("Substances"), "/lab/registry/",
             ("/lab/registry/substances/",)),
    )),
    (_("Master data"), (
        Link(_("Chemical classes"), "/lab/registry/chemical-classes/"),
        Link(_("Inventory groups"), "/lab/registry/groups/"),
        Link(_("Projects"), "/lab/registry/projects/"),
        Link(_("Reaction types"), "/lab/registry/reaction-types/"),
        Link(_("Article categories"), "/lab/registry/article-categories/"),
        Link(_("Recipients"), "/lab/registry/recipients/"),
        Link(_("Suppliers"), "/lab/registry/suppliers/"),
        Link(_("Storage places"), "/lab/registry/storage-places/"),
        Link(_("Lab notebooks"), "/lab/journal/"),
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
    return {"navigation": navigation(request.path, request.LANGUAGE_CODE),
            "demo_mark": models.current(),
            "demo_accounts": data.signing_in(),
            "demo_password": data.PASSWORD}
