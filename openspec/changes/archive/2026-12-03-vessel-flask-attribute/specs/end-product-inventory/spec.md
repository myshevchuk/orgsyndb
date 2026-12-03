## MODIFIED Requirements

### Requirement: Item page
`/lab/inventory/items/<id>/` SHALL show the article number and name as heading, or the name alone for an item without an article number, followed by the mark `neu` for a new item; the substance, linking to its page; the category, size and note; the `status` when it is not `active`; the `stocked_on`, `–` when there is none; the place, `–` when it is not set; the quantity with its level; its containers by batch (Stock by batch): each batch holding containers of the item, linking to its page, with their count, then `unbekannt` (`unknown`) with the containers of unknown batch when there are any; the means and coverage; the current year's consumption; a chart of the consumption of each quarter of the two complete years before the current one and of the current year, an inline `svg` with one bar per quarter titled with the quarter and its value and, when the item has a mean, a line at the mean per quarter, followed by a table of each quarter's entered value, deliveries and total, and its own use (`Eigener Bedarf`, `Own use`) (Consumption), in which a signed-in user sees beside each quarter's entered value a link to the consumption form for that quarter (Inventory forms), `Ändern` (`Change`) where the quarter has an entered value and `Nachtragen` (`Enter`) where it has none, except on the page of an item without an article number, beside a quarter that has not begun, and beside a quarter that holds lines of a historical note that is not reversed (Consumption), and each such link opens its form in a dialog over the page (web-app "Form dialogs"); the movements in booking order, newest first, with date, booking time, kind, count, quantity after, batch, linking to its page or `unbekannt` for the share of unknown batch, the user's initials, the delivery note with its number and recipient, `offen` (`open`) and the recipient for an open delivery, or `Eigener Bedarf` for a delivery for own use (Open deliveries), the note, and the mark `storniert` (`reversed`) on a reversed movement; its bulk (Filling from bulk): the open vessels of its substance, each with its batch, kind (marked `Kolben` for a flask, sorted by kind), and amount and linking to its page, and the number of containers they would fill; under `Prognose` (`Forecast`), the item's forecast, as `production-planning` states under Item forecast, which leaves the figures of the article to its page (Article page); and the change history, which includes that of the item's entered consumption: each entry, change and removal of a quarter's value, headed `Verbrauch Q<quarter> <year>` (`Consumption Q<quarter> <year>`), with the old and new count, `–` standing for none; the entries of item and entered consumption are shown together, newest first, and of entries made at the same moment those of the entered consumption first. A signed-in user sees the links `Abgabe buchen` (`Book delivery`), to the new delivery note with the item in its first line, `Ohne Lieferschein abgeben` (`Deliver without note`), to the open-delivery form with the item in its first row (Open deliveries), `Abfüllen` (`Fill`), `Bestand korrigieren` (`Correct count`), `Verbrauch nachtragen` (`Enter consumption`), `Bearbeiten` (`Edit`), and `Stornieren` (`Reverse`) beside each delivery and filling not yet reversed; for an item without an article number, `Abgabe buchen`, `Ohne Lieferschein abgeben` and `Verbrauch nachtragen` are left out; its article number is entered on its article's page (Article page). An unknown id answers 404.

#### Scenario: Chart and ledger
- **WHEN** on 2026-11-04 a test client requests the page of an item with entered values for three quarters of 2025 and two deliveries in 2026
- **THEN** the `svg` has twelve bars, the table lists the same values, and the movements list the deliveries before the opening count

