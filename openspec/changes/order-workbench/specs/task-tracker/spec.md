## MODIFIED Requirements

### Requirement: Order page
`/orders/<number>/` SHALL show the number and the substance's name as heading, the state, follow-up, priority with its mark, assignee, dates, a summary, note, the creating user and time, and the change history. The summary holds the counts `[<finished>/<stages>]` of its steps, `[<finished>/<tasks>]` of all its tasks at both levels and `[<ticked>/<items>]` of all its checklist items, each only when there are some, a step's or task's own counts likewise of what it holds; the next work (Stage and task states) with its state, or `–`; the product batches, each linking to its page; and the planning facts below. Each step shows its state and `Wartet auf Stufe <n>` (`Waiting for stage <n>`) when derived, its tasks with their states, counts and checklists, and its own checklist; the current step shows all of this, a run beside another on request, and every other step its state and counts, the rest on request. Under the heading `Nacharbeit` (`Follow-up`) the page shows the order-level tasks with their tasks and checklists, and for an ended order every other open task, named with the step it stands under. For a signed-in user each step and task offers the state actions that apply and `Aufgabe` (`Task`) where a task may go, the order `Aufgabe` at the order level, each task `Bearbeiten` and `Löschen`, and each step `Checkliste` (`Checklist`), none of them on a failed or cancelled order (Actions on tasks, Forms of tasks). An order with a sequence shows the sequence's ID, followed by `ab Stufe <k>` (`from step <k>`) when its `start_step` is above 1. An order with steps lists them in order: a step with an entry as its procedure's ID, followed for a general procedure by `Eintrag <n>` (`Entry <n>`), the entry's position; a step without one as `Stufe <n>` (`Stage <n>`), its position; and a done step marked `erledigt am <date>` (`done on <date>`). Each sequence's and procedure's ID links to the sequence's or procedure's page (procedures "Sequence pages and forms", "Procedure pages"). A withdrawn sequence or procedure shows with the mark `zurückgezogen` (`withdrawn`), and so does a step whose entry is withdrawn, shown by its procedure's ID and the entry's signature in place of `Eintrag <n>`, since its position may since belong to another entry. `Eintrag <n>` appears only for an entry of a general procedure. The change history lists the order's changes and its steps', newest first; a step's change is headed `Stufe <n>` (`Stage <n>`) and a removed step's `Stufe <n> entfernt` (`Stage <n> removed`). For the article the order matches (production-planning "Matching orders and articles"), when there is one, it shows the article number linking to `/planning/` and, for an article without a forecast, `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`), else the article's runway, synthesis time, slack and latest start, and, for a planned or running order, the order's own slack, marked `verspätet` (`late`) when below zero. Each run shows, when it names a journal entry, that entry linking to the notebook's page, and offers a signed-in user, whatever the order's state, a form posting `journal_entry` to `/orders/<number>/tasks/<id>/journal/`, holding the run's entry: a value `<code>/<number>` whose code is a notebook's makes the run name that entry, an empty value makes it name none, and either leads back to the order's page with a message, the change recorded in the run's history; a value that is neither, an entry another run names, also when the two are posted at once, and an empty value for a run that is `in_progress`, `done` or `failed` (Stage and task states) lead back with an error message and change nothing. Each run also lists the batches it made, each linking to its page, with its journal entry, its flask's amount while the flask holds one, and its stored vessels' amount, and the withdrawals booked into it, each linking to its vessel, and offers a signed-in user, while the order is planned or running, to record a batch, opening `/inventory/batches/new/?run=<id>`, and to book a withdrawal, listing the open vessels of its stage's substrates, or of every substance for a stage without an entry. A signed-in user sees a link `Bearbeiten` (`Edit`) and the actions that apply.

While the order is planned or running, each run shows its four steps, in this order, each marked done or not: `Laborjournal` (`Lab notebook`), done when the run names a journal entry; `Entnahmen` (`Withdrawals`), done when a withdrawal that is not reversed was booked into it; `Aufgaben` (`Tasks`), done when every task under it is finished or it has none; and `Charge erfassen` (`Record batch`), done when it made a batch. A run that is neither done, failed nor skipped names its next step as `Als Nächstes` (`Up next`): `Laborjournal` while it names no entry, else `Charge erfassen` while it made no batch, else `Aufgaben` while a task under it is not finished, else none.

