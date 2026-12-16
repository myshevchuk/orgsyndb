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

- **Lock first, then read and validate.** Every write that the lock
  guarded runs in one transaction that takes its row locks before it
  binds or validates a form or reads the state it checks. The rows to
  lock are identified from the URL or the posted input (an order
  number, a sequence key, an entry ID); everything validated is then
  read again under the locks, so a write that waited for another sees
  that other's result. Data loaded before the transaction (the new-order
  form's prefetched routes and `fixed` choices) only prefills and is
  re-read for validation.
- **One lock order.** Order, then sequence, then procedures by
  ascending ID, then revisions by ascending ID, then the row a model
  save or delete locks for itself (the atomic-writes mixin below), which
  is always taken at write time, after the view's locks. Collection
  views never lock an order; the order code already locks the order row
  first. `Task.save()`'s existing re-lock of its order comes after
  validation and names a row the request already holds or has just
  inserted.
- **Entry IDs from raw input.** `sequence_steps` and `stage_add` read
  the entry IDs to lock from `request.POST` before the form validates
  them; values that are not positive integers in range are skipped
  there and refused by the form as today, never queried.
- **Procedure and sequence views.** A POST locks the procedure's or
  sequence's row; the stale-draft check, `check`, `draft_new`, scope
  positions, withdrawal and restore then read a state no other write
  to that record can change. `sequence_steps` locks the sequence, then
  the procedures of the entries it will name (the posted ones and the
  stored ones).
- **Orders and stages.** The order form's POST locks the order (when
  it exists), then the sequence it names (posted for a new order,
  stored for an edit; for a new order whose sequence is fixed by the
  query, `fixed=1`, the fixed key, since the disabled field is not
  posted), then the procedures of that sequence's step entries, before
  validating. This covers creation and every edit
  that re-plans stages (`start_step` changed); an edit that leaves the
  plan alone takes the same locks, which costs nothing measurable.
  `stage_add` locks the order, then, for an entry, its procedure, and
  validates the entry under the lock. So `scope_edit`'s "in use"
  refusal and a new use of the entry cannot interleave.
- **Revisions and rows in the model layer.** `ProcedureRevision.save`/
  `delete` lock the procedure's row, then run `clean()` and the frozen
  check, so two revisions of one procedure cannot both pass the
  sibling comparison. `RevisionRow.save`/`delete` read the row's stored
  revision ID without a lock, lock the procedures of the stored and new
  revisions (ascending ID), then those revisions (ascending ID), then
  read the stored revision ID again and start over if it moved, before
  the frozen check. No row is locked ahead of its procedure. `ProcedureRevision.delete` refuses a checked stored
  row, mirroring `save`. Queryset deletes (`demo_data --replace`) do
  not call it.
- **Atomic record writes stay.** `LockedWrites` also made every save
  and delete of its models one transaction, keeping the record and its
  history insert together. A small mixin in `orgsyndb_web` keeps that:
  save and delete run in `transaction.atomic()`, and an existing row is
  locked (`select_for_update`) first, so concurrent edits of one record
  commit, and record their history, one after the other. An existing row is
  locked through `filter(pk=...)` on the base manager, since a new row
  may already carry a primary key (`Article`, accounts created with an
  ID). Its queryset's delete first collects the matching IDs, locks
  them through the base manager in ascending ID order (a plain
  `select_for_update` on the queryset would fail on PostgreSQL for the
  outer joins of the article admin's list and the demo's tree
  deletes), and deletes only those rows, so the admin's bulk delete and
  a booking that locks the same article are serialized.
  Accounts, terms, substances and their classes, notebooks and
  articles use it. `AccountManager` keeps its name, since
  `accounts/migrations/0003` imports it, built on the new queryset.
  The article admin's delete waits for an item booking on the same
  article and then deletes only rows still unused; the database's
  protected reference refuses the rest. The admin checks for items
  before it takes the lock, so a booking that lands in between ends in
  an error page, as it did under the advisory lock.
- **IDs serialized by a counter row, computed from the highest key.**
  `_next_key` locks the `tasks.Counter` row `procedure` or `sequence`
  (created on first use with `get_or_create`, so two first uses race
  safely on the primary key), then computes one above the highest
  existing key, as today, and keeps the `9999` exhaustion error. The
  counter's value is set to the number issued but never decides it. So
  an ID inserted outside the form, by the demo data or a test, is
  honoured; a rolled-back creation issues nothing; and
  `demo_data --replace` needs no counter reset beyond today's order
  counter.
- **Rejected: a counter that decides the number.** It breaks "one
  above the highest" once a key is inserted without it, and needs a
  reset on replacement and a rollback boundary around every refusal.
- **Rejected: a data migration seeding a counter.** Migrations stay
  schema-only before 1.0 (operator, 2026-12-16).
- **Rejected: moving `Counter` to `orgsyndb_web`.** A model move
  recreates the table empty and, without a data migration, restarts
  order numbers.
- **Constraint races answer like validation.** Two procedures restored,
  created or classified at once onto the same journal entry hit
  `collection_procedure_entry_once`. The views run the write in a
  savepoint, catch that `IntegrityError` and answer with the
  constraint's message, "Another procedure names this lab notebook
  entry.": `restore` as its error message, the new-procedure and
  classification forms as an error at `journal_entry`; nothing is
  written.
- **Demo command.** `demo_data` takes
  `LOCK TABLE tasks_counter IN EXCLUSIVE MODE` first in its
  transaction, so two runs (`--if-empty` on two starting containers)
  serialize and the second sees the first's records. It assumes no
  live writes during `--replace` (a test-deployment operation): a live
  order POST holding a sequence row while waiting for the counter
  table could deadlock with it, and PostgreSQL would cancel one.
- **Article bookings.** `set_category` reads the article with
  `select_for_update`, as `create_item` and the article-number booking
  already do, so its history row and its refusal of a deleted article
  see the latest state.
- **Setting history.** `Setting` changes from `HistoricalRecords` to
  `RecordedHistory`, ordered by record ID like every other lab
  record's history; the migration only alters the historical model's
  options.
- **Notebook and substance.** `Notebook.save` and the substance's
  partial save read the stored row under the mixin's row lock,
  closing the check-then-write gap.
- **Constraints.** `Order`: `NOT (cancelled AND failed)` and
  `ended IS NULL OR (started IS NOT NULL AND ended >= started)`, with
  violation messages, so the admin's order form (a ModelForm, which
  validates constraints) shows an error instead of saving. The order
  actions never set both flags (cancel needs planned or running; fail
  needs running). `planning.Parameters`: a unique constraint on a
  constant expression (one row) and `high_days < medium_days`. The
  spec already states both rules; the database now refuses a bypassing
  write. Test fixtures that store such orders change to valid ones.
- **Migrations.** `journal/migrations/0001` names `LockedWrites` among
  `Notebook`'s bases; with the module gone, that base is dropped from
  the migration (a mixin base changes no schema). Otherwise
  schema-only and generated. Before merging, a read-only query checks
  the local demo database for rows the constraints refuse, and the
  migrations are applied to it.

## Risks / Trade-offs

- A deadlock between two row-locking paths would now surface as a
  database error instead of a wait; the single lock order above is the
  mitigation, and the tests check the order of the locks taken.
- A deployed test database with rows the new constraints refuse stops
  the migration; such a database is emptied and reseeded, as other
  pre-1.0 schema changes required.
- Writes the lock used to serialize across unrelated records now run in
  parallel; no invariant spans them (checked per site in tasks.md).
