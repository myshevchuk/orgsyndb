## MODIFIED Requirements

### Requirement: Task record
A task SHALL hold:

- `number`, assigned when the task is created;
- `substance`, the substance it makes, a required substance of the registry (lab-registry "Substances"), shown as its name linking to its page (web-app "Substance links");
- `priority`: `high` (`hoch`, `high`), `medium` (`mittel`, `medium`) or `low` (`niedrig`, `low`); `medium` when created;
- `assignee`, an optional account;
- `started` and `ended`, optional dates, neither after today; `ended` needs `started` and is not before it;
- `sequence`, an optional synthesis sequence (procedures "Procedure records");
- `start_step`, the step of its sequence the task starts at, from 1, and 1 for a task without a sequence: the steps before it are skipped, their product taken from stock (production-planning "Starting from stock"). A save that sets or changes `sequence` or changes `start_step` plans the steps anew, and then the sequence is not withdrawn, its target is the task's substance and `start_step` is at most its number of steps; a save that changes the substance of a task with a sequence gives it the sequence's target. Other saves keep a plan whose sequence has since changed, whatever its target or number of steps now;
- its steps, in order, each with its `position`, from 1; `entry`, the scope entry it carries out, or none for a step not written down as one; `done_on`, the date it was done, or none; and `journal_entry`, the journal entry it is written down in (lab-journal "Notebooks and entries"), or none. A step that names a journal entry is never removed, and the task's `sequence` is not set, changed or cleared, nor its `start_step` changed, while one of its steps names one. A save may set, change or clear `sequence`, or change `start_step`, only while none of the task's steps is done, has made a batch (end-product-inventory "Batches") or has taken a withdrawal (end-product-inventory "Vessels"). When it sets or changes either, the task's steps become one per step of the sequence from `start_step` on, in its order, each with that step's entry and the latest accepted import; when it clears it, they become plain steps, as many as the form's steps total (Task forms). A save that leaves `sequence` and `start_step` as they were leaves the steps' entries and imports as they were, so a task keeps its steps after the sequence changes in the collection or is withdrawn. Without a sequence the steps carry no entry and no import;
- `report` and `qc_list`, flags, off when created;
- `cancelled`, a flag, off when created;
- `failed`, a flag, off when created: the synthesis failed and makes no product; a failed task has no product batch;
- `note`, optional text of several lines;
- `created_by` and `created_at`, set when it is created.

Its progress is the number of its steps done divided by the number of its steps, as a whole percentage rounded down, and has no value without steps. A task's batches are the batches its steps made (production-planning "Batches of tasks"), and its product batches those of them whose substance is the task's. A task that is ended and has not failed SHALL have a product batch; a save or action that would end one without one is refused. Since a batch is recorded from a step, a task needs a step to end without failing. A task's substance does not change once one of its steps made a batch. A flask's rest is what a flask of the task's batches still holds; it is small when it is at most the share of the amount of the flask's `opening` movement, whatever the batch's yield or later corrections, that the lab setting `flask_remainder_percent` gives (web-app "Application settings"), and large otherwise. A save or action that ends a task, marks it failed or cancels it, through the actions, the forms or the admin, is checked against its flasks in the transaction that closes the task: a closure is the save or action whose resulting state (cancelled before failed before ended) is closed while the stored state is not. A closure to `ended` is refused while one of its flasks holds a large rest, and writes off in the same transaction every small rest by a `remainder` movement. A closure to `failed` or `cancelled` while one of its flasks holds any rest needs a confirmation that names the task, the resulting state and each such flask with its amount, and is refused without it; the flasks and amounts are read again under the task's lock in the transaction that closes, and a confirmation that no longer matches them is refused, as if none were given, while one that finds no rest left is not needed. A confirmed closure disposes of every rest by a `disposal` movement whose note names the task and its new state, `Aufgabe <number> fehlgeschlagen` (`Task <number> failed`) or `Aufgabe <number> verworfen` (`Task <number> cancelled`). The admin offers no confirmation: it refuses, with an error in its form, a closure to `failed` or `cancelled` while a flask holds anything. Refusals, warnings and confirmations name a flask as the vessel, `<batch> #<id>`, with its amount in its unit. Each movement is dated the day it is booked, whatever the task's end date (end-product-inventory "Vessels"); a save that is refused writes off and disposes of nothing. Its state is `cancelled` (`Verworfen`, `Cancelled`) when that flag is on, else `failed` (`Fehlgeschlagen`, `Failed`) when that flag is on, else `ended` (`Abgeschlossen`, `Ended`) with an end date, else `running` (`In Arbeit`, `Running`) with a start date, else `planned` (`Geplant`, `Planned`). An ended task that has not failed needs follow-up (`Nacharbeit`, `Follow-up`) while `report` or `qc_list` is off; a failed one needs none. Tasks and their steps keep a change history.

