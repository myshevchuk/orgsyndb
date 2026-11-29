## MODIFIED Requirements
### Requirement: Demand models
An item's demand SHALL be described by one of two models, estimated from its history window: the last `history_quarters` complete quarters, leaving out quarters before the item's first quarter with data. An item whose history window is empty or holds no use has no demand and no forecast, and so has an item whose level is `dormant` or `undelivered` (end-product-inventory "Stock levels"), whatever its history. Orders are the item's deliveries that count for planning: its deliveries that are not reversed, whether a delivery note names them or not and those for own use among them (end-product-inventory "Open deliveries"), and the lines of its historical notes that are not reversed. An order is either the containers of the item's deliveries made on one day to one recipient, dated that day, its count their sum, or the containers of the item's lines on one historical note, dated as the note; two historical notes are two orders whatever their dates and recipients. A quarter's total, its use, is its entered consumption value, zero when there is none, plus the counts of its orders.

The order window is the latest quarters of the history window back to the latest quarter with an entered consumption value, not including it, or the whole history window when none has one. When it holds at least `min_orders` orders, the **order model** applies:

- the order rate `λ`, per day, is the larger of the number of orders in the order window divided by its calendar days and the number in its latest four quarters, or all of them when it has fewer, divided by their calendar days;
- the order size follows the empirical distribution of the counts of the orders in the order window;
- the demand over `H` days is compound Poisson: a Poisson number of orders with mean `λH`, each of a size drawn independently from that distribution;
- the need for `H` days at a certainty `q` is the smallest whole number `n` with `P(demand ≤ n) ≥ q`.

Otherwise the **quarterly model** applies, and every figure it gives is marked `grob` (`rough`):

- `m` is the larger of the mean total of the history window's quarters and that of its latest four quarters, or all of them when it has fewer;
- `v` is the larger of the sample variance of the history window's quarters, zero for one quarter, and `m`;
- per day, `μ = m / 91.3125` and `σ = √(v / 91.3125)`;
- the need for `H` days at a certainty `q` is `μH + z_q σ√H`, `z_q` being `statistics.NormalDist().inv_cdf(q)`.

The demand per year shows as `365.25 λ` times the mean order size, or as `4m`.

#### Scenario: Order model
- **WHEN** on 2026-11-04 an item has one delivery note of 10 containers in each of the eight quarters from the fourth of 2024 to the third of 2026 and no entered values
- **THEN** the order model applies with `λ` 8/730 per day and every order of size 10

#### Scenario: Own use completes the order model
- **WHEN** on 2026-11-04 an item has no entered values, a delivery of 10 containers to `AK Weber` in each of the five quarters from the second of 2025 to the second of 2026, and a delivery for own use of 10 in the third quarter of 2026
- **THEN** the order model applies, with six orders, and without the delivery for own use the quarterly model would apply

#### Scenario: One handout of two batches is one order
- **WHEN** on 2026-11-04 an item has, on 2026-08-01, deliveries of 2 containers of `KL0412` and 1 of `KL0413` to `Produktion`, and on 2026-09-01 one of 2 to `Produktion`
- **THEN** its forecast counts two orders, of sizes 3 and 2, and its rhythm has two deliveries in the past year and no usual interval

#### Scenario: Entered values leave too few orders
- **WHEN** an item has entered values up to the second quarter of 2026 and two delivery notes in the third
- **THEN** the quarterly model applies and its figures are marked `grob`

#### Scenario: Rising demand in the quarterly model
- **WHEN** on 2026-11-04 an item's twelve last complete quarters hold entered values of 4 each for the first eight and 12 each for the last four
- **THEN** `m` is 12 and `v` is 15.52 to two places

#### Scenario: A dormant size plans nothing
- **WHEN** on 2026-11-04 with the default parameters an article has an item of 1 mg with 10 containers and twelve quarters of 9 in the quarterly model, and an item of 5 mg with 0 containers, the same history and the `status` `discontinued`
- **THEN** the article's runway and slack are those of the first item alone, 60 and 11 days, and the second item has no runway on hand

