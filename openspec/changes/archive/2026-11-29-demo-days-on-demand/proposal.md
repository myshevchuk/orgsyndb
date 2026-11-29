## Why

The seeding-day checks in `webapp/tests/test_demo_days.py` write the
demo data set as of five days, one write per day and test process, 23
to 45 s each on CI. They check the scenarios "Levels on any seeding
day" and "Any seeding day" of `lab-demo`: that the demo is complete
whatever day it is seeded on. That depends on the demo generator and
on the stock level, forecast and planning code, not on most changes
the lab suite runs for, and the lab's own calendar arithmetic has its
own fast tests.

## What Changes

- `test_demo_days.py` carries the pytest marker `seeding_days`;
  `webapp/pyproject.toml` registers it and excludes it by default.
  `uv run pytest -m seeding_days tests/test_demo_days.py` runs them.
- A workflow `Demo seeding days (informational)`
  (`.github/workflows/demo-days.yml`) runs them on PostgreSQL when
  `webapp/demo/`, `inventory/`, `planning/`, `tasks/` or the tests'
  support files change, and on request; it never blocks a merge.
- `AGENTS.md`, `docs/DEVELOPMENT.md`, `README.md` and
  `openspec/STATE.md` say so.

## Why No Spec Changes

No test and no requirement goes: the two scenarios keep their checks,
which run when the code they depend on changes. No application code
changes.

## Impact

- Code touched: `webapp/pyproject.toml`, `webapp/tests/test_demo_days.py`,
  `.github/workflows/demo-days.yml`, and the documents above.
- Risk: a change outside the listed paths that breaks a seeding day is
  found only on the next run of the workflow.

## Verification

1. `uv run pytest --collect-only -q` deselects the 75 seeding-day tests;
   with `-m seeding_days` they are collected.
2. The workflow runs on the push (it touches its own file) and passes.
3. `Lab application` on CI against 6 min before.
