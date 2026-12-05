## MODIFIED Requirements

### Requirement: Item list
`/lab/inventory/end-products/` SHALL list the items under the heading `Endprodukte` (`End products`); `/lab/inventory/` redirects to it. It shows them in one of two views, `Tabelle` (`Table`) and `Details` (`Details`). Both views show its table, with these columns in this order:

- the article number, linking to the item's page;
- the name, linking to its article's page (Article page), followed by the mark `neu` (`new`), a `sup.mark-new`, for a new item;
- the category;
- the container;
- the quantity, its cell carrying its level as Stock levels states;
- the mean per year and the current year's consumption, each cell carrying its heat as Consumption heat states;
- the coverage;
- the storage location (`Lagerort`, `Storage location`, sort key `location`), shown automatically when the items in the database with a storage place span two or more top-level storage locations or when the `location` filter is in force, and omitted otherwise;
- the compartment and box (`Fach / Box`, `Compartment / Box`, sort key `place`), showing the item's path below its top-level storage location (empty for an item placed directly at a top-level location when the `Lagerort` column is shown, and that top-level location's shown label when the `Lagerort` column is omitted), with the place's full path in the cell's `title`;
- the item's bulk (Filling from bulk) by unit.

By default the rows are ordered by the category's shown label as web-app "Main lists" orders text, items without one last, then by article number, items without one after the others and by name regardless of case, then by container (Items).

GET parameters select the items listed: `q` those in whose article number, category's label or German label, or note, or in whose substance's key, name, German name or short name, the text is found regardless of case; `category` those of the article category with that key; `location` those at the top-level storage location with that key or a place under it (a non-root place key or unknown key matching none); `place` those at the storage place with that key or a place under it (Storage places), cleared automatically (including from the pushed URL, header links, and stock links) when `location` names a known top-level storage location and `place` names a known storage place that does not lie at or under `location`; `container` those of that size and unit, given as the size without trailing zeros and the unit's code, such as `2.5 mg` or `10 umol`; and `stock` those at that level, a value that names no level selecting every item. The page shows the value of each filter in force, offers each category and container in use, offers the `Lagerort` (`Storage location`) filter inside an always-present refresh target when the `Lagerort` column is shown (top-level storage locations of items admitted by all filters except `location` and `place`, in natural order, plus an active `location` not among them), offers the `Fach / Box` (`Compartment / Box`) filter narrowed to the chosen `location` when one is active (sub-places below the top-level location, plus the top-level location itself in single-location mode when an admitted item sits directly at it, labelled by sub-path when single-location or when `location` is chosen and by full path when multi-location with no `location` chosen, plus any remaining active `place` not among them), and offers each level with the number of items at it that the other filters admit, linking to the list with those filters and that level.

A user switches between the views; the browser remembers the view last chosen in the cookie `item-list-view`, `table` or `details`, and the list opens in that view, in the table view without it or with another value. The address does not name the view.

One item listed is selected: the one `selected=<id>` names among those listed; without it, or naming none of them, the first item listed, and none when the list is empty. The selected row is marked in both views. In either view, a click without a modifier key in a row, but not on its links or its check box, selects its item, and so do the arrow keys up and down; a link in a row leads where it links. Selecting an item loads its details in place; once they have arrived its row is marked and the address names it in `selected`, so that a reload selects the same item. The marked row and the address name the item whose details the list holds, also while another item's details are loading and when loading them fails. Filtering the list and changing its order keep the selected item while the list still holds it.

The details view shows, with the table, the details of the selected item: its article number, name and container; its quantity with its level, and its coverage; its place as its full path, `nicht hinterlegt` (`not recorded`) when it is not set; each open vessel of its substance with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page, and the number of containers the bulk would still fill (Filling from bulk); its consumption: the current year's so far, the means per year and per quarter, `–` for a mean there is not, and the consumption of each quarter of the current year and of the two years before it, with each year's sum, the quarters to come left empty, and the years whose quarters hold an entered value above zero; its note; and a link to its page, and for a signed-in user the item page's links but `Stornieren` (Item page) — including `Abfüllen` (`Fill`) only when the item's substance has at least one open vessel.

A signed-in user sees a link `Neues Gebinde` (`New item`), and, in the row of each item that has an article number, a check box `item` with the item's id, belonging to a form that requests the open-delivery form `/lab/inventory/deliveries/open/new/` (Open deliveries) with the button `Auswahl abgeben` (`Deliver selection`). On paper the list prints every row of its table, without the details.

#### Scenario: Items without an article number last
- **WHEN** the database holds items `CH-0012`, `Neuverbindung 9` without an article number, `CH-0001` and `Brücke 3` without an article number, none with a category, and a test client requests the list
- **THEN** the rows show `CH-0001`, `CH-0012`, `Brücke 3` and `Neuverbindung 9`, and every name links to its article's page

#### Scenario: By category first
- **WHEN** the database holds `A-2` in the category `esters` labelled `Ester`, `A-1` in `acids` labelled `Säuren`, `A-3` in `esters`, `A-5` in `charge-10` labelled `Charge 10`, `A-6` in `charge-2` labelled `Charge 2` and `A-4` without a category, and a test client requests the list, then with the category column sorted descending
- **THEN** the rows show `A-6`, `A-5`, `A-2`, `A-3`, `A-1` and `A-4`, then `A-1`, `A-2`, `A-3`, `A-5`, `A-6` and `A-4`

