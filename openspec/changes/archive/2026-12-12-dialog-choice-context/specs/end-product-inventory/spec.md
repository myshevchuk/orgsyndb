## MODIFIED Requirements

### Requirement: Item list
`/inventory/end-products/` SHALL list the items under the heading `Endprodukte` (`End products`); `/inventory/` redirects to it. It shows them in one of two views, `Tabelle` (`Table`) and `Details` (`Details`). Both views show its table, with these columns in this order:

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

GET parameters select the items listed: `q` those in whose article number, category's label or German label, or note, or in whose substance's name, German name or short name, the text is found regardless of case; `category` those of the article category with that ID; `location` those at the top-level storage location with that ID or a place under it (the ID of a place that is not a storage location, or a value that names no place, matching none); `place` those at the storage place with that ID or a place under it (Storage places), cleared automatically (including from the pushed URL, header links, and stock links) when `location` names a known top-level storage location and `place` names a known storage place that does not lie at or under `location`; `container` those of that size and unit, given as the size without trailing zeros and the unit's code, such as `2.5 mg` or `10 umol`; and `stock` those at that level, a value that names no level selecting every item. The page shows the value of each filter in force, offers each category and container in use, offers the `Lagerort` (`Storage location`) filter inside an always-present refresh target when the `Lagerort` column is shown (top-level storage locations of items admitted by all filters except `location` and `place`, in natural order, plus an active `location` not among them), offers the `Fach / Box` (`Compartment / Box`) filter narrowed to the chosen `location` when one is active (sub-places below the top-level location, plus the top-level location itself in single-location mode when an admitted item sits directly at it, labelled by sub-path when single-location or when `location` is chosen and by full path when multi-location with no `location` chosen, plus any remaining active `place` not among them), and offers each level with the number of items at it that the other filters admit, linking to the list with those filters and that level.

A user switches between the views; the browser remembers the view last chosen in the cookie `item-list-view`, `table` or `details`, and the list opens in that view, in the table view without it or with another value. The address does not name the view.

One item listed is selected: the one `selected=<id>` names among those listed; without it, or naming none of them, the first item listed, and none when the list is empty. The selected row is marked in both views. In either view, a click without a modifier key in a row, but not on its links or its check box, selects its item, and so do the arrow keys up and down; a link in a row leads where it links. Selecting an item loads its details in place; once they have arrived its row is marked and the address names it in `selected`, so that a reload selects the same item. The marked row and the address name the item whose details the list holds, also while another item's details are loading and when loading them fails. Filtering the list and changing its order keep the selected item while the list still holds it.

The details view shows, with the table, the details of the selected item: its article number, name and container; its quantity with its level, and its coverage; its place as its full path, `nicht hinterlegt` (`not recorded`) when it is not set; each open vessel of its substance with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page, and the number of containers the bulk would still fill (Filling from bulk); its consumption: the current year's so far, the means per year and per quarter, `–` for a mean there is not, and the consumption of each quarter of the current year and of the two years before it, with each year's sum, the quarters to come left empty, and the years whose quarters hold an entered value above zero; its note; and a link to its page, and for a signed-in user the item page's links but `Stornieren` (Item page) — including `Abfüllen` (`Fill`) only when the item's substance has at least one open vessel.

A signed-in user sees a link `Neues Gebinde` (`New item`) to `/inventory/end-products/new/`, which opens the form with the selected item's article filled in (web-app "Choices set by the opener"), and, in the row of each item that has an article number, a check box `item` with the item's id, belonging to a form that requests the open-delivery form `/inventory/deliveries/open/new/` (Open deliveries) with the button `Auswahl abgeben` (`Deliver selection`). On paper the list prints every row of its table, without the details.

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
- **WHEN** the database holds two items at the level ok and one at low in the category `a`, and one dormant item in `b`, and a test client requests the list with `category=<a>`, a term's name in angle brackets in a query, such as `<a>`, standing for that term's ID
- **THEN** the list offers ok with 2 items, low with 1 and each other level with 0, and links low to the list with `category=<a>` and `stock=low`

#### Scenario: One level exactly
- **WHEN** the database holds items at the levels out, critical and low, and a test client requests the list with `stock=critical`
- **THEN** it lists the item at critical alone

#### Scenario: New items marked
- **WHEN** on 2026-11-04 one item has the `stocked_on` 2026-02-01, another 2025-12-31, and a third none
- **THEN** the list marks the first `neu` and neither other

