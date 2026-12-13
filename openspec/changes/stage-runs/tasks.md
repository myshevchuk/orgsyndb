## 1. Tests

- [x] 1.1 Tests of the restated requirements: runs as a task kind, their journal entry and its form, batches and withdrawals from runs (`?run=<id>`), the stage `done` rule, replanning with empty runs, default `Analytik` under the run, pages and lists naming the run, the journal page, the demo data set
- [x] 1.2 The diagram tests that name the removed columns; rename test fixtures and helpers from stage batches, withdrawals and journal entries to runs

## 2. Code

- [x] 2.1 `TaskKind.RUN`, `Task.journal_entry` with its constraints, run placement and children, run label; remove `Stage.journal_entry`
- [x] 2.2 `Batch.run` and `VesselMovement.run` replacing `stage`, with their rules, forms, bookings and views; generated migrations
- [x] 2.3 Stage planning gives each new stage one run; replanning and removal read recorded work from runs and remove empty runs
- [x] 2.4 Stage `done` and order `step` gate; run state actions need an entry and a planned or running order; the run journal endpoint replacing the stage's
- [x] 2.5 Order page, task forms and defaults, admin and history for runs
- [x] 2.6 Batch page, vessel page, inventory lists, journal page, the order list's batch search, column and sort, and planning read runs
- [x] 2.7 Demo data set with runs, a stage holding a failed and a done run; `--replace` deletes batches before their runs
- [x] 2.8 German texts in the locale files; recompile

## 3. Documents

- [x] 3.1 Regenerate `docs/database-schema.html`
- [x] 3.2 `README.md`, `docs/PLANNING.md`, `docs/PLANNING.de.md` where they describe a stage's journal entry, batches or withdrawals

## 4. Check

- [ ] 4.1 Tests of the areas touched, then the full suite on CI
- [ ] 4.2 Owner: write the demo data again locally and on the VPS
