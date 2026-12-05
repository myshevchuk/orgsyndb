# Roadmap

Current target is `1.0-beta`. Proposed on 2026-12-05, awaiting the
owner's confirmation.

Each release has goals. [STATE.md](STATE.md) holds the wanted features
under the bold titles used here. The work goes under `openspec/changes/`.
A goal is done once the changes that meet it are archived. Only the
owner moves a goal between releases. Releases follow Semantic
Versioning, with no backward compatibility before `1.0`.

## 1.0-beta

The first release the lab uses with real data on its own server. From
then on, lab data survives upgrades. Open whether user-data migrations
start at `1.0-beta` or `1.0`. Today the demo is rebuilt from seed data
and no data is converted.

- **Daily inventory work is complete.** Receipt, vessels, batches,
  delivery notes, consumption and planning are in place through
  `stepwise-delivery-notes` (2026-12-05). **Goods receipt is bought only.**
  A finished task offers filling cancellation or closed-flask correction
  only if the action can succeed. The stock-level goal after an item's
  first delivery still needs restating (C8, deferred from
  `stepwise-delivery-notes`).
  `Artikel bearbeiten` lets the user change the article number.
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

## Open for the owner

Assign these to `1.0-beta`, `1.0` or later, subject to the deadline for
procedures.

- **Procedures in the database, before 1.0.** Open whether this lands
  before the beta. The Hugo site, Org export, Emacs package and
  collection tools go with this change. Their planned cleanups are dropped.
- **Stock-taking (Inventur).**
- **Printing delivery notes.**
- **A tutorial for the application.**
- **More catch-up actions under `Wartung`.** Also open who may use the
  page.
- Hazardous-substance data and the audit trail, proposed for `1.0`.
  Establish the applicable register obligations, required fields and
  audit trail requirements with the responsible people at the institution.

## Later than 1.0

These have no release assigned.

- Barcodes and labels. They need stable container identifiers that are
  never reused. `1.0` should already have those identifiers.
- Import of existing inventories from spreadsheets.
- Removal of `django-oauth-toolkit` in a later major rework. New work
  stays independent of it.
