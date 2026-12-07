## MODIFIED Requirements

### Requirement: Article categories
The `inventory` package SHALL keep the article categories (`Artikelkategorien`, `Article categories`), a flat vocabulary whose terms follow the rules of a term of lab-registry "Vocabularies": `key`, `label` and `label_de`, shown as `label_de` on a German site when it has one, else `label`, each term with a change history. An article names at most one category; an article's change history shows a category by its shown label as the category now has it, and a category since deleted as `–`; a category that an article names cannot be deleted. The demo data set writes its categories as terms, each with an English and a German label.

#### Scenario: A category named by an article
- **WHEN** the article of `cinnamic-acid` names the category `esters`, labelled `Esters` and `Ester`, the article of `aspirin` names `acids`, and a staff user allowed to delete categories requests on a German page the item list and the article's page, then the item list with `?category=esters`, and then deletes `esters` in the admin
- **THEN** both pages show the category as `Ester`, the filtered list holds the items of `cinnamic-acid` and none of `aspirin`, and the admin refuses the deletion naming the article of `cinnamic-acid` as protecting it

#### Scenario: A category in the change history
- **WHEN** the article of `cinnamic-acid` changes from the category `esters` to `acids`, then `esters` is relabelled `Ester (alt)` in German, and the article's page is requested on a German site, then `esters` is deleted and the page requested again
- **THEN** the first page's history shows the change from `Ester (alt)` to `Säuren`, the second's from `–` to `Säuren`

#### Scenario: Categories offered on the new-article form
- **WHEN** the categories `esters` and `acids` exist and a signed-in user requests the new-article form
- **THEN** its category is a searchable choice offering both by their shown labels, with an empty option, and a post naming `no-such-category` shows an error at the category

#### Scenario: Category chosen and cleared on the article edit form
- **WHEN** the article of `cinnamic-acid` in `acids` has items of 50 µmol and 100 µmol, and a signed-in user requests `/lab/inventory/articles/cinnamic-acid/edit/`, posts it with the category `esters`, and then posts it again with the category empty
- **THEN** the form offers the category as a searchable choice with `acids` chosen, after the first post both items show `Ester`, and after the second neither shows a category

### Requirement: Recipients and suppliers
The `inventory` package SHALL keep the recipients (`Empfänger`, `Recipients`) and the suppliers (`Lieferanten`, `Suppliers`), two flat vocabularies whose terms follow the rules of an article category's (Article categories): `key`, `label` and `label_de`, shown as `label_de` on a German site when it has one, else `label`, each term with a change history. A delivery note and a delivery name at most one recipient, and a batch at most one supplier; a recipient or supplier that a record names cannot be deleted. Wherever a page, list, form or figure shows a recipient or a supplier, it shows its shown label, and where it orders or ranks them by name, it orders by the shown label as web-app "Main lists" orders text. A change history shows a recipient or supplier by its shown label as the term now has it, and one since deleted as `–`.

#### Scenario: A recipient named by a note
- **WHEN** the recipient `weber` is labelled `Weber group` and `AK Weber`, a delivery note names it, and a staff user allowed to delete recipients requests the note's page on a German site and then deletes `weber` in the admin
- **THEN** the page shows the recipient as `AK Weber`, and the admin refuses the deletion naming the note as protecting it

#### Scenario: A supplier named by a batch
- **WHEN** the supplier `tci` is labelled `TCI` and `abcr` is labelled `abcr`, substances `a` and `b` without an article each have an open vessel of a bought batch, `a`'s from `tci` and `b`'s from `abcr`, and a test client requests the batch page of `a`'s batch and the commercial chemical list with `supplier=tci`
- **THEN** the page shows `TCI` as the supplier, and the list holds `a` and not `b`

#### Scenario: Two recipients of one label
- **WHEN** the recipients `weber-1` and `weber-2` are both labelled `AK Weber`, each has one open delivery, and a signed-in user requests the open-delivery list, follows the first group's `Lieferschein erstellen` and saves the form with its defaults
- **THEN** the list shows two groups `AK Weber`, linking `?recipient=weber-1` and `?recipient=weber-2`, and the note collects the delivery to `weber-1` alone, the other staying open

### Requirement: Storage places
The `inventory` package SHALL keep the storage places (`Lagerorte`, `Storage places`), a vocabulary whose terms follow the rules of an article category's (Article categories), each term with a change history, and each filed under a parent of its own or none, at most three levels deep: a place without a parent is a storage location (`Lagerort`), such as a cupboard or a fridge; one under a storage location a compartment (`Fach`); and one under a compartment a box (`Box`). A place under a box is refused, and so is a parent that is the place itself or a place filed under it, or that would put a place filed under it below the third level. A place shows as its path: the shown labels of its storage location, its compartment and itself, from the top down, joined by ` › `. An item and a vessel each name at most one place, at any level; a place that an item or a vessel names, or that has a place under it, cannot be deleted. Wherever a page, list, form or history shows an item's place or a vessel's location, it shows the place's path, and a place since deleted as `–`, except the item list's table, which splits or collapses the top-level storage location as Item list states; where a list orders by it, it orders the shown text as web-app "Main lists" orders text. A filter by a place admits the records at that place itself and at every place under it; it is given the place's key. At each level of the tree, sibling storage places are ordered naturally by their shown label as web-app "Main lists" orders text (digit runs by value, such as `Box 1`, `Box 2`, `Box 16`), then by key. A list offers, in the order of the storage places' page and each as its path (except the item list's `Lagerort` and `Fach / Box` filters, which follow Item list), the places of the records it lists without that filter and every place above one, and the place in force even when no record names it any more; a key that names no place lists none and is offered as the key itself.

#### Scenario: A box in its compartment
- **WHEN** the storage location `cupboard-1` labelled `Schrank 1` holds the compartment `cupboard-1-2` labelled `Fach 2`, which holds the box `cupboard-1-2-7` labelled `Box 7`, an item is kept in the box and another in `cupboard-1`, and a test client requests the item list, then with `place=cupboard-1-2`, then with `place=cupboard-1`
- **THEN** the first item's row shows `Fach 2 › Box 7` with `title="Schrank 1 › Fach 2 › Box 7"` and its details show `Schrank 1 › Fach 2 › Box 7`, the second item's row shows `Schrank 1`, the second request lists the first item alone, and the third both

#### Scenario: No fourth level
- **WHEN** the places `a` › `b` › `c` and the storage location `d` exist, and a signed-in user posts a new storage place under the box `c`, and then the edit form of `a` with the parent `d`
- **THEN** each form shows an error at the parent, no place is created, and the path of `c` is still `a › b › c`

#### Scenario: A compartment and what is under it
- **WHEN** a substance has stored intermediate vessels of 1 g in the compartment `s-1` of the storage location `s`, of 2 g in the box `s-1-a` of `s-1`, and of 4 g in the compartment `s-2` of `s`, and a test client requests the intermediate list with `location=s-1`
- **THEN** its row shows 3 g and its details list the first two vessels alone

#### Scenario: Natural order of storage places
- **WHEN** a compartment holds boxes `box-1` (`Box 1`), `box-16` (`Box 16`) and `box-2` (`Box 2`), each holding an item, and a test client requests the storage places page, the item list filter and a form's place choice
- **THEN** all three list `Box 1`, `Box 2`, `Box 16` in that order
