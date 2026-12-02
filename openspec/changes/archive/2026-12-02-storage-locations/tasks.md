## 1. Model and vocabulary

- [x] 1.1 `BaseTreeTerm` without the lock, `TreeTerm(Term, BaseTreeTerm)` keeps instance and bulk locking; `inventory.StoragePlace` with history, three levels at most, `path`; `Item.place` replacing compartment and box; `Vessel.location` as a key; migration removing the text columns and adding the keys on the models and their histories; checked on a populated demo database
- [x] 1.2 Page `/lab/registry/storage-places/` with parents and term forms (depth refused at a box; uses: items and vessels); Stammdaten menu entry; admin

## 2. Forms and lists

- [x] 2.1 Place choice (searchable, by path) on the new-item, item edit, new batch, new vessel, transfer and vessel edit forms; delivery and open-delivery rows show the path
- [x] 2.2 Item list: `Lagerort` column, `place` filter including what is under it, offered places with their ancestors; item page, details, note page and history show the path
- [x] 2.3 Bulk list and lists by substance: `location` by key including the place and what is under it, offered places per list, the value in force and unknown keys; vessel list (no new filter), vessel pages and details: paths shown and sorted; location summary by place

## 3. Demo, tests, documents

- [x] 3.1 Demo data: a tree of places with both labels, the same whatever the language; `--replace` removes them; reseed
- [x] 3.2 Database diagram: grid slot and expected tables for `inventory_storageplace` and its history, the self link, `inventory_item.place_id` and `inventory_vessel.location_id`; regenerate
- [x] 3.3 Tests (test writer)
- [x] 3.4 German translations; README (doc writer)
- [x] 3.5 Browser check: new item with a place, item list filter by a compartment, the places' page, a vessel's location
