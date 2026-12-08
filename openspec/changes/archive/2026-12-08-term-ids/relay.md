# Relay record: term-ids

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-08 | all families | none marked unavailable |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 proposal | inline | proposal, design, tasks, 5 spec deltas | claude-opus-5-5 | not recorded | medium | not recorded | Claude, inline | inline | stage 1 is the orchestrator's | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 2 critic | codex exec | critique of the proposal | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | author is Claude, so Claude excluded | 142562 | 0 | 1836800 | 10443 | 2026-12-08T20:35:31.567Z | 2026-12-08T20:39:52.629Z | done |
| 2 amend | inline | critic findings into the proposal | claude-opus-5-5 | not recorded | medium | not recorded | Claude, inline | inline | OpenSpec artifacts stay with the orchestrator | not recorded | not recorded | not recorded | not recorded | 2026-12-08T20:39:52.629Z | 2026-12-08T20:42:30.105Z | done |
| 3 tests, run 1 | agy | red-first: helpers, registry, demo, procedures, tasks, overview | gemini-4-hydrogen-high | not recorded | high | not recorded | Antigravity hydrogen, high | fallback | family separation from the planned Codex implementer; spreading | 0 | not recorded | 18475382 | 122056 | 2026-12-08T20:42:30.105Z | 2026-12-08T21:07:07.563Z | done |
| 3 tests, run 2 | agy | red-first: inventory, planning, forms, dialogs, browser tests | gemini-4-hydrogen-high | not recorded | high | not recorded | Antigravity hydrogen, high | fallback | as run 1; split for size (104 test files used keys) | 0 | not recorded | 32266838 | 302157 | 2026-12-08T21:07:44.902Z | 2026-12-08T21:36:57.334Z | done |
| 4 implementer | codex exec | tasks 1.1, 1.2, 3.1–3.4, 4.1 | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | Deep pool, question 4 | 253661 | 0 | 38537216 | 63468 | 2026-12-08T21:37:22.751Z | 2026-12-08T22:22:40.124Z | handed back: disputed tests |
| 4 hand-back | inline | disputed tests fixed, area runs | claude-opus-5-5 | not recorded | medium | not recorded | Claude, inline | inline | hand-back settled by the orchestrator: tests were wrong | not recorded | not recorded | not recorded | not recorded | 2026-12-08T22:22:40.124Z | 2026-12-08T22:48:40.805Z | done |
| 5 docs | codex exec | README.md update | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | doc-writer preferred entry; AGENTS.md routes README to Codex | 40617 | 0 | 270464 | 3036 | 2026-12-08T22:48:40.805Z | 2026-12-08T22:49:57.899Z | done |
| 6 review | agy | production code, migrations, templates, demo, README, schema diagram | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon, high | fallback | Codex wrote these files, so Codex is excluded | 0 | not recorded | 10620988 | 48208 | 2026-12-08T22:50:16.147Z | 2026-12-08T22:58:59.960Z | done |
| 6 review | codex exec review | tests/ | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | tests written by Antigravity and Claude | not recorded | not recorded | not recorded | not recorded | 2026-12-08T22:50:16.147Z | 2026-12-08T22:58:59.960Z | done |
| post-review | inline | schema-diagram null notes (red-first test, fix); five test tightenings | claude-opus-5-5 | not recorded | medium | not recorded | Claude, inline | inline | small fixes after review, per the owner's standing instruction | not recorded | not recorded | not recorded | not recorded | 2026-12-08T22:58:59.960Z | not recorded | done |

## Routing

test writer / implementer overlap: none

question 4: Codex standard, high: the duplicate rule turns on interacting branches (field errors versus database constraints, both languages, tree versus flat models) across every package · re-routes: none
post-review: inline (schema-diagram null notes, test tightening): small and local · follow-up review: skipped: one three-line code fix with a red-first test, the rest test-only

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol high | not ready | 3 | 1 | 0 | 1 | 4 | 0 |
| Review | run, Antigravity gemini-4-neon-high (code, docs) and Codex gpt-6.2-sol high (tests) | not ready / findings | 1 | 7 | 3 | — | 6 | 2 |

Rejected: the out-of-range filter ID causing a 500 (not reproducible: Django answers an out-of-range integer lookup with no rows); an unknown article-list category kept selected (behaviour unchanged by this change).

## Hand-backs

- 4: disputed tests (a fixture naming a reaction type by its old key, the label-order test reading pairs wrongly and switching language through settings, a label helper merging groups and classes by ID, lab-saved compared whole, option values, a picker URL and schema columns naming keys) — the tests were wrong; fixed inline and committed, the implementation kept.

## Test boundary

3 run 1: held
3 run 2: held
4: held — HEAD unchanged, nothing staged, no test file edited, only named trees written
