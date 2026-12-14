## MODIFIED Requirements

### Requirement: Order record
An order SHALL hold:

- `number`, assigned when the order is created;
- `substance`, the substance it makes, a required substance of the registry (lab-registry "Substances"), shown as its name linking to its page (web-app "Substance links");
- `priority`, optional: `high` (`hoch`, `high`), `medium` (`mittel`, `medium`) or `low` (`niedrig`, `low`), an entered priority that takes precedence over the forecast, or none, the order then following the forecast (production-planning "Computed priority on orders"); none unless one is chosen when the order is created;
- `assignee`, an optional account;
- `planned_start`, an optional date the order is planned to start on, which may lie in the past or the future and changes neither the state nor any planning figure;
- `started` and `ended`, optional dates, neither after today; `ended` needs `started` and is not before it;
- `sequence`, an optional synthesis sequence (procedures "Procedure records");
- `start_step`, the step of its sequence the order starts at, from 1, and 1 for an order without a sequence: the steps before it are skipped, their product taken from stock (production-planning "Starting from stock"). A save that sets or changes `sequence` or changes `start_step` plans the steps anew, and then the sequence is usable (procedures "Procedure records"), its target is the order's substance and `start_step` is at most its number of steps; a save that changes the substance of an order with a sequence gives it the sequence's target. Other saves keep a plan whose sequence has since changed, whatever its target or number of steps now;
- its stages (`Stufe`, `Stage`), in order, each with its `position`, from 1; its `status` (Stage and task states), `open` when planned; `entry`, the scope entry it carries out, or none for a stage not written down as one; and `done_on`, the date it was done, or none. A stage is carried out by its runs (Tasks of an order), each written down in its own journal entry. A stage one of whose runs names a journal entry, has made a batch (end-product-inventory "Batches") or has taken a withdrawal (end-product-inventory "Vessels") is never removed, and the order's `sequence` is not set, changed or cleared, nor its `start_step` changed, while a run of one of its stages names a journal entry. A save may set, change or clear `sequence`, or change `start_step`, only while none of the order's stages is done and none of their runs has made a batch or taken a withdrawal. A save that would plan the stages anew is also refused while a stage is not `open`, or a stage or a task under it holds a task that is not `open` or a ticked checklist item; one that would remove a stage, while that stage is not `open`, or it or a task under it holds a task that is not `open` or a ticked checklist item; and one that would leave no stage, while a stage holds a checklist item or a task other than an empty run. An empty run is an `open` run without title, assignee or note that names no journal entry, made no batch, took no withdrawal and holds no task or checklist item. When it sets or changes either, the order's stages become one per step of the sequence from `start_step` on, in its order, each with that step's entry; when it clears it, they become plain stages, as many as the form's steps total (Order forms). A save that leaves `sequence` and `start_step` as they were leaves the stages' entries as they were, so an order keeps its stages after the sequence changes or is withdrawn. Without a sequence the stages carry no entry. Every stage a save adds gets one run;
- its tasks and checklists (Tasks of an order, Checklists). When the stages are planned anew or the last ones removed, the tasks and checklist items of each stage stay with the stage of the same position, and those of a stage that no longer exists go to the new last stage, except its empty runs, which are removed with it;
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
- **WHEN** the product of `SEQ-0001`'s first step has an open vessel holding something, a planned order of `Acetylsalicylic acid` follows `SEQ-0001` from step 1 with an open `Analytik` under its second step, and a signed-in user changes its start step to 2, then ticks an item of the `Analytik`'s checklist and changes the start step back to 1, and then, with the item unticked, posts `route` `steps` with the steps total empty
- **THEN** the first save leaves the order one step holding the `Analytik`; the second and the third are refused with an error and the order keeps its one step

#### Scenario: Cancelled outranks ended
- **WHEN** an order has an end date, an open `Bericht` and `cancelled` on
- **THEN** its state is cancelled and it needs no follow-up

#### Scenario: Steps from a sequence
- **WHEN** the demo data set is written and a signed-in user saves an order with the sequence `SEQ-0002` and the steps total 7
- **THEN** the order has two stages, the first carrying the entry of `OSDB-0004` and the second entry 1 of `OSDB-0009`, neither done, each holding one `open` run

