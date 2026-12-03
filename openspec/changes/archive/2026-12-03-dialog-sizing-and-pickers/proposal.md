# Plan: Dialog sizing and picker polish

## Objective

Refine form dialog proportions, delivery-row picker stability, and optional
picker placeholder hiding:

1. **More compact dialogs** (C2): tighten dialog type size, field spacing,
   header/footer padding, and textarea heights so typical dialogs fit within
   a desktop viewport without scrolling and tall forms (`Neue Substanz`) need
   less scrolling, while delivery note sheets continue scrolling their rows as
   an agreed exception.
2. **Short/narrow forms are not oversized** (C2): add a `compact` width
   (`22rem`) for single-field short forms such as `article_number`, and apply
   the `compact`/`narrow` width caps to standalone form pages as well as
   dialogs.
3. **Stable `"Gebinde"` picker width in delivery rows** (C2): give
   `.note-lines` `table-layout: fixed` with fixed widths on batch, count,
   preview, and action columns and `min-width: 0` on Tom Select wrappers so
   choosing a long or short item label never resizes the table columns.
4. **Immediate hiding of `"–"` on focus/open** (C6 follow-up): hide the empty
   `"–"` item in single Tom Select pickers immediately via CSS
   (`:is(.focus, .input-active, .dropdown-active)`) rather than waiting for
   Tom Select's `onType` delay, and remove the now-unneeded `ts-typing` JS
   helper.

## Why No Spec Changes

Every living requirement under `openspec/specs/` stays true. Dialog dimensions,
padding, type scale, table column layout, and hiding the empty placeholder
while a picker is focused are stylesheet/presentation details; specs describe
behaviour rather than pixel measurements (see `openspec/STATE.md` "Specs that
fix layout").

## Verification

- Run `uv run pytest tests/test_form_pickers.py tests/test_form_dialogs.py tests/test_inventory_dialogs.py tests/test_delivery_rows.py tests/test_inventory_colours.py tests/test_widgets_print.py tests/test_stimulus_controllers.py -q` in `webapp/`.
- Confirm `lab.css` brace balance and new CSS assertions in `test_form_pickers.py` and `test_delivery_rows.py`.
- Cross-provider review by Codex `gpt-6.2-sol` (`xhigh`) before archiving.
