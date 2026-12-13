# lab-demo Specification

## Purpose
Fill a test deployment's lab database with the records of an invented lab, dated back from the day it is seeded: the demo accounts, inventory, tasks and planning parameters, written through the application's own write paths by `manage.py demo_data`, only with `ORGSYNDB_DEMO` set, and marked so that every page of a demo database says its records are invented.
## Requirements
### Requirement: Demo database
A database SHALL be a demo database when it holds the demo mark, which the demo data set writes with the day `D` it was seeded as of. On a demo database, every page of the application but the admin's shows once a `p` with the class `lab-demo` and the text `Demo: Alle Einträge sind erfunden (Stand: <D>).` (`Demo: All records are invented (as of <D>).`), `<D>` in the date format of the interface language. Its sign-in page shows, below the form, an element with the class `lab-demo-accounts` listing the user names of the demo accounts that can sign in (Demo accounts), each with its display name, and the text `Passwort für alle: demo` (`Password for all: demo`). A database without the mark shows neither, whatever `ORGSYNDB_DEMO` says.

#### Scenario: Banner
- **WHEN** the data set is written as of 2026-11-07 and a test client requests `/orders/`, `/planning/`, `/inventory/end-products/` and `/admin/login/`
- **THEN** the first three show `Demo: Alle Einträge sind erfunden (Stand: 07.11.2026).` once, and the admin's page does not

#### Scenario: Sign-in note
- **WHEN** the data set is written and a test client requests `/accounts/login/`
- **THEN** below the form it lists `klehmann`, `tbauer`, `aschmidt` and `jkoch` with their display names and the text `Passwort für alle: demo`, and does not list `mwolf`

#### Scenario: Not a demo database
- **WHEN** `ORGSYNDB_DEMO` is true, the database holds an account and an order but no demo mark, and a test client requests `/orders/` and `/accounts/login/`
- **THEN** neither page has an element with the class `lab-demo` or `lab-demo-accounts`

### Requirement: Demo data command
`manage.py demo_data` SHALL write the demo data set as of today in `Europe/Berlin`, `D`, into the database, all in one transaction, so that a failure leaves the database as it was, its records, histories and order counter included. Lab records are accounts, notebooks with their entries, substances, vocabulary terms, articles, orders, items, delivery notes, batches with their vessels, entered consumption values, stored planning parameters, procedures with their revisions, revision authors, reagents and scope entries, sequences with their steps (procedures "Procedure records"), change-history records and the demo mark. The command writes only with `ORGSYNDB_DEMO` true:

- without options, it exits 1 with a message and changes nothing when `ORGSYNDB_DEMO` is not true, the message naming `ORGSYNDB_DEMO`, or when the database holds lab records, the message naming `--replace`;
- `--replace` deletes every lab record, with the movements, lines and change histories that belong to them, sets the order counter to zero and writes the data set, when the database is a demo database or holds no lab records. On any other database it exits 1 with a message saying it replaces only a demo database, and changes nothing; when `ORGSYNDB_DEMO` is not true, it exits 1 as above;
- `--if-empty` writes the data set when `ORGSYNDB_DEMO` is true and the database holds no lab records, and otherwise exits 0, saying why, without changing anything.

`--replace` and `--if-empty` together are refused as a usage error, changing nothing. After the accounts, as the data set's first changes, on `O` and made by `klehmann` (Recorded past), the command writes the demo registry, the substances and vocabulary terms the module the demo registry lists, each term with its labels and parent and each substance with its fields, terms and structure, and registers the demo notebooks (Demo notebooks). Then, on `O`, it writes the procedures the module the demo procedures lists, each with its scope entries and its revision 1, a draft, holding its title, scale, working time, inert atmosphere, authors, German sections and reagents, and the sequences with their steps, none withdrawn, each through the model's own validation. On success it prints how many accounts, substances, items, delivery notes and orders it wrote.

#### Scenario: Flag off
- **WHEN** `ORGSYNDB_DEMO` is unset and `demo_data` runs once without options and once with `--replace` on an empty database
- **THEN** both exit 1 with a message naming `ORGSYNDB_DEMO`, and the database stays empty

#### Scenario: Records present
- **WHEN** `ORGSYNDB_DEMO` is true, the database holds one account, and `demo_data` runs without options
- **THEN** it exits 1 with a message naming `--replace`, and that account is the only record

