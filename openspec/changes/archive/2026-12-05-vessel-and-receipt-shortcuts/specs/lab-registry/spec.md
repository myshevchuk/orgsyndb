## MODIFIED Requirements

### Requirement: Registry forms
A signed-in user SHALL create and edit substances and terms through these forms, each saved with its change history:

- `/lab/registry/substances/new/` and `/lab/registry/substances/<key>/edit/`: the key, on the new form only; the name and German name; the short name; the inventory group, a choice of the inventory groups in the order of their page; the chemical classes, a multiple choice of the classes in that order (web-app "Searchable choices"), each offered as its label preceded by the labels of its parents, outermost first, joined by ` › `, at least one chosen; the formula; the molar mass; the SMILES; the CAS number; the note; and the structure, a file field `Strukturformel (Molfile)` (`Structure (molfile)`), with, on the edit form of a substance that has a molfile, a check box `Strukturformel entfernen` (`Remove structure`). A chosen file becomes the substance's molfile, its line endings made LF; the checked box removes the molfile; with neither, the molfile stays. After saving as a page, the substance's page opens, or a valid local `next` path on `/lab/registry/substances/new/` when given (external and protocol-relative values ignored); when saved in a sub-dialog, the answer carries the substance's `key` and formatted `label` (`<shown_name> · <key>`).
- `/lab/registry/<vocabulary>/new/` and `/lab/registry/<vocabulary>/<key>/edit/`: the key, on the new form only; the label and German label; and, for the trees, the parent, a choice of the vocabulary's terms without the term itself and the terms filed under it, or none; for the storage places, a box is no parent (end-product-inventory "Storage places"). After saving as a page, the vocabulary's page opens, or a valid local `next` path on `/lab/registry/<vocabulary>/new/` when given (external and protocol-relative values ignored); when `/lab/registry/<vocabulary>/new/` is opened in `#lab-subdialog`, it uses distinct sub-dialog field IDs, varies on `HX-Target`, and on save answers `204 No Content` with `lab-saved` carrying the term's `key` and `label` (its full path for tree vocabularies such as storage places, and its shown label for flat vocabularies such as suppliers) and queues no session message.

A key that breaks its pattern or is taken, a molar mass that is not a number above zero, a CAS number of the wrong form, with a wrong check digit or taken, and a structure file that is larger than 1 MB, is not UTF-8 text, holds a NUL character, or from which RDKit reads no molecule with at least one atom, or that is chosen while the box is checked, show an error at their field and save nothing. A number may be entered with a decimal comma.

#### Scenario: New substance
- **WHEN** a signed-in user posts the new-substance form with the key `ethyl-acetate`, the name `Ethyl acetate`, the group `reagents`, the chemical class `esters` and the molar mass `88,11`
- **THEN** the substance exists with the molar mass 88.11, its history records its creation, and `/lab/registry/substances/ethyl-acetate/` opens

#### Scenario: New substance with next path and in a sub-dialog
- **WHEN** a signed-in user requests `/lab/registry/substances/new/?next=%2Flab%2Finventory%2Fend-products%2Fnew-article%2F` as a page and saves a valid substance, and requests `/lab/registry/substances/new/` targeting `#lab-subdialog-body` and saves another valid substance
- **THEN** the first redirects to `/lab/inventory/end-products/new-article/` (while `next=https://example.com/` is ignored), and the second uses distinct sub-dialog field IDs, answers `204 No Content` with `lab-saved` naming the substance's `key` and `label`, and queues no session message

#### Scenario: New term with next path and in a sub-dialog
- **WHEN** a signed-in user requests `/lab/registry/suppliers/new/?next=%2Flab%2Finventory%2Fbatches%2Fnew%2F%3Fsource%3Dbought` as a page and saves a valid supplier, requests `/lab/registry/suppliers/new/` targeting `#lab-subdialog-body` and saves another supplier, and requests `/lab/registry/storage-places/new/` targeting `#lab-subdialog-body` and saves a nested storage place under an existing parent
- **THEN** the first redirects to `/lab/inventory/batches/new/?source=bought` (while `next=https://example.com/` is ignored), the second uses distinct sub-dialog field IDs, answers `204 No Content` with `lab-saved` naming the supplier's `key` and shown `label`, and queues no session message, and the third answers `204 No Content` with `lab-saved` naming the place's `key` and full path as `label`

#### Scenario: No chemical class
- **WHEN** a signed-in user posts the new-substance form with no chemical class checked
- **THEN** the form shows an error at the chemical classes and no substance is created

#### Scenario: Bad key
- **WHEN** a signed-in user posts a new term of the projects with the key `Teaching 2`
- **THEN** the form shows an error at the key and no term is created

#### Scenario: The key group
- **WHEN** a signed-in user posts the new-substance form with the key `group` and otherwise the values of "New substance"
- **THEN** the substance `group` exists

#### Scenario: Structure from a file
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `acetone` with a molfile of acetone whose lines end in CR LF
- **THEN** `acetone` has that molfile with LF line endings, and `/lab/registry/substances/acetone/structure.svg` answers 200

#### Scenario: Not a molfile
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `new-compound-7`, which has no molfile, with a file holding `not a molfile`
- **THEN** the form shows an error at the structure and `new-compound-7` has no molfile
