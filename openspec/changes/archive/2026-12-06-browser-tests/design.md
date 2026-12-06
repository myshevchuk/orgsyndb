## Harness

The browser tests are `unittest.TestCase` classes on Django's
`StaticLiveServerTestCase`, like the rest of the suite, using
Playwright's sync API directly rather than the `pytest-playwright`
fixtures, which are pytest-style functions. `StaticLiveServerTestCase`
serves the static files from the finders, so no `collectstatic` runs.

- One headless Chromium per test class (`setUpClass`), a fresh context
  and page per test. CI runs `-n auto --dist=loadscope`, so a class
  stays on one worker and launches one browser.
- The sync API leaves an event loop running in the test thread, which
  makes Django refuse ORM calls there. `DJANGO_ALLOW_ASYNC_UNSAFE` is
  set in `setUpClass` and restored in `tearDownClass`, so importing a
  browser module in a run that deselects it changes nothing.
- `StaticLiveServerTestCase` is a `TransactionTestCase` and empties the
  tables after each test. The data migrations seed nothing the
  application needs, so each test creates its users and records in
  `setUp` with the existing support helpers.
- Signing in: a session made with `Client.force_login` whose
  `sessionid` cookie goes into the context with the path `/lab/`. One
  test signs in through the form.
- Waiting: Playwright locators and `expect` (auto-retrying), or the
  response a test awaits. No fixed sleeps.
- No reload: before an action, a test sets `window.__noReload = true`
  and afterwards asserts it is still set.
- On failure: a screenshot and a Playwright trace under
  `webapp/test-results/<test id>/`, ignored by git and uploaded by CI.
- The tests assert what a user sees and what the database holds. They
  read no htmx globals, listen to no htmx events and check no `hx-*`
  attributes, so the same tests judge the page after the move to
  htmx 4.

## Browser

Playwright's Python package pins a Chromium build: 1.65.3 needs the
headless shell build 1255 (the local cache holds 1254, from 1.65.0).
Locally, `uv run playwright install --only-shell chromium` fetches the
build the lock names; CI does the same with `--with-deps` and caches
`~/.cache/ms-playwright` by the Playwright version in `uv.lock`.

## CI

A second job, `browser`, in the `Lab application` workflow, on the same
triggers, beside `postgres`. Both run in parallel, so the workflow's
wall time is the longer of the two; the browser job's target is under
4 min.

## Rejected

- **Browser tests in the default run.** Every local `uv run pytest`
  and the `postgres` CI job (about 6.5 min) would need Chromium and
  grow by the browser suite's length.
- **A separate workflow.** One workflow keeps one status per push and
  shares the triggers and the cancel-in-progress group.
- **`pytest-playwright` fixtures.** The suite's convention is
  `unittest.TestCase` classes; fixtures do not reach them.
- **Asserting on htmx events or attributes.** Such tests would have to
  be rewritten by the change they are meant to check.
