## 1. Tests

- [ ] 1.1 Delivery layers and end product layers: tab labels, counts,
      order and current marks; the navigation's `Lieferungen` link and
      its section; the delivery list without its summary link
- [ ] 1.2 Open-delivery list: one widget per recipient with its count
      and `Lieferschein erstellen`, `Abgabe buchen` as primary button,
      the empty text
- [ ] 1.3 Notebook list as a main list: columns, sorting, `q` and
      `owner`, selection, details endpoint (HTMX pane, redirect, 404),
      view cookie, a new notebook selected after saving
- [ ] 1.4 Maintenance list as a main list: `q` and `recipient`,
      sorting, details endpoint (pane, redirect, 404 for a current
      note), table and pane links with `?from=maintenance`
- [ ] 1.5 Main lists: `Zurücksetzen` only under a filter, the empty
      row with and without a filter on every main list, the planning
      list's filter text
- [ ] 1.6 Back links: tab labels for article and delivery note, the
      notebook's `selected`, the historical note's way back to
      `Wartung`, German and English
- [ ] 1.7 Cross-links: order page to `/planning/?selected=…` (with
      `all=1` when needed, the article page without a forecast),
      `Bulk prüfen` to the bulk list searched, the substance's
      inventory group to `/registry/?group=<id>`
- [ ] 1.8 Browser: `Auswahl abgeben` counts, disables at zero, keeps
      ticks across filters and both reset links, delivers hidden
      ticks, stops at 50, clears on reload

## 2. Deliveries section

- [ ] 2.1 Delivery layers section and navigation link; end products
      down to three layers
- [ ] 2.2 Delivery list headed `Lieferungen`, summary link removed
- [ ] 2.3 Open-delivery list on the lab frame with a widget per
      recipient

## 3. Notebook and maintenance lists

- [ ] 3.1 Notebook list as a main list with its details endpoint
- [ ] 3.2 Maintenance section and historical note list with its
      details endpoint; note page's `from=maintenance` back link

## 4. Main list ergonomics

- [ ] 4.1 Shared reset link and empty row on every main list
- [ ] 4.2 Item list selection kept across in-place updates, counted
      and disabled at zero

## 5. Links and labels

- [ ] 5.1 Back-link texts (article, delivery note, notebook)
- [ ] 5.2 Order page, planning list and substance page cross-links
- [ ] 5.3 German and English translations compiled

## 6. Close

- [ ] 6.1 Area and browser tests green
- [ ] 6.2 README's description of the end products, deliveries,
      notebooks and maintenance brought in line
- [ ] 6.3 Review, relay record, archive
