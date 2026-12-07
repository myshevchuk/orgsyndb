## MODIFIED Requirements

### Requirement: Application image
`deploy/webapp/Dockerfile` SHALL build an image from a `fedora` base image that installs Python and uv, copies from the build context, the repository root, `pyproject.toml`, `uv.lock`, `manage.py` and the application's packages, and nothing else (no tests, documents, specifications or deployment files), installs the locked dependencies without the development ones, and collects the static files. It runs as the user `orgsyndb` with UID 1000 and exposes port 8000. Its command applies pending migrations, then runs `manage.py demo_data --if-empty`, which seeds an empty database when `ORGSYNDB_DEMO` is true and otherwise changes nothing (lab-demo "Demo data command"), and then serves `orgsyndb_web.wsgi` with gunicorn on `0.0.0.0:8000`. `deploy/orgsyndb.env.example` names `ORGSYNDB_DEMO`, commented out, with a comment saying that it fills an empty database with invented records whose accounts share a password shown on the sign-in page, and is for test deployments only.

#### Scenario: Image inputs
- **WHEN** a test reads `deploy/webapp/Dockerfile`
- **THEN** it names a `fedora` base image, `uv sync --frozen --no-dev`, `collectstatic`, `migrate`, `demo_data --if-empty` and `gunicorn`, in the command in the order `migrate`, `demo_data`, `gunicorn`, no `site/` path, and `USER orgsyndb`, and `Dockerfile.dockerignore` admits `pyproject.toml`, `uv.lock`, `manage.py` and the application's packages and nothing else, not `tests/`, `docs/`, `openspec/` or `deploy/`

#### Scenario: Demo flag in the example settings
- **WHEN** a test reads `deploy/orgsyndb.env.example`
- **THEN** it holds the line `#ORGSYNDB_DEMO=false`
