## Why

The application's packages, `manage.py` and its tests share the
repository root with the repository's own files: README, AGENTS.md,
OpenSpec, ideas, documents, deployment and CI. The owner decided on
2026-12-09 to move the application one level down, into `src/`, and to
keep repository-wide material at the root. The specs also fix file paths, which is code
organisation, not behaviour; this change takes the paths out of them
instead of restating them.

## What Changes

- **BREAKING** The Django project moves into `src/`: `manage.py`, the
  application packages and `tests/`. A new
  configuration package `src/orgsyndb/` holds `settings.py`, `urls.py`,
  `wsgi.py` and `config.py`; `orgsyndb_web` stays an application with
  its models, templates, static files and commands, so app labels,
  tables and migrations do not change.
- `pyproject.toml`, `uv.lock` and `.venv/` stay at the root; `uv run
  pytest` keeps running the suite from the root. `manage.py` commands run
  as `uv run src/manage.py …`.
- Documents stay in `docs/` at the root, the generated
  `database-schema.html` among them: only a document the web app itself
  serves or links belongs in `src/`, and none does yet.
- The image copies the project file, the lock and `src/` without its
  tests; it serves `orgsyndb.wsgi`.
- CI, `.gitignore`, the README, AGENTS.md and `docs/DEVELOPMENT.md` name
  the new paths.
- The specs lose their file paths: web-app's "Application project" is
  removed; "Page shell", "Application image", "Diagram command",
  "Page" (database-diagram) and three lab-demo requirements keep their
  behaviour without naming files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: "Application project" removed; "Page shell" without the
  source directory of its stylesheets.
- `container-deployment`: "Application image" without file lists.
- `database-diagram`: the diagram's file left to the code.
- `lab-demo`: the demo registry and procedures named without paths.

## Impact

- Every tracked application file moves; history follows with
  `git log --follow`.
- `DJANGO_SETTINGS_MODULE` becomes `orgsyndb.settings`; the WSGI module
  `orgsyndb.wsgi`. The VPS rebuilds the image; its compose file and
  environment keep their names.
- Local checkouts keep `.venv/` at the root.
