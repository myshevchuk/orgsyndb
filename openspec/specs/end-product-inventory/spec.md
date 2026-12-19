# end-product-inventory Specification

## Purpose
Count the lab's end products in the lab application: articles, each one substance of the registry with its article number and category; items, an article in containers of one size, kept by batch and changed only by movements, delivery notes current and historical, consumption per quarter with its means and coverage, stock levels, batches of every substance and the vessels that hold them, filling from vessels, their lists, pages and forms, and the admin.
## Requirements
### Requirement: Items
The `inventory` package SHALL keep items, each a container size of an article (Articles), with a change history:

- `article`, fixed once the item is created;
- `size`, a decimal greater than zero with up to three places, and `unit`, one of `mg`, `umol` (shown `µmol`), `g` and `mmol`;
- `quantity`, the whole number of containers left, at least zero, changed only by movements, the sum of the item's shares (Stock by batch);
- `note`, optional text;
- `status`, one of `active` (`aktiv`, `active`), the default, `not_needed` (`nicht benötigt`, `not needed`) and `discontinued` (`auslaufend`, `discontinued`), the state set by hand of a size that is set aside;
- `stocked_on` (`Im Bestand seit`, `In stock since`), the day the item entered stock, or none, never after today;
- `place` (`Lagerort`, `Storage place`), where its containers are kept, one of the storage places (Storage places), or none.

The first movement that leaves an item holding containers while it has no `stocked_on` sets it to that movement's date; it may be edited. An item whose `stocked_on` lies in the current calendar year is new (`neu`, `new`).

No two items of one article share size and unit. The size and unit are fixed once the item is created, in the views and the admin alike. An item's substance, name, article number and category are its article's, so every size of an article has the same substance and molar mass. An item without an article number, one whose article has none, cannot be delivered and cannot have consumption entered. An item shows as its article number, container and name, or as its container and name when it has no article number. Containers compare by amount: units of mass before units of amount of substance, then by size in mg or µmol.

#### Scenario: Substance through the article
- **WHEN** the demo data set is written and an item has the article number `CH-0012`
- **THEN** its substance is `(E)-Cinnamic acid`, and its name `(E)-Zimtsäure` links to `/registry/substances/<id>/`, `<id>` its ID, wherever it shows

#### Scenario: One article in two sizes
- **WHEN** the substance `(E)-Cinnamic acid` has an article and a signed-in user creates items of that article of 10 µmol and of 50 µmol, then a third of 10 µmol
- **THEN** the first two are saved, as sizes of one article, and the third is refused with an error at the size

#### Scenario: Positions without an article number
- **WHEN** a signed-in user creates an article of a substance `Neuverbindung 9` without an article number, and then creates an item of 10 mg of that article
- **THEN** the item is saved as the first size of that article, without an article number

#### Scenario: Stock entry by the first filling
- **WHEN** on 2026-11-04 a signed-in user creates an item with an opening count of 0, fills 3 containers from a vessel of its substance dated 2026-10-20, and fills 2 more dated 2026-11-02
- **THEN** its `stocked_on` is 2026-10-20 and it is new

#### Scenario: Stock entry by the opening count
- **WHEN** on 2026-11-04 a signed-in user creates an item with an opening count of 5, and then gives it the `stocked_on` 2019-05-02 in its edit form
- **THEN** its `stocked_on` was 2026-11-04 and is 2019-05-02, its history records the change, and it is not new

### Requirement: Item movements
Every change of an item's quantity SHALL be a movement holding `kind`, `count`, `quantity_after`, `batch`, `date`, `booked_at`, `user`, `note`, and `delivery_note`, `recipient`, `own_use`, `vessel_movement` and `reverses` where they apply. `batch` is the batch whose share the movement changes, and none for the share of unknown batch (Stock by batch):

- `opening` (`Anfangsbestand`, `Opening count`): the first movement of every item, its `count` the quantity entered on creation, in the batch entered or of unknown batch;
- `delivery` (`Abgabe`, `Delivery`): `count` containers out of the share of its batch, more than zero and at most what that share holds after any assignment, booked either as an open delivery (Open deliveries), naming no delivery note until a note collects it and dated the day it was made, or as a delivery for own use (Open deliveries), `own_use` on, naming no delivery note, ever, and dated the day it was made. A delivery's recipient is its delivery note's when it names one, `Eigener Bedarf` (`Own use`) for a delivery for own use, and otherwise the `recipient` chosen when it was booked (Recipients and suppliers);
- `assignment` (`Zuordnung`, `Assignment`): `count` containers of unknown batch, more than zero, given the batch the movement names. It is booked before the delivery it serves, with an open delivery or a delivery for own use, naming no delivery note, ever, and dated as that delivery. It leaves the quantity unchanged;
- `filling` (`Abfüllung`, `Filling`): `count` containers in, more than zero, taken from a vessel (Filling from bulk) into the share of the vessel's batch, `vessel_movement` the vessel's filling;
- `correction` (`Korrektur`, `Correction`): `count` the containers counted in the share the movement names, at least zero; the quantity changes by the difference, and a note is required;
- `reversal` (`Storno`, `Reversal`): undoes one delivery or filling, named by `reverses`, adding a delivery's count back to its batch's share or taking a filling's back from its batch's share, and returning a filling's amount to its vessel with a vessel reversal; a movement is reversed at most once, a reversal of a filling is refused when its batch's share holds fewer containers than it took in, and a note is required.

`date` is the day the movement took place, today by default and never after today; `booked_at` is the time it was booked. The quantity and the shares a movement changes are changed by atomic conditional updates in the transaction that stores the movement. Two bookings prepared from the same stock can therefore never take more than a share holds. `quantity_after` is the quantity after those updates. A refused movement changes nothing. Movements are never edited or deleted, in the views or the admin, except that a delivery note collecting an open delivery sets that delivery's `delivery_note`, once (Open deliveries), and that deleting an item in the admin deletes its opening movement with it.

#### Scenario: Delivery
- **WHEN** user `KL` books an open delivery to `Produktion` of 2 containers of the batch `KL0412` of an item holding 5 of that batch, and a note `LS-2026-117` then collects it
- **THEN** the item has 3, and its newest movement is a delivery of 2 with `quantity_after` 3, by `KL`, naming `KL0412` and that note

#### Scenario: Concurrent deliveries
- **WHEN** two deliveries of 4 of one batch are validated against an item holding 5 of that batch and none of unknown batch, and then stored one after the other
- **THEN** the first is stored, the second is refused, and the item has 1

#### Scenario: Correction needs a note
- **WHEN** a signed-in user posts a correction to 4 without a note
- **THEN** the form shows an error at the note and nothing changes

#### Scenario: Reversing a delivery
- **WHEN** a signed-in user reverses a delivery of 2 dated in the third quarter of 2026, with the note `falsch gebucht`
- **THEN** the item has 2 containers more, in the delivery's batch, the delivery no longer counts in that quarter's consumption, and a second reversal of it is refused

#### Scenario: A delivery takes its note's recipient
- **WHEN** an open delivery to the recipient `weber` is collected by a note, and a signed-in user then changes the note's recipient to `<weber-schulz>`, a term's name in angle brackets in a post, such as `<weber-schulz>`, standing for that term's ID
- **THEN** the delivery's recipient is `weber-schulz`

### Requirement: Delivery notes
The `inventory` package SHALL keep delivery notes (`Lieferscheine`), each with a change history: `number`, optional, at most 30 characters, unique among notes when given; `date`, never after today; `recipient`, optional, one of the recipients (Recipients and suppliers); `note`; `historical`; `reversed` and `reversal_note`, the flag of a reversed historical note and the note it was reversed with; `created_by` and `created_at`; and one or more lines, each an item with an article number, a `batch` of the item's substance and a `count` above zero, no item and batch twice in one note. A line of an item without an article number, a line without a batch, and a line whose batch is of another substance are refused, current or historical. A note shows as its number, or as `#<id>` when it has none.

A current note, `historical` off, is made only from open deliveries and books nothing: its lines record the deliveries it collects, all of one recipient, which is the note's (Open deliveries); the stock changed when those deliveries were booked. No note books a delivery. A historical note, `historical` on, records deliveries made before they could be booked, such as those of old paper delivery notes, and is entered with the historical delivery note form (Inventory forms): its lines change no quantity. A historical note is refused when one of its lines' items has an entered consumption value for the quarter of the note's date, and an entered value is refused for a quarter in which the item has lines of a historical note that is not reversed. A signed-in user may mark a historical note reversed, with a required note; a current note's deliveries are reversed one by one through their movements; a line of a current note shows as reversed when all its deliveries are, and as partly reversed when some are, and the note shows as reversed when all its deliveries are, and as partly reversed when some are. A note's date, kind and lines are fixed once it is created, its number, recipient and note may be edited, and no note is deleted, in the views or the admin.

#### Scenario: A note books no stock
- **WHEN** an item holds 5 containers of the batch `KL0412`, a signed-in user books an open delivery of 2 of it to `Produktion`, and then makes a note for `Produktion` from it
- **THEN** the item has 3 after the delivery and still 3 after the note, and the note has one line of 2 of `KL0412`

#### Scenario: Historical note
- **WHEN** a signed-in user enters a historical note dated 2025-03-12 with 4 containers of the batch `KL0412` of an item holding 5 that has no entered value for the first quarter of 2025
- **THEN** the item still has 5, and its consumption in the first quarter of 2025 is 4

#### Scenario: Historical note in a quarter with an entered value
- **WHEN** an item has the entered value 6 for the first quarter of 2025 and a signed-in user enters a historical note dated 2025-03-12 with a line of that item
- **THEN** the form shows an error at that line and nothing is saved

#### Scenario: First delivery needs the article number
- **WHEN** an item without an article number holds 5 containers and a signed-in user posts the open-delivery form with a row of 2 of it, and the historical delivery note form with the same row
- **THEN** neither form offers the item, each shows an error at that row's item, no delivery or note exists and the item keeps 5

#### Scenario: Two batches of one item
- **WHEN** a signed-in user enters a historical note with 2 containers of `KL0412` and 1 of `KL0413` of one item, and then posts another historical note with two rows of 1 of `KL0412` of that item
- **THEN** the first note has both lines, and the second form shows an error at its second row and saves nothing

#### Scenario: One of two batch lines reversed
- **WHEN** a current note dated in the third quarter of 2026 collects open deliveries of 2 containers of `KL0412` and 3 of `KL0413` of one item, both dated in that quarter, and a signed-in user reverses the delivery of `KL0412`
- **THEN** the item's consumption in that quarter is 3, the note shows as partly reversed, and on its page only the line of `KL0412` shows `storniert`

#### Scenario: A batch of another substance
- **WHEN** a signed-in user posts the open-delivery form, and then the historical delivery note form, with a row of an item of `(E)-Cinnamic acid` naming a batch of `Acetophenone`
- **THEN** each form shows an error at that row's batch and nothing is saved

### Requirement: Consumption
An item SHALL keep entered consumption per quarter, with a change history (web-app "Change history"), a whole number of containers of at least zero for a year and a quarter 1 to 4, not after the current quarter, at most one per quarter; entering a value replaces the quarter's earlier one, and entering none removes it. Entering a value for an item without an article number is refused, zero included. A quarter's consumption is its entered value, zero when there is none, plus the containers of the item's deliveries dated in it that are neither reversed nor for own use, whether a delivery note names them or not, each dated the day it was made, plus the counts of the item's lines of historical notes that are not reversed and are dated in it. A quarter's own use is the containers of the item's deliveries for own use dated in it that are not reversed, and its use is its consumption plus its own use. Quarters and years follow the calendar in `Europe/Berlin`.

The mean per year is the sum of the consumption of the complete calendar years before the current one, from the year of the item's first entered value, zero included, delivery or line of a historical note that counts as consumption, divided by the number of those years; with none, there is no mean. The mean per quarter is a quarter of the mean per year. An item whose consumption above zero all lies in the current year has projected means instead: the mean per quarter is the current year's consumption times 91.3125 divided by the number of days from the first day of the quarter of its first consumption above zero to today, today included, or by 91.3125 when that is fewer; the mean per year is four times that. The current year's consumption is that of the current year so far, shown beside the mean for comparison. The means of use per year and per quarter are found as the means are, from each quarter's use in place of its consumption: from the year of the item's first entered value, zero included, delivery or line of a historical note that is not reversed, and projected when all its use above zero lies in the current year. The coverage is the quantity divided by the mean of use per quarter, in quarters, and has no value without a mean above zero or for an item whose level is `dormant` or `undelivered`. Means and coverage show to one decimal place, rounded half up; levels compare the unrounded values.

#### Scenario: Means and coverage
- **WHEN** on 2026-11-04 an item with 3 containers has the entered value 4 for each quarter of 2024, 5 for each quarter of 2025 and 10 for the first quarter of 2026, and a delivery of 3 dated 2026-10-15
- **THEN** its mean per year is 18, its mean per quarter 4,5, its current year's consumption 13, its coverage 0,7 quarters, and its level low

#### Scenario: Years counted
- **WHEN** on 2026-11-04 one item has the entered value 0 for the third quarter of 2024 and 8 for each quarter of 2025, and another has entered values only in 2026
- **THEN** the first item's mean per year is 16, and the second's means are projected

#### Scenario: A reversed note does not start the history
- **WHEN** on 2026-11-04 an item has the entered value 8 for each quarter of 2025 and a historical note dated 2024-05-02, which is then reversed
- **THEN** its mean per year is 32

#### Scenario: Entered value removed for old notes
- **WHEN** an item has the entered value 6 for the first quarter of 2025, a signed-in user removes it, and then enters a historical note dated 2025-03-12 with 4 of that item
- **THEN** the note is saved and the quarter's consumption is 4

#### Scenario: No consumption without an article number
- **WHEN** a signed-in user enters 3, and then 0, for the second quarter of 2026 on an item without an article number
- **THEN** the form shows an error each time and the item has no entered value

#### Scenario: No value for a quarter to come
- **WHEN** on 2026-11-04 a signed-in user enters 3 for the first quarter of 2027, and then 3 for the fourth quarter of 2026
- **THEN** the first is refused with an error and the second is saved

#### Scenario: Projected means
- **WHEN** on 2026-11-04 an item with 3 containers has the entered value 6 for the second quarter of 2026 and no other consumption
- **THEN** its mean per quarter is 2,5, its mean per year 10,1 and its coverage 1,2 quarters, and its level is watch

#### Scenario: One early delivery
- **WHEN** on 2026-11-04 an item with 2 containers has a delivery of 3 dated 2026-10-15 and no other consumption
- **THEN** its projected mean per quarter is 3,0, its coverage 0,7 quarters and its level low

#### Scenario: No coverage for a dormant item
- **WHEN** on 2026-11-04 an item with 6 containers has the entered value 8 for each quarter of 2024 and nothing since
- **THEN** its mean per year is 16, it has no coverage, and its level is dormant

#### Scenario: A delivery counts on its own day
- **WHEN** on 2026-10-02 an item has an open delivery of 2 containers dated 2026-09-30, and a signed-in user makes a note dated 2026-10-02 from it
- **THEN** before and after the note the item's consumption in the third quarter of 2026 is 2 and in the fourth 0

#### Scenario: Own use counts in the coverage alone
- **WHEN** on 2026-11-04 an item with 3 containers has the entered value 2 for each quarter of 2025 and, in each quarter of 2025, a delivery for own use of 2 containers
- **THEN** each quarter of 2025 has the consumption 2 and the own use 2, the item's mean per year is 8 and its mean per quarter 2,0, and its coverage is 0,8 quarters and its level low

### Requirement: Stock levels
An item's level SHALL be the first of these that applies:

- `dormant` (`ruhend`, `dormant`): its `status` is `not_needed` or `discontinued`, or it has use above zero (Consumption) but none in the current calendar year or the one before;
- `undelivered` (`noch nie abgegeben`, `never delivered`): it has no use above zero;
- `out` (`aufgebraucht`, `out`): its quantity is zero;
- with its mean of use per quarter `Q` (Consumption), projected or not: `critical` (`kritisch`, `critical`) below `Q/2`, `low` (`niedrig`, `low`) below `Q`, and `watch` (`beobachten`, `watch`) below `2Q`;
- `ok` (`ausreichend`, `sufficient`) otherwise.

Every item therefore has a level. Their order, from the most urgent, is out, critical, low, watch, ok, undelivered and dormant; planning applies to no item whose level is dormant or undelivered. Wherever a quantity shows with its level, its element carries the class `level-<level>`; the item list shows the level's label as its cell's `title` and in a `span.visually-hidden`, and every other page as text. `lab.css` gives the seven classes red, orange, yellow, pale green, a darker green, light slate blue and dark grey backgrounds as colour tokens with a dark-scheme variant, each keeping the text at a WCAG 2 contrast ratio of at least 4.5:1 against its background, unrounded, in both schemes.

#### Scenario: Thresholds
- **WHEN** items with a mean per quarter of 4 and consumption in the current year have 0, 1, 2, 3, 4, 7 and 8 containers
- **THEN** their levels are out, critical, low, low, watch, watch and ok

#### Scenario: No consumption
- **WHEN** an item without entered values or deliveries has 2 containers
- **THEN** its level is undelivered and it has no coverage

#### Scenario: Set aside by hand
- **WHEN** an item with a mean per quarter of 4 and no container has the `status` `discontinued`, and another with 1 container the `status` `not_needed`
- **THEN** both are dormant

#### Scenario: Nothing asked for in two years
- **WHEN** on 2026-11-04 one item has the entered value 5 for the fourth quarter of 2024 and none since, and another has 5 for the first quarter of 2025 and none since
- **THEN** the first is dormant and the second is not

#### Scenario: Used in-house only
- **WHEN** on 2026-11-04 an item with 2 containers has no entered values and one delivery for own use of 3 containers dated 2026-10-15
- **THEN** it has no consumption and no consumption means, its coverage is 0,7 quarters, and its level is low

