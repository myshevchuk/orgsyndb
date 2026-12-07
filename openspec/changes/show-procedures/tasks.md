## 1. Tests

- [ ] 1.1 Tests for the procedure list: columns, order, counts,
  filters, search, unknown values, live updates and canonical
  address, view cookie, sign-in link, `Neue Vorschrift` from the list
  leading to the new page (procedures "Procedure list", web-app
  "Main lists", "Form dialogs")
- [ ] 1.2 Tests for the procedure details endpoint: fragment,
  `HX-Replace-Url`, redirect with `state=withdrawn`, 405, 404
  (procedures "Procedure details", "Procedure list")
- [ ] 1.3 Tests for the sequence list and its details (procedures
  "Sequence list")
- [ ] 1.4 Tests for the links and the mark on the substance page,
  task page, task details, task forms' withdrawn entry and lab
  notebook page (lab-registry, task-tracker, lab-journal deltas);
  update the existing tests that read the old list page or the old
  mark
- [ ] 1.5 Browser tests (`-m browser`): the procedure and draft pages
  in print media and an A4 PDF, the history widget left off paper
  (procedures "Procedure pages", web-app "Widgets"); selecting a row
  loads its details on both lists

## 2. Lists and links

- [ ] 2.1 Procedure list view, filters, counts, template and URL,
  on the main-list helpers
- [ ] 2.2 Procedure details endpoint and template
- [ ] 2.3 Sequence list view, details endpoint, templates and URLs
- [ ] 2.4 Column widths in `lab.css` (`--cols`) so both lists fit a
  1650 px window
- [ ] 2.5 Print rules for the procedure page; `(Entwurf)` after a
  draft revision of a procedure that is not a draft
- [ ] 2.6 `Neue Vorschrift` and `Neuer Syntheseweg` lead to the new
  page when posted from a list's dialog
- [ ] 2.7 Links and the mark `zurückgezogen` on the substance page,
  route tree, task page, task details and notebook page
- [ ] 2.8 German translations, compiled

## 3. Documents and archive

- [ ] 3.1 README: the procedure and sequence lists, printing, links
- [ ] 3.2 Archive; owner's check in the browser
