## 1. Shared dialog behaviour on the existing inventory dialogs

- [x] 1.1 Move `for_dialog`, `sign_in_next`, `item_form` (as `form_view`), `render_form`, `form_page` and `saved` into `orgsyndb_web`, inventory callers updated, no alias left; `saved` answers every dialog save with `204` and `lab-saved`, record or not
- [x] 1.2 Shared `orgsyndb_web` form template with the `form` partial replacing `inventory/form.html`, `registry/form.html`, `tasks/form.html`: header (title, optional context line), required marks (legend for check box groups) and `* Pflichtfeld`, error summary linking field errors, multipart, datalists, footer with buttons; the delivery note, open delivery, collection and consumption templates use the same header, summary and footer; dialog width per view (`narrow` default, `wide`, `sheet`)
- [x] 1.3 Dialog controller: discard prompt (changed on input, and after any answer showing the form again; `Abbrechen`, close button, Escape and in-dialog links to another state of the form ask; `Weiter bearbeiten` focused and chosen by Escape; `Änderungen verwerfen`); Node harness tests
- [x] 1.4 `lab.css`: dialog header, context line, scrolling body, pinned footer, primary button, three widths, full screen on narrow windows, error summary, required marks, discard prompt; the page fallback unchanged in layout

## 2. Forms as dialogs, family by family (links, save answers, refresh parts, tests)

- [x] 2.1 Inventory: new item, new and edit batch (and from a step), new vessel, the vessel page's forms, the delivery note forms (new, open deliveries, collection incl. nothing left to collect, edit, historical reversal), `Abgabe buchen`, `Abgabe ohne Lieferschein`, `Lieferschein erstellen`, and `Auswahl abgeben` (GET form, `form.elements` order, page fallback without script); refresh wrappers on the batch, vessel and delivery note pages, the article list's category filter; the existing test asserting `Abgabe buchen` without `data-dialog` changes
- [x] 2.2 Tasks: new and edit; links in the task list, its details, the task page, the planning list (`Abfüllen <size>`, both `Synthese planen`), a task's steps (`Charge erfassen`, withdrawal links); refresh wrapper on the task page
- [x] 2.3 Registry: new and edit substance (multipart), new and edit term in the four vocabularies; links on the substance list, its details, the substance page and the vocabulary pages; refresh wrappers on the substance and vocabulary pages
- [x] 2.4 Journal: new and edit lab notebook; links on the notebook list and page; refresh wrappers on both

## 3. The created record selected

- [x] 3.1 `saved(..., created=True)` names kind and `selected` value for new item, batch, delivery note, task and substance; main lists declare their kind
- [x] 3.2 Dialog controller: refresh with the created record selected when shown, else the prior selection, else the default; Node harness tests incl. an empty list

## 4. Documents and check

- [x] 4.1 German translations
- [x] 4.2 README: forms open as dialogs (doc writer: Sol, high)
- [x] 4.3 Browser check in Chrome for Testing: each family's dialog opens, shows errors, asks before discarding, saves and refreshes; the created record selected; narrow window
