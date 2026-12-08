## MODIFIED Requirements

### Requirement: Substance links
Wherever the application shows a substance, the substance of an item, a batch, a vessel or a task among them, it SHALL show the substance's name (lab-registry "Substances") linking to its page, `/registry/substances/<id>/`, `<id>` its ID, except where a requirement links that name elsewhere, as the item list, the planning list and the bulk list do, linking an article's name to its article's page (end-product-inventory "Article page"). A form field for a substance is a choice among every substance, except where a form's spec narrows eligible substances (such as the new-article form offering only substances without an article), chosen as end-product-inventory "Inventory forms" states, that submits the substance's ID; a value that names no substance, or an ineligible one, is an error at the field.

#### Scenario: A task's substance
- **WHEN** the demo data set is written and a test client requests `/tasks/?state=all`
- **THEN** each task of `(E)-Cinnamic acid` shows `(E)-Zimtsäure` linking to `/registry/substances/<id>/`, `<id>` its ID

### Requirement: Form dialogs
Every link, and every button of a form that only requests a form, on a lab page that leads a signed-in user to a form for entering, changing, booking or reversing data SHALL open that form in a modal dialog over the page, wherever it is offered: in a list, its details, a record page, the planning list, a task's steps or the open-delivery list. The forms of the accounts (sign-in, access tokens) and the admin are pages; a button that acts at once, without fields, such as a task's `Beginnen`, stays a button, and a form that is part of a page, such as a step's journal entry on the task page, stays in its page. A link inside a form shown in the dialog that leads to another state of the same form, such as a quarter of the consumption form or a recipient's collection on the new delivery note form, or from a form with nothing to enter to the form that books it, such as `Abgabe buchen` where no open delivery is left to collect, shows it in the same dialog. A link inside a form that opens an auxiliary form, such as `Neue Charge` on a delivery row, `Neue Substanz` on the new-article form, or `Neuer Artikel` on the new-item form, opens it in a nested modal sub-dialog over the form without discarding the underlying form's input; saving in the sub-dialog closes it and passes the saved record's details to the underlying form (adding and selecting the new option in the target choice and updating dependent choices) without reloading the background page or queuing a session message, and closing or cancelling it leaves the underlying form unchanged. A record's ID in those details, as the `key` or `substance` of `lab-saved`, and in a choice's `data-substance` is its decimal digits as a string. A form already shown inside the nested sub-dialog does not offer another sub-dialog link. The page stays as it is behind the dialog, and the address does not change. The dialog is headed by the form's title and holds the form's fields and buttons. Each field the form always requires is marked `*`, a group of check boxes of which at least one must be checked at its legend; a field required only in some cases, such as a recipient that own use makes unnecessary or a row of a delivery note, is not marked; a form with a marked field notes `* Pflichtfeld` (`* Required field`). Marks change nothing that a form accepts or refuses. `Abbrechen` (`Cancel`), the Escape key and the dialog's close button close it and save nothing. Once a field of the form has been changed, or the form has come back with the user's input, after errors or a button that only fills it in, each of them, and a link that would show another state of the form, first asks in the dialog whether to discard the input, offering `Weiter bearbeiten` (`Keep editing`), which has the focus and which the Escape key chooses, and `Änderungen verwerfen` (`Discard changes`), which goes on; a form left unchanged closes at once. Invalid input, and a booking the application refuses, show the form again in the dialog with the errors beside their fields, listed in a summary above the fields that links each field error to its field, and save nothing; a button that only fills in the form, such as `Menge vorschlagen` (`Propose amount`), fills it in the dialog. Once the form is saved, the page shows what a reload would show, without being loaded anew, and then the dialog closes: the message naming the record shows as it does above a page, and every part of the page that the save changed, such as the record's heading, its state and actions, the rows and their order, colours and counts of a list, and the choices of its filters, shows its new state. Its scroll position and the selections and view controls a user set in it stay as they were. A save whose form's spec leads to the new record's page, such as `Neue Vorschrift` and `Neuer Syntheseweg` (procedures "Procedure forms", "Sequence pages and forms"), leads there from a list too. Otherwise a main list (Main lists) selects, after the save: the record the form created, when the form creates a record of the kind the list lists (including an article on the article list, by its substance's ID) and the list shows it; otherwise the record selected before, while the list still shows it; otherwise the record a reload would select; and the address names the record selected; when the selected record's row lies outside the list's visible rows, the list scrolls it into view, leaving the page's scroll position as it was. A form may offer beside its button that saves one that saves and starts again, such as `Speichern und weitere` (`Save and add another`): saved in a dialog with it, the page shows its new state and the message as after any save, and the dialog stays open, showing the form again as it is requested without input, unchanged, so that closing it asks nothing; its first field has the focus. Where a spec says where a saved form leads, it leads there as a page; saved in a dialog, it leaves the page it was opened from in place. A user who is no longer signed in when a form is requested from a page is led to the sign-in page, which leads back to the page with its address unchanged (Permissions); one requested from inside a dialog, a nested sub-dialog's form, leaves the dialog with its form and input and shows the notice `Sitzung abgelaufen` described below. A form saved in the dialog by a user who is no longer signed in saves nothing: the dialog keeps the form with its input and shows at its top, above the fields, the notice `Sitzung abgelaufen` (`Session expired`), saying that the input is kept, with a link `In neuem Tab anmelden` (`Sign in in a new tab`) that opens the sign-in page in a new tab; once the user has signed in there, saving the form again in the dialog saves it, the dialog sending the security token the new sign-in issued. The same holds in a nested sub-dialog. A save in the dialog that gets an answer the form cannot show, such as a server error, or no answer within 30 seconds, likewise keeps the form with its input and shows at the dialog's top the notice `Speichern fehlgeschlagen` (`Saving failed`), saying that the input is kept; the page is not reloaded. Either notice leaves the form changed, so closing it asks first, and goes once the form is saved or shown again. A form opened so keeps its URL: requested as a page, by a reload or a link opened in a new tab, it shows as a complete page that posts as a page and leads where it led before (Scripts).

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
- **THEN** each answer tells the page the record was created, naming the selection of the task list by the task's number, of the substance list and article list by the substance's ID, and of the batch, item and delivery lists by the record's id

