## 1. Demo data

- [ ] 1.1 `demo/registry.py` declares the registry terms as constants
      with label, German label and parent; substances and procedures
      refer to them; `demo/fixtures.py` writes them without keys
- [ ] 1.2 `demo/seed.py` creates the inventory terms of `demo/data.py`
      without keys
- [ ] 1.3 The test term helpers take labels; a helper finds a demo term
      by English label

## 2. Tests

- [ ] 2.1 Registry: term paths by ID, no key field or column, label
      links, duplicates refused among siblings in both languages (new,
      edit, admin; padded and space-only German labels; the database
      refusing a direct write), filters `group` and `class` by ID, sibling order by
      shown label, `lab-saved` with the ID, admin without key
- [ ] 2.2 Inventory: `category`, `location`, `place`, `supplier` and
      `recipient` by ID, choices posting IDs, unknown values kept
- [ ] 2.3 Procedures, tasks, overview: `type` and `project` by ID,
      lab-made without the group, terms named by shown label in history
- [ ] 2.4 Demo: the data set as before, no duplicate siblings

## 3. Implementation

- [ ] 3.1 Terms without `key`, the duplicate check and constraints,
      `str` the shown label, ordering by label and ID; generated
      migrations
- [ ] 3.2 `vocabulary` forms and admin, `registry` URLs, views,
      templates and admin
- [ ] 3.3 Inventory, collection, tasks and overview by ID
- [ ] 3.4 `lab.js` where the tests show it needs a change

## 4. Documents and archive

- [ ] 4.1 Regenerate `docs/database-schema.html`
- [ ] 4.2 README (doc writer)
- [ ] 4.3 Reseed the local demo database; archive; `openspec/STATE.md`
