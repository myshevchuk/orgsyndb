## Why

Since open deliveries, end products leave in two steps: each handout is
booked as an open delivery to its recipient when it happens, and the
weekly delivery note collects a recipient's open deliveries afterwards.
The item list's selection still leads straight to a new delivery note,
`Lieferschein mit Auswahl`, which skips the first step and invites
booking a handout as a note. The owner wants the selection to start the
handout instead.

## What Changes

- The item list's selection form requests the open-delivery form with
  the ticked items in its first rows, and its button reads
  `Auswahl abgeben` (`Deliver selection`).
- The new delivery note form keeps its `?item=` prefill, which the item
  page's `Abgabe buchen` uses.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: the item list's selection form.

## Impact

- `webapp/inventory/templates/inventory/item_list.html`, the German
  translation, tests of the item list, and the README's passage on
  booking several items.
