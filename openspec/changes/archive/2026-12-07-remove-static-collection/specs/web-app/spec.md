## ADDED Requirements

### Requirement: Navigation
The application SHALL show one navigation on every page with the shell, defined once in the package `orgsyndb_web`, which alone decides its entries, their order, their grouping and the section each link stands for. An entry is a link, with a URL, or a group, a label over a list of links. A link may list the paths of its section: every path that begins with one of them lies in that section. The navigation is a `nav` labelled `Website` (`Site`), listing the groups in order, each as its label followed by a list of its links:

- `Labor` (`Lab`): `Übersicht` (`Overview`), `/lab/`; `Synthese` (`Synthesis`), `/lab/planning/`, its section `/lab/planning/` and `/lab/tasks/`; `Wartung` (`Maintenance`), `/lab/maintenance/`;
- `Bestand` (`Stock`): `Endprodukte` (`End products`), `/lab/inventory/end-products/`, its section `/lab/inventory/end-products/`, `/lab/inventory/deliveries/` and `/lab/inventory/items/`; `Laborlager` (`Lab stock`), `/lab/inventory/intermediates/`, its section `/lab/inventory/intermediates/`, `/lab/inventory/chemicals/`, `/lab/inventory/batches/` and `/lab/inventory/vessels/`; `Substanzen` (`Substances`), `/lab/registry/`, its section `/lab/registry/substances/`;
- `Stammdaten` (`Master data`): the vocabularies' pages, each its own section: `Stoffklassen` (`Chemical classes`), `Bestandsgruppen` (`Inventory groups`), `Projekte` (`Projects`), `Reaktionstypen` (`Reaction types`), `Artikelkategorien` (`Article categories`), `Empfänger` (`Recipients`), `Lieferanten` (`Suppliers`) and `Lagerorte` (`Storage places`), under `/lab/registry/`, then `Laborjournale` (`Lab notebooks`), `/lab/journal/`.

The link whose URL is the page's own path carries `aria-current="page"`. Otherwise the link whose section the page lies in carries `aria-current="true"`. No other link carries `aria-current`.

#### Scenario: One navigation
- **WHEN** a test client requests every page of the application that the navigation links
- **THEN** each page's header holds one `nav` listing the three groups with their links in the stated order, and no link to `/procedures/`, `/sequences/`, `/help/` or `/lab/collection/`

#### Scenario: Current link
- **WHEN** a test client requests every page the navigation links, and a page inside the section of each link that has one
- **THEN** on each page the link to the page's own path, where there is one, carries `aria-current="page"`; otherwise the link whose section the page lies in carries `aria-current="true"`; and no other link carries `aria-current`

## MODIFIED Requirements

### Requirement: Application project
`webapp/` SHALL hold a Django project: `pyproject.toml`, declaring the Python it requires and naming Django, django-simple-history, psycopg, gunicorn and whitenoise as dependencies; `uv.lock`; `manage.py`; and the packages `orgsyndb_web`, which holds the settings, the URLs and the page shell, `accounts` and `tasks`. The application's tests live in `webapp/tests/` as `unittest.TestCase` classes, and `uv run pytest` in `webapp/` runs them, except the tests marked `demo_data`, which write the demo data set, and those marked `browser`, which drive the lab's pages in a headless Chromium; `uv run pytest -m demo_data` and `uv run pytest -m browser` run those.

#### Scenario: Project file
- **WHEN** a test reads `webapp/pyproject.toml`
- **THEN** `requires-python` is set and the dependencies name the five packages

#### Scenario: Browser tests run on request
- **WHEN** `uv run pytest --collect-only -q` and `uv run pytest -m browser --collect-only -q` run in `webapp/`
- **THEN** the first collects no test marked `browser` and the second collects only tests marked `browser`, at least one of them

### Requirement: Settings from the environment
The settings SHALL come from these environment variables:

