## Why

`lab.css` and `lab.js` have grown by accretion: five button rules,
ten badge rules, four `.stock` rules, four copies of one chevron, three
print blocks, ~250 lines of document-wide listeners beside the
Stimulus controllers, and controllers that read neighbouring markup by
position. Shared shell templates live in `inventory/`. Waves 2–4 of
the audit restyle and extend exactly these parts, so they need one
place to change each thing first.

## What Changes

- **CSS primitives:** buttons share the `.lab-button` tokens
  (`--sm`, `--primary`); badges and pills share `.badge` sizing
  tokens; `.stock` is one rule with context modifiers; one chevron mask
  coloured by `var(--muted)`; one `@media print` section; `.run-tasks`
  loses its `!important` overrides; stale comments go; the journal
  tables drop `.registry-table` for `.aux-table` alone. Computed sizes
  and colours on screen stay as they are; the choice chevron of the
  filter bar takes `var(--muted)` instead of a fixed grey. On paper the
  print rules that later screen rules overrode now apply as written: a
  record's back link is hidden and its heading prints at 1.35rem.
- **Shared templates:** `view_switch.html` and `history.html` move
  from `inventory/` to `orgsyndb_web/`; the list templates name their
  filter-bar out-of-band targets once instead of four times.
- **Script:** the document-wide listeners become Stimulus controllers
  (back links, checklist rows, expand-all and table of contents, order
  jumps, stage folds) and one `tabs` controller serves both the work
  tabs and the run tabs; the order-route form finds its JSON data by
  `data-*` attributes, not by sibling position; the live-list guards
  follow every master-detail list, not only `#item-rows`; the vessel
  unit is hidden by `hidden` alone.
- **Fixes at the edges:** a dialog unlocking after a save re-enables
  only the buttons it disabled, so a button a form disabled stays
  disabled; holding an arrow key on a main list moves the focus row by
  row but requests the details pane once the stepping pauses.
- **Preview answers:** a live preview in a dialog that gets an error
  answer no longer fails silently. A user no longer signed in sees
  `Sitzung abgelaufen`, as on a save; any other error answer shows the
  new notice `Vorschau nicht verfügbar` (`Preview unavailable`). The
  input is kept either way.

`globalThis.OrgSynLab`'s pure helpers keep their names and contracts.
No layout below 1650 px, no visual design choice and no URL changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: a new requirement, Preview answers, says what a dialog
  shows when a live preview gets an error answer.

## Impact

- `src/orgsyndb_web/static/lab.css`, `lab.js`, `site/*.css`
- `src/orgsyndb_web/templates/` (base notice templates, moved
  partials) and the list, form and order templates of `inventory`,
  `tasks`, `planning`, `collection`, `registry` and `journal` that
  include the moved partials or gain `data-controller` attributes
- `orgsyndb_web` German catalogue: the new notice's strings
- Tests that name the moved templates or controller registrations
