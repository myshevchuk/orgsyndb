## MODIFIED Requirements

### Requirement: Substances
The `registry` package SHALL keep substances, each with a change history:

- `key`, required, at most 100 characters, matching `^[a-z0-9]+(-[a-z0-9]+)*$`, unique, and fixed once the substance is created;
- `name`, required, at most 200 characters, the name on an English site, and `name_de`, optional, at most 200 characters, the name on a German site;
- `short_name`, optional, at most 50 characters;
- `group`, a required term of the inventory groups (Vocabularies), protected;
- its chemical classes, terms of the chemical classes, kept as rows of `registry.SubstanceClass`, one per substance and class;
- `formula`, optional, at most 100 characters;
- `mw`, the molar mass in g/mol, optional, a decimal greater than zero with up to three places;
- `mw_override`, a flag, set where the substance as kept differs from its drawn structure, such as a salt or hydrate drawn without its counter-ion or water;
- `smiles`, optional text;
- `molfile`, optional text, a molfile with LF line endings, from which the lab draws the substance's structure image (Structure images);
- `cas`, optional, matching `^\d{2,7}-\d{2}-\d$` with a check digit that verifies, unique among substances when given;
- `note`, optional text.

While a substance has a molfile, every save sets its `formula` to the molecular formula RDKit writes for the whole molfile and, unless `mw_override` is set, its `mw` to the average molar mass RDKit derives from it, rounded half up to two places, whatever was given; with `mw_override` set, `mw` is as given. Without a molfile both are as given, and `mw_override` is cleared. A molfile from which RDKit derives no molar mass above zero, such as one of wildcard atoms only, is refused unless `mw_override` is set. A substance is a compound, or a mixture or solution taken as one. Its name is `name_de` when the language (web-app "Interface language") is German and it has one, else `name`. A substance cannot be deleted while a record refers to it.

#### Scenario: Name by language
- **WHEN** a substance has `name` `(E)-Cinnamic acid` and `name_de` `(E)-Zimtsäure`, and another only `name` `Acetophenone`
- **THEN** on a German site they show as `(E)-Zimtsäure` and `Acetophenone`, and on an English site as `(E)-Cinnamic acid` and `Acetophenone`

#### Scenario: Key fixed
- **WHEN** a signed-in user posts the edit form of the substance `cinnamic-acid` with the key `zimtsaeure`
- **THEN** the substance keeps the key `cinnamic-acid`

#### Scenario: CAS number checked
- **WHEN** a signed-in user posts a new substance with the CAS number `140-10-4`, and then one with `140-10-3` while another substance has it
- **THEN** each form shows an error at the CAS number and no substance is created

#### Scenario: Formula and molar mass from the structure
- **WHEN** a substance is saved with a molfile of (E)-cinnamic acid, the formula `C9H9O2` and the molar mass `150`; then with `mw_override` set and the molar mass `150`; then with `mw_override` cleared; then with its molfile removed and the molar mass `148,2`
- **THEN** after the first save it has the formula `C9H8O2` and the molar mass 148.16, after the second the formula `C9H8O2` and the molar mass 150, after the third 148.16 again, and after the fourth the formula `C9H8O2`, the molar mass 148.2 and no `mw_override`

### Requirement: Registry forms
A signed-in user SHALL create and edit substances and terms through these forms, each saved with its change history:

- `/lab/registry/substances/new/` and `/lab/registry/substances/<key>/edit/`: the key, on the new form only; the name and German name; the short name; the inventory group, a choice of the inventory groups in the order of their page; the chemical classes, a multiple choice of the classes in that order (web-app "Searchable choices"), each offered as its label preceded by the labels of its parents, outermost first, joined by ` › `, at least one chosen; the formula, shown read-only with the note `aus der Strukturformel` (`from the structure`) and ignored on input while the substance keeps or is given a molfile, editable otherwise; the molar mass, likewise read-only from the structure unless the check box `Molmasse abweichend von der Strukturformel` (`Molar mass differs from the structure`), shown while the substance keeps or is given a molfile, is checked, which sets `mw_override` and makes the molar mass editable and kept as given; the SMILES; the CAS number; the note; and the structure, a file field `Strukturformel (Molfile)` (`Structure (molfile)`), with, on the edit form of a substance that has a molfile, a check box `Strukturformel entfernen` (`Remove structure`). A chosen file becomes the substance's molfile, its line endings made LF; the checked box removes the molfile; with neither, the molfile stays. After saving as a page, the substance's page opens, or a valid local `next` path on `/lab/registry/substances/new/` when given (external and protocol-relative values ignored); when saved in a sub-dialog, the answer carries the substance's `key` and formatted `label` (`<shown_name> · <key>`).
- `/lab/registry/<vocabulary>/new/` and `/lab/registry/<vocabulary>/<key>/edit/`: the key, on the new form only; the label and German label; and, for the trees, the parent, a choice of the vocabulary's terms without the term itself and the terms filed under it, or none; for the storage places, a box is no parent (end-product-inventory "Storage places"). After saving as a page, the vocabulary's page opens, or a valid local `next` path on `/lab/registry/<vocabulary>/new/` when given (external and protocol-relative values ignored); when `/lab/registry/<vocabulary>/new/` is opened in `#lab-subdialog`, it uses distinct sub-dialog field IDs, varies on `HX-Target`, and on save answers `204 No Content` with `lab-saved` carrying the term's `key` and `label` (its full path for tree vocabularies such as storage places, and its shown label for flat vocabularies such as suppliers) and queues no session message.

