## MODIFIED Requirements

### Requirement: Item list
`/inventory/end-products/` SHALL list the items under the heading `Endprodukte` (`End products`); `/inventory/` redirects to it. It shows them in one of two views, `Tabelle` (`Table`) and `Details` (`Details`). Both views show its table, with these columns in this order:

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

GET parameters select the items listed: `q` those in whose article number, category's label or German label, or note, or in whose substance's name, German name or short name, the text is found regardless of case; `category` those of the article category with that ID; `location` those at the top-level storage location with that ID or a place under it (the ID of a place that is not a storage location, or a value that names no place, matching none); `place` those at the storage place with that ID or a place under it (Storage places), cleared automatically (including from the pushed URL, header links, and stock links) when `location` names a known top-level storage location and `place` names a known storage place that does not lie at or under `location`; `container` those of that size and unit, given as the size without trailing zeros and the unit's code, such as `2.5 mg` or `10 umol`; and `stock` those at that level, a value that names no level selecting every item. The page shows the value of each filter in force, offers each category and container in use, offers the `Lagerort` (`Storage location`) filter inside an always-present refresh target when the `Lagerort` column is shown (top-level storage locations of items admitted by all filters except `location` and `place`, in natural order, plus an active `location` not among them), offers the `Fach / Box` (`Compartment / Box`) filter narrowed to the chosen `location` when one is active (sub-places below the top-level location, plus the top-level location itself in single-location mode when an admitted item sits directly at it, labelled by sub-path when single-location or when `location` is chosen and by full path when multi-location with no `location` chosen, plus any remaining active `place` not among them), and offers each level with the number of items at it that the other filters admit, linking to the list with those filters and that level.

A user switches between the views; the browser remembers the view last chosen in the cookie `item-list-view`, `table` or `details`, and the list opens in that view, in the table view without it or with another value. The address does not name the view.

One item listed is selected: the one `selected=<id>` names among those listed; without it, or naming none of them, the first item listed, and none when the list is empty. The selected row is marked in both views. In either view, a click without a modifier key in a row, but not on its links or its check box, selects its item, and so do the arrow keys up and down; a link in a row leads where it links. Selecting an item loads its details in place; once they have arrived its row is marked and the address names it in `selected`, so that a reload selects the same item. The marked row and the address name the item whose details the list holds, also while another item's details are loading and when loading them fails. Filtering the list and changing its order keep the selected item while the list still holds it.

The details view shows, with the table, the details of the selected item: its article number, name and container; its quantity with its level, and its coverage; its place as its full path, `nicht hinterlegt` (`not recorded`) when it is not set; each open vessel of its substance with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page, and the number of containers the bulk would still fill (Filling from bulk); its consumption: the current year's so far, the means per year and per quarter, `–` for a mean there is not, and the consumption of each quarter of the current year and of the two years before it, with each year's sum, the quarters to come left empty, and the years whose quarters hold an entered value above zero; its note; and a link to its page, and for a signed-in user the item page's links but `Stornieren` (Item page) — including `Abfüllen` (`Fill`) only when the item's substance has at least one open vessel.

A signed-in user sees a link `Neues Gebinde` (`New item`), and, in the row of each item that has an article number, a check box `item` with the item's id, belonging to a form that requests the open-delivery form `/inventory/deliveries/open/new/` (Open deliveries) with the button `Auswahl abgeben` (`Deliver selection`). On paper the list prints every row of its table, without the details.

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
- **WHEN** the database holds two items at the level ok and one at low in the category `a`, and one dormant item in `b`, and a test client requests the list with `category=<a>`, a term's name in angle brackets in a query, such as `<a>`, standing for that term's ID
- **THEN** the list offers ok with 2 items, low with 1 and each other level with 0, and links low to the list with `category=<a>` and `stock=low`

#### Scenario: One level exactly
- **WHEN** the database holds items at the levels out, critical and low, and a test client requests the list with `stock=critical`
- **THEN** it lists the item at critical alone

#### Scenario: New items marked
- **WHEN** on 2026-11-04 one item has the `stocked_on` 2026-02-01, another 2025-12-31, and a third none
- **THEN** the list marks the first `neu` and neither other

#### Scenario: Locations collapsed for a single storage location
- **WHEN** one item is kept in the box `c-2-7`, labelled `Box 7`, of the compartment `c-2`, labelled `Fach 2`, of the storage location `c`, labelled `Schrank`, another in the compartment `c-10`, labelled `Fach 10`, of `c`, and a test client requests the list, once with `place=<c-2>`, a term's name in angle brackets in a query, such as `<c-2>`, standing for that term's ID
- **THEN** the table omits the `Lagerort` column and filter, the `Fach / Box` cells show `Fach 2 › Box 7` (with `title="Schrank › Fach 2 › Box 7"`) and `Fach 10` (with `title="Schrank › Fach 10"`), the details pane still shows the full path `Schrank › Fach 2 › Box 7`, and the filtered request lists the first item alone

#### Scenario: Locations split for multiple storage locations
- **WHEN** one item is kept in `Schrank 1 › Fach 2 › Box 7` (`c1-2-7`), another directly in `Schrank 1` (`c1`), and a third in `Schrank 2 › Fach 1` (`c2-1`), and a test client requests the list, then with `location=<c1>`, then with `location=<c2>&place=<c1-2-7>` (with `HX-Request: true`), then with `location=<c1>&place=<c1>`, and then with `location=<c1-2-7>`, a term's name in angle brackets in a query, such as `<c1>`, standing for that term's ID
- **THEN** the first response shows both `Lagerort` and `Fach / Box` columns and filters, with `Schrank 1` / `Fach 2 › Box 7`, `Schrank 1` / empty, and `Schrank 2` / `Fach 1`; the second lists only the two `Schrank 1` items and narrows `Fach / Box` options to `Schrank 1`'s sub-places labelled by sub-path; the third clears the mismatched `place` from the rows, `HX-Push-Url`, header links, and stock links and lists the `Schrank 2` item; the fourth keeps `place=<c1>` selected and lists both `Schrank 1` items; and the fifth lists no items while keeping `Schrank 1 › Fach 2 › Box 7` offered in `Lagerort`

#### Scenario: Ticking rows
- **WHEN** a signed-in user requests the list holding items `CH-0012` and `CH-0010` and an item without an article number
- **THEN** the rows of `CH-0012` and `CH-0010` hold a check box `item` with their ids and the third none, and the form of the boxes requests `/inventory/deliveries/open/new/` by GET

#### Scenario: Filters
- **WHEN** the database holds `CH-0012` `(E)-Zimtsäure` of 100 mg in `acids` labelled `Säuren` with the note `Kühlschrank`, `CH-0010` `Aspirin` of 1 g in `acids` and `CH-0016` `Isopentylacetat` of 100 mg in `esters` labelled `Ester`, and a test client requests the list with `q=ZIMT`, with `q=kühl`, with `category=<esters>`, with `q=säure` and with `container=100 mg`, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** the lists show `CH-0012`; `CH-0012`; `CH-0016`; `CH-0010` and `CH-0012`; and `CH-0016` and `CH-0012`, in the order of their categories; and each filter shows the value requested, the category by its shown label

#### Scenario: The view from the cookie
- **WHEN** a test client requests the list without a cookie, with the cookie `item-list-view` set to `details`, then to `table`, and then to `other`
- **THEN** the second answer shows the details view and the others the table view, and no answer's links name a view

#### Scenario: Details of an item
- **WHEN** on 2026-11-04 an item `CH-0012` `(E)-Zimtsäure` of 100 mg holding 3 containers has no place, the entered values 4 for each quarter of 2024 and 6, 5 and 7 for the first three quarters of 2026, and a delivery of 2 dated 2026-10-15, an open vessel of the batch `B-7` holding `50` mg of its substance lies in `Kühlschrank 2`, and a test client requests the list with `selected` naming that item
- **THEN** the details show `CH-0012`, `(E)-Zimtsäure`, `100 mg` and 3 containers with their level, `nicht hinterlegt` for the place, `Kühlschrank 2` and `B-7`, linking to the vessel's page, the consumption 4, 4, 4, 4 and 16 for 2024, 0, 0, 0, 0 and 0 for 2025, and 6, 5, 7, 2 and 20 for 2026, name 2024 and 2026 as holding entered values, and link to the item's page

#### Scenario: The first item selected
- **WHEN** the database holds `A-1` in the category `acids` labelled `Säuren` and `A-2` in `esters` labelled `Ester`, and a test client requests the list, then with `selected` naming no item, then with `category=<acids>` and `selected` naming `A-2`, and then with `category=bases` and `selected` naming `A-2`, a term's name in angle brackets in a query, such as `<acids>`, standing for that term's ID
- **THEN** the first two lists mark the row of `A-2` and show its details, the third marks the row of `A-1` and show its details, and the fourth marks no row and shows none, in either view

#### Scenario: The selection kept
- **WHEN** the database holds `A-2` and `A-3` in `esters` and `A-1` in `acids`, and a test client requests the list with `category=<esters>` and `selected` naming `A-3`, then with `category=<esters>` alone, then with `category=<esters>` and `selected` naming `A-1`, and then with `category=bases`, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** the filter form holds `selected` and the list's links to its stock levels, to its other orders and to its reset name it in `selected`: `A-3` in the first answer, `A-2` in the second and third, and in the fourth neither the form nor those links hold `selected`

#### Scenario: Links in the details
- **WHEN** a signed-in user requests the list with `selected` naming an item without an article number and without an open bulk vessel, then after an open bulk vessel of its substance is added, and a visitor requests it
- **THEN** without an open bulk vessel the user's details link `Bestand korrigieren` and `Bearbeiten`, and none of `Abfüllen`, `Abgabe buchen`, `Verbrauch nachtragen` and `Artikelnr. eintragen`; with an open bulk vessel `Abfüllen` is also linked; the visitor's details hold none of these links

