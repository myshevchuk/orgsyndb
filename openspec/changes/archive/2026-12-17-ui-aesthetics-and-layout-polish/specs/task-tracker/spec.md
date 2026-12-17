## MODIFIED Requirements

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
`/orders/<number>/` SHALL show the number and the substance's name as heading, the state, follow-up, priority with its mark, assignee, dates, a summary, note, the creating user and time, and the change history. The summary holds the counts `[<finished>/<stages>]` of its steps, `[<finished>/<tasks>]` of all its tasks at both levels and `[<ticked>/<items>]` of all its checklist items, each only when there are some, a step's or task's own counts likewise of what it holds; the next work (Stage and task states) with its state, or `–`; the product batches, each linking to its page; and the planning facts below. Each step shows its state and `Wartet auf Stufe <n>` (`Waiting for stage <n>`) when derived, its tasks with their states, counts and checklists, and its own checklist; the current step shows all of this, a run beside another on request, and every other step its state and counts, the rest on request. Under the heading `Nacharbeit` (`Follow-up`) the page shows the order-level tasks with their tasks and checklists, and for an ended order every other open task, named with the step it stands under. For a signed-in user each step and task offers the state actions that apply and `Aufgabe` (`Task`) where a task may go, the order `Aufgabe` at the order level, each task `Bearbeiten` and `Löschen`, and each step `Checkliste` (`Checklist`), none of them on a failed or cancelled order (Actions on tasks, Forms of tasks). An order with a sequence shows the sequence's ID, followed by `ab Stufe <k>` (`from step <k>`) when its `start_step` is above 1. An order with steps lists them in order: a step with an entry as its procedure's ID, followed for a general procedure by `Eintrag <n>` (`Entry <n>`), the entry's position; a step without one as `Stufe <n>` (`Stage <n>`), its position, followed by ` · <name>` when it has a name; and a done step marked `erledigt am <date>` (`done on <date>`). Each sequence's and procedure's ID links to the sequence's or procedure's page (procedures "Sequence pages and forms", "Procedure pages"). A withdrawn sequence or procedure shows with the mark `zurückgezogen` (`withdrawn`), and so does a step whose entry is withdrawn, shown by its procedure's ID and the entry's signature in place of `Eintrag <n>`, since its position may since belong to another entry. `Eintrag <n>` appears only for an entry of a general procedure. The change history lists the order's changes and its steps', newest first; a step's change is headed `Stufe <n>` (`Stage <n>`) and a removed step's `Stufe <n> entfernt` (`Stage <n> removed`). For the article the order matches (production-planning "Matching orders and articles"), when there is one, it shows the article number linking to `/planning/` and, for an article without a forecast, `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`), else the article's slack, its calculation `Reichweite <r> − Puffer <b> − Synthese <L> Tage` (`Runway <r> − buffer <b> − synthesis <L> days`), with the article's runway, marked `grob` when rough, `buffer_days` and synthesis time in whole days, and its latest start as `Start bis <date>` (`Start by <date>`) when it has one, and, for a planned or running order, the order's own slack as `Auftrag <slack>` (`Order <slack>`), marked `verspätet` (`late`) when below zero. Each run shows, when it names a journal entry, that entry linking to the notebook's page, and offers a signed-in user, whatever the order's state, a form posting `journal_entry` to `/orders/<number>/tasks/<id>/journal/`, holding the run's entry: a value `<code>/<number>` whose code is a notebook's makes the run name that entry, an empty value makes it name none, and either leads back to the order's page with a message, the change recorded in the run's history; a value that is neither, an entry another run names, also when the two are posted at once, and an empty value for a run that is `in_progress`, `done` or `failed` (Stage and task states) lead back with an error message and change nothing. Each run also lists the batches it made, each linking to its page, with its journal entry, its flask's amount while the flask holds one, and its stored vessels' amount, and the withdrawals booked into it, each linking to its vessel, and offers a signed-in user, while the order is planned or running, to record a batch, opening `/inventory/batches/new/?run=<id>`, and to book a withdrawal, listing the open vessels of its stage's substrates, or of every substance for a stage without an entry, grouped under their substance's shown name, each offered as the filling form offers a vessel (end-product-inventory "Inventory forms") and opening the withdrawal form with `?run=<id>`. A signed-in user sees a link `Bearbeiten` (`Edit`) and the actions that apply.

While the order is planned or running, each run shows its four steps, in this order, each marked done or not: `Laborjournal` (`Lab notebook`), done when the run names a journal entry; `Entnahmen` (`Withdrawals`), done when a withdrawal that is not reversed was booked into it; `Aufgaben` (`Tasks`), done when every task under it is finished or it has none; and `Charge erfassen` (`Record batch`), done when it made a batch. A run that is neither done, failed nor skipped names its next step as `Als Nächstes` (`Up next`): `Laborjournal` while it names no entry, else `Charge erfassen` while it made no batch, else `Aufgaben` while a task under it is not finished, else none.

