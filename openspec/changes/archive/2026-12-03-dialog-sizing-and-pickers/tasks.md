# Tasks: Dialog sizing and picker polish

- [x] 1. Tighten dialog typography, field spacing, header/footer padding, and textarea height in `webapp/orgsyndb_web/static/lab.css` so standard dialogs fit within one screen while delivery sheets scroll rows.
- [x] 2. Add `compact` (`22rem`) dialog/form width in `webapp/orgsyndb_web/static/lab.css` and `webapp/orgsyndb_web/templates/orgsyndb_web/form.html`, and use `"width": "compact"` on `article_number` in `webapp/inventory/views/articles.py`.
- [x] 3. Set `table-layout: fixed` and stable column/wrapper widths on `.note-lines` in `webapp/orgsyndb_web/static/lab.css` so the `"Gebinde"` picker never shifts width on selection.
- [x] 4. Replace the `ts-typing` `onType` toggle in `webapp/orgsyndb_web/static/lab.js` with pure CSS `:is(.focus, .input-active, .dropdown-active)` hiding of `.item[data-value=""]` in `webapp/orgsyndb_web/static/lab.css`.
- [x] 5. Update CSS assertions in `webapp/tests/test_form_pickers.py` and add a check for `.note-lines` `table-layout: fixed` and `article_number` compact width.
