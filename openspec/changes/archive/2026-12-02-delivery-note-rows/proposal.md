## Why

The new delivery note and open-delivery forms show ten fixed rows,
whatever the delivery holds, give no hint of what a row will leave in
stock, and close after every save even when the user enters a pile of
paper notes one after another. The owner chose (2026-11-29) the
`dialog-forms` mockup of the delivery note sheet: rows added on demand,
the stock each row leaves, and "Speichern und weitere". First of the
two changes left of the form redesign; `booking-previews` follows.

## What Changes

- Both row forms start with one row (or one per `?item=`) and grow by
  `Zeile hinzufügen`, up to 50; with the script rows are added and
  removed in place, without it `add_row` posts the form back with one
  more row. The posted field names say which rows a form holds.
- Each row with an item shows `Bestand danach`: the quantity before and
  after the row with the level after, or `zu wenig` when its batch and
  the unknown share do not cover the count; a historical note shows the
  quantity alone. A sum line counts rows and containers. The
  application computes it (`preview`), never the script.
- `Speichern und weitere` saves and shows the empty form again: as a
  page by redirect, in a dialog by keeping the dialog open after the
  page refresh.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: new requirement Delivery rows; Inventory
  forms and Open deliveries lose the ten fixed rows.
- `web-app`: Form dialogs (a save that starts the form again).

## Impact

- `inventory/forms.py` (`DeliveryRows`), `inventory/views/notes.py`,
  `orgsyndb_web/dialogs.py` (answer of a save that starts again),
  `inventory/templates/inventory/note_form.html`, `lab.js`, `lab.css`,
  translations. No model, URL or data changes.
- Tests under `webapp/tests/` (notes, open deliveries, dialogs, script).
- README "Book deliveries and correct counts" (ten lines).
