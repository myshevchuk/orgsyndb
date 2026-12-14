## 1. Rules and actions

- [x] 1.1 `start` refused without stages; no `Beginnen` button then
- [x] 1.2 `cancel` action with its refusal while flasks hold anything
- [x] 1.3 Confirmation dialogs `/cancel/confirm/` and `/fail/confirm/`
  that always ask, with the buttons and texts of the spec
- [x] 1.4 Stage `fail` neither offered nor accepted in routine orders
- [x] 1.5 Start step changes only while planned; the edit form keeps
  the stored start step chosen and choosable, so a save leaving it
  plans nothing
- [x] 1.6 The confirmation endpoints check the posted confirmation
  under the order lock even when no flask holds anything

## 2. Edit form and dialog

- [x] 2.1 Minimal edit form: no end date, cancelled or failed, and no
  closure confirmation; start date not cleared; start step only while
  a planned order has a sequence, as the step list; substance only
  while it may change and the order has no sequence; posted extras
  ignored
- [x] 2.2 `Verwerfen` and `Fehlgeschlagen` set apart below the fields
  as links to their confirmations; `Fehlgeschlagen` leaves the page
  header

## 3. Data and locales

- [x] 3.1 Demo data: orders without a sequence that start get at least
  one free stage at creation (among them the `CH-0012`, `NV-0007` and
  failing `CH-0013` orders); the seeding path keeps closing orders
  through validated model saves
- [x] 3.2 Locales (de)

## 4. Docs and checks

- [x] 4.1 README: editing, cancelling and failing orders
- [x] 4.2 Area tests and browser tests of the order dialog
- [ ] 4.3 Owner's browser check
