# Change: Behaviour fixes before the beta

## Why

The 1.0-beta goal "Daily inventory work is complete" (`openspec/ROADMAP.md`) leaves three gaps the owner decided on 2026-12-05, and the stack audit of the same day found a few defects in behaviour already in force:

- `Wareneingang` opens with `gekauft` chosen but still offers `hergestellt`, though goods received are always bought (STATE.md "Goods receipt is bought only").
- While an item has never been delivered, the open-delivery preview keeps showing `noch nie abgegeben` after a count is entered, so the user cannot see what level the first delivery leads to (STATE.md "A new item's level in the delivery preview").
- A substance's formula and molar mass are typed by hand and never checked against its structure, yet the molar mass converts mg to µmol in bookings and figures, so a typo books wrong amounts silently (stack audit F8-1; STATE.md "Formula and molar mass from the structure").
- Defects against the change-history and list requirements already in force: a bought vessel's opening date is set without a history entry (audit F7-1); saving a form without a change writes an empty history entry (F7-2); a NUL character in a list's group or class filter answers 500 (L9-1).

## What Changes

Correcting article and delivery-note numbers, first planned here on `Artikel bearbeiten`, is left out: the owner decided on 2026-12-05 that it belongs under `Wartung` with the affected delivery notes listed and corrected on confirmation (STATE.md "Correcting numbers under Wartung").


- **Goods receipt bought only.** `/lab/inventory/batches/new/?source=bought` (`Wareneingang`, decided by the form's address) offers no source choice and always saves a bought batch, showing only the bought batch's fields. `Neue Charge` keeps the choice and its live switching; a task step's batch stays made.
- **A first delivery's level in the preview.** On the open-delivery form, a counted row of an item whose level is `undelivered` shows the level the item will have once the form's counted rows are booked on the form's date, computed as the item list computes it, instead of `undelivered`; the preview follows the date. Items with use keep today's rule. The historical note form, which books no stock, is unchanged.
- **Formula and molar mass from the structure.** While a substance has a molfile, each save sets its formula and molar mass from it with RDKit (molecular formula; average molar mass rounded to two places); the substance form shows both read-only then. A new flag `mw_override`, set with the check box `Molmasse abweichend von der Strukturformel`, keeps a typed molar mass where the substance as kept differs from its drawing, such as a salt or hydrate. Without a molfile both stay typed. This holds for every save path: forms, admin, snapshot load and collection import.
- **History and list fixes (no spec change).** The opening date of a bought vessel is saved with an attributed history entry; form saves that change nothing write no history entry; a NUL character in `group` or `class` is treated as an unknown key (empty list) instead of a server error.

## Capabilities

### Modified Capabilities
- `end-product-inventory`: `Inventory forms` (`Wareneingang` without a source choice), `Delivery rows` (level after a first delivery).
- `lab-registry`: `Substances` (formula and molar mass derived from the molfile, `mw_override`), `Registry forms` (both read-only while a molfile is kept, the override check box, a structure without a molar mass refused), `Snapshot` (`mw_override`).

## Impact

- Apps: `inventory` (forms, views for batches and delivery notes, `figures.py`, `bookings.py`, templates, German locale), `registry` (models, forms, structures, views, templates, German locale), and views saving forms across `inventory`, `registry`, `journal`, `tasks`.
- One schema migration: `Substance.mw_override` (boolean, default false), with its history field. Demo data is reseeded, not converted: substances with a molfile get derived values on their next save or reseed.
- README: the substance form section (formula and molar mass typed by hand) and the goods receipt section (`Wareneingang` opening with `gekauft` chosen) change; Codex doc-writer pass.
- `webapp/demo/registry.json`: six derived molar masses, `mw_override`, digest.
