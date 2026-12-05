## MODIFIED Requirements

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
- **WHEN** an open delivery to the recipient `weber` is collected by a note, and a signed-in user then changes the note's recipient to `weber-schulz`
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
- **WHEN** a signed-in user posts the open-delivery form, and then the historical delivery note form, with a row of an item of `cinnamic-acid` naming a batch of `acetophenone`
- **THEN** each form shows an error at that row's batch and nothing is saved

### Requirement: Delivery list
`/lab/inventory/deliveries/` SHALL list the delivery notes, under the heading `Endprodukte` (End product layers), newest date first, then newest booking first, each with its number linking to its page, date, recipient and number of lines, the mark `nachgetragen` (`entered later`) on a historical note and `storniert` (`reversed`) on a reversed one; a current note shows `storniert` when all its deliveries are reversed and `teilweise storniert` (`partly reversed`) when some are. GET parameters filter it and keep their values: `q`, text found regardless of case in the number or the recipient's label or German label, and `item`, an item's id. The list shows its notes in the views `Tabelle` and `Details`, remembered in the cookie `delivery-list-view`, with one note selected by `selected=<id>`, as the item list does with its items: the details view shows the selected note as its page shows it, with its marks, lines and a link to its page. `/lab/inventory/deliveries/<id>/` shows one note with its lines, each with the article number, name, size, batch, linking to its page, the item's place and count, the mark `storniert` on a line of a current note whose deliveries are all reversed and `teilweise storniert` on one with some reversed, their movements, every delivery of a line among them, each with its own date, user and the mark `storniert` when it is reversed, and the change history, and an unknown id answers 404. The list links to the open-delivery list (Open deliveries) with the number of open deliveries. A signed-in user sees a link `Neuer Lieferschein` (`New delivery note`) to the new delivery note form, which makes a note from open deliveries (Open deliveries).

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

#### Scenario: Open deliveries counted
- **WHEN** the database holds two open deliveries, one reversed delivery that no note collected and one delivery a note collected, and a test client requests the delivery list
- **THEN** it links to `/lab/inventory/deliveries/open/` with the number 2

#### Scenario: A line of two deliveries
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated 2026-11-23 by `KL` and 2026-11-25 by `AS`, the delivery of 1 is reversed, and a test client requests the note's page and the delivery list
- **THEN** the page shows one line of 3 marked `teilweise storniert`, both deliveries with their dates and initials, only the one of 1 marked `storniert`, and the list shows the note as `teilweise storniert`

### Requirement: Item page
`/lab/inventory/items/<id>/` SHALL show the article number and name as heading, or the name alone for an item without an article number, followed by the mark `neu` for a new item; the substance, linking to its page; the category, size and note; the `status` when it is not `active`; the `stocked_on`, `–` when there is none; the place, `–` when it is not set; the quantity with its level; its containers by batch (Stock by batch): each batch holding containers of the item, linking to its page, with their count, then `unbekannt` (`unknown`) with the containers of unknown batch when there are any; the means and coverage; the current year's consumption; a chart of the consumption of each quarter of the two complete years before the current one and of the current year, an inline `svg` with one bar per quarter titled with the quarter and its value and, when the item has a mean, a line at the mean per quarter, followed by a table of each quarter's entered value, deliveries and total, and its own use (`Eigener Bedarf`, `Own use`) (Consumption), in which a signed-in user sees beside each quarter's entered value a link to the consumption form for that quarter (Inventory forms), `Ändern` (`Change`) where the quarter has an entered value and `Nachtragen` (`Enter`) where it has none, except on the page of an item without an article number, beside a quarter that has not begun, and beside a quarter that holds lines of a historical note that is not reversed (Consumption), and each such link opens its form in a dialog over the page (web-app "Form dialogs"); the movements in booking order, newest first, with date, booking time, kind, count, quantity after, batch, linking to its page or `unbekannt` for the share of unknown batch, the user's initials, the delivery note with its number and recipient, `offen` (`open`) and the recipient for an open delivery, or `Eigener Bedarf` for a delivery for own use (Open deliveries), the note, and the mark `storniert` (`reversed`) on a reversed movement; its bulk (Filling from bulk): the open vessels of its substance, each with its batch, kind (marked `Kolben` for a flask, sorted by kind), and amount and linking to its page, and the number of containers they would fill; under `Prognose` (`Forecast`), the item's forecast, as `production-planning` states under Item forecast, which leaves the figures of the article to its page (Article page); and the change history, which includes that of the item's entered consumption: each entry, change and removal of a quarter's value, headed `Verbrauch Q<quarter> <year>` (`Consumption Q<quarter> <year>`), with the old and new count, `–` standing for none; the entries of item and entered consumption are shown together, newest first, and of entries made at the same moment those of the entered consumption first. A signed-in user sees the links `Abgabe buchen` (`Book delivery`), to the open-delivery form with the item in its first row (Open deliveries), `Abfüllen` (`Fill`) when the item's substance has at least one open vessel (omitted when none exists), `Bestand korrigieren` (`Correct count`), `Verbrauch nachtragen` (`Enter consumption`), `Bearbeiten` (`Edit`), and `Stornieren` (`Reverse`) beside each delivery and filling not yet reversed; for an item without an article number, `Abgabe buchen` and `Verbrauch nachtragen` are left out; its article number is entered on its article's page (Article page). An unknown id answers 404.

