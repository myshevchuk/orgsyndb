# production-planning Specification

## Purpose
Compute when each end product must be synthesized again: demand models from the inventory's delivery notes and quarterly totals, runways at a certainty with the bulk shared out per article, synthesis time from past tasks, slack, latest start and priority, the computed priority of active tasks, the item forecast, the planning list with its actions, the planning parameters, and the batches tasks' steps record.
## Requirements
### Requirement: Planning parameters
The `planning` package SHALL keep one record of planning parameters, with a change history, that staff edit in the admin:

- `certainty`, the probability `p` with which a stock is to last its runway, from 0.5 to 0.999, default 0.95;
- `buffer_days`, the time from a synthesis's end until its product can be delivered, for QC, filling and the unforeseen, from 0 to 365, default 28;
- `default_synthesis_days`, from 1 to 730, default 21;
- `history_quarters`, from 4 to 40, default 12;
- `min_events`, from 3 to 100, default 6;
- `high_days` and `medium_days`, the priority bands, `0 ≤ high_days < medium_days`, defaults 14 and 56;
- `target_days`, from 30 to 1095, default 365.

When no record exists, the defaults apply. The database holds at most one record and refuses one whose `high_days` is not below its `medium_days`.

#### Scenario: Defaults
- **WHEN** no parameter record exists
- **THEN** the forecast uses 0.95, 28, 21, 12, 6, 14, 56 and 365

#### Scenario: Bands out of order
- **WHEN** a staff user saves `high_days` 60 and `medium_days` 56
- **THEN** the admin shows an error and keeps the earlier record

#### Scenario: The database keeps one consistent record
- **WHEN** a test stores, bypassing validation, a second parameter record, and a record with `high_days` 60 and `medium_days` 56
- **THEN** the database refuses both writes

### Requirement: Demand models
An item's demand SHALL be described by one of two models, estimated from its history window: the last `history_quarters` complete quarters, leaving out quarters before the item's first quarter with data. An item whose history window is empty or holds no use has no demand and no forecast, and so has an item whose level is `dormant` or `undelivered` (end-product-inventory "Stock levels"), whatever its history. Demand events are the item's deliveries that count for planning: its deliveries that are not reversed, whether a delivery note names them or not and those for own use among them (end-product-inventory "Open deliveries"), and the lines of its historical notes that are not reversed. A demand event is either the containers of the item's deliveries made on one day to one recipient, dated that day, its count their sum, or the containers of the item's lines on one historical note, dated as the note; two historical notes are two demand events whatever their dates and recipients. A quarter's total, its use, is its entered consumption value, zero when there is none, plus the counts of its demand events.

The demand-event window is the latest quarters of the history window back to the latest quarter with an entered consumption value, not including it, or the whole history window when none has one. When it holds at least `min_events` demand events, the **demand-event model** applies:

- the demand-event rate `λ`, per day, is the larger of the number of demand events in the demand-event window divided by its calendar days and the number in its latest four quarters, or all of them when it has fewer, divided by their calendar days;
- the demand-event size follows the empirical distribution of the counts of the demand events in the demand-event window;
- the demand over `H` days is compound Poisson: a Poisson number of demand events with mean `λH`, each of a size drawn independently from that distribution;
- the need for `H` days at a certainty `q` is the smallest whole number `n` with `P(demand ≤ n) ≥ q`.

Otherwise the **quarterly model** applies, and every figure it gives is marked `grob` (`rough`):

- `m` is the larger of the mean total of the history window's quarters and that of its latest four quarters, or all of them when it has fewer;
- `v` is the larger of the sample variance of the history window's quarters, zero for one quarter, and `m`;
- per day, `μ = m / 91.3125` and `σ = √(v / 91.3125)`;
- the need for `H` days at a certainty `q` is `μH + z_q σ√H`, `z_q` being `statistics.NormalDist().inv_cdf(q)`.

The demand per year shows as `365.25 λ` times the mean demand-event size, or as `4m`.

#### Scenario: Demand-event model
- **WHEN** on 2026-11-04 an item has one delivery of 10 containers to `AK Weber` in each of the eight quarters from the fourth of 2024 to the third of 2026 and no entered values
- **THEN** the demand-event model applies with `λ` 8/730 per day and every demand event of size 10

