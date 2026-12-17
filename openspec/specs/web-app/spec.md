# web-app Specification

## Purpose
Run the lab application from the site's root: a Django project with its settings from the environment, accounts kept by the application, open reading and signed-in changes, a change history of every lab record, the interface in the configured language, and its own page shell, navigation and stylesheets.
## Requirements
### Requirement: Settings from the environment
The settings SHALL come from these environment variables:

- `ORGSYNDB_SECRET_KEY`: Django's secret key; required unless `ORGSYNDB_DEBUG` is true.
- `ORGSYNDB_DEBUG`: a flag, default false.
- `ORGSYNDB_DATABASE_URL`: `postgres://<user>:<password>@<host>[:<port>]/<name>`, the PostgreSQL database; default `postgres://lab:lab@localhost:5432/lab`, the local development database.
- `ORGSYNDB_ALLOWED_HOSTS`: the host names the site is reached by, separated by commas; required unless `ORGSYNDB_DEBUG` is true, when it defaults to `localhost,127.0.0.1`.
- `ORGSYNDB_DEMO`: a flag, default false, that permits writing the demo data (lab-demo "Demo data command").
- `ORGSYNDB_LANGUAGE`: the interface language (Interface language), `de` or `en`, `de` when unset or empty.
- `ORGSYNDB_SECURE_COOKIES`: a flag; when true, the session and CSRF cookies are sent over HTTPS only. Its default follows `ORGSYNDB_ADDRESS` (container-deployment "Web server and Compose file"): true when that address names a site the web server serves over HTTPS, that is, every address it lists either begins with `https://` or names a host, without the scheme `http://` and with a port other than 80; false when it is unset, empty or names any site served over plain HTTP, such as the default `:8080`.
- `ORGSYNDB_CSRF_TRUSTED_ORIGINS`: further origins a form may be posted from, separated by commas, each beginning with `http://` or `https://`; none when unset or empty. The site's own origin needs no entry.

A flag takes `1`, `true`, `yes` or `on` for true and `0`, `false`, `no` or `off` for false, regardless of case, and its default when unset or empty. A missing secret key or host list, a malformed flag, a trusted origin without one of those schemes, a language other than `de` and `en`, or a database URL of another scheme stops the start with a message naming the variable. A request forwarded with `X-Forwarded-Proto: https` counts as secure. The time zone is `Europe/Berlin`.

#### Scenario: Secret key required
- **WHEN** a test loads the settings without `ORGSYNDB_SECRET_KEY` and with `ORGSYNDB_DEBUG` unset
- **THEN** loading fails with a message naming `ORGSYNDB_SECRET_KEY`

#### Scenario: Requests through the proxy
- **WHEN** a test client with CSRF checks enforced posts the sign-in form to host `lab.example.org`, listed in `ORGSYNDB_ALLOWED_HOSTS`, with `X-Forwarded-Proto: https` and the origin `https://lab.example.org`, and once with the host `other.example.org`
- **THEN** the first is treated as secure and accepted, and the second answers 400

#### Scenario: Database URLs
- **WHEN** a test loads the settings with `ORGSYNDB_DATABASE_URL` set to `postgres://lab:secret@db:5432/lab`, to `sqlite:////tmp/x.sqlite3`, to `mysql://db/lab` and not at all
- **THEN** the first gives the PostgreSQL engine with name `lab`, user `lab`, password `secret`, host `db` and port `5432`, the second and the third fail naming `ORGSYNDB_DATABASE_URL`, and the fourth gives the PostgreSQL engine with name `lab` on `localhost`

#### Scenario: Demo flag
- **WHEN** a test loads the settings with `ORGSYNDB_DEMO` unset, set to `yes` and set to `maybe`
- **THEN** the first gives the flag false, the second true, and the third fails naming `ORGSYNDB_DEMO`

#### Scenario: Language
- **WHEN** a test loads the settings with `ORGSYNDB_LANGUAGE` unset, empty, set to `en` and set to `fr`
- **THEN** the first two give `de`, the third `en`, and the fourth fails naming `ORGSYNDB_LANGUAGE`

#### Scenario: Secure cookies follow the address
- **WHEN** a test loads the settings with `ORGSYNDB_ADDRESS` unset, set to `:8080`, to `http://lab.example.org`, to `lab.example.org:80`, to `lab.example.org`, to `https://lab.example.org` and to `lab.example.org:8443`, and once with `ORGSYNDB_ADDRESS` set to `:8080` and `ORGSYNDB_SECURE_COOKIES` set to `true`, and once with `lab.example.org` and `false`
- **THEN** the first four give insecure session and CSRF cookies, the next three secure ones, the one with the flag true secure ones and the one with the flag false insecure ones

#### Scenario: Trusted origins
- **WHEN** a test loads the settings with `ORGSYNDB_CSRF_TRUSTED_ORIGINS` unset, set to `https://lab.example.org, http://lab.local:8080` and set to `lab.example.org`
- **THEN** the first gives no trusted origin, the second the two origins, and the third fails naming `ORGSYNDB_CSRF_TRUSTED_ORIGINS`

#### Scenario: Sign-in over HTTPS with secure cookies
- **WHEN** a test client signs in through the proxy with `X-Forwarded-Proto: https` to host `lab.example.org` with secure cookies on
- **THEN** the sign-in succeeds and the session and CSRF cookies it sets are marked `Secure`

### Requirement: Accounts and sign-in
The user model SHALL be `accounts.User`, Django's user with a user name of at most 40 letters and digits, single `.`, `-` or `_` allowed between them, unique regardless of case, fixed once the account exists, and with an added `initials`: one to five letters or digits, unique regardless of case, stored in upper case. An account's email address may be empty. A user's display name is the full name, or the user name when that is empty. There is no page for creating one's own account; staff create accounts in the admin. A person signs in with user name and password, signs out with a POST, and changes their own password at `/accounts/password/`. An account without a usable password cannot sign in and can still be named on records. The session and CSRF cookies have the path `/`.

#### Scenario: Initials
- **WHEN** a test creates a user with initials `kl` and then another with `KL`
- **THEN** the first is stored as `KL` and the second fails validation

#### Scenario: Account without a password
- **WHEN** a test creates an account with an unusable password and posts its user name to the sign-in page
- **THEN** sign-in fails, and the account is offered as assignee in the order form

#### Scenario: User names
- **WHEN** a staff user creates accounts in the admin named `a.example`, `a..b`, `-ab`, `ab-` and `Ä.müller`, and then changes the user name of `a.example`
- **THEN** only `a.example` is created, and its user name cannot be changed

#### Scenario: User names differing in case
- **WHEN** a staff user creates the account `alice` and then `Alice`
- **THEN** the second fails validation

#### Scenario: Cookie path
- **WHEN** a test client signs in
- **THEN** the session cookie and the CSRF cookie have the path `/`

#### Scenario: Email addresses
- **WHEN** a staff user gives one account the address `kl@example.org`, then another `KL@Example.org`, and leaves two more without an address
- **THEN** all four are saved

### Requirement: Permissions
Pages that show data SHALL need no sign-in. Every page and action that changes data needs a signed-in user: a request without one, GET or POST, redirects to the sign-in page with `next` set to the requested path and changes nothing; a request for a form in a dialog leads the page it was made from to the sign-in page instead, with `next` set to that page's address, and a form saved in a dialog, or a sub-dialog's form requested from one, changes nothing and keeps the dialog with its input (Form dialogs). The admin needs staff status. The views offer no deletion but that of an order's tasks and checklist items (task-tracker "Forms of tasks"); staff delete everything else in the admin.

#### Scenario: Form without sign-in
- **WHEN** a test client that is not signed in requests and posts `/orders/new/`
- **THEN** both redirect to `/accounts/login/?next=/orders/new/` and no order exists

### Requirement: Change history
Every model holding lab records SHALL keep a history with django-simple-history: each creation and change stores a copy of the record with the signed-in user and the time. A value the application derives from the record's other values and keeps as a cache, a substance's structure drawing (lab-registry "Structure images"), is left out of the copy. A record's page shows its history, newest first, each entry with its time, the user's initials and either `Angelegt` (`Created`) or the changed fields, each with its label and old and new values.

#### Scenario: History of a change
- **WHEN** a signed-in user `KL` creates an order and then changes its priority from medium to high
- **THEN** the order's page lists two history entries, the newer naming `KL`, the field `Priorität` and the values `mittel` and `hoch`

