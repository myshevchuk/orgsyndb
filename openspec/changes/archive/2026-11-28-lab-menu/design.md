# Design: Lab menu

## Context

Each list template renders `c-list-heading` (a visible `h1` with a
count and actions), then on inventory lists `inventory/tabs.html`
(`nav.section-tabs`: Endprodukte, Zwischenprodukte, Handelschemikalien,
Chargen, Alle Gefäße), then `c-filter-bar` holding, on the end product
lists, `inventory/layers.html` (Gebinde, Bulk, Lieferungen with
counts), the search, `c-filter-select` controls (a `label` holding a
prefix `span` and a `select`, so a click on the prefix only focuses the
select) and the layout picker. The task list adds `#task-counts` above
its table, the item list `#list-summary`. The table's top edge sits at
87 to 128 px at 1650 px.

The owner's choices of 2026-11-28 come from the mockups of direction 3
in the owner's workspace (`lab-menu/d3-*.png`), amended: square count
badges (style B of `count-badges.png`), not pills; one header row height
across main tables; the item list's extra filters inline and `box`
gone. Specs fix no layout (owner, 2026-11-22): band heights, the equal
table start and the badge style live here and in the tests.

## Decisions

### 1. Navigation by workflow

`site/hugo.toml`'s menu `main`, with new interface strings in
`site/i18n/{de,en}.toml`:

| Group | Entry | `url` | `params.paths` |
|---|---|---|---|
| `Labor` | `Übersicht` | `/lab/` | — |
| | `Synthese` (`Synthesis`) | `/lab/planning/` | `/lab/planning/`, `/lab/tasks/` |
| `Bestand` (`Stock`) | `Endprodukte` (`End products`) | `/lab/inventory/end-products/` | `/lab/inventory/end-products/`, `/lab/inventory/deliveries/`, `/lab/inventory/items/` |
| | `Laborlager` (`Lab stock`) | `/lab/inventory/intermediates/` | `/lab/inventory/intermediates/`, `/lab/inventory/chemicals/`, `/lab/inventory/batches/`, `/lab/inventory/vessels/` |
| | `Substanzen` | `/lab/registry/` | `/lab/registry/substances/` |
| `Sammlung`, `Stammdaten` | unchanged | | |

The entries `Bestand`, `Planung`, `Aufgaben` and the group `Chemikalien`
go, with their strings where nothing else uses them. `/lab/inventory/`
keeps redirecting to the item list.

### 2. The menu band

A cotton `c-menu-band` opens every main list's `main`:

```
div.menu-band
  h1.visually-hidden            the list's heading (unchanged text)
  div.menu-band__top            fixed height
    nav.menu-tabs[aria-label=<section>]
      a[aria-current=page] Label <span.menu-count>n</span>  …
    div.menu-band__summary      #list-summary / #task-counts / counts
    div.menu-band__actions      primary actions as buttons
  div.menu-band__tools          fixed height: the filter form (c-filter-bar)
                                with the search first where the list has
                                one, then the filters, and the layout
                                picker at the end
```

- Tabs per section: Synthese `Planung`, `Aufgaben`; Endprodukte the
  three layers (End product layers); Laborlager `Zwischenprodukte`,
  `Handelschemikalien`, `Chargen`, `Alle Gefäße`; Substanzen
  `Substanzen` alone. Each tab carries the count of what its list shows
  without filters (the layers' counts as specified; substances listed;
  batches; open vessels; tasks the default filter lists; articles the
  planning list lists by default), in a square badge with a hairline
  border, the current tab's in the link colour. A badge is the list's
  unfiltered total and stays as filters change; the summary
  (`#list-summary`, `#task-counts`, the category lists' substances and
  vessels, `#planning-count`) keeps reporting what the filters admit,
  and keeps its id for the live updates. The live counts that today
  follow the heading (`#item-count`, `#note-count`, `#substance-count`)
  become the summary's.
- The `h1` keeps each list's heading text (`Endprodukte` on the three
  layers, otherwise the list's own name), hidden on screen with
  `visually-hidden`, so Back links and screen readers keep it.
- Both rows have fixed heights from 900 px up (about 2.75rem each) and
  do not wrap there; the search field is about 21rem wide. Below 900 px
  they may wrap.
- Primary actions look like buttons (class `lab-button`, the first
  filled), whatever their element: `Neuer Artikel` (a link) and
  `Lieferschein mit Auswahl` (the submit button of the selection form,
  unchanged), `Neue Charge`, `Wareneingang`, `Neue Substanz`, and the
  task list's `Neue Aufgabe`.
- Planning and the vessel list have no search; the band shows none
  there and adds none.
- `tabs.html`, `layers.html`, `c-list-heading` (where no page uses it
  any more), the lists' visible headings and their CSS go.

### 3. Filters as single controls

`c-filter-select` renders one bordered control: the filter's name in
muted text, a hairline, the chosen value in bold and a chevron. The
native `select` covers the whole control, transparent, so any click
opens it and keyboard and screen readers use the real control, named by
the filter's name. Check boxes (`Nur Kolben`, `Nur versiegelt`, `Älter
als 1 J`, `Alle Artikel`) become chips whose whole surface toggles. The
stock-status menu button takes the same name|value look. A filter set
away from its default shows its value in the link colour.

The item list shows `Gebinde` and `Fach` inline in `#filters` after
`Kategorie` and `Bestandsstatus`, so the form's own `change` trigger
covers them; `Weitere Filter`, its popover `#more-filters`, the extra
`change from:` triggers and the `box` filter go (view, template, live
targets); the `Box` column and its sort stay. The generic popover
controller in `lab.js` stays.

### 4. One header height

Every `.main-table thead th` has the height of two header lines, its
text at the bottom, so tables with one-line headers start their rows at
the same height as the item list with its two-line headers.

## Rejected

- Direction 1 (sidebar unchanged, section tabs kept as a second tab
  row) and direction 2 (labelled band, about 15 px taller): the owner
  chose direction 3.
- Pill badges: the owner prefers square ones.
- Visible headings above the band: they cost a row and repeat the tab.

## Risks

- The Planung badge on the task list needs forecasts of articles no
  active task matches. It reuses the request's `Plan` (which caches
  forecasts by article) and counts with the planning list's own
  eligibility rule, without building rows. If it slows the task list by
  more than a fifth on the demo data, the Synthese tabs carry no
  counts.
- Narrow windows: the band wraps below 900 px; the fixed heights apply
  from 900 px only.
