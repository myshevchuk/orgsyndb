## MODIFIED Requirements

### Requirement: Orders in the admin
The admin SHALL list orders and accounts for staff, with search by number, the substance's names, and the numbers of its batches, and the change history of each order. Its priority column and filter show the entered priority (Order record), `–` for none, not the computed one. Deleting an order in the admin does not free its number. An order's `sequence`, `start_step` and steps are read-only there, since only the order forms and the order page plan steps, and its history shows past versions without restoring one (a post answers 403); a substance changed there on an order with a sequence to another than the sequence's target, or on an order one of whose runs made a batch, is refused with an error. The admin may set, correct or clear the dates and flags of an order, under the checks of its closure (Order record).

#### Scenario: Admin list
- **WHEN** a staff user requests `/admin/tasks/order/`
- **THEN** the page lists the orders by number

#### Scenario: The plan read-only in the admin
- **WHEN** a staff user opens the admin's change page of an order with a sequence, and posts it with the substance `(E)-Cinnamic acid`
- **THEN** the sequence and the start step show read-only, the page shows an error, and the order keeps its substance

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
- `failed`, a flag, off when created: the synthesis failed and makes no product; a failed order has no product batch;
- `note`, optional text of several lines;
- `created_by` and `created_at`, set when it is created.

Its progress is the number of its steps done divided by the number of its steps, as a whole percentage rounded down, and has no value without steps. An order's batches are the batches its runs made (production-planning "Batches of orders"), and its product batches those of them whose substance is the order's, made by a run that has not failed. An order that is ended and has not failed SHALL have a product batch; a save or action that would end one without one is refused. Since a batch is recorded from a run, an order needs a stage to end without failing. An order's substance does not change once one of its runs made a batch, nor while one of its `Abfüllen` names an item. A flask's rest is what a flask of the order's batches still holds; it is small when it is at most the share of the amount of the flask's `opening` movement, whatever the batch's yield or later corrections, that the lab setting `flask_remainder_percent` gives (web-app "Application settings"), and large otherwise. A save or action that ends an order, marks it failed or cancels it, through the actions, the forms or the admin, is checked against its flasks in the transaction that closes the order: a closure is the save or action whose resulting state (cancelled before failed before ended) is closed while the stored state is not. A save or action that leaves an order ended, through the action, the forms or the admin, marks every step neither done, skipped nor failed as done on the day it is booked, so an ended order has no unfinished step. A closure to `ended` is refused while one of its flasks holds a large rest, and writes off in the same transaction every small rest by a `remainder` movement. A closure to `failed` or `cancelled` while one of its flasks holds any rest needs a confirmation that names the order, the resulting state and each such flask with its amount, and is refused without it; the flasks and amounts are read again under the order's lock in the transaction that closes, and a confirmation that no longer matches them is refused, as if none were given, while one that finds no rest left is not needed. A confirmed closure disposes of every rest by a `disposal` movement whose note names the order and its new state, `Auftrag <number> fehlgeschlagen` (`Order <number> failed`) or `Auftrag <number> verworfen` (`Order <number> cancelled`). The admin offers no confirmation: it refuses, with an error in its form, a closure to `failed` or `cancelled` while a flask holds anything. Refusals, warnings and confirmations name a flask as the vessel, `<batch> #<id>`, with its amount in its unit. Each movement is dated the day it is booked, whatever the order's end date (end-product-inventory "Vessels"); a save that is refused writes off and disposes of nothing. Its state is `cancelled` (`Verworfen`, `Cancelled`) when that flag is on, else `failed` (`Fehlgeschlagen`, `Failed`) when that flag is on, else `ended` (`Abgeschlossen`, `Ended`) with an end date, else `running` (`In Arbeit`, `Running`) with a start date, else `planned` (`Geplant`, `Planned`). An ended order that has neither failed nor been cancelled needs follow-up (`Nacharbeit`, `Follow-up`) while it has an open task other than a run (Tasks of an order); a failed or cancelled one needs none. Orders and their steps keep a change history.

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
- **THEN** the order is ended and the flask's newest movement is a `remainder` of `0,05` g dated today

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

