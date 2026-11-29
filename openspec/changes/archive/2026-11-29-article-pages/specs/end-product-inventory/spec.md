## ADDED Requirements
### Requirement: Article page
`/lab/inventory/articles/<key>/`, `<key>` the key of the article's substance, SHALL show an article and its sizes. Its heading is the article number and the article's name, the shown name of its substance, as `<number> · <name>`, or the name alone for an article without an article number. It shows the substance, linking to its page (lab-registry "Registry pages"), and the category, `–` when it has none, and its data in widgets (web-app "Widgets"), titled:

- `Gebinde` (`Containers`): every item of the article, those whose `status` is `active` first and then the others, each group in the order of containers (Items). Each row holds the item's container, linking to the item's page; its `status` when it is not `active`; its quantity with its level (Stock levels); its mean per year and its current year's consumption (Consumption), `–` for a mean there is not; and its runway on hand (production-planning "Runway"), or `–` for an item without demand. It reads `Keine` (`None`) for an article without items.
- `Prognose` (`Forecast`): the article's forecast, as `production-planning` states under Article forecast.
- `Bulk`: each open vessel of the article's substance, with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page; or `Keine` (`None`).
- `Aufgaben` (`Tasks`): the tasks that match the article (production-planning "Matching tasks and articles"), running ones first, then planned ones, each of these by number, then the others by end date, newest first, those without one last, then by number, each with its number linking to its page and its state, a planned or running one marked `verspätet` (`late`) when its slack is below zero; or `Keine` (`None`).
- `Änderungen` (`History`): the article's change history (web-app "Change history").

The page's back link (web-app "Back links") leads to the item list with the article's first item in the order of the `Gebinde` part selected, or to `/lab/inventory/end-products/` without `selected` for an article without items. A key that names no substance, and the key of a substance without an article, answer 404. The page needs no sign-in.

#### Scenario: Sizes of an article
- **WHEN** the article `CH-0012` `(E)-Zimtsäure` has items of 1 g with the `status` `discontinued`, of 500 mg and of 100 mg, and a test client requests `/lab/inventory/articles/cinnamic-acid/`
- **THEN** the page is headed `CH-0012 · (E)-Zimtsäure`, and its part `Gebinde` lists 100 mg, 500 mg and 1 g in this order, each linking to its item's page, the last with `auslaufend`

#### Scenario: An article without an article number
- **WHEN** the article of the substance `new-compound-9`, named `Neuverbindung 9`, has no article number and one item of 10 mg, and a test client requests its page
- **THEN** the page is headed `Neuverbindung 9`, lists the item, and its part `Prognose` says `Kein Verbrauch, keine Prognose.`

#### Scenario: No article, no page
- **WHEN** a test client requests `/lab/inventory/articles/nope/` and the page of a substance that has no article
- **THEN** both answer 404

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
- the compartment, the box, and the item's bulk (Filling from bulk) by unit.

By default the rows are ordered by category regardless of case, items without one last, then by article number, items without one after the others and by name regardless of case, then by container (Items).

GET parameters select the items listed: `q` those in whose article number, category or note, or in whose substance's key, name, German name or short name, the text is found regardless of case; `category` and `compartment` those with that value; `container` those of that size and unit, given as the size without trailing zeros and the unit's code, such as `2.5 mg` or `10 umol`; and `stock` those at that level, a value that names no level selecting every item. The page shows the value of each filter in force, offers each category, container and compartment in use, and offers each level with the number of items at it that the other filters admit, linking to the list with those filters and that level.

A user switches between the views; the browser remembers the view last chosen in the cookie `item-list-view`, `table` or `details`, and the list opens in that view, in the table view without it or with another value. The address does not name the view.

One item listed is selected: the one `selected=<id>` names among those listed; without it, or naming none of them, the first item listed, and none when the list is empty. The selected row is marked in both views. In either view, a click without a modifier key in a row, but not on its links or its check box, selects its item, and so do the arrow keys up and down; a link in a row leads where it links. Selecting an item loads its details in place; once they have arrived its row is marked and the address names it in `selected`, so that a reload selects the same item. The marked row and the address name the item whose details the list holds, also while another item's details are loading and when loading them fails. Filtering the list and changing its order keep the selected item while the list still holds it.