The current stage of a running order shows what marking it done needs (Actions on tasks), each condition marked met or not: `Laborjournal`, met when one of its runs that is neither failed nor skipped names a journal entry; `Mind. 1 Charge` (`At least 1 batch`), met when one of its runs that is neither failed nor skipped made a batch; and `Ansatz erledigt` (`Run done`), met when one of its runs that made a batch is done. All three are met exactly when the stage may be marked done. An ended, failed or cancelled order shows neither the steps of its runs nor these conditions.

#### Scenario: Order with a sequence
- **WHEN** the demo data set is written and a test client requests the page of an order with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** it lists `OSDB-0004`, marked `erledigt am 03.11.2026`, and `OSDB-0009` with `Eintrag 1`, `OSDB-0004` linking to `/procedures/OSDB-0004/` and `OSDB-0009` to `/procedures/OSDB-0009/`, `SEQ-0002` linking to `/sequences/SEQ-0002/`, and shows no edit link when not signed in

#### Scenario: Forecast of the product
- **WHEN** on 2026-11-04 with the default parameters a test client requests the page of a planned order that matches an article of one 1 mg item with 10 containers, `m` 9, `v` 9 and no bulk
- **THEN** it shows the article number linking to `/planning/`, the runway 60 days, the synthesis time 21 days, the slack 11 days, the latest start 2026-11-15 and the order's slack 11 days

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

### Requirement: Order actions
For a signed-in user, the order's page SHALL offer these buttons, each a POST to `/orders/<number>/<action>/` that changes the order, records the change in its history and returns to the page with a message:

- `start`, `Beginnen` (`Start`), on a planned order: sets `started` to today;
- `end`, `Abschließen` (`End`), on a running order with a product batch (Order record): sets `ended` to today, marks every step neither done, skipped nor failed as done today, and writes off the small rests of its flasks, the message naming each amount written off; refused, with an error message naming each flask that holds a large rest and its amount, while one does (Order record);
- `fail`, `Fehlgeschlagen` (`Failed`), on a running order without a product batch: sets `failed` and sets `ended` to today, leaving its steps as they are, and, once confirmed, disposes of what its flasks hold (Order record), the message naming each amount disposed of. A POST of `fail` while a flask of the order holds anything is refused with an error message naming each such flask with its amount, and changes nothing. While one does, the page offers `Fehlgeschlagen` instead as a link to `/orders/<number>/fail/confirm/`, a form that opens in a dialog over the page (web-app "Form dialogs"): it names each flask that holds anything with its amount, carries the hidden confirmation `confirm_flasks` of the order, the outcome `failed` and those flasks and amounts, and confirms with the button `Entsorgen und als fehlgeschlagen markieren` (`Dispose and mark failed`). Posted with a confirmation that matches the flasks as they are, or while no flask holds anything, it marks the order failed as `fail` does and answers as a saved dialog form; with a missing or stale confirmation it shows the form again with the flasks as they are and a fresh confirmation; on an order to which `fail` does not apply it shows the form with the refusal of `fail` and no button;

An action that does not apply to the order's current state changes nothing and returns to the page with an error message.

#### Scenario: Steps through actions
- **WHEN** a signed-in user starts a planned order with two stages without entries on 2026-11-04, records a batch of the order's substance from the run of its first stage into a storage place, names a journal entry for that run and marks it done, posts `done` for the first stage on 2026-11-05, records a batch of the order's substance from the run of its second stage into a storage place, then posts `end` on 2026-11-06
- **THEN** the order has `started` 2026-11-04 and `ended` 2026-11-06, its first stage was done on 2026-11-05 and its second on 2026-11-06, and its history lists the start, the end and the two stages' changes

