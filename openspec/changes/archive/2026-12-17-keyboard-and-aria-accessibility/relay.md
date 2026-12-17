# Relay record: keyboard-and-aria-accessibility

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-17 | Claude delegates | unavailable by standing instruction (Codex and Antigravity only) |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Proposal | inline | proposal, design, tasks, two spec deltas | claude-opus-5-5 | claude-opus-5-5 | medium | medium | — | inline | stage 1 is the orchestrator's | not recorded | not recorded | not recorded | not recorded | not recorded | 2026-12-17T21:21:48.153Z | done; drafted between wave 2.3 CI runs, so no window of its own |
| 2 Critic | critic (Codex) | critique of the proposal and deltas | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | proposal author is Claude | 119560 | 0 | 1418515 | 8960 | 2026-12-17T21:26:27.833Z | 2026-12-17T21:30:19.224Z | done |
| 2 Amendment | inline | the critic's eight findings | claude-opus-5-5 | claude-opus-5-5 | medium | medium | — | inline | OpenSpec artifacts are the orchestrator's | 19 | 15327 | 2416138 | 10336 | 2026-12-17T21:30:19.224Z | 2026-12-17T21:31:54.767Z | done |
| 3 Test writer | test-writer (Codex) | red-first tests in seven named files | gpt-6.2-sol | gpt-6.2-sol | medium | medium | Codex standard | preferred | outside the implementer's family | 111595 | 0 | 5452783 | 15659 | 2026-12-17T21:31:54.767Z | 2026-12-17T21:41:25.757Z | done |
| 4 Implementer | ui-specialist (Antigravity) | lab.js, lab.css, templates | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon | preferred | routing question 3; neon at high for complex accessibility and interaction states | 0 | not recorded | 10006051 | 68882 | 2026-12-17T21:42:04.236Z | 2026-12-17T22:06:42.225Z | handed back: 3 disputed tests |
| 4 Hand-back | inline | three disputed tests, area and browser runs, screenshots | claude-opus-5-5 | claude-opus-5-5 | medium | medium | — | inline | settling disputed tests is the orchestrator's | 28 | 20071 | 4148852 | 5729 | 2026-12-17T22:06:42.225Z | 2026-12-17T22:14:25.866Z | done |
| 5 Docs | inline | README.md: list keys and keyboard menus | claude-opus-5-5 | claude-opus-5-5 | medium | medium | — | inline | two incremental paragraphs in existing sections | not recorded | not recorded | not recorded | not recorded | 2026-12-17T22:14:25.866Z | not recorded | done |
| 6 Review | reviewer (Codex) | production code | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | code written by Antigravity | 114601 | 0 | 2387921 | 9968 | not recorded | 2026-12-17T22:19:10.590Z | done |
| 6 Review | reviewer (Antigravity) | test files | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon | fallback | tests written by Codex | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | did not happen: the orchestrator's command lost its output path |
| 6 Review | reviewer (Antigravity) | test files | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon | fallback | re-run of the call that did not happen | 0 | not recorded | 3476163 | 40929 | 2026-12-17T22:19:25.488Z | 2026-12-17T22:26:14.152Z | done |
| Post-review | inline | spec amendments, tests, retry fix, stage source order, stock menu name | claude-opus-5-5 | claude-opus-5-5 | medium | medium | — | inline | small localized fixes | 68 | 37975 | 11060381 | 20047 | 2026-12-17T22:19:25.488Z | 2026-12-17T22:39:18.353Z | done |

## Routing

test writer / implementer overlap: none

question 3: UI-focused (keyboard and ARIA interaction states in templates and controllers) → Antigravity neon at high · re-routes: none
post-review: inline (one condition in the key handler, a template block moved, one attribute, test updates): localized edits from held context · follow-up review: skipped: each fix is small and has a test that fails without it

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol | not ready | 5 | 3 | 0 | 1 | 8 | 0 |
| Review | run, Codex gpt-6.2-sol (code) and Antigravity neon high (tests) | not ready; ready with fixes | 2 | 6 | 0 | — | 7 | 1 |

## Hand-backs

- 4: three disputed tests — two controller tests expected every row at `tabIndex = -1` and the stage composer test looked for the procedure in the `summary`; all three contradicted the new requirements and were corrected.
- 6: Codex's finding that moving a stage can fold it was rejected as a code change: after a move the outline follows the current-stage rule as before. The Stage headers requirement overclaimed and was narrowed.

## Test boundary

3 Test writer: held
4 Implementer: held