### Requirement: Filling from bulk
Filling an item SHALL name an open vessel of its substance and the amount taken from it, in the vessel's unit; a filling without a vessel is refused. The proposed amount is the count times the item's size, converted into the vessel's base unit and rounded half up to six places, shown in the vessel's unit. The filling form has, besides its button to book, a button `Menge vorschlagen` (`Propose amount`), which books nothing and shows the form again with the values entered and the amount set to the proposal for the count and vessel entered. When the amount is left empty, the proposed amount is booked. Units of the same kind convert by their factors: 1 g is 1000 mg, and 1 mmol is 1000 µmol. Mass and amount of substance convert through the molar mass of the item's substance in g/mol. Without that molar mass across kinds, nothing is proposed, the amount is required, and `Menge vorschlagen` shows an error at the amount. The item's filling and the vessel's filling are stored in one transaction. An amount above the vessel's, or one that rounds to zero, refuses both.

An item's bulk is the amount in the open vessels of its substance, flasks among them. The number of its containers the vessels would still fill is, for each open vessel that converts into the item's unit, its amount converted and divided by the size and rounded down, summed over the vessels. A vessel that does not convert is left out of that number and counted as not convertible.

#### Scenario: Filling with conversion
- **WHEN** an item `CH-0012` of 10 µmol, whose substance has the molar mass 148.16, has a vessel of `50` mg, and a signed-in user fills 5 containers from it
- **THEN** `Menge vorschlagen` shows the form with the amount `7,408` and books nothing; booking it gives the item 5 more containers, the vessel holds `42,592` mg, and the item's movement names the vessel's movement

#### Scenario: Small filling from a vessel in grams
- **WHEN** an item `CH-0012` of 10 µmol, whose substance has the molar mass 148.16, has a vessel of `1` g, and a signed-in user fills 1 container from it, leaving the amount empty
- **THEN** the vessel holds 998,5184 mg, shown as `0,999` g

#### Scenario: No filling without a vessel
- **WHEN** a signed-in user posts the filling form of an item with the count 3 and no vessel
- **THEN** the form shows an error at the vessel and the item keeps its quantity

#### Scenario: Containers from bulk
- **WHEN** an item `CH-0012` of 10 µmol, whose substance has the molar mass 148.16, has one open vessel of `50` mg
- **THEN** its bulk is `50 mg` and would fill 33 containers

#### Scenario: Vessels are not pooled
- **WHEN** an item of 10 mg has two open vessels of `6` mg
- **THEN** its bulk would fill 0 containers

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

### Requirement: Delivery list
`/inventory/deliveries/` SHALL list the delivery notes, under the heading `Lieferungen` (Delivery layers), newest date first, then newest booking first, each with its number linking to its page, date, recipient and number of lines, the mark `nachgetragen` (`entered later`) on a historical note and `storniert` (`reversed`) on a reversed one; a current note shows `storniert` when all its deliveries are reversed and `teilweise storniert` (`partly reversed`) when some are. GET parameters filter it and keep their values: `q`, text found regardless of case in the number or the recipient's label or German label, and `item`, an item's id. The list shows its notes in the views `Tabelle` and `Details`, remembered in the cookie `delivery-list-view`, with one note selected by `selected=<id>`, as the item list does with its items: the details view shows the selected note as its page shows it, with its marks, lines and a link to its page. `/inventory/deliveries/<id>/` shows one note with its lines, each with the article number, name, size, batch, linking to its page, the item's place and count, the mark `storniert` on a line of a current note whose deliveries are all reversed and `teilweise storniert` on one with some reversed, their movements, every delivery of a line among them, each with its own date, user and the mark `storniert` when it is reversed, and the change history, and an unknown id answers 404. A signed-in user sees a link `Neuer Lieferschein` (`New delivery note`) to the new delivery note form, which makes a note from open deliveries (Open deliveries).

#### Scenario: Deliveries of one item
- **WHEN** two notes have lines of an item and a third does not, and a test client requests the list with that item's id
- **THEN** it lists the two notes, the newer first

#### Scenario: A pick list
- **WHEN** a note has a line of an item kept in the box `Box 7` of the compartment `Fach 2` of the storage location `Schrank`, and a test client requests the note's page
- **THEN** the line shows `Schrank › Fach 2 › Box 7` in the column `Lagerort`

#### Scenario: Lines name their batch
- **WHEN** a note has a line of 2 containers of the batch `KL0412`, and a test client requests the note's page and the delivery list with `selected` naming the note
- **THEN** the page and the list's details show `KL0412` in that line, linking on the note's page to the batch's page

#### Scenario: A note in the details view
- **WHEN** a note `LS-2026-156` has lines of `CH-0013` and `CH-0016`, and a test client with the cookie `delivery-list-view` set to `details` requests the delivery list with `selected` naming it
- **THEN** the details show `LS-2026-156`, both lines with their batches and counts, and a link to the note's page

#### Scenario: A line of two deliveries
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated 2026-11-23 by `KL` and 2026-11-25 by `AS`, the delivery of 1 is reversed, and a test client requests the note's page and the delivery list
- **THEN** the page shows one line of 3 marked `teilweise storniert`, both deliveries with their dates and initials, only the one of 1 marked `storniert`, and the list shows the note as `teilweise storniert`

### Requirement: Item page
`/inventory/items/<id>/` SHALL show the article number and name as heading, or the name alone for an item without an article number, followed by the mark `neu` for a new item; the substance, linking to its page; the category, size and note; the `status` when it is not `active`; the `stocked_on`, `–` when there is none; the place, `–` when it is not set; the quantity with its level; its containers by batch (Stock by batch): each batch holding containers of the item, linking to its page, with their count, then `unbekannt` (`unknown`) with the containers of unknown batch when there are any; the means and coverage; the current year's consumption; a chart of the consumption of each quarter of the two complete years before the current one and of the current year, an inline `svg` with one bar per quarter titled with the quarter and its value and, when the item has a mean, a line at the mean per quarter, followed by a table of each quarter's entered value, deliveries and total, and its own use (`Eigener Bedarf`, `Own use`) (Consumption), in which a signed-in user sees beside each quarter's entered value a link to the consumption form for that quarter (Inventory forms), `Ändern` (`Change`) where the quarter has an entered value and `Nachtragen` (`Enter`) where it has none, except on the page of an item without an article number, beside a quarter that has not begun, and beside a quarter that holds lines of a historical note that is not reversed (Consumption), and each such link opens its form in a dialog over the page (web-app "Form dialogs"); the movements in booking order, newest first, with date, booking time, kind, count, quantity after, batch, linking to its page or `unbekannt` for the share of unknown batch, the user's initials, the delivery note with its number and recipient, `offen` (`open`) and the recipient for an open delivery, or `Eigener Bedarf` for a delivery for own use (Open deliveries), the note, and the mark `storniert` (`reversed`) on a reversed movement; its bulk (Filling from bulk): the open vessels of its substance, each with its batch, kind (marked `Kolben` for a flask, sorted by kind), and amount and linking to its page, and the number of containers they would fill; under `Prognose` (`Forecast`), the item's forecast, as `production-planning` states under Item forecast, which leaves the figures of the article to its page (Article page); and the change history, which includes that of the item's entered consumption: each entry, change and removal of a quarter's value, headed `Verbrauch Q<quarter> <year>` (`Consumption Q<quarter> <year>`), with the old and new count, `–` standing for none; the entries of item and entered consumption are shown together, newest first, and of entries made at the same moment those of the entered consumption first. A signed-in user sees the links `Abgabe buchen` (`Book delivery`), to the open-delivery form with the item in its first row (Open deliveries), `Abfüllen` (`Fill`) when the item's substance has at least one open vessel (omitted when none exists), `Bestand korrigieren` (`Correct count`), `Verbrauch nachtragen` (`Enter consumption`), `Bearbeiten` (`Edit`), and `Stornieren` (`Reverse`) beside each delivery and filling not yet reversed; for an item without an article number, `Abgabe buchen` and `Verbrauch nachtragen` are left out; its article number is entered on its article's page (Article page). An unknown id answers 404.

#### Scenario: Chart and ledger
- **WHEN** on 2026-11-04 a test client requests the page of an item with entered values for three quarters of 2025 and two deliveries in 2026
- **THEN** the `svg` has twelve bars, the table lists the same values, and the movements list the deliveries before the opening count

#### Scenario: Page of a position without an article number
- **WHEN** a signed-in user requests the page of an item of 10 mg of the substance `Neuverbindung 9`, without an article number
- **THEN** its heading is `Neuverbindung 9`, its back link reads `Artikel`, its substance links to `/registry/substances/<id>/`, `<id>` the substance's ID, and it has none of `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`

#### Scenario: Fill link hidden without open bulk
- **WHEN** a signed-in user requests the page and details fragment of an item whose substance has only a used-up (zero-amount) vessel while another substance has an open vessel, and then again after an open vessel of the item's substance is opened
- **THEN** the first page and details fragment omit `Abfüllen` and the second page and details fragment show `Abfüllen` linking to `/inventory/items/<id>/fill/`

#### Scenario: A discontinued size
- **WHEN** a test client requests the page of an item with the `status` `discontinued`, 4 containers and the `stocked_on` 2024-03-01
- **THEN** it shows `auslaufend`, `01.03.2024`, and 4 with the class `level-dormant` and the text `ruhend`

#### Scenario: Changing a quarter's entered value
- **WHEN** on 2026-11-04 a signed-in user requests the page of an item with an article number that has the entered value 40 for the third quarter of 2026, the entered value 0 for the second quarter of 2025, no value for the second quarter of 2026, and a historical note with a line of the item dated in the first quarter of 2026
- **THEN** the row of the third quarter of 2026 links `Ändern` to `/inventory/items/<id>/consumption/?year=2026&quarter=3`, the second quarter of 2025 links `Ändern` to the form for it, the second quarter of 2026 links `Nachtragen` to the form for it, the first quarter of 2026 has no such link, and each link opens in a dialog

#### Scenario: History of entered consumption
- **WHEN** user `KL` enters 400 for the third quarter of 2026 of an item, then changes the item's note, then enters 40 for the same quarter, then removes it, and a test client requests the item's page
- **THEN** its history holds, newest first, an entry headed `Verbrauch Q3 2026` changing the count from 40 to `–`, one changing it from 400 to 40, the item's change of its note, and one headed `Verbrauch Q3 2026` changing the count from `–` to 400, each naming `KL`

#### Scenario: Containers by batch
- **WHEN** an item holds 3 containers of `KL0412`, none of `KL0413` and 2 of unknown batch, and a test client requests its page
- **THEN** its containers by batch are `KL0412` with 3, linking to the batch's page, and `unbekannt` with 2, and `KL0413` is not among them

#### Scenario: An open delivery in the ledger
- **WHEN** an item has an open delivery of 2 containers to `AK Weber` and a delivery for own use of 1, and a signed-in user requests its page
- **THEN** the ledger's row of the first shows `offen` and `AK Weber` where a delivery's note shows, that of the second `Eigener Bedarf`, and each has `Stornieren`, and the page links `Abgabe buchen` to `/inventory/deliveries/open/new/?item=<id>`

#### Scenario: Back to the article
- **WHEN** a test client requests the page of the 500 mg item of `CH-0012` `(E)-Zimtsäure`
- **THEN** its back link reads `Artikel CH-0012` and leads to `/inventory/articles/<id>/`, `<id>` the ID of `(E)-Cinnamic acid`

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/inventory/end-products/new-article/`: a new article for a substance that does not yet have one, chosen among substances without an article (web-app "Searchable choices"), each offered as its shown name and `ID <id>`, `<id>` its ID, joined by ` · `, ordered by shown name regardless of case and then by ID, posting the substance's ID, beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/registry/substances/new/?next=<form_url>` (omitted when the form itself is opened in `#lab-subdialog`); an optional `article_number` validated against `article_number_format` when given (blank normalized to none) and refused if another article has it; and an optional `category`, a choice among the article categories (web-app "Searchable choices"), or none. A substance that already has an article or does not exist is refused at the substance. `?next=<path>`, when naming a local path on the same host, sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored;
- `/inventory/articles/<id>/edit/`, `<id>` the ID of the article's substance: the article's `category`, a choice among the article categories (web-app "Searchable choices"), or none, starting with the article's and saved on the article for every size of it; a value that names no article answers 404;
- `/inventory/end-products/new/`: a new item with its `article`, chosen among existing articles (web-app "Searchable choices"), ordered by article number (unnumbered last) then shown name regardless of case, each offered as its heading (`<article_number> · <shown_name>` or `<shown_name>`) and posting its substance's ID, with `?article=<id>` pre-selecting that article when it exists and an inline `Neuer Artikel` (`New article`) sub-dialog link to `/inventory/end-products/new-article/?next=<form_url>` (omitted when opened in `#lab-subdialog`); its `size` and `unit`; its opening count and the `batch` it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, narrowed to the chosen article's substance by the page's script, none standing for unknown batch; the `stocked_on`, optional, left empty for the opening count to set; the `place`, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's ID, or none; and its `note`;
- `/inventory/items/<id>/edit/`: the item's `status`, `stocked_on`, `place`, chosen as on the new-item form, and `note`;
- `/inventory/articles/<id>/number/`, `<id>` the ID of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a value that names no article, the form answers 404;
- `/inventory/deliveries/historical/`: a historical delivery note (`Historischer Lieferschein`, `Historical delivery note`), offered on the maintenance page (web-app "Maintenance page"), whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's ID, or none, as on the note's edit form; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, `Kolben` (`Flask`) when it is a flask, its location where it has one, and its amount, joined by ` · `; and `/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/inventory/deliveries/<id>/edit/`: a note's number (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's ID, or none, starting with the note's, and note; a value that names no recipient is refused at the recipient and saves nothing;
- `/inventory/batches/new/`: a new batch (the goods receipt, titled `Wareneingang` / `Goods receipt`, when the form's address, not its input, names `source=bought` and no `run`; else `Neue Charge` / `New batch`) with its substance by ID (restricted to substances with an article when `?scope=bulk` is given), beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/registry/substances/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording from a run); its source, `hergestellt` when none is chosen, offered as a choice between `hergestellt` and `gekauft` on `Neue Charge` and not offered on `Wareneingang`, whose batch is bought whatever the input names; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a run names one (task-tracker "Order page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's ID, or none, beside an inline `Neuer Lieferant` (`New supplier`) sub-dialog link to `/registry/suppliers/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording from a run), a value that names no supplier refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and, unless `?no_vessel=1` is given without a run, an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. On `Neue Charge`, the made-only fields (`number`, `journal_entry`) apply when the source is `hergestellt` and the bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) when it is `gekauft`; the fields of the other source are not shown, on the initial render and live when the source is switched, and are ignored when posted, as the new-vessel form ignores the fields of its other mode, so that no field of the other source carries an error; switching never unlocks a server-disabled run journal field. A run's batch form, whose source is fixed, offers no source choice and no bought-only field. `?substance=<id>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?run=<id>` records a batch made by that run, and answers 404 when it names no run: the source is `hergestellt`, the substance is filled in with the first product of its stage's entry, or the order's substance for a stage without one, and a substance the stage does not make is refused; the journal entry is the run's, shown and not editable, when the run names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A run whose order is neither planned nor running, a number another made batch has regardless of case, an amount without its unit, and a journal entry whose code is no notebook's are refused. Saving in a dialog triggers `lab-saved` carrying `batch`, `key` (string batch ID), `label`, `substance`, and `substance_label`;
- `/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/inventory/vessels/new/`: a new stored vessel created in one of two modes, `mode` choosing between `Aus Gefäß / Kolben umfüllen` (`Transfer from vessel / flask`, value `transfer`) and `Neuer Bestand zu bestehender Charge` (`New stock for existing batch`, value `opening`). `?scope=bulk` restricts candidate source vessels and batches to substances with an article; `?mode=transfer` or `?mode=opening` sets the initial mode, otherwise `transfer` is the default when at least one candidate open source vessel exists in scope and `opening` otherwise; `Abbrechen` defaults to `/inventory/end-products/bulk/` for `scope=bulk` and `/inventory/vessels/` otherwise, and `?next=<path>`, when naming a local path on the same host, sets both `Abbrechen` and the page-save redirect (which otherwise goes to the new vessel's page). Mode-specific fields are hidden (and disabled in the browser) when the other mode is active, and inactive-mode inputs are ignored on POST: in `transfer` mode, `source` (searchable choice of open vessels in scope, each showing its substance's name and vessel label and carrying its unit for display beside `amount`), `amount` (shown beside the selected source vessel's unit), `location` (optional storage place), `date` (today by default, not in future), and `note` book a mass-conserving transfer into a new stored vessel (`bookings.transfer`, refusing a depleted source at `source`); in `opening` mode, `batch` (searchable choice of batches in scope, each showing its batch and substance name, beside an inline `Neue Charge` / `New batch` sub-dialog link to `/inventory/batches/new/?no_vessel=1&next=<form_url>`, plus `scope=bulk` when in bulk scope, omitted in `#lab-subdialog`), `amount`, `unit`, `location` (optional storage place), and `note` open a new stored vessel (`bookings.open_vessel`). Saving in a dialog triggers `lab-saved` with `select` naming the new vessel (`kind: "vessel"`, `value: <id>`), which selects the new vessel on the vessel and bulk lists whenever the active filters admit it;
- `/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a run of an order that is planned or running, chosen among those orders' runs or given as `?run=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/inventory/vessels/<id>/correct/`;
- `/inventory/vessels/<id>/dispose/`, `Entsorgen` (`Dispose`), for an open flask of an order that is not closed: the amount, in the flask's unit and starting with its whole amount exactly as it holds it, the date and a required note; an amount above the flask's is refused, and a vessel that is not a flask or a flask whose order is closed answers the form with an error and books nothing.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and an order's runs, the delivery note forms on the delivery list, its details, the delivery note's page, the open-delivery list (Open deliveries) and the maintenance page (web-app "Maintenance page"), the open-delivery form on the item list, its details, the item page and the open-delivery list, the new-article and article-edit forms on the article list, its details and the article page, and the new-item form on the item list, article details and article page.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery row (Delivery rows). A delivery row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the article's substance chosen in it, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and `ID <id>`, `<id>` its ID, joined by ` · `, in order of the shown name regardless of case and then of the ID, each option naming its substance's ID for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` value that names no substance fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's ID, and a value that names no substance is an error at the field. A batch recorded from a run starts with its stage's first product chosen and may be changed to another product of the stage. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), to the article's page for the new-article and article-edit forms (or to its valid `next` path when given on the new-article form), and to the page of the item, batch or vessel for every other (or to its valid `next` path when given on `/inventory/vessels/new/`); a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling (when an open vessel exists), its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

