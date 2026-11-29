## MODIFIED Requirements
### Requirement: Item movements
Every change of an item's quantity SHALL be a movement holding `kind`, `count`, `quantity_after`, `batch`, `date`, `booked_at`, `user`, `note`, and `delivery_note`, `recipient`, `own_use`, `vessel_movement` and `reverses` where they apply. `batch` is the batch whose share the movement changes, and none for the share of unknown batch (Stock by batch):

- `opening` (`Anfangsbestand`, `Opening count`): the first movement of every item, its `count` the quantity entered on creation, in the batch entered or of unknown batch;
- `delivery` (`Abgabe`, `Delivery`): `count` containers out of the share of its batch, more than zero and at most what that share holds after any assignment, booked either by a line of the current delivery note `delivery_note` and dated as the note, or as an open delivery (Open deliveries), naming no delivery note until a note collects it and dated the day it was made, or as a delivery for own use (Open deliveries), `own_use` on, naming no delivery note, ever, and dated the day it was made. A delivery's recipient is its delivery note's when it names one, `Eigener Bedarf` (`Own use`) for a delivery for own use, and otherwise the `recipient` entered when it was booked;
- `assignment` (`Zuordnung`, `Assignment`): `count` containers of unknown batch, more than zero, given the batch the movement names. It is booked before the delivery it serves: by a line of the current delivery note `delivery_note` and dated as the note, or with an open delivery or a delivery for own use, naming no delivery note, ever, and dated as that delivery. It leaves the quantity unchanged;
- `filling` (`Abfüllung`, `Filling`): `count` containers in, more than zero, taken from a vessel (Filling from bulk) into the share of the vessel's batch, `vessel_movement` the vessel's filling;
- `correction` (`Korrektur`, `Correction`): `count` the containers counted in the share the movement names, at least zero; the quantity changes by the difference, and a note is required;
- `reversal` (`Storno`, `Reversal`): undoes one delivery or filling, named by `reverses`, adding a delivery's count back to its batch's share or taking a filling's back from its batch's share, and returning a filling's amount to its vessel with a vessel reversal; a movement is reversed at most once, a reversal of a filling is refused when its batch's share holds fewer containers than it took in, and a note is required.

`date` is the day the movement took place, today by default and never after today; `booked_at` is the time it was booked. The quantity and the shares a movement changes are changed by atomic conditional updates in the transaction that stores the movement. Two bookings prepared from the same stock can therefore never take more than a share holds. `quantity_after` is the quantity after those updates. A refused movement changes nothing. Movements are never edited or deleted, in the views or the admin, except that a delivery note collecting an open delivery sets that delivery's `delivery_note`, once (Open deliveries), and that deleting an item in the admin deletes its opening movement with it.

#### Scenario: Delivery
- **WHEN** user `KL` books a delivery note `LS-2026-117` to `Produktion` with one line of 2 containers of the batch `KL0412` of an item holding 5 of that batch
- **THEN** the item has 3, and its newest movement is a delivery of 2 with `quantity_after` 3, by `KL`, naming that note and `KL0412`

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
- **WHEN** an open delivery to `AK Weber` is collected by a note, and a signed-in user then changes the note's recipient to `AK Weber-Schulz`
- **THEN** the delivery's recipient is `AK Weber-Schulz`

### Requirement: Delivery notes
The `inventory` package SHALL keep delivery notes (`Lieferscheine`), each with a change history: `number`, optional, at most 30 characters, unique among notes when given; `date`, never after today; `recipient`, optional, at most 100 characters; `note`; `historical`; `reversed` and `reversal_note`, the flag of a reversed historical note and the note it was reversed with; `created_by` and `created_at`; and one or more lines, each an item with an article number, a `batch` of the item's substance and a `count` above zero, no item and batch twice in one note. A line of an item without an article number, a line without a batch, and a line whose batch is of another substance are refused, current or historical. A note shows as its number, or as `#<id>` when it has none.

