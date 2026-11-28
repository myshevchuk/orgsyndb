## 1. Tests (red-first)

- [x] 1.1 Navigation (`tests/test_theme_integration.py`,
  `tests/test_localization_integration.py`, `tests/test_theme_static.py`,
  `webapp/tests/test_shell.py`): the menu holds the groups and entries
  of design decision 1; each list and record page marks its section,
  task records included, tested by route rather than through the menu's
  entries; no `h1` font-size check remains.
- [x] 1.2 Menu band (`test_main_lists.py`, `main_lists_support.py`): on
  each of the ten lists one `div.menu-band` before the split, holding a
  hidden `h1` with the list's heading, `nav.menu-tabs` with the
  section's tabs in order, each with its count and the current one
  marked, the summary, the primary actions with class `lab-button`, and
  the filter form with the search first where the list has one and the
  layout picker last; a filter changes the summary but not the badges;
  no `nav.section-tabs`, `nav.lab-layers` or visible list heading
  remains. Update `test_inventory_lists.py` and `test_inventory_bulk.py`
  (tabs and layers), `test_inventory_categories.py`,
  `test_registry_pages.py` and `test_planning_list.py` (headings and
  counts).
- [x] 1.3 Specs: the changed scenarios of "Item list", "End product
  layers", "Lists by substance", "Live inventory lists", "Batch list",
  "Registry pages" and "Planning list" (their test files under
  `webapp/tests/`).
- [x] 1.4 Filters: each `c-filter-select` is one control whose `select`
  is named by the filter; the item list has inline `container` and
  `compartment` selects, no `box` select, no `Weitere Filter` popover,
  and ignores `box` (`test_inventory_locations.py`,
  `test_inventory_table.py`, `test_inventory_live_lists.py`,
  `test_stimulus_controllers.py`).
- [x] 1.5 Styles (`test_inventory_table.py`, `test_widgets_print.py`):
  main-table header cells share one height; the band rows have fixed
  heights from 900 px; the count badge has no pill radius; the removed
  classes are gone from `lab.css`.

## 2. Navigation

- [x] 2.1 `site/hugo.toml` and `site/i18n/{de,en}.toml`.

## 3. Band and filters

- [x] 3.1 `c-menu-band`, tab building with counts in the views.
- [x] 3.2 The ten list templates on the band; the summaries and
  actions moved; `tabs.html`, `layers.html` and unused headings gone.
- [x] 3.3 `c-filter-select` and the chips; the stock-status button;
  the item list's inline filters and the `box` removal.
- [x] 3.4 `lab.css` (band, badges, filters, header height); the
  item template's more-filters wiring gone.
- [x] 3.5 German catalogues.

## 4. Documents

- [x] 4.1 `README.md` (via `codex-docs`): navigation, the menu band, the
  filters, the item list's filters.

## 5. Verification

- [x] 5.1 Area tests serially.
- [ ] 5.2 On the demo data at 1650×1050 and 1920×1080, signed in and
  not: the main table's top edge at the same y on all ten lists; no
  horizontal scroll; dark mode; the task list's response time with and
  without the Planung badge (design, Risks).
