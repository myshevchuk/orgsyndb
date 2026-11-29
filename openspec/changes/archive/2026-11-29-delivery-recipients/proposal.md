## Why

Open deliveries (change `open-deliveries`) made the handout the moment
end products leave, and the weekly delivery note paperwork that records
them afterwards. Consumption, planning and the overview still count a
delivery only once a note collects it, dated as the note, so a handout
counts up to a week late and one at a quarter's end in the next quarter.
The owner wants consumption exact to the quarter. The recipient is
known at the handout, not when the note is written, and the weekly notes
are made one per recipient. Some handouts are the lab's own use: they
draw the stock down and so matter to planning, but they are not
consumption by a recipient.

## What Changes

- Consumption, planning (orders, rhythm, last delivery) and the overview
  count each delivery on the day it was made, whether a note names it
  or not. Historical notes still count by their date.
- Every open delivery is booked to a recipient, entered with suggestions
  of earlier recipients, or for own use (`Eigener Bedarf`). A delivery's
  recipient is its note's once a note names it.
- The open-delivery list groups the deliveries by recipient, and each
  recipient has its own collection form; a note collects the open
  deliveries of one recipient and takes that recipient. The collection
  form loses its recipient field and its link from the list as a whole.
  **BREAKING** for the collection URL: it now needs `?recipient=`.
- New: deliveries for own use. Booked on the open-delivery form, never
  open and never on a note. Consumption figures (the quarterly table's
  consumption, the means, the chart, the consumption heat, the
  overview) leave them out; a quarter's own use is shown in the item's
  table, and the coverage, the stock level and planning count use,
  consumption plus own use.
- Planning: an order is the containers of an item delivered on one day
  to one recipient, own use included.
- Demo data: every handout has a recipient or is own use; each Friday
  one note per recipient with open deliveries.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: movements carry a recipient and own use;
  consumption by handout date; use, coverage and levels; the item page;
  open deliveries by recipient and own use.
- `production-planning`: orders from deliveries by day and recipient,
  own use included; the rhythm and last delivery from orders.
- `lab-overview`: deliveries counted on their day, own use left out.
- `lab-demo`: recipients on handouts, own use, notes per recipient.

## Impact

- `webapp/inventory/`: a migration adding `Movement.recipient` and
  `Movement.own_use`; bookings, figures, views, forms, templates,
  translations.
- `webapp/planning/plan.py`, `planning/forecast.py` (docstrings),
  `webapp/overview/figures.py` and views: read deliveries instead of
  note lines.
- `webapp/demo/`: recipients and own use in the timeline, notes per
  recipient.
- `webapp/docs/database-schema.html` regenerated; README demo output
  line if the note count changes.
