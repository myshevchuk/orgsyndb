## MODIFIED Requirements

### Requirement: Page shell
Every page but the admin's, the authorization endpoint's error page and the summary's SHALL link, from `/lab/static/site/`, the site's own `tokens.css`, `base.css`, `screen.css` with `media="screen"` and `print.css` with `media="print"`, all collected from `site/assets/css/` of the same checkout, then `/lab/static/tom-select/tom-select.css`, and then `/lab/static/lab.css`, and load htmx, idiomorph, Stimulus, Tom Select, and then `/lab/static/lab.js`, all with `defer` (Scripts). Its `header.site-header` holds the site's shell, read from `site/hugo.toml` and `site/i18n/` of the same checkout: the site title linking to `/`; the site's search form as the site's pages other than the catalogues have it (site-theme "Page shell"); and the navigation, with every entry of the menu, those under `/lab/` included (site-theme "Navigation"). The header also shows the signed-in user's initials and a sign-out button, or a link `Anmelden` (`Sign in`). A message confirming a saved change shows above the content. The admin keeps Django's own pages and scripts, and the authorization endpoint (OpenID provider) answers a request it refuses with the OAuth toolkit's own error page. The summary, `/lab/summary/`, links the same six stylesheets, but no header, navigation or message; its `base` element sends its links to the top window, and it answers with `X-Frame-Options: SAMEORIGIN`, so that a page of the same host may frame it.

#### Scenario: Shell
- **WHEN** a test client requests `/lab/tasks/` signed in as `KL` and once not signed in
- **THEN** both pages link the six stylesheets in that order, hold the site title, the site's search form and the navigation as site-theme "Navigation" states them for a build with the lab application's views, the first shows `KL` and a sign-out form and the second a link to the sign-in page

#### Scenario: Current link on the application's pages
- **WHEN** a test client requests every page of the application that the menu links, and a page inside the section of each
- **THEN** each page's navigation marks its links as site-theme "Navigation" states

#### Scenario: A summary to frame
- **WHEN** a test client requests `/lab/summary/` and `/lab/tasks/`
- **THEN** the first links the six stylesheets, has a `base` with `target="_top"` and no `header` element, and answers with `X-Frame-Options: SAMEORIGIN`; the second answers with `X-Frame-Options: DENY`

#### Scenario: Scripts on every page
- **WHEN** a test client requests the item list, an item's page and `/lab/planning/`
- **THEN** each loads `/lab/static/htmx/htmx.min.js`, `/lab/static/idiomorph/idiomorph-ext.min.js`, `/lab/static/stimulus/stimulus.umd.js`, and then `/lab/static/lab.js`, all with `defer`

### Requirement: Substance links
Wherever the application shows a substance, the substance of an item, a batch, a vessel or a task among them, it SHALL show the substance's name (lab-registry "Substances") linking to its page, `/lab/registry/substances/<key>/`, except where a requirement links that name elsewhere, as the item list, the planning list and the bulk list do, linking an article's name to its article's page (end-product-inventory "Article page"). A form field for a substance is a choice among every substance, chosen as end-product-inventory "Inventory forms" states, that submits the substance's key; an unknown key is an error at the field.

#### Scenario: A task's substance
- **WHEN** the demo data set is written and a test client requests `/lab/tasks/?state=all`
- **THEN** each task of `cinnamic-acid` shows `(E)-Zimtsäure` linking to `/lab/registry/substances/cinnamic-acid/`

