## MODIFIED Requirements

### Requirement: Form dialogs
Every link, and every button of a form that only requests a form, on a lab page that leads a signed-in user to a form for entering, changing, booking or reversing data SHALL open that form in a modal dialog over the page, wherever it is offered: in a list, its details, a record page, the planning list, a task's steps or the open-delivery list. The forms of the accounts (sign-in, access tokens) and the admin are pages; a button that acts at once, without fields, such as a task's `Beginnen`, stays a button, and a form that is part of a page, such as a step's journal entry on the task page, stays in its page. A link inside a form shown in the dialog that leads to another state of the same form, such as a quarter of the consumption form, shows it in the same dialog. The page stays as it is behind the dialog, and the address does not change. The dialog is headed by the form's title and holds the form's fields and buttons. Each field the form always requires is marked `*`, a group of check boxes of which at least one must be checked at its legend; a field required only in some cases, such as a recipient that own use makes unnecessary or a row of a delivery note, is not marked; a form with a marked field notes `* Pflichtfeld` (`* Required field`). Marks change nothing that a form accepts or refuses. `Abbrechen` (`Cancel`), the Escape key and the dialog's close button close it and save nothing. Once a field of the form has been changed, or the form has come back with the user's input, after errors or a button that only fills it in, each of them, and a link that would show another state of the form, first asks in the dialog whether to discard the input, offering `Weiter bearbeiten` (`Keep editing`), which has the focus and which the Escape key chooses, and `Änderungen verwerfen` (`Discard changes`), which goes on; a form left unchanged closes at once. Invalid input, and a booking the application refuses, show the form again in the dialog with the errors beside their fields, listed in a summary above the fields that links each field error to its field, and save nothing; a button that only fills in the form, such as `Menge vorschlagen` (`Propose amount`), fills it in the dialog. Once the form is saved, the page shows what a reload would show, without being loaded anew, and then the dialog closes: the message naming the record shows as it does above a page, and every part of the page that the save changed, such as the record's heading, its state and actions, the rows and their order, colours and counts of a list, and the choices of its filters, shows its new state. Its scroll position and the selections and view controls a user set in it stay as they were. A main list (Main lists) selects, after the save: the record the form created, when the form creates a record of the kind the list lists and the list shows it; otherwise the record selected before, while the list still shows it; otherwise the record a reload would select; and the address names the record selected. A record made along with another, such as the article of a new item, is not a record the form created. A form may offer beside its button that saves one that saves and starts again, such as `Speichern und weitere` (`Save and add another`): saved in a dialog with it, the page shows its new state and the message as after any save, and the dialog stays open, showing the form again as it is requested without input, unchanged, so that closing it asks nothing; its first field has the focus. A form requested for a dialog that has nothing left to offer, such as the collection of a recipient whose open deliveries are gone, answers as a save does, with its message, and the dialog closes. Where a spec says where a saved form leads, it leads there as a page; saved in a dialog, it leaves the page it was opened from in place. A user who is no longer signed in when the form is requested or saved is led to the sign-in page, which leads back to the page with its address unchanged, and nothing is saved (Permissions). A form opened so keeps its URL: requested as a page, by a reload or a link opened in a new tab, it shows as a complete page that posts as a page and leads where it led before (Scripts).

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

#### Scenario: Saved and started again in a dialog
- **WHEN** the page's script shows the new delivery note form in a dialog over the delivery list, and the user books a note with `Speichern und weitere`, then presses Escape
- **THEN** after the save the list shows the new note, selected, and the message, and the dialog shows the empty form with its first field focused; Escape closes it without asking

### Requirement: Widgets
The item page (end-product-inventory "Item page"), the change history of every record page (Change history), and every page whose spec says it shows its data in widgets SHALL show each widget as a `section.widget`, or, when it is collapsible, a `details.widget`, headed by a title bar holding the widget's title and, where the page gives them, a count and a short note; the title bar of a collapsible widget is its `summary`. The history widget is collapsible and closed when the page loads, and its count is the number of its entries. The same kind of data shows in the same kind of widget on every such page. A collapsible widget's content is part of the page whether it is open or closed. Printing the page from a browser prints every collapsible widget open and every sortable table with its column headers.