#### Scenario: Page of a position without an article number
- **WHEN** a signed-in user requests the page of an item of 10 mg of the substance `new-compound-9`, named `Neuverbindung 9`, without an article number
- **THEN** its heading is `Neuverbindung 9`, its substance links to `/lab/registry/substances/new-compound-9/`, and it has none of `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`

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

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/lab/inventory/end-products/new/`: a new item with its opening count and the batch it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, none standing for unknown batch; its substance by key; the article number, optional, and the category, a choice among the article categories (web-app "Searchable choices"), or none, the `stocked_on`, optional, left empty for the opening count to set, and the place, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's key, or none;
- `/lab/inventory/items/<id>/edit/`: the item's note, `status`, `stocked_on`, place, chosen as on the new-item form, and its article's category, a choice among the article categories (web-app "Searchable choices"), or none, saved on the article for every size of it, as the form says beside it;
- `/lab/inventory/articles/<key>/number/`, `<key>` the key of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a key that names no article, the form answers 404;
- `/lab/inventory/deliveries/new/`: a delivery note whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's key, or none, as on the note's edit form; and a check box `nachgetragen – Bestand bleibt unverändert` (`entered later – stock unchanged`) for a historical note; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/lab/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/lab/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, `Kolben` (`Flask`) when it is a flask, its location where it has one, and its amount, joined by ` · `; and `/lab/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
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
- **THEN** it offers the flask alone, as `KL0412 #<id> · Endprodukt · Kolben · 2 g`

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

### Requirement: Vessels
The `inventory` package SHALL keep vessels (`Gefäße`), each a weighed amount of one batch in one place, with a change history: `batch`; `unit`, one of `mg`, `g`, `umol` and `mmol`, in which the vessel is entered and shown; `amount`, at least zero, kept in the vessel's base unit, `mg` for `mg` and `g` and `µmol` for `µmol` and `mmol`, with six decimal places; `flask` (`Kolben`, `Flask`), whether it is its batch's reaction flask; `location` (`Ort`, `Location`), one of the storage places (Storage places), or none; `opened_on` (`Angebrochen am`, `Opened on`), for a vessel of a bought batch, the day it was first opened, or none while it is sealed (`versiegelt`, `sealed`), never after today, and none for a vessel of a made batch; and `note`. The batch, unit and `flask` are fixed once the vessel exists. A vessel's substance is its batch's, and a vessel belongs to every item of its substance's article, when the substance has one. Its amount shows in its unit to three decimal places, rounded half up. A vessel at zero is used up, and one above zero is open. A vessel of a bought batch opens sealed, unless a transfer makes it: a vessel a transfer makes is opened on the transfer's date. The first filling, withdrawal or transfer out of a sealed vessel sets its `opened_on` to that movement's date in the transaction that books it; a correction, and the reversal of the movement, leave it as it is. A vessel shows as its batch followed by `#<id>`.

A flask is made only by recording a batch from a task step with its yield and without a location (Inventory forms), and a batch has at most one; every other vessel is stored. A vessel's kind (`Art`, `Kind`) follows its substance and batch alone, whether it is a flask or stored: `Endprodukt` (`End product`) when its substance has an article, else `Zwischenprodukt` (`Intermediate`) when its batch is made and `Handelschemikalie` (`Commercial chemical`) when it is bought. Whether a vessel is a flask (`Kolben`, `Flask`) is a separate container attribute.

Its amount changes only by its movements, each holding `kind`, `amount`, `amount_after`, `date`, `booked_at`, `user`, `note`, and `task_step`, `transfer` and `reverses` where they apply, by one atomic conditional update in the transaction that stores the movement, as for items:

- `opening` (`Anfangsmenge`, `Opening amount`), the amount the vessel opens with: its batch's yield, or an amount entered;
- `filling` (`Abfüllung`, `Filling`), the amount taken into an item's containers, more than zero and at most the vessel's amount;
- `withdrawal` (`Entnahme`, `Withdrawal`), the amount taken into a task step, named by `task_step`, more than zero and at most the vessel's amount;
- `transfer_out` (`Umfüllung (Abgang)`, `Transfer out`) and `transfer_in` (`Umfüllung (Zugang)`, `Transfer in`), an amount passed from one vessel to another of the same batch, more than zero and at most the source's amount, booked together, the `transfer_in` naming the `transfer_out` as `transfer`; the target is a stored vessel, or a new stored vessel in the source's unit, whose first movement the `transfer_in` is; the `transfer_out` holds the amount in the source's base unit and the `transfer_in` that amount converted into the target's, rounded half up to six places, a transfer whose converted amount rounds to zero being refused whole, units converting as for a filling (Filling from bulk), and a transfer between a mass and an amount of substance is refused when the substance has no molar mass;
- `correction` (`Korrektur`, `Correction`), the amount weighed, with a required note;
- `remainder` (`Restausbuchung`, `Remainder written off`), a flask's whole amount, booked when the task of its batch's step ends, fails or is cancelled (task-tracker "Task record");
- `reversal` (`Storno`, `Reversal`), the amount a reversed filling or withdrawal returns, the withdrawal named by `reverses`, each withdrawal reversed at most once.