#### Scenario: A stage waits for a run
- **WHEN** a signed-in user posts `done` for the current stage of a running order whose only run is `open`, then again once the run is `done` without a batch
- **THEN** both are refused with an error message and the stage stays open

#### Scenario: Action out of state
- **WHEN** a signed-in user posts `end` to a planned order, and posts to `/orders/<number>/step/`
- **THEN** the first leaves the order unchanged and the page shows an error message, and the second answers 404

#### Scenario: Failing disposes after a confirmation
- **WHEN** the first step of a running order without a product batch recorded a batch of its intermediate whose flask holds `300` mg, and a signed-in user posts `fail` without a confirmation, then requests `/orders/<number>/fail/confirm/` and posts the confirmation it shows
- **THEN** the first is refused with an error message naming the flask and `300 mg`, and the order stays running; the dialog names the flask and `300 mg`; the confirmed post marks the order failed, the flask holds nothing and its newest movement is a `disposal` of `300` mg with the note `Auftrag <number> fehlgeschlagen`

#### Scenario: A stale confirmation
- **WHEN** the fail confirmation of an order named its flask with `300` mg, another user then transfers `100` mg of it, and the confirmation is posted
- **THEN** the form shows again naming the flask with `200 mg`, the order stays running and the flask holds `200` mg; once the flask is emptied by a transfer, posting `fail` without a confirmation marks the order failed

### Requirement: Actions on tasks
For a signed-in user, the order's page SHALL offer state actions as POSTs to `/orders/<number>/stages/<id>/<action>/` and `/orders/<number>/tasks/<id>/<action>/`: `start` (`Beginnen`, `Start`) to `in_progress`, `wait` (`Warten`, `Wait`) to `waiting`, `done` (`Erledigt`, `Done`; on a stage `Stufe abschließen`, `Close stage`, and on a run `Ansatz abschließen`, `Close run`), `fail` (`Fehlgeschlagen`, `Failed`), `skip` (`Überspringen`, `Skip`) and `reopen` (`Wieder öffnen`, `Reopen`) to `open`, each where it changes the state; on a stage, all but `reopen` only on the current stage of a running order, `done` only once one of its runs is `done` and made a batch, and `reopen` only on the last finished stage of a running order; on a task, while the order is neither failed nor cancelled; and on a run, only while the order is planned or running, `start`, `done` and `fail` only while it names a journal entry. Each checklist item offers a toggle, likewise not on a failed or cancelled order, a POST to `/orders/<number>/checks/<id>/toggle/`. An action records the change in the history and returns to the page, or, from htmx, answers with the refreshed order outline. An action that does not apply changes nothing and answers with an error message. The stage actions leave runs, batches, withdrawals and journal entries as they are.

#### Scenario: A stage done from the page
- **WHEN** the run of the first stage of a running order is `done` and made a batch, and a signed-in user posts `done` for that stage on 2026-11-05, then `done` for its third stage, then `reopen` for its first
- **THEN** the first stage is done on 2026-11-05, the second post is refused with an error, and the third leaves the first stage open without a date

#### Scenario: A run starts with its entry
- **WHEN** a signed-in user posts `start` for a run that names no journal entry, then names `AE-1/9` for it and posts `start` again
- **THEN** the first is refused with an error message and the run stays `open`; the second makes it `in_progress`

#### Scenario: A run of an ended order stays as it is
- **WHEN** a signed-in user posts `fail` for the `done` run that made the only product batch of an ended order
- **THEN** it is refused with an error message, the run stays `done` and the order keeps its product batch

#### Scenario: Ticking from htmx
- **WHEN** a signed-in user posts the toggle of a checklist item with `HX-Request: true`
- **THEN** the answer holds the order's outline with the item ticked and the counts updated

#### Scenario: Labels of done
- **WHEN** a running order's current stage has a run that names `AE-1/9` and is `in_progress` and holds an `Analytik` that is `open`, and the stage's run made a batch and is then done, and a signed-in user requests the order's page each time
- **THEN** the first page offers `Ansatz abschließen` for the run and `Erledigt` for the `Analytik`, and the second offers `Stufe abschließen` for the stage
