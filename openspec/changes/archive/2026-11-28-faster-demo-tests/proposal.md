## Why

The `Lab application` workflow grew from about 4.5 minutes on CI
(2026-11-21) to 29 minutes (2026-11-28). A local parallel run spends
2,514 s of its test time, 81 % of it, in `webapp/tests/test_demo_command.py`
(30 tests, 2,037 s), with `test_demo_records.py` (349 s) and
`test_demo_days.py` (233 s) next. Each of their tests writes the demo data
set at least once, and with the richer demo one write takes about 14 s alone
and 60 to 90 s with every worker busy.

`seed_once` in `webapp/tests/demo_support.py` already writes the data set
once per test process and restores its rows for later callers, and
`SeededCase` uses it; `openspec/STATE.md` lists the 30 direct `seed(DAY)`
calls in `test_demo_command.py` and `test_demo_records.py` as still open.
Each of them is the first write of its test on an empty database, outside
any mock, which is the case `seed_once` serves.

## What Changes

- `webapp/tests/test_demo_command.py` and `webapp/tests/test_demo_records.py`
  call `seed_once(DAY)` where they called `seed(DAY)`. The writes under test
  (`run()`, `run("--replace")`, `run("--if-empty")`, and every write under a
  mock) stay real writes.
- `openspec/STATE.md`'s "Faster tests" item and `docs/DEVELOPMENT.md` record
  the result.

## Why No Spec Changes

Every requirement under `openspec/specs/` stays true: no application code
changes. The tests keep their assertions; only the way each reaches the
seeded starting state changes, and `seed_once` leaves the database holding
the same rows as `seed`, with the id sequences past them. The tests stay
red if the command breaks, since every test that seeds also runs the command
under test, and `seed_once`'s first write in each process is a real one.

## Impact

- Code touched: `webapp/tests/test_demo_command.py`,
  `webapp/tests/test_demo_records.py`, `openspec/STATE.md`,
  `docs/DEVELOPMENT.md`.
- Risks: a sequence that the real write advances on a table whose rows end
  up unchanged is not advanced by the restore; tests asserting the next
  issued ID would show it. A test that writes rows before its first seed
  would poison the cache; none does today.

## Verification

1. `uv run pytest tests/test_demo_command.py tests/test_demo_records.py` in
   `webapp/` passes serially, and again under `-n auto`.
2. The two files' durations before and after, serial.
3. CI's `Lab application` run time before (29 min) and after.
