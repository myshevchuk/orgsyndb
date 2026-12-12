## Context

The sidebar is `GROUPS` in `src/orgsyndb_web/context_processors.py`:
groups of `Link`s, each link with the path prefixes of its section.
Lists carry a tab band (`menu_band`, built by `section()` in
`src/orgsyndb_web/lists.py`): `synthesis()` in `src/planning/views.py`
gives `Planung | Aufgaben`, `lab_stock()` in
`src/inventory/views/common.py` gives `Zwischenprodukte |
Handelschemikalien | Chargen | Alle Gefäße`, and the end-product lists
have their own band. The vocabulary pages (`registry/vocabulary.html`)
have no band. `/maintenance/` is a static page naming one action.

web-app "Navigation" lists every group, label, URL and section prefix,
and the tests in `src/tests/navigation_support.py` copy that list.
Every menu decision therefore needs a spec change and a test change in
step. The owner decided on 2026-12-12 that specs govern structure, not
labels, order or tabs (see also the earlier decision that specs fix no
layout or menu items).

## Goals / Non-Goals

**Goals:**

- The owner's grouping: `Labor` (`Übersicht`, `Aufgaben`,
  `Laborjournale`, `Analytik`), `Bibliothek` (`Substanzen`,
  `Vorschriften`), `Bestand` (`Endprodukte`, `Laborlager`, `Chargen`),
  `Einstellungen` (`Stammdaten`, `Wartung`).
- Every lab page lies in exactly one section, the article pages
  included.
- The vocabularies as tabs of one `Stammdaten` subsection.
- `Wartung` showing the historical delivery notes it is about.
- Requirements reduced to structure, so the next menu change needs no
  spec change.

**Non-Goals:**

- Renaming tasks to `Auftrag` and subtasks to `Aufgabe`, the stage
  remodel, standalone tasks and their tab: the change
  `orders-and-tasks` that follows.
- Journal entry pages and a `Einträge` tab: `journal-entries`.
- Restricting `Wartung` or `Einstellungen` to staff. Today every
  signed-in user may change lab data and everyday forms create
  suppliers and recipients in sub-dialogs; restrictions come with the
  planned user and group permissions.
- A settings page for the number formats and planning parameters
  (`lab-parameters`, later).
- Moving URLs. Paths stay as they are; sections may list several
  prefixes.
- Trimming the other UI-heavy requirements: each later change trims
  what it touches.

## Decisions

**1. The sidebar.** In order:

| Group | Link | URL | Section prefixes |
|---|---|---|---|
| Labor / Lab | Übersicht / Overview | `/` | exact |
| | Aufgaben / Tasks | `/tasks/` | `/tasks/`, `/planning/` |
| | Laborjournale / Lab notebooks | `/journal/` | `/journal/` |
| | Analytik / Analytics | `/analytics/` | exact |
| Bibliothek / Library | Substanzen / Substances | `/registry/` | `/registry/substances/` |
| | Vorschriften / Procedures | `/procedures/` | `/procedures/`, `/sequences/` |
| Bestand / Stock | Endprodukte / End products | `/inventory/end-products/` | `/inventory/end-products/`, `/inventory/articles/`, `/inventory/items/`, `/inventory/deliveries/` |
| | Laborlager / Lab stock | `/inventory/intermediates/` | `/inventory/intermediates/`, `/inventory/chemicals/` |
| | Chargen / Batches | `/inventory/batches/` | `/inventory/batches/`, `/inventory/vessels/` |
| Einstellungen / Settings | Stammdaten / Master data | `/registry/chemical-classes/` | the eight `/registry/<vocabulary>/` prefixes |
| | Wartung / Maintenance | `/maintenance/` | exact |

`/registry/` stays the substance list; it is matched exactly through
the link's own URL, so a vocabulary page under `/registry/` falls in
`Stammdaten`, not `Substanzen`. The historical delivery note form at
`/inventory/deliveries/historical/` lies in `Endprodukte`'s prefix; it
opens as a dialog over `Wartung`, so only a direct load shows it there,
which is acceptable.

