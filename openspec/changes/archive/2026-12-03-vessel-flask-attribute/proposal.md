## Why

`VesselKind` currently conflates a container attribute (`Kolben` / `Flask`,
`Vessel.flask`) with the three substance/stock kinds (`Endprodukt`,
`Zwischenprodukt`, `Handelschemikalie`). As a result:

- A reaction flask of an end product or intermediate loses its substance kind
  in `Vessel.kind`, so filtering `/lab/inventory/vessels/` by
  `kind=end-product` or `kind=intermediate` hides flasks of those substances.
- `Kolben` appears beside substance kinds in the vessel list's `Art` filter
  instead of as an independent `Nur Kolben` (`flask=1`) filter matching the
  bulk and intermediate lists.

## What Changes

- **Remove `FLASK` from `VesselKind`**: `VesselKind` holds only
  `END_PRODUCT`, `INTERMEDIATE`, and `COMMERCIAL`. `Vessel.kind` derives
  solely from the vessel's substance and batch (`Endprodukt` when the
  substance has an article, else `Zwischenprodukt` for a made batch and
  `Handelschemikalie` for a bought batch), whether `flask` is true or false.
- **Vessel list `flask=1` filter**: `/lab/inventory/vessels/` adds a
  `Nur Kolben` (`Flasks only`, `flask=1`) checkbox filter beside `kind` and
  `empty=1`, matching the bulk and intermediate lists. `kind=flask` is no
  longer a valid kind and is ignored (and dropped from `HX-Push-Url`).
  `flask=1` is preserved in `HX-Push-Url` and `HX-Replace-Url` alongside
  `kind` and `empty=1`.
- **Display `Kolben` as a container attribute**:
  - In `vessel_list.html`, `batch_list.html`, `batch_page.html`, and
    `item_page.html`: show `vessel.kind_label` together with a `Kolben`
    (`Flask`) badge when `vessel.flask` is true.
  - In `vessel_page.html` and `vessel_pane.html`: show `Art` (`Kind`) as
    `vessel.kind_label`, and when `vessel.flask` is true show a separate
    `Behälter` (`Container`) row with `Kolben` (`Flask`).
  - In `vessel_label()` (`webapp/inventory/forms.py`, filling form picker):
    include `Kolben` (`Flask`) alongside `vessel.kind_label` when
    `vessel.flask` is true (e.g. `KL0412 #<id> · Endprodukt · Kolben · 2 g`).

## Impact

- Specs: `openspec/specs/end-product-inventory/spec.md` (`Inventory forms`,
  `Vessels`, `Vessel list`, `Vessel page`, `Live inventory lists`).
- Backend: `webapp/inventory/models.py`, `webapp/inventory/views/vessels.py`,
  `webapp/inventory/forms.py`,
  `webapp/inventory/locale/de/LC_MESSAGES/django.po` (and `.mo`).
- Templates: `webapp/inventory/templates/inventory/vessel_list.html`,
  `webapp/inventory/templates/inventory/vessel_page.html`,
  `webapp/inventory/templates/inventory/vessel_pane.html`,
  `webapp/inventory/templates/inventory/batch_list.html`,
  `webapp/inventory/templates/inventory/batch_page.html`,
  `webapp/inventory/templates/inventory/item_page.html`.
- Tests: `webapp/tests/test_inventory_vessels.py`,
  `webapp/tests/test_inventory_lists.py`,
  `webapp/tests/test_inventory_live_lists.py`,
  `webapp/tests/test_inventory_forms.py`,
  `webapp/tests/test_inventory_detail.py`,
  `webapp/tests/main_lists_support.py`.
