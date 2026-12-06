# Relay record: browser-tests

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-06 | Claude subagents | unavailable by default (owner asks each time) |
| 2026-12-06 | Codex, Antigravity | available |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Proposal | inline | proposal (plan, then spec-driven), design, delta, tasks | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | stage 1 is the orchestrator's | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 2 Critic | codex exec | critique of the plan proposal | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | author is Claude | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done: not ready, 1 blocking |
| 4 Implementer | inline | dev dependency, marker, lock, CI job, .gitignore | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | question 2: tiny; run before stage 3 because the tests need Playwright installed | not recorded | not recorded | not recorded | not recorded | 2026-12-06T20:52:43.612Z | 2026-12-06T20:53:53.287Z | done |
| 3 Test writer | codex exec | harness, browser tests, CSRF tests, layout scenario (coverage-only, defects reported) | gpt-6.2-sol | not recorded | medium | not recorded | Codex standard | preferred | spreading: Codex for tests, Antigravity for review | 202102 | 0 | 21941888 | 55503 | 2026-12-06T20:54:17.164Z | 2026-12-06T21:18:53.198Z | done, 1 defect reported |
| 4 Defect fixes | inline | lab.js: save message on refetch; picker Escape refresh | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | question 2: tiny, localized | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 5 Docs | codex exec | README, Lab application tests section | gpt-6.2-sol | not recorded | high | not recorded | Codex standard | preferred | AGENTS.md: README gets a Codex doc-writer pass | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |
| 6 Review | agy | whole branch | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon | fallback | independent of both authors (Claude, Codex) | 0 | not recorded | 4539025 | 41380 | 2026-12-06T21:55:21.067Z | 2026-12-06T22:04:23.248Z | done: ready with fixes |
| post-review | inline | picker test clock, collection check flags, tasks.md | claude-opus-5-5 | claude-opus-5-5 | medium | not recorded | Claude, orchestrator | inline | small test and artifact fixes | not recorded | not recorded | not recorded | not recorded | not recorded | not recorded | done |

## Routing

test writer / implementer overlap: none (implementation inline)

question 2: inline infrastructure, run before stage 3 because the tests could not run without it · re-routes: none
post-review: inline (picker test clock order, `--no-sync` and `-p no:cacheprovider` in the collection check, tasks.md): small test and artifact fixes · follow-up review: skipped: the fixes touch two tests and tasks.md, each checked red and green

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol high | not ready | 1 | 6 | 0 | 1 | 7 | 0 |
| Review | run, Antigravity gemini-4-neon-high | ready with fixes | 0 | 3 | 5 | — | 3 | 1 |

Critic: the blocking finding (the default run leaving tests out contradicts Application project) switched the change to spec-driven; no second critic, since the delta is the one the finding called for. Review: rejected clearing the refresh timer on every close, since Tom Select reopens on a refresh only while the picker is focused.

## Hand-backs

- stage 3: a failing test reported as a defect (save message lost on a filtered-out creation) — confirmed against Form dialogs and fixed inline.
- verification: the flakiness runs exposed a second defect (picker reopening after Escape) — confirmed against Searchable choices with a probe, test made deterministic and fixed inline; 5 s waits raised to 15 s for parallel runs.

## Test boundary

stage 3: held (named files only; HEAD unchanged; nothing staged)
