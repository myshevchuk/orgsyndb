## MODIFIED Requirements

### Requirement: Task forms
`/tasks/new/` SHALL create a task and `/tasks/<number>/edit/` change one, for a signed-in user. Both forms hold the substance, chosen as the inventory forms choose it (end-product-inventory "Inventory forms"), priority, assignee (every account, shown as initials and display name, or none), start date, sequence, a choice of the usable sequences (procedures "Procedure records"), by ID and title, or none, keeping a sequence the task already has that is no longer usable, start step (`Beginn ab Stufe`, `Start at step`), a whole number, 1 when left empty and ignored without a sequence, steps total and note; the edit form also holds the end date, steps done, report, QC list, cancelled and failed. The new-task form offers a sub-dialog link `Neue Substanz` (`New substance`) to `/registry/substances/new/`, whose saved substance it selects, and chooses with `route` between `Mit Syntheseweg` (`With a route`, `sequence`), where it takes the sequence and the start step and ignores a posted steps total, and `Ohne Syntheseweg` (`Without a route`, `steps`), where it takes the steps total and ignores a posted sequence and start step; a missing or unknown `route` is an error. A `sequence` in the query counts only when it names a usable sequence whose target is the queried substance, or any usable sequence when no substance is queried; it then fills in its target as the substance when none is queried. The form starts with `sequence` when the query's sequence counts, when the queried substance is the target of a usable sequence, or when the query names no substance, and with `steps` otherwise; given a substance that usable sequences make and no sequence that counts, it chooses the one of them with the lowest ID. In `sequence` mode an empty substance takes the sequence's target. Whenever it chooses a sequence and the query gives no `start_step`, it starts at the sequence's start from stock: the last step after 1 whose preceding step's product has an open vessel holding anything, of any kind or source, else 1 (production-planning "Starting from stock"), whether or not the substance has an article or a forecast; a queried `start_step` is kept as given. While the start step is a step after 1 whose preceding step's product has such a vessel, the form shows `Beginn ab Stufe <n>: <intermediate> vorrätig` (`Start at step <n>: <intermediate> in stock`), `<intermediate>` that product's shown name, and no note otherwise; the browser's script keeps the note in step with the start step shown, and when another sequence is chosen sets the start step to that sequence's start from stock unless the user changed the start step. While a substance is chosen, the browser's script offers only the sequences that make it, and every usable sequence when none is. Under its heading the new-task form names its context: for a substance with an article, the article number and the substance's shown name, or the shown name alone for an article without a number, followed by `Reichweite <n> Tage` (`Runway <n> days`) and `Spätester Start <date>` (`Latest start <date>`) when the article's forecast gives them (production-planning "Article forecast"); for a sequence named without a substance, the sequence's ID and title; and nothing otherwise. When the database contains at least one lab-made substance (a substance having an article, or listed as a product of a non-withdrawn procedure entry of a non-withdrawn procedure, or having a `made` batch), the form marks lab-made substance options and offers a check box `Alle Substanzen anzeigen` (`Show all substances`): unchecked by default (checked by default when an initial or existing task substance is not lab-made), the browser's script narrows the substance picker to lab-made substances (and any currently selected substance), and checking it reveals all registered substances; the server accepts any registered substance regardless of the check box. Steps total sets the number of steps of a task without a sequence: steps are added, not done, or the last ones removed, and an empty total removes them all; with a sequence the field is ignored and the form shows the number of the task's steps. Steps done marks the first that many steps done, those done before keeping their dates and the others taking today, and the rest not done. Invalid input, among it a sequence missing in `sequence` mode, an end date on a task that has not failed without a product batch, an unknown substance, an end without a start or before it, steps done above the number of steps, a steps total below the number of steps done, on a save that plans the steps anew a sequence whose target is not the task's substance or a start step above the sequence's number of steps, a substance changed on a task with a sequence to another than the sequence's target, a substance changed on a task one of whose steps made a batch, a sequence set, changed or cleared or a start step changed on a task with a step done or naming a journal entry, a steps total that would remove a step naming a journal entry, having made a batch or having taken a withdrawal, a withdrawn sequence the task did not have, and a save that closes the task to `ended` while one of its flasks holds a large rest (Task record), shows the form again with the errors beside their fields and saves nothing. A save that closes the task to `failed` or `cancelled` (Task record) while one of its flasks holds anything shows the form again with a warning naming the resulting state and each such flask with its amount, and the hidden confirmation `confirm_flasks` of the task, the resulting state and those flasks and amounts; posting the form again with it saves the task and disposes of those rests. A confirmation that no longer matches shows the warning again, with a fresh confirmation, and saves nothing; none is needed once no flask holds anything. Errors at the fields come first: a form with one shows them and no warning. A saved form leads to the task's page with the message `Aufgabe <number> gespeichert.` (`Task <number> saved.`). The creating user becomes `created_by`. The priority field carries the help text `Gilt, solange keine Prognose die Priorität berechnet.` (`Applies while no forecast computes the priority.`). The new-task form fills in a substance's ID given as the GET parameter `substance`, a sequence's ID given as `sequence` and a start step given as `start_step`.

