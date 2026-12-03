## Design

### 1. Sub-dialog architecture (`#lab-subdialog`)

Delivery forms are normally opened inside `#lab-dialog`, which only hosts one
form at a time and ignores `a[data-dialog]` clicks while open. Opening
`batch_new` by navigating away would discard all unsaved delivery rows and
header fields.

- Add a sibling `<dialog id="lab-subdialog" class="lab-dialog"
  data-controller="subdialog" aria-labelledby="lab-subdialog-title">` with
  `<div id="lab-subdialog-body"></div>` in `base.html`. Native `<dialog>`
  elements stack cleanly in the browser top layer, and sibling placement
  prevents events inside `#lab-subdialog` from bubbling into `#lab-dialog`'s
  `DialogController`.
- `is_subdialog(request)` in `webapp/orgsyndb_web/dialogs.py` returns
  `for_dialog(request) and request.htmx.target == "lab-subdialog-body"`.
- `render_form` passes `dialog_id="lab-subdialog"` when `is_subdialog(request)`
  is true, else `"lab-dialog"`. `form.html` uses
  `hx-target="#{{ dialog_id|default:'lab-dialog' }}-body"` and
  `hx-disabled-elt="#{{ dialog_id|default:'lab-dialog' }} button"`, and
  `form_parts.html#head` uses
  `id="{{ dialog_id|default:'lab-dialog' }}-title"`. Regular `#lab-dialog`
  markup is unchanged.
- To avoid duplicate field `id` attributes (`id_date`, `id_number`, `id_note`)
  when `BatchForm` is mounted alongside `NoteForm` or `OpenForm`,
  `dialog_auto_id(request)` returns `"id_sub_%s"` when `is_subdialog(request)`
  is true and `"id_%s"` otherwise; `batch_new` passes
  `auto_id=dialog_auto_id(request)` to `BatchForm`.
- `saved()` / `finish()` / `_saved_detail()` in `dialogs.py` accept an
  optional `extra: dict[str, Any] | None = None` merged into the `lab-saved`
  event detail. When `is_subdialog(request)` is true, `saved()` does not queue
  a Django session message (preventing a stale message from leaking onto a
  later unrelated request). `batch_new` passes
  `extra={"label": str(batch), "substance": batch.substance.key,
  "substance_label": batch.substance.shown_name}`.
- `SubdialogController` in `lab.js`:
  - Intercepts plain clicks on `a[data-subdialog]` and loads `link.href` via
    `htmx.ajax("GET", href, { source: this._body, target: this._body,
    swap: "innerHTML" })`. Using `this._body` as both `source` and `target`
    prevents the dirty parent `#lab-dialog` from intercepting `htmx:confirm`.
  - Tracks unsaved changes (`_changed`) and reuses `#lab-dialog-discard` on
    cancel/Escape/close, matching `DialogController`. Escape with an open
    Tom Select or native select is handled by the picker first.
  - Handles `.lab-error-summary a` focus jumps scoped to `this._body`.
  - On `htmx:responseError` or `htmx:sendError` targeting `this._body` before
    open, falls back to `location.assign(href)`; on a failed POST while open,
    unlocks the sub-dialog and reloads only if necessary (or keeps the parent
    safe by closing/unlocking without wiping the parent draft). Specifically,
    on a POST `htmx:responseError` / `htmx:sendError` inside `#lab-subdialog`,
    unlock the sub-dialog so the user can retry or cancel without losing the
    parent delivery draft.
  - On `lab-saved` originating inside `#lab-subdialog`, closes `#lab-subdialog`
    without refreshing the background page, restores focus to the opener if
    the listener does not move focus, and dispatches a bubbling
    `lab:subdialog-saved` custom event on the opener link with `event.detail`.

### 2. Delivery row `Neue Charge` link & safe `next` on `batch_new`

