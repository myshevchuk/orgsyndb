## Context

`tasks.models.TaskStep` is a task's step: position, scope entry,
`done_on`, `journal_entry`. Batches (`inventory.Batch.task_step`),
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
   `in_progress`, `waiting`, `done`, `failed`, `skipped`); `done_on` is
   set exactly while `done`, by one helper every writer goes through
   (actions, `Abschließen`, the demo). Batches, withdrawals, journal
   entries and sequence planning keep their foreign keys and rules.
   *Rejected:* one `Subtask` table for stages too (both brainstorms):
   it rewires inventory, journal, collection and planning four days
   before the beta for no behaviour the owner asked for.
2. **Stages finish in order.** `done`, `fail`, `skip`, `start` and
   `wait` act on the current stage only, `reopen` on the last finished
   one, so finished stages are always a prefix and `Wartet auf Stufe
   <n>` needs no stored dependency. `Abschließen` marks the unfinished
   stages done and keeps skips and failures. The edit form loses
   `steps done`: the page's actions replace it. *Rejected:* finishing
   stages in any order, which makes `steps done`, `Stufe erledigt` and
   waiting disagree.
3. **`Subtask`** has `task`, an optional `step` or `parent` subtask
   (at most one; a check constraint), `kind`, `title`, `status` with
   `done_on`, `assignee`, `note`, `position`, `created_at`, and per kind: `batch`
   (`Analytik`), `reference` (`Analytik`, `Bericht`), `item` and
   `count` (`Abfüllen`). Depth and kind placement are checked in
   `clean`: `QC-Liste` only at the task level, `Abfüllen` only under a
   stage, at most one task-level `Bericht` and `QC-Liste`.
4. **`ChecklistItem`** belongs to a step or a subtask: `text`,
   `position`, `done_on`, `done_by`. `Subtask` and `ChecklistItem`
   carry `RecordedHistory()` like every lab record; `tasks/history.py`
   merges their records under their parent's heading. A stage's
   checklist is edited in its own dialog. The views delete subtasks and
   checklist items, an exception to web-app "Permissions".
5. **Open, waiting, next work, follow-up** are derived together
   (spec "Stage and subtask states"): a subtask is open while neither
   it nor its parent subtask is finished; nothing waits on an ended,
   failed or cancelled task; follow-up is an ended, not failed or
   cancelled task with an open subtask anywhere, and the page lists all
   of them under `Nacharbeit`, so an open `Analytik` under a folded
   stage is never hidden.
6. **Replanning** is refused while a stage is not `open`, or a stage or
   its subtasks hold a subtask not `open` or a ticked item, and so is
   removing every stage while one holds any work; otherwise stage work
   keeps its position and that of removed stages moves to the new last
   stage. A closure to `ended` from any path marks the unfinished
   stages done, as `Abschließen` does, so no stage is left stuck on an
   ended task. The substance is fixed while an `Abfüllen` names an
   item.
7. **Defaults at creation.** The new-task form posts `defaults`;
   `Abfüllen` is created without an item or count, so no forecast is
   read. `Analytik`'s default items are `1H-NMR`, `13C-NMR`,
   `LC-MS / HPLC`, `Reinheit bestätigt`.
8. **Filling progress** is derived only while an `Abfüllen` names an
   item and a count: `filling` movements into the item from batches of
   its stage, unreversed, booked from its creation day.
9. **List columns** `Bericht` and `QC-Liste` read the task-level
   subtasks; their sort keys are the cell texts with `–` last.
   `needs_follow_up` reads subtasks, so the task list, the planning
   list (`Plan.tasks`) and the overview prefetch them to keep their
   query counts constant (`tests/test_query_counts.py`).
10. **Page actions** are POSTs answered with a redirect, or under htmx
    by refreshing the outline; folds keep their open state across
    refreshes. The page's placement follows mockup option A; the spec
    fixes content, not positions.
11. **Demo.** Ended demo tasks get a done `Bericht` and `QC-Liste`,
    those needing follow-up an open one; a running task an `Analytik`
    with a half-ticked checklist and an `Abfüllen`.
12. **Purpose.** The task-tracker Purpose still names the flags; it is
    corrected by hand after the archive.

**Non-goals for the beta:** choosing the `Abfüllen` item from the
forecast; prefilling item and count from the item page's launcher;
reconciling filling against inventory beyond the count shown.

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
