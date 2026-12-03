## MODIFIED Requirements

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/lab/inventory/end-products/new/`: a new item with its opening count and the batch it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, none standing for unknown batch; its substance by key; the article number, optional, and the category, a choice among the article categories (web-app "Searchable choices"), or none, the `stocked_on`, optional, left empty for the opening count to set, and the place, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's key, or none;
- `/lab/inventory/items/<id>/edit/`: the item's note, `status`, `stocked_on`, place, chosen as on the new-item form, and its article's category, a choice among the article categories (web-app "Searchable choices"), or none, saved on the article for every size of it, as the form says beside it;
- `/lab/inventory/articles/<key>/number/`, `<key>` the key of the article's substance: the article number of an article that has none, filled in with a suggestion the user may change: of the article numbers in use made of letters, a hyphen and digits, the one whose digits form the largest number, with that number increased by one and written in as many digits, at least, such as `CH-0031` after `CH-0030` and `NV-0007`, and nothing when no number in use has that form. An empty number and a number another article has are refused at the field, and for an article that has a number, or a key that names no article, the form answers 404;
- `/lab/inventory/deliveries/new/`: a delivery note with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's key, or none, as on the note's edit form; and a check box `nachgetragen – Bestand bleibt unverändert` (`entered later – stock unchanged`) for a historical note; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/lab/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/lab/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, its location where it has one, and its amount, joined by ` · `; and `/lab/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/lab/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/lab/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/lab/inventory/deliveries/<id>/edit/`: a note's number, recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's key, or none, starting with the note's, and note; an unknown key is refused at the recipient and saves nothing;
- `/lab/inventory/batches/new/`: a new batch with its substance by key; its source, `hergestellt` when none is chosen; for a made batch its number and its journal entry, given as `<code>/<number>` as a task step names one (task-tracker "Task page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's key, or none, an unknown key refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. `?substance=<key>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?step=<id>` records a batch made by that task step: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the task's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose task is neither planned nor running, a number another made batch has regardless of case, a number on a bought batch, an amount without its unit, and a journal entry whose code is no notebook's are refused;
- `/lab/inventory/batches/<id>/edit/`: the number, journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/lab/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/lab/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of a task that is planned or running, chosen among those tasks' steps or given as `?step=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/lab/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/lab/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/lab/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/lab/inventory/vessels/<id>/correct/`.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and a task's steps, the delivery note forms on the delivery and item lists, their details, the delivery note's page and the open-delivery list (Open deliveries), and the new-item form on the item and article lists.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery note's row. A delivery note's row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the substance entered, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and its key, joined by ` · `, in order of the shown name regardless of case, each option naming its substance's key for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` key no substance has fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's key, and a key no substance has is an error at the field. A batch recorded from a step starts with the step's first product chosen and may be changed to another product of the step. On the new-item form, the article number and the category make the substance's article when it has none, an empty number giving it none. When the substance has an article, a field left empty leaves the article's value as it is; a category chosen replaces the article's; an article number entered gives the article that number when it has none, as the article number form does, and must otherwise be its number, or the form shows an error at it. On the edit form, the category field holds the article's category and saves what it holds, empty included. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), and to the page of the item, batch or vessel for every other; a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling, its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

#### Scenario: New item
- **WHEN** user `KL` posts an item of the substance `cinnamic-acid`, whose article is `CH-0012`, of 10 µmol with an opening count of 12
- **THEN** the item exists with 12 containers, its only movement is the opening count by `KL`, and the response redirects to its page

#### Scenario: New item without an article number
- **WHEN** a signed-in user posts an item of the substance `new-compound-9`, which has no article, of 10 mg with an empty article number and an opening count of 4
- **THEN** the item exists with 4 containers, and its new article has no article number

#### Scenario: Another size of a numbered article
- **WHEN** the article of `cinnamic-acid` is `CH-0012` in the category `acids`, and a signed-in user posts an item of `cinnamic-acid` of 50 µmol with the article number and the category left empty, then one of 100 µmol with the article number `CH-0099`
- **THEN** the first item is saved and the article is still `CH-0012` in `acids`, and the second form shows an error at the article number and saves nothing

#### Scenario: Unknown substance
- **WHEN** a signed-in user posts the new-item form naming the substance `no-such-substance`
- **THEN** the form shows an error at the substance and nothing is saved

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
- **THEN** it offers the flask alone, as `KL0412 #<id> · Kolben · 2 g`

#### Scenario: Substances offered
- **WHEN** the demo data set is written and a signed-in user requests the new-item form
- **THEN** its substance choice offers `cinnamic-acid` as `(E)-Zimtsäure · CH-0012 · cinnamic-acid`, and so does the new-batch form