#### Scenario: Sizes by amount
- **WHEN** the database holds `CH-0012` in 1 g, 100 mg and 500 mg, and a test client requests the list
- **THEN** the rows show 100 mg, 500 mg and 1 g in this order

#### Scenario: Numbers alone
- **WHEN** an item at the level low holds 3 containers and a test client requests the list
- **THEN** its stock cell carries `level-low` and the title `niedrig`, holds `niedrig` in a `span.visually-hidden`, and shows `3` and no other text

#### Scenario: Levels with their counts
- **WHEN** the database holds two items at the level ok and one at low in the category `a`, and one dormant item in `b`, and a test client requests the list with `category=a`
- **THEN** the list offers ok with 2 items, low with 1 and each other level with 0, and links low to the list with `category=a` and `stock=low`

#### Scenario: One level exactly
- **WHEN** the database holds items at the levels out, critical and low, and a test client requests the list with `stock=critical`
- **THEN** it lists the item at critical alone

#### Scenario: New items marked
- **WHEN** on 2026-11-04 one item has the `stocked_on` 2026-02-01, another 2025-12-31, and a third none
- **THEN** the list marks the first `neu` and neither other

#### Scenario: Locations collapsed for a single storage location
- **WHEN** one item is kept in the box `c-2-7`, labelled `Box 7`, of the compartment `c-2`, labelled `Fach 2`, of the storage location `c`, labelled `Schrank`, another in the compartment `c-10`, labelled `Fach 10`, of `c`, and a test client requests the list, once with `place=c-2`
- **THEN** the table omits the `Lagerort` column and filter, the `Fach / Box` cells show `Fach 2 › Box 7` (with `title="Schrank › Fach 2 › Box 7"`) and `Fach 10` (with `title="Schrank › Fach 10"`), the details pane still shows the full path `Schrank › Fach 2 › Box 7`, and the filtered request lists the first item alone

#### Scenario: Locations split for multiple storage locations
- **WHEN** one item is kept in `Schrank 1 › Fach 2 › Box 7` (`c1-2-7`), another directly in `Schrank 1` (`c1`), and a third in `Schrank 2 › Fach 1` (`c2-1`), and a test client requests the list, then with `location=c1`, then with `location=c2&place=c1-2-7` (with `HX-Request: true`), then with `location=c1&place=c1`, and then with `location=c1-2-7`
- **THEN** the first response shows both `Lagerort` and `Fach / Box` columns and filters, with `Schrank 1` / `Fach 2 › Box 7`, `Schrank 1` / empty, and `Schrank 2` / `Fach 1`; the second lists only the two `Schrank 1` items and narrows `Fach / Box` options to `Schrank 1`'s sub-places labelled by sub-path; the third clears the mismatched `place` from the rows, `HX-Push-Url`, header links, and stock links and lists the `Schrank 2` item; the fourth keeps `place=c1` selected and lists both `Schrank 1` items; and the fifth lists no items while keeping `c1-2-7` offered in `Lagerort`

#### Scenario: Ticking rows
- **WHEN** a signed-in user requests the list holding items `CH-0012` and `CH-0010` and an item without an article number
- **THEN** the rows of `CH-0012` and `CH-0010` hold a check box `item` with their ids and the third none, and the form of the boxes requests `/lab/inventory/deliveries/open/new/` by GET

#### Scenario: Filters
- **WHEN** the database holds `CH-0012` `(E)-Zimtsäure` of 100 mg in `acids` labelled `Säuren` with the note `Kühlschrank`, `CH-0010` `Aspirin` of 1 g in `acids` and `CH-0016` `Isopentylacetat` of 100 mg in `esters` labelled `Ester`, and a test client requests the list with `q=ZIMT`, with `q=kühl`, with `category=esters`, with `q=säure` and with `container=100 mg`
- **THEN** the lists show `CH-0012`; `CH-0012`; `CH-0016`; `CH-0010` and `CH-0012`; and `CH-0016` and `CH-0012`, in the order of their categories; and each filter shows the value requested, the category by its shown label

#### Scenario: The view from the cookie
- **WHEN** a test client requests the list without a cookie, with the cookie `item-list-view` set to `details`, then to `table`, and then to `other`
- **THEN** the second answer shows the details view and the others the table view, and no answer's links name a view

#### Scenario: Details of an item
- **WHEN** on 2026-11-04 an item `CH-0012` `(E)-Zimtsäure` of 100 mg holding 3 containers has no place, the entered values 4 for each quarter of 2024 and 6, 5 and 7 for the first three quarters of 2026, and a delivery of 2 dated 2026-10-15, an open vessel of the batch `B-7` holding `50` mg of its substance lies in `Kühlschrank 2`, and a test client requests the list with `selected` naming that item
- **THEN** the details show `CH-0012`, `(E)-Zimtsäure`, `100 mg` and 3 containers with their level, `nicht hinterlegt` for the place, `Kühlschrank 2` and `B-7`, linking to the vessel's page, the consumption 4, 4, 4, 4 and 16 for 2024, 0, 0, 0, 0 and 0 for 2025, and 6, 5, 7, 2 and 20 for 2026, name 2024 and 2026 as holding entered values, and link to the item's page

