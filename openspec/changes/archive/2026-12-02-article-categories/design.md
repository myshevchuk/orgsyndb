## Context

`vocabulary.models.Term` is an abstract base (key, label, label_de,
shown_label) that inherits `LockedWrites`: every save holds the
snapshot lock (collection-import), because the four registry
vocabularies are in the snapshot. The registry's vocabulary pages and
term forms are generic over `registry.views.VOCABULARIES`. `Article`
(inventory) has `category = CharField(blank=True)`; `categories()` in
`inventory/views/common.py` lists the values in use; the item list sorts
by `item.category.casefold()`, filters `category == value`; the article
list filters the same way. The snapshot does not carry categories.

## Goals / Non-Goals

**Goals:** categories as records with a page; category chosen in a
picker; lists filter by key and show the shown label.

**Non-Goals:** permissions (later, owner); inline creation from the
picker (owner: created on the vocabulary page); the other free-text
fields (later changes).

## Decisions

**Model in `inventory`, base split in `vocabulary`.** Split `Term` into
an unlocked abstract `BaseTerm` (fields, ordering, `shown_label`,
`__str__`) and `Term(LockedWrites, BaseTerm)` for the registry's four.
`inventory.ArticleCategory(BaseTerm)` with `history = RecordedHistory()`.
Keeping it out of the `vocabulary` package keeps lab-registry
"Vocabularies" (four vocabularies, all in the snapshot) and the lock's
scope unchanged.

**Reference.** `Article.category = ForeignKey(ArticleCategory,
null=True, blank=True, on_delete=PROTECT, related_name="articles")`.
The migration removes the text column `category` from `Article` and
`HistoricalArticle` and adds `category_id`, as two operations, so that
existing text values are dropped, never cast to a key (no data
conversion before 1.0; the demo is reseeded). It is checked by
migrating a populated demo database and reseeding it.

**Page and forms.** `VOCABULARIES["article-categories"] =
(ArticleCategory, _("Article categories"))`; `uses()` counts articles;
flat, so no parent column. `term_form` works for any `BaseTerm` model
(it already builds on `Term` fields; it must accept the new base).
Menu entry under Stammdaten in `site/hugo.toml` after the existing
vocabularies.

**Forms.** A `CategoryField(ModelChoiceField)` over all categories by
shown label regardless of case, `to_field_name="key"`, marked
searchable, empty label `–`. New item: an empty choice leaves an
existing article's category as it is (as today's empty text does);
item edit: the choice is saved, empty clears it.

**Lists.** Both lists sort the category through the existing
`sort_value` of the shown label (web-app "Main lists": digit runs by
value, empty last both ways); filter by
`article.category.key`, offered categories in use by shown label;
search `q` in `label` and `label_de`. Article list likewise.
`select_related("article__category")` where rows are built.

## Risks / Trade-offs

- [Tests and demo texts that name categories by label] → the demo's
  categories get keys (e.g. `esters`); tests updated by the test writer.
- [History of `Article.category` stores ids] → `inventory/history.py`
  renders a category id by the term's current shown label, and an id
  whose term was deleted as `–`.
- [Demo cleanup] → `demo/seed.py` `clear()` deletes the categories
  after the articles (it does not clear a `parent`, which they lack);
  categories count as lab records (vocabulary terms) for the
  emptiness check.
- [Diagram] → `inventory_articlecategory` joins the exact table list;
  the committed diagram is regenerated with `schema_diagram`.

## Migration Plan

Generated schema migration; demo reseeded with `demo_data --replace`.
