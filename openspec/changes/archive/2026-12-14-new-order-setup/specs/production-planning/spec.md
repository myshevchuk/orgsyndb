## MODIFIED Requirements

### Requirement: Starting from stock
Planning SHALL propose, for an article whose row offers a synthesis (Planning list), each usable sequence (procedures "Procedure records") whose target is the article's substance, in order of ID, with the step to start at: the last step `k`, from 2, such that the intermediate of step `k - 1` (procedures "Procedure records"), read from the entries the sequence's steps name, has an open vessel, a vessel holding an amount above zero, whatever its kind or its batch's source; step 1 when no step has one. The proposal names that intermediate. A step is a feasible start when it is step 1, or the intermediate of the step before it has such an open vessel; the proposed step is the last feasible start. It reserves nothing; whoever creates the order chooses among the feasible starts, read again when the order is saved (task-tracker "Order forms").

#### Scenario: A stocked intermediate skips a step
- **WHEN** the demo data set is written, its planned order of `SEQ-0001` is cancelled, and a signed-in client requests `/planning/`
- **THEN** the row of `CH-0010` offers `Synthese planen über SEQ-0001 ab Stufe 2, Salicylsäure vorrätig`, linking to `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=2&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`

#### Scenario: Nothing in stock
- **WHEN** the same test then sets the amount of every vessel of `Salicylic acid` to zero and requests the list again
- **THEN** the row offers `Synthese planen über SEQ-0001`, linking to `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=1&fixed=1`

### Requirement: Matching orders and articles
An order SHALL match the article of its substance, when the substance has one. Planning works on articles, each the items of one substance; an article without an article number has no consumption and no forecast, and the orders that match it have no computed priority (Computed priority on orders).

#### Scenario: Match by substance
- **WHEN** items of 10 µmol and of 50 µmol of the article `CH-0012`, of the substance `(E)-Cinnamic acid`, and an item of the article `NV-0007`, of `New compound 7`, exist, and orders name the substances `(E)-Cinnamic acid` and `New compound 7`
- **THEN** the first order matches the article `CH-0012` and both its items, and the second matches `NV-0007`

#### Scenario: A position without an article number
- **WHEN** an item of the substance `1-Phenylethanol`, whose article has no article number, has 8 containers, and a planned order names `1-Phenylethanol`
- **THEN** the planning list with `all=1` lists no article for the item, and the order, without an entered priority, shows `mittel` with `Standard`

### Requirement: Computed priority on orders
An order with an entered priority (task-tracker "Order record") SHALL have that priority, shown with `manuell` (`entered`): the operator decides how urgent an order is, and the forecast only suggests. A planned or running order without an entered priority that has a slack has the priority of that slack, its computed priority, shown with `berechnet` (`computed`) and the slack in days as its title; every other order without an entered priority has `medium`, shown with `Standard` (`default`). Wherever the application shows, orders or filters orders by priority, it uses that priority, except the admin (task-tracker "Orders in the admin"). An entered priority changes neither the order's slack nor whether it is late: the order page shows them, and the order list orders by that slack, as for an order without one.

#### Scenario: Computed priority
- **WHEN** on 2026-11-04 with the default parameters a planned order without an entered priority matches an article whose slack is 11 days
- **THEN** its priority is high, shown with `berechnet` and the title `11 Tage`

#### Scenario: An entered priority takes precedence
- **WHEN** a planned order with the entered priority low matches that article
- **THEN** it shows `niedrig` with `manuell`, and its page shows its slack of 11 days

#### Scenario: Ended order without an entered priority
- **WHEN** an ended order without an entered priority matches that article
- **THEN** it shows `mittel` with `Standard`