The details view shows, with the table, the details of the selected item: its article number, name and container; its quantity with its level, and its coverage; its compartment and box, each `nicht hinterlegt` (`not recorded`) when it is not set; each open vessel of its substance with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page, and the number of containers the bulk would still fill (Filling from bulk); its consumption: the current year's so far, the means per year and per quarter, `–` for a mean there is not, and the consumption of each quarter of the current year and of the two years before it, with each year's sum, the quarters to come left empty, and the years whose quarters hold an entered value above zero; its note; and a link to its page, and for a signed-in user the item page's links but `Stornieren` (Item page).

A signed-in user sees a link `Neues Gebinde` (`New item`), and, in the row of each item that has an article number, a check box `item` with the item's id, belonging to a form that requests `/lab/inventory/deliveries/new/` with the button `Lieferschein mit Auswahl` (`Delivery note from selection`). On paper the list prints every row of its table, without the details.

#### Scenario: Items without an article number last
- **WHEN** the database holds items `CH-0012`, `Neuverbindung 9` without an article number, `CH-0001` and `Brücke 3` without an article number, none with a category, and a test client requests the list
- **THEN** the rows show `CH-0001`, `CH-0012`, `Brücke 3` and `Neuverbindung 9`, and every name links to its article's page

#### Scenario: By category first
- **WHEN** the database holds `A-2` in the category `Ester`, `A-1` in `Säuren`, `A-3` in `Ester` and `A-4` without a category, and a test client requests the list
- **THEN** the rows show `A-2`, `A-3`, `A-1` and `A-4`

#### Scenario: Sizes by amount
- **WHEN** the database holds `CH-0012` in 1 g, 100 mg and 500 mg, and a test client requests the list
- **THEN** the rows show 100 mg, 500 mg and 1 g in this order

#### Scenario: Numbers alone
- **WHEN** an item at the level low holds 3 containers and a test client requests the list
- **THEN** its stock cell carries `level-low` and the title `niedrig`, holds `niedrig` in a `span.visually-hidden`, and shows `3` and no other text

#### Scenario: Levels with their counts
- **WHEN** the database holds two items at the level ok and one at low in the category `A`, and one dormant item in `B`, and a test client requests the list with `category=A`
- **THEN** the list offers ok with 2 items, low with 1 and each other level with 0, and links low to the list with `category=A` and `stock=low`

#### Scenario: One level exactly
- **WHEN** the database holds items at the levels out, critical and low, and a test client requests the list with `stock=critical`
- **THEN** it lists the item at critical alone

#### Scenario: New items marked
- **WHEN** on 2026-11-04 one item has the `stocked_on` 2026-02-01, another 2025-12-31, and a third none
- **THEN** the list marks the first `neu` and neither other

#### Scenario: Locations
- **WHEN** one item is kept in compartment `2`, box `7`, another in compartment `10`, box `7`, and a test client requests the list, once with `compartment=2`
- **THEN** each row shows its compartment and box, and the request lists the first item alone

#### Scenario: Ticking rows
- **WHEN** a signed-in user requests the list holding items `CH-0012` and `CH-0010` and an item without an article number
- **THEN** the rows of `CH-0012` and `CH-0010` hold a check box `item` with their ids and the third none, and the form of the boxes requests `/lab/inventory/deliveries/new/` by GET

#### Scenario: Filters
- **WHEN** the database holds `CH-0012` `(E)-Zimtsäure` of 100 mg in `Säuren` with the note `Kühlschrank`, `CH-0010` `Aspirin` of 1 g in `Säuren` and `CH-0016` `Isopentylacetat` of 100 mg in `Ester`, and a test client requests the list with `q=ZIMT`, with `q=kühl`, with `category=Ester` and with `container=100 mg`
- **THEN** the lists show `CH-0012`; `CH-0012`; `CH-0016`; and `CH-0016` and `CH-0012`, in the order of their categories; and each filter shows the value requested