### Requirement: Order actions
For a signed-in user, the order SHALL offer these actions, each a POST to `/orders/<number>/<action>/` that changes the order, records the change in its history and returns to the page with a message; the page offers `start` and `end` as buttons, and the edit dialog offers `cancel` and `fail` (Order forms):

- `start`, `Beginnen` (`Start`), on a planned order with at least one stage: sets `started` to today; on a planned order without stages it is refused with the error message `Ein Auftrag ohne Stufen kann nicht beginnen.` (`An order without stages cannot start.`), and the page offers it as no button;
- `end`, `Abschließen` (`End`), on a running order with a product batch (Order record): sets `ended` to today, marks every step neither done, skipped nor failed as done today, and writes off the small rests of its flasks, the message naming each amount written off; refused, with an error message naming each flask that holds a large rest and its amount, while one does (Order record);
- `cancel`, `Verwerfen` (`Cancel`), on a planned or running order: sets `cancelled`, and, once confirmed, disposes of what its flasks hold (Order record), the message naming each amount disposed of, the ledger note `Auftrag <number> verworfen`;
- `fail`, `Fehlgeschlagen` (`Failed`), on a running order without a product batch: sets `failed` and sets `ended` to today, leaving its steps as they are, and, once confirmed, disposes of what its flasks hold (Order record), the message naming each amount disposed of, the ledger note `Auftrag <number> fehlgeschlagen`.

A POST of `cancel` or `fail` while a flask of the order holds anything is refused with an error message naming each such flask with its amount, and changes nothing. Each of the two is offered only as a link to its confirmation, `/orders/<number>/cancel/confirm/` and `/orders/<number>/fail/confirm/`, a form that opens in a dialog over the page (web-app "Form dialogs"), always, whether or not a flask holds anything: it asks `Auftrag <number> verwerfen?` (`Cancel order <number>?`) or `Auftrag <number> als fehlgeschlagen markieren?` (`Mark order <number> failed?`), names each flask that holds anything with its amount, carries the hidden confirmation `confirm_flasks` of the order, the outcome `cancelled` or `failed` and those flasks and amounts, and confirms with the button `Verwerfen` or `Als fehlgeschlagen markieren` (`Mark failed`), or, while a flask holds anything, `Entsorgen und verwerfen` (`Dispose and cancel`) or `Entsorgen und als fehlgeschlagen markieren` (`Dispose and mark failed`). Posted with a confirmation that matches the flasks as they are, it applies the action as its POST does, disposing of those rests, and answers as a saved dialog form; with a missing or stale confirmation it shows the form again with the flasks as they are and a fresh confirmation; on an order to which the action does not apply it shows the form with the action's refusal and no button.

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
`/orders/new/` SHALL create an order and `/orders/<number>/edit/` change one, for a signed-in user. Both forms hold the substance, chosen as the inventory forms choose it (end-product-inventory "Inventory forms"), priority, assignee (every account, shown as initials and display name, or none), start step (`Beginn ab Stufe`, `Start at step`) and note. The new-order form also holds the sequence, a choice of the usable sequences (procedures "Procedure records"), by ID and title, or none, and the planned start (`Geplanter Beginn`, `Planned start`), and no start date. The edit form names the order's sequence without offering to change it and holds the planned start while the order is planned and the start date, which it does not clear, once it is not; the start step only while a planned order has a sequence, offered as the new-order form offers it, except that it starts with the order's own start step chosen and keeps that step choosable whether or not it is still a feasible start, so that a save leaving it as it was plans nothing; and the substance only while it may change (Order record) and the order has no sequence. It holds no steps total, end date, cancelled or failed, and ignores a posted sequence, steps total, end date, `cancelled` or `failed`, and a posted start step or substance it does not hold. Set apart below its fields, as the alternatives to editing, the edit dialog offers `Verwerfen` (`Cancel`) and `Fehlgeschlagen` (`Failed`), each where its action applies, as links to their confirmations (Order actions). The priority field offers `automatisch` (`automatic`), no entered priority (Order record), which the new-order form starts with, and `hoch`, `mittel` and `niedrig`, and carries the help text `Automatisch folgt der Prognose; eine Wahl hat Vorrang.` (`Automatic follows the forecast; a choice takes precedence.`). The new-order form offers default tasks as boxes, `defaults`: `Analytik` under the run of the last stage, `Abfüllen` under the last stage, `Bericht` and `QC-Liste` at the order level, each ticked, but `Abfüllen` and `QC-Liste` only when the substance has an article. The boxes follow the substance the form opens with. In `Ohne Syntheseweg` the boxes of `Analytik` and `Abfüllen` cannot be ticked, the form says `Analytik und Abfüllen gehören zu einer Stufe und können erst angelegt werden, wenn der Auftrag Stufen hat.` (`Analytik and Abfüllen belong to a stage and can only be added once the order has stages.`), and a posted `Analytik` or `Abfüllen` is ignored. Saving creates the ticked ones (Tasks of an order), `Analytik` with its default checklist and `Abfüllen` without an item. The new-order form offers a sub-dialog link `Neue Substanz` (`New substance`) to `/registry/substances/new/`, whose saved substance it selects, and chooses with `route` between `Mit Syntheseweg` (`With a route`, `sequence`), where it takes the sequence and the start step, and `Ohne Syntheseweg` (`Without a route`, `steps`), where it ignores a posted sequence and start step and creates the order without stages; a missing or unknown `route` is an error. A `sequence` in the query counts only when it names a usable sequence whose target is the queried substance, or any usable sequence when no substance is queried; it then fills in its target as the substance when none is queried. The form starts with `sequence` when the query's sequence counts, when the queried substance is the target of a usable sequence, or when the query names no substance, and with `steps` otherwise; given a substance that usable sequences make and no sequence that counts, it chooses the one of them with the lowest ID. In `sequence` mode an empty substance takes the sequence's target. While the substance has an article whose forecast gives a latest start (production-planning "Article forecast"), the new-order form names it under the planned start as `Spätester Start laut Prognose: <date>` (`Latest start by the forecast: <date>`).

