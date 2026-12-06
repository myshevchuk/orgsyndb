# Design: Dialogs behave alike

Mockups: workspace `dialogs/mockups/` (`BRIEF.md`, `option-d/`, with the owner's final choice: save notices at the top as in options A and C). They are the visual reference; the stylesheet and script there are prototypes, not code to copy.

## Mode switch and constant height

- `BatchForm.source` and the new-vessel form's `mode` render with a radio widget inside a segmented control (`.lab-mode-switch`), joined to a section `<div class="lab-section lab-section--mode" data-mode-field="source">` whose branches are `<div data-mode-branch="made">` / `"bought"` (and `transfer` / `opening`), each holding that mode's fields. Only fields a form lists in its mode section stack there; other `show_when` elements, such as the new-vessel form's opening-only `unit` choice and the transfer-unit badge in the `Zielgefäß` row, stay where they are and are toggled with `hidden` as today (they swap in one slot, so the height does not change).
- The branches stack in one grid cell (`grid-area: 1 / 1`), so the section takes the height of the taller branch. The inactive branch gets `inert`, `aria-hidden="true"` and `visibility: hidden`; its controls are disabled, as today's hidden ones are, and never a server-disabled step journal field unlocked.
- `BatchForm` drops the posted values of the other source's fields before validation, as `VesselCreateForm` already does for its other mode (`inventory/forms.py`, the `MODE_FIELDS` loop), so no inactive field can carry an error and today's "keep an errored hidden field visible" exception goes.
- `VesselUnitController` reads the checked `mode` radio through the form (a `RadioNodeList` from `namedItem`, or a `change` listener on the form) instead of `addEventListener` on `namedItem("mode")`. The amount, its transfer-unit badge and the opening-only unit choice stay one group in the shared `Zielgefäß` row; the badge shows the source's unit in `Umfüllen`, the unit choice shows in `Neuer Bestand`.
- `ConditionalFieldsController` reads the checked radio of the switch field (a `RadioNodeList`), and toggles branches instead of `hidden`. `Wareneingang` keeps no switch (the form's address fixes the source). A task step's batch form renders `source` as a hidden input `made` and leaves out the bought-only fields, so it has no switch either (today it shows a source choice that refuses `gekauft`).
- The section's heading is the switch field's label; no "wechselt mit …" tag where the switch heads the section.

## Sections and widths

- A form may declare sections (`sections = [(label, [field names]), ...]` on the form class); `form_parts` renders each as `.lab-section` with a hairline above and a small-caps heading. Forms without the attribute render as today. Declared on: `BatchForm`, the new-vessel form, the new-item form.
- Field width hints by field type, in `lab.css` and a template tag: `DecimalField`/`IntegerField` and unit choices get `--number` / `--unit` widths, `DateField` `--date`; consecutive fields that a form groups (`rows = [[...], ...]`) share a row. Pickers in `.lab-input-action` take `flex: 1 1 auto; min-width: 0`.
- Sizes: `Neues Gefäß` and `Neuer Artikel` move from `narrow` to `wide`, so their pickers fit beside `oder + Neue …`. The switch's segments may wrap their label to two lines (`Neuer Bestand zu bestehender Charge`).
- Below `40rem`, where the dialog is full-screen, branches do not stack (the inactive one is `hidden`), rows collapse to one column, and `.lab-input-action` wraps its button under the picker.

## `oder` and the button

The partial in `form_parts.html` that renders `.lab-input-action`, and the delivery rows' own `Neue Charge` link in `inventory/templates/inventory/note_form.html` (including the template for rows added later), wrap `<span class="lab-action-or">oder</span>` (translated: `or`) and the link in one `.lab-action-new` element, which the delivery rows' controller hides and shows instead of the link alone. The link gets the class `lab-button--new`; its `+` is drawn by CSS (`::before`), so the link's text, its accessible name and the existing label assertions stay as they are. Those are every inline sub-dialog link.

## Failed saves

- Server: `form_view` answers a dialog POST without a signed-in user with `401` and an empty body (no `HX-Redirect`). A dialog GET without a signed-in user keeps today's `204` with `HX-Redirect` to the sign-in page (nothing typed yet).
- Strings: the notices' texts come from `<template id="lab-dialog-notice-failed">` and `<template id="lab-dialog-notice-session">` in `base.html`, translated there, as `#lab-dialog-discard` is; `lab.js` clones them.
- Client: `DialogController._onDialogResponseError` and an `htmx:sendError` handler on the dialog replace `location.reload()`: status 401 shows the amber notice `Sitzung abgelaufen` (`Session expired`) with the text that the input is kept and a link `In neuem Tab anmelden` (`Sign in in a new tab`, `target="_blank"`, to `/lab/accounts/login/?next=/lab/`, so the new tab ends on the lab's start page); any other error status or no answer shows the red notice `Speichern fehlgeschlagen` (`Saving failed`). The notice sits under the dialog's heading (`.lab-dialog-notice`, `role="alert"`), above the fields; the buttons are unlocked; the form's input and the changed state stay, so closing still asks first. A later save removes the notice.
- CSRF: signing in rotates the CSRF token. On `htmx:configRequest` for a dialog POST, `lab.js` sets the `csrfmiddlewaretoken` parameter to the current `csrftoken` cookie (readable: `CSRF_COOKIE_HTTPONLY` is not set; path `/lab/`), so a save after signing in again in another tab passes. A `403` from a CSRF failure without that shows the red notice.
- The sub-dialog follows the same rules inside the sub-dialog; its own response-error handlers (`lab.js`, the sub-dialog controller) are changed alike.
- Timeout: `lab.js` sets `event.detail.timeout = 30000` in `htmx:configRequest` for every request whose target is the dialog's or the sub-dialog's body, which covers all five templates that post into a dialog (`form.html`, `note_form.html`, `collect_form.html`, `consumption_form.html`, `closing_form.html`) in one place; `htmx:timeout` shows the red notice like `htmx:sendError`.
- A sub-dialog's form requested without a signed-in user answers `401` like a save, so the parent dialog keeps its input and shows the amber notice; a form requested from a page keeps today's `204` with `HX-Redirect`.
- Condition: the amber notice needs the anonymous POST to pass CSRF, which holds while the `csrftoken` cookie exists (every page that offers a form sets it). Without the cookie Django's 403 comes first and shows the red notice.

## Pickers start closed

The `searchable-choice` controller passes `openOnFocus: false` to Tom Select when the select has a value at connect, and opens the list itself on a click on the control and on typing; the down arrow opens it through Tom Select's own key handling. With no value, `openOnFocus` stays as today. Testable with the `StubTomSelect` in `test_stimulus_controllers.py` by its recorded settings and `open()` calls.

## Scroll into view

After `_refreshPage` restores the table's scroll offsets and then selects a record in a main list, the list sets its own scroll container's `scrollTop` so the selected row lies between the sticky header's bottom and the container's bottom (no `scrollIntoView`, which could scroll the window on narrow screens) when it lies outside the visible rows below the sticky header; the page's own scroll position stays.

## Rejected

- Options A and C's dropdown for the mode (owner chose the visible switch); option B's notice above the buttons (owner chose the top).
- Keeping the dialog's size only at the top edge (option B): the owner wants the height constant.
- Specifying the switch, sections or widths in `openspec/specs/`: specs fix no layout.
- A JSON endpoint for a fresh CSRF token: the cookie already holds it.

## Tests

Controller behaviour is tested in `webapp/tests/test_stimulus_controllers.py` (its `DOM_HARNESS` runs the Stimulus controllers; its `form.elements.namedItem` stub may be extended to return a radio list); `test_lab_script.py` covers the parts of `lab.js` that run without Stimulus. Server answers are tested with the Django test client.
