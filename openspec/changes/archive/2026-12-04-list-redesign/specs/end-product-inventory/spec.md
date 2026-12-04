## MODIFIED Requirements

### Requirement: Item list
`/lab/inventory/end-products/` SHALL list the items under the heading `Endprodukte` (`End products`); `/lab/inventory/` redirects to it. It shows them in one of two views, `Tabelle` (`Table`) and `Details` (`Details`). Both views show its table, with these columns in this order:

- the article number, linking to the item's page;
- the name, linking to its article's page (Article page), followed by the mark `neu` (`new`), a `sup.mark-new`, for a new item;
- the category;
- the container;
- the quantity, its cell carrying its level as Stock levels states;
- the mean per year and the current year's consumption, each cell carrying its heat as Consumption heat states;
- the coverage;
- the storage location (`Lagerort`, `Storage location`, sort key `location`), shown automatically when the items in the database with a storage place span two or more top-level storage locations or when the `location` filter is in force, and omitted otherwise;
- the compartment and box (`Fach / Box`, `Compartment / Box`, sort key `place`), showing the item's path below its top-level storage location (empty for an item placed directly at a top-level location when the `Lagerort` column is shown, and that top-level location's shown label when the `Lagerort` column is omitted), with the place's full path in the cell's `title`;
- the item's bulk (Filling from bulk) by unit.

By default the rows are ordered by the category's shown label as web-app "Main lists" orders text, items without one last, then by article number, items without one after the others and by name regardless of case, then by container (Items).

GET parameters select the items listed: `q` those in whose article number, category's label or German label, or note, or in whose substance's key, name, German name or short name, the text is found regardless of case; `category` those of the article category with that key; `location` those at the top-level storage location with that key or a place under it (a non-root place key or unknown key matching none); `place` those at the storage place with that key or a place under it (Storage places), cleared automatically (including from the pushed URL, header links, and stock links) when `location` names a known top-level storage location and `place` names a known storage place that does not lie at or under `location`; `container` those of that size and unit, given as the size without trailing zeros and the unit's code, such as `2.5 mg` or `10 umol`; and `stock` those at that level, a value that names no level selecting every item. The page shows the value of each filter in force, offers each category and container in use, offers the `Lagerort` (`Storage location`) filter inside an always-present refresh target when the `Lagerort` column is shown (top-level storage locations of items admitted by all filters except `location` and `place`, in natural order, plus an active `location` not among them), offers the `Fach / Box` (`Compartment / Box`) filter narrowed to the chosen `location` when one is active (sub-places below the top-level location, plus the top-level location itself in single-location mode when an admitted item sits directly at it, labelled by sub-path when single-location or when `location` is chosen and by full path when multi-location with no `location` chosen, plus any remaining active `place` not among them), and offers each level with the number of items at it that the other filters admit, linking to the list with those filters and that level.

A user switches between the views; the browser remembers the view last chosen in the cookie `item-list-view`, `table` or `details`, and the list opens in that view, in the table view without it or with another value. The address does not name the view.

One item listed is selected: the one `selected=<id>` names among those listed; without it, or naming none of them, the first item listed, and none when the list is empty. The selected row is marked in both views. In either view, a click without a modifier key in a row, but not on its links or its check box, selects its item, and so do the arrow keys up and down; a link in a row leads where it links. Selecting an item loads its details in place; once they have arrived its row is marked and the address names it in `selected`, so that a reload selects the same item. The marked row and the address name the item whose details the list holds, also while another item's details are loading and when loading them fails. Filtering the list and changing its order keep the selected item while the list still holds it.

The details view shows, with the table, the details of the selected item: its article number, name and container; its quantity with its level, and its coverage; its place as its full path, `nicht hinterlegt` (`not recorded`) when it is not set; each open vessel of its substance with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page, and the number of containers the bulk would still fill (Filling from bulk); its consumption: the current year's so far, the means per year and per quarter, `–` for a mean there is not, and the consumption of each quarter of the current year and of the two years before it, with each year's sum, the quarters to come left empty, and the years whose quarters hold an entered value above zero; its note; and a link to its page, and for a signed-in user the item page's links but `Stornieren` (Item page).

A signed-in user sees a link `Neues Gebinde` (`New item`), and, in the row of each item that has an article number, a check box `item` with the item's id, belonging to a form that requests the open-delivery form `/lab/inventory/deliveries/open/new/` (Open deliveries) with the button `Auswahl abgeben` (`Deliver selection`). On paper the list prints every row of its table, without the details.