#### Scenario: The first item selected
- **WHEN** the database holds `A-1` in the category `acids` labelled `Säuren` and `A-2` in `esters` labelled `Ester`, and a test client requests the list, then with `selected` naming no item, then with `category=acids` and `selected` naming `A-2`, and then with `category=bases` and `selected` naming `A-2`
- **THEN** the first two lists mark the row of `A-2` and show its details, the third marks the row of `A-1` and show its details, and the fourth marks no row and shows none, in either view

#### Scenario: The selection kept
- **WHEN** the database holds `A-2` and `A-3` in `esters` and `A-1` in `acids`, and a test client requests the list with `category=esters` and `selected` naming `A-3`, then with `category=esters` alone, then with `category=esters` and `selected` naming `A-1`, and then with `category=bases`
- **THEN** the filter form holds `selected` and the list's links to its stock levels, to its other orders and to its reset name it in `selected`: `A-3` in the first answer, `A-2` in the second and third, and in the fourth neither the form nor those links hold `selected`

#### Scenario: Links in the details
- **WHEN** a signed-in user requests the list with `selected` naming an item without an article number and without an open bulk vessel, then after an open bulk vessel of its substance is added, and a visitor requests it
- **THEN** without an open bulk vessel the user's details link `Bestand korrigieren` and `Bearbeiten`, and none of `Abfüllen`, `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`; with an open bulk vessel `Abfüllen` is also linked; the visitor's details hold none of these links

#### Scenario: Another item in place
- **WHEN** a test client requests the list with `category=esters` holding `A-2` and `A-3`, then, as htmx does, the details the row of `A-3` loads in place, and then the same address without htmx
- **THEN** the second answer holds the details of `A-3` alone, as the list with `selected` naming `A-3` shows them; the third redirects to the list with `selected` naming `A-3`

### Requirement: Item page
`/lab/inventory/items/<id>/` SHALL show the article number and name as heading, or the name alone for an item without an article number, followed by the mark `neu` for a new item; the substance, linking to its page; the category, size and note; the `status` when it is not `active`; the `stocked_on`, `–` when there is none; the place, `–` when it is not set; the quantity with its level; its containers by batch (Stock by batch): each batch holding containers of the item, linking to its page, with their count, then `unbekannt` (`unknown`) with the containers of unknown batch when there are any; the means and coverage; the current year's consumption; a chart of the consumption of each quarter of the two complete years before the current one and of the current year, an inline `svg` with one bar per quarter titled with the quarter and its value and, when the item has a mean, a line at the mean per quarter, followed by a table of each quarter's entered value, deliveries and total, and its own use (`Eigener Bedarf`, `Own use`) (Consumption), in which a signed-in user sees beside each quarter's entered value a link to the consumption form for that quarter (Inventory forms), `Ändern` (`Change`) where the quarter has an entered value and `Nachtragen` (`Enter`) where it has none, except on the page of an item without an article number, beside a quarter that has not begun, and beside a quarter that holds lines of a historical note that is not reversed (Consumption), and each such link opens its form in a dialog over the page (web-app "Form dialogs"); the movements in booking order, newest first, with date, booking time, kind, count, quantity after, batch, linking to its page or `unbekannt` for the share of unknown batch, the user's initials, the delivery note with its number and recipient, `offen` (`open`) and the recipient for an open delivery, or `Eigener Bedarf` for a delivery for own use (Open deliveries), the note, and the mark `storniert` (`reversed`) on a reversed movement; its bulk (Filling from bulk): the open vessels of its substance, each with its batch, kind (marked `Kolben` for a flask, sorted by kind), and amount and linking to its page, and the number of containers they would fill; under `Prognose` (`Forecast`), the item's forecast, as `production-planning` states under Item forecast, which leaves the figures of the article to its page (Article page); and the change history, which includes that of the item's entered consumption: each entry, change and removal of a quarter's value, headed `Verbrauch Q<quarter> <year>` (`Consumption Q<quarter> <year>`), with the old and new count, `–` standing for none; the entries of item and entered consumption are shown together, newest first, and of entries made at the same moment those of the entered consumption first. A signed-in user sees the links `Abgabe buchen` (`Book delivery`), to the new delivery note with the item in its first line, `Ohne Lieferschein abgeben` (`Deliver without note`), to the open-delivery form with the item in its first row (Open deliveries), `Abfüllen` (`Fill`) when the item's substance has at least one open vessel (omitted when none exists), `Bestand korrigieren` (`Correct count`), `Verbrauch nachtragen` (`Enter consumption`), `Bearbeiten` (`Edit`), and `Stornieren` (`Reverse`) beside each delivery and filling not yet reversed; for an item without an article number, `Abgabe buchen`, `Ohne Lieferschein abgeben` and `Verbrauch nachtragen` are left out; its article number is entered on its article's page (Article page). An unknown id answers 404.

#### Scenario: Chart and ledger
- **WHEN** on 2026-11-04 a test client requests the page of an item with entered values for three quarters of 2025 and two deliveries in 2026
- **THEN** the `svg` has twelve bars, the table lists the same values, and the movements list the deliveries before the opening count

#### Scenario: Page of a position without an article number
- **WHEN** a signed-in user requests the page of an item of 10 mg of the substance `new-compound-9`, named `Neuverbindung 9`, without an article number
- **THEN** its heading is `Neuverbindung 9`, its substance links to `/lab/registry/substances/new-compound-9/`, and it has none of `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`

