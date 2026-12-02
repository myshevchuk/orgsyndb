# Relay record: booking-previews

| Stage | Agent | Assignment | Model requested | Model recorded | Effort requested | Effort recorded | Uncached input | Cache writes | Cache reads | Output | Start | End | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Proposal | orchestrator, inline | proposal, design, tasks, delta (end-product-inventory); amended after the critic | claude-opus-5-5 | claude-opus-5-5 | high | session default | not recorded | not recorded | not recorded | not recorded | 2026-12-02T22:00:00.000Z | 2026-12-02T22:12:15.025Z | done |
| 2 Critic | codex critic | proposal and doubts (scenario numbers, partial input, transfer conversion, units) | gpt-6.2-astra | — | medium | — | 83682 | 0 | 362752 | 2617 | 2026-12-02T22:12:15.025Z | 2026-12-02T22:14:42.631Z | run |
| 3 Tests | agy test writer | 4.1: test_booking_previews.py | gemini-4-hydrogen-high | — | high | — | 0 | not recorded | 4444746 | 37932 | 2026-12-02T22:14:42.631Z | 2026-12-02T22:20:42.610Z | done |
| 4 Implementation | agy implementer | 1.1–1.2, 2.1–2.2, 3.3: figures, forms, views, preview partial, locale | gemini-4-neon-medium | — | medium | — | 0 | not recorded | 3679856 | 39978 | 2026-12-02T22:20:42.610Z | 2026-12-02T22:32:52.831Z | done |
| 4 Implementation | agy ui-specialist | 3.1–3.2: shared preview fetcher, booking-preview controller, styling | gemini-4-neon-medium | — | medium | — | 0 | not recorded | 3986672 | 25111 | 2026-12-02T22:32:52.831Z | 2026-12-02T22:45:26.818Z | handed back: disputed test |
| 5 Docs | codex doc writer | update README: count correction, vessel correction, withdrawal, transfer, filling | gpt-6.2-sol | — | high | — | 32041 | 0 | 205952 | 2903 | 2026-12-02T22:33:06.748Z | 2026-12-02T22:34:18.420Z | run: README.md |
| 6 Review | codex reviewer | d099e8f...2af2d3b, booking-previews | gpt-6.2-sol | — | xhigh | — | not recorded | not recorded | not recorded | not recorded | 2026-12-02T22:45:26.818Z | 2026-12-02T22:50:54.100Z | run |

## Routing

question 4 (server side: preview rules mirror five bookings' refusals) → Antigravity Neon medium; question 3 (script, styling) → ui-specialist Neon medium, split from the mixed proposal and run after the first · re-routes: none
orchestrator refactor between the runs: the five views booked through form_page again instead of repeating it (13b4c85)
post-review: inline (five small fixes in figures.py, bookings.py, the two views, the preview partial, lab.js; three tests): owner's standing rule for small post-review fixes · follow-up review: skipped: small fixes, each with a test, area tests green

| Gate | Verdict | Blocking | Worth fixing | Noted | Unverified | Accepted | Rejected |
|---|---|---|---|---|---|---|---|
| Critic | not ready | 2 | 3 | 3 | 1 | 5 | 0 |
| Review | previews contradict refusals; oversized input errors | 0 | 2 | 4 | — | 5 | 1 |

Rejected review finding: an automatic proposal that rounds to zero in
six places of the vessel's unit still shows the vessel's amount after.
Saving with the amount left empty books that proposal (`_taken`), so the
value after is what saving does; the six-place rule of the spec mirrors
`_passed` for entered amounts.

A second critic pass was not run: the amendments answer the findings
one by one.

## Hand-backs

- 4 ui-specialist: disputed test test_stimulus_controllers.py's controller list lacking booking-preview — accepted; the name was added after the rebase onto develop.

## Test boundary

held
