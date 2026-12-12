## 1. Searchable choices start closed

- [ ] 1.1 Update the searchable-choice controller test: an empty choice stays closed on focus and opens on click, typing and the down arrow
- [ ] 1.2 Set `openOnFocus: false` and the opening handlers for every searchable choice in `lab.js`

## 2. Fixing a choice

- [ ] 2.1 Tests: `fixed=1` on the new-item form (article hidden, no `Neuer Artikel`, context line, batches narrowed, posted article ignored), unknown value fixes nothing, no `fixed` fills in
- [ ] 2.2 Shared helper fixing a form field from the query in `orgsyndb_web`
- [ ] 2.3 New-item form and new-batch form honour `fixed=1` and name the record under the heading
- [ ] 2.4 Tests and implementation for the new-task form: fixed substance narrows sequences, fixed sequence fixes target and route, start step editable
- [ ] 2.5 Links carry `fixed=1`: `Synthese planen` (substance, article, item, sequence pages; planning list), `Neues Gebinde` (article page, article list), `Neue Charge`/`Wareneingang` (lists-by-substance details, item page); update link tests

## 3. List buttons carry the selection

- [ ] 3.1 Rows carry the value; `Neues Gebinde` (item list), `Neue Charge` (batch list), `Neue Charge`/`Wareneingang` (lists by substance) name the parameter
- [ ] 3.2 `lab.js` adds the selected row's value to the dialog address; controller test

## 4. Check

- [ ] 4.1 Area tests, browser tests of dialogs, then CI
