# Change: A flask's rest blocks ending its task

## Why

Ending, failing or cancelling a task writes off whatever its flasks still hold (`Restausbuchung`). The owner never asked for that rule: ending a task does not empty a real flask, and it makes marking a task finished too easy while compound is still in it. On 2026-12-06 the owner decided, for the beta, that a flask holding a notable amount blocks finishing its task, that a small rest is still written off, and that a failed or cancelled task disposes of its flasks only after a confirmation (STATE.md "Flasks at the end of a task, in the beta"; ROADMAP 1.0-beta "Daily inventory work is complete"). The fuller task system — which states make flasks, reclaiming starting materials, bookings on a closed task's flasks — comes after 1.0 (STATE.md "A task system, after 1.0").

## What Changes

- **Small and large rests.** A flask's rest is small when it is at most a share of the amount its `opening` movement booked, given by the new global lab setting `flask_remainder_percent`, default `5`. Settings have no page yet; the value is the registered default until the administrator's settings arrive before 1.0.
- **Ending is guarded.** `Abschließen`, an end date on the task form, and ending in the admin are refused while a flask of the task's batches holds a large rest; the refusal names each flask and amount. Small rests are written off as today (`remainder`).
- **Failing and cancelling confirm.** `Fehlgeschlagen` and the edit form's `cancelled`/`failed` ask for a confirmation naming each flask that holds anything; once confirmed, every rest is disposed of (`disposal`, note `Aufgabe <n> fehlgeschlagen` / `verworfen`). The admin refuses instead of confirming. A confirmation names the task, the outcome and the flasks with amounts, and is checked again under the task's lock.
- **A new booking, `Entsorgen`.** `/lab/inventory/vessels/<id>/dispose/` throws away part or all of an open flask of a task that is not closed, with a required reason; movement kind `disposal` (`Entsorgt`). Offered on the vessel page, the vessel details and the lot details of the lists by substance, with a preview like a withdrawal's.
- **Closed tasks stay locked.** A closed task's flask still takes no booking; a disposal is refused there too.

## Capabilities

### Modified Capabilities
- `task-tracker`: `Task record` (rests, guard, confirmation, disposal on closure), `Task actions` (`end` refused on a large rest, `fail` confirmation dialog at `/fail/confirm/`), `Task forms` (end-date error, cancel/fail confirmation).
- `end-product-inventory`: `Vessels` (`remainder` only for small rests, new `disposal`), `Inventory forms` (disposal form), `Vessel page`, `Vessel details` and `Lists by substance` (`Entsorgen` link), `Booking previews` (disposal).
- `web-app`: `Application settings` (`flask_remainder_percent`).

## Impact

- Apps: `inventory` (`bookings.py`: the closing guard replacing `write_off_flasks`, the disposal booking; models: movement kind; forms, views, URLs, templates for the disposal form), `tasks` (views: `end` and `fail`, the fail confirmation dialog; forms: the edit form's guard and confirmation; admin; `closing.py` messages), `orgsyndb_web/lab_settings.py` (the setting), German locale.
- `webapp/docs/database-schema.html` regenerated for the new kind.
- One schema migration: the `disposal` choice on `VesselMovement.kind`. No data migration; the demo is reseeded.
- `webapp/demo/seed.py` books each seeded flask's rest (the `1-phenylethanol` flask keeps 150 mg of 1,150 mg) before closing its task; the demo data tests (`-m demo_data`) must stay green.
- README: the task-ending section, the vessel actions and the demo paragraph on the `1-Phenylethanol` flask; Codex doc-writer pass.
