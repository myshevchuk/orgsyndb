## MODIFIED Requirements

### Requirement: Searchable choices
Every drop-down choice among records on a lab form for entering, changing, booking or reversing data SHALL be searchable: among substances, items, batches, vessels, task steps, accounts, synthesis sequences, scope entries, lab notebook entries and the terms of a vocabulary, wherever such a form offers it; the filters of the lists and choices offered as a list of check boxes, such as the deliveries of a collection, are not drop-down choices: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the underlying `select` control submits. Choices among a few fixed values, such as a unit, a source, a status, a priority or a quarter, stay native controls; a choice between two modes that switches which of a form's fields apply, the source on `Neue Charge` and the mode on `Neues Gefäß` (end-product-inventory "Inventory forms"), is a pair of radio buttons shown as one switch rather than a field. A searchable choice starts closed when its form opens, with its search text empty, whether or not it has an option chosen, the dialog's first focus included, and opens when the user clicks it, types into it or presses the down arrow in it. A searchable choice and a native choice look like the form's text fields: the same height, type size, border and focus ring, in light and dark mode. An optional choice's labelled empty option, such as `–` or `unbekannt`, can be chosen again after another option was chosen, and then submits nothing. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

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
- **WHEN** a signed-in user selects an item of `(E)-Cinnamic acid` in the item list, opens `Neues Gebinde`, and then clicks the article choice
- **THEN** the choice shows the article with its list closed when the dialog opens, and its list opens on the click

#### Scenario: An empty picker starts closed
- **WHEN** a signed-in user opens `Neue Aufgabe` from the task list, and then presses the down arrow in its substance choice
- **THEN** the substance choice has the focus with its list closed and its search text empty when the dialog opens, and its list opens on the down arrow

## ADDED Requirements

### Requirement: Choices set by the opener
A lab form for creating a record whose query fills in a choice among records, such as `?article=<id>` on the new-item form, `?substance=<id>` on the new-batch and new-task forms or `?sequence=<ID>` on the new-task form, SHALL fix that choice when the query also names `fixed=1` and the value names a record the choice offers. A fixed choice is not shown, and neither is a sub-dialog link beside it, whatever the form's own requirement offers there; the form names the record under its heading; and the form saves that record whatever its input posts, after errors and after `Speichern und weitere` too. Choices that depend on a fixed choice offer what it allows, such as the new-item form's batches those of the fixed article's substance. A value that names no record the choice offers fixes nothing, and the form fills it in as its own requirement says. Without `fixed=1` the query fills in the choice, which the user may change.

Every link on a record's page, and in a record's details on a main list, that opens a creation form filled in with that record, or with its substance or article, carries `fixed=1`: `Synthese planen` (task-tracker "Planning a task from a record", production-planning "Planning list"), `Neues Gebinde` of an article (end-product-inventory "Article page", "Article list"), `Neue Charge` and `Wareneingang` in the details of the lists by substance (end-product-inventory "Lists by substance") and `Neue Charge` on an item's page. A link inside a form, such as `Neue Charge` on a delivery row, and `Abgabe buchen` of an item, whose form takes more rows, fill in without fixing.

A main list's button that opens a creation form for records related to its rows, `Neues Gebinde` on the item list, `Neue Charge` on the batch list and `Neue Charge` and `Wareneingang` on the lists by substance, opens the form filled in, without fixing, with the selected row's article or substance: the selected item's article, the selected batch's substance or the selected substance, when the list shows a selected row; otherwise it opens the form as its link names it. Every other button that opens a creation form, such as `Neuer Artikel` on the article list or `Neue Aufgabe` on the task list, opens it without the selection.

#### Scenario: A substance fixed from its page
- **WHEN** a signed-in user requests `/tasks/new/?substance=<id>&fixed=1`, `<id>` the ID of `(E)-Cinnamic acid`, and posts it with another substance's ID as `substance`
- **THEN** the form shows no substance choice and no `Neue Substanz`, names `(E)-Zimtsäure` under its heading, and the saved task's substance is `(E)-Cinnamic acid`

#### Scenario: An article fixed
- **WHEN** a signed-in user requests `/inventory/end-products/new/?article=<id>&fixed=1`, `<id>` the ID of an article's substance
- **THEN** the form shows no article choice and no `Neuer Artikel`, names the article under its heading, and offers only the batches of the article's substance

#### Scenario: An unknown record fixes nothing
- **WHEN** a signed-in user requests `/inventory/end-products/new/?article=0&fixed=1`
- **THEN** the form shows the article choice with nothing chosen and `Neuer Artikel`

#### Scenario: Filled in without fixing
- **WHEN** a signed-in user requests `/inventory/end-products/new/?article=<id>`
- **THEN** the form shows the article choice with that article chosen, and `Neuer Artikel`

#### Scenario: The selection fills in a list's button
- **WHEN** a signed-in user selects an item of `(E)-Cinnamic acid` in the item list and opens `Neues Gebinde`, and then filters the list so that it shows no row and opens `Neues Gebinde` again
- **THEN** the first dialog's article choice holds the article of `(E)-Cinnamic acid` and may be changed, and the second's is empty

#### Scenario: The article list's button opens empty
- **WHEN** a signed-in user selects an article in the article list and opens `Neuer Artikel`
- **THEN** the dialog's substance choice is empty