#### Scenario: New article
- **WHEN** user `KL` requests `/inventory/end-products/new-article/` while `(E)-Cinnamic acid` already has an article and `New compound 9` does not, and posts `New compound 9` with an empty article number and category `<acids>`, then posts `(E)-Cinnamic acid`, a term's name in angle brackets in a post, such as `<acids>`, standing for that term's ID
- **THEN** the form offers `New compound 9` and not `(E)-Cinnamic acid`, offers a `Neue Substanz` sub-dialog link to `/registry/substances/new/`, the first post creates the article without an article number in `acids` and redirects to `/inventory/articles/<id>/`, `<id>` the ID of `New compound 9`, and the second post refuses `(E)-Cinnamic acid` with an error at `substance`

#### Scenario: Article paths take IDs
- **WHEN** a substance has an article and a test client requests `/inventory/articles/<id>/`, `<id>` its ID, `/inventory/articles/new/` and `/inventory/end-products/new-article/`
- **THEN** the first shows the substance's article page, the second answers 404 and the third opens the new-article form

#### Scenario: New item
- **WHEN** user `KL` posts an item of the existing article `(E)-Cinnamic acid` (`CH-0012`) of 10 µmol with an opening count of 12
- **THEN** the item exists with 12 containers, its only movement is the opening count by `KL`, and the response redirects to its page

#### Scenario: New item pre-selects article and offers sub-dialog
- **WHEN** a signed-in user requests `/inventory/end-products/new/?article=<id>`, `<id>` the ID of `(E)-Cinnamic acid`
- **THEN** the `article` choice has `(E)-Cinnamic acid` selected, offers a `Neuer Artikel` sub-dialog link, and has no `substance`, `article_number`, or `category` field

#### Scenario: Unknown article
- **WHEN** a signed-in user posts the new-item form naming no article or a substance without an article
- **THEN** the form shows an error at `article` and nothing is saved

#### Scenario: Entered consumption replaced
- **WHEN** a signed-in user enters 4 for the second quarter of 2026 and then 5 for the same quarter
- **THEN** the item has one entered value for that quarter, 5

#### Scenario: Fixed identity
- **WHEN** a signed-in user posts the edit form of an item with an article number with a different article number, size and unit
- **THEN** those fields are unchanged

#### Scenario: A batch from a run
- **WHEN** on 2026-11-04 a signed-in user requests `/inventory/batches/new/?run=<id>` for the run of the last stage of a running order of `(E)-Cinnamic acid`, a run that names the journal entry `AE-1/9`
- **THEN** the form holds the substance `(E)-Cinnamic acid`, the source `hergestellt`, the date 2026-11-04 and the journal entry `AE-1/9`, not editable, and posting it without an amount shows an error at the amount

#### Scenario: Vessels offered for a filling
- **WHEN** an item of `CH-0012` has an open flask of the batch `KL0412` holding `2` g and a used-up vessel of another batch, and a signed-in user requests the item's filling form
- **THEN** it offers the flask alone, as `KL0412 #<id> · Endprodukt · Kolben · 2 g`

#### Scenario: Substances offered
- **WHEN** the demo data set is written and a signed-in user requests the new-batch form
- **THEN** its substance choice offers `(E)-Cinnamic acid` as `(E)-Zimtsäure · CH-0012 · ID <id>`, `<id>` its ID

#### Scenario: Delivery rows without positions lacking a number
- **WHEN** items `CH-0012` and `Neuverbindung 9` without an article number exist and a signed-in user requests the historical delivery note form
- **THEN** each row offers `CH-0012` and not `Neuverbindung 9`

#### Scenario: Setting a size aside
- **WHEN** a signed-in user posts the edit form of an item with the `status` `not_needed`
- **THEN** the item has that status, its history records the change, and the list shows it as dormant

#### Scenario: Stock entry in the future
- **WHEN** on 2026-11-04 a signed-in user posts the edit form of an item with the `stocked_on` 2026-11-05
- **THEN** the form shows an error at it and the item is unchanged

#### Scenario: A note from the selection
- **WHEN** a signed-in user requests `/inventory/deliveries/historical/?item=<a>&item=<b>&item=<a>&item=<c>`, `<c>` the id of an item without an article number, a term's name in angle brackets in a query, such as `<a>`, standing for that term's ID
- **THEN** the form holds two rows, the first holding item `<a>` and the second `<b>`

#### Scenario: Rows name the location
- **WHEN** an item `CH-0012` of 100 mg named `(E)-Zimtsäure` is kept in the box `Box 7` of the compartment `Fach 2` of the storage location `Schrank`, and a signed-in user requests the historical delivery note form
- **THEN** its rows offer it as `CH-0012 · 100 mg · (E)-Zimtsäure · Schrank › Fach 2 › Box 7`

#### Scenario: Item forms as dialogs
- **WHEN** a signed-in user requests the item list with an item's details and that item's page while an open vessel of the item's substance exists
- **THEN** in the details and on the page, the links `Abfüllen`, `Bestand korrigieren`, `Verbrauch nachtragen`, `Bearbeiten` and `Abgabe buchen`, and on the page each `Stornieren`, open their forms in a dialog

#### Scenario: The form for a quarter
- **WHEN** an item has the entered value 400 for the third quarter of 2026, and a signed-in user requests its consumption form with `?year=2026&quarter=3`
- **THEN** the form names the quarter `Q3 2026` and has no field for the year or the quarter, holds the count 400, names 400 as the value a save replaces, and shows the item's chart and its table of quarters, the third quarter's row linking `Ändern` to the form for that quarter; the same request with `?year=2026&quarter=9` opens the form with fields for the year and the quarter and no value named

#### Scenario: Opening count of a batch
- **WHEN** a signed-in user posts an item of the article `(E)-Cinnamic acid` with an opening count of 4 and the batch `KL0412` of `(E)-Cinnamic acid`, and then another of another size naming a batch of `Acetophenone`
- **THEN** the first item holds 4 containers of `KL0412`, and the second form shows an error at the batch and saves nothing

#### Scenario: Batches narrowed to the item
- **WHEN** a signed-in user's browser runs the page's script on the historical delivery note form, and the user chooses in a row an item of `(E)-Cinnamic acid` after choosing a batch of `Acetophenone`
- **THEN** the row's batch choice offers the batches of `(E)-Cinnamic acid` alone, and no batch is chosen

#### Scenario: A row needs its batch
- **WHEN** a signed-in user posts a historical delivery note with a row holding an item and a count and no batch
- **THEN** the form shows an error at that row's batch and nothing is saved

#### Scenario: Shares offered for a correction
- **WHEN** an item holds 3 containers of `KL0412` and 2 of unknown batch, its substance has the batch `KL0413` too, and a signed-in user requests its correction form
- **THEN** it offers `unbekannt` with 2, chosen, `KL0412` with 3 and `KL0413` with 0

#### Scenario: Opening date entered and cleared
- **WHEN** on 2026-11-24 a signed-in user posts the edit form of a sealed vessel of a bought batch with the `opened_on` 2026-11-10, then with 2026-11-25, then with the field empty
- **THEN** the vessel has the `opened_on` 2026-11-10 after the first, the form shows an error at the field and the vessel keeps 2026-11-10 after the second, and the vessel is sealed after the third

#### Scenario: Goods receipt and conditional batch fields
- **WHEN** a signed-in user requests `/inventory/batches/new/` and `/inventory/batches/new/?substance=<id>&source=bought`, `<id>` the ID of `Benzaldehyde`
- **THEN** the first is titled `Neue Charge`, offers the source as a choice of `hergestellt` and `gekauft`, hides bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`), and offers `Neue Substanz` and `Neuer Lieferant` sub-dialog links; the second is titled `Wareneingang`, fills in `Benzaldehyde`, offers no source choice, and shows no made-only field (`number`, `journal_entry`)

#### Scenario: Goods receipt books a bought batch
- **WHEN** a signed-in user posts `/inventory/batches/new/?source=bought` for `Benzaldehyde` with the field `source` set to `made` and the number `KL0500`
- **THEN** a bought batch of `Benzaldehyde` without a number is saved

#### Scenario: Neue Charge keeps its choice on a retry
- **WHEN** a signed-in user posts `/inventory/batches/new/` with the source `gekauft`, no substance, and then again with the source `hergestellt` and a substance, and a run's batch form is requested with `?run=<id>&source=bought`
- **THEN** the first shows `Neue Charge` again with `gekauft` chosen and an error at the substance; the second saves a made batch; the run's form is `Neue Charge` with the source `hergestellt`

#### Scenario: New vessel two-mode shortcut
- **WHEN** an open flask of `(E)-Cinnamic acid` (which has an article) holding `4` g and an open vessel of `Acetophenone` (which has no article) exist, and user `KL` requests `/inventory/vessels/new/?scope=bulk`, posts a transfer of `1,5` g from the flask into a new stored vessel at `Kühlschrank 1`, attempts to transfer from a depleted vessel, requests `/inventory/vessels/new/?scope=bulk&mode=opening`, and posts `/inventory/vessels/new/` in `opening` mode for a batch with `500` mg (and also requests `/inventory/vessels/new/?scope=bulk` when no open end-product vessel exists)
- **THEN** the bulk form defaults to `transfer` (or `opening` when no open end-product vessel exists, and respects `?mode=opening`), offers only the `(E)-Cinnamic acid` flask as source and end-product batches with an inline `Neue Charge` sub-dialog link carrying `scope=bulk` and `no_vessel=1`, shows the chosen source vessel's unit beside `amount`, the transfer lowers the flask to `2,5` g and creates a new stored vessel of `1,5` g at `Kühlschrank 1`, transferring from a depleted vessel is refused at `source` with no vessel or movement created, and the opening post creates a new stored vessel of `500` mg and triggers `lab-saved` with `select.kind == "vessel"`

#### Scenario: Vessel page forms as dialogs
- **WHEN** a signed-in user requests the page of an open vessel
- **THEN** its links `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` open their forms in a dialog

#### Scenario: A new batch in a dialog selects it
- **WHEN** a signed-in user's page posts a valid new batch for a dialog
- **THEN** the batch is saved, the answer shows nothing in the dialog and tells the page that the batch was created, naming the batch list's selection by its id

#### Scenario: Deliver the selection in a dialog
- **WHEN** a signed-in user's page ticks two items with article numbers on the item list and presses `Auswahl abgeben`
- **THEN** the open-delivery form opens in a dialog with those items in its first rows, in the order the list shows them

#### Scenario: New batch returns to next path
- **WHEN** a signed-in user requests `/inventory/batches/new/?substance=<id>&next=%2Finventory%2Fdeliveries%2Fopen%2Fnew%2F%3Fitem%3D1%26item%3D2`, `<id>` the ID of `(E)-Cinnamic acid`, as a page, posts invalid input and then a valid batch, and also requests and posts `/inventory/batches/new/` with `next=https://example.com/` and with `next=//example.com/`
- **THEN** the first form links `Abbrechen` to `/inventory/deliveries/open/new/?item=1&item=2` before and after the validation error and redirects there after saving; the external and protocol-relative `next` values are ignored for both `Abbrechen` (batch list) and the post-save redirect (batch page)

#### Scenario: Suggested numbers locked until edited
- **WHEN** an article `CH-0030`, a delivery note `LS-014` alongside an unnumbered delivery note, and a made batch `KL0412` exist, and user `KL` requests the article number form for an unnumbered article, the historical delivery note form, the new delivery note form for a recipient with open deliveries, and the new-batch form (and also the new-batch form with `?source=bought`)
- **THEN** the first four forms pre-fill `CH-0031`, `LS-015`, `LS-015`, and `KL0413` as read-only inputs beside an `Ändern` button; clicking `Ändern` unlocks, focuses and selects the field; posting either the untouched suggestion or a valid edited number saves that value; the goods-receipt form shows no number; and re-rendering any of them with a validation error leaves the number field editable without `Ändern`

#### Scenario: Configured numbering format drives suggestion
- **WHEN** the `delivery_note_number_format` setting is set to `DN-{n:04d}` and no delivery note matches it, and `batch_number_format` is set to `B-{n:03d}` for a user without initials
- **THEN** the new delivery note form for a recipient with open deliveries and the historical delivery note form suggest `DN-0001`, and the new-batch form suggests `B-001`

#### Scenario: Strict validation of article and delivery-note numbers
- **WHEN** a signed-in user posts the article number form with `BAD-1` and then `CH-1`, and posts the historical delivery note form, the new delivery note form for a recipient with open deliveries, and the delivery note edit form with an empty number, with `ls-001`, and with `LS-1`, `LS-2`, and `LS-3` respectively
- **THEN** `BAD-1`, the empty note numbers, and `ls-001` are refused at the number field; `CH-1`, `LS-1`, `LS-2`, and `LS-3` are accepted

#### Scenario: Two-step confirmation for unusual batch numbers
- **WHEN** user `KL` (with `batch_number_format` `{initials}{n:04d}`) posts the new-batch form for a made batch with the number `CUSTOM-1`, then posts again confirming `CUSTOM-1`, and then edits the batch to `CUSTOM-2` without confirmation and then with confirmation
- **THEN** the first post of `CUSTOM-1` does not save and shows a warning naming the expected format `KL0001`; the second post saves the batch `CUSTOM-1`; the first edit to `CUSTOM-2` warns without saving, and the confirmed edit saves `CUSTOM-2`

#### Scenario: The other source's fields are ignored
- **WHEN** a signed-in user posts `Neue Charge` for `Benzaldehyde` with the source `gekauft`, the supplier `Sigma-Aldrich` and the number `KL0500`, and then with the source `hergestellt`, the number `KL0501` and the supplier `Sigma-Aldrich`
- **THEN** the first saves a bought batch from `Sigma-Aldrich` without a number, and the second a made batch `KL0501` without a supplier

### Requirement: Inventory in the admin
The admin SHALL list articles, items, batches, vessels, delivery notes and the movements for staff, with search by article number and by the substance's names, and the change history of each record. It shows movements, delivery notes' dates, kinds and lines, an item's shares (Stock by batch), and the fixed fields read-only, an article's number among them once it has one; an article number entered there is given as the article number form gives it, only while the article has none. It deletes no movement or delivery note, deletes an article only while it has no items, deletes an item or vessel only while its one movement is the opening and, for an item, no delivery note has a line of it, and deletes a batch only while no vessel, share, delivery line or movement names it and no run made it.

#### Scenario: Deleting a booked item
- **WHEN** a staff user deletes an item that has a delivery
- **THEN** the admin refuses and the item remains

#### Scenario: Article number in the admin
- **WHEN** a staff user opens the change page of an article without a number and of the article `CH-0012`
- **THEN** the first offers the article number as an input and the second shows it read-only

#### Scenario: A stale change page keeps the number
- **WHEN** a staff user loads the admin's change page of an article without a number, a signed-in user then gives it `CH-0021` in its article number form, and the staff user saves the change page with the article number left empty and a new category
- **THEN** the article keeps `CH-0021` and has the new category

### Requirement: Consumption heat
The heat of an item's mean per year, and that of its current year's consumption, SHALL be, for a value above zero, `heat-<n>` with `n` being `1 + ⌊5B/N⌋`, where `N` is the number of items whose value of the same kind is above zero and `B` the number of those whose value is smaller. A value of zero, or none, has no heat. The heats are shades of blue, leaving red to low stock and errors, and run from the faintest, `heat-1`, to the strongest, `heat-5`: from pale to deep blue in the light scheme and from deep to bright blue in the dark one; each cell carrying one shows its text with a contrast of at least 4.5:1 to the heat's background in both colour schemes.

#### Scenario: Fifths of the consuming items
- **WHEN** six items' consumption in the current year is 0, 1, 2, 2, 5 and 9 containers, and a test client requests the list, then with `q=` naming the item of 9 alone
- **THEN** their cells of the current year's consumption carry no heat, `heat-1`, `heat-2`, `heat-2`, `heat-4` and `heat-5`, and the cell of the item of 9 carries `heat-5` in the second list too

#### Scenario: Readable in both schemes
- **WHEN** a test reads the heat colours of `lab.css` for the light and the dark scheme
- **THEN** each heat's text and background have a contrast of at least 4.5:1

### Requirement: Articles
The `inventory` package SHALL keep articles, each with a change history: `substance`, a substance of the registry (lab-registry "Substances") and the article's primary key, so that an article is that one substance and a substance has at most one article; `article_number`, the number the article's delivery notes carry, at most 30 characters, unique among articles when given, or none (optional on creation and required before first delivery); and `category`, optional, a term of the article categories (Article categories). An article's name is its substance's name. An article without an article number may be given one once, which is refused when another article has it; from then on the number is fixed, in the views and the admin alike. An article that has items cannot be deleted.

#### Scenario: Article number entered once
- **WHEN** a signed-in user gives an article without an article number the number `CH-0021` in its article number form, and then posts that form again with the number `CH-0022`
- **THEN** the article has the number `CH-0021`, its history records the change, and the second post answers 404 and leaves it unchanged

#### Scenario: Article number taken
- **WHEN** the article of `(E)-Cinnamic acid` has the number `CH-0012` and a signed-in user gives `CH-0012` to another article in its article number form
- **THEN** the form shows an error at the article number and that article keeps none

#### Scenario: One number for every size
- **WHEN** an article without a number has items of 10 µmol and of 50 µmol and a signed-in user gives the article the number `CH-0021`
- **THEN** both items show `CH-0021`

### Requirement: Batches
The `inventory` package SHALL keep batches (`Chargen`), each a quantity of one substance with one origin, with a change history:

- `substance`, a substance of the registry;
- `source` (`Herkunft`, `Source`), `made` (`hergestellt`, `made`) or `bought` (`gekauft`, `bought`);
- for a made batch: `number` (`Charge`, `Batch`), required, at most 30 characters, unique among made batches regardless of case and of their substance; `journal_entry` (`Laborjournal`, `Lab notebook`), the journal entry it is written down in (lab-journal "Notebooks and entries"), or none; `run`, the run that made it (task-tracker "Tasks of an order"), or none: a run whose stage's entry has the batch's substance among its products, or, for a stage without an entry, whose order makes the batch's substance; and `yield` (`Ausbeute`, `Yield`), an amount above zero in one of the units `mg`, `g`, `umol` and `mmol`, or none;
- for a bought batch: `supplier` (`Lieferant`, `Supplier`), one of the suppliers (Recipients and suppliers), and `supplier_article_number` (`Artikelnr. des Lieferanten`, `Supplier's article no.`) and `supplier_batch` (`Charge des Lieferanten`, `Supplier's batch`), at most 50 characters each, each optional; a bought batch has no number, journal entry, run or yield;
- `date` (`Datum`, `Date`), the day it was made or received, or none, never after today;
- `note`.

The substance, source and `run` are fixed once the batch exists. A batch may be of any substance, intermediates and commercial chemicals among them, and one substance may have made and bought batches side by side; a journal entry may be named by no batch, one or several. A batch shows as its number, a bought batch as its supplier's batch number, and either, when it has none, as `#<id>`. A batch is recorded from a run only while the run's order is planned or running, and then names the run's journal entry when the run names one; afterwards each keeps its own, so changing the run's entry or the batch's leaves the other as it is. Its yield shows in its unit to three decimal places, rounded half up. A batch that has vessels, or that a run made, cannot be deleted, except by `demo_data --replace` (lab-demo "Demo data command").

#### Scenario: Made and bought batches
- **WHEN** a signed-in user records a batch of `(E)-Cinnamic acid` made in the lab with the number `KL0412FA`, and another bought from the supplier `sigma` with the supplier's article number `C80857` and the supplier's batch `MKCK1234`
- **THEN** both batches exist with their sources, the first showing as `KL0412FA` and the second as `MKCK1234` with its supplier and article number

#### Scenario: Numbers unique regardless of case
- **WHEN** a made batch `KL0412FA` of `(E)-Cinnamic acid` exists and a signed-in user records a made batch of `Acetophenone` with the number `kl0412fa`
- **THEN** the form shows an error at the number and no batch is created

#### Scenario: Fractions of one entry
- **WHEN** a run of the first stage of a running order following `SEQ-0002` names the journal entry `CE-3/2`, and a signed-in user records from that run two batches of `4-Acetylbiphenyl`, `CE3002FA` and `CE3002FB`, and then one of `(E)-Cinnamic acid`
- **THEN** the first two exist, each made by that run and naming `CE-3/2`, and the third is refused with an error at the substance

#### Scenario: Not from an ended order
- **WHEN** a signed-in user posts the new-batch form for a run of an ended order
- **THEN** the form shows an error and no batch is created

### Requirement: Vessels
The `inventory` package SHALL keep vessels (`Gefäße`), each a weighed amount of one batch in one place, with a change history: `batch`; `unit`, one of `mg`, `g`, `umol` and `mmol`, in which the vessel is entered and shown; `amount`, at least zero, kept in the vessel's base unit, `mg` for `mg` and `g` and `µmol` for `µmol` and `mmol`, with six decimal places; `flask` (`Kolben`, `Flask`), whether it is its batch's reaction flask; `location` (`Ort`, `Location`), one of the storage places (Storage places), or none; `opened_on` (`Angebrochen am`, `Opened on`), for a vessel of a bought batch, the day it was first opened, or none while it is sealed (`versiegelt`, `sealed`), never after today, and none for a vessel of a made batch; and `note`. The batch, unit and `flask` are fixed once the vessel exists. A vessel's substance is its batch's, and a vessel belongs to every item of its substance's article, when the substance has one. Its amount shows in its unit to three decimal places, rounded half up. A vessel at zero is used up, and one above zero is open. A vessel of a bought batch opens sealed, unless a transfer makes it: a vessel a transfer makes is opened on the transfer's date. The first filling, withdrawal or transfer out of a sealed vessel sets its `opened_on` to that movement's date in the transaction that books it; a correction, and the reversal of the movement, leave it as it is. A vessel shows as its batch followed by `#<id>`.

A flask is made only by recording a batch from a run with its yield and without a location (Inventory forms), and a batch has at most one; every other vessel is stored. A vessel's kind (`Art`, `Kind`) follows its substance and batch alone, whether it is a flask or stored: `Endprodukt` (`End product`) when its substance has an article, else `Zwischenprodukt` (`Intermediate`) when its batch is made and `Handelschemikalie` (`Commercial chemical`) when it is bought. Whether a vessel is a flask (`Kolben`, `Flask`) is a separate container attribute.

Its amount changes only by its movements, each holding `kind`, `amount`, `amount_after`, `date`, `booked_at`, `user`, `note`, and `run`, `transfer` and `reverses` where they apply, by one atomic conditional update in the transaction that stores the movement, as for items:

- `opening` (`Anfangsmenge`, `Opening amount`), the amount the vessel opens with: its batch's yield, or an amount entered;
- `filling` (`Abfüllung`, `Filling`), the amount taken into an item's containers, more than zero and at most the vessel's amount;
- `withdrawal` (`Entnahme`, `Withdrawal`), the amount taken into a run, named by `run`, more than zero and at most the vessel's amount;
- `transfer_out` (`Umfüllung (Abgang)`, `Transfer out`) and `transfer_in` (`Umfüllung (Zugang)`, `Transfer in`), an amount passed from one vessel to another of the same batch, more than zero and at most the source's amount, booked together, the `transfer_in` naming the `transfer_out` as `transfer`; the target is a stored vessel, or a new stored vessel in the source's unit, whose first movement the `transfer_in` is; the `transfer_out` holds the amount in the source's base unit and the `transfer_in` that amount converted into the target's, rounded half up to six places, a transfer whose converted amount rounds to zero being refused whole, units converting as for a filling (Filling from bulk), and a transfer between a mass and an amount of substance is refused when the substance has no molar mass;
- `correction` (`Korrektur`, `Correction`), the amount weighed, with a required note;
- `remainder` (`Restausbuchung`, `Remainder written off`), a flask's whole amount when it is a small rest, booked when the order of its batch's run ends (task-tracker "Order record");
- `disposal` (`Entsorgt`, `Disposed`), an amount taken from a flask and thrown away, more than zero and at most the flask's amount, with a required note giving the reason, booked by hand on the flask of an order that is not closed, or for its whole amount when its order is marked failed or cancelled with a confirmation (task-tracker "Order record");
- `reversal` (`Storno`, `Reversal`), the amount a reversed filling or withdrawal returns, the withdrawal named by `reverses`, each withdrawal reversed at most once.

A flask whose order is ended, failed or cancelled stays at zero: a correction or disposal of it, and the reversal of a filling or withdrawal from it, are refused. A disposal is not reversed. Recording a batch from a run and every booking on a flask check the order's state in the transaction that books, so that one prepared while the order was open and stored after it closed is refused and changes nothing; on PostgreSQL this holds for bookings and closures that overlap. Vessel movements are never edited or deleted, except that deleting a vessel in the admin deletes its opening movement with it, and `demo_data --replace` deletes every vessel with its movements.

#### Scenario: Yield into the flask
- **WHEN** a signed-in user records from the run of the last stage of a running order of `(E)-Cinnamic acid` a batch `KL0412` with the amount `2` g and no location
- **THEN** the batch's yield is `2` g, and its one vessel is a flask holding `2` g whose only movement is the opening

#### Scenario: Yield stored at once
- **WHEN** a signed-in user records the same batch with the location `fridge-2`, labelled `Kühlschrank 2`
- **THEN** its one vessel is stored in `Kühlschrank 2`, of the kind `Endprodukt`, holding `2` g, and the batch has no flask

#### Scenario: Transfer into a new vessel
- **WHEN** the flask of `KL0412` holds `2` g and a signed-in user transfers `1,5` g from it into a new vessel in `Kühlschrank 2`
- **THEN** the flask holds `0,5` g and the new vessel `1,5` g, whose only movement is a `transfer_in` naming the flask's `transfer_out`

#### Scenario: Transfer across units
- **WHEN** a batch of `(E)-Cinnamic acid`, whose molar mass is 148.16, has a flask in `mg` holding `1000` mg and a stored vessel in `µmol` holding `100` µmol, and a signed-in user transfers `148,16`, in the flask's unit, from the flask into that vessel
- **THEN** the flask holds `851,84` mg and the vessel `1100` µmol

#### Scenario: Transfer without a molar mass
- **WHEN** a batch of a substance without a molar mass has a flask in `mg` and a stored vessel in `µmol`, and a signed-in user posts a transfer from the flask into that vessel
- **THEN** the form shows an error at the target and neither vessel changes

#### Scenario: A closed order's flask stays empty
- **WHEN** 5 containers of an item were filled from the flask of a batch whose order has since ended, and a signed-in user reverses that filling, and then corrects the flask to `1` g with a note
- **THEN** both are refused with an error, the item keeps its containers and the flask holds nothing

#### Scenario: Correction of a vessel
- **WHEN** a signed-in user corrects a vessel of `50` mg to `47,5` mg with the note `nachgewogen`
- **THEN** the vessel holds `47,5` mg and its newest movement is that correction

#### Scenario: Withdrawal and its reversal
- **WHEN** a signed-in user withdraws `500` mg of a vessel holding `2` g into a run of a running order, and then reverses the withdrawal
- **THEN** the vessel holds `1,5` g after the withdrawal and `2` g after the reversal, the withdrawal names the run, the reversal names the withdrawal, and reversing it again is refused

#### Scenario: Kinds of vessels
- **WHEN** the database holds the flask of a made batch of `(E)-Cinnamic acid`, a stored vessel of the same batch, the flask and a stored vessel of a made batch of `Acetophenone`, which has no article, and one of a bought batch of `Acetophenone`
- **THEN** their kinds are `Endprodukt`, `Endprodukt`, `Zwischenprodukt`, `Zwischenprodukt` and `Handelschemikalie`, with `flask` true on the two flasks alone

#### Scenario: A bought bottle is opened by its first withdrawal
- **WHEN** a signed-in user records a batch of `Acetophenone` bought from `Sigma` with `100` g in `Chemikalienschrank 1`, then on 2026-11-20 withdraws `5` g of its vessel into a run of a running order, and on 2026-11-22 another `5` g
- **THEN** the vessel was sealed after the receipt and has the `opened_on` 2026-11-20 after both withdrawals

#### Scenario: A made vessel is never sealed
- **WHEN** a signed-in user posts the edit form of a stored vessel of a made batch with the `opened_on` 2026-11-20
- **THEN** the vessel keeps no `opened_on`

#### Scenario: Disposing of part of a flask
- **WHEN** the flask of a running order's batch holds `2` g and a signed-in user disposes of `0,5` g with the note `zersetzt`, then `2` g, then `1` g without a note
- **THEN** the flask holds `1,5` g, its newest movement is a `disposal` of `0,5` g with the note `zersetzt`, and the second and third are refused with an error

### Requirement: Batch list
`/inventory/batches/` SHALL list the batches, of every substance, with the columns `Charge`, `Name`, `Artikelnr.`, `Herkunft`, `Laborjournal`, `Datum`, `Ausbeute` and `Bestand` (`Batch`, `Name`, `Article no.`, `Source`, `Lab notebook`, `Date`, `Yield`, `Stock`): the batch as it shows, linking to its page; its substance's name, linking to the substance's page; the article number of the substance's article, empty when there is none; the source, `hergestellt` followed for a batch made by a run by its order's number linking to the order's page, or `gekauft` followed by the supplier when there is one; the journal entry, linking to its notebook's page; the date; the yield; and the amount in its open vessels by unit, `–` when it has none. The batches are ordered by date, newest first and batches without one last, then newest first. The GET parameter `q` lists the batches in whose number, supplier's batch number or supplier's label or German label, or in whose substance's name or German name, the text is found regardless of case; the form keeps its value. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/`, which opens the form with the selected batch's substance filled in (web-app "Choices set by the opener").

#### Scenario: Batches of either source
- **WHEN** the database holds a made batch `KL0412` of `(E)-Cinnamic acid` dated 2026-10-30, made by a run of order `P-007` and naming the journal entry `AE-1/9`, with an open vessel of `2` g, and a batch of `Acetophenone` bought from `Sigma` dated 2026-11-02 without vessels, and a test client requests the batch list
- **THEN** it lists the bought batch first, with an empty article number, `gekauft · Sigma` and `–`, and then `KL0412` with `CH-0012`, `hergestellt · P-007` linking to the order's page, `AE-1/9` linking to `/journal/AE-1/` and `2 g`

#### Scenario: Searching batches
- **WHEN** the same database is listed with `q=kl04` and with `q=sigma`
- **THEN** the first lists `KL0412` alone and the second the bought batch alone

### Requirement: Batch page
`/inventory/batches/<id>/` SHALL show the batch as heading; its substance, linking to its page, and the article number of the substance's article when there is one; its source; for a made batch, its journal entry linking to its notebook's page, the run that made it as its order's number, its stage and its label (task-tracker "Tasks of an order"), linking to the order's page, and its yield; for a bought batch, its supplier, the supplier's article number and the supplier's batch; its date and note; each field `–` when it has no value; its vessels, the open ones first, then by id, each as `#<id>` linking to its page, with its kind (marked `Kolben` for a flask, sorted by kind), location, amount and, at zero, the mark `aufgebraucht` (`used up`); the fillings from its vessels, newest first, each with its date, the item filled linking to its page, the count and the vessel, and the mark `storniert` (`reversed`) on a reversed one; the items holding containers of it, each linking to its page, with their count; the delivery lines naming it, current and historical, newest first, each with its date, the delivery note linking to its page, the recipient, the item and the count, the mark `nachgetragen` (`entered later`) on a line of a historical note, the mark `storniert` on a line of a current note whose deliveries are all reversed and on a line of a reversed historical note, and `teilweise storniert` (`partly reversed`) on a line of a current note with some of its deliveries reversed; and its change history. A signed-in user sees the links `Bearbeiten` (`Edit`) and `Neues Gefäß` (`New vessel`). An unknown id answers 404.

#### Scenario: Where a batch went
- **WHEN** 5 containers of an item of `CH-0012` were filled from the flask of `KL0412`, its rest was transferred into a new vessel, a note `LS-2026-117` delivered 2 of those containers, a historical note has a line of `KL0412`, and a test client requests the batch's page
- **THEN** it lists the stored vessel and then the flask, marked `aufgebraucht`; the filling of 5 linking to the item's page; the item with 3; and the line of 2 of `LS-2026-117`, linking to its page; a line of `KL0412` on a historical note shows `nachgetragen`

#### Scenario: A line partly reversed on the batch page
- **WHEN** a note collected open deliveries of 2 and 1 containers of the batch `KL0412` of one item, the delivery of 1 is reversed, and a test client requests the batch's page
- **THEN** the line of 3 shows `teilweise storniert` and not `storniert`

