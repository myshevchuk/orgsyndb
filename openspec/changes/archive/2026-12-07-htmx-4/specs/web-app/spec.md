## MODIFIED Requirements

### Requirement: Page shell
Every page but the admin's, the authorization endpoint's error page and the summary's SHALL link, from `/lab/static/site/`, the site's own `tokens.css`, `base.css`, `screen.css` with `media="screen"` and `print.css` with `media="print"`, all collected from `site/assets/css/` of the same checkout, then `/lab/static/tom-select/tom-select.css`, and then `/lab/static/lab.css`, and load htmx, Stimulus, Tom Select, and then `/lab/static/lab.js`, all with `defer` (Scripts). Its `header.site-header` holds the site's shell, read from `site/hugo.toml` and `site/i18n/` of the same checkout: the site title linking to `/`; the site's search form as the site's pages other than the catalogues have it (site-theme "Page shell"); and the navigation, with every entry of the menu, those under `/lab/` included (site-theme "Navigation"). The header also shows the signed-in user's initials and a sign-out button, or a link `Anmelden` (`Sign in`). A message confirming a saved change shows above the content. The admin keeps Django's own pages and scripts, and the authorization endpoint (OpenID provider) answers a request it refuses with the OAuth toolkit's own error page. The summary, `/lab/summary/`, links the same six stylesheets, but no header, navigation or message; its `base` element sends its links to the top window, and it answers with `X-Frame-Options: SAMEORIGIN`, so that a page of the same host may frame it.

#### Scenario: Shell
- **WHEN** a test client requests `/lab/tasks/` signed in as `KL` and once not signed in
- **THEN** both pages link the six stylesheets in that order, hold the site title, the site's search form and the navigation as site-theme "Navigation" states them for a build with the lab application's views, the first shows `KL` and a sign-out form and the second a link to the sign-in page

#### Scenario: Current link on the application's pages
- **WHEN** a test client requests every page of the application that the menu links, and a page inside the section of each
- **THEN** each page's navigation marks its links as site-theme "Navigation" states

#### Scenario: A summary to frame
- **WHEN** a test client requests `/lab/summary/` and `/lab/tasks/`
- **THEN** the first links the six stylesheets, has a `base` with `target="_top"` and no `header` element, and answers with `X-Frame-Options: SAMEORIGIN`; the second answers with `X-Frame-Options: DENY`

#### Scenario: Scripts on every page
- **WHEN** a test client requests the item list, an item's page and `/lab/planning/`
- **THEN** each loads `/lab/static/htmx/htmx.min.js`, `/lab/static/stimulus/stimulus.umd.js`, and then `/lab/static/lab.js`, all with `defer`

### Requirement: Scripts
Every page of the application but the admin's SHALL take its scripts from the application's own static files, served under `/lab/static/`. A library is kept in the repository at a fixed version, beside its licence; the application includes htmx, Stimulus and Tom Select so, Tom Select with its stylesheet. No `script` element holds code, and no element carries an attribute that holds code: no attribute name begins with `on`, `hx-on` or `data-hx-on`, and htmx evaluates no code it finds in an attribute: a `js:` or `javascript:` value, or a condition in an event filter, of an htmx attribute runs nothing. A page may load parts of other pages into itself; whatever it loads, the server also shows in a complete page at a URL of its own, so that a link or a reload shows it.

#### Scenario: Scripts from the application's files
- **WHEN** a test client requests every page of the application that the menu links, a task's page and its edit form, signed in as `KL`, and the sign-in page, not signed in
- **THEN** every `script` element of each page has a `src` beginning with `/lab/static/` and no text, no element carries an attribute whose name begins with `on`, `hx-on` or `data-hx-on`

#### Scenario: htmx kept with its licence
- **WHEN** a test looks up htmx among the application's static files
- **THEN** it finds `htmx/htmx.min.js` and the licence beside it

#### Scenario: Stimulus kept with its licence
- **WHEN** a test looks up Stimulus among the application's static files
- **THEN** it finds `stimulus/stimulus.umd.js` and the licence beside it

#### Scenario: Tom Select kept with its licence
- **WHEN** a test looks up Tom Select among the application's static files
- **THEN** it finds `tom-select/tom-select.complete.min.js`, its stylesheet `tom-select/tom-select.css` and the licence beside them, and every page with a form that has a searchable choice loads both from `/lab/static/`

#### Scenario: htmx runs no code from an attribute
- **WHEN** a lab page in a browser gets three elements with `hx-get`: one without code, one whose `hx-vals` holds `js:` code, and one whose trigger has an event filter whose condition is code, each code setting a property of `window`, and each is triggered
- **THEN** the first sends its request, and neither property is set

### Requirement: Live lists
A list page whose spec opts into live updates SHALL keep its filter form as a GET form with its canonical `action` and no fallback submit button, and wire that form with HTMX (`hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers bound only to the list's own controls with at most one `change` clause per form, `hx-target`, `hx-select`, `hx-swap="outerMorph"`, and disjoint `hx-select-oob` entries using `:outerMorph` for dependent counts, details, and hidden filter state) so changing filters or typing in a search field updates the list in place without a full-page reload. All live controls and split-view row detail requests on the page SHALL share `hx-sync="#main:replace"` so the latest user action aborts any in-flight request, any pending debounced search trigger older than a newer `#main:replace` action SHALL be cancelled before aborting that newer action, and modified or non-primary clicks on live `a[href][hx-get]` links SHALL fall through to native browser navigation. The page shell's `meta` `htmx-config` SHALL set `history` to `"reload"` so browser Back and Forward reload the full page cleanly. Every live list view SHALL return the complete page for plain GET requests, vary on `HX-Request`, and answer HTMX requests with `HX-Push-Url` set to the canonical list URL reflecting the cleaned active filters and, on a split-view list, the resolved `selected` parameter (omitted when the list is empty). A split-view detail endpoint SHALL continue returning only its pane's fragment for HTMX requests, `#item-detail` or, for a nested level, that level's own pane, and redirecting non-HTMX requests, and SHALL set `HX-Replace-Url` on HTMX responses to the list URL carrying the active filter query from a same-host `HX-Current-URL` (falling back to the request query where the endpoint carries filters, else none) with `selected` naming the requested record, or for a nested level `selected` naming the outer record and the level's own parameter naming the requested one, varying on `HX-Request` and `HX-Current-URL`.

#### Scenario: Live list filter request
- **WHEN** a test client requests a live list with `HX-Request: true` and active filter parameters, and once without HTMX headers
- **THEN** both answer 200 with the complete list markup and carry `HX-Request` in `Vary`, only the first carries `HX-Push-Url` set to the canonical URL, the form keeps `method="get"` and its `action` with no fallback submit button, and `meta` `htmx-config` sets `history` to `"reload"`

#### Scenario: Split-view detail response sets HX-Replace-Url
- **WHEN** a test client requests a split-view detail endpoint with `HX-Request: true` and a same-host `HX-Current-URL` carrying active filters, and once with a foreign-host `HX-Current-URL`
- **THEN** both answer 200 with only the single element of the endpoint's pane, `#item-detail` for an outer record, and vary on `HX-Request` and `HX-Current-URL`, the first sets `HX-Replace-Url` to the list URL keeping the active filters with `selected` updated to the requested record, and the second ignores the foreign host's query