#### Scenario: Another item in place
- **WHEN** a test client requests the list with `category=<esters>` holding `A-2` and `A-3`, then, as htmx does, the details the row of `A-3` loads in place, and then the same address without htmx, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** the second answer holds the details of `A-3` alone, as the list with `selected` naming `A-3` shows them; the third redirects to the list with `selected` naming `A-3`

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/inventory/end-products/new-article/`: a new article for a substance that does not yet have one, chosen among substances without an article (web-app "Searchable choices"), each offered as its shown name and `ID <id>`, `<id>` its ID, joined by ` · `, ordered by shown name regardless of case and then by ID, posting the substance's ID, beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/registry/substances/new/?next=<form_url>` (omitted when the form itself is opened in `#lab-subdialog`); an optional `article_number` validated against `article_number_format` when given (blank normalized to none) and refused if another article has it; and an optional `category`, a choice among the article categories (web-app "Searchable choices"), or none. A substance that already has an article or does not exist is refused at the substance. `?next=<path>`, when naming a local path on the same host, sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored;
- `/inventory/articles/<id>/edit/`, `<id>` the ID of the article's substance: the article's `category`, a choice among the article categories (web-app "Searchable choices"), or none, starting with the article's and saved on the article for every size of it; a value that names no article answers 404;
- `/inventory/end-products/new/`: a new item with its `article`, chosen among existing articles (web-app "Searchable choices"), ordered by article number (unnumbered last) then shown name regardless of case, each offered as its heading (`<article_number> · <shown_name>` or `<shown_name>`) and posting its substance's ID, with `?article=<id>` pre-selecting that article when it exists and an inline `Neuer Artikel` (`New article`) sub-dialog link to `/inventory/end-products/new-article/?next=<form_url>` (omitted when opened in `#lab-subdialog`); its `size` and `unit`; its opening count and the `batch` it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, narrowed to the chosen article's substance by the page's script, none standing for unknown batch; the `stocked_on`, optional, left empty for the opening count to set; the `place`, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's ID, or none; and its `note`;
- `/inventory/items/<id>/edit/`: the item's `status`, `stocked_on`, `place`, chosen as on the new-item form, and `note`;
- `/inventory/articles/<id>/number/`, `<id>` the ID of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a value that names no article, the form answers 404;
- `/inventory/deliveries/historical/`: a historical delivery note (`Historischer Lieferschein`, `Historical delivery note`), offered on the maintenance page (web-app "Maintenance page"), whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's ID, or none, as on the note's edit form; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, `Kolben` (`Flask`) when it is a flask, its location where it has one, and its amount, joined by ` · `; and `/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/inventory/deliveries/<id>/edit/`: a note's number (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's ID, or none, starting with the note's, and note; a value that names no recipient is refused at the recipient and saves nothing;
- `/inventory/batches/new/`: a new batch (the goods receipt, titled `Wareneingang` / `Goods receipt`, when the form's address, not its input, names `source=bought` and no `step`; else `Neue Charge` / `New batch`) with its substance by ID (restricted to substances with an article when `?scope=bulk` is given), beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/registry/substances/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step); its source, `hergestellt` when none is chosen, offered as a choice between `hergestellt` and `gekauft` on `Neue Charge` and not offered on `Wareneingang`, whose batch is bought whatever the input names; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a task step names one (task-tracker "Task page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's ID, or none, beside an inline `Neuer Lieferant` (`New supplier`) sub-dialog link to `/registry/suppliers/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step), a value that names no supplier refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and, unless `?no_vessel=1` is given without a step, an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. On `Neue Charge`, the made-only fields (`number`, `journal_entry`) apply when the source is `hergestellt` and the bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) when it is `gekauft`; the fields of the other source are not shown, on the initial render and live when the source is switched, and are ignored when posted, as the new-vessel form ignores the fields of its other mode, so that no field of the other source carries an error; switching never unlocks a server-disabled step journal field. A step's batch form, whose source is fixed, offers no source choice and no bought-only field. `?substance=<id>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?step=<id>` records a batch made by that task step: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the task's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose task is neither planned nor running, a number another made batch has regardless of case, an amount without its unit, and a journal entry whose code is no notebook's are refused. Saving in a dialog triggers `lab-saved` carrying `batch`, `key` (string batch ID), `label`, `substance`, and `substance_label`;
- `/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/inventory/vessels/new/`: a new stored vessel created in one of two modes, `mode` choosing between `Aus Gefäß / Kolben umfüllen` (`Transfer from vessel / flask`, value `transfer`) and `Neuer Bestand zu bestehender Charge` (`New stock for existing batch`, value `opening`). `?scope=bulk` restricts candidate source vessels and batches to substances with an article; `?mode=transfer` or `?mode=opening` sets the initial mode, otherwise `transfer` is the default when at least one candidate open source vessel exists in scope and `opening` otherwise; `Abbrechen` defaults to `/inventory/end-products/bulk/` for `scope=bulk` and `/inventory/vessels/` otherwise, and `?next=<path>`, when naming a local path on the same host, sets both `Abbrechen` and the page-save redirect (which otherwise goes to the new vessel's page). Mode-specific fields are hidden (and disabled in the browser) when the other mode is active, and inactive-mode inputs are ignored on POST: in `transfer` mode, `source` (searchable choice of open vessels in scope, each showing its substance's name and vessel label and carrying its unit for display beside `amount`), `amount` (shown beside the selected source vessel's unit), `location` (optional storage place), `date` (today by default, not in future), and `note` book a mass-conserving transfer into a new stored vessel (`bookings.transfer`, refusing a depleted source at `source`); in `opening` mode, `batch` (searchable choice of batches in scope, each showing its batch and substance name, beside an inline `Neue Charge` / `New batch` sub-dialog link to `/inventory/batches/new/?no_vessel=1&next=<form_url>`, plus `scope=bulk` when in bulk scope, omitted in `#lab-subdialog`), `amount`, `unit`, `location` (optional storage place), and `note` open a new stored vessel (`bookings.open_vessel`). Saving in a dialog triggers `lab-saved` with `select` naming the new vessel (`kind: "vessel"`, `value: <id>`), which selects the new vessel on the vessel and bulk lists whenever the active filters admit it;
- `/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of a task that is planned or running, chosen among those tasks' steps or given as `?step=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/inventory/vessels/<id>/correct/`;
- `/inventory/vessels/<id>/dispose/`, `Entsorgen` (`Dispose`), for an open flask of a task that is not closed: the amount, in the flask's unit and starting with its whole amount exactly as it holds it, the date and a required note; an amount above the flask's is refused, and a vessel that is not a flask or a flask whose task is closed answers the form with an error and books nothing.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and a task's steps, the delivery note forms on the delivery list, its details, the delivery note's page, the open-delivery list (Open deliveries) and the maintenance page (web-app "Maintenance page"), the open-delivery form on the item list, its details, the item page and the open-delivery list, the new-article and article-edit forms on the article list, its details and the article page, and the new-item form on the item list, article details and article page.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery row (Delivery rows). A delivery row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the article's substance chosen in it, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and `ID <id>`, `<id>` its ID, joined by ` · `, in order of the shown name regardless of case and then of the ID, each option naming its substance's ID for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` value that names no substance fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's ID, and a value that names no substance is an error at the field. A batch recorded from a step starts with the step's first product chosen and may be changed to another product of the step. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), to the article's page for the new-article and article-edit forms (or to its valid `next` path when given on the new-article form), and to the page of the item, batch or vessel for every other (or to its valid `next` path when given on `/inventory/vessels/new/`); a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling (when an open vessel exists), its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

#### Scenario: New article
- **WHEN** user `KL` requests `/inventory/end-products/new-article/` while `(E)-Cinnamic acid` already has an article and `New compound 9` does not, and posts `New compound 9` with an empty article number and category `<acids>`, then posts `(E)-Cinnamic acid`, a term's name in angle brackets in a post, such as `<acids>`, standing for that term's ID
- **THEN** the form offers `New compound 9` and not `(E)-Cinnamic acid`, offers a `Neue Substanz` sub-dialog link to `/registry/substances/new/`, the first post creates the article without an article number in `acids` and redirects to `/inventory/articles/<id>/`, `<id>` the ID of `New compound 9`, and the second post refuses `(E)-Cinnamic acid` with an error at `substance`

#### Scenario: Article paths take IDs
- **WHEN** a substance has an article and a test client requests `/inventory/articles/<id>/`, `<id>` its ID, `/inventory/articles/new/` and `/inventory/end-products/new-article/`
- **THEN** the first shows the substance's article page, the second answers 404 and the third opens the new-article form

#### Scenario: New item
- **WHEN** user `KL` posts an item of the existing article `(E)-Cinnamic acid` (`CH-0012`) of 10 µmol with an opening count of 12
- **THEN** the item exists with 12 containers, its only movement is the opening count by `KL`, and the response redirects to its page

#### Scenario: New item pre-selects article and offers sub-dialog
- **WHEN** a signed-in user requests `/inventory/end-products/new/?article=<id>`, `<id>` the ID of `(E)-Cinnamic acid`
- **THEN** the `article` choice has `(E)-Cinnamic acid` selected, offers a `Neuer Artikel` sub-dialog link, and has no `substance`, `article_number`, or `category` field

#### Scenario: Unknown article
- **WHEN** a signed-in user posts the new-item form naming no article or a substance without an article
- **THEN** the form shows an error at `article` and nothing is saved

#### Scenario: Entered consumption replaced
- **WHEN** a signed-in user enters 4 for the second quarter of 2026 and then 5 for the same quarter
- **THEN** the item has one entered value for that quarter, 5

#### Scenario: Fixed identity
- **WHEN** a signed-in user posts the edit form of an item with an article number with a different article number, size and unit
- **THEN** those fields are unchanged

#### Scenario: A batch from a step
- **WHEN** on 2026-11-04 a signed-in user requests `/inventory/batches/new/?step=<id>` for the last step of a running task of `(E)-Cinnamic acid`, a step that names the journal entry `AE-1/9`
- **THEN** the form holds the substance `(E)-Cinnamic acid`, the source `hergestellt`, the date 2026-11-04 and the journal entry `AE-1/9`, not editable, and posting it without an amount shows an error at the amount

#### Scenario: Vessels offered for a filling
- **WHEN** an item of `CH-0012` has an open flask of the batch `KL0412` holding `2` g and a used-up vessel of another batch, and a signed-in user requests the item's filling form
- **THEN** it offers the flask alone, as `KL0412 #<id> · Endprodukt · Kolben · 2 g`

