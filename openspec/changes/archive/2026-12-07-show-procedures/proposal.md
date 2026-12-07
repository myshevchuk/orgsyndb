## Why

Procedures and sequences are now written and reviewed in the lab
application, but they are hard to find there. `/lab/procedures/` is
one plain page listing every procedure and then every sequence, with
no search, filter or details. A procedure page doesn't print cleanly.
Substance pages, task pages and lab notebook pages name procedures
and sequences only as text, and they mark a withdrawn one `nicht in
der Sammlung`, a leftover of the static collection. Showing procedures
is the third step of the order in `openspec/STATE.md`.

## What Changes

- `/lab/procedures/` becomes a main list like the others: a menu band
  with the tabs `Vorschriften` and `Synthesewege`, a search, filters,
  sortable columns, a details pane and the layout picker.
  - Columns: ID, title, reaction type, project, products, revision,
    as of, state.
  - Search: ID, title, and the substances of the scope entries and
    reagents.
  - Filters: reaction type, project (with the projects below it),
    state (`Aktiv` by default, `Entwurf`, `Geprüft`,
    `Zurückgezogen`, `Alle`) and kind (general or specific).
  - Details: the shown revision's details, scope, reagents and
    summary.
- New `/lab/sequences/`, the sequence list: ID, title, target, steps
  and state (`Verwendbar`, `Nicht verwendbar`, `Zurückgezogen`), a
  search that also finds a step's procedure ID, a state filter, and
  details with the steps.
- A procedure page prints on A4 with its content alone: no
  navigation, revisions list, history, forms or buttons. The browser's
  print dialog makes the PDF.
- Procedure and sequence IDs link to their pages on the substance
  page (`Hergestellt nach`, `Verwendet in`, `Synthesewege`,
  `Herstellungswege`), the task page and task details, and lab
  notebook pages. A withdrawn one is marked `zurückgezogen` in place
  of `nicht in der Sammlung`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `procedures`: the procedure list and the sequence list with their
  details; printing a procedure page; the old list paragraph goes.
- `web-app`: two rows in the table of main lists.
- `lab-registry`: procedure and sequence IDs on the substance page
  link to their pages.
- `task-tracker`: procedure and sequence IDs on the task page and in
  task details link; the mark `zurückgezogen`.
- `lab-journal`: procedure IDs on a notebook's page link; the mark
  `zurückgezogen`.

## Impact

- `webapp/collection/`: list and details views, templates and URLs
  for both lists; print rules for the procedure page.
- `webapp/registry/`, `webapp/tasks/`, `webapp/journal/` templates
  and the `lab` template tags that write the mark.
- `webapp/orgsyndb_web/static/lab.css` and the German translations.
- `README.md`, where it describes the procedure pages.
