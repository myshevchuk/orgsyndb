## MODIFIED Requirements

### Requirement: Form dialogs
Every link, and every button of a form that only requests a form, on a lab page that leads a signed-in user to a form for entering, changing, booking or reversing data SHALL open that form in a modal dialog over the page, wherever it is offered: in a list, its details, a record page, the planning list, a task's steps or the open-delivery list. The forms of the accounts (sign-in, access tokens) and the admin are pages; a button that acts at once, without fields, such as a task's `Beginnen`, stays a button, and a form that is part of a page, such as a step's journal entry on the task page, stays in its page. A link inside a form shown in the dialog that leads to another state of the same form, such as a quarter of the consumption form or a recipient's collection on the new delivery note form, or from a form with nothing to enter to the form that books it, such as `Abgabe buchen` where no open delivery is left to collect, shows it in the same dialog. A link inside a form that opens an auxiliary form, such as `Neue Charge` on a delivery row, `Neue Substanz` on the new-article form, or `Neuer Artikel` on the new-item form, opens it in a nested modal sub-dialog over the form without discarding the underlying form's input; saving in the sub-dialog closes it and passes the saved record's details to the underlying form (adding and selecting the new option in the target choice and updating dependent choices) without reloading the background page or queuing a session message, and closing or cancelling it leaves the underlying form unchanged. A form already shown inside the nested sub-dialog does not offer another sub-dialog link. The page stays as it is behind the dialog, and the address does not change. The dialog is headed by the form's title and holds the form's fields and buttons. Each field the form always requires is marked `*`, a group of check boxes of which at least one must be checked at its legend; a field required only in some cases, such as a recipient that own use makes unnecessary or a row of a delivery note, is not marked; a form with a marked field notes `* Pflichtfeld` (`* Required field`). Marks change nothing that a form accepts or refuses. `Abbrechen` (`Cancel`), the Escape key and the dialog's close button close it and save nothing. Once a field of the form has been changed, or the form has come back with the user's input, after errors or a button that only fills it in, each of them, and a link that would show another state of the form, first asks in the dialog whether to discard the input, offering `Weiter bearbeiten` (`Keep editing`), which has the focus and which the Escape key chooses, and `Änderungen verwerfen` (`Discard changes`), which goes on; a form left unchanged closes at once. Invalid input, and a booking the application refuses, show the form again in the dialog with the errors beside their fields, listed in a summary above the fields that links each field error to its field, and save nothing; a button that only fills in the form, such as `Menge vorschlagen` (`Propose amount`), fills it in the dialog. Once the form is saved, the page shows what a reload would show, without being loaded anew, and then the dialog closes: the message naming the record shows as it does above a page, and every part of the page that the save changed, such as the record's heading, its state and actions, the rows and their order, colours and counts of a list, and the choices of its filters, shows its new state. Its scroll position and the selections and view controls a user set in it stay as they were. A main list (Main lists) selects, after the save: the record the form created, when the form creates a record of the kind the list lists (including an article on the article list, by its substance's key) and the list shows it; otherwise the record selected before, while the list still shows it; otherwise the record a reload would select; and the address names the record selected; when the selected record's row lies outside the list's visible rows, the list scrolls it into view, leaving the page's scroll position as it was. A form may offer beside its button that saves one that saves and starts again, such as `Speichern und weitere` (`Save and add another`): saved in a dialog with it, the page shows its new state and the message as after any save, and the dialog stays open, showing the form again as it is requested without input, unchanged, so that closing it asks nothing; its first field has the focus. Where a spec says where a saved form leads, it leads there as a page; saved in a dialog, it leaves the page it was opened from in place. A user who is no longer signed in when a form is requested from a page is led to the sign-in page, which leads back to the page with its address unchanged (Permissions); one requested from inside a dialog, a nested sub-dialog's form, leaves the dialog with its form and input and shows the notice `Sitzung abgelaufen` described below. A form saved in the dialog by a user who is no longer signed in saves nothing: the dialog keeps the form with its input and shows at its top, above the fields, the notice `Sitzung abgelaufen` (`Session expired`), saying that the input is kept, with a link `In neuem Tab anmelden` (`Sign in in a new tab`) that opens the sign-in page in a new tab; once the user has signed in there, saving the form again in the dialog saves it, the dialog sending the security token the new sign-in issued. The same holds in a nested sub-dialog. A save in the dialog that gets an answer the form cannot show, such as a server error, or no answer within 30 seconds, likewise keeps the form with its input and shows at the dialog's top the notice `Speichern fehlgeschlagen` (`Saving failed`), saying that the input is kept; the page is not reloaded. Either notice leaves the form changed, so closing it asks first, and goes once the form is saved or shown again. A form opened so keeps its URL: requested as a page, by a reload or a link opened in a new tab, it shows as a complete page that posts as a page and leads where it led before (Scripts).