#### Scenario: Empty runs go with their stage
- **WHEN** a planned order without a sequence has three stages, a journal entry is named by the run of its second stage, and a signed-in user saves it with the steps total 2, then with the steps total 1
- **THEN** the first save leaves two stages, the third removed with its run; the second is refused with an error and the order keeps its two stages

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
- **WHEN** a running order without a product batch has a run whose batch of an intermediate has a flask holding `300` mg, and a signed-in user posts the order's form with an end date
- **THEN** the form shows an error at the end date, the order stays running and the flask holds `300` mg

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

### Requirement: Order list
`/orders/` SHALL list orders in a table with the columns `Nr.`, `Produkt`, `Priorität`, `Bearbeitung`, `Beginn`, `Ende`, `Fortschritt`, `Charge`, `Bericht`, `QC-Liste` and `Status` (`No.`, `Product`, `Priority`, `Assignee`, `Started`, `Ended`, `Progress`, `Batch`, `Report`, `QC list`, `State`): the number linking to the order's page; the substance; the order's priority, entered, computed or by default, with its mark, as `production-planning` states under Computed priority on orders; the assignee's initials with the display name as title; the dates; the progress as `<done>/<steps>`, the numbers of its steps done and of its steps, and a `progress` element, empty without steps; the numbers of its product batches, joined by `, `; under `Bericht` and `QC-Liste` the order's order-level tasks of that kind: `ja` (`yes`) when it has some and all are done, `nein` (`no`) when one is not, and `–` when it has none, sorted by that text with `–` last in either direction; and the state as a badge with its label, followed by `Nacharbeit` (`Follow-up`) when the order needs it. Rows are ordered by that priority, high first, then by the order's slack, smallest first and orders without one last, then by state, running before planned before ended before cancelled, then by start date, earliest first and orders without one last, then by number. Above the table a line counts the orders: `<p> geplant · <r> in Arbeit · <f> Nacharbeit` (`<p> planned · <r> running · <f> follow-up`). There is no paging. A signed-in user sees a link `Neuer Auftrag` (`New order`).

The list filters with GET parameters in a form above it, and each filter keeps its value in the form:

- `state`: `active` (planned, running, and ended needing follow-up; the default), `planned`, `running`, `followup`, `ended`, `cancelled` or `all`;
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

#### Scenario: Entered over computed
- **WHEN** a planned order without an entered priority matches an article whose slack is 11 days, a planned order with the entered priority low matches the same article, a running order with the entered priority high matches no article, a planned order has the entered priority medium, and a test client requests `/orders/` and `/orders/?priority=high`
- **THEN** both list the first order with `hoch` and `berechnet` and the second, in the first, with `niedrig` and `manuell`; the first lists the first order before the order of medium priority, and the second lists the first and third orders and neither of the others

### Requirement: Order forms
`/orders/new/` SHALL create an order and `/orders/<number>/edit/` change one, for a signed-in user. Both forms hold the substance, chosen as the inventory forms choose it (end-product-inventory "Inventory forms"), priority, assignee (every account, shown as initials and display name, or none), sequence, a choice of the usable sequences (procedures "Procedure records"), by ID and title, or none, keeping a sequence the order already has that is no longer usable, start step (`Beginn ab Stufe`, `Start at step`) and note. The new-order form also holds the planned start (`Geplanter Beginn`, `Planned start`) and no start date. The edit form holds the planned start while the order is planned and the start date once it is not, the start step as a whole number, 1 when left empty and ignored without a sequence, the steps total, the end date, cancelled and failed. The priority field offers `automatisch` (`automatic`), no entered priority (Order record), which the new-order form starts with, and `hoch`, `mittel` and `niedrig`, and carries the help text `Automatisch folgt der Prognose; eine Wahl hat Vorrang.` (`Automatic follows the forecast; a choice takes precedence.`). The new-order form offers default tasks as boxes, `defaults`: `Analytik` under the run of the last stage, `Abfüllen` under the last stage, `Bericht` and `QC-Liste` at the order level, each ticked, but `Abfüllen` and `QC-Liste` only when the substance has an article. The boxes follow the substance the form opens with. In `Ohne Syntheseweg` the boxes of `Analytik` and `Abfüllen` cannot be ticked, the form says `Analytik und Abfüllen gehören zu einer Stufe und können erst angelegt werden, wenn der Auftrag Stufen hat.` (`Analytik and Abfüllen belong to a stage and can only be added once the order has stages.`), and a posted `Analytik` or `Abfüllen` is ignored. Saving creates the ticked ones (Tasks of an order), `Analytik` with its default checklist and `Abfüllen` without an item. The new-order form offers a sub-dialog link `Neue Substanz` (`New substance`) to `/registry/substances/new/`, whose saved substance it selects, and chooses with `route` between `Mit Syntheseweg` (`With a route`, `sequence`), where it takes the sequence and the start step, and `Ohne Syntheseweg` (`Without a route`, `steps`), where it ignores a posted sequence and start step and creates the order without stages; a missing or unknown `route` is an error. A `sequence` in the query counts only when it names a usable sequence whose target is the queried substance, or any usable sequence when no substance is queried; it then fills in its target as the substance when none is queried. The form starts with `sequence` when the query's sequence counts, when the queried substance is the target of a usable sequence, or when the query names no substance, and with `steps` otherwise; given a substance that usable sequences make and no sequence that counts, it chooses the one of them with the lowest ID. In `sequence` mode an empty substance takes the sequence's target. While the substance has an article whose forecast gives a latest start (production-planning "Article forecast"), the new-order form names it under the planned start as `Spätester Start laut Prognose: <date>` (`Latest start by the forecast: <date>`).