### Requirement: Vessel list
`/inventory/vessels/` SHALL list the open vessels, of every substance, with the columns `Gefäß`, `Name`, `Art`, `Charge`, `Herkunft`, `Menge`, `Ort` and `Datum` (`Vessel`, `Name`, `Kind`, `Batch`, `Source`, `Amount`, `Location`, `Date`): `#<id>`, linking to the vessel's page; its substance's name, linking to the substance's page; its kind; its batch, linking to the batch's page; for a made batch the number of the order that made it, linking to the order's page, and for a bought one its supplier, empty when the batch names neither; its amount; its location; and its batch's date. The vessels are ordered by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id. `empty=1` adds the used-up vessels. `kind=<kind>`, one of `end-product`, `intermediate` and `commercial`, lists the vessels of that kind (including flasks of that kind); another value lists every kind. `flask=1` lists the flasks alone and combines with `kind` and `empty=1`. The page offers each kind and `Nur Kolben` (`Flasks only`) and shows those in force; a flask carries a `Kolben` (`Flask`) mark beside its kind. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/inventory/vessels/new/`.

#### Scenario: Used-up vessels
- **WHEN** the database holds an open vessel and a used-up vessel, and a test client requests the vessel list with and without `empty=1`
- **THEN** it lists both with it and only the open vessel without

#### Scenario: Vessels by kind
- **WHEN** the database holds an open flask and an open stored vessel of `(E)-Cinnamic acid`, an open flask and an open stored vessel of a made batch of `Acetophenone` (which has no article), a used-up flask of `Acetophenone`, and an open vessel of a batch of `Acetophenone` bought from `Sigma`, and a test client requests the vessel list, then `kind=end-product`, then `flask=1`, then `kind=end-product&flask=1`, then `flask=1&empty=1`, and then `kind=commercial`
- **THEN** the unfiltered list shows the five open vessels with kinds `Endprodukt` (the flask marked `Kolben`), `Zwischenprodukt` (the flask marked `Kolben`) and `Handelschemikalie` (source `Sigma`); `kind=end-product` lists both vessels of `(E)-Cinnamic acid`; `flask=1` lists the two open flasks; `kind=end-product&flask=1` lists the flask of `(E)-Cinnamic acid` alone; `flask=1&empty=1` adds the used-up flask; and `kind=commercial` lists the bought vessel alone

### Requirement: Vessel page
`/inventory/vessels/<id>/` SHALL show the vessel as heading; its batch, linking to its page; its substance, linking to its page, and the article number of the substance's article when there is one; its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location and note, for a vessel of a bought batch `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`), and the mark `aufgebraucht` (`used up`) at zero; its movements in booking order, newest first, with date, booking time, kind, amount, amount after, the user's initials, note and, for a filling, the item filled, for a withdrawal, the order, stage and run it went into, linking to the order, for a transfer, the other vessel, linking to its page, and for a reversal the movement it reverses; and its change history. A signed-in user sees the links `Korrigieren` (`Correct`), `Bearbeiten` (`Edit`) and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and on an open flask of an order that is not closed also `Entsorgen` (`Dispose`), and beside each withdrawal not yet reversed a button `Stornieren` (`Reverse`). An unknown id answers 404.

#### Scenario: Vessel page after a filling
- **WHEN** a test client requests the page of a vessel from which 5 containers of an item were filled
- **THEN** its newest movement is that filling, linking to the item

#### Scenario: Entsorgen on a flask
- **WHEN** a signed-in user requests the page of an open flask of a running order, of an open stored vessel, of a used-up flask of a running order, and of the flask of an ended order
- **THEN** only the first offers `Entsorgen`, linking to `/inventory/vessels/<id>/dispose/` and opening in a dialog

#### Scenario: Vessel page after a transfer
- **WHEN** a test client requests the page of a flask from which an amount was transferred into a new vessel
- **THEN** its newest movement is the `transfer_out`, linking to the new vessel's page

### Requirement: Stock by batch
The `inventory` package SHALL keep an item's containers by batch: one share for each batch of the item's substance that has held containers of the item, and one share of unknown batch (`unbekannt`, `unknown`), each a whole number of containers at least zero. The item's quantity is the sum of its shares. Each movement changes one share, the one its `batch` names, or the share of unknown batch when it names none (Item movements). An assignment is the exception: it moves containers from the share of unknown batch into the batch it names.

- An opening count goes into the batch the new-item form names, or into the share of unknown batch when the form names none.
- A filling goes into its vessel's batch.
- A delivery takes from its batch, an open delivery's or a delivery for own use's. When an open delivery or a delivery for own use asks for more containers than that batch's share holds, the shortfall is first assigned from the share of unknown batch, by an `assignment` movement before the delivery. The delivery is refused when the two shares together hold fewer.
- A correction sets the share it names.
- Reversing a delivery returns its containers to its batch's share. Reversing a filling takes its containers from its batch's share, and is refused when that share holds fewer.

Shares change by atomic conditional updates, in the transaction of their movement and together with the quantity. Two bookings prepared from the same shares therefore never take more than a share holds.

#### Scenario: Fillings into their batches
- **WHEN** a signed-in user creates an item with an opening count of 0, fills 3 containers from a vessel of the batch `KL0412`, and fills 2 from a vessel of the batch `KL0413`
- **THEN** the item has 5 containers: 3 of `KL0412`, 2 of `KL0413` and none of unknown batch

#### Scenario: Opening count of unknown batch
- **WHEN** a signed-in user creates an item with an opening count of 4 and names no batch
- **THEN** it has 4 containers of unknown batch

#### Scenario: Too few even with unknown batch
- **WHEN** an item holds 1 container of the batch `KL0412` and 1 of unknown batch, and a signed-in user books an open delivery of 3 of `KL0412`
- **THEN** the form shows an error at that row's count, no delivery exists, and both shares are unchanged

#### Scenario: A reversed delivery returns to its batch
- **WHEN** the delivery of 3 of `KL0412` from the scenario "An open delivery from containers of unknown batch" is reversed
- **THEN** the item holds 3 containers of `KL0412` and 3 of unknown batch

#### Scenario: A filling's batch emptied
- **WHEN** an item holds 3 containers of unknown batch, 2 are filled from a vessel of `KL0412`, an open delivery takes 2 of `KL0412`, and a signed-in user reverses the filling
- **THEN** the reversal is refused, and the item keeps 3 containers of unknown batch

#### Scenario: Concurrent deliveries of one batch
- **WHEN** an item holds 5 containers of `KL0412` and none of unknown batch, and two deliveries of 4 of `KL0412` are validated against it and then stored one after the other
- **THEN** the first is stored, the second is refused, and the item holds 1 container of `KL0412`

#### Scenario: Correction of one share
- **WHEN** an item holds 3 containers of `KL0412` and 2 of unknown batch, and a signed-in user corrects the share of unknown batch to 0 with a note
- **THEN** the item has 3 containers, all of `KL0412`, and the correction names no batch, with `count` 0 and `quantity_after` 3

#### Scenario: An open delivery from containers of unknown batch
- **WHEN** an item holds 1 container of the batch `KL0412` and 5 of unknown batch, and a signed-in user books an open delivery of 3 of `KL0412`
- **THEN** the item has 3 containers, all of unknown batch, and its newest movements, newest first, are a delivery of 3 of `KL0412` with `quantity_after` 3 and an assignment of 2 to `KL0412` with `quantity_after` 6, neither naming a delivery note

#### Scenario: Own use from unknown batch
- **WHEN** an item holds 1 container of `KL0412` and 2 of unknown batch, and a signed-in user books a delivery for own use of 3 of `KL0412`
- **THEN** the ledger holds an assignment of 2 to `KL0412` naming no delivery note, then the delivery of 3 for own use, and the item has 0

### Requirement: End product layers
The item list, the bulk list and the article list SHALL be the three layers of the end products, `Gebinde` (`Containers`), `Bulk` (`Bulk`) and `Artikel` (`Articles`), in this order: each has the heading `Endprodukte` (`End products`) and offers the three layers as links, to `/inventory/end-products/`, `/inventory/end-products/bulk/` and `/inventory/end-products/articles/`, each with its count, the number of all items, of the vessels the bulk list lists without filters and of all articles, and marks its own as current.

#### Scenario: Three layers
- **WHEN** the database holds 2 items of one article, one open vessel of their substance and 3 delivery notes, and a test client requests the bulk list and the article list
- **THEN** each is headed `Endprodukte` and offers `Gebinde` with 2, `Bulk` with 1 and `Artikel` with 1, in this order, and no link to `/inventory/deliveries/` among its layers, the first marking `Bulk` and the second `Artikel` as current

### Requirement: Bulk list
`/inventory/end-products/bulk/` SHALL list the open vessels of every substance that has an article, flasks and vessels of bought batches among them, with the columns `Artikel`, `Gefäß`, `Charge`, `Herkunft`, `Menge`, `Ort`, `Datum` and `Reicht für` (`Article`, `Vessel`, `Batch`, `Source`, `Amount`, `Location`, `Date`, `Fills`): the article number, `ohne Nr.` (`no number`) for an article without one, and the substance's name, linking to the article's page (Article page); `#<id>`, linking to the vessel's page; the batch, linking to its page; the batch's source as the batch list shows it; the amount; the location, or `Kolben` (`Flask`) for a flask; the batch's date; and, for each item of the article, by size, the number of its containers the vessel would fill as Filling from bulk counts it, shown as `<number> × <size>` and joined by `oder` (`or`), or `Molmasse fehlt` (`Molar mass missing`) for an item the vessel does not convert into. For a signed-in user each such alternative links to that item's filling form with the vessel chosen. The vessels are ordered by article number, articles without one last and by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id.

GET parameters select the vessels listed and keep their values: `q` those in whose article number, or in whose substance's name or German name, or batch number or supplier's batch, the text is found regardless of case; `location` those at the storage place with that ID or a place under it; `source`, `made` or `bought`, those of batches of that source; and `flask=1` the flasks alone. The page offers the places as Storage places states. The list shows its vessels in the views `Tabelle` and `Details`, remembered in the cookie `bulk-list-view`, with one vessel selected by `selected=<id>`, as the item list does with its items. The details view shows, with the table, the selected vessel: its batch, source, amount, location, the containers it would fill, and its five newest movements as the vessel page shows them, with a link to the vessel's page. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/inventory/vessels/new/?scope=bulk`.

#### Scenario: Vessels of end products
- **WHEN** the database holds an item `CH-0012` of 100 mg and one of 1 g of `(E)-Cinnamic acid`, whose substance has the molar mass 148.16, a stored vessel of a made batch of it holding `2,5` g, its order's flask holding `4` g, a vessel of a bought batch of it holding `50` g, and a vessel of a made batch of `Acetophenone`, which has no article, and a test client requests the bulk list
- **THEN** it lists the three vessels of `(E)-Cinnamic acid` and not the vessel of `Acetophenone`, the flask with `Kolben`, the bought vessel with `gekauft`, and the stored vessel with `25 × 100 mg oder 2 × 1 g`

#### Scenario: A vessel that does not convert
- **WHEN** an item of 10 µmol of a substance without a molar mass has an open vessel of `600` mg
- **THEN** the bulk list shows `Molmasse fehlt` for that item in the vessel's row

#### Scenario: Filling from the bulk list
- **WHEN** a signed-in user requests the bulk list holding a vessel of `(E)-Cinnamic acid` and follows the alternative of its item of 100 mg
- **THEN** the filling form of that item opens with that vessel chosen

#### Scenario: Flasks alone
- **WHEN** the bulk list holds a flask and a stored vessel, and a test client requests it with `flask=1`
- **THEN** it lists the flask alone

### Requirement: Stock categories
Every open vessel SHALL belong to one stock category, from two facts alone, whether its substance has an article and whether its batch is made or bought: `Endprodukte` (`End products`) when its substance has an article; else `Zwischenprodukte` (`Intermediates`) when its batch is made; else `Handelschemikalien` (`Commercial chemicals`). A flask belongs to the category of its batch like any other vessel. A substance can have vessels in more than one category; giving it an article moves all its vessels to `Endprodukte`.

#### Scenario: Categories of vessels
- **WHEN** the database holds a stored vessel and the flask of made batches of `(E)-Cinnamic acid`, which has an article, the flask of a made batch of `Acetophenone`, which has none, a stored vessel of another made batch of `Acetophenone` and a vessel of a bought batch of `Acetophenone`
- **THEN** the two vessels of `(E)-Cinnamic acid` are `Endprodukte`, the flask and the stored made vessel of `Acetophenone` `Zwischenprodukte`, and the bought one `Handelschemikalien`

### Requirement: Lists by substance
`/inventory/intermediates/` and `/inventory/chemicals/` SHALL list the substances that have an open vessel of the category `Zwischenprodukte` and of `Handelschemikalien` respectively (Stock categories), one row per substance, under the headings `Zwischenprodukte` (`Intermediates`) and `Handelschemikalien` (`Commercial chemicals`), and ordered by the substance's name regardless of case. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/` on the intermediate list and `Wareneingang` (`Goods receipt`) to `/inventory/batches/new/?source=bought` on the commercial chemical list, each opening the form with the selected substance filled in (web-app "Choices set by the opener").

A row's cells describe the substance's open vessels of the list's category that the filters admit, its vessels for short. Locations are ordered by their paths as web-app "Main lists" orders text; other texts regardless of case.

- `Substanz` (`Substance`): the substance's name, linking to its page, followed on the intermediate list by its chemical classes, by label, and on the commercial chemical list by its short name and CAS number where it has them; and the mark `+gekauft` (`+bought`) on the intermediate list, `+hergestellt` (`+made`) on the commercial chemical list, when the substance has an open vessel of the other of the two categories, whatever the filters;
- `Menge` (`Amount`): the amount in its vessels summed per unit, the units in the order `mg`, `g`, `µmol`, `mmol`;
- `Gefäße` (`Vessels`): their number, followed on the intermediate list by `<n> Kolben` (`<n> in flask`) when flasks are among them, and on the commercial chemical list by `(<n> versiegelt)` (`(<n> sealed)`) when sealed vessels are among them;
- `Ort` (`Location`): from the stored vessels, the location they all share, else the first followed by `+<n>`, the number of other locations, a stored vessel without a location counting as the location `nicht hinterlegt` (`not recorded`), placed last; then, on the intermediate list, `im Kolben` (`in flask`) when flasks are among them, alone when all are flasks; a flask's own location is not shown;
- on the intermediate list, `Herkunft` (`Source`): the numbers of the orders whose runs made the batches, linking to the orders' pages, in the order of the orders' numbers by value, at most two followed by `+<n>`, then `ohne Auftrag` (`no order`) when a batch was made by no run, alone when none was; and `Alter` (`Age`): the age of the newest and of the oldest batch date among its vessels, joined by ` – `, or one when the two read alike, `–` when no batch has a date, and marked as old, in a `span.age-old`, when the oldest age is a year or more;
- on the commercial chemical list, `Gruppe` (`Group`): the substance's inventory group; `Lieferanten` (`Suppliers`): the suppliers of the batches, `unbekannt` (`unknown`) for a batch without one, the first followed by `+<n>`, the number of the others; and `Angebrochen` (`Opened`): the earliest `opened_on` among its vessels, or `versiegelt` (`sealed`) when all are sealed.

An age runs from a batch's date to today in whole calendar months, a month being complete on the same day of the month, or on a shorter month's last day: `heute` (`today`) for today, `1 Tag` (`1 day`) and `<n> Tage` (`<n> days`) below one month, `<n> Mon.` (`<n> mo.`) below twelve months, and `<y> J` (`<y> y`) or `<y> J <m> Mon.` (`<y> y <m> mo.`) from twelve months.

GET parameters filter the list and keep their values; a filter on vessels admits vessels, and a row is listed while it has at least one vessel the filters admit:

- on both lists, `q`: vessels in whose substance's name, German name, short name or CAS number, or in whose batch's number, supplier's batch or supplier's label or German label, the text is found regardless of case, and on the intermediate list also in the number of the order that made the batch; and `location`: stored vessels at the storage place with that ID or a place under it, flasks never;
- on the intermediate list, `class`: substances filed under the chemical class with that ID or under a class filed below it, at any depth; `flask=1`: flasks; and `old=1`: vessels whose batch's age is a year or more;
- on the commercial chemical list, `group`: substances filed under the inventory group with that ID or under a group filed below it, at any depth; `supplier`: vessels of batches bought from the supplier with that ID; and `sealed=1`: sealed vessels.

A `class` or `group` value that names no term lists none. The page offers the places of the category's open stored vessels and those above them, as Storage places states, and each supplier of its bought batches by its shown label, and each term of the chemical classes or inventory groups in the order of the vocabulary's page; the value in force is offered even when no vessel has it any more. The list shows its substances in the views `Tabelle` and `Details`, remembered in the cookies `intermediate-list-view` and `chemical-list-view`, with one substance selected by `selected=<id>`, `<id>` its ID, as the item list does with its items.

The details view shows, with the table, the selected substance and its vessels, the same vessels its row describes: its name, linking to its page, and for a signed-in user `Neue Charge` to `/inventory/batches/new/?substance=<id>&fixed=1` on the intermediate list and `Wareneingang` to `/inventory/batches/new/?substance=<id>&source=bought&fixed=1` on the commercial chemical list, each fixing the substance (web-app "Choices set by the opener"); and its lot table, a table of its vessels, ordered by their batch's date, oldest first and vessels without one last, then by id, with the columns `Gefäß`, `Charge`, `Menge`, `Ort`, `Herkunft` and `Datum` (`Vessel`, `Batch`, `Amount`, `Location`, `Source`, `Date`), and on the commercial chemical list `Angebrochen am` (`Opened on`) after `Datum`: `#<id>`, linking to the vessel's page; the batch, linking to its page; the amount; the location, `nicht hinterlegt` without one, or `Kolben` (`Flask`) for a flask; for a made batch the order's number linking to its page and the run's stage and label, or `ohne Auftrag` when no run made it, followed by the journal entry linking to its notebook's page where the batch names one, and for a bought batch the supplier and the supplier's article number; the batch's date; and the `opened_on` or `versiegelt`. Each row of the lot table carries `data-item` with the vessel's id, and the lot table sorts in the browser (web-app "Widgets").

One vessel of the lot table is selected, its lot: the one `lot=<id>` names among the vessels the table lists, else the first. Its row carries `aria-current="true"`, and a click without a modifier key in a row, not on its links, or the arrow keys up and down within the lot table, select another lot without changing the selected substance. With the lot table the details show the lot's details as the vessel list's details show a vessel (Vessel details): its note, its five newest movements and, for a signed-in user, `Entnahme` (`Withdraw`) on an open vessel, `Umfüllen` (`Transfer`), `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and `Entsorgen` (`Dispose`) on an open flask of an order that is not closed, which open the vessel's forms in a dialog over the page (web-app "Form dialogs"). The lot's details come from `/inventory/intermediates/<substance>/lots/<id>/` and `/inventory/chemicals/<substance>/lots/<id>/`, `<substance>` the substance's ID, which answer an htmx request with the lot's details alone and set `HX-Replace-Url` to the list's URL with the active filters, `selected` naming the substance and `lot` naming the vessel, vary on `HX-Request` and `HX-Current-URL`, and redirect any other request there; an ID or a value that names no open vessel of the substance in the list's category answers 404, and so does an id of a vessel the active filters, those of a same-host `HX-Current-URL`, else of the request's query, do not admit. The list's address names the resolved `lot` whenever a lot is selected, as it names the resolved `selected`. The substance's details endpoint answers the selection of a substance: it shows and names the first vessel of its lot table as the lot, whatever `lot` the request or `HX-Current-URL` carries, and names no lot when the filters admit none of its vessels.

The list selects only among the substances it lists, so after a save that leaves the selected substance no vessel the filters admit, the first substance listed is selected, and none when the list is empty. Details requested directly for a substance that has open vessels of the category, none of which the filters admit, show `Keine Gefäße` (`No vessels`) in place of the table.

#### Scenario: Intermediates by substance
- **WHEN** `Acetophenone`, which has no article, has a flask of a batch made by a run of order `P-021` holding `1` g, a stored vessel of the same batch holding `1,5` g in `Chemikalienschrank 3` and one of a batch made by a run of `P-008` holding `12` g there, and a bought vessel, and a test client requests the intermediate list
- **THEN** it shows one row of `Acetophenone` with `14,5 g`, `3` and `1 Kolben`, `Chemikalienschrank 3` and `im Kolben`, `P-008` and `P-021`, and the mark `+gekauft`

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
- **THEN** the lot table shows the three vessels of `Acetophenone`, the flask with `Kolben` and `P-021`; the first is the selected lot, whose details offer `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog; and the details link `Neue Charge` to `/inventory/batches/new/?substance=<id>&fixed=1`

#### Scenario: Booking in a dialog
- **WHEN** a signed-in user selects a vessel holding `12` g as the lot, opens its `Entnahme` and books `2` g into a run of a running order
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

### Requirement: Live inventory lists
All eight inventory lists—`/inventory/end-products/`, `/inventory/intermediates/`, `/inventory/chemicals/`, `/inventory/end-products/bulk/`, `/inventory/end-products/articles/`, `/inventory/deliveries/`, `/inventory/batches/`, and `/inventory/vessels/`—SHALL implement live list updates (web-app "Live lists") as main lists (web-app "Main lists"):

