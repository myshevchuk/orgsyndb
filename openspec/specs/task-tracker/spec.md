# task-tracker Specification

## Purpose
Track the syntheses of end products in the lab application: tasks with product, priority, assignee, dates, synthesis stages and progress, subtasks and checklists, product batches, their numbers, derived state and follow-up, the list with its filters, the task page with its actions, the forms and the admin.
## Requirements
### Requirement: Checklists
Each step and each task SHALL hold a checklist: items in order, each with a text, its `position` and, when ticked, the date and the account that ticked it. A new `Analytik` gets the items `1H-NMR`, `13C-NMR`, `LC-MS / HPLC` and `Reinheit bestätigt` (`Purity confirmed`) unless its form unticks them. Ticking an item leaves its parent's state as it is. Adding, changing, removing, ticking and unticking items are recorded in the parent's history.

#### Scenario: A half-ticked checklist
- **WHEN** a signed-in user creates an `Analytik` with its default items and ticks `1H-NMR` and `13C-NMR`
- **THEN** the task shows `[2/4]` and stays `Offen`, and its history names both ticks

### Requirement: Order record
An order SHALL hold:

- `number`, assigned when the order is created;
- `substance`, the substance it makes, a required substance of the registry (lab-registry "Substances"), shown as its name linking to its page (web-app "Substance links");
- `priority`, optional: `high` (`hoch`, `high`), `medium` (`mittel`, `medium`) or `low` (`niedrig`, `low`), an entered priority that takes precedence over the forecast, or none, the order then following the forecast (production-planning "Computed priority on orders"); none unless one is chosen when the order is created;
- `assignee`, an optional account;
- `planned_start`, an optional date the order is planned to start on, which may lie in the past or the future and changes neither the state nor any planning figure;
- `started` and `ended`, optional dates, neither after today; `ended` needs `started` and is not before it;
- `sequence`, an optional synthesis sequence (procedures "Procedure records"), chosen when the order is created and not changed afterwards;
- `start_step`, the step of its sequence the order starts at, from 1, and 1 for an order without a sequence: the steps before it are skipped, their product taken from stock (production-planning "Starting from stock"). Creating an order with a sequence plans its steps, and so does a save that changes `start_step`; then the sequence is usable (procedures "Procedure records"), its target is the order's substance and `start_step` is at most its number of steps; a save that changes the substance of an order with a sequence gives it the sequence's target. Other saves keep a plan whose sequence has since changed, whatever its target or number of steps now;
- its stages (`Stufe`, `Stage`), in order, each with its `position`, from 1; its `status` (Stage and task states), `open` when planned; `entry`, the scope entry it carries out, or none for a free stage (`Freie Stufe`, `Free stage`); `name`, an optional short name of a free stage, at most 60 characters; and `done_on`, the date it was done, or none. A stage is carried out by its runs (Tasks of an order), each written down in its own journal entry. An order with a sequence has one stage per step of the sequence from `start_step` on, in its order, each with that step's entry; the stages of an order without one are put together by hand (Stages put together by hand). A stage one of whose runs names a journal entry, has made a batch (end-product-inventory "Batches") or has taken a withdrawal (end-product-inventory "Vessels") is never removed, and the order's `start_step` is not changed while a run of one of its stages names a journal entry. A save may change `start_step` only while the order is planned, none of its stages is done and none of their runs has made a batch or taken a withdrawal; it is also refused while a stage is not `open`, or a stage or a task under it holds a task that is not `open` or a ticked checklist item. An empty run is an `open` run without title, assignee or note that names no journal entry, made no batch, took no withdrawal and holds no task or checklist item. When `start_step` changes, the order's stages become one per step of the sequence from the new `start_step` on, in its order, each with that step's entry. A save that leaves `start_step` as it was leaves the stages' entries as they were, so an order keeps its stages after the sequence changes or is withdrawn. Every stage a save adds gets one run;
- its tasks and checklists (Tasks of an order, Checklists). When the stages are planned anew, the tasks and checklist items of each stage stay with the stage of the same position, and those of a stage that no longer exists go to the new last stage, except its empty runs, which are removed with it;
- `cancelled`, a flag, off when created;
- `failed`, a flag, off when created: the synthesis failed and makes no product; a failed order has no product batch; an order is never both cancelled and failed;
- `note`, optional text of several lines;
- `created_by` and `created_at`, set when it is created.

Its progress is the number of its steps done divided by the number of its steps, as a whole percentage rounded down, and has no value without steps. An order's batches are the batches its runs made (production-planning "Batches of orders"), and its product batches those of them whose substance is the order's, made by a run that has not failed. An order that is ended and has not failed SHALL have a product batch; a save or action that would end one without one is refused. Since a batch is recorded from a run, an order needs a stage to end without failing. An order's substance does not change once one of its runs made a batch, nor while one of its `Abfüllen` names an item. A flask's rest is what a flask of the order's batches still holds; it is small when it is at most the share of the amount of the flask's `opening` movement, whatever the batch's yield or later corrections, that the lab setting `flask_remainder_percent` gives (web-app "Application settings"), and large otherwise. A save or action that ends an order, marks it failed or cancels it, through the actions, the forms or the admin, is checked against its flasks in the transaction that closes the order: a closure is the save or action whose resulting state (cancelled before failed before ended) is closed while the stored state is not. A save or action that leaves an order ended, through the action, the forms or the admin, marks every step neither done, skipped nor failed as done on the order's end date, so an ended order has no unfinished step and no step done after it ended; an end date before the day a step was done is refused. A closure to `ended` is refused while one of its flasks holds a large rest, and writes off in the same transaction every small rest by a `remainder` movement. A closure to `failed` or `cancelled` while one of its flasks holds any rest needs a confirmation that names the order, the resulting state and each such flask with its amount, and is refused without it; the flasks and amounts are read again under the order's lock in the transaction that closes, and a confirmation that no longer matches them is refused, as if none were given, while one that finds no rest left is not needed. A confirmed closure disposes of every rest by a `disposal` movement whose note names the order and its new state, `Auftrag <number> fehlgeschlagen` (`Order <number> failed`) or `Auftrag <number> verworfen` (`Order <number> cancelled`). The admin offers no confirmation: it refuses, with an error in its form, a closure to `failed` or `cancelled` while a flask holds anything. Refusals, warnings and confirmations name a flask as the vessel, `<batch> #<id>`, with its amount in its unit. Each movement is dated the day it is booked, whatever the order's end date (end-product-inventory "Vessels"); a save that is refused writes off and disposes of nothing. Its state is `cancelled` (`Verworfen`, `Cancelled`) when that flag is on, else `failed` (`Fehlgeschlagen`, `Failed`) when that flag is on, else `ended` (`Abgeschlossen`, `Ended`) with an end date, else `running` (`In Arbeit`, `Running`) with a start date, else `planned` (`Geplant`, `Planned`). An ended order that has neither failed nor been cancelled needs follow-up (`Nacharbeit`, `Follow-up`) while it has an open task other than a run (Tasks of an order); a failed or cancelled one needs none. Orders and their steps keep a change history.

#### Scenario: State and progress
- **WHEN** an order has `started` 2026-11-02, no end, and five steps, two of them done
- **THEN** its state is running and its progress 40

#### Scenario: Follow-up
- **WHEN** an order has an end date, a done `Bericht`, an open `QC-Liste` and an open `Analytik` under its last stage, and the `QC-Liste` is then marked done, then the `Analytik` skipped
- **THEN** its state is ended and it needs follow-up until the `Analytik` is skipped

#### Scenario: Replanning keeps stage work
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, a planned order of `Acetylsalicylic acid` follows `SEQ-0001` from step 1 with an open `Analytik` under its second step, and a signed-in user changes its start step to 2, then ticks an item of the `Analytik`'s checklist and changes the start step back to 1
- **THEN** the first save leaves the order one step holding the `Analytik`; the second is refused with an error and the order keeps its one step

#### Scenario: Cancelled outranks ended
- **WHEN** an order has an end date, an open `Bericht` and `cancelled` on
- **THEN** its state is cancelled and it needs no follow-up

#### Scenario: Steps from a sequence
- **WHEN** the demo data set is written and a signed-in user creates an order with the sequence `SEQ-0002`
- **THEN** the order has two stages, the first carrying the entry of `OSDB-0004` and the second entry 1 of `OSDB-0009`, neither done, each holding one `open` run

#### Scenario: Sequence withdrawn
- **WHEN** an order was saved with `SEQ-0001`, that sequence is then withdrawn, and a signed-in user edits the order's note
- **THEN** the save succeeds and the order keeps its two steps and their entries

#### Scenario: Ending needs a product batch
- **WHEN** a running order of `(E)-Cinnamic acid` has no batch, and a signed-in user posts `end`; then a batch of `(E)-Cinnamic acid` is recorded from the run of its last stage, its flask's whole amount is transferred into a stored vessel and `end` is posted again
- **THEN** the first is refused with an error message and the order stays running, and the second ends it

#### Scenario: A failed synthesis
- **WHEN** a signed-in user posts `fail` to a running order without a product batch whose flasks hold nothing
- **THEN** the order is ended and failed, its state is `failed`, and it needs no follow-up

#### Scenario: Ending through the admin
- **WHEN** with `flask_remainder_percent` at its default the run of the last stage of a running order of `(E)-Cinnamic acid` recorded a batch with a yield of `2` g, `1,95` g of its flask were transferred into a stored vessel, and a staff user sets the end date of yesterday in the admin
- **THEN** the order is ended, its last stage done yesterday, and the flask's newest movement is a `remainder` of `0,05` g dated today