#### Scenario: The form alone for a dialog
- **WHEN** a signed-in user's page requests the filling form of an item for a dialog, and requests the same URL as a page
- **THEN** the first answer holds the form headed by its title and no page header or navigation, and the second is the complete form page

#### Scenario: Every form answers for a dialog
- **WHEN** a signed-in user's page requests for a dialog the forms for a new task and a task's edit, a new substance and a substance's edit, a new term and a term's edit in each of the four vocabularies, a new lab notebook and a notebook's edit, a new article and an article's edit, a new item, a new batch, a batch from a task's step and a batch's edit, a new vessel of a batch, a historical delivery note, open deliveries with two items given as `item`, a new delivery note for a recipient with open deliveries, a delivery note's edit and the reversal of a historical note
- **THEN** each answer holds the form alone, headed by its title, posting into the dialog, and the same URLs requested as pages are complete pages

#### Scenario: Form links open a dialog
- **WHEN** a signed-in user requests: the task list with a task selected, and the page of a running task whose last step can record a batch and is offered an open vessel; the planning list with an article offered `Abfüllen <size>`, one offered `Synthese planen` and one offered `Synthese planen über <sequence>`; the substance list with a substance selected, a substance's page and each vocabulary's page; the lab notebook list and a notebook's page; the item list with an item selected, the article list with an article without a number selected, the batch, bulk, vessel, intermediate and commercial chemical lists each with a record selected, and the pages of an article, an item, a batch and an open vessel; the delivery list with a note selected, a historical note's page, the open-delivery list with a recipient and the maintenance page
- **THEN** every link among them to a form for entering, changing, booking or reversing data, among them `Neuer Artikel`, `Charge erfassen`, the step's withdrawal links, `Abfüllen <size>`, both `Synthese planen` links, `Abgabe buchen`, `Lieferschein erstellen` and `Historischer Lieferschein`, and the item list's form of `Auswahl abgeben`, opens it in a dialog; none leads to an account's form so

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

#### Scenario: Nothing to collect in a dialog
- **WHEN** no open delivery exists, the page's script shows the new delivery note form in a dialog over the delivery list, and the user follows `Abgabe buchen`
- **THEN** the dialog shows the open-delivery form, and the page behind it stays as it was

#### Scenario: A created record named for its list
- **WHEN** a signed-in user's page posts for a dialog a valid new task, a new substance, a new batch, a new article, a new item and a historical delivery note
- **THEN** each answer tells the page the record was created, naming the selection of the task list by the task's number, of the substance list and article list by the substance's key, and of the batch, item and delivery lists by the record's id

#### Scenario: Main lists name the records they list
- **WHEN** a test client requests the item list, the article list, the batch list, the delivery list, the task list and the substance list
- **THEN** each list's master–detail element names the kind of record it lists, as the answer to a created record names it, and the planning list and the other lists name none of those kinds

#### Scenario: The created record selected
- **WHEN** the page's script shows the task list with a task selected, the user creates a task in the dialog, then sets the filter `state` to `running`, selects a running task and creates another
- **THEN** after the first save the list selects the new, planned task and the address names it, and after the second, whose task the list does not show, the running task selected before stays selected

