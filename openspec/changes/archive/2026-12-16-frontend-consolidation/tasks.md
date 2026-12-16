## 1. Templates

- [x] 1.1 Move `view_switch.html` and `history.html` to `orgsyndb_web/`
  and update every include and test
- [x] 1.2 Name each list's filter-bar OOB targets once
- [x] 1.3 Journal tables use `.aux-table` alone

## 2. CSS

- [x] 2.1 Button tokens on `.lab-button` (`--sm`, `--primary`)
- [x] 2.2 Badge sizing tokens on `.badge`
- [x] 2.3 One `.stock` rule with context modifiers
- [x] 2.4 One chevron mask, coloured by `var(--muted)`
- [x] 2.5 One print section; `.run-tasks` without `!important`
- [x] 2.6 Stale comments removed

## 3. Script

- [x] 3.1 Order route reads its JSON by `data-*` attributes
- [x] 3.2 Dialog unlock re-enables only what it disabled
- [x] 3.3 Arrow stepping requests the pane on pause
- [x] 3.4 Live-list guards follow every master-detail list
- [x] 3.5 Vessel unit hidden by `hidden` alone
- [x] 3.6 Document listeners become controllers; one `tabs` controller

## 4. Preview answers

- [x] 4.1 Browser tests for the preview notices (session, failed and
  recovered)
- [x] 4.2 Fetcher reports error answers; dialog shows the notice
- [x] 4.3 German catalogue updated and compiled

## 5. Checks

- [x] 5.1 Area tests and browser tests pass
- [x] 5.2 Computed styles of the primitives unchanged at 1680×1050,
  light and dark
- [ ] 5.3 Full suite passes on CI