#### Scenario: Substances offered
- **WHEN** the demo data set is written and a signed-in user requests the new-batch form
- **THEN** its substance choice offers `(E)-Cinnamic acid` as `(E)-Zimtsäure · CH-0012 · ID <id>`, `<id>` its ID

#### Scenario: Delivery rows without positions lacking a number
- **WHEN** items `CH-0012` and `Neuverbindung 9` without an article number exist and a signed-in user requests the historical delivery note form
- **THEN** each row offers `CH-0012` and not `Neuverbindung 9`

#### Scenario: Setting a size aside
- **WHEN** a signed-in user posts the edit form of an item with the `status` `not_needed`
- **THEN** the item has that status, its history records the change, and the list shows it as dormant

#### Scenario: Stock entry in the future
- **WHEN** on 2026-11-04 a signed-in user posts the edit form of an item with the `stocked_on` 2026-11-05
- **THEN** the form shows an error at it and the item is unchanged

#### Scenario: A note from the selection
- **WHEN** a signed-in user requests `/inventory/deliveries/historical/?item=<a>&item=<b>&item=<a>&item=<c>`, `<c>` the id of an item without an article number, a term's name in angle brackets in a query, such as `<a>`, standing for that term's ID
- **THEN** the form holds two rows, the first holding item `<a>` and the second `<b>`

#### Scenario: Rows name the location
- **WHEN** an item `CH-0012` of 100 mg named `(E)-Zimtsäure` is kept in the box `Box 7` of the compartment `Fach 2` of the storage location `Schrank`, and a signed-in user requests the historical delivery note form
- **THEN** its rows offer it as `CH-0012 · 100 mg · (E)-Zimtsäure · Schrank › Fach 2 › Box 7`

#### Scenario: Item forms as dialogs
- **WHEN** a signed-in user requests the item list with an item's details and that item's page while an open vessel of the item's substance exists
- **THEN** in the details and on the page, the links `Abfüllen`, `Bestand korrigieren`, `Verbrauch nachtragen`, `Bearbeiten` and `Abgabe buchen`, and on the page each `Stornieren`, open their forms in a dialog

#### Scenario: The form for a quarter
- **WHEN** an item has the entered value 400 for the third quarter of 2026, and a signed-in user requests its consumption form with `?year=2026&quarter=3`
- **THEN** the form names the quarter `Q3 2026` and has no field for the year or the quarter, holds the count 400, names 400 as the value a save replaces, and shows the item's chart and its table of quarters, the third quarter's row linking `Ändern` to the form for that quarter; the same request with `?year=2026&quarter=9` opens the form with fields for the year and the quarter and no value named

#### Scenario: Opening count of a batch
- **WHEN** a signed-in user posts an item of the article `(E)-Cinnamic acid` with an opening count of 4 and the batch `KL0412` of `(E)-Cinnamic acid`, and then another of another size naming a batch of `Acetophenone`
- **THEN** the first item holds 4 containers of `KL0412`, and the second form shows an error at the batch and saves nothing

#### Scenario: Batches narrowed to the item
- **WHEN** a signed-in user's browser runs the page's script on the historical delivery note form, and the user chooses in a row an item of `(E)-Cinnamic acid` after choosing a batch of `Acetophenone`
- **THEN** the row's batch choice offers the batches of `(E)-Cinnamic acid` alone, and no batch is chosen

#### Scenario: A row needs its batch
- **WHEN** a signed-in user posts a historical delivery note with a row holding an item and a count and no batch
- **THEN** the form shows an error at that row's batch and nothing is saved

#### Scenario: Shares offered for a correction
- **WHEN** an item holds 3 containers of `KL0412` and 2 of unknown batch, its substance has the batch `KL0413` too, and a signed-in user requests its correction form
- **THEN** it offers `unbekannt` with 2, chosen, `KL0412` with 3 and `KL0413` with 0

#### Scenario: Opening date entered and cleared
- **WHEN** on 2026-11-24 a signed-in user posts the edit form of a sealed vessel of a bought batch with the `opened_on` 2026-11-10, then with 2026-11-25, then with the field empty
- **THEN** the vessel has the `opened_on` 2026-11-10 after the first, the form shows an error at the field and the vessel keeps 2026-11-10 after the second, and the vessel is sealed after the third

#### Scenario: Goods receipt and conditional batch fields
- **WHEN** a signed-in user requests `/inventory/batches/new/` and `/inventory/batches/new/?substance=<id>&source=bought`, `<id>` the ID of `Benzaldehyde`
- **THEN** the first is titled `Neue Charge`, offers the source as a choice of `hergestellt` and `gekauft`, hides bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`), and offers `Neue Substanz` and `Neuer Lieferant` sub-dialog links; the second is titled `Wareneingang`, fills in `Benzaldehyde`, offers no source choice, and shows no made-only field (`number`, `journal_entry`)

#### Scenario: Goods receipt books a bought batch
- **WHEN** a signed-in user posts `/inventory/batches/new/?source=bought` for `Benzaldehyde` with the field `source` set to `made` and the number `KL0500`
- **THEN** a bought batch of `Benzaldehyde` without a number is saved

#### Scenario: Neue Charge keeps its choice on a retry
- **WHEN** a signed-in user posts `/inventory/batches/new/` with the source `gekauft`, no substance, and then again with the source `hergestellt` and a substance, and a task step's batch form is requested with `?step=<id>&source=bought`
- **THEN** the first shows `Neue Charge` again with `gekauft` chosen and an error at the substance; the second saves a made batch; the step's form is `Neue Charge` with the source `hergestellt`

#### Scenario: New vessel two-mode shortcut
- **WHEN** an open flask of `(E)-Cinnamic acid` (which has an article) holding `4` g and an open vessel of `Acetophenone` (which has no article) exist, and user `KL` requests `/inventory/vessels/new/?scope=bulk`, posts a transfer of `1,5` g from the flask into a new stored vessel at `Kühlschrank 1`, attempts to transfer from a depleted vessel, requests `/inventory/vessels/new/?scope=bulk&mode=opening`, and posts `/inventory/vessels/new/` in `opening` mode for a batch with `500` mg (and also requests `/inventory/vessels/new/?scope=bulk` when no open end-product vessel exists)
- **THEN** the bulk form defaults to `transfer` (or `opening` when no open end-product vessel exists, and respects `?mode=opening`), offers only the `(E)-Cinnamic acid` flask as source and end-product batches with an inline `Neue Charge` sub-dialog link carrying `scope=bulk` and `no_vessel=1`, shows the chosen source vessel's unit beside `amount`, the transfer lowers the flask to `2,5` g and creates a new stored vessel of `1,5` g at `Kühlschrank 1`, transferring from a depleted vessel is refused at `source` with no vessel or movement created, and the opening post creates a new stored vessel of `500` mg and triggers `lab-saved` with `select.kind == "vessel"`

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
- **WHEN** a signed-in user requests `/inventory/batches/new/?substance=<id>&next=%2Finventory%2Fdeliveries%2Fopen%2Fnew%2F%3Fitem%3D1%26item%3D2`, `<id>` the ID of `(E)-Cinnamic acid`, as a page, posts invalid input and then a valid batch, and also requests and posts `/inventory/batches/new/` with `next=https://example.com/` and with `next=//example.com/`
- **THEN** the first form links `Abbrechen` to `/inventory/deliveries/open/new/?item=1&item=2` before and after the validation error and redirects there after saving; the external and protocol-relative `next` values are ignored for both `Abbrechen` (batch list) and the post-save redirect (batch page)

#### Scenario: Suggested numbers locked until edited
- **WHEN** an article `CH-0030`, a delivery note `LS-014` alongside an unnumbered delivery note, and a made batch `KL0412` exist, and user `KL` requests the article number form for an unnumbered article, the historical delivery note form, the new delivery note form for a recipient with open deliveries, and the new-batch form (and also the new-batch form with `?source=bought`)
- **THEN** the first four forms pre-fill `CH-0031`, `LS-015`, `LS-015`, and `KL0413` as read-only inputs beside an `Ändern` button; clicking `Ändern` unlocks, focuses and selects the field; posting either the untouched suggestion or a valid edited number saves that value; the goods-receipt form shows no number; and re-rendering any of them with a validation error leaves the number field editable without `Ändern`

#### Scenario: Configured numbering format drives suggestion
- **WHEN** the `delivery_note_number_format` setting is set to `DN-{n:04d}` and no delivery note matches it, and `batch_number_format` is set to `B-{n:03d}` for a user without initials
- **THEN** the new delivery note form for a recipient with open deliveries and the historical delivery note form suggest `DN-0001`, and the new-batch form suggests `B-001`

#### Scenario: Strict validation of article and delivery-note numbers
- **WHEN** a signed-in user posts the article number form with `BAD-1` and then `CH-1`, and posts the historical delivery note form, the new delivery note form for a recipient with open deliveries, and the delivery note edit form with an empty number, with `ls-001`, and with `LS-1`, `LS-2`, and `LS-3` respectively
- **THEN** `BAD-1`, the empty note numbers, and `ls-001` are refused at the number field; `CH-1`, `LS-1`, `LS-2`, and `LS-3` are accepted

#### Scenario: Two-step confirmation for unusual batch numbers
- **WHEN** user `KL` (with `batch_number_format` `{initials}{n:04d}`) posts the new-batch form for a made batch with the number `CUSTOM-1`, then posts again confirming `CUSTOM-1`, and then edits the batch to `CUSTOM-2` without confirmation and then with confirmation
- **THEN** the first post of `CUSTOM-1` does not save and shows a warning naming the expected format `KL0001`; the second post saves the batch `CUSTOM-1`; the first edit to `CUSTOM-2` warns without saving, and the confirmed edit saves `CUSTOM-2`

#### Scenario: The other source's fields are ignored
- **WHEN** a signed-in user posts `Neue Charge` for `Benzaldehyde` with the source `gekauft`, the supplier `Sigma-Aldrich` and the number `KL0500`, and then with the source `hergestellt`, the number `KL0501` and the supplier `Sigma-Aldrich`
- **THEN** the first saves a bought batch from `Sigma-Aldrich` without a number, and the second a made batch `KL0501` without a supplier