#### Scenario: Signed out meanwhile
- **WHEN** the page `/lab/inventory/end-products/?q=CH&selected=3`, without a signed-in user, requests an item's filling form for a dialog
- **THEN** the answer leads the page to `/lab/accounts/login/` with `next` the page's whole address

#### Scenario: Signed out before saving
- **WHEN** a dialog shows an item's filling form with a count entered, the user's session ends, and the form is saved; then the user signs in in another tab and saves the form again
- **THEN** the first save books nothing, the page stays, and the dialog keeps the count and shows `Sitzung abgelaufen` with `In neuem Tab anmelden` opening the sign-in page in a new tab; the second save books the filling and closes the dialog

#### Scenario: Signed out before opening a sub-dialog
- **WHEN** a dialog shows the new-article form with a category chosen, the user's session ends, and `Neue Substanz` is chosen
- **THEN** no sub-dialog opens, the page stays, and the dialog keeps the category and shows `Sitzung abgelaufen`

#### Scenario: A save that fails
- **WHEN** a dialog's save of a batch's edit gets a server error, another fails to reach the server, and a third gets no answer within 30 seconds
- **THEN** each keeps the form with its input in the dialog and shows `Speichern fehlgeschlagen` at its top, the page is not reloaded, and closing the dialog asks whether to discard the input

#### Scenario: The form page posts as a page
- **WHEN** a signed-in user requests the filling form of an item, the new-task form and the new-notebook form as pages, and posts each validly
- **THEN** each form posts to its URL without htmx, and the posts redirect to the item's page, the task's page and the notebook's page

#### Scenario: Refreshed parts come from the page
- **WHEN** a signed-in user requests the item list, the article list, an item's page, and the pages of a task, a substance, a batch, an open vessel, a delivery note and a lab notebook, the lab notebook list and a vocabulary's page
- **THEN** the item list marks as refreshed parts its count, its summary, its stock filter, its table body and its details, the article list its category filter among its parts, and each of the other pages a part holding its heading, its state, its actions and everything below them, with a stable `id`, present also when the page lists nothing

#### Scenario: Saved and started again in a dialog
- **WHEN** the page's script shows the open-delivery form in a dialog over the open-delivery list, and the user books a delivery to a recipient with `Speichern und weitere`, then presses Escape
- **THEN** after the save the list shows the new delivery under its recipient, and the message, and the dialog shows the fresh form with its defaults and its first field focused; Escape closes it without asking

#### Scenario: Auxiliary form in a sub-dialog
- **WHEN** a signed-in user's page requests `/lab/inventory/batches/new/?substance=cinnamic-acid` targeting the sub-dialog and posts a valid batch there
- **THEN** the form targets the sub-dialog with distinct field IDs, saving answers `204 No Content` with `lab-saved` naming the batch's ID, label and substance, and no session message is queued

#### Scenario: Inline sub-dialog updates target choice
- **WHEN** a signed-in user opens `Neues Gebinde` in a dialog, follows `Neuer Artikel` to open `/lab/inventory/end-products/new-article/` in the sub-dialog, and saves a new article for a substance
- **THEN** the new-article form inside the sub-dialog omits `Neue Substanz`, saving closes the sub-dialog without queuing a session message, appends and selects the new article in the item form's `article` choice with `data-substance` preserved in Tom Select, and narrows the item form's `batch` choice to that substance

#### Scenario: The selected record brought into view
- **WHEN** the batch list shows more batches than fit its visible rows, and a signed-in user saves `Neue Charge` in a dialog for a batch whose row falls below them
- **THEN** the list selects the new batch and scrolls its row into view, and the page's scroll position is unchanged

