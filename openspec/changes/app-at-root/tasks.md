## 1. Tests

- [ ] 1.1 Rewrite every path under `/lab/` in the tests to the root;
      the entry-path test checks `/` answers 200 and `/summary/`,
      `/lab/` and `/lab/tasks/` answer 404; the cookie test expects
      the path `/`; the Caddyfile test expects one top-level
      `reverse_proxy` and no `redir`, `handle` or `respond`

## 2. Implementation

- [ ] 2.1 Root URLs, settings (login, redirects, cookie paths, static
      URL), navigation links
- [ ] 2.2 Paths in templates, views, template tags and `lab.js`
- [ ] 2.3 Caddyfile forwards every path

## 3. Documents and archive

- [ ] 3.1 README, `docs/PLANNING.md`, `docs/PLANNING.de.md` and the
      schema page name the new paths
- [ ] 3.2 Archive; the web-app purpose names the root
