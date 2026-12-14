## 1. Model and rules

- [x] 1.1 `Stage.name` (optional, at most 60 characters); generated
  migration; the stage label shows `Stufe <n> · <name>`
- [x] 1.2 Untouched-stage rule and the movable tail after the last
  stage that is not untouched
- [x] 1.3 Add, move up, move down and remove under the order's lock,
  with history recording every renumbered stage (no temporary position
  in the audit trail) and dense positions; a removal keeps a running
  order's last stage; an append from a procedure takes the shared
  collection lock before the order lock, as the order form does
- [x] 1.4 Admin: the stage inline shows `name`, read-only

## 2. Order page

- [x] 2.1 Views and URLs `/orders/<number>/stages/add/`,
  `/stages/<id>/up/`, `/down/` and `/remove/`, with htmx outline
  answers and error messages
- [x] 2.2 The composer at the foot of the stages widget, set apart
  from the last stage: `Aus Vorschrift` (procedure, then entry with
  substrates and products) or `Freie Stufe` with `Bezeichnung`; the
  empty state text
- [x] 2.3 Move-up, move-down and remove controls on the movable
  untouched stages

## 3. Edit form

- [x] 3.1 Drop `steps_total` and the sequence choice from the edit
  form; it names the sequence; `StageChange` keeps only the start-step
  change
- [x] 3.2 Order details show a free stage's name

## 4. Data and locales

- [x] 4.1 Demo data creates the plain stages and their runs of orders
  without a sequence (today through the steps total) before any event
  that needs them, such as a product booking, with demo timestamps and
  actors
- [x] 4.3 Regenerate `docs/database-schema.html`
- [x] 4.2 Locales (de)

## 5. Docs and checks

- [x] 5.1 README: putting stages together, no `Stufen gesamt`, the
  route fixed at creation
- [x] 5.2 Area tests: order forms, start, model, journal, outline,
  page, details, demo; browser tests of the order page
- [ ] 5.3 Owner's browser check
