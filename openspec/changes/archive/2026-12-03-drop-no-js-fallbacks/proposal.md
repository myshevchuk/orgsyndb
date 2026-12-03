# Change: Drop no-JavaScript fallbacks

## Why

The lab application runs in modern Chrome with JavaScript enabled, and its core
workflows (modal form dialogs, searchable record pickers, batch narrowing, live
stock previews, and dynamic delivery rows) already depend on `lab.js`, htmx,
Stimulus, and Tom Select. Maintaining server-side round-trips, hidden submit
buttons, CSS `:not([data-scripted])` selectors, spec clauses, and tests solely
for a JavaScript-disabled browser adds dead weight to every form change.

Full-page form URLs stay: they serve reloads, bookmarks, new tabs, and direct
HTTP tests.

## What Changes

- Remove no-JavaScript fallback requirements and scenarios from `web-app`
  ("Form dialogs", "Widgets", "Back links", "Live lists", "Searchable choices"),
  `end-product-inventory` ("Inventory forms", "Delivery rows", "Booking
  previews"), `lab-registry` ("Live substance list"), `task-tracker` ("Live
  task list"), and `production-planning` ("Planning list").
- Remove the server-side `add_row` round-trip in `DeliveryRows` and
  `_delivery_form`; render `Zeile hinzufügen` (`Add row`) as a plain
  `type="button"` handled by `DeliveryRowsController`.
- Remove the hidden fallback `Filter` submit button from `filter_bar.html` and
  `hideLiveSubmits` from `lab.js`.
- Replace the `:not([data-scripted])` and `[data-scripted]` split-view CSS
  selectors in `lab.css` with direct `[data-view="table"]` and
  `[data-view="details"]` rules so first paint uses the server-rendered
  `data-view` without waiting for `lab.js`.
- Remove and update tests that specifically asserted no-JavaScript fallback
  behaviour while keeping full-page form URL, reload, and server validation
  tests intact.

## Impact

- Affected specs: `web-app`, `end-product-inventory`, `lab-registry`,
  `task-tracker`, `production-planning`
- Affected code: `webapp/inventory/forms.py`, `webapp/inventory/views/notes.py`,
  `webapp/inventory/templates/inventory/note_form.html`,
  `webapp/orgsyndb_web/templates/cotton/filter_bar.html`,
  `webapp/orgsyndb_web/static/lab.js`, `webapp/orgsyndb_web/static/lab.css`
- Affected tests: `webapp/tests/test_delivery_rows.py`,
  `webapp/tests/test_form_pickers.py`, `webapp/tests/test_inventory_live_lists.py`,
  `webapp/tests/test_live_tasks_registry.py`, `webapp/tests/test_planning_list.py`,
  `webapp/tests/test_inventory_table.py`, `webapp/tests/test_lab_script.py`,
  `webapp/tests/test_widgets_item_page.py`, `webapp/tests/test_stimulus_controllers.py`