#### Scenario: Items without an article number last
- **WHEN** the database holds items `CH-0012`, `Neuverbindung 9` without an article number, `CH-0001` and `Brücke 3` without an article number, none with a category, and a test client requests the list
- **THEN** the rows show `CH-0001`, `CH-0012`, `Brücke 3` and `Neuverbindung 9`, and every name links to its article's page

#### Scenario: By category first
- **WHEN** the database holds `A-2` in the category `esters` labelled `Ester`, `A-1` in `acids` labelled `Säuren`, `A-3` in `esters`, `A-5` in `charge-10` labelled `Charge 10`, `A-6` in `charge-2` labelled `Charge 2` and `A-4` without a category, and a test client requests the list, then with the category column sorted descending
- **THEN** the rows show `A-6`, `A-5`, `A-2`, `A-3`, `A-1` and `A-4`, then `A-1`, `A-2`, `A-3`, `A-5`, `A-6` and `A-4`

#### Scenario: Sizes by amount
- **WHEN** the database holds `CH-0012` in 1 g, 100 mg and 500 mg, and a test client requests the list
- **THEN** the rows show 100 mg, 500 mg and 1 g in this order

#### Scenario: Numbers alone
- **WHEN** an item at the level low holds 3 containers and a test client requests the list
- **THEN** its stock cell carries `level-low` and the title `niedrig`, holds `niedrig` in a `span.visually-hidden`, and shows `3` and no other text

#### Scenario: Levels with their counts
- **WHEN** the database holds two items at the level ok and one at low in the category `a`, and one dormant item in `b`, and a test client requests the list with `category=a`
- **THEN** the list offers ok with 2 items, low with 1 and each other level with 0, and links low to the list with `category=a` and `stock=low`

#### Scenario: One level exactly
- **WHEN** the database holds items at the levels out, critical and low, and a test client requests the list with `stock=critical`
- **THEN** it lists the item at critical alone

#### Scenario: New items marked
- **WHEN** on 2026-11-04 one item has the `stocked_on` 2026-02-01, another 2025-12-31, and a third none
- **THEN** the list marks the first `neu` and neither other

#### Scenario: Locations collapsed for a single storage location
- **WHEN** one item is kept in the box `c-2-7`, labelled `Box 7`, of the compartment `c-2`, labelled `Fach 2`, of the storage location `c`, labelled `Schrank`, another in the compartment `c-10`, labelled `Fach 10`, of `c`, and a test client requests the list, once with `place=c-2`
- **THEN** the table omits the `Lagerort` column and filter, the `Fach / Box` cells show `Fach 2 › Box 7` (with `title="Schrank › Fach 2 › Box 7"`) and `Fach 10` (with `title="Schrank › Fach 10"`), the details pane still shows the full path `Schrank › Fach 2 › Box 7`, and the filtered request lists the first item alone

#### Scenario: Locations split for multiple storage locations
- **WHEN** one item is kept in `Schrank 1 › Fach 2 › Box 7` (`c1-2-7`), another directly in `Schrank 1` (`c1`), and a third in `Schrank 2 › Fach 1` (`c2-1`), and a test client requests the list, then with `location=c1`, then with `location=c2&place=c1-2-7` (with `HX-Request: true`), then with `location=c1&place=c1`, and then with `location=c1-2-7`
- **THEN** the first response shows both `Lagerort` and `Fach / Box` columns and filters, with `Schrank 1` / `Fach 2 › Box 7`, `Schrank 1` / empty, and `Schrank 2` / `Fach 1`; the second lists only the two `Schrank 1` items and narrows `Fach / Box` options to `Schrank 1`'s sub-places labelled by sub-path; the third clears the mismatched `place` from the rows, `HX-Push-Url`, header links, and stock links and lists the `Schrank 2` item; the fourth keeps `place=c1` selected and lists both `Schrank 1` items; and the fifth lists no items while keeping `c1-2-7` offered in `Lagerort`

#### Scenario: Ticking rows
- **WHEN** a signed-in user requests the list holding items `CH-0012` and `CH-0010` and an item without an article number
- **THEN** the rows of `CH-0012` and `CH-0010` hold a check box `item` with their ids and the third none, and the form of the boxes requests `/lab/inventory/deliveries/open/new/` by GET

#### Scenario: Filters
- **WHEN** the database holds `CH-0012` `(E)-Zimtsäure` of 100 mg in `acids` labelled `Säuren` with the note `Kühlschrank`, `CH-0010` `Aspirin` of 1 g in `acids` and `CH-0016` `Isopentylacetat` of 100 mg in `esters` labelled `Ester`, and a test client requests the list with `q=ZIMT`, with `q=kühl`, with `category=esters`, with `q=säure` and with `container=100 mg`
- **THEN** the lists show `CH-0012`; `CH-0012`; `CH-0016`; `CH-0010` and `CH-0012`; and `CH-0016` and `CH-0012`, in the order of their categories; and each filter shows the value requested, the category by its shown label