#### Scenario: The view from the cookie
- **WHEN** a test client requests the list without a cookie, with the cookie `item-list-view` set to `details`, then to `table`, and then to `other`
- **THEN** the second answer shows the details view and the others the table view, and no answer's links name a view

#### Scenario: Details of an item
- **WHEN** on 2026-11-04 an item `CH-0012` `(E)-Zimtsäure` of 100 mg holding 3 containers has no compartment or box, the entered values 4 for each quarter of 2024 and 6, 5 and 7 for the first three quarters of 2026, and a delivery of 2 dated 2026-10-15, an open vessel of the batch `B-7` holding `50` mg of its substance lies in `Kühlschrank 2`, and a test client requests the list with `selected` naming that item
- **THEN** the details show `CH-0012`, `(E)-Zimtsäure`, `100 mg` and 3 containers with their level, `nicht hinterlegt` for the compartment and the box, `Kühlschrank 2` and `B-7`, linking to the vessel's page, the consumption 4, 4, 4, 4 and 16 for 2024, 0, 0, 0, 0 and 0 for 2025, and 6, 5, 7, 2 and 20 for 2026, name 2024 and 2026 as holding entered values, and link to the item's page

#### Scenario: The first item selected
- **WHEN** the database holds `A-1` in the category `Säuren` and `A-2` in `Ester`, and a test client requests the list, then with `selected` naming no item, then with `category=Säuren` and `selected` naming `A-2`, and then with `category=Basen` and `selected` naming `A-2`
- **THEN** the first two lists mark the row of `A-2` and show its details, the third marks the row of `A-1` and show its details, and the fourth marks no row and shows none, in either view

#### Scenario: The selection kept
- **WHEN** the database holds `A-2` and `A-3` in `Ester` and `A-1` in `Säuren`, and a test client requests the list with `category=Ester` and `selected` naming `A-3`, then with `category=Ester` alone, then with `category=Ester` and `selected` naming `A-1`, and then with `category=Basen`
- **THEN** the filter form holds `selected` and the list's links to its stock levels, to its other orders and to its reset name it in `selected`: `A-3` in the first answer, `A-2` in the second and third, and in the fourth neither the form nor those links hold `selected`

#### Scenario: Links in the details
- **WHEN** a signed-in user requests the list with `selected` naming an item without an article number, and a visitor requests it
- **THEN** the user's details link `Artikelnr. eintragen`, `Abfüllen`, `Bestand korrigieren` and `Bearbeiten`, and neither `Abgabe buchen` nor `Verbrauch nachtragen`; the visitor's details hold none of these links

#### Scenario: Another item in place
- **WHEN** a test client requests the list with `category=Ester` holding `A-2` and `A-3`, then, as htmx does, the details the row of `A-3` loads in place, and then the same address without htmx
- **THEN** the second answer holds the details of `A-3` alone, as the list with `selected` naming `A-3` shows them; the third redirects to the list with `selected` naming `A-3`