#### Scenario: Locations collapsed for a single storage location
- **WHEN** one item is kept in the box `c-2-7`, labelled `Box 7`, of the compartment `c-2`, labelled `Fach 2`, of the storage location `c`, labelled `Schrank`, another in the compartment `c-10`, labelled `Fach 10`, of `c`, and a test client requests the list, once with `place=<c-2>`, a term's name in angle brackets in a query, such as `<c-2>`, standing for that term's ID
- **THEN** the table omits the `Lagerort` column and filter, the `Fach / Box` cells show `Fach 2 › Box 7` (with `title="Schrank › Fach 2 › Box 7"`) and `Fach 10` (with `title="Schrank › Fach 10"`), the details pane still shows the full path `Schrank › Fach 2 › Box 7`, and the filtered request lists the first item alone

#### Scenario: Locations split for multiple storage locations
- **WHEN** one item is kept in `Schrank 1 › Fach 2 › Box 7` (`c1-2-7`), another directly in `Schrank 1` (`c1`), and a third in `Schrank 2 › Fach 1` (`c2-1`), and a test client requests the list, then with `location=<c1>`, then with `location=<c2>&place=<c1-2-7>` (with `HX-Request: true`), then with `location=<c1>&place=<c1>`, and then with `location=<c1-2-7>`, a term's name in angle brackets in a query, such as `<c1>`, standing for that term's ID
- **THEN** the first response shows both `Lagerort` and `Fach / Box` columns and filters, with `Schrank 1` / `Fach 2 › Box 7`, `Schrank 1` / empty, and `Schrank 2` / `Fach 1`; the second lists only the two `Schrank 1` items and narrows `Fach / Box` options to `Schrank 1`'s sub-places labelled by sub-path; the third clears the mismatched `place` from the rows, `HX-Push-Url`, header links, and stock links and lists the `Schrank 2` item; the fourth keeps `place=<c1>` selected and lists both `Schrank 1` items; and the fifth lists no items while keeping `Schrank 1 › Fach 2 › Box 7` offered in `Lagerort`

#### Scenario: Ticking rows
- **WHEN** a signed-in user requests the list holding items `CH-0012` and `CH-0010` and an item without an article number
- **THEN** the rows of `CH-0012` and `CH-0010` hold a check box `item` with their ids and the third none, and the form of the boxes requests `/inventory/deliveries/open/new/` by GET

#### Scenario: Filters
- **WHEN** the database holds `CH-0012` `(E)-Zimtsäure` of 100 mg in `acids` labelled `Säuren` with the note `Kühlschrank`, `CH-0010` `Aspirin` of 1 g in `acids` and `CH-0016` `Isopentylacetat` of 100 mg in `esters` labelled `Ester`, and a test client requests the list with `q=ZIMT`, with `q=kühl`, with `category=<esters>`, with `q=säure` and with `container=100 mg`, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** the lists show `CH-0012`; `CH-0012`; `CH-0016`; `CH-0010` and `CH-0012`; and `CH-0016` and `CH-0012`, in the order of their categories; and each filter shows the value requested, the category by its shown label

#### Scenario: The view from the cookie
- **WHEN** a test client requests the list without a cookie, with the cookie `item-list-view` set to `details`, then to `table`, and then to `other`
- **THEN** the second answer shows the details view and the others the table view, and no answer's links name a view

#### Scenario: Details of an item
- **WHEN** on 2026-11-04 an item `CH-0012` `(E)-Zimtsäure` of 100 mg holding 3 containers has no place, the entered values 4 for each quarter of 2024 and 6, 5 and 7 for the first three quarters of 2026, and a delivery of 2 dated 2026-10-15, an open vessel of the batch `B-7` holding `50` mg of its substance lies in `Kühlschrank 2`, and a test client requests the list with `selected` naming that item
- **THEN** the details show `CH-0012`, `(E)-Zimtsäure`, `100 mg` and 3 containers with their level, `nicht hinterlegt` for the place, `Kühlschrank 2` and `B-7`, linking to the vessel's page, the consumption 4, 4, 4, 4 and 16 for 2024, 0, 0, 0, 0 and 0 for 2025, and 6, 5, 7, 2 and 20 for 2026, name 2024 and 2026 as holding entered values, and link to the item's page

