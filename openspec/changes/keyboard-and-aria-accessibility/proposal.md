## Why

The lab is used with the keyboard as much as with the mouse, and the
audit of 2026-12-15 found that its most used controls fall short there:

- A main list's rows are all out of the tab order, so Tab cannot reach
  them. Inside the table only the up and down arrows work: no `Pos1`,
  `Ende` or Enter.
- The pop-up menus (`Aktionen`, a stage's `⋯`, `Entnahme buchen`,
  `Lagerstatus`) carry no menu semantics. Opening one leaves the focus
  on its button, and the arrow keys do nothing in it.
- A stage's fold toggle on the order page, its `summary`, holds the
  procedure link and the buttons that move or remove the stage.
  Controls nested in a `summary` are announced and operated
  unreliably.
- The vocabulary pages have two navigation landmarks with the same
  label, and the row forms' button column has an empty header.

## What Changes

- **Keys on main lists**: the selected row, or the first shown row
  when none is selected, is the only row in the tab order, so Tab
  lands on the selection. The arrow keys up and down, `Pos1` and
  `Ende` select and focus rows. Enter on a row opens the record's
  page. Enter on a link or control in a row acts on that control
  alone.
- **Action menus**: every button-opened pop-up of links or buttons
  becomes a menu (`role="menu"`, `menuitem`, `group`) whose button
  carries `aria-haspopup` and `aria-expanded`.
  - Opening it puts the focus on its first item.
  - The arrow keys, `Pos1` and `Ende` move among the items; Enter
    chooses one.
  - Escape closes the menu and returns the focus to its button.
  - Tab closes the menu and moves on from its button.
- **Stage headers**: the procedure links and the buttons `Nach oben`,
  `Nach unten` and `Entfernen` move out of the stage's `summary` into
  the stage's header beside it. Folding stays as it is.
- **Accessible names**: every table header cell holds text, hidden
  from view where needed (`Aktionen` over a row form's buttons). The
  vocabulary page's two navigations are labelled `Stammdaten` and
  `Stammdaten wählen`.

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
- `registry/vocabulary.html` and `collection/rows_form.html`.
- Locale files for `Stammdaten wählen` (`Choose master data`) if it is
  new.
- Tests: `test_stimulus_controllers.py`, browser tests for lists,
  menus and stages, `test_order_outline.py`,
  `test_registry_pages.py`, and the procedure form tests.
