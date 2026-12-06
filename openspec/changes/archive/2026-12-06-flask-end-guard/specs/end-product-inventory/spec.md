## MODIFIED Requirements

### Requirement: Vessels
The `inventory` package SHALL keep vessels (`Gefäße`), each a weighed amount of one batch in one place, with a change history: `batch`; `unit`, one of `mg`, `g`, `umol` and `mmol`, in which the vessel is entered and shown; `amount`, at least zero, kept in the vessel's base unit, `mg` for `mg` and `g` and `µmol` for `µmol` and `mmol`, with six decimal places; `flask` (`Kolben`, `Flask`), whether it is its batch's reaction flask; `location` (`Ort`, `Location`), one of the storage places (Storage places), or none; `opened_on` (`Angebrochen am`, `Opened on`), for a vessel of a bought batch, the day it was first opened, or none while it is sealed (`versiegelt`, `sealed`), never after today, and none for a vessel of a made batch; and `note`. The batch, unit and `flask` are fixed once the vessel exists. A vessel's substance is its batch's, and a vessel belongs to every item of its substance's article, when the substance has one. Its amount shows in its unit to three decimal places, rounded half up. A vessel at zero is used up, and one above zero is open. A vessel of a bought batch opens sealed, unless a transfer makes it: a vessel a transfer makes is opened on the transfer's date. The first filling, withdrawal or transfer out of a sealed vessel sets its `opened_on` to that movement's date in the transaction that books it; a correction, and the reversal of the movement, leave it as it is. A vessel shows as its batch followed by `#<id>`.

A flask is made only by recording a batch from a task step with its yield and without a location (Inventory forms), and a batch has at most one; every other vessel is stored. A vessel's kind (`Art`, `Kind`) follows its substance and batch alone, whether it is a flask or stored: `Endprodukt` (`End product`) when its substance has an article, else `Zwischenprodukt` (`Intermediate`) when its batch is made and `Handelschemikalie` (`Commercial chemical`) when it is bought. Whether a vessel is a flask (`Kolben`, `Flask`) is a separate container attribute.

Its amount changes only by its movements, each holding `kind`, `amount`, `amount_after`, `date`, `booked_at`, `user`, `note`, and `task_step`, `transfer` and `reverses` where they apply, by one atomic conditional update in the transaction that stores the movement, as for items:

- `opening` (`Anfangsmenge`, `Opening amount`), the amount the vessel opens with: its batch's yield, or an amount entered;
- `filling` (`Abfüllung`, `Filling`), the amount taken into an item's containers, more than zero and at most the vessel's amount;
- `withdrawal` (`Entnahme`, `Withdrawal`), the amount taken into a task step, named by `task_step`, more than zero and at most the vessel's amount;
- `transfer_out` (`Umfüllung (Abgang)`, `Transfer out`) and `transfer_in` (`Umfüllung (Zugang)`, `Transfer in`), an amount passed from one vessel to another of the same batch, more than zero and at most the source's amount, booked together, the `transfer_in` naming the `transfer_out` as `transfer`; the target is a stored vessel, or a new stored vessel in the source's unit, whose first movement the `transfer_in` is; the `transfer_out` holds the amount in the source's base unit and the `transfer_in` that amount converted into the target's, rounded half up to six places, a transfer whose converted amount rounds to zero being refused whole, units converting as for a filling (Filling from bulk), and a transfer between a mass and an amount of substance is refused when the substance has no molar mass;
- `correction` (`Korrektur`, `Correction`), the amount weighed, with a required note;
- `remainder` (`Restausbuchung`, `Remainder written off`), a flask's whole amount when it is a small rest, booked when the task of its batch's step ends (task-tracker "Task record");
- `disposal` (`Entsorgt`, `Disposed`), an amount taken from a flask and thrown away, more than zero and at most the flask's amount, with a required note giving the reason, booked by hand on the flask of a task that is not closed, or for its whole amount when its task is marked failed or cancelled with a confirmation (task-tracker "Task record");
- `reversal` (`Storno`, `Reversal`), the amount a reversed filling or withdrawal returns, the withdrawal named by `reverses`, each withdrawal reversed at most once.

A flask whose task is ended, failed or cancelled stays at zero: a correction or disposal of it, and the reversal of a filling or withdrawal from it, are refused. A disposal is not reversed. Recording a batch from a step and every booking on a flask check the task's state in the transaction that books, so that one prepared while the task was open and stored after it closed is refused and changes nothing; on PostgreSQL this holds for bookings and closures that overlap. Vessel movements are never edited or deleted, except that deleting a vessel in the admin deletes its opening movement with it, and `demo_data --replace` deletes every vessel with its movements.

#### Scenario: Yield into the flask
- **WHEN** a signed-in user records from the last step of a running task of `cinnamic-acid` a batch `KL0412` with the amount `2` g and no location
- **THEN** the batch's yield is `2` g, and its one vessel is a flask holding `2` g whose only movement is the opening

#### Scenario: Yield stored at once
- **WHEN** a signed-in user records the same batch with the location `fridge-2`, labelled `Kühlschrank 2`
- **THEN** its one vessel is stored in `Kühlschrank 2`, of the kind `Endprodukt`, holding `2` g, and the batch has no flask

#### Scenario: Transfer into a new vessel
- **WHEN** the flask of `KL0412` holds `2` g and a signed-in user transfers `1,5` g from it into a new vessel in `Kühlschrank 2`
- **THEN** the flask holds `0,5` g and the new vessel `1,5` g, whose only movement is a `transfer_in` naming the flask's `transfer_out`

#### Scenario: Transfer across units
- **WHEN** a batch of `cinnamic-acid`, whose molar mass is 148.16, has a flask in `mg` holding `1000` mg and a stored vessel in `µmol` holding `100` µmol, and a signed-in user transfers `148,16`, in the flask's unit, from the flask into that vessel
- **THEN** the flask holds `851,84` mg and the vessel `1100` µmol

#### Scenario: Transfer without a molar mass
- **WHEN** a batch of a substance without a molar mass has a flask in `mg` and a stored vessel in `µmol`, and a signed-in user posts a transfer from the flask into that vessel
- **THEN** the form shows an error at the target and neither vessel changes

