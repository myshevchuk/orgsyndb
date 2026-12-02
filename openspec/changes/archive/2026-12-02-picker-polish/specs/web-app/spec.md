## MODIFIED Requirements

### Requirement: Searchable choices
With the page's script, every drop-down choice among records on a lab form for entering, changing, booking or reversing data SHALL be searchable: among substances, items, batches, vessels, task steps, accounts, synthesis sequences and the terms of a vocabulary, wherever such a form offers it; the filters of the lists and choices offered as a list of check boxes, such as the deliveries of a collection, are not drop-down choices: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the native control submits, so that every answer of the server, its errors included, is the same with or without the script, and without the script the native control shows. Choices among a few fixed values, such as a unit, a source, a status, a priority or a quarter, stay native controls. A searchable choice and a native choice look like the form's text fields: the same height, type size, border and focus ring, in light and dark mode. An optional choice's labelled empty option, such as `–` or `unbekannt`, can be chosen again after another option was chosen, and then submits nothing. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

#### Scenario: Searchable choices marked
- **WHEN** a signed-in user requests the new-item, new-batch, new-task, new-substance, new delivery note and open-delivery forms
- **THEN** the substance choices, the chemical classes, and every row's item and batch choices are marked as searchable choices, and the unit and status choices are not

#### Scenario: Native control without the script
- **WHEN** a test client requests the new delivery note form
- **THEN** each row's item choice is a `select` holding every offered item, labelled as before, and the form posts the item's id

#### Scenario: Typing narrows a choice
- **WHEN** the page's script shows a delivery note row in the dialog, the user types `zimt` into its item choice, and later `100 mg zimt`, then chooses the first option with the arrow key and Enter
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