A current note, `historical` off, books for each line an assignment where the line's batch holds too few containers, then one `delivery` movement (Stock by batch), all dated as the note and in one transaction. When one line's count exceeds what its batch and the item's share of unknown batch hold together, the whole note is refused and nothing changes. A current note made from open deliveries books nothing: its lines record the deliveries it collects, all of one recipient, which is the note's (Open deliveries). A historical note, `historical` on, records deliveries made before they could be booked, such as those of old paper delivery notes: its lines change no quantity. A historical note is refused when one of its lines' items has an entered consumption value for the quarter of the note's date, and an entered value is refused for a quarter in which the item has lines of a historical note that is not reversed. A signed-in user may mark a historical note reversed, with a required note; a current note's deliveries are reversed one by one through their movements; a line of a current note shows as reversed when all its deliveries are, and as partly reversed when some are, and the note shows as reversed when all its deliveries are, and as partly reversed when some are. A note's date, kind and lines are fixed once it is created, its number, recipient and note may be edited, and no note is deleted, in the views or the admin.

#### Scenario: Note with several lines
- **WHEN** a signed-in user books a current note with 2 containers of the batch `KL0412` of one item holding 5 of it, and 3 of the batch `KL0420` of another item holding 3 of it
- **THEN** both items are reduced, to 3 and 0, and the note lists both lines with their batches

#### Scenario: One line too many refuses the note
- **WHEN** a signed-in user books a current note with 2 containers of a batch of an item holding 5 of it, and 4 of a batch of an item holding 3 of it and none of unknown batch
- **THEN** the form shows an error at the second line, no note exists, and both items keep their quantities

#### Scenario: Historical note
- **WHEN** a signed-in user enters a historical note dated 2025-03-12 with 4 containers of the batch `KL0412` of an item holding 5 that has no entered value for the first quarter of 2025
- **THEN** the item still has 5, and its consumption in the first quarter of 2025 is 4

#### Scenario: Historical note in a quarter with an entered value
- **WHEN** an item has the entered value 6 for the first quarter of 2025 and a signed-in user enters a historical note dated 2025-03-12 with a line of that item
- **THEN** the form shows an error at that line and nothing is saved

#### Scenario: First delivery needs the article number
- **WHEN** an item without an article number holds 5 containers and a signed-in user posts a current note with a line of 2 of it
- **THEN** the form shows an error at that line, no note exists and the item keeps 5

#### Scenario: Two batches of one item
- **WHEN** a signed-in user books a current note with 2 containers of `KL0412` and 1 of `KL0413` of one item, and then posts another note with two lines of 1 of `KL0412` of that item
- **THEN** the first note has both lines, and the second form shows an error at its second line and saves nothing

#### Scenario: One of two batch lines reversed
- **WHEN** a current note dated in the third quarter of 2026 delivers 2 containers of `KL0412` and 3 of `KL0413` of one item, and a signed-in user reverses the delivery of `KL0412`
- **THEN** the item's consumption in that quarter is 3, the note shows as partly reversed, and on its page only the line of `KL0412` shows `storniert`

#### Scenario: A batch of another substance
- **WHEN** a signed-in user posts a note with a line of an item of `cinnamic-acid` naming a batch of `acetophenone`, current or historical
- **THEN** the form shows an error at that line's batch and nothing is saved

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

