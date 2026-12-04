## MODIFIED Requirements

### Requirement: Storage places
The `inventory` package SHALL keep the storage places (`Lagerorte`, `Storage places`), a vocabulary whose terms follow the rules of an article category's (Article categories), each term with a change history, outside the registry's snapshot and taking no lock of the snapshot's, and each filed under a parent of its own or none, at most three levels deep: a place without a parent is a storage location (`Lagerort`), such as a cupboard or a fridge; one under a storage location a compartment (`Fach`); and one under a compartment a box (`Box`). A place under a box is refused, and so is a parent that is the place itself or a place filed under it, or that would put a place filed under it below the third level. A place shows as its path: the shown labels of its storage location, its compartment and itself, from the top down, joined by ` › `. An item and a vessel each name at most one place, at any level; a place that an item or a vessel names, or that has a place under it, cannot be deleted. Wherever a page, list, form or history shows an item's place or a vessel's location, it shows the place's path, and a place since deleted as `–`; where a list orders by it, it orders the path as web-app "Main lists" orders text. A filter by a place admits the records at that place itself and at every place under it; it is given the place's key. At each level of the tree, sibling storage places are ordered naturally by their shown label as web-app "Main lists" orders text (digit runs by value, such as `Box 1`, `Box 2`, `Box 16`), then by key. A list offers, in the order of the storage places' page and each as its path, the places of the records it lists without that filter and every place above one, and the place in force even when no record names it any more; a key that names no place lists none and is offered as the key itself.

#### Scenario: A box in its compartment
- **WHEN** the storage location `cupboard-1` labelled `Schrank 1` holds the compartment `cupboard-1-2` labelled `Fach 2`, which holds the box `cupboard-1-2-7` labelled `Box 7`, an item is kept in the box and another in `cupboard-1`, and a test client requests the item list, then with `place=cupboard-1-2`, then with `place=cupboard-1`
- **THEN** the first item's row shows `Schrank 1 › Fach 2 › Box 7`, the second request lists the first item alone, and the third both

#### Scenario: No fourth level
- **WHEN** the places `a` › `b` › `c` and the storage location `d` exist, and a signed-in user posts a new storage place under the box `c`, and then the edit form of `a` with the parent `d`
- **THEN** each form shows an error at the parent, no place is created, and the path of `c` is still `a › b › c`

#### Scenario: A compartment and what is under it
- **WHEN** a substance has stored intermediate vessels of 1 g in the compartment `s-1` of the storage location `s`, of 2 g in the box `s-1-a` of `s-1`, and of 4 g in the compartment `s-2` of `s`, and a test client requests the intermediate list with `location=s-1`
- **THEN** its row shows 3 g and its details list the first two vessels alone

#### Scenario: Natural order of storage places
- **WHEN** a compartment holds boxes `box-1` (`Box 1`), `box-16` (`Box 16`) and `box-2` (`Box 2`), each holding an item, and a test client requests the storage places page, the item list filter and a form's place choice
- **THEN** all three list `Box 1`, `Box 2`, `Box 16` in that order
