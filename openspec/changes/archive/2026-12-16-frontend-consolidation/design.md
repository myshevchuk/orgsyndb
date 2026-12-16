## Context

Wave 1.2 of the December audit. The brief treats the work as a
preserving refactor; all of it is, except the preview answers, which
add a notice and so a requirement. The browser tests and the Node
controller tests under `src/tests/` cover the listeners being moved.

## Goals / Non-Goals

**Goals:** one rule or controller per concern, so Waves 2–4 restyle
and extend in one place; no visible change apart from the preview
notice.

**Non-goals:** visual design choices, layout below 1650 px, URLs, the
names or contracts of `OrgSynLab`'s pure helpers.

## Decisions

- **Controllers on the elements that own the behaviour.** Each former
  document listener becomes a controller attached where its markup
  lives (`data-controller="tabs"` on a tab widget, `back-link` on the
  shell, and so on). A controller found nowhere on a page costs
  nothing; a document listener ran on every page.
- **One `tabs` controller** for the work tabs and the run tabs. The
  run tabs keep their per-stage memory and hold flag as values of the
  controller, not a module-level `Map`.
- **Tokens before selectors.** Buttons and badges read custom
  properties (`--button-*`, `--badge-*`) set once on `.lab-button` and
  `.badge`; context rules set only the properties that differ. Each
  primitive's computed size is checked before and after in a browser at
  1680×1050, light and dark.
- **Preview notices reuse the dialog's notice slot.** The fetcher
  dispatches `lab:preview-failed` with the status; the dialog
  controller shows the notice, so the slot and its removal stay in one
  place. A 401 maps to the existing session notice.
- **Arrow stepping: a held key requests on pause.** Each key press
  requests at once, as now; the presses a held key repeats
  (`event.repeat`) move the focus only, and the row reached requests
  once they have stopped for 150 ms. Separate quick presses keep their
  own requests, which htmx's sync already replaces.
- **Live-list guards** find the rows bodies from the master-detail
  controllers' `rows` values instead of a fixed `#item-rows`.

## Risks / Trade-offs

- Moving listeners onto controllers changes when they attach: after
  Stimulus connects, not at script load. Markup swapped in by htmx is
  connected by Stimulus as before; the browser tests cover tabs,
  back links, checklists and order jumps.
- Consolidated CSS can shift a pixel unseen. Mitigation: computed
  style comparison of each primitive in its contexts before and after.
