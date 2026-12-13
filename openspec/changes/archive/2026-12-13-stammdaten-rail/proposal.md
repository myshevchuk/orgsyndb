## Why

The master data under Einstellungen spread eight vocabularies over one
row of tabs that clips at desktop width and hides `Artikelkategorien`
altogether. The pages offer no search or filter, put the English label
first on a German site, and hide the edit form behind the label. The
owner chose on 2026-12-13 a vertical list of the vocabularies beside a
full-height table, with a search, two filters and a count of the terms.

## What Changes

- The vocabulary pages move out of lab-registry "Registry pages" into a
  requirement of their own, "Vocabulary pages".
- Every vocabulary page links every vocabulary with its number of
  terms, the current one marked; the tab band of the master data goes.
- **BREAKING** The label in the site's language comes first, the other
  language's label second: `Bezeichnung (DE)` and `Bezeichnung (EN)`
  on a German site, `Label (EN)` and `Label (DE)` on an English one. A
  signed-in user edits a term through a link `Bearbeiten` (`Edit`) in a
  column of its own; the label no longer links.
- The page counts the vocabulary's terms, those in use and those
  unused.
- A search field `q` over both labels and the filters `Nur ungenutzte`
  (`unused=1`) and, for a tree, `Nur Oberbegriffe` (`top=1`) narrow the
  list; a term listed keeps its ancestors in a tree as context. The
  filters update the list in place (web-app "Live lists").
- The terms' table carries `main-table` without being a main list: web-app
  "Main lists" lets the vocabulary pages' table carry it, in tree order,
  with no sorting or selection.
- web-app "Navigation" reaches a vocabulary through the links of its
  section rather than through a tab of a tab band.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `lab-registry`: "Registry pages" loses the vocabulary pages to a new
  requirement "Vocabulary pages", which adds the section links, the
  column order, the edit link, the count, the search and the filters.
- `web-app`: "Main lists" lets the vocabulary table carry `main-table`;
  "Navigation" reaches pages through their section's links.

## Impact

- `src/registry/views.py`, `src/registry/templates/registry/vocabulary.html`,
  a new template for the vocabulary list of the section,
  `src/orgsyndb_web/static/lab.css` and `lab.js` (the
  narrow-screen choice of vocabulary), the German catalogue.
- Tests of the vocabulary pages, the navigation and the table classes.
- No model or migration change.
