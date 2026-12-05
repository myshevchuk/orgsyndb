# Change: Vessel and Receipt Shortcuts

## Why

The `Endprodukte › Bulk` and `Laborbestand › Gefäße` lists both list vessels as their key column, yet their primary action still opens `Neue Charge` instead of creating a vessel. Meanwhile, creating a vessel from an existing flask or large bottle should conserve mass via `Umfüllen` rather than forcing a separate empty-vessel creation or an accidental stock-creating `open_vessel` booking.

At the same time, `Neue Charge` currently renders both lab-made fields (`Chargennummer`, `Laborjournal`) and purchased fields (`Lieferant`, `Lieferanten-Artikelnr.`, `Lieferantencharge`) simultaneously regardless of `Quelle`, and lacks inline creation loops for missing substances or suppliers. Finally, `Neue Aufgabe` lists every commercial chemical alongside lab-made substances by default, and item pages/details still offer `Abfüllen` even when no open bulk vessel exists for that item's substance.

## What Changes

- **Primary `Neues Gefäß` action and two-mode vessel creation (`/lab/inventory/vessels/new/`)**:
  - Change the primary action on `Endprodukte › Bulk` to `Neues Gefäß` (`/lab/inventory/vessels/new/?scope=bulk`) and on `Laborbestand › Gefäße` to `Neues Gefäß` (`/lab/inventory/vessels/new/`).
  - Register `"vessel": ("vessel", "pk")` in `orgsyndb_web.dialogs.SELECTION` and add `kind="vessel"` to `bulk_list.html` and `vessel_list.html` so creating a vessel from either list selects it.
  - Add `/lab/inventory/vessels/new/` (`VesselCreateForm` + `vessel_create`) with two modes:
    - `transfer` (`Aus Gefäß / Kolben umfüllen` / `Transfer from vessel / flask`, default when an open source vessel exists in scope): transfers mass from a chosen open vessel into a new stored vessel via `bookings.transfer` (mass-conserving).
    - `opening` (`Neuer Bestand zu bestehender Charge` / `New stock for existing batch`, default when no open source vessel exists in scope): opens a new stored vessel for a chosen batch via `bookings.open_vessel`, with an inline `Neue Charge` (`New batch`) sub-dialog link on the batch field.
  - `?scope=bulk` scopes source vessels and batches to substances with an article; `?mode=transfer|opening` overrides the default mode; `?next=<path>` sets cancel/page-save redirect.
- **Unified `Neue Charge` ↔ `Wareneingang` with conditional fields and inline sub-dialogs**:
  - Hide made-only fields (`number`, `journal_entry`) when `source=bought` and bought-only fields (`supplier`, `supplier_article_number`, `supplier_batch`) when `source=made`, both on initial server render (`hidden`) and live via a generic `conditional-fields` Stimulus controller that also disables hidden controls so switching modes does not submit stale values.
  - Title `/lab/inventory/batches/new/?source=bought` as `Wareneingang` (`Goods receipt`).
  - Add inline `Neue Substanz` (`/lab/registry/substances/new/`) and `Neuer Lieferant` (`/lab/registry/suppliers/new/`) sub-dialog links to `BatchForm` (omitted inside `#lab-subdialog` and on task-step batch recording).
  - Update `/lab/inventory/batches/new/`'s `lab-saved` payload to include `"key": str(batch.pk)` (preserving `batch`, `label`, `substance`, `substance_label`) so `SubdialogSelectController` can select a batch created from `VesselCreateForm`.
  - Update `/lab/registry/<vocabulary>/new/` (`term_new`) to support `safe_next`, `dialog_auto_id`, `@vary_on_headers("HX-Target")`, and `extra={"key": record.key, "label": record.shown_label}` in `lab-saved` so inline supplier creation works seamlessly.
- **Context-aware substance picker on `Neue Aufgabe` / `Aufgabe bearbeiten`**:
  - Add a `show_all` (`Alle Substanzen anzeigen` / `Show all substances`) toggle on `TaskForm` backed by a `substance-filter` Stimulus controller.
  - Mark lab-made substances (substances under the `synthesised` inventory group subtree if present, or having an `Article`, or produced by a non-withdrawn procedure entry, or having a `made` batch) with `data-lab-made="1"`. When any lab-made substances exist and `show_all` is unchecked, the picker shows lab-made substances (plus any currently selected substance); checking `show_all` reveals all substances. Server-side validation still accepts any registered substance.
- **Hide `Abfüllen` when no open bulk vessel exists**:
  - Omit the `Abfüllen` (`Fill`) link in `item_actions.html` (item page) and `item_list.html#detail` (item details pane) whenever the item's substance has no open vessel.

## Capabilities

### Modified Capabilities
- `end-product-inventory`: Update `Item list`, `Item page`, `Inventory forms`, `Vessel list`, and `Bulk list` requirements for `/lab/inventory/vessels/new/`, bulk/vessel primary actions, conditional `BatchForm` fields + inline sub-dialogs, and conditional `Abfüllen` visibility.
- `lab-registry`: Update `Registry forms` requirement for `term_new` sub-dialog support (`?next=`, sub-dialog field IDs, `lab-saved` `key` and `label`).
- `task-tracker`: Update `Task forms` requirement for the lab-made default substance filter and `show_all` toggle.

## Impact

- Affected apps: `inventory` (views, forms, templates, URLs, German locale), `registry` (views, forms), `tasks` (forms), `orgsyndb_web` (dialogs, templatetags, `form.html`, `form_parts.html`, `lab.js`).
- No database migrations or model schema changes.
- `README.md` updated via doc-writer if user-facing workflow descriptions change.
