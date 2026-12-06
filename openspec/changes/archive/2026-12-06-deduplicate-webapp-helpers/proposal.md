## Why

The November code audit (1.0-beta goal "The November code audit is
addressed in the web application", phase 4A of its plan) found helpers
copied between the lab application's apps: the same tree walk, the
same history records and admin mixins, the same task-state tuples and
number check, written two or three times. Copies drift; the beta
should start from one of each. Phase 3A (dead code) is done on
`develop`.

## What Changes

- `vocabulary/models.py`: `descendant_ids(term)` returns the IDs of
  the terms filed under a term without fetching the rows;
  `descendants()` builds on it. `filed_under(model, key)` moves here
  from `registry/views.py` and `inventory/views/categories.py` and
  returns a set (the registry uses it in `__in`, where order does not
  matter). The callers that build `{pk, *(t.pk for t in
  descendants(x))}` (`inventory/views/common.py`, `vocabulary/models.py`,
  `vocabulary/forms.py`) use `descendant_ids`.
- `orgsyndb_web/history.py` (extended; it already holds
  `RecordedHistory`): the `Change` and `Entry` records
  now duplicated in `tasks/history.py` and `inventory/history.py`
  (identical fields; each module keeps its docstring's heading rule in
  its own code); `orgsyndb_web/admin.py` (new or extended): a
  `NoRevertHistoryAdmin` mixin (`revert_disabled`, `history_form_view`)
  for `tasks/admin.py` and `inventory/admin.py`, and read-only admin and
  inline mixins replacing only the permission methods that return
  `False` unconditionally. Methods that call `super()` or allow
  anything stay as they are: `OpeningOnlyAdmin.has_delete_permission`,
  `DeliveryNoteAdmin`'s change permission, and `TaskStepInline`'s
  inherited change permission. Staff status stays checked by Django's
  `AdminSite`.
- `demo/seed.py`: `language()` is replaced by
  `orgsyndb_web.middleware.site_language()`, its exact copy; the
  `demo_data` command calls it where it calls `seed.language()` today,
  before `seed.clear()`, so `--replace` still keeps the language
  (lab-demo "Language of the demo texts").
- `tasks/models.py`: `OPEN_STATES` (planned, running) and
  `CLOSED_STATES` (ended, failed, cancelled), used by `planning/plan.py`
  (`ACTIVE`), `inventory/bookings.py` (`OPEN`), `tasks/closing.py`
  (`CLOSED`), their importers `inventory/forms.py`, `tasks/admin.py`,
  `tasks/forms.py` and `demo/seed.py`, `Task` itself and the
  planned/running literal in `tasks/views.py`. Every use is a membership
  test, so order and identity do not matter.
- `AssigneeField` moves from `tasks/forms.py` to `accounts/forms.py`;
  `journal/forms.py` and `tasks/forms.py` import it from there.
- `inventory/forms.py`: a `UniqueBatchNumber` form mixin holds the
  `clean_number` that `BatchEditForm` and the admin's `BatchAdminForm`
  (`inventory/admin.py`) both define.
- Local write-path cleanups: `Task.clean` reads the stored
  `substance_id` once; `task_list` builds the shown tasks by applying
  the requested state's test (`STATE_TESTS`) to `counted`, instead of
  running the person, priority and search filters a second time, and
  keeps its three summary counts over `counted` (task-tracker "Live
  task list"). In `inventory/bookings.py`, `_delivery_rows` reads the
  article numbers of all rows in one query, and the historical note
  reads its rows' quarters in one query after it locks its items; both
  then check the rows in submitted order, so the stages stay as they
  are (every row's batch and article checks before any quarter or
  stock check) and the first failing row of a stage is still the one
  reported. The stock checks stay one row at a time under the lock,
  since an earlier row can use unknown-batch stock a later row needs
  and a later refusal rolls the earlier assignments back.

Not in scope: `FORGE_ADMIN_NAME` / `ADMIN_LOGIN` in `accounts`, which
go with Forgejo in task 4d.

## Why No Spec Changes

Every change moves or merges code that already behaves alike, or reads
the same data with fewer queries; no answer, page, form, admin screen,
error message or booking changes.

- `web-app` ("Permissions", "Change history", the admin requirements):
  the admin mixins return the same permissions and the history views
  the same records; the history page template is already shared.
- `vocabulary` and `registry` (term trees, list filters): `filed_under`
  admits the same IDs; a set instead of a list in `__in` selects the
  same rows.
- `end-product-inventory` ("Delivery notes", "Batches"): the number
  check and its message are the same text from one place; the note's
  checks refuse the same lines with the same first error.
- `task-tracker`: the state tuples hold the same states; the task list
  counts the same tasks.
- `lab-demo`: the seed reads the language by the same rule.

## Impact

Python modules of `accounts`, `demo`, `inventory`, `journal`,
`orgsyndb_web`, `planning`, `registry`, `tasks` and `vocabulary`. No
template, script, stylesheet, migration or translation changes. A
missed import shows as an `ImportError` at start-up or in the suite.

## Verification

- The full lab application suite (`uv run pytest -n auto` in
  `webapp/`) passes with no test edited, and `Lab application` is green
  on the branch.
- `tests/test_query_counts.py` passes unchanged. It does not measure
  bookings, so a new test file, `tests/test_delivery_note_checks.py`,
  is written first against the current code and passes before and
  after: for a historical and an open delivery note with several rows,
  it fixes which error a note with a missing batch on one row and a
  quarter conflict or stock shortage on an earlier row reports, and
  asserts that the article-number and quarter reads take one query
  each after the change (written to the target count and expected to
  fail only on that count before it).
- `grep` finds one definition each of `filed_under`, `Change`/`Entry`
  (outside `demo/data.py`'s own record and the tests), the task-state
  tuples, `AssigneeField` and batch-number `clean_number`.