#### Scenario: Chart and ledger
- **WHEN** on 2026-11-04 a test client requests the page of an item with entered values for three quarters of 2025 and two deliveries in 2026
- **THEN** the `svg` has twelve bars, the table lists the same values, and the movements list the deliveries before the opening count

#### Scenario: Page of a position without an article number
- **WHEN** a signed-in user requests the page of an item of 10 mg of the substance `new-compound-9`, named `Neuverbindung 9`, without an article number
- **THEN** its heading is `Neuverbindung 9`, its substance links to `/lab/registry/substances/new-compound-9/`, and it has none of `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`

#### Scenario: Fill link hidden without open bulk
- **WHEN** a signed-in user requests the page and details fragment of an item whose substance has only a used-up (zero-amount) vessel while another substance has an open vessel, and then again after an open vessel of the item's substance is opened
- **THEN** the first page and details fragment omit `Abfüllen` and the second page and details fragment show `Abfüllen` linking to `/lab/inventory/items/<id>/fill/`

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
- **THEN** the ledger's row of the first shows `offen` and `AK Weber` where a delivery's note shows, that of the second `Eigener Bedarf`, and each has `Stornieren`, and the page links `Abgabe buchen` to `/lab/inventory/deliveries/open/new/?item=<id>`

#### Scenario: Back to the article
- **WHEN** a test client requests the page of the 500 mg item of `CH-0012` `(E)-Zimtsäure`
- **THEN** its back link reads `CH-0012 · (E)-Zimtsäure` and leads to `/lab/inventory/articles/cinnamic-acid/`

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/lab/inventory/end-products/new-article/`: a new article for a substance that does not yet have one, chosen among substances without an article (web-app "Searchable choices"), each offered as its shown name and key joined by ` · `, ordered by shown name regardless of case, posting the substance's key, beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/lab/registry/substances/new/?next=<form_url>` (omitted when the form itself is opened in `#lab-subdialog`); an optional `article_number` validated against `article_number_format` when given (blank normalized to none) and refused if another article has it; and an optional `category`, a choice among the article categories (web-app "Searchable choices"), or none. A substance that already has an article or does not exist is refused at the substance. `?next=<path>`, when naming a local path on the same host, sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored;
- `/lab/inventory/articles/<key>/edit/`, `<key>` the key of the article's substance: the article's `category`, a choice among the article categories (web-app "Searchable choices"), or none, starting with the article's and saved on the article for every size of it; a key that names no article answers 404;
- `/lab/inventory/end-products/new/`: a new item with its `article`, chosen among existing articles (web-app "Searchable choices"), ordered by article number (unnumbered last) then shown name regardless of case, each offered as its heading (`<article_number> · <shown_name>` or `<shown_name>`) and posting its substance's key, with `?article=<key>` pre-selecting that article when it exists and an inline `Neuer Artikel` (`New article`) sub-dialog link to `/lab/inventory/end-products/new-article/?next=<form_url>` (omitted when opened in `#lab-subdialog`); its `size` and `unit`; its opening count and the `batch` it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, narrowed to the chosen article's substance by the page's script, none standing for unknown batch; the `stocked_on`, optional, left empty for the opening count to set; the `place`, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's key, or none; and its `note`;
- `/lab/inventory/items/<id>/edit/`: the item's `status`, `stocked_on`, `place`, chosen as on the new-item form, and `note`;
- `/lab/inventory/articles/<key>/number/`, `<key>` the key of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a key that names no article, the form answers 404;
- `/lab/inventory/deliveries/historical/`: a historical delivery note (`Historischer Lieferschein`, `Historical delivery note`), offered on the maintenance page (web-app "Maintenance page"), whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's key, or none, as on the note's edit form; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/lab/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/lab/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, `Kolben` (`Flask`) when it is a flask, its location where it has one, and its amount, joined by ` · `; and `/lab/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/lab/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/lab/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/lab/inventory/deliveries/<id>/edit/`: a note's number (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's key, or none, starting with the note's, and note; an unknown key is refused at the recipient and saves nothing;
- `/lab/inventory/batches/new/`: a new batch (titled `Wareneingang` / `Goods receipt` when opened or posted with `source=bought`, else `Neue Charge` / `New batch`) with its substance by key (restricted to substances with an article when `?scope=bulk` is given), beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/lab/registry/substances/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step); its source, `hergestellt` when none is chosen; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a task step names one (task-tracker "Task page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's key, or none, beside an inline `Neuer Lieferant` (`New supplier`) sub-dialog link to `/lab/registry/suppliers/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step), an unknown key refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and, unless `?no_vessel=1` is given without a step, an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. Made-only fields (`number`, `journal_entry`) are hidden when `source=bought` and bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) are hidden when `source=made`, both on initial render (except any field currently carrying a validation error, which remains visible so it can be corrected) and live when switching `source` (with hidden controls disabled in the browser so switching modes does not submit stale values, and never unlocking a server-disabled step journal field). `?substance=<key>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?step=<id>` records a batch made by that task step: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the task's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose task is neither planned nor running, a number another made batch has regardless of case, a number on a bought batch, an amount without its unit, and a journal entry whose code is no notebook's are refused. Saving in a dialog triggers `lab-saved` carrying `batch`, `key` (string batch ID), `label`, `substance`, and `substance_label`;
- `/lab/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/lab/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/lab/inventory/vessels/new/`: a new stored vessel created in one of two modes, `mode` choosing between `Aus Gefäß / Kolben umfüllen` (`Transfer from vessel / flask`, value `transfer`) and `Neuer Bestand zu bestehender Charge` (`New stock for existing batch`, value `opening`). `?scope=bulk` restricts candidate source vessels and batches to substances with an article; `?mode=transfer` or `?mode=opening` sets the initial mode, otherwise `transfer` is the default when at least one candidate open source vessel exists in scope and `opening` otherwise; `Abbrechen` defaults to `/lab/inventory/end-products/bulk/` for `scope=bulk` and `/lab/inventory/vessels/` otherwise, and `?next=<path>`, when naming a local path on the same host, sets both `Abbrechen` and the page-save redirect (which otherwise goes to the new vessel's page). Mode-specific fields are hidden (and disabled in the browser) when the other mode is active, and inactive-mode inputs are ignored on POST: in `transfer` mode, `source` (searchable choice of open vessels in scope, each showing its substance's name and vessel label and carrying its unit for display beside `amount`), `amount` (shown beside the selected source vessel's unit), `location` (optional storage place), `date` (today by default, not in future), and `note` book a mass-conserving transfer into a new stored vessel (`bookings.transfer`, refusing a depleted source at `source`); in `opening` mode, `batch` (searchable choice of batches in scope, each showing its batch and substance name, beside an inline `Neue Charge` / `New batch` sub-dialog link to `/lab/inventory/batches/new/?no_vessel=1&next=<form_url>`, plus `scope=bulk` when in bulk scope, omitted in `#lab-subdialog`), `amount`, `unit`, `location` (optional storage place), and `note` open a new stored vessel (`bookings.open_vessel`). Saving in a dialog triggers `lab-saved` with `select` naming the new vessel (`kind: "vessel"`, `value: <id>`), which selects the new vessel on the vessel and bulk lists whenever the active filters admit it;
- `/lab/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of a task that is planned or running, chosen among those tasks' steps or given as `?step=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/lab/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/lab/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/lab/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/lab/inventory/vessels/<id>/correct/`.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and a task's steps, the delivery note forms on the delivery list, its details, the delivery note's page, the open-delivery list (Open deliveries) and the maintenance page (web-app "Maintenance page"), the open-delivery form on the item list, its details, the item page and the open-delivery list, the new-article and article-edit forms on the article list, its details and the article page, and the new-item form on the item list, article details and article page.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery row (Delivery rows). A delivery row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the article's substance chosen in it, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and its key, joined by ` · `, in order of the shown name regardless of case, each option naming its substance's key for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` key no substance has fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's key, and a key no substance has is an error at the field. A batch recorded from a step starts with the step's first product chosen and may be changed to another product of the step. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), to the article's page for the new-article and article-edit forms (or to its valid `next` path when given on the new-article form), and to the page of the item, batch or vessel for every other (or to its valid `next` path when given on `/lab/inventory/vessels/new/`); a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling (when an open vessel exists), its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

#### Scenario: New article
- **WHEN** user `KL` requests `/lab/inventory/end-products/new-article/` while `cinnamic-acid` already has an article and `new-compound-9` does not, and posts `new-compound-9` with an empty article number and category `acids`, then posts `cinnamic-acid`
- **THEN** the form offers `new-compound-9` and not `cinnamic-acid`, offers a `Neue Substanz` sub-dialog link to `/lab/registry/substances/new/`, the first post creates the article without an article number in `acids` and redirects to `/lab/inventory/articles/new-compound-9/`, and the second post refuses `cinnamic-acid` with an error at `substance`

#### Scenario: Substance key new does not collide
- **WHEN** a substance with the key `new` has an article and a test client requests `/lab/inventory/articles/new/` and `/lab/inventory/end-products/new-article/`
- **THEN** the first shows the article page of `new` and the second opens the new-article form

#### Scenario: New item
- **WHEN** user `KL` posts an item of the existing article `cinnamic-acid` (`CH-0012`) of 10 µmol with an opening count of 12
- **THEN** the item exists with 12 containers, its only movement is the opening count by `KL`, and the response redirects to its page

#### Scenario: New item pre-selects article and offers sub-dialog
- **WHEN** a signed-in user requests `/lab/inventory/end-products/new/?article=cinnamic-acid`
- **THEN** the `article` choice has `cinnamic-acid` selected, offers a `Neuer Artikel` sub-dialog link, and has no `substance`, `article_number`, or `category` field

#### Scenario: Unknown article
- **WHEN** a signed-in user posts the new-item form naming an unknown article key or a substance without an article
- **THEN** the form shows an error at `article` and nothing is saved

#### Scenario: Entered consumption replaced
- **WHEN** a signed-in user enters 4 for the second quarter of 2026 and then 5 for the same quarter
- **THEN** the item has one entered value for that quarter, 5

#### Scenario: Fixed identity
- **WHEN** a signed-in user posts the edit form of an item with an article number with a different article number, size and unit
- **THEN** those fields are unchanged

#### Scenario: A batch from a step
- **WHEN** on 2026-11-04 a signed-in user requests `/lab/inventory/batches/new/?step=<id>` for the last step of a running task of `cinnamic-acid`, a step that names the journal entry `AE-1/9`
- **THEN** the form holds the substance `cinnamic-acid`, the source `hergestellt`, the date 2026-11-04 and the journal entry `AE-1/9`, not editable, and posting it without an amount shows an error at the amount

#### Scenario: Vessels offered for a filling
- **WHEN** an item of `CH-0012` has an open flask of the batch `KL0412` holding `2` g and a used-up vessel of another batch, and a signed-in user requests the item's filling form
- **THEN** it offers the flask alone, as `KL0412 #<id> · Endprodukt · Kolben · 2 g`

#### Scenario: Substances offered
- **WHEN** the demo data set is written and a signed-in user requests the new-batch form
- **THEN** its substance choice offers `cinnamic-acid` as `(E)-Zimtsäure · CH-0012 · cinnamic-acid`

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
- **WHEN** a signed-in user requests `/lab/inventory/deliveries/historical/?item=<a>&item=<b>&item=<a>&item=<c>`, `<c>` the id of an item without an article number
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
- **WHEN** a signed-in user posts an item of the article `cinnamic-acid` with an opening count of 4 and the batch `KL0412` of `cinnamic-acid`, and then another of another size naming a batch of `acetophenone`
- **THEN** the first item holds 4 containers of `KL0412`, and the second form shows an error at the batch and saves nothing

#### Scenario: Batches narrowed to the item
- **WHEN** a signed-in user's browser runs the page's script on the historical delivery note form, and the user chooses in a row an item of `cinnamic-acid` after choosing a batch of `acetophenone`
- **THEN** the row's batch choice offers the batches of `cinnamic-acid` alone, and no batch is chosen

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
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/` and `/lab/inventory/batches/new/?substance=benzaldehyde&source=bought`
- **THEN** the first is titled `Neue Charge`, hides bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`), and offers `Neue Substanz` and `Neuer Lieferant` sub-dialog links; the second is titled `Wareneingang`, fills in `benzaldehyde` and `gekauft`, and hides made-only fields (`number`, `journal_entry`)

