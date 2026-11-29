## Why

The lab hands end products out as they are asked for, writes the
handout down, and prepares one delivery note a week for what went out.
The inventory books a delivery only through a delivery note, so either a
note is written per handout or the stock stays too high until the
weekly note is booked. The demo data set mirrors the first habit: one
note for every day with an order, which is not how the lab works.

## What Changes

- New: an open delivery (`Abgabe ohne Lieferschein`), a delivery
  movement booked at once from an item's batch, lowering its stock, with
  no delivery note yet. A form books one or more of them, with the rows
  the new delivery note form offers.
- New: a list of the open deliveries, `/lab/inventory/deliveries/open/`,
  linked from the delivery list with their number.
- New: a form that makes a current delivery note from open deliveries,
  one line per item and batch of those chosen, all of them chosen by
  default. The note books no movement; the deliveries it collects name
  it from then on and keep their own dates.
- A delivery counts as consumption once a note collects it, dated as
  that note, as every delivery line does today.
- A line of a current note can now hold several deliveries; it shows as
  reversed when all of them are and partly reversed when some are, and
  counts the containers of those not reversed.
- The item page links `Ohne Lieferschein abgeben` beside `Abgabe
  buchen`, and its ledger shows `offen` for an open delivery.
- Demo data: every delivery from the opening day on is booked as an
  open delivery on its day, and one current note each Friday collects
  the deliveries made since the note before. Historical notes are weekly
  too, each dated a Friday. At most one note falls in a calendar week,
  apart from the reversed copy of a historical note. The data set ends
  with open deliveries made since the last Friday.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: open deliveries and their collection into a
  delivery note; item movements, delivery notes, consumption, stock by
  batch, the delivery list and the item page follow.
- `lab-demo`: weekly delivery notes collecting open deliveries.

## Impact

- `webapp/inventory/`: bookings, models (no schema change expected: a
  delivery's `delivery_note` is already nullable), figures, views,
  forms, templates, URLs, translations.
- `webapp/demo/`: the timeline of deliveries and notes, and the seed
  changes that book them.
- Planning and the overview read delivery lines and are unchanged; with
  weekly notes the demo's planning sees fewer, larger orders.
