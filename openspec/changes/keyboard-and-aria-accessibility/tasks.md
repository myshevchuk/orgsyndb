## 1. Tests

- [x] 1.1 Browser: a main list's roving tab stop, the up and down
      arrows, `Pos1`, `Ende` and Enter on a row; Enter on an unnumbered
      item's row and on a bulk row opens the record's own page; Enter
      on a row's link follows the link
- [x] 1.2 Browser: action menus open with the focus on the first item;
      arrows wrap; `Pos1` and `Ende`; Escape returns the focus; Tab
      leaves and closes; `Bestandsstatus` stays open and expanded through
      a live update
- [x] 1.3 Server: menu roles and names, `aria-haspopup` and
      `aria-expanded` on the item list, the order details and a running
      order's page; `test_browser_order_dialog.py` finds `Beginnen` as
      a menu item
- [x] 1.4 Server and browser: no control in a stage's `summary`; the
      header still holds the procedure link and the arrange buttons
      outside what folds; Enter and Space fold, Tab reaches the buttons
      of a folded stage
- [x] 1.5 Server: the reagents form's hidden `Aktionen` header and
      no empty header cell

## 2. Main lists

- [x] 2.1 Roving `tabIndex` on the rows, kept after swaps
- [x] 2.2 `Pos1`, `Ende` and Enter in `MasterDetailController`
- [x] 2.3 Each main list's row names its record's own page

## 3. Action menus

- [x] 3.1 Roles and `aria-haspopup` in the pop-up templates
- [x] 3.2 `aria-expanded` (kept through live updates), the first
      focus, arrow keys, `Pos1`, `Ende`, Escape and Tab in
      `PopoverAnchorController`

## 4. Stage headers

- [x] 4.1 Move the procedure link and the arrange buttons out of the
      `details`, keeping the header's alignment

## 5. Accessible names

- [x] 5.1 A hidden `Aktionen` in the row form's last header cell

## 6. Close

- [x] 6.1 Area and browser tests green
- [x] 6.2 README passages on list keys and menus
- [x] 6.3 Review, relay record, archive
