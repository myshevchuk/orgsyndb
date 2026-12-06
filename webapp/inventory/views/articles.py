"""The article page: an article with its sizes, forecast, bulk, tasks and
change history."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any
from urllib.parse import quote

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.vary import vary_on_headers

from inventory import bookings
from inventory.figures import Consumption, ConsumptionBatch
from inventory.forms import ArticleEditForm, ArticleForm, ArticleNumberForm
from inventory.history import history_entries
from inventory.models import Article, Item, Status
from inventory.numbering import next_article_number
from inventory.views.common import ARTICLES, article_url, substance_vessels
from orgsyndb_web.dialogs import (dialog_auto_id, form_page, form_view,
                                 is_subdialog, safe_next, saved)
from planning.plan import Plan
from tasks.models import State, Task


@dataclass(frozen=True)
class Size:
    """An item of an article with its CONSUMPTION and its RUNWAY_ON_HAND,
    the days its quantity lasts, None without demand."""

    item: Item
    consumption: Consumption
    runway_on_hand: float | None


@dataclass(frozen=True)
class TaskRow:
    """A task that matches an article, and whether it is LATE: planned
    or running with a slack below zero."""

    task: Task
    late: bool


def size_order(item: Item) -> tuple[bool, tuple[bool, Decimal]]:
    """Return the place of ITEM among the sizes of its article: the
    items whose status is active first, then the others, each group by
    container size as ``Item.container_order`` gives it."""
    return (item.status != Status.ACTIVE, item.container_order())


def task_order(task: Task) -> tuple[int, bool, int, int]:
    """Return the place of TASK among the tasks of an article: running
    ones first, then planned ones, each by number, then the others by
    end date, newest first and those without one last, then by
    number."""
    if task.state == State.RUNNING:
        return (0, False, 0, task.serial)
    if task.state == State.PLANNED:
        return (1, False, 0, task.serial)
    ended = task.ended
    return (2, ended is None, -ended.toordinal() if ended else 0,
            task.serial)


def article_parts(article: Article, today: date) -> dict[str, Any]:
    """Return the template context of the parts of ARTICLE that the
    article page and the article list's details share, as of TODAY: its
    ``article``, its ``sizes``, the ``found`` forecast, the open
    ``vessels`` of its substance and its ``tasks``.

    The forecast is the one the planning list shows for the article,
    None for an article without an article number.
    """
    items = sorted(Item.objects.with_substance().filter(article=article),
                   key=size_order)
    number = article.article_number
    plan = None if number is None else Plan(today, article_number=number)
    found = None if plan is None else plan.forecast(number)
    batch = ConsumptionBatch.load(items)
    entries = {} if found is None else {entry.item.pk: entry
                                        for entry in found.items}
    sizes = [Size(item, batch.consumption(item, today),
                  entries[item.pk].runway_on_hand if item.pk in entries
                  else None)
             for item in items]
    tasks = [TaskRow(task, plan is not None
                     and (plan.task_slack(task) or 0) < 0)
             for task in sorted(Task.objects.filter(
                 substance=article.substance), key=task_order)]
    return {
        "article": article,
        "sizes": sizes,
        "found": found,
        "vessels": substance_vessels(article.pk),
        "tasks": tasks,
    }


def article_page(request: HttpRequest, key: str) -> HttpResponse:
    """Show the article of the substance KEY with its sizes, forecast,
    open vessels of its substance, matching tasks and change history;
    answer 404 for a key that names no substance and for a substance
    without an article.

    The forecast is the one the planning list shows for the article,
    none for an article without an article number. The back link leads
    to the article list with the article selected.
    """
    article = get_object_or_404(
        Article.objects.select_related("substance", "category"),
        substance__key=key)
    return render(request, "inventory/article_page.html", {
        **article_parts(article, timezone.localdate()),
        "history": history_entries(article),
    })


@form_view
@vary_on_headers("HX-Target")
def article_new(request: HttpRequest) -> HttpResponse:
    """Create an article for a substance and return its choice to an
    opening dialog. A safe local next path sets the page return URL.
    """
    return_to = safe_next(request)
    subdialog_url = None
    if not is_subdialog(request):
        next_path = quote(request.get_full_path(), safe="")
        subdialog_url = f"/lab/registry/substances/new/?next={next_path}"
    form = ArticleForm(
        request.POST if request.method == "POST" else None,
        auto_id=dialog_auto_id(request), subdialog_url=subdialog_url)

    def book(data: dict[str, Any]) -> HttpResponse:
        article = bookings.create_article(request.user, **data)
        return saved(
            request, _("Article %(article)s created.")
            % {"article": article.heading}, return_to or article_url(article),
            article, created=True,
            extra={"key": article.key, "label": article.heading,
                   "substance": article.key})

    return form_page(request, form, book, {
        "title": _("New article"), "width": "wide",
        "cancel": return_to or ARTICLES,
    })


@form_view
def article_edit(request: HttpRequest, key: str) -> HttpResponse:
    """Edit the article's category, or answer 404 if KEY names no article."""
    article = get_object_or_404(
        Article.objects.select_related("substance", "category"),
        substance__key=key)
    form = ArticleEditForm(
        request.POST if request.method == "POST" else None, article=article)

    def book(data: dict[str, Any]) -> HttpResponse:
        try:
            stored = bookings.set_category(
                request.user, article, data["category"])
        except Article.DoesNotExist as error:
            raise Http404 from error
        return saved(request, _("Article %(article)s saved.")
                     % {"article": stored.heading}, article_url(stored),
                     stored)

    return form_page(request, form, book, {
        "title": _("Edit"), "context_line": article.heading,
        "cancel": article_url(article),
    })


@form_view
def article_number(request: HttpRequest, key: str) -> HttpResponse:
    """Give the article of the substance KEY, which has no article
    number, the number entered. Suggest the next number in the configured
    format. Answer 404 for a key that names no article without a number.
    Refuse a number another article has at the field.
    """
    article = get_object_or_404(Article.objects.select_related("substance"),
                                substance__key=key, article_number=None)
    page = article_url(article)

    def book(data: dict[str, Any]) -> HttpResponse:
        stored = bookings.assign_article_number(
            request.user, article, data["article_number"])
        return saved(request, _("Article %(article)s saved.")
                     % {"article": stored.heading}, page, stored)

    posted = request.method == "POST"
    form = ArticleNumberForm(
        request.POST if posted else None,
        suggestion=None if posted else next_article_number())
    return form_page(request, form, book,
                     {"title": _("Enter article number"),
                      "context_line": article.heading, "width": "compact",
                      "cancel": page})
