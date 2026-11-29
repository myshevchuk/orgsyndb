## 1. Tests (red-first)

- [x] 1.1 Bookings (`end-product-inventory` "Open deliveries", "Item
  movements", "Stock by batch"): an open delivery lowers the batch's
  share and names no note; the assignment before it names no note; a
  row too many, an item and batch twice, and a batch of another
  substance refuse the whole booking at that row; a future date is
  refused; an item without an article number is refused.
- [x] 1.2 Collection (`end-product-inventory` "Open deliveries",
  "Delivery notes"): one line per item and batch, count the sum;
  deliveries name the note and keep their dates; quantities unchanged;
  unchecked deliveries stay open; refused without a checked delivery,
  with a date after today or before the newest checked delivery, with a
  taken number, and when a checked delivery was collected or reversed
  meanwhile (two forms prepared, posted one after the other).
- [x] 1.3 Reversal and counting (`end-product-inventory` "Consumption",
  "Delivery notes", "Delivery list"): a reversed open delivery is no
  longer open and is not offered; one of two deliveries of a line
  reversed gives the line `teilweise storniert`, the note partly
  reversed, and consumption the containers left; an open delivery
  counts in no quarter until collected and then in the note's quarter;
  a line whose deliveries are all reversed is not counted at all
  (planning sees no order of zero). The note page lists every delivery
  of a line with its own date, user and mark; the batch page marks a
  line `teilweise storniert`. Where the existing tests allow it, add a
  test that overlaps a collection and a reversal of one delivery in two
  transactions (threads on the PostgreSQL test database), as the
  existing concurrency tests do, if they do.
- [x] 1.4 Views (`end-product-inventory` "Open deliveries", "Delivery
  list", "Item page"): the open-delivery form page with `?item=`; the
  open-delivery list, its order, columns, `Stornieren` and links; the
  collection form's defaults; the delivery list's link with the count;
  the item page's `Ohne Lieferschein abgeben` (left out without an
  article number) and `offen` in the ledger; sign-in required for the
  forms.
- [x] 1.5 Demo (`lab-demo` "Demo inventory", scenario "Weekly notes"
  and the existing "Notes"): under the `demo_data` marker where the
  existing demo tests live. Revise the existing demo assertions that
  every delivery matches a line of equal count and every assignment
  names a note; one delivery reversed after collection, exactly one
  movement, its containers back in its batch.

## 2. Implementation

- [x] 2.1 `webapp/inventory/bookings.py`: book open deliveries through
  the existing assignment-then-delivery path; collect open deliveries
  into a current note with a locked, conditional claim.
- [x] 2.2 `webapp/inventory/figures.py`, `views/notes.py` (reversal
  state, `note_context`) and `views/batches.py`: count and mark lines by
  all their deliveries.
- [x] 2.3 Forms, views, URLs and templates for the open-delivery form,
  list and collection form; the delivery list's link; the item page's
  link and ledger mark; German translations.
- [x] 2.4 `webapp/demo/`: open deliveries on their days, a weekly Friday
  note from `O` on, weekly historical notes, the reversal after
  collection.

## 3. Close

- [x] 3.1 Area tests green, then CI green on the branch.
- [x] 3.2 Review gate; remediation of accepted findings.
- [x] 3.3 `relay.md`; archive; squash-merge into `develop`.