#### Scenario: A corrected flask keeps its opening share
- **WHEN** with `flask_remainder_percent` at its default a flask opened with `1000` mg was corrected to `40` mg and its batch's yield later edited to `500` mg, and a signed-in user posts `end` to its order
- **THEN** the order is ended and the flask's newest movement is a `remainder` of `40` mg

#### Scenario: The admin refuses a rest on failing
- **WHEN** the run of the first stage of a running order recorded a batch of its intermediate whose flask holds `10` mg of a yield of `300` mg, and a staff user marks the order failed in the admin
- **THEN** the admin shows an error naming the flask and `10 mg`, the order stays running and the flask holds `10` mg

#### Scenario: A refused save keeps the flask
- **WHEN** a running order without a product batch has a run whose batch of an intermediate has a flask holding `300` mg, and a signed-in user posts `cancel` without a confirmation
- **THEN** it is refused with an error message naming the flask and `300 mg`, the order stays running and the flask holds `300` mg

#### Scenario: Ending writes off a small rest
- **WHEN** with `flask_remainder_percent` at its default the run of the last stage of a running order of `(E)-Cinnamic acid` recorded a batch with a yield of `2` g, `1,95` g of its flask were transferred into a stored vessel, and a signed-in user posts `end`
- **THEN** the order is ended, the flask holds nothing, its newest movement is a `remainder` of `0,05` g, and the stored vessel keeps `1,95` g

#### Scenario: A large rest blocks ending
- **WHEN** the same flask holds `0,5` g after `1,5` g were transferred, and a signed-in user posts `end`; then disposes of `0,45` g of it with the note `Verlust beim Umfüllen` and posts `end` again
- **THEN** the first is refused with an error message naming the flask's batch and `0,5 g`, the order stays running and the flask holds `0,5` g; the second ends the order and writes off `0,05` g

#### Scenario: An order that starts at the second step
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, and a signed-in user creates an order of `Acetylsalicylic acid` with the sequence `SEQ-0001` and `start_step` 2
- **THEN** the order has one step, carrying out the entry of `OSDB-0002`, and its `start_step` is 2

#### Scenario: A plan outlives a shorter sequence
- **WHEN** an order follows a three-step sequence from its third step, saved while the product of its second step had an open vessel holding something, the sequence's third step is then removed, and a signed-in user edits only the order's note
- **THEN** the save succeeds and the order keeps its `start_step` 3 and its one step

#### Scenario: The database keeps the order's dates and flags consistent
- **WHEN** a test writes, bypassing validation, an order that is both cancelled and failed, one with an end date and no start, and one that ends before it starts
- **THEN** the database refuses each write and the stored order is unchanged

#### Scenario: The admin refuses an order both cancelled and failed
- **WHEN** a staff user saves, in the admin, a running order with both `cancelled` and `failed` checked
- **THEN** the admin shows an error and the stored order is unchanged

### Requirement: Order numbers
An order's number SHALL be `P-` followed by a counter of at least three digits, zero-padded: `P-001`, `P-099`, `P-1000`. A counter row, incremented by one atomic update in the transaction that creates the order and read back in it, gives the next value, so orders created at the same time get different numbers and a number is never given twice, even after its order was deleted. An order's page is `/orders/<number>/`; an unknown number answers 404.

#### Scenario: Numbers after a deletion
- **WHEN** a test creates three orders, deletes `P-003` and creates another
- **THEN** the new order is `P-004`

### Requirement: Order list
`/orders/` SHALL list orders in a table with the columns `Nr.`, `Produkt`, `Priorität`, `Bearbeitung`, `Beginn`, `Ende`, `Fortschritt`, `Charge` and `Status` (`No.`, `Product`, `Priority`, `Assignee`, `Started`, `Ended`, `Progress`, `Batch`, `State`): the number linking to the order's page; the substance; the order's priority, entered, computed or by default, with its mark, as `production-planning` states under Computed priority on orders; the assignee's initials with the display name as title; the dates; the progress as `<done>/<steps>`, the numbers of its steps done and of its steps, and a `progress` element, empty without steps; the numbers of its product batches, joined by `, `; and the state as a badge with its label, followed by `Nacharbeit` (`Follow-up`) when the order needs it. Rows are ordered by that priority, high first, then by the order's slack, smallest first and orders without one last, then by state, running before planned before ended before failed before cancelled, then by start date, earliest first and orders without one last, then by number. Above the table a line counts the orders: `<p> geplant · <r> in Arbeit · <f> Nacharbeit` (`<p> planned · <r> running · <f> follow-up`). There is no paging. A signed-in user sees a link `Neuer Auftrag` (`New order`).

The list filters with GET parameters in a form above it, and each filter keeps its value in the form:

- `state`: `active` (planned, running, and ended needing follow-up; the default), `planned`, `running`, `followup`, `ended`, `failed`, `cancelled` or `all`;
- `person`: an account's initials, or `none` for orders without an assignee;
- `priority`: `high`, `medium` or `low`, compared with the order's priority, entered, computed or by default;
- `q`: text found, regardless of case, in the number, the substance's name or German name, the number of one of its batches, or the note.

An unknown value of a filter is ignored, with the default in its place.

#### Scenario: Default view
- **WHEN** the database holds a planned order of priority low, a running order of priority high, an ended order with a done `Bericht` and `QC-Liste`, an ended order of priority low with an open `Bericht`, and a cancelled order, and a test client requests `/orders/`
- **THEN** the table lists the running order, the planned order and the ended order with the open `Bericht`, in that order, the last marked `Nacharbeit`, and the count reads `1 geplant · 1 in Arbeit · 1 Nacharbeit`

#### Scenario: Filters
- **WHEN** the demo data set is written and a test client requests `/orders/?state=all&person=KL&q=zimt`
- **THEN** the table lists exactly the orders of `KL`, in any state, whose number, substance names, a batch's number or note contains `zimt` in any case, among them an order of `(E)-Cinnamic acid`, and the form shows `all`, `KL` and `zimt`

#### Scenario: Failed orders
- **WHEN** the database holds a running order, an ended order, a failed order and a cancelled order, all of the same priority and without slack, and a test client requests `/orders/?state=failed` and `/orders/?state=all`
- **THEN** the first lists exactly the failed order and the form shows `failed`, offered as `Fehlgeschlagen`; the second lists the running, the ended, the failed and the cancelled order in that order

#### Scenario: Entered over computed
- **WHEN** a planned order without an entered priority matches an article whose slack is 11 days, a planned order with the entered priority low matches the same article, a running order with the entered priority high matches no article, a planned order has the entered priority medium, and a test client requests `/orders/` and `/orders/?priority=high`
- **THEN** both list the first order with `hoch` and `berechnet` and the second, in the first, with `niedrig` and `manuell`; the first lists the first order before the order of medium priority, and the second lists the first and third orders and neither of the others

### Requirement: Order page
`/orders/<number>/` SHALL show the number and the substance's name as heading, the state, follow-up, priority with its mark, assignee, dates, a summary, note, the creating user and time, and the change history. The summary holds the counts `[<finished>/<stages>]` of its steps, `[<finished>/<tasks>]` of all its tasks at both levels and `[<ticked>/<items>]` of all its checklist items, each only when there are some, a step's or task's own counts likewise of what it holds; the next work (Stage and task states) with its state, or `–`; the product batches, each linking to its page; and the planning facts below. Each step shows its state and `Wartet auf Stufe <n>` (`Waiting for stage <n>`) when derived, its tasks with their states, counts and checklists, and its own checklist; the page lists every step with its state and counts and shows one step at a time with all of this, the current step, or, without one, `Nacharbeit` while it holds an open task and the order is neither failed nor cancelled, and else the last step, unless another, or `Nacharbeit`, is chosen, and the step and run that `Nächster Schritt` or a link to a step names when followed, and one run of it at a time, another on request. Chosen in that list like a step, under the heading `Nacharbeit` (`Follow-up`) with the number of its tasks, the page shows the order-level tasks with their tasks and checklists, and for an ended order every other open task, named with the step it stands under. For a signed-in user each step and task offers the state actions that apply; each step offers `Ansatz` (`Run`), a new run (Forms of tasks), and `Aufgabe zur Stufe` (`Task for the stage`), each run `Aufgabe zum Ansatz` (`Task for the run`), each order-level task that may hold tasks `Aufgabe` (`Task`), and the order `Aufgabe` at the order level, each task `Bearbeiten` and `Löschen`, and each step `Checkliste` (`Checklist`), none of them on a failed or cancelled order (Actions on tasks, Forms of tasks). An order with a sequence shows the sequence's ID, followed by `ab Stufe <k>` (`from step <k>`) when its `start_step` is above 1. An order with steps lists them in order: a step with an entry as its procedure's ID, followed for a general procedure by `Eintrag <n>` (`Entry <n>`), the entry's position; a step without one as `Stufe <n>` (`Stage <n>`), its position, followed by ` · <name>` when it has a name; and a done step marked `erledigt am <date>` (`done on <date>`). Each sequence's and procedure's ID links to the sequence's or procedure's page (procedures "Sequence pages and forms", "Procedure pages"). A withdrawn sequence or procedure shows with the mark `zurückgezogen` (`withdrawn`), and so does a step whose entry is withdrawn, shown by its procedure's ID and the entry's signature in place of `Eintrag <n>`, since its position may since belong to another entry. `Eintrag <n>` appears only for an entry of a general procedure. The change history lists the order's changes and its steps', newest first; a step's change is headed `Stufe <n>` (`Stage <n>`) and a removed step's `Stufe <n> entfernt` (`Stage <n> removed`). For the article the order matches (production-planning "Matching orders and articles"), when there is one, it shows the article number linking, for an article with a forecast, to the planning list with the article selected, `/planning/?selected=<article number>`, the article number percent-encoded, with `all=1` before `selected` when the planning list without it does not list the article, and for an article without one to the article's page (end-product-inventory "Article page"), and, for an article without a forecast, `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`), else the article's slack, its calculation `Reichweite <r> − Puffer <b> − Synthese <L> Tage` (`Runway <r> − buffer <b> − synthesis <L> days`), with the article's runway, marked `grob` when rough, `buffer_days` and synthesis time in whole days, and its latest start as `Start bis <date>` (`Start by <date>`) when it has one, and, for a planned or running order, the order's own slack as `Auftrag <slack>` (`Order <slack>`), marked `verspätet` (`late`) when below zero. Each run shows, when it names a journal entry, that entry linking to the notebook's page, and offers a signed-in user, whatever the order's state, a form posting `journal_entry` to `/orders/<number>/tasks/<id>/journal/`, holding the run's entry: a value `<code>/<number>` whose code is a notebook's makes the run name that entry, an empty value makes it name none, and either leads back to the order's page with a message, the change recorded in the run's history; a value that is neither, an entry another run names, also when the two are posted at once, and an empty value for a run that is `in_progress`, `done` or `failed` (Stage and task states) lead back with an error message and change nothing. A code that is no notebook's is named in the error `Laborjournal <code> existiert nicht.` (`Lab notebook <code> does not exist.`). Posted from htmx, the form answers with the refreshed order outline in place of the page, the run still chosen, and an error shown at the run's journal field, the field keeping the posted value. Each run also lists the batches it made, each linking to its page, with its journal entry, its flask's amount while the flask holds one, and its stored vessels' amount, and the withdrawals booked into it, each linking to its vessel, and offers a signed-in user, while the order is planned or running, to record a batch, opening `/inventory/batches/new/?run=<id>`, to book a withdrawal, `Entnahme buchen` (`Book withdrawal`), opening `/inventory/vessels/withdraw/?run=<id>` (end-product-inventory "Withdrawals into a run"), and, for each flask of its batches that holds anything, `Umfüllen` (`Transfer`) and `Entsorgen` (`Dispose`), opening that flask's transfer and disposal forms (end-product-inventory "Inventory forms"). A signed-in user sees a link `Bearbeiten` (`Edit`) and the actions that apply.