### Requirement: Item page
`/lab/inventory/items/<id>/` SHALL show the article number and name as heading, or the name alone for an item without an article number, followed by the mark `neu` for a new item; the substance, linking to its page; the category, size and note; the `status` when it is not `active`; the `stocked_on`, `–` when there is none; the compartment and the box, `–` for each that is not set; the quantity with its level; its containers by batch (Stock by batch): each batch holding containers of the item, linking to its page, with their count, then `unbekannt` (`unknown`) with the containers of unknown batch when there are any; the means and coverage; the current year's consumption; a chart of the consumption of each quarter of the two complete years before the current one and of the current year, an inline `svg` with one bar per quarter titled with the quarter and its value and, when the item has a mean, a line at the mean per quarter, followed by a table of each quarter's entered value, deliveries and total, and its own use (`Eigener Bedarf`, `Own use`) (Consumption), in which a signed-in user sees beside each quarter's entered value a link to the consumption form for that quarter (Inventory forms), `Ändern` (`Change`) where the quarter has an entered value and `Nachtragen` (`Enter`) where it has none, except on the page of an item without an article number, beside a quarter that has not begun, and beside a quarter that holds lines of a historical note that is not reversed (Consumption), and each such link opens its form in a dialog over the page (web-app "Form dialogs"); the movements in booking order, newest first, with date, booking time, kind, count, quantity after, batch, linking to its page or `unbekannt` for the share of unknown batch, the user's initials, the delivery note with its number and recipient, `offen` (`open`) and the recipient for an open delivery, or `Eigener Bedarf` for a delivery for own use (Open deliveries), the note, and the mark `storniert` (`reversed`) on a reversed movement; its bulk (Filling from bulk): the open vessels of its substance, each with its batch and amount and linking to its page, and the number of containers they would fill; under `Prognose` (`Forecast`), the item's forecast, as `production-planning` states under Item forecast; and the change history, which includes that of the item's entered consumption: each entry, change and removal of a quarter's value, headed `Verbrauch Q<quarter> <year>` (`Consumption Q<quarter> <year>`), with the old and new count, `–` standing for none; the entries of item and entered consumption are shown together, newest first, and of entries made at the same moment those of the entered consumption first. A signed-in user sees the links `Abgabe buchen` (`Book delivery`), to the new delivery note with the item in its first line, `Ohne Lieferschein abgeben` (`Deliver without note`), to the open-delivery form with the item in its first row (Open deliveries), `Abfüllen` (`Fill`), `Bestand korrigieren` (`Correct count`), `Verbrauch nachtragen` (`Enter consumption`), `Bearbeiten` (`Edit`), and `Stornieren` (`Reverse`) beside each delivery and filling not yet reversed; for an item without an article number, `Artikelnr. eintragen` (`Enter article number`), to its edit form, takes the place of `Abgabe buchen`, `Ohne Lieferschein abgeben` is left out, and `Verbrauch nachtragen` is left out. An unknown id answers 404.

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

### Requirement: Stock by batch
The `inventory` package SHALL keep an item's containers by batch: one share for each batch of the item's substance that has held containers of the item, and one share of unknown batch (`unbekannt`, `unknown`), each a whole number of containers at least zero. The item's quantity is the sum of its shares. Each movement changes one share, the one its `batch` names, or the share of unknown batch when it names none (Item movements). An assignment is the exception: it moves containers from the share of unknown batch into the batch it names.

- An opening count goes into the batch the new-item form names, or into the share of unknown batch when the form names none.
- A filling goes into its vessel's batch.
- A delivery takes from its batch, a line's, an open delivery's or a delivery for own use's. When a line of a current delivery note, an open delivery or a delivery for own use asks for more containers than that batch's share holds, the shortfall is first assigned from the share of unknown batch, by an `assignment` movement before the delivery. The line or delivery is refused when the two shares together hold fewer.
- A correction sets the share it names.
- Reversing a delivery returns its containers to its batch's share. Reversing a filling takes its containers from its batch's share, and is refused when that share holds fewer.

Shares change by atomic conditional updates, in the transaction of their movement and together with the quantity. Two bookings prepared from the same shares therefore never take more than a share holds.

#### Scenario: Fillings into their batches
- **WHEN** a signed-in user creates an item with an opening count of 0, fills 3 containers from a vessel of the batch `KL0412`, and fills 2 from a vessel of the batch `KL0413`
- **THEN** the item has 5 containers: 3 of `KL0412`, 2 of `KL0413` and none of unknown batch

#### Scenario: Opening count of unknown batch
- **WHEN** a signed-in user creates an item with an opening count of 4 and names no batch
- **THEN** it has 4 containers of unknown batch

#### Scenario: Delivery from containers of unknown batch
- **WHEN** an item holds 1 container of the batch `KL0412` and 5 of unknown batch, and a signed-in user books a current note with a line of 3 of `KL0412`
- **THEN** the item has 3 containers, all of unknown batch, and its newest movements, newest first, are a delivery of 3 of `KL0412` with `quantity_after` 3 and an assignment of 2 to `KL0412` with `quantity_after` 6, both naming the note

#### Scenario: Too few even with unknown batch
- **WHEN** an item holds 1 container of the batch `KL0412` and 1 of unknown batch, and a signed-in user books a current note with a line of 3 of `KL0412`
- **THEN** the form shows an error at that line's count, no note exists, and both shares are unchanged

