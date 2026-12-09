## 1. Tests

- [ ] 1.1 Model: subtasks under a stage, a task-level subtask or the
      task; depth and kind limits; checklists; states and `done_on`;
      derived `Wartet auf Stufe <n>`; counts; follow-up from subtasks
- [ ] 1.2 Forms and dialogs: default subtasks on the new-task form;
      `Neue Teilaufgabe` with its parent fixed and allowed kinds;
      edit and delete; `Speichern und weitere`; a stage's checklist
      dialog; the edit form without steps done; replanning
- [ ] 1.3 Page: summary, outline, current stage open, `Nacharbeit`;
      state and checklist actions with and without htmx; history
- [ ] 1.4 Task list `Bericht` and `QC-Liste` columns and sorting; task
      details; closure to ended from the form and the admin; guards on
      failed and cancelled tasks; substance fixed by an `Abfüllen`;
      demo tasks; removed flags and actions

## 2. Implementation

- [ ] 2.1 Models, constraints, generated migrations; `TaskStep.status`;
      flags removed; admin
- [ ] 2.2 Follow-up, progress counts, filling progress; list and
      details readers
- [ ] 2.3 Forms, views, URLs for subtasks, checklist items and state
      actions
- [ ] 2.4 Task page outline, dialogs, `lab.css`, `lab.js`; German
      translations
- [ ] 2.5 Demo data
- [ ] 2.6 Schema diagram grid and its tests (`tests/test_schema_diagram.py`);
      prefetching for query counts

## 3. Documents and close

- [ ] 3.1 `docs/database-schema.html` regenerated
- [ ] 3.2 README (doc writer)
- [ ] 3.3 Archive; correct the task-tracker Purpose; `openspec/STATE.md`