- Each list's filter form updates `#item-rows` in place with `outerMorph` and updates its count, `#item-head`, `#item-detail` and `#filter-selected` out of band with disjoint `:outerMorph` selectors. It uses triggers scoped exclusively to its own controls: `submit`; a single `change` clause, `change target:select` when only selects are inside `#filters`, or a `change` trigger limited to the form's select and check box controls when both selects and checkboxes are inside `#filters`; and `search from:#filter-q` / `input delay:200ms from:#filter-q` where present. It synchronizes with split-view row requests on `#main:replace`.
- Each list's column header links update `#item-rows` in place via HTMX with `hx-sync="#main:replace"`, and its count, `#item-head`, `#item-detail` and `#filters` out of band, keeping their `href` fallbacks.
- On `/inventory/end-products/`, the header links (`#item-head`), the stock-status menu links (`#stock-entries`) and the `Reset` link in `#list-summary` use disjoint OOB targets that morph `#filters:outerMorph`, without separately targeting their children `#filter-selected` or `#filter-hidden`, so visible filter controls stay synchronized with the applied response and URL. They keep their `href` / `method="get"` fallbacks.
- Each list's HTMX GET response sets `HX-Push-Url` to its canonical path and cleaned query. On every list the query names `sort` and `dir=desc` as web-app "Main lists" states, and the resolved `selected` (omitted when empty):
  - `/inventory/end-products/`: nonempty `q`, `category`, `stock`, `container`, `place`, and `selected` naming an item ID;
  - `/inventory/intermediates/`: nonempty `q`, `location`, `class`, `flask=1`, `old=1`, `selected` naming a substance's ID, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/inventory/chemicals/`: nonempty `q`, `location`, `group`, `supplier`, `sealed=1`, `selected` naming a substance's ID, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/inventory/end-products/bulk/`: trimmed `q`, nonempty `location`, valid `source`, `flask=1`, and `selected` naming a vessel ID;
  - `/inventory/end-products/articles/`: trimmed `q`, nonempty `category`, `unnumbered=1`, and `selected` naming a substance's ID;
  - `/inventory/deliveries/`: trimmed `q`, numeric `item`, and `selected` naming a note ID;
  - `/inventory/batches/`: trimmed `q`, and `selected` naming a batch ID;
  - `/inventory/vessels/`: valid `kind`, `flask=1`, `empty=1`, and `selected` naming a vessel ID.
- The details endpoints set `HX-Replace-Url` to their list URL with the active filters and `selected` naming the requested record. They are `/inventory/items/<id>/detail/`, `/inventory/intermediates/<substance>/`, `/inventory/chemicals/<substance>/`, `/inventory/end-products/bulk/<id>/`, `/inventory/end-products/articles/<substance>/`, `<substance>` a substance's ID, `/inventory/deliveries/<id>/detail/`, `/inventory/batches/<id>/detail/`, and `/inventory/vessels/<id>/detail/`. The intermediate and commercial chemical lists' substance endpoints also name the substance's first lot, and their lot endpoints, `/inventory/intermediates/<substance>/lots/<id>/` and `/inventory/chemicals/<substance>/lots/<id>/`, name `selected` and `lot` ("Lists by substance").

#### Scenario: Live filtering on category lists
- **WHEN** a test client requests `/inventory/intermediates/?location=<shelf-1>&sealed=1&selected=missing`, `/inventory/intermediates/?location=nowhere`, and `/inventory/chemicals/?sealed=1&flask=1` with `HX-Request: true`, a term's name in angle brackets in a query, such as `<shelf-1>`, standing for that term's ID
- **THEN** each page's filter form carries `hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers, `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and `hx-select-oob` naming `#category-count:outerMorph`, `#item-head:outerMorph`, `#item-detail:outerMorph`, and `#filter-selected:outerMorph`
- **AND** the first sets `HX-Push-Url` to `/inventory/intermediates/?location=<shelf-1>&selected=<resolved>&lot=<resolved>`, dropping `sealed`; the second to `/inventory/intermediates/?location=nowhere` with no `selected`; and the third to `/inventory/chemicals/?sealed=1&selected=<resolved>&lot=<resolved>`, dropping `flask`

#### Scenario: Live filtering, sorting, stock status, and reset on the item list
- **WHEN** a test client requests `/inventory/end-products/?category=<esters>&stock=bogus&sort=stock&dir=desc&q=` with `HX-Request: true`, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** `#filters`, the `#item-head` sort links, the `#stock-entries` links, and the `#list-summary` reset link carry HTMX live attributes targeting `#item-rows` with `outerMorph` and `hx-sync="#main:replace"`, and `#filters` triggers on a change of its `container` and `place` selects
- **AND** the sort, stock, and Reset links' `hx-select-oob` morph `#filters:outerMorph` without overlapping `#filter-selected` or `#filter-hidden`, and `HX-Push-Url` equals `/inventory/end-products/?category=<esters>&sort=stock&dir=desc&selected=<resolved>`

#### Scenario: Live filtering on bulk, article, delivery, batch, and vessel lists
- **WHEN** a test client requests `/inventory/end-products/bulk/?flask=1&source=bogus&q=+CH+`, `/inventory/deliveries/?q=+LS+&item=abc`, `/inventory/batches/?q=+B-1+&sort=bogus`, `/inventory/vessels/?kind=bogus&empty=1&sort=amount`, and `/inventory/end-products/articles/?q=+zimt+&category=&unnumbered=1` with `HX-Request: true`
- **THEN** each list's filter form carries scoped HTMX live attributes targeting `#item-rows` with `outerMorph`, `hx-sync="#main:replace"`, and `:outerMorph` OOB targets for its count, `#item-head`, `#item-detail` and `#filter-selected`
- **AND** their `HX-Push-Url` headers drop invalid values, trim `q`, resolve `selected`, drop the batch list's unknown `sort`, keep the vessel list's `sort=amount`, and drop the article list's empty `category`

#### Scenario: Inventory details endpoints replace the list URL
- **WHEN** a test client requests these with `HX-Request: true`:, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
  - `/inventory/items/<id>/detail/` with `HX-Current-URL: http://testserver/inventory/end-products/?category=<esters>&selected=999`;
  - `/inventory/intermediates/<substance>/?location=<shelf-1>`;
  - `/inventory/items/<id>/detail/` with a foreign-host `HX-Current-URL`;
  - `/inventory/batches/<id>/detail/` with `HX-Current-URL: http://testserver/inventory/batches/?q=KL&sort=yield`;
  - `/inventory/end-products/articles/<article>/` with `HX-Current-URL: http://testserver/inventory/end-products/articles/?unnumbered=1&selected=nope`
- **THEN** the first sets `HX-Replace-Url` to `/inventory/end-products/?category=<esters>&selected=<id>`, the second to `/inventory/intermediates/?location=<shelf-1>&selected=<substance>&lot=<first>`, the third to `/inventory/end-products/?selected=<id>`, the fourth to `/inventory/batches/?q=KL&sort=yield&selected=<id>`, and the fifth to `/inventory/end-products/articles/?unnumbered=1&selected=<article>`
- **AND** all five return only `#item-detail`

### Requirement: Batch details
The batch list SHALL be a main list (web-app "Main lists") whose details of a batch, `/inventory/batches/<id>/detail/`, show:

- the batch as heading, linking to its page;
- its substance, linking to its page, with the article number of the substance's article when there is one;
- its source as the batch list shows it;
- for a made batch, its journal entry, linking to its notebook's page, and its yield;
- its date;
- each field `–` when it has no value;
- its open vessels in a table with the columns `Gefäß`, `Art`, `Ort` and `Menge` (`Vessel`, `Kind`, `Location`, `Amount`), each vessel as `#<id>` linking to its page, its kind marked `Kolben` for a flask and sorted by kind, its location (`–` when none), ordered as the batch page orders them, or `Keine` (`None`) when it has none;
- a link `Chargenseite öffnen` (`Open batch page`) to the batch's page.

For a signed-in user the details also link `Bearbeiten` (`Edit`) and `Neues Gefäß` (`New vessel`), as the batch page does.

#### Scenario: Details of a batch
- **WHEN** a made batch `KL0412` of `(E)-Cinnamic acid` naming the journal entry `AE-1/9` has a stored vessel of `2` g in `Kühlschrank 2` and a used-up flask, and a test client requests the batch list with `selected` naming it
- **THEN** `#item-detail` is headed `KL0412` linking to `/inventory/batches/<id>/`, names `CH-0012`, links `AE-1/9` to `/journal/AE-1/`, lists the stored vessel with `Kühlschrank 2` and `2 g` and not the flask, and links `Chargenseite öffnen`

### Requirement: Vessel details
The vessel list SHALL be a main list (web-app "Main lists") whose details of a vessel, `/inventory/vessels/<id>/detail/`, show:

- the vessel as heading, linking to its page;
- its batch, linking to its page;
- its substance, linking to its page, with the article number of the substance's article when there is one;
- its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location (`–` when none) and note;
- for a vessel of a bought batch, `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`);
- the mark `aufgebraucht` (`used up`) at zero;
- its five newest movements in booking order, newest first, with date, kind, amount and note, as the bulk list's details show them;
- a link `Gefäßseite öffnen` (`Open vessel page`) to the vessel's page.

For a signed-in user the details offer `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and on an open flask of an order that is not closed also `Entsorgen` (`Dispose`). They open the vessel's forms in a dialog over the page (web-app "Form dialogs"), as the intermediate list's details do.

#### Scenario: Details of a vessel
- **WHEN** a bought vessel of `Benzaldehyde` from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, had two withdrawals booked, and a signed-in user requests the vessel list with `selected` naming it
- **THEN** `#item-detail` is headed by the vessel linking to its page, shows `41 g`, `Kühlschrank 1` and `Angebrochen am 05.03.2026`, lists its opening and both withdrawals newest first, and offers `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog

#### Scenario: Entsorgen in the details
- **WHEN** a signed-in user requests the vessel list with `selected` naming an open flask of a running order, and then a stored vessel
- **THEN** the first's details offer `Entsorgen` opening in a dialog, and the second's do not

#### Scenario: A used-up vessel
- **WHEN** a signed-in user requests the vessel list with `empty=1` and `selected` naming a used-up vessel
- **THEN** its details carry `aufgebraucht` and offer `Korrigieren` and `Bearbeiten` but neither `Entnahme` nor `Umfüllen`

#### Scenario: The disposal form
- **WHEN** a signed-in user requests the disposal form of an open flask of a running order holding `2` g, of a stored vessel, and of the flask of an ended order
- **THEN** the first offers the amount `2` in `g`, the date and the note; posting it unchanged without a note shows an error at the note; the second and third answer with an error and book nothing

### Requirement: Open deliveries
The `inventory` package SHALL book open deliveries (`Abgaben ohne Lieferschein`, `deliveries without note`): deliveries made before the delivery note that records them, each a `delivery` movement (Item movements) of an item with an article number, from the share of a batch of the item's substance (Stock by batch), with a count above zero, a date never after today, a recipient, an optional note, and no delivery note. A delivery's recipient is either one of the recipients (Recipients and suppliers) or own use (`Eigener Bedarf`, `Own use`); deliveries are of one recipient when they name the same recipient. A delivery that names no delivery note, is not for own use and is not reversed is open. A delivery for own use is complete when it is booked: it is never open, and no note names it. Open deliveries and deliveries for own use are reversed as any delivery is; a reversed delivery is no longer open.

For a signed-in user, the application SHALL offer:

- `/inventory/deliveries/open/new/`: open deliveries with rows (Delivery rows), each offering the items and batches the historical delivery note form's rows offer, shown as they show them, with `?item=` and the page's script narrowing the batches as on that form (Inventory forms), and a date, today by default, a recipient and a note, all three for every row. The recipient is a choice among the recipients (web-app "Searchable choices"), by their shown labels, or none, beside a check box `Eigener Bedarf` (`Own use`) and an inline `Neuer Empfänger` (`New recipient`) sub-dialog link to `/registry/recipients/new/?next=<form_url>`, left out when the form is itself opened in `#lab-subdialog`; a recipient saved there is added to the choice and chosen; a form with a recipient and the check box, or with neither, is refused at the recipient, and so is a recipient that names none. A row with only some of item, batch and count is refused at the field missing, rows left empty are ignored, and a form without a row is refused. It books, for each row in order, an assignment where the row's batch holds too few containers, then the row's delivery, to the recipient or for own use, all dated as the form and in one transaction; a row asking for more containers than its batch and the item's share of unknown batch hold, after the rows before it, an item and batch twice, and a batch of another substance than the item's are refused at that row, and nothing changes. The form is titled `Abgabe buchen` (`Book delivery`). It is a page, and a saved form leads, with a message naming the number of deliveries, to the open-delivery list;
- `/inventory/deliveries/new/` (`Neuer Lieferschein`, `New delivery note`): a current delivery note made from open deliveries. With `?recipient=<id>`, `<id>` the ID of a recipient with open deliveries, it is the collection form of that recipient: a current delivery note to that recipient made from its open deliveries, with its number pre-filled as a read-only suggestion from `delivery_note_number_format` beside an `Ändern` (`Change`) button (required and matching `delivery_note_number_format`), date, today by default, and note, as on the historical delivery note form, the recipient shown and not editable, and every open delivery of that recipient, each with a check box, checked by default, shown with its date, the item as a delivery note's row shows it, its batch and its count. Saving makes the note with that recipient, one line for each item and batch among the deliveries checked, its count their sum, sets each checked delivery's `delivery_note` to the note, and books no movement, all in one transaction. A form with no delivery checked, a date after today or before the newest checked delivery's date, a number another note has, and a checked delivery that is not an open delivery of that recipient when the form is saved are refused with an error on the form, and nothing changes; this holds too when no open delivery of that recipient is left by then. A saved form leads, with a message naming the note, to the note's page. Requested with GET without `recipient`, or with one that names no recipient with an open delivery, the form starts from the open deliveries as they are: where no recipient has one, it says `Es gibt keine offenen Abgaben.` (`There are no open deliveries.`), offers no field, and links `Abgabe buchen` (`Book delivery`) to the open-delivery form; where one recipient has, it is that recipient's collection form, posting with that recipient's ID as `recipient`; where several have, it lists them, in the order of the open-delivery list, each with the number of its open deliveries and linking to its collection form, and offers no field. In a dialog, these links show what they lead to in the same dialog (web-app "Form dialogs").

`/inventory/deliveries/open/` SHALL list the open deliveries under the heading `Lieferungen` (Delivery layers), by recipient, the recipients in order of their shown labels, each in a widget of its own (web-app "Widgets") headed by its shown label and the number of its deliveries and offering, for a signed-in user, a button `Lieferschein erstellen` (`Make delivery note`) to the collection form for that recipient; and in each recipient's widget its deliveries, oldest date first, then oldest booking first, each with its date, the item's article number linking to its page, its name and size, the batch linking to its page, the count, the user's initials and the note. A signed-in user sees beside each delivery `Stornieren` (`Reverse`), which opens the delivery's reversal form in a dialog over the page (web-app "Form dialogs"), and, as the page's primary button, `Abgabe buchen` (`Book delivery`) to the open-delivery form. Without open deliveries the list says `Es gibt keine offenen Abgaben.` (`There are no open deliveries.`).

#### Scenario: An open delivery lowers the stock
- **WHEN** on 2026-11-25 a signed-in user books an open delivery of 2 containers of the batch `KL0412` of an item holding 5 of it, to `AK Weber`
- **THEN** the item has 3, its newest movement is a delivery of 2 dated 2026-11-25 to `AK Weber` naming no delivery note, the open-delivery list lists it under `AK Weber`, and no delivery note exists

#### Scenario: A recipient is required
- **WHEN** the recipient `weber` exists and a signed-in user posts the open-delivery form with a row of 2 containers, once with no recipient and without `Eigener Bedarf`, and once with the recipient `<weber>` and `Eigener Bedarf` checked, a term's name in angle brackets in a post, such as `<weber>`, standing for that term's ID
- **THEN** each time the form shows an error at the recipient and the item keeps its quantity

#### Scenario: Recipients offered
- **WHEN** the recipients `production`, labelled `Produktion`, and `weber`, labelled `AK Weber`, exist, and a signed-in user requests the open-delivery form and then posts it with a row and a recipient value that names no recipient
- **THEN** its recipient is a searchable choice offering `AK Weber` and `Produktion`, in that order, with an empty option, and the post shows an error at the recipient and books nothing

#### Scenario: Own use
- **WHEN** on 2026-11-25 a signed-in user books, with `Eigener Bedarf` checked, a delivery of 2 containers of `KL0412` of an item holding 5 of it
- **THEN** the item has 3, the delivery is for own use and names no delivery note, the open-delivery list does not list it, the delivery list does not count it as open, and the item's consumption in the fourth quarter of 2026 is 0 and its own use 2

#### Scenario: One row too many refuses the form
- **WHEN** a signed-in user posts the open-delivery form with 2 containers of a batch of an item holding 5 of it, and 4 of a batch of an item holding 3 of it and none of unknown batch
- **THEN** the form shows an error at the second row and both items keep their quantities

#### Scenario: Grouped by recipient
- **WHEN** the open deliveries are one to `Produktion` and two to `AK Weber`, and a signed-in user requests the open-delivery list
- **THEN** it shows a widget for `AK Weber` with 2 deliveries before one for `Produktion` with 1, each widget linking `Lieferschein erstellen` to `/inventory/deliveries/new/?recipient=<id>`, `<id>` the ID of its recipient

#### Scenario: No open deliveries
- **WHEN** no open delivery exists and a test client requests the open-delivery list
- **THEN** it says `Es gibt keine offenen Abgaben.` and shows no recipient's widget