- `ORGSYNDB_SECRET_KEY`: Django's secret key; required unless `ORGSYNDB_DEBUG` is true.
- `ORGSYNDB_DEBUG`: a flag, default false.
- `ORGSYNDB_DATABASE_URL`: `postgres://<user>:<password>@<host>[:<port>]/<name>`, the PostgreSQL database; default `postgres://lab:lab@localhost:5432/lab`, the local development database.
- `ORGSYNDB_ALLOWED_HOSTS`: the host names the site is reached by, separated by commas; required unless `ORGSYNDB_DEBUG` is true, when it defaults to `localhost,127.0.0.1`.
- `ORGSYNDB_DEMO`: a flag, default false, that permits writing the demo data (lab-demo "Demo data command").
- `ORGSYNDB_LANGUAGE`: the interface language (Interface language), `de` or `en`, default `de`.

A flag takes `1`, `true`, `yes` or `on` for true and `0`, `false`, `no` or `off` for false, regardless of case, and its default when unset or empty. A missing secret key or host list, a malformed flag, a language other than `de` and `en`, or a database URL of another scheme stops the start with a message naming the variable. A request forwarded with `X-Forwarded-Proto: https` counts as secure. The time zone is `Europe/Berlin`.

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
- **WHEN** a test loads the settings with `ORGSYNDB_LANGUAGE` unset, set to `en` and set to `fr`
- **THEN** the first gives `de`, the second `en`, and the third fails naming `ORGSYNDB_LANGUAGE`

### Requirement: Paths under /lab/
The application SHALL serve everything under `/lab/`: its views, `/lab/accounts/login/`, `/lab/accounts/logout/` and `/lab/accounts/password/`, the admin at `/lab/admin/`, and its static files at `/lab/static/`. `/lab/` shows the lab's overview (lab-overview "Overview page"). Any other path answers 404.

#### Scenario: Entry and outside paths
- **WHEN** a test client requests `/lab/`, `/procedures/` and `/lab/summary/`
- **THEN** the first answers 200 with a `section.lab-overview` and the others answer 404

### Requirement: Accounts and sign-in
The user model SHALL be `accounts.User`, Django's user with a user name of at most 40 letters and digits, single `.`, `-` or `_` allowed between them, unique regardless of case, fixed once the account exists, and with an added `initials`: one to five letters or digits, unique regardless of case, stored in upper case. An account's email address may be empty. A user's display name is the full name, or the user name when that is empty. There is no page for creating one's own account; staff create accounts in the admin. A person signs in with user name and password, signs out with a POST, and changes their own password at `/lab/accounts/password/`. An account without a usable password cannot sign in and can still be named on records. The session and CSRF cookies have the path `/lab/`.

#### Scenario: Initials
- **WHEN** a test creates a user with initials `kl` and then another with `KL`
- **THEN** the first is stored as `KL` and the second fails validation

#### Scenario: Account without a password
- **WHEN** a test creates an account with an unusable password and posts its user name to the sign-in page
- **THEN** sign-in fails, and the account is offered as assignee in the task form

#### Scenario: User names
- **WHEN** a staff user creates accounts in the admin named `a.example`, `a..b`, `-ab`, `ab-` and `Ä.müller`, and then changes the user name of `a.example`
- **THEN** only `a.example` is created, and its user name cannot be changed

#### Scenario: User names differing in case
- **WHEN** a staff user creates the account `alice` and then `Alice`
- **THEN** the second fails validation

#### Scenario: Cookie path
- **WHEN** a test client signs in
- **THEN** the session cookie and the CSRF cookie have the path `/lab/`

#### Scenario: Email addresses
- **WHEN** a staff user gives one account the address `kl@example.org`, then another `KL@Example.org`, and leaves two more without an address
- **THEN** all four are saved

### Requirement: Permissions
Pages that show data SHALL need no sign-in. Every page and action that changes data needs a signed-in user: a request without one, GET or POST, redirects to the sign-in page with `next` set to the requested path and changes nothing; a request for a form in a dialog leads the page it was made from to the sign-in page instead, with `next` set to that page's address, and a form saved in a dialog, or a sub-dialog's form requested from one, changes nothing and keeps the dialog with its input (Form dialogs). The admin needs staff status. The views offer no deletion; staff delete in the admin.

