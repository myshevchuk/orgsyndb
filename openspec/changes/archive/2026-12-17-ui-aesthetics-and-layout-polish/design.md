## Context

The owner chose, on 2026-12-16, among two sets of static mock-ups
built from the demo data: for each decision one variant, and for the
settled fixes amendments of their own. The target is the desktop
layout at 1650 px and wider; narrower and mobile layouts stay as they
are. Values below are those of the chosen mock-ups.

## Decisions

- **Heat colours.** `--heat-1`…`--heat-5`, background over text:
  light `#e8f3fc/#0c3a63`, `#b8daf5/#092d4f`, `#75b2e6/#051d36`,
  `#1a66a8/#ffffff`, `#083761/#ffffff`; dark `#182c3f/#d6e9fa`,
  `#1c4368/#e8f3fc`, `#1c609c/#ffffff`, `#3d8ed4/#061726`,
  `#75baf5/#061726`. The lowest contrast is 5.2:1. The legend
  swatches under the item list follow the same variables.
- **Formulas.** A pure filter, `formula_html`, escapes the formula and
  wraps each run of digits that follows a letter or `)`/`]` in `sub`;
  a leading coefficient, as in `2H2O` after `·`, stays plain. The
  `sub` keeps the body font and weight. The list's formula cell
  carries `data-sort` with the plain formula, and the server's sort
  is unchanged. The substance page and the substance details use the
  same filter.
- **Short names.** The name cell reads `<name> · <short name>`, the
  name the link and the short name muted after a middle dot. The
  `short_name` sort column and the `Kurzname` `<col>` go. Search still
  matches the short name.
- **Record headers.** `c-record-band`'s heading drops its underline
  and takes 1.1875rem, weight 700, line height 1.2, letter spacing
  −0.015em, the band's top row 3rem high and centred. No accent bar.
  The procedure page drops the key pill beside `<ID> <title>`.
- **Split handle.** The outer split of a main list in the details view
  gets a `.split__handle` element between its panes, a separator with
  `role="separator"`, `aria-orientation`, `aria-valuenow` (the table's
  share), `aria-valuemin="20"`, `aria-valuemax="80"` and `tabindex="0"`.
  It is 14 px across. At rest it shows a pill grip, 2.5rem × 4px in
  `var(--border)`. On hover, focus or drag a 1px hairline in
  `color-mix(in srgb, var(--link) 45%, var(--border))` spans the split,
  the grip turns `var(--link)` and grows to 3.5rem. While dragging, the
  table's share shows as a percentage beside the grip. The arrow keys
  move it by 2 %, Home and End to the limits; a double click restores
  the default. The grid uses `--split-first` and `--split-second`,
  `minmax(0, <n>fr) auto minmax(0, <100-n>fr)`; the default share is
  61.8 % for the table when `data-major="first"`, 38.2 % otherwise,
  the golden ratio of today. Nested splits keep their fixed share.
- **The share cookie** is the view cookie's name with `-share` for
  `-view`, e.g. `order-list-share`, path the list's path, a whole
  percentage from 20 to 80. The server reads it with a helper beside
  `split_major` and renders it into the split's style, so the page
  does not jump on load; the script writes it on drag end and keyboard
  moves, and deletes it on double click.
- **Pane scrolling.** `#item-detail` in a split pane is the one scroll
  container: `overflow-y: auto`, `overscroll-behavior: contain`,
  bottom padding 1rem, a sticky `.pane-head`; widgets and their bodies
  in the pane do not stretch or scroll on their own, so no widget is
  cut off mid-row. The item page's `Verbrauch` table ends on a whole
  row.
- **Forecast strip.** The model row of the forecast widget shows its
  figures as a strip of label-over-value cells: `Mittel`, `Varianz`,
  `Basis` (`<n> Quartale`) for the quarterly model, after the model's
  name and `grob`; `Rate` (`<λ> je Tag`), `Ereignisse`, `Median`,
  `Max.` for the demand-event model. Labels 0.65625rem muted, values
  0.78125rem weight 600 with tabular figures.
- **Order list columns.** `report` and `qc` leave the sort columns,
  the template and the colgroup; cells never wrap. The widths go to
  `Produkt`, the priority with its mark, `Fortschritt` and `Status`,
  so that `Abgeschlossen` with `Nacharbeit` and `manuell`/`berechnet`
  show whole at 1680 px. `report_label`/`qc_label` go where nothing
  else reads them.
- **Planning list columns.** A sort column `number`, `Artikelnr.`,
  first, narrow and monospaced as article numbers are elsewhere; the
  `Artikel` column keeps its width and shows the name alone. Widths
  that would otherwise truncate `verspätet` in `Aufträge` come from
  `Reichweite` and `Synthesedauer`, not from `Artikel`.
- **Order summary tiles** share one height (the strip stretches its
  tiles). The `Planung` tile is: label `Planung` with the article
  number linking `/planning/`; value `<slack> Spielraum`; then
  `Reichweite <r> − Puffer <b> − Synthese <L> Tage`; then
  `Auftrag <slack>` with `verspätet` and ` · Start bis <date>`. An
  article without a forecast keeps `Kein Verbrauch, keine Prognose.`
  Runway, buffer and synthesis time are whole days, so the calculation
  adds up: the slack is rounded down and the other two terms are
  whole.
- **Back link of an item** reads `Artikel <number>` through
  `c-record-band`'s `back_text`.
- **Overview badges.** `Nächste Synthesen` renders priority with the
  planning list's `badge priority priority--<p>` and the order state
  with `tasks/state.html`, as the lists do.
- **Substance page.** The `ID` row of `Verbindung` goes; its title bar
  keeps the ID.

## Risks / Trade-offs

- A remembered share could leave a pane too small on a smaller
  screen; the 20–80 % range bounds it, and the double click resets.
- Dropping `Bericht` and `QC-Liste` hides order-level checklist status
  from the list until the planned post-1.0 status column; the order
  page and the `Nacharbeit` state still show it.
- Spec deltas cover what a test can observe: columns, labels, text,
  the share cookie. Colours beyond the contrast rule, sizes and the
  handle's look are left to `lab.css`, as the specs fix no layout.
