## RENAMED Requirements

- FROM: `### Requirement: Matching tasks and articles`
- TO: `### Requirement: Matching orders and articles`

- FROM: `### Requirement: Computed priority on tasks`
- TO: `### Requirement: Computed priority on orders`

- FROM: `### Requirement: Batches of tasks`
- TO: `### Requirement: Batches of orders`

## MODIFIED Requirements

### Requirement: Matching orders and articles
An order SHALL match the article of its substance, when the substance has one. Planning works on articles, each the items of one substance; an article without an article number has no consumption and no forecast, and the orders that match it show their entered priority.

#### Scenario: Match by substance
- **WHEN** items of 10 µmol and of 50 µmol of the article `CH-0012`, of the substance `(E)-Cinnamic acid`, and an item of the article `NV-0007`, of `New compound 7`, exist, and orders name the substances `(E)-Cinnamic acid` and `New compound 7`
- **THEN** the first order matches the article `CH-0012` and both its items, and the second matches `NV-0007`

#### Scenario: A position without an article number
- **WHEN** an item of the substance `1-Phenylethanol`, whose article has no article number, has 8 containers, and a planned order names `1-Phenylethanol`
- **THEN** the planning list with `all=1` lists no article for the item, and the order shows its entered priority

### Requirement: Synthesis time
An article's synthesis time `L` SHALL be the longest duration in days, end date minus start date and at least 1, among the last three ended orders that match it and are neither cancelled nor failed, ordered by end date, then start date, then number; with fewer than three such orders, the longest of their durations and `default_synthesis_days`. Its basis shows as `Vorgabe` (`default`), `die letzte Synthese` (`the last synthesis`) when one synthesis decided it, or `längste der letzten <k> Synthesen` (`longest of the last <k> syntheses`). A planned order's remaining synthesis time is `L`; a running order's is `L` minus the days since its start, at least zero.

#### Scenario: Longest of the last three
- **WHEN** four ended orders match an article, taking 90, 20, 30 and 40 days in the order of their end dates
- **THEN** its synthesis time is 40 days

#### Scenario: The default until three exist
- **WHEN** one ended order of 10 days matches an article
- **THEN** its synthesis time is 21 days, the default

#### Scenario: A failed order does not count
- **WHEN** the last ended order matching an article failed after 40 days, and the three before it took 10, 12 and 15 days
- **THEN** the article's synthesis time is 15 days

### Requirement: Slack and priority
An article's slack SHALL be its runway minus `buffer_days` minus `L`; its latest start is today plus its slack in whole days, rounded down, or none, shown as `–`, when that date lies beyond the calendar's last, and slack shows as whole days, rounded down. The priority of a slack is `high` below `high_days`, `medium` below `medium_days`, and `low` otherwise. The priority of an article is that of its slack and says how urgently a new synthesis is needed; work under way does not change it. A planned or running order's slack is the smallest, over the articles it matches that have a forecast, of the article's runway minus `buffer_days` minus the order's remaining synthesis time, and says whether that order will deliver in time; it is late when its slack is below zero. Ended and cancelled orders have no slack.

#### Scenario: Priority bands
- **WHEN** on 2026-11-04 with the default parameters articles of one item of 1 mg, with `m` 9, `v` 9, no bulk and no matching orders, hold 10, 15 and 25 containers
- **THEN** their slacks are 11, 50 and 133 days, their priorities high, medium and low, and the first's latest start is 2026-11-15

#### Scenario: A running synthesis
- **WHEN** with the default parameters an order started 14 days ago matches the article with 10 containers above
- **THEN** the order's slack is 25 days and its priority medium, while the article's stays high

#### Scenario: Two sizes, one priority
- **WHEN** the article of the shared-bulk scenario has no matching orders
- **THEN** its slack is 13 days and its priority high

### Requirement: Computed priority on orders
A planned or running order with a slack SHALL have the priority of that slack, its computed priority, shown with `berechnet` (`computed`) and the slack in days as its title; every other order has its entered priority, shown with `manuell` (`entered`). Wherever the application shows, orders or filters orders by priority, it uses that priority, and there is no override.

