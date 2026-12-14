## Context

The owner's answers (2026-12-13), for mock-ups D, B and the start
step:

- The planned start cannot change once the order has begun. The actual
  start can be changed only after it, as a correction; its history is
  the provenance.
- Priority stays editable as a manual override.
- Verwerfen and Fehlgeschlagen are separate, confirmation-protected
  actions, placed in the Bearbeiten dialog and visually distinct so
  that edit, cancel and fail read as alternatives.
- The start step can change while the order is planned and not
  afterwards. Once a stage has begun, the user marks it cancelled or
  failed and starts a new one.
- In fixed routine orders a stage may be cancelled but cannot fail.
  Only runs fail, and one eventually succeeds.
- A routine order is one with a fixed route and an article, at least
  for now.
- The owner chose "No Fehlgeschlagen" for stages of routine orders.
  Orders without a route or without an article keep it.

## Decisions

- **The confirmation is the UI's path; the POST stays as it is.** The
  bare `cancel` and `fail` POSTs keep today's rule: they are refused
  while a flask holds anything. The UI offers only the confirmation
  dialogs, which always ask first. This keeps one action per outcome
  and spares the many callers of `fail` in tests and the demo.
- **The end date leaves the edit form.** `Abschließen` ends an order
  today, and `fail` ends it as well. A wrong end date is corrected in
  the admin, which keeps its own closure checks. With no closure left
  in the edit form, its flask confirmation goes too.
- **The start date is corrected, never cleared, in the edit form.**
  Clearing it would turn a running order back into a planned one,
  which the owner's workflow rules out. The admin keeps full control
  of dates and flags, as the escape hatch for corrections.
- **The stored start step stays choosable.** The edit form's step list
  starts with the order's own step chosen even when its intermediate
  has run out, so a note-only save never replans; only choosing
  another step replans, and that step must be feasible.
- **Routine order, for stage fail only.** The rule uses the existing
  "Matching orders and articles" notion of an order whose substance
  has an article, combined with a sequence. An explicit marker is
  left for later, as the owner said.
- **Start needs a stage, for the action.** Orders without a route are
  created without stages, and starting one would leave no current
  stage. The rule applies to `start`; orders already running without
  stages stay valid and can add a free stage, and the admin may still
  set a start date. The demo's orders without a sequence that start
  get a free stage at creation.

## Alternatives rejected

- Keeping the cancelled and failed checkboxes as well: the owner wants
  the two as separate actions.
- Requiring a confirmation token even when no flask holds anything:
  it would make every caller of `fail` change while the dialog
  already gives the user the confirmation.