#### Scenario: State and progress
- **WHEN** a task has `started` 2026-11-02, no end, and five steps, two of them done
- **THEN** its state is running and its progress 40

#### Scenario: Follow-up
- **WHEN** a task has an end date, `report` on and `qc_list` off
- **THEN** its state is ended and it needs follow-up, and setting `qc_list` ends the follow-up

#### Scenario: Cancelled outranks ended
- **WHEN** a task has an end date, both flags off and `cancelled` on
- **THEN** its state is cancelled and it needs no follow-up

#### Scenario: Steps from a sequence
- **WHEN** the demo data set is written and a signed-in user saves a task with the sequence `SEQ-0002` and the steps total 7
- **THEN** the task has two steps, the first carrying the entry of `OSDB-0004` and the second entry 1 of `OSDB-0009`, neither done

#### Scenario: Sequence withdrawn
- **WHEN** a task was saved with `SEQ-0001`, that sequence is then withdrawn, and a signed-in user sets the task's report flag
- **THEN** the save succeeds and the task keeps its two steps and their entries

#### Scenario: Ending needs a product batch
- **WHEN** a running task of `cinnamic-acid` has no batch, and a signed-in user posts `end`; then a batch of `cinnamic-acid` is recorded from its last step, its flask's whole amount is transferred into a stored vessel and `end` is posted again
- **THEN** the first is refused with an error message and the task stays running, and the second ends it

#### Scenario: A failed synthesis
- **WHEN** a signed-in user posts `fail` to a running task without a product batch whose flasks hold nothing
- **THEN** the task is ended and failed, its state is `failed`, and it needs no follow-up

#### Scenario: Ending through the admin
- **WHEN** with `flask_remainder_percent` at its default the last step of a running task of `cinnamic-acid` recorded a batch with a yield of `2` g, `1,95` g of its flask were transferred into a stored vessel, and a staff user sets the end date of yesterday in the admin
- **THEN** the task is ended and the flask's newest movement is a `remainder` of `0,05` g dated today

#### Scenario: A corrected flask keeps its opening share
- **WHEN** with `flask_remainder_percent` at its default a flask opened with `1000` mg was corrected to `40` mg and its batch's yield later edited to `500` mg, and a signed-in user posts `end` to its task
- **THEN** the task is ended and the flask's newest movement is a `remainder` of `40` mg

#### Scenario: The admin refuses a rest on failing
- **WHEN** the first step of a running task recorded a batch of its intermediate whose flask holds `10` mg of a yield of `300` mg, and a staff user marks the task failed in the admin
- **THEN** the admin shows an error naming the flask and `10 mg`, the task stays running and the flask holds `10` mg

#### Scenario: A refused save keeps the flask
- **WHEN** a running task without a product batch has a step whose batch of an intermediate has a flask holding `300` mg, and a signed-in user posts the task's form with an end date
- **THEN** the form shows an error at the end date, the task stays running and the flask holds `300` mg