#### Scenario: The week's note of one recipient
- **WHEN** an item has open deliveries to `Produktion` of 2 and 1 containers of `KL0412` dated 2026-11-23 and 2026-11-25, another item one of 3 of `KL0420` to `Produktion` and one of 1 of `KL0420` to `AK Weber`, and on 2026-11-27 a signed-in user posts the collection form for `Produktion` dated 2026-11-27 with its defaults
- **THEN** one current note exists, to `Produktion` and dated 2026-11-27, with a line of 3 of `KL0412` and a line of 3 of `KL0420`; both items keep their quantities; the three deliveries name the note and keep their dates; and the open-delivery list lists the delivery to `AK Weber` alone

#### Scenario: Another recipient's delivery refused
- **WHEN** a signed-in user posts the collection form for `Produktion` with an open delivery to `AK Weber` checked
- **THEN** the form shows an error, no note exists, and the delivery is still open

#### Scenario: A delivery left for the next note
- **WHEN** a signed-in user posts the collection form for a recipient with one of its two open deliveries unchecked
- **THEN** the note has a line of the checked delivery alone, and the open-delivery list still lists the other

#### Scenario: No note dated before its deliveries
- **WHEN** an open delivery is dated 2026-11-25 and a signed-in user posts the collection form for its recipient dated 2026-11-24 with it checked
- **THEN** the form shows an error at the date and no note exists

#### Scenario: Collected twice
- **WHEN** two collection forms for one recipient are prepared with that recipient's only open delivery checked and then posted one after the other
- **THEN** the first makes its note, the second shows an error on the form rather than leading to the list, and only one note exists

#### Scenario: Collected by ID
- **WHEN** the only open delivery is to the recipient `weber`, labelled `AK Weber & Co + #2`, and a signed-in user follows its group's `Lieferschein erstellen` and posts the form with its defaults, a term's name in angle brackets in a query, such as `<weber>`, standing for that term's ID
- **THEN** the link names `?recipient=<weber>`, the form shows the recipient as `AK Weber & Co + #2`, the note names `weber`, and the open-delivery list is empty

#### Scenario: Nothing to collect
- **WHEN** no open delivery exists and a signed-in user requests the new delivery note form, and the same with `?recipient=<weber>`, a term's name in angle brackets in a query, such as `<weber>`, standing for that term's ID
- **THEN** each answer says `Es gibt keine offenen Abgaben.`, links `Abgabe buchen` to `/inventory/deliveries/open/new/`, offers no field, and nothing is booked

#### Scenario: One recipient to collect
- **WHEN** only `AK Weber`, the recipient `weber`, has open deliveries, and a signed-in user requests the new delivery note form, and the same with `?recipient=<production>` naming a recipient without open deliveries and with `?recipient=no-such-recipient`, a term's name in angle brackets in a query, such as `<production>`, standing for that term's ID
- **THEN** each answer is the collection form of `weber`, posting to `/inventory/deliveries/new/?recipient=<weber>`, with its deliveries checked

#### Scenario: A recipient chosen first
- **WHEN** `Produktion`, the recipient `production`, has one open delivery and `AK Weber`, the recipient `weber`, has two, and a signed-in user requests the new delivery note form, a term's name in angle brackets in a query, such as `<weber>`, standing for that term's ID
- **THEN** it lists `AK Weber` with 2 before `Produktion` with 1, linking to `/inventory/deliveries/new/?recipient=<weber>` and `/inventory/deliveries/new/?recipient=<production>`, and offers no field

#### Scenario: A new recipient while booking
- **WHEN** a signed-in user requests the open-delivery form, and the same targeting `#lab-subdialog-body`
- **THEN** the first offers `Neuer Empfänger` linking to `/registry/recipients/new/` with `next` naming the form's URL, and the second offers no `Neuer Empfänger`

#### Scenario: A reversed open delivery is not collected
- **WHEN** a signed-in user reverses an open delivery with a note
- **THEN** the item has its containers back, and neither the open-delivery list nor the collection form for its recipient offers the delivery

#### Scenario: One delivery of a line reversed
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated in the fourth quarter of 2026, and a signed-in user reverses the delivery of 1
- **THEN** the note's line of `KL0412` shows `teilweise storniert`, the note shows as partly reversed, and the item's consumption in that quarter is 2

### Requirement: Article page
`/inventory/articles/<id>/`, `<id>` the ID of the article's substance, SHALL show an article and its sizes. Its heading is the article number and the article's name, the shown name of its substance, as `<number> · <name>`, or the name alone for an article without an article number. It shows the substance, linking to its page (lab-registry "Registry pages"), and the category, `–` when it has none, and its data in widgets (web-app "Widgets"), titled:

- `Gebinde` (`Containers`): every item of the article, those whose `status` is `active` first and then the others, each group in the order of containers (Items). Each row holds the item's container, linking to the item's page; its `status` when it is not `active`; its quantity with its level (Stock levels); its mean per year and its current year's consumption (Consumption), `–` for a mean there is not; and its runway on hand (production-planning "Runway"), or `–` for an item without demand. It reads `Keine` (`None`) for an article without items.
- `Prognose` (`Forecast`): the article's forecast, as `production-planning` states under Article forecast.
- `Bulk`: each open vessel of the article's substance, with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page; or `Keine` (`None`).
- `Aufträge` (`Orders`): the orders that match the article (production-planning "Matching orders and articles"), running ones first, then planned ones, each of these by number, then the others by end date, newest first, those without one last, then by number, each with its number linking to its page and its state, a planned or running one marked `verspätet` (`late`) when its slack is below zero; or `Keine` (`None`).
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

GET parameters select the articles listed and keep their values: `q` those in whose article number, category's label or German label, or in whose substance's name or German name, the text is found regardless of case; `category` those of the article category with that ID, the page offering each category in use; and `unnumbered=1` (`Ohne Artikelnr.`, `Without article no.`) those without an article number. The list shows its articles in the views `Tabelle` and `Details`, remembered in the cookie `article-list-view`, with one article selected by `selected=<id>`, the ID of its substance. The details view shows, with the table, the selected article under its heading (Article page), with a link to the article's page and its parts `Artikeldaten` (`Article data`), `Gebinde`, `Prognose`, `Bulk` and `Aufträge` as the article's page shows them, its change history left to the page. Its details endpoint is `/inventory/end-products/articles/<id>/`; an `<id>` that names no article answers 404. A signed-in user sees the link `Neuer Artikel` (`New article`) to `/inventory/end-products/new-article/`, and in the details of an article: `Artikelnr. eintragen` (`Enter article number`) when it has none, `Neues Gebinde` (`New item`) to `/inventory/end-products/new/?article=<id>&fixed=1`, fixing the article (web-app "Choices set by the opener"), and `Bearbeiten` (`Edit`) to `/inventory/articles/<id>/edit/`, each opening its form in a dialog over the list (web-app "Form dialogs"). The list needs no sign-in.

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

### Requirement: Article categories
The `inventory` package SHALL keep the article categories (`Artikelkategorien`, `Article categories`), a flat vocabulary whose terms follow the rules of a term of lab-registry "Vocabularies": an ID, `label` and `label_de`, shown as `label_de` on a German site when it has one, else `label`, each term with a change history. An article names at most one category; an article's change history shows a category by its shown label as the category now has it, and a category since deleted as `–`; a category that an article names cannot be deleted. The demo data set writes its categories as terms, each with an English and a German label.

#### Scenario: A category named by an article
- **WHEN** the article of `(E)-Cinnamic acid` names the category `esters`, labelled `Esters` and `Ester`, the article of `aspirin` names `acids`, and a staff user allowed to delete categories requests on a German page the item list and the article's page, then the item list with `?category=<esters>`, and then deletes `esters` in the admin, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** both pages show the category as `Ester`, the filtered list holds the items of `(E)-Cinnamic acid` and none of `aspirin`, and the admin refuses the deletion naming the article of `(E)-Cinnamic acid` as protecting it

#### Scenario: A category in the change history
- **WHEN** the article of `(E)-Cinnamic acid` changes from the category `esters` to `acids`, then `esters` is relabelled `Ester (alt)` in German, and the article's page is requested on a German site, then `esters` is deleted and the page requested again
- **THEN** the first page's history shows the change from `Ester (alt)` to `Säuren`, the second's from `–` to `Säuren`

#### Scenario: Categories offered on the new-article form
- **WHEN** the categories `esters` and `acids` exist and a signed-in user requests the new-article form
- **THEN** its category is a searchable choice offering both by their shown labels, with an empty option, and a post naming `no-such-category` shows an error at the category

#### Scenario: Category chosen and cleared on the article edit form
- **WHEN** the article of `(E)-Cinnamic acid` in `acids` has items of 50 µmol and 100 µmol, and a signed-in user requests the article's edit form, posts it with the category `<esters>`, a term's name in angle brackets in a post, such as `<esters>`, standing for that term's ID, and then posts it again with the category empty
- **THEN** the form offers the category as a searchable choice with `acids` chosen, after the first post both items show `Ester`, and after the second neither shows a category

### Requirement: Recipients and suppliers
The `inventory` package SHALL keep the recipients (`Empfänger`, `Recipients`) and the suppliers (`Lieferanten`, `Suppliers`), two flat vocabularies whose terms follow the rules of an article category's (Article categories): an ID, `label` and `label_de`, shown as `label_de` on a German site when it has one, else `label`, each term with a change history. A delivery note and a delivery name at most one recipient, and a batch at most one supplier; a recipient or supplier that a record names cannot be deleted. Wherever a page, list, form or figure shows a recipient or a supplier, it shows its shown label, and where it orders or ranks them by name, it orders by the shown label as web-app "Main lists" orders text. A change history shows a recipient or supplier by its shown label as the term now has it, and one since deleted as `–`.

#### Scenario: A recipient named by a note
- **WHEN** the recipient `weber` is labelled `Weber group` and `AK Weber`, a delivery note names it, and a staff user allowed to delete recipients requests the note's page on a German site and then deletes `weber` in the admin
- **THEN** the page shows the recipient as `AK Weber`, and the admin refuses the deletion naming the note as protecting it

#### Scenario: A supplier named by a batch
- **WHEN** the supplier `tci` is labelled `TCI` and `abcr` is labelled `abcr`, substances `a` and `b` without an article each have an open vessel of a bought batch, `a`'s from `tci` and `b`'s from `abcr`, and a test client requests the batch page of `a`'s batch and the commercial chemical list with `supplier=<tci>`, a term's name in angle brackets in a query, such as `<tci>`, standing for that term's ID
- **THEN** the page shows `TCI` as the supplier, and the list holds `a` and not `b`