#### Scenario: Main lists name the records they list
- **WHEN** a test client requests the item list, the article list, the batch list, the delivery list, the task list and the substance list
- **THEN** each list's master–detail element names the kind of record it lists, as the answer to a created record names it, and the planning list and the other lists name none of those kinds

#### Scenario: The created record selected
- **WHEN** the page's script shows the task list with a task selected, the user creates a task in the dialog, then sets the filter `state` to `running`, selects a running task and creates another
- **THEN** after the first save the list selects the new, planned task and the address names it, and after the second, whose task the list does not show, the running task selected before stays selected

#### Scenario: Signed out meanwhile
- **WHEN** the page `/inventory/end-products/?q=CH&selected=3`, without a signed-in user, requests an item's filling form for a dialog
- **THEN** the answer leads the page to `/accounts/login/` with `next` the page's whole address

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
- **WHEN** a signed-in user's page requests `/inventory/batches/new/?substance=<id>`, `<id>` the ID of `(E)-Cinnamic acid`, targeting the sub-dialog and posts a valid batch there
- **THEN** the form targets the sub-dialog with distinct field IDs, saving answers `204 No Content` with `lab-saved` naming the batch's ID, label and substance, and no session message is queued

#### Scenario: Inline sub-dialog updates target choice
- **WHEN** a signed-in user opens `Neues Gebinde` in a dialog, follows `Neuer Artikel` to open `/inventory/end-products/new-article/` in the sub-dialog, and saves a new article for a substance
- **THEN** the new-article form inside the sub-dialog omits `Neue Substanz`, saving closes the sub-dialog without queuing a session message, appends and selects the new article in the item form's `article` choice with `data-substance` preserved in Tom Select, and narrows the item form's `batch` choice to that substance

#### Scenario: The selected record brought into view
- **WHEN** the batch list shows more batches than fit its visible rows, and a signed-in user saves `Neue Charge` in a dialog for a batch whose row falls below them
- **THEN** the list selects the new batch and scrolls its row into view, and the page's scroll position is unchanged

