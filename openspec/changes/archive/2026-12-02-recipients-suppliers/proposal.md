## Why

The owner decided (2026-12-02) that fields naming recurring things are
chosen from pre-created records instead of typed. A delivery's
recipient and a bought batch's supplier are free text today: the
open-delivery form suggests earlier recipients in a `datalist`, the
supplier has no suggestions at all, and two spellings of one recipient
are two recipients for grouping, collecting and planning. Third of
four changes (after `picker-polish` and `article-categories`;
`storage-locations` follows).

## What Changes

- Two new flat vocabularies kept by the inventory, the recipients
  (`Empfänger`) and the suppliers (`Lieferanten`), with pages
  `/lab/registry/recipients/` and `/lab/registry/suppliers/` and term
  forms like the article categories, listed under Stammdaten.
- A delivery note's and a delivery's recipient, and a bought batch's
  supplier, become references to those terms, or none; the forms
  choose them in searchable pickers.
- Open deliveries group by the recipient record; the collection form
  takes the recipient's key, `?recipient=<key>`.
- Lists, pages, the overview and the change histories show the shown
  label; filters take keys; text search looks in both labels.
- The demo data writes its recipients and suppliers as terms; no data
  migration (the demo is reseeded).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: new Recipients and suppliers; Item
  movements, Delivery notes, Delivery list, Inventory forms, Batches,
  Batch list, Lists by substance, Open deliveries.
- `lab-registry`: Registry pages (two new vocabulary pages).
- `lab-demo`: Language of the demo texts.
- `database-diagram`: Tables and columns (two new tables).

## Impact

- `inventory/models.py` (`Recipient`, `Supplier`; `DeliveryNote`,
  `Movement` and `Batch` foreign keys; the own-use constraint), a
  migration; `registry/views.py` (`VOCABULARIES`, uses); inventory
  forms, bookings, views (notes, open deliveries, batches, categories,
  vessels, bulk, `common.batch_source_text`), summaries, templates,
  admin, history; `inventory/figures.py`, `overview/figures.py`,
  `planning/plan.py` (order key by recipient id);
  `demo/data.py`, `demo/seed.py`; `site/hugo.toml` menu; the diagram;
  tests, README, translations.
