## Why

The substance list runs past the right edge of a 1650 px window. Its
`Schlüssel` column shows the URL slug, which the owner sees no use for
in the list (2026-11-28), and `Artikelnr.` repeats what the item and
planning lists show.

## What Changes

- **BREAKING** The substance list drops the columns `Schlüssel` and
  `Artikelnr.` and their sort keys `key` and `article`. Searching by key
  and the substance page's key and article number stay.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `lab-registry`: "Registry pages" lists six columns.
- `web-app`: "Main lists" drops `key` and `article` from the substance
  list's sort keys.

## Impact

- `webapp/registry/views.py`, `registry/templates/registry/list.html`,
  tests of the substance list and the main lists, `README.md`.
