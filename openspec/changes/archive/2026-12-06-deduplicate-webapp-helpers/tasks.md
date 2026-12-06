## 1. Shared helpers

- [x] 1.1 `vocabulary/models.py`: add `descendant_ids`, base `descendants` on it, move `filed_under` there (returning a set); switch its two former homes and the `{pk, *descendants}` callers.
- [x] 1.2 `orgsyndb_web/history.py`: shared `Change` and `Entry`; `tasks/history.py` and `inventory/history.py` import them.
- [x] 1.3 `orgsyndb_web/admin.py`: `NoRevertHistoryAdmin` and read-only admin/inline mixins replacing only permission methods that return `False` unconditionally; leave `OpeningOnlyAdmin.has_delete_permission`, `DeliveryNoteAdmin` and `TaskStepInline`'s change permission as they are.
- [x] 1.4 `demo/seed.py` drops `language()`; `demo_data` calls `site_language()` at the same point, before `seed.clear()`.
- [x] 1.5 `OPEN_STATES` and `CLOSED_STATES` on `tasks/models.py`; replace `ACTIVE`, `OPEN`, `CLOSED`, their importers (`inventory/forms.py`, `tasks/admin.py`, `tasks/forms.py`, `demo/seed.py`), the tuple in `Task` and the literal in `tasks/views.py`.
- [x] 1.6 `AssigneeField` to `accounts/forms.py`.
- [x] 1.7 `UniqueBatchNumber` mixin for `BatchEditForm` and `BatchAdminForm`.

## 2. Write-path cleanups

- [x] 2.1 `Task.clean` reads the stored `substance_id` once.
- [x] 2.2 `task_list` builds the shown tasks from `counted` with `STATE_TESTS[state]`; the summary counts stay over `counted`.
- [x] 2.0 Write `tests/test_delivery_note_checks.py` (error precedence across stages and rows for historical and open notes; one query each for article numbers and quarters) and commit it before 2.3.
- [x] 2.3 `_delivery_rows`: article numbers in one query; historical note: quarters in one query after locking; rows checked in submitted order in each stage; stock checks unchanged, one row at a time.

## 3. Verification

- [x] 3.1 Full suite in `webapp/` (`uv run pytest -n auto`) passes with no test edited; `tests/test_query_counts.py` unchanged and green.
- [x] 3.2 `grep` shows one definition each of the merged helpers.
- [x] 3.3 `Lab application` green on the branch.
