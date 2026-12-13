## MODIFIED Requirements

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
- `/inventory/batches/new/`: a new batch (the goods receipt, titled `Wareneingang` / `Goods receipt`, when the form's address, not its input, names `source=bought` and no `step`; else `Neue Charge` / `New batch`) with its substance by ID (restricted to substances with an article when `?scope=bulk` is given), beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/registry/substances/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a stage); its source, `hergestellt` when none is chosen, offered as a choice between `hergestellt` and `gekauft` on `Neue Charge` and not offered on `Wareneingang`, whose batch is bought whatever the input names; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a stage names one (task-tracker "Order page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's ID, or none, beside an inline `Neuer Lieferant` (`New supplier`) sub-dialog link to `/registry/suppliers/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a stage), a value that names no supplier refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and, unless `?no_vessel=1` is given without a step, an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. On `Neue Charge`, the made-only fields (`number`, `journal_entry`) apply when the source is `hergestellt` and the bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) when it is `gekauft`; the fields of the other source are not shown, on the initial render and live when the source is switched, and are ignored when posted, as the new-vessel form ignores the fields of its other mode, so that no field of the other source carries an error; switching never unlocks a server-disabled step journal field. A step's batch form, whose source is fixed, offers no source choice and no bought-only field. `?substance=<id>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?stage=<id>` records a batch made by that stage: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the order's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose order is neither planned nor running, a number another made batch has regardless of case, an amount without its unit, and a journal entry whose code is no notebook's are refused. Saving in a dialog triggers `lab-saved` carrying `batch`, `key` (string batch ID), `label`, `substance`, and `substance_label`;
- `/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/inventory/vessels/new/`: a new stored vessel created in one of two modes, `mode` choosing between `Aus Gefäß / Kolben umfüllen` (`Transfer from vessel / flask`, value `transfer`) and `Neuer Bestand zu bestehender Charge` (`New stock for existing batch`, value `opening`). `?scope=bulk` restricts candidate source vessels and batches to substances with an article; `?mode=transfer` or `?mode=opening` sets the initial mode, otherwise `transfer` is the default when at least one candidate open source vessel exists in scope and `opening` otherwise; `Abbrechen` defaults to `/inventory/end-products/bulk/` for `scope=bulk` and `/inventory/vessels/` otherwise, and `?next=<path>`, when naming a local path on the same host, sets both `Abbrechen` and the page-save redirect (which otherwise goes to the new vessel's page). Mode-specific fields are hidden (and disabled in the browser) when the other mode is active, and inactive-mode inputs are ignored on POST: in `transfer` mode, `source` (searchable choice of open vessels in scope, each showing its substance's name and vessel label and carrying its unit for display beside `amount`), `amount` (shown beside the selected source vessel's unit), `location` (optional storage place), `date` (today by default, not in future), and `note` book a mass-conserving transfer into a new stored vessel (`bookings.transfer`, refusing a depleted source at `source`); in `opening` mode, `batch` (searchable choice of batches in scope, each showing its batch and substance name, beside an inline `Neue Charge` / `New batch` sub-dialog link to `/inventory/batches/new/?no_vessel=1&next=<form_url>`, plus `scope=bulk` when in bulk scope, omitted in `#lab-subdialog`), `amount`, `unit`, `location` (optional storage place), and `note` open a new stored vessel (`bookings.open_vessel`). Saving in a dialog triggers `lab-saved` with `select` naming the new vessel (`kind: "vessel"`, `value: <id>`), which selects the new vessel on the vessel and bulk lists whenever the active filters admit it;
- `/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of an order that is planned or running, chosen among those orders' steps or given as `?stage=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/inventory/vessels/<id>/correct/`;
- `/inventory/vessels/<id>/dispose/`, `Entsorgen` (`Dispose`), for an open flask of an order that is not closed: the amount, in the flask's unit and starting with its whole amount exactly as it holds it, the date and a required note; an amount above the flask's is refused, and a vessel that is not a flask or a flask whose order is closed answers the form with an error and books nothing.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and an order's steps, the delivery note forms on the delivery list, its details, the delivery note's page, the open-delivery list (Open deliveries) and the maintenance page (web-app "Maintenance page"), the open-delivery form on the item list, its details, the item page and the open-delivery list, the new-article and article-edit forms on the article list, its details and the article page, and the new-item form on the item list, article details and article page.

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
- **WHEN** on 2026-11-04 a signed-in user requests `/inventory/batches/new/?stage=<id>` for the last step of a running order of `(E)-Cinnamic acid`, a step that names the journal entry `AE-1/9`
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
- **WHEN** a signed-in user posts `/inventory/batches/new/` with the source `gekauft`, no substance, and then again with the source `hergestellt` and a substance, and a stage's batch form is requested with `?stage=<id>&source=bought`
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

### Requirement: Inventory in the admin
The admin SHALL list articles, items, batches, vessels, delivery notes and the movements for staff, with search by article number and by the substance's names, and the change history of each record. It shows movements, delivery notes' dates, kinds and lines, an item's shares (Stock by batch), and the fixed fields read-only, an article's number among them once it has one; an article number entered there is given as the article number form gives it, only while the article has none. It deletes no movement or delivery note, deletes an article only while it has no items, deletes an item or vessel only while its one movement is the opening and, for an item, no delivery note has a line of it, and deletes a batch only while no vessel, share, delivery line or movement names it and no stage made it.

#### Scenario: Deleting a booked item
- **WHEN** a staff user deletes an item that has a delivery
- **THEN** the admin refuses and the item remains

#### Scenario: Article number in the admin
- **WHEN** a staff user opens the change page of an article without a number and of the article `CH-0012`
- **THEN** the first offers the article number as an input and the second shows it read-only

#### Scenario: A stale change page keeps the number
- **WHEN** a staff user loads the admin's change page of an article without a number, a signed-in user then gives it `CH-0021` in its article number form, and the staff user saves the change page with the article number left empty and a new category
- **THEN** the article keeps `CH-0021` and has the new category

### Requirement: Batches
The `inventory` package SHALL keep batches (`Chargen`), each a quantity of one substance with one origin, with a change history:

- `substance`, a substance of the registry;
- `source` (`Herkunft`, `Source`), `made` (`hergestellt`, `made`) or `bought` (`gekauft`, `bought`);
- for a made batch: `number` (`Charge`, `Batch`), required, at most 30 characters, unique among made batches regardless of case and of their substance; `journal_entry` (`Laborjournal`, `Lab notebook`), the journal entry it is written down in (lab-journal "Notebooks and entries"), or none; `stage`, the stage that made it, or none: a step whose entry has the batch's substance among its products, or, for a step without an entry, whose order makes the batch's substance; and `yield` (`Ausbeute`, `Yield`), an amount above zero in one of the units `mg`, `g`, `umol` and `mmol`, or none;
- for a bought batch: `supplier` (`Lieferant`, `Supplier`), one of the suppliers (Recipients and suppliers), and `supplier_article_number` (`Artikelnr. des Lieferanten`, `Supplier's article no.`) and `supplier_batch` (`Charge des Lieferanten`, `Supplier's batch`), at most 50 characters each, each optional; a bought batch has no number, journal entry, step or yield;
- `date` (`Datum`, `Date`), the day it was made or received, or none, never after today;
- `note`.

The substance, source and `stage` are fixed once the batch exists. A batch may be of any substance, intermediates and commercial chemicals among them, and one substance may have made and bought batches side by side; a journal entry may be named by no batch, one or several. A batch shows as its number, a bought batch as its supplier's batch number, and either, when it has none, as `#<id>`. A batch is recorded from a stage only while the step's order is planned or running, and then names the step's journal entry when the step names one. Its yield shows in its unit to three decimal places, rounded half up. A batch that has vessels, or that a stage made, cannot be deleted, except by `demo_data --replace` (lab-demo "Demo data command").

#### Scenario: Made and bought batches
- **WHEN** a signed-in user records a batch of `(E)-Cinnamic acid` made in the lab with the number `KL0412FA`, and another bought from the supplier `sigma` with the supplier's article number `C80857` and the supplier's batch `MKCK1234`
- **THEN** both batches exist with their sources, the first showing as `KL0412FA` and the second as `MKCK1234` with its supplier and article number

#### Scenario: Numbers unique regardless of case
- **WHEN** a made batch `KL0412FA` of `(E)-Cinnamic acid` exists and a signed-in user records a made batch of `Acetophenone` with the number `kl0412fa`
- **THEN** the form shows an error at the number and no batch is created

#### Scenario: Fractions of one entry
- **WHEN** the first step of a running order following `SEQ-0002` names the journal entry `CE-3/2`, and a signed-in user records from that step two batches of `4-Acetylbiphenyl`, `CE3002FA` and `CE3002FB`, and then one of `(E)-Cinnamic acid`
- **THEN** the first two exist, each made by that step and naming `CE-3/2`, and the third is refused with an error at the substance

#### Scenario: Not from an ended order
- **WHEN** a signed-in user posts the new-batch form for a step of an ended order
- **THEN** the form shows an error and no batch is created

### Requirement: Vessels
The `inventory` package SHALL keep vessels (`Gefäße`), each a weighed amount of one batch in one place, with a change history: `batch`; `unit`, one of `mg`, `g`, `umol` and `mmol`, in which the vessel is entered and shown; `amount`, at least zero, kept in the vessel's base unit, `mg` for `mg` and `g` and `µmol` for `µmol` and `mmol`, with six decimal places; `flask` (`Kolben`, `Flask`), whether it is its batch's reaction flask; `location` (`Ort`, `Location`), one of the storage places (Storage places), or none; `opened_on` (`Angebrochen am`, `Opened on`), for a vessel of a bought batch, the day it was first opened, or none while it is sealed (`versiegelt`, `sealed`), never after today, and none for a vessel of a made batch; and `note`. The batch, unit and `flask` are fixed once the vessel exists. A vessel's substance is its batch's, and a vessel belongs to every item of its substance's article, when the substance has one. Its amount shows in its unit to three decimal places, rounded half up. A vessel at zero is used up, and one above zero is open. A vessel of a bought batch opens sealed, unless a transfer makes it: a vessel a transfer makes is opened on the transfer's date. The first filling, withdrawal or transfer out of a sealed vessel sets its `opened_on` to that movement's date in the transaction that books it; a correction, and the reversal of the movement, leave it as it is. A vessel shows as its batch followed by `#<id>`.

A flask is made only by recording a batch from a stage with its yield and without a location (Inventory forms), and a batch has at most one; every other vessel is stored. A vessel's kind (`Art`, `Kind`) follows its substance and batch alone, whether it is a flask or stored: `Endprodukt` (`End product`) when its substance has an article, else `Zwischenprodukt` (`Intermediate`) when its batch is made and `Handelschemikalie` (`Commercial chemical`) when it is bought. Whether a vessel is a flask (`Kolben`, `Flask`) is a separate container attribute.

Its amount changes only by its movements, each holding `kind`, `amount`, `amount_after`, `date`, `booked_at`, `user`, `note`, and `stage`, `transfer` and `reverses` where they apply, by one atomic conditional update in the transaction that stores the movement, as for items:

- `opening` (`Anfangsmenge`, `Opening amount`), the amount the vessel opens with: its batch's yield, or an amount entered;
- `filling` (`Abfüllung`, `Filling`), the amount taken into an item's containers, more than zero and at most the vessel's amount;
- `withdrawal` (`Entnahme`, `Withdrawal`), the amount taken into a stage, named by `stage`, more than zero and at most the vessel's amount;
- `transfer_out` (`Umfüllung (Abgang)`, `Transfer out`) and `transfer_in` (`Umfüllung (Zugang)`, `Transfer in`), an amount passed from one vessel to another of the same batch, more than zero and at most the source's amount, booked together, the `transfer_in` naming the `transfer_out` as `transfer`; the target is a stored vessel, or a new stored vessel in the source's unit, whose first movement the `transfer_in` is; the `transfer_out` holds the amount in the source's base unit and the `transfer_in` that amount converted into the target's, rounded half up to six places, a transfer whose converted amount rounds to zero being refused whole, units converting as for a filling (Filling from bulk), and a transfer between a mass and an amount of substance is refused when the substance has no molar mass;
- `correction` (`Korrektur`, `Correction`), the amount weighed, with a required note;
- `remainder` (`Restausbuchung`, `Remainder written off`), a flask's whole amount when it is a small rest, booked when the order of its batch's step ends (task-tracker "Order record");
- `disposal` (`Entsorgt`, `Disposed`), an amount taken from a flask and thrown away, more than zero and at most the flask's amount, with a required note giving the reason, booked by hand on the flask of an order that is not closed, or for its whole amount when its order is marked failed or cancelled with a confirmation (task-tracker "Order record");
- `reversal` (`Storno`, `Reversal`), the amount a reversed filling or withdrawal returns, the withdrawal named by `reverses`, each withdrawal reversed at most once.

A flask whose order is ended, failed or cancelled stays at zero: a correction or disposal of it, and the reversal of a filling or withdrawal from it, are refused. A disposal is not reversed. Recording a batch from a step and every booking on a flask check the order's state in the transaction that books, so that one prepared while the order was open and stored after it closed is refused and changes nothing; on PostgreSQL this holds for bookings and closures that overlap. Vessel movements are never edited or deleted, except that deleting a vessel in the admin deletes its opening movement with it, and `demo_data --replace` deletes every vessel with its movements.

#### Scenario: Yield into the flask
- **WHEN** a signed-in user records from the last step of a running order of `(E)-Cinnamic acid` a batch `KL0412` with the amount `2` g and no location
- **THEN** the batch's yield is `2` g, and its one vessel is a flask holding `2` g whose only movement is the opening

#### Scenario: Yield stored at once
- **WHEN** a signed-in user records the same batch with the location `fridge-2`, labelled `Kühlschrank 2`
- **THEN** its one vessel is stored in `Kühlschrank 2`, of the kind `Endprodukt`, holding `2` g, and the batch has no flask

#### Scenario: Transfer into a new vessel
- **WHEN** the flask of `KL0412` holds `2` g and a signed-in user transfers `1,5` g from it into a new vessel in `Kühlschrank 2`
- **THEN** the flask holds `0,5` g and the new vessel `1,5` g, whose only movement is a `transfer_in` naming the flask's `transfer_out`

#### Scenario: Transfer across units
- **WHEN** a batch of `(E)-Cinnamic acid`, whose molar mass is 148.16, has a flask in `mg` holding `1000` mg and a stored vessel in `µmol` holding `100` µmol, and a signed-in user transfers `148,16`, in the flask's unit, from the flask into that vessel
- **THEN** the flask holds `851,84` mg and the vessel `1100` µmol

#### Scenario: Transfer without a molar mass
- **WHEN** a batch of a substance without a molar mass has a flask in `mg` and a stored vessel in `µmol`, and a signed-in user posts a transfer from the flask into that vessel
- **THEN** the form shows an error at the target and neither vessel changes

#### Scenario: A closed order's flask stays empty
- **WHEN** 5 containers of an item were filled from the flask of a batch whose order has since ended, and a signed-in user reverses that filling, and then corrects the flask to `1` g with a note
- **THEN** both are refused with an error, the item keeps its containers and the flask holds nothing

#### Scenario: Correction of a vessel
- **WHEN** a signed-in user corrects a vessel of `50` mg to `47,5` mg with the note `nachgewogen`
- **THEN** the vessel holds `47,5` mg and its newest movement is that correction

#### Scenario: Withdrawal and its reversal
- **WHEN** a signed-in user withdraws `500` mg of a vessel holding `2` g into a step of a running order, and then reverses the withdrawal
- **THEN** the vessel holds `1,5` g after the withdrawal and `2` g after the reversal, the withdrawal names the step, the reversal names the withdrawal, and reversing it again is refused

#### Scenario: Kinds of vessels
- **WHEN** the database holds the flask of a made batch of `(E)-Cinnamic acid`, a stored vessel of the same batch, the flask and a stored vessel of a made batch of `Acetophenone`, which has no article, and one of a bought batch of `Acetophenone`
- **THEN** their kinds are `Endprodukt`, `Endprodukt`, `Zwischenprodukt`, `Zwischenprodukt` and `Handelschemikalie`, with `flask` true on the two flasks alone

#### Scenario: A bought bottle is opened by its first withdrawal
- **WHEN** a signed-in user records a batch of `Acetophenone` bought from `Sigma` with `100` g in `Chemikalienschrank 1`, then on 2026-11-20 withdraws `5` g of its vessel into a step of a running order, and on 2026-11-22 another `5` g
- **THEN** the vessel was sealed after the receipt and has the `opened_on` 2026-11-20 after both withdrawals

#### Scenario: A made vessel is never sealed
- **WHEN** a signed-in user posts the edit form of a stored vessel of a made batch with the `opened_on` 2026-11-20
- **THEN** the vessel keeps no `opened_on`

#### Scenario: Disposing of part of a flask
- **WHEN** the flask of a running order's batch holds `2` g and a signed-in user disposes of `0,5` g with the note `zersetzt`, then `2` g, then `1` g without a note
- **THEN** the flask holds `1,5` g, its newest movement is a `disposal` of `0,5` g with the note `zersetzt`, and the second and third are refused with an error

### Requirement: Batch list
`/inventory/batches/` SHALL list the batches, of every substance, with the columns `Charge`, `Name`, `Artikelnr.`, `Herkunft`, `Laborjournal`, `Datum`, `Ausbeute` and `Bestand` (`Batch`, `Name`, `Article no.`, `Source`, `Lab notebook`, `Date`, `Yield`, `Stock`): the batch as it shows, linking to its page; its substance's name, linking to the substance's page; the article number of the substance's article, empty when there is none; the source, `hergestellt` followed for a batch made by a step by its order's number linking to the order's page, or `gekauft` followed by the supplier when there is one; the journal entry, linking to its notebook's page; the date; the yield; and the amount in its open vessels by unit, `–` when it has none. The batches are ordered by date, newest first and batches without one last, then newest first. The GET parameter `q` lists the batches in whose number, supplier's batch number or supplier's label or German label, or in whose substance's name or German name, the text is found regardless of case; the form keeps its value. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/`, which opens the form with the selected batch's substance filled in (web-app "Choices set by the opener").

#### Scenario: Batches of either source
- **WHEN** the database holds a made batch `KL0412` of `(E)-Cinnamic acid` dated 2026-10-30, made by a step of order `P-007` and naming the journal entry `AE-1/9`, with an open vessel of `2` g, and a batch of `Acetophenone` bought from `Sigma` dated 2026-11-02 without vessels, and a test client requests the batch list
- **THEN** it lists the bought batch first, with an empty article number, `gekauft · Sigma` and `–`, and then `KL0412` with `CH-0012`, `hergestellt · P-007` linking to the order's page, `AE-1/9` linking to `/journal/AE-1/` and `2 g`

#### Scenario: Searching batches
- **WHEN** the same database is listed with `q=kl04` and with `q=sigma`
- **THEN** the first lists `KL0412` alone and the second the bought batch alone

### Requirement: Batch page
`/inventory/batches/<id>/` SHALL show the batch as heading; its substance, linking to its page, and the article number of the substance's article when there is one; its source; for a made batch, its journal entry linking to its notebook's page, the step that made it as its order's number and `Stufe <n>` (`Stage <n>`) linking to the order's page, and its yield; for a bought batch, its supplier, the supplier's article number and the supplier's batch; its date and note; each field `–` when it has no value; its vessels, the open ones first, then by id, each as `#<id>` linking to its page, with its kind (marked `Kolben` for a flask, sorted by kind), location, amount and, at zero, the mark `aufgebraucht` (`used up`); the fillings from its vessels, newest first, each with its date, the item filled linking to its page, the count and the vessel, and the mark `storniert` (`reversed`) on a reversed one; the items holding containers of it, each linking to its page, with their count; the delivery lines naming it, current and historical, newest first, each with its date, the delivery note linking to its page, the recipient, the item and the count, the mark `nachgetragen` (`entered later`) on a line of a historical note, the mark `storniert` on a line of a current note whose deliveries are all reversed and on a line of a reversed historical note, and `teilweise storniert` (`partly reversed`) on a line of a current note with some of its deliveries reversed; and its change history. A signed-in user sees the links `Bearbeiten` (`Edit`) and `Neues Gefäß` (`New vessel`). An unknown id answers 404.

#### Scenario: Where a batch went
- **WHEN** 5 containers of an item of `CH-0012` were filled from the flask of `KL0412`, its rest was transferred into a new vessel, a note `LS-2026-117` delivered 2 of those containers, a historical note has a line of `KL0412`, and a test client requests the batch's page
- **THEN** it lists the stored vessel and then the flask, marked `aufgebraucht`; the filling of 5 linking to the item's page; the item with 3; and the line of 2 of `LS-2026-117`, linking to its page; a line of `KL0412` on a historical note shows `nachgetragen`

#### Scenario: A line partly reversed on the batch page
- **WHEN** a note collected open deliveries of 2 and 1 containers of the batch `KL0412` of one item, the delivery of 1 is reversed, and a test client requests the batch's page
- **THEN** the line of 3 shows `teilweise storniert` and not `storniert`

### Requirement: Vessel list
`/inventory/vessels/` SHALL list the open vessels, of every substance, with the columns `Gefäß`, `Name`, `Art`, `Charge`, `Herkunft`, `Menge`, `Ort` and `Datum` (`Vessel`, `Name`, `Kind`, `Batch`, `Source`, `Amount`, `Location`, `Date`): `#<id>`, linking to the vessel's page; its substance's name, linking to the substance's page; its kind; its batch, linking to the batch's page; for a made batch the number of the order that made it, linking to the order's page, and for a bought one its supplier, empty when the batch names neither; its amount; its location; and its batch's date. The vessels are ordered by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id. `empty=1` adds the used-up vessels. `kind=<kind>`, one of `end-product`, `intermediate` and `commercial`, lists the vessels of that kind (including flasks of that kind); another value lists every kind. `flask=1` lists the flasks alone and combines with `kind` and `empty=1`. The page offers each kind and `Nur Kolben` (`Flasks only`) and shows those in force; a flask carries a `Kolben` (`Flask`) mark beside its kind. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/inventory/vessels/new/`.

#### Scenario: Used-up vessels
- **WHEN** the database holds an open vessel and a used-up vessel, and a test client requests the vessel list with and without `empty=1`
- **THEN** it lists both with it and only the open vessel without

#### Scenario: Vessels by kind
- **WHEN** the database holds an open flask and an open stored vessel of `(E)-Cinnamic acid`, an open flask and an open stored vessel of a made batch of `Acetophenone` (which has no article), a used-up flask of `Acetophenone`, and an open vessel of a batch of `Acetophenone` bought from `Sigma`, and a test client requests the vessel list, then `kind=end-product`, then `flask=1`, then `kind=end-product&flask=1`, then `flask=1&empty=1`, and then `kind=commercial`
- **THEN** the unfiltered list shows the five open vessels with kinds `Endprodukt` (the flask marked `Kolben`), `Zwischenprodukt` (the flask marked `Kolben`) and `Handelschemikalie` (source `Sigma`); `kind=end-product` lists both vessels of `(E)-Cinnamic acid`; `flask=1` lists the two open flasks; `kind=end-product&flask=1` lists the flask of `(E)-Cinnamic acid` alone; `flask=1&empty=1` adds the used-up flask; and `kind=commercial` lists the bought vessel alone

### Requirement: Vessel page
`/inventory/vessels/<id>/` SHALL show the vessel as heading; its batch, linking to its page; its substance, linking to its page, and the article number of the substance's article when there is one; its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location and note, for a vessel of a bought batch `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`), and the mark `aufgebraucht` (`used up`) at zero; its movements in booking order, newest first, with date, booking time, kind, amount, amount after, the user's initials, note and, for a filling, the item filled, for a withdrawal, the order and step it went into, linking to the order, for a transfer, the other vessel, linking to its page, and for a reversal the movement it reverses; and its change history. A signed-in user sees the links `Korrigieren` (`Correct`), `Bearbeiten` (`Edit`) and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and on an open flask of an order that is not closed also `Entsorgen` (`Dispose`), and beside each withdrawal not yet reversed a button `Stornieren` (`Reverse`). An unknown id answers 404.

#### Scenario: Vessel page after a filling
- **WHEN** a test client requests the page of a vessel from which 5 containers of an item were filled
- **THEN** its newest movement is that filling, linking to the item

#### Scenario: Entsorgen on a flask
- **WHEN** a signed-in user requests the page of an open flask of a running order, of an open stored vessel, of a used-up flask of a running order, and of the flask of an ended order
- **THEN** only the first offers `Entsorgen`, linking to `/inventory/vessels/<id>/dispose/` and opening in a dialog

#### Scenario: Vessel page after a transfer
- **WHEN** a test client requests the page of a flask from which an amount was transferred into a new vessel
- **THEN** its newest movement is the `transfer_out`, linking to the new vessel's page

### Requirement: Bulk list
`/inventory/end-products/bulk/` SHALL list the open vessels of every substance that has an article, flasks and vessels of bought batches among them, with the columns `Artikel`, `Gefäß`, `Charge`, `Herkunft`, `Menge`, `Ort`, `Datum` and `Reicht für` (`Article`, `Vessel`, `Batch`, `Source`, `Amount`, `Location`, `Date`, `Fills`): the article number, `ohne Nr.` (`no number`) for an article without one, and the substance's name, linking to the article's page (Article page); `#<id>`, linking to the vessel's page; the batch, linking to its page; the batch's source as the batch list shows it; the amount; the location, or `Kolben` (`Flask`) for a flask; the batch's date; and, for each item of the article, by size, the number of its containers the vessel would fill as Filling from bulk counts it, shown as `<number> × <size>` and joined by `oder` (`or`), or `Molmasse fehlt` (`Molar mass missing`) for an item the vessel does not convert into. For a signed-in user each such alternative links to that item's filling form with the vessel chosen. The vessels are ordered by article number, articles without one last and by name regardless of case, then by their batch's date, oldest first and vessels without one last, then by id.

GET parameters select the vessels listed and keep their values: `q` those in whose article number, or in whose substance's name or German name, or batch number or supplier's batch, the text is found regardless of case; `location` those at the storage place with that ID or a place under it; `source`, `made` or `bought`, those of batches of that source; and `flask=1` the flasks alone. The page offers the places as Storage places states. The list shows its vessels in the views `Tabelle` and `Details`, remembered in the cookie `bulk-list-view`, with one vessel selected by `selected=<id>`, as the item list does with its items. The details view shows, with the table, the selected vessel: its batch, source, amount, location, the containers it would fill, and its five newest movements as the vessel page shows them, with a link to the vessel's page. A signed-in user sees a primary link `Neues Gefäß` (`New vessel`) to `/inventory/vessels/new/?scope=bulk`.

#### Scenario: Vessels of end products
- **WHEN** the database holds an item `CH-0012` of 100 mg and one of 1 g of `(E)-Cinnamic acid`, whose substance has the molar mass 148.16, a stored vessel of a made batch of it holding `2,5` g, its order's flask holding `4` g, a vessel of a bought batch of it holding `50` g, and a vessel of a made batch of `Acetophenone`, which has no article, and a test client requests the bulk list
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
`/inventory/intermediates/` and `/inventory/chemicals/` SHALL list the substances that have an open vessel of the category `Zwischenprodukte` and of `Handelschemikalien` respectively (Stock categories), one row per substance, under the headings `Zwischenprodukte` (`Intermediates`) and `Handelschemikalien` (`Commercial chemicals`), and ordered by the substance's name regardless of case. A signed-in user sees a link `Neue Charge` (`New batch`) to `/inventory/batches/new/` on the intermediate list and `Wareneingang` (`Goods receipt`) to `/inventory/batches/new/?source=bought` on the commercial chemical list, each opening the form with the selected substance filled in (web-app "Choices set by the opener").

A row's cells describe the substance's open vessels of the list's category that the filters admit, its vessels for short. Locations are ordered by their paths as web-app "Main lists" orders text; other texts regardless of case.

- `Substanz` (`Substance`): the substance's name, linking to its page, followed on the intermediate list by its chemical classes, by label, and on the commercial chemical list by its short name and CAS number where it has them; and the mark `+gekauft` (`+bought`) on the intermediate list, `+hergestellt` (`+made`) on the commercial chemical list, when the substance has an open vessel of the other of the two categories, whatever the filters;
- `Menge` (`Amount`): the amount in its vessels summed per unit, the units in the order `mg`, `g`, `µmol`, `mmol`;
- `Gefäße` (`Vessels`): their number, followed on the intermediate list by `<n> Kolben` (`<n> in flask`) when flasks are among them, and on the commercial chemical list by `(<n> versiegelt)` (`(<n> sealed)`) when sealed vessels are among them;
- `Ort` (`Location`): from the stored vessels, the location they all share, else the first followed by `+<n>`, the number of other locations, a stored vessel without a location counting as the location `nicht hinterlegt` (`not recorded`), placed last; then, on the intermediate list, `im Kolben` (`in flask`) when flasks are among them, alone when all are flasks; a flask's own location is not shown;
- on the intermediate list, `Herkunft` (`Source`): the numbers of the orders whose steps made the batches, linking to the orders' pages, in the order of the orders' numbers by value, at most two followed by `+<n>`, then `ohne Auftrag` (`no order`) when a batch was made by no step, alone when none was; and `Alter` (`Age`): the age of the newest and of the oldest batch date among its vessels, joined by ` – `, or one when the two read alike, `–` when no batch has a date, and marked as old, in a `span.age-old`, when the oldest age is a year or more;
- on the commercial chemical list, `Gruppe` (`Group`): the substance's inventory group; `Lieferanten` (`Suppliers`): the suppliers of the batches, `unbekannt` (`unknown`) for a batch without one, the first followed by `+<n>`, the number of the others; and `Angebrochen` (`Opened`): the earliest `opened_on` among its vessels, or `versiegelt` (`sealed`) when all are sealed.

An age runs from a batch's date to today in whole calendar months, a month being complete on the same day of the month, or on a shorter month's last day: `heute` (`today`) for today, `1 Tag` (`1 day`) and `<n> Tage` (`<n> days`) below one month, `<n> Mon.` (`<n> mo.`) below twelve months, and `<y> J` (`<y> y`) or `<y> J <m> Mon.` (`<y> y <m> mo.`) from twelve months.

GET parameters filter the list and keep their values; a filter on vessels admits vessels, and a row is listed while it has at least one vessel the filters admit:

- on both lists, `q`: vessels in whose substance's name, German name, short name or CAS number, or in whose batch's number, supplier's batch or supplier's label or German label, the text is found regardless of case, and on the intermediate list also in the number of the order that made the batch; and `location`: stored vessels at the storage place with that ID or a place under it, flasks never;
- on the intermediate list, `class`: substances filed under the chemical class with that ID or under a class filed below it, at any depth; `flask=1`: flasks; and `old=1`: vessels whose batch's age is a year or more;
- on the commercial chemical list, `group`: substances filed under the inventory group with that ID or under a group filed below it, at any depth; `supplier`: vessels of batches bought from the supplier with that ID; and `sealed=1`: sealed vessels.

A `class` or `group` value that names no term lists none. The page offers the places of the category's open stored vessels and those above them, as Storage places states, and each supplier of its bought batches by its shown label, and each term of the chemical classes or inventory groups in the order of the vocabulary's page; the value in force is offered even when no vessel has it any more. The list shows its substances in the views `Tabelle` and `Details`, remembered in the cookies `intermediate-list-view` and `chemical-list-view`, with one substance selected by `selected=<id>`, `<id>` its ID, as the item list does with its items.

The details view shows, with the table, the selected substance and its vessels, the same vessels its row describes: its name, linking to its page, and for a signed-in user `Neue Charge` to `/inventory/batches/new/?substance=<id>&fixed=1` on the intermediate list and `Wareneingang` to `/inventory/batches/new/?substance=<id>&source=bought&fixed=1` on the commercial chemical list, each fixing the substance (web-app "Choices set by the opener"); and its lot table, a table of its vessels, ordered by their batch's date, oldest first and vessels without one last, then by id, with the columns `Gefäß`, `Charge`, `Menge`, `Ort`, `Herkunft` and `Datum` (`Vessel`, `Batch`, `Amount`, `Location`, `Source`, `Date`), and on the commercial chemical list `Angebrochen am` (`Opened on`) after `Datum`: `#<id>`, linking to the vessel's page; the batch, linking to its page; the amount; the location, `nicht hinterlegt` without one, or `Kolben` (`Flask`) for a flask; for a made batch the order's number linking to its page and the step's label, or `ohne Auftrag` when no step made it, followed by the journal entry linking to its notebook's page where the batch names one, and for a bought batch the supplier and the supplier's article number; the batch's date; and the `opened_on` or `versiegelt`. Each row of the lot table carries `data-item` with the vessel's id, and the lot table sorts in the browser (web-app "Widgets").

One vessel of the lot table is selected, its lot: the one `lot=<id>` names among the vessels the table lists, else the first. Its row carries `aria-current="true"`, and a click without a modifier key in a row, not on its links, or the arrow keys up and down within the lot table, select another lot without changing the selected substance. With the lot table the details show the lot's details as the vessel list's details show a vessel (Vessel details): its note, its five newest movements and, for a signed-in user, `Entnahme` (`Withdraw`) on an open vessel, `Umfüllen` (`Transfer`), `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and `Entsorgen` (`Dispose`) on an open flask of an order that is not closed, which open the vessel's forms in a dialog over the page (web-app "Form dialogs"). The lot's details come from `/inventory/intermediates/<substance>/lots/<id>/` and `/inventory/chemicals/<substance>/lots/<id>/`, `<substance>` the substance's ID, which answer an htmx request with the lot's details alone and set `HX-Replace-Url` to the list's URL with the active filters, `selected` naming the substance and `lot` naming the vessel, vary on `HX-Request` and `HX-Current-URL`, and redirect any other request there; an ID or a value that names no open vessel of the substance in the list's category answers 404, and so does an id of a vessel the active filters, those of a same-host `HX-Current-URL`, else of the request's query, do not admit. The list's address names the resolved `lot` whenever a lot is selected, as it names the resolved `selected`. The substance's details endpoint answers the selection of a substance: it shows and names the first vessel of its lot table as the lot, whatever `lot` the request or `HX-Current-URL` carries, and names no lot when the filters admit none of its vessels.

The list selects only among the substances it lists, so after a save that leaves the selected substance no vessel the filters admit, the first substance listed is selected, and none when the list is empty. Details requested directly for a substance that has open vessels of the category, none of which the filters admit, show `Keine Gefäße` (`No vessels`) in place of the table.

#### Scenario: Intermediates by substance
- **WHEN** `Acetophenone`, which has no article, has a flask of a batch made by a step of order `P-021` holding `1` g, a stored vessel of the same batch holding `1,5` g in `Chemikalienschrank 3` and one of a batch made by a step of `P-008` holding `12` g there, and a bought vessel, and a test client requests the intermediate list
- **THEN** it shows one row of `Acetophenone` with `14,5 g`, `3` and `1 Kolben`, `Chemikalienschrank 3` and `im Kolben`, `P-008` and `P-021`, and the mark `+gekauft`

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
- **THEN** the lot table shows the three vessels of `Acetophenone`, the flask with `Kolben` and `P-021`; the first is the selected lot, whose details offer `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog; and the details link `Neue Charge` to `/inventory/batches/new/?substance=<id>&fixed=1`

#### Scenario: Booking in a dialog
- **WHEN** a signed-in user selects a vessel holding `12` g as the lot, opens its `Entnahme` and books `2` g into a step of a running order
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

### Requirement: Vessel details
The vessel list SHALL be a main list (web-app "Main lists") whose details of a vessel, `/inventory/vessels/<id>/detail/`, show:

- the vessel as heading, linking to its page;
- its batch, linking to its page;
- its substance, linking to its page, with the article number of the substance's article when there is one;
- its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location (`–` when none) and note;
- for a vessel of a bought batch, `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`);
- the mark `aufgebraucht` (`used up`) at zero;
- its five newest movements in booking order, newest first, with date, kind, amount and note, as the bulk list's details show them;
- a link `Gefäßseite öffnen` (`Open vessel page`) to the vessel's page.

