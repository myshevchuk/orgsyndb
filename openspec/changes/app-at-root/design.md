## Context

`webapp/orgsyndb_web/urls.py` mounts every view under `lab/`; settings
fix the login, redirect, cookie and static paths under `/lab/`; Caddy
redirects `/` and `/lab` to `/lab/`, forwards `/lab/*` and answers 404
for the rest. Paths are written out literally in templates, views,
`lab.js`, the specs (about 550 mentions), the tests (about 1200) and
README.

## Goals / Non-Goals

**Goals:** every path served from the root; the old prefix gone from
code, tests, specs and documents; Caddy reduced to forwarding.

**Non-Goals:** replacing literal paths with `reverse()` or `{% url %}`;
moving `webapp/` (a later plan change); renaming the `lab` CSS, JS and
template-tag files, whose name is the application's, not the path's.

## Decisions

- **Literal rewrite, not reversal.** The paths stay literal strings and
  are rewritten by script (`/lab/` → `/`), then the few prose places
  (the "Paths" requirement, the table-style sentence, the Caddyfile
  requirement) by hand. Switching to `reverse()` throughout would touch
  the same lines and add a design change to a move.
- **No redirect from `/lab/`.** The product has no users before 1.0;
  old addresses answer 404 like any unknown path.
- **Caddy forwards everything.** The application already answers 404
  for paths it does not serve, so Caddy needs neither a redirect nor a
  404 of its own; a single top-level `reverse_proxy` replaces the
  `handle` blocks.
- **Cookie path `/`.** Django's default; cookies set under `/lab/` are
  no longer sent, which signs everyone out once and resets the list
  views and split sizes, which `lab.js` scopes to each list's path.
- **Encoded paths move too.** `next` values carry `%2Flab%2F`; the
  script rewrites them with the plain form.
- **Navigation exclusions.** `/procedures/` and `/sequences/` were the
  static site's addresses and are now the application's lists; the
  navigation requirement forbids instead `/help/`, `/collection/` and
  any path under `/lab/`.

## Risks / Trade-offs

- A path missed by the script keeps pointing under `/lab/` and answers
  404 → after the rewrite, no `/lab/` may remain in code, templates,
  tests, specs or documents except the specs' and tests' statements
  that `/lab/` answers 404.
- Paths built from pieces (`"/lab/" + …`) or matched by prefix in
  JavaScript → found by the same search; the suite exercises them.
