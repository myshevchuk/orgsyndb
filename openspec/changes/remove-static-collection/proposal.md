## Why

The owner decided on 2026-12-02 that procedures move into the lab
application before the beta, and on 2026-12-07 that the static side
goes first, in one change: Forgejo, its push gate and push log are
wired into the builder that builds the site and imports the
collection, and editing procedures in the application while an import
still writes their rows would mean rules for the two that are thrown
away afterwards. The tag `static-collection` marks the last commit with
the static side. Procedures and sequences stay in the database as rows
the demo data writes; the next changes edit and show them in the
application.

## What Changes

- **BREAKING** The Hugo site (`site/`), the Emacs package (`emacs/`),
  the collection tools (`tools/`), the procedure templates
  (`templates/`), the demo collection (`examples/`), the program's own
  suite at the root (`tests/` but the deployment's tests, which move
  into the application's suite, and `pytest.ini`) and the authoring and
  schema references (`docs/AUTHORING*`, `docs/SCHEMA*`) are removed.
  The German style guide and glossary stay: they still apply to the
  text of a procedure.
- **BREAKING** Forgejo, its gate, push log, mirror and pause, the
  builder (`deploy/docker/orgsyndb-deploy` and its image), the
  published releases and PDFs, and the lab's OpenID Connect provider
  (`django-oauth-toolkit`) with the Forgejo accounts are removed. The
  deployment keeps `db`, `app`, `web`, `backup` and `restore`; `web`
  runs Caddy's own image and serves only the application, `/`
  redirecting to `/lab/`; a backup holds the lab's database and the
  settings.
- **BREAKING** The collection import is removed: the manifest, check
  and ID endpoints, imports, issued IDs, `adopt_ids`, the imports page,
  the access tokens, the registry snapshot, its digest lock, the
  builder's wake-up, `/lab/registry/snapshot.json`, `registry_load`,
  `registry_import` and the summary page `/lab/summary/`. A procedure
  and a sequence lose `last_import`, a procedure its `source`, a task
  step its `planned_import`.
- The page shell no longer reads `site/`: the stylesheets and
  `site.js` move into the application, the navigation is defined in
  the application, the site title links `/lab/`, and the search form
  and the menu's group of the collection go until the application
  shows procedures. A procedure or sequence a lab page names shows as
  its ID and title, without a link.
- The interface language comes from the new setting
  `ORGSYNDB_LANGUAGE`, `de` or `en`, German by default, instead of the
  latest accepted import.
- The demo data writes its procedures, authors, scope entries and
  sequences directly from `webapp/demo/procedures.json`, and its
  registry from `webapp/demo/registry.json`.
- Account names lose the rules Forgejo imposed (reserved names,
  case-insensitively unique email addresses).
- The continuous-integration workflows `program.yml`, `emacs.yml` and
  `demo-site.yml` are removed; the lab's workflow also runs on changes
  to `deploy/`. `AGENTS.md`, `README.md`, `docs/DEVELOPMENT.md` and
  `openspec/STATE.md` follow.

## Capabilities

### New Capabilities

- `procedures`: the procedure and sequence records the application
  keeps, taken over from collection-import "Imported rows" without the
  import's fields.

### Modified Capabilities

- `container-deployment`: the builder, its releases and manifests,
  Forgejo, the gate, the push log, the wake-up and the mirror are
  removed; the Compose file, the web server, the application image and
  the backups shrink to the application and its database.
- `web-app`: the OpenID provider, the Forgejo accounts and the access
  tokens are removed; the project, settings, paths, accounts,
  permissions, interface language, page shell, main lists and a new
  navigation requirement follow.
- `lab-demo`: the demo data writes procedures and the registry
  directly, in the configured language.
- `lab-registry`: the snapshot, its loading and the old-layout import
  are removed; the registry pages name procedures and sequences
  without links.
- `lab-overview`: the summary page is removed; the overview's English
  scenario follows the setting.
- `lab-journal`, `task-tracker`, `production-planning`,
  `synthesis-routes`, `end-product-inventory`, `database-diagram`:
  references to imports, the snapshot lock, the static pages and the
  removed specs are dropped or restated.
- Removed with all their requirements, the directories deleted at the
  archive since a delta cannot leave a spec without requirements:
  `build-script`, `collection`, `collection-import`,
  `collection-index`, `compound-fields`, `compound-registry`,
  `emacs-mode`, `general-procedures`, `localization`, `org-export`,
  `print-layout`, `procedure-authors`, `procedure-fields`,
  `procedure-schema`, `procedure-validation`, `reaction-types`,
  `sample-procedures`, `site-build`, `site-catalogue`, `site-help`,
  `site-search`, `site-theme`, `synthesis-sequences`.

## Impact

- Removed: `site/`, `emacs/`, `tools/`, `templates/`, `examples/`,
  `tests/` (but the moved deployment tests), `pytest.ini`,
  `docs/AUTHORING*`, `docs/SCHEMA*`, `deploy/forge/`, `deploy/docker/`
  but its Caddyfile, `deploy/Caddyfile.example`, three workflows, and
  in `webapp/` the import, issuing, OpenID, Forgejo, snapshot, wake-up
  and summary code with their tests.
- Changed: `webapp/` settings, shell, middleware, collection, registry,
  tasks, journal, accounts, demo and their tests; `deploy/compose.yaml`,
  the Caddyfile, `deploy/webapp/Dockerfile`, the backup script and the
  example settings; `AGENTS.md`, `README.md`, `docs/DEVELOPMENT.md`,
  `docs/STYLE.de.md`, `docs/GLOSSARY.de.md`, `openspec/STATE.md`.
- Migrations: generated schema migrations drop the import and
  issued-ID tables and fields. The tables `django-oauth-toolkit` made
  stay in a database that had them; the demo is reseeded.
- A running deployment loses its site, Forgejo and their volumes; the
  owner's test server is redeployed from `main` only when the owner
  moves it.