#### Scenario: Computed priority
- **WHEN** on 2026-11-04 with the default parameters a planned order with the entered priority low matches an article whose slack is 11 days
- **THEN** its priority is high, shown with `berechnet` and the title `11 Tage`

#### Scenario: Ended order keeps its entered priority
- **WHEN** an ended order with the entered priority low matches that article
- **THEN** it shows `niedrig` with `manuell`

### Requirement: Planning list
`/planning/` SHALL list the articles with a forecast whose priority is high or medium or for which an action is due, and, with `all=1`, every article with a forecast. Its default order is by slack, smallest first, then by article number. It is a main list (web-app "Main lists"). The page also holds the planning parameters.

**The filters.** A filter form above the list holds:

- a choice `Anzeigen` (`Show`), the GET parameter `show`, offering `Alle`, `Priorität hoch`, `Mit Maßnahme` and `Verspätet` (`All`, `High priority`, `With action`, `Late`). `high` lists the rows whose priority is high; `action` those whose `Maßnahmen` holds an action; `late` those whose `Aufträge` holds an order marked `verspätet`. Without `show`, or with another value, it lists every row.
- a check box `Alle Artikel` (`All articles`), the GET parameter `all=1`.

The form keeps their values and the order in force. It implements live list updates (web-app "Live lists"): it updates `#item-rows` in place with `outerMorph`, and `#planning-count`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#planning-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph`. Its column header links update `#item-rows` in place, and out of band `#planning-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filters:outerMorph`. It uses `hx-get="/planning/"`, `hx-push-url="true"`, `hx-sync="#main:replace"` and the triggers `submit` and a `change` trigger limited to the form's select and check box controls. It keeps `method="get"` and `action="/planning/"` with no fallback submit button. Its HTMX GET responses push `/planning/` with:

- `all=1` when given;
- a valid `show`;
- `sort` and `dir=desc` as web-app "Main lists" states;
- the resolved `selected` article number, omitted when the list is empty.

**The list's table** has the columns `Artikel`, `Reichweite`, `Synthesedauer`, `Spätester Start`, `Priorität`, `Aufträge` and `Maßnahmen` (`Article`, `Runway`, `Synthesis time`, `Latest start`, `Priority`, `Orders`, `Actions`), and each row carries `data-item` with its article number.

- `Artikel` holds the article's name, the shown name of its substance, linking to the article's page (end-product-inventory "Article page"), and the article number.
- `Reichweite` holds the runway, marked `grob` when the model is rough; `Synthesedauer` the synthesis time; `Spätester Start` the latest start, or `–`; and `Priorität` the priority. The runway and the synthesis time sort by their days.
- `Aufträge` lists every matching planned or running order, running first, then by number, with its number linking to it and its state, marked `verspätet` (`late`) when its slack is below zero. It reads `–` when there is none, and sorts by its first order's number.
- `Maßnahmen` gives each action that applies, or reads `–`:
  - `Abfüllen <size>` (`Fill <size>`), for each item whose runway on hand is below `buffer_days` and of whose containers the open vessels of its substance would fill at least one, linking to its filling form;
  - `Bulk prüfen` (`Check bulk`), linking to the vessel list, when an open vessel of the article's substance does not convert;
  - a synthesis, when the priority is high or medium, no matching order is planned or running, and every open vessel of the article's substance converts, since a vessel that does not may hold enough. For each sequence that Starting from stock proposes, it offers `Synthese planen über <ID>` (`Plan synthesis via <ID>`), followed, when the sequence starts at a later step `k`, by ` ab Stufe <k>, <name> vorrätig` (` from step <k>, <name> in stock`), the name of the substance in stock. For a signed-in user it links to `/orders/new/?substance=<id>&sequence=<ID>&start_step=<k>&fixed=1`, `<id>` the ID of the article's substance. When Starting from stock proposes no sequence, it offers `Synthese planen` (`Plan synthesis`), linking for a signed-in user to `/orders/new/?substance=<id>&fixed=1`. Both open the new-order form with their substance and sequence fixed (web-app "Choices set by the opener").