#### Scenario: Own use completes the demand-event model
- **WHEN** on 2026-11-04 an item has no entered values, a delivery of 10 containers to `AK Weber` in each of the five quarters from the second of 2025 to the second of 2026, and a delivery for own use of 10 in the third quarter of 2026
- **THEN** the demand-event model applies, with six demand events, and without the delivery for own use the quarterly model would apply

#### Scenario: One handout of two batches is one demand event
- **WHEN** on 2026-11-04 an item has, on 2026-08-01, deliveries of 2 containers of `KL0412` and 1 of `KL0413` to `Produktion`, and on 2026-09-01 one of 2 to `Produktion`
- **THEN** its forecast counts two demand events, of sizes 3 and 2, and its rhythm has two deliveries in the past year and no usual interval

#### Scenario: Entered values leave too few demand events
- **WHEN** an item has entered values up to the second quarter of 2026 and two deliveries to `AK Weber` on different days in the third
- **THEN** the quarterly model applies and its figures are marked `grob`

#### Scenario: Rising demand in the quarterly model
- **WHEN** on 2026-11-04 an item's twelve last complete quarters hold entered values of 4 each for the first eight and 12 each for the last four
- **THEN** `m` is 12 and `v` is 15.52 to two places

#### Scenario: A dormant size plans nothing
- **WHEN** on 2026-11-04 with the default parameters an article has an item of 1 mg with 10 containers and twelve quarters of 9 in the quarterly model, and an item of 5 mg with 0 containers, the same history and the `status` `discontinued`
- **THEN** the article's runway and slack are those of the first item alone, 60 and 11 days, and the second item has no runway on hand

### Requirement: Runway
The runway of an item for a stock of `S` containers at a certainty `q` SHALL be the longest number of days `H` whose need at `q` is at most `S`, the same rule holding for `S` zero. In the quarterly model it is `((−z_q σ + √(z_q²σ² + 4μS)) / (2μ))²`, zero for `S` zero; in the demand-event model, the `H` at which `P(demand over H ≤ S)` falls to `q`, to 0.01 days, which for `S` zero is the time within which no demand event arrives with probability `q`. An item's runway on hand is that of its quantity at `certainty`.

An article's runway uses, for each of its `k` items with demand, the certainty `q_k = 1 − (1 − certainty) / k`, so that by the union bound all of them are covered together with probability at least `certainty`, whatever the relation between their demands. Its bulk unit is µmol when the substance has a molar mass, else the kind of unit, mass or amount of substance, of the article's first item by unit and size among those whose level is neither `dormant` nor `undelivered`. An item converts when its container size converts into that unit; `s_max` is the largest container size, in that unit, among the converting items with demand, and zero when none has demand. Each open vessel of the article's substance that converts counts with its amount in that unit minus `s_max`, where positive, so that whatever is counted can be filled in whole containers of any size. The usable bulk is the sum of those amounts. The article's runway is the longest `H` that meets two conditions:

- the sum, over the converting items with demand, of the whole containers each lacks for `H` days at `q_k`, its need minus its quantity where positive, rounded up, times its container size, does not exceed the usable bulk;
- `H` is at most the runway on hand at `q_k` of every item with demand that does not convert.

An article has a forecast when one of its items has demand. Runways show as whole days, rounded down; comparisons use the unrounded values.

#### Scenario: Even demand
- **WHEN** with the default parameters an item of 1 mg with 10 containers, no bulk and the quarterly model with `m` 9 and `v` 9 is its article's only item
- **THEN** the item's runway on hand and the article's runway are 60 days, and at a certainty of 0.5 they are 101 days

#### Scenario: Lumpy demand events
- **WHEN** with the default parameters the item of the demand-event-model scenario holds 9, 10 or 20 containers
- **THEN** its runway on hand is 4, 32 or 74 days, where the quarterly model of the same history would give 47 days for 9

#### Scenario: Bulk shared by two sizes
- **WHEN** with the default parameters an article has items of 10 mg and 20 mg, each without containers and with twelve quarters of 9 in the quarterly model, and one open vessel of 360 mg
- **THEN** each item is planned at a certainty of 0.975, the usable bulk is 340 mg, and the article's runway is 62 days, where giving each size the whole vessel at 0.95 would claim 277 and 124

#### Scenario: Vessels too small to fill
- **WHEN** an article's only item, of 10 mg, has 10 containers and two open vessels of 6 mg each
- **THEN** its usable bulk is zero and its runway is its runway on hand

