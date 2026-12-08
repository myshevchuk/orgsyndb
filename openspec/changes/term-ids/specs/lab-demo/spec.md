## MODIFIED Requirements

### Requirement: Demo data command
`manage.py demo_data` SHALL write the demo data set as of today in `Europe/Berlin`, `D`, into the database, all in one transaction, so that a failure leaves the database as it was, its records, histories and task counter included. Lab records are accounts, notebooks with their entries, substances, vocabulary terms, articles, tasks, items, delivery notes, batches with their vessels, entered consumption values, stored planning parameters, procedures with their revisions, revision authors, reagents and scope entries, sequences with their steps (procedures "Procedure records"), change-history records and the demo mark. The command writes only with `ORGSYNDB_DEMO` true:

- without options, it exits 1 with a message and changes nothing when `ORGSYNDB_DEMO` is not true, the message naming `ORGSYNDB_DEMO`, or when the database holds lab records, the message naming `--replace`;
- `--replace` deletes every lab record, with the movements, lines and change histories that belong to them, sets the task counter to zero and writes the data set, when the database is a demo database or holds no lab records. On any other database it exits 1 with a message saying it replaces only a demo database, and changes nothing; when `ORGSYNDB_DEMO` is not true, it exits 1 as above;
- `--if-empty` writes the data set when `ORGSYNDB_DEMO` is true and the database holds no lab records, and otherwise exits 0, saying why, without changing anything.

`--replace` and `--if-empty` together are refused as a usage error, changing nothing. After the accounts, as the data set's first changes, on `O` and made by `klehmann` (Recorded past), the command writes the demo registry, the substances and vocabulary terms the module `demo/registry.py` lists, each term with its labels and parent and each substance with its fields, terms and structure, and registers the demo notebooks (Demo notebooks). Then, on `O`, it writes the procedures the module `demo/procedures.py` lists, each with its scope entries and its revision 1, a draft, holding its title, scale, working time, inert atmosphere, authors, German sections and reagents, and the sequences with their steps, none withdrawn, each through the model's own validation. On success it prints how many accounts, substances, items, delivery notes and tasks it wrote.

#### Scenario: Flag off
- **WHEN** `ORGSYNDB_DEMO` is unset and `demo_data` runs once without options and once with `--replace` on an empty database
- **THEN** both exit 1 with a message naming `ORGSYNDB_DEMO`, and the database stays empty

#### Scenario: Records present
- **WHEN** `ORGSYNDB_DEMO` is true, the database holds one account, and `demo_data` runs without options
- **THEN** it exits 1 with a message naming `--replace`, and that account is the only record

#### Scenario: Real records are not replaced
- **WHEN** `ORGSYNDB_DEMO` is true, the database holds an account `kl` and a task by it and no demo mark, and `demo_data --replace` runs
- **THEN** it exits 1, and `kl` and its task are the only records

#### Scenario: Replace a demo database
- **WHEN** `ORGSYNDB_DEMO` is true, the data set was written, a test then adds an account `kl` and a task by it, and `demo_data --replace` runs
- **THEN** `kl` and its task no longer exist, the five demo accounts do, and the task first created by the data set is `T-001`

#### Scenario: At start
- **WHEN** `demo_data --if-empty` runs with `ORGSYNDB_DEMO` unset on an empty database, with it true on a database holding one account, and with it true on an empty database
- **THEN** each exits 0, the first two change nothing, and the third writes the data set

#### Scenario: Failure changes nothing
- **WHEN** `ORGSYNDB_DEMO` is true and writing the data set fails partway, once on an empty database and once under `--replace` on a demo database
- **THEN** the command exits 1 each time, the first database is empty, and the second holds the records, histories and task counter it held before

#### Scenario: Options together
- **WHEN** `demo_data --replace --if-empty` runs
- **THEN** it is refused as a usage error and the database is unchanged

#### Scenario: The data set's procedures
- **WHEN** `ORGSYNDB_DEMO` is true and `demo_data` runs on an empty database
- **THEN** it exits 0, and every procedure `demo/procedures.py` lists exists with its journal entry and scope entries, each entry with its signature, substrates and products with their yields, and with revision 1, a draft, holding its title, authors, reagents in order with their amounts, units and notes, and its sections, its summary and procedure sections not empty; `OSDB-0004`'s revision has the scale `10 mmol`, the working time 6 h and inert atmosphere, its first reagent is `4′-Bromoacetophenone`, `1.99 g`, with the note `im Mörser fein gepulvert`, showing `10,0` mmol and equivalents `1,0`; `OSDB-0001`'s first reagent is `Methyl salicylate`, `7.61 g`, with the note `6,48 mL`; and `OSDB-0009`'s fourth reagent is `Ethyl acetate` with no amount and the note `2 × 30 mL und etwas zum Umkristallisieren und für DC`, and every sequence with its target and steps, none withdrawn: 30 procedures, 32 scope entries, 6 sequences and 18 steps

#### Scenario: Replacing removes other procedures
- **WHEN** the demo data set is written, a test adds a procedure `OSDB-0099`, and `demo_data --replace` runs with `ORGSYNDB_DEMO` true
- **THEN** it exits 0 and no procedure or sequence remains that `demo/procedures.py` lacks

### Requirement: Language of the demo texts
The data set's free texts and notes SHALL be written in the interface language, `ORGSYNDB_LANGUAGE` (web-app "Interface language"). Its article categories, recipients, suppliers and storage places (end-product-inventory "Article categories", "Recipients and suppliers", "Storage places") are records with the same labels whatever the language, the categories, recipients and storage places with both labels, and `--replace` removes every one of them before writing them. Its substances have names in both languages, shown as the language chooses (lab-registry "Substances").

#### Scenario: English texts
- **WHEN** `ORGSYNDB_LANGUAGE` is `en` and the data set is written
- **THEN** the item `NV-0007` is named `New compound 7` and the item `CH-0012` `(E)-Cinnamic acid`

#### Scenario: Same records whatever the language
- **WHEN** the data set is written as of one day, once with `ORGSYNDB_LANGUAGE` `en` and once with it unset, each on an empty database
- **THEN** both databases hold the same items by article number, size, unit and quantity, the same movements by kind, count and date, the same batches by number, the same vessels by batch and amount, and the same tasks by number, substance and dates

#### Scenario: Categories in both languages
- **WHEN** the data set is written as of one day, once with `--replace` and `ORGSYNDB_LANGUAGE` `en` over a demo database which holds an extra unused category, recipient, supplier and storage place, each labelled `obsolete`, and once on an empty database
- **THEN** both databases hold the same categories, recipients, suppliers and storage places, the places with the same parents, each category, recipient and place with an English and a German label, and neither holds `obsolete`

