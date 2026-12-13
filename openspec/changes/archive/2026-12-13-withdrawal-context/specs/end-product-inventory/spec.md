## MODIFIED Requirements

### Requirement: Booking previews
The forms of a filling and a count correction of an item, and of a withdrawal, a disposal, a transfer and a correction of a vessel (Inventory forms), SHALL show above their buttons a preview of what saving them would book, marked `Noch nicht gebucht` (`Not yet booked`) and noting `Verfügbarkeit wird beim Speichern erneut geprüft` (`Availability is checked again on saving`), computed by the application from the form's input and the records as they are. Amounts show in the vessel's unit, with the decimal separator of the active language: a vessel's amount as the vessel's page shows it, rounded from the amount it holds, and an amount taken or passed as entered, or a proposal as `Menge vorschlagen` would fill it in; a quantity with its level shows it as Delivery rows does, the level the item would have with that quantity, everything else as of today before the booking.

- A filling shows the item's quantity, an arrow and its quantity with the count added, with that level; the amount taken from the vessel, the amount entered or, while the amount is empty, the proposal (Filling from bulk) marked `Vorschlag` (`Proposal`); and the vessel's amount, an arrow and its amount after. Where no proposal can be made for want of a molar mass, the preview says so with the message the booking would refuse it with, in place of the amount taken and the vessel's amount after. An amount taken above the vessel's shows `zu wenig` (`too few`) in place of the vessel's amount after.
- A count correction shows the chosen share's containers, an arrow and the count entered, and the item's quantity, an arrow and its quantity after, with that level.
- A withdrawal or a disposal shows the vessel's amount, an arrow and its amount after, or `zu wenig` in place of the latter for an amount above the vessel's. A withdrawal names the vessel with its substance's shown name, as `<substance> · <vessel>`, and, once a run is chosen, the run as the run choice offers it, its order's number and substance, its stage and the run, followed by the journal entry the run names, if any.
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

#### Scenario: A withdrawal names what it books
- **WHEN** the demo data set is written, its vessel `L260100 #<id>` of `1,3-Diphenylaceton` holds 100 g, and a signed-in user previews a withdrawal of 10 from it with no run, then into run 2 of the first stage of `P-024`, a run that names `CE-3/40`
- **THEN** both show `1,3-Diphenylaceton · L260100 #<id>` with `100 g → 90 g`; the first names no run, the second names `P-024 Hexaphenylbenzol · Stufe 1 · OSDB-0010 · Ansatz 2` and `CE-3/40`