#### Scenario: New vessel two-mode shortcut
- **WHEN** an open flask of `cinnamic-acid` (which has an article) holding `4` g and an open vessel of `acetophenone` (which has no article) exist, and user `KL` requests `/lab/inventory/vessels/new/?scope=bulk`, posts a transfer of `1,5` g from the flask into a new stored vessel at `Kühlschrank 1`, attempts to transfer from a depleted vessel, requests `/lab/inventory/vessels/new/?scope=bulk&mode=opening`, and posts `/lab/inventory/vessels/new/` in `opening` mode for a batch with `500` mg (and also requests `/lab/inventory/vessels/new/?scope=bulk` when no open end-product vessel exists)
- **THEN** the bulk form defaults to `transfer` (or `opening` when no open end-product vessel exists, and respects `?mode=opening`), offers only the `cinnamic-acid` flask as source and end-product batches with an inline `Neue Charge` sub-dialog link carrying `scope=bulk` and `no_vessel=1`, shows the chosen source vessel's unit beside `amount`, the transfer lowers the flask to `2,5` g and creates a new stored vessel of `1,5` g at `Kühlschrank 1`, transferring from a depleted vessel is refused at `source` with no vessel or movement created, and the opening post creates a new stored vessel of `500` mg and triggers `lab-saved` with `select.kind == "vessel"`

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
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/?substance=cinnamic-acid&next=%2Flab%2Finventory%2Fdeliveries%2Fopen%2Fnew%2F%3Fitem%3D1%26item%3D2` as a page, posts invalid input and then a valid batch, and also requests and posts `/lab/inventory/batches/new/` with `next=https://example.com/` and with `next=//example.com/`
- **THEN** the first form links `Abbrechen` to `/lab/inventory/deliveries/open/new/?item=1&item=2` before and after the validation error and redirects there after saving; the external and protocol-relative `next` values are ignored for both `Abbrechen` (batch list) and the post-save redirect (batch page)