### Requirement: Storage places
The `inventory` package SHALL keep the storage places (`Lagerorte`, `Storage places`), a vocabulary whose terms follow the rules of an article category's (Article categories), each term with a change history, and each filed under a parent of its own or none, at most three levels deep: a place without a parent is a storage location (`Lagerort`), such as a cupboard or a fridge; one under a storage location a compartment (`Fach`); and one under a compartment a box (`Box`). A place under a box is refused, and so is a parent that is the place itself or a place filed under it, or that would put a place filed under it below the third level. A place shows as its path: the shown labels of its storage location, its compartment and itself, from the top down, joined by ` › `. An item and a vessel each name at most one place, at any level; a place that an item or a vessel names, or that has a place under it, cannot be deleted. Wherever a page, list, form or history shows an item's place or a vessel's location, it shows the place's path, and a place since deleted as `–`, except the item list's table, which splits or collapses the top-level storage location as Item list states; where a list orders by it, it orders the shown text as web-app "Main lists" orders text. A filter by a place admits the records at that place itself and at every place under it; it names the place by its ID. At each level of the tree, sibling storage places are ordered naturally by their shown label as web-app "Main lists" orders text (digit runs by value, such as `Box 1`, `Box 2`, `Box 16`), then by ID. A list offers, in the order of the storage places' page and each as its path (except the item list's `Lagerort` and `Fach / Box` filters, which follow Item list), the places of the records it lists without that filter and every place above one, and the place in force even when no record names it any more; a value that names no place lists none and is offered as the value itself.

#### Scenario: A box in its compartment
- **WHEN** the storage location `cupboard-1` labelled `Schrank 1` holds the compartment `cupboard-1-2` labelled `Fach 2`, which holds the box `cupboard-1-2-7` labelled `Box 7`, an item is kept in the box and another in `cupboard-1`, and a test client requests the item list, then with `place=<cupboard-1-2>`, then with `place=<cupboard-1>`, a term's name in angle brackets in a query, such as `<cupboard-1-2>`, standing for that term's ID
- **THEN** the first item's row shows `Fach 2 › Box 7` with `title="Schrank 1 › Fach 2 › Box 7"` and its details show `Schrank 1 › Fach 2 › Box 7`, the second item's row shows `Schrank 1`, the second request lists the first item alone, and the third both

#### Scenario: No fourth level
- **WHEN** the places `a` › `b` › `c` and the storage location `d` exist, and a signed-in user posts a new storage place under the box `c`, and then the edit form of `a` with the parent `d`
- **THEN** each form shows an error at the parent, no place is created, and the path of `c` is still `a › b › c`

#### Scenario: A compartment and what is under it
- **WHEN** a substance has stored intermediate vessels of 1 g in the compartment `s-1` of the storage location `s`, of 2 g in the box `s-1-a` of `s-1`, and of 4 g in the compartment `s-2` of `s`, and a test client requests the intermediate list with `location=<s-1>`, a term's name in angle brackets in a query, such as `<s-1>`, standing for that term's ID
- **THEN** its row shows 3 g and its details list the first two vessels alone

#### Scenario: Natural order of storage places
- **WHEN** a compartment holds boxes `box-1` (`Box 1`), `box-16` (`Box 16`) and `box-2` (`Box 2`), each holding an item, and a test client requests the storage places page, the item list filter and a form's place choice
- **THEN** all three list `Box 1`, `Box 2`, `Box 16` in that order

### Requirement: Delivery rows
The historical delivery note form (Inventory forms) and the open-delivery form (Open deliveries) SHALL hold their lines in rows added on demand, each row an item, a batch and a count as those forms describe, the fields of row `<n>` named `item_<n>`, `batch_<n>` and `count_<n>`, `<n>` a whole number below 1000. Requested without input, a form holds one row, `<n>` 0, or one row for each item `?item=` puts in it, up to 50. A posted form holds the rows its input names a field of, in order of `<n>`, the first 50 of them, and one row, `<n>` 0, when it names none; a row whose fields the input lacks is no row of the form, and shows no more when the form shows again. Empty rows are ignored.

`Zeile hinzufügen` (`Add row`) is a plain button that adds an empty row below the last in the browser without requesting the form again, its `<n>` one above the highest of the form, moving focus to its item choice and saving nothing. A form of 50 rows, or whose highest `<n>` is 999, does not offer the button. Each row has a button `Zeile entfernen` (`Remove row`) while the form holds more than one row, which removes the row with its input.

Each row holding an item offers a link `Neue Charge` (`New batch`) pointing to `/inventory/batches/new/?substance=<id>&next=<form_url>`, `<id>` the ID of the item's substance and `<form_url>` the delivery form's own action URL encoded as one query value; a row without an item hides the link. Following `Neue Charge` in the browser opens the new-batch form in a modal sub-dialog over the delivery form (web-app "Form dialogs") without discarding the delivery form's input. Once the batch is saved, the sub-dialog closes, the new batch is added to every row's batch choices (and to the row template) under its substance, selected in the row that opened the link when the saved batch belongs to that row's substance, and the preview updates; closing or cancelling the sub-dialog leaves the delivery form unchanged.

Each row holding an item shows, under `Bestand danach` (`Stock after`), the item's quantity after the rows above it of the same item that are counted here. A row with an item, a batch of the item's substance and a count above zero is counted: it also shows an arrow and the quantity after its count too, with the level (Stock levels) the item would have with that quantity, everything else as of today before the booking, shown with the class `level-<level>` and its label as text; for an item whose level is `undelivered` before the booking, the level after is the one it would have, as of today, once its counted rows on the form up to this one are booked on the form's date (Consumption), so that a first delivery shows the level it leads to rather than `undelivered`; later rows of the item start from that quantity, and the containers it takes come from the share of its batch first and then from the share of unknown batch, as the booking assigns them (Stock by batch). Where its count exceeds what the item's containers of its batch and of unknown batch hold after the rows above it, the row is not counted: it shows `zu wenig` (`too few`) after the quantity instead, and later rows start from the quantity before it. Any other row holding an item shows the quantity alone, with its level. On the historical delivery note form, which changes no stock, every row holding an item shows the item's quantity alone, with its level. Where the item still holds containers of unknown batch in the shown stock (after the row when counted, or before the row when not counted, on a shortage, or on a historical note), the cell also notes how many, as `davon <n> unbekannt` (`<n> unknown`). Above the rows the form shows how many rows hold an item and a count above zero and their counts' sum, such as `3 Zeilen · 6 Gebinde` (`3 rows · 6 containers`). The cells and the sum are marked `Noch nicht gebucht` (`Not yet booked`); saving still decides, and a booking refused shows its errors as before.

Posting a form with `preview` answers the cells of its rows and the sum alone, without the form, its fields or any error, and saves nothing. A form requests them so whenever a row's item, batch or count changes, the open-delivery form's date changes, or a row is added or removed, and shows them in place without disturbing the input or the focus, a row's cell emptied when it no longer holds an item.

Beside its button that books, each form offers `Speichern und weitere` (`Save and add another`), which posts `again` and saves as that button does, with the same message, and then shows the form as it is requested without input, the date today, one empty row, no `?item=` items and nothing checked. Requested as a page, the save leads to the form's address without its query; saved in a dialog, the dialog stays open with the new form (web-app "Form dialogs"), and a main list selects the record created as after any save. Invalid input and a booking refused answer as they do for the button that books, with the input and the errors in the form.

#### Scenario: One row to start
- **WHEN** a signed-in user requests the historical delivery note form, the same with `?item=<a>&item=<b>`, and the open-delivery form
- **THEN** the first holds one empty row, the second two rows holding `<a>` and `<b>`, and the third one empty row

#### Scenario: A removed row is ignored
- **WHEN** a signed-in user posts the open-delivery form with complete rows 0 and 2 and no fields of row 1, and then the same with row 2 asking for more containers than the item holds
- **THEN** the first books two deliveries; the second shows the form with rows 0 and 2 alone, the error at `count_2` and in the summary linking to it, and books nothing

#### Scenario: Row count bounds
- **WHEN** a signed-in user posts the open-delivery form with empty rows 0 to 79 and no date, then with no row fields and no date
- **THEN** the first shows the rows 0 to 49 and no `Zeile hinzufügen`, the second shows row 0 alone with `Zeile hinzufügen`

#### Scenario: Stock after each row
- **WHEN** an active item with deliveries in the current year holds 6 containers, 4 of the batch `KL0412` and 2 of unknown batch, with a mean of use per quarter of 4, and a signed-in user posts the open-delivery form with `preview` and the rows: 2 of the item's `KL0412`, 3 of its `KL0413`, 1 of its `KL0413`, and the item alone
- **THEN** the answer holds no form field and no error, and shows `6 → 4` with the level `watch` for the first row, `4` with `zu wenig` for the second, `4 → 3` with `low` for the third, `3` with `low` for the fourth, and `3 Zeilen · 6 Gebinde`, and nothing is booked

#### Scenario: A historical note leaves the stock
- **WHEN** an item holds 6 containers and a signed-in user posts the historical delivery note form with `preview` and a row of 2 of it
- **THEN** the row's cell shows 6 with its level and no arrow

#### Scenario: Save and add another as a page
- **WHEN** a signed-in user posts a valid historical delivery note with `again` to `/inventory/deliveries/historical/?item=<a>`
- **THEN** the note is saved and the response redirects to `/inventory/deliveries/historical/`

#### Scenario: Save and add another in a dialog
- **WHEN** a signed-in user's page posts valid open deliveries with `again` for a dialog
- **THEN** the deliveries are booked, and the answer holds the open-delivery form with one empty row and tells the page that the form was saved

#### Scenario: Save and add another refused
- **WHEN** a signed-in user's page posts for a dialog the open-delivery form with `again` and a row asking for more containers than the item holds
- **THEN** the answer is the form with the input and the error at that row's count, it tells the page of no save, and nothing is booked

#### Scenario: Unknown-batch hint in row preview
- **WHEN** an active item holds 6 containers, 4 of `KL0412` and 2 of unknown batch, and a signed-in user posts the open-delivery form with `preview` and row 0 holding the item alone, then with row 0 taking 5 of `KL0412` and row 1 holding the item alone, then with row 0 taking 6 of `KL0412`, then with row 0 taking 7 of `KL0412` (shortage), and then posts the historical delivery note form with `preview` and row 0 taking 7 of `KL0412`
- **THEN** the first preview notes `davon 2 unbekannt` on row 0; the second notes `davon 1 unbekannt` on row 0 (`6 → 1`) and `davon 1 unbekannt` on row 1 (`1`); the third (`6 → 0`) omits the unknown-batch note; the fourth (shortage) and fifth (historical) both note `davon 2 unbekannt`

#### Scenario: New batch link on a delivery row
- **WHEN** a signed-in user requests `/inventory/deliveries/open/new/?item=<a>` where `<a>` is an item of `(E)-Cinnamic acid`, opens `Neue Charge` on row 0 in the browser, and saves a new batch `KL9901` of `(E)-Cinnamic acid`, and then opens `Neue Charge` again and saves a batch `KL9902` after changing the substance to `Acetophenone`
- **THEN** row 0 shows a visible `Neue Charge` link to `/inventory/batches/new/` with `substance=<id>`, `<id>` the ID of `(E)-Cinnamic acid`, and `next` naming `/inventory/deliveries/open/new/?item=<a>`; after saving `KL9901` in the sub-dialog, the sub-dialog closes, `KL9901` is offered in every row's batch choice under `(E)-Cinnamic acid` and selected in row 0, and the delivery form's other fields stay intact; after saving `KL9902` of `Acetophenone`, `KL9902` is added under `Acetophenone` and row 0 keeps `KL9901`

#### Scenario: A first delivery shows the level it leads to
- **WHEN** on 2026-12-05 an active item without entered values or deliveries holds 10 containers of unknown batch, and a signed-in user previews the open-delivery form with rows of the item and a batch of its substance counting 2, then 4, then 2 and 3 in two rows
- **THEN** the first shows `10 → 8` with the level `ausreichend`, the second `10 → 6` with `beobachten`, and the third `10 → 8` with `ausreichend` on its first row and `8 → 5` with `beobachten` on its second; the item's level before the booking stays `noch nie abgegeben` wherever no count applies

#### Scenario: A back-dated first delivery
- **WHEN** on 2026-12-05 the same item is previewed on the open-delivery form dated 2026-07-01 with one row counting 4
- **THEN** the row shows `10 → 6` with the level `ausreichend`, the level the item list shows once that delivery is booked

### Requirement: Booking previews
The forms of a filling and a count correction of an item, and of a withdrawal, a disposal, a transfer and a correction of a vessel (Inventory forms), SHALL show above their buttons a preview of what saving them would book, marked `Noch nicht gebucht` (`Not yet booked`) and noting `Verfügbarkeit wird beim Speichern erneut geprüft` (`Availability is checked again on saving`), computed by the application from the form's input and the records as they are. Amounts show in the vessel's unit, with the decimal separator of the active language: a vessel's amount as the vessel's page shows it, rounded from the amount it holds, and an amount taken or passed as entered, or a proposal as `Menge vorschlagen` would fill it in; a quantity with its level shows it as Delivery rows does, the level the item would have with that quantity, everything else as of today before the booking.

- A filling shows the item's quantity, an arrow and its quantity with the count added, with that level; the amount taken from the vessel, the amount entered or, while the amount is empty, the proposal (Filling from bulk) marked `Vorschlag` (`Proposal`); and the vessel's amount, an arrow and its amount after. Where no proposal can be made for want of a molar mass, the preview says so with the message the booking would refuse it with, in place of the amount taken and the vessel's amount after. An amount taken above the vessel's shows `zu wenig` (`too few`) in place of the vessel's amount after.
- A count correction shows the chosen share's containers, an arrow and the count entered, and the item's quantity, an arrow and its quantity after, with that level.
- A withdrawal or a disposal shows the vessel's amount, an arrow and its amount after, or `zu wenig` in place of the latter for an amount above the vessel's. A withdrawal names the vessel with its substance's shown name, as `<substance> · <vessel>`, and, once a run is chosen, the run as the run choice offers it, its order's number and substance, its stage and the run, followed by the journal entry the run names, if any.
- A transfer shows the source's amount, an arrow and its amount after, or `zu wenig` in place of the latter; and the target: a stored vessel chosen with its amount, an arrow and its amount after, the amount converted into its unit as the booking converts it, or, where it cannot be converted for want of a molar mass, the message the booking would refuse it with; or, with a location and no vessel, `Neues Gefäß` (`New vessel`), the location's path and the amount; or, when neither target vessel nor location is entered (and neither field has an error), `Neues Gefäß` (`New vessel`) marked `Ort fehlt` (`Location missing`).
- A vessel's correction shows its amount, an arrow, the amount entered and the difference with its sign, such as `2 g → 1,8 g (−0,2 g)`.

Each part shows what its input allows, and never a value after that saving would refuse. A quantity or amount before needs only its record: the item or vessel of the form, the share chosen (an empty batch choice being the share of unknown batch), the stored vessel chosen as a transfer's target. The arrow and the value after need the input that changes it, valid as the form accepts it, and an amount taken or passed above zero that does not round to zero in six places of its unit or of the base unit, a vessel's correction accepting zero; otherwise they are left out. Where the booking would refuse the input for a reason the preview can tell from the input and the records, the part says so in place of the value after: `zu wenig` for an amount above a vessel's, and the booking's message for want of a molar mass or for a transferred amount that rounds to zero in the target's unit. A transfer naming both a stored vessel and a location shows the source alone; one whose amount is `zu wenig` shows the target's amount before alone. The preview shows no error itself. Posting a form with `preview` answers the preview alone, without the form, its fields or any error, and saves nothing. A form requests its preview whenever one of its fields changes, and shows it in place without disturbing the input or the focus.

#### Scenario: Filling with the proposal
- **WHEN** an active item of 1 g holding 3 containers, without entered values or deliveries, has an open vessel `KL26028` holding 198.5 g of its substance, and a signed-in user posts the item's filling form with `preview`, the count 12, that vessel and no amount
- **THEN** the answer holds no form field and no error, and shows `3 → 15` with the level `noch nie abgegeben`, `12 g` marked `Vorschlag`, and `198,5 g → 186,5 g`, and nothing is booked

#### Scenario: Filling more than the vessel holds
- **WHEN** the same user previews the filling with the count 12 and the amount 250
- **THEN** the preview shows `250 g` and `zu wenig`

#### Scenario: Filling across units
- **WHEN** an item of 10 µmol, whose substance has the molar mass 148.16, has an open vessel holding `1` g, and a signed-in user previews its filling with the count 1 and no amount
- **THEN** the preview shows `0,0014816 g` marked `Vorschlag` and `1 g → 0,999 g`

#### Scenario: Nothing after for a refused amount
- **WHEN** a vessel holds 2 g and a signed-in user previews a withdrawal of -1, then of 0.0000001
- **THEN** both previews show `2 g` and no arrow, and neither shows an error

#### Scenario: No proposal without a molar mass
- **WHEN** an item of 10 µmol of a substance without a molar mass has an open vessel holding 2 g, and a signed-in user previews its filling with the count 2 and no amount
- **THEN** the preview shows the item's quantity after and the message that without a molar mass the amount taken must be entered, and no vessel amount after

#### Scenario: Count correction
- **WHEN** an active item with deliveries in the current year and a mean of use per quarter of 6 holds 5 containers, 2 of unknown batch, and a signed-in user previews its count correction with the empty batch choice and the count 4
- **THEN** the preview shows `2 → 4` and `5 → 7` with the level `watch`

#### Scenario: Transfer into a stored vessel and a new one
- **WHEN** a vessel of a batch of a substance with a molar mass holds 2 g, another stored vessel of the batch holds 100 mg, and a signed-in user previews a transfer of 0.5 into that vessel, then of 0.5 to the location `Schrank › Fach 2` without a vessel
- **THEN** the first shows `2 g → 1,5 g` and `100 mg → 600 mg`, the second `2 g → 1,5 g` and `Neues Gefäß`, `Schrank › Fach 2` and `0,5 g`; the same transfer naming both the vessel and the location shows `2 g → 1,5 g` alone, and one of 3 shows `2 g`, `zu wenig` and `100 mg` with no arrow

#### Scenario: Withdrawal and vessel correction
- **WHEN** a vessel holds 2 g and a signed-in user previews a withdrawal of 3, then a correction to 1.8
- **THEN** the first shows `2 g` and `zu wenig`, the second `2 g → 1,8 g (−0,2 g)`

#### Scenario: Shown with the form
- **WHEN** a signed-in user requests the filling form of an item with `?vessel=<id>` naming an open vessel, and posts it with the count 0
- **THEN** the form shows the preview marked `Noch nicht gebucht` with the vessel's amount, and after the post the error at the count and the preview without the item's quantity after

#### Scenario: Transfer preview before a location is chosen
- **WHEN** a vessel holds 2 g and a signed-in user requests its transfer form or previews a transfer of 0.5 with neither target vessel nor location chosen, and also previews a transfer naming both a stored vessel and a location
- **THEN** the first two show `Neues Gefäß` marked `Ort fehlt` alongside the source vessel, and the third shows the source vessel alone without `Ort fehlt`

#### Scenario: A withdrawal names what it books
- **WHEN** the demo data set is written, its vessel `L260100 #<id>` of `1,3-Diphenylaceton` holds 100 g, and a signed-in user previews a withdrawal of 10 from it with no run, then into run 2 of the first stage of `P-024`, a run that names `CE-3/40`
- **THEN** both show `1,3-Diphenylaceton · L260100 #<id>` with `100 g → 90 g`; the first names no run, the second names `P-024 Hexaphenylbenzol · Stufe 1 · OSDB-0010 · Ansatz 2` and `CE-3/40`

### Requirement: Delivery layers
The open-delivery list and the delivery list SHALL be the two layers of the deliveries, `Offene Abgaben` (`Open deliveries`) and `Lieferscheine` (`Delivery notes`), in this order: each has the heading `Lieferungen` (`Deliveries`) and offers the two layers as links, to `/inventory/deliveries/open/` and `/inventory/deliveries/`, each with its count, the number of open deliveries (Open deliveries) and of all delivery notes, and marks its own as current. The navigation's link `Lieferungen` (`Deliveries`) leads to `/inventory/deliveries/open/`, and every page whose path begins with `/inventory/deliveries/` lies in its section (web-app "Navigation").

#### Scenario: Two layers
- **WHEN** the database holds two open deliveries, one reversed delivery that no note collected, one delivery a note collected and 3 delivery notes, and a test client requests the open-delivery list and the delivery list
- **THEN** each is headed `Lieferungen` and offers `Offene Abgaben` with 2 and `Lieferscheine` with 3, in this order, the first marking `Offene Abgaben` and the second `Lieferscheine` as current

#### Scenario: Deliveries in the navigation
- **WHEN** a test client requests the open-delivery list, the delivery list and a delivery note's page
- **THEN** on each the navigation's link `Lieferungen` leads to `/inventory/deliveries/open/` and carries `aria-current`, `page` on the open-delivery list and `true` on the others, and the link `Endprodukte` carries none

### Requirement: Delivering a selection
The item list's `Auswahl abgeben` (Item list) SHALL deliver every item ticked since the page loaded. A ticked item stays ticked while filtering, sorting or selecting in place hides it, shows ticked again when it is listed again, and is sent with the others when `Auswahl abgeben` is pressed. While at least one item is ticked the button reads `Auswahl abgeben (<n>)` (`Deliver selection (<n>)`), `<n>` the number of ticked items, shown or not; while none is, it reads `Auswahl abgeben` and is disabled, with `aria-disabled="true"`. At most 50 items, the rows an open-delivery form holds (Delivery rows), can be ticked: while 50 are ticked, the boxes of the other items are disabled. Loading or reloading the page starts with no item ticked.

#### Scenario: Counting the selection
- **WHEN** a signed-in user's page shows the item list and the user ticks three items, then unticks one
- **THEN** the button reads `Auswahl abgeben (3)`, then `Auswahl abgeben (2)`, and before the first tick it reads `Auswahl abgeben` and is disabled

#### Scenario: A selection across filters
- **WHEN** a signed-in user ticks an item of the category `Ester` on the item list, filters the list to another category, ticks an item there and presses `Auswahl abgeben`
- **THEN** the button read `Auswahl abgeben (2)` and the open-delivery form opens with a row for each of the two items

#### Scenario: Resetting keeps the selection
- **WHEN** a signed-in user ticks an item on the item list, searches for text no item holds, and follows `Filter zurücksetzen` in the empty row, and then the same with `Zurücksetzen` in the summary
- **THEN** each time the item shows ticked again and the button reads `Auswahl abgeben (1)`

#### Scenario: Fifty at most
- **WHEN** a signed-in user ticks 50 items on the item list of the demo data set extended to 51 items with article numbers
- **THEN** the box of the 51st item is disabled, the button reads `Auswahl abgeben (50)`, and unticking one enables it again

#### Scenario: A reload clears the selection
- **WHEN** a signed-in user ticks two items on the item list and reloads the page
- **THEN** no item is ticked and `Auswahl abgeben` is disabled

### Requirement: Withdrawals into a run
For a signed-in user, `/inventory/vessels/withdraw/?run=<id>` SHALL be a withdrawal into that run that opens in a dialog over the page (web-app "Form dialogs"), headed `Entnahme buchen` (`Book withdrawal`) and naming the run and its order under its heading. It offers its vessel as a table of the open vessels holding anything of its stage's substrates, or of every substance for a stage without an entry, with the columns `Substanz`, `Gefäß`, `Art`, `Ort` and `Menge` (`Substance`, `Vessel`, `Kind`, `Place`, `Amount`), ordered by the substance's shown name and then by vessel, one of them chosen at a time, and a search field that narrows the table, in the browser, to the rows whose substance, vessel, kind or place contains what is typed, regardless of case. It holds the amount, in the chosen vessel's unit, and the date, today by default, books as the withdrawal form `/inventory/vessels/<id>/withdraw/` books into that run, shows that form's preview (Booking previews), and refuses what it refuses, a missing vessel and a vessel it does not offer shown at the vessel. A run whose order is neither planned nor running answers the form with an error and books nothing, and a value that names no run answers 404.

#### Scenario: Vessels of the stage's substrates
- **WHEN** the current stage of a running order carries out an entry whose substrates are `Benzil` and `1,3-Diphenylaceton`, an open vessel of the batch `L260100` of `1,3-Diphenylaceton` holds `100` g in `Chemikalienschrank 1`, a vessel of `Benzil` is open and one of `Benzil` is empty, and a signed-in user requests `/inventory/vessels/withdraw/?run=<id>` for the stage's run
- **THEN** the table lists `L260100 #<id>` under `1,3-Diphenylaceton` with `Handelschemikalie`, `Chemikalienschrank 1` and `100 g`, and the open vessel of `Benzil`, and not the empty one

#### Scenario: Booking from the table
- **WHEN** that user posts the form with the vessel of `L260100`, the amount `10` and today's date, then with a vessel of `Toluol`, which is no substrate of the stage
- **THEN** the first books a withdrawal of `10` g from that vessel naming the run, and the second shows the form again with an error at the vessel and books nothing

#### Scenario: A stage without an entry
- **WHEN** a running order's free stage has a run and a signed-in user requests the form for it
- **THEN** the table lists the open vessels holding anything of every substance

#### Scenario: A closed order
- **WHEN** a signed-in user requests the form for a run of an ended order, and for a run that does not exist
- **THEN** the first answers with an error and offers no booking, and the second answers 404

### Requirement: Filling preset by its opener
The filling form `/inventory/items/<id>/fill/` (Inventory forms) SHALL take `?count=<n>`, `<n>` a whole number above zero, as the number of containers it starts with; another value is ignored. A posted count takes precedence.

#### Scenario: Count from the query
- **WHEN** a signed-in user requests the filling form of an item with `?count=6`, and with `?count=0`
- **THEN** the first holds the count 6, and the second no count