### Requirement: Interface language
Every text the application shows SHALL come from its translations, German and English, in the language `ORGSYNDB_LANGUAGE` names (Settings from the environment). The German texts are those the requirements name; the English ones follow in parentheses. A page has `<html lang="<language>">` and answers with that language as `Content-Language`. Dates show as `03.11.2026` in German and `2026-11-03` in English.

#### Scenario: English site
- **WHEN** `ORGSYNDB_LANGUAGE` is `en` and a test client requests `/orders/`
- **THEN** the page has `<html lang="en">`, answers with `Content-Language: en`, the navigation's group labels are the English translations of the navigation's groups, the sign-in link reads `Sign in` and a start date of 3 November 2026 shows as `2026-11-03`

#### Scenario: German by default
- **WHEN** `ORGSYNDB_LANGUAGE` is unset and a test client requests `/orders/`
- **THEN** the page has `<html lang="de">`, answers with `Content-Language: de`, and the navigation's group labels are the German translations of the navigation's groups

### Requirement: Page shell
Every page but the admin's SHALL link, from `/static/site/`, `tokens.css`, `base.css`, `screen.css` with `media="screen"` and `print.css` with `media="print"`, then `/static/tom-select/tom-select.css`, and then `/static/lab.css`, and load `/static/site/site.js`, then htmx, Stimulus, Tom Select, and then `/static/lab.js`, all but `site.js` with `defer` (Scripts). Every such page holds a skip link to `#main`, a `header.site-header`, exactly one `main` with `id="main"`, a `<meta name="viewport" content="width=device-width, initial-scale=1">` and a `<meta name="color-scheme" content="light dark">`. The header holds the sidebar's toggle, a button `Menü` (`Menu`) whose state `site.js` keeps in the browser's local storage for the host and reports in `aria-expanded`; the site title `OrgSynDB`, linking to `/`; the navigation (Navigation), the header's only `nav`; and the signed-in user's initials and a sign-out button, or a link `Anmelden` (`Sign in`). No page of the application holds a search form in its header. A message confirming a saved change shows above the content. The admin keeps Django's own pages and scripts. Nothing the application serves or renders reads a file outside the application's packages.

#### Scenario: Shell
- **WHEN** a test client requests `/orders/` signed in as `KL` and once not signed in
- **THEN** both pages link the six stylesheets in that order, hold the skip link, the site title linking to `/`, no `form.site-search` and one `nav`, the first shows `KL` and a sign-out form and the second a link to the sign-in page

#### Scenario: Scripts on every page
- **WHEN** a test client requests the item list, an item's page and `/planning/`
- **THEN** each loads `/static/site/site.js`, and then `/static/htmx/htmx.min.js`, `/static/stimulus/stimulus.umd.js`, `/static/tom-select/tom-select.complete.min.js` and `/static/lab.js`, the last four with `defer`

### Requirement: Substance links
Wherever the application shows a substance, the substance of an item, a batch, a vessel or an order among them, it SHALL show the substance's name (lab-registry "Substances") linking to its page, `/registry/substances/<id>/`, `<id>` its ID, except where a requirement links that name elsewhere, as the item list, the planning list and the bulk list do, linking an article's name to its article's page (end-product-inventory "Article page"). A form field for a substance is a choice among every substance, except where a form's spec narrows eligible substances (such as the new-article form offering only substances without an article), chosen as end-product-inventory "Inventory forms" states, that submits the substance's ID; a value that names no substance, or an ineligible one, is an error at the field.

#### Scenario: An order's substance
- **WHEN** the demo data set is written and a test client requests `/orders/?state=all`
- **THEN** each order of `(E)-Cinnamic acid` shows `(E)-Zimtsäure` linking to `/registry/substances/<id>/`, `<id>` its ID

### Requirement: Scripts
Every page of the application but the admin's SHALL take its scripts from the application's own static files, served under `/static/`. A library is kept in the repository at a fixed version, beside its licence; the application includes htmx, Stimulus and Tom Select so, Tom Select with its stylesheet. No `script` element holds code, and no element carries an attribute that holds code: no attribute name begins with `on`, `hx-on` or `data-hx-on`, and htmx evaluates no code it finds in an attribute: a `js:` or `javascript:` value, or a condition in an event filter, of an htmx attribute runs nothing. A page may load parts of other pages into itself; whatever it loads, the server also shows in a complete page at a URL of its own, so that a link or a reload shows it.

#### Scenario: Scripts from the application's files
- **WHEN** a test client requests every page of the application that the menu links, an order's page and its edit form, signed in as `KL`, and the sign-in page, not signed in
- **THEN** every `script` element of each page has a `src` beginning with `/static/` and no text, no element carries an attribute whose name begins with `on`, `hx-on` or `data-hx-on`

#### Scenario: htmx kept with its licence
- **WHEN** a test looks up htmx among the application's static files
- **THEN** it finds `htmx/htmx.min.js` and the licence beside it

#### Scenario: Stimulus kept with its licence
- **WHEN** a test looks up Stimulus among the application's static files
- **THEN** it finds `stimulus/stimulus.umd.js` and the licence beside it

#### Scenario: Tom Select kept with its licence
- **WHEN** a test looks up Tom Select among the application's static files
- **THEN** it finds `tom-select/tom-select.complete.min.js`, its stylesheet `tom-select/tom-select.css` and the licence beside them, and every page with a form that has a searchable choice loads both from `/static/`

#### Scenario: htmx runs no code from an attribute
- **WHEN** a lab page in a browser gets three elements with `hx-get`: one without code, one whose `hx-vals` holds `js:` code, and one whose trigger has an event filter whose condition is code, each code setting a property of `window`, and each is triggered
- **THEN** the first sends its request, and neither property is set

### Requirement: Form dialogs
Every link, and every button of a form that only requests a form, on a lab page that leads a signed-in user to a form for entering, changing, booking or reversing data SHALL open that form in a modal dialog over the page, wherever it is offered: in a list, its details, a record page, the planning list, an order's steps or the open-delivery list. The forms of the accounts (sign-in, access tokens) and the admin are pages; a button that acts at once, without fields, such as an order's `Beginnen`, stays a button, and a form that is part of a page, such as a step's journal entry on the order page, stays in its page. A link inside a form shown in the dialog that leads to another state of the same form, such as a quarter of the consumption form or a recipient's collection on the new delivery note form, or from a form with nothing to enter to the form that books it, such as `Abgabe buchen` where no open delivery is left to collect, shows it in the same dialog. A link inside a form that opens an auxiliary form, such as `Neue Charge` on a delivery row, `Neue Substanz` on the new-article form, or `Neuer Artikel` on the new-item form, opens it in a nested modal sub-dialog over the form without discarding the underlying form's input; saving in the sub-dialog closes it and passes the saved record's details to the underlying form (adding and selecting the new option in the target choice and updating dependent choices) without reloading the background page or queuing a session message, and closing or cancelling it leaves the underlying form unchanged. A record's ID in those details, as the `key` or `substance` of `lab-saved`, and in a choice's `data-substance` is its decimal digits as a string. A form already shown inside the nested sub-dialog does not offer another sub-dialog link. The page stays as it is behind the dialog, and the address does not change. The dialog is headed by the form's title and holds the form's fields and buttons. Each field the form always requires is marked `*`, a group of check boxes of which at least one must be checked at its legend; a field required only in some cases, such as a recipient that own use makes unnecessary or a row of a delivery note, is not marked; a form with a marked field notes `* Pflichtfeld` (`* Required field`). Marks change nothing that a form accepts or refuses. `Abbrechen` (`Cancel`), the Escape key and the dialog's close button close it and save nothing. Once a field of the form has been changed, or the form has come back with the user's input, after errors or a button that only fills it in, each of them, and a link that would show another state of the form, first asks in the dialog whether to discard the input, offering `Weiter bearbeiten` (`Keep editing`), which has the focus and which the Escape key chooses, and `Änderungen verwerfen` (`Discard changes`), which goes on; a form left unchanged closes at once. Invalid input, and a booking the application refuses, show the form again in the dialog with the errors beside their fields, listed in a summary above the fields that links each field error to its field, and save nothing; a button that only fills in the form, such as `Menge vorschlagen` (`Propose amount`), fills it in the dialog. Once the form is saved, the page shows what a reload would show, without being loaded anew, and then the dialog closes: the message naming the record shows as it does above a page, and every part of the page that the save changed, such as the record's heading, its state and actions, the rows and their order, colours and counts of a list, and the choices of its filters, shows its new state. Its scroll position and the selections and view controls a user set in it stay as they were. A save whose form's spec leads to the new record's page, such as `Neue Vorschrift` and `Neuer Syntheseweg` (procedures "Procedure forms", "Sequence pages and forms"), leads there from a list too. Otherwise a main list (Main lists) selects, after the save: the record the form created, when the form creates a record of the kind the list lists (including an article on the article list, by its substance's ID) and the list shows it; otherwise the record selected before, while the list still shows it; otherwise the record a reload would select; and the address names the record selected; when the selected record's row lies outside the list's visible rows, the list scrolls it into view, leaving the page's scroll position as it was. A form may offer beside its button that saves one that saves and starts again, such as `Speichern und weitere` (`Save and add another`): saved in a dialog with it, the page shows its new state and the message as after any save, and the dialog stays open, showing the form again as it is requested without input, unchanged, so that closing it asks nothing; its first field has the focus. Where a spec says where a saved form leads, it leads there as a page; saved in a dialog, it leaves the page it was opened from in place. A user who is no longer signed in when a form is requested from a page is led to the sign-in page, which leads back to the page with its address unchanged (Permissions); one requested from inside a dialog, a nested sub-dialog's form, leaves the dialog with its form and input and shows the notice `Sitzung abgelaufen` described below. A form saved in the dialog by a user who is no longer signed in saves nothing: the dialog keeps the form with its input and shows at its top, above the fields, the notice `Sitzung abgelaufen` (`Session expired`), saying that the input is kept, with a link `In neuem Tab anmelden` (`Sign in in a new tab`) that opens the sign-in page in a new tab; once the user has signed in there, saving the form again in the dialog saves it, the dialog sending the security token the new sign-in issued. The same holds in a nested sub-dialog. A save in the dialog that gets an answer the form cannot show, such as a server error, or no answer within 30 seconds, likewise keeps the form with its input and shows at the dialog's top the notice `Speichern fehlgeschlagen` (`Saving failed`), saying that the input is kept; the page is not reloaded. Either notice leaves the form changed, so closing it asks first, and goes once the form is saved or shown again. A form opened so keeps its URL: requested as a page, by a reload or a link opened in a new tab, it shows as a complete page that posts as a page and leads where it led before (Scripts).

