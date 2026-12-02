## Context

`delivery-note-rows` added a `preview` post to the delivery forms whose
answer holds out-of-band elements, fetched by the `delivery-rows`
controller in `lab.js` outside htmx so the dialog controller does not
treat it as a save. The fill form already proposes an amount
(`inventory.figures.proposed_amount`, the `propose` button); the
bookings (`inventory/bookings.py` `fill`, `correct`, `withdraw`,
`transfer`, `correct_vessel`) hold the rules the preview mirrors.
Mockup: `dialog-forms/proposed/01-abfuellen.html` in the owner's
workspace.

## Goals / Non-Goals

**Goals:** a preview on the five stock forms, computed by the
application, live with the script and shown with the form without it.

**Non-Goals:** previews on record editors (new item, batch, vessel) and
on the consumption form, which shows its chart already; "Speichern und
weitere" on these forms; removing `Menge vorschlagen`, which still
fills the amount field.

## Decisions

- **One preview element per form.** A `<div id="booking-preview">`
  above the buttons, rendered by a partial shared by the five forms and
  answered alone for `preview`; one id makes the out-of-band swap
  generic. The partial gets a list of lines (label, before, after,
  level, mark, message) built per form by pure functions in
  `inventory/figures.py`, so the template stays generic and the rules
  are tested without HTTP.
- **Parts from valid input only.** The preview cleans the whole form
  without showing its errors and reads the fields that cleaned (Django
  keeps them when others fail); a field with an error leaves its parts
  out, and a cross-field error (a transfer naming both a vessel and a
  location) leaves the target out. Values after then pass the
  bookings' own refusals that the input decides (amount above zero and
  not rounding to zero, too few, molar mass, conversion rounding), so
  the preview never shows a change saving would refuse. Rejected:
  cleaning fields one by one (duplicates validation and skips the
  form's cross-field rules).
- **Same rules as the bookings.** The proposal via `proposed_amount`,
  the conversion via `convert` with the six-place rounding of
  `transfer`, the level via `level` with today's means: only the
  quantity changes.
- **Script: generalise, not duplicate.** The fetch, debounce and
  latest-answer-wins of the delivery-rows controller move into a small
  `booking-preview` controller (or helper) used by both; the delivery
  rows keep their behaviour. Rejected: an htmx `hx-post` with
  `hx-swap="none"` on the form (passes through the dialog controller's
  save guards).

## Risks / Trade-offs

- A request per change; the forms are small and the queries few.
- Records can change between preview and save (another booking);
  marked `Noch nicht gebucht`, and the booking checks again.
