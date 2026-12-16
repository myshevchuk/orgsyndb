"""The journal's pages and forms: the notebooks and their entries."""

from typing import Any

from django.db.models import Count, Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from collection.models import Procedure
from inventory.models import Batch
from journal.forms import NotebookEditForm, NotebookForm
from journal.models import Notebook
from orgsyndb_web.dialogs import form_page, form_view, saved
from tasks.models import Task

JOURNAL = "/journal/"


def notebook_url(notebook: Notebook) -> str:
    """Return the path of NOTEBOOK's page."""
    return f"{JOURNAL}{notebook.code}/"


def notebook_list(request: HttpRequest) -> HttpResponse:
    """List the notebooks by code, each with its owner and the number of
    its entries."""
    return render(request, "journal/list.html", {
        "notebooks": Notebook.objects.select_related("user").annotate(
            entry_count=Count("entries")).order_by("code")})


def notebook_page(request: HttpRequest, code: str) -> HttpResponse:
    """Show notebook CODE and its entries by number.

    Each entry lists the procedures, run and batches that name it.
    An unknown notebook answers 404.
    """
    notebook = get_object_or_404(Notebook.objects.select_related("user"),
                                 code=code)
    entries = notebook.entries.order_by("number").prefetch_related(
        Prefetch("run", queryset=Task.objects.with_run_numbers(
        ).select_related("order", "stage__entry__procedure")),
        Prefetch("procedures", queryset=Procedure.objects.order_by("key")),
        Prefetch("batches", queryset=Batch.objects.select_related(
            "substance").order_by("id")))
    return render(request, "journal/notebook.html", {
        "notebook": notebook, "entries": entries})


def notebook_form(request: HttpRequest, form: Any, title: str,
                  cancel: str, context_line: str = "") -> HttpResponse:
    """Show FORM headed TITLE, with CONTEXT_LINE naming the notebook it
    changes, or save the posted, valid FORM and answer the save with a
    message (see ``saved``), which leads a page to the saved notebook's
    page; a form with errors shows again. CANCEL is where cancelling
    leads."""

    def book(data: dict[str, Any]) -> HttpResponse:
        notebook = form.instance
        if notebook._state.adding or form.has_changed():
            notebook = form.save()
        return saved(request, _("Lab notebook %(code)s saved.")
                     % {"code": notebook.code}, notebook_url(notebook),
                     notebook)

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

