# Relay record: order-workbench-smoothing

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-18 | Claude (subagents and headless) | read as unavailable from the owner's mock-up rule |
| 2026-12-19 | Claude | available: owner clarified the rule covered mock-ups only |
| 2026-12-18 | Antigravity | unavailable except for mock-ups: owner, limits low |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | inline | proposal | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, inline | inline | stage 1 is the orchestrator's | not recorded | not recorded | not recorded | not recorded | 2026-12-18 | 2026-12-18 | done |
| 2 | critic | critique | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | — | not recorded | not recorded | not recorded | not recorded | 2026-12-18 | 2026-12-18 | done |
| 3 | test-writer | tests, red-first | gpt-6.2-sol | not recorded | medium | not recorded | Codex standard | preferred | — | not recorded | not recorded | not recorded | not recorded | 2026-12-18T20:36:24.406Z | 2026-12-18T20:59:10.823Z | done |
| 4 | implementer | Deep implementation | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | — | not recorded | not recorded | not recorded | not recorded | 2026-12-18T20:59:47.628Z | 2026-12-18T21:29:28.145Z | handed back: disputed tests |
| 4 | inline | disputed tests settled | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, inline | inline | hand-back resolution is the orchestrator's | not recorded | not recorded | not recorded | not recorded | 2026-12-18T21:30Z | 2026-12-18T22:00Z | done |
| 5 | doc-writer | README.md update | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | — | not recorded | not recorded | not recorded | not recorded | 2026-12-18T21:53:00.385Z | 2026-12-18T21:58:15.566Z | done |
| 5 | inline | README: two flagged passages outside the doc writer's scope | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, inline | inline | small fix of a flagged finding | not recorded | not recorded | not recorded | not recorded | 2026-12-18T22:00Z | 2026-12-18T22:05Z | done |
| 6 | reviewer | review of 87e07a39..HEAD | opus | not recorded | high | not recorded | Claude reviewer | preferred-equivalent | independent of the Codex authors; Codex standard would review its own family | not recorded | not recorded | not recorded | not recorded | 2026-12-19T07:49:12.289Z | 2026-12-19T07:55Z | done |
| 6 | inline | post-review fixes | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, inline | inline | small fixes after review (owner rule) | not recorded | not recorded | not recorded | not recorded | 2026-12-19T07:55Z | 2026-12-19T08:05Z | done |

## Routing

test writer / implementer overlap: Codex and Codex — Claude was then read as unavailable, Antigravity marked unavailable

question 4: Codex standard at high, Deep — correctness turns on end-date bounds across the end action, the edit form and the admin, htmx answers and the run withdrawal form; question 3's UI pool (Antigravity neon, Claude ui-specialist) is empty under the operator's markings · re-routes: none
post-review: inline (htmx wording narrowed to start and end, Abfüllen flask and default-choice wording in the spec; dead popup CSS; stale preview docstring; 2 production and 23 test lines wrapped to 79 columns): small, localized edits, no open public behavior · follow-up review: skipped — the edits change no behavior beyond spec wording aligned to tested code, and the area and browser suites were re-run

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol high | not ready: end-date rules conflict with Order record | 2 | 3 | 1 | 2 | 5 | 0 |
| Review | run, Claude reviewer (opus, high); independent of the Codex-written files | ready with fixes | 0 | 4 | 9 | — | 7 | 6 |

## Hand-backs

- 6 (noted, rejected for this change): the stage tab list also holds procedure links and a group heading (ARIA) — moving the links breaks the Order page requirement and its tests; recorded in STATE.md. Old admin-backdated orders now refuse edits: alpha, demo reseeded. `seed.py` finishes stages under a frozen clock. Withdrawal tests accept several status codes: they still assert that nothing is booked. Private bookings helpers imported from the view: they work, left as is. Unreachable `end` guard: harmless.

- 4: 12 disputed assertions in tests outside the test writer's files (Auftragsdaten column, history read from page text, notebook code `ZZ` for `ZZ-1/1`, admin stage date on the booking day) — tests were wrong; corrected inline (8856f9c9), spec example fixed to `ZZ-1` (1a4a72fa)

## Test boundary

stage 3: held (relay.md is the orchestrator's)
stage 4: held — HEAD at df71af49, nothing staged, no test edited, every path named
