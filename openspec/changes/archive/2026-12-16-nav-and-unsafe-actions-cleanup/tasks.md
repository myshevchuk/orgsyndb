## 1. Remove the Analytics placeholder

- [x] 1.1 Test: `/analytics/` answers 404 and the navigation has no
      `Analytik` link (`test_shell.py`)
- [x] 1.2 Remove the link, the URL, `analytics.py` and its template
- [x] 1.3 Drop the unused `Analytics` msgid from `orgsyndb_web`'s
      catalogue

## 2. Confirm procedure checks

- [x] 2.1 Tests: the details offer no `Prüfen`; the page's `Prüfen`
      is a dialog link carrying `seen`; the dialog shows the
      confirmation; confirming checks, opening does not; a stale or
      author post is refused (`test_procedure_review.py`,
      `test_procedure_list.py`, `test_procedure_pages.py`)
- [x] 2.2 Remove `Prüfen` and its context from the details
- [x] 2.3 Make `check` a GET/POST confirmation view with
      `check_form.html`; link to it from `procedure.html`
- [x] 2.4 German translations of the new strings

## 3. Failed orders on the order list

- [x] 3.1 Test: `state=failed` lists failed orders; failed sorts
      between ended and cancelled (`test_order_list.py`)
- [x] 3.2 Import `STATE_ORDER` from `tasks.models`; add `failed` to
      the filters

## 4. Close

- [x] 4.1 README: drop the Analytics mention; note the check
      confirmation and the `Fehlgeschlagen` filter
- [x] 4.2 Area tests and affected browser tests pass
