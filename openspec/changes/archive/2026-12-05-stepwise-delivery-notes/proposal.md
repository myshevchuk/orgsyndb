# Change: Stepwise delivery notes (`Abgabe buchen`, then `Neuer Lieferschein`)

## Why

Stock leaves the lab in two steps: a delivery is handed out and booked
(`Abgabe`), and later a delivery note (`Lieferschein`) records the
deliveries of one recipient. The application still offers a third,
one-step path: the new delivery note form books stock directly from its
rows. Every item therefore shows two delivery actions, `Abgabe buchen`
(one-step note) and `Ohne Lieferschein abgeben` (open delivery), and
`Neuer Lieferschein` on the delivery list is a stock booking rather than
the paperwork it names. Historical notes, entered later from old paper
notes, hide in the same form behind a check box.

## What Changes

- **One physical delivery action.** An item's page and the item list's
  details offer a single `Abgabe buchen` (`Book delivery`), leading to
  the open-delivery form with the item in its first row
  (`/lab/inventory/deliveries/open/new/?item=<id>`). `Ohne Lieferschein
  abgeben` goes. The open-delivery list's `Abgabe ohne Lieferschein`
  link and the open-delivery form's title become `Abgabe buchen`.
- **`Neuer Lieferschein` collects.** `/lab/inventory/deliveries/new/`
  makes a delivery note from open deliveries only, and books no stock:
  - `?recipient=<key>`, a recipient with open deliveries: the collection
    form of that recipient (today's `/deliveries/collect/` form);
  - otherwise, when exactly one recipient has open deliveries: that
    recipient's collection form;
  - when several have: a choice of those recipients, each with its
    number of open deliveries, each leading to its collection form, in
    the same dialog;
  - when none has: a note that there are no open deliveries and a link
    `Abgabe buchen` to the open-delivery form.
  `/lab/inventory/deliveries/collect/` is removed; the open-delivery
  list's `Lieferschein erstellen` links to
  `/lab/inventory/deliveries/new/?recipient=<key>`.
- **`Historischer Lieferschein` in a maintenance section.** Historical
  notes move to their own form, `/lab/inventory/deliveries/historical/`
  (`Historischer Lieferschein`, `Historical delivery note`), with the
  rows, number suggestion, recipient, note and row preview the new
  delivery note form had, always historical, without the check box.
  Their behavior is unchanged: no stock change, reversal through
  `/deliveries/<id>/reverse/`, and the quarterly consumption rules. A
  new page `/lab/maintenance/` (`Wartung`, `Maintenance`) lists the
  lab's catch-up actions, for now this one, and the navigation gains a
  link to it. `Verbrauch nachtragen` stays on the item: it is an action
  on one item and quarter.
- **`Neuer Empfänger` on the open-delivery form.** The recipient choice
  offers an inline `Neuer Empfänger` (`New recipient`) sub-dialog link
  to `/lab/registry/recipients/new/?next=<form_url>`; saving adds the
  recipient to the choice and selects it.
- **No one-step booking in the package.** `bookings.book_note` becomes
  `bookings.book_historical_note`, which only records historical notes.
  A current note exists only by collecting open deliveries
  (`bookings.collect_note`). The new delivery note form class
  (`NoteForm`), its check box and its view branch go.

## Capabilities

### Modified Capabilities

- `end-product-inventory`: Item movements, Delivery notes, Delivery
  list, Item page, Inventory forms, Open deliveries, Delivery rows.
- `web-app`: Form dialogs, Main lists, Searchable choices, Amount
  fields; a new requirement Maintenance page.
- `production-planning`: Demand models, Item forecast (scenarios name
  deliveries, not one-step notes).
- `lab-overview`: Overview page (its recipientless note becomes a
  historical note).

## Impact

- Code: `webapp/inventory/bookings.py`, `forms.py`, `urls.py`,
  `views/notes.py`, `views/__init__.py`, a maintenance view, the
  templates `note_form.html`, `collect_form.html`, `open_list.html`,
  `item_actions.html`, `item_list.html`, a maintenance template and a
  note-start template; `webapp/orgsyndb_web/urls.py`;
  `site/hugo.toml` and `site/i18n/` for the navigation entry;
  `webapp/demo/seed.py`; the German catalogue of `inventory`.
- Tests: every test booking a current note through `book_note` moves to
  open deliveries and collection; the note form tests move to the
  historical form and the collection flow.
- Docs: `README.md`, `docs/PLANNING.md` where they describe the
  one-step note or the historical check box.
- Data: none. No model changes; existing current notes keep showing as
  before. The demo data set already makes current notes by collection.
- `openspec/STATE.md`: the maintenance-section item loses what this
  change delivers.
