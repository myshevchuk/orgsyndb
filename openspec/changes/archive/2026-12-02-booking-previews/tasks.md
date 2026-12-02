## 1. Computation

- [x] 1.1 Pure preview lines in `inventory/figures.py` for filling, count correction, withdrawal, transfer and vessel correction, mirroring the bookings' rules (proposal, conversion, rounding, too few, molar-mass message)
- [x] 1.2 Partial cleaning of each form's fields for the preview: valid fields only, no errors

## 2. Views and templates

- [x] 2.1 The five views answer `preview` with the preview alone and render it with the form
- [x] 2.2 A shared preview partial (`#booking-preview`) with the mark and note, levels as classes and text

## 3. Script and styling

- [x] 3.1 `lab.js`: a preview request shared with the delivery rows, triggered on any field change of a form marked for previews; in place, keeping focus and pickers, outside the dialog's save guards
- [x] 3.2 `lab.css`: the preview box (grey, small caps heading, mark), light and dark
- [x] 3.3 German translations

## 4. Tests, documents and check

- [x] 4.1 Tests: the scenarios of Booking previews; pure functions; existing form tests unchanged
- [x] 4.2 README: filling, correction and vessel movement sections
- [x] 4.3 Browser check in Chrome: each form's preview following input, focus kept, dark mode
