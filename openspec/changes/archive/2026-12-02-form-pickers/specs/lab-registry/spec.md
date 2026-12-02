## MODIFIED Requirements

### Requirement: Registry forms
A signed-in user SHALL create and edit substances and terms through these forms, each saved with its change history:

- `/lab/registry/substances/new/` and `/lab/registry/substances/<key>/edit/`: the key, on the new form only; the name and German name; the short name; the inventory group, a choice of the inventory groups in the order of their page; the chemical classes, a multiple choice of the classes in that order (web-app "Searchable choices"), each offered as its label preceded by the labels of its parents, outermost first, joined by ` › `, at least one chosen; the formula; the molar mass; the SMILES; the CAS number; the note; and the structure, a file field `Strukturformel (Molfile)` (`Structure (molfile)`), with, on the edit form of a substance that has a molfile, a check box `Strukturformel entfernen` (`Remove structure`). A chosen file becomes the substance's molfile, its line endings made LF; the checked box removes the molfile; with neither, the molfile stays. After saving, the substance's page opens.
- `/lab/registry/<vocabulary>/new/` and `/lab/registry/<vocabulary>/<key>/edit/`: the key, on the new form only; the label and German label; and, for the trees, the parent, a choice of the vocabulary's terms without the term itself and the terms filed under it, or none. After saving, the vocabulary's page opens.

A key that breaks its pattern or is taken, a molar mass that is not a number above zero, a CAS number of the wrong form, with a wrong check digit or taken, and a structure file that is larger than 1 MB, is not UTF-8 text, holds a NUL character, or from which RDKit reads no molecule with at least one atom, or that is chosen while the box is checked, show an error at their field and save nothing. A number may be entered with a decimal comma.

#### Scenario: New substance
- **WHEN** a signed-in user posts the new-substance form with the key `ethyl-acetate`, the name `Ethyl acetate`, the group `reagents`, the chemical class `esters` and the molar mass `88,11`
- **THEN** the substance exists with the molar mass 88.11, its history records its creation, and `/lab/registry/substances/ethyl-acetate/` opens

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

#### Scenario: Structure removed
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `isopentyl-acetate` with the box `Strukturformel entfernen` checked
- **THEN** `isopentyl-acetate` has no molfile and `/lab/registry/substances/isopentyl-acetate/structure.svg` answers 404

#### Scenario: A file and the box together
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `isopentyl-acetate` with a molfile of acetone and the box checked
- **THEN** the form shows an error at the structure and `isopentyl-acetate` keeps its molfile

#### Scenario: Chemical classes with their parents
- **WHEN** the class `esters` is filed under `carboxylic-acid-derivatives`, filed under `carbonyl-compounds`, and a signed-in user requests the new-substance form
- **THEN** its chemical classes are one multiple choice, not check boxes, offering `esters` as `Carbonylverbindungen › Carbonsäurederivate › Ester`, and a post choosing no class shows an error at the classes