*Alternative rejected:* naming the reference section `Chemie`; the
owner found it unfitting. `Bibliothek` also leaves room for the
literature reference manager the owner mentioned.

**2. Tab bands.**

- `Aufgaben`: `Aufträge` (`/tasks/`) | `Bedarf` (`/planning/`), in
  that order; the sidebar link lands on `Aufträge`. The task list's
  heading reads `Aufträge` (`Orders`), the planning list's `Bedarf`
  (`Demand`). Strings that already mean a task elsewhere (`Neue
  Aufgabe`, the planning list's `Aufgaben` column) stay until
  `orders-and-tasks` renames the record; the interval is short and all
  of it lands before the beta.
- `Laborlager`: `Zwischenprodukte | Handelschemikalien`.
- `Chargen`: `Chargen | Gefäße` (`Batches | Vessels`), split off
  `lab_stock()` into its own section function. The vessel tab loses
  `Alle`, which only distinguished it from the substance lists beside
  it.
- `Stammdaten`: the eight vocabularies, each tab with its number of
  terms, in the order chemistry, organisation, storage: `Stoffklassen`,
  `Reaktionstypen`, `Bestandsgruppen`, `Projekte`, `Empfänger`,
  `Lieferanten`, `Lagerorte`, `Artikelkategorien`. The band's action
  is `Neuer Begriff`. The band is flat; grouping tabs would need a new
  component for little gain.
- `Wartung`: no band while it has one view.

**3. `Wartung`.** `/maintenance/` lists the historical delivery notes,
newest first, each with its number linking to its page, its date, its
recipient, its number of rows and, when reversed, that mark, using
the delivery list's state text. A signed-in user gets the action
`Historischer Lieferschein` opening the existing form in a dialog; the
form's save refreshes the list. The page stays open to readers, like
every other list. The list is a plain table, not a main list: it has
no details pane, sorting or view cookie, since it is a short audit
list.

*Alternative rejected:* keeping the page as a single link. The owner
asked for `Historischer Lieferschein` as a view of its own; a view
that only holds a button gives a reader nothing to check.

**4. `Analytik`.** `/analytics/` shows the heading `Analytik` and one
sentence saying that QC reports and raw data will be kept here. It has
no requirement: it is a placeholder, and the structural navigation
requirement covers its being linked and marked.

**5. The structural requirement.** "Navigation" keeps: one navigation
on every page with the shell, defined in one place that alone decides
its entries, order, grouping and sections; groups of links; a link's
section as path prefixes; every main list, the overview, the lab
notebooks, the vocabularies and the maintenance page reachable through
it; every page of the lab lying in exactly one link's section, or
being that link's own page; and the `aria-current` marking. Labels,
order, URLs and prefixes leave the spec. The tests assert the
structure: a fixed set of pages (every main list, a record page of
each kind, the vocabularies, the maintenance and analytics pages)
each marks exactly one link, and the pages the navigation links all
answer with the shell. A test may still name a label where a scenario
needs one, such as the language scenarios, through the navigation's
own data rather than a copy of the menu.

*Alternative rejected:* restating the new menu in the spec. It would
repeat the coupling the owner wants gone.

## Risks / Trade-offs

- [Tests lose the guard against an accidental menu change] → The
  structural test still catches a page that falls out of every
  section or a list no link reaches; label and order changes are the
  owner's to make at will.
- [`Aufträge` beside records still called `Aufgabe`] → Short, since
  `orders-and-tasks` follows directly; noted in the closing report.
- [`/registry/` serves both `Bibliothek` and `Einstellungen` pages] →
  Exact match for the substance list, prefixes for the rest; the
  structural test covers both.

## Migration Plan

None: no data or schema change. Deploy as usual (`restart web`).