A flask whose task is ended, failed or cancelled stays at zero: a correction of it, and the reversal of a filling or withdrawal from it, are refused. Recording a batch from a step and every booking on a flask check the task's state in the transaction that books, so that one prepared while the task was open and stored after it closed is refused and changes nothing; on PostgreSQL this holds for bookings and closures that overlap. Vessel movements are never edited or deleted, except that deleting a vessel in the admin deletes its opening movement with it, and `demo_data --replace` deletes every vessel with its movements.

#### Scenario: Yield into the flask
- **WHEN** a signed-in user records from the last step of a running task of `cinnamic-acid` a batch `KL0412` with the amount `2` g and no location
- **THEN** the batch's yield is `2` g, and its one vessel is a flask holding `2` g whose only movement is the opening

#### Scenario: Yield stored at once
- **WHEN** a signed-in user records the same batch with the location `fridge-2`, labelled `Kühlschrank 2`
- **THEN** its one vessel is stored in `Kühlschrank 2`, of the kind `Endprodukt`, holding `2` g, and the batch has no flask

#### Scenario: Transfer into a new vessel
- **WHEN** the flask of `KL0412` holds `2` g and a signed-in user transfers `1,5` g from it into a new vessel in `Kühlschrank 2`
- **THEN** the flask holds `0,5` g and the new vessel `1,5` g, whose only movement is a `transfer_in` naming the flask's `transfer_out`

#### Scenario: Transfer across units
- **WHEN** a batch of `cinnamic-acid`, whose molar mass is 148.16, has a flask in `mg` holding `1000` mg and a stored vessel in `µmol` holding `100` µmol, and a signed-in user transfers `148,16`, in the flask's unit, from the flask into that vessel
- **THEN** the flask holds `851,84` mg and the vessel `1100` µmol

#### Scenario: Transfer without a molar mass
- **WHEN** a batch of a substance without a molar mass has a flask in `mg` and a stored vessel in `µmol`, and a signed-in user posts a transfer from the flask into that vessel
- **THEN** the form shows an error at the target and neither vessel changes

#### Scenario: A closed task's flask stays empty
- **WHEN** 5 containers of an item were filled from the flask of a batch whose task has since ended, and a signed-in user reverses that filling, and then corrects the flask to `1` g with a note
- **THEN** both are refused with an error, the item keeps its containers and the flask holds nothing

#### Scenario: Correction of a vessel
- **WHEN** a signed-in user corrects a vessel of `50` mg to `47,5` mg with the note `nachgewogen`
- **THEN** the vessel holds `47,5` mg and its newest movement is that correction

#### Scenario: Withdrawal and its reversal
- **WHEN** a signed-in user withdraws `500` mg of a vessel holding `2` g into a step of a running task, and then reverses the withdrawal
- **THEN** the vessel holds `1,5` g after the withdrawal and `2` g after the reversal, the withdrawal names the step, the reversal names the withdrawal, and reversing it again is refused

#### Scenario: Kinds of vessels
- **WHEN** the database holds the flask of a made batch of `cinnamic-acid`, a stored vessel of the same batch, the flask and a stored vessel of a made batch of `acetophenone`, which has no article, and one of a bought batch of `acetophenone`
- **THEN** their kinds are `Endprodukt`, `Endprodukt`, `Zwischenprodukt`, `Zwischenprodukt` and `Handelschemikalie`, with `flask` true on the two flasks alone

