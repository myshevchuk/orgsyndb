## Why

Many dialogs open with the first searchable choice's list unfolded:
the dialog focuses its first field, and a choice with nothing chosen
opens its list on focus (`Neue Aufgabe`, `Neues Gebinde` from the item
list). Forms opened from a list ignore the record the user has
selected, and forms opened from a record still offer the choice of
that record and a sub-dialog to make another one, although the opener
already settled it (`Synthese planen` on a substance's page). The owner
asked on 2026-12-12 for dialogs that start quiet, take the selected
record where that helps, and fix the record where the opener names it.

## What Changes

- Every searchable choice starts closed with an empty search when its
  form opens, chosen or not, and opens on a click, typing or the down
  arrow.
- A creation form whose query fills in a record choice
  fixes it when the query also names `fixed=1`: the choice and its
  sub-dialog link are not shown, the dialog names the record under its
  heading, and the form saves that record whatever is posted.
- The links of a record's page or of a record's details that open a
  creation form for that record carry `fixed=1`: `Synthese planen`
  (substance, article, item and sequence pages, planning list),
  `Neues Gebinde` of an article, `Neue Charge` and `Wareneingang` of a
  substance, and the item page's `Neue Charge`.
- On the new-task form, a fixed substance narrows the sequences to
  those making it; a fixed sequence fixes its target and the route too,
  leaving the start step editable.
- A list's create button fills in the selected record's key without
  fixing it: `Neues Gebinde` on the item list (the item's article),
  `Neue Charge` on the batch list (the batch's substance), `Neue
  Charge` and `Wareneingang` on the lists by substance (the substance).
  `Neuer Artikel` and the other create buttons open empty.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: searchable choices start closed; choices set by the opener.
- `task-tracker`: `Synthese planen` links fix their record; the
  new-task form with a fixed substance or sequence.
- `end-product-inventory`: fixed links on article page, article list
  and lists by substance; list buttons that carry the selection.
- `production-planning`: the planning list's `Synthese planen` links
  fix their record.

## Impact

- Code: `lab.js` (searchable choice opening, selection carried by
  create buttons), a shared helper in `orgsyndb_web` fixing a form's
  choice, `tasks/views.py` and `tasks/forms.py`,
  `inventory/views/items.py` and `inventory/views/batches.py`, and the
  templates of the links and buttons named above.
- Tests: searchable choice controller tests, task form and planning
  link tests, inventory form and list tests, browser tests of dialogs.
- No schema change.