#### Scenario: The view from the cookie
- **WHEN** a test client requests the list without a cookie, with the cookie `item-list-view` set to `details`, then to `table`, and then to `other`
- **THEN** the second answer shows the details view and the others the table view, and no answer's links name a view

#### Scenario: Details of an item
- **WHEN** on 2026-11-04 an item `CH-0012` `(E)-Zimtsäure` of 100 mg holding 3 containers has no place, the entered values 4 for each quarter of 2024 and 6, 5 and 7 for the first three quarters of 2026, and a delivery of 2 dated 2026-10-15, an open vessel of the batch `B-7` holding `50` mg of its substance lies in `Kühlschrank 2`, and a test client requests the list with `selected` naming that item
- **THEN** the details show `CH-0012`, `(E)-Zimtsäure`, `100 mg` and 3 containers with their level, `nicht hinterlegt` for the place, `Kühlschrank 2` and `B-7`, linking to the vessel's page, the consumption 4, 4, 4, 4 and 16 for 2024, 0, 0, 0, 0 and 0 for 2025, and 6, 5, 7, 2 and 20 for 2026, name 2024 and 2026 as holding entered values, and link to the item's page

#### Scenario: The first item selected
- **WHEN** the database holds `A-1` in the category `acids` labelled `Säuren` and `A-2` in `esters` labelled `Ester`, and a test client requests the list, then with `selected` naming no item, then with `category=acids` and `selected` naming `A-2`, and then with `category=bases` and `selected` naming `A-2`
- **THEN** the first two lists mark the row of `A-2` and show its details, the third marks the row of `A-1` and show its details, and the fourth marks no row and shows none, in either view

#### Scenario: The selection kept
- **WHEN** the database holds `A-2` and `A-3` in `esters` and `A-1` in `acids`, and a test client requests the list with `category=esters` and `selected` naming `A-3`, then with `category=esters` alone, then with `category=esters` and `selected` naming `A-1`, and then with `category=bases`
- **THEN** the filter form holds `selected` and the list's links to its stock levels, to its other orders and to its reset name it in `selected`: `A-3` in the first answer, `A-2` in the second and third, and in the fourth neither the form nor those links hold `selected`

#### Scenario: Links in the details
- **WHEN** a signed-in user requests the list with `selected` naming an item without an article number, and a visitor requests it
- **THEN** the user's details link `Abfüllen`, `Bestand korrigieren` and `Bearbeiten`, and none of `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`; the visitor's details hold none of these links

#### Scenario: Another item in place
- **WHEN** a test client requests the list with `category=esters` holding `A-2` and `A-3`, then, as htmx does, the details the row of `A-3` loads in place, and then the same address without htmx
- **THEN** the second answer holds the details of `A-3` alone, as the list with `selected` naming `A-3` shows them; the third redirects to the list with `selected` naming `A-3`

### Requirement: Storage places
The `inventory` package SHALL keep the storage places (`Lagerorte`, `Storage places`), a vocabulary whose terms follow the rules of an article category's (Article categories), each term with a change history, outside the registry's snapshot and taking no lock of the snapshot's, and each filed under a parent of its own or none, at most three levels deep: a place without a parent is a storage location (`Lagerort`), such as a cupboard or a fridge; one under a storage location a compartment (`Fach`); and one under a compartment a box (`Box`). A place under a box is refused, and so is a parent that is the place itself or a place filed under it, or that would put a place filed under it below the third level. A place shows as its path: the shown labels of its storage location, its compartment and itself, from the top down, joined by ` › `. An item and a vessel each name at most one place, at any level; a place that an item or a vessel names, or that has a place under it, cannot be deleted. Wherever a page, list, form or history shows an item's place or a vessel's location, it shows the place's path, and a place since deleted as `–`, except the item list's table, which splits or collapses the top-level storage location as Item list states; where a list orders by it, it orders the shown text as web-app "Main lists" orders text. A filter by a place admits the records at that place itself and at every place under it; it is given the place's key. At each level of the tree, sibling storage places are ordered naturally by their shown label as web-app "Main lists" orders text (digit runs by value, such as `Box 1`, `Box 2`, `Box 16`), then by key. A list offers, in the order of the storage places' page and each as its path (except the item list's `Lagerort` and `Fach / Box` filters, which follow Item list), the places of the records it lists without that filter and every place above one, and the place in force even when no record names it any more; a key that names no place lists none and is offered as the key itself.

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
