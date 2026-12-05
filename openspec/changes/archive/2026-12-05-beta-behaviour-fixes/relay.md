# Relay record: beta-behaviour-fixes

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-05 | Antigravity | unavailable |
| 2026-12-05 | Codex for critic, tests, implementation, docs; Claude for review | operator assignment |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | inline | proposal, design, tasks, deltas; owner revisions | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | author | not recorded | not recorded | not recorded | not recorded | not recorded | 2026-12-05T21:29:00.000Z | done |
| 2 | codex critic | critique proposal | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | operator assignment | 126412 | 0 | 1431936 | 9949 | 2026-12-05T21:29:57.310Z | 2026-12-05T21:33:46.513Z | done; snapshot held |
| 3 | codex test writer | tasks 1.1, 2.1, 2.2, 4.1, 5.1, red-first | gpt-6.2-sol | gpt-6.2-sol | medium | medium | Codex standard | preferred | operator assignment | 125594 | 0 | 3644544 | 19184 | 2026-12-05T21:35:37.934Z | 2026-12-05T21:43:12.067Z | done |
| 3 | inline | two goods-receipt assertions changed by the delta | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | small test edit | not recorded | not recorded | not recorded | not recorded | 2026-12-05T21:43:12.067Z | 2026-12-05T21:43:53.262Z | done |
| 4 | codex implementer | tasks 1.2, 2.3, 4.2, 4.3, 5.2 | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard (Deep) | preferred | operator assignment | 179359 | 0 | 14466432 | 40677 | 2026-12-05T21:43:53.262Z | 2026-12-05T22:25:33.729Z | handed back: disputed tests (7 older assertions) |
| 4 | inline | align 7 older tests and controller list with the deltas | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | hand-back settled | not recorded | not recorded | not recorded | not recorded | 2026-12-05T22:25:33.729Z | 2026-12-05T22:33:07.869Z | done |
| 5 | codex doc writer | README: substance form, goods receipt, record a batch, stock after | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | operator assignment | 50913 | 0 | 348416 | 3887 | 2026-12-05T22:33:07.869Z | 2026-12-05T22:34:39.615Z | done |
| 6 | reviewer | review branch against change | claude (reviewer definition) | not recorded | definition | not recorded | Claude reviewer | fallback | operator assignment: separate Claude reviewer | 124 | 183537 | 7580625 | 49293 | 2026-12-05T22:34:51.202Z | 2026-12-05T22:49:20.083Z | ready with fixes |
| post-review | inline | test fixes, docstring, alias, README notes | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | small and localized | not recorded | not recorded | not recorded | not recorded | 2026-12-05T22:49:20.083Z | 2026-12-05T22:49:20.083Z | done |

## Routing

test writer / implementer overlap: Codex for both, by the operator's assignment (Antigravity unavailable)

question 4: Codex standard high (Deep): derivation across save paths, receipt mode, preview projection · re-routes: none
post-review: inline (tests, a docstring, a local rename, README sentences): small, localized · follow-up review: skipped: fixes are test strengthening and wording, suite green

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol high; second pass not possible (only Antigravity eligible, unavailable) | not ready | 4 | 2 | 0 | 1 | 6 | 0 |
| Review | run, Claude reviewer | ready with fixes | 0 | 3 | 7 | — | 9 | 1 |

## Hand-backs

- 4: seven older tests asserted the replaced behaviour (empty history entry on an unchanged save, snapshot and form without mw_override, digest restored after structure removal, controller list) — updated inline, each following from a delta or the F7-2 fix.
- 6 (rejected): preview projection ignores zero-valued entered quarters of an undelivered item when back-dated into a previous year — a rare edge; kept as noted.

## Test boundary

3: held · 4: held (no test file edited; every path named)
