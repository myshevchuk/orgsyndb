# Change: Dialogs behave alike

## Why

The 1.0-beta goal "Dialogs behave alike" (`openspec/ROADMAP.md`) collects the dialog problems the owner listed (STATE.md "Visual anchors in dialogs", "Scroll to the record a dialog selects"; workspace task 3) and the stack audit's F4-1:

- Switching `hergestellt` / `gekauft` on `Neue Charge`, or the two modes of `Neues Gefäß`, resizes the dialog, and nothing shows which fields stay.
- Pickers are narrow beside their inline "new …" button, and number fields stretch across the dialog.
- The inline `Neue Substanz`, `Neuer Artikel`, `Neue Charge`, `Neuer Lieferant` and `Neuer Empfänger` buttons read as confirming the field beside them.
- A picker opened with a value already chosen opens with its list expanded.
- After a save, a main list selects the record but does not bring it into view.
- Any error answer to a dialog's save reloads the page, and an expired session leads to the sign-in page: either way, what was typed is lost (audit F4-1).

On 2026-12-06 the owner chose a design from mockups (workspace `dialogs/mockups/`, option D with the save notice at the top).

## What Changes

- **Mode switch.** `Herkunft` on `Neue Charge` and `Modus` on `Neues Gefäß` become a two-part segmented switch (radio buttons) joined to the section of fields it switches. Both modes' fields share one place, so the dialog keeps its height when the mode changes; the inactive mode's fields are inert and hidden from view and from assistive technology.
- **Sections.** Longer dialogs are divided into sections by hairlines with a small heading: `Neue Charge` (the switched section, then `Erstes Gefäß & Notizen`), `Neues Gefäß` (the switched section, then `Zielgefäß`), `Neues Gebinde` (`Größe & Anfangsbestand`, `Zuordnung & Lagerung`).
- **Widths.** A picker fills its row up to its inline button; number, date and unit fields take a width that fits their values, and those of one group share a row (such as `Datum · Menge · Einheit`).
- **`oder`.** Every inline sub-dialog button is preceded by `oder` and shown as a bordered `+ Neue …` button.
- **Pickers start closed** when the form opens with a value chosen.
- **The other source's fields are ignored.** `Neue Charge` drops the posted fields of the source not chosen, as `Neues Gefäß` already does for its other mode, instead of refusing them; so no hidden field can carry an error.
- **A failed save keeps the dialog.** An error answer or no answer to a dialog's save leaves the form with its input and shows a red notice at the top of the dialog, `Speichern fehlgeschlagen`. A save posted, or a sub-dialog opened, after the session expired saves nothing and shows an amber notice, `Sitzung abgelaufen`, with `In neuem Tab anmelden`; once signed in there, saving again in the dialog saves. Opening a form while signed out still leads to the sign-in page.
- **Scroll to the selected record.** After a save, a main list brings the record it selects into view when it lies outside the visible rows.

The select flicker noted with the owner's list is checked in current Chrome and left alone if it is Chrome's own `base-select` rendering.

## Capabilities

### Modified Capabilities
- `web-app`: `Form dialogs` (failed and signed-out saves keep the dialog with its input; a 30-second save timeout; the selected record is brought into view), `Permissions` (a signed-out dialog save keeps the dialog), `Searchable choices` (the two-way mode switch as radios; a chosen picker starts closed).
- `end-product-inventory`: `Inventory forms` (`Neue Charge` ignores the other source's posted fields instead of refusing them).

Layout (switch, sections, widths, `oder`) is not specified; specs fix no layout.

## Impact

- `webapp/orgsyndb_web/static/lab.css` (mode switch, sections, field widths, `oder` button, notices), `lab.js` (`DialogController` error handling and CSRF refresh, `ConditionalFieldsController` for radios and the shared place, Tom Select start state, main-list scroll), `orgsyndb_web/templates/orgsyndb_web/form_parts.html` and `form.html`, `orgsyndb_web/dialogs.py` (signed-out dialog save answer), `orgsyndb_web/templatetags/lab.py`, `inventory/forms.py` (radio widgets, section and width hints), inventory form templates, German locale.
- Tests that select `source` or `mode` as a `<select>`, or a step's batch form's source choice, change with the widget.
- README: the dialog sections on saving, errors and signing in again, and the batch and vessel form descriptions; Codex doc-writer pass.