#### Scenario: A bought bottle is opened by its first withdrawal
- **WHEN** a signed-in user records a batch of `acetophenone` bought from `Sigma` with `100` g in `Chemikalienschrank 1`, then on 2026-11-20 withdraws `5` g of its vessel into a step of a running task, and on 2026-11-22 another `5` g
- **THEN** the vessel was sealed after the receipt and has the `opened_on` 2026-11-20 after both withdrawals

#### Scenario: A made vessel is never sealed
- **WHEN** a signed-in user posts the edit form of a stored vessel of a made batch with the `opened_on` 2026-11-20
- **THEN** the vessel keeps no `opened_on`

### Requirement: Batch page
`/lab/inventory/batches/<id>/` SHALL show the batch as heading; its substance, linking to its page, and the article number of the substance's article when there is one; its source; for a made batch, its journal entry linking to its notebook's page, the step that made it as its task's number and `Stufe <n>` (`Step <n>`) linking to the task's page, and its yield; for a bought batch, its supplier, the supplier's article number and the supplier's batch; its date and note; each field `–` when it has no value; its vessels, the open ones first, then by id, each as `#<id>` linking to its page, with its kind (marked `Kolben` for a flask, sorted by kind), location, amount and, at zero, the mark `aufgebraucht` (`used up`); the fillings from its vessels, newest first, each with its date, the item filled linking to its page, the count and the vessel, and the mark `storniert` (`reversed`) on a reversed one; the items holding containers of it, each linking to its page, with their count; the delivery lines naming it, current and historical, newest first, each with its date, the delivery note linking to its page, the recipient, the item and the count, the mark `nachgetragen` (`entered later`) on a line of a historical note, the mark `storniert` on a line of a current note whose deliveries are all reversed and on a line of a reversed historical note, and `teilweise storniert` (`partly reversed`) on a line of a current note with some of its deliveries reversed; and its change history. A signed-in user sees the links `Bearbeiten` (`Edit`) and `Neues Gefäß` (`New vessel`). An unknown id answers 404.

#### Scenario: Where a batch went
- **WHEN** 5 containers of an item of `CH-0012` were filled from the flask of `KL0412`, its rest was transferred into a new vessel, a note `LS-2026-117` delivered 2 of those containers, a historical note has a line of `KL0412`, and a test client requests the batch's page
- **THEN** it lists the stored vessel and then the flask, marked `aufgebraucht`; the filling of 5 linking to the item's page; the item with 3; and the line of 2 of `LS-2026-117`, linking to its page; a line of `KL0412` on a historical note shows `nachgetragen`

#### Scenario: A line partly reversed on the batch page
- **WHEN** a note collected open deliveries of 2 and 1 containers of the batch `KL0412` of one item, the delivery of 1 is reversed, and a test client requests the batch's page
- **THEN** the line of 3 shows `teilweise storniert` and not `storniert`

### Requirement: Vessel list
`/lab/inventory/vessels/` SHALL list the open vessels, of every substance, with the columns `Gefäß`, `Name`, `Art`, `Charge`, `Herkunft`, `Menge`, `Ort` and `Datum` (`Vessel`, `Name`, `Kind`, `Batch`, `Source`, `Amount`, `Location`, `Date`): `#<id>`, linking to the vessel's page; its substance's name, linking to the substance's page; its kind; its batch, linking to the batch's page; for a made batch the number of the task that made it, linking to the task's page, and for a bought one its supplier, empty when the batch names neither; its amount; its location; and its batch's date. The vessels are ordered by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id. `empty=1` adds the used-up vessels. `kind=<kind>`, one of `end-product`, `intermediate` and `commercial`, lists the vessels of that kind (including flasks of that kind); another value lists every kind. `flask=1` lists the flasks alone and combines with `kind` and `empty=1`. The page offers each kind and `Nur Kolben` (`Flasks only`) and shows those in force; a flask carries a `Kolben` (`Flask`) mark beside its kind. A signed-in user sees a link `Neue Charge` (`New batch`).

#### Scenario: Used-up vessels
- **WHEN** the database holds an open vessel and a used-up vessel, and a test client requests the vessel list with and without `empty=1`
- **THEN** it lists both with it and only the open vessel without

