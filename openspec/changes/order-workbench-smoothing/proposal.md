## Why

The order page is where chemists spend their day, and the 2026-12-15
audit found it the slowest place in the lab app. The withdrawal
popover lists every open vessel, more than a hundred on a free stage,
with no search. Three identical `+ Aufgabe` buttons do not say
whether they add a run or a task. The stage composer takes up space
below the stages permanently. Saving a journal entry or starting an
order reloads the whole page, and an error appears at the top, far
from the field. Filling, and transferring or disposing of a flask
rest, mean leaving the order. Cancel and Failed sit inside the edit
dialog. An order ended on an earlier day can only be recorded
through the admin. A free stage cannot be renamed.

The owner reviewed four rounds of mock-ups on 2026-12-18 and settled
the page.

## What Changes

- **Layout** (no spec text, per the owner's rule that specs fix no
  layout):
  - A full-width stage shell: the stage list on the left, with
    numbered steps and `+ Stufe` at its head, and `Nacharbeit` as an
    entry under `Auftrag`; the chosen stage on the right.
  - The `Auftragsdaten` widget is dissolved into the status cards:
    - `Beginn` and `Ende` go in `Fortschritt`.
    - The assignee goes at the foot of `Nächster Schritt`.
    - Priority and `Geplanter Beginn` go in `Planung`.
    - `Angelegt` goes in the `Änderungen` bar.
  - Run actions sit in a toolbar under the run tabs, with
    `Fehlgeschlagen` always in its `⋯`.
  - Creation buttons stand at the ends of their lists. The closing
    strip sits at the stage's foot. Moving and removing a stage go
    into its `⋯`.
- **Runs and tasks:**
  - `Ansatz` (the `+ Ansatz` tab) opens `Neuer Ansatz`, the task form
    with `?kind=run`.
  - The stage's task button becomes `Aufgabe zur Stufe`, and its
    form no longer offers `Ansatz`.
  - A run offers `Aufgabe zum Ansatz`.
- **Run ribbon:** `Aufgaben` shows `Keine Aufgaben`, neither done nor
  not done, when the run holds no task. `Als Nächstes` is unchanged.
- **Run hint:** a run that names no journal entry shows
  `Abschließen nach Laborjournal-Eintrag` where `Ansatz abschließen`
  would be.
- **Journal entry:**
  - Saved from htmx, it refreshes the outline in place.
  - Its error shows at the field and keeps the typed value. An
    unknown code reads `Laborjournal <code> existiert nicht.`
  - It stays editable in every order state, as today.
- **Withdrawals:** a new dialog,
  `/inventory/vessels/withdraw/?run=<id>`, replaces the run's
  popover. It shows a table of the vessels it offers, with a search
  field.
- **Flask rests:** a run's flasks offer `Umfüllen` and `Entsorgen`,
  opening the existing dialogs.
- **Filling:** an open `Abfüllen` task offers `Abfüllen`. It opens the
  item's filling form with the count still to fill and the stage's
  newest flask preset. The filling form gains `?count=<n>`.
- **Stages:**
  - `Stufe hinzufügen` becomes a dialog.
  - A free stage can be renamed in any state, unless the order failed
    or was cancelled.
  - `Entfernen` becomes `Stufe entfernen`.
- **Order actions:**
  - `start` and `end`, posted from htmx, refresh the page content
    without a reload.
  - `Abschließen` opens a dialog with `Ende`, today by default,
    neither after today nor before the start.
  - `Verwerfen` and `Fehlgeschlagen` leave the edit dialog for the
    order's own `⋯` beside `Bearbeiten`.
- **End date rules:** stages done by an ending take the end date.
  The end date is never before a stage's done date, and flask
  write-offs keep their booking day.
- **Edit form:** the edit form of an ended order holds `Ende`, within
  the same bounds.
- **BREAKING:** the `Stage headers` requirement is removed. Stages no
  longer fold.

## Capabilities

### New Capabilities

### Modified Capabilities

- `task-tracker`:
  - "Order record": stages done by an ending take the end date, which
    is never before a stage's done date.
  - "Order page": stage list, `Nacharbeit` entry, new labels, journal
    over htmx, withdrawal link, flask actions, `Keine Aufgaben`.
  - "Order actions": htmx, end dialog with a date, cancel and fail
    beside `Bearbeiten`.
  - "Order forms": end date on ended orders, no closing links.
  - "Actions on tasks": run hint, `Abfüllen` from the task.
  - "Forms of tasks": `kind=run`, no `Ansatz` on the stage form.
  - "Stages put together by hand": dialog, rename, `Stufe entfernen`.
  - "Stage headers": removed.
- `end-product-inventory`:
  - New "Withdrawals into a run".
  - New "Filling preset by its opener".

## Impact

- Code:
  - `src/tasks/views/` (actions, work, stages, outline): end form and
    end date, htmx answers, rename, `kind=run`.
  - `src/tasks/forms.py`: end date in the edit form.
  - Templates of the order page (`page`, `outline`, `run_panel`,
    `run_records`, `task`, `stage_composer`, `edit_form`).
  - `lab.css`, `lab.js`.
- `src/inventory/`: the run withdrawal view, form and template, and
  `count` in `item_fill`.
- Locales (de), README.
- Tests: order page, actions, forms, task forms, stage composer,
  flask and vessel forms, and browser tests of the order page.