#### Scenario: Real records are not replaced
- **WHEN** `ORGSYNDB_DEMO` is true, the database holds an account `kl` and an order by it and no demo mark, and `demo_data --replace` runs
- **THEN** it exits 1, and `kl` and its order are the only records

#### Scenario: Replace a demo database
- **WHEN** `ORGSYNDB_DEMO` is true, the data set was written, a test then adds an account `kl` and an order by it, and `demo_data --replace` runs
- **THEN** `kl` and its order no longer exist, the five demo accounts do, and the order first created by the data set is `P-001`

#### Scenario: At start
- **WHEN** `demo_data --if-empty` runs with `ORGSYNDB_DEMO` unset on an empty database, with it true on a database holding one account, and with it true on an empty database
- **THEN** each exits 0, the first two change nothing, and the third writes the data set

#### Scenario: Failure changes nothing
- **WHEN** `ORGSYNDB_DEMO` is true and writing the data set fails partway, once on an empty database and once under `--replace` on a demo database
- **THEN** the command exits 1 each time, the first database is empty, and the second holds the records, histories and order counter it held before

#### Scenario: Options together
- **WHEN** `demo_data --replace --if-empty` runs
- **THEN** it is refused as a usage error and the database is unchanged

#### Scenario: The data set's procedures
- **WHEN** `ORGSYNDB_DEMO` is true and `demo_data` runs on an empty database
- **THEN** it exits 0, and every procedure the demo procedures lists exists with its journal entry and scope entries, each entry with its signature, substrates and products with their yields, and with revision 1, a draft, holding its title, authors, reagents in order with their amounts, units and notes, and its sections, its summary and procedure sections not empty; `OSDB-0004`'s revision has the scale `10 mmol`, the working time 6 h and inert atmosphere, its first reagent is `4′-Bromoacetophenone`, `1.99 g`, with the note `im Mörser fein gepulvert`, showing `10,0` mmol and equivalents `1,0`; `OSDB-0001`'s first reagent is `Methyl salicylate`, `7.61 g`, with the note `6,48 mL`; and `OSDB-0009`'s fourth reagent is `Ethyl acetate` with no amount and the note `2 × 30 mL und etwas zum Umkristallisieren und für DC`, and every sequence with its target and steps, none withdrawn: 30 procedures, 32 scope entries, 6 sequences and 18 steps

#### Scenario: Replacing removes other procedures
- **WHEN** the demo data set is written, a test adds a procedure `OSDB-0099`, and `demo_data --replace` runs with `ORGSYNDB_DEMO` true
- **THEN** it exits 0 and no procedure or sequence remains that the demo procedures lacks

### Requirement: Demo accounts
The data set SHALL hold five accounts:

| User name  | Name           | Initials | Account                    |
|------------|----------------|----------|----------------------------|
| `klehmann` | Katrin Lehmann | `KL`     | superuser and staff        |
| `tbauer`   | Tobias Bauer   | `TB`     |                            |
| `aschmidt` | Anna Schmidt   | `AS`     |                            |
| `jkoch`    | Jonas Koch     | `JK`     |                            |
| `mwolf`    | Miriam Wolf    | `MW`     | without a usable password  |

Each account has, whenever the data set is written, the primary key of its row in this table, `1` for `klehmann` to `5` for `mwolf`, also after `--replace`; an account created after the data set takes a key above them. Every account but `mwolf` has the password `demo` and the email address `<user name>@example.org`; `mwolf` has none. `mwolf` is named on records made more than a year before `D` and on none made later.

#### Scenario: Signing in
- **WHEN** the data set is written and a test client signs in as `tbauer`, as `klehmann` and as `mwolf`, each with the password `demo`
- **THEN** the first two succeed and `klehmann` reaches `/admin/`, and the third fails

#### Scenario: Email addresses
- **WHEN** the data set is written
- **THEN** `tbauer`'s address is `tbauer@example.org` and `mwolf` has none

#### Scenario: Keys that survive a replace
- **WHEN** the data set is written, a test adds an account `kl`, and `demo_data --replace` runs, and then a test adds an account `tb`
- **THEN** after each write `klehmann` has the primary key 1 and `mwolf` 5, and `tb` has a primary key above 5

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

