# Tasks: Vessel and Receipt Shortcuts

## 1. Reusable Conditional Fields & Sub-Dialog Plumbing
- [x] Add `form_controllers` and `hidden_by_mode` helpers in `webapp/orgsyndb_web/templatetags/lab.py`.
- [x] Update `webapp/orgsyndb_web/templates/orgsyndb_web/form.html` and `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html` to emit `data-controller` tokens, `data-show-when-field` / `data-show-when-value` / `hidden` attributes (never hiding errored fields), and the transfer-mode live unit badge beside `amount`.
- [x] Add `ConditionalFieldsController`, `VesselUnitController`, and `SubstanceFilterController` in `webapp/orgsyndb_web/static/lab.js` and register them with Stimulus.
- [x] Add `"vessel": ("vessel", "pk")` to `SELECTION` in `webapp/orgsyndb_web/dialogs.py`.
- [x] Update `term_form` in `webapp/vocabulary/forms.py` to accept optional `auto_id`, and update `term_new` in `webapp/registry/views.py` to support `@vary_on_headers("HX-Target")`, `safe_next`, `dialog_auto_id`, and `extra={"key": record.key, "label": record.path if is_tree(model) else record.shown_label}`.

## 2. Two-Mode `Neues Gefäß` (`/lab/inventory/vessels/new/`) & List Primary Actions
- [x] Add `VesselSourceSelect` and `VesselCreateForm` in `webapp/inventory/forms.py` supporting `transfer` and `opening` modes, `scope="bulk"` filtering, inactive-field isolation on bound forms, transfer-mode unit display, and inline `Neue Charge` sub-dialog link (`?no_vessel=1` and `?scope=bulk` when in bulk scope).
- [x] Add `vessel_create` view in `webapp/inventory/views/vessels.py` (with `"vessel"` → `"source"` refusal remapping) and wire `path("vessels/new/", views.vessel_create, name="vessel_create")` in `webapp/inventory/urls.py` and `webapp/inventory/views/__init__.py`.
- [x] Update `webapp/inventory/templates/inventory/bulk_list.html` and `webapp/inventory/templates/inventory/vessel_list.html` to use `Neues Gefäß` as the primary action (`/lab/inventory/vessels/new/?scope=bulk` and `/lab/inventory/vessels/new/`) and `kind="vessel"` on `<c-split>`.

## 3. Unified `Neue Charge` ↔ `Wareneingang` & Inline Sub-Dialogs
- [x] Extend `SubstanceSelect` / `SubstanceKeyField` in `webapp/registry/forms.py` with optional `articles_only` (for `?scope=bulk` on `BatchForm`) and `lab_made_keys` (for `TaskForm`).
- [x] Update `BatchForm` in `webapp/inventory/forms.py` with `show_when` on made-only and bought-only fields (leaving task-step `journal_entry` disabled when fixed), optional `articles_only` and `no_vessel` modes, and optional `substance_subdialog_url` and `supplier_subdialog_url`.
- [x] Update `batch_new` in `webapp/inventory/views/batches.py` to support `?scope=bulk` and `?no_vessel=1`, pass sub-dialog URLs, title `source=bought` as `Goods receipt`, and include `"key": str(batch.pk)` in `lab-saved` `extra`.

## 4. Context-Aware `TaskForm` Substance Picker & `Abfüllen` Guard
- [x] Add `lab_made_substance_keys()` and `show_all` toggle to `TaskForm` in `webapp/tasks/forms.py`.
- [x] Guard `Abfüllen` (`Fill`) links in `webapp/inventory/templates/inventory/item_actions.html` and `webapp/inventory/templates/inventory/item_list.html` on open bulk vessel existence.

## 5. Localization, Tests & Documentation
- [x] Add German translations in `webapp/inventory/locale/de/LC_MESSAGES/django.po` and `webapp/tasks/locale/de/LC_MESSAGES/django.po` and compile `.mo` files.
- [x] Update existing tests affected by the new primary links and `Abfüllen` guard (`test_form_dialogs.py`, `test_main_lists.py`, `test_inventory_detail.py`, `test_inventory_numbers.py`, `test_inventory_dialogs.py`, `test_stimulus_controllers.py`, `main_lists_support.py`, `test_inventory_bulk.py`, `test_task_forms.py`) and add thorough tests for vessel creation modes, depleted-source refusal, bulk batch subdialog scope, conditional `BatchForm` + sub-dialogs, `term_new` sub-dialog (flat + tree), `TaskForm` lab-made filter, conditional `Abfüllen`, and Stimulus controllers.
- [x] Update `README.md` if user-facing workflows changed.
