## ADDED Requirements

### Requirement: Withdrawals into a run
For a signed-in user, `/inventory/vessels/withdraw/?run=<id>` SHALL be a withdrawal into that run that opens in a dialog over the page (web-app "Form dialogs"), headed `Entnahme buchen` (`Book withdrawal`) and naming the run and its order under its heading. It offers its vessel as a table of the open vessels holding anything of its stage's substrates, or of every substance for a stage without an entry, with the columns `Substanz`, `Gefäß`, `Art`, `Ort` and `Menge` (`Substance`, `Vessel`, `Kind`, `Place`, `Amount`), ordered by the substance's shown name and then by vessel, one of them chosen at a time, and a search field that narrows the table, in the browser, to the rows whose substance, vessel, kind or place contains what is typed, regardless of case. It holds the amount, in the chosen vessel's unit, and the date, today by default, books as the withdrawal form `/inventory/vessels/<id>/withdraw/` books into that run, shows that form's preview (Booking previews), and refuses what it refuses, a missing vessel and a vessel it does not offer shown at the vessel. A run whose order is neither planned nor running answers the form with an error and books nothing, and a value that names no run answers 404.

#### Scenario: Vessels of the stage's substrates
- **WHEN** the current stage of a running order carries out an entry whose substrates are `Benzil` and `1,3-Diphenylaceton`, an open vessel of the batch `L260100` of `1,3-Diphenylaceton` holds `100` g in `Chemikalienschrank 1`, a vessel of `Benzil` is open and one of `Benzil` is empty, and a signed-in user requests `/inventory/vessels/withdraw/?run=<id>` for the stage's run
- **THEN** the table lists `L260100 #<id>` under `1,3-Diphenylaceton` with `Handelschemikalie`, `Chemikalienschrank 1` and `100 g`, and the open vessel of `Benzil`, and not the empty one

#### Scenario: Booking from the table
- **WHEN** that user posts the form with the vessel of `L260100`, the amount `10` and today's date, then with a vessel of `Toluol`, which is no substrate of the stage
- **THEN** the first books a withdrawal of `10` g from that vessel naming the run, and the second shows the form again with an error at the vessel and books nothing

#### Scenario: A stage without an entry
- **WHEN** a running order's free stage has a run and a signed-in user requests the form for it
- **THEN** the table lists the open vessels holding anything of every substance

#### Scenario: A closed order
- **WHEN** a signed-in user requests the form for a run of an ended order, and for a run that does not exist
- **THEN** the first answers with an error and offers no booking, and the second answers 404

### Requirement: Filling preset by its opener
The filling form `/inventory/items/<id>/fill/` (Inventory forms) SHALL take `?count=<n>`, `<n>` a whole number above zero, as the number of containers it starts with; another value is ignored. A posted count takes precedence.

#### Scenario: Count from the query
- **WHEN** a signed-in user requests the filling form of an item with `?count=6`, and with `?count=0`
- **THEN** the first holds the count 6, and the second no count
