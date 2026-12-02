## Why

Second change of the form redesign the owner chose on 2026-11-29
(after `form-dialogs`). Long choices are hard to use in the new
dialogs: a substance is typed as its key into a `datalist` that shows
keys, a delivery row's item and batch are native selects of every
numbered item and every batch, and the chemical classes are a long
column of check boxes. Amounts take a decimal comma on the server but
say nothing about their unit beside the field.

## What Changes

- Tom Select, vendored at a fixed version with its licence, makes long
  choices searchable: the substance (new item, new batch, task forms),
  the item and batch of every delivery note and open-delivery row, and
  the chemical classes, now one multiple choice showing each class
  with its parents (`Carbonylverbindungen › Carbonsäurederivate ›
  Ester`).
- The substance becomes a choice among every substance, offered as
  `<name> · <article number> · <key>`, still submitting the key; the
  `datalist` of keys goes.
- Short fixed choices (units, statuses) stay native controls.
- Amount fields carry `inputmode="decimal"` (counts `numeric`); a
  fixed unit shows beside its field, and an amount with its unit choice
  shows as one group.
- Without the script every choice is the native control, and every
  form posts what it posts today.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: Scripts (Tom Select vendored); new Searchable choices and
  Amount fields.
- `end-product-inventory`: Inventory forms (substance choice).
- `task-tracker`: Task forms (substance choice).
- `lab-registry`: Registry forms (chemical classes).

## Impact

- `webapp/orgsyndb_web/static/tom-select/` (JS, CSS, licence), the
  shell or form template loading them.
- `registry/forms.py` (`SubstanceKeyField` widget and choices,
  chemical classes widget), `vocabulary/forms.py` (path labels),
  `inventory/forms.py` (amount widgets, row choices), shared form
  template and `lab.js` (a Stimulus controller for searchable choices,
  coordination with `batch-narrow` and the dialog's Escape handling),
  `lab.css` (Tom Select styled with the app's tokens, amount groups).
- Tests under `webapp/tests/`; German translations; README.
