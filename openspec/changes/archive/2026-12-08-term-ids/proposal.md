## Why

Every vocabulary term (chemical classes, inventory groups, projects,
reaction types, article categories, recipients, suppliers, storage
places) carries a human-typed key such as `carboxylic-acids`, left over
from the static collection. The owner decided on 2026-12-07 that the
registry drops its keys for plain IDs and the shown label, and on
2026-12-08 how: substances first (`substance-ids`, merged), terms in
this second change, with duplicate terms refused for now. On
2026-12-08 the owner also settled what a duplicate is: a term showing
the same label as a sibling, and that the task form stops relying on
the inventory group `synthesised`, which it finds by key.

## What Changes

- **BREAKING** A term has no `key`. It is known by its ID in every
  path, query parameter, form value and script hook that named the key:
  `/registry/<vocabulary>/<id>/edit/`; the filters `group`, `class`,
  `type`, `project`, `category`, `location`, `place`, `supplier` and
  `recipient`; every term choice; `lab-saved` after a term sub-dialog.
  A path whose ID is not a number answers 404; a filter value naming no
  term acts in each list as an unknown key does today: the procedure
  list ignores it, the other lists show none.
- **BREAKING** Duplicate terms are refused: two terms of one vocabulary
  under the same parent, or both at the top, may not show the same
  label on an English site nor on a German one, regardless of case
  (letters compared in lower case) and surrounding spaces. Forms and
  admin show the error at the label or the German label; the database
  enforces it too, however a term is written.
- A term shows as its shown label (a storage place as its path)
  wherever it is named, messages and procedure history included.
  Siblings are ordered by shown label as main lists order text, then by
  ID, in every vocabulary, as storage places already are.
- The vocabulary pages lose the `Schlüssel` column; the label links to
  the edit form. The admin lists and searches labels only.
- **BREAKING** A substance counts as lab-made in the task form through
  an article, a procedure product or a made batch; the test of the
  inventory group `synthesised` goes.
- **BREAKING** The demo registry's terms become constants in
  `demo/registry.py` that substances and procedures refer to as Python
  objects; `demo/data.py` writes its categories, recipients, suppliers
  and places without keys.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `lab-registry`: terms lose the key, refuse duplicates, take the ID in
  paths, filters and choices; vocabulary pages and admin without keys.
- `end-product-inventory`: category, place, recipient and supplier
  filters, choices and collection links by ID; terms without keys.
- `procedures`: the `type` and `project` filters by ID.
- `task-tracker`: lab-made substances without the `synthesised` group.
- `lab-demo`: demo terms with labels and parents, no keys.

## Impact

- Models and migrations: the `key` of `vocabulary.ChemicalClass`,
  `Group`, `Project`, `ReactionType` and `inventory.ArticleCategory`,
  `Recipient`, `Supplier`, `StoragePlace` goes; label constraints are
  added; generated migrations only, the demo reseeded.
- Code: `vocabulary`, `registry`, `inventory`, `collection`, `tasks`,
  `overview`, `demo`; `lab.js` only if the tests show it.
- Tests: the term helpers (`make_group`, `make_class`, `make_category`,
  `make_recipient`, `make_supplier`, `make_place`) and about 80 test
  modules that use keys.
- Documents: `README.md` (vocabulary pages, place filters), the
  generated `docs/database-schema.html`.
- Deployment: migrate, then `demo_data --replace`; the current demo
  data holds no duplicate labels, so the new constraints apply.