While the order is planned or running, each run shows its four steps, in this order, each marked done or not: `Laborjournal` (`Lab notebook`), done when the run names a journal entry; `Entnahmen` (`Withdrawals`), done when a withdrawal that is not reversed was booked into it; `Aufgaben` (`Tasks`), done when it holds a task and every task under it is finished, and shown as `Keine Aufgaben` (`No tasks`), neither done nor not done, while it holds none; and `Charge erfassen` (`Record batch`), done when it made a batch. A run that is neither done, failed nor skipped names its next step as `Als Nächstes` (`Up next`): `Laborjournal` while it names no entry, else `Charge erfassen` while it made no batch, else `Aufgaben` while a task under it is not finished, else none.

The current stage of a running order shows what marking it done needs (Actions on tasks), each condition marked met or not: `Laborjournal`, met when one of its runs that is neither failed nor skipped names a journal entry; `Mind. 1 Charge` (`At least 1 batch`), met when one of its runs that is neither failed nor skipped made a batch; and `Ansatz erledigt` (`Run done`), met when one of its runs that made a batch is done. All three are met exactly when the stage may be marked done. An ended, failed or cancelled order shows neither the steps of its runs nor these conditions.

#### Scenario: Order with a sequence
- **WHEN** the demo data set is written and a test client requests the page of an order with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** it lists `OSDB-0004`, marked `erledigt am 03.11.2026`, and `OSDB-0009` with `Eintrag 1`, `OSDB-0004` linking to `/procedures/OSDB-0004/` and `OSDB-0009` to `/procedures/OSDB-0009/`, `SEQ-0002` linking to `/sequences/SEQ-0002/`, and shows no edit link when not signed in

#### Scenario: Forecast of the product
- **WHEN** on 2026-11-04 with the default parameters a test client requests the page of a planned order that matches an article of one 1 mg item with 10 containers, `m` 9, `v` 9 and no bulk
- **THEN** it shows the article number linking to `/planning/?selected=<its article number>`, the slack 11 days with `Reichweite 60 − Puffer 28 − Synthese 21 Tage`, `Start bis 15.11.2026` and `Auftrag 11 Tage`

#### Scenario: A run's journal entry
- **WHEN** the demo data set is written and user `klehmann` posts `journal_entry` `CE-3/5` for an `open` run of the second stage of the running order of `SEQ-0002` that names no entry
- **THEN** the order's page shows `CE-3/5` with that run, linking to `/journal/CE-3/`, the entry `CE-3/5` exists, and the run's history records the change

#### Scenario: A run names an unknown notebook
- **WHEN** the same user posts `journal_entry` `ZZ-1/1` for that run, and then `CE-3`
- **THEN** each leads back to the order's page with an error message, the first `Laborjournal ZZ-1 existiert nicht.`, and the run names no entry

#### Scenario: A journal entry from htmx
- **WHEN** a signed-in user posts `journal_entry` `ZZ-1/1` with `HX-Request: true` for the second run of a stage, then `CE-3/7`
- **THEN** the first answers with the order's outline showing the second run with `Laborjournal ZZ-1 existiert nicht.` at its journal field holding `ZZ-1/1`, and the second with the outline showing that run naming `CE-3/7`; neither answer redirects

#### Scenario: A journal entry on an ended order
- **WHEN** a signed-in user posts `journal_entry` `CE-3/8` for a `done` run of an ended order that names `CE-3/2`
- **THEN** the run names `CE-3/8` and its history records the change

#### Scenario: Flask actions on a run
- **WHEN** a run of a running order made a batch whose flask holds `300` mg, another run's flask holds nothing, and a signed-in user requests the order's page
- **THEN** the first run offers `Umfüllen` leading to `/inventory/vessels/<id>/transfer/` and `Entsorgen` leading to `/inventory/vessels/<id>/dispose/` for that flask, each opening in a dialog, and the second offers neither

#### Scenario: One run per entry
- **WHEN** a run names `CE-3/5`, and a signed-in user posts `journal_entry` `CE-3/5` for another run, then an empty value for a `done` run
- **THEN** each leads back to the order's page with an error message, and both runs keep their entries

#### Scenario: The steps of a run
- **WHEN** a running order's current stage has a run that names `AE-1/9`, took a withdrawal and made no batch, and holds an `Analytik` that is `open`, and a test client requests the order's page
- **THEN** the run shows `Laborjournal` and `Entnahmen` done, `Aufgaben` and `Charge erfassen` not done, and `Charge erfassen` as `Als Nächstes`
- **AND** once the run made a batch, `Als Nächstes` is `Aufgaben`; once the `Analytik` is done, it names nothing as `Als Nächstes`; once the run is done, it still shows its four steps done and names nothing

#### Scenario: A run without a journal entry
- **WHEN** a planned order's first stage has a run that names no journal entry and holds no task, and a test client requests the order's page
- **THEN** the run shows `Aufgaben` as `Keine Aufgaben`, marked neither done nor not done, the other three steps not done, and `Laborjournal` as `Als Nächstes`

#### Scenario: No steps on an ended order
- **WHEN** a test client requests the page of an ended order whose stages' runs are done
- **THEN** no run shows its steps and no stage shows the conditions of closing it

#### Scenario: What closing a stage needs
- **WHEN** a running order's current stage has a failed run that names `AE-1/9` and made a batch, and a `done` run that names `AE-1/10` and made no batch, and a test client requests the order's page
- **THEN** the stage shows `Laborjournal` met and `Mind. 1 Charge` and `Ansatz erledigt` not met, and offers no `Stufe abschließen` to a signed-in user
- **AND** once a third run names `AE-1/11`, made a batch and is done, all three are met and a signed-in user is offered `Stufe abschließen`

#### Scenario: Booking a withdrawal from a run
- **WHEN** a signed-in user requests the page of a running order
- **THEN** the stage's run offers `Entnahme buchen` leading to `/inventory/vessels/withdraw/?run=<run id>`, opening in a dialog

#### Scenario: The article link selects the article
- **WHEN** an order matches an article with a forecast that the planning list lists only with `all=1`, another order matches an article without a forecast, and a test client requests both orders' pages and follows each article link
- **THEN** the first link leads to `/planning/?all=1&selected=<its article number>`, whose answer selects that article, and the second to the article's page

### Requirement: Order actions
For a signed-in user, the order SHALL offer these actions, each a POST to `/orders/<number>/<action>/` that changes the order, records the change in its history and returns to the page with a message, `start` and `end` posted from htmx answering instead with the refreshed order page content in place, without loading the page anew; the page offers `start` as a button, `end` as the form `/orders/<number>/end/`, and `cancel` and `fail` in the order's own actions beside `Bearbeiten`, apart from the edit form (Order forms):

- `start`, `Beginnen` (`Start`), on a planned order with at least one stage: sets `started` to today; on a planned order without stages it is refused with the error message `Ein Auftrag ohne Stufen kann nicht beginnen.` (`An order without stages cannot start.`), and the page offers it as no button;
- `end`, `Abschließen` (`End`), on a running order with a product batch (Order record): sets `ended` to the posted `ended`, today when none is posted, marks every step neither done, skipped nor failed as done on that day (Order record), and writes off the small rests of its flasks, booked today, the message naming each amount written off; refused, with an error message naming each flask that holds a large rest and its amount, while one does (Order record);
- `cancel`, `Verwerfen` (`Cancel`), on a planned or running order: sets `cancelled`, and, once confirmed, disposes of what its flasks hold (Order record), the message naming each amount disposed of, the ledger note `Auftrag <number> verworfen`;
- `fail`, `Fehlgeschlagen` (`Failed`), on a running order without a product batch: sets `failed` and sets `ended` to today, leaving its steps as they are, and, once confirmed, disposes of what its flasks hold (Order record), the message naming each amount disposed of, the ledger note `Auftrag <number> fehlgeschlagen`.

