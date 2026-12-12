## Why

The owner settled on 2026-12-12 a new vocabulary for the lab's work. A
numbered synthesis of one substance, today's task, is an **Auftrag**
(order): the roadmap of what has to be done to make a product, usually
in answer to the planning list. The work items under it, today's
subtasks, become **Aufgaben** (tasks), the to-do entities that later
changes extend to reaction runs and standalone work. A task step
becomes a **Stufe** (stage). The batch-name suffixes `T` (test) and `A`
(Ansatz) are taken, so order numbers take the prefix `P`.

This change only renames. The remodel of stages into groups of
reaction runs (`stage-runs`) and tasks without an order
(`standalone-tasks`) follow as their own changes, so that their
behaviour is reviewed apart from a rename that touches most of the
application.

## What Changes

- **BREAKING** Today's task is an order: `Auftrag` / `Order`, numbered
  `P-` and at least three digits (`P-001`), its pages under `/orders/`
  (`/orders/P-001/`, `/orders/new/`). `/tasks/` answers 404 until
  `standalone-tasks` gives it the task list.
- **BREAKING** Today's subtask is a task: `Aufgabe` / `Task`
  (`Neue Aufgabe`, `Aufgabe gespeichert.`); today's task step a stage:
  `Stufe` / `Stage` (`Synthesestufe` becomes `Stufe`).
- Every text, identifier and requirement that names them follows:
  German and English texts, URL names, cookies and element IDs
  (`order-list-view`), model, field and table names (`tasks.Order`,
  `tasks.Stage`, `tasks.Task`; `Batch.stage`, `VesselMovement.stage`),
  the admin and the demo data.
- **BREAKING** Planning's demand side no longer speaks of orders: a
  recipient's delivery demand is a demand event (`Bedarfsfall`), the
  order model the demand-event model (`Bedarfsfallmodell`), the
  parameter `min_orders` becomes `min_events`. What the forecast counts
  does not change.
- Sign-in, sign-out and the password change lead to `/orders/`.
- The sort order of the main lists, `orgsyndb_web.lists.Order`, is
  renamed `SortOrder`, so that `Order` names one thing in the code.
- No behaviour changes beyond the names, the number prefix and the
  paths. Existing data is not converted: the demo data set is written
  again.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `task-tracker`: every requirement renamed and restated with orders,
  stages and tasks; order numbers `P-`; paths under `/orders/`.
- `production-planning`: demand events in "Demand models", "Item
  forecast", "Planning parameters" and the forecasts; orders where it
  matched tasks.
- `end-product-inventory`, `lab-overview`,
  `lab-journal`, `lab-registry`, `procedures`, `lab-demo`,
  `database-diagram`, `web-app`: the requirements that name tasks,
  subtasks or task steps, or the paths and identifiers of tasks,
  restated with the new names.

## Impact

- `src/tasks/` throughout (models, migration, views, forms, admin,
  history, templates, URLs, locale); the foreign keys and related names
  in `src/inventory/`, `src/collection/`, `src/journal/`, `src/registry/`;
  `src/planning/`, `src/overview/`, `src/demo/`; `orgsyndb_web.lists`
  and every list view importing its sort order; the sidebar link.
- One generated migration renaming models and fields; no data step.
  Deploying needs the demo data written again (`demo_data --replace`),
  as for earlier task migrations.
- Tests across `src/tests/` that name tasks, subtasks, steps or their
  paths and texts.
- Documents naming tasks: `README.md`, `docs/PLANNING.md`,
  `docs/PLANNING.de.md`, `docs/database-schema.html` (generated).