#### Scenario: Fill link hidden without open bulk
- **WHEN** a signed-in user requests the page and details fragment of an item whose substance has only a used-up (zero-amount) vessel while another substance has an open vessel, and then again after an open vessel of the item's substance is opened
- **THEN** the first page and details fragment omit `Abfüllen` and the second page and details fragment show `Abfüllen` linking to `/lab/inventory/items/<id>/fill/`

#### Scenario: A discontinued size
- **WHEN** a test client requests the page of an item with the `status` `discontinued`, 4 containers and the `stocked_on` 2024-03-01
- **THEN** it shows `auslaufend`, `01.03.2024`, and 4 with the class `level-dormant` and the text `ruhend`

#### Scenario: Changing a quarter's entered value
- **WHEN** on 2026-11-04 a signed-in user requests the page of an item with an article number that has the entered value 40 for the third quarter of 2026, the entered value 0 for the second quarter of 2025, no value for the second quarter of 2026, and a historical note with a line of the item dated in the first quarter of 2026
- **THEN** the row of the third quarter of 2026 links `Ändern` to `/lab/inventory/items/<id>/consumption/?year=2026&quarter=3`, the second quarter of 2025 links `Ändern` to the form for it, the second quarter of 2026 links `Nachtragen` to the form for it, the first quarter of 2026 has no such link, and each link opens in a dialog

#### Scenario: History of entered consumption
- **WHEN** user `KL` enters 400 for the third quarter of 2026 of an item, then changes the item's note, then enters 40 for the same quarter, then removes it, and a test client requests the item's page
- **THEN** its history holds, newest first, an entry headed `Verbrauch Q3 2026` changing the count from 40 to `–`, one changing it from 400 to 40, the item's change of its note, and one headed `Verbrauch Q3 2026` changing the count from `–` to 400, each naming `KL`

#### Scenario: Containers by batch
- **WHEN** an item holds 3 containers of `KL0412`, none of `KL0413` and 2 of unknown batch, and a test client requests its page
- **THEN** its containers by batch are `KL0412` with 3, linking to the batch's page, and `unbekannt` with 2, and `KL0413` is not among them

#### Scenario: An open delivery in the ledger
- **WHEN** an item has an open delivery of 2 containers to `AK Weber` and a delivery for own use of 1, and a signed-in user requests its page
- **THEN** the ledger's row of the first shows `offen` and `AK Weber` where a delivery's note shows, that of the second `Eigener Bedarf`, and each has `Stornieren`, and the page links `Ohne Lieferschein abgeben` to `/lab/inventory/deliveries/open/new/?item=<id>`

