## 1. Tests

- [ ] 1.1 Remove `test_lock.py` and the tests that patch or assert
  `orgsyndb_web.lock`; keep their behavioural assertions where they
  check a write's result
- [ ] 1.2 IDs: counter starts from the highest procedure and sequence
  ID, continues, restarts after `demo_data --replace`
- [ ] 1.3 A checked revision cannot be deleted; its rows remain
- [ ] 1.4 Row locks: procedure and sequence write views, `stage_add`
  with an entry, `sequence_steps` and order creation lock the rows
  named in design.md, in that order (assert on captured SQL
  `FOR UPDATE` statements)
- [ ] 1.5 `Notebook.save` and the substance's partial save lock the
  stored row
- [ ] 1.6 Order and planning-parameter constraints refuse bypassing
  writes; `Setting` history is a `RecordedHistory`
- [ ] 1.7 A journal-entry clash found at write time shows the form's
  message instead of an error page

## 2. Implementation

- [ ] 2.1 Delete `orgsyndb_web/lock.py` and every import, base and
  manager it supplied, including the base in `journal/migrations/0001`
- [ ] 2.2 Row locks in collection views, revisions and rows, stages,
  orders, notebook, substance, article category change
- [ ] 2.3 Procedure and sequence IDs from `tasks.Counter`; `seed.clear`
  deletes every counter; demo command table lock
- [ ] 2.4 Order and parameters constraints; `Setting` history; generated
  migrations, applied to the local demo database
- [ ] 2.5 Regenerate `docs/database-schema.html` and pass `--check`

## 3. Checks

- [ ] 3.1 Area tests pass serially; `-m demo_data` passes
- [ ] 3.2 Review gate; full suite on CI
