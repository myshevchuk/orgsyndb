# Tasks: Faster demo tests

## 1. Seeding

- [x] 1.1 `test_demo_command.py` and `test_demo_records.py`: `seed(DAY)`
  becomes `seed_once(DAY)`; the writes under test stay real.

## 2. Records

- [x] 2.1 `openspec/STATE.md` "Faster tests" and `docs/DEVELOPMENT.md`: the
  result and what stays slow.

## 3. Verification

- [x] 3.1 Both files serially and under `-n auto`, with durations before
  and after.
- [x] 3.2 CI's `Lab application` time after the push.
