## Why

Booking a withdrawal from a run hides what is booked: `Entnahme buchen`
lists each vessel as its batch number, vessel number and amount, and
the withdrawal form names the vessel the same way, so the substance
taken, and the run it goes into, have to be inferred (owner, browser
check 2026-12-13).

## What Changes

- `Entnahme buchen` groups the vessels it offers under their
  substance's shown name and offers each as the filling form does: the
  vessel, its kind, `Kolben` for a flask, its location and its amount.
- The withdrawal form names the vessel with its substance's shown name,
  kind, location and amount above its fields.
- A withdrawal's booking preview names the vessel with its substance,
  and, once a run is chosen, the run as the run choice offers it, with
  the journal entry the run names.

## Capabilities

### New Capabilities

### Modified Capabilities

- `task-tracker`: "Order page" says how `Entnahme buchen` offers its
  vessels.
- `end-product-inventory`: "Booking previews" says what a withdrawal's
  preview names besides the vessel's amounts.

## Impact

`tasks/run_records.html` and the order view's offered vessels; the
withdrawal view and `withdrawal_preview`; the inventory and tasks
locales; tests of the order outline and the booking previews; the
README's paragraph on `Entnahme buchen`.
