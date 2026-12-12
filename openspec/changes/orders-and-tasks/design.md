## Context

The `tasks` app holds `Task` (a numbered synthesis, `T-001`),
`TaskStep` (its stages), `Subtask` (work under a task or a stage, with
kinds), `ChecklistItem` and `Counter`. `inventory.Batch.task_step` and
`inventory.VesselMovement.task_step` point at stages,
`journal.Entry.task_steps` and `registry.Substance.tasks` are reverse
names. `orgsyndb_web.lists.Order` is the resolved sort order of a main
list and is imported as `Order` by every list view, among them the
task list's.

The owner's vocabulary (2026-12-12): Auftrag / Order, Stufe / Stage,
Aufgabe / Task; order numbers with `P`. Specs keep structure; this
change restates the requirements only as far as the names demand.

## Goals / Non-Goals

**Goals:**

- One name per concept across texts, code, URLs, identifiers, specs and
  documents, so the next changes build on the final vocabulary.
- No change of behaviour beyond names, the number prefix and the paths.
- Free the word *Auftrag* / *order* on the demand side: planning calls a
  recipient's delivery demand an order today (`Mindestzahl der
  Aufträge`, `Auftragsmodell`). The owner decided on 2026-12-12 to
  phrase it around *Bedarf*, the producer's view.

**Non-Goals:**

- Reaction runs (`Ansatz`), moving the journal entry, batches and
  withdrawals from the stage to a run, closing stages, `Nacharbeit` as
  a stage: `stage-runs`.
- Tasks without an order and the `/tasks/` list: `standalone-tasks`.
- Trimming the restated requirements to structure: later, area by
  area. A rename restates them as they are, with the new names.
- Renaming the app label `tasks` or the capability `task-tracker`; the
  app will hold tasks, and the capability name is internal.

## Decisions

**1. Names.**

| Concept | German | English | Model | Table | Paths |
|---|---|---|---|---|---|
| numbered synthesis | Auftrag, Aufträge | order, orders | `tasks.Order` | `tasks_order` | `/orders/`, `/orders/<number>/…` |
| its stage | Stufe, Stufen | stage, stages | `tasks.Stage` | `tasks_stage` | `/orders/stages/<id>/journal/` |
| work item | Aufgabe, Aufgaben | task, tasks | `tasks.Task` | `tasks_task` | `/orders/<number>/tasks/…` |
| checklist item | Prüfpunkt | checklist item | `tasks.ChecklistItem` | `tasks_checklistitem` | `/orders/<number>/checks/…` |
| a recipient's delivery demand | Bedarfsfall, Bedarfsfälle | demand event | — | — | — |

Fields and reverse names follow: `Stage.order`, `Task.order`,
`Task.stage`, `ChecklistItem.stage` and `.task`, `Batch.stage`,
`VesselMovement.stage`; `Order.stages`, `Order.tasks`,
`Stage.tasks`, `Substance.orders`, `Sequence.orders`, `Entry.stages`,
`User.assigned_orders`, `User.assigned_tasks`, `User.created_orders`.
`Order.start_step` and the query parameter `start_step` keep their
name: they count the steps of a sequence, as do `/sequences/<ID>/steps/`
and the sequence editor. Every identifier of an order's stage follows
the stage: `/orders/<number>/stages/<id>/<action>/`,
`/orders/<number>/stages/<id>/checklist/`, the parent value
`stage-<id>`, the batch and withdrawal forms' `?stage=<id>`, and the
English texts `Stage <n>`, `Stage done`, `Lab notebook of stage <n>
saved.` (German already `Stufe`). The admin keeps the app label:
`/admin/tasks/order/`. The counter is named `order`
and numbers read `P-` and at least three digits. URL names, view and
form functions, template names and modules follow
(`subtask_views.py` → `task_views.py`, `subtask_forms.py` →
`task_forms.py`, `subtasks.py` → `task_kinds.py`), as do cookies and
element IDs that the specs name (`order-list-view`, `order-counts`,
`order-row-`).

`orgsyndb_web.lists.Order` becomes `SortOrder`.

*Alternative rejected:* keeping `Task`/`TaskStep`/`Subtask` in the code
and renaming only the texts. The code would then call an order a task
and a task a subtask, which the next two changes would have to
untangle under their own diffs.

*Alternative rejected:* `WorkOrder` or `ProductionOrder` as the model,
to avoid the clash with the sort order. The owner chose `Order`;
renaming the sort-order class removes the clash at its source.

**2. German texts.** Every text follows the table, with its grammar:
`Neuer Auftrag`, `Auftrag <number> gespeichert.`, `Der Auftrag …`,
`Auftragsseite öffnen`, `Auftragsdaten`; `Neue Aufgabe`,
`Aufgabe gespeichert.`, `Aufgabe löschen`, `Art der Aufgabe`,
`Standard-Aufgaben`; `Synthesestufen` → `Stufen`; the notebook page's column
`Aufgabenschritte` → `Auftragsstufen`. English likewise: `New order`,
`Order <number> saved.`, `New task`, `Stages`.

**3. Demand events.** A demand event (`Bedarfsfall`) is what planning
called an order: the deliveries of one item to one recipient on one
day, own use included. Texts: `Minimum demand events` /
`Mindestzahl der Bedarfsfälle`, `Demand-event model` /
`Bedarfsfallmodell`, `%(count)s demand events · median …` /
`%(count)s Bedarfsfälle · Median …`, `from %(count)s demand event(s)` /
`aus %(count)s Bedarfsfall/Bedarfsfällen`. The parameter `min_orders`
becomes `min_events`, and the forecast code's names follow
(`order_window`, `order model` in docstrings). What the forecast counts
does not change.

**4. Migration.** Django's autodetector cannot see that `Task` is both
an old and a new name: it would create `Order` and delete `Subtask`. The
migration is therefore written by hand, schema only, in this order:
`RenameModel` `Task` → `Order` and `HistoricalTask` → `HistoricalOrder`;
then `Subtask` → `Task` and `HistoricalSubtask` → `HistoricalTask`;
`TaskStep` → `Stage` and `HistoricalTaskStep` → `HistoricalStage`;
then the `RenameField`s and the `AlterField`s of related names, and the
renamed constraints and indexes. `inventory` gets its own migration
for `Batch.task_step`, `HistoricalBatch.task_step` and
`VesselMovement.task_step` → `stage`, with the withdrawal check that
names the field; `planning` one for `min_orders` → `min_events`. After
them `makemigrations --check` reports no changes. They are verified on
PostgreSQL, the only supported database; where reusing a table name
collides with a leftover index name, the migration renames the index
first. It converts no data. Existing task numbers keep their `T-`
prefix in a database that is migrated rather than written again; the
demo and the test databases are written again, as the owner decided
for earlier task migrations.

**5. Specs.** Each requirement that names tasks, subtasks, task steps
or their paths and identifiers is restated with the substitutions of
decision 1 and 2, and renamed where its name holds `Task` or
`Subtask`. Prose that calls a stage a "step" keeps the word where it
is not a text the application shows; `stage-runs` reworks those
requirements.

## Risks / Trade-offs

- [The word *order* also means sort order in the specs and the UI] →
  The code no longer shares the class name; in prose the context tells
  them apart (`an order's number`, `the list's order`).
- [A large mechanical diff hides a slip] → The tests are renamed first
  and fail on the old names; the reviewer reads the diff against the
  name table.
- [A migrated database keeps `T-` numbers] → The only supported state
  after this change is a demo database written again; the lab has no
  data of its own yet.
- [Accounts redirect to `/tasks/`] → Sign-in, sign-out and the
  password change lead to `/orders/`.

## Migration Plan

Deploy (`deploy/compose.yaml`): rebuild the `app` image, which runs
the migrations when it starts; then run `demo_data --replace` in the
`app` container before opening the site again. `demo_data --replace`
refuses a database without the demo mark; the test server's holds it.
