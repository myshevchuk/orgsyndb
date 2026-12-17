## MODIFIED Requirements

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

**Selection.** One record listed is selected, as the item list selects its items (end-product-inventory "Item list"). It is the one `selected=<key>` names among those listed; without it, or naming none of them, it is the first record listed; and there is none when the list is empty. The selected row carries `aria-current="true"`. A click without a modifier key in a row selects its record, unless it lands on a link, button, label or form control. So do the arrow keys up and down. Selecting loads the record's details from the list's details endpoint into `#item-detail` in place. Once they have arrived, the record's row is marked and the address names it in `selected`. Sorting and filtering keep the selected record while the list still holds it.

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

#### Scenario: Reset only under a filter
- **WHEN** the demo data set is written and a test client requests each main list without parameters and with a filter in force that some record matches
- **THEN** the first answers offer no `Zurücksetzen` and the second each offer it in the summary, linking to the list without its filter parameters and with the selected record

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
