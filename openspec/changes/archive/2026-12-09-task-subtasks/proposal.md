## Why

A task today is a list of steps and two flags, `report` and `qc_list`.
The work that follows a step (analytics, filling into containers, a
report) and the small checks within it are tracked nowhere, and the
task page does not show what is next or what waits. The owner decided
on 2026-12-09, after a brainstorm with Neon and Sol and their mockups,
on a bounded framework of tasks, subtasks and checklists drawn from Org
and Taskwarrior, and on the outline task page (mockup option A), for
the beta on 2026-12-13.

## What Changes

- A task holds its synthesis stages (`Synthesestufe`, today's steps)
  and task-level subtasks; a stage or a task-level subtask holds
  subtasks; nothing nests deeper. Subtask kinds are fixed: `Analytik`,
  `Abfüllen`, `Bericht`, `QC-Liste`, `Sonstiges`.
- Every stage and subtask may hold a checklist: ordered items ticked
  with date and person.
- Stages and subtasks have a state: `Offen`, `In Arbeit`, `Wartet`,
  `Erledigt`, `Fehlgeschlagen`, `Übersprungen`; a stage whose previous
  stage is not done, and a task-level `Bericht` or `QC-Liste` while the
  last stage is not, shows `Wartet auf Stufe <n>`.
- Progress counts in Org style: stages done of stages, subtasks done of
  subtasks, checklist items ticked of items, each separately.
- **BREAKING** The task flags `report` and `qc_list` and the actions
  `Bericht erledigt` and `Auf QC-Liste` go; a task's follow-up
  (`Nacharbeit`) is its subtasks still open after it ended.
- **BREAKING** Stages finish in order through the page's actions; the
  edit form's `steps done` goes. Replanning keeps stage work, and is
  refused once some is recorded.
- The new-task form offers default subtasks, ticked: `Analytik` and
  `Abfüllen` under the last stage, `Bericht` and `QC-Liste` at the task
  level; `Abfüllen` and `QC-Liste` ticked only for a substance with an
  article.
- `Abfüllen` may name an item and a number of containers and then
  counts the containers filled into the item from the stage's batches.
- The task page becomes an outline: a summary of progress, next step,
  product batches and planning; the stages in one column, the current
  one open with its actions, finished ones folded; `Nacharbeit` with the
  task-level subtasks.
- `Neue Teilaufgabe` opens in a dialog with its parent fixed and offers
  the kinds allowed there; subtasks are edited and deleted in dialogs;
  states and checklist items change from the page.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `task-tracker`: subtasks, checklists, states, follow-up, actions,
  task page, task details, forms, list columns.
- `lab-demo`: demo tasks with subtasks and checklists in place of the
  flags.
- `web-app`: the views delete subtasks and checklist items.
- `database-diagram`: the two new tables and their links to accounts.

## Impact

- Models: new `tasks.Subtask` and `tasks.ChecklistItem`; `TaskStep`
  gains a state; `Task.report` and `Task.qc_list` go. Generated
  migrations, demo reseeded.
- Code: `tasks` (models, forms, views, templates, admin, history),
  `demo`, `lab.css`, `lab.js`.
  Batches, withdrawals and journal entries keep pointing at
  `TaskStep`.
- Tests: task tests, demo.
- Documents: `README.md`, `docs/database-schema.html`, whose grid in
  `orgsyndb_web/schema_diagram.py` places the two new tables.
