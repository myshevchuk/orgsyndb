## Why

The static collection is gone, but the lab application can't yet
create or change a procedure or a sequence. Only `demo_data` writes
them, and no page shows a procedure's text. The owner settled the
design on 2026-12-07 (`openspec/STATE.md`):

- Markdown sections and reagent rows.
- A plain text field with a server preview.
- German only.
- Review by someone who is not an author, which freezes a revision.

Editing in the application is the second step of the order recorded
there.

## What Changes

- **BREAKING** A procedure's content moves into revisions. A
  revision holds the title, scale, working time, inert atmosphere,
  authors, the seven text sections and the reagent rows. Revision 1
  is a draft. Checking a draft freezes it. Editing a checked
  procedure starts the next revision as a draft copy, and the checked
  one stays shown.
  - `Procedure.status`, `title` and `title_de` go, and so do
    `ProcedureAuthor` and `Sequence.title_de`.
  - A procedure keeps its ID, reaction type, general flag, journal
    entry, project and withdrawal, plus a hidden language, always
    `de`. Its scope entries also stay on the procedure.
- The application allocates procedure and sequence IDs, the next
  free `OSDB-` or `SEQ-` number.
- Procedure text is Markdown. It may hold tables, `~sub~`, `^sup^`
  and links by id (`[](procedure:42)`, `[](substance:17)`). The
  application fills in the text of an empty link. It renders no raw
  HTML and no images.
- Reagents are rows: a substance, an optional amount with its unit,
  and a note. The application shows each row's CAS number and molar
  mass, its mmol and its equivalents, taken against the first row
  that has mmol.
- New pages:
  - `/lab/procedures/`: the procedures and the sequences, with
    `Neue Vorschrift` and `Neuer Syntheseweg`.
  - `/lab/procedures/<ID>/`: the shown revision.
  - `/lab/procedures/<ID>/draft/`: the draft, with its edit buttons.
  - `/lab/procedures/<ID>/revisions/<n>/`: any revision.
  - `/lab/sequences/<ID>/`: a sequence.
- Forms open in dialogs, one for each part:
  - each text section separately, with a server preview;
  - details (`Angaben`), classification (`Einordnung`), authors,
    reagent rows, and scope entries;
  - for a sequence, its details and its steps.
- Actions:
  - `Neuen Entwurf beginnen` starts a draft.
  - `Prüfen` checks a draft. Only a signed-in user who is not one of
    its authors can do it.
  - `Zurückziehen` withdraws a procedure or a sequence, and
    `Wiederherstellen` restores it.
- The navigation gains `Vorschriften` (`Procedures`) in `Labor`.
- The demo writes each procedure as revision 1, a draft, with the
  German sections of its `.de` file at the tag `static-collection`
  and with reagent rows taken from that file's table.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `procedures`: revisions, Markdown text, reagents, pages, forms,
  review, and sequence pages and forms.
- `web-app`: the navigation's new link, and searchable choices among
  scope entries.
- `lab-registry`: a procedure's shown title and state badge on the
  substance page.
- `lab-demo`: the demo procedures as German draft revisions with
  sections and reagents.
- `database-diagram`: the new tables and their links to accounts.

## Impact

- `webapp/collection/`: models, a migration, admin, views, forms,
  templates, URLs, Markdown rendering and translations.
- `webapp/demo/procedures.json` and its seeding (`webapp/demo/`).
- Dependent code:
  - `webapp/registry/` (substance page);
  - `webapp/tasks/forms.py` (sequence labels);
  - `webapp/orgsyndb_web/` (navigation, the diagram's grid);
  - `webapp/docs/database-schema.html`.
- New dependencies: `markdown-it-py` and `mdit-py-plugins`.
- The catalogue's filters and search, printing and PDFs, and links
  to procedures from other pages come in the next change, which
  shows the procedures.
