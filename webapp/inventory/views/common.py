"""Shared paths, navigation, dialog, and URL helpers for inventory views."""

from collections.abc import Callable
from datetime import date
from functools import wraps
from typing import Any
from urllib.parse import urlencode, urlsplit

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.forms import BaseForm
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import pgettext_lazy
from django.views.decorators.vary import vary_on_headers
from django_htmx.http import HttpResponseClientRedirect, trigger_client_event

from inventory.bookings import Refused
from inventory.forms import show_refusal
from inventory.models import (Article, Batch, DeliveryNote, Item, Source,
                              Vessel)
from inventory.summaries import natural
from orgsyndb_web.lists import Section, section

LIST = "/lab/inventory/end-products/"
INTERMEDIATES = "/lab/inventory/intermediates/"
CHEMICALS = "/lab/inventory/chemicals/"
BATCHES = "/lab/inventory/batches/"
VESSELS = "/lab/inventory/vessels/"
DELIVERIES = "/lab/inventory/deliveries/"
OPEN_DELIVERIES = f"{DELIVERIES}open/"
BULK = "/lab/inventory/end-products/bulk/"
ARTICLES = "/lab/inventory/end-products/articles/"

VIEW_COOKIE = "item-list-view"
BULK_COOKIE = "bulk-list-view"
ARTICLE_COOKIE = "article-list-view"
NOTE_COOKIE = "delivery-list-view"
INTERMEDIATE_COOKIE = "intermediate-list-view"
CHEMICAL_COOKIE = "chemical-list-view"
BATCH_COOKIE = "batch-list-view"
VESSEL_COOKIE = "vessel-list-view"

ITEM_SPLIT_COOKIE = "item-list-split"
BULK_SPLIT_COOKIE = "bulk-list-split"
ARTICLE_SPLIT_COOKIE = "article-list-split"
NOTE_SPLIT_COOKIE = "delivery-list-split"
INTERMEDIATE_SPLIT_COOKIE = "intermediate-list-split"
CHEMICAL_SPLIT_COOKIE = "chemical-list-split"
BATCH_SPLIT_COOKIE = "batch-list-split"
VESSEL_SPLIT_COOKIE = "vessel-list-split"


def batch_source_text(batch: Batch) -> str:
    """Return the visible source text of BATCH as ``batch_source.html``
    shows it."""
    text = str(batch.get_source_display())
    if batch.source == "made" and batch.task_step_id is not None:
        return f"{text} · {batch.task_step.task.number}"
    if batch.supplier:
        return f"{text} · {batch.supplier}"
    return text


def bulk_vessels() -> Any:
    """Return the open vessels of the substances that have an article,
    with their batch, its step's task, the substance and its article
    read."""
    return Vessel.objects.open().filter(
        batch__substance__article__isnull=False
    ).with_substance().select_related("batch__task_step__task")


def end_products(current: str) -> Section:
    """Return the section of the end products for the menu band: the
    item list, the bulk list, the article list and the delivery list,
    each with the number of rows it shows without filters, marking
    CURRENT, the path of the list shown."""
    return section(_("End products"), current, (
        (LIST, pgettext_lazy("layer", "Containers"), Item.objects.count()),
        (BULK, pgettext_lazy("layer", "Bulk"), bulk_vessels().count()),
        (ARTICLES, pgettext_lazy("layer", "Articles"),
         Article.objects.count()),
        (DELIVERIES, pgettext_lazy("layer", "Deliveries"),
         DeliveryNote.objects.count())))


def _substances_in_stock(source: str) -> int:
    """Return the number of substances without an article that hold an
    open vessel of a batch from SOURCE."""
    return Vessel.objects.open().filter(
        batch__substance__article__isnull=True, batch__source=source
    ).values("batch__substance").distinct().count()


def lab_stock(current: str) -> Section:
    """Return the section of the lab stock for the menu band: the
    intermediate, commercial chemical, batch and vessel lists, each with
    the number of rows it shows without filters, marking CURRENT, the
    path of the list shown."""
    return section(_("Lab stock"), current, (
        (INTERMEDIATES, _("Intermediates"),
         _substances_in_stock(Source.MADE)),
        (CHEMICALS, _("Commercial chemicals"),
         _substances_in_stock(Source.BOUGHT)),
        (BATCHES, _("Batches"), Batch.objects.count()),
        (VESSELS, _("All vessels"), Vessel.objects.open().count())))


def oldest_vessel_order(vessel: Vessel) -> tuple[Any, ...]:
    """Order vessels by their batch's date, oldest first and undated
    vessels last, then by ID."""
    return (vessel.batch.date is None, vessel.batch.date or date.min,
            vessel.pk)


def open_vessels(item: Item | None = None) -> list[Vessel]:
    """Return the open vessels, those holding an amount above zero, of
    ITEM's substance, or of every substance when ITEM is None, by their
    batch's date, oldest first and undated ones last, then by ID, each
    with its batch, substance and the substance's article read."""
    return substance_vessels(None if item is None else item.article_id)


def substance_vessels(substance_id: int | None = None) -> list[Vessel]:
    """Return the open vessels of the substance with the ID
    SUBSTANCE_ID, or of every substance when it is None, in the order
    ``open_vessels`` gives."""
    vessels = Vessel.objects.open().with_substance()
    if substance_id is not None:
        vessels = vessels.filter(batch__substance_id=substance_id)
    return sorted(vessels, key=oldest_vessel_order)


def for_dialog(request: HttpRequest) -> bool:
    """Tell whether REQUEST asks for a form to show in the lab's dialog.

    That is an htmx request that is not htmx's reload of a page from its
    history, which needs the complete page.
    """
    return bool(request.htmx and not request.htmx.history_restore_request)