The current stage of a running order shows what marking it done needs (Actions on tasks), each condition marked met or not: `Laborjournal`, met when one of its runs that is neither failed nor skipped names a journal entry; `Mind. 1 Charge` (`At least 1 batch`), met when one of its runs that is neither failed nor skipped made a batch; and `Ansatz erledigt` (`Run done`), met when one of its runs that made a batch is done. All three are met exactly when the stage may be marked done. An ended, failed or cancelled order shows neither the steps of its runs nor these conditions.

#### Scenario: Order with a sequence
- **WHEN** the demo data set is written and a test client requests the page of an order with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** it lists `OSDB-0004`, marked `erledigt am 03.11.2026`, and `OSDB-0009` with `Eintrag 1`, `OSDB-0004` linking to `/procedures/OSDB-0004/` and `OSDB-0009` to `/procedures/OSDB-0009/`, `SEQ-0002` linking to `/sequences/SEQ-0002/`, and shows no edit link when not signed in

#### Scenario: Forecast of the product
- **WHEN** on 2026-11-04 with the default parameters a test client requests the page of a planned order that matches an article of one 1 mg item with 10 containers, `m` 9, `v` 9 and no bulk
- **THEN** it shows the article number linking to `/planning/`, the slack 11 days with `Reichweite 60 − Puffer 28 − Synthese 21 Tage`, `Start bis 15.11.2026` and `Auftrag 11 Tage`

#### Scenario: A run's journal entry
- **WHEN** the demo data set is written and user `klehmann` posts `journal_entry` `CE-3/5` for an `open` run of the second stage of the running order of `SEQ-0002` that names no entry
- **THEN** the order's page shows `CE-3/5` with that run, linking to `/journal/CE-3/`, the entry `CE-3/5` exists, and the run's history records the change

#### Scenario: A run names an unknown notebook
- **WHEN** the same user posts `journal_entry` `ZZ-1/1` for that run, and then `CE-3`
- **THEN** each leads back to the order's page with an error message, and the run names no entry

#### Scenario: One run per entry
- **WHEN** a run names `CE-3/5`, and a signed-in user posts `journal_entry` `CE-3/5` for another run, then an empty value for a `done` run
- **THEN** each leads back to the order's page with an error message, and both runs keep their entries

#### Scenario: The steps of a run
- **WHEN** a running order's current stage has a run that names `AE-1/9`, took a withdrawal and made no batch, and holds an `Analytik` that is `open`, and a test client requests the order's page
- **THEN** the run shows `Laborjournal` and `Entnahmen` done, `Aufgaben` and `Charge erfassen` not done, and `Charge erfassen` as `Als Nächstes`
- **AND** once the run made a batch, `Als Nächstes` is `Aufgaben`; once the `Analytik` is done, it names nothing as `Als Nächstes`; once the run is done, it still shows its four steps done and names nothing

#### Scenario: A run without a journal entry
- **WHEN** a planned order's first stage has a run that names no journal entry and holds no task, and a test client requests the order's page
- **THEN** the run shows `Aufgaben` done, the other three steps not done, and `Laborjournal` as `Als Nächstes`

#### Scenario: No steps on an ended order
- **WHEN** a test client requests the page of an ended order whose stages' runs are done
- **THEN** no run shows its steps and no stage shows the conditions of closing it

#### Scenario: What closing a stage needs
- **WHEN** a running order's current stage has a failed run that names `AE-1/9` and made a batch, and a `done` run that names `AE-1/10` and made no batch, and a test client requests the order's page
- **THEN** the stage shows `Laborjournal` met and `Mind. 1 Charge` and `Ansatz erledigt` not met, and offers no `Stufe abschließen` to a signed-in user
- **AND** once a third run names `AE-1/11`, made a batch and is done, all three are met and a signed-in user is offered `Stufe abschließen`

#### Scenario: Vessels offered for a withdrawal
- **WHEN** the current stage of a running order carries out an entry whose substrates are `Benzil` and `1,3-Diphenylaceton`, an open vessel of the batch `L260100` of `1,3-Diphenylaceton` holds `100` g in `Chemikalienschrank 1`, a vessel of `Benzil` is open and one of `Benzil` is empty, and a signed-in user requests the order's page
- **THEN** the stage's run offers, under `1,3-Diphenylaceton`, `L260100 #<id> · Handelschemikalie · Chemikalienschrank 1 · 100 g` leading to `/inventory/vessels/<id>/withdraw/?run=<run id>`, and under `Benzil` the open vessel alone