#### Scenario: Delivery rows without positions lacking a number
- **WHEN** items `CH-0012` and `Neuverbindung 9` without an article number exist and a signed-in user requests the new delivery note form
- **THEN** each row offers `CH-0012` and not `Neuverbindung 9`

#### Scenario: Setting a size aside
- **WHEN** a signed-in user posts the edit form of an item with the `status` `not_needed`
- **THEN** the item has that status, its history records the change, and the list shows it as dormant

#### Scenario: Stock entry in the future
- **WHEN** on 2026-11-04 a signed-in user posts the edit form of an item with the `stocked_on` 2026-11-05
- **THEN** the form shows an error at it and the item is unchanged

#### Scenario: A note from the selection
- **WHEN** a signed-in user requests `/lab/inventory/deliveries/new/?item=<a>&item=<b>&item=<a>&item=<c>`, `<c>` the id of an item without an article number
- **THEN** the form holds two rows, the first holding item `<a>` and the second `<b>`

#### Scenario: Rows name the location
- **WHEN** an item `CH-0012` of 100 mg named `(E)-Zimtsäure` is kept in the box `Box 7` of the compartment `Fach 2` of the storage location `Schrank`, and a signed-in user requests the new delivery note form
- **THEN** its rows offer it as `CH-0012 · 100 mg · (E)-Zimtsäure · Schrank › Fach 2 › Box 7`

#### Scenario: Item forms as dialogs
- **WHEN** a signed-in user requests the item list with an item's details and that item's page
- **THEN** in the details and on the page, the links `Abfüllen`, `Bestand korrigieren`, `Verbrauch nachtragen`, `Bearbeiten` and `Abgabe buchen`, and on the page each `Stornieren`, open their forms in a dialog

#### Scenario: The form for a quarter
- **WHEN** an item has the entered value 400 for the third quarter of 2026, and a signed-in user requests its consumption form with `?year=2026&quarter=3`
- **THEN** the form names the quarter `Q3 2026` and has no field for the year or the quarter, holds the count 400, names 400 as the value a save replaces, and shows the item's chart and its table of quarters, the third quarter's row linking `Ändern` to the form for that quarter; the same request with `?year=2026&quarter=9` opens the form with fields for the year and the quarter and no value named

#### Scenario: Opening count of a batch
- **WHEN** a signed-in user posts an item of the substance `cinnamic-acid` with an opening count of 4 and the batch `KL0412` of `cinnamic-acid`, and then another of another size naming a batch of `acetophenone`
- **THEN** the first item holds 4 containers of `KL0412`, and the second form shows an error at the batch and saves nothing

#### Scenario: Batches narrowed to the item
- **WHEN** a signed-in user's browser runs the page's script on the new delivery note form, and the user chooses in a row an item of `cinnamic-acid` after choosing a batch of `acetophenone`
- **THEN** the row's batch choice offers the batches of `cinnamic-acid` alone, and no batch is chosen

#### Scenario: A row needs its batch
- **WHEN** a signed-in user posts a delivery note with a row holding an item and a count and no batch
- **THEN** the form shows an error at that row's batch and nothing is saved

#### Scenario: Shares offered for a correction
- **WHEN** an item holds 3 containers of `KL0412` and 2 of unknown batch, its substance has the batch `KL0413` too, and a signed-in user requests its correction form
- **THEN** it offers `unbekannt` with 2, chosen, `KL0412` with 3 and `KL0413` with 0

#### Scenario: Opening date entered and cleared
- **WHEN** on 2026-11-24 a signed-in user posts the edit form of a sealed vessel of a bought batch with the `opened_on` 2026-11-10, then with 2026-11-25, then with the field empty
- **THEN** the vessel has the `opened_on` 2026-11-10 after the first, the form shows an error at the field and the vessel keeps 2026-11-10 after the second, and the vessel is sealed after the third

#### Scenario: Goods receipt
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/?substance=benzaldehyde&source=bought`
- **THEN** the form has the substance `benzaldehyde` and the source `gekauft` filled in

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
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/?substance=cinnamic-acid&next=%2Flab%2Finventory%2Fdeliveries%2Fnew%2F%3Fitem%3D1%26item%3D2` as a page, posts invalid input and then a valid batch, and also requests and posts `/lab/inventory/batches/new/` with `next=https://example.com/` and with `next=//example.com/`
- **THEN** the first form links `Abbrechen` to `/lab/inventory/deliveries/new/?item=1&item=2` before and after the validation error and redirects there after saving; the external and protocol-relative `next` values are ignored for both `Abbrechen` (batch list) and the post-save redirect (batch page)

