## Design

### 1. Per-user `Setting` model & registry

- **Model (`webapp/orgsyndb_web/models.py`)**:
  ```python
  class Setting(models.Model):
      """An application-wide or per-user setting overriding its default."""

      key = models.CharField(max_length=100)
      user = models.ForeignKey(
          settings.AUTH_USER_MODEL,
          null=True,
          blank=True,
          on_delete=models.CASCADE,
          related_name="lab_settings",
      )
      value = models.TextField(blank=True)
      history = HistoricalRecords()

      class Meta:
          constraints = [
              models.UniqueConstraint(
                  fields=["key"],
                  condition=models.Q(user__isnull=True),
                  name="orgsyndb_web_setting_global_key",
              ),
              models.UniqueConstraint(
                  fields=["key", "user"],
                  condition=models.Q(user__isnull=False),
                  name="orgsyndb_web_setting_user_key",
              ),
          ]
  ```
  - Migration `0002` drops and recreates `HistoricalSetting` and `Setting`
    (`DeleteModel` then `CreateModel`, pre-1.0 with no production data) so
    PostgreSQL never attempts to add a second primary key or a non-null
    `HistoricalSetting.id` without backfill.
  - Regenerate `webapp/docs/database-schema.html` (adds the `user` link from
    `orgsyndb_web_setting.user_id` to `accounts_user` with `cascade`).

- **Registry (`webapp/orgsyndb_web/lab_settings.py`)**:
  - `SettingSpec` adds `scope: Literal["global", "user"] = "global"`.
    - `"article_number_format"`: `scope="global"`
    - `"delivery_note_number_format"`: `scope="global"`
    - `"batch_number_format"`: `scope="user"`
  - `get_setting(key: str, *, user: Any = None) -> str`:
    - Raises `KeyError` for unknown `key`.
    - When `spec.scope == "user"` and `user is not None` and
      `getattr(user, "pk", None) is not None`:
      looks up `Setting(key=key, user=user)` first; if non-empty, returns it.
    - Falls back to `Setting(key=key, user__isnull=True)`; if non-empty,
      returns it; else returns `spec.default`.
  - `set_setting(key: str, value: str, *, user: Any = None, target_user: Any = None) -> Setting`:
    - Raises `KeyError` for unknown `key`.
    - If `target_user is not None` and `spec.scope != "user"`, raises
      `ValueError(f"{key} is a global setting.")`.
    - Runs `spec.validator(value)` when defined.
    - Upserts `Setting(key=key, user=target_user)` atomically under
      `select_for_update()`, preserving the `IntegrityError` retry for
      concurrent first writes against both partial unique constraints, and
      setting `_history_user = user` when given.

### 2. Number format matching (`webapp/inventory/numbering.py`)

- `format_example(template: str, *, initials: str = "", allow_initials: bool = False) -> str | None`:
  - Returns the first number in `template` (e.g. `CH-0001`, `LS-001`,
    `KL0001`), or `None` if `template` is invalid or requires missing
    `initials`.
- `matches_number_format(template: str, value: str, *, initials: str = "", allow_initials: bool = False) -> bool`:
  - Parses `template` via `parse_number_format`. If `{initials}` is in
    `template`, substitutes `initials.strip()` (returning `False` if empty).
  - Requires **exact** prefix and suffix match (`value.startswith(prefix)`
    and `value.endswith(suffix)` with `len(value) > len(prefix) + len(suffix)`)
    and the middle slice to be one or more ASCII digits
    (`digits.isascii() and digits.isdigit()`, so both `LS-001` and `LS-1`
    match `LS-{n:03d}`, while `ls-001`, `LS-`, and `LS-2026-001` do not).
- `next_batch_number(user: Any)` reads
  `get_setting("batch_number_format", user=user)`.

### 3. Strict validation on article & delivery-note forms

- `ArticleNumberForm.clean_article_number`: strips value, validates against
  `get_setting("article_number_format")` via `matches_number_format`. On
  mismatch, raises `ValidationError` naming the format example (e.g.
  `CH-0001`).
- `ItemForm.clean_article_number`: when non-empty, validates against
  `get_setting("article_number_format")` the same way (empty stays allowed
  since unnumbered articles are permitted).
- `NoteFields.number` (used by `NoteForm` and `CollectForm`) and
  `NoteEditForm.number`: set `required=True` (no empty delivery-note numbers
  accepted on forms).
- `NoteFields.clean_number` and `NoteEditForm.clean_number`: strip value,
  refuse empty (required) and refuse values not matching
  `get_setting("delivery_note_number_format")` with a message naming the
  format example (e.g. `LS-001`), and check uniqueness as before (excluding
  `self.instance.pk` on `NoteEditForm`).

### 4. Two-step confirmation warning on made batch forms

- Applies to `BatchForm` (when `source == Source.MADE`) and `BatchEditForm`
  (when `instance.source == Source.MADE`).
- Both forms accept `user: Any = None` (passed from `batch_new` and
  `batch_edit` as `user=request.user`) so they resolve the user's
  `batch_number_format` and `initials`.
- Hard errors ALWAYS take precedence over the soft warning:
  - `BatchForm.clean()` checks duplicate made batch numbers via
    `number_holder(number)` (and `BatchEditForm.clean_number()` already
    checks `number_holder(number, self.instance.pk)`), and checks step
    product/state preconditions when `self.step` is set, so hard refusals
    are shown immediately without waiting for a confirmation step.
  - Only when `super().is_valid()` is `True` (zero form errors!) does
    `BatchForm.is_valid()` / `BatchEditForm.is_valid()` check whether the
    cleaned non-empty made batch `number` mismatches the user's resolved
    `batch_number_format`:
    - If `format_example(...)` is `None` (e.g. `{initials}` for a user
      without initials), no warning is triggered and saving proceeds.
    - If `number` does not match `matches_number_format(...)`:
      - Compare against `(self.data.get("confirm_number") or "").strip()`.
      - If not equal: set `self.number_warning = _("The batch number does not match the expected format (e.g. %(example)s). Save again to confirm.") % {"example": example}`,
        set `self.confirm_number_value = number`, and return `False` so
        `form_page` re-renders the form without saving (in `#lab-dialog`,
        `#lab-subdialog`, or standalone page).
      - If equal: return `True` and save normally.
- Template rendering (`form_parts.html#summary`):
  - Do NOT declare `confirm_number` as a Django form field (avoiding
    duplicate hidden inputs or stale bound values).
  - When `form.number_warning` is set, render a single warning box
    `<div class="lab-warning" role="alert"><p>{{ form.number_warning }}</p></div>`
    and a single `<input type="hidden" name="confirm_number" value="{{ form.confirm_number_value }}">`.
  - Changing `number` to another non-matching string after the warning
    mismatches `confirm_number` and warns again; fixing `number` to match the
    format saves immediately.
