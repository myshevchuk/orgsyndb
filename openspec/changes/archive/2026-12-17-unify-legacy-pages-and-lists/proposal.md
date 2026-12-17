## Why

Three pages of the lab still look like an older application: the
open-delivery list, the lab notebooks and the maintenance page have no
menu band, use text links where every other list has buttons, and
cannot be searched, filtered, sorted or previewed. Open deliveries, the
handouts waiting for a delivery note, are reached only by a small link
in the delivery list's summary, so they are easy to forget.

The main lists also behave unevenly. Only the item list offers a way
back from a filter, and most lists show a blank table when nothing
matches. The item list's `Auswahl abgeben` neither counts the ticked
items nor refuses an empty selection, and filtering the list loses the
ticks. A few links drop the context they could carry: an order's
article links to the planning list without selecting it, `Bulk prüfen`
opens every vessel, and a substance's inventory group opens the
vocabulary rather than the substances filed under it.

The owner chose among two sets of mock-ups on 2026-12-17; this change
builds those choices.

## What Changes

- **BREAKING** The delivery list and the open-delivery list leave the
  end products and form a section of their own, `Lieferungen`
  (`Deliveries`), with two tabs: `Offene Abgaben` (`Open deliveries`),
  counting the open deliveries, and `Lieferscheine` (`Delivery notes`),
  counting the notes, in this order. The end products keep `Gebinde`,
  `Bulk` and `Artikel`. The delivery list no longer links to the open
  deliveries from its summary.
- **BREAKING** The open-delivery list shows each recipient's deliveries
  in a widget of its own, headed by the recipient and its count, with
  `Lieferschein erstellen` as a button; `Abgabe buchen` is the
  section's primary button.
- **BREAKING** The notebook list becomes a main list: search, an owner
  filter, sortable columns, the table and details views, and a details
  pane showing the chosen notebook and its entries.
- **BREAKING** The maintenance page becomes the section `Wartung` with
  one tab, `Historische Lieferscheine` (`Historical delivery notes`), a
  main list of the historical delivery notes with search, a recipient
  filter, sortable columns and a details pane. Later maintenance areas
  add tabs.
- Every main list offers `Zurücksetzen` (`Reset`) in its summary while
  a filter is in force, and shows one row in place of an empty table:
  `Keine Treffer für diesen Filter` with a link `Filter zurücksetzen`
  while a filter is in force, else its own empty text or `Keine
  Einträge`.
- The item list's `Auswahl abgeben` counts the ticked items, `Auswahl
  abgeben (<n>)`, and is disabled while none is ticked. A ticked item
  stays ticked, and is delivered with the others, while a filter hides
  it; a page load starts with none ticked.
- **BREAKING** Back links name the tab of the list they lead to: an
  article's reads `Artikel`, a delivery note's `Lieferscheine`, a
  notebook's leads to the notebook list with the notebook selected. A
  historical delivery note opened from `Wartung` leads back there.
- **BREAKING** An order's article number links to the planning list
  with that article selected; `Bulk prüfen` opens the bulk list
  searched for the article's number; a substance's inventory group
  links to the substance list filtered by that group.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: the end-product layers, the delivery
  layers, the delivery list, the open-delivery list and the item list's
  selection.
- `web-app`: back links, main lists (two new lists, the reset link,
  the empty row) and the maintenance page.
- `lab-journal`: the notebook list as a main list.
- `task-tracker`: the order page's article link.
- `production-planning`: the `Bulk prüfen` link.
- `lab-registry`: the substance page's inventory group link.

## Impact

- Templates of the open-delivery list, delivery list, notebook list,
  notebook and delivery note pages, maintenance page, article page,
  order page, planning list, substance page and every main list's empty
  row and summary; `lab.css` and `lab.js` for the empty row and the
  item list's selection.
- Views and URLs: the delivery section, details endpoints for
  notebooks (`/journal/<code>/detail/`) and historical notes
  (`/maintenance/<id>/detail/`), the navigation's new `Lieferungen`
  link.
- German and English translations of the new labels.
- No model or schema change.