The page offers `end` as a link to `/orders/<number>/end/`, a form that opens in a dialog over the page (web-app "Form dialogs"), headed `Auftrag <number> abschließen` (`End order <number>`), holding `Ende` (`Ended`), today by default, and confirming with `Abschließen`; an end date after today, before the order's `started` or before the day one of its steps was done shows the form again with the error at the field and changes nothing, and so does a refusal of `end`, shown in the form. A posted `ended` that is not a date is refused likewise by the bare POST.

A POST of `cancel` or `fail` while a flask of the order holds anything is refused with an error message naming each such flask with its amount, and changes nothing. Each of the two is offered only as a link to its confirmation, `/orders/<number>/cancel/confirm/` and `/orders/<number>/fail/confirm/`, a form that opens in a dialog over the page (web-app "Form dialogs"), always, whether or not a flask holds anything: it asks `Auftrag <number> verwerfen?` (`Cancel order <number>?`) or `Auftrag <number> als fehlgeschlagen markieren?` (`Mark order <number> failed?`), names each flask that holds anything with its amount, carries the hidden confirmation `confirm_flasks` of the order, the outcome `cancelled` or `failed` and those flasks and amounts, and confirms with the button `Verwerfen` or `Als fehlgeschlagen markieren` (`Mark failed`), or, while a flask holds anything, `Entsorgen und verwerfen` (`Dispose and cancel`) or `Entsorgen und als fehlgeschlagen markieren` (`Dispose and mark failed`). Posted with a confirmation that matches the flasks as they are, it applies the action as its POST does, disposing of those rests, and answers as a saved dialog form; with a missing or stale confirmation it shows the form again with the flasks as they are and a fresh confirmation; on an order to which the action does not apply it shows the form with the action's refusal and no button.

An action that does not apply to the order's current state changes nothing and returns to the page with an error message.

#### Scenario: Steps through actions
- **WHEN** a signed-in user starts a planned order with two stages without entries on 2026-11-04, records a batch of the order's substance from the run of its first stage into a storage place, names a journal entry for that run and marks it done, posts `done` for the first stage on 2026-11-05, records a batch of the order's substance from the run of its second stage into a storage place, then posts `end` on 2026-11-06
- **THEN** the order has `started` 2026-11-04 and `ended` 2026-11-06, its first stage was done on 2026-11-05 and its second on 2026-11-06, and its history lists the start, the end and the two stages' changes

#### Scenario: A stage waits for a run
- **WHEN** a signed-in user posts `done` for the current stage of a running order whose only run is `open`, then again once the run is `done` without a batch
- **THEN** both are refused with an error message and the stage stays open

#### Scenario: Ending on an earlier day
- **WHEN** a running order started on 2026-11-02 has a product batch, its first stage was done on 2026-11-05, its last stage is open, its flask holds a small rest, and on 2026-11-10 a signed-in user posts the end form with `Ende` 2026-11-01, then 2026-11-11, then 2026-11-04, then 2026-11-06
- **THEN** the first three show the form again with an error at `Ende` and the order stays running; the fourth ends the order with `ended` 2026-11-06, its last stage done on 2026-11-06, and the rest written off by a `remainder` dated 2026-11-10

#### Scenario: Actions without reloading
- **WHEN** a signed-in user posts `start` for a planned order with a stage with `HX-Request: true`
- **THEN** the answer is the order page's refreshed content showing the order running, not a redirect

#### Scenario: Action out of state
- **WHEN** a signed-in user posts `end` to a planned order, and posts to `/orders/<number>/step/`
- **THEN** the first leaves the order unchanged and the page shows an error message, and the second answers 404

#### Scenario: Starting needs a stage
- **WHEN** a signed-in user requests the page of a planned order without stages and posts `start`, appends a free stage and posts `start` again
- **THEN** the page offers no `Beginnen`, the first post is refused with the error message and the order stays planned, and the second starts it

#### Scenario: Cancelling after a confirmation
- **WHEN** a signed-in user requests `/orders/<number>/cancel/confirm/` of a planned order whose flasks hold nothing and posts the confirmation it shows
- **THEN** the dialog asks `Auftrag <number> verwerfen?` and offers `Verwerfen`, and the post cancels the order and books no `disposal`

#### Scenario: Cancelling disposes after a confirmation
- **WHEN** a running order's intermediate flask holds `300` mg of a yield of `300` mg, and a signed-in user posts `cancel` without a confirmation, then requests `/orders/<number>/cancel/confirm/` and posts the confirmation it shows
- **THEN** the first is refused with an error message naming the flask and `300 mg`, and the order stays running; the dialog names the flask and `300 mg` and offers `Entsorgen und verwerfen`; the confirmed post cancels the order, the flask holds nothing and its newest movement is a `disposal` of `300` mg with the note `Auftrag <number> verworfen`

#### Scenario: Failing disposes after a confirmation
- **WHEN** the first step of a running order without a product batch recorded a batch of its intermediate whose flask holds `300` mg, and a signed-in user posts `fail` without a confirmation, then requests `/orders/<number>/fail/confirm/` and posts the confirmation it shows
- **THEN** the first is refused with an error message naming the flask and `300 mg`, and the order stays running; the dialog names the flask and `300 mg`; the confirmed post marks the order failed, the flask holds nothing and its newest movement is a `disposal` of `300` mg with the note `Auftrag <number> fehlgeschlagen`

#### Scenario: A stale confirmation
- **WHEN** the fail confirmation of an order named its flask with `300` mg, another user then transfers `100` mg of it, and the confirmation is posted
- **THEN** the form shows again naming the flask with `200 mg`, the order stays running and the flask holds `200` mg; once the flask is emptied by a transfer, posting `fail` without a confirmation marks the order failed

#### Scenario: A stale cancel confirmation
- **WHEN** the cancel confirmation of an order named its flask with `300` mg, another user then transfers all of it into a stored vessel, and the confirmation is posted
- **THEN** the form shows again naming no flask and offering `Verwerfen`, and the order stays running

### Requirement: Order forms
`/orders/new/` SHALL create an order and `/orders/<number>/edit/` change one, for a signed-in user. Both forms hold the substance, chosen as the inventory forms choose it (end-product-inventory "Inventory forms"), priority, assignee (every account, shown as initials and display name, or none), start step (`Beginn ab Stufe`, `Start at step`) and note. The new-order form also holds the sequence, a choice of the usable sequences (procedures "Procedure records"), by ID and title, or none, and the planned start (`Geplanter Beginn`, `Planned start`), and no start date. The edit form names the order's sequence without offering to change it and holds the planned start while the order is planned and the start date, which it does not clear, once it is not, and the end date (`Ende`, `Ended`), which it does not clear, while the order is ended and neither failed nor cancelled; the start step only while a planned order has a sequence, offered as the new-order form offers it, except that it starts with the order's own start step chosen and keeps that step choosable whether or not it is still a feasible start, so that a save leaving it as it was plans nothing; and the substance only while it may change (Order record) and the order has no sequence. It holds no steps total, cancelled or failed, and ignores a posted sequence, steps total, `cancelled` or `failed`, and a posted start step, substance or end date it does not hold. Changing the end date changes nothing else. The edit dialog offers neither `Verwerfen` nor `Fehlgeschlagen` (Order actions). The priority field offers `automatisch` (`automatic`), no entered priority (Order record), which the new-order form starts with, and `hoch`, `mittel` and `niedrig`, and carries the help text `Automatisch folgt der Prognose; eine Wahl hat Vorrang.` (`Automatic follows the forecast; a choice takes precedence.`). The new-order form offers default tasks as boxes, `defaults`: `Analytik` under the run of the last stage, `Abfüllen` under the last stage, `Bericht` and `QC-Liste` at the order level, each ticked, but `Abfüllen` and `QC-Liste` only when the substance has an article. The boxes follow the substance the form opens with. In `Ohne Syntheseweg` the boxes of `Analytik` and `Abfüllen` cannot be ticked, the form says `Analytik und Abfüllen gehören zu einer Stufe und können erst angelegt werden, wenn der Auftrag Stufen hat.` (`Analytik and Abfüllen belong to a stage and can only be added once the order has stages.`), and a posted `Analytik` or `Abfüllen` is ignored. Saving creates the ticked ones (Tasks of an order), `Analytik` with its default checklist and `Abfüllen` without an item. The new-order form offers a sub-dialog link `Neue Substanz` (`New substance`) to `/registry/substances/new/`, whose saved substance it selects, and chooses with `route` between `Mit Syntheseweg` (`With a route`, `sequence`), where it takes the sequence and the start step, and `Ohne Syntheseweg` (`Without a route`, `steps`), where it ignores a posted sequence and start step and creates the order without stages; a missing or unknown `route` is an error. A `sequence` in the query counts only when it names a usable sequence whose target is the queried substance, or any usable sequence when no substance is queried; it then fills in its target as the substance when none is queried. The form starts with `sequence` when the query's sequence counts, when the queried substance is the target of a usable sequence, or when the query names no substance, and with `steps` otherwise; given a substance that usable sequences make and no sequence that counts, it chooses the one of them with the lowest ID. In `sequence` mode an empty substance takes the sequence's target. While the substance has an article whose forecast gives a latest start (production-planning "Article forecast"), the new-order form names it under the planned start as `Spätester Start laut Prognose: <date>` (`Latest start by the forecast: <date>`).

