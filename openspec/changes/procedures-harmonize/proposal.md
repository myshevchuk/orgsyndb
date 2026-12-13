## Why

The procedure, sequence and list pages predate the lab's record-page
frame: the band is inset, widget heads hold stacked buttons, prose
sections use the wrong heading, numbers are not aligned, and the list's
filters push its view switch off-screen. A procedure page does not show
what lab work it led to. On 2026-12-13 the owner chose variant C of the
mock-ups for the procedure page, with a table of contents for every
procedure, the summary in the side column and a new widget of the
journals, tasks and batches connected to the procedure, and adopted the
harmonized procedure list and sequence page.

## What Changes

- Procedure pages take the record frame: key chip, state, revision
  line, a print action, compact edit links in widget heads, secondary
  sections collapsible, a table of contents of every section, the
  summary beside `Angaben`.
- A new widget `Im Labor` (`In the lab`) on a procedure's page lists
  the lab notebook entries, the stages and the batches connected to the
  procedure through the stages that carry out its scope entries and
  their runs, across all revisions.
- The procedure list's details offer the review actions the page
  offers. The list's column `Revision` is headed `Rev.`.
- Sequence pages take the record frame and show each step's yield and
  procedure state, the overall yield, the orders made from the
  sequence, and for a usable sequence a link to plan a synthesis.
- On paper a procedure page also leaves out the table of contents and
  `Im Labor`, and prints its sections open, the summary first.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `procedures`: "Procedure pages", "Procedure details", "Procedure list"
  and "Sequence pages and forms".

## Impact

- Templates under `src/collection/templates/collection/`,
  `src/collection/views.py` (the connected records, the sequence's
  orders and yield), `src/orgsyndb_web/static/lab.css`, `lab.js` (the
  expand-all toggle), the German catalogue of `collection`.
- No model or migration change.
