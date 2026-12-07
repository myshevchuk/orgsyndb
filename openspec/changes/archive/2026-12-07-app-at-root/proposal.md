## Why

The lab application is the whole site, yet it still lives under `/lab/`,
a prefix left from the time a static site held the root. Caddy redirects
`/` to `/lab/` and answers 404 for everything else. With the static site
gone, the prefix only lengthens every address.

## What Changes

- **BREAKING** The application serves every path from the root: `/` is
  the overview, `/tasks/`, `/inventory/…`, `/procedures/…`,
  `/registry/…`, `/journal/…`, `/accounts/…`, `/admin/`, `/static/`.
  `/lab/` and every path below it answer 404; there is no redirect.
- The session and CSRF cookies take the path `/`, so everyone signs in
  once more after the deployment. The list views and split sizes, kept
  in cookies scoped to each list's path, start from their defaults
  once.
- `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL` and
  `STATIC_URL` lose the prefix.
- The Caddyfile forwards every path to the application and keeps no
  redirect and no 404 of its own.
- Every requirement that names a path under `/lab/` names it from the
  root instead; the requirement "Paths under /lab/" becomes "Paths".
- README and the planning manuals name the new paths; the update
  instructions restart `web` as well, so Caddy loads the new file.
- Encoded paths (`next=%2Flab%2F…`) move with the plain ones.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: paths, cookie path, stylesheet and script paths, navigation
  links, and every path in its requirements.
- `container-deployment`: the Caddyfile forwards every path.
- `end-product-inventory`, `lab-demo`, `lab-journal`, `lab-overview`,
  `lab-registry`, `procedures`, `production-planning`, `task-tracker`:
  the paths their requirements name.

## Impact

- Code: `webapp/orgsyndb_web/urls.py`, `settings.py`,
  `context_processors.py`, templates and views naming paths, `lab.js`,
  the app `urls.py` files, `deploy/docker/Caddyfile`.
- Tests: every test naming a path.
- Documents: `README.md`, `docs/PLANNING.md`, `docs/PLANNING.de.md`,
  `webapp/docs/database-schema.html` where it names a path.
- Deployment: `web` must restart with the new Caddyfile, or it keeps
  redirecting `/` to `/lab/`; existing sessions end; bookmarks to
  `/lab/…` stop working.
- `openspec/STATE.md`: the move is done; the paths it names move.