For a signed-in user the details offer `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and on an open flask of an order that is not closed also `Entsorgen` (`Dispose`). They open the vessel's forms in a dialog over the page (web-app "Form dialogs"), as the intermediate list's details do.

#### Scenario: Details of a vessel
- **WHEN** a bought vessel of `Benzaldehyde` from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, had two withdrawals booked, and a signed-in user requests the vessel list with `selected` naming it
- **THEN** `#item-detail` is headed by the vessel linking to its page, shows `41 g`, `Kühlschrank 1` and `Angebrochen am 05.03.2026`, lists its opening and both withdrawals newest first, and offers `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog

#### Scenario: Entsorgen in the details
- **WHEN** a signed-in user requests the vessel list with `selected` naming an open flask of a running order, and then a stored vessel
- **THEN** the first's details offer `Entsorgen` opening in a dialog, and the second's do not

#### Scenario: A used-up vessel
- **WHEN** a signed-in user requests the vessel list with `empty=1` and `selected` naming a used-up vessel
- **THEN** its details carry `aufgebraucht` and offer `Korrigieren` and `Bearbeiten` but neither `Entnahme` nor `Umfüllen`

#### Scenario: The disposal form
- **WHEN** a signed-in user requests the disposal form of an open flask of a running order holding `2` g, of a stored vessel, and of the flask of an ended order
- **THEN** the first offers the amount `2` in `g`, the date and the note; posting it unchanged without a note shows an error at the note; the second and third answer with an error and book nothing

