## Why

1. **Per-user batch number formats**: Batch (lot) numbering formats vary among
   co-workers and will later be a personal setting. The `Setting` table
   currently keys rows by `key` alone, supporting only global settings.
2. **Strict validation for article and delivery-note numbers**: Article
   numbers and delivery-note numbers follow configured lab formats
   (`CH-{n:04d}`, `LS-{n:03d}`), and empty delivery-note numbers should no
   longer be accepted on forms.
3. **Two-step warning for unusual batch numbers**: Lab-made batch numbers
   should warn when they do not match the user's configured format, while
   allowing the user to save anyway on a second confirmation step.

## What Changes

- **Per-user settings in `orgsyndb_web.Setting` and `lab_settings`**:
  - Migrate `Setting` (`0002`) from `key` PK to an auto `id` PK with nullable
    `user` FK (`AUTH_USER_MODEL`, `on_delete=CASCADE`) and two partial unique
    constraints: `(key)` where `user IS NULL` (global) and `(key, user)` where
    `user IS NOT NULL` (personal).
  - Add `scope: Literal["global", "user"]` to `SettingSpec`
    (`batch_number_format` is `"user"`; `article_number_format` and
    `delivery_note_number_format` are `"global"`).
  - `get_setting(key, *, user=None)` resolves personal override → global
    override → code default for `"user"` settings.
  - `set_setting(key, value, *, user=None, target_user=None)` stores a
    personal override when `target_user` is given (raising `ValueError` for
    `"global"` settings) and records `_history_user = user`.
  - Update `next_batch_number(user)` to read `get_setting("batch_number_format",
    user=user)`.
  - Regenerate `webapp/docs/database-schema.html` and update the
    `database-diagram` spec and tests for `orgsyndb_web_setting.user_id`.
- **Format matching helper (`webapp/inventory/numbering.py`)**:
  - Add `matches_number_format(template, value, *, initials="",
    allow_initials=False) -> bool` and `format_example(template, *,
    initials="", allow_initials=False) -> str | None`: matches exact prefix
    and suffix with one or more ASCII digits (`\d+`, so both `LS-001` and
    `LS-1` match `LS-{n:03d}`).
- **Strict validation on article and delivery-note forms**:
  - `ArticleNumberForm` and `ItemForm` (when `article_number` is non-empty)
    refuse values not matching `article_number_format` at `article_number`.
  - `NoteFields` (`NoteForm`, `CollectForm`) and `NoteEditForm` require a
    non-empty `number` and refuse values not matching
    `delivery_note_number_format` at `number`.
- **Two-step confirmation warning on made batch forms**:
  - On `BatchForm` and `BatchEditForm` (when `source == Source.MADE` and
    `number` is non-empty), if the user's `batch_number_format` yields a
    format pattern and `number` does not match it:
    - First POST without matching `confirm_number == number` does not save;
      it re-renders the form with a warning banner naming the expected format
      example (e.g. `KL0001`) and a hidden `confirm_number` field holding the
      entered number.
    - Second POST with the same `number` (matching `confirm_number`) saves
      normally; changing `number` to another non-matching value warns again.

## Impact

- Specs: `openspec/specs/web-app/spec.md` (`Application settings`),
  `openspec/specs/end-product-inventory/spec.md` (`Inventory forms`, `Open
  deliveries`), `openspec/specs/database-diagram/spec.md` (`Links between
  tables`).
- Backend: `webapp/orgsyndb_web/models.py`,
  `webapp/orgsyndb_web/migrations/0002_*.py`,
  `webapp/orgsyndb_web/lab_settings.py`, `webapp/inventory/numbering.py`,
  `webapp/inventory/forms.py`, `webapp/inventory/views/batches.py`,
  `webapp/docs/database-schema.html`,
  `webapp/inventory/locale/de/LC_MESSAGES/django.po` (and `.mo`).
- Templates & CSS: `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html`,
  `webapp/orgsyndb_web/static/lab.css`.
- Tests: `webapp/tests/test_lab_settings.py`,
  `webapp/tests/test_inventory_numbering.py`,
  `webapp/tests/test_inventory_numbers.py`,
  `webapp/tests/test_inventory_forms.py`,
  `webapp/tests/test_inventory_open_deliveries.py`,
  `webapp/tests/test_delivery_rows.py`,
  `webapp/tests/test_schema_diagram.py`.