In `sequence` mode the new-order form offers the start step as a choice among the chosen sequence's steps, in order, each named `Stufe <n> · <procedure ID>` (`Stage <n> · <procedure ID>`) with its procedure's title. Step 1 and every step whose preceding step's product, its intermediate, has an open vessel holding anything, of any kind or source, are its feasible starts (production-planning "Starting from stock"), and only they can be chosen. A step after 1 that is a feasible start names its intermediate after `Zwischenprodukt vorrätig:` (`Intermediate in stock:`): its shown name, linking, in a new browser tab, to the intermediates list filtered to it, `/inventory/intermediates/?q=<name>&selected=<id>` (end-product-inventory "Stock categories"), when that list shows one of its vessels, and to the substance's page otherwise, followed by the amount its open vessels hold, per unit, and the number of their batches, `<n> Charge` or `<n> Chargen` (`<n> batch`, `<n> batches`). A step after 1 that is not names `Benötigt <name> – nicht vorrätig` (`Needs <name> – not in stock`), `<name>` its intermediate's shown name. Whenever the form chooses a sequence and the query gives no start step that is a feasible start of it, it starts at the sequence's start from stock, its last feasible start, whether or not the substance has an article or a forecast; a queried start step that is a feasible start is kept. The browser's script shows the steps of the sequence chosen, starting another sequence chosen at that sequence's start from stock, and marks the steps before the chosen start `aus Bestand` (`from stock`). While a substance is chosen, the browser's script offers only the sequences that make it, and every usable sequence when none is. Under its heading the new-order form names its context: for a substance with an article, the article number and the substance's shown name, or the shown name alone for an article without a number, followed by `Reichweite <n> Tage` (`Runway <n> days`) and `Spätester Start <date>` (`Latest start <date>`) when the article's forecast gives them (production-planning "Article forecast"); for a sequence named without a substance, the sequence's ID and title; and nothing otherwise. When the database contains at least one lab-made substance (a substance having an article, or listed as a product of a non-withdrawn procedure entry of a non-withdrawn procedure, or having a `made` batch), the form marks lab-made substance options and offers a check box `Alle Substanzen anzeigen` (`Show all substances`): unchecked by default (checked by default when an initial or existing order substance is not lab-made), the browser's script narrows the substance picker to lab-made substances (and any currently selected substance), and checking it reveals all registered substances; the server accepts any registered substance regardless of the check box.

