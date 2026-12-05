# Relay record: stepwise-delivery-notes

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-05T09:30Z | Claude workers | unavailable (operator brief: never Claude models; no `gpt-6.2-astra`) |
| 2026-12-05T10:50Z | Claude workers | available for the remaining stages (operator, after Codex and Antigravity quotas ran out) |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | general-purpose (Claude) | first orchestrator: code reading, draft proposal, design, tasks, delta script | opus | not recorded | not set | medium | Claude | inline (delegated orchestrator) | operator asked for a new orchestrator; stopped when the operator took the role back to the main session | 132 | 199750 | 8043597 | 55136 | not recorded | not recorded | handed back drafts, unvalidated |
| 1 | inline | adopt drafts, generate deltas, fix circular reference, validate | — | claude-opus-5-5 | medium | medium | — | inline | stage 1 is the orchestrator's | 44 | 38057 | 2293064 | 7111 | 2026-12-05T09:46:47.562Z | 2026-12-05T09:50:07.637Z | done |
| 2 | codex exec | critic | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | brief pins Codex `gpt-6.2-sol` at `high`; author family Claude | 185536 | 0 | 2241280 | 8374 | 2026-12-05T09:50:07.637Z | 2026-12-05T09:53:41.992Z | done |
| 2 | inline | judge critic findings, amend artifacts | — | claude-opus-5-5 | medium | medium | — | inline | OpenSpec artifacts are the orchestrator's | 30 | 18671 | 1973061 | 8789 | 2026-12-05T09:53:41.992Z | 2026-12-05T09:55:10.257Z | done |
| 3 | codex exec | test writer, red-first, tasks 1.1–1.9 | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | brief pins Codex at `high` (skill default `medium`) | 247405 | 0 | 21980800 | 57864 | 2026-12-05T09:55:10.257Z | 2026-12-05T10:21:10.009Z | done |
| 4 | codex exec | Deep implementer | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | routing question 4; brief pins Codex | 100385 | 0 | 1604992 | 11298 | 2026-12-05T10:32:34.933Z | 2026-12-05T10:37:03.321Z | did not finish: Codex usage limit; partial diff kept |
| 4 | agy | Deep implementer, finish partial diff | gemini-4-neon-medium | not recorded | medium | not recorded | Antigravity neon | fallback | Codex dropped for quota; Claude excluded by the brief | 0 | not recorded | 940084 | 4083 | 2026-12-05T10:37:28.114Z | 2026-12-05T10:45:39.940Z | did not happen: Antigravity quota exhausted; tree unchanged |
| 4 | implementer (Claude) | Deep implementer, finish partial diff | definition default | not recorded | definition default | medium | Claude implementer | fallback | pool empty; operator allowed Claude agents | 80 | 100350 | 2875852 | 16213 | not recorded | not recorded | handed back: disputed test, stale navigation constants |
| 4 | inline | settle hand-backs (two tests) | — | claude-opus-5-5 | medium | medium | — | inline | small test corrections against the specs | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 5 | general-purpose (Claude) | doc writer: README.md, docs/PLANNING.md | opus | not recorded | not set | medium | Claude (doc writer stand-in) | fallback | Codex doc writer out of quota; operator allowed Claude agents | 38 | 84279 | 1252361 | 10927 | not recorded | not recorded | done |
| 5 | inline | openspec/STATE.md maintenance item | — | claude-opus-5-5 | medium | medium | — | inline | short item reworded | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 6 | reviewer (Claude) | review of 13e2d6e...HEAD, 65 files | definition default | not recorded | definition default | high | Claude reviewer | fallback | Codex and Antigravity out of quota; operator accepted a Claude review | 188 | 235010 | 14309550 | 53410 | not recorded | not recorded | done |
| 6 | inline | post-review remediation | — | claude-opus-5-5 | medium | medium | — | inline | small test, script and doc fixes | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |

## Routing

test writer / implementer overlap: Codex wrote the tests and the partial implementation; the operator's brief pinned Codex for both roles.

question 4: Deep — the collection view's first states, the removal of the one-step booking branch and the preview's historical switch interact; Codex `gpt-6.2-sol` at `high` · re-routes: from Codex to Antigravity neon: Codex usage limit; from Antigravity neon to Claude implementer: Antigravity quota exhausted, operator allowed Claude
post-review: inline (root menu constants, removed-stays-gone assertions, scenario tags, `next` path, dead `historical` trigger in lab.js, German planning guide, tasks.md): small localized fixes · follow-up review: skipped: fixes touch tests, one dead script line and one doc paragraph, and the area tests are green

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol (brief) | not ready | 3 | 2 | 2 | 0 | 5 | 0 |
| Review | run, Claude reviewer (operator accepted the same family) | ready with fixes | 1 | 6 | 12 | — | 6 | 1 |

## Hand-backs

- 4 (Claude implementer): disputed test, the historical preview expected an arrow — the spec says quantity alone; test corrected.
- 4 (Claude implementer): navigation constants in webapp/tests/navigation_support.py lacked `Wartung` — the design's placement in the lab group kept; constants updated.
- 6: worth-fixing comment on `this._loading = null` in lab.js — rejected: generic dialog handling of an early save, not compatibility code, and no test covers removing it.

## Test boundary

Codex test writer: held
Codex implementer: held (partial diff in named files only)
Antigravity implementer: held (tree unchanged)
Claude implementer: held
