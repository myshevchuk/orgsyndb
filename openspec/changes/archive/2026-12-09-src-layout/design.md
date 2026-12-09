## Context

The project moved from `webapp/` to the root on 2026-12-07
(`app-at-repo-root`). The owner now wants it under `src/`, with the
configuration in a package named after the project and in-app
documents beside the code.

## Decisions

1. **`src/` holds `manage.py`, the packages, `tests/` and `docs/`.**
   `pyproject.toml` and `uv.lock` stay at the root, with pytest's
   `pythonpath = ["src"]` and `testpaths = ["src/tests"]`, so the
   environment and `uv run pytest` stay where they are. *Rejected:* the
   cookiecutter-django layout (`config/` plus apps as subpackages of
   `orgsyndb`), which rewrites every import and every migration's module
   path; a project file inside `src/`, which moves the environment and
   every command.
2. **Configuration package `orgsyndb`.** `settings.py`, `urls.py`,
   `wsgi.py` and `config.py` move from `orgsyndb_web` to
   `src/orgsyndb/`; `orgsyndb_web` keeps its app label, so its table,
   migrations and static paths are unchanged.
3. **Documents by reach.** A document the web app serves or links
   lives with the code in `src/`; every other document, the README, the
   guides, the planning notes and the generated table diagram, which
   describes the application rather than being part of it, stays in
   `docs/` at the root. No document is served or linked by the app
   today, so none moves; `schema_diagram` keeps writing
   `docs/database-schema.html` at the repository root.
4. **Paths leave the specs.** A requirement that only fixed a path is
   removed; one that also states behaviour keeps the behaviour. Tests that
   only pinned the removed paths go with them.
5. **Tests find repository files** through one constant for the
   repository root, separate from the project root under `src/`.

## Risks / Trade-offs

- [A path missed in CI, the Dockerfile or a test] → the full suite and
  an image build run before merge.
- [Old checkouts with stray `__pycache__` at the root] → harmless;
  `.gitignore` covers them.

## Migration Plan

`git mv`; no schema or data change. The VPS rebuilds the image from the
new paths and restarts `web` as usual.
