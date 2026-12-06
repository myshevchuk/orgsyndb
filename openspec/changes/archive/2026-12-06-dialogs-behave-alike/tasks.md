## 1. Failed saves keep the dialog

- [x] 1.1 Tests: a dialog POST without a signed-in user answers 401 with no `HX-Redirect` and books nothing; a dialog GET without one still answers 204 with `HX-Redirect`; a page POST still redirects to the sign-in page; with `Client(enforce_csrf_checks=True)`: a page with a dialog form loads, the session ends, the dialog POST answers 401, signing in through the real login view rotates the token, a re-POST with the old form token is refused with 403 and one with the cookie's token books exactly once. Controller tests (`test_stimulus_controllers.py`, design.md "Tests"): a 401 shows `Sitzung abgelaufen` with the sign-in link opening in a new tab and keeps the input; a 500, a send error and a timeout show `Speichern fehlgeschlagen` (texts from the two `<template>`s); the same in the sub-dialog; a sub-dialog GET answered 401 keeps the parent's input and shows the amber notice; a dialog request's timeout is 30000; server: a sub-dialog GET without a signed-in user answers 401; neither reloads the page; a later successful save closes the dialog; the CSRF parameter of a dialog POST is the cookie's token.
- [x] 1.2 Implement in `orgsyndb_web/dialogs.py`, `lab.js` and `base.html` (notice templates); notice styles in `lab.css`; German translations.

## 2. Mode switch, sections, widths, `oder`

- [x] 2.1 Tests: `Neue Charge` renders `source` as two radios `hergestellt` / `gekauft` in one switch, the made-only and bought-only fields in one section, posting each mode saves as before and the inactive mode's fields are not posted; `Neues Gefäß` likewise for `mode`; `Wareneingang` renders no switch, and a step's batch form renders `source` as a hidden `made` and no bought-only field; each inline sub-dialog link, the delivery rows' `Neue Charge` and the row template's included, is wrapped with `oder` in one `.lab-action-new` element, its label text unchanged; an empty delivery row hides `oder` with its link; the declared sections render their headings on the three forms. Posting `Neue Charge` with the other source's fields filled saves and ignores them (spec scenario). Controller tests: the conditional controller toggles branches by the checked radio (inactive branch inert, `aria-hidden`, controls disabled, a server-disabled journal field never unlocked); the vessel-unit controller shows the source's unit in `Umfüllen` and the unit choice in `Neuer Bestand`, on opening and after a switch, without throwing on radios.
- [x] 2.2 Implement widgets, section and row declarations, template partials, `ConditionalFieldsController`, `lab.css`; move `Neues Gefäß` to `wide`.

## 3. Pickers and lists

- [x] 3.1 Controller tests: a `searchable-choice` select with a value does not open on init nor on the dialog's first focus, and opens on a click, typing and the down arrow; after a save the main list scrolls its selected row into view when it lies outside the visible rows and leaves it otherwise.
- [x] 3.2 Implement in `lab.js`.

## 4. Check and docs

- [x] 4.1 Browser check in Chrome for Testing against `option-d/` screenshots: `Neue Charge` and `Neues Gefäß` keep the height of their mode section across modes (measured on `.lab-section--mode`, at a viewport tall enough not to hit the dialog's height cap); light and dark; at a 600 px wide viewport the dialog is full-screen, its rows one column and nothing overlaps; after saving a batch whose row lies below the visible rows, the row is visible below the sticky header and `window.scrollY` is unchanged (measured).
- [x] 4.2 Reproduce the select flicker in current Chrome; record the result in the relay record; no change if it is Chrome's `base-select`.
- [x] 4.3 README: dialogs (failed saves, signing in again), batch and vessel forms (the switch); Codex doc writer.
- [x] 4.4 Area tests green; `makemessages`/`compilemessages`; remove "Visual anchors in dialogs" and "Scroll to the record a dialog selects" from `openspec/STATE.md`.
