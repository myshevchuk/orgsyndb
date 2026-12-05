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
from tasks.models import TaskStep

JOURNAL = "/lab/journal/"


def notebook_url(notebook: Notebook, action: str = "") -> str:
    """Return the path of NOTEBOOK's page, or of its form ACTION."""
    return f"{JOURNAL}{notebook.code}/" + (f"{action}/" if action else "")


def notebook_list(request: HttpRequest) -> HttpResponse:
    """List the notebooks by code, each with its owner and the number of
    its entries."""
    return render(request, "journal/list.html", {
        "notebooks": Notebook.objects.select_related("user").annotate(
            entry_count=Count("entries")).order_by("code")})


def notebook_page(request: HttpRequest, code: str) -> HttpResponse:
    """Show the notebook CODE with its owner, its note and its entries by
    number, each with the procedures and the task steps that name it and
    the batches it made, in the order of their IDs; answer 404 for an
    unknown code."""
    notebook = get_object_or_404(Notebook.objects.select_related("user"),
                                 code=code)
    entries = notebook.entries.order_by("number").prefetch_related(
        Prefetch("procedures", queryset=Procedure.objects.order_by("key")),
        Prefetch("task_steps", queryset=TaskStep.objects.select_related(
            "task").order_by("task__number", "position")),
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
        request, NotebookForm(request.POST or None,
                              initial={"user": request.user.pk}),
        _("New lab notebook"), JOURNAL)


@form_view
def notebook_edit(request: HttpRequest, code: str) -> HttpResponse:
    """Change the owner and the note of the notebook CODE; answer 404 for
    an unknown code."""
    notebook = get_object_or_404(Notebook, code=code)
    return notebook_form(
        request, NotebookEditForm(request.POST or None, instance=notebook),
        _("Edit"), notebook_url(notebook), notebook.code)