#### Scenario: Back to the article
- **WHEN** a test client requests the page of the 500 mg item of `CH-0012` `(E)-Zimtsäure`
- **THEN** its back link reads `CH-0012 · (E)-Zimtsäure` and leads to `/lab/inventory/articles/cinnamic-acid/`

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/lab/inventory/end-products/new-article/`: a new article for a substance that does not yet have one, chosen among substances without an article (web-app "Searchable choices"), each offered as its shown name and key joined by ` · `, ordered by shown name regardless of case, posting the substance's key, beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/lab/registry/substances/new/?next=<form_url>` (omitted when the form itself is opened in `#lab-subdialog`); an optional `article_number` validated against `article_number_format` when given (blank normalized to none) and refused if another article has it; and an optional `category`, a choice among the article categories (web-app "Searchable choices"), or none. A substance that already has an article or does not exist is refused at the substance. `?next=<path>`, when naming a local path on the same host, sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored;
- `/lab/inventory/articles/<key>/edit/`, `<key>` the key of the article's substance: the article's `category`, a choice among the article categories (web-app "Searchable choices"), or none, starting with the article's and saved on the article for every size of it; a key that names no article answers 404;
- `/lab/inventory/end-products/new/`: a new item with its `article`, chosen among existing articles (web-app "Searchable choices"), ordered by article number (unnumbered last) then shown name regardless of case, each offered as its heading (`<article_number> · <shown_name>` or `<shown_name>`) and posting its substance's key, with `?article=<key>` pre-selecting that article when it exists and an inline `Neuer Artikel` (`New article`) sub-dialog link to `/lab/inventory/end-products/new-article/?next=<form_url>` (omitted when opened in `#lab-subdialog`); its `size` and `unit`; its opening count and the `batch` it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, narrowed to the chosen article's substance by the page's script, none standing for unknown batch; the `stocked_on`, optional, left empty for the opening count to set; the `place`, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's key, or none; and its `note`;
- `/lab/inventory/items/<id>/edit/`: the item's `status`, `stocked_on`, `place`, chosen as on the new-item form, and `note`;
- `/lab/inventory/articles/<key>/number/`, `<key>` the key of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a key that names no article, the form answers 404;
- `/lab/inventory/deliveries/new/`: a delivery note whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's key, or none, as on the note's edit form; and a check box `nachgetragen – Bestand bleibt unverändert` (`entered later – stock unchanged`) for a historical note; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/lab/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/lab/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, `Kolben` (`Flask`) when it is a flask, its location where it has one, and its amount, joined by ` · `; and `/lab/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/lab/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/lab/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/lab/inventory/deliveries/<id>/edit/`: a note's number (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's key, or none, starting with the note's, and note; an unknown key is refused at the recipient and saves nothing;
- `/lab/inventory/batches/new/`: a new batch (titled `Wareneingang` / `Goods receipt` when opened or posted with `source=bought`, else `Neue Charge` / `New batch`) with its substance by key (restricted to substances with an article when `?scope=bulk` is given), beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/lab/registry/substances/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step); its source, `hergestellt` when none is chosen; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a task step names one (task-tracker "Task page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's key, or none, beside an inline `Neuer Lieferant` (`New supplier`) sub-dialog link to `/lab/registry/suppliers/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step), an unknown key refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and, unless `?no_vessel=1` is given without a step, an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. Made-only fields (`number`, `journal_entry`) are hidden when `source=bought` and bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) are hidden when `source=made`, both on initial render (except any field currently carrying a validation error, which remains visible so it can be corrected) and live when switching `source` (with hidden controls disabled in the browser so switching modes does not submit stale values, and never unlocking a server-disabled step journal field). `?substance=<key>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?step=<id>` records a batch made by that task step: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the task's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose task is neither planned nor running, a number another made batch has regardless of case, a number on a bought batch, an amount without its unit, and a journal entry whose code is no notebook's are refused. Saving in a dialog triggers `lab-saved` carrying `batch`, `key` (string batch ID), `label`, `substance`, and `substance_label`;
- `/lab/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/lab/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/lab/inventory/vessels/new/`: a new stored vessel created in one of two modes, `mode` choosing between `Aus Gefäß / Kolben umfüllen` (`Transfer from vessel / flask`, value `transfer`) and `Neuer Bestand zu bestehender Charge` (`New stock for existing batch`, value `opening`). `?scope=bulk` restricts candidate source vessels and batches to substances with an article; `?mode=transfer` or `?mode=opening` sets the initial mode, otherwise `transfer` is the default when at least one candidate open source vessel exists in scope and `opening` otherwise; `Abbrechen` defaults to `/lab/inventory/end-products/bulk/` for `scope=bulk` and `/lab/inventory/vessels/` otherwise, and `?next=<path>`, when naming a local path on the same host, sets both `Abbrechen` and the page-save redirect (which otherwise goes to the new vessel's page). Mode-specific fields are hidden (and disabled in the browser) when the other mode is active, and inactive-mode inputs are ignored on POST: in `transfer` mode, `source` (searchable choice of open vessels in scope, each showing its substance's name and vessel label and carrying its unit for display beside `amount`), `amount` (shown beside the selected source vessel's unit), `location` (optional storage place), `date` (today by default, not in future), and `note` book a mass-conserving transfer into a new stored vessel (`bookings.transfer`, refusing a depleted source at `source`); in `opening` mode, `batch` (searchable choice of batches in scope, each showing its batch and substance name, beside an inline `Neue Charge` / `New batch` sub-dialog link to `/lab/inventory/batches/new/?no_vessel=1&next=<form_url>`, plus `scope=bulk` when in bulk scope, omitted in `#lab-subdialog`), `amount`, `unit`, `location` (optional storage place), and `note` open a new stored vessel (`bookings.open_vessel`). Saving in a dialog triggers `lab-saved` with `select` naming the new vessel (`kind: "vessel"`, `value: <id>`), which selects the new vessel on the vessel and bulk lists whenever the active filters admit it;
- `/lab/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of a task that is planned or running, chosen among those tasks' steps or given as `?step=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/lab/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/lab/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/lab/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/lab/inventory/vessels/<id>/correct/`.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and a task's steps, the delivery note forms on the delivery and item lists, their details, the delivery note's page and the open-delivery list (Open deliveries), the new-article and article-edit forms on the article list, its details and the article page, and the new-item form on the item list, article details and article page.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery note's row. A delivery note's row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the article's substance chosen in it, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and its key, joined by ` · `, in order of the shown name regardless of case, each option naming its substance's key for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` key no substance has fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's key, and a key no substance has is an error at the field. A batch recorded from a step starts with the step's first product chosen and may be changed to another product of the step. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), to the article's page for the new-article and article-edit forms (or to its valid `next` path when given on the new-article form), and to the page of the item, batch or vessel for every other (or to its valid `next` path when given on `/lab/inventory/vessels/new/`); a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling (when an open vessel exists), its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

#### Scenario: New article
- **WHEN** user `KL` requests `/lab/inventory/end-products/new-article/` while `cinnamic-acid` already has an article and `new-compound-9` does not, and posts `new-compound-9` with an empty article number and category `acids`, then posts `cinnamic-acid`
- **THEN** the form offers `new-compound-9` and not `cinnamic-acid`, offers a `Neue Substanz` sub-dialog link to `/lab/registry/substances/new/`, the first post creates the article without an article number in `acids` and redirects to `/lab/inventory/articles/new-compound-9/`, and the second post refuses `cinnamic-acid` with an error at `substance`

#### Scenario: Substance key new does not collide
- **WHEN** a substance with the key `new` has an article and a test client requests `/lab/inventory/articles/new/` and `/lab/inventory/end-products/new-article/`
- **THEN** the first shows the article page of `new` and the second opens the new-article form

#### Scenario: New item
- **WHEN** user `KL` posts an item of the existing article `cinnamic-acid` (`CH-0012`) of 10 µmol with an opening count of 12
- **THEN** the item exists with 12 containers, its only movement is the opening count by `KL`, and the response redirects to its page

#### Scenario: New item pre-selects article and offers sub-dialog
- **WHEN** a signed-in user requests `/lab/inventory/end-products/new/?article=cinnamic-acid`
- **THEN** the `article` choice has `cinnamic-acid` selected, offers a `Neuer Artikel` sub-dialog link, and has no `substance`, `article_number`, or `category` field

#### Scenario: Unknown article
- **WHEN** a signed-in user posts the new-item form naming an unknown article key or a substance without an article
- **THEN** the form shows an error at `article` and nothing is saved

#### Scenario: Entered consumption replaced
- **WHEN** a signed-in user enters 4 for the second quarter of 2026 and then 5 for the same quarter
- **THEN** the item has one entered value for that quarter, 5

#### Scenario: Fixed identity
- **WHEN** a signed-in user posts the edit form of an item with an article number with a different article number, size and unit
- **THEN** those fields are unchanged

#### Scenario: A batch from a step
- **WHEN** on 2026-11-04 a signed-in user requests `/lab/inventory/batches/new/?step=<id>` for the last step of a running task of `cinnamic-acid`, a step that names the journal entry `AE-1/9`
- **THEN** the form holds the substance `cinnamic-acid`, the source `hergestellt`, the date 2026-11-04 and the journal entry `AE-1/9`, not editable, and posting it without an amount shows an error at the amount

#### Scenario: Vessels offered for a filling
- **WHEN** an item of `CH-0012` has an open flask of the batch `KL0412` holding `2` g and a used-up vessel of another batch, and a signed-in user requests the item's filling form
- **THEN** it offers the flask alone, as `KL0412 #<id> · Endprodukt · Kolben · 2 g`

#### Scenario: Substances offered
- **WHEN** the demo data set is written and a signed-in user requests the new-batch form
- **THEN** its substance choice offers `cinnamic-acid` as `(E)-Zimtsäure · CH-0012 · cinnamic-acid`

#### Scenario: Delivery rows without positions lacking a number
- **WHEN** items `CH-0012` and `Neuverbindung 9` without an article number exist and a signed-in user requests the new delivery note form
- **THEN** each row offers `CH-0012` and not `Neuverbindung 9`

#### Scenario: Setting a size aside
- **WHEN** a signed-in user posts the edit form of an item with the `status` `not_needed`
- **THEN** the item has that status, its history records the change, and the list shows it as dormant

#### Scenario: Stock entry in the future
- **WHEN** on 2026-11-04 a signed-in user posts the edit form of an item with the `stocked_on` 2026-11-05
- **THEN** the form shows an error at it and the item is unchanged

#### Scenario: A note from the selection
- **WHEN** a signed-in user requests `/lab/inventory/deliveries/new/?item=<a>&item=<b>&item=<a>&item=<c>`, `<c>` the id of an item without an article number
- **THEN** the form holds two rows, the first holding item `<a>` and the second `<b>`

#### Scenario: Rows name the location
- **WHEN** an item `CH-0012` of 100 mg named `(E)-Zimtsäure` is kept in the box `Box 7` of the compartment `Fach 2` of the storage location `Schrank`, and a signed-in user requests the new delivery note form
- **THEN** its rows offer it as `CH-0012 · 100 mg · (E)-Zimtsäure · Schrank › Fach 2 › Box 7`

#### Scenario: Item forms as dialogs
- **WHEN** a signed-in user requests the item list with an item's details and that item's page while an open vessel of the item's substance exists
- **THEN** in the details and on the page, the links `Abfüllen`, `Bestand korrigieren`, `Verbrauch nachtragen`, `Bearbeiten` and `Abgabe buchen`, and on the page each `Stornieren`, open their forms in a dialog

#### Scenario: The form for a quarter
- **WHEN** an item has the entered value 400 for the third quarter of 2026, and a signed-in user requests its consumption form with `?year=2026&quarter=3`
- **THEN** the form names the quarter `Q3 2026` and has no field for the year or the quarter, holds the count 400, names 400 as the value a save replaces, and shows the item's chart and its table of quarters, the third quarter's row linking `Ändern` to the form for that quarter; the same request with `?year=2026&quarter=9` opens the form with fields for the year and the quarter and no value named

#### Scenario: Opening count of a batch
- **WHEN** a signed-in user posts an item of the article `cinnamic-acid` with an opening count of 4 and the batch `KL0412` of `cinnamic-acid`, and then another of another size naming a batch of `acetophenone`
- **THEN** the first item holds 4 containers of `KL0412`, and the second form shows an error at the batch and saves nothing

#### Scenario: Batches narrowed to the item
- **WHEN** a signed-in user's browser runs the page's script on the new delivery note form, and the user chooses in a row an item of `cinnamic-acid` after choosing a batch of `acetophenone`
- **THEN** the row's batch choice offers the batches of `cinnamic-acid` alone, and no batch is chosen

#### Scenario: A row needs its batch
- **WHEN** a signed-in user posts a delivery note with a row holding an item and a count and no batch
- **THEN** the form shows an error at that row's batch and nothing is saved

#### Scenario: Shares offered for a correction
- **WHEN** an item holds 3 containers of `KL0412` and 2 of unknown batch, its substance has the batch `KL0413` too, and a signed-in user requests its correction form
- **THEN** it offers `unbekannt` with 2, chosen, `KL0412` with 3 and `KL0413` with 0

#### Scenario: Opening date entered and cleared
- **WHEN** on 2026-11-24 a signed-in user posts the edit form of a sealed vessel of a bought batch with the `opened_on` 2026-11-10, then with 2026-11-25, then with the field empty
- **THEN** the vessel has the `opened_on` 2026-11-10 after the first, the form shows an error at the field and the vessel keeps 2026-11-10 after the second, and the vessel is sealed after the third

#### Scenario: Goods receipt and conditional batch fields
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/` and `/lab/inventory/batches/new/?substance=benzaldehyde&source=bought`
- **THEN** the first is titled `Neue Charge`, hides bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`), and offers `Neue Substanz` and `Neuer Lieferant` sub-dialog links; the second is titled `Wareneingang`, fills in `benzaldehyde` and `gekauft`, and hides made-only fields (`number`, `journal_entry`)

