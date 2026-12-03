## Tasks

- [x] 1. Per-user `Setting` model, migration `0002`, registry, and schema diagram:
  - Update `Setting` in `webapp/orgsyndb_web/models.py` (`id` PK, nullable `user` FK to `AUTH_USER_MODEL` with `CASCADE`, partial unique constraints) and create clean `DeleteModel`+`CreateModel` migration `0002` in `webapp/orgsyndb_web/migrations/`.
  - Update `webapp/orgsyndb_web/lab_settings.py` with `scope` (`"global"` / `"user"`), `get_setting(..., user=None)` fallback chain, and `set_setting(..., user=None, target_user=None)` preserving concurrent insert `IntegrityError` retry.
  - Regenerate `webapp/docs/database-schema.html` and update `webapp/tests/test_schema_diagram.py`.
- [x] 2. Format matching, strict validation, and two-step batch warning:
  - Add `format_example` and `matches_number_format` to `webapp/inventory/numbering.py`, and pass `user=user` to `get_setting("batch_number_format", user=user)` in `next_batch_number`.
  - Enforce strict format matching on `ArticleNumberForm`, `ItemForm` (when non-empty), `NoteFields` (`NoteForm`, `CollectForm`, required), and `NoteEditForm` (required) in `webapp/inventory/forms.py`.
  - Implement hard-error-first validation (including `number_holder` in `BatchForm.clean()`) and two-step `confirm_number` warning on `BatchForm` and `BatchEditForm` (passing `user=request.user` in `webapp/inventory/views/batches.py`), render `.lab-warning` + single hidden `confirm_number` in `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`, style `.lab-warning` in `webapp/orgsyndb_web/static/lab.css`, and add German translations in `webapp/inventory/locale/de/LC_MESSAGES/django.po` (compiled to `.mo`).
- [x] 3. Tests & verification:
  - Update shared test helpers (`webapp/tests/inventory_support.py`) and all affected suites: `test_lab_settings.py`, `test_inventory_numbering.py`, `test_inventory_numbers.py`, `test_inventory_forms.py`, `test_inventory_batch_forms.py`, `test_inventory_open_deliveries.py`, `test_inventory_stock_forms.py`, `test_inventory_locations.py`, `test_delivery_rows.py`, `test_inventory_dialogs.py` (including sub-dialog two-step confirmation round-trip), `test_form_dialogs.py`, and `test_schema_diagram.py`.
  - Run all area tests against PostgreSQL.