#### Scenario: A dormant size does not choose the bulk unit
- **WHEN** with the default parameters an article whose substance has no molar mass has an item of 1 mg, dormant, and an item of 1 µmol with 10 containers and twelve quarters of 9 in the quarterly model, and an open vessel of 100 µmol
- **THEN** its bulk unit is µmol, the vessel converts, and its runway is that of the µmol item with the vessel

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

### Requirement: Item forecast
An item's forecast, shown on the item page, SHALL hold for an item with demand: its model, each figure under a label of its own: for the demand-event model `Rate` (`Rate`), `λ` per day, `Ereignisse` (`Events`), the number of demand events, `Median` and `Max.` (`Max.`), their median and largest size; for the quarterly model, marked `grob`, `Mittel` (`Mean`), `m`, `Varianz` (`Variance`), `v`, and `Basis` (`Basis`), `<n> Quartale` (`<n> quarters`); its runway on hand; and its delivery rhythm: the last delivery's date, the number of demand events (Demand models) in the past 365 days, and, given at least three demand events in the past 730 days, the median number of days between their consecutive dates, rounded half up to a whole day, and the next delivery expected that many days after the last. Reversed deliveries and the lines of reversed historical notes do not count. Each figure names the parameters it used. A dormant item shows `Ruhend, keine Prognose.` (`Dormant, no forecast.`), and every other item without demand `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`). The figures of the item's article are on the article's page (Article forecast).

#### Scenario: Forecast figures
- **WHEN** on 2026-11-04 with the default parameters the page of the 1 mg item with 10 containers, `m` 9, `v` 9, no bulk and a substance without molar mass is requested
- **THEN** it shows the quarterly model with `Mittel` 9 and `Varianz` 9 and the runway on hand 60 days, marked `grob`, and no slack, latest start or priority

#### Scenario: Delivery rhythm
- **WHEN** on 2026-11-04 an item has deliveries to `AK Weber` dated 2026-06-01, 2026-07-01, 2026-08-31 and 2026-10-01
- **THEN** the page shows the last delivery 2026-10-01, four deliveries in the past year, a usual interval of 31 days and the next delivery expected on 2026-11-01

#### Scenario: Own use is a demand event
- **WHEN** on 2026-11-04 an item has deliveries dated 2026-06-01 and 2026-08-31 to `AK Weber`, one dated 2026-10-01 for own use, and two dated 2026-07-01, one to `AK Weber` of two batches and one to `Produktion`
- **THEN** its forecast counts five demand events, one of them the delivery for own use and the two batches of 2026-07-01 to `AK Weber` one demand event, and its last delivery is 2026-10-01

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

**The list's table** has the columns `Artikelnr.`, `Artikel`, `Reichweite`, `Synthesedauer`, `Spätester Start`, `Priorität`, `Aufträge` and `Maßnahmen` (`Article no.`, `Article`, `Runway`, `Synthesis time`, `Latest start`, `Priority`, `Orders`, `Actions`), and each row carries `data-item` with its article number.

- `Artikelnr.` holds the article number, and `Artikel` the article's name, the shown name of its substance, linking to the article's page (end-product-inventory "Article page").
- `Reichweite` holds the runway, marked `grob` when the model is rough; `Synthesedauer` the synthesis time; `Spätester Start` the latest start, or `–`; and `Priorität` the priority. The runway and the synthesis time sort by their days.
- `Aufträge` lists every matching planned or running order, running first, then by number, with its number linking to it and its state, marked `verspätet` (`late`) when its slack is below zero. It reads `–` when there is none, and sorts by its first order's number.
- `Maßnahmen` gives each action that applies, or reads `–`:
  - `Abfüllen <size>` (`Fill <size>`), for each item whose runway on hand is below `buffer_days` and of whose containers the open vessels of its substance would fill at least one, linking to its filling form;
  - `Bulk prüfen` (`Check bulk`), linking to the bulk list searched for the article number, `/inventory/end-products/bulk/?q=<article number>`, the article number percent-encoded, when an open vessel of the article's substance does not convert;
  - a synthesis, when the priority is high or medium, no matching order is planned or running, and every open vessel of the article's substance converts, since a vessel that does not may hold enough. For each sequence that Starting from stock proposes, it offers `Synthese planen über <ID>` (`Plan synthesis via <ID>`), followed, when the sequence starts at a later step `k`, by ` ab Stufe <k>, <name> vorrätig` (` from step <k>, <name> in stock`), the name of the substance in stock. For a signed-in user it links to `/orders/new/?substance=<id>&sequence=<ID>&start_step=<k>&fixed=1`, `<id>` the ID of the article's substance. When Starting from stock proposes no sequence, it offers `Synthese planen` (`Plan synthesis`), linking for a signed-in user to `/orders/new/?substance=<id>&fixed=1`. Both open the new-order form with their substance and sequence fixed (web-app "Choices set by the opener").

