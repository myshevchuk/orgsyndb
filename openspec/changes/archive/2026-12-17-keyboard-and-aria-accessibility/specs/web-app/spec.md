## ADDED Requirements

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

## MODIFIED Requirements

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