Every auxiliary table (Main lists) in a widget, or in the details pane of a main list, that lists records one per row, and every lot table (end-product-inventory "Lists by substance"), is marked `data-sortable`, binds the script's sorting to itself, and carries an `id` that is unique on its page. Three kinds are excepted: the key–value tables; the consumption tables, which list quarters or years headed by row headers; and the change history, whose rows of one save share cells. A cell whose text is not its value carries `data-sort`: a date or time, an amount, whose key is its value in mg, or in µmol for an amount of substance, and a cell of amounts in several units, whose key is its masses summed in mg, or, without a mass, its amounts of substance summed in µmol, and a cell holding more than its value, such as a quantity with its level or a count with a mark, whose key is that value.

A table marked `data-sortable` sorts in the browser when a user activates one of its column headers: by that column ascending, then descending on each further activation, alternating. The header of the sorted column carries `aria-sort`, and no other header does. A cell's sort key is its `data-sort` attribute when it has one, otherwise its text; a template gives `data-sort` to every cell whose text is not its value: amounts in different units, and dates and times, whose key is ISO 8601 in every language. A key reads as a number when it is one, with a sign and a decimal comma or point; as a date when it reads `YYYY-MM-DD` or `DD.MM.YYYY`, either with an optional time `HH:MM`; and otherwise as text. Ascending, numbers come first by value, then dates by their order, then text by the language's collation; descending reverses that whole order. Empty keys and keys reading `–` come last in either direction, and rows of equal key keep their order. Until a user sorts it, the table shows the order its page's spec states.

A collapsible widget's open or closed state and a sortable table's sorting are view controls (Form dialogs): when a part of the page is refreshed after a form saved in a dialog, each widget and table that the new part holds under the same `id` keeps them, its rows sorted anew, and its headers sort as before.

#### Scenario: Change history as a collapsible widget
- **WHEN** a test client requests the page of an item created in the compartment `Fach 1` of the storage location `Schrank` with the note `a`, which a signed-in user `KL` then changed, in one save, to the compartment `Fach 2` of `Schrank` and the note `b`
- **THEN** the page holds one `details.widget` without `open`, titled `Änderungen` with the count 2, holding a table of three rows, newest first: two of the save naming `KL`, one the field `Lagerort` with `Schrank › Fach 1` and `Schrank › Fach 2`, the other `Bemerkung` with `a` and `b`, and the creation's reading `Angelegt`

#### Scenario: Removed step in a task's history
- **WHEN** a test client requests the page of a task one of whose steps was removed
- **THEN** its history widget holds a row with the subject `Stufe <n> entfernt` and an empty change cell

#### Scenario: Numbers, dates and text
- **WHEN** the sorting function of `lab.js` orders the keys `Abgabe`, `10`, `2026-01-02T09:15`, `–`, `-3,5`, `01.01.2026`, an empty key and `2` ascending, and then descending
- **THEN** the order is `-3,5`, `2`, `10`, `01.01.2026`, `2026-01-02T09:15`, `Abgabe`, `–`, the empty key, and then `Abgabe`, `2026-01-02T09:15`, `01.01.2026`, `10`, `2`, `-3,5`, `–`, the empty key

#### Scenario: Equal keys keep their order
- **WHEN** the sorting function orders the keys `b`, `a`, `b` and `a` ascending
- **THEN** the order is the second, the fourth, the first and the third

#### Scenario: Initial server order
- **WHEN** a test client requests the page of an item with three movements booked in the order of the dates 2026-03-01, 2026-01-15 and 2026-02-10
- **THEN** its movements table carries `data-sortable` and an `id`, no header carries `aria-sort`, its rows run newest booking first, 2026-02-10, 2026-01-15, 2026-03-01, and each date cell's `data-sort` is its ISO date

