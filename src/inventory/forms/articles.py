"""The forms of articles and their numbers."""

from typing import Any

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from inventory.forms.common import (ARTICLE_NUMBER, ARTICLE_NUMBER_HELP,
                                    CATEGORY_HELP, mark_suggested,
                                    validate_number_format)
from inventory.models import Article, ArticleCategory
from inventory.summaries import natural
from registry.forms import SubstanceField, SubstanceSelect
from registry.models import substance_id
from vocabulary.forms import TermRecordField


class ArticleForm(forms.Form):
    """Substance, optional number and optional category of a new article."""

    substance = SubstanceField(exclude_articles=True)
    article_number = forms.CharField(
        label=_("Article no."), max_length=30, required=False,
        widget=ARTICLE_NUMBER, help_text=ARTICLE_NUMBER_HELP)
    category = TermRecordField(ArticleCategory, label=_("Category"),
                               help_text=CATEGORY_HELP)

    def __init__(self, *args: Any, subdialog_url: str | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if subdialog_url:
            self.fields["substance"].subdialog_url = subdialog_url
            self.fields["substance"].subdialog_label = _("New substance")

    def clean_article_number(self) -> str | None:
        """Return the number or None if blank. Refuse a format mismatch."""
        number = self.cleaned_data["article_number"]
        if number:
            validate_number_format(number, "article_number_format")
        return number or None


class ArticleEditForm(forms.Form):
    """The optional category of an existing article."""

    category = TermRecordField(ArticleCategory, label=_("Category"),
                               help_text=CATEGORY_HELP)

    def __init__(self, *args: Any, article: Article, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if article.category_id is not None:
            self.initial.setdefault("category", article.category_id)


class ArticleField(forms.CharField):
    """A searchable choice of an article by its substance's ID."""

    def __init__(self) -> None:
        super().__init__(
            label=_("Article"), max_length=100,
            widget=SubstanceSelect(
                attrs={"data-controller": "searchable-choice"},
                choices=self.choices))

    @staticmethod
    def choices() -> list[tuple[str, str]]:
        """Return headings in article-number and shown-name order."""
        articles = sorted(
            Article.objects.select_related("substance"),
            key=lambda article: (article.article_number is None,
                                 natural(article.article_number or ""),
                                 article.name.casefold(), article.pk))
        return [("", ""), *((str(article.pk), article.heading)
                            for article in articles)]

    def clean(self, value: Any) -> Article:
        """Return the article with substance ID VALUE, or refuse it."""
        value = super().clean(value)
        article = Article.objects.select_related("substance").filter(
            pk=substance_id(value)).first()
        if article is None:
            raise ValidationError(
                forms.ChoiceField.default_error_messages["invalid_choice"],
                code="invalid_choice", params={"value": value})
        return article


class ArticleNumberForm(forms.Form):
    """The article number of an article that has none, required; the
    form does not save it."""

    article_number = forms.CharField(
        label=_("Article no."), max_length=30, widget=ARTICLE_NUMBER,
        help_text=_("Entered once, when the article is first delivered; "
                    "fixed from then on, and saved on the article for "
                    "every size of it."))

    def __init__(self, *args: Any, suggestion: str | None = None,
                 **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        mark_suggested(self, "article_number", suggestion)

    def clean_article_number(self) -> str:
        """Return the number or raise ValidationError for a format mismatch."""
        number = self.cleaned_data["article_number"]
        validate_number_format(number, "article_number_format")
        return number