### Requirement: Widgets
The item page (end-product-inventory "Item page"), the change history of every record page (Change history), and every page whose spec says it shows its data in widgets SHALL show each widget as a `section.widget`, or, when it is collapsible, a `details.widget`, headed by a title bar holding the widget's title and, where the page gives them, a count and a short note; the title bar of a collapsible widget is its `summary`. The history widget is collapsible and closed when the page loads, and its count is the number of its entries. The same kind of data shows in the same kind of widget on every such page. A collapsible widget's content is part of the page whether it is open or closed. Printing the page from a browser prints every collapsible widget open, except a widget a page's spec leaves off paper, such as the change history of a procedure's pages (procedures "Procedure pages"), and every sortable table with its column headers.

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
- **WHEN** the demo data set is written and a test client requests the page of an item, of `(E)-Cinnamic acid`, the overview, and every main list's details of a record that has rows in each of their tables
- **THEN** every `table.aux-table` in a widget or in `#item-detail` that is not a `kv-table`, a consumption table or the change history carries `data-sortable`, `data-controller="sortable-table"` and an `id` unique on its page, every cell showing a date or time carries a `data-sort` key in ISO 8601, and no cell showing text such as `versiegelt`, or nothing, carries a date as its key
- **AND** the change history's table and every `kv-table` carry no `data-sortable`

### Requirement: Back links
Each of these record pages SHALL begin its own content with a `p.lab-back`, after the notices of the page shell (the demo note and the messages, Page shell) and before its `h1`, holding one link to the list the record belongs to, with the record selected, whose text is that list's heading, or, for an item, to its article's page, whose text is that page's heading, preceded by an arrow `←` hidden from assistive technology:

| Page | Link | Text |
|---|---|---|
| an article, `/inventory/articles/<id>/`, `<id>` its substance's ID | `/inventory/end-products/articles/?selected=<id>` | its list's heading |
| an item, `/inventory/items/<id>/` | `/inventory/articles/<id>/`, `<id>` its article's | its article page's heading |
| a batch, `/inventory/batches/<id>/` | `/inventory/batches/?selected=<id>` | its list's heading |
| a vessel, `/inventory/vessels/<id>/` | `/inventory/vessels/?selected=<id>` | its list's heading |
| a delivery note, `/inventory/deliveries/<id>/` | `/inventory/deliveries/?selected=<id>` | its list's heading |
| a task, `/tasks/<number>/` | `/tasks/?selected=<number>` | its list's heading |
| a substance, `/registry/substances/<id>/` | `/registry/?selected=<id>` | `Substanzen` (`Substances`) |
| a notebook, `/journal/<code>/` | `/journal/` | `Laborjournale` (`Lab notebooks`) |

A list's heading is the `h1` of its page in the same language. A task the task list hides by default, one neither planned, running nor needing follow-up, adds `state=all` before `selected`, and a used-up vessel adds `empty=1`, so the list shows the record it selects. The notebook list selects nothing, so its link carries no `selected`; nor does an item's link, since the article page is no list and selects nothing. When the page was opened from the page its link leads to in the same tab, activating the link with no modifier key returns there as the browser's back button does, so the list shows the filters, selection and view it had; otherwise the link opens its address.

The back link is the page's only link to that list, or to the article's page, outside the navigation and the section tabs; the notebook page's former plain link to `/journal/` is gone.

#### Scenario: Back links match their lists
- **WHEN** the demo data set is written and a test client requests one page of each kind in the table, and each list page the links lead to
- **THEN** each record page has exactly one `p.lab-back`, after the demo note and before its `h1`, whose link leads to the stated address and whose text, without the arrow, equals the `h1` of the page it leads to, and the arrow carries `aria-hidden="true"`
- **AND** outside the navigation and the section tabs, each record page has exactly one link to the page its back link leads to, the back link
- **AND** each list page selects the record its back link names, the article page and the notebook list excepted

#### Scenario: Back to the list as it was
- **WHEN** a user on `/registry/?q=aceto&selected=<id>`, `<id>` the ID of `Acetophenone`, opens the substance's page from the details and activates its back link
- **THEN** the browser goes back one step to `/registry/?q=aceto&selected=<id>`, as its back button would, and requests no other address
- **AND** on the same page opened directly in a new tab, the back link opens `/registry/?selected=<id>`

#### Scenario: English back links
- **WHEN** a test client with the interface language English requests one page of each kind in the table, and each page their back links lead to
- **THEN** each back link's text, without the arrow, equals the English `h1` of the page it leads to, `End products` and `Substances` among them

### Requirement: Main lists
The lists of this table SHALL be the lab's main lists:

| List | Path | Columns by key | Default order | Details of a record | View cookie |
|---|---|---|---|---|---|
| item list | `/inventory/end-products/` | `number`, `name`, `category`, `container`, `stock`, `mean_year`, `this_year`, `coverage`, [`location`,] `place`, `bulk` | `category` ascending | `/inventory/items/<id>/detail/` | `item-list-view` |
| bulk list | `/inventory/end-products/bulk/` | `article`, `vessel`, `batch`, `source`, `amount`, `location`, `date`, (`fills`) | `article` ascending | `/inventory/end-products/bulk/<id>/` | `bulk-list-view` |
| article list | `/inventory/end-products/articles/` | `number`, `name`, `category`, `introduced`, `first_delivery` | `number` ascending | `/inventory/end-products/articles/<id>/` | `article-list-view` |
| delivery list | `/inventory/deliveries/` | `number`, `date`, `recipient`, `lines` | `date` descending | `/inventory/deliveries/<id>/detail/` | `delivery-list-view` |
| intermediate list | `/inventory/intermediates/` | `substance`, `amount`, `vessels`, `location`, `source`, `age` | `substance` ascending | `/inventory/intermediates/<id>/` | `intermediate-list-view` |
| commercial chemical list | `/inventory/chemicals/` | `substance`, `group`, `amount`, `vessels`, `location`, `suppliers`, `opened` | `substance` ascending | `/inventory/chemicals/<id>/` | `chemical-list-view` |
| batch list | `/inventory/batches/` | `batch`, `name`, `article`, `source`, `notebook`, `date`, `yield`, `stock` | `date` descending | `/inventory/batches/<id>/detail/` | `batch-list-view` |
| vessel list | `/inventory/vessels/` | `vessel`, `name`, `kind`, `batch`, `source`, `amount`, `location`, `date` | `name` ascending | `/inventory/vessels/<id>/detail/` | `vessel-list-view` |
| planning list | `/planning/` | `article`, `runway`, `synthesis`, `start`, `priority`, `tasks`, (`actions`) | `start` ascending | `/planning/<article number>/detail/` | `planning-list-view` |
| task list | `/tasks/` | `number`, `product`, `priority`, `assignee`, `started`, `ended`, `progress`, `batch`, `report`, `qc`, `state` | `priority` ascending | `/tasks/<number>/detail/` | `task-list-view` |
| substance list | `/registry/` | `name`, `short_name`, `group`, `classes`, `formula`, `molar_mass` | `name` ascending | `/registry/substances/<id>/detail/` | `substance-list-view` |
| procedure list | `/procedures/` | `id`, `title`, `reaction_type`, `project`, `products`, `revision`, `date`, `state` | `id` ascending | `/procedures/<ID>/detail/` | `procedure-list-view` |
| sequence list | `/sequences/` | `id`, `title`, `target`, `steps`, `state` | `id` ascending | `/sequences/<ID>/detail/` | `sequence-list-view` |

The keys name a list's columns in the order its spec states them. A key in parentheses names a column that does not sort; a key in brackets names a column shown conditionally as the list's spec states (`location` on the item list when items span more than one top-level storage location or when `location` is filtered).

**The main table.** Each main list shows its records in one table, its main table, a `table.main-table`. Its header row is in `#item-head` and its body is `#item-rows`. Each row of the body holds one record and carries `data-item` with the record's key: the id of an item, vessel, delivery note or batch, the ID of a substance, the ID of an article's substance on the article list, the number of a task, the ID of a procedure or sequence, or the article number of an article on the planning list. The table shares a split layout with the details pane `#item-detail`, which carries `data-item` with the key of the record whose details it holds. The list marks its count, `#item-rows` and `#item-detail` as refreshed parts (Form dialogs). On screen, `.main-table` uses `table-layout: fixed` with ellipsis overflow and explicit `<colgroup>` column widths on every main list table (keeping a flexible column for the primary name/label) so filtering or sorting does not shift column widths; on paper, the table keeps automatic layout and cell wrapping.

**Sorting.** `sort=<key>`, naming a column that sorts, puts the list in that column's order, ascending, and with `dir=desc` descending. Without `sort`, or with a key naming no column that sorts, the list is in its default order. That order is the one its spec states, and it runs in the default column's order in the stated direction. The header of each column that sorts holds a link to the list in that column's order: descending when that column is in force ascending, and ascending otherwise. The link keeps the filters in force and the `selected` record. The header of the column in force carries `aria-sort`, `ascending` or `descending`, and no other header does. The filter form keeps the order in force in hidden fields `sort` and `dir`, present only while the order is not the default, so filtering keeps it.