#### Scenario: Widget and pane tables sort in the browser
- **WHEN** the demo data set is written and a test client requests the page of an item, of `cinnamic-acid`, the overview, and every main list's details of a record that has rows in each of their tables
- **THEN** every `table.aux-table` in a widget or in `#item-detail` that is not a `kv-table`, a consumption table or the change history carries `data-sortable`, `data-controller="sortable-table"` and an `id` unique on its page, every cell showing a date or time carries a `data-sort` key in ISO 8601, and no cell showing text such as `versiegelt`, or nothing, carries a date as its key
- **AND** the change history's table and every `kv-table` carry no `data-sortable`

### Requirement: Back links
Each of these record pages SHALL begin its own content with a `p.lab-back`, after the notices of the page shell (the demo note and the messages, Page shell) and before its `h1`, holding one link to the list the record belongs to, with the record selected, whose text is that list's heading, or, for an item, to its article's page, whose text is that page's heading, preceded by an arrow `←` hidden from assistive technology:

| Page | Link | Text |
|---|---|---|
| an article, `/lab/inventory/articles/<key>/` | `/lab/inventory/end-products/articles/?selected=<key>` | its list's heading |
| an item, `/lab/inventory/items/<id>/` | `/lab/inventory/articles/<key>/`, `<key>` its article's | its article page's heading |
| a batch, `/lab/inventory/batches/<id>/` | `/lab/inventory/batches/?selected=<id>` | its list's heading |
| a vessel, `/lab/inventory/vessels/<id>/` | `/lab/inventory/vessels/?selected=<id>` | its list's heading |
| a delivery note, `/lab/inventory/deliveries/<id>/` | `/lab/inventory/deliveries/?selected=<id>` | its list's heading |
| a task, `/lab/tasks/<number>/` | `/lab/tasks/?selected=<number>` | its list's heading |
| a substance, `/lab/registry/substances/<key>/` | `/lab/registry/?selected=<key>` | `Substanzen` (`Substances`) |
| a notebook, `/lab/journal/<code>/` | `/lab/journal/` | `Laborjournale` (`Lab notebooks`) |

A list's heading is the `h1` of its page in the same language. A task the task list hides by default, one neither planned, running nor needing follow-up, adds `state=all` before `selected`, and a used-up vessel adds `empty=1`, so the list shows the record it selects. The notebook list selects nothing, so its link carries no `selected`; nor does an item's link, since the article page is no list and selects nothing. When the page was opened from the page its link leads to in the same tab, activating the link with no modifier key returns there as the browser's back button does, so the list shows the filters, selection and view it had; otherwise the link opens its address.

The back link is the page's only link to that list, or to the article's page, outside the navigation and the section tabs; the notebook page's former plain link to `/lab/journal/` is gone.

#### Scenario: Back links match their lists
- **WHEN** the demo data set is written and a test client requests one page of each kind in the table, and each list page the links lead to
- **THEN** each record page has exactly one `p.lab-back`, after the demo note and before its `h1`, whose link leads to the stated address and whose text, without the arrow, equals the `h1` of the page it leads to, and the arrow carries `aria-hidden="true"`
- **AND** outside the navigation and the section tabs, each record page has exactly one link to the page its back link leads to, the back link
- **AND** each list page selects the record its back link names, the article page and the notebook list excepted

#### Scenario: Back to the list as it was
- **WHEN** a user on `/lab/registry/?q=aceto&selected=acetophenone` opens the substance's page from the details and activates its back link
- **THEN** the browser goes back one step to `/lab/registry/?q=aceto&selected=acetophenone`, as its back button would, and requests no other address
- **AND** on the same page opened directly in a new tab, the back link opens `/lab/registry/?selected=acetophenone`

#### Scenario: English back links
- **WHEN** a test client with the interface language English requests one page of each kind in the table, and each page their back links lead to
- **THEN** each back link's text, without the arrow, equals the English `h1` of the page it leads to, `End products` and `Substances` among them