### Requirement: Bulk list
`/inventory/end-products/bulk/` SHALL list the open vessels of every substance that has an article, flasks and vessels of bought batches among them, with the columns `Artikel`, `Gefäß`, `Charge`, `Herkunft`, `Menge`, `Ort`, `Datum` and `Reicht für` (`Article`, `Vessel`, `Batch`, `Source`, `Amount`, `Location`, `Date`, `Fills`): the article number, `ohne Nr.` (`no number`) for an article without one, and the substance's name, linking to the article's page (Article page); `#<id>`, linking to the vessel's page; the batch, linking to its page; the batch's source as the batch list shows it; the amount; the location, or `Kolben` (`Flask`) for a flask; the batch's date; and, for each item of the article, by size, the number of its containers the vessel would fill as Filling from bulk counts it, shown as `<number> × <size>` and joined by `oder` (`or`), or `Molmasse fehlt` (`Molar mass missing`) for an item the vessel does not convert into. For a signed-in user each such alternative links to that item's filling form with the vessel chosen. The vessels are ordered by article number, articles without one last and by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id.

GET parameters select the vessels listed and keep their values: `q` those in whose article number, or in whose substance's name or German name, or batch number or supplier's batch, the text is found regardless of case; `location` those at the storage place with that ID or a place under it; `source`, `made` or `bought`, those of batches of that source; and `flask=1` the flasks alone. The page offers the places as Storage places states. The list shows its vessels in the views `Tabelle` and `Details`, remembered in the cookie `bulk-list-view`, with one vessel selected by `selected=<id>`, as the item list does with its items. The details view shows, with the table, the selected vessel: its batch, source, amount, location, the containers it would fill, and its five newest movements as the vessel page shows them, with a link to the vessel's page. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/inventory/vessels/new/?scope=bulk`.

#### Scenario: Vessels of end products
- **WHEN** the database holds an item `CH-0012` of 100 mg and one of 1 g of `(E)-Cinnamic acid`, whose substance has the molar mass 148.16, a stored vessel of a made batch of it holding `2,5` g, its task's flask holding `4` g, a vessel of a bought batch of it holding `50` g, and a vessel of a made batch of `Acetophenone`, which has no article, and a test client requests the bulk list
- **THEN** it lists the three vessels of `(E)-Cinnamic acid` and not the vessel of `Acetophenone`, the flask with `Kolben`, the bought vessel with `gekauft`, and the stored vessel with `25 × 100 mg oder 2 × 1 g`

#### Scenario: A vessel that does not convert
- **WHEN** an item of 10 µmol of a substance without a molar mass has an open vessel of `600` mg
- **THEN** the bulk list shows `Molmasse fehlt` for that item in the vessel's row

#### Scenario: Filling from the bulk list
- **WHEN** a signed-in user requests the bulk list holding a vessel of `(E)-Cinnamic acid` and follows the alternative of its item of 100 mg
- **THEN** the filling form of that item opens with that vessel chosen

#### Scenario: Flasks alone
- **WHEN** the bulk list holds a flask and a stored vessel, and a test client requests it with `flask=1`
- **THEN** it lists the flask alone

### Requirement: Lists by substance
`/inventory/intermediates/` and `/inventory/chemicals/` SHALL list the substances that have an open vessel of the category `Zwischenprodukte` and of `Handelschemikalien` respectively (Stock categories), one row per substance, under the headings `Zwischenprodukte` (`Intermediates`) and `Handelschemikalien` (`Commercial chemicals`), and ordered by the substance's name regardless of case. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/` on the intermediate list and `Wareneingang` (`Goods receipt`) to `/inventory/batches/new/?source=bought` on the commercial chemical list.

A row's cells describe the substance's open vessels of the list's category that the filters admit, its vessels for short. Locations are ordered by their paths as web-app "Main lists" orders text; other texts regardless of case.

- `Substanz` (`Substance`): the substance's name, linking to its page, followed on the intermediate list by its chemical classes, by label, and on the commercial chemical list by its short name and CAS number where it has them; and the mark `+gekauft` (`+bought`) on the intermediate list, `+hergestellt` (`+made`) on the commercial chemical list, when the substance has an open vessel of the other of the two categories, whatever the filters;
- `Menge` (`Amount`): the amount in its vessels summed per unit, the units in the order `mg`, `g`, `µmol`, `mmol`;
- `Gefäße` (`Vessels`): their number, followed on the intermediate list by `<n> Kolben` (`<n> in flask`) when flasks are among them, and on the commercial chemical list by `(<n> versiegelt)` (`(<n> sealed)`) when sealed vessels are among them;
- `Ort` (`Location`): from the stored vessels, the location they all share, else the first followed by `+<n>`, the number of other locations, a stored vessel without a location counting as the location `nicht hinterlegt` (`not recorded`), placed last; then, on the intermediate list, `im Kolben` (`in flask`) when flasks are among them, alone when all are flasks; a flask's own location is not shown;
- on the intermediate list, `Herkunft` (`Source`): the numbers of the tasks whose steps made the batches, linking to the tasks' pages, in the order of the tasks' numbers by value, at most two followed by `+<n>`, then `ohne Auftrag` (`no task`) when a batch was made by no step, alone when none was; and `Alter` (`Age`): the age of the newest and of the oldest batch date among its vessels, joined by ` – `, or one when the two read alike, `–` when no batch has a date, and marked as old, in a `span.age-old`, when the oldest age is a year or more;
- on the commercial chemical list, `Gruppe` (`Group`): the substance's inventory group; `Lieferanten` (`Suppliers`): the suppliers of the batches, `unbekannt` (`unknown`) for a batch without one, the first followed by `+<n>`, the number of the others; and `Angebrochen` (`Opened`): the earliest `opened_on` among its vessels, or `versiegelt` (`sealed`) when all are sealed.

An age runs from a batch's date to today in whole calendar months, a month being complete on the same day of the month, or on a shorter month's last day: `heute` (`today`) for today, `1 Tag` (`1 day`) and `<n> Tage` (`<n> days`) below one month, `<n> Mon.` (`<n> mo.`) below twelve months, and `<y> J` (`<y> y`) or `<y> J <m> Mon.` (`<y> y <m> mo.`) from twelve months.

GET parameters filter the list and keep their values; a filter on vessels admits vessels, and a row is listed while it has at least one vessel the filters admit:

- on both lists, `q`: vessels in whose substance's name, German name, short name or CAS number, or in whose batch's number, supplier's batch or supplier's label or German label, the text is found regardless of case, and on the intermediate list also in the number of the task that made the batch; and `location`: stored vessels at the storage place with that ID or a place under it, flasks never;
- on the intermediate list, `class`: substances filed under the chemical class with that ID or under a class filed below it, at any depth; `flask=1`: flasks; and `old=1`: vessels whose batch's age is a year or more;
- on the commercial chemical list, `group`: substances filed under the inventory group with that ID or under a group filed below it, at any depth; `supplier`: vessels of batches bought from the supplier with that ID; and `sealed=1`: sealed vessels.

A `class` or `group` value that names no term lists none. The page offers the places of the category's open stored vessels and those above them, as Storage places states, and each supplier of its bought batches by its shown label, and each term of the chemical classes or inventory groups in the order of the vocabulary's page; the value in force is offered even when no vessel has it any more. The list shows its substances in the views `Tabelle` and `Details`, remembered in the cookies `intermediate-list-view` and `chemical-list-view`, with one substance selected by `selected=<id>`, `<id>` its ID, as the item list does with its items.

The details view shows, with the table, the selected substance and its vessels, the same vessels its row describes: its name, linking to its page, and for a signed-in user `Neue Charge` to `/inventory/batches/new/?substance=<id>` on the intermediate list and `Wareneingang` to `/inventory/batches/new/?substance=<id>&source=bought` on the commercial chemical list; and its lot table, a table of its vessels, ordered by their batch's date, oldest first and vessels without one last, then by id, with the columns `Gefäß`, `Charge`, `Menge`, `Ort`, `Herkunft` and `Datum` (`Vessel`, `Batch`, `Amount`, `Location`, `Source`, `Date`), and on the commercial chemical list `Angebrochen am` (`Opened on`) after `Datum`: `#<id>`, linking to the vessel's page; the batch, linking to its page; the amount; the location, `nicht hinterlegt` without one, or `Kolben` (`Flask`) for a flask; for a made batch the task's number linking to its page and the step's label, or `ohne Auftrag` when no step made it, followed by the journal entry linking to its notebook's page where the batch names one, and for a bought batch the supplier and the supplier's article number; the batch's date; and the `opened_on` or `versiegelt`. Each row of the lot table carries `data-item` with the vessel's id, and the lot table sorts in the browser (web-app "Widgets").

