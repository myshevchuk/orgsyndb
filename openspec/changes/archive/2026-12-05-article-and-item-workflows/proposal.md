# Change: Article and item workflows (`Neuer Artikel`, `Artikel bearbeiten`, decoupled `Neues Gebinde`, inline subdialogs)

## Why

Currently, creating an `Article` is hidden inside the `Neues Gebinde` (`New item`) form: the article list's primary button says `Neues Gebinde`, and `ItemForm` mixes article-level fields (`substance`, `article_number`, `category`) with item-level fields (`size`, `unit`, `quantity`, `batch`, `stocked_on`, `place`, `note`). Similarly, editing an article's `category` is only possible through an item's edit form (`ItemEditForm`), even though `category` belongs to `Article`. This blurs the domain boundary between an `Article` (promoting a `Substance` to an end product) and an `Item` (a packaged container SKU of an existing `Article`).

## What Changes

- **Dedicated `Neuer Artikel` (`/lab/inventory/end-products/new-article/`) and `Bearbeiten` (`/lab/inventory/articles/<key>/edit/`) workflows:**
  - Add `/lab/inventory/end-products/new-article/` (`ArticleForm`, collision-free with any substance key such as `new`) to promote a `Substance` that does not yet have an `Article` into an `Article`, with optional `article_number` (validated strictly against `article_number_format` when provided, normalized to `None` when blank) and optional `category`.
  - Add `/lab/inventory/articles/<key>/edit/` (`ArticleEditForm`) to edit an `Article`'s `category` directly on the article.
  - Switch the primary action on `Endprodukte › Artikel` (`/lab/inventory/end-products/articles/`) from `Neues Gebinde` to `Neuer Artikel`, and add `Bearbeiten` and `Neues Gebinde` (`?article=<key>`) actions to the article details pane and article page.
  - Register `Article` in dialog created-record selection (`kind="article"` on `article_list.html`) so creating an article in a dialog selects it on the article list.
- **Decouple `Neues Gebinde` (`/lab/inventory/end-products/new/`) and `Gebinde bearbeiten` (`/lab/inventory/items/<id>/edit/`):**
  - Replace `substance`, `article_number`, and `category` on `ItemForm` with a single required searchable `article` choice (existing `Article`s, ordered by article number then name, posting the article's substance key, supporting `?article=<key>` pre-selection). Opening-count `batch` choices narrow automatically to the chosen article's substance.
  - Remove `category` from `ItemEditForm` (article category is now edited via `Bearbeiten` on the article).
  - Update `bookings.create_item` to take `article: Article` (preserving advisory + row lock safety against concurrent article deletion) and add `bookings.create_article` (removing the old implicit `_article_for` helper).
- **Reusable inline subdialog creation (`Neue Substanz` and `Neuer Artikel`):**
  - Add an inline `Neue Substanz` (`New substance`) `#lab-subdialog` link beside `substance` on `ArticleForm` pointing to `/lab/registry/substances/new/?next=<form_url>` (omitted when `ArticleForm` itself is already opened inside `#lab-subdialog`) and an inline `Neuer Artikel` (`New article`) `#lab-subdialog` link beside `article` on `ItemForm` pointing to `/lab/inventory/end-products/new-article/?next=<form_url>`.
  - Add a generic `subdialog-select` Stimulus controller in `lab.js` that appends the native `<option>` (with `data-substance` when provided), registers it with Tom Select via `$option`, selects it, and dispatches `change` so dependent controls like `batch` narrow immediately.
  - Wire `safe_next`, `dialog_auto_id`, `@vary_on_headers("HX-Target")`, and `saved(..., extra=...)` on `article_new`, `item_new`, and `substance_new`.

## Impact

- Affected specs: `end-product-inventory` (`Items`, `Articles`, `Inventory forms`, `Article page`, `Article list`, `Article categories`), `web-app` (`Substance links`, `Form dialogs`), `lab-registry` (`Registry forms`).
- Affected code:
  - `webapp/orgsyndb_web/dialogs.py`, `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`, `webapp/orgsyndb_web/static/lab.js`
  - `webapp/registry/views.py`, `webapp/registry/forms.py`
  - `webapp/inventory/models.py`, `webapp/inventory/bookings.py`, `webapp/inventory/forms.py`, `webapp/inventory/urls.py`, `webapp/inventory/views/articles.py`, `webapp/inventory/views/items.py`, `webapp/inventory/views/batches.py`, `webapp/inventory/views/__init__.py`
  - `webapp/inventory/templates/inventory/article_list.html`, `webapp/inventory/templates/inventory/article_page.html`
  - `webapp/demo/seed.py`
  - `webapp/inventory/locale/de/LC_MESSAGES/django.po` & `.mo`
  - Tests across `webapp/tests/`