A save through either form that sets or changes the sequence or changes the start step needs a start step that is a feasible start of the sequence, read again when saving; otherwise the form shows the error `Stufe <n> ist nicht wählbar: <name> ist nicht vorrätig.` (`Stage <n> cannot be chosen: <name> is not in stock.`) at the start step. The edit form's steps total sets the number of steps of an order without a sequence: steps are added, not done, or the last ones removed, and an empty total removes them all; with a sequence the field is ignored and the form shows the number of the order's steps. Invalid input, among it a sequence missing in `sequence` mode, an end date on an order that has not failed without a product batch, an unknown substance, an end without a start or before it, a steps total that would remove a step that is not `open` or holds recorded work, on a save that plans the steps anew a sequence whose target is not the order's substance, a start step above the sequence's number of steps or a start step that is not a feasible start, a substance changed on an order with a sequence to another than the sequence's target, a substance changed on an order one of whose runs made a batch, a sequence set, changed or cleared or a start step changed on an order with a stage done or a run naming a journal entry, a steps total that would remove a stage one of whose runs names a journal entry, made a batch or took a withdrawal, a withdrawn sequence the order did not have, and a save that closes the order to `ended` while one of its flasks holds a large rest (Order record), shows the form again with the errors beside their fields and saves nothing. A save that closes the order to `failed` or `cancelled` (Order record) while one of its flasks holds anything shows the form again with a warning naming the resulting state and each such flask with its amount, and the hidden confirmation `confirm_flasks` of the order, the resulting state and those flasks and amounts; posting the form again with it saves the order and disposes of those rests. A confirmation that no longer matches shows the warning again, with a fresh confirmation, and saves nothing; none is needed once no flask holds anything. Errors at the fields come first: a form with one shows them and no warning. A saved form leads to the order's page with the message `Auftrag <number> gespeichert.` (`Order <number> saved.`). The creating user becomes `created_by`. The new-order form fills in a substance's ID given as the GET parameter `substance`, a sequence's ID given as `sequence` and a start step given as `start_step`.

#### Scenario: Creating an order
- **WHEN** user `KL` posts the substance `(E)-Cinnamic acid`, `route` `steps`, priority `high`, assignee `AE` and the planned start of the day after tomorrow to `/orders/new/`
- **THEN** a planned order `P-<n>` without stages exists with `created_by` `KL`, the entered priority high, that planned start and no start date, and the response redirects to its page, which shows the message and `(E)-Zimtsäure`

#### Scenario: Automatic priority
- **WHEN** a signed-in user posts the new-order form with the substance `(E)-Cinnamic acid`, `route` `steps` and the priority `automatisch`
- **THEN** the order has no entered priority

#### Scenario: End before start
- **WHEN** a signed-in user posts the edit form of an order started 2026-11-05 and ended 2026-11-04
- **THEN** the form shows again with an error at the end date, and nothing is saved

#### Scenario: Substance from the query
- **WHEN** a signed-in user requests `/orders/new/?substance=<id>`, `<id>` the ID of `(E)-Cinnamic acid`
- **THEN** the form's substance field holds `(E)-Cinnamic acid`

#### Scenario: Steps by hand
- **WHEN** a signed-in user creates an order with `route` `steps`, saves its edit form with the steps total 3, starts it, posts `skip` for its first stage on 2026-11-05, and, once the run of its second stage is done and made a batch, `done` for its second stage on 2026-11-06
- **THEN** the order has three stages without entries, each holding one run, the first skipped and the second done on 2026-11-06

#### Scenario: A sequence with work done
- **WHEN** an order follows `SEQ-0002` with its first step done, and a signed-in user posts it with the sequence `SEQ-0001`
- **THEN** the form shows again with an error at the sequence, and the order keeps its steps

#### Scenario: A withdrawn entry
- **WHEN** an order follows `SEQ-0002`, entry 1 of `OSDB-0009` is withdrawn and a new entry with other substances is added, and a test client requests the order's page
- **THEN** the second step shows `OSDB-0009` with the old entry's signature and the mark `zurückgezogen`, and no `Eintrag 1`

#### Scenario: A journal entry holds the steps
- **WHEN** the run of the second stage of an order without a sequence names the journal entry `AE-1/9` and a signed-in user saves the order with the steps total 1
- **THEN** the form shows an error at the steps total and the order keeps its two stages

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

#### Scenario: Substance chosen in the order form
- **WHEN** the demo data set is written and a signed-in user requests the new-order form
- **THEN** its substance choice offers `(E)-Cinnamic acid` as `(E)-Zimtsäure · CH-0012 · ID <id>`, `<id>` its ID, and a post naming `no-such-substance` shows an error at the substance

#### Scenario: Lab-made substance filter and show-all toggle
- **WHEN** the database holds a lab-made substance `(E)-Cinnamic acid` (with an article) and a commercial substance `Benzaldehyde` (in `reagents` with no article, made batch, or procedure product), and a signed-in user requests `/orders/new/` and `/orders/new/?substance=<id>`, `<id>` the ID of `Benzaldehyde`
- **THEN** the first form marks `(E)-Cinnamic acid` as lab-made and `Benzaldehyde` not, offers `Alle Substanzen anzeigen` unchecked, and lets the script hide `Benzaldehyde` until checked; the second form offers `Alle Substanzen anzeigen` checked with `Benzaldehyde` selected; and posting `Benzaldehyde` with `route` `steps` creates the order