In `sequence` mode the new-order form, and the edit form of a planned order with a sequence, offer the start step as a choice among the chosen sequence's steps, in order, each named `Stufe <n> · <procedure ID>` (`Stage <n> · <procedure ID>`) with its procedure's title. Step 1 and every step whose preceding step's product, its intermediate, has an open vessel holding anything, of any kind or source, are its feasible starts (production-planning "Starting from stock"), and only they can be chosen. A step after 1 that is a feasible start names its intermediate after `Zwischenprodukt vorrätig:` (`Intermediate in stock:`): its shown name, linking, in a new browser tab, to the intermediates list filtered to it, `/inventory/intermediates/?q=<name>&selected=<id>` (end-product-inventory "Stock categories"), when that list shows one of its vessels, and to the substance's page otherwise, followed by the amount its open vessels hold, per unit, and the number of their batches, `<n> Charge` or `<n> Chargen` (`<n> batch`, `<n> batches`). A step after 1 that is not names `Benötigt <name> – nicht vorrätig` (`Needs <name> – not in stock`), `<name>` its intermediate's shown name. Whenever the new-order form chooses a sequence and the query gives no start step that is a feasible start of it, it starts at the sequence's start from stock, its last feasible start, whether or not the substance has an article or a forecast; a queried start step that is a feasible start is kept. The browser's script shows the steps of the sequence chosen, starting another sequence chosen at that sequence's start from stock, and marks the steps before the chosen start `aus Bestand` (`from stock`). While a substance is chosen, the browser's script offers only the sequences that make it, and every usable sequence when none is. Under its heading the new-order form names its context: for a substance with an article, the article number and the substance's shown name, or the shown name alone for an article without a number, followed by `Reichweite <n> Tage` (`Runway <n> days`) and `Spätester Start <date>` (`Latest start <date>`) when the article's forecast gives them (production-planning "Article forecast"); for a sequence named without a substance, the sequence's ID and title; and nothing otherwise. When the database contains at least one lab-made substance (a substance having an article, or listed as a product of a non-withdrawn procedure entry of a non-withdrawn procedure, or having a `made` batch), the form marks lab-made substance options and offers a check box `Alle Substanzen anzeigen` (`Show all substances`): unchecked by default (checked by default when an initial or existing order substance is not lab-made), the browser's script narrows the substance picker to lab-made substances (and any currently selected substance), and checking it reveals all registered substances; the server accepts any registered substance regardless of the check box.

A save that creates an order with a sequence or changes its start step needs a start step that is a feasible start of the sequence, read again when saving; otherwise the form shows the error `Stufe <n> ist nicht wählbar: <name> ist nicht vorrätig.` (`Stage <n> cannot be chosen: <name> is not in stock.`) at the start step. Invalid input, among it a sequence missing in `sequence` mode, an unknown substance, a start date after today or after the order's end, an end date after today, before the order's start or before the day one of its steps was done, on a save that plans the steps a sequence whose target is not the order's substance, a start step above the sequence's number of steps or a start step that is not a feasible start, a start step changed on an order with a stage done or a run naming a journal entry, and a withdrawn sequence, shows the form again with the errors beside their fields and saves nothing. A saved form leads to the order's page with the message `Auftrag <number> gespeichert.` (`Order <number> saved.`). The creating user becomes `created_by`. The new-order form fills in a substance's ID given as the GET parameter `substance`, a sequence's ID given as `sequence` and a start step given as `start_step`.

#### Scenario: Correcting the end date
- **WHEN** an order started on 2026-11-02 ended on 2026-11-06, its first stage done on 2026-11-04 and its last on 2026-11-06, and on 2026-11-10 a signed-in user posts its edit form with the end date 2026-11-11, then 2026-11-05, then 2026-11-08, and posts the edit form of a running order with the end date 2026-11-05
- **THEN** the first two show the form again with an error at the end date; the third saves `ended` 2026-11-08, the change recorded in the history, and the stages keep their dates; the running order stays running without an end date

#### Scenario: Creating an order
- **WHEN** user `KL` posts the substance `(E)-Cinnamic acid`, `route` `steps`, priority `high`, assignee `AE` and the planned start of the day after tomorrow to `/orders/new/`
- **THEN** a planned order `P-<n>` without stages exists with `created_by` `KL`, the entered priority high, that planned start and no start date, and the response redirects to its page, which shows the message and `(E)-Zimtsäure`

#### Scenario: Automatic priority
- **WHEN** a signed-in user posts the new-order form with the substance `(E)-Cinnamic acid`, `route` `steps` and the priority `automatisch`
- **THEN** the order has no entered priority

#### Scenario: Start after end
- **WHEN** a signed-in user posts the edit form of an order ended 2026-11-04 with the start date 2026-11-05
- **THEN** the form shows again with an error at the start date, and nothing is saved

#### Scenario: Substance from the query
- **WHEN** a signed-in user requests `/orders/new/?substance=<id>`, `<id>` the ID of `(E)-Cinnamic acid`
- **THEN** the form's substance field holds `(E)-Cinnamic acid`

#### Scenario: Steps by hand
- **WHEN** a signed-in user creates an order with `route` `steps`, appends three free stages on its page, starts it, posts `skip` for its first stage on 2026-11-05, and, once the run of its second stage is done and made a batch, `done` for its second stage on 2026-11-06
- **THEN** the order has three stages without entries, each holding one run, the first skipped and the second done on 2026-11-06

#### Scenario: The route stays
- **WHEN** an order follows `SEQ-0002`, and a signed-in user posts its edit form with the sequence `SEQ-0001` and the note `Neu`
- **THEN** the order keeps `SEQ-0002` and its steps and has the note `Neu`

#### Scenario: A withdrawn entry
- **WHEN** an order follows `SEQ-0002`, entry 1 of `OSDB-0009` is withdrawn and a new entry with other substances is added, and a test client requests the order's page
- **THEN** the second step shows `OSDB-0009` with the old entry's signature and the mark `zurückgezogen`, and no `Eintrag 1`

#### Scenario: Filled in from the planning list
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, and a signed-in user requests `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=2`, `<id>` the ID of `Acetylsalicylic acid`
- **THEN** the form holds the substance `Acetylsalicylic acid`, `route` `sequence`, the sequence `SEQ-0001` and the start step 2

#### Scenario: A sequence of another target
- **WHEN** a signed-in user posts the new-order form with the substance `(E)-Cinnamic acid`, `route` `sequence` and the sequence `SEQ-0001`
- **THEN** the form shows an error at the sequence and no order is created

#### Scenario: A start step beyond the sequence
- **WHEN** a signed-in user posts the new-order form with the substance `Acetylsalicylic acid`, `route` `sequence`, the sequence `SEQ-0001` and the start step 3
- **THEN** the form shows an error at the start step and no order is created

#### Scenario: A start step without its intermediate
- **WHEN** no vessel of the product of `SEQ-0001`'s first step holds anything, and a signed-in user requests `/orders/new/?sequence=SEQ-0001&start_step=2` and posts the new-order form with `route` `sequence`, the sequence `SEQ-0001` and the start step 2
- **THEN** the form holds the start step 1, names step 2 with `Benötigt <name> – nicht vorrätig`, `<name>` that product's German name, and offers it as no choice; the post shows the error `Stufe 2 ist nicht wählbar: <name> ist nicht vorrätig.` at the start step and creates no order

#### Scenario: Stock used up after planning
- **WHEN** a planned order follows `SEQ-0001` from step 1, no vessel of the product of `SEQ-0001`'s first step holds anything, and a signed-in user posts its edit form with only the note changed, then with the start step 2
- **THEN** the first saves the note; the second shows the error at the start step and the order keeps its start step 1 and its steps

#### Scenario: The stored start step stays
- **WHEN** a planned order follows `SEQ-0001` from step 2, no vessel of the product of `SEQ-0001`'s first step holds anything any more, and a signed-in user requests its edit form and posts it with only the note changed
- **THEN** the form offers step 2 chosen, the save keeps the start step 2 and the order's steps, and saves the note

#### Scenario: The start step only while planned
- **WHEN** a running order follows `SEQ-0001` from step 1, the product of its first step has an open vessel holding something, and a signed-in user posts its edit form with the start step 2 and the start date of yesterday
- **THEN** the order keeps its start step 1 and its steps, and its start date becomes yesterday, the change recorded in its history

#### Scenario: Substance chosen in the order form
- **WHEN** the demo data set is written and a signed-in user requests the new-order form
- **THEN** its substance choice offers `(E)-Cinnamic acid` as `(E)-Zimtsäure · CH-0012 · ID <id>`, `<id>` its ID, and a post naming `no-such-substance` shows an error at the substance

#### Scenario: Lab-made substance filter and show-all toggle
- **WHEN** the database holds a lab-made substance `(E)-Cinnamic acid` (with an article) and a commercial substance `Benzaldehyde` (in `reagents` with no article, made batch, or procedure product), and a signed-in user requests `/orders/new/` and `/orders/new/?substance=<id>`, `<id>` the ID of `Benzaldehyde`
- **THEN** the first form marks `(E)-Cinnamic acid` as lab-made and `Benzaldehyde` not, offers `Alle Substanzen anzeigen` unchecked, and lets the script hide `Benzaldehyde` until checked; the second form offers `Alle Substanzen anzeigen` checked with `Benzaldehyde` selected; and posting `Benzaldehyde` with `route` `steps` creates the order

#### Scenario: Only what a new order needs
- **WHEN** a signed-in user requests `/orders/new/`, the edit form of a planned order following `SEQ-0001` and the edit form of a running order following it
- **THEN** the new-order form has the planned start and no start date, end date, cancelled, failed or steps total, offers `Mit Syntheseweg` and `Ohne Syntheseweg` with `Mit Syntheseweg` chosen and the link `Neue Substanz`; neither edit form has the choice of `route`, a sequence choice, the steps total, the end date, cancelled, failed or the substance; the first has the planned start, the start step as a choice of steps and no start date; the second has the start date, no planned start and no start step; neither links `Verwerfen` or `Fehlgeschlagen`; and no form has steps done, report or QC list

