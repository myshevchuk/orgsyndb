## Why

The owner found a procedure's sections hard to read when every one but
the procedure text opens closed (browser check, 2026-12-13). A scenario
of "Procedure pages" states that the screen shows `Anmerkungen` closed,
a layout detail that stands in the way.

## What Changes

- A procedure's page opens every section; folding and `Alle
  aufklappen` / `Alle zuklappen` stay.
- "Procedure pages": the scenario "A procedure on paper" no longer says
  that the screen shows `Anmerkungen` closed.

## Capabilities

### New Capabilities

### Modified Capabilities

- `procedures`: the print scenario of "Procedure pages" drops the screen
  state of `Anmerkungen`.

## Impact

The procedure view's section list, two browser tests that assumed
closed sections, and the README's sentence on folded sections if it
has one.