#### Scenario: The first item selected
- **WHEN** the database holds `A-1` in the category `acids` labelled `Säuren` and `A-2` in `esters` labelled `Ester`, and a test client requests the list, then with `selected` naming no item, then with `category=<acids>` and `selected` naming `A-2`, and then with `category=bases` and `selected` naming `A-2`, a term's name in angle brackets in a query, such as `<acids>`, standing for that term's ID
- **THEN** the first two lists mark the row of `A-2` and show its details, the third marks the row of `A-1` and show its details, and the fourth marks no row and shows none, in either view

#### Scenario: The selection kept
- **WHEN** the database holds `A-2` and `A-3` in `esters` and `A-1` in `acids`, and a test client requests the list with `category=<esters>` and `selected` naming `A-3`, then with `category=<esters>` alone, then with `category=<esters>` and `selected` naming `A-1`, and then with `category=bases`, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** the filter form holds `selected` and the list's links to its stock levels, to its other orders and to its reset name it in `selected`: `A-3` in the first answer, `A-2` in the second and third, and in the fourth neither the form nor those links hold `selected`

#### Scenario: Links in the details
- **WHEN** a signed-in user requests the list with `selected` naming an item without an article number and without an open bulk vessel, then after an open bulk vessel of its substance is added, and a visitor requests it
- **THEN** without an open bulk vessel the user's details link `Bestand korrigieren` and `Bearbeiten`, and none of `Abfüllen`, `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`; with an open bulk vessel `Abfüllen` is also linked; the visitor's details hold none of these links

#### Scenario: Another item in place
- **WHEN** a test client requests the list with `category=<esters>` holding `A-2` and `A-3`, then, as htmx does, the details the row of `A-3` loads in place, and then the same address without htmx, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** the second answer holds the details of `A-3` alone, as the list with `selected` naming `A-3` shows them; the third redirects to the list with `selected` naming `A-3`

### Requirement: Batch list
`/inventory/batches/` SHALL list the batches, of every substance, with the columns `Charge`, `Name`, `Artikelnr.`, `Herkunft`, `Laborjournal`, `Datum`, `Ausbeute` and `Bestand` (`Batch`, `Name`, `Article no.`, `Source`, `Lab notebook`, `Date`, `Yield`, `Stock`): the batch as it shows, linking to its page; its substance's name, linking to the substance's page; the article number of the substance's article, empty when there is none; the source, `hergestellt` followed for a batch made by a step by its task's number linking to the task's page, or `gekauft` followed by the supplier when there is one; the journal entry, linking to its notebook's page; the date; the yield; and the amount in its open vessels by unit, `–` when it has none. The batches are ordered by date, newest first and batches without one last, then newest first. The GET parameter `q` lists the batches in whose number, supplier's batch number or supplier's label or German label, or in whose substance's name or German name, the text is found regardless of case; the form keeps its value. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/`, which opens the form with the selected batch's substance filled in (web-app "Choices set by the opener").

#### Scenario: Batches of either source
- **WHEN** the database holds a made batch `KL0412` of `(E)-Cinnamic acid` dated 2026-10-30, made by a step of task `T-007` and naming the journal entry `AE-1/9`, with an open vessel of `2` g, and a batch of `Acetophenone` bought from `Sigma` dated 2026-11-02 without vessels, and a test client requests the batch list
- **THEN** it lists the bought batch first, with an empty article number, `gekauft · Sigma` and `–`, and then `KL0412` with `CH-0012`, `hergestellt · T-007` linking to the task's page, `AE-1/9` linking to `/journal/AE-1/` and `2 g`

#### Scenario: Searching batches
- **WHEN** the same database is listed with `q=kl04` and with `q=sigma`
- **THEN** the first lists `KL0412` alone and the second the bought batch alone

### Requirement: Lists by substance
`/inventory/intermediates/` and `/inventory/chemicals/` SHALL list the substances that have an open vessel of the category `Zwischenprodukte` and of `Handelschemikalien` respectively (Stock categories), one row per substance, under the headings `Zwischenprodukte` (`Intermediates`) and `Handelschemikalien` (`Commercial chemicals`), and ordered by the substance's name regardless of case. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/` on the intermediate list and `Wareneingang` (`Goods receipt`) to `/inventory/batches/new/?source=bought` on the commercial chemical list, each opening the form with the selected substance filled in (web-app "Choices set by the opener").

