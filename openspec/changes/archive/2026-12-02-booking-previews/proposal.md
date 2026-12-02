## Why

The stock forms book without saying what they will do: a filling's
proposed amount shows only after `Menge vorschlagen`, and neither the
item's new count with its level nor the vessel's remaining amount
shows before saving. The owner chose (2026-11-29) the `dialog-forms`
mockup with a live, server-rendered preview marked as not yet booked.
Second and last change of the form redesign, after
`delivery-note-rows`, whose preview request it reuses.

## What Changes

- The filling, count correction, withdrawal, transfer and vessel
  correction forms show a preview of the booking above their buttons:
  quantities with the level after, amounts before and after in the
  vessel's unit, the proposed amount of a filling, `zu wenig` where an
  amount exceeds what a vessel holds, the conversion of a transfer
  into its target's unit, and the message a booking would refuse for
  want of a molar mass.
- Posting such a form with `preview` answers the preview alone; with
  the script the forms request it on every change, as the delivery
  rows do.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: new requirement Booking previews.

## Impact

- `inventory/figures.py` (pure preview computations), the views of the
  five forms (`inventory/views/items.py`, `inventory/views/vessels.py`),
  a preview partial in their templates (`orgsyndb_web/form.html` or an
  inventory template), `lab.js` (the delivery-rows preview request
  generalised to any form marked for previews), `lab.css`,
  translations. No model, URL or data changes.
- Tests under `webapp/tests/`; README sections on filling, correcting
  and vessel movements.