One vessel of the lot table is selected, its lot: the one `lot=<id>` names among the vessels the table lists, else the first. Its row carries `aria-current="true"`, and a click without a modifier key in a row, not on its links, or the arrow keys up and down within the lot table, select another lot without changing the selected substance. With the lot table the details show the lot's details as the vessel list's details show a vessel (Vessel details): its note, its five newest movements and, for a signed-in user, `Entnahme` (`Withdraw`) on an open vessel, `Umfüllen` (`Transfer`), `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and `Entsorgen` (`Dispose`) on an open flask of a task that is not closed, which open the vessel's forms in a dialog over the page (web-app "Form dialogs"). The lot's details come from `/inventory/intermediates/<substance>/lots/<id>/` and `/inventory/chemicals/<substance>/lots/<id>/`, `<substance>` the substance's ID, which answer an htmx request with the lot's details alone and set `HX-Replace-Url` to the list's URL with the active filters, `selected` naming the substance and `lot` naming the vessel, vary on `HX-Request` and `HX-Current-URL`, and redirect any other request there; an ID or a value that names no open vessel of the substance in the list's category answers 404, and so does an id of a vessel the active filters, those of a same-host `HX-Current-URL`, else of the request's query, do not admit. The list's address names the resolved `lot` whenever a lot is selected, as it names the resolved `selected`. The substance's details endpoint answers the selection of a substance: it shows and names the first vessel of its lot table as the lot, whatever `lot` the request or `HX-Current-URL` carries, and names no lot when the filters admit none of its vessels.

The list selects only among the substances it lists, so after a save that leaves the selected substance no vessel the filters admit, the first substance listed is selected, and none when the list is empty. Details requested directly for a substance that has open vessels of the category, none of which the filters admit, show `Keine Gefäße` (`No vessels`) in place of the table.

#### Scenario: Intermediates by substance
- **WHEN** `Acetophenone`, which has no article, has a flask of a batch made by a step of task `T-021` holding `1` g, a stored vessel of the same batch holding `1,5` g in `Chemikalienschrank 3` and one of a batch made by a step of `T-008` holding `12` g there, and a bought vessel, and a test client requests the intermediate list
- **THEN** it shows one row of `Acetophenone` with `14,5 g`, `3` and `1 Kolben`, `Chemikalienschrank 3` and `im Kolben`, `T-008` and `T-021`, and the mark `+gekauft`

#### Scenario: Commercial chemicals by substance
- **WHEN** `Benzaldehyde`, which has no article, has a bottle bought from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, and one bought from `TCI` holding `100` g in `Kühlschrank 2`, sealed, and a test client requests the commercial chemical list
- **THEN** it shows one row of `Benzaldehyde` with `141 g`, `2 (1 versiegelt)`, `Kühlschrank 1 +1`, `Sigma-Aldrich +1` and `05.03.2026`

#### Scenario: Filters narrow the sums
- **WHEN** the same database is listed with `supplier=<tci>`, and then with `sealed=1`, a term's name in angle brackets in a query, such as `<tci>`, standing for that term's ID
- **THEN** both show the row of `Benzaldehyde` with `100 g`, one vessel, `Kühlschrank 2`, `TCI` and `versiegelt`, and its details list that bottle alone

#### Scenario: Locations not recorded
- **WHEN** a substance has two bought bottles, one in `Regal 10` and one without a location, and another substance a flask alone on the intermediate list
- **THEN** the first row shows `Regal 10 +1`, its details `nicht hinterlegt` for the second bottle, and the second row `im Kolben`

#### Scenario: Containers of the selected substance
- **WHEN** a signed-in user with the cookie `intermediate-list-view` set to `details` requests the intermediate list with `selected=<id>`, `<id>` the ID of `Acetophenone`
- **THEN** the lot table shows the three vessels of `Acetophenone`, the flask with `Kolben` and `T-021`; the first is the selected lot, whose details offer `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog; and the details link `Neue Charge` to `/inventory/batches/new/?substance=<id>`

#### Scenario: Booking in a dialog
- **WHEN** a signed-in user selects a vessel holding `12` g as the lot, opens its `Entnahme` and books `2` g into a step of a running task
- **THEN** the dialog closes, the row shows the substance's amount `2` g lower, the lot table and the lot's details show the vessel with `10 g`, and the list's selection, lot and view are unchanged

#### Scenario: The last admitted bottle opened
- **WHEN** with `sealed=1` the commercial chemical list shows `Benzaldehyde` and `Toluene`, `Benzaldehyde` selected with one sealed bottle, and a signed-in user books a withdrawal from that bottle in its dialog; and then, with `Toluene` alone left and selected, books one from its only sealed bottle
- **THEN** after the first save the list shows `Toluene` alone, selected, and the address names it; after the second the list shows no substance and the details none

#### Scenario: One bottle with its movements
- **WHEN** a substance has a single bought vessel, from which two withdrawals were booked, and a test client requests the commercial chemical list with `selected` naming it and the cookie `chemical-list-view` set to `details`
- **THEN** the lot table lists that vessel alone, selected, and the lot's details show its opening and two withdrawals, the newest first

#### Scenario: Ages
- **WHEN** on 2026-11-24 one substance has intermediates of batches dated 2026-11-20 and 2026-04-06, another has one of a batch dated 2025-05-01, and a third one of a batch dated 2025-11-24
- **THEN** the first row's age shows `4 Tage – 7 Mon.` with no `span.age-old`, the second row's `1 J 6 Mon.` and the third row's `1 J`, both in a `span.age-old`, and `old=1` lists the second and third substances alone

#### Scenario: Month ends
- **WHEN** on 2026-02-28 a batch is dated 2026-01-31, and on 2026-02-27 another is dated 2026-01-31
- **THEN** the first shows `1 Mon.` and the second `27 Tage`

#### Scenario: Classes below a class
- **WHEN** `Acetophenone` has the chemical class `aryl-ketones`, filed under `ketones`, and a test client requests the intermediate list with `class=<ketones>`, and with `class=nothing`, a term's name in angle brackets in a query, such as `<ketones>`, standing for that term's ID
- **THEN** the first lists `Acetophenone` and the second lists no substance

#### Scenario: Selecting a lot
- **WHEN** `Acetophenone` has three stored intermediate vessels in the storage location `shelf-1`, labelled `Regal 1`, and a test client requests the intermediate list with `selected=<a>`, `<a>` the ID of `Acetophenone`, and `lot` naming the second, then with `lot` naming a vessel of another substance, and then requests the second vessel's lot details with `HX-Request: true` and a same-host `HX-Current-URL` of `/inventory/intermediates/?location=<shelf-1>&selected=<a>`, and once without htmx, a term's name in angle brackets in a query, such as `<a>`, standing for that term's ID
- **THEN** the first page marks the second vessel's row and shows its details; the second marks the first vessel's row; the htmx answer holds the lot's details alone, varies on `HX-Request` and `HX-Current-URL`, and sets `HX-Replace-Url` to `/inventory/intermediates/?location=<shelf-1>&selected=<a>&lot=<id>`; and the other answer redirects to the list with `selected=<a>` and `lot=<id>`

#### Scenario: A lot the filters hide
- **WHEN** `Benzaldehyde` has an opened and a sealed bottle, and a test client requests the opened bottle's lot details at `/inventory/chemicals/<b>/lots/<id>/`, `<b>` the ID of `Benzaldehyde`, with `HX-Request: true` and a same-host `HX-Current-URL` of `/inventory/chemicals/?sealed=1&selected=<b>`
- **THEN** it answers 404

#### Scenario: The selected lot opened
- **WHEN** with `sealed=1` the commercial chemical list shows `Benzaldehyde` with two sealed bottles, the second selected as the lot, and a signed-in user books a withdrawal from it in its dialog
- **THEN** after the save `Benzaldehyde` stays selected, the lot table lists the first bottle alone, it is the lot, its row is marked and its details shown, and the address names it as `lot`

#### Scenario: A new substance brings its first lot
- **WHEN** a test client requests `/inventory/intermediates/<id>/` with `HX-Request: true` and a same-host `HX-Current-URL` naming another substance and one of its lots
- **THEN** `HX-Replace-Url` names `selected=<id>` and `lot` naming the first vessel of the lot table of the substance `<id>`, not the earlier lot

#### Scenario: A lot of another substance
- **WHEN** a test client requests `/inventory/intermediates/<a>/lots/<id>/`, `<a>` the ID of `Acetophenone`, with `<id>` naming a vessel of another substance, and `/inventory/chemicals/<a>/lots/<id>/` with `<id>` naming an intermediate vessel of `Acetophenone`
- **THEN** both answer 404

### Requirement: Live inventory lists
All eight inventory lists—`/inventory/end-products/`, `/inventory/intermediates/`, `/inventory/chemicals/`, `/inventory/end-products/bulk/`, `/inventory/end-products/articles/`, `/inventory/deliveries/`, `/inventory/batches/`, and `/inventory/vessels/`—SHALL implement live list updates (web-app "Live lists") as main lists (web-app "Main lists"):

- Each list's filter form updates `#item-rows` in place with `outerMorph` and updates its count, `#item-head`, `#item-detail` and `#filter-selected` out of band with disjoint `:outerMorph` selectors. It uses triggers scoped exclusively to its own controls: `submit`; a single `change` clause, `change target:select` when only selects are inside `#filters`, or a `change` trigger limited to the form's select and check box controls when both selects and checkboxes are inside `#filters`; and `search from:#filter-q` / `input delay:200ms from:#filter-q` where present. It synchronizes with split-view row requests on `#main:replace`.
- Each list's column header links update `#item-rows` in place via HTMX with `hx-sync="#main:replace"`, and its count, `#item-head`, `#item-detail` and `#filters` out of band, keeping their `href` fallbacks.
- On `/inventory/end-products/`, the header links (`#item-head`), the stock-status menu links (`#stock-entries`) and the `Reset` link in `#list-summary` use disjoint OOB targets that morph `#filters:outerMorph`, without separately targeting their children `#filter-selected` or `#filter-hidden`, so visible filter controls stay synchronized with the applied response and URL. They keep their `href` / `method="get"` fallbacks.
- Each list's HTMX GET response sets `HX-Push-Url` to its canonical path and cleaned query. On every list the query names `sort` and `dir=desc` as web-app "Main lists" states, and the resolved `selected` (omitted when empty):
  - `/inventory/end-products/`: nonempty `q`, `category`, `stock`, `container`, `place`, and `selected` naming an item ID;
  - `/inventory/intermediates/`: nonempty `q`, `location`, `class`, `flask=1`, `old=1`, `selected` naming a substance's ID, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/inventory/chemicals/`: nonempty `q`, `location`, `group`, `supplier`, `sealed=1`, `selected` naming a substance's ID, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/inventory/end-products/bulk/`: trimmed `q`, nonempty `location`, valid `source`, `flask=1`, and `selected` naming a vessel ID;
  - `/inventory/end-products/articles/`: trimmed `q`, nonempty `category`, `unnumbered=1`, and `selected` naming a substance's ID;
  - `/inventory/deliveries/`: trimmed `q`, numeric `item`, and `selected` naming a note ID;
  - `/inventory/batches/`: trimmed `q`, and `selected` naming a batch ID;
  - `/inventory/vessels/`: valid `kind`, `flask=1`, `empty=1`, and `selected` naming a vessel ID.
- The details endpoints set `HX-Replace-Url` to their list URL with the active filters and `selected` naming the requested record. They are `/inventory/items/<id>/detail/`, `/inventory/intermediates/<substance>/`, `/inventory/chemicals/<substance>/`, `/inventory/end-products/bulk/<id>/`, `/inventory/end-products/articles/<substance>/`, `<substance>` a substance's ID, `/inventory/deliveries/<id>/detail/`, `/inventory/batches/<id>/detail/`, and `/inventory/vessels/<id>/detail/`. The intermediate and commercial chemical lists' substance endpoints also name the substance's first lot, and their lot endpoints, `/inventory/intermediates/<substance>/lots/<id>/` and `/inventory/chemicals/<substance>/lots/<id>/`, name `selected` and `lot` ("Lists by substance").

#### Scenario: Live filtering on category lists
- **WHEN** a test client requests `/inventory/intermediates/?location=<shelf-1>&sealed=1&selected=missing`, `/inventory/intermediates/?location=nowhere`, and `/inventory/chemicals/?sealed=1&flask=1` with `HX-Request: true`, a term's name in angle brackets in a query, such as `<shelf-1>`, standing for that term's ID
- **THEN** each page's filter form carries `hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers, `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and `hx-select-oob` naming `#category-count:outerMorph`, `#item-head:outerMorph`, `#item-detail:outerMorph`, and `#filter-selected:outerMorph`
- **AND** the first sets `HX-Push-Url` to `/inventory/intermediates/?location=<shelf-1>&selected=<resolved>&lot=<resolved>`, dropping `sealed`; the second to `/inventory/intermediates/?location=nowhere` with no `selected`; and the third to `/inventory/chemicals/?sealed=1&selected=<resolved>&lot=<resolved>`, dropping `flask`