### Requirement: Demo planning
On `D`, under the data set's parameters, the planning list SHALL show without `all=1`, among others, the articles `CH-0012`, `CH-0013`, `CH-0010`, `CH-0016` and `NV-0007`:

- `CH-0012` with priority high and a running order marked `verspätet`, its figures from the demand-event model;
- `CH-0013` with priority high, no order, and `Synthese planen`;
- `CH-0010` with priority medium, a planned order of `SEQ-0001`, and no `Synthese planen`;
- `CH-0016` with priority low and `Abfüllen` for one of its sizes;
- `NV-0007` with `Bulk prüfen` and no `Synthese planen`.

With `all=1` it also shows `CH-0001`, with priority low and its figures marked `grob`, and `CH-0002`, with priority low and a running order not marked late; it never shows `CH-0001` or `CH-0002` without `all=1`. The item without an article number has no forecast; its item page shows `Kein Verbrauch, keine Prognose.`

#### Scenario: Any seeding day
- **WHEN** the data set is written, each time into an empty database, as of 2026-01-01, 2026-02-14, 2026-03-31, 2026-11-07 and 2028-02-29, and a test client requests `/planning/` and `/planning/?all=1` on that day
- **THEN** on each day both lists show the articles, priorities, orders and actions this requirement names, and the list without `all=1` shows neither `CH-0001` nor `CH-0002`

### Requirement: Recorded past
The data set SHALL be written as a sequence of changes, each made at its own moment: a day from `O` to `D` and a time between 08:00 and 18:00 in `Europe/Berlin`, the moments rising in the order the changes are made. Each change is made with the application's clock at its moment, so that every time a change stamps, a movement's `booked_at`, a delivery note's or order's `created_at`, an entered value's `entered_at` and a change-history record's time, is that moment, and each history record names the account that made the change. A movement is dated the day it is made, and an order's start or end never lies after the day of the change that sets it. The dates and quarters records name may lie before `O`: historical notes and entered consumption describe the time before the inventory, and are entered in its first 30 days. An item's movements, newest first, are therefore in descending order of date, and order numbers ascend with `created_at`. An order's history holds its creation and each later change of its dates, steps or flags at the moment it was made.

#### Scenario: Item history
- **WHEN** the data set is written as of `D` and a test client requests the page of an item opened on `O`
- **THEN** its oldest movement is the opening count, dated `O`, its movements are in descending order of date, and its history's creation entry is dated `O`

#### Scenario: Order history
- **WHEN** the data set is written as of `D` and a test reads the history of the running order of `CH-0012`
- **THEN** it holds the order's creation and a later change setting `started`, the first dated before the second, the second on the order's start date

#### Scenario: Times within the inventory's life
- **WHEN** the data set is written as of `D`
- **THEN** every `booked_at`, `created_at`, `entered_at` and change-history time lies from `O` to `D`, and every movement's date and order's start and end lies on or before `D`

### Requirement: Language of the demo texts
The data set's free texts and notes SHALL be written in the interface language, `ORGSYNDB_LANGUAGE` (web-app "Interface language"). Its article categories, recipients, suppliers and storage places (end-product-inventory "Article categories", "Recipients and suppliers", "Storage places") are records with the same labels whatever the language, the categories, recipients and storage places with both labels, and `--replace` removes every one of them before writing them. Its substances have names in both languages, shown as the language chooses (lab-registry "Substances").

#### Scenario: English texts
- **WHEN** `ORGSYNDB_LANGUAGE` is `en` and the data set is written
- **THEN** the item `NV-0007` is named `New compound 7` and the item `CH-0012` `(E)-Cinnamic acid`

#### Scenario: Same records whatever the language
- **WHEN** the data set is written as of one day, once with `ORGSYNDB_LANGUAGE` `en` and once with it unset, each on an empty database
- **THEN** both databases hold the same items by article number, size, unit and quantity, the same movements by kind, count and date, the same batches by number, the same vessels by batch and amount, and the same orders by number, substance and dates

#### Scenario: Categories in both languages
- **WHEN** the data set is written as of one day, once with `--replace` and `ORGSYNDB_LANGUAGE` `en` over a demo database which holds an extra unused category, recipient, supplier and storage place, each labelled `obsolete`, and once on an empty database
- **THEN** both databases hold the same categories, recipients, suppliers and storage places, the places with the same parents, each category, recipient and place with an English and a German label, and neither holds `obsolete`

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

