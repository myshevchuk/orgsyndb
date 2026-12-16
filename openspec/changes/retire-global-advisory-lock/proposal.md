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
- Procedure and sequence writes lock the procedure's or sequence's row;
  a write naming a scope entry (sequence steps, a stage) also locks the
  entry's procedure. Locks are taken in one order: order, sequence,
  procedures by ID.
- New procedure and sequence IDs come from `tasks.Counter` (names
  `procedure` and `sequence`), started on first use from the highest
  existing ID; `demo_data --replace` deletes every counter.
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
  cancelled and failed.

## Impact

- `src/orgsyndb_web/lock.py` (removed), `src/orgsyndb_web/models.py`
- `src/accounts/`, `src/vocabulary/`, `src/registry/`, `src/journal/`,
  `src/inventory/`, `src/collection/`, `src/tasks/`, `src/planning/`,
  `src/demo/` models, views and bookings; new migrations
- tests that patch or assert the lock; `src/tests/test_lock.py`
  replaced
- `docs/database-schema.html` regenerated
