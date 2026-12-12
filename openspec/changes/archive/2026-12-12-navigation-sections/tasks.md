## 1. Tests

- [x] 1.1 Rewrite the navigation tests to the structural requirement: one `nav` per linked page answering 200; reachability through the links and their pages' tab bands against an independent list of required destinations; section membership counted from the navigation's definition independently of the marking, then the mark checked; the current-link rule; drop the copied menu table in `src/tests/navigation_support.py`, assertions of labels or order, and update every test importing it
- [x] 1.2 Language scenarios read the group labels from the navigation's own data in each language
- [x] 1.3 Maintenance page tests: lists every historical note of the demo data newest first, linked, the reversed copy marked, no current note; form link for a signed-in user only; a note saved through the form is listed afterwards, also when the list was empty

## 2. Sidebar

- [x] 2.1 Regroup `GROUPS` in `src/orgsyndb_web/context_processors.py` as design decision 1, with the article pages in `Endprodukte` and `Chargen` as its own link
- [x] 2.2 German and English translations of the new labels (`Bibliothek`, `Einstellungen`, `Aufgaben`, `Chargen`, `Analytik`, `Stammdaten`)

## 3. Tab bands

- [x] 3.1 `Aufgaben` band: `Aufträge | Bedarf`, task list heading `Aufträge`, planning list heading `Bedarf`
- [x] 3.2 Split `lab_stock()` into `Laborlager` (`Zwischenprodukte | Handelschemikalien`) and `Chargen` (`Chargen | Gefäße`), and use the new band on the batch and vessel lists
- [x] 3.3 `Stammdaten` band on the vocabulary pages: eight tabs with term counts in the design's order, `Neuer Begriff` as the band's action

## 4. Pages

- [x] 4.1 `/maintenance/` lists the historical delivery notes with the form action for signed-in users; the list sits in a refresh region present also when empty, so a saved note refreshes it
- [x] 4.2 `/analytics/` placeholder page with heading and one sentence, in both languages

## 5. Check

- [x] 5.1 Area tests: `src/tests/test_shell.py`, `src/tests/test_maintenance_page.py`, the registry, planning, task and inventory list tests the bands touch, and `src/tests/test_main_lists.py`
- [x] 5.2 Update the menu walk-throughs in `README.md`, `docs/PLANNING.md` and `docs/PLANNING.de.md`
- [ ] 5.3 Browser check of the sidebar, the bands and the dialogs by the owner
