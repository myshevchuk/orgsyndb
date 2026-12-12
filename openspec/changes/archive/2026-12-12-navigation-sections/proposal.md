## Why

The sidebar groups pages by accident of history rather than by kind of
record. `Wartung` sits among the lab's daily work, `Laborjournale`
among the vocabularies, `Substanzen` among the stock lists although a
substance is reference information, and eight vocabulary links crowd
the sidebar. `Synthese` holds the demand forecast and the task list
under a name that also suits the procedures. The batch and vessel
lists sit under `Laborlager` although they hold end-product batches
too, and an article's page lies in no section at all. The owner
settled a new grouping on 2026-12-12 after a brainstorm, and decided
that specs govern the structure of the application, not its labels,
order or tabs.

## What Changes

- The sidebar groups become:
  - `Labor` (`Lab`): `Übersicht`, `Aufgaben` (today's `Synthese`, now
    with the tabs `Aufträge` and `Bedarf`, landing on `Aufträge`),
    `Laborjournale`, and `Analytik`, a placeholder page saying that
    the section is in preparation.
  - `Bibliothek` (`Library`): `Substanzen`, `Vorschriften`.
  - `Bestand` (`Stock`): `Endprodukte` (now also the article pages),
    `Laborlager` (intermediates and commercial chemicals) and `Chargen`
    (batches and vessels), a new subsection split off `Laborlager`.
  - `Einstellungen` (`Settings`): `Stammdaten`, one link to the
    vocabularies, which show the eight vocabularies as tabs, and
    `Wartung`.
- `Wartung` lists the historical delivery notes, with their dates,
  recipients and rows, and offers a signed-in user the historical
  delivery note form, as before, in a dialog.
- The task list's tab and heading read `Aufträge` (`Orders`), the
  planning list's `Bedarf` (`Demand`). The records keep their names
  until the change that remodels tasks.
- **BREAKING** (specs only): web-app "Navigation" no longer lists the
  entries, their labels, order or paths. It keeps the structure: one
  navigation defined in one place, links grouped into sections, the
  main lists and the other top-level pages reachable from it, and the
  current link marked. "Maintenance page" and "Interface language"
  lose their labels and paths in the same way.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: "Navigation", "Maintenance page" and "Interface language"
  are cut down to structure; the maintenance page lists the
  historical delivery notes.
- `production-planning`: "Planning list" no longer names its heading,
  which becomes `Bedarf`.

## Impact

- `src/orgsyndb_web/context_processors.py` (the groups and sections),
  its locale files, and the tab bands in `src/planning/views.py`,
  `src/inventory/views/common.py` and the vocabulary page in
  `src/registry/`.
- `/maintenance/` (`src/inventory/views/maintenance.py` and its
  template) and a new placeholder page for `Analytik`.
- Tests that assert the old labels, order or marks of the sidebar are
  rewritten to the structural requirement: `src/tests/test_shell.py`,
  `src/tests/navigation_support.py`, `src/tests/test_maintenance_page.py`,
  `src/tests/test_overview.py` and the vocabulary suites
  (`test_recipients_suppliers.py`, `test_storage_places.py`,
  `test_article_categories.py`), among the others that import the
  navigation helper.
- Documents that walk readers through the menu: `README.md`,
  `docs/PLANNING.md`, `docs/PLANNING.de.md`.
- No model, migration or data change.
