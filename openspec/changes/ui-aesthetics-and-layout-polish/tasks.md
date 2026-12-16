## 1. Tests

- [ ] 1.1 Heat: every heat keeps 4.5:1 in both schemes with the new
      values (`test_inventory_colours.py`)
- [ ] 1.2 Registry: no `Kurzname` column; ` · <short name>` after the
      name; formulas with `sub`; formula cells' `data-sort` plain;
      `sort=formula` by plain text; the substance page and details use
      `sub`; `formula_html` unit cases, `2H2O` and brackets among them
      (`test_registry_pages.py`, the registry list tests)
- [ ] 1.3 Planning list: `Artikelnr.` column, `sort=number`, `Artikel`
      holds the name alone (`test_planning_list.py`)
- [ ] 1.4 Order list: no `report`/`qc` columns or sort keys
      (`test_order_list.py`, main-list column tests)
- [ ] 1.5 Item page and back links: `Artikel <number>`, `Artikel` alone,
      English `Article <number>` (`test_inventory_*`, back-link tests)
- [ ] 1.6 Item forecast labels `Mittel`, `Varianz`, `Basis`, `Rate`,
      `Ereignisse`, `Median`, `Max.` (planning/item page tests)
- [ ] 1.7 Order page `Planung` tile: calculation, `Start bis`,
      `Auftrag` (order page tests)
- [ ] 1.8 Share cookie: valid share rendered, out-of-range and junk
      ignored (main-list tests); browser test dragging the handle,
      reload, double click (`test_browser_*`)

## 2. Implementation

- [ ] 2.1 Heat variables in `lab.css`
- [ ] 2.2 `formula_html` filter; registry list, substance page and
      details; drop `Kurzname` and its sort column
- [ ] 2.3 Planning `number` column; order list without `report`/`qc`;
      rebalanced colgroups
- [ ] 2.4 Item back link text; record-band heading; procedure key pill;
      substance `ID` row; overview badges
- [ ] 2.5 Forecast strip in `item_forecast.html`
- [ ] 2.6 `Planung` tile and equal tile heights in `tasks/outline.html`
- [ ] 2.7 Split handle, share cookie helper and script; pane scrolling
- [ ] 2.8 German translations of new strings; compile catalogues

## 3. Close

- [ ] 3.1 README where it describes these pages
- [ ] 3.2 Area tests and affected browser tests pass; screenshots at
      1680×1050 in light and dark