### Requirement: Article page
`/inventory/articles/<id>/`, `<id>` the ID of the article's substance, SHALL show an article and its sizes. Its heading is the article number and the article's name, the shown name of its substance, as `<number> · <name>`, or the name alone for an article without an article number. It shows the substance, linking to its page (lab-registry "Registry pages"), and the category, `–` when it has none, and its data in widgets (web-app "Widgets"), titled:

- `Gebinde` (`Containers`): every item of the article, those whose `status` is `active` first and then the others, each group in the order of containers (Items). Each row holds the item's container, linking to the item's page; its `status` when it is not `active`; its quantity with its level (Stock levels); its mean per year and its current year's consumption (Consumption), `–` for a mean there is not; and its runway on hand (production-planning "Runway"), or `–` for an item without demand. It reads `Keine` (`None`) for an article without items.
- `Prognose` (`Forecast`): the article's forecast, as `production-planning` states under Article forecast.
- `Bulk`: each open vessel of the article's substance, with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page; or `Keine` (`None`).
- `Aufträge` (`Orders`): the orders that match the article (production-planning "Matching orders and articles"), running ones first, then planned ones, each of these by number, then the others by end date, newest first, those without one last, then by number, each with its number linking to its page and its state, a planned or running one marked `verspätet` (`late`) when its slack is below zero; or `Keine` (`None`).
- `Änderungen` (`History`): the article's change history (web-app "Change history").

