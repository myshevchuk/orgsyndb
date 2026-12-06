## 1. Infrastructure

- [x] 1.1 Add `playwright` to the `dev` group, the `browser` marker and
      the new `addopts`; update `uv.lock`; ignore `/webapp/test-results/`
- [x] 1.2 Write `tests/browser_support.py` (`BrowserCase`, sign-in by
      cookie, failure screenshot and trace, no-reload marker)
- [x] 1.3 Add the `browser` job to `.github/workflows/webapp.yml`

## 2. Browser tests

- [x] 2.1 Lists: sort, select, filters, search, Back
- [x] 2.2 Dialogs: open, invalid round-trip, save and refresh, save
      and add another
- [x] 2.3 Discard prompt and save lock
- [x] 2.4 Failed requests: server error, session expired, signed-out
      page request
- [x] 2.5 Pickers inside dialogs
- [x] 2.6 Sub-dialogs: `Neue Substanz`, `Neue Charge`, `Neuer Artikel`,
      `Neuer Empfänger`
- [x] 2.7 Django-level CSRF tests per POST handler
- [x] 2.8 Scenario "Browser tests run on request" in
      `tests/test_webapp_layout.py`

## 3. Defects found

- [x] 3.1 Form dialogs: a creation the list's filters leave out lost
      its save message, because the page is fetched twice and the
      first fetch takes the message; the second now carries it
- [x] 3.2 Searchable choices: Escape closed a picker's list, but a
      search refresh still pending from typing reopened it, so the next
      Escape closed the list again instead of acting on the dialog

## 4. Verification

- [x] 4.1 Red-check: the two defect tests fail without their fixes;
      the rest were written as coverage of behaviour in force
- [x] 4.2 Ten consecutive local runs of the browser suite pass
- [x] 4.3 Default suite collects no browser test (root layout test);
      CI and the `browser` job's time are reported at the merge
- [x] 4.4 README: running the browser tests locally (doc writer)