#### Scenario: Live filtering, sorting, stock status, and reset on the item list
- **WHEN** a test client requests `/inventory/end-products/?category=<esters>&stock=bogus&sort=stock&dir=desc&q=` with `HX-Request: true`, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** `#filters`, the `#item-head` sort links, the `#stock-entries` links, and the `#list-summary` reset link carry HTMX live attributes targeting `#item-rows` with `outerMorph` and `hx-sync="#main:replace"`, and `#filters` triggers on a change of its `container` and `place` selects
- **AND** the sort, stock, and Reset links' `hx-select-oob` morph `#filters:outerMorph` without overlapping `#filter-selected` or `#filter-hidden`, and `HX-Push-Url` equals `/inventory/end-products/?category=<esters>&sort=stock&dir=desc&selected=<resolved>`

#### Scenario: Live filtering on bulk, article, delivery, batch, and vessel lists
- **WHEN** a test client requests `/inventory/end-products/bulk/?flask=1&source=bogus&q=+CH+`, `/inventory/deliveries/?q=+LS+&item=abc`, `/inventory/batches/?q=+B-1+&sort=bogus`, `/inventory/vessels/?kind=bogus&empty=1&sort=amount`, and `/inventory/end-products/articles/?q=+zimt+&category=&unnumbered=1` with `HX-Request: true`
- **THEN** each list's filter form carries scoped HTMX live attributes targeting `#item-rows` with `outerMorph`, `hx-sync="#main:replace"`, and `:outerMorph` OOB targets for its count, `#item-head`, `#item-detail` and `#filter-selected`
- **AND** their `HX-Push-Url` headers drop invalid values, trim `q`, resolve `selected`, drop the batch list's unknown `sort`, keep the vessel list's `sort=amount`, and drop the article list's empty `category`

#### Scenario: Inventory details endpoints replace the list URL
- **WHEN** a test client requests these with `HX-Request: true`:, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
  - `/inventory/items/<id>/detail/` with `HX-Current-URL: http://testserver/inventory/end-products/?category=<esters>&selected=999`;
  - `/inventory/intermediates/<substance>/?location=<shelf-1>`;
  - `/inventory/items/<id>/detail/` with a foreign-host `HX-Current-URL`;
  - `/inventory/batches/<id>/detail/` with `HX-Current-URL: http://testserver/inventory/batches/?q=KL&sort=yield`;
  - `/inventory/end-products/articles/<article>/` with `HX-Current-URL: http://testserver/inventory/end-products/articles/?unnumbered=1&selected=nope`
- **THEN** the first sets `HX-Replace-Url` to `/inventory/end-products/?category=<esters>&selected=<id>`, the second to `/inventory/intermediates/?location=<shelf-1>&selected=<substance>&lot=<first>`, the third to `/inventory/end-products/?selected=<id>`, the fourth to `/inventory/batches/?q=KL&sort=yield&selected=<id>`, and the fifth to `/inventory/end-products/articles/?unnumbered=1&selected=<article>`
- **AND** all five return only `#item-detail`

### Requirement: Open deliveries
The `inventory` package SHALL book open deliveries (`Abgaben ohne Lieferschein`, `deliveries without note`): deliveries made before the delivery note that records them, each a `delivery` movement (Item movements) of an item with an article number, from the share of a batch of the item's substance (Stock by batch), with a count above zero, a date never after today, a recipient, an optional note, and no delivery note. A delivery's recipient is either one of the recipients (Recipients and suppliers) or own use (`Eigener Bedarf`, `Own use`); deliveries are of one recipient when they name the same recipient. A delivery that names no delivery note, is not for own use and is not reversed is open. A delivery for own use is complete when it is booked: it is never open, and no note names it. Open deliveries and deliveries for own use are reversed as any delivery is; a reversed delivery is no longer open.

For a signed-in user, the application SHALL offer:

- `/inventory/deliveries/open/new/`: open deliveries with rows (Delivery rows), each offering the items and batches the historical delivery note form's rows offer, shown as they show them, with `?item=` and the page's script narrowing the batches as on that form (Inventory forms), and a date, today by default, a recipient and a note, all three for every row. The recipient is a choice among the recipients (web-app "Searchable choices"), by their shown labels, or none, beside a check box `Eigener Bedarf` (`Own use`) and an inline `Neuer Empfänger` (`New recipient`) sub-dialog link to `/registry/recipients/new/?next=<form_url>`, left out when the form is itself opened in `#lab-subdialog`; a recipient saved there is added to the choice and chosen; a form with a recipient and the check box, or with neither, is refused at the recipient, and so is a recipient that names none. A row with only some of item, batch and count is refused at the field missing, rows left empty are ignored, and a form without a row is refused. It books, for each row in order, an assignment where the row's batch holds too few containers, then the row's delivery, to the recipient or for own use, all dated as the form and in one transaction; a row asking for more containers than its batch and the item's share of unknown batch hold, after the rows before it, an item and batch twice, and a batch of another substance than the item's are refused at that row, and nothing changes. The form is titled `Abgabe buchen` (`Book delivery`). It is a page, and a saved form leads, with a message naming the number of deliveries, to the open-delivery list;
- `/inventory/deliveries/new/` (`Neuer Lieferschein`, `New delivery note`): a current delivery note made from open deliveries. With `?recipient=<id>`, `<id>` the ID of a recipient with open deliveries, it is the collection form of that recipient: a current delivery note to that recipient made from its open deliveries, with its number pre-filled as a read-only suggestion from `delivery_note_number_format` beside an `Ändern` (`Change`) button (required and matching `delivery_note_number_format`), date, today by default, and note, as on the historical delivery note form, the recipient shown and not editable, and every open delivery of that recipient, each with a check box, checked by default, shown with its date, the item as a delivery note's row shows it, its batch and its count. Saving makes the note with that recipient, one line for each item and batch among the deliveries checked, its count their sum, sets each checked delivery's `delivery_note` to the note, and books no movement, all in one transaction. A form with no delivery checked, a date after today or before the newest checked delivery's date, a number another note has, and a checked delivery that is not an open delivery of that recipient when the form is saved are refused with an error on the form, and nothing changes; this holds too when no open delivery of that recipient is left by then. A saved form leads, with a message naming the note, to the note's page. Requested with GET without `recipient`, or with one that names no recipient with an open delivery, the form starts from the open deliveries as they are: where no recipient has one, it says `Es gibt keine offenen Abgaben.` (`There are no open deliveries.`), offers no field, and links `Abgabe buchen` (`Book delivery`) to the open-delivery form; where one recipient has, it is that recipient's collection form, posting with that recipient's ID as `recipient`; where several have, it lists them, in the order of the open-delivery list, each with the number of its open deliveries and linking to its collection form, and offers no field. In a dialog, these links show what they lead to in the same dialog (web-app "Form dialogs").

`/inventory/deliveries/open/` SHALL list the open deliveries by recipient, the recipients by their shown labels, each with the number of its deliveries and, for a signed-in user, a link `Lieferschein erstellen` (`Make delivery note`) to the collection form for that recipient; and under each recipient its deliveries, oldest date first, then oldest booking first, each with its date, the item's article number linking to its page, its name and size, the batch linking to its page, the count, the user's initials and the note. A signed-in user sees beside each delivery `Stornieren` (`Reverse`), which opens the delivery's reversal form in a dialog over the page (web-app "Form dialogs"), and a link `Abgabe buchen` (`Book delivery`) to the open-delivery form.

#### Scenario: An open delivery lowers the stock
- **WHEN** on 2026-11-25 a signed-in user books an open delivery of 2 containers of the batch `KL0412` of an item holding 5 of it, to `AK Weber`
- **THEN** the item has 3, its newest movement is a delivery of 2 dated 2026-11-25 to `AK Weber` naming no delivery note, the open-delivery list lists it under `AK Weber`, and no delivery note exists

#### Scenario: A recipient is required
- **WHEN** the recipient `weber` exists and a signed-in user posts the open-delivery form with a row of 2 containers, once with no recipient and without `Eigener Bedarf`, and once with the recipient `<weber>` and `Eigener Bedarf` checked, a term's name in angle brackets in a post, such as `<weber>`, standing for that term's ID
- **THEN** each time the form shows an error at the recipient and the item keeps its quantity

#### Scenario: Recipients offered
- **WHEN** the recipients `production`, labelled `Produktion`, and `weber`, labelled `AK Weber`, exist, and a signed-in user requests the open-delivery form and then posts it with a row and a recipient value that names no recipient
- **THEN** its recipient is a searchable choice offering `AK Weber` and `Produktion`, in that order, with an empty option, and the post shows an error at the recipient and books nothing

#### Scenario: Own use
- **WHEN** on 2026-11-25 a signed-in user books, with `Eigener Bedarf` checked, a delivery of 2 containers of `KL0412` of an item holding 5 of it
- **THEN** the item has 3, the delivery is for own use and names no delivery note, the open-delivery list does not list it, the delivery list does not count it as open, and the item's consumption in the fourth quarter of 2026 is 0 and its own use 2

