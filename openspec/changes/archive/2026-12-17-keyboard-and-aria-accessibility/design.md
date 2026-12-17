## Context

Wave 2.4 of the 2026-12-15 audit. The main lists share one
`MasterDetailController` in `lab.js`:
- `makeFocusable` gives every row `tabIndex = -1`;
- `_onKeydown` handles only the up and down arrows inside the table.

All pop-ups share the `PopoverAnchorController`, which only positions
them and closes them when an entry is chosen. Every pop-up uses the
native `popover` attribute with a `popovertarget` button.

The order page's stages are `details[data-task-stage]` whose `summary`
holds the stage identity, including `tasks/page.html#stage_procedure`
links, and the arrange buttons. The buttons submit forms outside the
`details` through `form="…"`.

## Goals / Non-Goals

**Goals:**
- One roving tab stop per main table, plus `Pos1`, `Ende` and Enter.
- The ARIA menu-button pattern on every pop-up of actions or links.
- No interactive content in any stage `summary`.
- No empty table header cell.

**Non-Goals:**
- Focus restoration when a dialog closes (`DialogController`).
- Visual changes beyond keeping the stage header aligned once its
  controls leave the `summary`.
- Keyboard handling of the lot tables or the vocabulary tables beyond
  what they already share with the main lists.

## Decisions

- **Enter opens the record's page.** That is the page its details
  pane's head links to. A row's first link is not it: an item without
  an article number links only its article, and a bulk row links the
  article before the vessel. Each row therefore names its record's page
  itself, in a data attribute the template renders.
  - Alternative: Enter re-selects the row. Rejected because selection
    already follows the arrow keys, so Enter would do nothing.
  - Enter on a link, button or control in the row is left to that
    element.
- **The tab stop follows the focus first, the selection second.**
  Keys move the focus at once but the selection only once the details
  arrive, and a failed load keeps the old selection. So the row that
  last had the focus keeps `tabIndex = 0`, and after a swap of the rows
  that drops it, the selected row (or the first shown row) takes it.
  Tab back into the table returns to where the user was.
- **Every opening focuses the first item, whether by pointer or by
  key.** A focus ring still shows only for keyboard use, since the
  browser applies `:focus-visible`. One rule is simpler to test than
  telling key-opened menus from click-opened ones.
- **Tab closes the menu and moves on from its button.** The native
  popover puts the pop-up after its button in the tab order, so
  closing the menu and focusing the button before the browser's own
  Tab gives the expected next element.
- **`Bestandsstatus` is a menu too.** Its entries are links that filter
  the list; `aria-current` keeps marking the one in force.
- **The stage header keeps `details`/`summary`.** The procedure link
  and the arrange buttons move out of the `details` into a sibling in
  the stage's `li`, placed on the header's line. Content after the
  `summary` inside `details` hides when folded, so they cannot stay
  there. The sibling comes before the `details` in the source, so the
  buttons sit just before the toggle in the tab order and never behind
  an unfolded stage's body; the grid places them at the line's end.
  A header button does not fold the stage itself; after a move, which
  stage is unfolded follows the current-stage rule as before.
  - Alternative: replace `details` with a button and
    `aria-expanded`. Rejected because folding, its remembered state
    and `open` on the current stage already rely on `details`.
  - The `order-outline#hold` action stays on the `summary`.
- **The vocabulary navigations keep their one label.** The brief
  asked for distinct labels. But the two hold the same links, only one
  shows at a time, and WAI-ARIA practice gives navigations with
  identical content the same label. Renaming one would describe a
  difference that does not exist.
- **A general header rule.** The rule covers every header cell, not
  just the one row form. Rendered pages show no other empty header
  today, so the rule costs nothing and keeps it so.

## Risks / Trade-offs

- [Focus moves on every menu opening] → some pointer users see the
  focus land on the first item. Mitigated by `:focus-visible`: no ring
  after a click.
- [Moving controls out of the `summary` can shift the header layout]
  → the UI specialist keeps alignment and checks it on screenshots at
  1680 px, light and dark.
- [A live update morphs `Bestandsstatus` while its menu is open] → the
  template renders `aria-expanded="false"`, which the morph would copy
  over the open state. The controller sets the state again after each
  swap while the menu is open. A browser test covers this.
