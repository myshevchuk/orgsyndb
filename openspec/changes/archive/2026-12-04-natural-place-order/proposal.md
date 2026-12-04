## Why

Storage places (`StoragePlace`) are currently ordered by term `key` at each
level of `tree_order`, so numbered siblings appear lexicographically
(`Box 1`, `Box 16`, `Box 2`; `Fach 1`, `Fach 10`, `Fach 2`) on the storage
places vocabulary page, in list filters, and in form pickers.

## What Changes

- Order `StoragePlace` siblings at each tree level by `label_order` (using
  `sort_value(term.shown_label)` — case-insensitive natural text order with
  digit runs compared by integer value — then `term.key` as tie-breaker),
  while leaving other vocabularies' `tree_order` (key order) unchanged.
- Applies uniformly everywhere `tree_order` orders `StoragePlace`: the
  storage places vocabulary page, `offered_places()` in list filters, and
  `TermChoiceField` / `TermForm` pickers.

## Impact

- Specs: `openspec/specs/end-product-inventory/spec.md` (`Storage places`).
- Backend: `webapp/inventory/models.py` (`StoragePlace.natural_tree_order =
  True`), `webapp/vocabulary/models.py` (`tree_order`).
- Tests: `webapp/tests/test_storage_places.py`.