### Requirement: Live lists
A list page whose spec opts into live updates SHALL keep its filter form as a GET form with its canonical `action` and no fallback submit button, and wire that form with HTMX (`hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers bound only to the list's own controls with at most one `change` clause per form, `hx-target`, `hx-select`, `hx-swap="morph:outerHTML"`, and disjoint `hx-select-oob` entries using `:morph` for dependent counts, details, and hidden filter state) so changing filters or typing in a search field updates the list in place without a full-page reload. All live controls and split-view row detail requests on the page SHALL share `hx-sync="#main:replace"` so the latest user action aborts any in-flight request, any pending debounced search trigger older than a newer `#main:replace` action SHALL be cancelled before aborting that newer action, and modified or non-primary clicks on live `a[href][hx-get]` links SHALL fall through to native browser navigation. The page shell's `meta` `htmx-config` SHALL set `historyCacheSize` to `0` and `refreshOnHistoryMiss` to `true` so browser Back and Forward reload the full page cleanly. Every live list view SHALL return the complete page for plain GET requests and for HTMX history restores (`HX-History-Restore-Request: true`), vary on `HX-Request` and `HX-History-Restore-Request`, and answer non-restore HTMX requests with `HX-Push-Url` set to the canonical list URL reflecting the cleaned active filters and, on a split-view list, the resolved `selected` parameter (omitted when the list is empty). A split-view detail endpoint SHALL continue returning only its pane's fragment for HTMX requests, `#item-detail` or, for a nested level, that level's own pane, and redirecting non-HTMX requests, and SHALL set `HX-Replace-Url` on HTMX responses to the list URL carrying the active filter query from a same-host `HX-Current-URL` (falling back to the request query where the endpoint carries filters, else none) with `selected` naming the requested record, or for a nested level `selected` naming the outer record and the level's own parameter naming the requested one, varying on `HX-Request` and `HX-Current-URL`.

#### Scenario: Live list filter request and history restore
- **WHEN** a test client requests a live list with `HX-Request: true` and active filter parameters, once again with `HX-History-Restore-Request: true`, and once without HTMX headers
- **THEN** all three answer 200 with the complete list markup and carry `HX-Request` and `HX-History-Restore-Request` in `Vary`, only the first carries `HX-Push-Url` set to the canonical URL, the form keeps `method="get"` and its `action` with no fallback submit button, and `meta` `htmx-config` sets `historyCacheSize` to `0` and `refreshOnHistoryMiss` to `true`

#### Scenario: Split-view detail response sets HX-Replace-Url
- **WHEN** a test client requests a split-view detail endpoint with `HX-Request: true` and a same-host `HX-Current-URL` carrying active filters, and once with a foreign-host `HX-Current-URL`
- **THEN** both answer 200 with only the single element of the endpoint's pane, `#item-detail` for an outer record, and vary on `HX-Request` and `HX-Current-URL`, the first sets `HX-Replace-Url` to the list URL keeping the active filters with `selected` updated to the requested record, and the second ignores the foreign host's query

### Requirement: Searchable choices
Every drop-down choice among records on a lab form for entering, changing, booking or reversing data SHALL be searchable: among substances, items, batches, vessels, task steps, accounts, synthesis sequences and the terms of a vocabulary, wherever such a form offers it; the filters of the lists and choices offered as a list of check boxes, such as the deliveries of a collection, are not drop-down choices: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the underlying `select` control submits. Choices among a few fixed values, such as a unit, a source, a status, a priority or a quarter, stay native controls. A searchable choice and a native choice look like the form's text fields: the same height, type size, border and focus ring, in light and dark mode. An optional choice's labelled empty option, such as `–` or `unbekannt`, can be chosen again after another option was chosen, and then submits nothing. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

#### Scenario: Searchable choices marked
- **WHEN** a signed-in user requests the new-item, new-batch, new-task, new-substance, new delivery note and open-delivery forms
- **THEN** the substance choices, the chemical classes, and every row's item and batch choices are marked as searchable choices, and the unit and status choices are not

#### Scenario: Underlying select submits item ids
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