A key that breaks its pattern or is taken, a molar mass that is not a number above zero, a CAS number of the wrong form, with a wrong check digit or taken, and a structure file that is larger than 1 MB, is not UTF-8 text, holds a NUL character, or from which RDKit reads no molecule with at least one atom or, without the box `Molmasse abweichend von der Strukturformel` checked, derives no molar mass above zero, or that is chosen while the box is checked, show an error at their field and save nothing. A number may be entered with a decimal comma.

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

### Requirement: Snapshot
`registry.snapshot.build()` SHALL return the registry as a table that `json.dumps` serializes:

- `format`: `1`;
- `vocabularies`: a table of `chemical-classes`, `inventory-groups`, `projects` and `reaction-types`, the last three the groups, the projects and the reaction types, each a list of its terms, each a table of `key`, `label`, `label_de` and, for the trees, `parent`, the parent's key; ordered so that a parent precedes the terms filed under it and siblings follow in key order;
- `substances`: a list of the substances ordered by key, each a table of `key`, `name`, `name_de`, `short_name`, `group`, the group's key, `chemical_classes`, the classes' keys in key order, `formula`, `mw`, a number, `mw_override`, `true` or `false`, `smiles`, `molfile`, `cas`, `note` and `article_number`, the number of its article;
- `accounts`: every account, active or not, ordered by user name, each a table of `username` and `name`, its display name (web-app "Accounts and sign-in");
- `notebooks`: every notebook, ordered by code, each a table of `code` and `user`, its owner's user name (lab-journal "Notebooks and entries");
- `import`: the latest accepted import of the collection (collection-import "Accepting an import"), a table of its `id`, `build`, `commit`, `snapshot`, `tooling`, `release` and `language`, or `null` when none was accepted;
- `digest`: the lowercase hexadecimal SHA-256 of the table without `digest` and `import`, serialized by `json.dumps` with `sort_keys=True`, `separators=(",", ":")` and `ensure_ascii=True`, encoded as UTF-8.

Empty or absent text, a missing molfile among it, a missing molar mass and a missing article number are `null`. `GET /lab/registry/snapshot.json` answers it as `application/json`, with no sign-in.

#### Scenario: Same registry, same digest
- **WHEN** a test loads the demo registry into two empty databases and builds the snapshot of each
- **THEN** both are equal, digests included, and changing one substance's note changes the digest

#### Scenario: Snapshot over HTTP
- **WHEN** the demo data set is written and a test client that is not signed in requests `/lab/registry/snapshot.json`
- **THEN** the answer is 200 with JSON whose `substances` include `cinnamic-acid` with `article_number` `CH-0012` and `mw` 148.16, whose `isopentyl-acetate` has a `molfile` string and `new-compound-7` the `molfile` `null`, and whose `vocabularies.inventory-groups` lists `purchased` before `starting-materials`

#### Scenario: An import changes no digest
- **WHEN** the demo registry, accounts and notebooks are written and no import exists, a test takes the snapshot, an import of the demo collection is accepted, and the test takes the snapshot again
- **THEN** both have the same `digest`, the first has `import` `null`, and the second's `import` names the accepted import's id, commit and release

#### Scenario: Accounts in the snapshot
- **WHEN** the demo data set is written and a test takes the snapshot, changes the last name of `tbauer`, and takes it again
- **THEN** the first lists the five demo accounts with `klehmann` named `Katrin Lehmann`, and the two digests differ

#### Scenario: Notebooks in the snapshot
- **WHEN** the demo data set is written and a test takes the snapshot, changes the note of `AE-2`, gives `AE-2` the owner `tbauer`, and takes it again
- **THEN** the first lists `AE-1`, `AE-2`, `CE-1` and `CE-3` with `AE-2` of `aschmidt`, and the second `AE-2` of `tbauer`, with another digest
