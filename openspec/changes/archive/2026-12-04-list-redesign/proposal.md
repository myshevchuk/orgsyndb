# Change: List redesign (fixed column widths & item-list storage place layout)

## Why

Filtering or sorting any main list currently causes column widths to jump whenever the visible rows change between short and long text, making live filtering visually unstable. On the end-product item list (`/lab/inventory/end-products/`), the single `Lagerort` column repeats the full `Lagerort › Fach › Box` path on every row even though end products typically share one top-level storage location, wasting horizontal space while still needing a clean way to show and filter by top-level location if a lab ever stores end products in multiple places.

## What Changes

- **Fixed column widths on main lists (screen):** Apply `table-layout: fixed` with ellipsis overflow and explicit column widths (via `<colgroup>` / column classes) to all main list tables inside `@media screen` so column boundaries never shift when filtering or sorting, while keeping `@media print` wrapping and automatic layout intact.
- **Item list storage-place split with automatic `Lagerort` collapse:**
  - Decompose each item's `place` into its top-level storage location (`Lagerort`) and its sub-location path (`Fach / Box`, e.g. `Fach 2 › Box 7`).
  - When all items with a place share at most one top-level storage location (and no `location` filter is active), hide the `Lagerort` column and `Lagerort` filter and show only **`Fach / Box`** (`Compartment / Box`) in the table and filter bar (an item placed directly at that top-level location shows its label in `Fach / Box` so it stays visible; hovering any cell shows the full path in `title`).
  - When items span two or more top-level storage locations (or `location` is active in the query), automatically show both **`Lagerort`** (`Storage location`, sort key `location`) and **`Fach / Box`** (`Compartment / Box`, sort key `place`) columns and two linked filters (`location` and `place`), narrowing `Fach / Box` options to the chosen `Lagerort` and dropping a mismatched `place` when switching `Lagerort`.
  - Keep the full `Lagerort › Fach › Box` path everywhere else (item details pane, item page, delivery note pick lists, forms, history, and all other lists). Do not change the demo data set.

## Impact

- Affected specs: `end-product-inventory` (`Item list`, `Storage places`), `web-app` (`Main lists`).
- Affected code:
  - `webapp/orgsyndb_web/static/lab.css`
  - `webapp/inventory/views/items.py`, `webapp/inventory/templates/inventory/item_list.html`
  - Main-list templates adding `<colgroup>` widths: `bulk_list.html`, `article_list.html`, `note_list.html`, `category_list.html`, `batch_list.html`, `vessel_list.html`, `planning/list.html`, `tasks/list.html`, `registry/list.html`
  - German translations (`webapp/locale/de/LC_MESSAGES/django.po` and compiled `.mo`)
  - Tests: `webapp/tests/test_inventory_table.py`, `webapp/tests/test_main_lists.py`, `webapp/tests/test_widgets_print.py`
