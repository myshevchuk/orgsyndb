## MODIFIED Requirements

### Requirement: Application settings
The `orgsyndb_web` package SHALL store application-wide and per-user settings in the database (`Setting`, with a setting `key`, a nullable `user` foreign key cascading on delete, and change history) backed by a typed Python registry of known settings, their scope (`global` or `user`), their defaults, and their validators (`orgsyndb_web.lab_settings`). At most one global row (`user` null) exists per key, and at most one personal row exists per `(key, user)`. Reading a `user`-scoped setting for a user returns that user's non-empty stored override, else the non-empty global override, else the registered default; reading a `global` setting returns the non-empty global override or the default. Reading or writing an unknown key raises `KeyError`, writing a personal override for a `global` setting raises `ValueError`, and writing a value that fails its validator raises `ValidationError`.

The registry SHALL define the numbering format settings `article_number_format` (global, default `CH-{n:04d}`, forbidding `{initials}`), `delivery_note_number_format` (global, default `LS-{n:03d}`, forbidding `{initials}`), and `batch_number_format` (user-scoped, default `{initials}{n:04d}`, permitting at most one `{initials}`), and `flask_remainder_percent` (global, default `5`), the share of a flask's opening amount, in percent, up to which its rest is written off when its task ends (task-tracker "Task record"), validated to be a number from 0 to 100 with up to two decimal places. Every numbering format is validated to have no leading or trailing whitespace or control characters, to hold a single `{n}` or `{n:0<width>d}` counter placeholder (width 1 to 10) with no unknown placeholders, and to keep its minimum generated length within 30 characters.

#### Scenario: Setting defaults, overrides and validation
- **WHEN** no `Setting` row exists for `delivery_note_number_format`, then a valid override `DN-{n:04d}` is saved, and then an invalid format (`DN-no-counter`, ` CH-{n:04d}`, `{initials}-{n:03d}` on `article_number_format`, or a 28-char prefix with `{n:04d}`) or an unknown key is written
- **THEN** the first read returns `LS-{n:03d}`, the second returns `DN-{n:04d}` with a history entry recorded, every invalid format raises `ValidationError`, and the unknown key raises `KeyError`

#### Scenario: Per-user setting resolution and scope enforcement
- **WHEN** `batch_number_format` has a global override `LAB-{n:04d}` and a personal override for user `KL` of `KL-{n:03d}`, and a personal override is attempted for `article_number_format`
- **THEN** reading `batch_number_format` returns `KL-{n:03d}` for `KL` and `LAB-{n:04d}` for another user, and setting a personal override on `article_number_format` raises `ValueError`

#### Scenario: The flask remainder share
- **WHEN** no `Setting` row exists for `flask_remainder_percent`, then `2.5` is saved, and then `-1`, `101` and `fünf` are written
- **THEN** the first read returns `5`, the second `2.5`, and each of the three raises `ValidationError`
