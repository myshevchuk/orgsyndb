## 1. Tests

- [x] 1.1 Rename tests and their support modules to the name table of design decision 1 and the texts of decision 2: imports, models, fields, URL names, paths (`/orders/`), numbers (`P-`), cookies and element IDs, German and English texts
- [x] 1.2 A test that `/tasks/` answers 404 and that new orders are numbered `P-` and at least three digits
- [x] 1.3 Planning tests to demand events (`min_events`, texts of design decision 3)

## 2. Code

- [x] 2.1 Rename `orgsyndb_web.lists.Order` to `SortOrder` in every importer
- [x] 2.2 Rename models, fields, related names and the counter in `src/tasks/models.py` and the foreign keys elsewhere; hand-written migrations per design decision 4, verified on PostgreSQL, `makemigrations --check` clean
- [x] 2.3 Rename modules, views, forms, URL names and paths (`/orders/`), templates, admin and history; the sidebar link to `/orders/`
- [x] 2.4 Update `src/inventory/`, `src/planning/`, `src/overview/`, `src/journal/`, `src/registry/`, `src/collection/` and `src/demo/` to the new names
- [x] 2.5 German and English texts per design decisions 2 and 3 in every locale file; recompile
- [x] 2.6 Demand events in `src/planning/` (`min_events`, forecast names and texts)
- [x] 2.7 Account redirects to `/orders/`; table names in `src/orgsyndb_web/schema_diagram.py`

## 3. Documents

- [x] 3.1 Regenerate `docs/database-schema.html`
- [x] 3.2 `README.md`, `docs/PLANNING.md`, `docs/PLANNING.de.md` with the new names

## 4. Check

- [x] 4.1 Tests of the areas touched, then the full suite on CI
- [ ] 4.2 Owner: write the demo data again locally and on the VPS