#### Scenario: Creating a task
- **WHEN** user `KL` posts the substance `(E)-Cinnamic acid`, `route` `steps`, priority `high` and assignee `AE` to `/tasks/new/`
- **THEN** a planned task `T-<n>` exists with `created_by` `KL`, and the response redirects to its page, which shows the message and `(E)-Zimtsäure`

#### Scenario: End before start
- **WHEN** a signed-in user posts the edit form of a task started 2026-11-05 and ended 2026-11-04
- **THEN** the form shows again with an error at the end date, and nothing is saved

#### Scenario: Substance from the query
- **WHEN** a signed-in user requests `/tasks/new/?substance=<id>`, `<id>` the ID of `(E)-Cinnamic acid`
- **THEN** the form's substance field holds `(E)-Cinnamic acid`

#### Scenario: Steps by hand
- **WHEN** a signed-in user creates a task with `route` `steps` and the steps total 3, saves its edit form on 2026-11-05 with steps done 1, and on 2026-11-06 with steps done 2
- **THEN** the task has three steps without entries, the first done on 2026-11-05 and the second on 2026-11-06

#### Scenario: A sequence with work done
- **WHEN** a task follows `SEQ-0002` with its first step done, and a signed-in user posts it with the sequence `SEQ-0001`
- **THEN** the form shows again with an error at the sequence, and the task keeps its steps

#### Scenario: A withdrawn entry
- **WHEN** a task follows `SEQ-0002`, entry 1 of `OSDB-0009` is withdrawn and a new entry with other substances is added, and a test client requests the task's page
- **THEN** the second step shows `OSDB-0009` with the old entry's signature and the mark `zurückgezogen`, and no `Eintrag 1`

#### Scenario: A journal entry holds the steps
- **WHEN** the second step of a task without a sequence names the journal entry `AE-1/9` and a signed-in user saves the task with the steps total 1
- **THEN** the form shows an error at the steps total and the task keeps its two steps

#### Scenario: Filled in from the planning list
- **WHEN** a signed-in user requests `/tasks/new/?substance=<id>&sequence=SEQ-0001&start_step=2`, `<id>` the ID of `Acetylsalicylic acid`
- **THEN** the form holds the substance `Acetylsalicylic acid`, `route` `sequence`, the sequence `SEQ-0001` and the start step 2

#### Scenario: A sequence of another target
- **WHEN** a signed-in user posts the new-task form with the substance `(E)-Cinnamic acid`, `route` `sequence` and the sequence `SEQ-0001`
- **THEN** the form shows an error at the sequence and no task is created

#### Scenario: A start step beyond the sequence
- **WHEN** a signed-in user posts the new-task form with the substance `Acetylsalicylic acid`, `route` `sequence`, the sequence `SEQ-0001` and the start step 3
- **THEN** the form shows an error at the start step and no task is created

#### Scenario: Substance chosen in the task form
- **WHEN** the demo data set is written and a signed-in user requests the new-task form
- **THEN** its substance choice offers `(E)-Cinnamic acid` as `(E)-Zimtsäure · CH-0012 · ID <id>`, `<id>` its ID, and a post naming `no-such-substance` shows an error at the substance

#### Scenario: Lab-made substance filter and show-all toggle
- **WHEN** the database holds a lab-made substance `(E)-Cinnamic acid` (with an article) and a commercial substance `Benzaldehyde` (in `reagents` with no article, made batch, or procedure product), and a signed-in user requests `/tasks/new/` and `/tasks/new/?substance=<id>`, `<id>` the ID of `Benzaldehyde`
- **THEN** the first form marks `(E)-Cinnamic acid` as lab-made and `Benzaldehyde` not, offers `Alle Substanzen anzeigen` unchecked, and lets the script hide `Benzaldehyde` until checked; the second form offers `Alle Substanzen anzeigen` checked with `Benzaldehyde` selected; and posting `Benzaldehyde` with `route` `steps` creates the task

#### Scenario: Cancelling disposes after a confirmation
- **WHEN** a running task's intermediate flask holds `300` mg of a yield of `300` mg, and a signed-in user posts the task's edit form with `cancelled`, then posts it again with the confirmation it shows
- **THEN** the first shows the form again with a warning naming the flask and `300 mg`, the task stays running and the flask holds `300` mg; the second cancels the task, and the flask's newest movement is a `disposal` of `300` mg with the note `Aufgabe <number> verworfen`

#### Scenario: An end date blocked by a large rest
- **WHEN** a running task of `(E)-Cinnamic acid` has a product batch whose flask holds `0,5` g of a yield of `2` g, and a signed-in user posts the task's edit form with an end date
- **THEN** the form shows an error at the end date, and the task stays running

#### Scenario: Both flags at once
- **WHEN** a running task's intermediate flask holds `300` mg, and a signed-in user posts the task's edit form with `cancelled`, `failed` and an end date, then again with the confirmation it shows
- **THEN** the warning names the resulting state cancelled, and the second post cancels the task and disposes of `300` mg with the note `Aufgabe <number> verworfen`

