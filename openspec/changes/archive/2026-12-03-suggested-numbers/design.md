## Design

### 1. Backend settings table & typed registry

- **Model (`webapp/orgsyndb_web/models.py`)**:
  ```python
  class Setting(models.Model):
      """An application-wide setting stored by key, overriding its default."""
      key = models.CharField(max_length=100, primary_key=True)
      value = models.TextField(blank=True)
      history = HistoricalRecords()
  ```
  - Primary key `key` avoids an extra surrogate ID and guarantees uniqueness.
  - `HistoricalRecords()` records who changed each setting and when.
  - No UI or Django admin view is added in this change.
  - Add a `GRID` slot and package colour for `orgsyndb_web` /
    `orgsyndb_web_setting` in `webapp/orgsyndb_web/schema_diagram.py`,
    regenerate `webapp/docs/database-schema.html`, and update
    `APP_TABLES` and the history-table list in
    `webapp/tests/test_schema_diagram.py`.

- **Registry (`webapp/orgsyndb_web/lab_settings.py`)**:
  - `@dataclass(frozen=True) class SettingSpec`: `key: str`, `default: str`,
    `validator: Callable[[str], None] | None = None`, `description: str = ""`.
  - `validate_number_format(template: str, *, allow_initials: bool = False, max_length: int = 30) -> None`:
    - Rejects empty strings, leading/trailing whitespace
      (`template != template.strip()`), and control characters (`ord(c) < 32`).
    - Parses `{...}` placeholders cleanly (rejecting unbalanced braces or
      unknown placeholders).
    - Requires exactly one counter placeholder matching `{n}` or `{n:0<W>d}`
      with `1 <= W <= 10`.
    - Permits at most one `{initials}` placeholder when `allow_initials=True`,
      and forbids `{initials}` when `allow_initials=False`.
    - Verifies that the minimum generated length (literal characters outside
      placeholders + counter width, with `{initials}` counted as at least 0)
      does not exceed `max_length` (30).
    - Raises `ValidationError` on any violation.
  - `SETTINGS: dict[str, SettingSpec]` defines:
    - `"article_number_format"`: default `"CH-{n:04d}"`, `allow_initials=False`
    - `"delivery_note_number_format"`: default `"LS-{n:03d}"`,
      `allow_initials=False`
    - `"batch_number_format"`: default `"{initials}{n:04d}"`,
      `allow_initials=True`
  - `get_setting(key: str) -> str`: raises `KeyError` for unknown key;
    queries `Setting.objects.filter(key=key).values_list("value", flat=True).first()`,
    falling back to `SETTINGS[key].default` when no row exists or the stored
    value is empty.
  - `set_setting(key: str, value: str, *, user: Any = None) -> Setting`:
    raises `KeyError` for unknown key; runs `spec.validator(value)` if set;
    creates or updates the `Setting` row (setting `_history_user = user` when
    provided).

### 2. Format-driven numbering (`webapp/inventory/numbering.py`)

- `NUMBER_MAX_LENGTH = 30`.
- `next_in_format(template: str, existing: Iterable[str | None], *, initials: str = "", allow_initials: bool = False, max_length: int = NUMBER_MAX_LENGTH) -> str | None`:
  - Validates/parses `template` (returning `None` if invalid). If `{initials}`
    appears in `template` and `initials.strip()` is empty, returns `None`.
  - Substitutes `{initials}` with `initials.strip()`, splitting the template
    around the single counter placeholder into `(prefix, min_width, suffix)`.
  - Matches each non-empty string in `existing` using `casefold()` on
    `prefix` and `suffix` (matching `Batch.number_key = number.casefold()`,
    including `ß`/`SS` equivalence): checks `folded.startswith(prefix_cf)`
    and `folded.endswith(suffix_cf)` with the middle slice non-empty and
    `mid.isascii() and mid.isdigit()`.
  - Computes `highest = max((int(mid) for mid in matches), default=0)` and
    `width = max([min_width, *(len(mid) for mid in matches)])`.
  - Formats `result = f"{prefix}{highest + 1:0{width}d}{suffix}"`.
  - Returns `None` if `len(result) > max_length`, else `result`.
