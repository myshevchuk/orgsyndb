## Why

1. **Delivering unknown-batch containers without a registered batch (A2)**:
   Every delivery row requires a batch of the item's substance, and booking
   assigns unknown-batch containers to that batch first. An article that has
   never had a batch — or needs a new lot number during delivery — offers no
   way to record a batch from the delivery form, blocking delivery.
2. **Unknown-batch visibility in delivery rows (Visuals 4)**:
   When an item holds containers of unknown batch, the delivery row's
   `Bestand danach` preview shows the total container count without indicating
   how many containers belong to unknown batch, making it unclear why stock
   exists when no batch is offered or selected.
3. **Transfer preview before location is chosen (E3)**:
   On the vessel transfer form, the preview shows only the source vessel until
   either a target vessel or a storage place is chosen, giving no cue that
   leaving the target vessel empty creates a new vessel once a location is
   picked.

## What Changes

- **Sub-dialog support in the lab shell**: A link inside an open form may open
  a nested modal sub-dialog (`#lab-subdialog`) over the current form without
  discarding its input. Saving in a sub-dialog closes the sub-dialog and hands
  the saved record's details to the underlying form without refreshing the
  background page or queuing a stale session message.
- **Delivery row `Neue Charge` link**: Each delivery row on the new delivery
  note form and the open-delivery form offers a `Neue Charge` (`New batch`)
  link once an item is chosen in that row, pointing to
  `/lab/inventory/batches/new/?substance=<key>&next=<form_url>`.
  - In the browser, clicking `Neue Charge` opens the new-batch form in the
    stacked sub-dialog over the delivery form so unsaved rows and header
    fields stay intact. Saving the batch closes the sub-dialog, adds the new
    batch to every row's batch choices (and to the row template) under its
    substance, selects it in the row that opened the link when the saved batch
    belongs to that row's substance, and refreshes the stock preview.
  - Opened as a full page (e.g., new tab), `/lab/inventory/batches/new/`
    honors a safe local `?next=` path for both its `Abbrechen` link and its
    post-save redirect, ignoring external or malformed values.
- **Unknown-batch hint in delivery row preview**: `delivery_preview` records
  the remaining unknown-batch share (`unknown_share`) matching the displayed
  stock of each row (after the row when counted, before the row when not
  counted). When positive, the `Bestand danach` cell shows a muted note
  (`davon <n> unbekannt` / `<n> unknown`).
- **Transfer preview `Ort fehlt` hint**: When neither target vessel nor
  storage location is entered on a transfer form (excluding invalid or
  conflicting destination inputs), `transfer_preview` appends a `Neues Gefäß`
  (`New vessel`) line marked `Ort fehlt` (`Location missing`).

## Impact

- Specs: `openspec/specs/end-product-inventory/spec.md` (`Inventory forms`,
  `Delivery rows`, `Booking previews`), `openspec/specs/web-app/spec.md`
  (`Form dialogs`).
- Backend: `webapp/inventory/figures.py`, `webapp/inventory/views/batches.py`,
  `webapp/inventory/views/notes.py`, `webapp/inventory/views/vessels.py`,
  `webapp/orgsyndb_web/dialogs.py`,
  `webapp/inventory/locale/de/LC_MESSAGES/django.po` (and compiled `.mo`).
- Templates, JS, CSS: `webapp/orgsyndb_web/templates/orgsyndb_web/base.html`,
  `webapp/orgsyndb_web/templates/orgsyndb_web/form.html`,
  `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`,
  `webapp/inventory/templates/inventory/note_form.html`,
  `webapp/orgsyndb_web/static/lab.js`, `webapp/orgsyndb_web/static/lab.css`.
- Tests: `webapp/tests/test_delivery_rows.py`,
  `webapp/tests/test_booking_previews.py`,
  `webapp/tests/test_inventory_forms.py`,
  `webapp/tests/test_inventory_dialogs.py`,
  `webapp/tests/test_stimulus_controllers.py`.