### Requirement: Permissions
Pages that show data SHALL need no sign-in. Every page and action that changes data needs a signed-in user: a request without one, GET or POST, redirects to the sign-in page with `next` set to the requested path and changes nothing; a request for a form in a dialog leads the page it was made from to the sign-in page instead, with `next` set to that page's address, and a form saved in a dialog, or a sub-dialog's form requested from one, changes nothing and keeps the dialog with its input (Form dialogs). The exceptions are the manifest path, which the builder signs with a service token (collection-import "Manifest"); the ID path, which needs an account's access token, a signed-in session not being enough (collection-import "Issued IDs"); and the OpenID provider's token and user-info paths, which authenticate the client or the token they are given (OpenID provider); none of these redirects. The admin needs staff status. The views offer no deletion, except that a user revokes their own access tokens (Access tokens); staff delete in the admin.

#### Scenario: Form without sign-in
- **WHEN** a test client that is not signed in requests and posts `/lab/tasks/new/`
- **THEN** both redirect to `/lab/accounts/login/?next=/lab/tasks/new/` and no task exists

### Requirement: Searchable choices
Every drop-down choice among records on a lab form for entering, changing, booking or reversing data SHALL be searchable: among substances, items, batches, vessels, task steps, accounts, synthesis sequences and the terms of a vocabulary, wherever such a form offers it; the filters of the lists and choices offered as a list of check boxes, such as the deliveries of a collection, are not drop-down choices: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the underlying `select` control submits. Choices among a few fixed values, such as a unit, a source, a status, a priority or a quarter, stay native controls; a choice between two modes that switches which of a form's fields apply, the source on `Neue Charge` and the mode on `Neues Gefäß` (end-product-inventory "Inventory forms"), is a pair of radio buttons shown as one switch rather than a field. A searchable choice that has an option chosen when its form opens starts closed, the dialog's first focus included, and opens when the user clicks it, types into it or presses the down arrow in it. A searchable choice and a native choice look like the form's text fields: the same height, type size, border and focus ring, in light and dark mode. An optional choice's labelled empty option, such as `–` or `unbekannt`, can be chosen again after another option was chosen, and then submits nothing. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

#### Scenario: Searchable choices marked
- **WHEN** a signed-in user requests the new-item, new-batch, new-task, new-substance, historical delivery note and open-delivery forms
- **THEN** the substance choices, the chemical classes, and every row's item and batch choices are marked as searchable choices, and the unit and status choices are not

#### Scenario: Underlying select submits item ids
- **WHEN** a test client requests the historical delivery note form
- **THEN** each row's item choice is a `select` holding every offered item, labelled as before, and the form posts the item's id

#### Scenario: Typing narrows a choice
- **WHEN** the page's script shows a delivery row in the dialog, the user types `zimt` into its item choice, and later `100 mg zimt`, then chooses the first option with the arrow key and Enter
- **THEN** after `zimt` the list offers the items whose label contains `zimt`, in their native order, after `100 mg zimt` none whose label does not contain that text, the row's native item choice holds the chosen item's id, and the row's batches narrow to that item's substance while the other rows' stay as they were

#### Scenario: Escape in a changed dialog
- **WHEN** the page's script shows a changed form in the dialog, the user opens a searchable choice and presses Escape, then Escape again
- **THEN** the first Escape closes the list and the dialog stays open without asking, and the second asks whether to discard the input

#### Scenario: Escape in an unchanged dialog
- **WHEN** the page's script shows an unchanged form in the dialog, the user opens a searchable choice, types a search, and presses Escape twice
- **THEN** the first Escape closes the list, and the second closes the dialog without asking

#### Scenario: Every choice among records searchable
- **WHEN** a signed-in user requests the new-task form, the new-notebook form, the new-substance form and a substance's edit form, the new-term form of the chemical classes, the new-batch form, an item's filling and correction forms and a vessel's withdrawal and transfer forms
- **THEN** the assignee, the sequence, the notebook's owner, the inventory group, the term's parent, the filling's vessel, the correction's batch, the withdrawal's task step and the transfer's target vessel are marked as searchable choices, and the task's priority, the batch's source and the units are not

#### Scenario: A chosen picker starts closed
- **WHEN** a signed-in user opens `Neues Gebinde` from an article's page, its article chosen, and then clicks the article choice
- **THEN** the choice shows the article with its list closed when the dialog opens, and its list opens on the click
