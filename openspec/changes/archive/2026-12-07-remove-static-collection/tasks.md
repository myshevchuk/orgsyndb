## 1. Tests

- [x] 1.1 Remove the application's tests of removed behaviour: the
  collection import, manifest, check and ID views, issued IDs, the
  imports page, access tokens, the OpenID provider, the Forgejo
  accounts and configuration, the wake-up, the registry snapshot,
  `registry_load`, `registry_import` with its old-layout fixtures, the
  summary page, and the snapshot's tests in `test_lock.py`
  (keeping those of `lock.hold()` and the locked writes).
- [x] 1.2 Move `tests/test_deploy.py`, `tests/test_backup.py` and
  `tests/test_backup_compose.py` into `webapp/tests/` with the support
  they need, and bring them to container-deployment "Web server and
  Compose file", "Application image" and "Backups".
- [x] 1.3 Replace the language switch by an accepted import
  (`collection_support.accept`) with the setting `ORGSYNDB_LANGUAGE`
  across the suite; replace imported fixtures (`make_import`,
  `import_collection`, `demo_collection`) by procedure, sequence and
  step rows written directly.
- [x] 1.4 Cover web-app "Settings from the environment" (language),
  "Paths under /lab/", "Accounts and sign-in" (no reserved names,
  email addresses), "Interface language", "Page shell", "Navigation"
  and "Main lists"; the navigation tests read no file under `site/`.
- [x] 1.5 Cover lab-demo "Demo data command", "Demo inventory",
  "Language of the demo texts" and "Demo notebooks" with
  `webapp/demo/procedures.json`; lab-registry "Registry pages" and
  lab-journal, task-tracker and lab-overview scenarios with procedures
  and sequences named without links; procedures "Procedure records";
  database-diagram's table and link lists.

## 2. Application

- [x] 2.1 Move `tokens.css`, `base.css`, `screen.css`, `print.css` and
  `site.js` into `webapp/orgsyndb_web/static/site/`, dropping rules and
  script parts whose selectors no template or script of the
  application uses; point `STATICFILES_DIRS` nowhere outside
  `webapp/`.
- [x] 2.2 Define the navigation in `orgsyndb_web` with translated
  labels; make the site title, the toggle, the navigation's label and
  the substance page's copy button label and messages translated
  strings; remove the search form, `site_string`, the
  reading of `hugo.toml` and `i18n/`, and every `/procedures/` and
  `/sequences/` link (`templatetags/lab.py`, registry, journal and task
  templates).
- [x] 2.3 Add `ORGSYNDB_LANGUAGE`; replace
  `CollectionLanguageMiddleware`'s import lookup by the setting.
- [x] 2.4 Remove the collection import: `Import`, `IssuedId`,
  `latest_accepted`, `last_import`, `Procedure.source`,
  `TaskStep.planned_import`, `importing.py`, `issuing.py`, the views,
  URLs, template and `adopt_ids`, and the admin's import columns;
  generate the migrations.
- [x] 2.5 Remove the registry snapshot, `snapshot.json`,
  `registry_load`, `registry_import`, `registry/collection.py` and
  `wake.py`; `hold_covered()` becomes `hold()`, and `LockedWrites`,
  `LockedQuerySet` and `AccountManager` stay; migrate a fresh
  database and one at `develop`'s schema.
- [x] 2.6 Remove `django-oauth-toolkit`, `accounts/oidc.py`,
  `accounts/forge.py`, `forge_client`, `forge_accounts`, the
  reserved-name rules, the email uniqueness, the access tokens and
  their page, and `/lab/summary/` with its styles.
- [x] 2.7 Write the demo's procedures and sequences directly from
  `webapp/demo/procedures.json` (from `manifest.json`, adding each
  procedure's reagents, substance key and amount as written, from
  the demo collection's Reagents tables, and each entry's signature) and its registry from `webapp/demo/registry.json`,
  in the language of `ORGSYNDB_LANGUAGE`.
- [x] 2.8 Regenerate `webapp/docs/database-schema.html` and update
  the translations.

## 3. Deployment and repository

- [x] 3.1 Remove `deploy/forge/`, the builder (`deploy/docker/` but
  the Caddyfile) and `deploy/Caddyfile.example`; rewrite
  `deploy/compose.yaml`, the Caddyfile, `deploy/webapp/Dockerfile`
  with its `.dockerignore`, `deploy/backup/orgsyndb-backup` and
  `deploy/orgsyndb.env.example`.
- [x] 3.2 Remove `site/`, `emacs/`, `tools/`, `templates/`,
  `examples/`, the root `tests/` and `pytest.ini`,
  `docs/AUTHORING*`, `docs/SCHEMA*`, the workflows `program.yml`,
  `emacs.yml` and `demo-site.yml`, and the `.gitignore` entries of the
  removed tools; let `webapp.yml` also run on `deploy/**`.
- [x] 3.3 Bring `AGENTS.md` to one suite and no demo site.

## 4. Documents

- [x] 4.1 Update `README.md` and `docs/DEVELOPMENT.md` (doc writer);
  remove the links of `docs/STYLE.de.md` and `docs/GLOSSARY.de.md` to
  removed documents.
- [x] 4.2 Drop the items of `openspec/STATE.md` this change overtakes.

## 5. Archive

- [x] 5.1 Delete the specs removed with all their requirements, whose
  directories the archive cannot remove, and bring the Purpose lines
  of the modified specs in line.
- [ ] 5.2 The owner checks the lab pages in the browser, signed in
  and not, in both languages.
