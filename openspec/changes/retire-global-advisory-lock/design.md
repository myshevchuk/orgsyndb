## Context

`pg_advisory_xact_lock(<"orgsyndb">)` is taken by `lock.hold()` in
views and bookings and by `LockedWrites`/`LockedQuerySet` on some
models. It dates from when the lab exported a static collection and
needed every write serialized against the export. That export is gone
(remove-static-collection). Only `openspec/specs/procedures/spec.md`
still names the lock. Most guarded checks already have a backstop: a
unique constraint (article numbers, item size and unit, one draft per
procedure, a journal entry named once, term labels) or a row lock
(`Order`, `Article`, `Substance` taken with `select_for_update`).

## Goals / Non-Goals

**Goals:** keep every invariant the lock guards today with the record's
own row lock, a counter, or a constraint; no global serialization; no
change to forms, URLs, messages or workflows.

**Non-goals:** the backup script's `flock`; serializing tree-term moves
(their cycle check runs in `clean`, outside the lock, today too);
guarding live writes during `demo_data --replace`, which runs on test
deployments only.

## Decisions

- **Per-record row locks.** A POST to a procedure or sequence view runs
  in one transaction that first locks that procedure's or sequence's
  row (`select_for_update`); the stale-draft check, `check`, `draft_new`,
  scope positions and withdrawal then read a state no other write to
  that record can change. `sequence_steps`, `stage_add` with an entry,
  and creating an order with a sequence also lock the procedures of the
  entries they name, so `scope_edit`'s "in use" refusal and the new use
  cannot interleave. Lock order is order, sequence, then procedures by
  ascending ID; collection views never lock an order. This is the order
  the existing order code already uses (order row first).
- **Revisions and rows.** `ProcedureRevision.save`/`delete` and
  `RevisionRow.save`/`delete` read the frozen state with
  `select_for_update` on the revision rows inside their transaction.
  `ProcedureRevision.delete` refuses a checked stored row, mirroring
  `save`; queryset deletes (`demo_data --replace`) are unaffected.
- **ID counter, started lazily.** `_next_key` uses `tasks.Counter`
  (`procedure`, `sequence`): when the row is missing it is created with
  the highest existing number (`get_or_create`, so two creators race
  safely on the primary key), then `Counter.next` increments it in the
  caller's transaction, so a rolled-back creation leaves no gap.
  `demo.seed.clear` deletes every counter row; the next use starts again
  from the highest ID. `collection.views` already imports `tasks.models`.
- **Rejected: a data migration seeding the counter.** Migrations stay
  schema-only before 1.0 (operator, 2026-12-16).
- **Rejected: `MAX + 1` with a retry on the unique key.** It needs a
  savepoint and retry loop at every creation site, and a retry inside
  a form view re-renders state; the counter is one call.
- **Rejected: moving `Counter` to `orgsyndb_web`.** A model move recreates
  the table empty and, without a data migration, restarts order numbers.
- **Constraint races answer like validation.** Two procedures restored
  or classified at once onto the same journal entry hit
  `collection_procedure_entry_once`, and so do two new procedures or
  classifications naming one entry. The views catch that
  `IntegrityError` and answer with the constraint's message, "Another
  procedure names this lab notebook entry.": `restore` as its error
  message, the new-procedure and classification forms as an error at
  `journal_entry`, nothing written.
- **Demo command.** `demo_data` takes
  `LOCK TABLE tasks_counter IN EXCLUSIVE MODE` first in its transaction:
  two runs (`--if-empty` on two starting containers) serialize, and the
  second sees the first's records. It blocks only order and ID creation
  for the run's duration.
- **Notebook and substance.** `Notebook.save` and the substance's
  partial save read the stored row with `select_for_update` in their
  transaction, closing the check-then-write gap.
- **Constraints.** `Order`: `NOT (cancelled AND failed)`;
  `ended IS NULL OR (started IS NOT NULL AND ended >= started)`.
  The order actions never set both flags (cancel needs planned or
  running; fail needs running). `planning.Parameters`: a unique
  constraint on a constant expression (one row) and
  `high_days < medium_days`. Both already hold in the spec and in
  model validation; the database now refuses a bypassing write.
- **Migrations.** `journal/migrations/0001` names `LockedWrites` among
  `Notebook`'s bases; with the module gone, that base is dropped from
  the migration (a mixin base changes no schema). Otherwise
  schema-only, generated; checked against the local
  demo database before merging so they apply to existing demo rows.

## Risks / Trade-offs

- A deadlock between two row-locking paths would now surface as a
  database error instead of a wait; the single lock order above is the
  mitigation, and the tests exercise the paths that take two locks.
- Writes the lock used to serialize across unrelated records now run in
  parallel; no invariant spans them (checked per site in tasks.md).