#### Scenario: The form alone for a dialog
- **WHEN** a signed-in user's page requests the filling form of an item for a dialog, and requests the same URL as a page
- **THEN** the first answer holds the form headed by its title and no page header or navigation, and the second is the complete form page

#### Scenario: Every form answers for a dialog
- **WHEN** a signed-in user's page requests for a dialog the forms for a new order and an order's edit, a new substance and a substance's edit, a new term and a term's edit in each of the four vocabularies, a new lab notebook and a notebook's edit, a new article and an article's edit, a new item, a new batch, a batch from an order's step and a batch's edit, a new vessel of a batch, a historical delivery note, open deliveries with two items given as `item`, a new delivery note for a recipient with open deliveries, a delivery note's edit and the reversal of a historical note
- **THEN** each answer holds the form alone, headed by its title, posting into the dialog, and the same URLs requested as pages are complete pages

#### Scenario: Form links open a dialog
- **WHEN** a signed-in user requests: the order list with an order selected, and the page of a running order a run of whose last stage can record a batch and is offered an open vessel; the planning list with an article offered `Abfüllen <size>`, one offered `Synthese planen` and one offered `Synthese planen über <sequence>`; the substance list with a substance selected, a substance's page and each vocabulary's page; the lab notebook list and a notebook's page; the item list with an item selected, the article list with an article without a number selected, the batch, bulk, vessel, intermediate and commercial chemical lists each with a record selected, and the pages of an article, an item, a batch and an open vessel; the delivery list with a note selected, a historical note's page, the open-delivery list with a recipient and the maintenance page
- **THEN** every link among them to a form for entering, changing, booking or reversing data, among them `Neuer Artikel`, `Charge erfassen`, the run's withdrawal links, `Abfüllen <size>`, both `Synthese planen` links, `Abgabe buchen`, `Lieferschein erstellen` and `Historischer Lieferschein`, and the item list's form of `Auswahl abgeben`, opens it in a dialog; none leads to an account's form so

#### Scenario: Errors stay in the dialog
- **WHEN** a signed-in user's page posts the count correction of an item for a dialog with a count that is not a number
- **THEN** the answer is the form alone with the error at the count and a summary above the fields linking to the count, and the item's count is unchanged

#### Scenario: Errors of an order form in the dialog
- **WHEN** a signed-in user's page posts the new-order form for a dialog with the substance `no-such-substance`
- **THEN** the answer is the form alone with the error at the substance and a summary linking to it, and no order is created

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

#### Scenario: An order saved in a dialog
- **WHEN** a signed-in user's page posts a valid edit of an order for a dialog
- **THEN** the order is saved, the answer shows nothing in the dialog and tells the page that it was saved, and the next page the user requests shows the message `Auftrag <number> gespeichert.`

#### Scenario: Open deliveries saved in a dialog
- **WHEN** a signed-in user's page posts valid open deliveries for a dialog
- **THEN** they are booked, the answer shows nothing in the dialog and tells the page that they were saved

#### Scenario: Nothing to collect in a dialog
- **WHEN** no open delivery exists, the page's script shows the new delivery note form in a dialog over the delivery list, and the user follows `Abgabe buchen`
- **THEN** the dialog shows the open-delivery form, and the page behind it stays as it was

#### Scenario: A created record named for its list
- **WHEN** a signed-in user's page posts for a dialog a valid new order, a new substance, a new batch, a new article, a new item and a historical delivery note
- **THEN** each answer tells the page the record was created, naming the selection of the order list by the order's number, of the substance list and article list by the substance's ID, and of the batch, item and delivery lists by the record's id

#### Scenario: Main lists name the records they list
- **WHEN** a test client requests the item list, the article list, the batch list, the delivery list, the order list and the substance list
- **THEN** each list's master–detail element names the kind of record it lists, as the answer to a created record names it, and the planning list and the other lists name none of those kinds

#### Scenario: The created record selected
- **WHEN** the page's script shows the order list with an order selected, the user creates an order in the dialog, then sets the filter `state` to `running`, selects a running order and creates another
- **THEN** after the first save the list selects the new, planned order and the address names it, and after the second, whose order the list does not show, the running order selected before stays selected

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
- **WHEN** a signed-in user requests the filling form of an item, the new-order form and the new-notebook form as pages, and posts each validly
- **THEN** each form posts to its URL without htmx, and the posts redirect to the item's page, the order's page and the notebook's page

#### Scenario: Refreshed parts come from the page
- **WHEN** a signed-in user requests the item list, the article list, an item's page, and the pages of an order, a substance, a batch, an open vessel, a delivery note and a lab notebook, the lab notebook list and a vocabulary's page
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

#### Scenario: Removed step in an order's history
- **WHEN** a test client requests the page of an order one of whose steps was removed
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
Each of these record pages SHALL begin its own content with a `p.lab-back`, after the notices of the page shell (the demo note and the messages, Page shell) and before its `h1`, holding one link to the list the record belongs to, with the record selected, whose text is the label of that list's section tab, or that list's heading where it has no tabs, or, for an item, to its article's page, whose text names the article, preceded by an arrow `←` hidden from assistive technology:

| Page | Link | Text |
|---|---|---|
| an article, `/inventory/articles/<id>/`, `<id>` its substance's ID | `/inventory/end-products/articles/?selected=<id>` | `Artikel` (`Articles`) |
| an item, `/inventory/items/<id>/` | `/inventory/articles/<id>/`, `<id>` its article's | `Artikel <number>` (`Article <number>`), `<number>` its article number, or `Artikel` (`Article`) for an article without one |
| a batch, `/inventory/batches/<id>/` | `/inventory/batches/?selected=<id>` | its list's tab |
| a vessel, `/inventory/vessels/<id>/` | `/inventory/vessels/?selected=<id>` | its list's tab |
| a delivery note, `/inventory/deliveries/<id>/` | `/inventory/deliveries/?selected=<id>` | `Lieferscheine` (`Delivery notes`) |
| a historical delivery note opened with `?from=maintenance` | `/maintenance/?selected=<id>` | `Historische Lieferscheine` (`Historical delivery notes`) |
| an order, `/orders/<number>/` | `/orders/?selected=<number>` | its list's tab |
| a substance, `/registry/substances/<id>/` | `/registry/?selected=<id>` | `Substanzen` (`Substances`) |
| a notebook, `/journal/<code>/` | `/journal/?selected=<code>` | `Laborjournale` (`Lab notebooks`) |

