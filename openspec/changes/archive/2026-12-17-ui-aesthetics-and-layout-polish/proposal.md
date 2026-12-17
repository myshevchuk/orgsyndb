## Why

On the desktop screens the lab uses, at 1650 px and wider, several
pages read worse than they should. The consumption heat runs through
red, the colour the lab keeps for low stock and errors, so a busy item
looks alarming. Formulas show their counts inline (`C9H8O2`). The
substance list spends a column on short names that most substances
lack. The order list truncates its priority marks and headers, and the
planning list hides the article number inside the name, where it
cannot be sorted. Record headers look like a tab line, procedure pages
repeat their key in a pill beside the same key, and an item's back
link repeats the item's own heading. The item forecast shows bare `m`
and `v`. The details panes of the main lists have a fixed share that
users cannot change, and widgets are cut off mid-row where a pane
scrolls. The order page's `Planung` tile runs to six lines and
stretches its neighbours to match.

The owner chose among two sets of mock-ups on 2026-12-16; this change
builds those choices.

## What Changes

- The consumption heat runs from a pale to a deep blue in both colour
  schemes, keeping its contrast of at least 4.5:1.
- Formulas on the registry's pages and the substance details show
  their counts as subscripts; the formula column still sorts by plain
  text.
- **BREAKING** The substance list drops `Kurzname`; a short name
  follows the substance's name as ` · <short name>`.
- **BREAKING** The order list drops `Bericht` and `QC-Liste`; the
  other columns get the room to show priority marks, `Fortschritt` and
  state without truncation.
- **BREAKING** The planning list gains the column `Artikelnr.`, which
  sorts by article number; `Artikel` keeps the name alone and stays
  narrow.
- **BREAKING** An item's back link reads `Artikel <number>`, or
  `Artikel` for an article without one.
- The item forecast labels its figures: `Mittel`, `Varianz` and
  `Basis` for the quarterly model, `Rate`, `Ereignisse`, `Median` and
  `Max.` for the demand-event model, as a strip of figures.
- The order page's `Planung` tile shrinks to four lines: the slack,
  its calculation from runway, buffer and synthesis time, the latest
  start, and the order's own slack. The summary tiles share one height.
- In the details view of a main list, a handle between the table and
  the details moves the boundary, by pointer or keyboard; the share is
  remembered per list in a cookie and restored by a double click.
  The details pane scrolls as one, so its widgets are no longer cut
  off mid-row.
- Look only, without spec change: record headers lose the underline
  and take a typographic scale; the procedure page drops the key pill
  beside its heading; the substance page drops the `ID` row its
  widget's title bar already shows; `Nächste Synthesen` on the
  overview shows priority and order state as the badges of the
  planning and order lists.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: Consumption heat turns blue; the Item page's
  back link reads `Artikel <number>`.
- `web-app`: Back links name the item's article as `Artikel <number>`;
  Main lists change the planning, order and substance lists' columns
  and add the movable, remembered split share.
- `lab-registry`: Registry pages drop `Kurzname`, show short names
  after the name, and write formulas with subscripts.
- `production-planning`: Item forecast labels its figures; Planning
  list gains `Artikelnr.`.
- `task-tracker`: Order list drops `Bericht` and `QC-Liste`; Order page
  writes the planning facts as a calculation.

## Impact

- `src/orgsyndb_web/static/lab.css`, `lab.js`, the `split` and
  `record-band` components and `src/orgsyndb_web/lists.py`
- the list views and templates of `registry`, `planning` and `tasks`;
  `planning/item_forecast.html`, `tasks/outline.html`,
  `inventory/item_page.html`, `collection/procedure.html`,
  `registry/substance.html`, `overview/overview.html`
- a formula filter in the registry's template tags
- `django.po`/`django.mo` of the touched apps
- `README.md` where it describes these pages
- Tests of the inventory colours and table, registry pages and lists,
  planning list, order list and page, item page, back links, main
  lists, and a browser test of the split handle