### Requirement: Item forecast
An item's forecast, shown on the item page, SHALL hold for an item with demand: its model, with `λ`, the number of orders and their median and largest size, or `m`, `v` and the number of quarters, marked `grob`; its runway on hand; and for its article the bulk, runway, synthesis time with its basis, slack, latest start and priority. It shows the amount a new synthesis must yield: for the converting items with demand, the sum of the whole containers each lacks for `L + buffer_days + target_days` days at `q_k`, its need minus its quantity where positive, rounded up, times its container size, minus the usable bulk, at least zero, in the bulk unit rounded up to a whole mg or µmol, and, when the bulk unit is µmol, also in mg, the unrounded amount converted and rounded up to a whole mg; and for each item that does not convert, the whole containers it lacks for that time, rounded up, as a count of its own size. It shows the delivery rhythm: the last delivery's date, the number of orders (Demand models) in the past 365 days, and, given at least three orders in the past 730 days, the median number of days between their consecutive dates, rounded half up to a whole day, and the next delivery expected that many days after the last. Reversed deliveries and the lines of reversed historical notes do not count. Each figure names the parameters it used. A dormant item shows `Ruhend, keine Prognose.` (`Dormant, no forecast.`), and every other item without demand `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`).

#### Scenario: Forecast figures
- **WHEN** on 2026-11-04 with the default parameters the page of the 1 mg item with 10 containers, `m` 9, `v` 9, no bulk and a substance without molar mass is requested
- **THEN** it shows the runway 60 days, the synthesis time 21 days by default, the slack 11 days, the latest start 2026-11-15, the priority high, and 42 mg for a new synthesis, all marked `grob`

#### Scenario: Delivery rhythm
- **WHEN** on 2026-11-04 an item has delivery notes dated 2026-06-01, 2026-07-01, 2026-08-31 and 2026-10-01
- **THEN** the page shows the last delivery 2026-10-01, four deliveries in the past year, a usual interval of 31 days and the next delivery expected on 2026-11-01

#### Scenario: Own use is an order
- **WHEN** on 2026-11-04 an item has deliveries dated 2026-06-01 and 2026-08-31 to `AK Weber`, one dated 2026-10-01 for own use, and two dated 2026-07-01, one to `AK Weber` of two batches and one to `Produktion`
- **THEN** its forecast counts five orders, one of them the delivery for own use and the two batches of 2026-07-01 to `AK Weber` one order, and its last delivery is 2026-10-01

### Requirement: Planning list
`/lab/planning/` SHALL list the articles with a forecast whose priority is high or medium or for which an action is due, and, with `all=1`, every article with a forecast. Its default order is by slack, smallest first, then by article number. It is a main list (web-app "Main lists") under the heading `Planung` (`Planning`). The page also holds the planning parameters.

**The filters.** A filter form above the list holds:

- a choice `Anzeigen` (`Show`), the GET parameter `show`, offering `Alle`, `Priorität hoch`, `Mit Maßnahme` and `Verspätet` (`All`, `High priority`, `With action`, `Late`). `high` lists the rows whose priority is high; `action` those whose `Maßnahmen` holds an action; `late` those whose `Aufgaben` holds a task marked `verspätet`. Without `show`, or with another value, it lists every row.
- a check box `Alle Artikel` (`All articles`), the GET parameter `all=1`.

The form keeps their values and the order in force. It implements live list updates (web-app "Live lists"): it updates `#item-rows` in place with `morph:outerHTML`, and `#planning-count`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#planning-count:morph,#item-head:morph,#item-detail:morph,#filter-selected:morph`. Its column header links update `#item-rows` in place, and out of band `#planning-count:morph,#item-head:morph,#item-detail:morph,#filters:morph`. It uses `hx-get="/lab/planning/"`, `hx-push-url="true"`, `hx-sync="#main:replace"` and the triggers `submit, change target:(select, input[type=checkbox])`. It keeps `method="get"`, `action="/lab/planning/"` and a submit button. Its non-restore HTMX GET responses push `/lab/planning/` with:

- `all=1` when given;
- a valid `show`;
- `sort` and `dir=desc` as web-app "Main lists" states;
- the resolved `selected` article number, omitted when the list is empty.

**The list's table** has the columns `Artikel`, `Reichweite`, `Synthesedauer`, `Spätester Start`, `Priorität`, `Aufgaben` and `Maßnahmen` (`Article`, `Runway`, `Synthesis time`, `Latest start`, `Priority`, `Tasks`, `Actions`), and each row carries `data-item` with its article number.

- `Artikel` holds the article's name, the shown name of its substance, linking to the substance's page, and the article number.
- `Reichweite` holds the runway, marked `grob` when the model is rough; `Synthesedauer` the synthesis time; `Spätester Start` the latest start, or `–`; and `Priorität` the priority. The runway and the synthesis time sort by their days.
- `Aufgaben` lists every matching planned or running task, running first, then by number, with its number linking to it and its state, marked `verspätet` (`late`) when its slack is below zero. It reads `–` when there is none, and sorts by its first task's number.
- `Maßnahmen` gives each action that applies, or reads `–`:
  - `Abfüllen <size>` (`Fill <size>`), for each item whose runway on hand is below `buffer_days` and of whose containers the open vessels of its substance would fill at least one, linking to its filling form;
  - `Bulk prüfen` (`Check bulk`), linking to the vessel list, when an open vessel of the article's substance does not convert;
  - a synthesis, when the priority is high or medium, no matching task is planned or running, and every open vessel of the article's substance converts, since a vessel that does not may hold enough. For each sequence that Starting from stock proposes, it offers `Synthese planen über <ID>` (`Plan synthesis via <ID>`), followed, when the sequence starts at a later step `k`, by ` ab Stufe <k>, <name> vorrätig` (` from step <k>, <name> in stock`), the name of the substance in stock. For a signed-in user it links to `/lab/tasks/new/?substance=<key>&sequence=<ID>&start_step=<k>`, `<key>` the key of the article's substance. When Starting from stock proposes no sequence, it offers `Synthese planen` (`Plan synthesis`), linking for a signed-in user to `/lab/tasks/new/?substance=<key>`.

When the list has no article, `#item-rows` holds a single row whose one cell, spanning the columns, says:

- `Keine Zeile passt zum Filter.` (`No row matches the filter.`) when `show` is in force and the list without it has a row;
- otherwise `Kein Artikel braucht eine Synthese oder eine andere Maßnahme.` (`No article needs a synthesis or another action.`);
- or, with `all=1`, `Kein Artikel hat eine Prognose.` (`No article has a forecast.`).

**The details of an article**, `/lab/planning/<article number>/detail/`, the article number percent-encoded as one path segment, `/` among its characters, show the article's name and number as heading and two parts:

- `Gebinde & Bedarf` (`Containers and demand`): a table with the columns `Gebinde`, `Bestand`, `Reichweite` and `Bedarf/Jahr` (`Container`, `Stock`, `Runway`, `Demand per year`), one row per item in the item list's order. Each row holds the item's size linking to its page; its quantity with its level; its runway on hand, or `–`; and its demand per year in containers, rounded half up to one place, or `–`.
- `Planungsdetails` (`Planning details`), with the priority: a key–value table with these entries:
  - `Substanz` (`Substance`), linking the substance's page with its shown name;
  - `Letzte Lieferung` (`Last delivery`), the latest date of the orders of the article's items (Demand models), or `–`;
  - `Bulk`, the usable bulk in the bulk unit;
  - `Reichweite` (`Runway`), marked `grob` when rough;
  - `Synthesedauer` (`Synthesis time`), with its basis;
  - `Spätester Start` (`Latest start`), or `–`;
  - `Aufgaben` (`Tasks`), each task of the `Aufgaben` column with its expected end, today plus its remaining synthesis time, marked `verspätet` like there, or `–`.