### Requirement: Delivery rows
The new delivery note form (Inventory forms) and the open-delivery form (Open deliveries) SHALL hold their lines in rows added on demand, each row an item, a batch and a count as those forms describe, the fields of row `<n>` named `item_<n>`, `batch_<n>` and `count_<n>`, `<n>` a whole number below 1000. Requested without input, a form holds one row, `<n>` 0, or one row for each item `?item=` puts in it, up to 50. A posted form holds the rows its input names a field of, in order of `<n>`, the first 50 of them, and one row, `<n>` 0, when it names none; a row whose fields the input lacks is no row of the form, and shows no more when the form shows again. Empty rows are ignored.

`Zeile hinzufügen` (`Add row`) is a plain button that adds an empty row below the last in the browser without requesting the form again, its `<n>` one above the highest of the form, moving focus to its item choice and saving nothing. A form of 50 rows, or whose highest `<n>` is 999, does not offer the button. Each row has a button `Zeile entfernen` (`Remove row`) while the form holds more than one row, which removes the row with its input.

Each row holding an item offers a link `Neue Charge` (`New batch`) pointing to `/lab/inventory/batches/new/?substance=<key>&next=<form_url>`, `<key>` the key of the item's substance and `<form_url>` the delivery form's own action URL encoded as one query value; a row without an item hides the link. Following `Neue Charge` in the browser opens the new-batch form in a modal sub-dialog over the delivery form (web-app "Form dialogs") without discarding the delivery form's input. Once the batch is saved, the sub-dialog closes, the new batch is added to every row's batch choices (and to the row template) under its substance, selected in the row that opened the link when the saved batch belongs to that row's substance, and the preview updates; closing or cancelling the sub-dialog leaves the delivery form unchanged.

Each row holding an item shows, under `Bestand danach` (`Stock after`), the item's quantity after the rows above it of the same item that are counted here. A row with an item, a batch of the item's substance and a count above zero is counted: it also shows an arrow and the quantity after its count too, with the level (Stock levels) the item would have with that quantity, everything else as of today before the booking, shown with the class `level-<level>` and its label as text; later rows of the item start from that quantity, and the containers it takes come from the share of its batch first and then from the share of unknown batch, as the booking assigns them (Stock by batch). Where its count exceeds what the item's containers of its batch and of unknown batch hold after the rows above it, the row is not counted: it shows `zu wenig` (`too few`) after the quantity instead, and later rows start from the quantity before it. Any other row holding an item shows the quantity alone, with its level. On a new delivery note with `nachgetragen` checked, which changes no stock, every row holding an item shows the item's quantity alone, with its level. Where the item still holds containers of unknown batch in the shown stock (after the row when counted, or before the row when not counted, on a shortage, or on a historical note), the cell also notes how many, as `davon <n> unbekannt` (`<n> unknown`). Above the rows the form shows how many rows hold an item and a count above zero and their counts' sum, such as `3 Zeilen · 6 Gebinde` (`3 rows · 6 containers`). The cells and the sum are marked `Noch nicht gebucht` (`Not yet booked`); saving still decides, and a booking refused shows its errors as before.

Posting a form with `preview` answers the cells of its rows and the sum alone, without the form, its fields or any error, and saves nothing. A form requests them so whenever a row's item, batch or count changes, a row is added or removed or `nachgetragen` changes, and shows them in place without disturbing the input or the focus, a row's cell emptied when it no longer holds an item.

Beside its button that books, each form offers `Speichern und weitere` (`Save and add another`), which posts `again` and saves as that button does, with the same message, and then shows the form as it is requested without input, the date today, one empty row, no `?item=` items and nothing checked. Requested as a page, the save leads to the form's address without its query; saved in a dialog, the dialog stays open with the new form (web-app "Form dialogs"), and a main list selects the record created as after any save. Invalid input and a booking refused answer as they do for the button that books, with the input and the errors in the form.

#### Scenario: One row to start
- **WHEN** a signed-in user requests the new delivery note form, the same with `?item=<a>&item=<b>`, and the open-delivery form
- **THEN** the first holds one empty row, the second two rows holding `<a>` and `<b>`, and the third one empty row

#### Scenario: A removed row is ignored
- **WHEN** a signed-in user posts a delivery note with complete rows 0 and 2 and no fields of row 1, and then the same with row 2 asking for more containers than the item holds
- **THEN** the first is booked with two lines; the second shows the form with rows 0 and 2 alone, the error at `count_2` and in the summary linking to it, and books nothing

#### Scenario: Row count bounds
- **WHEN** a signed-in user posts the open-delivery form with empty rows 0 to 79 and no date, then with no row fields and no date
- **THEN** the first shows the rows 0 to 49 and no `Zeile hinzufügen`, the second shows row 0 alone with `Zeile hinzufügen`

