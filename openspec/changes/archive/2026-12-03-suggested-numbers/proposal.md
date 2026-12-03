## Why

1. **Configurable numbering formats without hardcoding**: Article numbers,
   delivery-note numbers, and lab-made batch (lot) numbers each follow a
   consecutive format (`CH-0001`, `LS-001`, `KL0001`) that will later be
   editable by administrators in a restricted settings area. Today article
   numbering guesses the prefix from existing records, and delivery notes and
   batches suggest no number at all.
2. **Suggested numbers with explicit unlock (D1)**: Showing a pre-filled
   suggested number as a greyed-out read-only field with an inline `Ändern`
   (`Change`) button prevents accidental edits while keeping manual override
   one click away.

## What Changes

- **Backend application settings (no UI yet)**:
  - Add a database-backed `Setting` model (`key`, `value`, plus
    `HistoricalRecords`) in `orgsyndb_web` and a typed Python registry in
    `orgsyndb_web.lab_settings` (`get_setting`, `set_setting`, validators).
  - Register three initial numbering format settings with defaults:
    - `article_number_format`: `"CH-{n:04d}"` (forbids `{initials}`)
    - `delivery_note_number_format`: `"LS-{n:03d}"` (forbids `{initials}`)
    - `batch_number_format`: `"{initials}{n:04d}"` (permits `{initials}`)
  - Update `webapp/orgsyndb_web/schema_diagram.py`, regenerate
    `webapp/docs/database-schema.html`, and update `database-diagram` spec and
    `test_schema_diagram.py` for `orgsyndb_web_setting`.
- **Format-driven numbering engine (`webapp/inventory/numbering.py`)**:
  - Replace hardcoded regex guessing with `next_in_format(template, existing,
    initials="", max_length=30)` using `casefold()` prefix/suffix matching,
    plus `next_article_number()`, `next_note_number()`, and
    `next_batch_number(user)`.
  - Consecutive numbering starts at `1` when no existing number matches the
    configured format, preserves at least the widest matched digit width,
    skips `None`/blank values, and returns `None` if a generated number would
    exceed `max_length` (30) or requires missing `{initials}`.
- **Read-only suggested number + `Ändern` button**:
  - Apply the suggested-number pattern on:
    - `ArticleNumberForm.article_number` (`/lab/inventory/articles/<key>/number/`)
    - `CollectForm.number` (`/lab/inventory/deliveries/collect/`) and
      `NoteForm.number` (`/lab/inventory/deliveries/new/`, including after
      `Save and add another`)
    - `BatchForm.number` (`/lab/inventory/batches/new/`, when source is
      `hergestellt`; cleared and restored on source switch to/from `gekauft`
      while locked).
  - Unbound forms with a suggestion render the input `readonly` (greyed out)
    beside an `Ändern` (`Change`, contextual translation `suggested-number`)
    button (`SuggestedNumberController` in `lab.js`). Clicking `Ändern`
    removes `readonly`, hides the button, and focuses/selects the input. Bound
    forms (validation errors) and empty suggestions render an unlocked input.

## Impact

- Specs: `openspec/specs/web-app/spec.md` (new `Application settings`
  requirement + `Form dialogs` restart scenario),
  `openspec/specs/end-product-inventory/spec.md` (`Inventory forms`, `Open
  deliveries`), `openspec/specs/database-diagram/spec.md` (`Tables and
  columns`).
- Backend: `webapp/orgsyndb_web/models.py`,
  `webapp/orgsyndb_web/migrations/0001_initial.py`,
  `webapp/orgsyndb_web/lab_settings.py`, `webapp/inventory/numbering.py`,
  `webapp/inventory/forms.py`, `webapp/inventory/views/articles.py`,
  `webapp/inventory/views/notes.py`, `webapp/inventory/views/batches.py`,
  `webapp/orgsyndb_web/templatetags/lab.py`,
  `webapp/orgsyndb_web/schema_diagram.py`,
  `webapp/docs/database-schema.html`,
  `webapp/orgsyndb_web/locale/de/LC_MESSAGES/django.po` (and `.mo`).
- Templates, JS, CSS: `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`,
  `webapp/orgsyndb_web/static/lab.js`, `webapp/orgsyndb_web/static/lab.css`.
- Tests: `webapp/tests/test_lab_settings.py` (new),
  `webapp/tests/test_inventory_numbering.py`,
  `webapp/tests/test_inventory_numbers.py`,
  `webapp/tests/test_inventory_forms.py`,
  `webapp/tests/test_inventory_open_deliveries.py`,
  `webapp/tests/test_delivery_rows.py`,
  `webapp/tests/test_stimulus_controllers.py`,
  `webapp/tests/test_schema_diagram.py`.