#### Scenario: Ending writes off a small rest
- **WHEN** with `flask_remainder_percent` at its default the last step of a running task of `cinnamic-acid` recorded a batch with a yield of `2` g, `1,95` g of its flask were transferred into a stored vessel, and a signed-in user posts `end`
- **THEN** the task is ended, the flask holds nothing, its newest movement is a `remainder` of `0,05` g, and the stored vessel keeps `1,95` g

#### Scenario: A large rest blocks ending
- **WHEN** the same flask holds `0,5` g after `1,5` g were transferred, and a signed-in user posts `end`; then disposes of `0,45` g of it with the note `Verlust beim Umfüllen` and posts `end` again
- **THEN** the first is refused with an error message naming the flask's batch and `0,5 g`, the task stays running and the flask holds `0,5` g; the second ends the task and writes off `0,05` g

#### Scenario: A task that starts at the second step
- **WHEN** a signed-in user creates a task of `acetylsalicylic-acid` with the sequence `SEQ-0001` and `start_step` 2
- **THEN** the task has one step, carrying out the entry of `OSDB-0002`, and its `start_step` is 2

#### Scenario: A plan outlives a shorter sequence
- **WHEN** a task follows a three-step sequence from its third step, the sequence's third step is then removed, and a signed-in user edits only the task's note
- **THEN** the save succeeds and the task keeps its `start_step` 3 and its one step

### Requirement: Task page
`/lab/tasks/<number>/` SHALL show the number and the substance's name as heading, then the state, follow-up, priority with its mark, assignee, dates, progress, product batches, each linking to its page, the two flags, note, the creating user and time, and the change history. A task with a sequence shows the sequence's ID, followed by `ab Stufe <k>` (`from step <k>`) when its `start_step` is above 1. A task with steps lists them in order: a step with an entry as its procedure's ID, followed for a general procedure by `Eintrag <n>` (`Entry <n>`), the entry's position; a step without one as `Stufe <n>` (`Step <n>`), its position; and a done step marked `erledigt am <date>` (`done on <date>`). No sequence or procedure is a link. A withdrawn sequence or procedure shows with the mark `nicht in der Sammlung`, and so does a step whose entry is withdrawn, shown by its procedure's ID and the entry's signature in place of `Eintrag <n>`, since its position may since belong to another entry. `Eintrag <n>` appears only for an entry of a general procedure. The change history lists the task's changes and its steps', newest first; a step's change is headed `Stufe <n>` (`Step <n>`) and a removed step's `Stufe <n> entfernt` (`Step <n> removed`). For the article the task matches (production-planning "Matching tasks and articles"), when there is one, it shows the article number linking to `/lab/planning/` and, for an article without a forecast, `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`), else the article's runway, synthesis time, slack and latest start, and, for a planned or running task, the task's own slack, marked `verspätet` (`late`) when below zero. Under each step it shows, when the step names a journal entry, `Laborjournal <entry>` (`Lab notebook <entry>`) linking to the notebook's page, and for a signed-in user, whatever the task's state, a form posting `journal_entry` to `/lab/tasks/steps/<id>/journal/`, with a field `Laborjournal` (`Lab notebook`) holding the step's entry and a button `Speichern` (`Save`): a value `<code>/<number>` whose code is a notebook's makes the step name that entry, an empty value makes it name none, and either leads back to the task's page with the message `Laborjournal von Stufe <n> gespeichert.` (`Lab notebook of step <n> saved.`), the change recorded in the step's history; any other value leads back with the error as a message and changes nothing. Under each step it also lists the batches the step made, each linking to its page, with its journal entry, its flask's amount while the flask holds one, and its stored vessels' amount, and the withdrawals booked into it, each linking to its vessel, and for a signed-in user, while the task is planned or running, the links `Charge erfassen` (`Record batch`) to `/lab/inventory/batches/new/?step=<id>` and `Entnahme buchen` (`Book a withdrawal`), the latter listing the open vessels of the step's substrates, or of every substance for a step without an entry. A signed-in user sees a link `Bearbeiten` (`Edit`) and the actions that apply.

