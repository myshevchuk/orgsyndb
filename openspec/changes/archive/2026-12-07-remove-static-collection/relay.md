# Relay record: remove-static-collection

## Availability

| When | Family or model | Operator marking |
|---|---|---|
| 2026-12-05 | Claude delegates | unavailable by owner default (ask each time) |

## Runs

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Pool entry | Selection | Reason | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Research | agy researcher | inventory of everything the removal touches (specs, webapp, deploy, root, tests) | gemini-4-hydrogen-high | not recorded | high | not recorded | Antigravity hydrogen | preferred | wide sweep across 15+ files | 0 | not recorded | 16915666 | 56629 | not recorded | not recorded | done; snapshot difference was the orchestrator's own `openspec new change` during the run |
| 1 Proposal | inline | proposal, design, tasks, 12 deltas | claude-opus-5-5 | claude-opus-5-5 | medium | medium | inline | inline | stage 1 is the orchestrator's | 102 | 124786 | 9804545 | 49880 | 2026-12-07T12:52:56.341Z | 2026-12-07T13:07:59.502Z | done |
| 2 Critic | codex critic | proposal against the repository | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | author is Claude | 256224 | 0 | 5546752 | 16489 | 2026-12-07T13:08:10.513Z | 2026-12-07T13:15:17.980Z | done |
| 1 Proposal (amend) | inline | critic findings into proposal, design, tasks, deltas | claude-opus-5-5 | claude-opus-5-5 | medium | medium | inline | inline | critic findings | 22 | 14962 | 2616202 | 8799 | 2026-12-07T13:15:17.980Z | 2026-12-07T13:16:35.993Z | done |
| 3 Tests | agy test writer | tasks 1.1–1.5, red-first | gemini-4-hydrogen-high | not recorded | high | not recorded | Antigravity hydrogen | fallback | family separation from the Codex implementer; Claude unavailable | 0 | not recorded | 41683393 | 226338 | 2026-12-07T13:17:03.107Z | 2026-12-07T14:06:56.251Z | done; orchestrator repointed one missed test (`test_widgets_print.py`) |
| 4 Implementer | codex implementer | tasks 2.1–3.3 | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard (Deep) | preferred | routing question 4 | 252801 | 0 | 22274048 | 58024 | 2026-12-07T14:07:49.792Z | 2026-12-07T14:40:16.506Z | handed back: disputed test, open source for four Org-only reagent tables |
| 4 Hand-backs | inline | reagents of four Org procedures, email test, Caddyfile comments, AGENTS.md note | claude-opus-5-5 | claude-opus-5-5 | medium | medium | inline | inline | small, held context | 34 | 17127 | 4766160 | 8334 | 2026-12-07T14:40:16.506Z | 2026-12-07T14:48:52.572Z | done |
| 5 Docs | codex doc writer | README.md, docs/DEVELOPMENT.md, docs/STYLE.de.md, docs/GLOSSARY.de.md | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | — | 120084 | 0 | 2648448 | 17381 | 2026-12-07T14:49:06.602Z | 2026-12-07T14:56:05.257Z | done; orchestrator restored one dropped sentence in STYLE.de.md, fixed docs/PLANNING*.md and openspec/STATE.md inline |
| 6 Review | agy reviewer | every changed file outside webapp/tests/ (written by Codex) | gemini-4-neon-high | not recorded | high | not recorded | Antigravity neon | fallback | per-file independence from Codex; Claude unavailable | 0 | not recorded | 10226452 | 37966 | 2026-12-07T14:56:47.916Z | 2026-12-07T15:09:46.378Z | done |
| 6 Review | codex reviewer | webapp/tests/ (written by Antigravity) | gpt-6.2-sol | gpt-6.2-sol | high | high | Codex standard | preferred | per-file independence from Antigravity | 202259 | 0 | 6188800 | 12586 | 2026-12-07T14:56:47.916Z | 2026-12-07T15:03:19.014Z | done |
| Post-review tests | agy test writer | coverage gaps (coverage-only) and three red-first tests | gemini-4-hydrogen-high | not recorded | high | not recorded | Antigravity hydrogen | fallback | test writer outside the reviewer of tests' family; fixes inline | 0 | not recorded | 11385934 | 58043 | 2026-12-07T15:10:16.074Z | 2026-12-07T15:32:32.470Z | done |
| Post-review fixes | inline | Caddy Cache-Control, empty language, Sammlung, leftovers | claude-opus-5-5 | claude-opus-5-5 | medium | medium | inline | inline | small, owner prefers post-review fixes inline | 22 | 12943 | 3530249 | 4881 | 2026-12-07T15:32:32.470Z | 2026-12-07T15:35:15.842Z | done |

## Routing

test writer / implementer overlap: none (Antigravity tests, Codex implementation)

question 4: Codex standard high — removal across settings, shell, models, migrations, demo seed and deployment with interacting parts · re-routes: none
post-review: inline (Caddyfile header, config default, a translation, template, docstrings, AGENTS.md, two CSS rules): small edits from held context; tests by Antigravity hydrogen · follow-up review: skipped: each fix is small, inside the reviewed design, and has a test seen red before and green after

## Gates

| Gate | Status and provider/model | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|---|
| Critic | run, Codex gpt-6.2-sol high | not ready | 6 | 2 | 0 | 1 | 8 | 0 |
| Review (code, docs) | run, Antigravity gemini-4-neon-high | not ready | 1 | 4 | 6 | — | 9 | 2 |
| Review (tests) | run, Codex gpt-6.2-sol high | not ready | 5 | 5 | 0 | — | 10 | 0 |

Rejected: the Caddyfile's `header` form being invalid (`caddy adapt` in the official image accepted it; the accepted part, Django's own `Cache-Control` being overwritten, was fixed); the English identity catalog (harmless). The critic's unverified item (container start, backup and restore at runtime) is covered by the Compose and Caddy tests on CI and `caddy adapt` run locally in the official image; the backup script is tested with fakes.

## Hand-backs

- 4 Implementer: `test_accounts.py` email casing — the test was wrong (Django lowercases the domain); orchestrator corrected it.
- 4 Implementer: four demo procedures had Org-only Reagents tables — orchestrator authorized the Org tables and filled their reagents from the English Org files by CAS.

## Test boundary

3 Tests: held
4 Implementer: held
Post-review tests: held
