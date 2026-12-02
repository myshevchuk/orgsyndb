## MODIFIED Requirements

### Requirement: Demo inventory
The data set SHALL open the inventory on the opening day `O`, `D` less 400 days, and hold:

- items of the articles of the substances that have an article number in the demo registry, among them `CH-0001`, `CH-0002`, `CH-0010`, `CH-0012`, `CH-0013` and `CH-0016`; and `NV-0007`, the article of the substance `new-compound-7`, `Neuverbindung 7` (`New compound 7`), which the demo registry adds. At least one article has three sizes, and the sizes use the units `mg`, `g` and `umol`;
- one item of the substance `1-phenylethanol`, whose article has no article number, opened after `O`, filled 89 days before `D` from the flask of the product batch of its task, which ends after that filling, and never delivered;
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
- batches and vessels: made batches recorded from task steps, each naming its step's journal entry where the step names one, two of them naming one entry; made batches recorded without a step of two kinds: some each with its number, the date it was made and a stored vessel with a location, and others with their number alone and no vessel, the batches printed on old containers, among them one of every substance with delivered items that no task makes; a batch of `NV-0007` with a vessel in `umol`; a batch bought from a supplier, with the supplier's article number and batch; and an open vessel of a made batch of a substance that has no article;
- fillings, each from a vessel and naming its movement; one vessel used up, one corrected with a note, and one transfer from a flask into a stored vessel;
- on `D`, an open vessel of every substance that a sample procedure starts from or lists in its Reagents table (sample-procedures "Reagents in the registry"): of a bought batch, with its supplier, the supplier's article number and the supplier's batch, for a substance that no sample makes; of a made or a bought batch for one that a sample makes;
- on `D`, an open vessel of a bought batch of every commercial chemical of the demo registry that no sample names, some substances with two or more vessels in different locations;
- among the open vessels of bought batches on `D`, opened ones, each with the day it was opened, and sealed ones, some substances with one of each;
- on `D`, open vessels of made batches of several substances that have no article;
- vessels of liquids and solvents entered by mass, in `g`.

#### Scenario: Item list
- **WHEN** the data set is written as of `D` and a test client requests `/lab/inventory/end-products/`
- **THEN** the list shows the article number of every substance of the demo registry that has one, the name of each item linking to its article's page, `Neuverbindung 7` among them, and the item `1-Phenylethanol` without an article number after the other items of its category

#### Scenario: Levels on any seeding day
- **WHEN** the data set is written, each time into an empty database, as of 2026-01-01, 2026-02-14, 2026-03-31, 2026-11-07 and 2028-02-29, and a test client requests `/lab/inventory/end-products/` on that day
- **THEN** on each day the list has stock cells with each of the classes `level-out`, `level-critical`, `level-low`, `level-watch`, `level-ok`, `level-undelivered` and `level-dormant`

#### Scenario: Notes
- **WHEN** the data set is written as of `D` and a test client requests the delivery list
- **THEN** it lists notes numbered `LS-<year>-<nnn>`, historical notes among them, one historical note shown as reversed, and one current note shown as reversed or partly reversed

#### Scenario: New positions
- **WHEN** the data set is written as of 2026-11-07 and a test client requests `/lab/inventory/end-products/`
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

### Requirement: Language of the demo texts
The data set's free texts and notes SHALL be written in the language of the latest accepted import the database holds before the command deletes anything, German when it holds none. Its article categories, recipients, suppliers and storage places (end-product-inventory "Article categories", "Recipients and suppliers", "Storage places") are records with the same keys whatever the language, the categories, recipients and storage places with both labels, and `--replace` removes every one of them before writing them. Its substances have names in both languages, shown as the language chooses (lab-registry "Substances").

#### Scenario: English collection
- **WHEN** an import of language `en` was accepted and the data set is written with `--replace`
- **THEN** the item `NV-0007` is named `New compound 7` and the item `CH-0012` `(E)-Cinnamic acid`

#### Scenario: Same records whatever the language
- **WHEN** the data set is written as of one day, once over an accepted import of language `en` and once on an empty database
- **THEN** both databases hold the same items by article number, size, unit and quantity, the same movements by kind, count and date, the same batches by number, the same vessels by batch and amount, and the same tasks by number, substance and dates

#### Scenario: Categories in both languages
- **WHEN** the data set is written as of one day, once with `--replace` over a demo database whose latest accepted import is of language `en` and which holds an extra unused category, recipient, supplier and storage place, each keyed `obsolete`, and once on an empty database
- **THEN** both databases hold the same categories, recipients, suppliers and storage places, the places with the same parents, each category, recipient and place with an English and a German label, and neither holds `obsolete`
