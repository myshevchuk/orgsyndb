## Why

`demo-days-on-demand` took the seeding-day checks out of the default
run. The demo data command's own tests (`test_demo_command.py`) and the
language tests of `test_demo_records.py` still write the data set for
real in every `Lab application` run, about 14 s per write alone. Like
the seeding days, they guard the demo database only, never real data.

## What Changes

- One pytest marker, `demo_data`, replaces `seeding_days`: on
  `test_demo_days.py`, `test_demo_command.py` and
  `test_demo_records.py`'s `LanguageTests`. `webapp/pyproject.toml`
  excludes it by default; `uv run pytest -m demo_data` runs them.
- `.github/workflows/demo-days.yml` becomes `demo-data.yml`,
  `Demo data (informational)`, running every `demo_data` test on each
  change to Python code under `webapp/`: `--replace` deletes every lab
  record, so a new record anywhere can break it. It never blocks a
  merge.
- `AGENTS.md`, `docs/DEVELOPMENT.md`, `README.md` and
  `openspec/STATE.md` say so.

## Why No Spec Changes

No test and no requirement goes; the tests run in their own workflow.
No application code changes.

## Impact

- Code touched: `webapp/pyproject.toml`, the three test files, the
  workflow, the documents above.
- Risk: a change that breaks `--replace` no longer blocks a merge; the
  informational run reports it, and `AGENTS.md` has it fixed before
  the demo is next reseeded.

## Verification

1. Collection: 109 tests deselected by default, collected with
   `-m demo_data`.
2. Both workflows green on the push; `Lab application` time against
   5.6 min.
