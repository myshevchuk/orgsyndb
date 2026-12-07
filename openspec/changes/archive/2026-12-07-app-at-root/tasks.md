## 1. Tests

- [x] 1.1 Rewrite every path under `/lab/`, encoded ones included, in
      the tests to the root; the entry-path test checks `/` answers 200
      and `/summary/`, `/lab`, `/lab/` and `/lab/tasks/` answer 404; the
      navigation test forbids `/help/`, `/collection/` and paths under
      `/lab/`; the cookie test expects
      the path `/`; the Caddyfile test expects one top-level
      `reverse_proxy` and no `redir`, `handle` or `respond`

## 2. Implementation

- [x] 2.1 Root URLs, settings (login, redirects, cookie paths, static
      URL), navigation links
- [x] 2.2 Paths in templates, views, template tags and `lab.js`
- [x] 2.3 Caddyfile forwards every path

## 3. Documents and archive

- [x] 3.1 README, `docs/PLANNING.md`, `docs/PLANNING.de.md` and the
      schema page name the new paths; README's update instructions
      restart `web` and check that `/` shows the overview
- [x] 3.2 Archive; the web-app and lab-overview purposes name the
      root; `openspec/STATE.md` records the move and its paths
