# Design: Behaviour fixes before the beta

## Goods receipt

The goods receipt is decided by the form's address, not its input: the request's query names `source=bought` and no `step` (the view reads `request.GET`, which a dialog post keeps in its action URL). `Neue Charge` at `/lab/inventory/batches/new/` may still post `source=bought` as its choice and keeps the choice on a validation retry; a posted number there stays refused for a bought batch. A `step` takes precedence: the form is `Neue Charge` with `hergestellt`, as the form and `bookings` already require. In receipt mode `BatchForm` drops the `source` field and the made-only fields and cleans the source as bought; the template drops their `show_when` conditions, since the conditional-fields controller treats a missing source as `made` and would hide the supplier fields.

Rejected: deciding receipt mode from the posted `source` (a `Neue Charge` retry would turn into a receipt and lose the choice).

## Level after a first delivery

The preview must show the level the item list shows once the delivery is booked. For an item whose level before is `undelivered` (active, no use above zero), the preview computes the level after with the same function as the list, `figures.figures_of`, for the quantity after, no entered values, and the counted rows of the item so far on the form as deliveries in the quarter of the form's date, as of today. This covers own use (the list adds it to use the same way), the projection of a first year's mean (`_quarter_mean`), a back-dated delivery (mean over the days since that quarter began) and a delivery dated so long ago that the item turns `dormant`. `delivery_preview` therefore takes the form's date; the open-delivery form requests the preview when its date changes too (`delivery-rows` controller in `lab.js`). Items with use keep the current rule (their mean before the booking), as the spec has it.

Worked outcomes, 10 containers, booked 2026-12-05:

| Delivered | After | Level after |
|---|---|---|
| 2 | 8 | ausreichend |
| 4 | 6 | beobachten |
| 6 | 4 | niedrig |
| 8 | 2 | kritisch |
| 10 | 0 | aufgebraucht |

Dated 2026-07-01, 4 of 10 leaves 6 with a mean of about 2.31 per quarter: `ausreichend`.

Rejected: a fixed rule "the counted rows are this quarter's use" (disagrees with the list for back-dated deliveries and at the end of a 92-day quarter).

## Formula and molar mass from the molfile

`registry/structures.py` gains `derived(molfile) -> (formula, mw)` using `rdMolDescriptors.CalcMolFormula` and `Descriptors.MolWt`, the latter quantized to `0.01` half up. `Substance.save()` (which already redraws `structure_svg` from the molfile) sets the formula, and the molar mass unless `mw_override` is set, whenever the molfile is non-empty, so forms, admin, `registry_load` and `registry_import` all derive; it clears `mw_override` when the molfile is empty. `mw_override` is a new `BooleanField` (default false). The snapshot carries it as `true` or `false` beside `mw`, and `registry_load` restores it, so copying a registry (README) keeps an override. The site's tools read named values of a substance and ignore others (`tools/pipeline.py` `COMPOUND_VALUES`, `tools/validate.py` `SUBSTANCE_TEXTS`); the snapshot format stays `1`. The checked-in demo registry `webapp/demo/registry.json` is brought to the derived values (six molar masses change by 0.01, such as ethyl cinnamate 176.21 → 176.22; all formulas already match) and gains `mw_override: false`, with its digest recomputed, so the round-trip and demo tests hold.

A molfile from which RDKit derives no molar mass above zero (wildcard atoms only) is refused at the structure field unless the override is set; `structures.derived` reports it, and the form's `clean_molfile` and the model validation used by `registry_load` refuse it. The substance form renders the formula disabled with the note `aus der Strukturformel` when the bound substance has a molfile and the remove box is unchecked, and the molar mass the same way unless the box `Molmasse abweichend von der Strukturformel` is checked; a small controller (or the existing conditional-fields one) unlocks the molar mass when the box is ticked. On a new substance, or when a file is chosen, the box appears with the file field; typed values are overridden by the model on save unless it is checked. Removing the structure leaves the last derived values in place, editable from then on.

Where the drawn structure differs from the substance as kept (a salt drawn as its free base, a hydrate without water), the user sets the override and types the molar mass; the formula still follows the drawing. RDKit's average molar mass rounded to two places matches the collection's practice (`148.16`). SMILES and an InChIKey stay out of this change (STATE.md keeps them open).

## Fixes without a spec change

- F7-1: in `_vessel_movement`, after the conditional `update(opened_on=day)` succeeds, reload the vessel and `save(update_fields=["opened_on"])` through `_attributed`, keeping the conditional update as the race guard (or replace it by a locked read and attributed save; the vessel row is already locked by the booking).
- F7-2: views saving a `ModelForm` skip only the write when `not form.has_changed()`, as `tasks/steps.py` does, and still call `saved()`: the page redirect, the dialog's `204` with `lab-saved`, the success message and the sub-dialog's silence stay as they are. A substance whose stored formula or molar mass no longer matches its molfile (saved before this change) is brought into line on reseed, not on an unchanged form save.
- L9-1: `registry/views.py:91` and `inventory/views/categories.py:79` reject values holding `\x00` as unknown keys before the query.
- Rejected from the audit: F7-4 (history without user on `registry_load`/`registry_import`): both are setup commands with nobody behind them; an empty user means "the system", and `registry_import` leaves with the collection (task 4d).