#### Scenario: Suggested numbers locked until edited
- **WHEN** an article `CH-0030`, a delivery note `LS-014` alongside an unnumbered delivery note, and a made batch `KL0412` exist, and user `KL` requests the article number form for an unnumbered article, the historical delivery note form, the new delivery note form for a recipient with open deliveries, and the new-batch form (and also the new-batch form with `?source=bought`)
- **THEN** the first four forms pre-fill `CH-0031`, `LS-015`, `LS-015`, and `KL0413` as read-only inputs beside an `Ändern` button; clicking `Ändern` unlocks, focuses and selects the field; posting either the untouched suggestion or a valid edited number saves that value; the bought-batch form leaves the number empty and editable; and re-rendering any of them with a validation error leaves the number field editable without `Ändern`

#### Scenario: Configured numbering format drives suggestion
- **WHEN** the `delivery_note_number_format` setting is set to `DN-{n:04d}` and no delivery note matches it, and `batch_number_format` is set to `B-{n:03d}` for a user without initials
- **THEN** the new delivery note form for a recipient with open deliveries and the historical delivery note form suggest `DN-0001`, and the new-batch form suggests `B-001`

#### Scenario: Strict validation of article and delivery-note numbers
- **WHEN** a signed-in user posts the article number form with `BAD-1` and then `CH-1`, and posts the historical delivery note form, the new delivery note form for a recipient with open deliveries, and the delivery note edit form with an empty number, with `ls-001`, and with `LS-1`, `LS-2`, and `LS-3` respectively
- **THEN** `BAD-1`, the empty note numbers, and `ls-001` are refused at the number field; `CH-1`, `LS-1`, `LS-2`, and `LS-3` are accepted

