# Relay record: article-list

Owner's assignment: Claude models only (no Codex, no Antigravity);
orchestrator at medium; test writer and implementer Sonnet medium;
critic Opus high; reviewer Sonnet high; doc writer Sonnet medium.

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Proposal | orchestrator, inline | proposal, design, tasks, deltas for end-product-inventory and web-app | claude-opus-5-5 | claude-opus-5-5 | medium (owner) | not recorded | 28 | 35007 | 2203506 | 11045 | 2026-11-29T17:52:04.089Z | 2026-11-29T17:54:10.932Z | done |
| 2 Critic | general-purpose critic | the proposal before tests; delivery definition, scenarios, cross-references | opus | claude-opus-5-5 | high | high | 48 | 114000 | 1971669 | 16712 | 2026-11-29T17:54:10.932Z | 2026-11-29T17:58:39.196Z | run |
| 3 Tests | test-writer | tasks 1.1–3.1 red first; main-list registry | sonnet | claude-sonnet-5-5 | medium | medium | 90 | 168636 | 4764464 | 38200 | 2026-11-29T17:58:39.196Z | 2026-11-29T18:11:50.000Z | done |
| 4 Implementation | implementer | view, URLs, templates, shared article widgets, layer, translations | sonnet | claude-sonnet-5-5 | medium | medium | 76 | 113528 | 3312743 | 25350 | 2026-11-29T18:11:50.000Z | 2026-11-29T18:43:00.555Z | handed back: disputed test |
| 5 Docs | general-purpose doc writer | README: four lists, the article list, back link | sonnet | claude-sonnet-5-5 | medium | medium | 8 | 49026 | 136559 | 1925 | 2026-11-29T18:43:24.108Z | 2026-11-29T18:43:57.203Z | run: README.md; inline: README.md (wording, wrap) |
| 6 Review | counter-reviewer | develop...article-list against the change | sonnet | claude-sonnet-5-5 | high | high | 54 | 91260 | 1566595 | 10584 | 2026-11-29T18:43:57.203Z | 2026-11-29T18:55:00.000Z | run |

## Routing

question 4: Deep class, owner-pinned to the Claude implementer at Sonnet medium (shared partials across the article page and the pane, an extracted context builder) · re-routes: none
post-review: inline (test line wraps, a test docstring, design.md Risks): small and localized · follow-up review: skipped: no code changed

| Gate | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|
| Critic | revise before tests | 2 | 4 | 8 | 0 | 6 | 0 |
| Review | ready with fixes | 0 | 3 | 4 | — | 3 | 0 |

The review's second finding (counted deliveries loaded in full) was
accepted as a design note rather than a code change: the item list
reads the same function in full, and one definition of a delivery
serves both.

## Hand-backs

- 4 Implementation: two disputed test groups — a delivery sets
  `stocked_on`, so the reversed-delivery test cleared it too early;
  the shared main-list tests lacked the article list's page pattern
  and split cookie — orchestrator corrected both tests inline and
  committed them before the implementation.

## Test boundary

held