#### Scenario: Form without sign-in
- **WHEN** a test client that is not signed in requests and posts `/lab/tasks/new/`
- **THEN** both redirect to `/lab/accounts/login/?next=/lab/tasks/new/` and no task exists

### Requirement: Interface language
Every text the application shows SHALL come from its translations, German and English, in the language `ORGSYNDB_LANGUAGE` names (Settings from the environment). The German texts are those the requirements name; the English ones follow in parentheses. A page has `<html lang="<language>">` and answers with that language as `Content-Language`. Dates show as `03.11.2026` in German and `2026-11-03` in English.

#### Scenario: English site
- **WHEN** `ORGSYNDB_LANGUAGE` is `en` and a test client requests `/lab/tasks/`
- **THEN** the page has `<html lang="en">`, answers with `Content-Language: en`, the navigation's group labels read `Lab`, `Stock` and `Master data`, the sign-in link reads `Sign in` and a start date of 3 November 2026 shows as `2026-11-03`

#### Scenario: German by default
- **WHEN** `ORGSYNDB_LANGUAGE` is unset and a test client requests `/lab/tasks/`
- **THEN** the page has `<html lang="de">`, answers with `Content-Language: de`, and the navigation's group labels read `Labor`, `Bestand` and `Stammdaten`

### Requirement: Page shell
Every page but the admin's SHALL link, from `/lab/static/site/`, `tokens.css`, `base.css`, `screen.css` with `media="screen"` and `print.css` with `media="print"`, all collected from `webapp/orgsyndb_web/static/site/`, then `/lab/static/tom-select/tom-select.css`, and then `/lab/static/lab.css`, and load `/lab/static/site/site.js`, then htmx, Stimulus, Tom Select, and then `/lab/static/lab.js`, all but `site.js` with `defer` (Scripts). Every such page holds a skip link to `#main`, a `header.site-header`, exactly one `main` with `id="main"`, a `<meta name="viewport" content="width=device-width, initial-scale=1">` and a `<meta name="color-scheme" content="light dark">`. The header holds the sidebar's toggle, a button `Menü` (`Menu`) whose state `site.js` keeps in the browser's local storage for the host and reports in `aria-expanded`; the site title `OrgSynDB`, linking to `/lab/`; the navigation (Navigation), the header's only `nav`; and the signed-in user's initials and a sign-out button, or a link `Anmelden` (`Sign in`). No page of the application holds a search form in its header. A message confirming a saved change shows above the content. The admin keeps Django's own pages and scripts. Nothing the application serves or renders reads a file outside `webapp/`.

#### Scenario: Shell
- **WHEN** a test client requests `/lab/tasks/` signed in as `KL` and once not signed in
- **THEN** both pages link the six stylesheets in that order, hold the skip link, the site title linking to `/lab/`, no `form.site-search` and one `nav`, the first shows `KL` and a sign-out form and the second a link to the sign-in page

#### Scenario: Scripts on every page
- **WHEN** a test client requests the item list, an item's page and `/lab/planning/`
- **THEN** each loads `/lab/static/site/site.js`, and then `/lab/static/htmx/htmx.min.js`, `/lab/static/stimulus/stimulus.umd.js`, `/lab/static/tom-select/tom-select.complete.min.js` and `/lab/static/lab.js`, the last four with `defer`

### Requirement: Maintenance page
`/lab/maintenance/` SHALL show the page `Wartung` (`Maintenance`), which collects the lab's actions for catching up records after the fact. It lists `Historischer Lieferschein` (`Historical delivery note`), saying that it enters a delivery note from before the lab booked its deliveries, which records consumption and changes no stock, and, for a signed-in user, links it to the historical delivery note form (end-product-inventory "Inventory forms"), which opens in a dialog over the page (Form dialogs). The navigation links the page (Navigation).