#### Scenario: Two-step confirmation for unusual batch numbers
- **WHEN** user `KL` (with `batch_number_format` `{initials}{n:04d}`) posts the new-batch form for a made batch with the number `CUSTOM-1`, then posts again confirming `CUSTOM-1`, and then edits the batch to `CUSTOM-2` without confirmation and then with confirmation
- **THEN** the first post of `CUSTOM-1` does not save and shows a warning naming the expected format `KL0001`; the second post saves the batch `CUSTOM-1`; the first edit to `CUSTOM-2` warns without saving, and the confirmed edit saves `CUSTOM-2`

### Requirement: Open deliveries
The `inventory` package SHALL book open deliveries (`Abgaben ohne Lieferschein`, `deliveries without note`): deliveries made before the delivery note that records them, each a `delivery` movement (Item movements) of an item with an article number, from the share of a batch of the item's substance (Stock by batch), with a count above zero, a date never after today, a recipient, an optional note, and no delivery note. A delivery's recipient is either one of the recipients (Recipients and suppliers) or own use (`Eigener Bedarf`, `Own use`); deliveries are of one recipient when they name the same recipient. A delivery that names no delivery note, is not for own use and is not reversed is open. A delivery for own use is complete when it is booked: it is never open, and no note names it. Open deliveries and deliveries for own use are reversed as any delivery is; a reversed delivery is no longer open.