When the list has no article, `#item-rows` holds a single row whose one cell, spanning the columns, says:

- `Keine Treffer für diesen Filter` (`No matches for this filter`) with a link `Filter zurücksetzen` (`Reset filters`), as web-app "Main lists" states, when `show` is in force;
- otherwise `Kein Artikel braucht eine Synthese oder eine andere Maßnahme.` (`No article needs a synthesis or another action.`);
- or, with `all=1`, `Kein Artikel hat eine Prognose.` (`No article has a forecast.`).

**The details of an article**, `/planning/<article number>/detail/`, the article number percent-encoded as one path segment, `/` among its characters, show the article's name and number as heading, with a link `Artikelseite öffnen` (`Open article page`) to the article's page, and two parts:

- `Gebinde & Bedarf` (`Containers and demand`): a table with the columns `Gebinde`, `Bestand`, `Reichweite` and `Bedarf/Jahr` (`Container`, `Stock`, `Runway`, `Demand per year`), one row per item in the item list's order. Each row holds the item's size linking to its page; its quantity with its level; its runway on hand, or `–`; and its demand per year in containers, rounded half up to one place, or `–`.
- `Planungsdetails` (`Planning details`), with the priority: a key–value table with these entries:
  - `Substanz` (`Substance`), linking the substance's page with its shown name;
  - `Letzte Lieferung` (`Last delivery`), the latest date of the demand events of the article's items (Demand models), or `–`;
  - `Bulk`, the usable bulk in the bulk unit;
  - `Reichweite` (`Runway`), marked `grob` when rough;
  - `Synthesedauer` (`Synthesis time`), with its basis;
  - `Spätester Start` (`Latest start`), or `–`;
  - `Aufträge` (`Orders`), each order of the `Aufträge` column with its expected end, today plus its remaining synthesis time, marked `verspätet` like there, or `–`.

A row requests its article's details with the list's `all` and `show` in force as its query. The endpoint keeps that query in `HX-Replace-Url` and in its redirect without HTMX, so that an article listed only with `all=1` stays selected. An article number that names no article with a forecast answers 404.

**The planning parameters** are the collapsible widget `Planungsparameter` (`Planning parameters`), closed when the page loads. Its note states the parameters in force in short, and its body lists each: the certainty, the buffer, the synthesis time until three syntheses exist, the history in quarters, the demand events from which the demand-event model applies, the high and medium priority bands, and the target.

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
- **THEN** both answers' `#item-rows` hold a single row saying `Keine Treffer für diesen Filter` with a link `Filter zurücksetzen` to `/planning/`, and no article, and `#item-detail` holds no article's details

#### Scenario: An article number with reserved characters
- **WHEN** an article `XY 1&2+3#4/5` has a forecast, and a test client requests the list with `all=1` and `selected` naming it, and then its details endpoint with `all=1` and without HTMX headers
- **THEN** its row's `hx-get` names the number percent-encoded with `all=1`, the details show the article, and the redirect leads to `/planning/` with `all=1` and `selected` naming it

#### Scenario: The canonical address
- **WHEN** with `all=1` the list holds an article with a late order, and a test client requests `/planning/?all=1&show=late&sort=priority&dir=desc` and `/planning/?show=bogus&sort=start` with `HX-Request: true`
- **THEN** the first pushes `/planning/?all=1&show=late&sort=priority&dir=desc&selected=<resolved>`, and the second `/planning/?selected=<resolved>`, or `/planning/` when it lists no row

