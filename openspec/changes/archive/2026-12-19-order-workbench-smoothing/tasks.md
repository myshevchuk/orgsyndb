## 1. Rules and endpoints

- [x] 1.1 Run ribbon: `Aufgaben` as `Keine Aufgaben`, neither done
  nor not done, for a run without tasks; `Als Nächstes` unchanged
- [x] 1.2 Journal form over htmx: refreshed outline, error at the
  field keeping the value, `Laborjournal <code> existiert nicht.`
- [x] 1.3 `start` and `end` answer htmx with the refreshed page
  content
- [x] 1.4 `end` takes `ended`; the end dialog `/orders/<number>/end/`
  with `Ende`, closing the dialog and swapping the outline on
  success; stages done by any ending dated on the end date; rests
  written off on the booking day
- [x] 1.5 Edit form: `Ende` on ended orders, not before a stage's done
  date; no `Verwerfen` or `Fehlgeschlagen` in it
- [x] 1.6 Task form `?kind=run` (`Neuer Ansatz`); the stage form
  without `Ansatz`
- [x] 1.7 Stage rename `/orders/<number>/stages/<id>/rename/`
- [x] 1.8 `Stufe hinzufügen` as a dialog form
- [x] 1.9 `/inventory/vessels/withdraw/?run=<id>` with its pick table,
  search and preview
- [x] 1.10 Filling form `?count=<n>`; `Abfüllen` on the task with
  count and flask

## 2. Order page

- [x] 2.1 Stage shell: stage list with numbered steps, `+ Stufe`,
  `Auftrag` / `Nacharbeit`; one stage or `Nacharbeit` shown,
  choice kept over htmx refreshes
- [x] 2.2 Stage head with the `⋯` (move, `Stufe entfernen`) and the
  pencil rename
- [x] 2.3 Run tabs with `+ Ansatz`; run toolbar with the hint and the
  `⋯`; `Aufgabe zur Stufe`, `Aufgabe zum Ansatz`; creation buttons
  at list ends; closing strip at the stage's foot
- [x] 2.4 Flask rows with `Umfüllen` and `Entsorgen`; `Entnahme
  buchen` opening the new dialog
- [x] 2.5 Status cards take the order data (variant B); no
  `Auftragsdaten` column; `Angelegt` in the `Änderungen` bar
- [x] 2.6 Order `⋯` beside `Bearbeiten` with `Verwerfen` and
  `Fehlgeschlagen`
- [x] 2.7 Remove the fold toggles; move their navigation (`Nächster
  Schritt`, URL fragments) to the stage choice; default choice per
  the spec
- [x] 2.8 Replace the fold tests in `test_order_outline.py` and
  `test_browser_stage_composer.py` with stage-choice tests

## 3. Locales and docs

- [x] 3.1 Locales (de)
- [x] 3.2 README: order page, stages, runs, withdrawals, ending

## 4. Checks

- [x] 4.1 Area tests and browser tests of the order page, among
  them submitting the end dialog
- [ ] 4.2 Owner's browser check against the mock-ups