#### Scenario: Task with a sequence
- **WHEN** the demo data set is written and a test client requests the page of a task with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** it lists `OSDB-0004`, marked `erledigt am 03.11.2026`, and `OSDB-0009` with `Eintrag 1`, neither a link, and shows no edit link when not signed in

#### Scenario: Forecast of the product
- **WHEN** on 2026-11-04 with the default parameters a test client requests the page of a planned task that matches an article of one 1 mg item with 10 containers, `m` 9, `v` 9 and no bulk
- **THEN** it shows the article number linking to `/lab/planning/`, the runway 60 days, the synthesis time 21 days, the slack 11 days, the latest start 2026-11-15 and the task's slack 11 days

#### Scenario: A step's journal entry
- **WHEN** the demo data set is written and user `klehmann` posts `journal_entry` `CE-3/5` for the second step of the running task of `SEQ-0002`
- **THEN** the task's page shows `Laborjournal CE-3/5` under that step, linking to `/lab/journal/CE-3/`, the entry `CE-3/5` exists, and the step's history records the change

#### Scenario: A step names an unknown notebook
- **WHEN** the same user posts `journal_entry` `ZZ-1/1` for that step, and then `CE-3`
- **THEN** each leads back to the task's page with an error message, and the step names no entry

### Requirement: Task forms
`/lab/tasks/new/` SHALL create a task and `/lab/tasks/<number>/edit/` change one, for a signed-in user. The form holds the substance, chosen as the inventory forms choose it (end-product-inventory "Inventory forms"), priority, assignee (every account, shown as initials and display name, or none), start and end dates, sequence, a choice of the sequences that are not withdrawn, by ID and title, or none, keeping a withdrawn sequence the task already has, start step (`Beginn ab Stufe`, `Start at step`), a whole number, 1 when left empty and ignored without a sequence, steps total, steps done, report, QC list, cancelled and failed (on the edit form only) and note. When the database contains at least one lab-made substance (a substance filed under the `synthesised` inventory group or its descendants, or having an article, or listed as a product of a non-withdrawn procedure entry of a non-withdrawn procedure, or having a `made` batch), the form marks lab-made substance options and offers a check box `Alle Substanzen anzeigen` (`Show all substances`): unchecked by default (checked by default when an initial or existing task substance is not lab-made), the browser's script narrows the substance picker to lab-made substances (and any currently selected substance), and checking it reveals all registered substances; the server accepts any registered substance regardless of the check box. Steps total sets the number of steps of a task without a sequence: steps are added, not done, or the last ones removed, and an empty total removes them all; with a sequence the field is ignored and the form shows the number of the task's steps. Steps done marks the first that many steps done, those done before keeping their dates and the others taking today, and the rest not done. Invalid input, among it an end date on a task that has not failed without a product batch, an unknown substance, an end without a start or before it, steps done above the number of steps, a steps total below the number of steps done, on a save that plans the steps anew a sequence whose target is not the task's substance or a start step above the sequence's number of steps, a substance changed on a task with a sequence to another than the sequence's target, a substance changed on a task one of whose steps made a batch, a sequence set, changed or cleared or a start step changed on a task with a step done or naming a journal entry, a steps total that would remove a step naming a journal entry, having made a batch or having taken a withdrawal, a withdrawn sequence the task did not have, and a save that closes the task to `ended` while one of its flasks holds a large rest (Task record), shows the form again with the errors beside their fields and saves nothing. A save that closes the task to `failed` or `cancelled` (Task record) while one of its flasks holds anything shows the form again with a warning naming the resulting state and each such flask with its amount, and the hidden confirmation `confirm_flasks` of the task, the resulting state and those flasks and amounts; posting the form again with it saves the task and disposes of those rests. A confirmation that no longer matches shows the warning again, with a fresh confirmation, and saves nothing; none is needed once no flask holds anything. Errors at the fields come first: a form with one shows them and no warning. A saved form leads to the task's page with the message `Aufgabe <number> gespeichert.` (`Task <number> saved.`). The creating user becomes `created_by`. The priority field carries the help text `Gilt, solange keine Prognose die Priorität berechnet.` (`Applies while no forecast computes the priority.`). The new-task form fills in a substance key given as the GET parameter `substance`.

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
- **WHEN** a task follows `SEQ-0002`, entry 1 of `OSDB-0009` is withdrawn and a new entry 1 with other substances takes its position, and a test client requests the task's page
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

