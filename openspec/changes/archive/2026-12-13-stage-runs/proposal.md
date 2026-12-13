## Why

A stage of an order is one attempt today: it names one journal entry,
records its batches and takes its withdrawals itself. In the lab a
stage often takes more than one attempt: a run fails or yields too
little for the next stage, or the work is split, and each attempt has
its own notebook entry, batch and analytics. The owner decided on
2026-12-12 that a stage groups its runs (`Ansatz`), each a task with
one journal entry, and that a stage is done once a run of it is done
and made a batch.

## What Changes

- **BREAKING** A new task kind, the run (`Ansatz`, `Run`), stands under
  a stage. Every stage gets one run when it is planned; more may be
  added. A run holds `Analytik` and `Sonstiges` tasks under it.
- **BREAKING** The journal entry moves from the stage to the run: a run
  names at most one entry, no two runs name the same one, and a run is
  `in_progress`, `done` or `failed` only while it names one. The form
  that sets it posts to `/orders/<number>/tasks/<id>/journal/`; the
  stage's journal form and `/orders/stages/<id>/journal/` go.
- **BREAKING** Batches and withdrawals are recorded from a run instead
  of a stage: `Batch.run` and `VesselMovement.run` replace `stage`, and
  the batch and withdrawal forms take `?run=<id>` instead of
  `?stage=<id>`. An order's batches are those its runs made.
- A stage may be marked done, by its action or the order's `step`
  action, only once one of its runs is done and made a batch.
- Replanning the stages removes a stage's empty runs with it and keeps
  every other rule on recorded work, now read from the runs.
- The default `Analytik` of a new order goes under the run of its last
  stage.
- The journal page, the batch and vessel pages and the inventory lists
  name the run where they named the stage.
- The demo data set shows a stage with a failed run and a done one.
- Existing data is not converted: the demo data set is written again.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `task-tracker`: runs as a task kind; stages carried out by runs; the
  journal entry, batches and withdrawals on runs; the stage `done`
  rule; replanning with runs.
- `end-product-inventory`: batches and withdrawals name a run; forms
  take `?run=<id>`; pages and lists name the run.
- `production-planning`: an order's batches are its runs' batches.
- `lab-journal`: runs name entries, one run per entry; the journal page
  lists the run.
- `lab-demo`: batches from runs; a stage with two runs.
- `web-app`: the dialog and searchable-choice scenarios name runs where
  they named stages.

## Impact

- `src/tasks/` (models, migration, stage planning, views, forms,
  templates, admin, history, locale), `src/inventory/` (models,
  migration, forms, bookings, batch and vessel views, lists),
  `src/journal/` (model docstrings, page), `src/planning/` where it
  reads an order's batches, `src/demo/`.
- `docs/database-schema.html` regenerated; `README.md`,
  `docs/PLANNING.md` and `docs/PLANNING.de.md` where they describe a
  stage's journal entry, batches or withdrawals.
- Deploy: the migrations drop the stage's journal entry and the batch's
  and withdrawal's stage; the order tables are emptied before migrating
  and the demo data written again.
