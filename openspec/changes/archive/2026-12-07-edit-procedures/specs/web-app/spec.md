## MODIFIED Requirements

### Requirement: Navigation
The application SHALL show one navigation on every page with the shell, defined once in the package `orgsyndb_web`, which alone decides its entries, their order, their grouping and the section each link stands for. An entry is a link, with a URL, or a group, a label over a list of links. A link may list the paths of its section: every path that begins with one of them lies in that section. The navigation is a `nav` labelled `Website` (`Site`), listing the groups in order, each as its label followed by a list of its links:

- `Labor` (`Lab`): `Übersicht` (`Overview`), `/lab/`; `Synthese` (`Synthesis`), `/lab/planning/`, its section `/lab/planning/` and `/lab/tasks/`; `Vorschriften` (`Procedures`), `/lab/procedures/`, its section `/lab/procedures/` and `/lab/sequences/`; `Wartung` (`Maintenance`), `/lab/maintenance/`;
- `Bestand` (`Stock`): `Endprodukte` (`End products`), `/lab/inventory/end-products/`, its section `/lab/inventory/end-products/`, `/lab/inventory/deliveries/` and `/lab/inventory/items/`; `Laborlager` (`Lab stock`), `/lab/inventory/intermediates/`, its section `/lab/inventory/intermediates/`, `/lab/inventory/chemicals/`, `/lab/inventory/batches/` and `/lab/inventory/vessels/`; `Substanzen` (`Substances`), `/lab/registry/`, its section `/lab/registry/substances/`;
- `Stammdaten` (`Master data`): the vocabularies' pages, each its own section: `Stoffklassen` (`Chemical classes`), `Bestandsgruppen` (`Inventory groups`), `Projekte` (`Projects`), `Reaktionstypen` (`Reaction types`), `Artikelkategorien` (`Article categories`), `Empfänger` (`Recipients`), `Lieferanten` (`Suppliers`) and `Lagerorte` (`Storage places`), under `/lab/registry/`, then `Laborjournale` (`Lab notebooks`), `/lab/journal/`.

The link whose URL is the page's own path carries `aria-current="page"`. Otherwise the link whose section the page lies in carries `aria-current="true"`. No other link carries `aria-current`.

#### Scenario: One navigation
- **WHEN** a test client requests every page of the application that the navigation links
- **THEN** each page's header holds one `nav` listing the three groups with their links in the stated order, and no link to `/procedures/`, `/sequences/`, `/help/` or `/lab/collection/`

#### Scenario: Current link
- **WHEN** a test client requests every page the navigation links, and a page inside the section of each link that has one
- **THEN** on each page the link to the page's own path, where there is one, carries `aria-current="page"`; otherwise the link whose section the page lies in carries `aria-current="true"`; and no other link carries `aria-current`

### Requirement: Searchable choices
Every drop-down choice among records on a lab form for entering, changing, booking or reversing data SHALL be searchable: among substances, items, batches, vessels, task steps, accounts, synthesis sequences, scope entries, lab notebook entries and the terms of a vocabulary, wherever such a form offers it; the filters of the lists and choices offered as a list of check boxes, such as the deliveries of a collection, are not drop-down choices: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the underlying `select` control submits. Choices among a few fixed values, such as a unit, a source, a status, a priority or a quarter, stay native controls; a choice between two modes that switches which of a form's fields apply, the source on `Neue Charge` and the mode on `Neues Gefäß` (end-product-inventory "Inventory forms"), is a pair of radio buttons shown as one switch rather than a field. A searchable choice that has an option chosen when its form opens starts closed, the dialog's first focus included, and opens when the user clicks it, types into it or presses the down arrow in it. A searchable choice and a native choice look like the form's text fields: the same height, type size, border and focus ring, in light and dark mode. An optional choice's labelled empty option, such as `–` or `unbekannt`, can be chosen again after another option was chosen, and then submits nothing. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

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
