# Tasks: Drop no-JavaScript fallbacks

## 1. Server-side and template cleanup
- [x] 1.1 Remove `add_row` from `DeliveryRows.__init__` in `webapp/inventory/forms.py` and the `if "add_row" in request.POST:` branch from `_delivery_form` in `webapp/inventory/views/notes.py`.
- [x] 1.2 Update `Zeile hinzufügen` in `webapp/inventory/templates/inventory/note_form.html` to a plain `type="button"` without `name="add_row"`, `value="1"`, or `formnovalidate`.
- [x] 1.3 Remove the fallback `<button type="submit">` from `webapp/orgsyndb_web/templates/cotton/filter_bar.html`.

## 2. Script and stylesheet cleanup
- [x] 2.1 Remove `hideLiveSubmits` from `setupLiveListGuards` and remove `add_row` attributes from `DeliveryRowsController._syncControls` in `webapp/orgsyndb_web/static/lab.js`.
- [x] 2.2 Replace the `[data-scripted][data-view=...]` + `:not([data-scripted])` split-view selectors in `webapp/orgsyndb_web/static/lab.css` with direct `.split.split--outer[data-view="table"]` and `.split.split--outer[data-view="details"]` rules (including inside `@media (width < 56.25rem)`).

## 3. Tests
- [x] 3.1 Update `webapp/tests/test_delivery_rows.py`: remove `test_a_row_added_without_the_script`, update button markup assertions (`type="button"`, no `name="add_row"`), and test row-count bounds via posted row fields / preview without `add_row`.
- [x] 3.2 Update `webapp/tests/test_inventory_live_lists.py`, `webapp/tests/test_live_tasks_registry.py`, `webapp/tests/test_planning_list.py`, `webapp/tests/test_lab_script.py`, and `webapp/tests/test_stimulus_controllers.py` to remove assertions for the fallback filter submit button and `hideLiveSubmits` (and assert no fallback submit button on live filter forms).
- [x] 3.3 Update `webapp/tests/test_inventory_table.py` to assert the screen-only `[data-view="table"]` and `[data-view="details"]` rules directly and remove the checked-radio / `:not([data-scripted])` fallback assertions.
- [x] 3.4 Update `webapp/tests/test_form_pickers.py` and `webapp/tests/test_widgets_item_page.py` to align scenario/test names with the updated specs while keeping native-control submission and initial server-order coverage.