#### Scenario: The other mode is ignored
- **WHEN** a signed-in user posts the new-order form with the substance `Acetylsalicylic acid`, `route` `steps`, the sequence `SEQ-0001` and the start step 2, and again with `route` `sequence` and the sequence `SEQ-0001`
- **THEN** the first order has no sequence and no stages; the second follows `SEQ-0001` from step 1 with the sequence's steps

#### Scenario: The sequence's target as the substance
- **WHEN** a signed-in user posts the new-order form with no substance, `route` `sequence` and the sequence `SEQ-0001`
- **THEN** an order of `Acetylsalicylic acid` following `SEQ-0001` exists

#### Scenario: Mode and sequence from the substance
- **WHEN** a signed-in user requests `/orders/new/?substance=<a>` and `/orders/new/?substance=<c>`, `<a>` the ID of `Acetylsalicylic acid`, which only `SEQ-0001` makes, and `<c>` that of `(E)-Cinnamic acid`, which no usable sequence makes
- **THEN** the first form holds `route` `sequence` and the sequence `SEQ-0001`, the second `route` `steps` and no sequence

#### Scenario: The lowest sequence of two
- **WHEN** two usable sequences make `Acetylsalicylic acid`, and a signed-in user requests `/orders/new/?substance=<a>`, `<a>` its ID
- **THEN** the form holds the one of them with the lower ID

#### Scenario: A queried sequence that does not count
- **WHEN** a signed-in user requests `/orders/new/?substance=<c>&sequence=SEQ-0001`, `<c>` the ID of `(E)-Cinnamic acid`, which no usable sequence makes, and `/orders/new/?sequence=SEQ-9999`, `/orders/new/?sequence=<w>`, `<w>` the ID of a withdrawn sequence
- **THEN** the first form holds `(E)-Cinnamic acid`, `route` `steps` and no sequence, and the others `route` `sequence`, no substance and no sequence

#### Scenario: Start from stock
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel of a made batch holding `6` g, its substance has no article, `Acetylsalicylic acid` has no article, and a signed-in user requests `/orders/new/?sequence=SEQ-0001`, `/orders/new/?substance=<a>` and `/orders/new/?sequence=SEQ-0001&start_step=1`, `<a>` the ID of `Acetylsalicylic acid`
- **THEN** the first two forms hold the substance `Acetylsalicylic acid`, the sequence `SEQ-0001` and the start step 2, and name step 2 with `Zwischenprodukt vorrätig:`, the product's German name linking to `/inventory/intermediates/?q=<name>&selected=<id>`, `<id>` its ID, `6 g` and `1 Charge`, the first naming `SEQ-0001` with its title under its heading; the third holds the start step 1

#### Scenario: The article as context
- **WHEN** the article `CH-0012` of `(E)-Cinnamic acid` has a forecast with a runway and a latest start, and a signed-in user requests `/orders/new/?substance=<id>`, `<id>` the substance's ID
- **THEN** the form names `CH-0012 · (E)-Zimtsäure`, `Reichweite <n> Tage` and `Spätester Start <date>` under its heading, `<n>` and `<date>` the forecast's runway and latest start, and `Spätester Start laut Prognose: <date>` at the planned start

#### Scenario: Default tasks
- **WHEN** a signed-in user posts the new-order form for `(E)-Cinnamic acid`, whose article is `CH-0012`, with `route` `steps` and every default ticked, and requests `/orders/new/?substance=<a>`, `<a>` the ID of `Acetylsalicylic acid`, which has no article, and posts it with `route` `sequence`, the sequence `SEQ-0001`, the start step 1 and the defaults the form offered
- **THEN** the first order has no stages, a `Bericht` and a `QC-Liste` at the order level, and no `Analytik` or `Abfüllen`; the second form offered `Abfüllen` and `QC-Liste` unticked, and its order has an `Analytik` with its default checklist under the run of its last stage and a `Bericht`

### Requirement: Orders in the admin
The admin SHALL list orders and accounts for staff, with search by number, the substance's names, and the numbers of its batches, and the change history of each order. Its priority column and filter show the entered priority (Order record), `–` for none, not the computed one. Deleting an order in the admin does not free its number. An order's `sequence`, `start_step` and steps are read-only there, since only the order forms and the order page plan steps, and its history shows past versions without restoring one (a post answers 403); a substance changed there on an order with a sequence to another than the sequence's target, or on an order one of whose runs made a batch, is refused with an error. The admin may set, correct or clear the dates and flags of an order, under the checks of its closure (Order record).

#### Scenario: Admin list
- **WHEN** a staff user requests `/admin/tasks/order/`
- **THEN** the page lists the orders by number

#### Scenario: The plan read-only in the admin
- **WHEN** a staff user opens the admin's change page of an order with a sequence, and posts it with the substance `(E)-Cinnamic acid`
- **THEN** the sequence and the start step show read-only, the page shows an error, and the order keeps its substance

### Requirement: Live order list
`/orders/` SHALL implement live list updates (web-app "Live lists") as a main list (web-app "Main lists"):

- Its filter form (`#filters`) updates `#item-rows` in place with `outerMorph`, each row carrying the stable `id="order-row-<pk>"`. It updates `#order-counts`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#order-counts:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph`. It uses `hx-get="/orders/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, and scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`). It keeps its `method="get"` and `action="/orders/"` with no fallback submit button.
- Its column header links update `#item-rows` in place with `hx-sync="#main:replace"`, and out of band `#order-counts:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filters:outerMorph`, keeping their `href` fallbacks.
- Its view returns the complete page for plain GET requests, and varies on `HX-Request`. On HTMX GET responses it sets `HX-Push-Url` to `/orders/` with cleaned active query parameters:
  - `state`, omitted when `active` (the default) and included otherwise;
  - normalized `person`, `none` or valid uppercase account initials;
  - valid `priority`;
  - trimmed non-empty `q`;
  - `sort` and `dir=desc` as web-app "Main lists" states;
  - the resolved `selected` order number, omitted when the list is empty.
- `/orders/<number>/detail/` sets `HX-Replace-Url` on HTMX responses to the list URL with the active filters and `selected` naming the order.

#### Scenario: Live filtering and canonical URL on the order list
- **WHEN** a test client requests `/orders/?state=active&person=kl&priority=bogus&q=+Alpha+`, `/orders/?state=all&person=none`, `/orders/?state=running&sort=number`, `/orders/?state=bogus`, and `/orders/?q=no-match` with `HX-Request: true`
- **AND** it requests `/orders/?state=running` once without HTMX headers
- **THEN** all responses return complete page markup (`html`, `#main`, table, filter form) and vary on `HX-Request`
- **AND** `#filters` carries `hx-get="/orders/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`), `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and disjoint `hx-select-oob="#order-counts:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph"`
- **AND** populated `#item-rows` rows carry `id="order-row-<pk>"` and `data-item` with the order's number, the state-filtered response keeps counts across all states in `#order-counts`, and the empty search renders an addressable empty `#item-rows`
- **AND** the five ordinary HTMX responses set `HX-Push-Url` to `/orders/?person=KL&q=Alpha&selected=<resolved>`, `/orders/?state=all&person=none&selected=<resolved>`, `/orders/?state=running&sort=number&selected=<resolved>`, `/orders/?selected=<resolved>`, and `/orders/?q=no-match`, while the plain GET response omits `HX-Push-Url`

### Requirement: Order details
The order list SHALL be a main list (web-app "Main lists") whose details of an order, `/orders/<number>/detail/`, show:

- the number and the substance's name as heading, linking to the order's page;
- its state as a badge, followed by `Nacharbeit` (`Follow-up`) when the order needs it;
- its priority with its mark, as the order list shows it;
- its assignee, its planned start and its dates;
- its progress as `<done>/<steps>`, and its tasks as `<finished>/<tasks>` when it has any (Order page);
- its product batches, each linking to its page;
- `Bericht` and `QC-Liste` as the order list shows them;
- its note;
- each field `–` when it has no value;
- its steps, when it has any, in a table with the columns `Stufe`, `Vorschrift` and `Erledigt` (`Step`, `Procedure`, `Done`): the step's position; its procedure as the order page shows it: the ID linking to the procedure's page, followed for an entry of a general procedure that is not withdrawn by `Eintrag <n>`, and for a withdrawn entry by the entry's signature and the mark `zurückgezogen`; or for a step without an entry its name, or empty without one; and the date the step was done, or empty;
- a link `Auftragsseite öffnen` (`Open order page`) to the order's page.

For a signed-in user the details also link `Bearbeiten` (`Edit`) to the order's edit form. The details endpoint answers only GET, other methods with 405, and its path is never read as an order action.

#### Scenario: Details of an order
- **WHEN** the demo data set is written and a test client requests the order list with `state=all` and `selected` naming an order with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** `#item-detail` is headed by the order's number and product, linking to its page, and lists its steps with `OSDB-0004` done on `03.11.2026` and `OSDB-0009` with `Eintrag 1`, each linking to its procedure's page, and links `Auftragsseite öffnen`, and no `Bearbeiten` for a visitor

#### Scenario: Details are not an action
- **WHEN** a signed-in user requests `/orders/<number>/detail/` with `HX-Request: true`, and posts to it
- **THEN** the first answers 200 with the order's `#item-detail`, and the second answers 405 and leaves the order unchanged

