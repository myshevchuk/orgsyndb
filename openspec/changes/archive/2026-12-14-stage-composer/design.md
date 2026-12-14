## Context

The owner chose mock-up C1 on 2026-12-13: an inline composer at the
foot of the stages widget, visually separated from the last stage
because in the mock-up it blended into it, with direct move-up,
move-down and remove controls on the stages that can still change.

The owner also decided:

- free stages keep an optional short name;
- nothing moves before a stage already started;
- routine orders, those with a route, get no extra stages. An extra
  purification goes in as a task of the relevant stage or of
  `Nacharbeit`.

Independent, parallel stages are wanted after 1.0 (`openspec/STATE.md`).

## Decisions

- **The composer is for orders without a sequence.** The owner said a
  route fixes the stages. Every order with a sequence follows it,
  whether or not its substance has an article.
- **Freeze the route at creation.** With the steps total gone,
  clearing a sequence would leave an order without stages, and setting
  one on an order without a sequence would replace hand-built stages.
  Neither has a use that cancelling and creating a new order doesn't
  serve. The start step stays editable. The third change restricts it
  to planned orders and shows it as the step list.
- **"Untouched" reuses the empty run.** A stage is untouched while it
  is open, its history holds no other status, every task under it is an
  empty run (`EMPTY_RUN`), and it holds no checklist item. The history
  condition keeps a stage that was started or skipped and then reopened
  in place, so reopening does not release it. These are the same checks the steps total
  used for removal, so removal moves no work, unlike today's
  `StageChange.apply`, which moved the work of removed stages to the new
  last stage.
- **The locked prefix.** Only the untouched stages after the last stage
  that is not untouched can change. The owner's rule "not before a
  started stage" thus also protects the order in which the stages are
  carried out.
- **A running order keeps a stage.** The composer refuses a removal
  that would leave a running order without stages; a planned order may
  drop back to none. That `Beginnen` needs a stage belongs to the third
  change (order actions), which also handles zero-stage orders that are
  already running.
- **Locks.** Appending from a procedure takes the shared collection lock
  before the order's row lock, as the order form does, so a concurrent
  withdrawal or scope edit cannot slip in between checking the entry
  and attaching it. Moves and removals lock the order alone.
- **History.** A swap records both stages' new positions, and a removal
  records every stage it renumbers. The stage inline in the admin stays
  read-only and shows the name.
- **Free stages make the order's substance.** `Stage.products()` stays
  as it is, so an intermediate-producing step needs a scope entry. An
  explicit output substance for free stages was not asked for.
- **Positions stay dense.** A move swaps two positions inside one
  transaction under the order's lock. The unique `(order, position)`
  constraint is kept by a temporary position or a deferred constraint,
  which is the implementer's call.
- **The procedure and entry choice.** The composer offers the procedure
  first, then its entries. How the entry list follows the chosen
  procedure (a fragment fetched with htmx, or all entries rendered and
  filtered) is the UI worker's call.

## Alternatives rejected

- C2's `+ Stufe` dialog with a `⋯` menu: the owner chose C1.
- Drag and drop: more than the few stages of an order need, and harder
  to make accessible.
- Inserting at an arbitrary position: appending followed by moves gives
  the same result with fewer controls.
