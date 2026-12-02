## MODIFIED Requirements

### Requirement: Language of the demo texts
The data set's free texts, notes and locations, SHALL be written in the language of the latest accepted import the database holds before the command deletes anything, German when it holds none. Its article categories, recipients and suppliers (end-product-inventory "Article categories", "Recipients and suppliers") are records with the same keys whatever the language, the categories and recipients with both labels, and `--replace` removes every one of them before writing them. Its substances have names in both languages, shown as the language chooses (lab-registry "Substances").

#### Scenario: English collection
- **WHEN** an import of language `en` was accepted and the data set is written with `--replace`
- **THEN** the item `NV-0007` is named `New compound 7` and the item `CH-0012` `(E)-Cinnamic acid`

#### Scenario: Same records whatever the language
- **WHEN** the data set is written as of one day, once over an accepted import of language `en` and once on an empty database
- **THEN** both databases hold the same items by article number, size, unit and quantity, the same movements by kind, count and date, the same batches by number, the same vessels by batch and amount, and the same tasks by number, substance and dates

#### Scenario: Categories in both languages
- **WHEN** the data set is written as of one day, once with `--replace` over a demo database whose latest accepted import is of language `en` and which holds an extra unused category, recipient and supplier, each keyed `obsolete`, and once on an empty database
- **THEN** both databases hold the same categories, recipients and suppliers, each category and recipient with an English and a German label, and neither holds `obsolete`
