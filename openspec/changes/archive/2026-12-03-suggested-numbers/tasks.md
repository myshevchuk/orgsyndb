## Tasks

- [x] 1. Backend settings, numbering engine, and schema diagram:
  - Add `Setting` model with `HistoricalRecords` in `webapp/orgsyndb_web/models.py` and generate `webapp/orgsyndb_web/migrations/0001_initial.py`.
  - Add typed settings registry and `validate_number_format` in `webapp/orgsyndb_web/lab_settings.py` (`article_number_format`, `delivery_note_number_format`, `batch_number_format`, with per-setting `allow_initials`, whitespace/control-char/max-length validation).
  - Update `webapp/inventory/numbering.py` with `next_in_format` (`casefold()` matching, `max_length=30`, `None`/blank tolerance), `next_article_number`, `next_note_number`, and `next_batch_number`.
  - Update `webapp/orgsyndb_web/schema_diagram.py` (`GRID` slot and package colour for `orgsyndb_web_setting`), regenerate `webapp/docs/database-schema.html`, and update `webapp/tests/test_schema_diagram.py`.
- [x] 2. Suggested-number field, forms, templates, JS, CSS, translations:
  - Add `mark_suggested` helper and wire it into `ArticleNumberForm`, `NoteForm`, `CollectForm`, and `BatchForm` (plus views `articles.py`, `notes.py`, `batches.py`, including `fresh_form` in `notes.py`).
  - Add `is_suggested_number` template filter in `webapp/orgsyndb_web/templatetags/lab.py` and render the read-only input + contextual `Change` (`Ändern`) button with Stimulus `-value` attrs in `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`.
  - Add `msgctxt "suggested-number"` / `msgid "Change"` / `msgstr "Ändern"` to `webapp/orgsyndb_web/locale/de/LC_MESSAGES/django.po` and compile `.mo`.
  - Implement `SuggestedNumberController` in `webapp/orgsyndb_web/static/lab.js` and greyed `[readonly]` styles in `webapp/orgsyndb_web/static/lab.css`.
- [x] 3. Tests & verification:
  - Add unit tests for `Setting`, `lab_settings`, and `numbering` in `webapp/tests/test_lab_settings.py` and update `webapp/tests/test_inventory_numbering.py`.
  - Update and extend `webapp/tests/test_inventory_numbers.py`, `webapp/tests/test_inventory_forms.py`, `webapp/tests/test_inventory_open_deliveries.py`, `webapp/tests/test_delivery_rows.py`, `webapp/tests/test_stimulus_controllers.py` (including unlock, focus/select, source switch lock/restore/unlocked preservation, and sub-dialog batch save preserving parent note number), and `webapp/tests/test_schema_diagram.py`.
  - Run area tests (`test_lab_settings.py`, `test_inventory_numbering.py`, `test_inventory_numbers.py`, `test_inventory_forms.py`, `test_inventory_open_deliveries.py`, `test_delivery_rows.py`, `test_stimulus_controllers.py`, `test_schema_diagram.py`, `test_lab_script.py`).
