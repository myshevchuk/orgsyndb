## MODIFIED Requirements

### Requirement: Task forms
`/lab/tasks/new/` SHALL create a task and `/lab/tasks/<number>/edit/` change one, for a signed-in user. The form holds the substance, chosen as the inventory forms choose it (end-product-inventory "Inventory forms"), priority, assignee (every account, shown as initials and display name, or none), start and end dates, sequence, a choice of the collection's sequences that are not withdrawn, by ID and title, or none, keeping a withdrawn sequence the task already has, start step (`Beginn ab Stufe`, `Start at step`), a whole number, 1 when left empty and ignored without a sequence, steps total, steps done, report, QC list, cancelled and failed (on the edit form only) and note. When the database contains at least one lab-made substance (a substance filed under the `synthesised` inventory group or its descendants, or having an article, or listed as a product of a non-withdrawn procedure entry of a non-withdrawn procedure, or having a `made` batch), the form marks lab-made substance options and offers a check box `Alle Substanzen anzeigen` (`Show all substances`): unchecked by default (checked by default when an initial or existing task substance is not lab-made), the browser's script narrows the substance picker to lab-made substances (and any currently selected substance), and checking it reveals all registered substances; the server accepts any registered substance regardless of the check box. Steps total sets the number of steps of a task without a sequence: steps are added, not done, or the last ones removed, and an empty total removes them all; with a sequence the field is ignored and the form shows the number of the task's steps. Steps done marks the first that many steps done, those done before keeping their dates and the others taking today, and the rest not done. Invalid input, among it an end date on a task that has not failed without a product batch, an unknown substance, an end without a start or before it, steps done above the number of steps, a steps total below the number of steps done, on a save that plans the steps anew a sequence whose target is not the task's substance or a start step above the sequence's number of steps, a substance changed on a task with a sequence to another than the sequence's target, a substance changed on a task one of whose steps made a batch, a sequence set, changed or cleared or a start step changed on a task with a step done or naming a journal entry, a steps total that would remove a step naming a journal entry, having made a batch or having taken a withdrawal, and a withdrawn sequence the task did not have, shows the form again with the errors beside their fields and saves nothing. A saved form leads to the task's page with the message `Aufgabe <number> gespeichert.` (`Task <number> saved.`). The creating user becomes `created_by`. The priority field carries the help text `Gilt, solange keine Prognose die Priorität berechnet.` (`Applies while no forecast computes the priority.`). The new-task form fills in a substance key given as the GET parameter `substance`.

#### Scenario: Creating a task
- **WHEN** user `KL` posts the substance `cinnamic-acid`, priority `high` and assignee `AE` to `/lab/tasks/new/`
- **THEN** a planned task `T-<n>` exists with `created_by` `KL`, and the response redirects to its page, which shows the message and `(E)-Zimtsäure`

#### Scenario: End before start
- **WHEN** a signed-in user posts a task started 2026-11-05 and ended 2026-11-04
- **THEN** the form shows again with an error at the end date, and nothing is saved

#### Scenario: Substance from the query
- **WHEN** a signed-in user requests `/lab/tasks/new/?substance=cinnamic-acid`
- **THEN** the form's substance field holds `cinnamic-acid`

#### Scenario: Steps by hand
- **WHEN** a signed-in user saves on 2026-11-05 a task without a sequence with the steps total 3 and steps done 1, and on 2026-11-06 the same task with steps done 2
- **THEN** the task has three steps without entries, the first done on 2026-11-05 and the second on 2026-11-06

#### Scenario: A sequence with work done
- **WHEN** a task follows `SEQ-0002` with its first step done, and a signed-in user posts it with the sequence `SEQ-0001`
- **THEN** the form shows again with an error at the sequence, and the task keeps its steps

#### Scenario: A withdrawn entry
- **WHEN** a task follows `SEQ-0002` and an import gives entry 1 of `OSDB-0009` other substances, and a test client requests the task's page
- **THEN** the second step shows `OSDB-0009` with the old entry's signature and the mark `nicht in der Sammlung`, and no `Eintrag 1`

#### Scenario: A journal entry holds the steps
- **WHEN** the second step of a task without a sequence names the journal entry `AE-1/9` and a signed-in user saves the task with the steps total 1
- **THEN** the form shows an error at the steps total and the task keeps its two steps

#### Scenario: Filled in from the planning list
- **WHEN** a signed-in user requests `/lab/tasks/new/?substance=acetylsalicylic-acid&sequence=SEQ-0001&start_step=2`
- **THEN** the form holds the substance `acetylsalicylic-acid`, the sequence `SEQ-0001` and the start step 2

#### Scenario: A sequence of another target
- **WHEN** a signed-in user posts the new-task form with the substance `cinnamic-acid` and the sequence `SEQ-0001`
- **THEN** the form shows an error at the sequence and no task is created

#### Scenario: A start step beyond the sequence
- **WHEN** a signed-in user posts the new-task form with the substance `acetylsalicylic-acid`, the sequence `SEQ-0001` and the start step 3
- **THEN** the form shows an error at the start step and no task is created

#### Scenario: Substance chosen in the task form
- **WHEN** the demo data set is written and a signed-in user requests the new-task form
- **THEN** its substance choice offers `cinnamic-acid` as `(E)-Zimtsäure · CH-0012 · cinnamic-acid`, and a post naming `no-such-substance` shows an error at the substance

#### Scenario: Lab-made substance filter and show-all toggle
- **WHEN** the database holds a lab-made substance `cinnamic-acid` (in `synthesised` or with an article) and a commercial substance `benzaldehyde` (in `reagents` with no article, made batch, or procedure product), and a signed-in user requests `/lab/tasks/new/` and `/lab/tasks/new/?substance=benzaldehyde`
- **THEN** the first form marks `cinnamic-acid` as lab-made and `benzaldehyde` not, offers `Alle Substanzen anzeigen` unchecked, and lets the script hide `benzaldehyde` until checked; the second form offers `Alle Substanzen anzeigen` checked with `benzaldehyde` selected; and posting `benzaldehyde` creates the task
