## ADDED Requirements

### Requirement: Delivery layers
The open-delivery list and the delivery list SHALL be the two layers of the deliveries, `Offene Abgaben` (`Open deliveries`) and `Lieferscheine` (`Delivery notes`), in this order: each has the heading `Lieferungen` (`Deliveries`) and offers the two layers as links, to `/inventory/deliveries/open/` and `/inventory/deliveries/`, each with its count, the number of open deliveries (Open deliveries) and of all delivery notes, and marks its own as current. The navigation's link `Lieferungen` (`Deliveries`) leads to `/inventory/deliveries/open/`, and every page whose path begins with `/inventory/deliveries/` lies in its section (web-app "Navigation").

#### Scenario: Two layers
- **WHEN** the database holds two open deliveries, one reversed delivery that no note collected, one delivery a note collected and 3 delivery notes, and a test client requests the open-delivery list and the delivery list
- **THEN** each is headed `Lieferungen` and offers `Offene Abgaben` with 2 and `Lieferscheine` with 3, in this order, the first marking `Offene Abgaben` and the second `Lieferscheine` as current

#### Scenario: Deliveries in the navigation
- **WHEN** a test client requests the open-delivery list, the delivery list and a delivery note's page
- **THEN** on each the navigation's link `Lieferungen` leads to `/inventory/deliveries/open/` and carries `aria-current`, `page` on the open-delivery list and `true` on the others, and the link `Endprodukte` carries none

### Requirement: Delivering a selection
The item list's `Auswahl abgeben` (Item list) SHALL deliver every item ticked since the page loaded. A ticked item stays ticked while filtering, sorting or selecting in place hides it, shows ticked again when it is listed again, and is sent with the others when `Auswahl abgeben` is pressed. While at least one item is ticked the button reads `Auswahl abgeben (<n>)` (`Deliver selection (<n>)`), `<n>` the number of ticked items, shown or not; while none is, it reads `Auswahl abgeben` and is disabled, with `aria-disabled="true"`. At most 50 items, the rows an open-delivery form holds (Delivery rows), can be ticked: while 50 are ticked, the boxes of the other items are disabled. Loading or reloading the page starts with no item ticked.

#### Scenario: Counting the selection
- **WHEN** a signed-in user's page shows the item list and the user ticks three items, then unticks one
- **THEN** the button reads `Auswahl abgeben (3)`, then `Auswahl abgeben (2)`, and before the first tick it reads `Auswahl abgeben` and is disabled

#### Scenario: A selection across filters
- **WHEN** a signed-in user ticks an item of the category `Ester` on the item list, filters the list to another category, ticks an item there and presses `Auswahl abgeben`
- **THEN** the button read `Auswahl abgeben (2)` and the open-delivery form opens with a row for each of the two items

#### Scenario: Resetting keeps the selection
- **WHEN** a signed-in user ticks an item on the item list, searches for text no item holds, and follows `Filter zurücksetzen` in the empty row, and then the same with `Zurücksetzen` in the summary
- **THEN** each time the item shows ticked again and the button reads `Auswahl abgeben (1)`

#### Scenario: Fifty at most
- **WHEN** a signed-in user ticks 50 items on the item list of the demo data set extended to 51 items with article numbers
- **THEN** the box of the 51st item is disabled, the button reads `Auswahl abgeben (50)`, and unticking one enables it again

#### Scenario: A reload clears the selection
- **WHEN** a signed-in user ticks two items on the item list and reloads the page
- **THEN** no item is ticked and `Auswahl abgeben` is disabled

## MODIFIED Requirements

### Requirement: End product layers
The item list, the bulk list and the article list SHALL be the three layers of the end products, `Gebinde` (`Containers`), `Bulk` (`Bulk`) and `Artikel` (`Articles`), in this order: each has the heading `Endprodukte` (`End products`) and offers the three layers as links, to `/inventory/end-products/`, `/inventory/end-products/bulk/` and `/inventory/end-products/articles/`, each with its count, the number of all items, of the vessels the bulk list lists without filters and of all articles, and marks its own as current.