- Convenience helpers:
  - `next_article_number() -> str | None`: reads `article_number_format` and
    `Article.objects.exclude(article_number__isnull=True).exclude(article_number="").values_list("article_number", flat=True)`.
  - `next_note_number() -> str | None`: reads `delivery_note_number_format`
    and `DeliveryNote.objects.exclude(number__isnull=True).exclude(number="").values_list("number", flat=True)`.
  - `next_batch_number(user: Any) -> str | None`: reads `batch_number_format`,
    `getattr(user, "initials", "")`, and
    `Batch.objects.filter(source=Source.MADE).exclude(number="").values_list("number", flat=True)`
    with `allow_initials=True`.

### 3. Suggested-number field, template, & Stimulus controller

- Helper `mark_suggested(form: BaseForm, field_name: str, suggestion: str | None, *, clear_source: str = "", clear_when: str = "") -> None`:
  - Only activates when `not form.is_bound` and `suggestion`:
    - Sets `form.initial[field_name] = suggestion`.
    - Adds widget attrs: `readonly="readonly"`,
      `data-suggested-number-target="input"`, and class
      `lab-suggested-number__input`.
    - Records wrapper metadata on the field (e.g.
      `field.suggested_source = clear_source`,
      `field.suggested_clear_when = clear_when`) for `form_parts.html#field`.
  - When `form.is_bound` (validation errors) or `not suggestion`: leaves the
    field editable with no `readonly` attribute and no `Ändern` button.
- Template `webapp/orgsyndb_web/templates/orgsyndb_web/form_parts.html#field`:
  - Template filter `is_suggested_number(field)` in
    `webapp/orgsyndb_web/templatetags/lab.py` returns `True` when the widget
    has `readonly` and `data-suggested-number-target == "input"`.
  - Renders:
    ```html
    <div class="lab-input-action lab-suggested-number" data-controller="suggested-number"{% if field.field.suggested_source %} data-suggested-number-source-value="{{ field.field.suggested_source }}" data-suggested-number-clear-when-value="{{ field.field.suggested_clear_when }}"{% endif %}>{{ field }}<button type="button" class="lab-button" data-lab-action="suggested-number#unlock" data-suggested-number-target="button">{% translate "Change" context "suggested-number" %}</button></div>
    ```
  - German translation in `webapp/orgsyndb_web/locale/de/LC_MESSAGES/django.po`:
    `msgctxt "suggested-number"` / `msgid "Change"` / `msgstr "Ändern"`
    (compiled to `.mo`), avoiding collision with the history noun `"Änderung"`.
- Forms wired:
  - `article_number` view (`webapp/inventory/views/articles.py`): passes
    `suggestion=next_article_number()` to `ArticleNumberForm`.
  - `note_collect` and `note_new` views (`webapp/inventory/views/notes.py`,
    including `fresh_form` after `Save and add another`): pass
    `suggestion=next_note_number()` to `CollectForm` and `NoteForm`.
  - `batch_new` view (`webapp/inventory/views/batches.py`): when
    `initial.get("source") != Source.BOUGHT`, passes
    `suggestion=next_batch_number(request.user)` to `BatchForm` (which calls
    `mark_suggested(..., clear_source="source", clear_when=Source.BOUGHT)`).
    When opened with `?source=bought`, no suggestion is passed and the field
    remains empty and editable (including if switched to `hergestellt`).
- `SuggestedNumberController` (`webapp/orgsyndb_web/static/lab.js`):
  - `targets = ["input", "button"]`,
    `values = { source: String, clearWhen: String }`.
  - `connect()`: records `this._locked = this.hasInputTarget && this.inputTarget.readOnly`
    and `this._suggested = this.hasInputTarget ? this.inputTarget.value : ""`.
    If `this.hasSourceValue && this.hasClearWhenValue`, attaches a `change`
    listener on the form's control named `this.sourceValue`.
  - `unlock(event)`: sets `this._locked = false`, removes `readOnly` on
    `inputTarget`, hides `buttonTarget`, focuses `inputTarget`, and calls
    `inputTarget.select()`.
  - Source change handler (while `this._locked` is true):
    - When source value equals `this.clearWhenValue`: sets
      `inputTarget.value = ""` and hides `buttonTarget`.
    - Otherwise: restores `inputTarget.value = this._suggested` and shows
      `buttonTarget`.
    - Once unlocked (`!this._locked`), leaves the user's input untouched.
- CSS (`webapp/orgsyndb_web/static/lab.css`):
  - `.lab-suggested-number__input[readonly]` styled with muted grey surface
    (`background: var(--surface); color: var(--muted); cursor: default;`).
