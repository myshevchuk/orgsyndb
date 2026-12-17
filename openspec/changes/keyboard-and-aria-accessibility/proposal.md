## Why

The lab is used with the keyboard as much as with the mouse, and the
audit of 2026-12-15 found that its most used controls fall short there:

- A main list's rows are all out of the tab order, so Tab cannot reach
  them. Inside the table only the up and down arrows work: no `Pos1`,
  `Ende` or Enter.
- The pop-up menus (`Aktionen`, a stage's `⋯`, `Entnahme buchen`,
  `Bestandsstatus`) carry no menu semantics. Opening one leaves the focus
  on its button, and the arrow keys do nothing in it.
- A stage's fold toggle on the order page, its `summary`, holds the
  procedure link and the buttons that move or remove the stage.
  Controls nested in a `summary` are announced and operated
  unreliably.
- The row forms' button column has an empty header.

## What Changes

- **Keys on main lists**: exactly one row is in the tab order: the
  row last focused, else the selected row, else the first shown row.
  The arrow keys up and down, `Pos1` and `Ende` move the focus at once
  and select the row once its details arrive. Enter on a row opens the
  record's own page, whatever links the row holds. Enter on a link or
  control in a row acts on that control alone.
- **Action menus**: every button-opened pop-up of links or buttons
  becomes a menu (`role="menu"` named by its button, `menuitem`,
  `group`) whose button carries `aria-haspopup` and `aria-expanded`,
  kept right through live updates while the menu is open.
  - Opening it puts the focus on its first item.
  - The arrow keys, `Pos1` and `Ende` move among the items; Enter
    chooses one.
  - Escape closes the menu and returns the focus to its button.
  - Tab closes the menu and moves on from its button.
- **Stage headers**: the procedure link and the buttons `Nach oben`,
  `Nach unten` and `Entfernen` move out of the stage's `summary` and
  out of what folds, so they show and take the focus whether the stage
  is folded or not. Folding stays as it is.
- **Accessible names**: every table header cell holds text, hidden
  from view where needed (`Aktionen` over a row form's buttons).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`:
  - "Main lists" gains the keys paragraph and two scenarios.
  - New requirement "Action menus".
  - New requirement "Accessible names".
- `task-tracker`: new requirement "Stage headers".

## Impact

- `src/orgsyndb_web/static/lab.js`: the `MasterDetailController`
  (roving tab order, `Pos1`, `Ende`, Enter) and the
  `PopoverAnchorController` (menu roles, `aria-expanded`, focus and
  keys).
- Templates of the pop-up menus:
  - `cotton/pane_head.html`
  - `tasks/outline.html`, `task.html`, `run_panel.html` and
    `run_records.html`
  - `inventory/item_list.html`
  - `collection/procedure.html` and `procedure_fields.html`
- `tasks/outline.html` and `lab.css` for the stage header.
- `collection/rows_form.html`.
- Templates of the main lists' rows, for each row's own page.
- Tests: `test_stimulus_controllers.py`, browser tests for lists,
  menus and stages, `test_order_outline.py`, the procedure form
  tests, and `test_browser_order_dialog.py`, which finds `Beginnen` by
  its button role.