With the script, the filter form and the header links update the list in place (Live lists). The filter form updates `#item-rows`, and out of band the list's count, `#item-head`, `#item-detail` and `#filter-selected`. The header links update `#item-rows`, and out of band the list's count, `#item-head`, `#item-detail` and `#filters`, which holds `#filter-selected` and the order. Without the script, the links load the page.

A column orders its rows by the value its cells show:

- numbers by value;
- amounts and container sizes by their value in the smallest unit of their kind, mg for masses and µmol for amounts of substance, masses before amounts of substance;
- a cell of amounts in several units, summed per unit, by its masses summed in mg; cells without a mass come after those with one, by their amounts of substance summed in µmol;
- dates and times by their order;
- a priority by its rank, high, medium, low;
- a task's state by the task list's order of states;
- a progress by the share of steps done, a task without steps having none;
- an age by the oldest age it shows;
- any other cell of several values by its first;
- any other text, links and badges among it, by its text regardless of case, with a run of digits within it ordered by its value, so that `#2` comes before `#10`, `AE-1/2` before `AE-1/10`, and `Fach 2` before `Fach 10`.

These columns have orders of their own:

- the item list's `stock` orders by level, most urgent first, in the order end-product-inventory "Stock levels" lists the levels, then by coverage, items without one after the others at their level;
- its `container` orders by size as end-product-inventory "Items" orders sizes;
- the bulk list's `article` and the article list's `number` order by article number, articles without one last, then by name regardless of case;
- the planning list's `article` orders by the article's name.

Ascending, numbers and amounts come first, then dates, then text; descending reverses that whole order. Empty cells and cells reading `–` come last in either direction. Rows of equal value keep the list's default order; on the item list, they keep the order by article number, then by container, that its order summary states.

**The address.** A main list's canonical address, which its live responses push (Live lists), names `sort`, and `dir=desc` when descending, unless the order in force is its default order. It names the resolved `selected` unless the list is empty.

**Selection.** One record listed is selected, as the item list selects its items (end-product-inventory "Item list"). It is the one `selected=<key>` names among those listed; without it, or naming none of them, it is the first record listed; and there is none when the list is empty. The selected row carries `aria-current="true"`. A click without a modifier key in a row selects its record, unless it lands on a link, button, label or form control. So do the arrow keys up and down. Selecting loads the record's details from the list's details endpoint into `#item-detail` in place. Once they have arrived, the record's row is marked and the address names it in `selected`. Sorting and filtering keep the selected record while the list still holds it.

A details endpoint answers an HTMX request with its pane alone, `#item-detail` for a record of the list and a nested level's own pane for a record of that level (such as the lot details of end-product-inventory "Lists by substance"), and redirects any other request to the list with `selected` naming the record and a nested level's parameter naming its record (Live lists). An unknown key answers 404. With no record selected, `#item-detail` holds a short note that none is chosen.

**Views.** Each main list shows its records in the views `Tabelle` and `Details` (`Table`, `Details`). The browser remembers the view last chosen in the list's cookie, `table` or `details`. The table view shows the table alone. The details view shows the table with the details of the selected record, which show their data in widgets (Widgets). The list opens in its cookie's view. Without the cookie, or with another value, it opens in the table view, except the planning list, which opens in the details view. The address does not name the view. On paper a main list prints every row of its table, without the details.

**Table styles.** Every table of the application's pages but the admin's SHALL be a main table or an auxiliary table. The main tables of the main lists, and the lot tables of the intermediate and commercial chemical lists' details (end-product-inventory "Lists by substance"), carry the class `main-table`. Every other table carries `aux-table`: in widgets, in details panes, on record pages, on lists that are not main lists, in forms, and key–value tables. No table carries both classes or neither. The main tables share one look and the auxiliary tables another.

#### Scenario: Sorting by a column
- **WHEN** the database holds batches dated 2026-01-02 and 2026-03-04 and one without a date, and a test client requests the batch list without `sort`, with `sort=date`, and with `sort=date&dir=desc`
- **THEN** the first and third answers list the batch of 2026-03-04, then that of 2026-01-02, then the undated batch, and the `Datum` header carries `aria-sort="descending"` and links to the list with `sort=date` and no `dir`
- **AND** the second answer lists 2026-01-02, then 2026-03-04, then the undated batch, its `Datum` header carries `aria-sort="ascending"` and links to the list with `sort=date&dir=desc`, and no other header carries `aria-sort`

