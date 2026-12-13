## 1. Views

- [ ] 1.1 Define the rail's groups beside `VOCABULARIES` and pass the
      grouped vocabularies, each with URL, label, count and current
      mark, to the page in place of `vocabulary_section`.
- [ ] 1.2 Read `q`, `unused` and `top`, clean them, and list the
      matches with their ancestors as context; count terms, used and
      unused for the whole vocabulary.
- [ ] 1.3 Answer HTMX requests as a live list (`Vary`, `HX-Push-Url`).

## 2. Templates and styles

- [ ] 2.1 Rewrite `registry/vocabulary.html`: lab frame, band with
      heading, summary, `Neuer Begriff` and the filter form; the rail
      and the narrow-screen select; `table.main-table` with
      `colgroup`, the new columns and the `Bearbeiten` column; keep one
      refresh region over counts, summary and rows.
- [ ] 2.2 Styles in `lab.css` for the rail, the select, the tree
      connector, context rows and the muted zero.
- [ ] 2.3 The narrow-screen disclosure of the same links, no script.
- [ ] 2.4 German translations for the new strings.

## 3. Tests and checks

- [ ] 3.1 Tests of "Vocabulary pages", "Navigation" and "Two table
      classes" pass, with `test_main_lists.py`, `test_inventory_table.py`,
      `test_widgets_print.py` and the list browser tests.
- [ ] 3.2 Browser tests: typing then ticking a filter updates the list
      in place; a search that finds nothing and then one that does;
      Back restores the filters; a term saved in a dialog with filters
      in force updates the counts and rows; at a narrow width the
      disclosure opens onto the links.
- [ ] 3.3 Owner's browser check of the vocabulary pages, desktop and
      narrow.
