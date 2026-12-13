## MODIFIED Requirements

### Requirement: Demo inventory
The data set SHALL open the inventory on the opening day `O`, `D` less 400 days, and hold:

- items of the articles of the substances that have an article number in the demo registry, among them `CH-0001`, `CH-0002`, `CH-0010`, `CH-0012`, `CH-0013` and `CH-0016`; and `NV-0007`, the article of the substance `New compound 7`, `Neuverbindung 7` (`New compound 7`), which the demo registry adds. At least one article has three sizes, and the sizes use the units `mg`, `g` and `umol`;
- one item of the substance `1-Phenylethanol`, whose article has no article number, opened after `O`, filled 89 days before `D` from the flask of the product batch of its order, which ends after that filling, and never delivered;
- sizes that planning leaves out: `CH-0012` in 1 g, `discontinued`, and `CH-0010` in 25 g, `not_needed`, each set aside after its opening count and never delivered; and `CH-0001` in 250 mg, whose consumption is entered for the four quarters from the eighth to the fifth before the quarter of `O` and is none since;
- `CH-0013` in 1 g, opened 60 days before `D`, with a delivery of one container every 15 days from then on;
- each item's opening count, dated `O`, or later for a size added afterwards, of unknown batch, and a place, a box of a compartment of a storage location, the sizes of an article in one compartment;
- for the items that have them, entered consumption for each of the seven quarters from the eighth before the quarter of `O` to the second before it, and for `CH-0001` in 250 mg for the four from the eighth to the fifth, entered in the 30 days from `O`;
- every delivery line naming a batch of its item's substance;
- historical delivery notes, each to one recipient and dated a Friday from the first day of the quarter before that of `O` to the day before `O`, at most one to a recipient in a calendar week, none dated before a delivery it records, entered in the 30 days from `O`, and a copy of one of them, entered a second time and later reversed with a note;
- every delivery from `O` on booked as an open delivery to a recipient on the day it was made (end-product-inventory "Open deliveries"), or for own use, deliveries for own use of at least two items among them, deliveries from containers of unknown batch among them, so that the data set holds assignments (end-product-inventory "Stock by batch");
- current delivery notes from `O` on, each made on a Friday for one recipient from every open delivery of that recipient made before that Friday, at most one to a recipient in a calendar week, some with several lines, and some Fridays with notes to two or more recipients; and, on `D`, at least one open delivery, every one booked after the newest current note was made;
- on the day `D`, an item holding containers of two batches, and an item holding containers of unknown batch;
- every delivery note numbered `LS-<year>-<nnn>`, where `<year>` is the year of its date and `<nnn>` counts the notes of that year in the order of their dates, then of their recipients regardless of case, from `001`;
- one delivery reversed with a note after a note collected it, and one correction with a note;
- batches and vessels: made batches recorded from runs, each naming its run's journal entry where the run names one; made batches recorded without a run of two kinds: some each with its number, the date it was made and a stored vessel with a location, and others with their number alone and no vessel, the batches printed on old containers, among them one of every substance with delivered items that no order makes; a batch of `NV-0007` with a vessel in `umol`; a batch bought from a supplier, with the supplier's article number and batch; and an open vessel of a made batch of a substance that has no article;
- fillings, each from a vessel and naming its movement; one vessel used up, one corrected with a note, and one transfer from a flask into a stored vessel;
- on `D`, an open vessel of every substance that a demo procedure starts from or that the demo procedures lists among a procedure's reagents, each reagent with its amount as the procedure states it, so that a reagent measured by volume is a liquid: of a bought batch, with its supplier, the supplier's article number and the supplier's batch, for a substance that no sample makes; of a made or a bought batch for one that a sample makes;
- on `D`, an open vessel of a bought batch of every commercial chemical of the demo registry that no sample names, some substances with two or more vessels in different locations;
- among the open vessels of bought batches on `D`, opened ones, each with the day it was opened, and sealed ones, some substances with one of each;
- on `D`, open vessels of made batches of several substances that have no article;
- vessels of liquids and solvents entered by mass, in `g`.

#### Scenario: Item list
- **WHEN** the data set is written as of `D` and a test client requests `/inventory/end-products/`
- **THEN** the list shows the article number of every substance of the demo registry that has one, the name of each item linking to its article's page, `Neuverbindung 7` among them, and the item `1-Phenylethanol` without an article number after the other items of its category

#### Scenario: Levels on any seeding day
- **WHEN** the data set is written, each time into an empty database, as of 2026-01-01, 2026-02-14, 2026-03-31, 2026-11-07 and 2028-02-29, and a test client requests `/inventory/end-products/` on that day
- **THEN** on each day the list has stock cells with each of the classes `level-out`, `level-critical`, `level-low`, `level-watch`, `level-ok`, `level-undelivered` and `level-dormant`

#### Scenario: Notes
- **WHEN** the data set is written as of `D` and a test client requests the delivery list
- **THEN** it lists notes numbered `LS-<year>-<nnn>`, historical notes among them, one historical note shown as reversed, and one current note shown as reversed or partly reversed

