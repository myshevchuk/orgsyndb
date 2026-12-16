## 1. Remove the Analytics placeholder

- [ ] 1.1 Test: `/analytics/` answers 404 and the navigation has no
      `Analytik` link (`test_shell.py`)
- [ ] 1.2 Remove the link, the URL, `analytics.py` and its template
- [ ] 1.3 Drop the unused `Analytics` msgid from `orgsyndb_web`'s
      catalogue

## 2. Confirm procedure checks

- [ ] 2.1 Tests: the details offer no `Prüfen`; the page's `Prüfen`
      is a dialog link carrying `seen`; the dialog shows the
      confirmation; confirming checks, opening does not; a stale or
      author post is refused (`test_procedure_review.py`,
      `test_procedure_list.py`, `test_procedure_pages.py`)
- [ ] 2.2 Remove `Prüfen` and its context from the details
- [ ] 2.3 Make `check` a GET/POST confirmation view with
      `check_form.html`; link to it from `procedure.html`
- [ ] 2.4 German translations of the new strings

## 3. Failed orders on the order list

- [ ] 3.1 Test: `state=failed` lists failed orders; failed sorts
      between ended and cancelled (`test_order_list.py`)
- [ ] 3.2 Import `STATE_ORDER` from `tasks.models`; add `failed` to
      the filters

## 4. Close

- [ ] 4.1 README: drop the Analytics mention; note the check
      confirmation and the `Fehlgeschlagen` filter
- [ ] 4.2 Area tests and affected browser tests pass
