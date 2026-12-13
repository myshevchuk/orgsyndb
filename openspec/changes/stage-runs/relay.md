# Relay record: stage-runs

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-12 | Antigravity | unavailable (low on usage; use only when asked) |
| 2026-12-13 | Antigravity | available |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | inline | proposal, design, tasks, six spec deltas | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, inline | inline | stage 1 is the orchestrator's | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 2 | critic | critique of the proposal | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex `standard`, `high` | preferred | proposal author is Claude | 166794 | 0 | 2092672 | 11379 | 2026-12-13T09:05:42.465Z | 2026-12-13T09:10:00.202Z | done: not ready, five blocking findings, proposal amended |
| 3 | test-writer | tests of the restated requirements | sonnet (definition) | not recorded | high (definition) | not recorded | Claude `test-writer` | fallback | family separation from the Codex implementer; Antigravity marked unavailable | 400 | 750725 | 37224340 | 168968 | not recorded | not recorded | done (usage includes the fix round below) |
| 4 | implementer | Deep implementation in `src/` and the schema diagram | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex `standard`, `high` | preferred | Deep: state gates, replanning and concurrency | 258630 | 0 | 31642368 | 65055 | 2026-12-13T09:43:45.709Z | 2026-12-13T10:25:35.304Z | handed back: disputed tests |
| 3 | test-writer (same agent, resumed) | fix the 36 disputed tests | sonnet (definition) | not recorded | high (definition) | not recorded | Claude `test-writer` | fallback | same as stage 3 | counted above | counted above | counted above | counted above | not recorded | not recorded | done: suite green, 4663 passed |
| 5 | doc-writer | `README.md`, `docs/PLANNING.md`, `docs/PLANNING.de.md` | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex `standard`, `high` | preferred | pool preference | 89220 | 0 | 984192 | 9657 | 2026-12-13T11:09:23.435Z | 2026-12-13T11:12:57.916Z | done |
| 6 | reviewer | the Claude-written tests | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex `standard`, `high` | preferred | tests written by Claude | 211657 | 0 | 3175552 | 8842 | 2026-12-13T11:13:19.407Z | 2026-12-13T11:17:06.939Z | done: not ready |
| 6 | reviewer | the Codex-written code and documents | opus (definition) | not recorded | high (definition) | not recorded | Claude `reviewer` | fallback | code and documents written by Codex; Antigravity marked unavailable | 148 | 244744 | 12521129 | 50646 | not recorded | not recorded | done: ready with fixes |
| post-review | inline | spec amendment, test and code fixes | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, inline | inline | small localized fixes, per operator | not recorded | not recorded | not recorded | not recorded | not recorded | 2026-12-13T12:04:35.890Z | done: full suite green, 4669 passed |

## Routing

test writer / implementer overlap: none

question 4: Codex `standard`, `high` (Deep: interacting state gates, replanning of recorded work, journal concurrency) · re-routes: none
post-review: inline (spec amendment for run actions on ended orders; red-first test and fix; run numbers in one query; stage refusal reasons; demo stages finished by a done run; run wording in refusals; test fixture fixes and coverage): operator asked for small changes inline, each a localized edit · follow-up review: skipped: every fix is small and carries its own test, the blocking one red first, and the full suite is green

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol | not ready | 5 | not recorded | not recorded | not recorded | all but one | 1 (a pre-existing `route` wording point) |
| Review (tests) | run, Codex gpt-6.2-sol | not ready | 2 | 8 | 0 | — | 9 | 1 (`done_run` reusing the first run is its documented contract) |
| Review (code and docs) | run, Claude reviewer | ready with fixes | 1 | 3 | 5 | — | 8 | 1 (migration names are the generated ones) |

## Hand-backs

- 4: the implementer disputed 36 tests (removed `Entry.stages`, stage selectors catching nested runs, messages carried between posts, one entry given to several runs, a cached reverse relation, fixtures with a product batch) — all test mistakes; sent back to the same test writer, which fixed them.

## Test boundary

3: held · 4: held (only `src/` outside `src/tests` and `docs/database-schema.html`) · 6 (Codex): held, snapshot unchanged
