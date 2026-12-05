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
- **WHEN** on 2026-11-04 an item has one delivery of 10 containers to `AK Weber` in each of the eight quarters from the fourth of 2024 to the third of 2026 and no entered values
- **THEN** the order model applies with `λ` 8/730 per day and every order of size 10

#### Scenario: Own use completes the order model
- **WHEN** on 2026-11-04 an item has no entered values, a delivery of 10 containers to `AK Weber` in each of the five quarters from the second of 2025 to the second of 2026, and a delivery for own use of 10 in the third quarter of 2026
- **THEN** the order model applies, with six orders, and without the delivery for own use the quarterly model would apply

#### Scenario: One handout of two batches is one order
- **WHEN** on 2026-11-04 an item has, on 2026-08-01, deliveries of 2 containers of `KL0412` and 1 of `KL0413` to `Produktion`, and on 2026-09-01 one of 2 to `Produktion`
- **THEN** its forecast counts two orders, of sizes 3 and 2, and its rhythm has two deliveries in the past year and no usual interval

#### Scenario: Entered values leave too few orders
- **WHEN** an item has entered values up to the second quarter of 2026 and two deliveries to `AK Weber` on different days in the third
- **THEN** the quarterly model applies and its figures are marked `grob`

#### Scenario: Rising demand in the quarterly model
- **WHEN** on 2026-11-04 an item's twelve last complete quarters hold entered values of 4 each for the first eight and 12 each for the last four
- **THEN** `m` is 12 and `v` is 15.52 to two places

#### Scenario: A dormant size plans nothing
- **WHEN** on 2026-11-04 with the default parameters an article has an item of 1 mg with 10 containers and twelve quarters of 9 in the quarterly model, and an item of 5 mg with 0 containers, the same history and the `status` `discontinued`
- **THEN** the article's runway and slack are those of the first item alone, 60 and 11 days, and the second item has no runway on hand

### Requirement: Item forecast
An item's forecast, shown on the item page, SHALL hold for an item with demand: its model, with `λ`, the number of orders and their median and largest size, or `m`, `v` and the number of quarters, marked `grob`; its runway on hand; and its delivery rhythm: the last delivery's date, the number of orders (Demand models) in the past 365 days, and, given at least three orders in the past 730 days, the median number of days between their consecutive dates, rounded half up to a whole day, and the next delivery expected that many days after the last. Reversed deliveries and the lines of reversed historical notes do not count. Each figure names the parameters it used. A dormant item shows `Ruhend, keine Prognose.` (`Dormant, no forecast.`), and every other item without demand `Kein Verbrauch, keine Prognose.` (`No consumption, no forecast.`). The figures of the item's article are on the article's page (Article forecast).

#### Scenario: Forecast figures
- **WHEN** on 2026-11-04 with the default parameters the page of the 1 mg item with 10 containers, `m` 9, `v` 9, no bulk and a substance without molar mass is requested
- **THEN** it shows the quarterly model with `m` 9 and `v` 9 and the runway on hand 60 days, marked `grob`, and no slack, latest start or priority

#### Scenario: Delivery rhythm
- **WHEN** on 2026-11-04 an item has deliveries to `AK Weber` dated 2026-06-01, 2026-07-01, 2026-08-31 and 2026-10-01
- **THEN** the page shows the last delivery 2026-10-01, four deliveries in the past year, a usual interval of 31 days and the next delivery expected on 2026-11-01

#### Scenario: Own use is an order
- **WHEN** on 2026-11-04 an item has deliveries dated 2026-06-01 and 2026-08-31 to `AK Weber`, one dated 2026-10-01 for own use, and two dated 2026-07-01, one to `AK Weber` of two batches and one to `Produktion`
- **THEN** its forecast counts five orders, one of them the delivery for own use and the two batches of 2026-07-01 to `AK Weber` one order, and its last delivery is 2026-10-01