#### Scenario: Cancelling disposes after a confirmation
- **WHEN** a running order's intermediate flask holds `300` mg of a yield of `300` mg, and a signed-in user posts the order's edit form with `cancelled`, then posts it again with the confirmation it shows
- **THEN** the first shows the form again with a warning naming the flask and `300 mg`, the order stays running and the flask holds `300` mg; the second cancels the order, and the flask's newest movement is a `disposal` of `300` mg with the note `Auftrag <number> verworfen`

#### Scenario: An end date blocked by a large rest
- **WHEN** a running order of `(E)-Cinnamic acid` has a product batch whose flask holds `0,5` g of a yield of `2` g, and a signed-in user posts the order's edit form with an end date
- **THEN** the form shows an error at the end date, and the order stays running

#### Scenario: Both flags at once
- **WHEN** a running order's intermediate flask holds `300` mg, and a signed-in user posts the order's edit form with `cancelled`, `failed` and an end date, then again with the confirmation it shows
- **THEN** the warning names the resulting state cancelled, and the second post cancels the order and disposes of `300` mg with the note `Auftrag <number> verworfen`

#### Scenario: A stale confirmation on the form
- **WHEN** the edit form warned that cancelling an order disposes of its flask with `300` mg, another user then transfers all of it into a stored vessel, and the form is posted with that confirmation
- **THEN** the order is cancelled and no `disposal` is booked

#### Scenario: Only what a new order needs
- **WHEN** a signed-in user requests `/orders/new/`, the edit form of a planned order and the edit form of a running order
- **THEN** the new-order form has the planned start and no start date, end date, cancelled, failed or steps total, offers `Mit Syntheseweg` and `Ohne Syntheseweg` with `Mit Syntheseweg` chosen and the link `Neue Substanz`; the edit forms have the steps total, end date, cancelled and failed but not the choice of `route`, the first the planned start and no start date, the second the start date and no planned start; and no form has steps done, report or QC list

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
- its steps, when it has any, in a table with the columns `Stufe`, `Vorschrift` and `Erledigt` (`Step`, `Procedure`, `Done`): the step's position; its procedure as the order page shows it: the ID linking to the procedure's page, followed for an entry of a general procedure that is not withdrawn by `Eintrag <n>`, and for a withdrawn entry by the entry's signature and the mark `zurückgezogen`; or empty for a step without an entry; and the date the step was done, or empty;
- a link `Auftragsseite öffnen` (`Open order page`) to the order's page.

For a signed-in user the details also link `Bearbeiten` (`Edit`) to the order's edit form. The details endpoint answers only GET, other methods with 405, and its path is never read as an order action.

#### Scenario: Details of an order
- **WHEN** the demo data set is written and a test client requests the order list with `state=all` and `selected` naming an order with the sequence `SEQ-0002` whose first step was done on 2026-11-03
- **THEN** `#item-detail` is headed by the order's number and product, linking to its page, and lists its steps with `OSDB-0004` done on `03.11.2026` and `OSDB-0009` with `Eintrag 1`, each linking to its procedure's page, and links `Auftragsseite öffnen`, and no `Bearbeiten` for a visitor

#### Scenario: Details are not an action
- **WHEN** a signed-in user requests `/orders/<number>/detail/` with `HX-Request: true`, and posts to it
- **THEN** the first answers 200 with the order's `#item-detail`, and the second answers 405 and leaves the order unchanged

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

### Requirement: Orders in the admin
The admin SHALL list orders and accounts for staff, with search by number, the substance's names, and the numbers of its batches, and the change history of each order. Its priority column and filter show the entered priority (Order record), `–` for none, not the computed one. Deleting an order in the admin does not free its number. An order's `sequence`, `start_step` and steps are read-only there, since only the order forms plan steps, and its history shows past versions without restoring one (a post answers 403), and a substance changed there on an order with a sequence to another than the sequence's target, or on an order one of whose runs made a batch, is refused, as the forms refuse it.

#### Scenario: Admin list
- **WHEN** a staff user requests `/admin/tasks/order/`
- **THEN** the page lists the orders by number

#### Scenario: The plan read-only in the admin
- **WHEN** a staff user opens the admin's change page of an order with a sequence, and posts it with the substance `(E)-Cinnamic acid`
- **THEN** the sequence and the start step show read-only, the page shows an error, and the order keeps its substance
