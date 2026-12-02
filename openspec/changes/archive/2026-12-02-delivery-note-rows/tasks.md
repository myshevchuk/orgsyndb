## 1. Rows on demand

- [x] 1.1 `DeliveryRows`: rows named by the posted fields (n < 1000, first 50; none named: row 0; unbound: one, or one per `?item=` item up to 50); refusals still map to their rows
- [x] 1.2 Views: `add_row` shows the form again with one more row, unvalidated, nothing saved; `?item=` prefill builds one row per item
- [x] 1.3 Template: rows from the form, a template row for the script, `Zeile hinzufügen` (absent at 50), `Zeile entfernen` per row while more than one
- [x] 1.4 `lab.js`: add a row from the template (next index, pickers started, item focused); remove a row; keep batch narrowing per row

## 2. Stock after

- [x] 2.1 Pure computation of each row's before, after, level after or too few, and the sum, chained over rows of the same item; historical shows the quantity alone
- [x] 2.2 `preview` answer: the cells and sum alone, nothing saved, no errors; the full form shows them too
- [x] 2.3 `lab.js`: request the preview on a row's change, row added or removed, and `nachgetragen`; swap in place keeping focus and pickers

## 3. Save and add another

- [x] 3.1 `Speichern und weitere` (`again`) on both forms; page answer redirects to the form's path; dialog answer is the fresh form with `lab-saved` (`again`)
- [x] 3.2 `lab.js`: on a save that starts again, refresh the page, keep the dialog open with the new form unchanged, focus its first field
- [x] 3.3 German translations

## 4. Tests, documents and check

- [x] 4.1 Tests: the scenarios of Delivery rows and Form dialogs; existing ten-row expectations updated
- [x] 4.2 README "Book deliveries and correct counts"
- [x] 4.3 Browser check in Chrome: add and remove rows, the stock cells following, save and add another in the dialog, Escape after it