#### Scenario: Three layers
- **WHEN** the database holds 2 items of one article, one open vessel of their substance and 3 delivery notes, and a test client requests the bulk list and the article list
- **THEN** each is headed `Endprodukte` and offers `Gebinde` with 2, `Bulk` with 1 and `Artikel` with 1, in this order, and no link to `/inventory/deliveries/` among its layers, the first marking `Bulk` and the second `Artikel` as current

### Requirement: Delivery list
`/inventory/deliveries/` SHALL list the delivery notes, under the heading `Lieferungen` (Delivery layers), newest date first, then newest booking first, each with its number linking to its page, date, recipient and number of lines, the mark `nachgetragen` (`entered later`) on a historical note and `storniert` (`reversed`) on a reversed one; a current note shows `storniert` when all its deliveries are reversed and `teilweise storniert` (`partly reversed`) when some are. GET parameters filter it and keep their values: `q`, text found regardless of case in the number or the recipient's label or German label, and `item`, an item's id. The list shows its notes in the views `Tabelle` and `Details`, remembered in the cookie `delivery-list-view`, with one note selected by `selected=<id>`, as the item list does with its items: the details view shows the selected note as its page shows it, with its marks, lines and a link to its page. `/inventory/deliveries/<id>/` shows one note with its lines, each with the article number, name, size, batch, linking to its page, the item's place and count, the mark `storniert` on a line of a current note whose deliveries are all reversed and `teilweise storniert` on one with some reversed, their movements, every delivery of a line among them, each with its own date, user and the mark `storniert` when it is reversed, and the change history, and an unknown id answers 404. A signed-in user sees a link `Neuer Lieferschein` (`New delivery note`) to the new delivery note form, which makes a note from open deliveries (Open deliveries).

#### Scenario: Deliveries of one item
- **WHEN** two notes have lines of an item and a third does not, and a test client requests the list with that item's id
- **THEN** it lists the two notes, the newer first

#### Scenario: A pick list
- **WHEN** a note has a line of an item kept in the box `Box 7` of the compartment `Fach 2` of the storage location `Schrank`, and a test client requests the note's page
- **THEN** the line shows `Schrank › Fach 2 › Box 7` in the column `Lagerort`

#### Scenario: Lines name their batch
- **WHEN** a note has a line of 2 containers of the batch `KL0412`, and a test client requests the note's page and the delivery list with `selected` naming the note
- **THEN** the page and the list's details show `KL0412` in that line, linking on the note's page to the batch's page

#### Scenario: A note in the details view
- **WHEN** a note `LS-2026-156` has lines of `CH-0013` and `CH-0016`, and a test client with the cookie `delivery-list-view` set to `details` requests the delivery list with `selected` naming it
- **THEN** the details show `LS-2026-156`, both lines with their batches and counts, and a link to the note's page

#### Scenario: A line of two deliveries
- **WHEN** a note collected open deliveries of 2 and 1 containers of `KL0412` of one item, dated 2026-11-23 by `KL` and 2026-11-25 by `AS`, the delivery of 1 is reversed, and a test client requests the note's page and the delivery list
- **THEN** the page shows one line of 3 marked `teilweise storniert`, both deliveries with their dates and initials, only the one of 1 marked `storniert`, and the list shows the note as `teilweise storniert`

### Requirement: Open deliveries
The `inventory` package SHALL book open deliveries (`Abgaben ohne Lieferschein`, `deliveries without note`): deliveries made before the delivery note that records them, each a `delivery` movement (Item movements) of an item with an article number, from the share of a batch of the item's substance (Stock by batch), with a count above zero, a date never after today, a recipient, an optional note, and no delivery note. A delivery's recipient is either one of the recipients (Recipients and suppliers) or own use (`Eigener Bedarf`, `Own use`); deliveries are of one recipient when they name the same recipient. A delivery that names no delivery note, is not for own use and is not reversed is open. A delivery for own use is complete when it is booked: it is never open, and no note names it. Open deliveries and deliveries for own use are reversed as any delivery is; a reversed delivery is no longer open.

For a signed-in user, the application SHALL offer:

- `/inventory/deliveries/open/new/`: open deliveries with rows (Delivery rows), each offering the items and batches the historical delivery note form's rows offer, shown as they show them, with `?item=` and the page's script narrowing the batches as on that form (Inventory forms), and a date, today by default, a recipient and a note, all three for every row. The recipient is a choice among the recipients (web-app "Searchable choices"), by their shown labels, or none, beside a check box `Eigener Bedarf` (`Own use`) and an inline `Neuer Empfänger` (`New recipient`) sub-dialog link to `/registry/recipients/new/?next=<form_url>`, left out when the form is itself opened in `#lab-subdialog`; a recipient saved there is added to the choice and chosen; a form with a recipient and the check box, or with neither, is refused at the recipient, and so is a recipient that names none. A row with only some of item, batch and count is refused at the field missing, rows left empty are ignored, and a form without a row is refused. It books, for each row in order, an assignment where the row's batch holds too few containers, then the row's delivery, to the recipient or for own use, all dated as the form and in one transaction; a row asking for more containers than its batch and the item's share of unknown batch hold, after the rows before it, an item and batch twice, and a batch of another substance than the item's are refused at that row, and nothing changes. The form is titled `Abgabe buchen` (`Book delivery`). It is a page, and a saved form leads, with a message naming the number of deliveries, to the open-delivery list;
- `/inventory/deliveries/new/` (`Neuer Lieferschein`, `New delivery note`): a current delivery note made from open deliveries. With `?recipient=<id>`, `<id>` the ID of a recipient with open deliveries, it is the collection form of that recipient: a current delivery note to that recipient made from its open deliveries, with its number pre-filled as a read-only suggestion from `delivery_note_number_format` beside an `Ändern` (`Change`) button (required and matching `delivery_note_number_format`), date, today by default, and note, as on the historical delivery note form, the recipient shown and not editable, and every open delivery of that recipient, each with a check box, checked by default, shown with its date, the item as a delivery note's row shows it, its batch and its count. Saving makes the note with that recipient, one line for each item and batch among the deliveries checked, its count their sum, sets each checked delivery's `delivery_note` to the note, and books no movement, all in one transaction. A form with no delivery checked, a date after today or before the newest checked delivery's date, a number another note has, and a checked delivery that is not an open delivery of that recipient when the form is saved are refused with an error on the form, and nothing changes; this holds too when no open delivery of that recipient is left by then. A saved form leads, with a message naming the note, to the note's page. Requested with GET without `recipient`, or with one that names no recipient with an open delivery, the form starts from the open deliveries as they are: where no recipient has one, it says `Es gibt keine offenen Abgaben.` (`There are no open deliveries.`), offers no field, and links `Abgabe buchen` (`Book delivery`) to the open-delivery form; where one recipient has, it is that recipient's collection form, posting with that recipient's ID as `recipient`; where several have, it lists them, in the order of the open-delivery list, each with the number of its open deliveries and linking to its collection form, and offers no field. In a dialog, these links show what they lead to in the same dialog (web-app "Form dialogs").

`/inventory/deliveries/open/` SHALL list the open deliveries under the heading `Lieferungen` (Delivery layers), by recipient, the recipients in order of their shown labels, each in a widget of its own (web-app "Widgets") headed by its shown label and the number of its deliveries and offering, for a signed-in user, a button `Lieferschein erstellen` (`Make delivery note`) to the collection form for that recipient; and in each recipient's widget its deliveries, oldest date first, then oldest booking first, each with its date, the item's article number linking to its page, its name and size, the batch linking to its page, the count, the user's initials and the note. A signed-in user sees beside each delivery `Stornieren` (`Reverse`), which opens the delivery's reversal form in a dialog over the page (web-app "Form dialogs"), and, as the page's primary button, `Abgabe buchen` (`Book delivery`) to the open-delivery form. Without open deliveries the list says `Es gibt keine offenen Abgaben.` (`There are no open deliveries.`).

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
- **THEN** it shows a widget for `AK Weber` with 2 deliveries before one for `Produktion` with 1, each widget linking `Lieferschein erstellen` to `/inventory/deliveries/new/?recipient=<id>`, `<id>` the ID of its recipient

#### Scenario: No open deliveries
- **WHEN** no open delivery exists and a test client requests the open-delivery list
- **THEN** it says `Es gibt keine offenen Abgaben.` and shows no recipient's widget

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