#### Scenario: The maintenance page
- **WHEN** a test client requests `/lab/maintenance/` signed in as `KL`, and once not signed in
- **THEN** both pages are headed `Wartung`, name `Historischer Lieferschein`, and carry the navigation link to `/lab/maintenance/` with `aria-current="page"`; the first links `Historischer Lieferschein` to `/lab/inventory/deliveries/historical/`, opening in a dialog, and the second does not link it

### Requirement: Main lists
The lists of this table SHALL be the lab's main lists:

| List | Path | Columns by key | Default order | Details of a record | View cookie |
|---|---|---|---|---|---|
| item list | `/lab/inventory/end-products/` | `number`, `name`, `category`, `container`, `stock`, `mean_year`, `this_year`, `coverage`, [`location`,] `place`, `bulk` | `category` ascending | `/lab/inventory/items/<id>/detail/` | `item-list-view` |
| bulk list | `/lab/inventory/end-products/bulk/` | `article`, `vessel`, `batch`, `source`, `amount`, `location`, `date`, (`fills`) | `article` ascending | `/lab/inventory/end-products/bulk/<id>/` | `bulk-list-view` |
| article list | `/lab/inventory/end-products/articles/` | `number`, `name`, `category`, `introduced`, `first_delivery` | `number` ascending | `/lab/inventory/end-products/articles/<key>/` | `article-list-view` |
| delivery list | `/lab/inventory/deliveries/` | `number`, `date`, `recipient`, `lines` | `date` descending | `/lab/inventory/deliveries/<id>/detail/` | `delivery-list-view` |
| intermediate list | `/lab/inventory/intermediates/` | `substance`, `amount`, `vessels`, `location`, `source`, `age` | `substance` ascending | `/lab/inventory/intermediates/<key>/` | `intermediate-list-view` |
| commercial chemical list | `/lab/inventory/chemicals/` | `substance`, `group`, `amount`, `vessels`, `location`, `suppliers`, `opened` | `substance` ascending | `/lab/inventory/chemicals/<key>/` | `chemical-list-view` |
| batch list | `/lab/inventory/batches/` | `batch`, `name`, `article`, `source`, `notebook`, `date`, `yield`, `stock` | `date` descending | `/lab/inventory/batches/<id>/detail/` | `batch-list-view` |
| vessel list | `/lab/inventory/vessels/` | `vessel`, `name`, `kind`, `batch`, `source`, `amount`, `location`, `date` | `name` ascending | `/lab/inventory/vessels/<id>/detail/` | `vessel-list-view` |
| planning list | `/lab/planning/` | `article`, `runway`, `synthesis`, `start`, `priority`, `tasks`, (`actions`) | `start` ascending | `/lab/planning/<article number>/detail/` | `planning-list-view` |
| task list | `/lab/tasks/` | `number`, `product`, `priority`, `assignee`, `started`, `ended`, `progress`, `batch`, `report`, `qc`, `state` | `priority` ascending | `/lab/tasks/<number>/detail/` | `task-list-view` |
| substance list | `/lab/registry/` | `name`, `short_name`, `group`, `classes`, `formula`, `molar_mass` | `name` ascending | `/lab/registry/substances/<key>/detail/` | `substance-list-view` |

The keys name a list's columns in the order its spec states them. A key in parentheses names a column that does not sort; a key in brackets names a column shown conditionally as the list's spec states (`location` on the item list when items span more than one top-level storage location or when `location` is filtered).

**The main table.** Each main list shows its records in one table, its main table, a `table.main-table`. Its header row is in `#item-head` and its body is `#item-rows`. Each row of the body holds one record and carries `data-item` with the record's key: the id of an item, vessel, delivery note or batch, the key of a substance, the key of an article's substance on the article list, the number of a task, or the article number of an article on the planning list. The table shares a split layout with the details pane `#item-detail`, which carries `data-item` with the key of the record whose details it holds. The list marks its count, `#item-rows` and `#item-detail` as refreshed parts (Form dialogs). On screen, `.main-table` uses `table-layout: fixed` with ellipsis overflow and explicit `<colgroup>` column widths on every main list table (keeping a flexible column for the primary name/label) so filtering or sorting does not shift column widths; on paper, the table keeps automatic layout and cell wrapping.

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