#### Scenario: A closed task's flask stays empty
- **WHEN** 5 containers of an item were filled from the flask of a batch whose task has since ended, and a signed-in user reverses that filling, and then corrects the flask to `1` g with a note
- **THEN** both are refused with an error, the item keeps its containers and the flask holds nothing

#### Scenario: Correction of a vessel
- **WHEN** a signed-in user corrects a vessel of `50` mg to `47,5` mg with the note `nachgewogen`
- **THEN** the vessel holds `47,5` mg and its newest movement is that correction

#### Scenario: Withdrawal and its reversal
- **WHEN** a signed-in user withdraws `500` mg of a vessel holding `2` g into a step of a running task, and then reverses the withdrawal
- **THEN** the vessel holds `1,5` g after the withdrawal and `2` g after the reversal, the withdrawal names the step, the reversal names the withdrawal, and reversing it again is refused

#### Scenario: Kinds of vessels
- **WHEN** the database holds the flask of a made batch of `cinnamic-acid`, a stored vessel of the same batch, the flask and a stored vessel of a made batch of `acetophenone`, which has no article, and one of a bought batch of `acetophenone`
- **THEN** their kinds are `Endprodukt`, `Endprodukt`, `Zwischenprodukt`, `Zwischenprodukt` and `Handelschemikalie`, with `flask` true on the two flasks alone

#### Scenario: A bought bottle is opened by its first withdrawal
- **WHEN** a signed-in user records a batch of `acetophenone` bought from `Sigma` with `100` g in `Chemikalienschrank 1`, then on 2026-11-20 withdraws `5` g of its vessel into a step of a running task, and on 2026-11-22 another `5` g
- **THEN** the vessel was sealed after the receipt and has the `opened_on` 2026-11-20 after both withdrawals

#### Scenario: A made vessel is never sealed
- **WHEN** a signed-in user posts the edit form of a stored vessel of a made batch with the `opened_on` 2026-11-20
- **THEN** the vessel keeps no `opened_on`

#### Scenario: Disposing of part of a flask
- **WHEN** the flask of a running task's batch holds `2` g and a signed-in user disposes of `0,5` g with the note `zersetzt`, then `2` g, then `1` g without a note
- **THEN** the flask holds `1,5` g, its newest movement is a `disposal` of `0,5` g with the note `zersetzt`, and the second and third are refused with an error

### Requirement: Inventory forms
For a signed-in user, the application SHALL offer:

- `/lab/inventory/end-products/new-article/`: a new article for a substance that does not yet have one, chosen among substances without an article (web-app "Searchable choices"), each offered as its shown name and key joined by ` · `, ordered by shown name regardless of case, posting the substance's key, beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/lab/registry/substances/new/?next=<form_url>` (omitted when the form itself is opened in `#lab-subdialog`); an optional `article_number` validated against `article_number_format` when given (blank normalized to none) and refused if another article has it; and an optional `category`, a choice among the article categories (web-app "Searchable choices"), or none. A substance that already has an article or does not exist is refused at the substance. `?next=<path>`, when naming a local path on the same host, sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored;
- `/lab/inventory/articles/<key>/edit/`, `<key>` the key of the article's substance: the article's `category`, a choice among the article categories (web-app "Searchable choices"), or none, starting with the article's and saved on the article for every size of it; a key that names no article answers 404;
- `/lab/inventory/end-products/new/`: a new item with its `article`, chosen among existing articles (web-app "Searchable choices"), ordered by article number (unnumbered last) then shown name regardless of case, each offered as its heading (`<article_number> · <shown_name>` or `<shown_name>`) and posting its substance's key, with `?article=<key>` pre-selecting that article when it exists and an inline `Neuer Artikel` (`New article`) sub-dialog link to `/lab/inventory/end-products/new-article/?next=<form_url>` (omitted when opened in `#lab-subdialog`); its `size` and `unit`; its opening count and the `batch` it is of, optional, chosen among the batches of every substance, grouped under their substance's name as on a delivery note's row, narrowed to the chosen article's substance by the page's script, none standing for unknown batch; the `stocked_on`, optional, left empty for the opening count to set; the `place`, a choice among the storage places (web-app "Searchable choices"), each offered as its path in the order of their page, posting the place's key, or none; and its `note`;
- `/lab/inventory/items/<id>/edit/`: the item's `status`, `stocked_on`, `place`, chosen as on the new-item form, and `note`;
- `/lab/inventory/articles/<key>/number/`, `<key>` the key of the article's substance: the article number of an article that has none, pre-filled with a read-only suggestion following the `article_number_format` application setting (default `CH-{n:04d}`, starting at `1` when no article number matches the format, such as `CH-0031` after `CH-0030` or `CH-0001` when none matches, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks the field for editing; after a validation error the field stays editable. An empty number, a number not matching `article_number_format` (exact prefix and suffix with one or more ASCII digits), and a number another article has are refused at the field, and for an article that has a number, or a key that names no article, the form answers 404;
- `/lab/inventory/deliveries/historical/`: a historical delivery note (`Historischer Lieferschein`, `Historical delivery note`), offered on the maintenance page (web-app "Maintenance page"), whose number is pre-filled with a read-only suggestion following the `delivery_note_number_format` application setting (default `LS-{n:03d}`, such as `LS-001` or `LS-015` after `LS-014`, or left empty and editable if the next number would exceed 30 characters) beside an `Ändern` (`Change`) button that unlocks it (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), with rows for lines (Delivery rows), each offering the items with an article number, each shown as its article number, container and name and, where it is set, its place, joined by ` · `, and the batches of the substances of the items it offers, grouped under their substance's name, each shown as the batch shows; a row with only some of item, batch and count is refused at the field missing, and rows left empty are ignored; its recipient, a choice among the recipients posting the recipient's key, or none, as on the note's edit form; `?item=<id>`, given once or several times, puts those items in rows of their own in the order given, up to 50 (Delivery rows), leaving out ids of items it does not offer and ids given twice;
- `/lab/inventory/deliveries/<id>/reverse/`: marking a historical note reversed, with its note;
- `/lab/inventory/items/<id>/fill/`: a filling, its vessel chosen among the open vessels of the item's substance, or given as `?vessel=<id>`, which chooses that vessel when the form offers it, each offered as the vessel, its kind, `Kolben` (`Flask`) when it is a flask, its location where it has one, and its amount, joined by ` · `; and `/lab/inventory/items/<id>/correct/`: a correction of one share, chosen among the batches of the item's substance, each with the item's containers of it, and `unbekannt` (`unknown`) with its containers of unknown batch, the default;
- `/lab/inventory/items/<id>/movements/<movement id>/reverse/`: the reversal of a delivery or filling, with its note;
- `/lab/inventory/items/<id>/consumption/`: the entered value of a year and quarter, replacing an earlier one of that quarter, or removing it when left empty; `?year=<year>&quarter=<quarter>`, naming a quarter that has begun, fixes the form to that quarter, which it names in place of the fields for the year and the quarter, and fills in its entered value, zero included, naming it as the value a save replaces, or leaves the count empty where the quarter has none; other values of the two parameters are ignored, and the form opens as without them; beside its fields the form shows the item's consumption as the item page does, its chart and its table of quarters with their links, a link choosing its quarter in the form;
- `/lab/inventory/deliveries/<id>/edit/`: a note's number (required, and refused at the field when empty or not matching `delivery_note_number_format` with exact prefix, suffix and one or more ASCII digits), recipient, a choice among the recipients (web-app "Searchable choices") posting the recipient's key, or none, starting with the note's, and note; an unknown key is refused at the recipient and saves nothing;
- `/lab/inventory/batches/new/`: a new batch (the goods receipt, titled `Wareneingang` / `Goods receipt`, when the form's address, not its input, names `source=bought` and no `step`; else `Neue Charge` / `New batch`) with its substance by key (restricted to substances with an article when `?scope=bulk` is given), beside an inline `Neue Substanz` (`New substance`) sub-dialog link to `/lab/registry/substances/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step); its source, `hergestellt` when none is chosen, offered as a choice between `hergestellt` and `gekauft` on `Neue Charge` and not offered on `Wareneingang`, whose batch is bought whatever the input names; for a made batch its number — pre-filled when the form opens for a made batch with a read-only suggestion following the `batch_number_format` application setting (default `{initials}{n:04d}`, using `casefold()` matching, such as `KL0001` or `KL0413` after `KL0412`; left empty and editable when the format uses `{initials}` and the user has none, or when the next number would exceed 30 characters) beside an `Ändern` (`Change`) button, cleared if the source switches to `gekauft` and restored on switching back to `hergestellt` while still locked; entering a non-empty number that does not match the user's `batch_number_format` (when the format can be resolved for the user) warns on the first save without saving and saves on a second confirmation save for the same number, while hard form or booking errors still take precedence over the warning — and its journal entry, given as `<code>/<number>` as a task step names one (task-tracker "Task page"); for a bought batch its supplier, a choice among the suppliers (web-app "Searchable choices") posting the supplier's key, or none, beside an inline `Neuer Lieferant` (`New supplier`) sub-dialog link to `/lab/registry/suppliers/new/?next=<form_url>` (omitted in `#lab-subdialog` and when recording a task step), an unknown key refused at the supplier, the supplier's article number and the supplier's batch; its date, today by default; its note; and, unless `?no_vessel=1` is given without a step, an amount, its unit and a location, a storage place chosen as on the new-item form, that open the batch's first vessel, a stored one, when the amount is given. On `Neue Charge`, made-only fields (`number`, `journal_entry`) are hidden when `source=bought` and bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) are hidden when `source=made`, both on initial render (except any field currently carrying a validation error, which remains visible so it can be corrected) and live when switching `source` (with hidden controls disabled in the browser so switching modes does not submit stale values, and never unlocking a server-disabled step journal field). `?substance=<key>` fills in the substance, and `?source=bought` chooses `gekauft`. `?next=<path>`, when naming a local path on the same host (starting with `/` and not `//`), sets the target of `Abbrechen` and of the redirect after a save as a page; any other value is ignored. `?step=<id>` records a batch made by that task step: the source is `hergestellt`, the substance is filled in with the first product of the step's entry, or the task's substance for a step without one, and a substance the step does not make is refused; the journal entry is the step's, shown and not editable, when the step names one; and the amount is required and is the batch's yield, opening a flask when no location is given and a stored vessel at the location given. A step whose task is neither planned nor running, a number another made batch has regardless of case, a number on a bought batch, an amount without its unit, and a journal entry whose code is no notebook's are refused. Saving in a dialog triggers `lab-saved` carrying `batch`, `key` (string batch ID), `label`, `substance`, and `substance_label`;
- `/lab/inventory/batches/<id>/edit/`: the number (warning on first save and saving on second confirmation when non-empty and not matching the user's `batch_number_format`), journal entry and yield of a made batch, the supplier, chosen as on the new-batch form and starting with the batch's, supplier's article number and supplier's batch of a bought one, and the date and note;
- `/lab/inventory/batches/<id>/vessels/new/`: a new stored vessel of the batch with its opening amount, its unit, its location, a storage place chosen as on the new-item form, and its note;
- `/lab/inventory/vessels/new/`: a new stored vessel created in one of two modes, `mode` choosing between `Aus Gefäß / Kolben umfüllen` (`Transfer from vessel / flask`, value `transfer`) and `Neuer Bestand zu bestehender Charge` (`New stock for existing batch`, value `opening`). `?scope=bulk` restricts candidate source vessels and batches to substances with an article; `?mode=transfer` or `?mode=opening` sets the initial mode, otherwise `transfer` is the default when at least one candidate open source vessel exists in scope and `opening` otherwise; `Abbrechen` defaults to `/lab/inventory/end-products/bulk/` for `scope=bulk` and `/lab/inventory/vessels/` otherwise, and `?next=<path>`, when naming a local path on the same host, sets both `Abbrechen` and the page-save redirect (which otherwise goes to the new vessel's page). Mode-specific fields are hidden (and disabled in the browser) when the other mode is active, and inactive-mode inputs are ignored on POST: in `transfer` mode, `source` (searchable choice of open vessels in scope, each showing its substance's name and vessel label and carrying its unit for display beside `amount`), `amount` (shown beside the selected source vessel's unit), `location` (optional storage place), `date` (today by default, not in future), and `note` book a mass-conserving transfer into a new stored vessel (`bookings.transfer`, refusing a depleted source at `source`); in `opening` mode, `batch` (searchable choice of batches in scope, each showing its batch and substance name, beside an inline `Neue Charge` / `New batch` sub-dialog link to `/lab/inventory/batches/new/?no_vessel=1&next=<form_url>`, plus `scope=bulk` when in bulk scope, omitted in `#lab-subdialog`), `amount`, `unit`, `location` (optional storage place), and `note` open a new stored vessel (`bookings.open_vessel`). Saving in a dialog triggers `lab-saved` with `select` naming the new vessel (`kind: "vessel"`, `value: <id>`), which selects the new vessel on the vessel and bulk lists whenever the active filters admit it;
- `/lab/inventory/vessels/<id>/withdraw/`: a withdrawal from an open vessel into a step of a task that is planned or running, chosen among those tasks' steps or given as `?step=<id>`, with the amount in the vessel's unit and the date; an amount above the vessel's is refused;
- `/lab/inventory/vessels/<id>/transfer/`: a transfer from an open vessel, with the amount in the source vessel's unit, the date and a note, into a stored vessel of the same batch, chosen among them, or into a new vessel at the location chosen, a storage place chosen as on the new-item form; an amount above the vessel's, and a target whose unit converts from the source's only through a molar mass the substance lacks, are refused, the latter with an error at the target;
- `/lab/inventory/vessels/movements/<id>/reverse/`, a POST: reverses a withdrawal not yet reversed;
- `/lab/inventory/vessels/<id>/edit/`, for the location, a storage place chosen as on the new-item form and starting with the vessel's, and note and, for a vessel of a bought batch, its `opened_on`, which may be emptied to mark it sealed, and `/lab/inventory/vessels/<id>/correct/`;
- `/lab/inventory/vessels/<id>/dispose/`, `Entsorgen` (`Dispose`), for an open flask of a task that is not closed: the amount, in the flask's unit and starting with its whole amount exactly as it holds it, the date and a required note; an amount above the flask's is refused, and a vessel that is not a flask or a flask whose task is closed answers the form with an error and books nothing.

Every form above but the reversal of a withdrawal, a button, opens in a dialog over the page that offers it (web-app "Form dialogs"): the vessel's forms in the lists (Lists by substance) and on the vessel's page, the new batch and new vessel forms on the lists, the batch's details and page, the item page and a task's steps, the delivery note forms on the delivery list, its details, the delivery note's page, the open-delivery list (Open deliveries) and the maintenance page (web-app "Maintenance page"), the open-delivery form on the item list, its details, the item page and the open-delivery list, the new-article and article-edit forms on the article list, its details and the article page, and the new-item form on the item list, article details and article page.

A batch of another substance than the item's is refused at the batch, on the new-item form and in a delivery row (Delivery rows). A delivery row offers only the batches of the substance of the item chosen in it, and the new-item form only those of the article's substance chosen in it, and a batch chosen that is no longer offered is cleared. A substance is chosen among every substance (web-app "Searchable choices"), each offered as its shown name, its article number where it has one, and its key, joined by ` · `, in order of the shown name regardless of case, each option naming its substance's key for the scripts; the choice starts empty unless the form fills it in, so that an untouched required choice is an error at the field, a `?substance=` key no substance has fills in nothing, and the edit of a record shows its substance chosen; the form submits the substance's key, and a key no substance has is an error at the field. A batch recorded from a step starts with the step's first product chosen and may be changed to another product of the step. Invalid input shows the form again with the errors beside their fields and saves nothing. A saved form leads, with a message naming the record, to the page of the delivery note for the forms of notes, to the page of the batch for the new-batch form (or to its valid `next` path when given), to the article's page for the new-article and article-edit forms (or to its valid `next` path when given on the new-article form), and to the page of the item, batch or vessel for every other (or to its valid `next` path when given on `/lab/inventory/vessels/new/`); a form saved in a dialog leaves the page it was opened from in place instead. On an item's page and in the item list's details, the links to the item's edit form, its filling (when an open vessel exists), its count correction and its consumption, each link `Stornieren` beside a movement on its page, and `Abgabe buchen`, open those forms in a dialog over the page (web-app "Form dialogs"); so does the item list's `Auswahl abgeben` (Item list), which opens the open-delivery form for the ticked items.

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
- **WHEN** items `CH-0012` and `Neuverbindung 9` without an article number exist and a signed-in user requests the historical delivery note form
- **THEN** each row offers `CH-0012` and not `Neuverbindung 9`

#### Scenario: Setting a size aside
- **WHEN** a signed-in user posts the edit form of an item with the `status` `not_needed`
- **THEN** the item has that status, its history records the change, and the list shows it as dormant

#### Scenario: Stock entry in the future
- **WHEN** on 2026-11-04 a signed-in user posts the edit form of an item with the `stocked_on` 2026-11-05
- **THEN** the form shows an error at it and the item is unchanged

#### Scenario: A note from the selection
- **WHEN** a signed-in user requests `/lab/inventory/deliveries/historical/?item=<a>&item=<b>&item=<a>&item=<c>`, `<c>` the id of an item without an article number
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
- **WHEN** a signed-in user posts an item of the article `cinnamic-acid` with an opening count of 4 and the batch `KL0412` of `cinnamic-acid`, and then another of another size naming a batch of `acetophenone`
- **THEN** the first item holds 4 containers of `KL0412`, and the second form shows an error at the batch and saves nothing

#### Scenario: Batches narrowed to the item
- **WHEN** a signed-in user's browser runs the page's script on the historical delivery note form, and the user chooses in a row an item of `cinnamic-acid` after choosing a batch of `acetophenone`
- **THEN** the row's batch choice offers the batches of `cinnamic-acid` alone, and no batch is chosen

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
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/` and `/lab/inventory/batches/new/?substance=benzaldehyde&source=bought`
- **THEN** the first is titled `Neue Charge`, offers the source as a choice of `hergestellt` and `gekauft`, hides bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`), and offers `Neue Substanz` and `Neuer Lieferant` sub-dialog links; the second is titled `Wareneingang`, fills in `benzaldehyde`, offers no source choice, and shows no made-only field (`number`, `journal_entry`)

#### Scenario: Goods receipt books a bought batch
- **WHEN** a signed-in user posts `/lab/inventory/batches/new/?source=bought` for `benzaldehyde` with the field `source` set to `made` and the number `KL0500`
- **THEN** a bought batch of `benzaldehyde` without a number is saved

#### Scenario: Neue Charge keeps its choice on a retry
- **WHEN** a signed-in user posts `/lab/inventory/batches/new/` with the source `gekauft`, no substance, and then again with the source `hergestellt` and a substance, and a task step's batch form is requested with `?step=<id>&source=bought`
- **THEN** the first shows `Neue Charge` again with `gekauft` chosen and an error at the substance; the second saves a made batch; the step's form is `Neue Charge` with the source `hergestellt`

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
- **WHEN** a signed-in user requests `/lab/inventory/batches/new/?substance=cinnamic-acid&next=%2Flab%2Finventory%2Fdeliveries%2Fopen%2Fnew%2F%3Fitem%3D1%26item%3D2` as a page, posts invalid input and then a valid batch, and also requests and posts `/lab/inventory/batches/new/` with `next=https://example.com/` and with `next=//example.com/`
- **THEN** the first form links `Abbrechen` to `/lab/inventory/deliveries/open/new/?item=1&item=2` before and after the validation error and redirects there after saving; the external and protocol-relative `next` values are ignored for both `Abbrechen` (batch list) and the post-save redirect (batch page)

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

### Requirement: Vessel page
`/lab/inventory/vessels/<id>/` SHALL show the vessel as heading; its batch, linking to its page; its substance, linking to its page, and the article number of the substance's article when there is one; its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location and note, for a vessel of a bought batch `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`), and the mark `aufgebraucht` (`used up`) at zero; its movements in booking order, newest first, with date, booking time, kind, amount, amount after, the user's initials, note and, for a filling, the item filled, for a withdrawal, the task and step it went into, linking to the task, for a transfer, the other vessel, linking to its page, and for a reversal the movement it reverses; and its change history. A signed-in user sees the links `Korrigieren` (`Correct`), `Bearbeiten` (`Edit`) and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and on an open flask of a task that is not closed also `Entsorgen` (`Dispose`), and beside each withdrawal not yet reversed a button `Stornieren` (`Reverse`). An unknown id answers 404.

#### Scenario: Vessel page after a filling
- **WHEN** a test client requests the page of a vessel from which 5 containers of an item were filled
- **THEN** its newest movement is that filling, linking to the item

#### Scenario: Entsorgen on a flask
- **WHEN** a signed-in user requests the page of an open flask of a running task, of an open stored vessel, of a used-up flask of a running task, and of the flask of an ended task
- **THEN** only the first offers `Entsorgen`, linking to `/lab/inventory/vessels/<id>/dispose/` and opening in a dialog

#### Scenario: Vessel page after a transfer
- **WHEN** a test client requests the page of a flask from which an amount was transferred into a new vessel
- **THEN** its newest movement is the `transfer_out`, linking to the new vessel's page

### Requirement: Vessel details
The vessel list SHALL be a main list (web-app "Main lists") whose details of a vessel, `/lab/inventory/vessels/<id>/detail/`, show:

- the vessel as heading, linking to its page;
- its batch, linking to its page;
- its substance, linking to its page, with the article number of the substance's article when there is one;
- its kind, `Behälter` (`Container`) showing `Kolben` (`Flask`) when it is a flask, amount, location (`–` when none) and note;
- for a vessel of a bought batch, `Angebrochen am <date>` (`Opened on <date>`) or `versiegelt` (`sealed`);
- the mark `aufgebraucht` (`used up`) at zero;
- its five newest movements in booking order, newest first, with date, kind, amount and note, as the bulk list's details show them;
- a link `Gefäßseite öffnen` (`Open vessel page`) to the vessel's page.

For a signed-in user the details offer `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and, on an open vessel, `Entnahme` (`Withdraw`) and `Umfüllen` (`Transfer`), and on an open flask of a task that is not closed also `Entsorgen` (`Dispose`). They open the vessel's forms in a dialog over the page (web-app "Form dialogs"), as the intermediate list's details do.

#### Scenario: Details of a vessel
- **WHEN** a bought vessel of `benzaldehyde` from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, had two withdrawals booked, and a signed-in user requests the vessel list with `selected` naming it
- **THEN** `#item-detail` is headed by the vessel linking to its page, shows `41 g`, `Kühlschrank 1` and `Angebrochen am 05.03.2026`, lists its opening and both withdrawals newest first, and offers `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog

#### Scenario: Entsorgen in the details
- **WHEN** a signed-in user requests the vessel list with `selected` naming an open flask of a running task, and then a stored vessel
- **THEN** the first's details offer `Entsorgen` opening in a dialog, and the second's do not

#### Scenario: A used-up vessel
- **WHEN** a signed-in user requests the vessel list with `empty=1` and `selected` naming a used-up vessel
- **THEN** its details carry `aufgebraucht` and offer `Korrigieren` and `Bearbeiten` but neither `Entnahme` nor `Umfüllen`

#### Scenario: The disposal form
- **WHEN** a signed-in user requests the disposal form of an open flask of a running task holding `2` g, of a stored vessel, and of the flask of an ended task
- **THEN** the first offers the amount `2` in `g`, the date and the note; posting it unchanged without a note shows an error at the note; the second and third answer with an error and book nothing

### Requirement: Booking previews
The forms of a filling and a count correction of an item, and of a withdrawal, a disposal, a transfer and a correction of a vessel (Inventory forms), SHALL show above their buttons a preview of what saving them would book, marked `Noch nicht gebucht` (`Not yet booked`) and noting `Verfügbarkeit wird beim Speichern erneut geprüft` (`Availability is checked again on saving`), computed by the application from the form's input and the records as they are. Amounts show in the vessel's unit, with the decimal separator of the active language: a vessel's amount as the vessel's page shows it, rounded from the amount it holds, and an amount taken or passed as entered, or a proposal as `Menge vorschlagen` would fill it in; a quantity with its level shows it as Delivery rows does, the level the item would have with that quantity, everything else as of today before the booking.

- A filling shows the item's quantity, an arrow and its quantity with the count added, with that level; the amount taken from the vessel, the amount entered or, while the amount is empty, the proposal (Filling from bulk) marked `Vorschlag` (`Proposal`); and the vessel's amount, an arrow and its amount after. Where no proposal can be made for want of a molar mass, the preview says so with the message the booking would refuse it with, in place of the amount taken and the vessel's amount after. An amount taken above the vessel's shows `zu wenig` (`too few`) in place of the vessel's amount after.
- A count correction shows the chosen share's containers, an arrow and the count entered, and the item's quantity, an arrow and its quantity after, with that level.
- A withdrawal or a disposal shows the vessel's amount, an arrow and its amount after, or `zu wenig` in place of the latter for an amount above the vessel's.
- A transfer shows the source's amount, an arrow and its amount after, or `zu wenig` in place of the latter; and the target: a stored vessel chosen with its amount, an arrow and its amount after, the amount converted into its unit as the booking converts it, or, where it cannot be converted for want of a molar mass, the message the booking would refuse it with; or, with a location and no vessel, `Neues Gefäß` (`New vessel`), the location's path and the amount; or, when neither target vessel nor location is entered (and neither field has an error), `Neues Gefäß` (`New vessel`) marked `Ort fehlt` (`Location missing`).
- A vessel's correction shows its amount, an arrow, the amount entered and the difference with its sign, such as `2 g → 1,8 g (−0,2 g)`.

Each part shows what its input allows, and never a value after that saving would refuse. A quantity or amount before needs only its record: the item or vessel of the form, the share chosen (an empty batch choice being the share of unknown batch), the stored vessel chosen as a transfer's target. The arrow and the value after need the input that changes it, valid as the form accepts it, and an amount taken or passed above zero that does not round to zero in six places of its unit or of the base unit, a vessel's correction accepting zero; otherwise they are left out. Where the booking would refuse the input for a reason the preview can tell from the input and the records, the part says so in place of the value after: `zu wenig` for an amount above a vessel's, and the booking's message for want of a molar mass or for a transferred amount that rounds to zero in the target's unit. A transfer naming both a stored vessel and a location shows the source alone; one whose amount is `zu wenig` shows the target's amount before alone. The preview shows no error itself. Posting a form with `preview` answers the preview alone, without the form, its fields or any error, and saves nothing. A form requests its preview whenever one of its fields changes, and shows it in place without disturbing the input or the focus.

#### Scenario: Filling with the proposal
- **WHEN** an active item of 1 g holding 3 containers, without entered values or deliveries, has an open vessel `KL26028` holding 198.5 g of its substance, and a signed-in user posts the item's filling form with `preview`, the count 12, that vessel and no amount
- **THEN** the answer holds no form field and no error, and shows `3 → 15` with the level `noch nie abgegeben`, `12 g` marked `Vorschlag`, and `198,5 g → 186,5 g`, and nothing is booked

#### Scenario: Filling more than the vessel holds
- **WHEN** the same user previews the filling with the count 12 and the amount 250
- **THEN** the preview shows `250 g` and `zu wenig`

#### Scenario: Filling across units
- **WHEN** an item of 10 µmol, whose substance has the molar mass 148.16, has an open vessel holding `1` g, and a signed-in user previews its filling with the count 1 and no amount
- **THEN** the preview shows `0,0014816 g` marked `Vorschlag` and `1 g → 0,999 g`

#### Scenario: Nothing after for a refused amount
- **WHEN** a vessel holds 2 g and a signed-in user previews a withdrawal of -1, then of 0.0000001
- **THEN** both previews show `2 g` and no arrow, and neither shows an error

#### Scenario: No proposal without a molar mass
- **WHEN** an item of 10 µmol of a substance without a molar mass has an open vessel holding 2 g, and a signed-in user previews its filling with the count 2 and no amount
- **THEN** the preview shows the item's quantity after and the message that without a molar mass the amount taken must be entered, and no vessel amount after

#### Scenario: Count correction
- **WHEN** an active item with deliveries in the current year and a mean of use per quarter of 6 holds 5 containers, 2 of unknown batch, and a signed-in user previews its count correction with the empty batch choice and the count 4
- **THEN** the preview shows `2 → 4` and `5 → 7` with the level `watch`

#### Scenario: Transfer into a stored vessel and a new one
- **WHEN** a vessel of a batch of a substance with a molar mass holds 2 g, another stored vessel of the batch holds 100 mg, and a signed-in user previews a transfer of 0.5 into that vessel, then of 0.5 to the location `Schrank › Fach 2` without a vessel
- **THEN** the first shows `2 g → 1,5 g` and `100 mg → 600 mg`, the second `2 g → 1,5 g` and `Neues Gefäß`, `Schrank › Fach 2` and `0,5 g`; the same transfer naming both the vessel and the location shows `2 g → 1,5 g` alone, and one of 3 shows `2 g`, `zu wenig` and `100 mg` with no arrow

#### Scenario: Withdrawal and vessel correction
- **WHEN** a vessel holds 2 g and a signed-in user previews a withdrawal of 3, then a correction to 1.8
- **THEN** the first shows `2 g` and `zu wenig`, the second `2 g → 1,8 g (−0,2 g)`

#### Scenario: Shown with the form
- **WHEN** a signed-in user requests the filling form of an item with `?vessel=<id>` naming an open vessel, and posts it with the count 0
- **THEN** the form shows the preview marked `Noch nicht gebucht` with the vessel's amount, and after the post the error at the count and the preview without the item's quantity after

#### Scenario: Transfer preview before a location is chosen
- **WHEN** a vessel holds 2 g and a signed-in user requests its transfer form or previews a transfer of 0.5 with neither target vessel nor location chosen, and also previews a transfer naming both a stored vessel and a location
- **THEN** the first two show `Neues Gefäß` marked `Ort fehlt` alongside the source vessel, and the third shows the source vessel alone without `Ort fehlt`

### Requirement: Lists by substance
`/lab/inventory/intermediates/` and `/lab/inventory/chemicals/` SHALL list the substances that have an open vessel of the category `Zwischenprodukte` and of `Handelschemikalien` respectively (Stock categories), one row per substance, under the headings `Zwischenprodukte` (`Intermediates`) and `Handelschemikalien` (`Commercial chemicals`), and ordered by the substance's name regardless of case. A signed-in user sees a link `Neue Charge` (`New batch`) to `/lab/inventory/batches/new/` on the intermediate list and `Wareneingang` (`Goods receipt`) to `/lab/inventory/batches/new/?source=bought` on the commercial chemical list.

A row's cells describe the substance's open vessels of the list's category that the filters admit, its vessels for short. Locations are ordered by their paths as web-app "Main lists" orders text; other texts regardless of case.

- `Substanz` (`Substance`): the substance's name, linking to its page, followed on the intermediate list by its chemical classes, by label, and on the commercial chemical list by its short name and CAS number where it has them; and the mark `+gekauft` (`+bought`) on the intermediate list, `+hergestellt` (`+made`) on the commercial chemical list, when the substance has an open vessel of the other of the two categories, whatever the filters;
- `Menge` (`Amount`): the amount in its vessels summed per unit, the units in the order `mg`, `g`, `µmol`, `mmol`;
- `Gefäße` (`Vessels`): their number, followed on the intermediate list by `<n> Kolben` (`<n> in flask`) when flasks are among them, and on the commercial chemical list by `(<n> versiegelt)` (`(<n> sealed)`) when sealed vessels are among them;
- `Ort` (`Location`): from the stored vessels, the location they all share, else the first followed by `+<n>`, the number of other locations, a stored vessel without a location counting as the location `nicht hinterlegt` (`not recorded`), placed last; then, on the intermediate list, `im Kolben` (`in flask`) when flasks are among them, alone when all are flasks; a flask's own location is not shown;
- on the intermediate list, `Herkunft` (`Source`): the numbers of the tasks whose steps made the batches, linking to the tasks' pages, in the order of the tasks' numbers by value, at most two followed by `+<n>`, then `ohne Auftrag` (`no task`) when a batch was made by no step, alone when none was; and `Alter` (`Age`): the age of the newest and of the oldest batch date among its vessels, joined by ` – `, or one when the two read alike, `–` when no batch has a date, and marked as old, in a `span.age-old`, when the oldest age is a year or more;
- on the commercial chemical list, `Gruppe` (`Group`): the substance's inventory group; `Lieferanten` (`Suppliers`): the suppliers of the batches, `unbekannt` (`unknown`) for a batch without one, the first followed by `+<n>`, the number of the others; and `Angebrochen` (`Opened`): the earliest `opened_on` among its vessels, or `versiegelt` (`sealed`) when all are sealed.

An age runs from a batch's date to today in whole calendar months, a month being complete on the same day of the month, or on a shorter month's last day: `heute` (`today`) for today, `1 Tag` (`1 day`) and `<n> Tage` (`<n> days`) below one month, `<n> Mon.` (`<n> mo.`) below twelve months, and `<y> J` (`<y> y`) or `<y> J <m> Mon.` (`<y> y <m> mo.`) from twelve months.

GET parameters filter the list and keep their values; a filter on vessels admits vessels, and a row is listed while it has at least one vessel the filters admit:

- on both lists, `q`: vessels in whose substance's key, name, German name, short name or CAS number, or in whose batch's number, supplier's batch or supplier's label or German label, the text is found regardless of case, and on the intermediate list also in the number of the task that made the batch; and `location`: stored vessels at the storage place with that key or a place under it, flasks never;
- on the intermediate list, `class`: substances filed under the chemical class of that key or under a class filed below it, at any depth; `flask=1`: flasks; and `old=1`: vessels whose batch's age is a year or more;
- on the commercial chemical list, `group`: substances filed under the inventory group of that key or under a group filed below it, at any depth; `supplier`: vessels of batches bought from the supplier with that key; and `sealed=1`: sealed vessels.

A `class` or `group` key that names no term lists none. The page offers the places of the category's open stored vessels and those above them, as Storage places states, and each supplier of its bought batches by its shown label, and each term of the chemical classes or inventory groups in the order of the vocabulary's page; the value in force is offered even when no vessel has it any more. The list shows its substances in the views `Tabelle` and `Details`, remembered in the cookies `intermediate-list-view` and `chemical-list-view`, with one substance selected by `selected=<key>`, as the item list does with its items.

The details view shows, with the table, the selected substance and its vessels, the same vessels its row describes: its name, linking to its page, and for a signed-in user `Neue Charge` to `/lab/inventory/batches/new/?substance=<key>` on the intermediate list and `Wareneingang` to `/lab/inventory/batches/new/?substance=<key>&source=bought` on the commercial chemical list; and its lot table, a table of its vessels, ordered by their batch's date, oldest first and vessels without one last, then by id, with the columns `Gefäß`, `Charge`, `Menge`, `Ort`, `Herkunft` and `Datum` (`Vessel`, `Batch`, `Amount`, `Location`, `Source`, `Date`), and on the commercial chemical list `Angebrochen am` (`Opened on`) after `Datum`: `#<id>`, linking to the vessel's page; the batch, linking to its page; the amount; the location, `nicht hinterlegt` without one, or `Kolben` (`Flask`) for a flask; for a made batch the task's number linking to its page and the step's label, or `ohne Auftrag` when no step made it, followed by the journal entry linking to its notebook's page where the batch names one, and for a bought batch the supplier and the supplier's article number; the batch's date; and the `opened_on` or `versiegelt`. Each row of the lot table carries `data-item` with the vessel's id, and the lot table sorts in the browser (web-app "Widgets").

One vessel of the lot table is selected, its lot: the one `lot=<id>` names among the vessels the table lists, else the first. Its row carries `aria-current="true"`, and a click without a modifier key in a row, not on its links, or the arrow keys up and down within the lot table, select another lot without changing the selected substance. With the lot table the details show the lot's details as the vessel list's details show a vessel (Vessel details): its note, its five newest movements and, for a signed-in user, `Entnahme` (`Withdraw`) on an open vessel, `Umfüllen` (`Transfer`), `Korrigieren` (`Correct`) and `Bearbeiten` (`Edit`), and `Entsorgen` (`Dispose`) on an open flask of a task that is not closed, which open the vessel's forms in a dialog over the page (web-app "Form dialogs"). The lot's details come from `/lab/inventory/intermediates/<key>/lots/<id>/` and `/lab/inventory/chemicals/<key>/lots/<id>/`, which answer an htmx request with the lot's details alone and set `HX-Replace-Url` to the list's URL with the active filters, `selected` naming the substance and `lot` naming the vessel, vary on `HX-Request` and `HX-Current-URL`, and redirect any other request there; a key or an id that names no open vessel of the substance in the list's category answers 404, and so does an id of a vessel the active filters, those of a same-host `HX-Current-URL`, else of the request's query, do not admit. The list's address names the resolved `lot` whenever a lot is selected, as it names the resolved `selected`. The substance's details endpoint answers the selection of a substance: it shows and names the first vessel of its lot table as the lot, whatever `lot` the request or `HX-Current-URL` carries, and names no lot when the filters admit none of its vessels.

The list selects only among the substances it lists, so after a save that leaves the selected substance no vessel the filters admit, the first substance listed is selected, and none when the list is empty. Details requested directly for a substance that has open vessels of the category, none of which the filters admit, show `Keine Gefäße` (`No vessels`) in place of the table.

#### Scenario: Intermediates by substance
- **WHEN** `acetophenone`, which has no article, has a flask of a batch made by a step of task `T-021` holding `1` g, a stored vessel of the same batch holding `1,5` g in `Chemikalienschrank 3` and one of a batch made by a step of `T-008` holding `12` g there, and a bought vessel, and a test client requests the intermediate list
- **THEN** it shows one row of `acetophenone` with `14,5 g`, `3` and `1 Kolben`, `Chemikalienschrank 3` and `im Kolben`, `T-008` and `T-021`, and the mark `+gekauft`

#### Scenario: Commercial chemicals by substance
- **WHEN** `benzaldehyde`, which has no article, has a bottle bought from `Sigma-Aldrich` holding `41` g in `Kühlschrank 1`, opened on 2026-03-05, and one bought from `TCI` holding `100` g in `Kühlschrank 2`, sealed, and a test client requests the commercial chemical list
- **THEN** it shows one row of `benzaldehyde` with `141 g`, `2 (1 versiegelt)`, `Kühlschrank 1 +1`, `Sigma-Aldrich +1` and `05.03.2026`

#### Scenario: Filters narrow the sums
- **WHEN** the same database is listed with `supplier=tci`, and then with `sealed=1`
- **THEN** both show the row of `benzaldehyde` with `100 g`, one vessel, `Kühlschrank 2`, `TCI` and `versiegelt`, and its details list that bottle alone

#### Scenario: Locations not recorded
- **WHEN** a substance has two bought bottles, one in `Regal 10` and one without a location, and another substance a flask alone on the intermediate list
- **THEN** the first row shows `Regal 10 +1`, its details `nicht hinterlegt` for the second bottle, and the second row `im Kolben`

#### Scenario: Containers of the selected substance
- **WHEN** a signed-in user with the cookie `intermediate-list-view` set to `details` requests the intermediate list with `selected=acetophenone`
- **THEN** the lot table shows the three vessels of `acetophenone`, the flask with `Kolben` and `T-021`; the first is the selected lot, whose details offer `Entnahme`, `Umfüllen`, `Korrigieren` and `Bearbeiten` opening in a dialog; and the details link `Neue Charge` to `/lab/inventory/batches/new/?substance=acetophenone`

#### Scenario: Booking in a dialog
- **WHEN** a signed-in user selects a vessel holding `12` g as the lot, opens its `Entnahme` and books `2` g into a step of a running task
- **THEN** the dialog closes, the row shows the substance's amount `2` g lower, the lot table and the lot's details show the vessel with `10 g`, and the list's selection, lot and view are unchanged

#### Scenario: The last admitted bottle opened
- **WHEN** with `sealed=1` the commercial chemical list shows `benzaldehyde` and `toluene`, `benzaldehyde` selected with one sealed bottle, and a signed-in user books a withdrawal from that bottle in its dialog; and then, with `toluene` alone left and selected, books one from its only sealed bottle
- **THEN** after the first save the list shows `toluene` alone, selected, and the address names it; after the second the list shows no substance and the details none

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
- **WHEN** `acetophenone` has the chemical class `aryl-ketones`, filed under `ketones`, and a test client requests the intermediate list with `class=ketones`, and with `class=nothing`
- **THEN** the first lists `acetophenone` and the second lists no substance

#### Scenario: Selecting a lot
- **WHEN** `acetophenone` has three stored intermediate vessels in the storage location `shelf-1`, labelled `Regal 1`, and a test client requests the intermediate list with `selected=acetophenone` and `lot` naming the second, then with `lot` naming a vessel of another substance, and then requests the second vessel's lot details with `HX-Request: true` and a same-host `HX-Current-URL` of `/lab/inventory/intermediates/?location=shelf-1&selected=acetophenone`, and once without htmx
- **THEN** the first page marks the second vessel's row and shows its details; the second marks the first vessel's row; the htmx answer holds the lot's details alone, varies on `HX-Request` and `HX-Current-URL`, and sets `HX-Replace-Url` to `/lab/inventory/intermediates/?location=shelf-1&selected=acetophenone&lot=<id>`; and the other answer redirects to the list with `selected=acetophenone` and `lot=<id>`

#### Scenario: A lot the filters hide
- **WHEN** `benzaldehyde` has an opened and a sealed bottle, and a test client requests the opened bottle's lot details at `/lab/inventory/chemicals/benzaldehyde/lots/<id>/` with `HX-Request: true` and a same-host `HX-Current-URL` of `/lab/inventory/chemicals/?sealed=1&selected=benzaldehyde`
- **THEN** it answers 404

#### Scenario: The selected lot opened
- **WHEN** with `sealed=1` the commercial chemical list shows `benzaldehyde` with two sealed bottles, the second selected as the lot, and a signed-in user books a withdrawal from it in its dialog
- **THEN** after the save `benzaldehyde` stays selected, the lot table lists the first bottle alone, it is the lot, its row is marked and its details shown, and the address names it as `lot`

#### Scenario: A new substance brings its first lot
- **WHEN** a test client requests `/lab/inventory/intermediates/<key>/` with `HX-Request: true` and a same-host `HX-Current-URL` naming another substance and one of its lots
- **THEN** `HX-Replace-Url` names `selected=<key>` and `lot` naming the first vessel of `<key>`'s lot table, not the earlier lot

#### Scenario: A lot of another substance
- **WHEN** a test client requests `/lab/inventory/intermediates/acetophenone/lots/<id>/` with `<id>` naming a vessel of another substance, and `/lab/inventory/chemicals/acetophenone/lots/<id>/` with `<id>` naming an intermediate vessel of `acetophenone`
- **THEN** both answer 404
