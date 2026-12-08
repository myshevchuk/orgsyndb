## 1. Demo data as Python

- [x] 1.1 `demo/registry.py` and `demo/procedures.py` hold what the two
      JSON files held, substances as constants that procedures,
      sequences and `demo/data.py` refer to; the JSON files and
      `demo/substances/` are deleted
- [x] 1.2 `demo/fixtures.py`, `demo/seed.py` and `demo/data.py` write
      from the modules, with no substance key
- [x] 1.3 The test helpers that read the JSON read the modules; a helper
      finds a substance by English name

## 2. Tests

- [x] 2.1 Registry: IDs in paths, the `ID` row, no key field, CAS
      shared, the duplicate warning and `Trotzdem speichern`, search
      without key, admin search
- [x] 2.2 Inventory, tasks, planning, procedures, routes, overview,
      journal, dialogs and main lists: paths, parameters, choices,
      `data-item`, `data-substance` and `lab-saved` as ID strings
- [x] 2.3 Demo: the modules, distinct demo names, the data set as before

## 3. Implementation

- [x] 3.1 `Substance` without `key` and the CAS constraint, ordered by
      name and ID, `str` its shown name; generated migration
- [x] 3.2 Registry URLs, views, forms (choices by ID, duplicate
      warning), templates and admin
- [x] 3.3 Inventory, tasks, planning, collection, overview, journal and
      `orgsyndb_web` by ID; route tree `substance`
- [x] 3.4 `lab.js` where the tests show it needs a change

## 4. Documents and archive

- [x] 4.1 Regenerate `docs/database-schema.html`
- [x] 4.2 README and `docs/PLANNING.md` (doc writer)
- [x] 4.3 Reseed the local demo database; archive; `openspec/STATE.md`