### Requirement: Form dialogs
With the page's script, every link, and every button of a form that only requests a form, on a lab page that leads a signed-in user to a form for entering, changing, booking or reversing data SHALL open that form in a modal dialog over the page, wherever it is offered: in a list, its details, a record page, the planning list, a task's steps or the open-delivery list. The forms of the accounts (sign-in, access tokens) and the admin are pages; a button that acts at once, without fields, such as a task's `Beginnen`, stays a button, and a form that is part of a page, such as a step's journal entry on the task page, stays in its page. A link inside a form shown in the dialog that leads to another state of the same form, such as a quarter of the consumption form, shows it in the same dialog. The page stays as it is behind the dialog, and the address does not change. The dialog is headed by the form's title and holds the form's fields and buttons. Each field the form always requires is marked `*`, a group of check boxes of which at least one must be checked at its legend; a field required only in some cases, such as a recipient that own use makes unnecessary or a row of a delivery note, is not marked; a form with a marked field notes `* Pflichtfeld` (`* Required field`). Marks change nothing that a form accepts or refuses. `Abbrechen` (`Cancel`), the Escape key and the dialog's close button close it and save nothing. Once a field of the form has been changed, or the form has come back with the user's input, after errors or a button that only fills it in, each of them, and a link that would show another state of the form, first asks in the dialog whether to discard the input, offering `Weiter bearbeiten` (`Keep editing`), which has the focus and which the Escape key chooses, and `Änderungen verwerfen` (`Discard changes`), which goes on; a form left unchanged closes at once. Invalid input, and a booking the application refuses, show the form again in the dialog with the errors beside their fields, listed in a summary above the fields that links each field error to its field, and save nothing; a button that only fills in the form, such as `Menge vorschlagen` (`Propose amount`), fills it in the dialog. Once the form is saved, the page shows what a reload would show, without being loaded anew, and then the dialog closes: the message naming the record shows as it does above a page, and every part of the page that the save changed, such as the record's heading, its state and actions, the rows and their order, colours and counts of a list, and the choices of its filters, shows its new state. Its scroll position and the selections and view controls a user set in it stay as they were. A main list (Main lists) selects, after the save: the record the form created, when the form creates a record of the kind the list lists and the list shows it; otherwise the record selected before, while the list still shows it; otherwise the record a reload would select; and the address names the record selected. A record made along with another, such as the article of a new item, is not a record the form created. A form requested for a dialog that has nothing left to offer, such as the collection of a recipient whose open deliveries are gone, answers as a save does, with its message, and the dialog closes. Where a spec says where a saved form leads, it leads there as a page; saved in a dialog, it leaves the page it was opened from in place. A user who is no longer signed in when the form is requested or saved is led to the sign-in page, which leads back to the page with its address unchanged, and nothing is saved (Permissions). A form opened so keeps its URL: requested as a page, by a reload, a link opened in a new tab or without the script, it shows as a complete page that posts as a page and leads where it led before (Scripts).

#### Scenario: The form alone for a dialog
- **WHEN** a signed-in user's page requests the filling form of an item for a dialog, and requests the same URL as a page
- **THEN** the first answer holds the form headed by its title and no page header or navigation, and the second is the complete form page

#### Scenario: Every form answers for a dialog
- **WHEN** a signed-in user's page requests for a dialog the forms for a new task and a task's edit, a new substance and a substance's edit, a new term and a term's edit in each of the four vocabularies, a new lab notebook and a notebook's edit, a new item, a new batch, a batch from a task's step and a batch's edit, a new vessel of a batch, a new delivery note, open deliveries with two items given as `item`, the collection of a recipient with open deliveries, a delivery note's edit and the reversal of a historical note
- **THEN** each answer holds the form alone, headed by its title, posting into the dialog, and the same URLs requested as pages are complete pages

#### Scenario: Form links open a dialog
- **WHEN** a signed-in user requests: the task list with a task selected, and the page of a running task whose last step can record a batch and is offered an open vessel; the planning list with an article offered `Abfüllen <size>`, one offered `Synthese planen` and one offered `Synthese planen über <sequence>`; the substance list with a substance selected, a substance's page and each vocabulary's page; the lab notebook list and a notebook's page; the item list with an item selected, the article list with an article without a number selected, the batch, bulk, vessel, intermediate and commercial chemical lists each with a record selected, and the pages of an item, a batch and an open vessel; the delivery list with a note selected, a historical note's page and the open-delivery list with a recipient
- **THEN** every link among them to a form for entering, changing, booking or reversing data, among them `Charge erfassen`, the step's withdrawal links, `Abfüllen <size>`, both `Synthese planen` links, `Abgabe buchen`, `Abgabe ohne Lieferschein` and `Lieferschein erstellen`, and the item list's form of `Auswahl abgeben`, opens it in a dialog; none leads to an account's form so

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
- **WHEN** a signed-in user's page posts for a dialog a valid new task, a new substance, a new batch, a new item and a new delivery note
- **THEN** each answer tells the page the record was created, naming the selection of the task list by the task's number, of the substance list by the substance's key, and of the batch, item and delivery lists by the record's id