#### Scenario: Vessels by kind
- **WHEN** the database holds an open flask and an open stored vessel of `cinnamic-acid`, an open flask and an open stored vessel of a made batch of `acetophenone` (which has no article), a used-up flask of `acetophenone`, and an open vessel of a batch of `acetophenone` bought from `Sigma`, and a test client requests the vessel list, then `kind=end-product`, then `flask=1`, then `kind=end-product&flask=1`, then `flask=1&empty=1`, and then `kind=commercial`
- **THEN** the unfiltered list shows the five open vessels with kinds `Endprodukt` (the flask marked `Kolben`), `Zwischenprodukt` (the flask marked `Kolben`) and `Handelschemikalie` (source `Sigma`); `kind=end-product` lists both vessels of `cinnamic-acid`; `flask=1` lists the two open flasks; `kind=end-product&flask=1` lists the flask of `cinnamic-acid` alone; `flask=1&empty=1` adds the used-up flask; and `kind=commercial` lists the bought vessel alone

### Requirement: Vessel page
`/lab/inventory/vessels/<id>/` SHALL show the vessel as heading; its batch, linking to its page; its substance, linking to its page, and the article number of the substance's article when there is one; its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location and note, for a vessel of a bought batch `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`), and the mark `aufgebraucht` (`used up`) at zero; its movements in booking order, newest first, with date, booking time, kind, amount, amount after, the user's initials, note and, for a filling, the item filled, for a withdrawal, the task and step it went into, linking to the task, for a transfer, the other vessel, linking to its page, and for a reversal the movement it reverses; and its change history. A signed-in user sees the links `Korrigieren` (`Correct`), `Bearbeiten` (`Edit`) and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and beside each withdrawal not yet reversed a button `Stornieren` (`Reverse`). An unknown id answers 404.

#### Scenario: Vessel page after a filling
- **WHEN** a test client requests the page of a vessel from which 5 containers of an item were filled
- **THEN** its newest movement is that filling, linking to the item

#### Scenario: Vessel page after a transfer
- **WHEN** a test client requests the page of a flask from which an amount was transferred into a new vessel
- **THEN** its newest movement is the `transfer_out`, linking to the new vessel's page

### Requirement: Live inventory lists
All eight inventory lists—`/lab/inventory/end-products/`, `/lab/inventory/intermediates/`, `/lab/inventory/chemicals/`, `/lab/inventory/end-products/bulk/`, `/lab/inventory/end-products/articles/`, `/lab/inventory/deliveries/`, `/lab/inventory/batches/`, and `/lab/inventory/vessels/`—SHALL implement live list updates (web-app "Live lists") as main lists (web-app "Main lists"):

- Each list's filter form updates `#item-rows` in place with `morph:outerHTML` and updates its count, `#item-head`, `#item-detail` and `#filter-selected` out of band with disjoint `:morph` selectors. It uses triggers scoped exclusively to its own controls: `submit`; a single `change` clause, `change target:select` when only selects are inside `#filters`, or `change target:(select, input[type=checkbox])` when both selects and checkboxes are inside `#filters`; and `search from:#filter-q` / `input delay:200ms from:#filter-q` where present. It synchronizes with split-view row requests on `#main:replace`.
- Each list's column header links update `#item-rows` in place via HTMX with `hx-sync="#main:replace"`, and its count, `#item-head`, `#item-detail` and `#filters` out of band, keeping their `href` fallbacks.
- On `/lab/inventory/end-products/`, the header links (`#item-head`), the stock-status menu links (`#stock-entries`) and the `Reset` link in `#list-summary` use disjoint OOB targets that morph `#filters:morph`, without separately targeting their children `#filter-selected` or `#filter-hidden`, so visible filter controls stay synchronized with the applied response and URL. They keep their `href` / `method="get"` fallbacks.
- Each list's non-restore HTMX GET response sets `HX-Push-Url` to its canonical path and cleaned query. On every list the query names `sort` and `dir=desc` as web-app "Main lists" states, and the resolved `selected` (omitted when empty):
  - `/lab/inventory/end-products/`: nonempty `q`, `category`, `stock`, `container`, `place`, and `selected` naming an item ID;
  - `/lab/inventory/intermediates/`: nonempty `q`, `location`, `class`, `flask=1`, `old=1`, `selected` naming a substance key, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/lab/inventory/chemicals/`: nonempty `q`, `location`, `group`, `supplier`, `sealed=1`, `selected` naming a substance key, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/lab/inventory/end-products/bulk/`: trimmed `q`, nonempty `location`, valid `source`, `flask=1`, and `selected` naming a vessel ID;
  - `/lab/inventory/end-products/articles/`: trimmed `q`, nonempty `category`, `unnumbered=1`, and `selected` naming a substance key;
  - `/lab/inventory/deliveries/`: trimmed `q`, numeric `item`, and `selected` naming a note ID;
  - `/lab/inventory/batches/`: trimmed `q`, and `selected` naming a batch ID;
  - `/lab/inventory/vessels/`: valid `kind`, `flask=1`, `empty=1`, and `selected` naming a vessel ID.
