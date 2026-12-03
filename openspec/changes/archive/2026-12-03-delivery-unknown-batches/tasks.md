## Tasks

- [x] 1. Backend previews, sub-dialog helpers, and `batch_new` `next` support:
  - Add `unknown_share` to `RowStockPreview` and `delivery_preview` (`webapp/inventory/figures.py`).
  - Add `destination_missing` to `transfer_preview` (`webapp/inventory/figures.py`) and wire it in `_transfer_preview_lines` (`webapp/inventory/views/vessels.py`).
  - Add `is_subdialog`, `dialog_auto_id`, `dialog_id` context, `extra` detail, and sub-dialog message suppression to `webapp/orgsyndb_web/dialogs.py`.
  - Add safe `?next=` handling, `auto_id=dialog_auto_id(request)`, and batch `extra` detail (`label`, `substance`, `substance_label`) to `batch_new` (`webapp/inventory/views/batches.py`).
  - Pass per-row `new_batch_url` (or substance key + form action) in `_note_form_context` (`webapp/inventory/views/notes.py`).
  - Add German translations (`Location missing` → `Ort fehlt`, `%(count)s unknown` → `davon %(count)s unbekannt`) in `webapp/inventory/locale/de/LC_MESSAGES/django.po` and compile `.mo`.
- [x] 2. Templates, CSS, and Stimulus controllers:
  - Add sibling `#lab-subdialog` to `webapp/orgsyndb_web/templates/orgsyndb_web/base.html`.
  - Parameterize `dialog_id` in `form.html` and `form_parts.html`.
  - Render `Neue Charge` link and `unknown_share` hint in `webapp/inventory/templates/inventory/note_form.html`.
  - Implement `SubdialogController` (scoped `source`/`target`, discard prompt, Escape/Tom Select, error-summary focus, error handling without wiping parent) and `DeliveryRowsController` new-batch link/update logic (including `optionHomes` update, different-substance guard, text-only DOM insertion) in `webapp/orgsyndb_web/static/lab.js`.
  - Style `.note-line-new-batch` and `.note-line-unknown` in `webapp/orgsyndb_web/static/lab.css`.
- [x] 3. Tests & verification:
  - Add server tests for `unknown_share` (counted, uncounted, exhausted, historical, shortage), `Ort fehlt` (missing vs conflicting/invalid destination), `batch_new` `?next=` (safe with repeated `item` through validation error, unsafe external/protocol-relative on GET and POST), `batch_new` sub-dialog (`HX-Target: lab-subdialog-body`, `auto_id`, `lab-saved` detail, no queued session message), and delivery row `Neue Charge` links (`test_delivery_rows.py`, `test_booking_previews.py`, `test_inventory_forms.py`, `test_inventory_dialogs.py`).
  - Add Stimulus DOM tests for `SubdialogController` (parent dirty `htmx:confirm` isolation, Escape, error focus, failed load/POST, cancel) and `DeliveryRowsController` (first batch for substance with no optgroup, substance switch away and back with `optionHomes`, second row preservation, cloned template row, different-substance batch not auto-selected) (`test_stimulus_controllers.py`).
  - Run area tests (`test_delivery_rows.py`, `test_booking_previews.py`, `test_inventory_forms.py`, `test_inventory_dialogs.py`, `test_form_dialogs.py`, `test_stimulus_controllers.py`, `test_lab_script.py`).