#### Scenario: Article numbers in a column of their own
- **WHEN** with `all=1` the list holds `CH-0012` `(E)-Zimtsäure` and `CH-0010` `Acetylsalicylsäure`, and a test client requests it with `sort=number` and with `sort=article`
- **THEN** the first lists `CH-0010` before `CH-0012`, the second `Acetylsalicylsäure` before `(E)-Zimtsäure`, and in both each row's `Artikelnr.` cell holds its article number and its `Artikel` cell the name alone

#### Scenario: Parameters closed
- **WHEN** a test client requests the list with the default parameters
- **THEN** the page holds a `details.widget` titled `Planungsparameter` without `open`, whose body states 95 %, 28 days, 21 days, 12 quarters, 6 demand events, 14 and 56 days and 365 days

### Requirement: Starting from stock
Planning SHALL propose, for an article whose row offers a synthesis (Planning list), each usable sequence (procedures "Procedure records") whose target is the article's substance, in order of ID, with the step to start at: the last step `k`, from 2, such that the intermediate of step `k - 1` (procedures "Procedure records"), read from the entries the sequence's steps name, has an open vessel, a vessel holding an amount above zero, whatever its kind or its batch's source; step 1 when no step has one. The proposal names that intermediate. A step is a feasible start when it is step 1, or the intermediate of the step before it has such an open vessel; the proposed step is the last feasible start. It reserves nothing; whoever creates the order chooses among the feasible starts, read again when the order is saved (task-tracker "Order forms").

#### Scenario: A stocked intermediate skips a step
- **WHEN** the demo data set is written, its planned order of `SEQ-0001` is cancelled, and a signed-in client requests `/planning/`
- **THEN** the row of `CH-0010` offers `Synthese planen über SEQ-0001 ab Stufe 2, Salicylsäure vorrätig`, linking to `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=2&fixed=1`, `<id>` the ID of `Acetylsalicylic acid`

#### Scenario: Nothing in stock
- **WHEN** the same test then sets the amount of every vessel of `Salicylic acid` to zero and requests the list again
- **THEN** the row offers `Synthese planen über SEQ-0001`, linking to `/orders/new/?substance=<id>&sequence=SEQ-0001&start_step=1&fixed=1`

### Requirement: Article forecast
An article's forecast, shown on the article's page (end-product-inventory "Article page"), SHALL hold for an article with a forecast: the last delivery, the latest date of the demand events of its items (Demand models); its bulk unit and usable bulk; its runway; its synthesis time with its basis; its slack; its latest start; its priority; and the amount a new synthesis must yield: for the converting items with demand, the sum of the whole containers each lacks for `L + buffer_days + target_days` days at `q_k`, its need minus its quantity where positive, rounded up, times its container size, minus the usable bulk, at least zero, in the bulk unit rounded up to a whole mg or µmol, and, when the bulk unit is µmol, also in mg, the unrounded amount converted and rounded up to a whole mg; and for each item that does not convert, the whole containers it lacks for that time, rounded up, as a count of its own size. Figures that rest on the quarterly model of one of its items are marked `grob`. Each figure names the parameters it used. An article without a forecast shows `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`).

#### Scenario: Article figures
- **WHEN** on 2026-11-04 with the default parameters the page of the article whose only item, of 1 mg, has 10 containers, `m` 9, `v` 9, no bulk and a substance without molar mass is requested
- **THEN** it shows the runway 60 days, the synthesis time 21 days by default, the slack 11 days, the latest start 2026-11-15, the priority high, and 42 mg for a new synthesis, all marked `grob`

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

### Requirement: Batches of orders
A batch made by a run of an order (end-product-inventory "Batches") SHALL belong to that order, and to no other. The order page lists, with each run, the batches it made, and the batch page links the run's order; each run of a planned or running order offers to record a batch it made, as `task-tracker` and `end-product-inventory` state.

#### Scenario: A batch from an order's step
- **WHEN** a signed-in user opens the batch form of the run of the last stage of a running order of `(E)-Cinnamic acid`, and saves the form with the number `KL0412` and the amount `2` g
- **THEN** a batch `KL0412` of `(E)-Cinnamic acid`, made in the lab by that run, exists with its flask holding `2` g, and the order's page and the batch's page link to each other

#### Scenario: A batch without a run
- **WHEN** a signed-in user records a made batch of `(E)-Cinnamic acid` without a run while an order of `(E)-Cinnamic acid` is running
- **THEN** neither the order's page nor the batch's page links the other