In `sequence` mode the new-order form, and the edit form of a planned order with a sequence, offer the start step as a choice among the chosen sequence's steps, in order, each named `Stufe <n> · <procedure ID>` (`Stage <n> · <procedure ID>`) with its procedure's title. Step 1 and every step whose preceding step's product, its intermediate, has an open vessel holding anything, of any kind or source, are its feasible starts (production-planning "Starting from stock"), and only they can be chosen. A step after 1 that is a feasible start names its intermediate after `Zwischenprodukt vorrätig:` (`Intermediate in stock:`): its shown name, linking, in a new browser tab, to the intermediates list filtered to it, `/inventory/intermediates/?q=<name>&selected=<id>` (end-product-inventory "Stock categories"), when that list shows one of its vessels, and to the substance's page otherwise, followed by the amount its open vessels hold, per unit, and the number of their batches, `<n> Charge` or `<n> Chargen` (`<n> batch`, `<n> batches`). A step after 1 that is not names `Benötigt <name> – nicht vorrätig` (`Needs <name> – not in stock`), `<name>` its intermediate's shown name. Whenever the new-order form chooses a sequence and the query gives no start step that is a feasible start of it, it starts at the sequence's start from stock, its last feasible start, whether or not the substance has an article or a forecast; a queried start step that is a feasible start is kept. The browser's script shows the steps of the sequence chosen, starting another sequence chosen at that sequence's start from stock, and marks the steps before the chosen start `aus Bestand` (`from stock`). While a substance is chosen, the browser's script offers only the sequences that make it, and every usable sequence when none is. Under its heading the new-order form names its context: for a substance with an article, the article number and the substance's shown name, or the shown name alone for an article without a number, followed by `Reichweite <n> Tage` (`Runway <n> days`) and `Spätester Start <date>` (`Latest start <date>`) when the article's forecast gives them (production-planning "Article forecast"); for a sequence named without a substance, the sequence's ID and title; and nothing otherwise. When the database contains at least one lab-made substance (a substance having an article, or listed as a product of a non-withdrawn procedure entry of a non-withdrawn procedure, or having a `made` batch), the form marks lab-made substance options and offers a check box `Alle Substanzen anzeigen` (`Show all substances`): unchecked by default (checked by default when an initial or existing order substance is not lab-made), the browser's script narrows the substance picker to lab-made substances (and any currently selected substance), and checking it reveals all registered substances; the server accepts any registered substance regardless of the check box.