**Table styles.** Every table of the pages under `/lab/` but the admin's SHALL be a main table or an auxiliary table. The main tables of the main lists, and the lot tables of the intermediate and commercial chemical lists' details (end-product-inventory "Lists by substance"), carry the class `main-table`. Every other table carries `aux-table`: in widgets, in details panes, on record pages, on lists that are not main lists, in forms, and key–value tables. No table carries both classes or neither. The main tables share one look and the auxiliary tables another.

#### Scenario: Sorting by a column
- **WHEN** the database holds batches dated 2026-01-02 and 2026-03-04 and one without a date, and a test client requests the batch list without `sort`, with `sort=date`, and with `sort=date&dir=desc`
- **THEN** the first and third answers list the batch of 2026-03-04, then that of 2026-01-02, then the undated batch, and the `Datum` header carries `aria-sort="descending"` and links to the list with `sort=date` and no `dir`
- **AND** the second answer lists 2026-01-02, then 2026-03-04, then the undated batch, its `Datum` header carries `aria-sort="ascending"` and links to the list with `sort=date&dir=desc`, and no other header carries `aria-sort`

#### Scenario: An unknown sort key
- **WHEN** a test client requests the substance list with `sort=nothing`, and the planning list with `sort=actions`
- **THEN** both lists are in their default order, the substance list's `Name` header and the planning list's `Spätester Start` header carry `aria-sort="ascending"`, and the planning list's `Maßnahmen` header holds no link

#### Scenario: Header links keep filters and selection
- **WHEN** the demo data set is written and a test client requests `/lab/tasks/?state=all&person=KL&selected=<a task of KL>`
- **THEN** every header link of the task list names `state=all`, `person=KL` and `selected` naming that task, and the filter form holds the order in force

#### Scenario: Amounts across units and text after values
- **WHEN** the database holds open vessels of `1` g, `500` mg and `20` µmol, and two commercial chemicals, one with a bottle opened on 2026-05-01 and one with a sealed bottle, and a test client requests the vessel list with `sort=amount`, and the commercial chemical list with `sort=opened`
- **THEN** the first lists `500 mg`, `1 g` and then `20 µmol`; the second lists the opened chemical before the sealed one

#### Scenario: The canonical address omits the default order
- **WHEN** a test client requests, with `HX-Request: true`, the batch list with `sort=date&dir=desc`, then with `sort=yield`, and the item list with `sort=category`
- **THEN** the first pushes `/lab/inventory/batches/?selected=<first batch>`, the second `/lab/inventory/batches/?sort=yield&selected=<first batch>`, and the third the item list's address with neither `sort` nor `dir`

#### Scenario: Selecting a record of a new split list
- **WHEN** the demo data set is written and a test client requests the task list, the substance list, the batch list and the vessel list, each with `selected` naming its second record
- **THEN** each list's `#item-rows` rows carry `data-item`, `hx-get` naming the list's details endpoint and `hx-trigger="item-select"`, the second row carries `aria-current="true"` and no other row does, and `#item-detail` holds that record's details

#### Scenario: Details requested without htmx
- **WHEN** a test client requests `/lab/tasks/<number>/detail/`, `/lab/registry/substances/<key>/detail/`, `/lab/inventory/batches/<id>/detail/`, `/lab/inventory/vessels/<id>/detail/` and `/lab/planning/<article number>/detail/` without HTMX headers, and each with an unknown key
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

## REMOVED Requirements

### Requirement: OpenID provider
**Reason**: The lab is no longer Forgejo's OpenID Connect provider, and Forgejo is removed (owner, 2026-12-07).

**Migration**: Remove `django-oauth-toolkit`'s tables from an existing database, or reseed it.

### Requirement: Forgejo accounts
**Reason**: The lab is no longer Forgejo's OpenID Connect provider, and Forgejo is removed (owner, 2026-12-07).

**Migration**: None.

### Requirement: Access tokens
**Reason**: Their only reader, the ID endpoint of the collection import, is removed.

**Migration**: None.