#### Scenario: Main lists name the records they list
- **WHEN** a test client requests the item list, the batch list, the delivery list, the task list and the substance list
- **THEN** each list's master–detail element names the kind of record it lists, as the answer to a created record names it, and the article list, the planning list and the other lists name none of those kinds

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

### Requirement: Scripts
Every page of the application but the admin's SHALL take its scripts from the application's own static files, served under `/lab/static/`. A library is kept in the repository at a fixed version, beside its licence; the application includes htmx, idiomorph, Stimulus and Tom Select so, Tom Select with its stylesheet. No `script` element holds code, and no element carries an attribute that holds code: no attribute name begins with `on`, `hx-on` or `data-hx-on`, a page that loads htmx configures it, through the `meta` element `htmx-config`, with `allowEval` false, so that it evaluates no code it finds in the page, and any `hx-swap` or `data-hx-swap` attribute whose swap style begins with `morph` uses only `morph`, `morph:outerHTML` or `morph:innerHTML`. A page may load parts of other pages into itself; whatever it loads, the server also shows in a complete page at a URL of its own, so that a link or a reload shows it.

#### Scenario: Scripts from the application's files
- **WHEN** a test client requests every page of the application that the menu links, a task's page and its edit form, signed in as `KL`, and the sign-in page, not signed in
- **THEN** every `script` element of each page has a `src` beginning with `/lab/static/` and no text, no element carries an attribute whose name begins with `on`, `hx-on` or `data-hx-on`, any `hx-swap` or `data-hx-swap` morph style is one of `morph`, `morph:outerHTML` or `morph:innerHTML`, and the page's `meta` `htmx-config` holds JSON with `allowEval` false

#### Scenario: htmx kept with its licence
- **WHEN** a test looks up htmx among the application's static files
- **THEN** it finds `htmx/htmx.min.js` and the licence beside it

#### Scenario: idiomorph kept with its licence
- **WHEN** a test looks up idiomorph among the application's static files
- **THEN** it finds `idiomorph/idiomorph-ext.min.js` and the licence beside it

#### Scenario: Stimulus kept with its licence
- **WHEN** a test looks up Stimulus among the application's static files
- **THEN** it finds `stimulus/stimulus.umd.js` and the licence beside it

#### Scenario: Tom Select kept with its licence
- **WHEN** a test looks up Tom Select among the application's static files
- **THEN** it finds `tom-select/tom-select.complete.min.js`, its stylesheet `tom-select/tom-select.css` and the licence beside them, and every page with a form that has a searchable choice loads both from `/lab/static/`

## ADDED Requirements

### Requirement: Searchable choices
With the page's script, a form's choice SHALL be searchable where its spec says it is chosen so, and wherever a form offers a choice among the items or the batches of a delivery note's or an open delivery's rows: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the native control submits, so that every answer of the server, its errors included, is the same with or without the script, and without the script the native control shows. Choices among a few fixed options, such as a unit or a status, stay native controls. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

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

### Requirement: Amount fields
Every field of a lab form that takes a decimal amount SHALL carry `inputmode="decimal"` and accept the decimal separator of the interface language, and every field that takes a whole count `inputmode="numeric"`. An amount and the unit choice that belongs to it show as one group, the unit after the amount, each control once with its own label and errors: the size and unit of a new item, the amount and unit of a new batch and of a new vessel, and the yield and its unit of a made batch's edit. An amount whose unit the record fixes shows that unit beside the field: the amount of a withdrawal and of a transfer in the source vessel's unit, and the amount of a vessel's correction in the vessel's unit.

#### Scenario: Input modes
- **WHEN** a signed-in user requests the filling form, the correction form and the consumption form of an item, the new delivery note form and the withdrawal form of a vessel
- **THEN** the filling's amount and the withdrawal's amount carry `inputmode="decimal"`, and the filling's count, the correction's count, the consumption's count and every row's count carry `inputmode="numeric"`

#### Scenario: Unit beside the amount
- **WHEN** a signed-in user requests the withdrawal form and the transfer form of a vessel in `g`, the new-batch form and the new-item form
- **THEN** the withdrawal's and the transfer's amounts show `g` beside them, and the new batch's amount and unit and the new item's size and unit each show as one group in which each control appears once with its label