A row's cells describe the substance's open vessels of the list's category that the filters admit, its vessels for short. Locations are ordered by their paths as web-app "Main lists" orders text; other texts regardless of case.

- `Substanz` (`Substance`): the substance's name, linking to its page, followed on the intermediate list by its chemical classes, by label, and on the commercial chemical list by its short name and CAS number where it has them; and the mark `+gekauft` (`+bought`) on the intermediate list, `+hergestellt` (`+made`) on the commercial chemical list, when the substance has an open vessel of the other of the two categories, whatever the filters;
- `Menge` (`Amount`): the amount in its vessels summed per unit, the units in the order `mg`, `g`, `µmol`, `mmol`;
- `Gefäße` (`Vessels`): their number, followed on the intermediate list by `<n> Kolben` (`<n> in flask`) when flasks are among them, and on the commercial chemical list by `(<n> versiegelt)` (`(<n> sealed)`) when sealed vessels are among them;
- `Ort` (`Location`): from the stored vessels, the location they all share, else the first followed by `+<n>`, the number of other locations, a stored vessel without a location counting as the location `nicht hinterlegt` (`not recorded`), placed last; then, on the intermediate list, `im Kolben` (`in flask`) when flasks are among them, alone when all are flasks; a flask's own location is not shown;
- on the intermediate list, `Herkunft` (`Source`): the numbers of the tasks whose steps made the batches, linking to the tasks' pages, in the order of the tasks' numbers by value, at most two followed by `+<n>`, then `ohne Auftrag` (`no task`) when a batch was made by no step, alone when none was; and `Alter` (`Age`): the age of the newest and of the oldest batch date among its vessels, joined by ` – `, or one when the two read alike, `–` when no batch has a date, and marked as old, in a `span.age-old`, when the oldest age is a year or more;
- on the commercial chemical list, `Gruppe` (`Group`): the substance's inventory group; `Lieferanten` (`Suppliers`): the suppliers of the batches, `unbekannt` (`unknown`) for a batch without one, the first followed by `+<n>`, the number of the others; and `Angebrochen` (`Opened`): the earliest `opened_on` among its vessels, or `versiegelt` (`sealed`) when all are sealed.

An age runs from a batch's date to today in whole calendar months, a month being complete on the same day of the month, or on a shorter month's last day: `heute` (`today`) for today, `1 Tag` (`1 day`) and `<n> Tage` (`<n> days`) below one month, `<n> Mon.` (`<n> mo.`) below twelve months, and `<y> J` (`<y> y`) or `<y> J <m> Mon.` (`<y> y <m> mo.`) from twelve months.

GET parameters filter the list and keep their values; a filter on vessels admits vessels, and a row is listed while it has at least one vessel the filters admit:

- on both lists, `q`: vessels in whose substance's name, German name, short name or CAS number, or in whose batch's number, supplier's batch or supplier's label or German label, the text is found regardless of case, and on the intermediate list also in the number of the task that made the batch; and `location`: stored vessels at the storage place with that ID or a place under it, flasks never;
- on the intermediate list, `class`: substances filed under the chemical class with that ID or under a class filed below it, at any depth; `flask=1`: flasks; and `old=1`: vessels whose batch's age is a year or more;
- on the commercial chemical list, `group`: substances filed under the inventory group with that ID or under a group filed below it, at any depth; `supplier`: vessels of batches bought from the supplier with that ID; and `sealed=1`: sealed vessels.

A `class` or `group` value that names no term lists none. The page offers the places of the category's open stored vessels and those above them, as Storage places states, and each supplier of its bought batches by its shown label, and each term of the chemical classes or inventory groups in the order of the vocabulary's page; the value in force is offered even when no vessel has it any more. The list shows its substances in the views `Tabelle` and `Details`, remembered in the cookies `intermediate-list-view` and `chemical-list-view`, with one substance selected by `selected=<id>`, `<id>` its ID, as the item list does with its items.