#### Scenario: An unknown sort key
- **WHEN** a test client requests the substance list with `sort=nothing`, and the planning list with `sort=actions`
- **THEN** both lists are in their default order, the substance list's `Name` header and the planning list's `Spätester Start` header carry `aria-sort="ascending"`, and the planning list's `Maßnahmen` header holds no link

#### Scenario: Header links keep filters and selection
- **WHEN** the demo data set is written and a test client requests `/tasks/?state=all&person=KL&selected=<a task of KL>`
- **THEN** every header link of the task list names `state=all`, `person=KL` and `selected` naming that task, and the filter form holds the order in force

#### Scenario: Amounts across units and text after values
- **WHEN** the database holds open vessels of `1` g, `500` mg and `20` µmol, and two commercial chemicals, one with a bottle opened on 2026-05-01 and one with a sealed bottle, and a test client requests the vessel list with `sort=amount`, and the commercial chemical list with `sort=opened`
- **THEN** the first lists `500 mg`, `1 g` and then `20 µmol`; the second lists the opened chemical before the sealed one

#### Scenario: The canonical address omits the default order
- **WHEN** a test client requests, with `HX-Request: true`, the batch list with `sort=date&dir=desc`, then with `sort=yield`, and the item list with `sort=category`
- **THEN** the first pushes `/inventory/batches/?selected=<first batch>`, the second `/inventory/batches/?sort=yield&selected=<first batch>`, and the third the item list's address with neither `sort` nor `dir`

#### Scenario: Selecting a record of a new split list
- **WHEN** the demo data set is written and a test client requests the task list, the substance list, the batch list and the vessel list, each with `selected` naming its second record
- **THEN** each list's `#item-rows` rows carry `data-item`, `hx-get` naming the list's details endpoint and `hx-trigger="item-select"`, the second row carries `aria-current="true"` and no other row does, and `#item-detail` holds that record's details

#### Scenario: Details requested without htmx
- **WHEN** a test client requests `/tasks/<number>/detail/`, `/registry/substances/<id>/detail/`, `/inventory/batches/<id>/detail/`, `/inventory/vessels/<id>/detail/` and `/planning/<article number>/detail/` without HTMX headers, and each with an unknown key
- **THEN** the first five redirect to their lists with `selected` naming the record, and the others answer 404

#### Scenario: Views from the cookie
- **WHEN** a test client requests the task list without a cookie and with `task-list-view` set to `details`, and the planning list without a cookie and with `planning-list-view` set to `table`
- **THEN** the task list opens in the table view and then in the details view, and the planning list in the details view and then in the table view

#### Scenario: Two table classes
- **WHEN** the demo data set is written and a signed-in user requests these pages:
  - each main list, and each main list's details of a record that renders every table its details can hold;
  - the overview;
  - the pages of an item, a batch that has vessels, fillings and delivery lines, a vessel, a delivery note, a task, and a substance that has procedures and sequences;
  - the consumption form of an item;
  - the historical delivery note form;
  - the lab notebooks and a notebook's page;
  - a vocabulary
- **THEN** every `table` of every answer carries exactly one of `main-table` and `aux-table`, and the tables carrying `main-table` are the main lists' tables, one per list, and the lot tables in the intermediate and commercial chemical lists' details

#### Scenario: Sorting text with numbers in it
- **WHEN** the database holds open vessels `#2` and `#10` of one substance, and a test client requests the vessel list with `sort=vessel`
- **THEN** it lists `#2` before `#10`

#### Scenario: Descending puts text first
- **WHEN** the commercial chemical list of the scenario "Amounts across units and text after values" is requested with `sort=opened&dir=desc`
- **THEN** it lists the sealed chemical before the opened one

#### Scenario: Fixed column widths on screen
- **WHEN** a test inspects `lab.css` and requests every main list and the intermediate and commercial chemical lot tables
- **THEN** `.main-table` declares `table-layout: fixed` and `<col>` width rules strictly inside `@media screen` (not in `@media print`), and every main list's `table.main-table` (and both lot tables) holds a `<colgroup>` with one `<col>` per column
