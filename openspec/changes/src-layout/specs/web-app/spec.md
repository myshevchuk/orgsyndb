## MODIFIED Requirements

### Requirement: Page shell
Every page but the admin's SHALL link, from `/static/site/`, `tokens.css`, `base.css`, `screen.css` with `media="screen"` and `print.css` with `media="print"`, then `/static/tom-select/tom-select.css`, and then `/static/lab.css`, and load `/static/site/site.js`, then htmx, Stimulus, Tom Select, and then `/static/lab.js`, all but `site.js` with `defer` (Scripts). Every such page holds a skip link to `#main`, a `header.site-header`, exactly one `main` with `id="main"`, a `<meta name="viewport" content="width=device-width, initial-scale=1">` and a `<meta name="color-scheme" content="light dark">`. The header holds the sidebar's toggle, a button `Menü` (`Menu`) whose state `site.js` keeps in the browser's local storage for the host and reports in `aria-expanded`; the site title `OrgSynDB`, linking to `/`; the navigation (Navigation), the header's only `nav`; and the signed-in user's initials and a sign-out button, or a link `Anmelden` (`Sign in`). No page of the application holds a search form in its header. A message confirming a saved change shows above the content. The admin keeps Django's own pages and scripts. Nothing the application serves or renders reads a file outside the application's packages.

#### Scenario: Shell
- **WHEN** a test client requests `/tasks/` signed in as `KL` and once not signed in
- **THEN** both pages link the six stylesheets in that order, hold the skip link, the site title linking to `/`, no `form.site-search` and one `nav`, the first shows `KL` and a sign-out form and the second a link to the sign-in page

#### Scenario: Scripts on every page
- **WHEN** a test client requests the item list, an item's page and `/planning/`
- **THEN** each loads `/static/site/site.js`, and then `/static/htmx/htmx.min.js`, `/static/stimulus/stimulus.umd.js`, `/static/tom-select/tom-select.complete.min.js` and `/static/lab.js`, the last four with `defer`

## REMOVED Requirements

### Requirement: Application project
**Reason**: It fixed where the project's files lie in the repository, which is code organisation, not behaviour of the application.
**Migration**: None; `AGENTS.md` and the README name the layout and the commands that run the tests.
