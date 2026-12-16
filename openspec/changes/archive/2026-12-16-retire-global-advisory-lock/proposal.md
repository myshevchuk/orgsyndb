## Why

One PostgreSQL advisory lock (`orgsyndb_web.lock`) serializes about
half the lab's writes. It was introduced so that writes and the export
of the static collection saw one consistent state; the static
collection is gone, and what is left is a lock that covers some models
and not others, is held across whole form and Markdown renders in the
procedure views, ignores the queryset's database, and can deadlock
against the row locks the newer code takes. The invariants it still
guards are local to one record and are better kept by that record's
row lock, a counter and database constraints.

## What Changes

- Remove `orgsyndb_web.lock` (`hold`, `LockedWrites`, `LockedQuerySet`)
  and every use: accounts, vocabulary terms, substances and their
  classes, notebooks, articles, procedure revisions and rows, the
  procedure and sequence views, the order form, adding a stage, the
  article and item bookings, and the demo data command.
- Writes take their row locks before validating, in one order: order,
  sequence, procedures by ID, revisions by ID. Procedure and sequence
  views lock their record; sequence steps, order creation and
  re-planning, and adding a stage also lock the procedures of the
  entries they name.
- New procedure and sequence IDs are serialized by a `tasks.Counter`
  row (`procedure`, `sequence`) and still computed as one above the
  highest existing ID.
- The former `LockedWrites` models keep atomic saves and deletes, now
  under their own row lock, so a record and its history commit
  together.
- `Notebook.save` and the substance's partial save read the stored row
  under its row lock; deleting a checked revision raises an error, as
  saving one does.
- Constraints: an order is never both cancelled and failed, and its end
  needs a start no later than it; the planning parameters are one row
  with `high_days < medium_days`. `Setting` keeps its history with
  `RecordedHistory`, like every other lab record.
- Schema-only migrations; the demo is reseeded.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `procedures`: Procedure records drops the transaction lock, states
  per-record serialization, unique IDs under concurrency, and that a
  checked revision cannot be deleted.
- `task-tracker`: Order record states that an order is never both
  cancelled and failed, enforced by the database and the admin.
- `production-planning`: Planning parameters are one record with
  ordered bands, enforced by the database.

## Impact

- `src/orgsyndb_web/lock.py` (removed), `src/orgsyndb_web/models.py`
- `src/accounts/`, `src/vocabulary/`, `src/registry/`, `src/journal/`,
  `src/inventory/`, `src/collection/`, `src/tasks/`, `src/planning/`,
  `src/demo/` models, views and bookings; new migrations
- tests that patch or assert the lock; `src/tests/test_lock.py`
  replaced
- `docs/database-schema.html` regenerated