The details view shows, with the table, the selected substance and its vessels, the same vessels its row describes: its name, linking to its page, and for a signed-in user `Neue Charge` to `/inventory/batches/new/?substance=<id>&fixed=1` on the intermediate list and `Wareneingang` to `/inventory/batches/new/?substance=<id>&source=bought&fixed=1` on the commercial chemical list, each fixing the substance (web-app "Choices set by the opener"); and its lot table, a table of its vessels, ordered by their batch's date, oldest first and vessels without one last, then by id, with the columns `Gefäß`, `Charge`, `Menge`, `Ort`, `Herkunft` and `Datum` (`Vessel`, `Batch`, `Amount`, `Location`, `Source`, `Date`), and on the commercial chemical list `Angebrochen am` (`Opened on`) after `Datum`: `#<id>`, linking to the vessel's page; the batch, linking to its page; the amount; the location, `nicht hinterlegt` without one, or `Kolben` (`Flask`) for a flask; for a made batch the task's number linking to its page and the step's label, or `ohne Auftrag` when no step made it, followed by the journal entry linking to its notebook's page where the batch names one, and for a bought batch the supplier and the supplier's article number; the batch's date; and the `opened_on` or `versiegelt`. Each row of the lot table carries `data-item` with the vessel's id, and the lot table sorts in the browser (web-app "Widgets").

One vessel of the lot table is selected, its lot: the one `lot=<id>` names among the vessels the table lists, else the first. Its row carries `aria-current="true"`, and a click without a modifier key in a row, not on its links, or the arrow keys up and down within the lot table, select another lot without changing the selected substance. With the lot table the details show the lot's details as the vessel list's details show a vessel (Vessel details): its note, its five newest movements and, for a signed-in user, `Entnahme` (`Withdraw`) on an open vessel, `Umfüllen` (`Transfer`), `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and `Entsorgen` (`Dispose`) on an open flask of a task that is not closed, which open the vessel's forms in a dialog over the page (web-app "Form dialogs"). The lot's details come from `/inventory/intermediates/<substance>/lots/<id>/` and `/inventory/chemicals/<substance>/lots/<id>/`, `<substance>` the substance's ID, which answer an htmx request with the lot's details alone and set `HX-Replace-Url` to the list's URL with the active filters, `selected` naming the substance and `lot` naming the vessel, vary on `HX-Request` and `HX-Current-URL`, and redirect any other request there; an ID or a value that names no open vessel of the substance in the list's category answers 404, and so does an id of a vessel the active filters, those of a same-host `HX-Current-URL`, else of the request's query, do not admit. The list's address names the resolved `lot` whenever a lot is selected, as it names the resolved `selected`. The substance's details endpoint answers the selection of a substance: it shows and names the first vessel of its lot table as the lot, whatever `lot` the request or `HX-Current-URL` carries, and names no lot when the filters admit none of its vessels.

The list selects only among the substances it lists, so after a save that leaves the selected substance no vessel the filters admit, the first substance listed is selected, and none when the list is empty. Details requested directly for a substance that has open vessels of the category, none of which the filters admit, show `Keine Gefäße` (`No vessels`) in place of the table.

#### Scenario: Intermediates by substance
- **WHEN** `Acetophenone`, which has no article, has a flask of a batch made by a step of task `T-021` holding `1` g, a stored vessel of the same batch holding `1,5` g in `Chemikalienschrank 3` and one of a batch made by a step of `T-008` holding `12` g there, and a bought vessel, and a test client requests the intermediate list
- **THEN** it shows one row of `Acetophenone` with `14,5 g`, `3` and `1 Kolben`, `Chemikalienschrank 3` and `im Kolben`, `T-008` and `T-021`, and the mark `+gekauft`

#### Scenario: Commercial chemicals by substance
- **WHEN** `Benzaldehyde`, which has no article, has a bottle bought from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, and one bought from `TCI` holding `100` g in `Kühlschrank 2`, sealed, and a test client requests the commercial chemical list
- **THEN** it shows one row of `Benzaldehyde` with `141 g`, `2 (1 versiegelt)`, `Kühlschrank 1 +1`, `Sigma-Aldrich +1` and `05.03.2026`

#### Scenario: Filters narrow the sums
- **WHEN** the same database is listed with `supplier=<tci>`, and then with `sealed=1`, a term's name in angle brackets in a query, such as `<tci>`, standing for that term's ID
- **THEN** both show the row of `Benzaldehyde` with `100 g`, one vessel, `Kühlschrank 2`, `TCI` and `versiegelt`, and its details list that bottle alone

#### Scenario: Locations not recorded
- **WHEN** a substance has two bought bottles, one in `Regal 10` and one without a location, and another substance a flask alone on the intermediate list
- **THEN** the first row shows `Regal 10 +1`, its details `nicht hinterlegt` for the second bottle, and the second row `im Kolben`

#### Scenario: Containers of the selected substance
- **WHEN** a signed-in user with the cookie `intermediate-list-view` set to `details` requests the intermediate list with `selected=<id>`, `<id>` the ID of `Acetophenone`
- **THEN** the lot table shows the three vessels of `Acetophenone`, the flask with `Kolben` and `T-021`; the first is the selected lot, whose details offer `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog; and the details link `Neue Charge` to `/inventory/batches/new/?substance=<id>&fixed=1`

