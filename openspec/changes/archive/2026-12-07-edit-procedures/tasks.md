## 1. Tests

- [x] 1.1 Tests for the records: revisions, revision authors,
  reagents, one draft, frozen checked revisions, state and shown
  revision, ID allocation, read-only admin (procedures "Procedure
  records")
- [x] 1.2 Tests for the Markdown rendering and the reagent table
  (procedures "Procedure text", "Reagent rows")
- [x] 1.3 Tests for the pages, forms and review actions, sign-in
  included (procedures "Procedure pages", "Procedure forms",
  "Procedure review")
- [x] 1.4 Tests for sequence pages and forms (procedures "Sequence
  pages and forms")
- [x] 1.5 Tests for the navigation, searchable choices, substance
  page badge and title, usable sequences in planning and task forms,
  demo procedures and the diagram (web-app, lab-registry, task-tracker,
  production-planning, lab-demo, database-diagram deltas); update the
  existing tests that read `status`, `title_de`, `ProcedureAuthor` or
  `shown_title`'s language switch
- [x] 1.6 Browser tests (`-m browser`): a section dialog's preview,
  and adding and removing reagent rows

## 2. Records and rendering

- [x] 2.1 Add `markdown-it-py` and `mdit-py-plugins` to
  `webapp/pyproject.toml` and the lock file
- [x] 2.2 Models: `ProcedureRevision`, `RevisionAuthor`, `Reagent`,
  `Procedure.language`; drop `Procedure.status`, `title`, `title_de`,
  `ProcedureAuthor` and `Sequence.title_de`; constraints, history
  and a schema migration (no data migration: the demo is reseeded)
- [x] 2.3 The Markdown renderer with id links and the missing-link
  check; the reagent figures
- [x] 2.4 Read-only admin for revisions

## 3. Pages, forms and review

- [x] 3.1 `/lab/procedures/` with both tables; the procedure, draft
  and revision pages
- [x] 3.2 The forms: new procedure, section with preview, details,
  authors, reagent rows, classification, entries
- [x] 3.3 Review actions: check, new draft, withdraw and restore
- [x] 3.4 Sequence page and forms: new, details, steps, withdraw and
  restore
- [x] 3.5 Navigation link; the substance page's title and badge; task
  form sequence labels; German translations

## 4. Demo data and diagram

- [x] 4.1 `webapp/demo/procedures.json`: German sections and German
  reagent rows (amount, unit, note) from the `.de` files at the tag
  `static-collection`; drop the English amount strings
- [x] 4.2 The seeder writes revision 1 with authors, sections and
  reagents
- [x] 4.3 The diagram's grid and `webapp/docs/database-schema.html`

## 5. Documents and archive

- [x] 5.1 README: procedures and sequences in the application
- [x] 5.2 `openspec/STATE.md`: what this change settled
- [ ] 5.3 Archive (done); owner's check in the browser
