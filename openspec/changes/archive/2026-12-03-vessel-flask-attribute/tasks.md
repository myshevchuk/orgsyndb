## Tasks

- [x] 1. Model, views, forms, templates, and translations:
  - Remove `VesselKind.FLASK` and derive `Vessel.kind` from substance and batch alone in `webapp/inventory/models.py`.
  - Add `flask=1` filtering and context to `vessel_list` in `webapp/inventory/views/vessels.py`.
  - Include `Flask` (`Kolben`) alongside `vessel.kind_label` in `vessel_label()` in `webapp/inventory/forms.py`.
  - Update `vessel_list.html` (add `flask` checkbox and `Kolben` badge), `vessel_page.html` and `vessel_pane.html` (add `{% translate "Container" context "vessel" %}` / `Behälter` row for flasks and stop substituting `Kolben` for `Ort`), and `batch_list.html`, `batch_page.html`, `item_page.html` (add `data-sort="{{ vessel.kind_label }}"` and `Kolben` badge, and stop substituting `Kolben` for `Ort` in `batch_list.html`).
  - Add `msgctxt "vessel"` / `msgid "Container"` / `msgstr "Behälter"` to `webapp/inventory/locale/de/LC_MESSAGES/django.po` and compile `.mo`.
- [x] 2. Tests & verification:
  - Update and extend `test_inventory_vessels.py`, `test_inventory_lists.py`, `test_inventory_live_lists.py`, `test_inventory_forms.py`, `test_inventory_pages.py`, `test_inventory_vessel_details.py`, `test_inventory_batch_details.py`, `test_widgets_item_page.py`, `test_demo_records.py`, and `main_lists_support.py`.
  - Verify `Vessel.kind` on flasks of end products and intermediates, `flask=1` alone and combined with `kind` and `empty=1`, `kind=flask` ignored and dropped from `HX-Push-Url`, `Behälter` / `Kolben` (without duplicate `Kolben` in `Ort`) on vessel page and pane, `data-sort` on batch/item vessel tables, and `vessel_label` on filling form.
  - Run area tests against PostgreSQL.
