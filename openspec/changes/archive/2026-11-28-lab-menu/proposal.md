## Why

The lab's list pages each stack their own heading, section tabs, view
tabs, counts, actions and filters, so the main table starts at a
different height on every view (87 to 128 px at 1650 px) and the page
jumps when switching. Filter labels look clickable but are not, the
search field is short, and actions are links on some lists and buttons
on others. On 2026-11-28 the owner chose direction 3 of the Labor menu
mockups: a navigation grouped by workflow and one fixed menu band above
every list.

## What Changes

- The navigation regroups the lab: `Labor` holds `Übersicht` and
  `Synthese` (planning and tasks); a new group `Bestand` holds
  `Endprodukte` (items, bulk, deliveries), `Laborlager` (intermediates,
  commercial chemicals, batches, vessels) and `Substanzen`. The group
  `Chemikalien` and the entries `Bestand`, `Planung` and `Aufgaben` go.
- Every main list shows one menu band of two fixed rows: the section's
  tabs with their counts, which double as the page's heading, the list's
  summary and its primary actions; then a wide search field, the
  filters and the layout picker. The list's `h1` stays for assistive
  technology and is hidden on screen. The main table starts at the same
  height on every list.
- Each filter is one control whose whole surface opens it, its name and
  value inside it.
- The item list shows its container and compartment filters inline and
  drops the `box` filter; `Weitere Filter` goes.
- Every main table's header row is two lines high.
- Spec clauses that fix layout the band replaces go: counts following
  a list heading, the section tab of the end product layers, and the
  equal `h1` font size across pages.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: "Item list" loses the count after its
  heading and the `box` filter; "End product layers" loses the section
  tab; "Lists by substance" loses the counts after its headings; "Live
  inventory lists" loses `box` and the more-filters popover; "Batch
  list" loses the inventory section tabs.
- `lab-registry`: "Registry pages" loses the count after its heading.
- `production-planning`: "Planning list" loses the count after its
  heading.
- `site-theme`: "Navigation" no longer fixes the `h1` font size or
  where `main` begins, since the band runs from the sidebar to the
  window's edge on list pages.

## Impact

- `site/hugo.toml`, `site/i18n/de.toml`, `site/i18n/en.toml`.
- Cotton components in `webapp/orgsyndb_web/templates/cotton/` (a menu
  band, the filter controls; `list_heading.html` where unused),
  `inventory/templates/inventory/tabs.html` and `layers.html`, the ten
  list templates, the list views that build tabs and counts,
  `inventory/views/items.py` for `box`, `lab.css`, `lab.js` where the
  more-filters popover is wired, German catalogues.
- Tests of the lists, navigation, theme and script; `README.md`.
- Not affected: tables, split panes, details, record pages, forms.
