## Context

The mock-ups of 2026-12-13 under the workspace's `ui-harmonize/`
directory show variant C (`alt-c-progressive-sections`) for a
procedure page, `alt-d-list-harmonized` for `/procedures/` and
`alt-e-sequence-harmonized` for a sequence. The owner chose them with
two amendments: the table of contents for every procedure, the
summary in the side column between `Angaben` and `Inhalt`; and a new
widget connecting the procedure to lab work, settled on 2026-12-13:
reached through the stages carrying out its scope entries and their
runs, across all revisions.

## Goals / Non-Goals

**Goals:** procedure and sequence pages in the record frame of the
batch and article pages; the list's filters fit at 1440px; the
connected lab work visible from the procedure.

**Non-Goals:** section tabs (variant B), a KPI strip, editing in
place, run summaries.

## Decisions

### Procedure page layout

- `{% block body_class %} class="lab-frame record-frame"{% endblock %}`
  and a `record-refresh` wrapper, as `batch_page.html` does; the band
  is `c-record-band` with `:key` the procedure's ID and `:back_key`, so
  the list restores its selection.
- The band's tools row holds `Prüfen` (primary, where offered),
  `Drucken` (`Print`, a `data-print` button), and an `Aktionen ▾`
  (`Actions`) menu holding the other review actions (`Neuen Entwurf
  beginnen`, `Zurückziehen` as danger, `Wiederherstellen`); at its end
  the revision line and `Alle aufklappen` (`Expand all`).
- Main column: `Anwendungsbereich` (key–value rows, the reaction SMILES
  line above when the entry has a signature), `Reagenzien` (numbers
  right-aligned, CAS `nowrap`, a count in the head), then the
  sections `Durchführung`, `Aufarbeitung und Reinigung`,
  `Charakterisierung`, `Anmerkungen`, `Gefahren und Entsorgung`,
  `Literatur`. `Durchführung` is open; the others are
  `details.widget`, closed, their summary row naming the section and a
  short hint (the number of list items, or nothing). Each is a proper
  `c-widget` head, not a bare `h2`.
- Side column, in order: `Angaben` (key–value), `Zusammenfassung`,
  `Inhalt` (`Contents`), `Im Labor`, `Revisionen`, then the change
  history.
- `Inhalt` lists every section of the page in reading order:
  `Zusammenfassung`, `Anwendungsbereich`, `Reagenzien`, then the
  other sections, as anchor links, with a muted
  hint at the end where one is cheap (reagent count, yield of a
  specific procedure's product). It is sticky in the side column on
  wide screens. Following a link to a closed section opens it
  (`lab.js`, on `hashchange` and click).
- Edit actions in widget heads are compact text links
  (`.widget__actions` with `.pane-head__btn`): `Bearbeiten` on
  `Angaben` opens a small menu for `Angaben`, `Autoren` and
  `Einordnung` where several apply; section heads carry their own
  `Bearbeiten`. No full `.lab-button` inside a widget head.
- `Alle aufklappen` toggles every `details.widget` of the page and
  reads `Alle zuklappen` while all are open.
- `scope_substances.html` becomes an `aux-table kv-table`;
  `.badge--withdrawn` is defined in `lab.css`.

### `Im Labor`

- One widget with three tabs, `Laborjournale`, `Aufgaben`, `Chargen`
  (`Notebooks`, `Tasks`, `Batches`), each with its count; the first
  tab with rows is open, or the first when none has. Tabs are a small
  `role="tablist"` in the widget head driven by `lab.js`; without the
  script all three lists show one after the other with their headings.
- The data is one query family in `collection/views.py`: the stages
  whose `entry` is one of the procedure's scope entries (withdrawn
  entries included), with their order and runs; the runs' journal
  entries and the procedure's own; and the batches the runs made.

### Procedure list and details

- `filter-search` flexes between 13 and 17rem so the three view
  buttons fit at 1440px; the revision column is headed `Rev.`.
- The details pane's `c-pane-head` gets the primary `Prüfen` where the
  page would offer it, and an `Aktionen ▾` menu with the other review
  actions. Each posts as on the page and leads where the page's would.

### Sequence page

- Record frame like the procedure page; band tools: `Synthese planen`
  (primary, signed in, usable sequence; the existing task-tracker
  link), `Angaben bearbeiten`,
  `Schritte bearbeiten`, `Zurückziehen` (danger) or `Wiederherstellen`.
- Main column: `Stufen` as an `aux-table` with step number, procedure
  (`<ID> <title>`), substrates, products, yield, the procedure's state
  badge; then the change history.
- Side column: `Synthesewegdaten` (`Sequence data`): target,
  usability (with the reason when not usable), number of steps,
  overall yield with its factors; and `Aufträge` (`Orders`): the
  orders made from the sequence with their state badge.
- Step yields follow the intermediate rule of Procedure records; the
  overall yield multiplies fractions and rounds once.
- Review actions in the details pane post a hidden `next` naming the
  list URL as shown (from `HX-Current-URL`); the review views answer a
  refusal with that list, the procedure selected, when it is a
  same-host procedure-list URL, else as today.

### Print

- The record grid is screen-only today, so the procedure page needs a
  print rule of its own: the side column's `Angaben` and
  `Zusammenfassung` are placed before the main column on paper (grid
  order or `display: contents` with `order`).
- The print stylesheet opens every `details.widget`, leaves out
  `Inhalt`, `Im Labor`, `Revisionen`, the history and the band's
  buttons, and orders the side column's `Angaben` and
  `Zusammenfassung` before the main column, so the printed sheet
  reads heading, revision, `Angaben`, summary, scope, reagents,
  sections.

### Alternatives rejected

- Variant A without collapsing: the owner chose C.
- A table of contents only for long procedures: owner chose all.
- Listing runs or every task under `Aufgaben`: the owner chose the
  stages.
- Limiting `Im Labor` to the shown revision: work is tied to scope
  entries, which revisions share.

## Risks / Trade-offs

- Collapsed sections hide text from the browser's find; `Alle
  aufklappen` and the table of contents mitigate it.
- `Im Labor` adds queries to a page; bounded by one prefetch per
  kind.