def sign_in_next(request: HttpRequest) -> str:
    """Return the address to which signing in leads back after REQUEST.

    That is the path and query of the page that made the htmx request
    REQUEST, named by its ``HX-Current-URL`` header, when the page is on
    the host of REQUEST; otherwise the path of REQUEST.
    """
    current = request.htmx.current_url or ""
    if current and url_has_allowed_host_and_scheme(
            current, {request.get_host()}, request.is_secure()):
        parts = urlsplit(current)
        return (parts.path or "/") + (f"?{parts.query}" if parts.query
                                      else "")
    return request.path


def item_form(view: Callable[..., HttpResponse]
              ) -> Callable[..., HttpResponse]:
    """Decorate the item form VIEW to need a signed-in user and to answer
    a request for a dialog (see ``for_dialog``).

    A request without a signed-in user is redirected to the sign-in page
    with ``next`` the path of the request. Where the request is for a
    dialog, the answer is instead ``204 No Content`` with ``HX-Redirect``
    to the sign-in page, whose ``next`` is the address of the page that
    made the request (see ``sign_in_next``), which htmx makes the page
    follow. Every answer varies with the headers ``HX-Request`` and
    ``HX-History-Restore-Request``.
    """
    signed_in = login_required(view)

    @wraps(view)
    @vary_on_headers("HX-Request", "HX-History-Restore-Request")
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any
                ) -> HttpResponse:
        if for_dialog(request) and not request.user.is_authenticated:
            return HttpResponseClientRedirect(
                redirect_to_login(sign_in_next(request)).url, status=204)
        return signed_in(request, *args, **kwargs)

    return wrapper


def render_form(request: HttpRequest, form: BaseForm,
                context: dict[str, Any], dialog: bool = False,
                template: str = "inventory/form.html") -> HttpResponse:
    """Render TEMPLATE with FORM and CONTEXT.

    When DIALOG is true and REQUEST is for a dialog (see ``for_dialog``),
    only the form's partial is rendered, to post from the dialog;
    otherwise the complete page is.
    """
    if dialog and for_dialog(request):
        return render(request, f"{template}#form",
                      {"form": form, "dialog": True, **context})
    return render(request, template, {"form": form, **context})


def form_page(request: HttpRequest, form: BaseForm,
              book: Callable[[dict[str, Any]], HttpResponse],
              context: dict[str, Any],
              template: str = "inventory/form.html",
              dialog: bool = False) -> HttpResponse:
    """Show FORM, or pass the cleaned data of the posted FORM to BOOK and
    return its response.

    A form with errors, and one whose booking is refused, shows again
    with the errors at their fields. CONTEXT goes to TEMPLATE beside the
    form. A true DIALOG lets a request for a dialog show the form alone
    (see ``render_form``).
    """
    if request.method == "POST" and form.is_valid():
        try:
            return book(form.cleaned_data)
        except Refused as refused:
            show_refusal(form, refused, form.cleaned_data.get("rows"))
    return render_form(request, form, context, dialog, template)


def saved(request: HttpRequest, text: str, target: str,
          record: Any = None) -> HttpResponse:
    """Leave the message TEXT and redirect to TARGET.

    When RECORD is given and REQUEST is for a dialog (see ``for_dialog``),
    the answer is instead ``204 No Content`` with an ``HX-Trigger``
    header that fires the event ``lab-saved`` naming RECORD's ID under
    ``article``, ``vessel`` or, for any other record, ``item``.
    """
    messages.success(request, text)
    if record is not None and for_dialog(request):
        key = ("article" if isinstance(record, Article)
               else "vessel" if isinstance(record, Vessel) else "item")
        return trigger_client_event(
            HttpResponse(status=204), "lab-saved", {key: record.pk})
    return redirect(target)


def item_url(item: Item, action: str = "") -> str:
    """Return the path of ITEM's page, or of its form ACTION."""
    return f"/lab/inventory/items/{item.pk}/" + (f"{action}/" if action
                                                 else "")


def article_url(article: Article) -> str:
    """Return the path of ARTICLE's page."""
    return f"/lab/inventory/articles/{article.substance.key}/"


def consumption_url(item: Item, year: int, quarter: int) -> str:
    """Return the path of ITEM's consumption form for the QUARTER of
    YEAR."""
    query = urlencode({"year": year, "quarter": quarter})
    return f"{item_url(item, 'consumption')}?{query}"


def batch_url(batch: Batch, action: str = "") -> str:
    """Return the path of BATCH's page, or of its form ACTION."""
    return f"/lab/inventory/batches/{batch.pk}/" + (
        f"{action}/" if action else "")


def vessel_url(vessel: Vessel, action: str = "") -> str:
    """Return the path of VESSEL's page, or of its form ACTION."""
    return f"/lab/inventory/vessels/{vessel.pk}/" + (
        f"{action}/" if action else "")


def note_url(note: DeliveryNote, action: str = "") -> str:
    """Return the path of NOTE's page, or of its form ACTION."""
    return f"/lab/inventory/deliveries/{note.pk}/" + (
        f"{action}/" if action else "")


def categories() -> Any:
    """The categories of the articles, for the category's
    ``datalist``."""
    return Article.objects.exclude(category="").order_by("category") \
        .values_list("category", flat=True).distinct()


def in_use(field: str) -> list[str]:
    """The values of the items' FIELD, ``compartment`` or ``box``, each
    once, in natural order."""
    return sorted(set(Item.objects.exclude(**{field: ""}).values_list(
        field, flat=True)), key=natural)


def locations() -> Any:
    """The locations of the vessels, for the location's ``datalist``."""
    return Vessel.objects.exclude(location="").order_by("location") \
        .values_list("location", flat=True).distinct()