#### Scenario: Booking in a dialog
- **WHEN** a signed-in user selects a vessel holding `12` g as the lot, opens its `Entnahme` and books `2` g into a step of a running task
- **THEN** the dialog closes, the row shows the substance's amount `2` g lower, the lot table and the lot's details show the vessel with `10 g`, and the list's selection, lot and view are unchanged

#### Scenario: The last admitted bottle opened
- **WHEN** with `sealed=1` the commercial chemical list shows `Benzaldehyde` and `Toluene`, `Benzaldehyde` selected with one sealed bottle, and a signed-in user books a withdrawal from that bottle in its dialog; and then, with `Toluene` alone left and selected, books one from its only sealed bottle
- **THEN** after the first save the list shows `Toluene` alone, selected, and the address names it; after the second the list shows no substance and the details none

#### Scenario: One bottle with its movements
- **WHEN** a substance has a single bought vessel, from which two withdrawals were booked, and a test client requests the commercial chemical list with `selected` naming it and the cookie `chemical-list-view` set to `details`
- **THEN** the lot table lists that vessel alone, selected, and the lot's details show its opening and two withdrawals, the newest first

#### Scenario: Ages
- **WHEN** on 2026-11-24 one substance has intermediates of batches dated 2026-11-20 and 2026-04-06, another has one of a batch dated 2025-05-01, and a third one of a batch dated 2025-11-24
- **THEN** the first row's age shows `4 Tage – 7 Mon.` with no `span.age-old`, the second row's `1 J 6 Mon.` and the third row's `1 J`, both in a `span.age-old`, and `old=1` lists the second and third substances alone

#### Scenario: Month ends
- **WHEN** on 2026-02-28 a batch is dated 2026-01-31, and on 2026-02-27 another is dated 2026-01-31
- **THEN** the first shows `1 Mon.` and the second `27 Tage`

#### Scenario: Classes below a class
- **WHEN** `Acetophenone` has the chemical class `aryl-ketones`, filed under `ketones`, and a test client requests the intermediate list with `class=<ketones>`, and with `class=nothing`, a term's name in angle brackets in a query, such as `<ketones>`, standing for that term's ID
- **THEN** the first lists `Acetophenone` and the second lists no substance

#### Scenario: Selecting a lot
- **WHEN** `Acetophenone` has three stored intermediate vessels in the storage location `shelf-1`, labelled `Regal 1`, and a test client requests the intermediate list with `selected=<a>`, `<a>` the ID of `Acetophenone`, and `lot` naming the second, then with `lot` naming a vessel of another substance, and then requests the second vessel's lot details with `HX-Request: true` and a same-host `HX-Current-URL` of `/inventory/intermediates/?location=<shelf-1>&selected=<a>`, and once without htmx, a term's name in angle brackets in a query, such as `<a>`, standing for that term's ID
- **THEN** the first page marks the second vessel's row and shows its details; the second marks the first vessel's row; the htmx answer holds the lot's details alone, varies on `HX-Request` and `HX-Current-URL`, and sets `HX-Replace-Url` to `/inventory/intermediates/?location=<shelf-1>&selected=<a>&lot=<id>`; and the other answer redirects to the list with `selected=<a>` and `lot=<id>`

#### Scenario: A lot the filters hide
- **WHEN** `Benzaldehyde` has an opened and a sealed bottle, and a test client requests the opened bottle's lot details at `/inventory/chemicals/<b>/lots/<id>/`, `<b>` the ID of `Benzaldehyde`, with `HX-Request: true` and a same-host `HX-Current-URL` of `/inventory/chemicals/?sealed=1&selected=<b>`
- **THEN** it answers 404

#### Scenario: The selected lot opened
- **WHEN** with `sealed=1` the commercial chemical list shows `Benzaldehyde` with two sealed bottles, the second selected as the lot, and a signed-in user books a withdrawal from it in its dialog
- **THEN** after the save `Benzaldehyde` stays selected, the lot table lists the first bottle alone, it is the lot, its row is marked and its details shown, and the address names it as `lot`