- The details endpoints set `HX-Replace-Url` to their list URL with the active filters and `selected` naming the requested record. They are `/lab/inventory/items/<id>/detail/`, `/lab/inventory/intermediates/<key>/`, `/lab/inventory/chemicals/<key>/`, `/lab/inventory/end-products/bulk/<id>/`, `/lab/inventory/end-products/articles/<key>/`, `/lab/inventory/deliveries/<id>/detail/`, `/lab/inventory/batches/<id>/detail/`, and `/lab/inventory/vessels/<id>/detail/`. The intermediate and commercial chemical lists' substance endpoints also name the substance's first lot, and their lot endpoints, `/lab/inventory/intermediates/<key>/lots/<id>/` and `/lab/inventory/chemicals/<key>/lots/<id>/`, name `selected` and `lot` ("Lists by substance").

#### Scenario: Live filtering on category lists
- **WHEN** a test client requests `/lab/inventory/intermediates/?location=shelf-1&sealed=1&selected=missing`, `/lab/inventory/intermediates/?location=nowhere`, and `/lab/inventory/chemicals/?sealed=1&flask=1` with `HX-Request: true`
- **THEN** each page's filter form carries `hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers, `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="morph:outerHTML"`, and `hx-select-oob` naming `#category-count:morph`, `#item-head:morph`, `#item-detail:morph`, and `#filter-selected:morph`
- **AND** the first sets `HX-Push-Url` to `/lab/inventory/intermediates/?location=shelf-1&selected=<resolved>&lot=<resolved>`, dropping `sealed`; the second to `/lab/inventory/intermediates/?location=nowhere` with no `selected`; and the third to `/lab/inventory/chemicals/?sealed=1&selected=<resolved>&lot=<resolved>`, dropping `flask`

#### Scenario: Live filtering, sorting, stock status, and reset on the item list
- **WHEN** a test client requests `/lab/inventory/end-products/?category=esters&stock=bogus&sort=stock&dir=desc&q=` with `HX-Request: true`
- **THEN** `#filters`, the `#item-head` sort links, the `#stock-entries` links, and the `#list-summary` reset link carry HTMX live attributes targeting `#item-rows` with `morph:outerHTML` and `hx-sync="#main:replace"`, and `#filters` triggers on a change of its `container` and `place` selects
- **AND** the sort, stock, and Reset links' `hx-select-oob` morph `#filters:morph` without overlapping `#filter-selected` or `#filter-hidden`, and `HX-Push-Url` equals `/lab/inventory/end-products/?category=esters&sort=stock&dir=desc&selected=<resolved>`

