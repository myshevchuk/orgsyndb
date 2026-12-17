"""Article list and its details."""

from dataclasses import dataclass
from datetime import date
from urllib.parse import urlencode

from django.db.models import Min
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext_lazy
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from inventory.figures import counted_deliveries
from inventory.models import Article, Item
from inventory.summaries import natural
from inventory.views.articles import article_parts
from inventory.views.common import (ARTICLE_COOKIE, ARTICLE_SPLIT_COOKIE,
                                    ARTICLES, end_products)
from orgsyndb_web.lists import (SortOrder, SortColumn, htmx_detail_or_redirect,
                                reset_url,
                                htmx_list_push_url, list_view, pick_selected,
                                sort_value, split_major, split_share)
from vocabulary.models import term_id


@dataclass(frozen=True)
class ArticleRow:
    """An article of the article list with the day it was INTRODUCED
    and the day of its FIRST_DELIVERY, each None when it has none."""

    article: Article
    introduced: date | None
    first_delivery: date | None

    def searched(self) -> str:
        """The text the list's search looks in, folded for a comparison
        regardless of case: the article number, the category's labels,
        and the substance's name and German name."""
        substance = self.article.substance
        cat = self.article.category
        return "\n".join([self.article.article_number or "",
                          cat.label if cat else "",
                          cat.label_de if cat else "",
                          substance.name,
                          substance.name_de]).casefold()


ARTICLE_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("number", gettext_lazy("Article no."),
               lambda row: sort_value(row.article.article_number)),
    SortColumn("name", gettext_lazy("Name"),
               lambda row: sort_value(row.article.substance.shown_name)),
    SortColumn("category", gettext_lazy("Category"),
               lambda row: sort_value(
                   row.article.category.shown_label if row.article.category
                   else "")),
    SortColumn("introduced", gettext_lazy("Introduced"),
               lambda row: sort_value(row.introduced)),
    SortColumn("first_delivery", gettext_lazy("First delivery"),
               lambda row: sort_value(row.first_delivery)),
)
ARTICLE_CLASSES = {"name": "col-strong col-name"}


def article_rows() -> list[ArticleRow]:
    """Return every article as a row of the article list, in the list's
    default order: by article number, articles without one last, then by
    name regardless of case.

    The first delivery of an article is the earliest day of the
    deliveries and historical note lines of its items that count as
    consumption, own use excluded. The day it was introduced is the
    earlier of that day and the earliest ``stocked_on`` of its items.
    """
    stocked = dict(Item.objects.exclude(stocked_on=None).order_by()
                   .values_list("article_id")
                   .annotate(day=Min("stocked_on")))
    first: dict[int, date] = {}
    for delivery in counted_deliveries():
        if not delivery.own_use:
            article_id = delivery.item.article_id
            first[article_id] = min(delivery.day,
                                    first.get(article_id, delivery.day))
    articles = sorted(
        Article.objects.select_related("substance", "category"),
        key=lambda article: (
            article.article_number is None, article.article_number or "",
            article.substance.shown_name.casefold(), article.pk))
    rows = []
    for article in articles:
        days = [day for day in (stocked.get(article.pk),
                                first.get(article.pk)) if day]
        rows.append(ArticleRow(article, min(days, default=None),
                               first.get(article.pk)))
    return rows


@vary_on_cookie
@vary_on_headers("HX-Request")
def article_list(request: HttpRequest) -> HttpResponse:
    """List the articles in the requested or default order, with the
    days they were introduced and first delivered; ``q``, ``category``
    and ``unnumbered=1`` select among them. The article whose substance's
    ID ``selected`` names among those listed, else the first, is
    selected, in the view the cookie ``article-list-view`` remembers."""
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    category_id = term_id(category)
    unnumbered = request.GET.get("unnumbered") == "1"
    order = SortOrder.from_query(request.GET, ARTICLE_COLUMNS, "number")
    everything = article_rows()
    categories = sorted(
        {row.article.category for row in everything
         if row.article.category is not None},
        key=lambda cat: (natural(cat.shown_label), cat.pk))
    words = q.casefold()
    rows = order.ordered([
        row for row in everything
        if (not words or words in row.searched())
        and (not category or (category_id is not None
                              and row.article.category_id == category_id))
        and (not unnumbered or row.article.article_number is None)])
    chosen, selected = pick_selected(
        rows, request.GET.get("selected", ""),
        lambda row: row.article.pk)
    filter_pairs: list[tuple[str, str]] = []
    if q:
        filter_pairs.append(("q", q))
    if category:
        filter_pairs.append(("category", category))
    if unnumbered:
        filter_pairs.append(("unnumbered", "1"))
    response = render(request, "inventory/article_list.html", {
        "rows": rows,
        **(article_parts(chosen.article, timezone.localdate())
           if chosen else {}),
        "selected": selected,
        "order": order,
        "headers": order.headers(ARTICLES, filter_pairs, selected,
                                 ARTICLE_CLASSES),
        "view": list_view(request, ARTICLE_COOKIE),
        "major": split_major(request, ARTICLE_SPLIT_COOKIE, "first"),
        "share": split_share(request, ARTICLE_COOKIE),
        "q": q,
        "category": category,
        "category_id": category_id,
        "categories": categories,
        "unnumbered": unnumbered,
        "section": end_products(ARTICLES),
        "filtered": bool(filter_pairs),
        "reset": reset_url(ARTICLES, order, selected),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    return htmx_list_push_url(
        request, response,
        f"{ARTICLES}?{urlencode(pairs)}" if pairs else ARTICLES)


@vary_on_headers("HX-Request", "HX-Current-URL")
def article_detail(request: HttpRequest, substance_id: int) -> HttpResponse:
    """Show the details of the article for SUBSTANCE_ID in an HTMX pane.

    Redirect other requests to the article list with that ID selected.
    Answer 404 when the substance has no article.
    """
    article = get_object_or_404(
        Article.objects.select_related("substance", "category"),
        pk=substance_id)
    return htmx_detail_or_redirect(
        request, ARTICLES, article.pk,
        "inventory/article_list.html#detail", lambda: {
            **article_parts(article, timezone.localdate())})
