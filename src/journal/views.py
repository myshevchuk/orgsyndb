"""The journal's pages and forms: the notebooks and their entries."""

from typing import Any
from urllib.parse import urlencode

from django.db.models import Count, Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from collection.models import Procedure
from inventory.models import Batch
from journal.forms import NotebookEditForm, NotebookForm
from journal.models import Notebook
from orgsyndb_web.dialogs import form_page, form_view, saved
from orgsyndb_web.lists import (SortColumn, SortOrder, htmx_detail_or_redirect,
                                htmx_list_push_url, list_view, pick_selected,
                                reset_url, section, sort_value, split_major,
                                split_share)
from tasks.models import Task

JOURNAL = "/journal/"
NOTEBOOK_COOKIE = "notebook-list-view"
NOTEBOOK_SPLIT_COOKIE = "notebook-list-split"

NOTEBOOK_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("code", gettext_lazy("Notebook"),
               lambda nb: sort_value(nb.code)),
    SortColumn("owner", gettext_lazy("Owner"),
               lambda nb: sort_value(
                   f"{nb.user.initials} {nb.user.display_name}")),
    SortColumn("entries", gettext_lazy("Entries"),
               lambda nb: sort_value(nb.entry_count)),
    SortColumn("note", gettext_lazy("Note"),
               lambda nb: sort_value(nb.note)),
)
NOTEBOOK_CLASSES = {
    "code": "col-strong",
    "entries": "number",
}


def notebook_url(notebook: Notebook) -> str:
    """Return the path of NOTEBOOK's page."""
    return f"{JOURNAL}{notebook.code}/"


def _notebook_detail_context(notebook: Notebook) -> dict[str, Any]:
    """Return NOTEBOOK and its entries prefetched for the page or pane."""
    entries = list(notebook.entries.order_by("number").prefetch_related(
        Prefetch("run", queryset=Task.objects.with_run_numbers(
        ).select_related("order", "stage__entry__procedure")),
        Prefetch("procedures", queryset=Procedure.objects.order_by("key")),
        Prefetch("batches", queryset=Batch.objects.select_related(
            "substance").order_by("id"))))
    return {"notebook": notebook, "entries": entries}


@vary_on_cookie
@vary_on_headers("HX-Request")
def notebook_list(request: HttpRequest) -> HttpResponse:
    """List the notebooks as a main list, ordered by code by default.

    ``q`` filters by code, owner initials or display name, or note
    regardless of case; ``owner`` filters by the owner's initials.
    """
    q = request.GET.get("q", "").strip()
    owner = request.GET.get("owner", "").strip()
    order = SortOrder.from_query(request.GET, NOTEBOOK_COLUMNS, "code")
    all_notebooks = list(
        Notebook.objects.select_related("user").annotate(
            entry_count=Count("entries")).order_by("code"))
    owners_by_initials = {nb.user.initials: nb.user for nb in all_notebooks}
    owners = sorted(
        owners_by_initials.values(),
        key=lambda u: (u.initials.casefold(), u.display_name.casefold()))
    words = q.casefold()
    shown = [
        nb for nb in all_notebooks
        if (not owner or nb.user.initials == owner)
        and (not words or words in "\n".join((
            nb.code, nb.user.initials, nb.user.display_name, nb.note,
        )).casefold())
    ]
    shown = order.ordered(shown)
    selected_notebook, selected = pick_selected(
        shown, request.GET.get("selected", ""), lambda nb: nb.code)
    filter_pairs: list[tuple[str, str]] = []
    if q:
        filter_pairs.append(("q", q))
    if owner:
        filter_pairs.append(("owner", owner))
    detail = (_notebook_detail_context(selected_notebook)
              if selected_notebook else {"notebook": None, "entries": []})
    response = render(request, "journal/list.html", {
        "notebooks": shown,
        "selected_notebook": selected_notebook,
        "selected": selected,
        "order": order,
        "headers": order.headers(JOURNAL, filter_pairs, selected,
                                 NOTEBOOK_CLASSES),
        **detail,
        "view": list_view(request, NOTEBOOK_COOKIE),
        "major": split_major(request, NOTEBOOK_SPLIT_COOKIE, "second"),
        "share": split_share(request, NOTEBOOK_COOKIE),
        "section": section(_("Lab notebooks"), JOURNAL, (
            (JOURNAL, _("Lab notebooks"), len(all_notebooks)),)),
        "q": q,
        "owner": owner,
        "owners": owners,
        "owner_unknown": bool(owner) and owner not in owners_by_initials,
        "filtered": bool(filter_pairs),
        "reset": reset_url(JOURNAL, order, selected),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    return htmx_list_push_url(
        request, response,
        f"{JOURNAL}?{urlencode(pairs)}" if pairs else JOURNAL)


@vary_on_headers("HX-Request", "HX-Current-URL")
def notebook_detail(request: HttpRequest, code: str) -> HttpResponse:
    """Answer an htmx request with notebook CODE's details pane, or
    redirect to the list with ``selected`` naming it; 404 when unknown."""
    notebook = get_object_or_404(Notebook.objects.select_related("user"),
                                 code=code)
    return htmx_detail_or_redirect(
        request, JOURNAL, notebook.code, "journal/list.html#detail",
        lambda: _notebook_detail_context(notebook))


def notebook_page(request: HttpRequest, code: str) -> HttpResponse:
    """Show notebook CODE and its entries by number.

    Each entry lists the procedures, run and batches that name it.
    An unknown notebook answers 404.
    """
    notebook = get_object_or_404(Notebook.objects.select_related("user"),
                                 code=code)
    return render(request, "journal/notebook.html",
                  _notebook_detail_context(notebook))


def notebook_form(request: HttpRequest, form: Any, title: str,
                  cancel: str, context_line: str = "") -> HttpResponse:
    """Show FORM headed TITLE, with CONTEXT_LINE naming the notebook it
    changes, or save the posted, valid FORM and answer the save with a
    message (see ``saved``), which leads a page to the saved notebook's
    page; a form with errors shows again. CANCEL is where cancelling
    leads."""

    def book(data: dict[str, Any]) -> HttpResponse:
        notebook = form.instance
        adding = notebook._state.adding
        if adding or form.has_changed():
            notebook = form.save()
        extra = ({"select": {"kind": "notebook", "value": notebook.code}}
                 if adding else None)
        return saved(request, _("Lab notebook %(code)s saved.")
                     % {"code": notebook.code}, notebook_url(notebook),
                     notebook, created=adding, extra=extra)

    return form_page(request, form, book, {
        "title": title, "context_line": context_line, "cancel": cancel})


@form_view
def notebook_new(request: HttpRequest) -> HttpResponse:
    """Register a notebook, owned by the signed-in user unless the form
    names another account."""
    return notebook_form(
        request,
        NotebookForm(request.POST if request.method == "POST" else None,
                     initial={"user": request.user.pk}),
        _("New lab notebook"), JOURNAL)


@form_view
def notebook_edit(request: HttpRequest, code: str) -> HttpResponse:
    """Change the owner and the note of the notebook CODE; answer 404 for
    an unknown code."""
    notebook = get_object_or_404(Notebook, code=code)
    return notebook_form(
        request,
        NotebookEditForm(request.POST if request.method == "POST" else None,
                         instance=notebook),
        _("Edit"), notebook_url(notebook), notebook.code)
