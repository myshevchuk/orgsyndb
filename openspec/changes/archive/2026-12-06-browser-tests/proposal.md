## Why

The 1.0-beta goal "The front end runs on htmx 4" puts Playwright
browser tests in front of the move from htmx 2. The stack audit
(December 2026) found that all five of its high findings are htmx 4
break points in interactions the suite cannot see: the tests check the
HTML the server sends and run `lab.js` functions in Node's `vm`, so a
list that no longer sorts, a dialog whose save no longer refreshes the
page, or a nested dialog that replaces its host's form passes them all.
A browser suite that drives the real page in Chromium is the safety
net task 4c needs, and it has to pass on htmx 2 first.

## What Changes

- **Dependency.** `playwright` (the Python package, sync API) joins the
  `dev` dependency group of `webapp/pyproject.toml`; `uv.lock` is
  updated. The container image installs `--no-dev`, so nothing ships.
- **Harness, `webapp/tests/browser_support.py`.** A `BrowserCase`
  base class on Django's `StaticLiveServerTestCase`; `design.md` says
  how it launches Chromium, signs in, waits, records failures and stays
  independent of htmx.
- **Marker.** A `browser` marker in `pyproject.toml`; `addopts`
  becomes `-m 'not demo_data and not browser'`, so `uv run pytest`
  stays as fast as today. `uv run pytest -m browser` runs the browser
  suite, under `-n auto --dist=loadscope` as well. The `web-app`
  requirement on the project now says which marked tests the default
  run leaves out; it already left out `demo_data` without saying so.
- **CI.** `.github/workflows/webapp.yml` gains a second job, `browser`,
  beside `postgres`, in the same `Lab application` workflow and on the
  same triggers: PostgreSQL 18 service, `uv sync --frozen`, Chromium's
  headless shell through `uv run playwright install --with-deps
  --only-shell chromium` (cached by the Playwright version in
  `uv.lock`), then `uv run pytest -m browser -n auto --dist=loadscope`.
  On failure it uploads `webapp/test-results/`.
- **Browser tests, `webapp/tests/test_browser_*.py`.** Each test names
  the requirement it exercises. They cover the stack audit's list for
  task 4b and the task brief:
  1. *Lists* (web-app: Live lists, Main lists; audit M2, M6). On the
     article list, in the `Details` view: sorting by a heading updates
     the list in place; selecting a row updates the detail pane, marks
     the row and puts `selected` in the address; the `Kategorie` select,
     the `Ohne Artikelnr.` check box and the search each update the list
     in place; Back after a filter change shows the earlier list and
     its filter state (a reload is allowed there). The vessel list's
     select and check box filters, as a second template.
  2. *Dialogs* (web-app: Form dialogs; M1), each on its own named form:
     a form opens in the modal dialog from a list; invalid input comes
     back in the dialog with the error summary and keeps the input; a
     valid save closes the dialog, shows the message, refreshes the
     list's rows and counts and selects the created record when the
     list lists it and its filters admit it, without loading the page
     anew; `Speichern und weitere` on the historical delivery note
     form keeps the dialog open with the form's defaults (today's date,
     one blank row), the first field focused, and Escape closing it
     without asking.
  3. *Discard prompt and save lock* (Form dialogs; M3, M5): after a
     change, Escape and `Abbrechen` ask first, with `Weiter bearbeiten`
     focused and chosen by Escape; `Änderungen verwerfen` closes; an
     unchanged form closes at once; a double click on the save button
     sends one POST while the first is pending (counted at the network,
     so a uniqueness check on the server cannot make the test pass) and
     stores one record.
  4. *Failed requests* (Form dialogs, Permissions; M4): a save answered
     with a server error (routed by Playwright to a 500) keeps the
     input and shows `Speichern fehlgeschlagen`; a save after the
     session cookie is removed (the CSRF cookie kept) shows `Sitzung
     abgelaufen` with `In neuem Tab anmelden`, and after signing in in a
     second page of the same context, saving again saves once; a form
     requested from a page by a signed-out user leads to the sign-in
     page with the page's address in `next`.
  5. *Pickers* (Searchable choices): a Tom Select picker in a dialog
     shows its options visibly over the dialog (above or below the
     field, as space allows) and they can be clicked; typing filters
     them literally and case-insensitively; the choice survives the form
     coming back with errors and the picker stays usable after.
  6. *Sub-dialogs* (Form dialogs; M8): `Neue Substanz` on the
     new-article form; `Neue Charge` on the new-vessel form and on a
     delivery row with an item of the historical note form (selected in
     the opening row only when its substance matches); `Neuer Artikel`
     on `Neues Gebinde` (the batch choices narrow to the article's
     substance); `Neuer Empfänger` on `Abgabe buchen`. In each: the
     sub-dialog opens over the host form; invalid input comes back in
     the sub-dialog and leaves the host form and its input untouched; a
     valid save closes the sub-dialog, adds and selects the new option
     in the host form, and leaves no message on the page; cancelling
     leaves the host form unchanged.
  7. *CSRF in the browser.* Every save that reaches the live server
     goes through Django's CSRF middleware, so the saves above check
     that the page sends the token on htmx posts (the routed 500 does
     not reach the server and checks nothing of it).
- **CSRF at the Django level** (audit L12-1, `test_dialog_csrf.py`, in
  the default run), by POST handler: one dialog form each of tasks,
  registry (a substance and a vocabulary term, whose forms post to
  registry views) and journal, and inventory forms that use different
  templates (an article, a delivery note, a vessel). A client with
  `enforce_csrf_checks` gets 403 without the token and saves with the
  token the dialog form carries, sent as htmx sends it. Planning opens
  inventory and task forms and adds no handler of its own.
- **Defects the browser tests find.** A browser test that fails on
  `develop` because the page contradicts a requirement is a defect,
  fixed in this change after the failing test is committed (the
  requirement is the authority). A failure that is the test's own
  error is fixed in the test. Each defect is listed in `tasks.md`.

## Capabilities

### Modified Capabilities

- `web-app`: Application project names the `demo_data` and `browser`
  markers the default test run leaves out and how to run them.

Every browser test checks behaviour already required by `web-app`
(Form dialogs, Permissions, Searchable choices, Live lists, Main lists)
or `end-product-inventory`; no other requirement changes. No spec
names the CI workflows or the dev dependencies, and the container
image installs without the dev group.

## Impact

- `webapp/pyproject.toml`, `webapp/uv.lock`: dev dependency, marker,
  `addopts`.
- `webapp/tests/browser_support.py` (new), `webapp/tests/test_browser_*.py`
  (new), `webapp/tests/test_dialog_csrf.py` (new).
- `.github/workflows/webapp.yml`: the `browser` job.
- `.gitignore`: `/webapp/test-results/`.
- `README.md`: how to run the browser tests locally (`uv run playwright
  install --only-shell chromium` once, then `uv run pytest -m browser`).
- `tests/test_webapp_layout.py` (the root suite's Application project
  tests): the new scenario.
- Application code only where a browser test exposes a defect.

## Verification

- `uv run pytest -m browser -n auto` in `webapp/` passes locally and in
  the `browser` job; each test is run once red-checked by breaking the
  behaviour it guards (for example, removing the dialog controller's
  save handler or the sub-dialog marker) to show it can fail.
- The default `uv run pytest -n auto` collects no browser test and
  passes with no existing test edited.
- The `browser` job's duration is reported; the owner is warned if the
  workflow's wall time exceeds about 6 min because of it.
- Ten consecutive local runs of the browser suite pass (flakiness
  check).