#### Scenario: One row too many refuses the form
- **WHEN** a signed-in user posts the open-delivery form with 2 containers of a batch of an item holding 5 of it, and 4 of a batch of an item holding 3 of it and none of unknown batch
- **THEN** the form shows an error at the second row and both items keep their quantities

#### Scenario: Grouped by recipient
- **WHEN** the open deliveries are one to `Produktion` and two to `AK Weber`, and a signed-in user requests the open-delivery list
- **THEN** it lists `AK Weber` with 2 deliveries before `Produktion` with 1, each linking `Lieferschein erstellen` to `/inventory/deliveries/new/?recipient=<id>`, `<id>` the ID of its recipient

#### Scenario: The week's note of one recipient
- **WHEN** an item has open deliveries to `Produktion` of 2 and 1 containers of `KL0412` dated 2026-11-23 and 2026-11-25, another item one of 3 of `KL0420` to `Produktion` and one of 1 of `KL0420` to `AK Weber`, and on 2026-11-27 a signed-in user posts the collection form for `Produktion` dated 2026-11-27 with its defaults
- **THEN** one current note exists, to `Produktion` and dated 2026-11-27, with a line of 3 of `KL0412` and a line of 3 of `KL0420`; both items keep their quantities; the three deliveries name the note and keep their dates; and the open-delivery list lists the delivery to `AK Weber` alone

#### Scenario: Another recipient's delivery refused
- **WHEN** a signed-in user posts the collection form for `Produktion` with an open delivery to `AK Weber` checked
- **THEN** the form shows an error, no note exists, and the delivery is still open

#### Scenario: A delivery left for the next note
- **WHEN** a signed-in user posts the collection form for a recipient with one of its two open deliveries unchecked
- **THEN** the note has a line of the checked delivery alone, and the open-delivery list still lists the other

#### Scenario: No note dated before its deliveries
- **WHEN** an open delivery is dated 2026-11-25 and a signed-in user posts the collection form for its recipient dated 2026-11-24 with it checked
- **THEN** the form shows an error at the date and no note exists

#### Scenario: Collected twice
- **WHEN** two collection forms for one recipient are prepared with that recipient's only open delivery checked and then posted one after the other
- **THEN** the first makes its note, the second shows an error on the form rather than leading to the list, and only one note exists

#### Scenario: Collected by ID
- **WHEN** the only open delivery is to the recipient `weber`, labelled `AK Weber & Co + #2`, and a signed-in user follows its group's `Lieferschein erstellen` and posts the form with its defaults, a term's name in angle brackets in a query, such as `<weber>`, standing for that term's ID
- **THEN** the link names `?recipient=<weber>`, the form shows the recipient as `AK Weber & Co + #2`, the note names `weber`, and the open-delivery list is empty

#### Scenario: Nothing to collect
- **WHEN** no open delivery exists and a signed-in user requests the new delivery note form, and the same with `?recipient=<weber>`, a term's name in angle brackets in a query, such as `<weber>`, standing for that term's ID
- **THEN** each answer says `Es gibt keine offenen Abgaben.`, links `Abgabe buchen` to `/inventory/deliveries/open/new/`, offers no field, and nothing is booked

#### Scenario: One recipient to collect
- **WHEN** only `AK Weber`, the recipient `weber`, has open deliveries, and a signed-in user requests the new delivery note form, and the same with `?recipient=<production>` naming a recipient without open deliveries and with `?recipient=no-such-recipient`, a term's name in angle brackets in a query, such as `<production>`, standing for that term's ID
- **THEN** each answer is the collection form of `weber`, posting to `/inventory/deliveries/new/?recipient=<weber>`, with its deliveries checked

#### Scenario: A recipient chosen first
- **WHEN** `Produktion`, the recipient `production`, has one open delivery and `AK Weber`, the recipient `weber`, has two, and a signed-in user requests the new delivery note form, a term's name in angle brackets in a query, such as `<weber>`, standing for that term's ID
- **THEN** it lists `AK Weber` with 2 before `Produktion` with 1, linking to `/inventory/deliveries/new/?recipient=<weber>` and `/inventory/deliveries/new/?recipient=<production>`, and offers no field

#### Scenario: A new recipient while booking
- **WHEN** a signed-in user requests the open-delivery form, and the same targeting `#lab-subdialog-body`
- **THEN** the first offers `Neuer Empfänger` linking to `/registry/recipients/new/` with `next` naming the form's URL, and the second offers no `Neuer Empfänger`

#### Scenario: A reversed open delivery is not collected
- **WHEN** a signed-in user reverses an open delivery with a note
- **THEN** the item has its containers back, and neither the open-delivery list nor the collection form for its recipient offers the delivery

#### Scenario: One delivery of a line reversed
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated in the fourth quarter of 2026, and a signed-in user reverses the delivery of 1
- **THEN** the note's line of `KL0412` shows `teilweise storniert`, the note shows as partly reversed, and the item's consumption in that quarter is 2

### Requirement: Article list
`/inventory/end-products/articles/` SHALL list every article, with the columns `Artikelnr.`, `Name`, `Kategorie`, `Eingeführt` and `Erste Lieferung` (`Article no.`, `Name`, `Category`, `Introduced`, `First delivery`): the article number, empty for an article without one; the article's name, linking to the article's page (Article page); its category, `–` when it has none; the day it was introduced, `–` when it has none; and the day of its first delivery, `–` when it has none. The first delivery is the earliest of the deliveries and lines of historical notes of its items that count as consumption (Consumption): a delivery that is neither reversed nor for own use, dated the day it was made whether a delivery note names it or not, or a line of a historical note that is not reversed, dated by its note. The day it was introduced is the earliest of the `stocked_on` of its items (Items) and its first delivery. Its default order is by `Artikelnr.` ascending: by article number, articles without one last, then by name regardless of case; every column sorts (web-app "Main lists").

GET parameters select the articles listed and keep their values: `q` those in whose article number, category's label or German label, or in whose substance's name or German name, the text is found regardless of case; `category` those of the article category with that ID, the page offering each category in use; and `unnumbered=1` (`Ohne Artikelnr.`, `Without article no.`) those without an article number. The list shows its articles in the views `Tabelle` and `Details`, remembered in the cookie `article-list-view`, with one article selected by `selected=<id>`, the ID of its substance. The details view shows, with the table, the selected article under its heading (Article page), with a link to the article's page and its parts `Artikeldaten` (`Article data`), `Gebinde`, `Prognose`, `Bulk` and `Aufgaben` as the article's page shows them, its change history left to the page. Its details endpoint is `/inventory/end-products/articles/<id>/`; an `<id>` that names no article answers 404. A signed-in user sees the link `Neuer Artikel` (`New article`) to `/inventory/end-products/new-article/`, and in the details of an article: `Artikelnr. eintragen` (`Enter article number`) when it has none, `Neues Gebinde` (`New item`) to `/inventory/end-products/new/?article=<id>`, and `Bearbeiten` (`Edit`) to `/inventory/articles/<id>/edit/`, each opening its form in a dialog over the list (web-app "Form dialogs"). The list needs no sign-in.

#### Scenario: Articles and their dates
- **WHEN** the article `CH-0012` of `(E)-Cinnamic acid`, German name `(E)-Zimtsäure`, of the category `esters` labelled `Esters` and `Ester`, has an item A with the `stocked_on` 2021-01-10, delivered on a note of 2021-02-03, and an item B with the `stocked_on` 2026-11-04, delivered on a historical note of 2019-06-01; the article of `New compound 9`, German name `Neuverbindung 9`, has no number, no category, one item without `stocked_on` and no delivery; and a test client requests the article list on a German site, then with `q=esters`
- **THEN** it lists `CH-0012` first, with `(E)-Zimtsäure`, `Ester`, `01.06.2019` as introduced and `01.06.2019` as first delivery, and then `Neuverbindung 9` with an empty `Artikelnr.` and `–` for its category and both days, its name linking to `/inventory/articles/<id>/`, `<id>` its substance's ID; the second list holds `CH-0012` alone

#### Scenario: Deliveries that do not count
- **WHEN** an article's item has a historical note of 2026-01-05 that is reversed, a delivery on a note of 2026-02-01 that is reversed, a delivery for own use of 2026-03-01, an open delivery of 2026-04-02 later collected on a note of 2026-04-10, and the `stocked_on` 2026-05-01
- **THEN** the article list shows `02.04.2026` as its first delivery and as the day it was introduced

#### Scenario: Articles without a number
- **WHEN** the database holds the articles `CH-0012` of `(E)-Cinnamic acid`, German name `(E)-Zimtsäure`, and `Neuverbindung 9`, without a number, and a test client requests the article list with `unnumbered=1`, and with `q=zimt`
- **THEN** the first lists `Neuverbindung 9` alone and the second `CH-0012` alone

#### Scenario: Details of an article
- **WHEN** a signed-in user requests the article list with `selected=<id>`, `<id>` the ID of the substance of the article of `Neuverbindung 9`, that article having no number and one item of 10 mg
- **THEN** the details are headed `Neuverbindung 9`, link to `/inventory/articles/<id>/`, list the item of 10 mg under `Gebinde`, and offer `Artikelnr. eintragen`, `Neues Gebinde` (with `?article=<id>`), and `Bearbeiten` opening their forms in dialogs; a visitor's details offer none of those links

### Requirement: Article categories
The `inventory` package SHALL keep the article categories (`Artikelkategorien`, `Article categories`), a flat vocabulary whose terms follow the rules of a term of lab-registry "Vocabularies": an ID, `label` and `label_de`, shown as `label_de` on a German site when it has one, else `label`, each term with a change history. An article names at most one category; an article's change history shows a category by its shown label as the category now has it, and a category since deleted as `–`; a category that an article names cannot be deleted. The demo data set writes its categories as terms, each with an English and a German label.

#### Scenario: A category named by an article
- **WHEN** the article of `(E)-Cinnamic acid` names the category `esters`, labelled `Esters` and `Ester`, the article of `aspirin` names `acids`, and a staff user allowed to delete categories requests on a German page the item list and the article's page, then the item list with `?category=<esters>`, and then deletes `esters` in the admin, a term's name in angle brackets in a query, such as `<esters>`, standing for that term's ID
- **THEN** both pages show the category as `Ester`, the filtered list holds the items of `(E)-Cinnamic acid` and none of `aspirin`, and the admin refuses the deletion naming the article of `(E)-Cinnamic acid` as protecting it

