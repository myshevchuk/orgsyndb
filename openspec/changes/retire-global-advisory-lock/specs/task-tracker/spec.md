## MODIFIED Requirements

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

#### Scenario: The database keeps the order's dates and flags consistent
- **WHEN** a test writes, bypassing validation, an order that is both cancelled and failed, one with an end date and no start, and one that ends before it starts
- **THEN** the database refuses each write and the stored order is unchanged

#### Scenario: The admin refuses an order both cancelled and failed
- **WHEN** a staff user saves, in the admin, a running order with both `cancelled` and `failed` checked
- **THEN** the admin shows an error and the stored order is unchanged