The page's back link (web-app "Back links") leads to the article list with the article selected (Article list). A signed-in user sees: for an article without an article number, the button `Artikelnr. eintragen` (`Enter article number`), opening the article number form in a dialog; `Neues Gebinde` (`New item`), opening `/inventory/end-products/new/?article=<id>&fixed=1` in a dialog with the article fixed (web-app "Choices set by the opener"); and `Bearbeiten` (`Edit`), opening `/inventory/articles/<id>/edit/` in a dialog (web-app "Form dialogs"). An `<id>` that names no substance, and the ID of a substance without an article, answer 404. The page needs no sign-in.

#### Scenario: Sizes of an article
- **WHEN** the article `CH-0012` `(E)-Zimtsäure` has items of 1 g with the `status` `discontinued`, of 500 mg and of 100 mg, and a test client requests its page
- **THEN** the page is headed `CH-0012 · (E)-Zimtsäure`, and its part `Gebinde` lists 100 mg, 500 mg and 1 g in this order, each linking to its item's page, the last with `auslaufend`

#### Scenario: An article without an article number
- **WHEN** the article of the substance `Neuverbindung 9` has no article number and one item of 10 mg, and a test client requests its page
- **THEN** the page is headed `Neuverbindung 9`, lists the item, and its part `Prognose` says `Kein Verbrauch, keine Prognose.`

