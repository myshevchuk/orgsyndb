# Design: Article and item workflows

## 1. Shared subdialog, `safe_next`, and `HX-Target` infrastructure

- Move `safe_next(request)` from `webapp/inventory/views/batches.py` into `webapp/orgsyndb_web/dialogs.py` so `batch_new`, `article_new`, and `substance_new` all share one validated local-path helper (leading `/`, not `//` or `/\`, no control characters, same host/scheme via `url_has_allowed_host_and_scheme`).
- In `webapp/orgsyndb_web/dialogs.py`:
  - Add `"article": ("article", "key")` to `SELECTION` (with `@property def key(self) -> str: return self.substance.key` on `inventory.models.Article`).
  - Keep `is_subdialog(request)` and `dialog_auto_id(request)`.
- Add `@vary_on_headers("HX-Target")` on `article_new`, `item_new`, and `substance_new` (matching `batch_new`) since `HX-Target` controls `dialog_auto_id`, POST target, and inline subdialog link suppression.
- In `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`:
  - When `field.field.subdialog_url` is set, render:
    ```html
    <div class="lab-input-action" data-controller="subdialog-select">{{ field }}<a class="lab-button" href="{{ field.field.subdialog_url }}" data-subdialog>{{ field.field.subdialog_label }}</a></div>
    ```
  - Never attach `subdialog_url` when `is_subdialog(request)` is True (there is a single `#lab-subdialog` element, so nested sub-sub-dialogs are never offered, on GET or after validation errors).
- In `webapp/orgsyndb_web/static/lab.js`:
  - Register `SubdialogSelectController` (`data-controller="subdialog-select"`):
    - Listens on `this.element` for `lab:subdialog-saved`.
    - Reads `key`, `label`, and optional `substance` from `event.detail`.
    - Finds the `<select>` inside `this.element`. Finds or creates `<option value="key">label</option>` (setting `option.dataset.substance = substance` when provided) and appends it to `select` if newly created.
    - If `select.tomselect` is active, registers `{ value: key, text: label, $option: option }` via `addOption` (preserving the native `<option>` and its `data-substance` attribute, matching `SearchableSelectController`) and calls `setValue(key, true)`, then dispatches a bubbling `change` event on `select` so `BatchNarrowController` immediately narrows to the new article's substance and `FormDialogController` marks the dialog dirty. Otherwise sets `select.value = key` and dispatches bubbling `change`.

## 2. Article creation and editing

- URL routing in `webapp/inventory/urls.py`:
  - `path("end-products/new-article/", views.article_new, name="article_new")` — under `end-products/` right beside `end-products/new/`, so it can NEVER shadow `articles/<str:key>/` or `end-products/articles/<str:key>/` for a valid substance key `new`.
  - `path("articles/<str:key>/edit/", views.article_edit, name="article_edit")`.
- `inventory.bookings.create_article(user, *, substance: Substance, article_number: str | None = None, category: ArticleCategory | None = None) -> Article`:
  - Normalizes `number = _number(article_number)` (`""` → `None`).
  - Validates `Article(substance=substance, article_number=number, category=category)` via `_checked(...)` when `number` is non-None.
  - Inside `transaction.atomic()`: takes `lock.hold()`, locks `Substance.objects.select_for_update().filter(pk=substance.pk).first()`, refuses at `substance` if `Article.objects.filter(pk=substance.pk).exists()` (`_("This substance already has an article.")`), refuses at `article_number` if `number is not None and number_taken(None, number)`, checks `_checked(article)`, and saves with `_attributed(article, user).save(force_insert=True)`.
- `registry.forms.SubstanceKeyField`:
  - Accept optional `exclude_articles: bool = False` (default `False` so all existing callers continue offering every substance). When `exclude_articles=True`, both offered choices AND `clean()` enforce `article__isnull=True` (refusing an already-assigned substance with `"This substance already has an article."`).
- `inventory.forms.ArticleForm`:
  - `substance = SubstanceKeyField(exclude_articles=True)`. When `subdialog_url` is provided (not in `#lab-subdialog`), sets `subdialog_url = f"/lab/registry/substances/new/?next={quote(form_url, safe='')}"` and `subdialog_label = _("New substance")`.
  - `article_number`: optional `CharField(max_length=30, required=False, widget=ARTICLE_NUMBER, help_text=ARTICLE_NUMBER_HELP)`, strictly validated against `article_number_format` when non-empty.
  - `category`: optional `TermRecordField(ArticleCategory, label=_("Category"))`.
- `inventory.forms.ArticleEditForm`:
  - `category`: optional `TermRecordField(ArticleCategory, label=_("Category"))`, initialized to `article.category.key` when set.
  - Saves via `bookings.set_category(user, article, data["category"])`.
- Views in `webapp/inventory/views/articles.py`:
  - `article_new(request)`: uses `@form_view`, `@vary_on_headers("HX-Target")`, `dialog_auto_id(request)`, `safe_next(request)`. Returns `saved(request, _("Article %(article)s created.") % {"article": article.heading}, return_to or article_url(article), article, created=True, extra={"key": article.key, "label": article.heading, "substance": article.key})`.
  - `article_edit(request, key)`: 404 if no article exists for `key`. Title is `_("Edit")` with `context_line=article.heading` (matching `item_edit`, `batch_edit`, `vessel_edit`). Returns `saved(request, _("Article %(article)s saved.") % {"article": stored.heading}, article_url(stored), stored)`.
- Templates:
  - `article_list.html`:
    - Primary button: `Neuer Artikel` → `/lab/inventory/end-products/new-article/` (`data-dialog`).
    - `<c-split ... kind="article">` so creating an article in a dialog selects it on the article list when visible.
    - Detail pane: `Artikelnr. eintragen` as primary when unnumbered, else `Neues Gebinde` (`/lab/inventory/end-products/new/?article={{ article.substance.key|urlencode }}`, `data-dialog`); `<c-slot name="menu">` holds `Neues Gebinde` (when unnumbered) and `Bearbeiten` (`/lab/inventory/articles/{{ article.substance.key|urlencode }}/edit/`, `data-dialog`).
  - `article_page.html`:
    - Signed-in actions: `Artikelnr. eintragen` (primary when unnumbered), `Neues Gebinde` (primary when numbered, else secondary), and `Bearbeiten`.

## 3. Decoupled `Neues Gebinde` (`ItemForm`) & `Gebinde bearbeiten` (`ItemEditForm`)

- `inventory.bookings.create_item(user, *, article: Article, size: Decimal, unit: str, quantity: int, batch: Batch | None = None, note: str = "", date: Date | None = None, stocked_on: Date | None = None, place: StoragePlace | None = None) -> Item`:
  - Inside `transaction.atomic()`: takes `lock.hold()`, locks the article row with `Article.objects.select_for_update().filter(pk=article.pk).first()`, refuses at `article` (`_("This article no longer exists.")`) if it disappeared concurrently, verifies `batch.substance_id == article.pk` when `batch` is given, and creates the `Item`, `BatchStock` share(s), and opening `Movement` atomically. Removes `_article_for`.
- `inventory.forms.ArticleSelect` & `ArticleKeyField`:
  - Searchable choice over `Article.objects.select_related("substance")`, ordered by `article_number` (nulls last, natural order) then `substance.shown_name` case-insensitively.
  - Option value is `article.substance.key`; option label is `article.heading`; each `<option>` carries `data-substance="<key>"` so `BatchField(follows="article")` works directly with `BatchNarrowController`.
- `inventory.forms.ItemForm`:
  - Fields in order: `article`, `size`, `unit`, `quantity`, `batch` (`follows="article"`), `stocked_on`, `place`, `note`.
  - Attaches `subdialog_url` (`/lab/inventory/end-products/new-article/?next=<encoded_form_url>`) and `subdialog_label` (`_("New article")`) to `article` when not in `#lab-subdialog`.
  - `item_new` uses `@vary_on_headers("HX-Target")` and `dialog_auto_id(request)`, and supports `?article=<key>` in GET to pre-select that article (ignoring unknown keys).
- `inventory.forms.ItemEditForm`:
  - Fields: `status`, `stocked_on`, `place`, `note` (no `category`).
- `webapp/registry/views.py` (`substance_new`):
  - Uses `@vary_on_headers("HX-Target")`, `dialog_auto_id(request)`, and `safe_next(request)` for cancel and page redirect.
  - Passes `extra={"key": record.key, "label": f"{record.shown_name} · {record.key}"}` to `saved(...)`.
- `webapp/demo/seed.py`:
  - When seeding an `OpenItem`: if an `Article` already exists for the substance (e.g. preloaded by snapshot), reuse it and call `bookings.set_category(user, article, category)` when `category` is set (preserving demo categories and non-standard numbers like `NV-0007`); otherwise call `bookings.create_article(user, substance=substance, article_number=number, category=category)` first, then call `bookings.create_item(user, article=article, ...)`.