For a signed-in user, the application SHALL offer:

- `/lab/inventory/deliveries/open/new/`: open deliveries with rows (Delivery rows), each offering the items and batches the historical delivery note form's rows offer, shown as they show them, with `?item=` and the page's script narrowing the batches as on that form (Inventory forms), and a date, today by default, a recipient and a note, all three for every row. The recipient is a choice among the recipients (web-app "Searchable choices"), by their shown labels, or none, beside a check box `Eigener Bedarf` (`Own use`) and an inline `Neuer Empfänger` (`New recipient`) sub-dialog link to `/lab/registry/recipients/new/?next=<form_url>`, left out when the form is itself opened in `#lab-subdialog`; a recipient saved there is added to the choice and chosen; a form with a recipient and the check box, or with neither, is refused at the recipient, and so is a recipient that names none. A row with only some of item, batch and count is refused at the field missing, rows left empty are ignored, and a form without a row is refused. It books, for each row in order, an assignment where the row's batch holds too few containers, then the row's delivery, to the recipient or for own use, all dated as the form and in one transaction; a row asking for more containers than its batch and the item's share of unknown batch hold, after the rows before it, an item and batch twice, and a batch of another substance than the item's are refused at that row, and nothing changes. The form is titled `Abgabe buchen` (`Book delivery`). It is a page, and a saved form leads, with a message naming the number of deliveries, to the open-delivery list;
- `/lab/inventory/deliveries/new/` (`Neuer Lieferschein`, `New delivery note`): a current delivery note made from open deliveries. With `?recipient=<key>`, `<key>` the key of a recipient with open deliveries, it is the collection form of that recipient: a current delivery note to that recipient made from its open deliveries, with its number pre-filled as a read-only suggestion from `delivery_note_number_format` beside an `Ändern` (`Change`) button (required and matching `delivery_note_number_format`), date, today by default, and note, as on the historical delivery note form, the recipient shown and not editable, and every open delivery of that recipient, each with a check box, checked by default, shown with its date, the item as a delivery note's row shows it, its batch and its count. Saving makes the note with that recipient, one line for each item and batch among the deliveries checked, its count their sum, sets each checked delivery's `delivery_note` to the note, and books no movement, all in one transaction. A form with no delivery checked, a date after today or before the newest checked delivery's date, a number another note has, and a checked delivery that is not an open delivery of that recipient when the form is saved are refused with an error on the form, and nothing changes; this holds too when no open delivery of that recipient is left by then. A saved form leads, with a message naming the note, to the note's page. Requested with GET without `recipient`, or with one that names no recipient with an open delivery, the form starts from the open deliveries as they are: where no recipient has one, it says `Es gibt keine offenen Abgaben.` (`There are no open deliveries.`), offers no field, and links `Abgabe buchen` (`Book delivery`) to the open-delivery form; where one recipient has, it is that recipient's collection form, posting with that recipient's key as `recipient`; where several have, it lists them, in the order of the open-delivery list, each with the number of its open deliveries and linking to its collection form, and offers no field. In a dialog, these links show what they lead to in the same dialog (web-app "Form dialogs").

`/lab/inventory/deliveries/open/` SHALL list the open deliveries by recipient, the recipients by their shown labels, each with the number of its deliveries and, for a signed-in user, a link `Lieferschein erstellen` (`Make delivery note`) to the collection form for that recipient; and under each recipient its deliveries, oldest date first, then oldest booking first, each with its date, the item's article number linking to its page, its name and size, the batch linking to its page, the count, the user's initials and the note. A signed-in user sees beside each delivery `Stornieren` (`Reverse`), which opens the delivery's reversal form in a dialog over the page (web-app "Form dialogs"), and a link `Abgabe buchen` (`Book delivery`) to the open-delivery form.

