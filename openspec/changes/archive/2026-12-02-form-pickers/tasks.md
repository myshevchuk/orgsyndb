## 1. Library and controller

- [x] 1.1 Vendor Tom Select (JS, CSS, licence) under `orgsyndb_web/static/tom-select/`; load it on pages with forms (shell or form template)
- [x] 1.2 `searchable-choice` Stimulus controller: create/destroy with connect/disconnect, optgroups kept, no free text, substring search, Escape closes the list first, changes reach the native control
- [x] 1.3 `lab.css`: Tom Select on the app's tokens (light and dark), chips for multiple choices, amount groups and unit suffix

## 2. Choices

- [x] 2.1 Substance choice: `SubstanceKeyField` as a select of every substance, `<name> · <article number> · <key>`, ordered by shown name; datalist removed; new item, new batch, task forms
- [x] 2.2 Delivery note and open-delivery rows: item and batch choices searchable; `batch-narrow` resyncs the searchable batch choice
- [x] 2.3 Chemical classes: one multiple choice with parent paths, searchable

## 3. Amounts

- [x] 3.1 `inputmode` on decimal and count fields; unit suffix where the unit is fixed; amount and unit as one group (new batch, new vessel, batch edit yield, transfer target)

## 4. Tests, documents and check

- [x] 4.0 Tests: Django tests for option values, labels, order, blank start, prefills (query, step, edit), forged posts, marks, groups and input modes, replacing the datalist tests (substance links, numbers, item and batch forms) with the same coverage; Node harness tests for the controller's lifecycle, native events, search order and substring match, Escape coordination and both narrowing drivers

- [x] 4.1 German translations
- [x] 4.2 README: choosing substances, items, batches and classes; amounts (doc writer)
- [x] 4.3 Browser check in Chrome for Testing: search, keyboard, Escape inside a dialog, batch narrowing, dark mode, no-script fallback; a picker opened from a list page's dialog; a lower delivery row in a scrolled dialog, its list visible and a result near the edge clickable