#### Scenario: New vessel two-mode shortcut
- **WHEN** an open flask of `cinnamic-acid` (which has an article) holding `4` g and an open vessel of `acetophenone` (which has no article) exist, and user `KL` requests `/lab/inventory/vessels/new/?scope=bulk`, posts a transfer of `1,5` g from the flask into a new stored vessel at `Kühlschrank 1`, attempts to transfer from a depleted vessel, requests `/lab/inventory/vessels/new/?scope=bulk&mode=opening`, and posts `/lab/inventory/vessels/new/` in `opening` mode for a batch with `500` mg (and also requests `/lab/inventory/vessels/new/?scope=bulk` when no open end-product vessel exists)
- **THEN** the bulk form defaults to `transfer` (or `opening` when no open end-product vessel exists, and respects `?mode=opening`), offers only the `cinnamic-acid` flask as source and end-product batches with an inline `Neue Charge` sub-dialog link carrying `scope=bulk` and `no_vessel=1`, shows the chosen source vessel's unit beside `amount`, the transfer lowers the flask to `2,5` g and creates a new stored vessel of `1,5` g at `Kühlschrank 1`, transferring from a depleted vessel is refused at `source` with no vessel or movement created, and the opening post creates a new stored vessel of `500` mg and triggers `lab-saved` with `select.kind == "vessel"`

