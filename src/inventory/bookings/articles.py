"""The bookings of articles: creating one, numbering it and setting
its category."""

from typing import Any

from django.db import IntegrityError, transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from inventory.bookings.common import Refused, _attributed, _checked
from inventory.models import Article, ArticleCategory
from orgsyndb_web import lock
from registry.models import Substance


def _number(article_number: str | None) -> str | None:
    """Return ARTICLE_NUMBER stripped, or None for none or an empty
    one."""
    return (article_number or "").strip() or None


def _stored_number(article_id: int) -> str | None:
    """Return the article number the article ARTICLE_ID has in the
    database."""
    return Article.objects.filter(pk=article_id).values_list(
        "article_number", flat=True).get()


def number_taken(article: Article | None, article_number: str) -> bool:
    """Whether an article other than ARTICLE has ARTICLE_NUMBER; ARTICLE
    is None for one not yet created."""
    others = Article.objects.filter(article_number=article_number)
    if article is not None:
        others = others.exclude(pk=article.pk)
    return others.exists()


NUMBER_TAKEN = gettext_lazy("Another article has this article number.")


def _numbered(user: Any, article: Article, number: str) -> None:
    """Give ARTICLE, which has no article number, NUMBER, recorded in its
    history as a change by USER; refuse a number another article has
    and an article that has one by now. The lock (``orgsyndb_web.lock``)
    is taken in the caller's transaction before anything is written."""
    lock.hold()
    if number_taken(article, number):
        raise Refused({"article_number": str(NUMBER_TAKEN)})
    if not Article.objects.filter(
            pk=article.pk, article_number__isnull=True).update(
                article_number=number):
        raise Refused({"article_number": _(
            "The article already has an article number.")})
    stored = Article.objects.get(pk=article.pk)
    _attributed(stored, user).save(update_fields=["article_number"])


def assign_article_number(user: Any, article: Article,
                          article_number: str) -> Article:
    """Give ARTICLE, which has no article number, ARTICLE_NUMBER,
    recorded in its history as a change by USER, and return the article
    as stored.

    Refuse an empty or too long ARTICLE_NUMBER, an article that already
    has one, and a number another article has.
    """
    number = _number(article_number)
    if number is None:
        raise Refused({"article_number": _("Enter an article number.")})
    _checked(Article(substance_id=article.pk, article_number=number))
    try:
        with transaction.atomic():
            _numbered(user, article, number)
    except IntegrityError as error:
        raise Refused({"article_number": str(NUMBER_TAKEN)}) from error
    return Article.objects.get(pk=article.pk)


def set_category(user: Any, article: Article,
                 category: ArticleCategory | None) -> Article:
    """Set and return ARTICLE with CATEGORY, attributed to USER.

    An unchanged category leaves the history as it is. With USER None,
    history uses the signed-in user of the request. Raise
    Article.DoesNotExist if the article has been deleted, or Refused
    if CATEGORY no longer exists.
    """
    try:
        with transaction.atomic():
            lock.hold()
            stored = Article.objects.select_related("substance").get(
                pk=article.pk)
            if stored.category_id != (None if category is None
                                      else category.pk):
                stored.category = category
                _checked(stored)
                if user is not None:
                    _attributed(stored, user)
                stored.save(update_fields=["category"])
    except IntegrityError as error:
        if (category is not None
                and not ArticleCategory.objects.filter(
                    pk=category.pk).exists()):
            raise Refused({"category": _(
                "This category no longer exists.")}) from error
        raise
    return stored


def create_article(user: Any, *, substance: Substance,
                   article_number: str | None = None,
                   category: ArticleCategory | None = None) -> Article:
    """Create and return the article of SUBSTANCE, attributed to USER.

    A blank ARTICLE_NUMBER is stored as None. CATEGORY is optional.
    Refuse a substance that already has an article, a number another
    article has, a deleted category, or a value its field does not
    allow.
    """
    number = _number(article_number)
    article = Article(substance=substance, article_number=number,
                      category=category)
    try:
        with transaction.atomic():
            lock.hold()
            Substance.objects.select_for_update().filter(
                pk=substance.pk).first()
            if Article.objects.filter(pk=substance.pk).exists():
                raise Refused({"substance": _(
                    "This substance already has an article.")})
            if number is not None and number_taken(None, number):
                raise Refused({"article_number": str(NUMBER_TAKEN)})
            _checked(article)
            _attributed(article, user).save(force_insert=True)
    except IntegrityError as error:
        if (category is not None
                and not ArticleCategory.objects.filter(
                    pk=category.pk).exists()):
            raise Refused({"category": _(
                "This category no longer exists.")}) from error
        if number is not None and number_taken(None, number):
            raise Refused({"article_number": str(NUMBER_TAKEN)}) from error
        if Article.objects.filter(pk=substance.pk).exists():
            raise Refused({"substance": _(
                "This substance already has an article.")}) from error
        raise
    return article