### Requirement: Planning an order from a record
The article page, the item page and the substance page SHALL offer a signed-in user the link `Synthese planen` (`Plan synthesis`) to `/orders/new/?substance=<id>&fixed=1`, `<id>` the ID of the article's or the record's substance, and the page of a sequence that is usable (procedures "Procedure records") SHALL offer it to `/orders/new/?sequence=<ID>&fixed=1`, `<ID>` the sequence's ID, each opening the new-order form as a dialog (Order forms) with that substance or sequence fixed (web-app "Choices set by the opener"). A visitor who is not signed in sees none of them, and the page of a sequence that is not usable offers none.

#### Scenario: From the article page
- **WHEN** a signed-in user requests the page of the article of `(E)-Cinnamic acid`, the page of one of its items and the substance's page
- **THEN** each offers `Synthese planen` linking to `/orders/new/?substance=<id>&fixed=1`, `<id>` the substance's ID, opening as a dialog

#### Scenario: From a sequence
- **WHEN** a signed-in user requests the page of the usable sequence `SEQ-0001`, that of a withdrawn sequence and that of a sequence that is not withdrawn but not usable, and a visitor requests the page of `SEQ-0001`
- **THEN** the first offers `Synthese planen` linking to `/orders/new/?sequence=SEQ-0001&fixed=1`, and the others offer none

### Requirement: Stage and task states
Each step and each task SHALL have a state: `open` (`Offen`, `Open`), `in_progress` (`In Arbeit`, `In progress`), `waiting` (`Wartet`, `Waiting`), `done` (`Erledigt`, `Done`), `failed` (`Fehlgeschlagen`, `Failed`) or `skipped` (`Übersprungen`, `Skipped`); it is finished when `done`, `failed` or `skipped`, and has a `done_on`, the day it was marked done, exactly while `done`. A run is `in_progress`, `done` or `failed` only while it names a journal entry. An order's current step is its first step that is not finished; steps finish in order, so every step before the current one is finished. A task is open while neither it nor the order-level task it stands under is finished; a task under a run stays open whatever the run's state. While the order is planned or running, a step after the current one shows `Wartet auf Stufe <n>` (`Waiting for stage <n>`), `<n>` the current step's position, and so does every order-level `Bericht` and `QC-Liste` that is not finished while the order has a current step; nothing waits on an order without steps or on one that is ended, failed or cancelled. An order's next work is, while it is planned or running, its current step, else its first open task, those under stages in the stages' order, a run's tasks after the run, before those at the order level; an ended order's next work is its first open task other than a run; a failed or cancelled order has none.

#### Scenario: Waiting for a stage
- **WHEN** a running order has two steps, neither finished, and an order-level `Bericht`, and its first step is then skipped and, once its run is done and made a batch, its second marked done
- **THEN** the second step and the `Bericht` first show `Wartet auf Stufe 1`, then the `Bericht` `Wartet auf Stufe 2`, and finally the `Bericht` shows `Offen` and is the order's next work

#### Scenario: Nothing waits on a cancelled order
- **WHEN** an order with two unfinished steps and an order-level `Bericht` is cancelled
- **THEN** nothing on its page shows `Wartet auf Stufe`, its next work is `–`, and it needs no follow-up

### Requirement: Tasks of an order
An order SHALL hold tasks, each under one of its stages, at the order level, under an order-level task, or under a run; only an order-level task and a run hold tasks. Each has a `kind`, `Ansatz` (`Run`), `Analytik` (`Analytics`), `Abfüllen` (`Filling`), `Bericht` (`Report`), `QC-Liste` (`QC list`) or `Sonstiges` (`Other`); a `title`, required for `Sonstiges`, else, when left empty, the kind's label, and for a run `Ansatz <k>` (`Run <k>`), `<k>` its place among its stage's runs; a state (Stage and task states), `open` when created; an optional assignee; an optional note; and its `position` among its siblings, new ones last; and when it was created. `QC-Liste` stands only at the order level, `Abfüllen` only under a stage, a run only under a stage, and under a run only `Analytik` and `Sonstiges`; an order has at most one order-level `QC-Liste` and one order-level `Bericht`. A run is one attempt at its stage's reaction: it may name a journal entry (lab-journal "Notebooks and entries"), which no other run names, and records the batches it made (end-product-inventory "Batches") and the withdrawals taken into it (end-product-inventory "Vessels"); a stage holds as many runs as were tried, a failed or partial one followed by another, and may hold none, as when its only run was deleted. An `Analytik` may name one of the order's batches, under a run one that run made, and a reference text; a `Bericht` a reference text; an `Abfüllen` an item of the order's substance and a number of containers, and while it names both shows `<filled>/<containers>`, `<filled>` the containers of `filling` movements into that item from batches its stage's runs made, not reversed, booked on or after the day the task was created. Tasks keep a change history, shown with the order's.

#### Scenario: Where tasks stand
- **WHEN** a signed-in user adds an `Analytik` under the second stage of an order, a `Sonstiges` under that `Analytik`, a `Bericht` at the order level, a `Sonstiges` under that `Bericht`, a `QC-Liste` under a stage, an `Abfüllen` at the order level, a second run under the second stage, an `Analytik` under that run, an `Abfüllen` under that run and a run at the order level
- **THEN** the first `Analytik`, the `Bericht`, the `Sonstiges` under the `Bericht`, the second run, shown as `Ansatz 2`, and the `Analytik` under it are saved; the others are refused with an error

#### Scenario: A second run after a partial one
- **WHEN** the only run of a running order's first stage names `AE-1/9`, made a batch too small for the next stage and is marked `failed`, and a signed-in user adds a run under that stage, names `AE-1/10` for it, records a batch from it and marks it done
- **THEN** the stage holds both runs, each with its own entry and batch, and the order's batches are both

#### Scenario: Filling progress
- **WHEN** an `Abfüllen` under the last step names the item `CH-0012` 250 mg with 10 containers, and 4 containers are filled into that item from the step's batch
- **THEN** the task shows `4/10`

### Requirement: Actions on tasks
For a signed-in user, the order's page SHALL offer state actions as POSTs to `/orders/<number>/stages/<id>/<action>/` and `/orders/<number>/tasks/<id>/<action>/`: `start` (`Beginnen`, `Start`) to `in_progress`, `wait` (`Warten`, `Wait`) to `waiting`, `done` (`Erledigt`, `Done`; on a stage `Stufe abschließen`, `Close stage`, and on a run `Ansatz abschließen`, `Close run`), `fail` (`Fehlgeschlagen`, `Failed`), `skip` (`Überspringen`, `Skip`) and `reopen` (`Wieder öffnen`, `Reopen`) to `open`, each where it changes the state; on a stage, all but `reopen` only on the current stage of a running order, `fail` not on a stage of a routine order, one with a sequence whose substance has an article (production-planning "Matching orders and articles"), whose stages are skipped rather than failed while runs fail and are repeated, `done` only once one of its runs is `done` and made a batch, and `reopen` only on the last finished stage of a running order; on a task, while the order is neither failed nor cancelled; and on a run, only while the order is planned or running, `start`, `done` and `fail` only while it names a journal entry. Each checklist item offers a toggle, likewise not on a failed or cancelled order, a POST to `/orders/<number>/checks/<id>/toggle/`. A run of a planned or running order that names no journal entry offers no `start`, `done` or `fail` and shows in their place `Abschließen nach Laborjournal-Eintrag` (`Close after a lab notebook entry`). An open `Abfüllen` that names an item offers, while the order is neither failed nor cancelled, `Abfüllen` (`Fill`), the item's filling form (end-product-inventory "Inventory forms") opening in a dialog over the page with `?count=<n>`, `<n>` its containers less those filled when it names a number of containers and that is above zero, and `?vessel=<id>`, `<id>` the flask of the newest batch of the item's substance its stage's runs made whose flask is open and holds something, when there is one. An action records the change in the history and returns to the page, or, from htmx, answers with the refreshed order outline. An action that does not apply changes nothing and answers with an error message. The stage actions leave runs, batches, withdrawals and journal entries as they are.

#### Scenario: A stage done from the page
- **WHEN** the run of the first stage of a running order is `done` and made a batch, and a signed-in user posts `done` for that stage on 2026-11-05, then `done` for its third stage, then `reopen` for its first
- **THEN** the first stage is done on 2026-11-05, the second post is refused with an error, and the third leaves the first stage open without a date

#### Scenario: No failed stage in a routine order
- **WHEN** a running order of `(E)-Cinnamic acid`, whose article is `CH-0012`, follows a sequence, and a signed-in user requests its page and posts `fail` for its current stage, then `fail` for the run of that stage once it names `AE-1/9`
- **THEN** the page offers `Überspringen` and no `Fehlgeschlagen` for the stage, the first post is refused with an error and the stage stays open, and the second marks the run failed

#### Scenario: A run starts with its entry
- **WHEN** a signed-in user posts `start` for a run that names no journal entry, then names `AE-1/9` for it and posts `start` again
- **THEN** the first is refused with an error message and the run stays `open`; the second makes it `in_progress`

#### Scenario: A run of an ended order stays as it is
- **WHEN** a signed-in user posts `fail` for the `done` run that made the only product batch of an ended order
- **THEN** it is refused with an error message, the run stays `done` and the order keeps its product batch

#### Scenario: A run waits for its entry
- **WHEN** a signed-in user requests the page of a running order whose current stage has an `open` run naming no journal entry, and again once it names `AE-1/9`
- **THEN** the first page shows `Abschließen nach Laborjournal-Eintrag` for the run and no `Ansatz abschließen`; the second offers `Ansatz abschließen` and no such hint

