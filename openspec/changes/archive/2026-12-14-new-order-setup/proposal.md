## Why

Setting up an order is too lax and says too little (owner, 2026-12-13,
order-setup mock-ups A1, B and D). The start step is a free number
that the stock only suggests, so an order can start at a step whose
intermediate is missing. `Ohne Syntheseweg` asks for a count of plain
stages. One date field serves both the planned start and the actual
start, although `started` makes an order running. The forecast's
priority overrides whatever the operator enters, but urgency is the
operator's call, often made on information the application does not
hold.

## What Changes

- The new-order form offers the start step as a list of the chosen
  sequence's steps. Only step 1 and the steps whose preceding
  intermediate is in stock can be chosen. Each such intermediate links
  to its stock and shows its amount and number of batches. The server
  checks the choice again on every save that plans the steps anew.
- `Ohne Syntheseweg` creates the order without stages. The steps total
  leaves the new-order form, and the default tasks `Analytik` and
  `Abfüllen` cannot be ticked there.
- An order gets an optional planned start (`Geplanter Beginn`). The
  new-order form holds it instead of the start date. The edit form
  shows the planned start while the order is planned and the actual
  start afterwards.
- The priority becomes optional. Without one, an order follows the
  forecast, or is `mittel` by default. An entered priority takes
  precedence over the forecast and is marked `manuell`.
- **BREAKING**: an order created without a chosen priority now has
  none, and existing entered priorities override the forecast.

## Capabilities

### New Capabilities

### Modified Capabilities

- `task-tracker`: "Order record" (`priority`, `planned_start`),
  "Order list" (the priority marks), "Order forms" (the start-step
  list, feasible starts, no steps total and no start date in the
  new-order form, planned start, priority choice, default tasks without
  stages), "Order details" (the planned start), "Fixed choices on the
  new-order form" (the start-step list).
- `production-planning`: "Starting from stock" (feasible starts),
  "Matching orders and articles" and "Computed priority on orders"
  (an entered priority takes precedence; `Standard` without either).

## Impact

The `Order` model and a generated migration. Changed code:

- `tasks/forms.py`, the order form templates, and the stock-note
  script in `lab.js`, which the step list replaces;
- `planning/plan.py` (`order_priority`) and `tasks/priority.html`;
- the order data aside and the order details;
- the demo data and the locales.

Affected tests: the order forms, the order list, planning and the
browser tests of the order dialog. The README's sections on orders and
priority change too.
