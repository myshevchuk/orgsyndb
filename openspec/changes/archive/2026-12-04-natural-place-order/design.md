## Design

- Add class attribute `natural_tree_order = True` on `StoragePlace` in
  `webapp/inventory/models.py`.
- In `tree_order` (`webapp/vocabulary/models.py`), select the sibling sort
  key:
  ```python
  order_key = (
      label_order
      if every and getattr(type(every[0]), "natural_tree_order", False)
      else lambda each: each.key
  )
  ```
  `label_order` (`(sort_value(term.shown_label) or (), term.key)`) already
  uses `orgsyndb_web.lists.sort_value`, which compares digit runs by integer
  value and text case-insensitively, so `Box 1`, `Box 2`, `Box 16` and
  `Fach 1`, `Fach 2`, `Fach 10` sort naturally in the active language, with
  `term.key` breaking equal-label ties deterministically.
- Other tree vocabularies (`Group`, `ChemicalClass`, `ReactionType`) do not
  set `natural_tree_order`, so their `tree_order` (and registry snapshots)
  remain in key order.