#### Scenario: An open delivery lowers the stock
- **WHEN** on 2026-11-25 a signed-in user books an open delivery of 2 containers of the batch `KL0412` of an item holding 5 of it, to `AK Weber`
- **THEN** the item has 3, its newest movement is a delivery of 2 dated 2026-11-25 to `AK Weber` naming no delivery note, the open-delivery list lists it under `AK Weber`, and no delivery note exists

#### Scenario: A recipient is required
- **WHEN** the recipient `weber` exists and a signed-in user posts the open-delivery form with a row of 2 containers, once with no recipient and without `Eigener Bedarf`, and once with the recipient `weber` and `Eigener Bedarf` checked
- **THEN** each time the form shows an error at the recipient and the item keeps its quantity

#### Scenario: Recipients offered
- **WHEN** the recipients `production`, labelled `Produktion`, and `weber`, labelled `AK Weber`, exist, and a signed-in user requests the open-delivery form and then posts it with a row and the recipient `no-such-recipient`
- **THEN** its recipient is a searchable choice offering `AK Weber` and `Produktion`, in that order, with an empty option, and the post shows an error at the recipient and books nothing

#### Scenario: Own use
- **WHEN** on 2026-11-25 a signed-in user books, with `Eigener Bedarf` checked, a delivery of 2 containers of `KL0412` of an item holding 5 of it
- **THEN** the item has 3, the delivery is for own use and names no delivery note, the open-delivery list does not list it, the delivery list does not count it as open, and the item's consumption in the fourth quarter of 2026 is 0 and its own use 2

#### Scenario: One row too many refuses the form
- **WHEN** a signed-in user posts the open-delivery form with 2 containers of a batch of an item holding 5 of it, and 4 of a batch of an item holding 3 of it and none of unknown batch
- **THEN** the form shows an error at the second row and both items keep their quantities

#### Scenario: Grouped by recipient
- **WHEN** the open deliveries are one to `Produktion` and two to `AK Weber`, and a signed-in user requests the open-delivery list
- **THEN** it lists `AK Weber` with 2 deliveries before `Produktion` with 1, each linking `Lieferschein erstellen` to `/lab/inventory/deliveries/new/?recipient=<key>`, the key of its recipient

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

#### Scenario: Collected by key
- **WHEN** the only open delivery is to the recipient `weber`, labelled `AK Weber & Co + #2`, and a signed-in user follows its group's `Lieferschein erstellen` and posts the form with its defaults
- **THEN** the link names `?recipient=weber`, the form shows the recipient as `AK Weber & Co + #2`, the note names `weber`, and the open-delivery list is empty

#### Scenario: Nothing to collect
- **WHEN** no open delivery exists and a signed-in user requests the new delivery note form, and the same with `?recipient=weber`
- **THEN** each answer says `Es gibt keine offenen Abgaben.`, links `Abgabe buchen` to `/lab/inventory/deliveries/open/new/`, offers no field, and nothing is booked

#### Scenario: One recipient to collect
- **WHEN** only `AK Weber`, the recipient `weber`, has open deliveries, and a signed-in user requests the new delivery note form, and the same with `?recipient=production` naming a recipient without open deliveries and with `?recipient=no-such-recipient`
- **THEN** each answer is the collection form of `weber`, posting to `/lab/inventory/deliveries/new/?recipient=weber`, with its deliveries checked

#### Scenario: A recipient chosen first
- **WHEN** `Produktion`, the recipient `production`, has one open delivery and `AK Weber`, the recipient `weber`, has two, and a signed-in user requests the new delivery note form
- **THEN** it lists `AK Weber` with 2 before `Produktion` with 1, linking to `/lab/inventory/deliveries/new/?recipient=weber` and `/lab/inventory/deliveries/new/?recipient=production`, and offers no field

#### Scenario: A new recipient while booking
- **WHEN** a signed-in user requests the open-delivery form, and the same targeting `#lab-subdialog-body`
- **THEN** the first offers `Neuer Empfänger` linking to `/lab/registry/recipients/new/` with `next` naming the form's URL, and the second offers no `Neuer Empfänger`

#### Scenario: A reversed open delivery is not collected
- **WHEN** a signed-in user reverses an open delivery with a note
- **THEN** the item has its containers back, and neither the open-delivery list nor the collection form for its recipient offers the delivery

#### Scenario: One delivery of a line reversed
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated in the fourth quarter of 2026, and a signed-in user reverses the delivery of 1
- **THEN** the note's line of `KL0412` shows `teilweise storniert`, the note shows as partly reversed, and the item's consumption in that quarter is 2

