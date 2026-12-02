# Relay record: form-pickers

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Proposal | orchestrator, inline | proposal, design, tasks, deltas for web-app, end-product-inventory, task-tracker, lab-registry; revision after the critic | claude-opus-5-5 | claude-opus-5-5 | medium | medium | 66 | 354395 | 10141243 | 25423 | 2026-12-02T07:55:00.000Z | 2026-12-02T08:05:35.203Z | done |
| 2 Critic | codex critic | the change; doubts on the substance contracts, Escape, amount fields, top layer, testability | gpt-6.2-astra | — | medium | — | 59735 | 0 | 582784 | 4264 | 2026-12-02T08:05:35.203Z | 2026-12-02T08:11:55.106Z | run |
| 3 Tests | agy test writer | red tests for every task, server and Node harness | gemini-4-hydrogen-high (owner override) | — | high | — | 0 | not recorded | 17015629 | 76136 | 2026-12-02T08:11:55.106Z | 2026-12-02T08:37:01.418Z | done |
| 4 Implementation | agy implementer | tasks 1–3: controller, choices, amounts, CSS, translations | gemini-4-neon-medium | — | medium | — | 0 | not recorded | 8827188 | 50841 | 2026-12-02T08:37:01.418Z | 2026-12-02T08:53:40.405Z | handed back: disputed test (four test defects) |
| 3 Tests (re-run) | agy test writer | correct the four defective tests; stub Tom Select in the Node harness | gemini-4-hydrogen-high | — | high | — | 0 | not recorded | 7089553 | 63957 | 2026-12-02T08:53:40.405Z | 2026-12-02T09:10:35.729Z | re-run: implementer's hand-back |
| 5 Docs | codex doc writer | README: choices and amounts | gpt-6.2-sol | — | high | — | 93410 | 0 | 483584 | 7807 | 2026-12-02T09:10:35.961Z | 2026-12-02T09:21:19.344Z | run: README.md; inline: none |
| 6 Review | codex reviewer | 38a44b6...814f6ea, the change | gpt-6.2-sol | — | xhigh | — | not recorded | not recorded | not recorded | not recorded | 2026-12-02T09:10:35.729Z | 2026-12-02T09:21:19.344Z | run |
| 4 Post-review | agy implementer | review findings 1–8 | gemini-4-neon-medium | — | medium | — | 0 | not recorded | 510695 | 2091 | 2026-12-02T09:21:19.344Z | 2026-12-02T09:23:44.615Z | empty run: one turn, no edits |
| 4 Post-review (re-run) | agy implementer | review findings 1–8 | gemini-4-neon-medium | — | medium | — | 0 | not recorded | 4768069 | 32230 | 2026-12-02T09:23:44.615Z | 2026-12-02T09:37:35.473Z | done |
| 6 Review (follow-up) | codex reviewer | 127976f...23caed6, the fixes | gpt-6.2-sol | — | xhigh | — | not recorded | not recorded | not recorded | not recorded | 2026-12-02T09:37:35.473Z | 2026-12-02T09:45:03.919Z | run |

## Routing

question 4: Antigravity Neon (medium), deep class: the searchable-choice controller's state interacts with the dialog's Escape and changed state and with batch narrowing · re-routes: none
post-review: question 4 (findings 1–3, 6: option homes, dropdown room, error focus, empty option): Neon re-dispatched with findings 4, 5, 7, 8 in the same brief; the owner asked afterwards that small findings be made inline · follow-up review: run: the fixes added non-trivial option-restoring and positioning logic; its one accepted finding (close a list scrolled behind the footer) was fixed inline (e1fb08d)
inline, orchestrator: the Page shell delta and three stale tests found by CI (127976f), the open-delivery controller assertion (814f6ea), Tom Select vendored (b93ee36)

| Gate | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|
| Critic | not ready — two living requirements in conflict, a batch-narrowing regression | 4 | 3 | 0 | 1 | 7 | 0 |
| Review | not ready — stale batch after switching item or substance | 1 | 7 | 0 | — | 8 | 0 |
| Review (follow-up) | ready with fixes | 0 | 2 | 1 | — | 1 | 1 |

Review: the half of finding 8 asking to drop `substanceOf()`'s text-input support was kept, since a test fixture uses it. Follow-up: the repeated-spaces finding was rejected — it needs 16 or more identical characters, which Tom Select empties on purpose as a guard.

## Hand-backs

- 4 Implementation: four test defects (text nodes never read, demo substances in an order check, CH-0012 without its article, real Tom Select in a DOM harness that cannot run it) — all confirmed; the test writer corrected them (ecd7b67), stubbing Tom Select in the harness.
- CI on 814f6ea: three stale tests and the Page shell requirement, which the change made false and the proposal missed — delta added and tests corrected inline (127976f).

## Test boundary

held