#### Scenario: Vessel page forms as dialogs
- **WHEN** a signed-in user requests the page of an open vessel
- **THEN** its links `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` open their forms in a dialog

#### Scenario: A new batch in a dialog selects it
- **WHEN** a signed-in user's page posts a valid new batch for a dialog
- **THEN** the batch is saved, the answer shows nothing in the dialog and tells the page that the batch was created, naming the batch list's selection by its id

#### Scenario: Deliver the selection in a dialog
- **WHEN** a signed-in user's page ticks two items with article numbers on the item list and presses `Auswahl abgeben`
- **THEN** the open-delivery form opens in a dialog with those items in its first rows, in the order the list shows them

#### Scenario: New batch returns to next path
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/?substance=cinnamic-acid&next=%2Flab%2Finventory%2Fdeliveries%2Fnew%2F%3Fitem%3D1%26item%3D2` as a page, posts invalid input and then a valid batch, and also requests and posts `/lab/inventory/batches/new/` with `next=https://example.com/` and with `next=//example.com/`
- **THEN** the first form links `Abbrechen` to `/lab/inventory/deliveries/new/?item=1&item=2` before and after the validation error and redirects there after saving; the external and protocol-relative `next` values are ignored for both `Abbrechen` (batch list) and the post-save redirect (batch page)

#### Scenario: Suggested numbers locked until edited
- **WHEN** an article `CH-0030`, a delivery note `LS-014` alongside an unnumbered delivery note, and a made batch `KL0412` exist, and user `KL` requests the article number form for an unnumbered article, the new delivery note form, the collection form for a recipient with open deliveries, and the new-batch form (and also the new-batch form with `?source=bought`)
- **THEN** the first four forms pre-fill `CH-0031`, `LS-015`, `LS-015`, and `KL0413` as read-only inputs beside an `Ändern` button; clicking `Ändern` unlocks, focuses and selects the field; posting either the untouched suggestion or a valid edited number saves that value; the bought-batch form leaves the number empty and editable; and re-rendering any of them with a validation error leaves the number field editable without `Ändern`

#### Scenario: Configured numbering format drives suggestion
- **WHEN** the `delivery_note_number_format` setting is set to `DN-{n:04d}` and no delivery note matches it, and `batch_number_format` is set to `B-{n:03d}` for a user without initials
- **THEN** the collection form and new delivery note form suggest `DN-0001`, and the new-batch form suggests `B-001`

#### Scenario: Strict validation of article and delivery-note numbers
- **WHEN** a signed-in user posts the article number form with `BAD-1` and then `CH-1`, and posts the new delivery note form, collection form, and delivery note edit form with an empty number, with `ls-001`, and with `LS-1`, `LS-2`, and `LS-3` respectively
- **THEN** `BAD-1`, the empty note numbers, and `ls-001` are refused at the number field; `CH-1`, `LS-1`, `LS-2`, and `LS-3` are accepted

#### Scenario: Two-step confirmation for unusual batch numbers
- **WHEN** user `KL` (with `batch_number_format` `{initials}{n:04d}`) posts the new-batch form for a made batch with the number `CUSTOM-1`, then posts again confirming `CUSTOM-1`, and then edits the batch to `CUSTOM-2` without confirmation and then with confirmation
- **THEN** the first post of `CUSTOM-1` does not save and shows a warning naming the expected format `KL0001`; the second post saves the batch `CUSTOM-1`; the first edit to `CUSTOM-2` warns without saving, and the confirmed edit saves `CUSTOM-2`