#### Scenario: A new substance brings its first lot
- **WHEN** a test client requests `/inventory/intermediates/<id>/` with `HX-Request: true` and a same-host `HX-Current-URL` naming another substance and one of its lots
- **THEN** `HX-Replace-Url` names `selected=<id>` and `lot` naming the first vessel of the lot table of the substance `<id>`, not the earlier lot

#### Scenario: A lot of another substance
- **WHEN** a test client requests `/inventory/intermediates/<a>/lots/<id>/`, `<a>` the ID of `Acetophenone`, with `<id>` naming a vessel of another substance, and `/inventory/chemicals/<a>/lots/<id>/` with `<id>` naming an intermediate vessel of `Acetophenone`
- **THEN** both answer 404

### Requirement: Article page
`/inventory/articles/<id>/`, `<id>` the ID of the article's substance, SHALL show an article and its sizes. Its heading is the article number and the article's name, the shown name of its substance, as `<number> · <name>`, or the name alone for an article without an article number. It shows the substance, linking to its page (lab-registry "Registry pages"), and the category, `–` when it has none, and its data in widgets (web-app "Widgets"), titled:

- `Gebinde` (`Containers`): every item of the article, those whose `status` is `active` first and then the others, each group in the order of containers (Items). Each row holds the item's container, linking to the item's page; its `status` when it is not `active`; its quantity with its level (Stock levels); its mean per year and its current year's consumption (Consumption), `–` for a mean there is not; and its runway on hand (production-planning "Runway"), or `–` for an item without demand. It reads `Keine` (`None`) for an article without items.
- `Prognose` (`Forecast`): the article's forecast, as `production-planning` states under Article forecast.
- `Bulk`: each open vessel of the article's substance, with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page; or `Keine` (`None`).
- `Aufgaben` (`Tasks`): the tasks that match the article (production-planning "Matching tasks and articles"), running ones first, then planned ones, each of these by number, then the others by end date, newest first, those without one last, then by number, each with its number linking to its page and its state, a planned or running one marked `verspätet` (`late`) when its slack is below zero; or `Keine` (`None`).
- `Änderungen` (`History`): the article's change history (web-app "Change history").

The page's back link (web-app "Back links") leads to the article list with the article selected (Article list). A signed-in user sees: for an article without an article number, the button `Artikelnr. eintragen` (`Enter article number`), opening the article number form in a dialog; `Neues Gebinde` (`New item`), opening `/inventory/end-products/new/?article=<id>&fixed=1` in a dialog with the article fixed (web-app "Choices set by the opener"); and `Bearbeiten` (`Edit`), opening `/inventory/articles/<id>/edit/` in a dialog (web-app "Form dialogs"). An `<id>` that names no substance, and the ID of a substance without an article, answer 404. The page needs no sign-in.

#### Scenario: Sizes of an article
- **WHEN** the article `CH-0012` `(E)-Zimtsäure` has items of 1 g with the `status` `discontinued`, of 500 mg and of 100 mg, and a test client requests its page
- **THEN** the page is headed `CH-0012 · (E)-Zimtsäure`, and its part `Gebinde` lists 100 mg, 500 mg and 1 g in this order, each linking to its item's page, the last with `auslaufend`

#### Scenario: An article without an article number
- **WHEN** the article of the substance `Neuverbindung 9` has no article number and one item of 10 mg, and a test client requests its page
- **THEN** the page is headed `Neuverbindung 9`, lists the item, and its part `Prognose` says `Kein Verbrauch, keine Prognose.`

#### Scenario: No article, no page
- **WHEN** a test client requests `/inventory/articles/0/` and the page of a substance that has no article
- **THEN** both answer 404

#### Scenario: Entering the article number
- **WHEN** the articles `CH-0029` and `CH-0030` exist and a signed-in user opens, from the page of an article without an article number, `Artikelnr. eintragen`, and posts the number suggested
- **THEN** the form suggests `CH-0031`, and after the post the article has `CH-0031` and its page shows it in the heading and no longer offers `Artikelnr. eintragen`

