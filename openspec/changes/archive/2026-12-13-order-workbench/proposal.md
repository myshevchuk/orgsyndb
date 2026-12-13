## Why

An order's stage stacks five unrelated controls (a bare journal form,
plain made and withdrawn lines, a link, a disclosure, a button row) with
no order of steps; several primary buttons compete on one page, among
them `Stufe erledigt` in the band, which duplicates the stage's own
action; and nothing shows a stage's runs apart or what a stage still
needs before it can be closed. On 2026-12-13 the owner chose variant B
of the mock-ups, run tabs within a stage with a two-column workbench and
a closing line for the stage, with variant A's four-step ribbon inside
the active run.

## What Changes

- **BREAKING** The order action `step` (`Stufe erledigt`) and its
  route go; a stage is closed by its own `done` action.
- Each run of a planned or running order shows its four steps,
  `Laborjournal`, `Entnahmen`, `Aufgaben` and `Charge erfassen`, each
  marked done or open; an unfinished run names its next step as
  `Als Nächstes`.
- The current stage of a running order shows what closing it needs,
  each marked met or not, all three met exactly when it may be closed.
- **BREAKING** The `done` action reads `Stufe abschließen` (`Close
  stage`) on a stage and `Ansatz abschließen` (`Close run`) on a run;
  other tasks keep `Erledigt`.
- The order page's stages show their runs one at a time with a way to
  switch between them and to add one; each run's journal, withdrawals
  and batches sit beside its tasks (layout, design.md).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `task-tracker`: "Order page" (run steps, closing conditions),
  "Order actions" (no `step`), "Actions on tasks" (labels of `done`).

## Impact

- `src/tasks/views.py` (actions, run steps, closing conditions; the
  generic order-action route answers 404 once `step` is gone), templates under
  `src/tasks/templates/tasks/`, `src/orgsyndb_web/static/lab.css` and
  `lab.js` (run tabs), the German catalogue of `tasks`.
- Tests of the order page and actions.
- No model or migration change.

## Not in this change

Showing each run as a summary of its lab journal entry, reusing the
journal's code, is future work the owner named on 2026-12-13.
