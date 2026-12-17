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
- No empty table header cell and no two navigation landmarks with the
  same label.

**Non-Goals:**
- Focus restoration when a dialog closes (`DialogController`).
- Visual changes beyond keeping the stage header aligned once its
  controls leave the `summary`.
- Keyboard handling of the lot tables or the vocabulary tables beyond
  what they already share with the main lists.

## Decisions

- **Enter opens the record's page.** That is the page its details
  pane's head links to: for most lists the row's first link; for the
  planning list, the article's page.
  - Alternative: Enter re-selects the row. Rejected because selection
    already follows the arrow keys, so Enter would do nothing.
  - Enter on a link, button or control in the row is left to that
    element.
- **The tab stop follows the selection, not only the focus.** The
  selected row (or the first shown row) is the row with
  `tabIndex = 0`, kept after every swap of the rows. Tab back into the
  table therefore returns to the selected record.
- **Every opening focuses the first item, whether by pointer or by
  key.** A focus ring still shows only for keyboard use, since the
  browser applies `:focus-visible`. One rule is simpler to test than
  telling key-opened menus from click-opened ones.
- **Tab closes the menu and moves on from its button.** The native
  popover puts the pop-up after its button in the tab order, so
  closing the menu and focusing the button before the browser's own
  Tab gives the expected next element.
- **`Lagerstatus` is a menu too.** Its entries are links that filter
  the list; `aria-current` keeps marking the one in force.
- **The stage header keeps `details`/`summary`.** The procedure link
  and the arrange buttons move into a sibling container in the stage's
  header row.
  - Alternative: replace `details` with a button and
    `aria-expanded`. Rejected because folding, its remembered state
    and `open` on the current stage already rely on `details`.
  - The `order-outline#hold` action stays on the `summary`.
- **Two navigation labels, not one landmark.** Only one of the two
  vocabulary navigations shows at a time. The compact one shown in a
  narrow window gets the label `Stammdaten wählen`.
  - Alternative: merge them into one `<nav>`. Rejected because it
    reorders the narrow layout for no gain at the target width.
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
- [A menu inside a `form`'s live update] → roles and `aria-expanded`
  are set in the templates where possible, so a morph keeps them.
  Focus handling lives in the controller.