A list's tab is the label of the section tab its page marks as current, and its heading the `h1` of its page, both in the same language. An order the order list hides by default, one neither planned, running nor needing follow-up, adds `state=all` before `selected`, and a used-up vessel adds `empty=1`, so the list shows the record it selects. An item's link carries no `selected`, since the article page is no list and selects nothing. When the page was opened from the page its link leads to in the same tab, activating the link with no modifier key returns there as the browser's back button does, so the list shows the filters, selection and view it had; otherwise the link opens its address.

The back link is the page's only link to that list, or to the article's page, outside the navigation, the section tabs and links to that list filtered, such as a substance's inventory group linking to the substance list filtered by it; the notebook page's former plain link to `/journal/` is gone.

#### Scenario: Back links match their lists
- **WHEN** the demo data set is written and a test client requests one page of each kind in the table, and each list page the links lead to
- **THEN** each record page has exactly one `p.lab-back`, after the demo note and before its `h1`, whose link leads to the stated address and whose text, without the arrow, equals the label of the tab the page it leads to marks as current, or that page's `h1` where it has no tabs, the item's excepted, which reads `Artikel` and its article number, and the arrow carries `aria-hidden="true"`
- **AND** outside the navigation and the section tabs, each record page has exactly one link to the page its back link leads to that names no parameter the back link does not, the back link
- **AND** each list page selects the record its back link names, the article page excepted

#### Scenario: Back to the list as it was
- **WHEN** a user on `/registry/?q=aceto&selected=<id>`, `<id>` the ID of `Acetophenone`, opens the substance's page from the details and activates its back link
- **THEN** the browser goes back one step to `/registry/?q=aceto&selected=<id>`, as its back button would, and requests no other address
- **AND** on the same page opened directly in a new tab, the back link opens `/registry/?selected=<id>`

#### Scenario: English back links
- **WHEN** a test client with the interface language English requests one page of each kind in the table, and each page their back links lead to
- **THEN** each back link's text, without the arrow, equals the English label of the current tab of the page it leads to, or its English `h1` where it has no tabs, `Articles`, `Delivery notes` and `Lab notebooks` among them, and the item's reads `Article` and its article number

#### Scenario: Back to maintenance
- **WHEN** the demo data set is written and a test client requests the maintenance page and follows a historical note's link from its list, and requests the same note's page without `from`
- **THEN** the link names `?from=maintenance`, the page reached links back to `/maintenance/?selected=<id>` with the text `Historische Lieferscheine`, and the page without `from` links back to `/inventory/deliveries/?selected=<id>` with the text `Lieferscheine`