#### Scenario: No article, no page
- **WHEN** a test client requests `/inventory/articles/0/` and the page of a substance that has no article
- **THEN** both answer 404

#### Scenario: Entering the article number
- **WHEN** the articles `CH-0029` and `CH-0030` exist and a signed-in user opens, from the page of an article without an article number, `Artikelnr. eintragen`, and posts the number suggested
- **THEN** the form suggests `CH-0031`, and after the post the article has `CH-0031` and its page shows it in the heading and no longer offers `Artikelnr. eintragen`

### Requirement: Article list
`/inventory/end-products/articles/` SHALL list every article, with the columns `Artikelnr.`, `Name`, `Kategorie`, `Eingeführt` and `Erste Lieferung` (`Article no.`, `Name`, `Category`, `Introduced`, `First delivery`): the article number, empty for an article without one; the article's name, linking to the article's page (Article page); its category, `–` when it has none; the day it was introduced, `–` when it has none; and the day of its first delivery, `–` when it has none. The first delivery is the earliest of the deliveries and lines of historical notes of its items that count as consumption (Consumption): a delivery that is neither reversed nor for own use, dated the day it was made whether a delivery note names it or not, or a line of a historical note that is not reversed, dated by its note. The day it was introduced is the earliest of the `stocked_on` of its items (Items) and its first delivery. Its default order is by `Artikelnr.` ascending: by article number, articles without one last, then by name regardless of case; every column sorts (web-app "Main lists").