#### Scenario: A stale confirmation on the form
- **WHEN** the edit form warned that cancelling a task disposes of its flask with `300` mg, another user then transfers all of it into a stored vessel, and the form is posted with that confirmation
- **THEN** the task is cancelled and no `disposal` is booked

#### Scenario: Only what a new task needs
- **WHEN** a signed-in user requests `/tasks/new/` and the edit form of a task
- **THEN** the new-task form has no end date, steps done, report, QC list, cancelled or failed, offers `Mit Syntheseweg` and `Ohne Syntheseweg` with `Mit Syntheseweg` chosen and the link `Neue Substanz`, and the edit form has all of them but the choice of `route`

#### Scenario: The other mode is ignored
- **WHEN** a signed-in user posts the new-task form with the substance `Acetylsalicylic acid`, `route` `steps`, the steps total 2, the sequence `SEQ-0001` and the start step 2, and again with `route` `sequence`, the sequence `SEQ-0001` and the steps total 5
- **THEN** the first task has no sequence and two steps; the second follows `SEQ-0001` from step 1 with the sequence's steps

#### Scenario: The sequence's target as the substance
- **WHEN** a signed-in user posts the new-task form with no substance, `route` `sequence` and the sequence `SEQ-0001`
- **THEN** a task of `Acetylsalicylic acid` following `SEQ-0001` exists

#### Scenario: Mode and sequence from the substance
- **WHEN** a signed-in user requests `/tasks/new/?substance=<a>` and `/tasks/new/?substance=<c>`, `<a>` the ID of `Acetylsalicylic acid`, which only `SEQ-0001` makes, and `<c>` that of `(E)-Cinnamic acid`, which no usable sequence makes
- **THEN** the first form holds `route` `sequence` and the sequence `SEQ-0001`, the second `route` `steps` and no sequence

#### Scenario: The lowest sequence of two
- **WHEN** two usable sequences make `Acetylsalicylic acid`, and a signed-in user requests `/tasks/new/?substance=<a>`, `<a>` its ID
- **THEN** the form holds the one of them with the lower ID

#### Scenario: A queried sequence that does not count
- **WHEN** a signed-in user requests `/tasks/new/?substance=<c>&sequence=SEQ-0001`, `<c>` the ID of `(E)-Cinnamic acid`, which no usable sequence makes, and `/tasks/new/?sequence=SEQ-9999`, `/tasks/new/?sequence=<w>`, `<w>` the ID of a withdrawn sequence
- **THEN** the first form holds `(E)-Cinnamic acid`, `route` `steps` and no sequence, and the others `route` `sequence`, no substance and no sequence

#### Scenario: Start from stock
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, `Acetylsalicylic acid` has no article, and a signed-in user requests `/tasks/new/?sequence=SEQ-0001`, `/tasks/new/?substance=<a>` and `/tasks/new/?sequence=SEQ-0001&start_step=1`, `<a>` the ID of `Acetylsalicylic acid`
- **THEN** the first two forms hold the substance `Acetylsalicylic acid`, the sequence `SEQ-0001`, the start step 2 and the note `Beginn ab Stufe 2: <intermediate> vorrätig`, `<intermediate>` that product's German name, the first naming `SEQ-0001` with its title under its heading; the third holds the start step 1 and no note

#### Scenario: The article as context
- **WHEN** the article `CH-0012` of `(E)-Cinnamic acid` has a forecast with a runway and a latest start, and a signed-in user requests `/tasks/new/?substance=<id>`, `<id>` the substance's ID
- **THEN** the form names `CH-0012 · (E)-Zimtsäure`, `Reichweite <n> Tage` and `Spätester Start <date>` under its heading, `<n>` and `<date>` the forecast's runway and latest start

## ADDED Requirements

### Requirement: Planning a task from a record
The article page, the item page and the substance page SHALL offer a signed-in user the link `Synthese planen` (`Plan synthesis`) to `/tasks/new/?substance=<id>`, `<id>` the ID of the article's or the record's substance, and the page of a sequence that is usable (procedures "Procedure records") SHALL offer it to `/tasks/new/?sequence=<ID>`, `<ID>` the sequence's ID, each opening the new-task form as a dialog (Task forms). A visitor who is not signed in sees none of them, and the page of a sequence that is not usable offers none.

#### Scenario: From the article page
- **WHEN** a signed-in user requests the page of the article of `(E)-Cinnamic acid`, the page of one of its items and the substance's page
- **THEN** each offers `Synthese planen` linking to `/tasks/new/?substance=<id>`, `<id>` the substance's ID, opening as a dialog

#### Scenario: From a sequence
- **WHEN** a signed-in user requests the page of the usable sequence `SEQ-0001`, that of a withdrawn sequence and that of a sequence that is not withdrawn but not usable, and a visitor requests the page of `SEQ-0001`
- **THEN** the first offers `Synthese planen` linking to `/tasks/new/?sequence=SEQ-0001`, and the others offer none