### Requirement: Live lists
A list page whose spec opts into live updates SHALL keep its filter form as a GET form with its canonical `action` and no fallback submit button, and wire that form with HTMX (`hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers bound only to the list's own controls with at most one `change` clause per form, `hx-target`, `hx-select`, `hx-swap="outerMorph"`, and disjoint `hx-select-oob` entries using `:outerMorph` for dependent counts, details, and hidden filter state) so changing filters or typing in a search field updates the list in place without a full-page reload. All live controls and split-view row detail requests on the page SHALL share `hx-sync="#main:replace"` so the latest user action aborts any in-flight request, any pending debounced search trigger older than a newer `#main:replace` action SHALL be cancelled before aborting that newer action, and modified or non-primary clicks on live `a[href][hx-get]` links SHALL fall through to native browser navigation. The page shell's `meta` `htmx-config` SHALL set `history` to `"reload"` so browser Back and Forward reload the full page cleanly. Every live list view SHALL return the complete page for plain GET requests, vary on `HX-Request`, and answer HTMX requests with `HX-Push-Url` set to the canonical list URL reflecting the cleaned active filters and, on a split-view list, the resolved `selected` parameter (omitted when the list is empty). A split-view detail endpoint SHALL continue returning only its pane's fragment for HTMX requests, `#item-detail` or, for a nested level, that level's own pane, and redirecting non-HTMX requests, and SHALL set `HX-Replace-Url` on HTMX responses to the list URL carrying the active filter query from a same-host `HX-Current-URL` (falling back to the request query where the endpoint carries filters, else none) with `selected` naming the requested record, or for a nested level `selected` naming the outer record and the level's own parameter naming the requested one, varying on `HX-Request` and `HX-Current-URL`.

#### Scenario: Live list filter request
- **WHEN** a test client requests a live list with `HX-Request: true` and active filter parameters, and once without HTMX headers
- **THEN** both answer 200 with the complete list markup and carry `HX-Request` in `Vary`, only the first carries `HX-Push-Url` set to the canonical URL, the form keeps `method="get"` and its `action` with no fallback submit button, and `meta` `htmx-config` sets `history` to `"reload"`

#### Scenario: Split-view detail response sets HX-Replace-Url
- **WHEN** a test client requests a split-view detail endpoint with `HX-Request: true` and a same-host `HX-Current-URL` carrying active filters, and once with a foreign-host `HX-Current-URL`
- **THEN** both answer 200 with only the single element of the endpoint's pane, `#item-detail` for an outer record, and vary on `HX-Request` and `HX-Current-URL`, the first sets `HX-Replace-Url` to the list URL keeping the active filters with `selected` updated to the requested record, and the second ignores the foreign host's query

### Requirement: Main lists
The lists of this table SHALL be the lab's main lists:

| List | Path | Columns by key | Default order | Details of a record | View cookie |
|---|---|---|---|---|---|
| item list | `/inventory/end-products/` | `number`, `name`, `category`, `container`, `stock`, `mean_year`, `this_year`, `coverage`, [`location`,] `place`, `bulk` | `category` ascending | `/inventory/items/<id>/detail/` | `item-list-view` |
| bulk list | `/inventory/end-products/bulk/` | `article`, `vessel`, `batch`, `source`, `amount`, `location`, `date`, (`fills`) | `article` ascending | `/inventory/end-products/bulk/<id>/` | `bulk-list-view` |
| article list | `/inventory/end-products/articles/` | `number`, `name`, `category`, `introduced`, `first_delivery` | `number` ascending | `/inventory/end-products/articles/<id>/` | `article-list-view` |
| delivery list | `/inventory/deliveries/` | `number`, `date`, `recipient`, `lines` | `date` descending | `/inventory/deliveries/<id>/detail/` | `delivery-list-view` |
| historical note list | `/maintenance/` | `number`, `date`, `recipient`, `lines` | `date` descending | `/maintenance/<id>/detail/` | `historical-note-list-view` |
| notebook list | `/journal/` | `code`, `owner`, `entries`, `note` | `code` ascending | `/journal/<code>/detail/` | `notebook-list-view` |
| intermediate list | `/inventory/intermediates/` | `substance`, `amount`, `vessels`, `location`, `source`, `age` | `substance` ascending | `/inventory/intermediates/<id>/` | `intermediate-list-view` |
| commercial chemical list | `/inventory/chemicals/` | `substance`, `group`, `amount`, `vessels`, `location`, `suppliers`, `opened` | `substance` ascending | `/inventory/chemicals/<id>/` | `chemical-list-view` |
| batch list | `/inventory/batches/` | `batch`, `name`, `article`, `source`, `notebook`, `date`, `yield`, `stock` | `date` descending | `/inventory/batches/<id>/detail/` | `batch-list-view` |
| vessel list | `/inventory/vessels/` | `vessel`, `name`, `kind`, `batch`, `source`, `amount`, `location`, `date` | `name` ascending | `/inventory/vessels/<id>/detail/` | `vessel-list-view` |
| planning list | `/planning/` | `number`, `article`, `runway`, `synthesis`, `start`, `priority`, `orders`, (`actions`) | `start` ascending | `/planning/<article number>/detail/` | `planning-list-view` |
| order list | `/orders/` | `number`, `product`, `priority`, `assignee`, `started`, `ended`, `progress`, `batch`, `state` | `priority` ascending | `/orders/<number>/detail/` | `order-list-view` |
| substance list | `/registry/` | `name`, `group`, `classes`, `formula`, `molar_mass` | `name` ascending | `/registry/substances/<id>/detail/` | `substance-list-view` |
| procedure list | `/procedures/` | `id`, `title`, `reaction_type`, `project`, `products`, `revision`, `date`, `state` | `id` ascending | `/procedures/<ID>/detail/` | `procedure-list-view` |
| sequence list | `/sequences/` | `id`, `title`, `target`, `steps`, `state` | `id` ascending | `/sequences/<ID>/detail/` | `sequence-list-view` |

The keys name a list's columns in the order its spec states them. A key in parentheses names a column that does not sort; a key in brackets names a column shown conditionally as the list's spec states (`location` on the item list when items span more than one top-level storage location or when `location` is filtered).

**The main table.** Each main list shows its records in one table, its main table, a `table.main-table`. Its header row is in `#item-head` and its body is `#item-rows`. Each row of the body but the empty row (Filters and empty lists), which carries no `data-item` and is never selected, holds one record and carries `data-item` with the record's key: the id of an item, vessel, delivery note or batch, the ID of a substance, the ID of an article's substance on the article list, the code of a notebook, the number of an order, the ID of a procedure or sequence, or the article number of an article on the planning list. The table shares a split layout with the details pane `#item-detail`, which carries `data-item` with the key of the record whose details it holds. The list marks its count, `#item-rows` and `#item-detail` as refreshed parts (Form dialogs). On screen, `.main-table` uses `table-layout: fixed` with ellipsis overflow and explicit `<colgroup>` column widths on every main list table (keeping a flexible column for the primary name/label) so filtering or sorting does not shift column widths; on paper, the table keeps automatic layout and cell wrapping.

**Filters and empty lists.** A filter is in force when one of a list's filter parameters holds a value other than its default; the planning list's `all` widens the list and is not a filter. While a filter is in force, the list's summary in its menu band offers `Zurücksetzen` (`Reset`), linking to the list without its filter parameters, keeping the order in force, the selected record and the planning list's `all`; with the script it updates the list in place as the header links do. When the main table lists no row, `#item-rows` holds a single row whose one cell spans every column and says, while a filter is in force, `Keine Treffer für diesen Filter` (`No matches for this filter`) followed by a link `Filter zurücksetzen` (`Reset filters`) to the same address as `Zurücksetzen`, updating the list in place as `Zurücksetzen` does; otherwise the empty text the list's spec states, or `Keine Einträge` (`No entries`) where it states none.

**Sorting.** `sort=<key>`, naming a column that sorts, puts the list in that column's order, ascending, and with `dir=desc` descending. Without `sort`, or with a key naming no column that sorts, the list is in its default order. That order is the one its spec states, and it runs in the default column's order in the stated direction. The header of each column that sorts holds a link to the list in that column's order: descending when that column is in force ascending, and ascending otherwise. The link keeps the filters in force and the `selected` record. The header of the column in force carries `aria-sort`, `ascending` or `descending`, and no other header does. The filter form keeps the order in force in hidden fields `sort` and `dir`, present only while the order is not the default, so filtering keeps it.

With the script, the filter form and the header links update the list in place (Live lists). The filter form updates `#item-rows`, and out of band the list's count, `#item-head`, `#item-detail` and `#filter-selected`. The header links update `#item-rows`, and out of band the list's count, `#item-head`, `#item-detail` and `#filters`, which holds `#filter-selected` and the order. Without the script, the links load the page.

A column orders its rows by the value its cells show:

- numbers by value;
- amounts and container sizes by their value in the smallest unit of their kind, mg for masses and µmol for amounts of substance, masses before amounts of substance;
- a cell of amounts in several units, summed per unit, by its masses summed in mg; cells without a mass come after those with one, by their amounts of substance summed in µmol;
- dates and times by their order;
- a priority by its rank, high, medium, low;
- an order's state by the order list's order of states;
- a progress by the share of steps done, an order without steps having none;
- an age by the oldest age it shows;
- any other cell of several values by its first;
- any other text, links and badges among it, by its text regardless of case, with a run of digits within it ordered by its value, so that `#2` comes before `#10`, `AE-1/2` before `AE-1/10`, and `Fach 2` before `Fach 10`.

These columns have orders of their own:

- the item list's `stock` orders by level, most urgent first, in the order end-product-inventory "Stock levels" lists the levels, then by coverage, items without one after the others at their level;
- its `container` orders by size as end-product-inventory "Items" orders sizes;
- the bulk list's `article` and the article list's `number` order by article number, articles without one last, then by name regardless of case;
- the planning list's `number` orders by article number, and its `article` by the article's name.

Ascending, numbers and amounts come first, then dates, then text; descending reverses that whole order. Empty cells and cells reading `–` come last in either direction. Rows of equal value keep the list's default order; on the item list, they keep the order by article number, then by container, that its order summary states.

**The address.** A main list's canonical address, which its live responses push (Live lists), names `sort`, and `dir=desc` when descending, unless the order in force is its default order. It names the resolved `selected` unless the list is empty.

**Selection.** One record listed is selected, as the item list selects its items (end-product-inventory "Item list"). It is the one `selected=<key>` names among those listed; without it, or naming none of them, it is the first record listed; and there is none when the list is empty. The selected row carries `aria-current="true"`. A click without a modifier key in a row selects its record, unless it lands on a link, button, label or form control. **Keys.** Of the table's rows exactly one is in the tab order, so that Tab reaches the rows once: the row that last had the focus while the focus is in the table or since it left, and otherwise the selected row, or the first shown row when none is selected. While the focus is in a row, the arrow keys up and down move it to the shown row before or after, and `Pos1` (`Home`) and `Ende` (`End`) to the first and the last shown row, and select that row's record as a click does, also when the focus already is on that row because its details did not arrive: the focus moves at once, while the selection, the marked row and the address follow once the details have arrived, and stay as they were when they do not arrive. Enter on a row itself opens the record's own page, the page its details link to, whatever links the row holds; Enter on a link, button or form control in a row acts on that control alone. Selecting loads the record's details from the list's details endpoint into `#item-detail` in place. Once they have arrived, the record's row is marked and the address names it in `selected`. Sorting and filtering keep the selected record while the list still holds it.

A details endpoint answers an HTMX request with its pane alone, `#item-detail` for a record of the list and a nested level's own pane for a record of that level (such as the lot details of end-product-inventory "Lists by substance"), and redirects any other request to the list with `selected` naming the record and a nested level's parameter naming its record (Live lists). An unknown key answers 404. With no record selected, `#item-detail` holds a short note that none is chosen.

**Views.** Each main list shows its records in the views `Tabelle` and `Details` (`Table`, `Details`). The browser remembers the view last chosen in the list's cookie, `table` or `details`. The table view shows the table alone. The details view shows the table with the details of the selected record, which show their data in widgets (Widgets). The list opens in its cookie's view. Without the cookie, or with another value, it opens in the table view, except the planning list, which opens in the details view. The address does not name the view. In the details view, except in the narrow layout where the details stack below the table, a handle between the table and the details moves the boundary between them, dragged with a pointer or, while it has focus, with the arrow keys, between a fifth and four fifths of the split, and shows the table's share while it moves; a double click restores the default share. The browser remembers the share last set per list in the list's share cookie, named as its view cookie with `-share` for `-view`, as a whole percentage, and the list opens with it; without the cookie, or with a value outside that range, it opens with the default share. On paper a main list prints every row of its table, without the details.

**Table styles.** Every table of the application's pages but the admin's SHALL be a main table or an auxiliary table. The main tables of the main lists, the lot tables of the intermediate and commercial chemical lists' details (end-product-inventory "Lists by substance"), and the terms' table of each vocabulary page (lab-registry "Vocabulary pages") carry the class `main-table`. Every other table carries `aux-table`: in widgets, in details panes, on record pages, on lists that are not main lists, in forms, and key–value tables. No table carries both classes or neither. The main tables share one look and the auxiliary tables another.

#### Scenario: Sorting by a column
- **WHEN** the database holds batches dated 2026-01-02 and 2026-03-04 and one without a date, and a test client requests the batch list without `sort`, with `sort=date`, and with `sort=date&dir=desc`
- **THEN** the first and third answers list the batch of 2026-03-04, then that of 2026-01-02, then the undated batch, and the `Datum` header carries `aria-sort="descending"` and links to the list with `sort=date` and no `dir`
- **AND** the second answer lists 2026-01-02, then 2026-03-04, then the undated batch, its `Datum` header carries `aria-sort="ascending"` and links to the list with `sort=date&dir=desc`, and no other header carries `aria-sort`

#### Scenario: An unknown sort key
- **WHEN** a test client requests the substance list with `sort=nothing`, and the planning list with `sort=actions`
- **THEN** both lists are in their default order, the substance list's `Name` header and the planning list's `Spätester Start` header carry `aria-sort="ascending"`, and the planning list's `Maßnahmen` header holds no link

#### Scenario: Header links keep filters and selection
- **WHEN** the demo data set is written and a test client requests `/orders/?state=all&person=KL&selected=<an order of KL>`
- **THEN** every header link of the order list names `state=all`, `person=KL` and `selected` naming that order, and the filter form holds the order in force

#### Scenario: Amounts across units and text after values
- **WHEN** the database holds open vessels of `1` g, `500` mg and `20` µmol, and two commercial chemicals, one with a bottle opened on 2026-05-01 and one with a sealed bottle, and a test client requests the vessel list with `sort=amount`, and the commercial chemical list with `sort=opened`
- **THEN** the first lists `500 mg`, `1 g` and then `20 µmol`; the second lists the opened chemical before the sealed one

#### Scenario: The canonical address omits the default order
- **WHEN** a test client requests, with `HX-Request: true`, the batch list with `sort=date&dir=desc`, then with `sort=yield`, and the item list with `sort=category`
- **THEN** the first pushes `/inventory/batches/?selected=<first batch>`, the second `/inventory/batches/?sort=yield&selected=<first batch>`, and the third the item list's address with neither `sort` nor `dir`

#### Scenario: Selecting a record of a new split list
- **WHEN** the demo data set is written and a test client requests the order list, the substance list, the batch list and the vessel list, each with `selected` naming its second record
- **THEN** each list's `#item-rows` rows carry `data-item`, `hx-get` naming the list's details endpoint and `hx-trigger="item-select"`, the second row carries `aria-current="true"` and no other row does, and `#item-detail` holds that record's details

#### Scenario: Details requested without htmx
- **WHEN** a test client requests `/orders/<number>/detail/`, `/registry/substances/<id>/detail/`, `/inventory/batches/<id>/detail/`, `/inventory/vessels/<id>/detail/` and `/planning/<article number>/detail/` without HTMX headers, and each with an unknown key
- **THEN** the first five redirect to their lists with `selected` naming the record, and the others answer 404

#### Scenario: Share from the cookie
- **WHEN** a test client requests the order list in the details view with `order-list-share` set to `40`, then to `95`, then to `abc`
- **THEN** the first answer opens the split with the table's share at 40 %, and the second and third with the default share

#### Scenario: Dragging the boundary
- **WHEN** a user drags the handle of the order list's details view to the middle of the split, reloads the page, and double-clicks the handle
- **THEN** after the reload the table takes half the split, and after the double click its default share, which the next reload keeps

#### Scenario: Views from the cookie
- **WHEN** a test client requests the order list without a cookie and with `order-list-view` set to `details`, and the planning list without a cookie and with `planning-list-view` set to `table`
- **THEN** the order list opens in the table view and then in the details view, and the planning list in the details view and then in the table view

#### Scenario: Two table classes
- **WHEN** the demo data set is written and a signed-in user requests these pages:
  - each main list, and each main list's details of a record that renders every table its details can hold;
  - the overview;
  - the pages of an item, a batch that has vessels, fillings and delivery lines, a vessel, a delivery note, an order, and a substance that has procedures and sequences;
  - the consumption form of an item;
  - the historical delivery note form;
  - the lab notebooks and a notebook's page;
  - a vocabulary
- **THEN** every `table` of every answer carries exactly one of `main-table` and `aux-table`, and the tables carrying `main-table` are the main lists' tables, one per list, the lot tables in the intermediate and commercial chemical lists' details, and the vocabulary's terms' table

#### Scenario: Sorting text with numbers in it
- **WHEN** the database holds open vessels `#2` and `#10` of one substance, and a test client requests the vessel list with `sort=vessel`
- **THEN** it lists `#2` before `#10`

#### Scenario: Descending puts text first
- **WHEN** the commercial chemical list of the scenario "Amounts across units and text after values" is requested with `sort=opened&dir=desc`
- **THEN** it lists the sealed chemical before the opened one

#### Scenario: Fixed column widths on screen
- **WHEN** a test inspects `lab.css` and requests every main list, the intermediate and commercial chemical lot tables and every vocabulary page
- **THEN** `.main-table` declares `table-layout: fixed` and `<col>` width rules strictly inside `@media screen` (not in `@media print`), and every `table.main-table` of those pages holds a `<colgroup>` with one `<col>` per column

#### Scenario: Nothing matches the filter
- **WHEN** the demo data set is written and a test client requests each main list with a filter in force that no record matches, the order list with `q=zzzz&sort=number`
- **THEN** each list's `#item-rows` holds one row, its one cell spanning every column and saying `Keine Treffer für diesen Filter`, with a link `Filter zurücksetzen`; on the order list it leads to `/orders/?sort=number`

#### Scenario: An empty list without a filter
- **WHEN** the database holds no batch and no notebook, and a test client requests the batch list and the notebook list
- **THEN** each list's `#item-rows` holds one row saying `Keine Einträge` and no link

#### Scenario: Keys on a main list
- **WHEN** the notebook list lists `AE-1`, `AE-2` and `CE-1` with `AE-2` selected, and the page's script runs
- **THEN** `AE-2`'s row is the only row in the tab order; with the focus on it, `Ende` selects `CE-1` and puts the focus on its row, which is then the only row in the tab order, and the address names `CE-1`; `Pos1` then selects `AE-1`, the up arrow leaves `AE-1` selected, and Enter opens `/journal/AE-1/`

#### Scenario: Enter opens the record, not the row's first link
- **WHEN** the item list's script runs and lists an item without an article number, and the bulk list's script runs and lists a vessel, and the user presses Enter with the focus on the item's row, and then on the vessel's row
- **THEN** the first opens the item's page `/inventory/items/<id>/`, not its article's page, and the second the vessel's page `/inventory/vessels/<id>/`, not its article's

#### Scenario: Enter on a link in a row
- **WHEN** the item list's script runs and the focus is on the name link in an item's row, and the user presses Enter
- **THEN** the browser opens the article's page that the name links to, not the item's page

#### Scenario: Reset only under a filter
- **WHEN** the demo data set is written and a test client requests each main list without parameters and with a filter in force that some record matches
- **THEN** the first answers offer no `Zurücksetzen` and the second each offer it in the summary, linking to the list without its filter parameters and with the selected record

### Requirement: Searchable choices
Every drop-down choice among records on a lab form for entering, changing, booking or reversing data SHALL be searchable: among substances, items, batches, vessels, runs, accounts, synthesis sequences, scope entries, lab notebook entries and the terms of a vocabulary, wherever such a form offers it; the filters of the lists and choices offered as a list of check boxes, such as the deliveries of a collection, are not drop-down choices: a user types into the choice, and it offers only the options whose label contains the typed text as typed, spaces included, regardless of case, in their native order and groups; the arrow keys move among them, and Enter or a click chooses one. Escape while the list is open closes the list alone and leaves the focus in the choice; only a further Escape acts on a dialog (Form dialogs). Typing a search changes nothing in the form; choosing or removing an option is a change of the form. A searchable choice offers only its options: text that is no option is not submitted. A multiple choice shows each chosen option as a removable entry. The form submits what the underlying `select` control submits. Choices among a few fixed values, such as a unit, a source, a status, a priority or a quarter, stay native controls; a choice between two modes that switches which of a form's fields apply, the source on `Neue Charge` and the mode on `Neues Gefäß` (end-product-inventory "Inventory forms"), is a pair of radio buttons shown as one switch rather than a field. A searchable choice starts closed when its form opens, with its search text empty, whether or not it has an option chosen, the dialog's first focus included, and opens when the user clicks it, types into it or presses the down arrow in it. A searchable choice and a native choice look like the form's text fields: the same height, type size, border and focus ring, in light and dark mode. An optional choice's labelled empty option, such as `–` or `unbekannt`, can be chosen again after another option was chosen, and then submits nothing. A script that changes a choice's options, such as narrowing a row's batches to its item or the new-item form's batches to its substance, changes what the searchable choice offers too: it never offers an option the native control hides or disables, and a chosen option no longer offered is cleared in both. The scripts that searchable choices need are loaded on every lab page, so that a form opened in a dialog over any page has them.

#### Scenario: Searchable choices marked
- **WHEN** a signed-in user requests the new-item, new-batch, new-order, new-substance, historical delivery note and open-delivery forms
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
- **WHEN** a signed-in user requests the new-order form, the new-notebook form, the new-substance form and a substance's edit form, the new-term form of the chemical classes, the new-batch form, an item's filling and correction forms and a vessel's withdrawal and transfer forms
- **THEN** the assignee, the sequence, the notebook's owner, the inventory group, the term's parent, the filling's vessel, the correction's batch, the withdrawal's run and the transfer's target vessel are marked as searchable choices, and the order's priority, the batch's source and the units are not

#### Scenario: A chosen picker starts closed
- **WHEN** a signed-in user selects an item of `(E)-Cinnamic acid` in the item list, opens `Neues Gebinde`, and then clicks the article choice
- **THEN** the choice shows the article with its list closed when the dialog opens, and its list opens on the click

#### Scenario: An empty picker starts closed
- **WHEN** a signed-in user opens `Neuer Auftrag` from the order list, and then presses the down arrow in its substance choice
- **THEN** the substance choice has the focus with its list closed and its search text empty when the dialog opens, and its list opens on the down arrow

### Requirement: Amount fields
Every field of a lab form that takes a decimal amount SHALL carry `inputmode="decimal"` and accept the decimal separator of the interface language, and every field that takes a whole count `inputmode="numeric"`. An amount and the unit choice that belongs to it show as one group, the unit after the amount, each control once with its own label and errors: the size and unit of a new item, the amount and unit of a new batch and of a new vessel, and the yield and its unit of a made batch's edit. An amount whose unit the record fixes shows that unit beside the field: the amount of a withdrawal and of a transfer in the source vessel's unit, and the amount of a vessel's correction in the vessel's unit.

#### Scenario: Input modes
- **WHEN** a signed-in user requests the filling form, the correction form and the consumption form of an item, the historical delivery note form and the withdrawal form of a vessel
- **THEN** the filling's amount and the withdrawal's amount carry `inputmode="decimal"`, and the filling's count, the correction's count, the consumption's count and every row's count carry `inputmode="numeric"`

#### Scenario: Unit beside the amount
- **WHEN** a signed-in user requests the withdrawal form and the transfer form of a vessel in `g`, the new-batch form and the new-item form
- **THEN** the withdrawal's and the transfer's amounts show `g` beside them, and the new batch's amount and unit and the new item's size and unit each show as one group in which each control appears once with its label

### Requirement: Application settings
The `orgsyndb_web` package SHALL store application-wide and per-user settings in the database (`Setting`, with a setting `key`, a nullable `user` foreign key cascading on delete, and change history) backed by a typed Python registry of known settings, their scope (`global` or `user`), their defaults, and their validators (`orgsyndb_web.lab_settings`). At most one global row (`user` null) exists per key, and at most one personal row exists per `(key, user)`. Reading a `user`-scoped setting for a user returns that user's non-empty stored override, else the non-empty global override, else the registered default; reading a `global` setting returns the non-empty global override or the default. Reading or writing an unknown key raises `KeyError`, writing a personal override for a `global` setting raises `ValueError`, and writing a value that fails its validator raises `ValidationError`.

The registry SHALL define the numbering format settings `article_number_format` (global, default `CH-{n:04d}`, forbidding `{initials}`), `delivery_note_number_format` (global, default `LS-{n:03d}`, forbidding `{initials}`), and `batch_number_format` (user-scoped, default `{initials}{n:04d}`, permitting at most one `{initials}`), and `flask_remainder_percent` (global, default `5`), the share of a flask's opening amount, in percent, up to which its rest is written off when its order ends (task-tracker "Order record"), validated to be a number from 0 to 100 with up to two decimal places. Every numbering format is validated to have no leading or trailing whitespace or control characters, to hold a single `{n}` or `{n:0<width>d}` counter placeholder (width 1 to 10) with no unknown placeholders, and to keep its minimum generated length within 30 characters.

#### Scenario: Setting defaults, overrides and validation
- **WHEN** no `Setting` row exists for `delivery_note_number_format`, then a valid override `DN-{n:04d}` is saved, and then an invalid format (`DN-no-counter`, ` CH-{n:04d}`, `{initials}-{n:03d}` on `article_number_format`, or a 28-char prefix with `{n:04d}`) or an unknown key is written
- **THEN** the first read returns `LS-{n:03d}`, the second returns `DN-{n:04d}` with a history entry recorded, every invalid format raises `ValidationError`, and the unknown key raises `KeyError`

#### Scenario: Per-user setting resolution and scope enforcement
- **WHEN** `batch_number_format` has a global override `LAB-{n:04d}` and a personal override for user `KL` of `KL-{n:03d}`, and a personal override is attempted for `article_number_format`
- **THEN** reading `batch_number_format` returns `KL-{n:03d}` for `KL` and `LAB-{n:04d}` for another user, and setting a personal override on `article_number_format` raises `ValueError`

#### Scenario: The flask remainder share
- **WHEN** no `Setting` row exists for `flask_remainder_percent`, then `2.5` is saved, and then `-1`, `101` and `fünf` are written
- **THEN** the first read returns `5`, the second `2.5`, and each of the three raises `ValidationError`

### Requirement: Maintenance page
The application SHALL have a maintenance section, `Wartung` (`Maintenance`), which collects the lab's actions for catching up records after the fact, each a tab of the section. Its first tab, `Historische Lieferscheine` (`Historical delivery notes`), counting the historical delivery notes, is `/maintenance/`, a main list (Main lists) of the historical delivery notes, newest first, each with its number linking to the note's page with `?from=maintenance` (Back links), its date, its recipient and its number of lines, and marks a reversed one. GET parameters filter it and keep their values: `q`, text found regardless of case in the number or the recipient's label or German label, and `recipient`, the ID of a recipient, offered among the recipients of historical notes. The details of the selected note show it as the delivery list's details show a note, their link to the note's page carrying `?from=maintenance` too; `/maintenance/<id>/detail/` answers 404 for an id that names no historical delivery note. For a signed-in user the section offers the historical delivery note form (end-product-inventory "Inventory forms") as its primary button, which opens in a dialog over the page (Form dialogs); a saved note appears in the list. A reader who is not signed in sees the list without the form. The navigation links the page (Navigation).

#### Scenario: The maintenance page
- **WHEN** the demo data set is written and a test client requests the maintenance page signed in as `KL`, and once not signed in
- **THEN** both pages list every historical delivery note of the data set, newest first, each linking to its page with `?from=maintenance`, the reversed copy marked as reversed, and no delivery note that is not historical
- **AND** the first offers the historical delivery note form, opening in a dialog, and the second does not

#### Scenario: Historical notes filtered
- **WHEN** the database holds historical notes to `AK Weber` and to `Produktion` and a current note to `AK Weber`, and a test client requests the maintenance page with `recipient` naming `AK Weber`, and with `q=produktion`
- **THEN** the first lists the historical note to `AK Weber` alone and the second the one to `Produktion` alone

#### Scenario: Details of a historical note
- **WHEN** a test client requests `/maintenance/<id>/detail/` with `HX-Request: true` for a historical note, for a current note and without HTMX headers for the historical note
- **THEN** the first answers the pane with the note's lines and a link to the note's page with `?from=maintenance`, the second 404, and the third redirects to `/maintenance/?selected=<id>`

### Requirement: Navigation
The application SHALL show one navigation on every page with the shell, defined once in the package `orgsyndb_web`, which alone decides its entries, their labels, their order, their grouping and the section each link stands for. The navigation is a `nav` labelled `Website` (`Site`), listing groups in order, each as its label followed by a list of its links. A link has a URL and may list the path prefixes of its section; without them its URL is its sole prefix, and an empty list confines its section to its own page. Every page whose path begins with one of a link's prefixes lies in that link's section.

The navigation reaches the overview, every main list (Main lists), the lab notebooks, the substances, the procedures, the sequences, every vocabulary and the maintenance page (Maintenance page): each is a link's page, or a page that a link of a section navigation on a link's page leads to. A section navigation is a `nav` element inside the page's `main`; the vocabulary pages' links (lab-registry "Vocabulary pages") are one. Every page of the lab with the shell, the account pages excepted, lies in exactly one link's section: exactly one link has the page's path as its URL or as the continuation of one of its prefixes.

The link whose URL is the page's own path carries `aria-current="page"`. Otherwise the link whose section the page lies in carries `aria-current="true"`. No other link carries `aria-current`.

#### Scenario: One navigation
- **WHEN** a test client requests every page of the application that the navigation links
- **THEN** each answers 200, and each page's header holds one `nav` labelled `Website` listing groups, each a label followed by a list of links, and no link to `/help/`, `/collection/` or a path under `/lab/`

#### Scenario: Everything is reachable
- **WHEN** the demo data set is written and a test client requests every page the navigation links, and every page a link of a section navigation on those pages leads to
- **THEN** the pages requested include the overview, every main list, the notebook list, the substance list, the procedure list, the sequence list, every vocabulary's page and the maintenance page

#### Scenario: Every lab page lies in a section
- **WHEN** the demo data set is written and a test client requests every main list, the overview, the notebook list and a notebook's page, every vocabulary page, the maintenance page, and one record page of each kind: a substance, a procedure, a sequence, an order, an article, an item, a delivery note, a batch and a vessel
- **THEN** for each page exactly one link of the navigation's definition has the page's path as its URL or begins it with one of its prefixes, counted independently of the marking, and on the page that link, and no other, carries `aria-current`: `page` when the path is its URL, `true` otherwise

#### Scenario: Current link
- **WHEN** a test client requests every page the navigation links, and a page inside the section of each link that has one
- **THEN** on each page the link to the page's own path, where there is one, carries `aria-current="page"`; otherwise the link whose section the page lies in carries `aria-current="true"`; and no other link carries `aria-current`

### Requirement: Paths
The application SHALL serve everything from the site's root: its views, `/accounts/login/`, `/accounts/logout/` and `/accounts/password/`, the admin at `/admin/`, and its static files at `/static/`. `/` shows the lab's overview (lab-overview "Overview page"). Any other path answers 404, `/lab`, `/lab/` and every path below it and `/analytics/` included; Django's own redirects stay, such as a missing trailing slash and the admin's sign-in.

#### Scenario: Entry and outside paths
- **WHEN** a test client requests `/`, `/summary/`, `/lab`, `/lab/`, `/lab/tasks/`, `/tasks/` and `/analytics/`
- **THEN** the first answers 200 with a `section.lab-overview` and the others answer 404

### Requirement: Choices set by the opener
A lab form for creating a record whose query fills in a choice among records, such as `?article=<id>` on the new-item form, `?substance=<id>` on the new-batch and new-order forms or `?sequence=<ID>` on the new-order form, SHALL fix that choice when the query also names `fixed=1` and the value names a record the choice offers. A fixed choice is not shown, and neither is a sub-dialog link beside it, whatever the form's own requirement offers there; the form names the record under its heading; and the form saves that record whatever its input posts, after errors and after `Speichern und weitere` too. Choices that depend on a fixed choice offer what it allows, such as the new-item form's batches those of the fixed article's substance. A value that names no record the choice offers fixes nothing, and the form fills it in as its own requirement says. Without `fixed=1` the query fills in the choice, which the user may change.

Every link on a record's page, and in a record's details on a main list, that opens a creation form filled in with that record, or with its substance or article, carries `fixed=1`: `Synthese planen` (task-tracker "Planning an order from a record", production-planning "Planning list"), `Neues Gebinde` of an article (end-product-inventory "Article page", "Article list"), `Neue Charge` and `Wareneingang` in the details of the lists by substance (end-product-inventory "Lists by substance") and `Neue Charge` on an item's page. A link inside a form, such as `Neue Charge` on a delivery row, and `Abgabe buchen` of an item, whose form takes more rows, fill in without fixing.

A main list's button that opens a creation form for records related to its rows, `Neues Gebinde` on the item list, `Neue Charge` on the batch list and `Neue Charge` and `Wareneingang` on the lists by substance, opens the form filled in, without fixing, with the selected row's article or substance: the selected item's article, the selected batch's substance or the selected substance, when the list shows a selected row; otherwise it opens the form as its link names it. Every other button that opens a creation form, such as `Neuer Artikel` on the article list or `Neuer Auftrag` on the order list, opens it without the selection.

#### Scenario: A substance fixed from its page
- **WHEN** a signed-in user requests `/orders/new/?substance=<id>&fixed=1`, `<id>` the ID of `(E)-Cinnamic acid`, and posts it with another substance's ID as `substance`
- **THEN** the form shows no substance choice and no `Neue Substanz`, names `(E)-Zimtsäure` under its heading, and the saved order's substance is `(E)-Cinnamic acid`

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

### Requirement: Preview answers
A form in a dialog that shows a live preview, such as the rows of a delivery note or a booking preview, SHALL keep the user's input and the preview last shown when a preview request gets an error answer, and SHALL say so at the dialog's top, above the fields, with a notice of the kind a save shows there (Form dialogs). An answer refusing a user no longer signed in shows `Sitzung abgelaufen` (`Session expired`), as on a save. Any other error answer shows `Vorschau nicht verfügbar` (`Preview unavailable`), saying that the preview shown may be out of date and the input is kept. A request superseded by a newer one shows nothing. The notice goes once a later preview is answered, and as a save's notice does.

#### Scenario: Session ended before a preview
- **WHEN** a signed-in user edits a row of the historical delivery note form in its dialog after the session has ended
- **THEN** the dialog keeps the form with its input and preview and shows `Sitzung abgelaufen` at its top

#### Scenario: Server error on a preview
- **WHEN** a preview request of a form in a dialog gets a server error answer
- **THEN** the dialog keeps the form with its input and preview and shows `Vorschau nicht verfügbar` at its top, and the notice goes once the next preview is answered

### Requirement: Action menus
Each pop-up that a button on a lab page opens to offer links or buttons, such as `Aktionen` (`Actions`) in a details pane, a stage's `⋯`, a run's `Entnahme buchen` (`Book a withdrawal`), a procedure's actions and the item list's `Bestandsstatus` (`Stock status`) filter, SHALL be a menu: the pop-up carries `role="menu"`, named by its button, each link and button in it `role="menuitem"`, and each group of them `role="group"` with its label; its button carries `aria-haspopup="menu"` and `aria-expanded`, `true` while the menu is open and `false` otherwise, also after the page updates the button or the menu in place while the menu is open. Opening the menu, with a click, Enter or Space on its button, or the down arrow on it, puts the focus on its first item. While the focus is in the menu, the arrow keys up and down move it to the previous and the next item, from the last to the first and back, and `Pos1` (`Home`) and `Ende` (`End`) to the first and the last; Enter chooses the focused item as a click does. Escape closes the menu and puts the focus on its button; Tab and Shift+Tab close it and move the focus on from its button, forwards or backwards, as from the button with the menu closed.

#### Scenario: A details pane's actions by keyboard
- **WHEN** a signed-in user's page shows the details of an open vessel, whose `Aktionen` offer `Umfüllen`, `Korrigieren` and `Bearbeiten`, the focus is on `Aktionen` and the user presses Enter
- **THEN** the menu, named `Aktionen`, opens with `aria-expanded="true"` on the button and the focus on `Umfüllen`; the up arrow moves the focus to `Bearbeiten`, `Pos1` to `Umfüllen`, and Escape closes the menu with `aria-expanded="false"` and the focus on `Aktionen`

#### Scenario: A menu stays open through a live update
- **WHEN** the item list's `Bestandsstatus` menu is open and a search typed before it opened updates the list in place
- **THEN** the menu is still open and `Bestandsstatus` still carries `aria-expanded="true"`

#### Scenario: Tab leaves a menu
- **WHEN** the item list's `Bestandsstatus` menu is open with the focus on its first entry, and the user presses Tab
- **THEN** the menu closes and the focus is on the first element after `Bestandsstatus` in the tab order

#### Scenario: Menus carry their roles
- **WHEN** a signed-in user requests the item list, the details of a running order, and the page of a running order whose run can book a withdrawal
- **THEN** each pop-up of `Bestandsstatus`, `Aktionen`, a stage's `⋯` and `Entnahme buchen` carries `role="menu"` and has the name its button shows, `Bestandsstatus` for the stock filter, each link and button in it `role="menuitem"`, the substances' groups of `Entnahme buchen` `role="group"` with the substance's name as label, and each button opening one `aria-haspopup="menu"` and `aria-expanded="false"`

### Requirement: Accessible names
Every header cell of a table on a lab page SHALL hold text, hidden from view where its column shows none, such as `Aktionen` (`Actions`) over the buttons of a form's rows.

#### Scenario: A row form's button column
- **WHEN** a signed-in user requests the reagents form of a draft procedure, `/procedures/<key>/revisions/<number>/reagents/`
- **THEN** its table of rows has a last header cell over the rows' buttons whose text is `Aktionen`, hidden from view, and no header cell of the page is without text

