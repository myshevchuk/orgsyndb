# Relay record: show-procedures

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-07 | all families | none marked unavailable; Claude delegates excluded by the operator's standing default |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 proposal | inline | proposal, design, tasks, five spec deltas | claude-opus-5-5 | not recorded | medium | not recorded | Claude orchestrator | inline | stage 1 is the orchestrator's | not recorded | not recorded | not recorded | not recorded | not recorded | 2026-12-07T20:24:35.000Z | done |
| 2 critic | codex exec | critique of the change | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | author is Claude | 111031 | 0 | 998912 | 8334 | 2026-12-07T20:24:43.181Z | 2026-12-07T20:28:01.726Z | done |
| 2 amendment | inline | amend the change after the critic | claude-opus-5-5 | not recorded | medium | medium | Claude orchestrator | inline | accepted findings are OpenSpec edits | 20 | 13368 | 2971437 | 8807 | 2026-12-07T20:38:51.325Z | 2026-12-07T20:40:14.026Z | done |
| 3 tests | agy | red-first tests for tasks 1.1–1.5 | gemini-4-hydrogen-high | not recorded | high | not recorded | Antigravity hydrogen, high | fallback | spreading: Codex takes stage 4, so the test writer goes outside its family | 0 | not recorded | 18543831 | 89411 | 2026-12-07T20:40:41.939Z | 2026-12-07T21:03:21.546Z | done |
| 4 implementer | codex exec | tasks 2.1–2.8 | gpt-6.2-sol | not recorded | medium | not recorded | Codex standard, medium | preferred | routing question 5 | 196841 | 0 | 13899520 | 35992 | 2026-12-07T21:04:22.767Z | 2026-12-07T21:26:14.690Z | handed back: disputed tests |
| 5 docs | codex exec | README.md update | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | operator's documents rule names the Codex doc writer | 64934 | 0 | 894592 | 7751 | 2026-12-07T21:53:46.861Z | 2026-12-07T21:56:44.605Z | done |
| 6 review | codex exec | webapp/tests/ | gpt-6.2-sol | not recorded | high | not recorded | Codex standard, high | preferred | tests were written by Antigravity and the orchestrator | 128575 | 0 | 2835072 | 8329 | 2026-12-07T21:57:04.613Z | 2026-12-07T22:00:39.433Z | done |
| 6 review | agy | application code, templates, CSS, translations, README.md | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon, high | fallback | hard rule: Codex wrote these files | 0 | not recorded | 5950018 | 39873 | 2026-12-07T21:57:04.613Z | 2026-12-07T22:05:20.550Z | done |
| post-review | inline | tests and two small fixes | claude-opus-5-5 | not recorded | medium | medium | Claude orchestrator | inline | small post-review fixes are the orchestrator's | 44 | 116766 | 2871175 | 9745 | 2026-12-07T22:05:20.550Z | 2026-12-07T22:09:13.587Z | done |

## Routing

test writer / implementer overlap: none

question 5: Codex standard, medium; the behaviour was settled and the tests decide it · re-routes: none
post-review: inline (volume sort keys, English state labels, five tests): small, localized, tested · follow-up review: skipped: fixes are small and covered by new tests

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol | not ready: notebook and print requirements conflict; creation dialogs missing from tasks | 3 | 5 | 2 | 0 | 10 | 0 |
| Review | run, Codex gpt-6.2-sol (tests) | not ready | 1 | 5 | 1 | — | 3 | 4 |
| Review | run, Antigravity gemini-4-neon-high (code, README) | ready with fixes | 0 | 1 | 3 | — | 2 | 2 |

## Hand-backs

- 3: none; the orchestrator declared the strong columns of both lists and restored the shared check the test writer had skipped.
- 4: four disputed tests (a save overwriting `edited_at`, a reagent added to a checked revision, a missing short name, a lazy string compared as text) — fixed in the tests; four substance-page tests expecting unlinked IDs were fixed the same way.

## Test boundary

3: held
4: held
