## 1. Tests

- [ ] 1.1 Remove `test_lock.py` and the tests that patch or assert
  `orgsyndb_web.lock`; keep their behavioural assertions where they
  check a write's result
- [ ] 1.2 IDs: one above the highest, also after a directly stored
  key and after `demo_data --replace`; two connections creating at once
  both succeed with consecutive IDs; the `9999` exhaustion error stays
- [ ] 1.3 `delete()` on a checked revision raises; its rows remain
- [ ] 1.4 Lock order: the row locks each write in the scenario takes
  before validation, captured as `FOR UPDATE` statements, come in the
  order order, sequence, procedures by ID; `RevisionRow` locks its
  procedure before its revision
- [ ] 1.4a Queryset deletes of the mixin's models work on the article
  admin's list and the demo's tree deletes; `set_category` locks the
  article
- [ ] 1.4b `demo_data` (marked `demo_data`) takes the counter table lock
  before checking for records; the `--replace` ID check runs there,
  from a demo-marked database
- [ ] 1.5 Atomic writes: the former `LockedWrites` models save and
  delete in a transaction under their row lock; `Notebook.save` and the
  substance's partial save read the stored row under it
- [ ] 1.6 Order and planning-parameter constraints refuse bypassing
  writes; the order admin shows an error; fixtures storing invalid
  orders become valid; `Setting` history is a `RecordedHistory`
- [ ] 1.7 A journal-entry clash found at write time answers with the
  constraint's message and writes nothing

## 2. Implementation

- [ ] 2.1 Delete `orgsyndb_web/lock.py` and every import, base and
  manager it supplied, including the base in `journal/migrations/0001`;
  add the atomic-writes mixin and queryset
- [ ] 2.2 Row locks in collection views, revisions and rows, the order
  form, stages, per design.md's lock order
- [ ] 2.3 ID allocation under the counter row; demo command table lock
- [ ] 2.4 Order and parameters constraints; `Setting` history; generated
  migrations, checked against and applied to the local demo database
- [ ] 2.5 Regenerate `docs/database-schema.html` and pass `--check`

## 3. Checks

- [ ] 3.1 Area tests pass serially; `-m demo_data` passes
- [ ] 3.2 Review gate; full suite on CI