When the list has no article, `#item-rows` holds a single row whose one cell, spanning the columns, says:

- `Keine Zeile passt zum Filter.` (`No row matches the filter.`) when `show` is in force and the list without it has a row;
- otherwise `Kein Artikel braucht eine Synthese oder eine andere Maßnahme.` (`No article needs a synthesis or another action.`);
- or, with `all=1`, `Kein Artikel hat eine Prognose.` (`No article has a forecast.`).

**The details of an article**, `/planning/<article number>/detail/`, the article number percent-encoded as one path segment, `/` among its characters, show the article's name and number as heading, with a link `Artikelseite öffnen` (`Open article page`) to the article's page, and two parts:

- `Gebinde & Bedarf` (`Containers and demand`): a table with the columns `Gebinde`, `Bestand`, `Reichweite` and `Bedarf/Jahr` (`Container`, `Stock`, `Runway`, `Demand per year`), one row per item in the item list's order. Each row holds the item's size linking to its page; its quantity with its level; its runway on hand, or `–`; and its demand per year in containers, rounded half up to one place, or `–`.
- `Planungsdetails` (`Planning details`), with the priority: a key–value table with these entries:
  - `Substanz` (`Substance`), linking the substance's page with its shown name;
  - `Letzte Lieferung` (`Last delivery`), the latest date of the orders of the article's items (Demand models), or `–`;
  - `Bulk`, the usable bulk in the bulk unit;
  - `Reichweite` (`Runway`), marked `grob` when rough;
  - `Synthesedauer` (`Synthesis time`), with its basis;
  - `Spätester Start` (`Latest start`), or `–`;
  - `Aufträge` (`Orders`), each order of the `Aufträge` column with its expected end, today plus its remaining synthesis time, marked `verspätet` like there, or `–`.

A row requests its article's details with the list's `all` and `show` in force as its query. The endpoint keeps that query in `HX-Replace-Url` and in its redirect without HTMX, so that an article listed only with `all=1` stays selected. An article number that names no article with a forecast answers 404.

**The planning parameters** are the collapsible widget `Planungsparameter` (`Planning parameters`), closed when the page loads. Its note states the parameters in force in short, and its body lists each: the certainty, the buffer, the synthesis time until three syntheses exist, the history in quarters, the orders from which the order model applies, the high and medium priority bands, and the target.

#### Scenario: Actions
- **WHEN** on 2026-11-04 with the default parameters three articles exist, each of one 1 mg item, every item with twelve quarters of 9 in the quarterly model and no orders: the first with 1 container and a vessel of 20 mg; the second with 10 containers and only a vessel in µmol, its substance without molar mass; the third with 10 containers and no vessel
- **THEN** the first is listed, though its priority is low, with `Abfüllen 1 mg`; the second shows check bulk and not plan synthesis; the third shows plan synthesis linking to the new-order form with its substance's ID

#### Scenario: Created order matches its article
- **WHEN** a signed-in user follows an article's plan-synthesis link and saves the form
- **THEN** the article's row lists the new order and no longer offers plan synthesis

#### Scenario: Late synthesis
- **WHEN** a running order's slack is below zero
- **THEN** the row marks the order `verspätet`

#### Scenario: The details follow the selection
- **WHEN** a test client requests `/planning/?all=1&selected=<the second row's article number>`, and then `/planning/?all=1&selected=XX-0000`, which no row has
- **THEN** the first page's second row carries `aria-current="true"`, no other row does, and `#item-detail` shows the second row's article; the second page selects the first row and shows its article

#### Scenario: Containers and demand in one table
- **WHEN** on 2026-11-04 a test client requests the details of an article of two items whose demands per year are 4.25 and 0.5 containers
- **THEN** its table `Gebinde & Bedarf` holds one row per item, in the item list's order, each with its size linking its page, its quantity and level, its runway on hand, and `4,3` and `0,5` under `Bedarf/Jahr` in its own row

