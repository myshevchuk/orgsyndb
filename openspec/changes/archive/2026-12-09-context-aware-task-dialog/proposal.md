## Why

The new-task form is the edit form with every field shown: end date,
steps done, report and QC-list flags next to the sequence and the steps
total, both shown at once. It opens only from the task list and the
planning list, and it does not know where it was opened from. The
inventory dialogs already start from their context, switch modes with a
segmented control and keep their height (`vessel-and-receipt-shortcuts`,
`dialogs-behave-alike`). The owner chose on 2026-12-09, from Neon's
mockups, the same for the new-task dialog, as the first of two changes
toward tasks with subtasks before the beta on 2026-12-13.

## What Changes

- The new-task form chooses between `Mit Syntheseweg` (sequence and
  start step) and `Ohne Syntheseweg` (steps total); the other mode's
  fields are ignored. It starts in the mode its context suggests.
- A sequence fills in its target as the substance; the browser narrows
  the sequences to those making the chosen substance.
- Opened with a sequence and no start step, the form starts at the step
  the planning list would start from stock, and names the stocked
  intermediate; the browser updates both when another sequence is chosen.
- The form names its context under its heading: the article with its
  runway and latest start, or the sequence.
- `oder + Neue Substanz` opens the new-substance form in a sub-dialog
  and selects the saved substance.
- **BREAKING** The new-task form no longer holds the end date, steps
  done, report or QC list; the edit form keeps them.
- The article page, item page, substance page and the page of a usable
  sequence offer a signed-in user `Synthese planen`, opening the
  new-task form filled in from that record.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `task-tracker`: the new-task form's modes, context and fields; links
  to it from records.

## Impact

- Code: `tasks/forms.py`, `tasks/views.py`, the form template and
  `lab.js` for narrowing and the stock note; links in
  `inventory/templates/inventory/article_page.html`, the item page,
  `registry/templates/registry/substance.html` and the sequence page.
- Tests: task form tests, planning launch tests, page link tests.
- Documents: `README.md` (creating a task).
- No schema change.
