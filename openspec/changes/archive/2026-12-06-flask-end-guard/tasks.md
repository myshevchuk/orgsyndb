## 1. Setting

- [x] 1.1 Tests: `flask_remainder_percent` reads `5` by default, accepts `2.5`, refuses `-1`, `101`, `fünf` and more than two decimal places.
- [x] 1.2 Register the setting in `orgsyndb_web/lab_settings.py` with its validator.

## 2. Disposal booking

- [x] 2.1 Tests: `disposal` books an amount from an open flask with a required note; refuses zero, more than the flask's amount, an empty note, a stored vessel and a flask of a closed task; the disposal form at `/lab/inventory/vessels/<id>/dispose/` (amount prefilled exactly, date, required note) saves and answers like the withdrawal form, its preview showing the amount before and after or `zu wenig`; `Entsorgen` appears on the vessel page, the vessel details and the lot details of the lists by substance for an open flask of an open task only.
- [x] 2.2 Movement kind `disposal` with its migration and the regenerated `webapp/docs/database-schema.html` (`manage.py schema_diagram`); the booking in `inventory/bookings.py`; form, view, URL, templates, links; German translations.

## 3. Closing guard

- [x] 3.1 Tests (bookings): the closing service classifies rests by the setting; ending with a large rest raises and books nothing; small rests book `remainder` against the `opening` movement after a correction and a yield edit; fail/cancel with any rest refused without confirmation and disposing of every rest with the task-and-state note once confirmed; a confirmation for another task or state, or with changed amounts, refused; a confirmation finding no rest left not needed.
- [x] 3.2 Tests (views and forms): the spec scenarios of `Task record`, `Task actions` and `Task forms` — `end` refused with the flask and amount in the message; `fail` refused without confirmation; the fail dialog lists the flasks and its post fails the task; `Fehlgeschlagen` is a plain POST button while no flask holds anything and a link to `/fail/confirm/` while one does; the confirm dialog's GET, matching POST, stale POST, POST with no rest left and POST on a task `fail` does not apply to; the edit form's end-date error and its cancel confirmation round-trip; the admin refuses a large rest and writes off a small one.
- [x] 3.3 Implement: replace `write_off_flasks` with the guarded closing service; wire actions, the fail dialog, the edit form, the admin and `tasks/closing.py` messages; update the demo timeline (`demo/data.py`, `demo/seed.py`) so every seeded flask's rest is booked (transfer or disposal) before its task closes, keeping the fillings the demo requires.

## 4. Docs and close

- [x] 4.1 README: the task-ending section (flask write-off, `Abschließen`, `Fehlgeschlagen`), the vessel actions (`Entsorgen`) and the demo paragraph on the `1-Phenylethanol` flask; Codex doc writer.
- [x] 4.2 Area tests green, `makemessages`/`compilemessages`, demo data tests (`-m demo_data`).
- [x] 4.3 Remove "Flasks at the end of a task, in the beta" from `openspec/STATE.md`.
