## Why

A few backend modules have grown past the point where a change to one
booking, form or view can be made without reading a thousand lines
around it: `inventory/forms.py`, `inventory/bookings.py` and
`tasks/views.py` (with `tasks/task_views.py` importing back into it).
The same plumbing is written two or three times: the dynamic rows of
the delivery-note and collection forms, the history formatting of
three apps, the binding of posted forms, the HTMX check and the
priority order. The changes planned next for locking, the order
workbench, stock and procedures, settings and sub-dialogs all touch
these modules, so the seams come first.

## What Changes

- Split `src/inventory/forms.py` into the package `src/inventory/forms/`
  (`common`, `articles`, `items`, `notes`, `batches`, `vessels`), its
  `__init__` re-exporting the forms the views and admin import.
- Split `src/inventory/bookings.py` into the package
  `src/inventory/bookings/` (`common`, `articles`, `items`,
  `deliveries`, `vessels`, `flasks`), its `__init__` re-exporting the
  booking functions and refusals the rest of the code calls as
  `bookings.<name>`.
- Merge `src/tasks/views.py` and `src/tasks/task_views.py` into the
  package `src/tasks/views/` (`lists`, `outline`, `orders`, `stages`,
  `actions`, `work`) without the back-import; `tasks/urls.py` names
  the submodules.
- Move the booking previews (`delivery_preview`, `fill_preview`,
  `item_correction_preview`, `withdrawal_preview`, `transfer_preview`,
  `vessel_correction_preview` and their row types) from
  `src/inventory/figures.py` to `src/inventory/previews.py`.
- Add `src/orgsyndb_web/forms.py` with `DynamicRowForm`, the numbered
  `__n__` rows that `DeliveryRows` (inventory) and `RowForm`
  (collection) both implement, and base both on it.
- Add `src/orgsyndb_web/history.py` with the value formatting, field
  diffs, relation lookup and chronological merge that
  `inventory/history.py`, `tasks/history.py` and
  `collection/history.py` each implement, leaving them their fields and
  labels.
- Make `@form_view` (`src/orgsyndb_web/dialogs.py`) accept only GET and
  POST, and bind the form views' forms with
  `request.POST if request.method == "POST" else None` instead of
  `request.POST or None`.
- Read HTMX requests in `tasks` views through `for_dialog` /
  `request.htmx` instead of the raw `HX-Request` header.
- Use the one `PRIORITY_ORDER` of `tasks.models` in `tasks`, `planning`
  views and the `planning` template tags.
- Share the dropping of a mode's unused fields from `self.data` in the
  forms that switch modes through one mixin.
- Word `BaseTreeTerm.clean()`'s nesting error with the model's plural
  name, so `StoragePlace` keeps its message word for word.
- Let models declare the main-list selection that `dialogs.SELECTION`
  now hard-codes for other apps' models.

## Why No Spec Changes

Every module split, shared base and shared history core keeps the
URLs, forms, fields, templates, messages and database schema as they
are; nothing a page shows or a booking records changes, so
end-product-inventory, lab-journal, lab-registry, procedures,
task-tracker and lab-overview stay true. The web-app requirements on
dialogs ("Dialog forms", "Main lists") describe what a saved form's
`lab-saved` detail holds and which record a list selects; the
selection metadata moves from a map to the models and yields the same
detail. `BaseTreeTerm.clean()` renders the same message for storage
places. Two small edges of form views change where no requirement
speaks: a method other than GET or POST is now answered 405 rather
than handled as a GET, and a POST with an empty body is now validated
(showing required-field errors) instead of re-showing an unbound form.
No requirement describes either case, and neither is behaviour a user
reaches through the application's pages, so none is added.

## Impact

- Code: `src/inventory/` (forms, bookings, figures, previews,
  history, views), `src/collection/` (forms, history, views),
  `src/tasks/` (views, history, urls, forms), `src/planning/`,
  `src/journal/`, `src/registry/`, `src/vocabulary/models.py`,
  `src/orgsyndb_web/` (dialogs, new forms and history modules).
- Tests patching a function inside a split module, such as
  `bookings.flask_rests`, or importing a moved name need the patch or
  import aimed at the module that now holds it; no assertion changes.
- Risk: an import cycle or a missed re-export breaks a page at import
  time; the suite imports every view.

## Verification

- `uv run pytest` passes with no test assertion changed; the only test
  edits re-aim a `mock.patch` target or an import at a function's new
  module.
- `ORGSYNDB_DEBUG=true uv run python src/manage.py makemigrations
  --check --dry-run` reports no changes.
- `ORGSYNDB_DEBUG=true uv run python src/manage.py schema_diagram
  --check` passes.
- No module named in the split remains over roughly 600 lines.
