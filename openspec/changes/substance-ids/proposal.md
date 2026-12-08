## Why

A substance is known by a human-typed key such as `cinnamic-acid`, left
over from the static collection, whose files were named by it. The
collection is gone: procedures link substances by their database ID
(`[](substance:17)`), and the key is one more thing to invent, to keep
in the pattern and to keep unique. The owner decided on 2026-12-07 that
the registry drops its keys for plain IDs and the shown name, and on
2026-12-08 how: substances first, vocabulary terms in a second change;
no field of a substance need be unique, but a form warns of a likely
duplicate; and the demo data becomes Python.

## What Changes

- **BREAKING** A substance has no `key`. It is known by its ID, the
  number the database gives it, in every path, query parameter, form
  value, list selection and script hook that named the key:
  `/registry/substances/<id>/` and its `detail/`, `edit/` and
  `structure.svg`; `/inventory/articles/<id>/` and its `edit/` and
  `number/`; `/inventory/intermediates/<id>/`, `/inventory/chemicals/<id>/`
  and their lots; `/inventory/end-products/articles/<id>/`;
  `?substance=`, `?article=`, `?selected=`, `data-item`, `lab-saved`.
  A path whose ID is not a number answers 404.
- **BREAKING** The CAS number is no longer unique. A substance form
  that would save a substance sharing a name, a CAS number or a formula
  with another shows `Mögliche Dublette`, lists those substances and
  saves only once `Trotzdem speichern` is checked. An edit warns only
  of what it changes.
- The ID shows on the substance's page and details and in every
  substance choice (`<name> · <article number> · ID <id>`), so that a
  procedure's writer can link the substance.
- Searches no longer match a key; lists that ordered substances by key
  order them by shown name and then ID.
- The route tree's substrate tables carry `substance`, the ID, in place
  of `compound`, the key.
- **BREAKING** `demo/registry.json` and `demo/procedures.json` become
  the Python modules `demo/registry.py` and `demo/procedures.py`, whose
  rows refer to each other as Python objects, as `demo/data.py` does.
  The unused `demo/substances/` directory goes.
- Vocabulary terms keep their keys in this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `lab-registry`: substances lose the key and gain the shown ID;
  duplicate warnings replace the CAS uniqueness; paths take the ID.
- `web-app`: substance links, choices, back links and main lists name
  substances and articles by ID.
- `end-product-inventory`: article, intermediate and chemical paths,
  choices, searches and selections by ID.
- `procedures`, `task-tracker`, `production-planning`: searches without
  the key; task links by ID.
- `synthesis-routes`: substrate tables carry the substance's ID.
- `lab-demo`: the demo registry and procedures come from Python modules.

## Impact

- Models and migrations: `registry.Substance` loses `key` and the CAS
  constraint; generated migrations only, the demo reseeded
  (`demo_data --replace`).
- Code: `registry`, `inventory`, `tasks`, `planning`, `collection`,
  `overview`, `journal`, `orgsyndb_web` (template tags, dialogs,
  `lab.js`), `demo`.
- Tests: most test modules name demo substances by key and change.
- Documents: `README.md`, `docs/PLANNING.md`, the generated
  `docs/database-schema.html`.
- Deployment: none beyond the usual migrate; existing databases are
  reseeded, as before 1.0.
