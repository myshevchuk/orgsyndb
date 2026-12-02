## Why

The owner decided (2026-12-02) that fields naming recurring things are
chosen from pre-created records instead of typed, among them the
storage tree: a box sits in its compartment (`Fach`), a compartment in
its storage location (`Lagerort`), and items and vessels both use it.
Today an item has two free texts, compartment and box, with no
storage location, and a vessel a free-text location, so the same shelf
is spelled in several ways and nothing ties a box to its compartment.
Last of four changes (after `picker-polish`, `article-categories` and
`recipients-suppliers`).

## What Changes

- A new tree vocabulary kept by the inventory, the storage places
  (`Lagerorte`): storage locations, compartments under them and boxes
  under those, at most three levels, with a page
  `/lab/registry/storage-places/` and term forms with a parent, listed
  under Stammdaten.
- An item's compartment and box become one reference, its place
  (`Lagerort`), and a vessel's location a reference to a place; both
  may name a place at any level. Forms choose them in a searchable
  picker that shows each place as its path.
- Lists, pages and histories show a place as its path
  (`Schrank 1 › Fach 2 › Box 7`); the item list's `Fach` and `Box`
  columns become one `Lagerort` column, its `compartment` filter the
  `place` filter; the vessel lists' `location` filter takes a key. A
  filter by a place also lists what is under it.
- The demo data writes a tree of places with both labels; no data
  migration (the demo is reseeded).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: new Storage places; Items, Item list,
  Delivery list, Item page, Inventory forms, Vessels, Bulk list, Lists
  by substance, Live inventory lists.
- `web-app`: Widgets (history scenario), Main lists (item list columns).
- `lab-demo`: Demo inventory, Language of the demo texts.
- `lab-registry`: Registry pages, Registry forms.
- `database-diagram`: Tables and columns.

## Impact

- `inventory/models.py` (`StoragePlace`; `Item.place` replacing
  `compartment` and `box`; `Vessel.location` as a key), a migration;
  `vocabulary` (an unlocked tree base); `registry/views.py`; inventory
  forms, bookings, views (items, notes, vessels, bulk, categories,
  batches), summaries, templates, admin, history; `demo/data.py`,
  `demo/seed.py`; menu; the diagram; tests, README, translations.
