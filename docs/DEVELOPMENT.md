# Development notes

The lab application tests live in `webapp/tests/`. For local setup and
test commands, see the [README](../README.md#local-development).
The repository's test workflow is described in [AGENTS.md](../AGENTS.md#tests).

## Local runs and CI

While working, run the tests for the area the change touches, serially.
Use `gh run list --commit <sha>` to check the CI result of the commit
the branch started from. If CI has no result or the run failed, run the
full suite locally with `uv run pytest -n auto` from `webapp/`.

| Workflow | Runs | Pushes that trigger it |
|---|---|---|
| [Lab application](../.github/workflows/webapp.yml) | Default suite and browser tests in separate jobs, both on PostgreSQL 18 | Changes under `webapp/` or `deploy/`, or to the workflow file |
| [Demo data (informational)](../.github/workflows/demo-data.yml) | Tests marked `demo_data` on PostgreSQL 18 | Python changes under `webapp/`, changes under `webapp/demo/`, or changes to `webapp/pyproject.toml`, `webapp/uv.lock` or the workflow file |

Both workflows can also run on demand. New pushes cancel superseded runs
on change branches. A change branch needs a green **Lab application** run
before it is merged. A failing **Demo data (informational)** run leaves
the merge unblocked. Fix it before reseeding the demo.

CI runs the default suite with `uv run pytest -n auto`. The
pytest-xdist plugin distributes tests across multiple processes.
pytest-django gives each process its own test database. The default
selection excludes `browser` and `demo_data` through
`webapp/pyproject.toml`. The browser job installs Chromium's headless
shell and runs `uv run pytest -m browser -n auto --dist=loadscope`,
keeping each test class in one process. It uploads
`webapp/test-results/` if the tests fail and the directory exists.

## Reuse the demo data in tests

Many test classes need the demo data set. In
`webapp/tests/demo_support.py`, `seed(day)` runs the `demo_data` command
with the date fixed for the test. `SeededCase` uses `seed_once(day)` to
avoid repeating that work for every class.

On the first call for a day in a test process, `seed_once(day)` writes
the data set, compares the database tables before and after, and saves
the rows of the tables that changed. Later calls for that day restore
those rows and reset the ID sequences with
`connection.ops.sequence_reset_sql`. The restore runs inside the
class's `setUpTestData` transaction and rolls back with it.

Use `seed_once(day)` on a database that contains only the records
created by migrations, inside a transaction that rolls back after the
test class. A test that writes other records first must call `seed(day)`
instead.

The demo command tests use `seed_once(day)` for starting data where
appropriate. The command under test still runs against the database,
including when it replaces existing data or fails. The `demo_data`
marker covers the command's tests, the language tests in
`test_demo_records.py` and the checks for five seeding dates in
`test_demo_days.py`. Run them locally with `uv run pytest -m demo_data`.
CI runs them in the informational workflow. Writing the set exercises
records across the application, so a change elsewhere can break seeding
or replacement.