#### Scenario: A reversed delivery returns to its batch
- **WHEN** the delivery of 3 of `KL0412` from that scenario is reversed
- **THEN** the item holds 3 containers of `KL0412` and 3 of unknown batch

#### Scenario: A filling's batch emptied
- **WHEN** an item holds 3 containers of unknown batch, 2 are filled from a vessel of `KL0412`, a current note delivers 2 of `KL0412`, and a signed-in user reverses the filling
- **THEN** the reversal is refused, and the item keeps 3 containers of unknown batch

#### Scenario: Concurrent deliveries of one batch
- **WHEN** an item holds 5 containers of `KL0412` and none of unknown batch, and two deliveries of 4 of `KL0412` are validated against it and then stored one after the other
- **THEN** the first is stored, the second is refused, and the item holds 1 container of `KL0412`

#### Scenario: Correction of one share
- **WHEN** an item holds 3 containers of `KL0412` and 2 of unknown batch, and a signed-in user corrects the share of unknown batch to 0 with a note
- **THEN** the item has 3 containers, all of `KL0412`, and the correction names no batch, with `count` 0 and `quantity_after` 3

#### Scenario: An open delivery from containers of unknown batch
- **WHEN** an item holds 1 container of the batch `KL0412` and 5 of unknown batch, and a signed-in user books an open delivery of 3 of `KL0412`
- **THEN** the item has 3 containers, all of unknown batch, and its newest movements, newest first, are a delivery of 3 of `KL0412` and an assignment of 2 to `KL0412`, neither naming a delivery note

#### Scenario: Own use from unknown batch
- **WHEN** an item holds 1 container of `KL0412` and 2 of unknown batch, and a signed-in user books a delivery for own use of 3 of `KL0412`
- **THEN** the ledger holds an assignment of 2 to `KL0412` naming no delivery note, then the delivery of 3 for own use, and the item has 0

### Requirement: Open deliveries
The `inventory` package SHALL book open deliveries (`Abgaben ohne Lieferschein`, `deliveries without note`): deliveries made before the delivery note that records them, each a `delivery` movement (Item movements) of an item with an article number, from the share of a batch of the item's substance (Stock by batch), with a count above zero, a date never after today, a recipient, an optional note, and no delivery note. A delivery's recipient is either a text of at most 100 characters, without leading or trailing spaces and not empty, or own use (`Eigener Bedarf`, `Own use`); deliveries are of one recipient when their recipient texts are equal. A delivery that names no delivery note, is not for own use and is not reversed is open. A delivery for own use is complete when it is booked: it is never open, and no note names it. Open deliveries and deliveries for own use are reversed as any delivery is; a reversed delivery is no longer open.

For a signed-in user, the application SHALL offer:

- `/lab/inventory/deliveries/open/new/`: open deliveries with ten rows, each offering the items and batches the new delivery note form's rows offer, shown as they show them, with `?item=` and the page's script narrowing the batches as on that form (Inventory forms), and a date, today by default, a recipient and a note, all three for every row. The recipient is a text field that suggests, in a `datalist`, every recipient of a delivery note or an open delivery, each once, in order regardless of case, beside a check box `Eigener Bedarf` (`Own use`); a form with a recipient text and the check box, or with neither, is refused at the recipient. A row with only some of item, batch and count is refused at the field missing, rows left empty are ignored, and a form without a row is refused. It books, for each row in order, an assignment where the row's batch holds too few containers, then the row's delivery, to the recipient or for own use, all dated as the form and in one transaction; a row asking for more containers than its batch and the item's share of unknown batch hold, after the rows before it, an item and batch twice, and a batch of another substance than the item's are refused at that row, and nothing changes. The form is a page, and a saved form leads, with a message naming the number of deliveries, to the open-delivery list;
- `/lab/inventory/deliveries/collect/?recipient=<recipient>`: a current delivery note to that recipient made from its open deliveries, with its number, date, today by default, and note, as on the new delivery note form, the recipient shown and not editable, and every open delivery of that recipient, each with a check box, checked by default, shown with its date, the item as a delivery note's row shows it, its batch and its count. Saving makes the note with that recipient, one line for each item and batch among the deliveries checked, its count their sum, sets each checked delivery's `delivery_note` to the note, and books no movement, all in one transaction. A form with no delivery checked, a date after today or before the newest checked delivery's date, a number another note has, and a checked delivery that is not an open delivery of that recipient when the form is saved are refused with an error on the form, and nothing changes; this holds too when no open delivery of that recipient is left by then. Requested with GET for a recipient without an open delivery, or without a recipient, it leads to the open-delivery list. A recipient's text reaches the form encoded in its query, so that every character, such as `&`, `+` or `#`, arrives as entered. A saved form leads, with a message naming the note, to the note's page.

