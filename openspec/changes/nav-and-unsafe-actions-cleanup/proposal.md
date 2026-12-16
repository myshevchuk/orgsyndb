## Why

Three hazards in daily use. The navigation's `Analytik` link leads to
a placeholder page that holds nothing. The procedure list's details
offer `Prüfen` as a one-click primary button although the details show
none of the procedure's prose sections, so a reviewer can check a
revision without having read it, and a check cannot be undone. The
order list has no filter for failed orders, and its state sort puts
failed orders among the others by accident, as its copy of the state
order omits `failed`.

## What Changes

- **BREAKING** The `Analytik` link, the `/analytics/` page and its
  template are removed; `/analytics/` answers 404.
- **BREAKING** The procedure details no longer offer `Prüfen`; a check
  is made on the procedure's page or draft page, where `Prüfen` opens a
  confirmation dialog that names the revision and says a checked
  revision can no longer be edited. The dialog posts the `seen` of the
  page it was opened from, so the stale-draft guard is unchanged, and
  the author guard stays.
- The order list's `state` filter gains `failed`
  (`Fehlgeschlagen`, `Failed`), and its state sort orders running,
  planned, ended, failed, cancelled, the order the order model already
  uses.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: Paths names `/analytics/` among the paths answering 404.
- `procedures`: Procedure review checks after a confirmation dialog;
  Procedure details drop `Prüfen`.
- `task-tracker`: Order list gains the `failed` filter and sorts failed
  orders between ended and cancelled.

## Impact

- `src/orgsyndb/urls.py`, `src/orgsyndb_web/context_processors.py`,
  `src/orgsyndb_web/analytics.py` and its template (removed)
- `src/collection/views.py`, `src/collection/lists.py`, the templates
  `procedure.html`, `procedure_detail.html` and a new
  `check_form.html`
- `src/tasks/views/lists.py`
- `django.po`/`django.mo` of `orgsyndb_web`, `collection` and `tasks`
- `README.md`
- Tests: `test_shell.py`, `test_procedure_review.py`,
  `test_procedure_list.py`, `test_procedure_pages.py`,
  `test_order_list.py`