#### Scenario: Filling from the task
- **WHEN** an `Abfüllen` under the last stage of a running order names the item `CH-0012` 250 mg with 10 containers, 4 are filled, the stage's run made the batch `KL0412` whose flask holds `2` g, and a signed-in user requests the order's page
- **THEN** the task offers `Abfüllen` leading to `/inventory/items/<id>/fill/?count=6&vessel=<flask id>`, opening in a dialog, whose form holds the count 6 and the flask
- **AND** once a newer run of that stage made a batch of another substance whose flask holds `1` g, the link still names the flask of `KL0412`

#### Scenario: Ticking from htmx
- **WHEN** a signed-in user posts the toggle of a checklist item with `HX-Request: true`
- **THEN** the answer holds the order's outline with the item ticked and the counts updated

#### Scenario: Labels of done
- **WHEN** a running order's current stage has a run that names `AE-1/9` and is `in_progress` and holds an `Analytik` that is `open`, and the stage's run made a batch and is then done, and a signed-in user requests the order's page each time
- **THEN** the first page offers `Ansatz abschließen` for the run and `Erledigt` for the `Analytik`, and the second offers `Stufe abschließen` for the stage

### Requirement: Forms of tasks
`/orders/<number>/tasks/new/?parent=<p>`, `<p>` `order`, `stage-<id>` or `task-<id>`, SHALL be a form that opens in a dialog (web-app "Form dialogs") headed `Neue Aufgabe` (`New task`), naming its parent under its heading, the parent fixed, and offering the kinds allowed there, under a stage all but `Ansatz`; with `?kind=run` under a stage it is headed `Neuer Ansatz` (`New run`) and creates a run, the kind fixed and offered as no choice; it holds kind, title, assignee, note, the kind's own fields and the checklist items, and saves with `Speichern` (`Save`) or `Speichern und weitere` (`Save and add another`), the latter opening the form again for the same parent. `/orders/<number>/tasks/<id>/edit/` edits a task the same way, its parent and kind fixed, and `/orders/<number>/tasks/<id>/delete/` deletes it with its tasks and checklist after a confirmation, refused for a run that names a journal entry, made a batch or took a withdrawal. `/orders/<number>/stages/<id>/checklist/` edits a step's checklist items in a dialog. A parent of another order, a kind not allowed there, or any of these forms on a failed or cancelled order, is refused.

#### Scenario: A filling task
- **WHEN** a signed-in user requests the form for the last step of an order of `(E)-Cinnamic acid` and posts `Abfüllen` with the item `CH-0012` 250 mg and 10 containers
- **THEN** the form offered `Analytik`, `Abfüllen`, `Bericht` and `Sonstiges` and neither `Ansatz` nor `QC-Liste`, and the step holds the `Abfüllen` showing `0/10`

#### Scenario: A new run
- **WHEN** a signed-in user requests `/orders/<number>/tasks/new/?parent=stage-<id>&kind=run` for the first stage of a running order and saves it, and requests the form for that stage's first run
- **THEN** the first form is headed `Neuer Ansatz` and offers no kind, the stage then holds `Ansatz 2`, and the second form offers `Analytik` and `Sonstiges` alone

### Requirement: Fixed choices on the new-order form
With `fixed=1` in its query (web-app "Choices set by the opener"), the new-order form SHALL fix the queried substance, and the queried sequence when it counts (Order forms) together with its target as the substance. A form with a fixed substance and no fixed sequence offers among the sequences only the usable sequences that make that substance, and still chooses between `Mit Syntheseweg` and `Ohne Syntheseweg`. A fixed sequence also fixes `route` to `sequence`: the form shows no choice of route, and its start step is chosen among the sequence's steps as the form's own requirement describes. A substance or sequence that does not count is not fixed, and the form fills it in as Order forms says. The form names its context under its heading as Order forms says.

#### Scenario: Planned from a substance's page
- **WHEN** a signed-in user requests `/orders/new/?substance=<id>&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`, the target of `SEQ-0001`
- **THEN** the form shows no substance choice, offers `SEQ-0001` and no sequence of another target, starts with `Mit Syntheseweg`, and still offers `Ohne Syntheseweg`

#### Scenario: Planned from a sequence
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, and a signed-in user requests `/orders/new/?sequence=SEQ-0001&fixed=1` and saves it with the start step 2
- **THEN** the form shows no substance, sequence or route choice, and the saved order follows `SEQ-0001` from step 2 for `Acetylsalicylic acid`

#### Scenario: Planned from the planning list
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, and a signed-in user requests `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=2&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`
- **THEN** the form fixes the substance and `SEQ-0001`, and holds the start step 2

### Requirement: Stages put together by hand
For a signed-in user, the page of a planned or running order without a sequence SHALL offer `Stufe hinzufügen` (`Add stage`), a form at `/orders/<number>/stages/add/` that opens in a dialog over the page (web-app "Form dialogs") and appends a stage. It chooses between `Aus Vorschrift` (`From procedure`), a procedure that is not withdrawn, offered by its ID and title, and one of its scope entries that is not withdrawn, offered by `Eintrag <n>` (`Entry <n>`), its position, with its substrates and products, and `Freie Stufe` (`Free stage`), with an optional `Bezeichnung` (`Name`) of at most 60 characters. Appending gives the new stage the next position, the chosen entry or none, the name for a free stage, the status `open` and one empty run (Order record), records it in its history, and returns to the order's page, or as a dialog form refreshes the order outline with the new stage chosen. An order without stages shows `Dieser Auftrag hat noch keine Stufen.` (`This order has no stages yet.`) where its stages would be.

A stage is untouched while it is `open` and its history holds no other status, every task under it is an empty run, and neither it nor a task under it holds a checklist item; a stage that was started, skipped, failed or done and then reopened is not untouched. On such an order, every untouched stage after the last stage that is not untouched offers, for a signed-in user, `Nach oben` (`Move up`) unless it is the first stage or the stage before it is not untouched, `Nach unten` (`Move down`) unless it is the last stage, and `Stufe entfernen` (`Remove stage`), as POSTs to `/orders/<number>/stages/<id>/up/`, `/down/` and `/remove/`. Moving swaps the stage's position with its neighbour's; removing deletes the stage with its empty runs and moves each later stage up by one position. Nothing moves before a stage that is not untouched, since stages follow one another, so an untouched stage before one that is not stays where it is; and a removal that would leave a running order without stages is refused. Each change is recorded in the history of the stages it adds, moves or removes. Each free stage of an order that is neither failed nor cancelled offers a signed-in user, whatever the stage's state, renaming it: a POST of `name` to `/orders/<number>/stages/<id>/rename/` that sets its name, an empty value removing it, records the change in its history and returns to the page, or from htmx answers with the refreshed order outline; a name longer than 60 characters is refused and shown at the field, and a stage with an entry, or one of a failed or cancelled order, answers with an error message and changes nothing.

On an order with a sequence, or one that is ended, failed or cancelled, the page offers none of the appending, moving and removing, and a post that does not apply changes nothing and answers with an error message; so does a scope entry or procedure that is withdrawn, or a name longer than 60 characters, the latter shown at the field.

#### Scenario: Putting stages together
- **WHEN** the demo data set is written, a signed-in user creates a planned order of `1-(Biphenyl-4-yl)ethanol` with `route` `steps`, requests its page, appends entry 1 of `OSDB-0009` and then a free stage named `Umkristallisation`, and requests the page again
- **THEN** the first page shows `Dieser Auftrag hat noch keine Stufen.` and `Stufe hinzufügen`; the order then has two `open` stages, the first carrying that entry and the second no entry and the name `Umkristallisation`, each holding one empty run, and the page lists `OSDB-0009` with `Eintrag 1` and `Stufe 2 · Umkristallisation`

#### Scenario: Moving and removing untouched stages
- **WHEN** a running order without a sequence has three free stages, the run of the first names `AE-1/9`, and a signed-in user posts `up` for the third stage, then `up` for it again, then `remove` for the stage now third, then `remove` for the first
- **THEN** the first post makes it the second stage and the old second the third; the second post is refused with an error; the third removes the stage with its run, leaving two stages; the fourth is refused with an error and the order keeps its two stages

#### Scenario: Work on a later stage locks the earlier ones
- **WHEN** a running order without a sequence has three free stages, only the run of the second names `AE-1/9`, and a signed-in user requests its page and posts `remove` for the first stage, then for the third
- **THEN** the page offers `Stufe entfernen` for the third stage only; the first post is refused with an error, and the second removes the third stage

#### Scenario: A reopened stage stays in place
- **WHEN** a running order without a sequence has two free stages, a signed-in user posts `skip` for the first and then `reopen` for it, and posts `remove` for it
- **THEN** it is refused with an error and the order keeps both stages

#### Scenario: Empty runs go with their stage
- **WHEN** a planned order without a sequence has three free stages, a journal entry is named by the run of its second stage, and a signed-in user posts `remove` for its third stage, then for its second
- **THEN** the first removes the third stage with its run; the second is refused with an error and the order keeps its two stages

#### Scenario: A running order keeps a stage
- **WHEN** a running order without a sequence has one untouched stage, and a signed-in user posts `remove` for it
- **THEN** it is refused with an error and the order keeps its stage

#### Scenario: Not on an order with a sequence
- **WHEN** a signed-in user requests the page of a planned order following `SEQ-0001` and posts `/orders/<number>/stages/add/` with a free stage
- **THEN** the page offers no `Stufe hinzufügen` and no `Nach oben`, `Nach unten` or `Stufe entfernen`, and the post is refused with an error and adds no stage

#### Scenario: Renaming a free stage
- **WHEN** a running order without a sequence has a free stage `Umkristallisation` whose run names `AE-1/9` and a stage with entry 1 of `OSDB-0009`, and a signed-in user posts `name` `Umkristallisation aus Ethanol` for the first, a name of 61 characters for it, and `name` `X` for the second
- **THEN** the first is saved and recorded in the stage's history, the second is refused at the field, the third with an error message, and the second stage keeps no name