#### Scenario: New positions
- **WHEN** the data set is written as of 2026-11-07 and a test client requests `/inventory/end-products/`
- **THEN** the items `1-Phenylethanol` and `CH-0013` of 1 g are marked `neu` and no other item is, and the means of `CH-0013` of 1 g are projected

#### Scenario: Containers by batch
- **WHEN** the data set is written as of `D` and a test client requests the pages of the items
- **THEN** one page lists containers of two batches, one lists `unbekannt` among its containers by batch, and one ledger holds an assignment

#### Scenario: Opened and sealed bottles
- **WHEN** the data set is written as of `D`
- **THEN** among the open vessels of bought batches some have an `opened_on` no later than `D` and some are sealed, at least one substance has one of each, and no vessel of a made batch has an `opened_on`

#### Scenario: Weekly notes
- **WHEN** the data set is written as of `D`
- **THEN** every delivery note but the reversed historical copy is dated a Friday, no two of them to one recipient fall in one calendar week, one Friday has notes to two recipients, no note is dated before a delivery it records or collected, the open-delivery list lists at least one delivery, each booked after the newest current note was made, and the data set holds deliveries for own use of two items, none of them named by a note

### Requirement: Demo notebooks
The data set SHALL register the notebooks `AE-1` of `klehmann`, `AE-2` of `aschmidt`, `CE-1` of `jkoch` and `CE-3` of `mwolf`, with no note, on `O` and made by `klehmann`, as the demo registry lists them. The procedures the demo procedures lists name the entries their notebook gives, and the done run of the first stage of the running order of `SEQ-0002` names the entry `CE-3/2`.

#### Scenario: Notebooks of the demo
- **WHEN** the demo data set is written
- **THEN** the notebooks are those the demo registry lists, and the notebook `CE-3` has the entries 1, named by `OSDB-0009`, and 2, named by that run

### Requirement: Demo orders and parameters
The data set SHALL hold orders for the articles of the demo inventory and for its item without an article number, each checked by the order's own validation before every save, as a form's would be, and numbered in the order they were created:

- orders in each state: planned, running, ended with a done `Bericht` and `QC-Liste`, ended needing follow-up with an open one, failed, and cancelled; on `D` the order list's default filter counts at least two planned, three running and two follow-up orders;
- at least three ended orders matching `CH-0012`, so that its synthesis time is `längste der letzten 3 Synthesen`;
- orders of the sequences `SEQ-0001`, of the substance of `CH-0010`, and `SEQ-0002`, of the substance of `CH-0002`, each with one stage per step of its sequence from the one it starts at (task-tracker "Order record"); a run of the first stage of an ended order of `SEQ-0001` made a batch of salicylic acid, stored in a vessel, from which the planned order of `SEQ-0001` starts at its second step; one of them running with the first of its two stages done, whose run made a batch of its intermediate whose flask was withdrawn in part into the run of its second stage;
- one order without an assignee;
- a running order with an `Analytik` whose checklist is half ticked and an `Abfüllen` under its last stage;
- a running order following a sequence of at least three steps, with its first two stages done, the run of each naming a journal entry and having made a batch of its intermediate stored in a vessel, and its first stage holding before that run a `failed` run with its own journal entry and a batch too small to go on with;
- an ended order of `1-Phenylethanol`, whose article has no article number, with its product batch;
- every other ended order that has not failed with a product batch recorded from a run of its last stage, so that each such order lists its batches and each batch its order;
- no flask of an order that is ended, failed or cancelled holding an amount.

The planning parameters are stored, created with `target_days` 180 more than a year before `D` and changed to 365 since, every other value the default.

#### Scenario: Order list
- **WHEN** the data set is written as of `D` and a test client requests `/orders/` and `/orders/?state=all`
- **THEN** the first counts at least 2 planned, 3 running and 2 follow-up orders, and the second shows each of the states `Geplant`, `In Arbeit`, `Abgeschlossen` and `Verworfen`

#### Scenario: Parameters with a history
- **WHEN** the data set is written and a test reads the stored planning parameters
- **THEN** their `target_days` is 365, every other value is its default, and their history lists a change of `target_days` from 180 to 365

#### Scenario: Ended orders have their batches
- **WHEN** the data set is written as of `D`
- **THEN** every ended order that has not failed has a product batch, one order is failed and has none, one batch was made by a run and its flask has a withdrawal into a run of another stage of the same order, one stage holds two runs, a `failed` one and a `done` one, each with its own journal entry and batch, and no flask of an order that is ended, failed or cancelled holds an amount

#### Scenario: A demo order from stock
- **WHEN** the demo data set is written and a test client requests the page of the planned order of `SEQ-0001`
- **THEN** it shows `SEQ-0001 ab Stufe 2` and one stage, of `OSDB-0002`, and an open vessel of `Salicylic acid` belongs to a batch whose page names a run of the first stage of an ended order of `SEQ-0001` as the run that made it