### Requirement: Article list
`/inventory/end-products/articles/` SHALL list every article, with the columns `Artikelnr.`, `Name`, `Kategorie`, `Eingeführt` and `Erste Lieferung` (`Article no.`, `Name`, `Category`, `Introduced`, `First delivery`): the article number, empty for an article without one; the article's name, linking to the article's page (Article page); its category, `–` when it has none; the day it was introduced, `–` when it has none; and the day of its first delivery, `–` when it has none. The first delivery is the earliest of the deliveries and lines of historical notes of its items that count as consumption (Consumption): a delivery that is neither reversed nor for own use, dated the day it was made whether a delivery note names it or not, or a line of a historical note that is not reversed, dated by its note. The day it was introduced is the earliest of the `stocked_on` of its items (Items) and its first delivery. Its default order is by `Artikelnr.` ascending: by article number, articles without one last, then by name regardless of case; every column sorts (web-app "Main lists").

GET parameters select the articles listed and keep their values: `q` those in whose article number, category's label or German label, or in whose substance's name or German name, the text is found regardless of case; `category` those of the article category with that ID, the page offering each category in use; and `unnumbered=1` (`Ohne Artikelnr.`, `Without article no.`) those without an article number. The list shows its articles in the views `Tabelle` and `Details`, remembered in the cookie `article-list-view`, with one article selected by `selected=<id>`, the ID of its substance. The details view shows, with the table, the selected article under its heading (Article page), with a link to the article's page and its parts `Artikeldaten` (`Article data`), `Gebinde`, `Prognose`, `Bulk` and `Aufgaben` as the article's page shows them, its change history left to the page. Its details endpoint is `/inventory/end-products/articles/<id>/`; an `<id>` that names no article answers 404. A signed-in user sees the link `Neuer Artikel` (`New article`) to `/inventory/end-products/new-article/`, and in the details of an article: `Artikelnr. eintragen` (`Enter article number`) when it has none, `Neues Gebinde` (`New item`) to `/inventory/end-products/new/?article=<id>&fixed=1`, fixing the article (web-app "Choices set by the opener"), and `Bearbeiten` (`Edit`) to `/inventory/articles/<id>/edit/`, each opening its form in a dialog over the list (web-app "Form dialogs"). The list needs no sign-in.

#### Scenario: Articles and their dates
- **WHEN** the article `CH-0012` of `(E)-Cinnamic acid`, German name `(E)-Zimtsäure`, of the category `esters` labelled `Esters` and `Ester`, has an item A with the `stocked_on` 2021-01-10, delivered on a note of 2021-02-03, and an item B with the `stocked_on` 2026-11-04, delivered on a historical note of 2019-06-01; the article of `New compound 9`, German name `Neuverbindung 9`, has no number, no category, one item without `stocked_on` and no delivery; and a test client requests the article list on a German site, then with `q=esters`
- **THEN** it lists `CH-0012` first, with `(E)-Zimtsäure`, `Ester`, `01.06.2019` as introduced and `01.06.2019` as first delivery, and then `Neuverbindung 9` with an empty `Artikelnr.` and `–` for its category and both days, its name linking to `/inventory/articles/<id>/`, `<id>` its substance's ID; the second list holds `CH-0012` alone

#### Scenario: Deliveries that do not count
- **WHEN** an article's item has a historical note of 2026-01-05 that is reversed, a delivery on a note of 2026-02-01 that is reversed, a delivery for own use of 2026-03-01, an open delivery of 2026-04-02 later collected on a note of 2026-04-10, and the `stocked_on` 2026-05-01
- **THEN** the article list shows `02.04.2026` as its first delivery and as the day it was introduced

#### Scenario: Articles without a number
- **WHEN** the database holds the articles `CH-0012` of `(E)-Cinnamic acid`, German name `(E)-Zimtsäure`, and `Neuverbindung 9`, without a number, and a test client requests the article list with `unnumbered=1`, and with `q=zimt`
- **THEN** the first lists `Neuverbindung 9` alone and the second `CH-0012` alone

#### Scenario: Details of an article
- **WHEN** a signed-in user requests the article list with `selected=<id>`, `<id>` the ID of the substance of the article of `Neuverbindung 9`, that article having no number and one item of 10 mg
- **THEN** the details are headed `Neuverbindung 9`, link to `/inventory/articles/<id>/`, list the item of 10 mg under `Gebinde`, and offer `Artikelnr. eintragen`, `Neues Gebinde` (with `?article=<id>&fixed=1`), and `Bearbeiten` opening their forms in dialogs; a visitor's details offer none of those links