A row requests its article's details with the list's `all` and `show` in force as its query. The endpoint keeps that query in `HX-Replace-Url` and in its redirect without HTMX, so that an article listed only with `all=1` stays selected. An article number that names no article with a forecast answers 404.

**The planning parameters** are the collapsible widget `Planungsparameter` (`Planning parameters`), closed when the page loads. Its note states the parameters in force in short, and its body lists each: the certainty, the buffer, the synthesis time until three syntheses exist, the history in quarters, the orders from which the order model applies, the high and medium priority bands, and the target.

#### Scenario: Actions
- **WHEN** on 2026-11-04 with the default parameters three articles exist, each of one 1 mg item, every item with twelve quarters of 9 in the quarterly model and no tasks: the first with 1 container and a vessel of 20 mg; the second with 10 containers and only a vessel in µmol, its substance without molar mass; the third with 10 containers and no vessel
- **THEN** the first is listed, though its priority is low, with `Abfüllen 1 mg`; the second shows check bulk and not plan synthesis; the third shows plan synthesis linking to the new-task form with its substance's key

#### Scenario: Created task matches its article
- **WHEN** a signed-in user follows an article's plan-synthesis link and saves the form
- **THEN** the article's row lists the new task and no longer offers plan synthesis

#### Scenario: Late synthesis
- **WHEN** a running task's slack is below zero
- **THEN** the row marks the task `verspätet`

#### Scenario: The details follow the selection
- **WHEN** a test client requests `/lab/planning/?all=1&selected=<the second row's article number>`, and then `/lab/planning/?all=1&selected=XX-0000`, which no row has
- **THEN** the first page's second row carries `aria-current="true"`, no other row does, and `#item-detail` shows the second row's article; the second page selects the first row and shows its article

#### Scenario: Containers and demand in one table
- **WHEN** on 2026-11-04 a test client requests the details of an article of two items whose demands per year are 4.25 and 0.5 containers
- **THEN** its table `Gebinde & Bedarf` holds one row per item, in the item list's order, each with its size linking its page, its quantity and level, its runway on hand, and `4,3` and `0,5` under `Bedarf/Jahr` in its own row

#### Scenario: Filters on the server
- **WHEN** with `all=1` the list holds an article of high priority with no action and no late task, one of low priority with an action, and one of high priority with a late task, and a test client requests it with `show=high`, `show=action`, `show=late` and `show=bogus`
- **THEN** the answers list the first and third articles, the second, the third, and all three, and each shows its rows' number as the count

#### Scenario: A filter that matches no row
- **WHEN** the list without `all=1` holds only articles of medium priority with no late task, and a test client requests it with `show=late`, once with `HX-Request: true`
- **THEN** both answers' `#item-rows` hold a single row saying `Keine Zeile passt zum Filter.` and no article, and `#item-detail` holds no article's details

#### Scenario: An article number with reserved characters
- **WHEN** an article `XY 1&2+3#4/5` has a forecast, and a test client requests the list with `all=1` and `selected` naming it, and then its details endpoint with `all=1` and without HTMX headers
- **THEN** its row's `hx-get` names the number percent-encoded with `all=1`, the details show the article, and the redirect leads to `/lab/planning/` with `all=1` and `selected` naming it

#### Scenario: The canonical address
- **WHEN** with `all=1` the list holds an article with a late task, and a test client requests `/lab/planning/?all=1&show=late&sort=priority&dir=desc` and `/lab/planning/?show=bogus&sort=start` with `HX-Request: true`
- **THEN** the first pushes `/lab/planning/?all=1&show=late&sort=priority&dir=desc&selected=<resolved>`, and the second `/lab/planning/?selected=<resolved>`, or `/lab/planning/` when it lists no row

#### Scenario: Parameters closed
- **WHEN** a test client requests the list with the default parameters
- **THEN** the page holds a `details.widget` titled `Planungsparameter` without `open`, whose body states 95 %, 28 days, 21 days, 12 quarters, 6 orders, 14 and 56 days and 365 days