#### Scenario: Live filtering on bulk, article, delivery, batch, and vessel lists
- **WHEN** a test client requests `/lab/inventory/end-products/bulk/?flask=1&source=bogus&q=+CH+`, `/lab/inventory/deliveries/?q=+LS+&item=abc`, `/lab/inventory/batches/?q=+B-1+&sort=bogus`, `/lab/inventory/vessels/?kind=bogus&empty=1&sort=amount`, and `/lab/inventory/end-products/articles/?q=+zimt+&category=&unnumbered=1` with `HX-Request: true`
- **THEN** each list's filter form carries scoped HTMX live attributes targeting `#item-rows` with `morph:outerHTML`, `hx-sync="#main:replace"`, and `:morph` OOB targets for its count, `#item-head`, `#item-detail` and `#filter-selected`
- **AND** their `HX-Push-Url` headers drop invalid values, trim `q`, resolve `selected`, drop the batch list's unknown `sort`, keep the vessel list's `sort=amount`, and drop the article list's empty `category`

#### Scenario: Inventory details endpoints replace the list URL
- **WHEN** a test client requests these with `HX-Request: true`:
  - `/lab/inventory/items/<id>/detail/` with `HX-Current-URL: http://testserver/lab/inventory/end-products/?category=esters&selected=999`;
  - `/lab/inventory/intermediates/<key>/?location=shelf-1`;
  - `/lab/inventory/items/<id>/detail/` with a foreign-host `HX-Current-URL`;
  - `/lab/inventory/batches/<id>/detail/` with `HX-Current-URL: http://testserver/lab/inventory/batches/?q=KL&sort=yield`;
  - `/lab/inventory/end-products/articles/<key>/` with `HX-Current-URL: http://testserver/lab/inventory/end-products/articles/?unnumbered=1&selected=nope`
- **THEN** the first sets `HX-Replace-Url` to `/lab/inventory/end-products/?category=esters&selected=<id>`, the second to `/lab/inventory/intermediates/?location=shelf-1&selected=<key>&lot=<first>`, the third to `/lab/inventory/end-products/?selected=<id>`, the fourth to `/lab/inventory/batches/?q=KL&sort=yield&selected=<id>`, and the fifth to `/lab/inventory/end-products/articles/?unnumbered=1&selected=<key>`
- **AND** all five return only `#item-detail`

### Requirement: Batch details
The batch list SHALL be a main list (web-app "Main lists") whose details of a batch, `/lab/inventory/batches/<id>/detail/`, show:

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
- **WHEN** a made batch `KL0412` of `cinnamic-acid` naming the journal entry `AE-1/9` has a stored vessel of `2` g in `Kühlschrank 2` and a used-up flask, and a test client requests the batch list with `selected` naming it
- **THEN** `#item-detail` is headed `KL0412` linking to `/lab/inventory/batches/<id>/`, names `CH-0012`, links `AE-1/9` to `/lab/journal/AE-1/`, lists the stored vessel with `Kühlschrank 2` and `2 g` and not the flask, and links `Chargenseite öffnen`

### Requirement: Vessel details
The vessel list SHALL be a main list (web-app "Main lists") whose details of a vessel, `/lab/inventory/vessels/<id>/detail/`, show:

- the vessel as heading, linking to its page;
- its batch, linking to its page;
- its substance, linking to its page, with the article number of the substance's article when there is one;
- its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location (`–` when none) and note;
- for a vessel of a bought batch, `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`);
- the mark `aufgebraucht` (`used up`) at zero;
- its five newest movements in booking order, newest first, with date, kind, amount and note, as the bulk list's details show them;
- a link `Gefäßseite öffnen` (`Open vessel page`) to the vessel's page.

For a signed-in user the details offer `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`). They open the vessel's forms in a dialog over the page (web-app "Form dialogs"), as the intermediate list's details do.

#### Scenario: Details of a vessel
- **WHEN** a bought vessel of `benzaldehyde` from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, had two withdrawals booked, and a signed-in user requests the vessel list with `selected` naming it
- **THEN** `#item-detail` is headed by the vessel linking to its page, shows `41 g`, `Kühlschrank 1` and `Angebrochen am 05.03.2026`, lists its opening and both withdrawals newest first, and offers `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog

#### Scenario: A used-up vessel
- **WHEN** a signed-in user requests the vessel list with `empty=1` and `selected` naming a used-up vessel
- **THEN** its details carry `aufgebraucht` and offer `Korrigieren` and `Bearbeiten` but neither `Entnahme` nor `Umfüllen`