#### Scenario: Cancelling disposes after a confirmation
- **WHEN** a running task's intermediate flask holds `300` mg of a yield of `300` mg, and a signed-in user posts the task's edit form with `cancelled`, then posts it again with the confirmation it shows
- **THEN** the first shows the form again with a warning naming the flask and `300 mg`, the task stays running and the flask holds `300` mg; the second cancels the task, and the flask's newest movement is a `disposal` of `300` mg with the note `Aufgabe <number> verworfen`

#### Scenario: An end date blocked by a large rest
- **WHEN** a running task of `cinnamic-acid` has a product batch whose flask holds `0,5` g of a yield of `2` g, and a signed-in user posts the task's edit form with an end date
- **THEN** the form shows an error at the end date, and the task stays running

#### Scenario: Both flags at once
- **WHEN** a running task's intermediate flask holds `300` mg, and a signed-in user posts the task's edit form with `cancelled`, `failed` and an end date, then again with the confirmation it shows
- **THEN** the warning names the resulting state cancelled, and the second post cancels the task and disposes of `300` mg with the note `Aufgabe <number> verworfen`

#### Scenario: A stale confirmation on the form
- **WHEN** the edit form warned that cancelling a task disposes of its flask with `300` mg, another user then transfers all of it into a stored vessel, and the form is posted with that confirmation
- **THEN** the task is cancelled and no `disposal` is booked

### Requirement: Task details
The task list SHALL be a main list (web-app "Main lists") whose details of a task, `/lab/tasks/<number>/detail/`, show:

- the number and the substance's name as heading, linking to the task's page;
- its state as a badge, followed by `Nacharbeit` (`Follow-up`) when the task needs it;
- its priority with its mark, as the task list shows it;
- its assignee and dates;
- its progress as `<done>/<steps>`;
- its product batches, each linking to its page;
- the two flags as `ja` or `nein` (`yes`, `no`);
- its note;
- each field `–` when it has no value;
- its steps, when it has any, in a table with the columns `Stufe`, `Vorschrift` and `Erledigt` (`Step`, `Procedure`, `Done`): the step's position; its procedure's ID linking as the task page links it, followed for a general procedure by `Eintrag <n>`, or empty for a step without an entry; and the date the step was done, or empty;
- a link `Aufgabenseite öffnen` (`Open task page`) to the task's page.

For a signed-in user the details also link `Bearbeiten` (`Edit`) to the task's edit form. The details endpoint answers only GET, other methods with 405, and its path is never read as a task action.

#### Scenario: Details of a task
- **WHEN** the demo data set is written and a test client requests the task list with `state=all` and `selected` naming a task with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** `#item-detail` is headed by the task's number and product, linking to its page, and lists its steps with `OSDB-0004` done on `03.11.2026` and `OSDB-0009` with `Eintrag 1`, neither a link, and links `Aufgabenseite öffnen`, and no `Bearbeiten` for a visitor

#### Scenario: Details are not an action
- **WHEN** a signed-in user requests `/lab/tasks/<number>/detail/` with `HX-Request: true`, and posts to it
- **THEN** the first answers 200 with the task's `#item-detail`, and the second answers 405 and leaves the task unchanged