A save that creates an order with a sequence or changes its start step needs a start step that is a feasible start of the sequence, read again when saving; otherwise the form shows the error `Stufe <n> ist nicht wählbar: <name> ist nicht vorrätig.` (`Stage <n> cannot be chosen: <name> is not in stock.`) at the start step. Invalid input, among it a sequence missing in `sequence` mode, an unknown substance, a start date after today or after the order's end, on a save that plans the steps a sequence whose target is not the order's substance, a start step above the sequence's number of steps or a start step that is not a feasible start, a start step changed on an order with a stage done or a run naming a journal entry, and a withdrawn sequence, shows the form again with the errors beside their fields and saves nothing. A saved form leads to the order's page with the message `Auftrag <number> gespeichert.` (`Order <number> saved.`). The creating user becomes `created_by`. The new-order form fills in a substance's ID given as the GET parameter `substance`, a sequence's ID given as `sequence` and a start step given as `start_step`.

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
- **THEN** the new-order form has the planned start and no start date, end date, cancelled, failed or steps total, offers `Mit Syntheseweg` and `Ohne Syntheseweg` with `Mit Syntheseweg` chosen and the link `Neue Substanz`; neither edit form has the choice of `route`, a sequence choice, the steps total, the end date, cancelled, failed or the substance; the first has the planned start, the start step as a choice of steps and no start date, and links `Verwerfen`; the second has the start date, no planned start and no start step, and links `Verwerfen` and `Fehlgeschlagen`; and no form has steps done, report or QC list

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

### Requirement: Actions on tasks
For a signed-in user, the order's page SHALL offer state actions as POSTs to `/orders/<number>/stages/<id>/<action>/` and `/orders/<number>/tasks/<id>/<action>/`: `start` (`Beginnen`, `Start`) to `in_progress`, `wait` (`Warten`, `Wait`) to `waiting`, `done` (`Erledigt`, `Done`; on a stage `Stufe abschließen`, `Close stage`, and on a run `Ansatz abschließen`, `Close run`), `fail` (`Fehlgeschlagen`, `Failed`), `skip` (`Überspringen`, `Skip`) and `reopen` (`Wieder öffnen`, `Reopen`) to `open`, each where it changes the state; on a stage, all but `reopen` only on the current stage of a running order, `fail` not on a stage of a routine order, one with a sequence whose substance has an article (production-planning "Matching orders and articles"), whose stages are skipped rather than failed while runs fail and are repeated, `done` only once one of its runs is `done` and made a batch, and `reopen` only on the last finished stage of a running order; on a task, while the order is neither failed nor cancelled; and on a run, only while the order is planned or running, `start`, `done` and `fail` only while it names a journal entry. Each checklist item offers a toggle, likewise not on a failed or cancelled order, a POST to `/orders/<number>/checks/<id>/toggle/`. An action records the change in the history and returns to the page, or, from htmx, answers with the refreshed order outline. An action that does not apply changes nothing and answers with an error message. The stage actions leave runs, batches, withdrawals and journal entries as they are.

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

#### Scenario: Ticking from htmx
- **WHEN** a signed-in user posts the toggle of a checklist item with `HX-Request: true`
- **THEN** the answer holds the order's outline with the item ticked and the counts updated

#### Scenario: Labels of done
- **WHEN** a running order's current stage has a run that names `AE-1/9` and is `in_progress` and holds an `Analytik` that is `open`, and the stage's run made a batch and is then done, and a signed-in user requests the order's page each time
- **THEN** the first page offers `Ansatz abschließen` for the run and `Erledigt` for the `Analytik`, and the second offers `Stufe abschließen` for the stage
