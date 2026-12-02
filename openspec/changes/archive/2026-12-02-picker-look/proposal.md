## Why

A lab form shows two kinds of drop-down that look different once
opened. A searchable choice (Tom Select) opens the lab's own list:
the form's border, its colours in light and dark mode, the hover and
chosen option marked in the accent. A choice among a few fixed values,
such as an item's status or a unit, opens the browser's own list,
with the system's blue highlight and type, and its closed field has
the browser's arrow, which the searchable choice lacks. The owner
found the forms read as patched together (screenshots of the item
edit dialog, 2026-12-02) and chose to give both one look. The free-text
suggestion lists, the third kind, leave with `storage-locations`.

## What Changes

- `webapp/orgsyndb_web/static/lab.css`: native single choices on lab
  forms (`.lab-field select:not([multiple])`) take
  `appearance: base-select` where the browser supports it (inside
  `@supports (appearance: base-select)`), so their open list
  (`::picker(select)`) and options are styled as the searchable
  choice's list: the same border, radius, shadow, background, type,
  padding, option hover and chosen-option colours, in light and dark
  mode, and the same arrow in the closed field. Browsers without
  `base-select` keep today's rendering.
- `webapp/orgsyndb_web/static/lab.css`: a searchable single choice
  (`.ts-wrapper.single .ts-control`) shows the same arrow as the
  native choice, turned while its list is open.
- `webapp/orgsyndb_web/static/lab.js`: a form dialog leaves an
  Escape to an open native list, which closes alone; before, the
  dialog took the key first and asked to discard a changed form while
  the list stayed open.
- With `base-select`, Chrome opens a closed native choice's list on
  the arrow keys and waits for Enter, as a searchable choice does,
  instead of stepping to the next value at once. The owner's aim is
  one look and feel for both kinds of choice, so this is kept.
- No template or Python change. The list filters
  (`.filter-control select`) keep their own button-like look and are
  not touched.

## Why No Spec Changes

web-app "Searchable choices" says that choices among a few fixed values
stay native controls, and that a searchable choice and a native choice
look like the form's text fields: the same height, type size, border
and focus ring, in light and dark mode. A `select` with
`appearance: base-select` is still the native control: it submits,
validates and works without the script as before; only its rendering
changes, and the closed field keeps the text fields' height, type,
border and focus ring. Neither web-app "Form dialogs" nor "Widgets"
names how an open option list looks, and the owner's rule is that specs
fix no layout or styling details, so the shared look is not
requirement text. No other capability describes select rendering.
web-app "Searchable choices" says Escape on an open list closes the
list alone and only a further Escape acts on a dialog; the `lab.js`
guard makes native lists keep that too. No requirement names how the
arrow keys act on a closed native choice.

## Impact

- `lab.css` only. Every lab form with a status, unit, source, priority,
  quarter or similar fixed choice, in dialogs and on full pages.
- Chrome (the lab's browser) supports `base-select` from version 135;
  other browsers keep the system list. A mistake in the `::picker`
  rules could hide options or clip the list inside a dialog, so the
  check covers a choice near a dialog's bottom edge.

## Verification

- The test files of the page shell and forms pass with no test edited:
  `uv run pytest -q tests/test_form_pickers.py tests/test_form_dialogs.py tests/test_lab_script.py tests/test_shell.py`
  in `webapp/` (CSS has no tests of its own, by the owner's rule
  against cosmetic tests).
- Screenshots in Chrome, light and dark mode, before and after: the
  item edit dialog with its status list open and with its category
  list open, the new-batch form's unit list open, and a choice near a
  dialog's bottom edge open; the two open lists look alike, and the
  closed native and searchable choices show the same arrow.
- Keyboard check: a native choice opens with Enter or Space and the
  arrow keys move among options; Escape closes the list and leaves the
  dialog open.
