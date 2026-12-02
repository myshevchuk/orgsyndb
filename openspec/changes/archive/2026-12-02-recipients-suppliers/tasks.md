## 1. Model and vocabularies

- [x] 1.1 `inventory.Recipient` and `inventory.Supplier` with history; `DeliveryNote.recipient`, `Movement.recipient` and `Batch.supplier` as protected foreign keys; the own-use constraint on `recipient IS NULL`; migration removing the text columns and adding the keys on the models and their histories; checked on a populated demo database
- [x] 1.2 Pages `/lab/registry/recipients/` and `/lab/registry/suppliers/` and term forms (flat; uses: notes and deliveries naming the term, batches); Stammdaten menu entries; admin for the new models and the batch, vessel and delivery-note admins' searches

## 2. Forms, bookings and lists

- [x] 2.1 Searchable recipient choice on the new delivery note, note edit and open-delivery forms (own-use check box kept); searchable supplier choice on the new-batch and batch edit forms; a shared term field for `BaseTerm` models
- [x] 2.2 Open deliveries grouped by recipient record, ordered by shown label; collection form by `?recipient=<key>`; bookings take the records
- [x] 2.3 Delivery list, batch list and lists by substance: `q` in both labels; commercial list `supplier=<key>`, suppliers in use offered by shown label, the supplier summary by record; vessel and bulk lists and all pages show the shown label; change histories show the current label, `–` for a deleted term
- [x] 2.4 Overview recipients by record (two records of one label are two); planning orders keyed by kind and record, so a note id and a recipient id never merge

## 3. Demo, tests, documents

- [x] 3.1 Demo data: recipients (both labels) and suppliers as terms, created first with dated histories, the same whatever the language; `--replace` removes them after their references; a term alone counts as lab data; note numbering keeps its order; reseed
- [x] 3.2 Database diagram: grid slots for `inventory_recipient` and `inventory_supplier`, both in the expected tables and their history tables in the history set, the three nullable keys drawn; regenerate
- [x] 3.3 Tests (test writer)
- [x] 3.4 German translations; README (doc writer)
- [x] 3.5 Browser check: open-delivery form and collection, new batch with a supplier, commercial list supplier filter, both pages
