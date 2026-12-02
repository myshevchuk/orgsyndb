## Why

The owner decided (2026-12-02) that fields naming recurring things are
chosen from pre-created records instead of typed: free text stays only
where a record writes something new each time. The article category is
free text today with a `datalist` of the values in use; the demo's
ten categories are typed by hand on every new article. Second of four
changes (after `picker-polish`; `recipients-suppliers` and
`storage-locations` follow).

## What Changes

- A new flat vocabulary, the article categories (`Artikelkategorien`),
  kept by the inventory, with a page `/lab/registry/article-categories/`
  and term forms like the other vocabularies, listed under Stammdaten.
- An article's category becomes a reference to one of its terms, or
  none; the new-item and item edit forms choose it in a searchable
  picker.
- The item and article lists filter by the category's key, show and
  sort by its shown label, and search its labels.
- The demo data writes its categories as terms with English and German
  labels; no data migration (the demo is reseeded).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: new Article categories; Articles, Item list,
  Inventory forms, Article list, Live inventory lists.
- `lab-registry`: Registry pages (the new vocabulary's page).
- `lab-demo`: Language of the demo texts (categories bilingual records).
- `database-diagram`: Tables and columns (the new table).

## Impact

- `inventory/models.py` (`ArticleCategory`, `Article.category` as a
  foreign key), a generated migration; `vocabulary` (a term base without
  the snapshot lock); `registry/views.py` (`VOCABULARIES`, uses);
  inventory forms, views (`categories()`), templates, admin, history;
  `demo/data.py`, `demo/seed.py`; `site/hugo.toml` menu; tests, README,
  translations.
