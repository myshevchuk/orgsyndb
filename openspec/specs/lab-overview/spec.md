# lab-overview Specification

## Purpose
Show how the lab stands at a glance: an overview at `/lab/` of the stock by level, the year's deliveries against the year before, the syntheses due and next, the deliveries per month and the year's lists, and a summary at `/lab/summary/` that the site's home page frames in a lab build.
## Requirements
### Requirement: Overview page
The package `overview` SHALL answer `/lab/` with the page `Labor auf einen Blick` (`Lab at a glance`), readable without signing in, showing its data in widgets (web-app "Widgets"), in this order:

- **Figures**, in this order:
  - `Abgegeben <year>` (`Delivered in <year>`), the current year: the containers delivered from 1 January through today, then `Vorjahr bis <date>: <n>` (`Last year to <date>: <n>`), the containers delivered from 1 January of the year before through `<date>`, the same day a year before, 28 February for 29 February;
  - `Fällige Synthesen` (`Syntheses due`), the number of articles whose forecast's priority is high or medium (production-planning "Slack and priority"), linking to `/lab/planning/`, then, when some planned or running task's slack is below zero, `<n> verspätet` (`<n> late`), the number of those tasks;
  - `Aufgaben` (`Tasks`), `<n> laufend · <m> geplant` (`<n> running · <m> planned`), the numbers of running and planned tasks, linking to `/lab/tasks/`;
  - `Offene Gefäße` (`Open vessels`), the number of vessels, of any substance, holding an amount above zero, linking to `/lab/inventory/vessels/`.
- **`Bestand` (`Inventory`)**: a stock bar, `div.stock-bar`, of one link per level at which items are, in the order of Stock levels (end-product-inventory), each carrying `level-<level>`, linking to `/lab/inventory/end-products/?stock=<level>`, as wide as its share of the items, holding the number of items at that level and titled with the level's name and that number; each of those levels named with its number; and the number of items.
- **`Nächste Synthesen` (`Next syntheses`)**: the five articles with a forecast of the smallest slack, ordered as the planning list orders them, each with its article number, linking to its article's page (end-product-inventory "Article page"); the article's name; the priority; the latest start, or `–`; and the first of the article's planned and running tasks, running first, then by number, its number linking to its page, with its state and the mark `verspätet` when its slack is below zero, or `–`; and a link `Zur Planung` (`To planning`) to `/lab/planning/`. Without a forecast, the text `Keine Prognosen.` (`No forecasts.`) stands in place of the articles.
- **`Abgaben je Monat` (`Deliveries per month`)**: an inline `svg` with a bar per month of the twelve months ending with the current one, oldest first, its height the containers delivered in that month, and beside it a bar `.previous` for the same month a year before, each bar titled `<month> <year>: <n>`, the month as the language names it, and each month labelled below its bars; each bar of a value above 0 shows its value above it, as a `text.chart-value`, and a legend names the bars `Aktuelle 12 Monate` (`Last 12 months`) and `Vorjahresmonat` (`Same month a year before`).
- **The year's lists**, each of at most five rows:
  - `Meistgefragt <year>` (`Most requested in <year>`): the article numbers with the most containers delivered in the current year, most first, then by article number, each linking to its article's page (end-product-inventory "Article page"), with the article's name and the containers;
  - `Empfänger <year>` (`Recipients in <year>`): the recipients of the most containers delivered in the current year, most first, then by recipient regardless of case, deliveries without a recipient left out, each with the containers;
  - `Letzte Lieferscheine` (`Latest delivery notes`), with a link `Alle →` (`All →`) to the delivery list `/lab/inventory/deliveries/` in its title bar: the first five notes of the delivery list (end-product-inventory "Delivery list"), each with its date, its number linking to its page, or `#<id>` linking to it for a note without one, `<id>` the note's database id, its recipient, or `–` for a note without one, and the containers of its lines.

  A list without entries reads `Keine Abgaben.` (`No deliveries.`).

The figures and the stock are the page's summary, which `/lab/summary/` shows alone (Summary for the home page). The containers delivered on a day are those that count as consumption on that day (end-product-inventory "Consumption"): of the deliveries made that day, whether a delivery note names them or not, each to its recipient (end-product-inventory "Item movements"), and of the lines of historical notes dated that day, each to its note's recipient; deliveries for own use are left out. Beyond the page shell's, the page carries no form.

#### Scenario: Stock bar
- **WHEN** the database holds two items at the level ok and one at low, and a test client not signed in requests `/lab/`
- **THEN** the page's stock bar holds the links `level-low` reading 1 and `level-ok` reading 2, in this order, linking to `/lab/inventory/end-products/?stock=low` and `?stock=ok`, and the widget `Bestand` names both levels with their numbers

