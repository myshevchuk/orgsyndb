## 1. Goods receipt bought only

- [x] 1.1 Tests: `Wareneingang` renders no source choice and no made-only fields, and its supplier fields carry no `show_when`; posting `source=made` and a number to `?source=bought` saves a bought batch without number; a receipt validation retry stays a receipt; a plain `Neue Charge` post with `gekauft` stays `Neue Charge` on retry; `?step=<id>&source=bought` gives a made batch form.
- [x] 1.2 `BatchForm` and the batch-new view: goods-receipt mode fixes the source to bought; template shows no source field there.

## 2. Level after a first delivery

- [x] 2.1 Tests for `figures.delivery_preview` (pure): undelivered item, counts 2, 4, 6, 8, 10 of 10 booked 2026-12-05 give ok, watch, low, critical, out; two rows of one item chain their use; back-dated 2026-07-01 with 4 gives ok; a date two years back gives dormant; 67 of 200 on 2026-12-31 gives ok; each equals `figures_of` after booking; items with use unchanged; historical previews unchanged.
- [x] 2.2 View test: the open-delivery preview answer shows `10 → 8` with `ausreichend` for the spec scenario.
- [x] 2.3 Implement in `delivery_preview` (taking the form's date) and its view; the `delivery-rows` controller requests the preview when the date changes.

## 4. Formula and molar mass from the structure

- [x] 4.1 Tests: `structures.derived` on cinnamic acid gives `C9H8O2` and 148.16; a save with molfile overrides typed formula and mw (form, admin, snapshot load) unless `mw_override`; the override keeps the typed mw and is cleared with the molfile; the snapshot carries and `registry_load` restores `mw_override`; a wildcard-only molfile is refused at the structure without the override and accepted with it; form renders formula and mw read-only with `aus der Strukturformel` while a molfile is kept, and the mw editable with the box checked.
- [x] 4.2 Add `mw_override` with its migration; implement `derived`, `Substance.save`, the substance form, template and controller wiring; German translations.
- [x] 4.3 Bring `webapp/demo/registry.json` to the derived values with `mw_override: false` and its digest; run the registry load, demo record and demo-data tests (`-m demo_data`).

## 5. History and list fixes

- [x] 5.1 Tests: a first withdrawal from a sealed bought vessel writes a history entry for `opened_on` naming the user; saving each edit form without a change adds no history entry and answers as a save does (page redirect and message; dialog `204` with `lab-saved`); `?group=%00` and `?class=%00` answer 200 with an empty list on the registry, intermediates and chemicals lists.
- [x] 5.2 Implement F7-1, F7-2 (every view the audit lists), L9-1.

## 6. Docs

- [x] 6.0 README: substance form (formula and molar mass from the structure, the override) and goods receipt (no source choice); Codex doc writer.

## 7. Close

- [x] 6.1 Area tests green; `makemessages`/`compilemessages` for new strings.
- [x] 6.2 Update `openspec/STATE.md`: remove "Goods receipt is bought only", "A new item's level in the delivery preview", "Formula and molar mass from the structure" (keep its open SMILES/InChIKey point as a short item); ROADMAP unchanged.
- [ ] 6.3 Review, archive, push, CI, squash-merge into `develop`.
