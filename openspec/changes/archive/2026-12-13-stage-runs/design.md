## Context

`orders-and-tasks` (merged 2026-12-13) renamed task, subtask and task
step to order, task and stage. A stage (`tasks.Stage`) still carries
`journal_entry`, and `inventory.Batch.stage` and
`inventory.VesselMovement.stage` point at it. Tasks (`tasks.Task`)
stand under a stage, at the order level or under an order-level task,
two levels deep.

The owner's decisions of 2026-12-12: a reaction task (`Ansatz`) gets its
own journal entry; a failed or partial run, or a split stage, gets
another run with its own entry, batch and analytics; a stage groups at
least one task; one run has exactly one entry once started, an entry
belongs to at most one run, entries without a run stay possible; the
user closes a stage, which needs at least one done run with a product
batch.

## Goals / Non-Goals

**Goals:**

- Runs as tasks under a stage, carrying the journal entry, batches and
  withdrawals the stage carries today.
- A stage closed by the user once a run of it succeeded.
- Every rule on a stage's recorded work (replanning, removal, the
  sequence lock) reads that work from its runs.

**Non-Goals:**

- Runs and other tasks without an order, and the `/tasks/` list:
  `standalone-tasks`.
- Entry attributes (date, author, revision used) and revisions naming
  the entries they draw on: `journal-entries`.
- Analytics ticked from reports or raw data: `qc-reports`, `raw-data`.
- `Nacharbeit` as a stage row. The order-level tasks already form the
  follow-up group, shown last under `Nacharbeit`; a stage of another
  kind would have to be excluded from every stage rule (current stage,
  progress, replanning, `done`) without adding behaviour. Left to the
  owner to revisit.
- Batch number suffixes for runs.
- Trimming the requirements this change restates to structure beyond
  the sentences it rewrites.

## Decisions

**1. A run is a task kind.** `TaskKind.RUN = "run"`, German `Ansatz`,
English `Run`. One entity keeps status, assignee, checklist, history and
lists the same for every kind. A run stands only under a stage
(`stage` set, `parent` empty). Under a run stand `Analytik` and
`Sonstiges` (`parent` the run); an order-level task keeps holding tasks;
no other task holds any. A run without a title shows as `Ansatz <k>`
(`Run <k>`), `<k>` its place among its stage's runs by position.

*Alternative rejected:* a `Run` model beside `Task`. It would duplicate
states, actions, forms, checklists and history for one kind of work.

**2. The run names the journal entry.** `Task.journal_entry`, a
one-to-one link to `journal.Entry` (nullable, `PROTECT`, reverse name
`run`), allowed only on a run (check constraint). A check constraint
also refuses a run that is `in_progress`, `done` or `failed` without
an entry; `open`, `waiting` and `skipped` runs may lack one, so a run
can be planned before its notebook page exists. `Stage.journal_entry`
goes. The form moves from the stage to the run:
`/orders/<number>/tasks/<id>/journal/`, same value syntax and messages;
an entry another run names, and clearing the entry of a run that needs
one, are refused with an error message. Two runs naming one entry at
once: the endpoint locks the entry row (created first if new) and
checks it inside the transaction, so the second gets the error message,
never an integrity error. Batches keep their own `journal_entry`: a
batch recorded from a run copies the run's entry at recording, and the
two are edited independently afterwards, as with the stage today.

**3. Batches and withdrawals belong to runs.** `Batch.run` and
`VesselMovement.run` (FK to `tasks.Task`, `PROTECT`, reverse names
`batches` and `withdrawals`) replace `stage`. The rules stay those of
the stage, read through the run's stage: the substances a run may make
are its stage's products; recording needs the order planned or running,
whatever the run's own state. A withdrawal may go into any run of a
planned or running order, whatever the vessel's substance, as into any
stage today; the order page offers per run the vessels of its stage's
substrates, as per stage today. The forms take `?run=<id>`, resolved as
`?stage=<id>` is today: the batch form answers 404 for an ID that names
no run and keeps `fixed=1`; the withdrawal form takes it as the initial
choice among the runs of planned or running orders and books the
posted one, refusing a task that is not a run. `Order.batches` is the batches its runs made; its product batches are
those of the order's substance made by a run that has not failed, so a
failed run's batch neither ends an order nor blocks `fail`. Every
reader of batches through stages follows, the order list's search,
column and sort included. The
withdrawal check constraint names `run`.

**4. Stages get runs.** Planning stages (`src/tasks/stages.py`) gives
every stage it adds one `open` run. A stage's recorded work is its
runs': a stage one of whose runs names an entry, made a batch or took a
withdrawal is never removed, and the sequence lock reads entries from
the runs. An empty run (`open`, no entry, batch, withdrawal, task or
checklist item) is removed with its stage, and does not count as a task
that keeps the stages total from reaching zero. Tasks of a removed
stage still go to the new last stage. The new-order default `Analytik`
goes under the run of the last stage; `Abfüllen` stays under the stage
and counts fillings from batches of its stage's runs.

**5. Closing a stage.** The stage `done` action and the order `step`
action are refused unless one of the stage's runs is `done` and made a
batch. The gate sits in the actions only. Ending an order still marks
every unfinished stage done: the order's product batch already shows the
synthesis succeeded, and earlier stages may have been taken from
stock. A failed run leaves the stage open; the user adds another run.

**5a. Follow-up and next work.** A task under a run stays open whatever
the run's state, so the default `Analytik` stays follow-up after its
run is done. Runs themselves do not count as follow-up or as an ended
order's next work: once the order is ended, an unused run is no
pending work. Next work lists a run's tasks after the run.

**6. Pages.** The order page shows each run under its stage with its
entry and form, its batches, withdrawals and the links to record a
batch and book a withdrawal; the stage shows none of these itself. The
batch page, the vessel page and the inventory lists name the run's
order, stage and label where they named the stage. The journal page's
column lists the run that names the entry.

**7. Migration.** Schema only, generated: add the kind choice and
`Task.journal_entry` with its constraints, remove `Stage.journal_entry`,
replace `Batch.stage` and `VesselMovement.stage` (and their history
fields) by `run`, rename the withdrawal constraint. No data is
converted. A database holding withdrawals cannot take the new
withdrawal constraint, so the deploy empties the order tables first,
as on 2026-12-09: `TRUNCATE tasks_stage CASCADE;` empties stages,
tasks, batches, vessels and their movements and stock. `demo_data
--replace` then writes the demo again; its deletion order puts batches
before the tasks that made them.

## Risks / Trade-offs

- [Existing links are dropped by the migration] → Only demo data
  exists; the deploy empties and writes it again.
- [Every stage now holds a run, which could block clearing the stages
  total] → Empty runs go with their stage (decision 4).
- [Runs must name an entry before they start] → Users who start work
  before the page number is known record it as `waiting` or name the
  entry first; field-test point.

## Migration Plan

Deploy (`deploy/compose.yaml`): stop the `app` service, run
`TRUNCATE tasks_stage CASCADE;` in the database, rebuild and start the
`app` image, which runs the migrations when it starts, then run
`demo_data --replace` in the `app` container. The local `demo`
database gets the same.

## Open Questions

- `Nacharbeit` as a stage row (see Non-Goals).
