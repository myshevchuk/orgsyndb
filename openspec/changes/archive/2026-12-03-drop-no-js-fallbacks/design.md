# Design: Drop no-JavaScript fallbacks

## Context

The application was initially built with progressive-enhancement fallbacks for
browsers with scripts disabled. Those fallbacks now exist in four places:

1. **Delivery rows `add_row` POST round-trip**: `note_form.html` renders
   `Zeile hinzufügen` as `<button type="submit" name="add_row" value="1" formnovalidate>`,
   `lab.js` turns it into `type="button"`, and `notes.py` + `DeliveryRows(add_row=True)`
   handle a server-side unvalidated POST that appends one row.
2. **Live-list `Filter` submit button**: `filter_bar.html` renders
   `<button type="submit">Filter</button>`, and `lab.js` hides it on load and
   after every `htmx:afterSettle` via `hideLiveSubmits()`. Every `c-filter-bar`
   form in the application is a live `hx-get` form triggered by `submit`,
   `search from:#filter-q`, `input delay:200ms from:#filter-q`, and `change`.
3. **Split-view `:not([data-scripted])` CSS**: `lab.css` duplicates the
   `[data-scripted][data-view=...]` rules with
   `main:has(input[name="view"][value="details"]:checked) .split--outer:not([data-scripted])`
   and `main:not(:has(...))` fallbacks.
4. **Spec clauses and tests**: "without the script" / "without scripts" clauses
   across `web-app` and `end-product-inventory`, plus dedicated tests.

## Decisions

### 1. Keep full-page form URLs, GET filter forms, and server-side validation

- Full-page form URLs (`/lab/.../new/`, `/edit/`, `/fill/`, etc.) remain
  complete pages for reloads, bookmarks, new tabs, and direct tests.
- Live-list filter forms keep `method="get"` and `action="..."` so URLs stay
  canonical and bookmarkable; only the hidden fallback `<button type="submit">`
  and `hideLiveSubmits` are removed. Enter inside `#filter-q` continues to
  submit implicitly (and via HTMX `search from:#filter-q`). Retiring the hidden
  submit button intentionally drops the macOS Chrome quirk where pressing Enter
  on a closed native `<select>` could activate the hidden submit button, since
  changing any select or checkbox already applies immediately via `change`.
- Native `<select>` elements remain the underlying form controls submitted to
  Django so server-side validation and tests continue to work identically.

### 2. Remove `add_row` server round-trip

- `DeliveryRows.__init__` drops the `add_row: bool = False` parameter.
- `_delivery_form` drops the `if "add_row" in request.POST:` branch.
- `note_form.html` renders `Zeile hinzufügen` directly as `<button type="button"
  class="lab-button note-lines-add" data-lab-action="delivery-rows#add"
  data-delivery-rows-target="add">` (no `name="add_row"`, `value="1"`, or
  `formnovalidate`).
- `DeliveryRowsController._syncControls` no longer sets `type = "button"` on
  the existing button or `name = "add_row"` / `value = "1"` on a dynamically
  created one.

### 3. Use server-rendered `data-view` directly in split-view CSS

- `split.html` already renders `data-view="table"` or `data-view="details"` on
  `.split--outer` from the server.
- In `lab.css`, remove both the `:not([data-scripted])` fallback selectors and
  the `[data-scripted]` qualifier on `.split.split--outer[data-view="table"]`
  and `.split.split--outer[data-view="details"]` (at both screen widths). This
  avoids any flash of wrong layout on first paint before deferred `lab.js`
  connects `MasterDetailController` (e.g. Planning defaulting to Details).
- `MasterDetailController` still sets `data-scripted` and updates `data-view`
  when switching views so existing controller tests keep passing cleanly.

## Alternatives Considered

- **Removing full-page form URLs too**: rejected because reloads, opening a
  form in a new tab, and direct HTTP tests rely on them.
- **Keeping `hideLiveSubmits` and the `Filter` button**: rejected because every
  `c-filter-bar` is a live `hx-get` form and `search from:#filter-q` already
  handles pressing Enter in the search input.
- **Removing server-rendered initial previews on GET / refused POST**: rejected
  because initial server rendering prevents layout flash on dialog open and
  keeps error re-renders consistent without an extra round-trip.
