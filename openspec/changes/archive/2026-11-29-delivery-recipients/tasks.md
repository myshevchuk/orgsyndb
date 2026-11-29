## 1. Model and bookings

- [x] 1.1 Add `Movement.recipient` and `Movement.own_use` with a check constraint (own use only on a delivery without a note, with an empty recipient); generate the migration
- [x] 1.2 `book_open` takes a recipient or own use; refuses an empty recipient text
- [x] 1.3 `open_deliveries` leaves out own use; a helper gives a delivery's recipient (note's, own use, or entered)
- [x] 1.4 `collect_note` collects the open deliveries of one recipient, gives the note that recipient, and refuses a delivery of another

## 2. Counting

- [x] 2.1 Replace `counted_lines` with counted deliveries: unreversed delivery movements by their date, with recipient and own use, plus lines of unreversed historical notes by their date
- [x] 2.2 Consumption per quarter leaves out own use; own use per quarter; use means drive coverage and the level (`figures_of`, `Consumption`, `ConsumptionBatch`)
- [x] 2.3 Planning orders per item, day and recipient, own use included; rhythm and last delivery from orders
- [x] 2.4 Overview deliveries from counted deliveries without own use, recipient as the delivery's

## 3. Pages and forms

- [x] 3.1 Open-delivery form: recipient text with a `datalist` of earlier recipients and the `Eigener Bedarf` check box, exactly one required
- [x] 3.2 Open-delivery list grouped by recipient, each with its count and `Lieferschein erstellen`; the global collection link removed; reversing a group's last delivery in the dialog removes the group
- [x] 3.3 Collection form for `?recipient=`: recipient fixed, that recipient's deliveries only, redirect to the list when none
- [x] 3.4 Item page: ledger shows `offen` with the recipient, or `Eigener Bedarf`; the quarter table shows own use, in its rendering shared with the consumption form; own use reversible from the ledger
- [x] 3.5 German translations

## 4. Demo data

- [x] 4.1 Recipients on open deliveries chosen per handout (one recipient across a handout's batch splits), own use for whole earlier handouts of two or more items, the seed's collection claiming one recipient's deliveries per note, notes per recipient each Friday, historical notes per recipient and week, numbering by date then recipient; the open delivery on `D` stays to a recipient
- [x] 4.2 Level and planning scenarios hold on every seeding day

## 5. Documents

- [x] 5.1 Regenerate `webapp/docs/database-schema.html`
- [x] 5.2 README demo output line, if counts change