### Requirement: Item page
`/lab/inventory/items/<id>/` SHALL show the article number and name as heading, or the name alone for an item without an article number, followed by the mark `neu` for a new item; the substance, linking to its page; the category, size and note; the `status` when it is not `active`; the `stocked_on`, `–` when there is none; the compartment and the box, `–` for each that is not set; the quantity with its level; its containers by batch (Stock by batch): each batch holding containers of the item, linking to its page, with their count, then `unbekannt` (`unknown`) with the containers of unknown batch when there are any; the means and coverage; the current year's consumption; a chart of the consumption of each quarter of the two complete years before the current one and of the current year, an inline `svg` with one bar per quarter titled with the quarter and its value and, when the item has a mean, a line at the mean per quarter, followed by a table of each quarter's entered value, deliveries and total, and its own use (`Eigener Bedarf`, `Own use`) (Consumption), in which a signed-in user sees beside each quarter's entered value a link to the consumption form for that quarter (Inventory forms), `Ändern` (`Change`) where the quarter has an entered value and `Nachtragen` (`Enter`) where it has none, except on the page of an item without an article number, beside a quarter that has not begun, and beside a quarter that holds lines of a historical note that is not reversed (Consumption), and each such link opens its form in a dialog over the page (web-app "Form dialogs"); the movements in booking order, newest first, with date, booking time, kind, count, quantity after, batch, linking to its page or `unbekannt` for the share of unknown batch, the user's initials, the delivery note with its number and recipient, `offen` (`open`) and the recipient for an open delivery, or `Eigener Bedarf` for a delivery for own use (Open deliveries), the note, and the mark `storniert` (`reversed`) on a reversed movement; its bulk (Filling from bulk): the open vessels of its substance, each with its batch and amount and linking to its page, and the number of containers they would fill; under `Prognose` (`Forecast`), the item's forecast, as `production-planning` states under Item forecast, which leaves the figures of the article to its page (Article page); and the change history, which includes that of the item's entered consumption: each entry, change and removal of a quarter's value, headed `Verbrauch Q<quarter> <year>` (`Consumption Q<quarter> <year>`), with the old and new count, `–` standing for none; the entries of item and entered consumption are shown together, newest first, and of entries made at the same moment those of the entered consumption first. A signed-in user sees the links `Abgabe buchen` (`Book delivery`), to the new delivery note with the item in its first line, `Ohne Lieferschein abgeben` (`Deliver without note`), to the open-delivery form with the item in its first row (Open deliveries), `Abfüllen` (`Fill`), `Bestand korrigieren` (`Correct count`), `Verbrauch nachtragen` (`Enter consumption`), `Bearbeiten` (`Edit`), and `Stornieren` (`Reverse`) beside each delivery and filling not yet reversed; for an item without an article number, `Artikelnr. eintragen` (`Enter article number`), to its edit form, takes the place of `Abgabe buchen`, `Ohne Lieferschein abgeben` is left out, and `Verbrauch nachtragen` is left out. An unknown id answers 404.

#### Scenario: Chart and ledger
- **WHEN** on 2026-11-04 a test client requests the page of an item with entered values for three quarters of 2025 and two deliveries in 2026
- **THEN** the `svg` has twelve bars, the table lists the same values, and the movements list the deliveries before the opening count

#### Scenario: Page of a position without an article number
- **WHEN** a signed-in user requests the page of an item of 10 mg of the substance `new-compound-9`, named `Neuverbindung 9`, without an article number
- **THEN** its heading is `Neuverbindung 9`, its substance links to `/lab/registry/substances/new-compound-9/`, and it links `Artikelnr. eintragen` to its edit form and has neither `Abgabe buchen` nor `Verbrauch nachtragen`

#### Scenario: A discontinued size
- **WHEN** a test client requests the page of an item with the `status` `discontinued`, 4 containers and the `stocked_on` 2024-03-01
- **THEN** it shows `auslaufend`, `01.03.2024`, and 4 with the class `level-dormant` and the text `ruhend`

#### Scenario: Changing a quarter's entered value
- **WHEN** on 2026-11-04 a signed-in user requests the page of an item with an article number that has the entered value 40 for the third quarter of 2026, the entered value 0 for the second quarter of 2025, no value for the second quarter of 2026, and a historical note with a line of the item dated in the first quarter of 2026
- **THEN** the row of the third quarter of 2026 links `Ändern` to `/lab/inventory/items/<id>/consumption/?year=2026&quarter=3`, the second quarter of 2025 links `Ändern` to the form for it, the second quarter of 2026 links `Nachtragen` to the form for it, the first quarter of 2026 has no such link, and each link opens in a dialog

#### Scenario: History of entered consumption
- **WHEN** user `KL` enters 400 for the third quarter of 2026 of an item, then changes the item's note, then enters 40 for the same quarter, then removes it, and a test client requests the item's page
- **THEN** its history holds, newest first, an entry headed `Verbrauch Q3 2026` changing the count from 40 to `–`, one changing it from 400 to 40, the item's change of its note, and one headed `Verbrauch Q3 2026` changing the count from `–` to 400, each naming `KL`