### Requirement: Delivery rows
The historical delivery note form (Inventory forms) and the open-delivery form (Open deliveries) SHALL hold their lines in rows added on demand, each row an item, a batch and a count as those forms describe, the fields of row `<n>` named `item_<n>`, `batch_<n>` and `count_<n>`, `<n>` a whole number below 1000. Requested without input, a form holds one row, `<n>` 0, or one row for each item `?item=` puts in it, up to 50. A posted form holds the rows its input names a field of, in order of `<n>`, the first 50 of them, and one row, `<n>` 0, when it names none; a row whose fields the input lacks is no row of the form, and shows no more when the form shows again. Empty rows are ignored.

`Zeile hinzufügen` (`Add row`) is a plain button that adds an empty row below the last in the browser without requesting the form again, its `<n>` one above the highest of the form, moving focus to its item choice and saving nothing. A form of 50 rows, or whose highest `<n>` is 999, does not offer the button. Each row has a button `Zeile entfernen` (`Remove row`) while the form holds more than one row, which removes the row with its input.

Each row holding an item offers a link `Neue Charge` (`New batch`) pointing to `/lab/inventory/batches/new/?substance=<key>&next=<form_url>`, `<key>` the key of the item's substance and `<form_url>` the delivery form's own action URL encoded as one query value; a row without an item hides the link. Following `Neue Charge` in the browser opens the new-batch form in a modal sub-dialog over the delivery form (web-app "Form dialogs") without discarding the delivery form's input. Once the batch is saved, the sub-dialog closes, the new batch is added to every row's batch choices (and to the row template) under its substance, selected in the row that opened the link when the saved batch belongs to that row's substance, and the preview updates; closing or cancelling the sub-dialog leaves the delivery form unchanged.

Each row holding an item shows, under `Bestand danach` (`Stock after`), the item's quantity after the rows above it of the same item that are counted here. A row with an item, a batch of the item's substance and a count above zero is counted: it also shows an arrow and the quantity after its count too, with the level (Stock levels) the item would have with that quantity, everything else as of today before the booking, shown with the class `level-<level>` and its label as text; later rows of the item start from that quantity, and the containers it takes come from the share of its batch first and then from the share of unknown batch, as the booking assigns them (Stock by batch). Where its count exceeds what the item's containers of its batch and of unknown batch hold after the rows above it, the row is not counted: it shows `zu wenig` (`too few`) after the quantity instead, and later rows start from the quantity before it. Any other row holding an item shows the quantity alone, with its level. On the historical delivery note form, which changes no stock, every row holding an item shows the item's quantity alone, with its level. Where the item still holds containers of unknown batch in the shown stock (after the row when counted, or before the row when not counted, on a shortage, or on a historical note), the cell also notes how many, as `davon <n> unbekannt` (`<n> unknown`). Above the rows the form shows how many rows hold an item and a count above zero and their counts' sum, such as `3 Zeilen · 6 Gebinde` (`3 rows · 6 containers`). The cells and the sum are marked `Noch nicht gebucht` (`Not yet booked`); saving still decides, and a booking refused shows its errors as before.

Posting a form with `preview` answers the cells of its rows and the sum alone, without the form, its fields or any error, and saves nothing. A form requests them so whenever a row's item, batch or count changes, or a row is added or removed, and shows them in place without disturbing the input or the focus, a row's cell emptied when it no longer holds an item.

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
- **WHEN** a signed-in user posts a valid historical delivery note with `again` to `/lab/inventory/deliveries/historical/?item=<a>`
- **THEN** the note is saved and the response redirects to `/lab/inventory/deliveries/historical/`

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
- **WHEN** a signed-in user requests `/lab/inventory/deliveries/open/new/?item=<a>` where `<a>` is an item of `cinnamic-acid`, opens `Neue Charge` on row 0 in the browser, and saves a new batch `KL9901` of `cinnamic-acid`, and then opens `Neue Charge` again and saves a batch `KL9902` after changing the substance to `acetophenone`
- **THEN** row 0 shows a visible `Neue Charge` link to `/lab/inventory/batches/new/` with `substance=cinnamic-acid` and `next` naming `/lab/inventory/deliveries/open/new/?item=<a>`; after saving `KL9901` in the sub-dialog, the sub-dialog closes, `KL9901` is offered in every row's batch choice under `cinnamic-acid` and selected in row 0, and the delivery form's other fields stay intact; after saving `KL9902` of `acetophenone`, `KL9902` is added under `acetophenone` and row 0 keeps `KL9901`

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