#### Scenario: Filters on the server
- **WHEN** with `all=1` the list holds an article of high priority with no action and no late order, one of low priority with an action, and one of high priority with a late order, and a test client requests it with `show=high`, `show=action`, `show=late` and `show=bogus`
- **THEN** the answers list the first and third articles, the second, the third, and all three, and each shows its rows' number as the count

#### Scenario: A filter that matches no row
- **WHEN** the list without `all=1` holds only articles of medium priority with no late order, and a test client requests it with `show=late`, once with `HX-Request: true`
- **THEN** both answers' `#item-rows` hold a single row saying `Keine Zeile passt zum Filter.` and no article, and `#item-detail` holds no article's details

#### Scenario: An article number with reserved characters
- **WHEN** an article `XY 1&2+3#4/5` has a forecast, and a test client requests the list with `all=1` and `selected` naming it, and then its details endpoint with `all=1` and without HTMX headers
- **THEN** its row's `hx-get` names the number percent-encoded with `all=1`, the details show the article, and the redirect leads to `/planning/` with `all=1` and `selected` naming it

#### Scenario: The canonical address
- **WHEN** with `all=1` the list holds an article with a late order, and a test client requests `/planning/?all=1&show=late&sort=priority&dir=desc` and `/planning/?show=bogus&sort=start` with `HX-Request: true`
- **THEN** the first pushes `/planning/?all=1&show=late&sort=priority&dir=desc&selected=<resolved>`, and the second `/planning/?selected=<resolved>`, or `/planning/` when it lists no row

#### Scenario: Parameters closed
- **WHEN** a test client requests the list with the default parameters
- **THEN** the page holds a `details.widget` titled `Planungsparameter` without `open`, whose body states 95 %, 28 days, 21 days, 12 quarters, 6 orders, 14 and 56 days and 365 days

### Requirement: Starting from stock
Planning SHALL propose, for an article whose row offers a synthesis (Planning list), each usable sequence (procedures "Procedure records") whose target is the article's substance, in order of ID, with the step to start at: the last step `k`, from 2, such that the intermediate of step `k - 1` (procedures "Procedure records"), read from the entries the sequence's steps name, has an open vessel, a vessel holding an amount above zero, whatever its kind or its batch's source; step 1 when no step has one. The proposal names that intermediate. It reserves nothing; whoever creates the order confirms or changes the step (task-tracker "Order forms").

#### Scenario: A stocked intermediate skips a step
- **WHEN** the demo data set is written, its planned order of `SEQ-0001` is cancelled, and a signed-in client requests `/planning/`
- **THEN** the row of `CH-0010` offers `Synthese planen über SEQ-0001 ab Stufe 2, Salicylsäure vorrätig`, linking to `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=2&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`

#### Scenario: Nothing in stock
- **WHEN** the same test then sets the amount of every vessel of `Salicylic acid` to zero and requests the list again
- **THEN** the row offers `Synthese planen über SEQ-0001`, linking to `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=1&fixed=1`

### Requirement: Batches of orders
A batch made by a step of an order (end-product-inventory "Batches") SHALL belong to that order, and to no other. The order page lists, under each step, the batches it made, and the batch page links the step and its order; each step of a planned or running order offers to record a batch it made, as `task-tracker` and `end-product-inventory` state.

#### Scenario: A batch from an order's step
- **WHEN** a signed-in user opens `Charge erfassen` on the last step of a running order of `(E)-Cinnamic acid`, and saves the form with the number `KL0412` and the amount `2` g
- **THEN** a batch `KL0412` of `(E)-Cinnamic acid`, made in the lab by that step, exists with its flask holding `2` g, and the order's page and the batch's page link to each other

#### Scenario: A batch without a step
- **WHEN** a signed-in user records a made batch of `(E)-Cinnamic acid` without a step while an order of `(E)-Cinnamic acid` is running
- **THEN** neither the order's page nor the batch's page links the other
