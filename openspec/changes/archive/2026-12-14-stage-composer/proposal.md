## Why

An order without a route gets its stages only as a count, `Stufen
gesamt`, in the edit form: plain stages that carry no procedure, can
only grow or shrink at the end, and cannot be named (owner, 2026-12-13,
order-setup mock-up C1). An alternative route built from existing
procedures, or a research order, needs its stages put together one by
one on the order page. Since the first change, a new order without a
route has no stages at all, so the composer is the way to add them.
The route of an order with a sequence is fixed by its steps. Changing
or clearing it after creation is lost; picking another route for the
same substance now means cancelling and creating a new order.

## What Changes

- The page of a planned or running order without a sequence offers
  `Stufe hinzufügen` below the stages, set apart from the last one:
  either a stage from a procedure's scope entry (`Aus Vorschrift`), or
  a free stage (`Freie Stufe`) with an optional short name.
- Stages without recorded work after the last stage with work can be
  moved up and down or removed. Nothing moves before a stage with work,
  and a running order keeps at least one stage.
- A free stage can carry a name, shown as `Stufe <n> · <name>`.
- Unlike the steps total, which moved the open tasks and unticked
  checklist items of removed stages to the new last stage, removal
  only takes stages with no work, so nothing moves.
- **BREAKING**: the edit form loses `Stufen gesamt` and the choice of a
  sequence. An order's sequence is fixed when it is created, and only
  its start step can still be changed in the edit form.

## Capabilities

### New Capabilities

### Modified Capabilities

- `task-tracker`: new requirement "Stages put together by hand";
  "Order record" (stage `name`, sequence fixed at creation, stages of
  an order without a sequence put together by hand), "Order forms"
  (the edit form without sequence choice and steps total), "Order page"
  and "Order details" (a free stage's name).

## Impact

- The `Stage` model gains `name`; a generated migration.
- `tasks/stages.py`: `StageChange` loses the steps total and the
  sequence change.
- New views and URLs for adding, moving and removing stages.
- The outline template, `lab.css`, and possibly `lab.js` for the
  composer's mode switch.
- The edit form, the order details, demo data and locales.

Affected tests: those of the order forms, start, model, journal and
outline. The README's passages on `Stufen gesamt` change too.
