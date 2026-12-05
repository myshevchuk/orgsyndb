## 1. Tests (red first)

- [x] 1.1 Move every test fixture that books a current note through
      `book_note` to open deliveries collected by a note (a support
      helper in `webapp/tests/inventory_support.py`), and every
      historical one to `book_historical_note`; keep each test's
      asserted figures. Each open delivery is booked with the old
      note's date, so quarters, rhythm and forecasts read the same
      dates. A fixture whose current note has no recipient becomes a
      historical note without one (the overview's figures). Refusal
      tests move to the call that refuses: a collection refused for a
      duplicate number leaves the booked delivery in place, so the
      stock snapshot is taken after `book_open`. The demo command's
      rollback tests patch `book_historical_note`.
- [x] 1.2 `Neuer Lieferschein`: the empty state with `Abgabe buchen`,
      one recipient's form opened directly, the choice of several
      recipients with counts and same-dialog links, `?recipient=`
      ignored when it names no recipient with open deliveries,
      collection posted to `/deliveries/new/?recipient=<key>`, a
      second post after the first collected the recipient's last
      delivery refused on the form, and the delivery list's open count
      refreshed by a dialog save from the empty state and by a
      collection.
- [x] 1.3 `Historischer Lieferschein`: rows, number suggestion, preview
      without arrows, quarter refusal, `Speichern und weitere`, no
      stock change, saved note historical; no check box.
- [x] 1.4 `/lab/maintenance/`: heading, the action and its link for a
      signed-in user opening in a dialog; the navigation link and its
      current marking.
- [x] 1.5 Item page and item list details: one `Abgabe buchen` to the
      open-delivery form; open-delivery list and form named `Abgabe buchen`; `Lieferschein erstellen`
      linking to `/deliveries/new/?recipient=<key>`.
- [x] 1.6 Open-delivery form: `Neuer Empfänger` sub-dialog link, left
      out inside the sub-dialog.
- [x] 1.7 Package: `book_historical_note` records a historical note
      only.
- [x] 1.8 Update the planning and overview tests the deltas reword.
- [x] 1.9 Update the web-app scenarios that named the new delivery note
      form (dialogs, searchable choices, input modes, table classes).

## 2. Implementation

- [x] 2.1 `bookings.book_historical_note`; remove the current branch;
      `demo/seed.py` calls it.
- [x] 2.2 `HistoricalNoteForm`; row preview historical by form class.
- [x] 2.3 Views: `note_new` as the collection flow with its first
      states; `note_historical`; remove `note_collect` and its URL;
      maintenance view mounted at `/lab/maintenance/`.
- [x] 2.4 Templates: note start state, maintenance page, item actions,
      item list details, open-delivery list, the delivery list's open
      count marked for refresh; remove what the collection move leaves
      unused.
- [x] 2.5 Open-delivery form: title `Abgabe buchen`, recipient
      sub-dialog link.
- [x] 2.6 Navigation entry in `site/hugo.toml` and `site/i18n/`.
- [x] 2.7 German catalogue: new strings, drop obsolete ones, compile.

## 3. Documentation and state

- [x] 3.1 `README.md` and `docs/PLANNING.md` describe the two steps,
      the historical form under `Wartung`.
- [x] 3.2 `openspec/STATE.md`: reword the maintenance-section item to
      what remains open.

## 4. Verification

- [ ] 4.1 Area tests pass; `Lab application` CI green.
- [ ] 4.2 Operator browser check (checklist in the closing report).
