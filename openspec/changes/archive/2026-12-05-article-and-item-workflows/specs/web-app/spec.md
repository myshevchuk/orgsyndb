## MODIFIED Requirements

### Requirement: Substance links
Wherever the application shows a substance, the substance of an item, a batch, a vessel or a task among them, it SHALL show the substance's name (lab-registry "Substances") linking to its page, `/lab/registry/substances/<key>/`, except where a requirement links that name elsewhere, as the item list, the planning list and the bulk list do, linking an article's name to its article's page (end-product-inventory "Article page"). A form field for a substance is a choice among every substance, except where a form's spec narrows eligible substances (such as the new-article form offering only substances without an article), chosen as end-product-inventory "Inventory forms" states, that submits the substance's key; an unknown or ineligible key is an error at the field.

#### Scenario: A task's substance
- **WHEN** the demo data set is written and a test client requests `/lab/tasks/?state=all`
- **THEN** each task of `cinnamic-acid` shows `(E)-Zimtsäure` linking to `/lab/registry/substances/cinnamic-acid/`

### Requirement: Form dialogs
Every link, and every button of a form that only requests a form, on a lab page that leads a signed-in user to a form for entering, changing, booking or reversing data SHALL open that form in a modal dialog over the page, wherever it is offered: in a list, its details, a record page, the planning list, a task's steps or the open-delivery list. The forms of the accounts (sign-in, access tokens) and the admin are pages; a button that acts at once, without fields, such as a task's `Beginnen`, stays a button, and a form that is part of a page, such as a step's journal entry on the task page, stays in its page. A link inside a form shown in the dialog that leads to another state of the same form, such as a quarter of the consumption form, shows it in the same dialog. A link inside a form that opens an auxiliary form, such as `Neue Charge` on a delivery row, `Neue Substanz` on the new-article form, or `Neuer Artikel` on the new-item form, opens it in a nested modal sub-dialog over the form without discarding the underlying form's input; saving in the sub-dialog closes it and passes the saved record's details to the underlying form (adding and selecting the new option in the target choice and updating dependent choices) without reloading the background page or queuing a session message, and closing or cancelling it leaves the underlying form unchanged. A form already shown inside the nested sub-dialog does not offer another sub-dialog link. The page stays as it is behind the dialog, and the address does not change. The dialog is headed by the form's title and holds the form's fields and buttons. Each field the form always requires is marked `*`, a group of check boxes of which at least one must be checked at its legend; a field required only in some cases, such as a recipient that own use makes unnecessary or a row of a delivery note, is not marked; a form with a marked field notes `* Pflichtfeld` (`* Required field`). Marks change nothing that a form accepts or refuses. `Abbrechen` (`Cancel`), the Escape key and the dialog's close button close it and save nothing. Once a field of the form has been changed, or the form has come back with the user's input, after errors or a button that only fills it in, each of them, and a link that would show another state of the form, first asks in the dialog whether to discard the input, offering `Weiter bearbeiten` (`Keep editing`), which has the focus and which the Escape key chooses, and `Änderungen verwerfen` (`Discard changes`), which goes on; a form left unchanged closes at once. Invalid input, and a booking the application refuses, show the form again in the dialog with the errors beside their fields, listed in a summary above the fields that links each field error to its field, and save nothing; a button that only fills in the form, such as `Menge vorschlagen` (`Propose amount`), fills it in the dialog. Once the form is saved, the page shows what a reload would show, without being loaded anew, and then the dialog closes: the message naming the record shows as it does above a page, and every part of the page that the save changed, such as the record's heading, its state and actions, the rows and their order, colours and counts of a list, and the choices of its filters, shows its new state. Its scroll position and the selections and view controls a user set in it stay as they were. A main list (Main lists) selects, after the save: the record the form created, when the form creates a record of the kind the list lists (including an article on the article list, by its substance's key) and the list shows it; otherwise the record selected before, while the list still shows it; otherwise the record a reload would select; and the address names the record selected. A form may offer beside its button that saves one that saves and starts again, such as `Speichern und weitere` (`Save and add another`): saved in a dialog with it, the page shows its new state and the message as after any save, and the dialog stays open, showing the form again as it is requested without input, unchanged, so that closing it asks nothing; its first field has the focus. A form requested for a dialog that has nothing left to offer, such as the collection of a recipient whose open deliveries are gone, answers as a save does, with its message, and the dialog closes. Where a spec says where a saved form leads, it leads there as a page; saved in a dialog, it leaves the page it was opened from in place. A user who is no longer signed in when the form is requested or saved is led to the sign-in page, which leads back to the page with its address unchanged, and nothing is saved (Permissions). A form opened so keeps its URL: requested as a page, by a reload or a link opened in a new tab, it shows as a complete page that posts as a page and leads where it led before (Scripts).

#### Scenario: The form alone for a dialog
- **WHEN** a signed-in user's page requests the filling form of an item for a dialog, and requests the same URL as a page
- **THEN** the first answer holds the form headed by its title and no page header or navigation, and the second is the complete form page

#### Scenario: Every form answers for a dialog
- **WHEN** a signed-in user's page requests for a dialog the forms for a new task and a task's edit, a new substance and a substance's edit, a new term and a term's edit in each of the four vocabularies, a new lab notebook and a notebook's edit, a new article and an article's edit, a new item, a new batch, a batch from a task's step and a batch's edit, a new vessel of a batch, a new delivery note, open deliveries with two items given as `item`, the collection of a recipient with open deliveries, a delivery note's edit and the reversal of a historical note
- **THEN** each answer holds the form alone, headed by its title, posting into the dialog, and the same URLs requested as pages are complete pages

#### Scenario: Form links open a dialog
- **WHEN** a signed-in user requests: the task list with a task selected, and the page of a running task whose last step can record a batch and is offered an open vessel; the planning list with an article offered `Abfüllen <size>`, one offered `Synthese planen` and one offered `Synthese planen über <sequence>`; the substance list with a substance selected, a substance's page and each vocabulary's page; the lab notebook list and a notebook's page; the item list with an item selected, the article list with an article without a number selected, the batch, bulk, vessel, intermediate and commercial chemical lists each with a record selected, and the pages of an article, an item, a batch and an open vessel; the delivery list with a note selected, a historical note's page and the open-delivery list with a recipient
- **THEN** every link among them to a form for entering, changing, booking or reversing data, among them `Neuer Artikel`, `Charge erfassen`, the step's withdrawal links, `Abfüllen <size>`, both `Synthese planen` links, `Abgabe buchen`, `Abgabe ohne Lieferschein` and `Lieferschein erstellen`, and the item list's form of `Auswahl abgeben`, opens it in a dialog; none leads to an account's form so

#### Scenario: Errors stay in the dialog
- **WHEN** a signed-in user's page posts the count correction of an item for a dialog with a count that is not a number
- **THEN** the answer is the form alone with the error at the count and a summary above the fields linking to the count, and the item's count is unchanged

#### Scenario: Errors of a task form in the dialog
- **WHEN** a signed-in user's page posts the new-task form for a dialog with the substance `no-such-substance`
- **THEN** the answer is the form alone with the error at the substance and a summary linking to it, and no task is created

#### Scenario: Required fields marked
- **WHEN** a signed-in user's page requests for a dialog the filling form of an item, the new-substance form and the open-delivery form
- **THEN** the labels of the filling's count, date and vessel carry `*` and its note's does not; the substance form marks its name, its inventory group and its chemical classes; the open-delivery form marks none of its rows' fields and not the recipient; and each form with a mark notes `* Pflichtfeld`

#### Scenario: Closing a changed form asks first
- **WHEN** the page's script shows a form in the dialog, the user changes a field and presses `Abbrechen`, then `Weiter bearbeiten`, then presses Escape, then Escape again, then the close button and `Änderungen verwerfen`
- **THEN** the dialog asks after `Abbrechen`, stays open with the input after `Weiter bearbeiten`, asks after the first Escape and keeps editing after the second, and closes after `Änderungen verwerfen`, saving nothing

#### Scenario: Closing an unchanged form
- **WHEN** the page's script shows a form in the dialog and the user presses Escape without changing a field
- **THEN** the dialog closes without asking

#### Scenario: Another quarter of a changed form
- **WHEN** the page's script shows an item's consumption form in the dialog, the user changes its count and follows the link of another quarter
- **THEN** the dialog asks first, and shows the other quarter's form only after `Änderungen verwerfen`

#### Scenario: Saved in a dialog
- **WHEN** a signed-in user's page posts a valid count correction of an item for a dialog
- **THEN** the count is corrected, the answer shows nothing in the dialog and tells the page that the item was saved, and the next page the user requests shows the message `Bestand von <item> korrigiert.`

#### Scenario: A task saved in a dialog
- **WHEN** a signed-in user's page posts a valid edit of a task for a dialog
- **THEN** the task is saved, the answer shows nothing in the dialog and tells the page that it was saved, and the next page the user requests shows the message `Aufgabe <number> gespeichert.`

#### Scenario: Open deliveries saved in a dialog
- **WHEN** a signed-in user's page posts valid open deliveries for a dialog
- **THEN** they are booked, the answer shows nothing in the dialog and tells the page that they were saved

#### Scenario: Nothing left to collect
- **WHEN** a signed-in user's page requests for a dialog the collection of a recipient without open deliveries
- **THEN** the answer shows nothing in the dialog, tells the page to refresh, and the next page shows the message the page answer gives

#### Scenario: A created record named for its list
- **WHEN** a signed-in user's page posts for a dialog a valid new task, a new substance, a new batch, a new article, a new item and a new delivery note
- **THEN** each answer tells the page the record was created, naming the selection of the task list by the task's number, of the substance list and article list by the substance's key, and of the batch, item and delivery lists by the record's id

#### Scenario: Main lists name the records they list
- **WHEN** a test client requests the item list, the article list, the batch list, the delivery list, the task list and the substance list
- **THEN** each list's master–detail element names the kind of record it lists, as the answer to a created record names it, and the planning list and the other lists name none of those kinds

#### Scenario: The created record selected
- **WHEN** the page's script shows the task list with a task selected, the user creates a task in the dialog, then sets the filter `state` to `running`, selects a running task and creates another
- **THEN** after the first save the list selects the new, planned task and the address names it, and after the second, whose task the list does not show, the running task selected before stays selected

#### Scenario: Signed out meanwhile
- **WHEN** the page `/lab/inventory/end-products/?q=CH&selected=3`, without a signed-in user, requests an item's filling form for a dialog, and posts it
- **THEN** each answer leads the page to `/lab/accounts/login/` with `next` the page's whole address, and nothing is booked

#### Scenario: The form page posts as a page
- **WHEN** a signed-in user requests the filling form of an item, the new-task form and the new-notebook form as pages, and posts each validly
- **THEN** each form posts to its URL without htmx, and the posts redirect to the item's page, the task's page and the notebook's page

#### Scenario: Refreshed parts come from the page
- **WHEN** a signed-in user requests the item list, the article list, an item's page, and the pages of a task, a substance, a batch, an open vessel, a delivery note and a lab notebook, the lab notebook list and a vocabulary's page
- **THEN** the item list marks as refreshed parts its count, its summary, its stock filter, its table body and its details, the article list its category filter among its parts, and each of the other pages a part holding its heading, its state, its actions and everything below them, with a stable `id`, present also when the page lists nothing

#### Scenario: Saved and started again in a dialog
- **WHEN** the page's script shows the new delivery note form in a dialog over the delivery list, and the user books a note with `Speichern und weitere`, then presses Escape
- **THEN** after the save the list shows the new note, selected, and the message, and the dialog shows the fresh form with its defaults (including the next suggested number) and its first field focused; Escape closes it without asking

#### Scenario: Auxiliary form in a sub-dialog
- **WHEN** a signed-in user's page requests `/lab/inventory/batches/new/?substance=cinnamic-acid` targeting the sub-dialog and posts a valid batch there
- **THEN** the form targets the sub-dialog with distinct field IDs, saving answers `204 No Content` with `lab-saved` naming the batch's ID, label and substance, and no session message is queued

#### Scenario: Inline sub-dialog updates target choice
- **WHEN** a signed-in user opens `Neues Gebinde` in a dialog, follows `Neuer Artikel` to open `/lab/inventory/end-products/new-article/` in the sub-dialog, and saves a new article for a substance
- **THEN** the new-article form inside the sub-dialog omits `Neue Substanz`, saving closes the sub-dialog without queuing a session message, appends and selects the new article in the item form's `article` choice with `data-substance` preserved in Tom Select, and narrows the item form's `batch` choice to that substance
