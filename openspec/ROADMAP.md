# Roadmap

Current target is `1.0-beta`. The owner confirmed the roadmap on
2026-12-05.

Each release has goals. [STATE.md](STATE.md) holds the wanted features
under the bold titles used here. The work goes under `openspec/changes/`.
A goal is done once the changes that meet it are archived. Only the
owner moves a goal between releases. Releases follow Semantic
Versioning, with no backward compatibility before `1.0`.

## 1.0-beta

The beta is ready when the owner judges the architecture, functionality
and UI suitable for showing the application to the lab's manager. If the
manager accepts it, the beta allows for small refinements as they come up
and may include non-critical trials in the lab's day-to-day work, where
data may be lost.
User data survives upgrades from `1.0` onward. Today the demo is rebuilt
from seed data and no data is converted.

Work starts by verifying the open checks and then auditing the stack.
The behaviour fixes and the dialog change come next, together. Then come
the code-audit cleanup, browser tests and the move to htmx 4, and finally
procedures in the database.

- **Daily inventory work is complete.** Receipt, vessels, batches,
  delivery notes, consumption and planning are in place through
  `stepwise-delivery-notes` (2026-12-05). **Goods receipt is bought only.**
  **Flasks at the end of a task.** A flask that holds more than a
  small share of its opening amount blocks ending the task; the rest up to that
  share is written off, the share a lab setting (5 %). Failing or
  cancelling a task disposes of what its flasks hold after a
  confirmation, booked as `Entsorgt`, which also empties a flask
  before the end.
  **A new item's level in the delivery preview.**
  When an item's level is `never delivered`, the delivery dialog previews
  the level it will reach, as it does for green, yellow and red levels
  (C8, deferred from `stepwise-delivery-notes`).
  **Formula and molar mass from the structure.** A substance with a
  structure takes its formula and molar mass from it.
- **Dialogs behave alike.** Every record opens for editing in a modal
  dialog. **Visual anchors in dialogs.** The dialog keeps its size and
  makes clear which fields stay when others appear or disappear. Field
  widths fit their contents, with wider pickers and narrower number
  fields. `oder` separates a picker from its inline new-record button.
  A picker with a selection starts closed.
  **Scroll to the record a dialog selects.** After a save, the list
  brings that record into view.
- **The stack is audited.** A report-only audit covers htmx, morph swaps
  and widgets, dialogs, CSRF and CSP, history, RDKit, lists, the data
  model, deployment and tests. The changes that follow fix every
  critical and high finding.
- **The front end runs on htmx 4.** Playwright browser tests cover dialogs,
  pickers and morph swaps before the move from htmx 2. The move is done
  before the first production release.
- **The November code audit is addressed in the web application.** The
  dead code and duplicate helpers it identified there are gone.
- **Procedures in the database, before 1.0.** This is done before the
  beta. The Hugo site, Org export, Emacs package and collection tools go
  with this change. Their planned cleanups are dropped. Forgejo goes
  with the static site, and `django-oauth-toolkit` with it. The
  application moves to the repository root. Procedures are edited in
  a plain text field with a server-rendered preview.

## 1.0

- Import the lab's existing data between the beta and `1.0`. Write
  tooling for the inventory spreadsheets, mostly Excel, and for
  procedures in PDF and Word. **More catch-up actions under `Wartung`.**
  The import actions go on the maintenance page, which moves into
  settings only an administrator's account reaches.
  **Correcting numbers under `Wartung`.** Typos in article and delivery
  note numbers from the import are corrected there, with the delivery
  notes that show them.
- **Printing delivery notes.**
- **A tutorial for the application.**
- **A current Markdown editor for procedures, before 1.0.** It
  replaces the beta's plain text field.
- **Container labels.** Every vessel has a short label that is never
  reused; an item's packages have none.
- **Mass conservation, before 1.0.** Material enters the stock only
  through a receipt or a task's yield and leaves only through a booking
  that says where it went; no dialog creates material from nowhere.
- Hazardous-substance data requirements. Establish the applicable
  register obligations and required fields with the responsible people
  at the institution.

## Open for the owner

- Audit trail and compliance. Establish audit trail requirements with
  the responsible people at the institution. This work follows `1.0` by
  default. The owner may move it to before `1.0` after the manager's
  feedback on the beta.

## Later than 1.0

These come after `1.0`; the list is not exhaustive.

- **Stock-taking (Inventur).**
- **A task system.** Which task states may make a flask, how starting
  materials are reclaimed from a cancelled task, and corrections and
  bookings on a closed task's flasks.
- Barcodes and labels, built on the container labels of `1.0`.
- Raw QC data and QC reports.
- Detailed substance properties and a way to edit them.
- Planning new syntheses and products, a research area.
- Literature management.
- Audit trail and compliance if the owner keeps it after `1.0`.
- **Link and reference completion in procedures.**
- **Git export of procedures** and an **import of procedures from
  Markdown**, maybe.