- `safe_next(request)` in `webapp/inventory/views/batches.py` reads `next`
  from `request.GET` (falling back to `request.POST`) and accepts it only when
  it starts with `/` (not `//`) and passes
  `url_has_allowed_host_and_scheme(candidate, {request.get_host()},
  request.is_secure())`. When valid, `cancel` uses `next` and non-dialog
  `saved()` redirects to `next`; otherwise `cancel` uses `BATCHES` and
  non-dialog `saved()` redirects to `batch_url(batch)`. Because standalone
  `form.html` posts to the current URL (preserving `?substance=...&next=...`),
  `next` survives validation-error re-renders.
- Each delivery row in `note_form.html` (and the `<template>` row) renders an
  inline link `<a class="note-line-new-batch" data-subdialog="batch" ...>`
  inside `td.note-line-batch` below the batch picker:
  - Hidden when no item is selected in that row; visible when an item is
    selected.
  - `href` is `/lab/inventory/batches/new/?substance=<key>&next=<encoded_form_url>`
    where `<form_url>` is the delivery form's own `action` URL (which is
    `request.get_full_path()` initially, or `request.path` after `Save and add
    another`), encoded as a single `next` query value.
  - `DeliveryRowsController` updates the row's link visibility and `href`
    whenever `item_<n>` changes, reading `option.dataset.substance` and the
    form's `action` attribute (not `location.href`, which may be the list
    behind `#lab-dialog`).
  - On `lab:subdialog-saved` from a row's link:
    1. Creates `<option>` (setting `.value` and `.textContent`) and appends it
       to the `<optgroup data-substance="<substance>">` (creating the
       `<optgroup>` with `.label = detail.substance_label` and
       `dataset.substance = detail.substance` if absent) in every row's
       `batch_<n>` select and in the `<template>` row's batch select, updating
       `optionHomes` (adding the new group or option entry when tracked, and
       restoring any moved option before inserting).
    2. Calls `narrow(select)` on every row's batch select so Tom Select
       resyncs via `lab:options-changed`.
    3. If `detail.substance` matches the originating row's selected item's
       substance, sets that row's batch select value to `String(detail.batch)`
       (via Tom Select `setValue` when present, else native `.value` +
       `change`), focuses it, and schedules a preview refresh. If the user
       changed the substance in the sub-dialog to a different substance, the
       batch is still added under its substance but not selected in the
       originating row.

### 3. Unknown-batch hint in delivery row preview

- Add `unknown_share: int = 0` to `RowStockPreview` in
  `webapp/inventory/figures.py`.
- In `delivery_preview`, for any row with an item in `stocks`:
  - When the row is counted (`after is not None`), `unknown_share` is
    `remaining_shares[row.item_id].get(None, 0)` **after** the row's count is
    subtracted (so a row consuming the last 2 unknown containers shows
    `2 → 0` with `unknown_share = 0`, not a contradictory `davon 2 unbekannt`).
  - When the row is not counted (`after is None`: incomplete row, shortage
    `too_few`, or `historical=True`), `unknown_share` is
    `remaining_shares[row.item_id].get(None, 0)` **before** the row (the
    current unknown-batch share of the displayed `before` quantity).
- In `note_form.html#stock_cell`, when `cell.unknown_share` is positive,
  render `<span class="note-line-unknown">{% blocktranslate with count=cell.unknown_share %}{{ count }} unknown{% endblocktranslate %}</span>`
  (German: `davon %(count)s unbekannt`).

### 4. Transfer preview `Ort fehlt` hint

- Add `destination_missing: bool = False` parameter to `transfer_preview`
  (`webapp/inventory/figures.py`).
- In `_transfer_preview_lines` (`webapp/inventory/views/vessels.py`), set
  `destination_missing = False` whenever `"target" in errors or "location" in
  errors`; otherwise `destination_missing = target is None and location is
  None`.
- In `transfer_preview`, when `target is None and location is None and
  destination_missing`, append:
  ```python
  PreviewLine(label=_("New vessel"), mark=_("Location missing"))
  ```
  (German: `Neues Gefäß` / `Ort fehlt`).
- When both `target` and `location` are supplied, or either has an error,
  `destination_missing` is `False` and the source line is shown alone as
  before.