#### Scenario: Containers by batch
- **WHEN** an item holds 3 containers of `KL0412`, none of `KL0413` and 2 of unknown batch, and a test client requests its page
- **THEN** its containers by batch are `KL0412` with 3, linking to the batch's page, and `unbekannt` with 2, and `KL0413` is not among them

#### Scenario: An open delivery in the ledger
- **WHEN** an item has an open delivery of 2 containers to `AK Weber` and a delivery for own use of 1, and a signed-in user requests its page
- **THEN** the ledger's row of the first shows `offen` and `AK Weber` where a delivery's note shows, that of the second `Eigener Bedarf`, and each has `Stornieren`, and the page links `Ohne Lieferschein abgeben` to `/lab/inventory/deliveries/open/new/?item=<id>`

#### Scenario: Back to the article
- **WHEN** a test client requests the page of the 500 mg item of `CH-0012` `(E)-Zimtsäure`
- **THEN** its back link reads `CH-0012 · (E)-Zimtsäure` and leads to `/lab/inventory/articles/cinnamic-acid/`

### Requirement: Bulk list
`/lab/inventory/end-products/bulk/` SHALL list the open vessels of every substance that has an article, flasks and vessels of bought batches among them, with the columns `Artikel`, `Gefäß`, `Charge`, `Herkunft`, `Menge`, `Ort`, `Datum` and `Reicht für` (`Article`, `Vessel`, `Batch`, `Source`, `Amount`, `Location`, `Date`, `Fills`): the article number, `ohne Nr.` (`no number`) for an article without one, and the substance's name, linking to the article's page (Article page); `#<id>`, linking to the vessel's page; the batch, linking to its page; the batch's source as the batch list shows it; the amount; the location, or `Kolben` (`Flask`) for a flask; the batch's date; and, for each item of the article, by size, the number of its containers the vessel would fill as Filling from bulk counts it, shown as `<number> × <size>` and joined by `oder` (`or`), or `Molmasse fehlt` (`Molar mass missing`) for an item the vessel does not convert into. For a signed-in user each such alternative links to that item's filling form with the vessel chosen. The vessels are ordered by article number, articles without one last and by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id.

GET parameters select the vessels listed and keep their values: `q` those in whose article number, or in whose substance's key, name or German name, or batch number or supplier's batch, the text is found regardless of case; `location` those at that location; `source`, `made` or `bought`, those of batches of that source; and `flask=1` the flasks alone. The page offers each location in use. The list shows its vessels in the views `Tabelle` and `Details`, remembered in the cookie `bulk-list-view`, with one vessel selected by `selected=<id>`, as the item list does with its items. The details view shows, with the table, the selected vessel: its batch, source, amount, location, the containers it would fill, and its five newest movements as the vessel page shows them, with a link to the vessel's page. A signed-in user sees a link `Neue Charge` (`New batch`).

#### Scenario: Vessels of end products
- **WHEN** the database holds an item `CH-0012` of 100 mg and one of 1 g of `cinnamic-acid`, whose substance has the molar mass 148.16, a stored vessel of a made batch of it holding `2,5` g, its task's flask holding `4` g, a vessel of a bought batch of it holding `50` g, and a vessel of a made batch of `acetophenone`, which has no article, and a test client requests the bulk list
- **THEN** it lists the three vessels of `cinnamic-acid` and not the vessel of `acetophenone`, the flask with `Kolben`, the bought vessel with `gekauft`, and the stored vessel with `25 × 100 mg oder 2 × 1 g`

#### Scenario: A vessel that does not convert
- **WHEN** an item of 10 µmol of a substance without a molar mass has an open vessel of `600` mg
- **THEN** the bulk list shows `Molmasse fehlt` for that item in the vessel's row

#### Scenario: Filling from the bulk list
- **WHEN** a signed-in user requests the bulk list holding a vessel of `cinnamic-acid` and follows the alternative of its item of 100 mg
- **THEN** the filling form of that item opens with that vessel chosen

#### Scenario: Flasks alone
- **WHEN** the bulk list holds a flask and a stored vessel, and a test client requests it with `flask=1`
- **THEN** it lists the flask alone