#### Scenario: Figures and lists
- **WHEN** on 2026-11-07 a note of 2026-03-02 collects a delivery of that day of 3 containers of `CH-0012` to `AK Weber`, a historical note of 2026-10-01 without a recipient records 2 of `CH-0010`, notes of 2025-06-01 and 2025-12-01 collect deliveries of their days of 4 and 5 of `CH-0012`, the delivery of 6 of `CH-0010` collected by a note of 2026-10-02, and of that day, is reversed, one task is running and two are planned, and one vessel is open, and a test client requests `/lab/`
- **THEN** the figures read 5 delivered in 2026, 4 to 07.11.2025, `1 laufend · 2 geplant` and 1 open vessel; the most requested are `CH-0012` with 3 and `CH-0010` with 2; the recipients `AK Weber` with 3 alone; and the latest notes are those of 2026-10-02, 2026-10-01, 2026-03-02, 2025-12-01 and 2025-06-01

#### Scenario: Deliveries per month
- **WHEN** on 2026-11-07 deliveries of 2026-03-02 of 3 containers and of 2025-03-15 of 4, and a test client requests `/lab/`
- **THEN** the `svg` holds twelve bars and twelve bars `.previous`, the first pair titled for December 2025 and December 2024, the bar of March 2026 titled with 3 and the `.previous` bar beside it, for March 2025, with 4, and exactly two `text.chart-value`, reading 3 and 4, each lying wholly inside the drawing

#### Scenario: Next syntheses
- **WHEN** seven articles have a forecast, the one of the smallest slack with a running task whose slack is below zero, and a test client requests `/lab/`
- **THEN** the widget `Nächste Synthesen` lists five articles in the planning list's order, the first naming the task with `verspätet`, and `Fällige Synthesen` counts the articles of high or medium priority with `1 verspätet`

#### Scenario: An empty lab
- **WHEN** the database holds no items, notes, tasks or vessels, and a test client requests `/lab/`
- **THEN** the page answers 200, the stock bar holds no link, the figures read 0, `Keine Prognosen.` stands in the widget `Nächste Synthesen`, the `svg` holds twelve bars and twelve bars `.previous`, all of height 0, no `text.chart-value`, and each of the year's lists reads `Keine Abgaben.`

#### Scenario: Overview in English
- **WHEN** the latest accepted import's language is `en` and a test client requests `/lab/`
- **THEN** the `h1` reads `Lab at a glance` and the widgets are titled `Inventory`, `Next syntheses`, `Deliveries per month` and `Latest delivery notes`, among others

#### Scenario: A note without a number
- **WHEN** the newest delivery note has no number and a test client requests `/lab/`
- **THEN** the first row of `Letzte Lieferscheine` reads `#<id>` with the note's id, linking to `/lab/inventory/deliveries/<id>/`, and the widget's title bar links `Alle →` to `/lab/inventory/deliveries/`

#### Scenario: Deliveries counted on their day
- **WHEN** on 2026-11-07 an open delivery of 2 containers of `CH-0012` to `AK Weber` is dated 2026-09-30 and collected by a note dated 2026-10-02, an open delivery of 1 of `CH-0012` to `Produktion` is dated 2026-11-02, and a delivery for own use of 4 of `CH-0012` is dated 2026-11-03, and a test client requests `/lab/`
- **THEN** the figures read 3 delivered in 2026, the deliveries per month show 2 in September 2026, none in October and 1 in November, `CH-0012` is most requested with 3, and the recipients are `AK Weber` with 2 and `Produktion` with 1

### Requirement: Summary for the home page
`/lab/summary/` SHALL show, readable without signing in, the overview's summary alone: a `section.lab-summary` holding the `h1` `Labor auf einen Blick` (`Lab at a glance`), visually hidden, and the figures and the stock as the overview page shows them, every link opening in the top window. It has no link of its own to `/lab/`: the home page that frames it carries that link. It is a page made to be framed: the web-app Page shell states its shell, without the site's header and with the demo note of a demo database. The site's home page frames it in a build that links the lab (site-theme "Home page").

#### Scenario: Summary
- **WHEN** the database holds two items at the level ok and one at low, one running task and one open vessel, and a test client not signed in requests `/lab/summary/`
- **THEN** the page holds one `section.lab-summary` with the stock bar's links `level-low` and `level-ok`, the four figures, those of syntheses due, tasks and open vessels with their links, no link whose target is `/lab/` itself, and no widget `Nächste Synthesen`, no table and no `svg`

