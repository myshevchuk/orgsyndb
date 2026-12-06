## MODIFIED Requirements

### Requirement: Application project
`webapp/` SHALL hold a Django project: `pyproject.toml`, declaring the Python it requires and naming Django, django-simple-history, psycopg, gunicorn and whitenoise as dependencies; `uv.lock`; `manage.py`; and the packages `orgsyndb_web`, which holds the settings, the URLs and the page shell, `accounts` and `tasks`. The application's tests live in `webapp/tests/` as `unittest.TestCase` classes, and `uv run pytest` in `webapp/` runs them, except the tests marked `demo_data`, which write the demo data set, and those marked `browser`, which drive the lab's pages in a headless Chromium; `uv run pytest -m demo_data` and `uv run pytest -m browser` run those. A `pytest` run at the repository root without arguments collects only `tests/`, so the program's suite needs no Django. Nothing under `tools/` imports from `webapp/`.

#### Scenario: Project file
- **WHEN** a test reads `webapp/pyproject.toml`
- **THEN** `requires-python` is set and the dependencies name the five packages

#### Scenario: Root suite leaves the application out
- **WHEN** `pytest --collect-only -q` runs at the repository root
- **THEN** no collected test lies under `webapp/`

#### Scenario: Browser tests run on request
- **WHEN** `uv run pytest --collect-only -q` and `uv run pytest -m browser --collect-only -q` run in `webapp/`
- **THEN** the first collects no test marked `browser` and the second collects only tests marked `browser`, at least one of them
