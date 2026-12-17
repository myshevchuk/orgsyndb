## 1. Tests

- [ ] 1.1 Browser: a main list's roving tab stop, the up and down
      arrows, `Pos1`, `Ende` and Enter on a row; Enter on a row's link
      follows the link
- [ ] 1.2 Browser: action menus open with the focus on the first item;
      arrows wrap; `Pos1` and `Ende`; Escape returns the focus; Tab
      leaves and closes
- [ ] 1.3 Server: menu roles, `aria-haspopup` and `aria-expanded` on
      the item list, the order details and a running order's page
- [ ] 1.4 Server and browser: no control in a stage's `summary`; the
      header still holds the procedure link and the arrange buttons;
      Enter and Space fold, Tab reaches the buttons
- [ ] 1.5 Server: the vocabulary page's navigation labels; no empty
      header cell on the new-procedure form

## 2. Main lists

- [ ] 2.1 Roving `tabIndex` on the rows, kept after swaps
- [ ] 2.2 `Pos1`, `Ende` and Enter in `MasterDetailController`

## 3. Action menus

- [ ] 3.1 Roles and `aria-haspopup` in the pop-up templates
- [ ] 3.2 `aria-expanded`, the first focus, arrow keys, `Pos1`, `Ende`,
      Escape and Tab in `PopoverAnchorController`

## 4. Stage headers

- [ ] 4.1 Move the procedure links and the arrange buttons out of the
      `summary`, keeping the header's alignment

## 5. Accessible names

- [ ] 5.1 `Stammdaten wählen` on the compact vocabulary navigation,
      with translations
- [ ] 5.2 A hidden `Aktionen` in the row form's last header cell

## 6. Close

- [ ] 6.1 Area and browser tests green
- [ ] 6.2 README passages on list keys and menus
- [ ] 6.3 Review, relay record, archive