#### Scenario: A category in the change history
- **WHEN** the article of `(E)-Cinnamic acid` changes from the category `esters` to `acids`, then `esters` is relabelled `Ester (alt)` in German, and the article's page is requested on a German site, then `esters` is deleted and the page requested again
- **THEN** the first page's history shows the change from `Ester (alt)` to `Säuren`, the second's from `–` to `Säuren`

#### Scenario: Categories offered on the new-article form
- **WHEN** the categories `esters` and `acids` exist and a signed-in user requests the new-article form
- **THEN** its category is a searchable choice offering both by their shown labels, with an empty option, and a post naming `no-such-category` shows an error at the category

#### Scenario: Category chosen and cleared on the article edit form
- **WHEN** the article of `(E)-Cinnamic acid` in `acids` has items of 50 µmol and 100 µmol, and a signed-in user requests the article's edit form, posts it with the category `<esters>`, a term's name in angle brackets in a post, such as `<esters>`, standing for that term's ID, and then posts it again with the category empty
- **THEN** the form offers the category as a searchable choice with `acids` chosen, after the first post both items show `Ester`, and after the second neither shows a category

### Requirement: Recipients and suppliers
The `inventory` package SHALL keep the recipients (`Empfänger`, `Recipients`) and the suppliers (`Lieferanten`, `Suppliers`), two flat vocabularies whose terms follow the rules of an article category's (Article categories): an ID, `label` and `label_de`, shown as `label_de` on a German site when it has one, else `label`, each term with a change history. A delivery note and a delivery name at most one recipient, and a batch at most one supplier; a recipient or supplier that a record names cannot be deleted. Wherever a page, list, form or figure shows a recipient or a supplier, it shows its shown label, and where it orders or ranks them by name, it orders by the shown label as web-app "Main lists" orders text. A change history shows a recipient or supplier by its shown label as the term now has it, and one since deleted as `–`.

#### Scenario: A recipient named by a note
- **WHEN** the recipient `weber` is labelled `Weber group` and `AK Weber`, a delivery note names it, and a staff user allowed to delete recipients requests the note's page on a German site and then deletes `weber` in the admin
- **THEN** the page shows the recipient as `AK Weber`, and the admin refuses the deletion naming the note as protecting it

#### Scenario: A supplier named by a batch
- **WHEN** the supplier `tci` is labelled `TCI` and `abcr` is labelled `abcr`, substances `a` and `b` without an article each have an open vessel of a bought batch, `a`'s from `tci` and `b`'s from `abcr`, and a test client requests the batch page of `a`'s batch and the commercial chemical list with `supplier=<tci>`, a term's name in angle brackets in a query, such as `<tci>`, standing for that term's ID
- **THEN** the page shows `TCI` as the supplier, and the list holds `a` and not `b`


### Requirement: Storage places
The `inventory` package SHALL keep the storage places (`Lagerorte`, `Storage places`), a vocabulary whose terms follow the rules of an article category's (Article categories), each term with a change history, and each filed under a parent of its own or none, at most three levels deep: a place without a parent is a storage location (`Lagerort`), such as a cupboard or a fridge; one under a storage location a compartment (`Fach`); and one under a compartment a box (`Box`). A place under a box is refused, and so is a parent that is the place itself or a place filed under it, or that would put a place filed under it below the third level. A place shows as its path: the shown labels of its storage location, its compartment and itself, from the top down, joined by ` › `. An item and a vessel each name at most one place, at any level; a place that an item or a vessel names, or that has a place under it, cannot be deleted. Wherever a page, list, form or history shows an item's place or a vessel's location, it shows the place's path, and a place since deleted as `–`, except the item list's table, which splits or collapses the top-level storage location as Item list states; where a list orders by it, it orders the shown text as web-app "Main lists" orders text. A filter by a place admits the records at that place itself and at every place under it; it names the place by its ID. At each level of the tree, sibling storage places are ordered naturally by their shown label as web-app "Main lists" orders text (digit runs by value, such as `Box 1`, `Box 2`, `Box 16`), then by ID. A list offers, in the order of the storage places' page and each as its path (except the item list's `Lagerort` and `Fach / Box` filters, which follow Item list), the places of the records it lists without that filter and every place above one, and the place in force even when no record names it any more; a value that names no place lists none and is offered as the value itself.

#### Scenario: A box in its compartment
- **WHEN** the storage location `cupboard-1` labelled `Schrank 1` holds the compartment `cupboard-1-2` labelled `Fach 2`, which holds the box `cupboard-1-2-7` labelled `Box 7`, an item is kept in the box and another in `cupboard-1`, and a test client requests the item list, then with `place=<cupboard-1-2>`, then with `place=<cupboard-1>`, a term's name in angle brackets in a query, such as `<cupboard-1-2>`, standing for that term's ID
- **THEN** the first item's row shows `Fach 2 › Box 7` with `title="Schrank 1 › Fach 2 › Box 7"` and its details show `Schrank 1 › Fach 2 › Box 7`, the second item's row shows `Schrank 1`, the second request lists the first item alone, and the third both

#### Scenario: No fourth level
- **WHEN** the places `a` › `b` › `c` and the storage location `d` exist, and a signed-in user posts a new storage place under the box `c`, and then the edit form of `a` with the parent `d`
- **THEN** each form shows an error at the parent, no place is created, and the path of `c` is still `a › b › c`

#### Scenario: A compartment and what is under it
- **WHEN** a substance has stored intermediate vessels of 1 g in the compartment `s-1` of the storage location `s`, of 2 g in the box `s-1-a` of `s-1`, and of 4 g in the compartment `s-2` of `s`, and a test client requests the intermediate list with `location=<s-1>`, a term's name in angle brackets in a query, such as `<s-1>`, standing for that term's ID
- **THEN** its row shows 3 g and its details list the first two vessels alone

#### Scenario: Natural order of storage places
- **WHEN** a compartment holds boxes `box-1` (`Box 1`), `box-16` (`Box 16`) and `box-2` (`Box 2`), each holding an item, and a test client requests the storage places page, the item list filter and a form's place choice
- **THEN** all three list `Box 1`, `Box 2`, `Box 16` in that order

### Requirement: Item movements
Every change of an item's quantity SHALL be a movement holding `kind`, `count`, `quantity_after`, `batch`, `date`, `booked_at`, `user`, `note`, and `delivery_note`, `recipient`, `own_use`, `vessel_movement` and `reverses` where they apply. `batch` is the batch whose share the movement changes, and none for the share of unknown batch (Stock by batch):

- `opening` (`Anfangsbestand`, `Opening count`): the first movement of every item, its `count` the quantity entered on creation, in the batch entered or of unknown batch;
- `delivery` (`Abgabe`, `Delivery`): `count` containers out of the share of its batch, more than zero and at most what that share holds after any assignment, booked either as an open delivery (Open deliveries), naming no delivery note until a note collects it and dated the day it was made, or as a delivery for own use (Open deliveries), `own_use` on, naming no delivery note, ever, and dated the day it was made. A delivery's recipient is its delivery note's when it names one, `Eigener Bedarf` (`Own use`) for a delivery for own use, and otherwise the `recipient` chosen when it was booked (Recipients and suppliers);
- `assignment` (`Zuordnung`, `Assignment`): `count` containers of unknown batch, more than zero, given the batch the movement names. It is booked before the delivery it serves, with an open delivery or a delivery for own use, naming no delivery note, ever, and dated as that delivery. It leaves the quantity unchanged;
- `filling` (`Abfüllung`, `Filling`): `count` containers in, more than zero, taken from a vessel (Filling from bulk) into the share of the vessel's batch, `vessel_movement` the vessel's filling;
- `correction` (`Korrektur`, `Correction`): `count` the containers counted in the share the movement names, at least zero; the quantity changes by the difference, and a note is required;
- `reversal` (`Storno`, `Reversal`): undoes one delivery or filling, named by `reverses`, adding a delivery's count back to its batch's share or taking a filling's back from its batch's share, and returning a filling's amount to its vessel with a vessel reversal; a movement is reversed at most once, a reversal of a filling is refused when its batch's share holds fewer containers than it took in, and a note is required.

`date` is the day the movement took place, today by default and never after today; `booked_at` is the time it was booked. The quantity and the shares a movement changes are changed by atomic conditional updates in the transaction that stores the movement. Two bookings prepared from the same stock can therefore never take more than a share holds. `quantity_after` is the quantity after those updates. A refused movement changes nothing. Movements are never edited or deleted, in the views or the admin, except that a delivery note collecting an open delivery sets that delivery's `delivery_note`, once (Open deliveries), and that deleting an item in the admin deletes its opening movement with it.

#### Scenario: Delivery
- **WHEN** user `KL` books an open delivery to `Produktion` of 2 containers of the batch `KL0412` of an item holding 5 of that batch, and a note `LS-2026-117` then collects it
- **THEN** the item has 3, and its newest movement is a delivery of 2 with `quantity_after` 3, by `KL`, naming `KL0412` and that note

#### Scenario: Concurrent deliveries
- **WHEN** two deliveries of 4 of one batch are validated against an item holding 5 of that batch and none of unknown batch, and then stored one after the other
- **THEN** the first is stored, the second is refused, and the item has 1

#### Scenario: Correction needs a note
- **WHEN** a signed-in user posts a correction to 4 without a note
- **THEN** the form shows an error at the note and nothing changes

#### Scenario: Reversing a delivery
- **WHEN** a signed-in user reverses a delivery of 2 dated in the third quarter of 2026, with the note `falsch gebucht`
- **THEN** the item has 2 containers more, in the delivery's batch, the delivery no longer counts in that quarter's consumption, and a second reversal of it is refused

#### Scenario: A delivery takes its note's recipient
- **WHEN** an open delivery to the recipient `weber` is collected by a note, and a signed-in user then changes the note's recipient to `<weber-schulz>`, a term's name in angle brackets in a post, such as `<weber-schulz>`, standing for that term's ID
- **THEN** the delivery's recipient is `weber-schulz`