#### Scenario: Stock after each row
- **WHEN** an active item with deliveries in the current year holds 6 containers, 4 of the batch `KL0412` and 2 of unknown batch, with a mean of use per quarter of 4, and a signed-in user posts the new delivery note form with `preview` and the rows: 2 of the item's `KL0412`, 3 of its `KL0413`, 1 of its `KL0413`, and the item alone
- **THEN** the answer holds no form field and no error, and shows `6 → 4` with the level `watch` for the first row, `4` with `zu wenig` for the second, `4 → 3` with `low` for the third, `3` with `low` for the fourth, and `3 Zeilen · 6 Gebinde`, and nothing is booked

#### Scenario: A historical note leaves the stock
- **WHEN** an item holds 6 containers and a signed-in user posts the new delivery note form with `preview`, `nachgetragen` checked and a row of 2 of it
- **THEN** the row's cell shows 6 with its level and no arrow

#### Scenario: Save and add another as a page
- **WHEN** a signed-in user posts a valid delivery note with `again` to `/lab/inventory/deliveries/new/?item=<a>`
- **THEN** the note is booked and the response redirects to `/lab/inventory/deliveries/new/`

#### Scenario: Save and add another in a dialog
- **WHEN** a signed-in user's page posts valid open deliveries with `again` for a dialog
- **THEN** the deliveries are booked, and the answer holds the open-delivery form with one empty row and tells the page that the form was saved

#### Scenario: Save and add another refused
- **WHEN** a signed-in user's page posts for a dialog the new delivery note form with `again` and a row asking for more containers than the item holds
- **THEN** the answer is the form with the input and the error at that row's count, it tells the page of no save, and nothing is booked

#### Scenario: Unknown-batch hint in row preview
- **WHEN** an active item holds 6 containers, 4 of `KL0412` and 2 of unknown batch, and a signed-in user posts the new delivery note form with `preview` and row 0 holding the item alone, then with row 0 taking 5 of `KL0412` and row 1 holding the item alone, then with row 0 taking 6 of `KL0412`, then with row 0 taking 7 of `KL0412` (shortage), and with `nachgetragen` checked
- **THEN** the first preview notes `davon 2 unbekannt` on row 0; the second notes `davon 1 unbekannt` on row 0 (`6 → 1`) and `davon 1 unbekannt` on row 1 (`1`); the third (`6 → 0`) omits the unknown-batch note; the fourth (shortage) and fifth (`nachgetragen`) both note `davon 2 unbekannt`

#### Scenario: New batch link on a delivery row
- **WHEN** a signed-in user requests `/lab/inventory/deliveries/new/?item=<a>` where `<a>` is an item of `cinnamic-acid`, opens `Neue Charge` on row 0 in the browser, and saves a new batch `KL9901` of `cinnamic-acid`, and then opens `Neue Charge` again and saves a batch `KL9902` after changing the substance to `acetophenone`
- **THEN** row 0 shows a visible `Neue Charge` link to `/lab/inventory/batches/new/` with `substance=cinnamic-acid` and `next` naming `/lab/inventory/deliveries/new/?item=<a>`; after saving `KL9901` in the sub-dialog, the sub-dialog closes, `KL9901` is offered in every row's batch choice under `cinnamic-acid` and selected in row 0, and the delivery form's other fields stay intact; after saving `KL9902` of `acetophenone`, `KL9902` is added under `acetophenone` and row 0 keeps `KL9901`

### Requirement: Booking previews
The forms of a filling and a count correction of an item, and of a withdrawal, a transfer and a correction of a vessel (Inventory forms), SHALL show above their buttons a preview of what saving them would book, marked `Noch nicht gebucht` (`Not yet booked`) and noting `Verfügbarkeit wird beim Speichern erneut geprüft` (`Availability is checked again on saving`), computed by the application from the form's input and the records as they are. Amounts show in the vessel's unit, with the decimal separator of the active language: a vessel's amount as the vessel's page shows it, rounded from the amount it holds, and an amount taken or passed as entered, or a proposal as `Menge vorschlagen` would fill it in; a quantity with its level shows it as Delivery rows does, the level the item would have with that quantity, everything else as of today before the booking.

- A filling shows the item's quantity, an arrow and its quantity with the count added, with that level; the amount taken from the vessel, the amount entered or, while the amount is empty, the proposal (Filling from bulk) marked `Vorschlag` (`Proposal`); and the vessel's amount, an arrow and its amount after. Where no proposal can be made for want of a molar mass, the preview says so with the message the booking would refuse it with, in place of the amount taken and the vessel's amount after. An amount taken above the vessel's shows `zu wenig` (`too few`) in place of the vessel's amount after.
- A count correction shows the chosen share's containers, an arrow and the count entered, and the item's quantity, an arrow and its quantity after, with that level.
- A withdrawal shows the vessel's amount, an arrow and its amount after, or `zu wenig` in place of the latter for an amount above the vessel's.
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
