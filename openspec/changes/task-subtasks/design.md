## Context

`tasks.models.TaskStep` is a task's step: position, scope entry,
`done_on`, `journal_entry`. Batches (`inventory.Batch.step`),
withdrawals and journal entries refer to it, and `tasks.steps` plans
steps from a sequence. `Task.report` and `Task.qc_list` are flags whose
state makes `needs_follow_up`. The owner's decisions of 2026-12-09:
`Bericht` and `QC-Liste` at the task level; default subtasks with
opt-out; an explicit `Wartet`; task page mockup option A; dialogs as
mocked (`~/local/workspace/orgsyndb/tasks-design/`, outside the
repository). The brainstorms are there too.

## Goals / Non-Goals

**Goals:** see a task's whole work at a glance; track analytics,
filling and reports per stage; small checks as checklists; no unbounded
nesting.

**Non-Goals:** file uploads for analytics; editable dependencies;
reordering by drag; subtasks assigned to others filtering the task list;
substance-free general tasks; templates configured by users.

## Decisions

1. **The stage stays `TaskStep`.** It gains `status` (`open`,
   `in_progress`, `waiting`, `failed`, `skipped`) beside `done_on`,
   which alone makes a stage `Erledigt`. Batches, withdrawals, journal
   entries and sequence planning keep their foreign keys and rules.
   *Rejected:* one `Subtask` table for stages too (both brainstorms):
   it rewires inventory, journal, collection and planning four days
   before the beta for no behaviour the owner asked for.
2. **`Subtask`** has `task`, an optional `step` or `parent` subtask
   (at most one), `kind`, `title` (required for `Sonstiges`, else the
   kind's label), `status` with `done_on`, `assignee`, `note`,
   `position` among its siblings, and per kind: `batch` (`Analytik`),
   `reference` (`Analytik`, `Bericht`), `item` and `count`
   (`Abfüllen`). Depth: a subtask under a step or under a task-level
   subtask has no children; checked in `clean` and by a check
   constraint that `step` and `parent` are not both set. `QC-Liste`
   only at the task level; `Bericht` and `Sonstiges` anywhere;
   `Analytik` and `Abfüllen` under a stage or task level.
3. **`ChecklistItem`** belongs to a step or a subtask: `text`,
   `position`, `done_on`, `done_by`. No history of its own; the parent's
   history records ticks.
4. **States.** `Erledigt` sets `done_on` today; leaving it clears it.
   `Wartet auf Stufe <n>` is derived, never stored: a stage whose
   previous stage is not done (and not skipped), and a task-level
   `Bericht` or `QC-Liste` while the last stage is not done. A subtask's
   own `Wartet` is explicit, for external work.
5. **Follow-up.** `needs_follow_up` is: ended, not failed or
   cancelled, and a subtask not `Erledigt`, `Übersprungen` or
   `Fehlgeschlagen`. The task list's `Bericht` and `QC-Liste` columns
   read the task-level subtasks: `ja` when there is one and all are
   done, `nein` when one is open, `–` when there is none. `Abschließen`
   still ends the synthesis, so planning's synthesis time is unchanged;
   planning reads no flag.
6. **Defaults at creation.** The new-task form posts `defaults`, a set
   of `analytics`, `filling`, `report`, `qc`; ticked by default, with
   `filling` and `qc` only for a substance with an article; `Analytik`
   and `Abfüllen` go under the last stage (none without stages),
   `Bericht` and `QC-Liste` at the task level. `Abfüllen` takes the
   article's item with the most containers lacking per the forecast,
   else none.
7. **Default checklist of `Analytik`:** `1H-NMR`, `13C-NMR`,
   `LC-MS / HPLC`, `Reinheit bestätigt`; the new-subtask dialog offers
   them ticked, the user unticks.
8. **Filling progress** is derived: the containers of `filling`
   movements into the subtask's item from batches of its stage,
   unreversed, booked on or after the subtask's creation day.
9. **Page actions** are POSTs to `/tasks/<number>/subtasks/<id>/<action>/`
   and `/tasks/<number>/steps/<id>/<action>/` (`start`, `wait`, `done`,
   `fail`, `skip`, `reopen`) and `/tasks/<number>/checks/<id>/toggle/`,
   answered by refreshing `#task-refresh` (web-app "Live lists"
   conventions) or with a redirect without htmx. The outline keeps the
   open/closed state of its folds across refreshes.
10. **Demo.** Ended demo tasks with both flags on get a done `Bericht`
    and `QC-Liste`; those needing follow-up an open one; running tasks
    an `Analytik` with a half-ticked checklist and an `Abfüllen`.

## Risks / Trade-offs

- [Two places hold work: steps and subtasks] → the page and the
  progress treat a stage like a subtask; the model difference stays
  internal.
- [Four days] → the change lands only with the suite green by Saturday;
  otherwise Monday.
- [Ticking a checklist item does not close its subtask] → intended, as
  in Org; the page shows `[n/m]` beside the subtask's own state.

## Migration Plan

Generated migrations; reseed the demo. No data migration.

## Open Questions

None.
