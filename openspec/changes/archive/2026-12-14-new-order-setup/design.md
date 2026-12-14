## Context

The owner chose among the order-setup mock-ups on 2026-12-13:

- A1, the visible step list with a radio choice;
- feasible starts strictly by stock;
- an optional, unobtrusive planned start;
- in B, the `Mit` / `Ohne Syntheseweg` tabs, with the stage-bound
  default tasks disabled and a note for an order without stages;
- priority as a manual override of the forecast's suggestion.

This change is the first of three. The second is the stage composer on
the order page for orders without a route: it replaces the edit form's
steps total. The third is the minimal `Bearbeiten`, with `Verwerfen`
and `Fehlgeschlagen` as confirmed actions and the start step editable
only while the order is planned.

## Decisions

- **Feasible starts are a set, not a maximum.** Step `k > 1` can be
  chosen only when the intermediate of step `k - 1` has an open vessel.
  For a four-step route with the products of steps 1 and 3 in stock,
  the starts are 1, 2 and 4. A range from 1 up to the highest stocked
  step would allow step 3 without its intermediate.
  `planning.plan.stocked_intermediates` already yields the set's
  members after 1.
- **Checked on every replanning save, not only in the new-order form.**
  The rule sits with the stage change that both forms build
  (`StageChange`), so the edit form's numeric start step cannot get
  around it before the third change replaces that field. It runs only
  when the save plans the steps anew with a sequence, after the
  usability and bounds checks, so clearing a sequence, resizing plain
  stages and a note-only edit after the stock is used up still save.
  Stock is read again at save time. Nothing is reserved, as before.
- **The list replaces the stock note.** Every step shows its
  intermediate's state, so `Beginn ab Stufe <n>: … vorrätig` and its
  script are redundant. The step list is rendered for the chosen
  sequence. When the user picks another sequence, the browser refreshes
  it, either by fetching the fragment again or by showing a list
  rendered in advance; that is the UI worker's call within the spec.
- **The link target depends on what the list shows.** The intermediates
  list shows only open vessels of made batches of substances without an
  article. Planning counts every open vessel. When the intermediates list
  would show none of the substance's vessels, the link goes to the
  substance's page, so it never lands on an empty list. The amount and
  the batch count come from the same open vessels that planning counts.
- **`planned_start` is information only.** It changes neither the state
  nor any planning figure: `remaining()` still assumes a planned order
  could start today. Using the planned date in the forecast would need
  its own decision.
- **Priority: null means automatic.** `Order.priority` becomes
  nullable, with no default. `order_priority` returns the entered
  priority when there is one, else the computed one when there is a
  slack, else `medium` marked `Standard`. The order's slack is
  computed whatever its priority, so a manual priority hides neither the
  late mark nor the list's sort by slack. The admin shows and filters
  the stored value; computing the forecast there is not worth it. A
  separate `override` flag was rejected because it would duplicate
  what the null already says.
- **No data conversion.** The schema migration is generated. Existing
  rows keep their entered priority, which now overrides the forecast.
  The demo is reseeded, and its routine orders stop entering a
  priority so that they follow the forecast.
- **Default tasks as a disclosure.** The A1 mock-up folds the defaults
  into a summary that names the chosen ones. That is layout, so the
  spec leaves it out and tasks.md asks for it.

## Alternatives rejected

- A2's compact select with a stock box. The owner chose A1.
- Keeping the start date in the new-order form. `started` makes an order
  running, so a future date there was refused, and a past one created a
  running order.
- An explicit order kind (routine or research). The owner defined a
  routine order as one with a route and an article, which the existing
  fields already express.