### Requirement: Vessel list
`/lab/inventory/vessels/` SHALL list the open vessels, of every substance, with the columns `Gefäß`, `Name`, `Art`, `Charge`, `Herkunft`, `Menge`, `Ort` and `Datum` (`Vessel`, `Name`, `Kind`, `Batch`, `Source`, `Amount`, `Location`, `Date`): `#<id>`, linking to the vessel's page; its substance's name, linking to the substance's page; its kind; its batch, linking to the batch's page; for a made batch the number of the task that made it, linking to the task's page, and for a bought one its supplier, empty when the batch names neither; its amount; its location; and its batch's date. The vessels are ordered by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id. `empty=1` adds the used-up vessels. `kind=<kind>`, one of `end-product`, `intermediate` and `commercial`, lists the vessels of that kind (including flasks of that kind); another value lists every kind. `flask=1` lists the flasks alone and combines with `kind` and `empty=1`. The page offers each kind and `Nur Kolben` (`Flasks only`) and shows those in force; a flask carries a `Kolben` (`Flask`) mark beside its kind. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/lab/inventory/vessels/new/`.

#### Scenario: Used-up vessels
- **WHEN** the database holds an open vessel and a used-up vessel, and a test client requests the vessel list with and without `empty=1`
- **THEN** it lists both with it and only the open vessel without

#### Scenario: Vessels by kind
- **WHEN** the database holds an open flask and an open stored vessel of `cinnamic-acid`, an open flask and an open stored vessel of a made batch of `acetophenone` (which has no article), a used-up flask of `acetophenone`, and an open vessel of a batch of `acetophenone` bought from `Sigma`, and a test client requests the vessel list, then `kind=end-product`, then `flask=1`, then `kind=end-product&flask=1`, then `flask=1&empty=1`, and then `kind=commercial`
- **THEN** the unfiltered list shows the five open vessels with kinds `Endprodukt` (the flask marked `Kolben`), `Zwischenprodukt` (the flask marked `Kolben`) and `Handelschemikalie` (source `Sigma`); `kind=end-product` lists both vessels of `cinnamic-acid`; `flask=1` lists the two open flasks; `kind=end-product&flask=1` lists the flask of `cinnamic-acid` alone; `flask=1&empty=1` adds the used-up flask; and `kind=commercial` lists the bought vessel alone

### Requirement: Bulk list
`/lab/inventory/end-products/bulk/` SHALL list the open vessels of every substance that has an article, flasks and vessels of bought batches among them, with the columns `Artikel`, `Gefäß`, `Charge`, `Herkunft`, `Menge`, `Ort`, `Datum` and `Reicht für` (`Article`, `Vessel`, `Batch`, `Source`, `Amount`, `Location`, `Date`, `Fills`): the article number, `ohne Nr.` (`no number`) for an article without one, and the substance's name, linking to the article's page (Article page); `#<id>`, linking to the vessel's page; the batch, linking to its page; the batch's source as the batch list shows it; the amount; the location, or `Kolben` (`Flask`) for a flask; the batch's date; and, for each item of the article, by size, the number of its containers the vessel would fill as Filling from bulk counts it, shown as `<number> × <size>` and joined by `oder` (`or`), or `Molmasse fehlt` (`Molar mass missing`) for an item the vessel does not convert into. For a signed-in user each such alternative links to that item's filling form with the vessel chosen. The vessels are ordered by article number, articles without one last and by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id.

GET parameters select the vessels listed and keep their values: `q` those in whose article number, or in whose substance's key, name or German name, or batch number or supplier's batch, the text is found regardless of case; `location` those at the storage place with that key or a place under it; `source`, `made` or `bought`, those of batches of that source; and `flask=1` the flasks alone. The page offers the places as Storage places states. The list shows its vessels in the views `Tabelle` and `Details`, remembered in the cookie `bulk-list-view`, with one vessel selected by `selected=<id>`, as the item list does with its items. The details view shows, with the table, the selected vessel: its batch, source, amount, location, the containers it would fill, and its five newest movements as the vessel page shows them, with a link to the vessel's page. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/lab/inventory/vessels/new/?scope=bulk`.

#### Scenario: Vessels of end products
- **WHEN** the database holds an item `CH-0012` of 100 mg and one of 1 g of `cinnamic-acid`, whose substance has the molar mass 148.16, a stored vessel of a made batch of it holding `2,5` g, its task's flask holding `4` g, a vessel of a bought batch of it holding `50` g, and a vessel of a made batch of `acetophenone`, which has no article, and a test client requests the bulk list
- **THEN** it lists the three vessels of `cinnamic-acid` and not the vessel of `acetophenone`, the flask with `Kolben`, the bought vessel with `gekauft`, and the stored vessel with `25 × 100 mg oder 2 × 1 g`

#### Scenario: A vessel that does not convert
- **WHEN** an item of 10 µmol of a substance without a molar mass has an open vessel of `600` mg
- **THEN** the bulk list shows `Molmasse fehlt` for that item in the vessel's row

#### Scenario: Filling from the bulk list
- **WHEN** a signed-in user requests the bulk list holding a vessel of `cinnamic-acid` and follows the alternative of its item of 100 mg
- **THEN** the filling form of that item opens with that vessel chosen

#### Scenario: Flasks alone
- **WHEN** the bulk list holds a flask and a stored vessel, and a test client requests it with `flask=1`
- **THEN** it lists the flask alone
