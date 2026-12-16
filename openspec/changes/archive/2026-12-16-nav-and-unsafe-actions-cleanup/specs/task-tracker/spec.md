## MODIFIED Requirements

### Requirement: Order list
`/orders/` SHALL list orders in a table with the columns `Nr.`, `Produkt`, `Priorität`, `Bearbeitung`, `Beginn`, `Ende`, `Fortschritt`, `Charge`, `Bericht`, `QC-Liste` and `Status` (`No.`, `Product`, `Priority`, `Assignee`, `Started`, `Ended`, `Progress`, `Batch`, `Report`, `QC list`, `State`): the number linking to the order's page; the substance; the order's priority, entered, computed or by default, with its mark, as `production-planning` states under Computed priority on orders; the assignee's initials with the display name as title; the dates; the progress as `<done>/<steps>`, the numbers of its steps done and of its steps, and a `progress` element, empty without steps; the numbers of its product batches, joined by `, `; under `Bericht` and `QC-Liste` the order's order-level tasks of that kind: `ja` (`yes`) when it has some and all are done, `nein` (`no`) when one is not, and `–` when it has none, sorted by that text with `–` last in either direction; and the state as a badge with its label, followed by `Nacharbeit` (`Follow-up`) when the order needs it. Rows are ordered by that priority, high first, then by the order's slack, smallest first and orders without one last, then by state, running before planned before ended before failed before cancelled, then by start date, earliest first and orders without one last, then by number. Above the table a line counts the orders: `<p> geplant · <r> in Arbeit · <f> Nacharbeit` (`<p> planned · <r> running · <f> follow-up`). There is no paging. A signed-in user sees a link `Neuer Auftrag` (`New order`).

The list filters with GET parameters in a form above it, and each filter keeps its value in the form:

- `state`: `active` (planned, running, and ended needing follow-up; the default), `planned`, `running`, `followup`, `ended`, `failed`, `cancelled` or `all`;
- `person`: an account's initials, or `none` for orders without an assignee;
- `priority`: `high`, `medium` or `low`, compared with the order's priority, entered, computed or by default;
- `q`: text found, regardless of case, in the number, the substance's name or German name, the number of one of its batches, or the note.

An unknown value of a filter is ignored, with the default in its place.

#### Scenario: Default view
- **WHEN** the database holds a planned order of priority low, a running order of priority high, an ended order with a done `Bericht` and `QC-Liste`, an ended order of priority low with an open `Bericht`, and a cancelled order, and a test client requests `/orders/`
- **THEN** the table lists the running order, the planned order and the ended order with the open `Bericht`, in that order, the last marked `Nacharbeit`, and the count reads `1 geplant · 1 in Arbeit · 1 Nacharbeit`

#### Scenario: Filters
- **WHEN** the demo data set is written and a test client requests `/orders/?state=all&person=KL&q=zimt`
- **THEN** the table lists exactly the orders of `KL`, in any state, whose number, substance names, a batch's number or note contains `zimt` in any case, among them an order of `(E)-Cinnamic acid`, and the form shows `all`, `KL` and `zimt`

#### Scenario: Failed orders
- **WHEN** the database holds a running order, an ended order, a failed order and a cancelled order, all of the same priority and without slack, and a test client requests `/orders/?state=failed` and `/orders/?state=all`
- **THEN** the first lists exactly the failed order and the form shows `failed`, offered as `Fehlgeschlagen`; the second lists the running, the ended, the failed and the cancelled order in that order

#### Scenario: Entered over computed
- **WHEN** a planned order without an entered priority matches an article whose slack is 11 days, a planned order with the entered priority low matches the same article, a running order with the entered priority high matches no article, a planned order has the entered priority medium, and a test client requests `/orders/` and `/orders/?priority=high`
- **THEN** both list the first order with `hoch` and `berechnet` and the second, in the first, with `niedrig` and `manuell`; the first lists the first order before the order of medium priority, and the second lists the first and third orders and neither of the others