GET parameters select the articles listed and keep their values: `q` those in whose article number, category's label or German label, or in whose substance's name or German name, the text is found regardless of case; `category` those of the article category with that ID, the page offering each category in use; and `unnumbered=1` (`Ohne Artikelnr.`, `Without article no.`) those without an article number. The list shows its articles in the views `Tabelle` and `Details`, remembered in the cookie `article-list-view`, with one article selected by `selected=<id>`, the ID of its substance. The details view shows, with the table, the selected article under its heading (Article page), with a link to the article's page and its parts `Artikeldaten` (`Article data`), `Gebinde`, `Prognose`, `Bulk` and `Aufträge` as the article's page shows them, its change history left to the page. Its details endpoint is `/inventory/end-products/articles/<id>/`; an `<id>` that names no article answers 404. A signed-in user sees the link `Neuer Artikel` (`New article`) to `/inventory/end-products/new-article/`, and in the details of an article: `Artikelnr. eintragen` (`Enter article number`) when it has none, `Neues Gebinde` (`New item`) to `/inventory/end-products/new/?article=<id>&fixed=1`, fixing the article (web-app "Choices set by the opener"), and `Bearbeiten` (`Edit`) to `/inventory/articles/<id>/edit/`, each opening its form in a dialog over the list (web-app "Form dialogs"). The list needs no sign-in.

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
- **THEN** the details are headed `Neuverbindung 9`, link to `/inventory/articles/<id>/`, list the item of 10 mg under `Gebinde`, and offer `Artikelnr. eintragen`, `Neues Gebinde` (with `?article=<id>&fixed=1`), and `Bearbeiten` opening their forms in dialogs; a visitor's details offer none of those links
