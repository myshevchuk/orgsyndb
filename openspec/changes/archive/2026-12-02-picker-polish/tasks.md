## 1. Pickers

- [x] 1.1 Mark every remaining choice among records searchable (assignee, sequence, notebook owner, inventory group, term parent, filling vessel, correction batch, withdrawal step, transfer target); fixed-value choices stay native
- [x] 1.2 Optional choices keep their labelled empty option choosable

## 2. Look

- [x] 2.1 `lab.css`: pickers and native selects with the inputs' height, padding, font, border, radius and focus ring, light and dark; chips fit the height

## 3. Tests, documents and check

- [x] 3.1 Tests: marked and unmarked choices per form (the existing expectation of an unmarked inventory group reverses), the new-batch form's source and unit unmarked; labelled empty options; no change to what the forms post
- [x] 3.2 README: which choices are searchable (doc writer, if affected)
- [x] 3.3 Browser check in Chrome: new item, new task, substance, filling and transfer forms side by side with inputs, light and dark, focus and one row of chips; on the correction form choose a batch, then the labelled empty option again, and check the native value is empty
