# Design: List redesign

## 1. Fixed table layout on screen

- Inside `@media screen` in `webapp/orgsyndb_web/static/lab.css`:
  - Set `.main-table { table-layout: fixed; }` and `.main-table :is(th, td) { overflow: hidden; text-overflow: ellipsis; }`, keeping `.main-table thead th > a` with `min-width: 0; overflow: hidden; text-overflow: ellipsis; outline-offset: -2px;` so sort arrows and focus rings are never clipped.
  - Keep `.main-table td.col-name { max-width: 22rem; overflow: hidden; text-overflow: ellipsis; }` inside `@media screen` so the existing screen-only cap invariant continues to hold.
  - Scope all `<col>` width classes (e.g. `.main-table col.w-*`) and table `min-width` rules strictly inside `@media screen` so `@media print` retains automatic table layout, natural column widths, and cell wrapping.
- Add explicit `<colgroup>` declarations to every main list table (`item_list.html`, `bulk_list.html`, `article_list.html`, `note_list.html`, `category_list.html` [both the category table and `#category-lots`], `batch_list.html`, `vessel_list.html`, `planning/templates/planning/list.html`, `tasks/templates/tasks/list.html`, `registry/templates/registry/list.html`).
  - Short/fixed/numeric columns receive explicit `rem` widths via `<col class="w-...">` (defined inside `@media screen` in `lab.css`); the primary name/substance/article column uses `width: auto` so it absorbs available width.
  - On `item_list.html`, `<colgroup id="item-cols" data-refresh>` is rendered dynamically from `columns` and `<thead id="item-head" data-refresh>` also carries `data-refresh`.

## 2. Item list place decomposition and automatic `Lagerort` collapse

### Pure helpers in `webapp/inventory/views/items.py`
- `place_root(place: StoragePlace) -> StoragePlace`: walks `place.parent` to the top-level `StoragePlace` (depth 0). Uses already-prefetched `parent__parent` from `Item.objects.with_substance()`.
- `place_sub_path(place: StoragePlace) -> str`: returns the shown labels below the root joined by ` › `, or `""` when `place.parent_id is None`.
- `item_place_label(place: StoragePlace | None, show_location: bool) -> str`:
  - Returns `""` if `place is None`.
  - If `show_location` is True: returns `place_sub_path(place)` (empty if the item sits directly at the top-level location, since the `Lagerort` column already shows the root).
  - If `show_location` is False: returns `place_sub_path(place) or place.shown_label` (so an item placed directly at the single root location still displays its label rather than a blank cell).

### Multi-location detection
- Evaluated across all items (`items`, before applying filters) so filtering never hides or reveals a column mid-session:
  - `root_ids = {place_root(item.place).pk for item in items if item.place is not None}`
  - `show_location = len(root_ids) > 1 or bool(filters.location)`
- Demo data has a single top-level storage location for end products, so `show_location` is `False` by default without altering demo data.

### Columns and sorting
- `COLUMN_MODEL` includes `ColumnSpec("location", gettext_lazy("Storage location"), "", False, ...)` immediately before `ColumnSpec("place", gettext_lazy("Compartment / Box"), "", False, ...)`.
- Active `ColumnSpec` list for a request is `active_columns(show_location)`: omits `location` when `show_location` is `False`.
- `Order.from_query` uses the active sort columns so `sort=location` works in multi-location mode and falls back to the default order (`category`) when `show_location` is `False`.
- `place` column sorts naturally by `item_place_label(row.item.place, show_location)` (empty last). `location` column sorts naturally by `place_root(row.item.place).shown_label` (empty last).
- Every `place` cell carries `title="{{ item.place.path }}"` when `item.place` is set, and every `location` cell carries `title="{{ root.shown_label }}"`, so truncated text and full paths are always available on hover.

### Filters (`location` and `place`) and live/dialog refresh targets
- `ItemFilters` adds `location: str = ""` to `FILTERS = ("q", "category", "stock", "container", "location", "place")`.
- Top-level `location` resolution: `location_subtree_ids(key)` resolves ONLY a top-level `StoragePlace` (`parent__isnull=True`, `key=key`); a non-root storage place key or unknown key returns an empty set (matches no items) and stays offered verbatim (by path if known, else key) in `#filter-location`.
- Mismatch canonicalization: when `filters.location` resolves to a known top-level `StoragePlace` and `filters.place` resolves to a known `StoragePlace` whose `pk` is NOT in `location_subtree_ids(filters.location)`, clear `filters.place` to `""` before filtering, URL generation (`HX-Push-Url`), header links, stock links, and form rendering. Unknown `place` keys are not cleared.
- Offered filter options:
  - `locations` (when `show_location` is True): top-level `StoragePlace` roots of items admitted by all filters except `location` and `place`, ordered in `tree_order` (natural order), plus an active `filters.location` not among them.
  - `places` (`Fach / Box`):
    - Collect places of items admitted by all filters except `place`.
    - When `show_location` is False: offer sub-places (depth ≥ 1) and their sub-place ancestors in `tree_order` labelled by `place_sub_path(p)`, plus the top-level root itself (labelled `p.shown_label`) if any admitted item sits directly at the root.
    - When `show_location` is True: offer sub-places (depth ≥ 1) and their sub-place ancestors in `tree_order`, labelled by `place_sub_path(p)` when `filters.location` is active, and by full `p.path` when `filters.location` is empty.
    - In all modes, if `filters.place` is non-empty (after mismatch canonicalization) and not already in the offered options (e.g. `?location=c1&place=c1`, a place with no matching records, or an unknown key), include it in the offered options so the active value is always visible and selectable.
- Always-present refresh targets:
  - Wrap the optional `Lagerort` `<c-filter-select>` in `<span id="filter-location-slot" class="filter-slot" data-refresh>` (`.filter-slot { display: contents; }`). When `show_location` is False, the slot renders empty.
  - Mark `#item-cols`, `#item-head`, `#item-rows`, `#filter-location-slot`, `#filter-place`, `#filter-hidden`, `#item-count`, `#list-summary`, `#stock-filter`, `#stock-entries`, and `#item-detail` with `data-refresh` so a dialog save that crosses the 1-root / 2-root threshold updates table shape, headers, rows, filter controls, and resolved sort order atomically.
  - In `item_list.html`, `#filters` uses disjoint `hx-select-oob`: `#item-count:morph,#list-summary:morph,#item-cols:morph,#item-head:morph,#item-detail:morph,#stock-filter:morph,#stock-entries:morph,#filter-location-slot:morph,#filter-place:morph,#filter-selected:morph,#filter-hidden:morph`; and `#item-head`, `#stock-entries`, and the reset link add `#item-cols:morph` alongside `#filters:morph`.
