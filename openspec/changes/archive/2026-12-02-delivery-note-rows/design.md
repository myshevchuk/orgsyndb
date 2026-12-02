## Context

`DeliveryRows` in `inventory/forms.py` builds `item_<n>`, `batch_<n>`
and `count_<n>` for n in `range(ROWS)`, `ROWS = 10`, shared by
`NoteForm` and `OpenForm`; both render with
`inventory/note_form.html`. `form_page` in `orgsyndb_web/dialogs.py`
answers a dialog save with 204 and `lab-saved`, on which `lab.js`
refreshes the page and closes the dialog. The fill form's `propose`
button is the precedent for a button that posts and only refills the
form. Mockup: `dialog-forms/proposed/05-lieferschein.html` in the
owner's workspace.

## Goals / Non-Goals

**Goals:** rows on demand on both row forms; the stock each row leaves,
computed by the application; save and start again.

**Non-Goals:** previews on the fill, withdrawal, transfer and
correction forms (`booking-previews`); the collection form, whose rows
are check boxes; keeping the date or recipient across "save and add
another"; the mockup's location and stock line under each item choice.

## Decisions

- **Rows named by the input, indices not renumbered.** A posted form
  holds the rows whose `item_<n>`, `batch_<n>` or `count_<n>` it names,
  in order of n, at most 50; a row the script removed simply vanishes
  and stays gone when the form shows again, so no renumbering of names
  or picker instances is needed. The script adds a row by cloning a
  template row with the next index (highest + 1). Indices stop at 999
  and rows at 50, bounding a forged input. Rejected: a posted
  `row_count` (critic: it cannot be both the number of rows and the
  next index once a row is removed); Django formsets (management form,
  renumbering on delete, a larger change to the refusal mapping by
  row).
- **`add_row` without the script.** Unlike `propose`, which validates,
  it shows the bound form again without validating, so an incomplete
  row shows no error while the user is still entering it.
- **Stock after from the application.** The level needs the item's
  means, and "too few" needs the item's shares by batch; both live in
  the database. The script posts the form with `preview` on change and
  swaps the cells and the sum in place (out-of-band, by row id), so the
  pickers and the focus stay. The quantity after uses today's means;
  the booking would itself add to this quarter's use, which the preview
  ignores. Rejected: computing in the script from data attributes on
  the options (no levels, stale quantities, duplicated rules).
- **Chained rows.** A row's "before" is the quantity after the rows
  above it of the same item, and "too few" checks the batch's and
  unknown share's containers after those rows, mirroring how
  `book_note` and `book_open` book rows in order.
- **Save and start again.** `again` posts with the booking; the page
  answer redirects to the form's path without its query; the dialog
  answer is 200 with the fresh form as the body and `lab-saved` with
  `again: true` in its detail beside the usual `select`. `lab.js` refreshes the page as after any
  save, swaps the new form in and leaves the dialog open, input
  unchanged (`_onAfterRequest` must not mark it changed), unlocked, and
  focuses its first field. The preview answer is swapped out of band
  with the dialog body as no target, so the body is not emptied. Rejected: closing and reopening the dialog (focus jumps,
  flicker, the opener may be gone after the refresh).

## Risks / Trade-offs

- A preview request per change → small forms, one query set per row;
  requests are serialised by htmx's sync on the form.
- The level after a delivery can differ from the one the booking will
  give, since the booking adds use to the current quarter; the cells
  say `Noch nicht gebucht`.