`/lab/inventory/deliveries/open/` SHALL list the open deliveries by recipient, the recipients in order regardless of case, each with the number of its deliveries and, for a signed-in user, a link `Lieferschein erstellen` (`Make delivery note`) to the collection form for that recipient; and under each recipient its deliveries, oldest date first, then oldest booking first, each with its date, the item's article number linking to its page, its name and size, the batch linking to its page, the count, the user's initials and the note. A signed-in user sees beside each delivery `Stornieren` (`Reverse`), which opens the delivery's reversal form in a dialog over the page (web-app "Form dialogs"), and a link `Abgabe ohne Lieferschein` (`Delivery without note`) to the open-delivery form.

#### Scenario: An open delivery lowers the stock
- **WHEN** on 2026-11-25 a signed-in user books an open delivery of 2 containers of the batch `KL0412` of an item holding 5 of it, to `AK Weber`
- **THEN** the item has 3, its newest movement is a delivery of 2 dated 2026-11-25 to `AK Weber` naming no delivery note, the open-delivery list lists it under `AK Weber`, and no delivery note exists

#### Scenario: A recipient is required
- **WHEN** a signed-in user posts the open-delivery form with a row of 2 containers, once with no recipient and without `Eigener Bedarf`, and once with the recipient `AK Weber` and `Eigener Bedarf` checked
- **THEN** each time the form shows an error at the recipient and the item keeps its quantity

#### Scenario: Earlier recipients suggested
- **WHEN** a delivery note is to `Produktion` and an open delivery to `AK Weber`, and a signed-in user requests the open-delivery form
- **THEN** its recipient suggestions are `AK Weber` and `Produktion`, in that order

#### Scenario: Own use
- **WHEN** on 2026-11-25 a signed-in user books, with `Eigener Bedarf` checked, a delivery of 2 containers of `KL0412` of an item holding 5 of it
- **THEN** the item has 3, the delivery is for own use and names no delivery note, the open-delivery list does not list it, the delivery list does not count it as open, and the item's consumption in the fourth quarter of 2026 is 0 and its own use 2

#### Scenario: One row too many refuses the form
- **WHEN** a signed-in user posts the open-delivery form with 2 containers of a batch of an item holding 5 of it, and 4 of a batch of an item holding 3 of it and none of unknown batch
- **THEN** the form shows an error at the second row and both items keep their quantities

#### Scenario: Grouped by recipient
- **WHEN** the open deliveries are one to `Produktion` and two to `AK Weber`, and a signed-in user requests the open-delivery list
- **THEN** it lists `AK Weber` with 2 deliveries before `Produktion` with 1, each linking `Lieferschein erstellen` to `/lab/inventory/deliveries/collect/?recipient=<recipient>`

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

#### Scenario: A recipient with special characters
- **WHEN** the only open delivery is to `AK Weber & Co + #2`, and a signed-in user follows its group's `Lieferschein erstellen` and posts the form with its defaults
- **THEN** the note's recipient is `AK Weber & Co + #2` and the open-delivery list is empty

#### Scenario: Nothing to collect
- **WHEN** a signed-in user requests the collection form for a recipient that has no open delivery
- **THEN** the response leads to `/lab/inventory/deliveries/open/`

#### Scenario: A reversed open delivery is not collected
- **WHEN** a signed-in user reverses an open delivery with a note
- **THEN** the item has its containers back, and neither the open-delivery list nor the collection form for its recipient offers the delivery

#### Scenario: One delivery of a line reversed
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated in the fourth quarter of 2026, and a signed-in user reverses the delivery of 1
- **THEN** the note's line of `KL0412` shows `teilweise storniert`, the note shows as partly reversed, and the item's consumption in that quarter is 2
