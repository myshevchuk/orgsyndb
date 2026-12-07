## Why

The repository once held a static site beside the lab application, so
the application lived in `webapp/`. The static site is gone and the
application is the product; the extra directory only lengthens every
path and every command (`cd webapp`, `working-directory: webapp`).

## What Changes

- **BREAKING** The Django project moves from `webapp/` to the
  repository root: `pyproject.toml`, `uv.lock`, `manage.py`, the
  packages and `tests/`. `webapp/docs/database-schema.html` joins the
  other documents as `docs/database-schema.html`.
- `uv run pytest` and every `manage.py` command run at the repository
  root; the local environment is `.venv/` there.
- The image copies `pyproject.toml`, `uv.lock`, `manage.py` and the
  packages through an allowlist in `Dockerfile.dockerignore`, and
  nothing else; it keeps living in `/opt/orgsyndb/`, now `/opt/orgsyndb/app`.
- The CI workflows run at the root and trigger on the application's
  files instead of `webapp/**`.
- `.gitignore`, README, `AGENTS.md` and the specs name the new paths.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: the project at the repository root, the tests in `tests/`,
  the stylesheets collected from `orgsyndb_web/static/site/`.
- `container-deployment`: the image's inputs and its ignore file.
- `database-diagram`: the diagram at `docs/database-schema.html`.
- `lab-demo`: the demo files in `demo/`.

## Impact

- Every tracked file under `webapp/` moves; history follows with
  `git log --follow`.
- Local checkouts need `uv sync` at the root once; the old
  `webapp/.venv/` can be deleted.
- `deploy/webapp/Dockerfile` keeps its path; it names the image, not
  the directory.
