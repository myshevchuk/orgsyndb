## 1. Model

- [x] 1.1 `Order.priority` nullable without default, `Order.planned_start`
  optional date; generated migration
- [x] 1.2 `order_priority`: entered, else computed, else `medium`
  marked `Standard`; the slack stays available whatever the priority,
  for the order page's slack and late mark and the list's sort;
  `tasks/priority.html` shows the three marks
- [x] 1.3 Admin: priority column and filter on the entered priority,
  `–` for none
- [x] 1.4 History lists `planned_start` changes

## 2. Feasible starts

- [x] 2.1 `StageChange` refuses a start step that is not a feasible
  start of the sequence on a save that plans the steps anew with a
  sequence, after the usability and bounds checks, with the error at
  the start step; clearing a sequence, resizing plain stages and
  edits that leave the plan alone are not checked
- [x] 2.2 The new-order form's start step: a radio list of the chosen
  sequence's steps with the intermediate's state, its link, amount per
  unit and batch count; infeasible steps disabled; a queried infeasible
  start falls back to the start from stock
- [x] 2.3 Script: the list follows the chosen sequence and marks the
  steps before the chosen start `aus Bestand`; the stock note and its
  script go

## 3. New-order form

- [x] 3.1 `Ohne Syntheseweg` creates no stages; steps total and start
  date leave the new-order form; planned start with the forecast's
  latest start as help
- [x] 3.2 Priority choice with `automatisch` first and the new help text
- [x] 3.3 Default tasks: `Analytik` and `Abfüllen` disabled with the
  note in `Ohne Syntheseweg`, posted ones ignored; the defaults folded
  into a disclosure naming the chosen ones
- [x] 3.4 Edit form: planned start while planned, start date otherwise

## 4. Shown

- [x] 4.1 Order data aside and order details show the planned start
- [x] 4.2 Demo data: routine orders without an entered priority, some
  planned starts
- [x] 4.3 Locales (de)

## 5. Docs and checks

- [x] 5.1 README: order setup, planned start, priority as the
  operator's decision with the forecast as suggestion
- [x] 5.2 Area tests: order forms, `test_order_start.py` (stock for
  every step-2 start), order list, planning, admin, demo; browser tests
  of the order dialog
- [ ] 5.3 Owner's browser check
