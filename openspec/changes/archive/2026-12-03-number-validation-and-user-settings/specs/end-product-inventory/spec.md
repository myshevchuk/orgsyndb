## MODIFIED Requirements

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/lab/inventory/end-products/new/`: a new item with its opening count and the batch it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, none standing for unknown batch; its substance by key; the article number, optional, and the category, a choice among the article categories (web-app "Searchable choices"), or none, the `stocked_on`, optional, left empty for the opening count to set, and the place, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's key, or none;
- `/lab/inventory/items/<id>/edit/`: the item's note, `status`, `stocked_on`, place, chosen as on the new-item form, and its article's category, a choice among the article categories (web-app "Searchable choices"), or none, saved on the article for every size of it, as the form says beside it;
- `/lab/inventory/articles/<key>/number/`, `<key>` the key of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a key that names no article, the form answers 404;
- `/lab/inventory/deliveries/new/`: a delivery note whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's key, or none, as on the note's edit form; and a check box `nachgetragen – Bestand bleibt unverändert` (`entered later – stock unchanged`) for a historical note; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/lab/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/lab/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, its location where it has one, and its amount, joined by ` · `; and `/lab/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/lab/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/lab/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/lab/inventory/deliveries/<id>/edit/`: a note's number (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's key, or none, starting with the note's, and note; an unknown key is refused at the recipient and saves nothing;
- `/lab/inventory/batches/new/`: a new batch with its substance by key; its source, `hergestellt` when none is chosen; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a task step names one (task-tracker "Task page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's key, or none, an unknown key refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. `?substance=<key>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?step=<id>` records a batch made by that task step: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the task's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose task is neither planned nor running, a number another made batch has regardless of case, a number on a bought batch, an amount without its unit, and a journal entry whose code is no notebook's are refused;
- `/lab/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/lab/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/lab/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of a task that is planned or running, chosen among those tasks' steps or given as `?step=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/lab/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/lab/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/lab/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/lab/inventory/vessels/<id>/correct/`.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and a task's steps, the delivery note forms on the delivery and item lists, their details, the delivery note's page and the open-delivery list (Open deliveries), and the new-item form on the item and article lists.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery note's row. A delivery note's row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the substance entered, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and its key, joined by ` · `, in order of the shown name regardless of case, each option naming its substance's key for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` key no substance has fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's key, and a key no substance has is an error at the field. A batch recorded from a step starts with the step's first product chosen and may be changed to another product of the step. On the new-item form, the article number and the category make the substance's article when it has none, an empty number giving it none. When the substance has an article, a field left empty leaves the article's value as it is; a category chosen replaces the article's; an article number entered must match `article_number_format` and gives the article that number when it has none, as the article number form does, and must otherwise be its number, or the form shows an error at it. On the edit form, the category field holds the article's category and saves what it holds, empty included. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), and to the page of the item, batch or vessel for every other; a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling, its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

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

#### Scenario: Suggested numbers locked until edited
- **WHEN** an article `CH-0030`, a delivery note `LS-014` alongside an unnumbered delivery note, and a made batch `KL0412` exist, and user `KL` requests the article number form for an unnumbered article, the new delivery note form, the collection form for a recipient with open deliveries, and the new-batch form (and also the new-batch form with `?source=bought`)
- **THEN** the first four forms pre-fill `CH-0031`, `LS-015`, `LS-015`, and `KL0413` as read-only inputs beside an `Ändern` button; clicking `Ändern` unlocks, focuses and selects the field; posting either the untouched suggestion or a valid edited number saves that value; the bought-batch form leaves the number empty and editable; and re-rendering any of them with a validation error leaves the number field editable without `Ändern`

#### Scenario: Configured numbering format drives suggestion
- **WHEN** the `delivery_note_number_format` setting is set to `DN-{n:04d}` and no delivery note matches it, and `batch_number_format` is set to `B-{n:03d}` for a user without initials
- **THEN** the collection form and new delivery note form suggest `DN-0001`, and the new-batch form suggests `B-001`

#### Scenario: Strict validation of article and delivery-note numbers
- **WHEN** a signed-in user posts the article number form with `BAD-1` and then `CH-1`, and posts the new delivery note form, collection form, and delivery note edit form with an empty number, with `ls-001`, and with `LS-1`, `LS-2`, and `LS-3` respectively
- **THEN** `BAD-1`, the empty note numbers, and `ls-001` are refused at the number field; `CH-1`, `LS-1`, `LS-2`, and `LS-3` are accepted

#### Scenario: Two-step confirmation for unusual batch numbers
- **WHEN** user `KL` (with `batch_number_format` `{initials}{n:04d}`) posts the new-batch form for a made batch with the number `CUSTOM-1`, then posts again confirming `CUSTOM-1`, and then edits the batch to `CUSTOM-2` without confirmation and then with confirmation
- **THEN** the first post of `CUSTOM-1` does not save and shows a warning naming the expected format `KL0001`; the second post saves the batch `CUSTOM-1`; the first edit to `CUSTOM-2` warns without saving, and the confirmed edit saves `CUSTOM-2`

### Requirement: Open deliveries
The `inventory` package SHALL book open deliveries (`Abgaben ohne Lieferschein`, `deliveries without note`): deliveries made before the delivery note that records them, each a `delivery` movement (Item movements) of an item with an article number, from the share of a batch of the item's substance (Stock by batch), with a count above zero, a date never after today, a recipient, an optional note, and no delivery note. A delivery's recipient is either one of the recipients (Recipients and suppliers) or own use (`Eigener Bedarf`, `Own use`); deliveries are of one recipient when they name the same recipient. A delivery that names no delivery note, is not for own use and is not reversed is open. A delivery for own use is complete when it is booked: it is never open, and no note names it. Open deliveries and deliveries for own use are reversed as any delivery is; a reversed delivery is no longer open.

For a signed-in user, the application SHALL offer:

- `/lab/inventory/deliveries/open/new/`: open deliveries with rows (Delivery rows), each offering the items and batches the new delivery note form's rows offer, shown as they show them, with `?item=` and the page's script narrowing the batches as on that form (Inventory forms), and a date, today by default, a recipient and a note, all three for every row. The recipient is a choice among the recipients (web-app "Searchable choices"), by their shown labels, or none, beside a check box `Eigener Bedarf` (`Own use`); a form with a recipient and the check box, or with neither, is refused at the recipient, and so is a recipient that names none. A row with only some of item, batch and count is refused at the field missing, rows left empty are ignored, and a form without a row is refused. It books, for each row in order, an assignment where the row's batch holds too few containers, then the row's delivery, to the recipient or for own use, all dated as the form and in one transaction; a row asking for more containers than its batch and the item's share of unknown batch hold, after the rows before it, an item and batch twice, and a batch of another substance than the item's are refused at that row, and nothing changes. The form is a page, and a saved form leads, with a message naming the number of deliveries, to the open-delivery list;
- `/lab/inventory/deliveries/collect/?recipient=<key>`, `<key>` a recipient's key: a current delivery note to that recipient made from its open deliveries, with its number pre-filled as a read-only suggestion from `delivery_note_number_format` beside an `Ändern` (`Change`) button (required and matching `delivery_note_number_format`), date, today by default, and note, as on the new delivery note form, the recipient shown and not editable, and every open delivery of that recipient, each with a check box, checked by default, shown with its date, the item as a delivery note's row shows it, its batch and its count. Saving makes the note with that recipient, one line for each item and batch among the deliveries checked, its count their sum, sets each checked delivery's `delivery_note` to the note, and books no movement, all in one transaction. A form with no delivery checked, a date after today or before the newest checked delivery's date, a number another note has, and a checked delivery that is not an open delivery of that recipient when the form is saved are refused with an error on the form, and nothing changes; this holds too when no open delivery of that recipient is left by then. Requested with GET for a recipient without an open delivery, or without a recipient, it leads to the open-delivery list. A saved form leads, with a message naming the note, to the note's page.

`/lab/inventory/deliveries/open/` SHALL list the open deliveries by recipient, the recipients by their shown labels, each with the number of its deliveries and, for a signed-in user, a link `Lieferschein erstellen` (`Make delivery note`) to the collection form for that recipient; and under each recipient its deliveries, oldest date first, then oldest booking first, each with its date, the item's article number linking to its page, its name and size, the batch linking to its page, the count, the user's initials and the note. A signed-in user sees beside each delivery `Stornieren` (`Reverse`), which opens the delivery's reversal form in a dialog over the page (web-app "Form dialogs"), and a link `Abgabe ohne Lieferschein` (`Delivery without note`) to the open-delivery form.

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
- **THEN** it lists `AK Weber` with 2 deliveries before `Produktion` with 1, each linking `Lieferschein erstellen` to `/lab/inventory/deliveries/collect/?recipient=<key>`, the key of its recipient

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
- **WHEN** a signed-in user requests the collection form for a recipient that has no open delivery
- **THEN** the response leads to `/lab/inventory/deliveries/open/`

#### Scenario: A reversed open delivery is not collected
- **WHEN** a signed-in user reverses an open delivery with a note
- **THEN** the item has its containers back, and neither the open-delivery list nor the collection form for its recipient offers the delivery

#### Scenario: One delivery of a line reversed
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated in the fourth quarter of 2026, and a signed-in user reverses the delivery of 1
- **THEN** the note's line of `KL0412` shows `teilweise storniert`, the note shows as partly reversed, and the item's consumption in that quarter is 2
