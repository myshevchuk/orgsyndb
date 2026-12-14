## Why

The owner settled the order-setup questions on 2026-12-13 (mock-ups
D and B). The edit dialog should change only what may still change.
Verwerfen and Fehlgeschlagen become separate actions inside the edit
dialog, protected by a confirmation and set apart from editing as the
alternatives to it. In routine orders, a stage is skipped but never
failed: only runs fail, and the next run eventually succeeds. Since
the first change, a new order without a route has no stages, so an
order must not start until it has one.

## What Changes

- The edit form keeps the priority, the assignee and the note. It
  keeps the planned start while the order is planned and the start
  date, which can be corrected but not cleared, once it is not. It
  shows the start step only while a planned order has a sequence, as
  the new-order form's step list. It shows the substance only while
  the substance may change and the order has no sequence.
- **BREAKING**: the edit form loses the end date and the cancelled and
  failed checkboxes, along with the flask confirmation they needed.
- New action `cancel` (`Verwerfen`). `cancel` and `fail` are offered
  only in the edit dialog, set apart below the fields, as links to a
  confirmation dialog that always asks first and names the flasks
  whose rests will be disposed of. `Fehlgeschlagen` leaves the page
  header.
- `start` needs at least one stage. The page offers no `Beginnen` on
  an order without stages.
- In routine orders, those with a sequence whose substance has an
  article, a stage offers no `fail`. Runs can still fail.

## Capabilities

### New Capabilities

### Modified Capabilities

- `task-tracker`: "Order record" (start step only while planned),
  "Orders in the admin" (dates and flags stay editable there), "Order actions" (`cancel`,
  confirmations always, `start` needs a stage), "Order forms" (the
  minimal edit form with the two actions set apart) and "Actions on
  tasks" (no failed stage in a routine order).

## Impact

- `tasks/forms.py`: the edit form; `tasks/views.py`: the cancel
  action and its confirmation, start refused without stages, stage
  fail refused in routine orders; `tasks/task_kinds.py` or wherever
  the stage actions are listed.
- Templates for the edit dialog, the confirmations and the page
  header; `lab.js` if the start-step list needs it in the edit form.
- Demo data: orders without a sequence that start get at least one
  free stage at creation; seeding keeps closing orders through model
  saves.
- Locales, README.
- Affected tests: order forms, actions, dialog, flask end guard,
  setup and start.
