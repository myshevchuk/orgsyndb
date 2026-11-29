## Why

Only the inventory's quick actions open in a dialog: an item's filling,
correction, consumption, edit and reversal, a vessel's withdrawal,
transfer, correction and edit from a list, and the article number.
Every other form (tasks, substances, batches, vessels, delivery notes,
lab notebooks, vocabulary terms, new items) leads away to a page of its
own, and the vessel page leads to its forms as pages too. Leaving the
list loses the selection, filters and scroll position the user set,
and the forms look unlike the redesigned main lists and record pages.

The owner chose (2026-11-29) to make every input form a pop-up, in the
look of the mockups in the owner's workspace (`dialog-forms`), keeping
each form's URL as a full page. This change is the first of a series:

1. `form-dialogs` (this change): every form opens in a dialog, in the
   new dialog look, with an error summary, a prompt before discarding
   entered input, marked required fields, and the new record selected
   after creating one from its list.
2. `form-pickers`: Tom Select for searchable choices (substance, item,
   batch, chemical classes), units beside amounts, decimal input.
3. `delivery-note-rows`: rows that grow on demand instead of ten fixed
   ones, the stock each row leaves, and "save and add another".
4. `booking-previews`: a live preview of what a booking will do on the
   filling, withdrawal, transfer and correction forms.

## What Changes

- Every link and button on a lab page that leads to a form for
  entering, changing, booking or reversing data opens that form in a
  dialog over the page, wherever it is offered: lists, details panes,
  record pages, the planning list and a task's steps. The forms of the
  accounts (sign-in, access tokens) and the admin stay pages. The
  vessel page's forms and `Abgabe buchen` now open in a dialog too.
- Every such form, requested for a dialog, answers the form alone; saved
  in a dialog, it answers `204` with `lab-saved` and the page behind
  refreshes in place, as the inventory's dialogs do today.
- The dialog shows the form's title and, where the form acts on one
  record, a context line naming it; its buttons stay in view while a
  long form scrolls; its width follows the form (narrow, wide, or
  nearly the whole window for the delivery note forms and the
  consumption form); on a narrow screen it fills the screen.
- Required fields are marked `*`, and the form notes `* Pflichtfeld`.
- A form shown again with errors lists them in a summary above its
  fields, each linking to its field, besides the error at the field.
- Closing a dialog whose form was changed (`Abbrechen`, Escape, the
  close button) first asks, inside the dialog, whether to discard the
  input; keeping on editing is the default.
- A record created in a dialog opened from a main list of records of
  its kind is selected in that list after the refresh, when the list
  shows it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: Form dialogs (every form in a dialog, required marks,
  error summary, discard prompt, the new record selected).
- `end-product-inventory`: Inventory forms (the vessel page's forms
  and `Abgabe buchen` in a dialog).

## Impact

- Shared form rendering and dialog helpers move out of
  `webapp/inventory/views/common.py` into `orgsyndb_web`, used by the
  inventory, tasks, registry and journal views.
- One shared form template replaces `inventory/form.html`,
  `registry/form.html` and `tasks/form.html`; the delivery note,
  open delivery, collection and consumption forms keep their own
  templates with the dialog partial.
- `lab.js`: the dialog controller (GET forms opening a dialog, discard
  prompt, error summary focus, selecting the new record); `lab.css`:
  dialog look, sizes, narrow screens.
- Templates of every page that offers a form.
- Tests under `webapp/tests/` for the dialogs; German translations.
- No model, migration or URL changes.
