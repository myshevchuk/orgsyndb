## MODIFIED Requirements

### Requirement: Application project
The repository root SHALL hold the Django project: `pyproject.toml`, declaring the Python it requires and naming Django, django-simple-history, psycopg, gunicorn and whitenoise as dependencies; `uv.lock`; `manage.py`; and the packages `orgsyndb_web`, which holds the settings, the URLs and the page shell, `accounts` and `tasks`. The application's tests live in `tests/` as `unittest.TestCase` classes, and `uv run pytest` at the repository root runs them, except the tests marked `demo_data`, which write the demo data set, and those marked `browser`, which drive the lab's pages in a headless Chromium; `uv run pytest -m demo_data` and `uv run pytest -m browser` run those.

#### Scenario: Project file
- **WHEN** a test reads `pyproject.toml`
- **THEN** `requires-python` is set and the dependencies name the five packages

#### Scenario: Browser tests run on request
- **WHEN** `uv run pytest --collect-only -q` and `uv run pytest -m browser --collect-only -q` run at the repository root
- **THEN** the first collects no test marked `browser` and the second collects only tests marked `browser`, at least one of them

### Requirement: Page shell
Every page but the admin's SHALL link, from `/static/site/`, `tokens.css`, `base.css`, `screen.css` with `media="screen"` and `print.css` with `media="print"`, all collected from `orgsyndb_web/static/site/`, then `/static/tom-select/tom-select.css`, and then `/static/lab.css`, and load `/static/site/site.js`, then htmx, Stimulus, Tom Select, and then `/static/lab.js`, all but `site.js` with `defer` (Scripts). Every such page holds a skip link to `#main`, a `header.site-header`, exactly one `main` with `id="main"`, a `<meta name="viewport" content="width=device-width, initial-scale=1">` and a `<meta name="color-scheme" content="light dark">`. The header holds the sidebar's toggle, a button `Menü` (`Menu`) whose state `site.js` keeps in the browser's local storage for the host and reports in `aria-expanded`; the site title `OrgSynDB`, linking to `/`; the navigation (Navigation), the header's only `nav`; and the signed-in user's initials and a sign-out button, or a link `Anmelden` (`Sign in`). No page of the application holds a search form in its header. A message confirming a saved change shows above the content. The admin keeps Django's own pages and scripts. Nothing the application serves or renders reads a file outside the application's packages.

#### Scenario: Shell
- **WHEN** a test client requests `/tasks/` signed in as `KL` and once not signed in
- **THEN** both pages link the six stylesheets in that order, hold the skip link, the site title linking to `/`, no `form.site-search` and one `nav`, the first shows `KL` and a sign-out form and the second a link to the sign-in page

#### Scenario: Scripts on every page
- **WHEN** a test client requests the item list, an item's page and `/planning/`
- **THEN** each loads `/static/site/site.js`, and then `/static/htmx/htmx.min.js`, `/static/stimulus/stimulus.umd.js`, `/static/tom-select/tom-select.complete.min.js` and `/static/lab.js`, the last four with `defer`
