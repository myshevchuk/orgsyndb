## MODIFIED Requirements

### Requirement: Navigation
The site's pages and the lab application's pages SHALL show one navigation, defined once, in the menu `main` of `site/hugo.toml`, which alone decides its entries, their order, their grouping and the section each link stands for:
- An entry is a link, with a `url`, or a group, a label whose links name it as their `parent`. Its `identifier` is the key of its text among the interface strings (localization "Interface strings"). Entries are ordered by `weight`. A link may list in `params.paths` the paths of its section: every path that begins with one of them lies in that section.
- The navigation is a `nav` whose `aria-label` is the interface string `nav_site`, listing the entries in order: a link as a link with its text, a group as its label followed by a list of its links.
- Every page of a build shows the same navigation, the site's pages and the application's alike, except that a build without the lab application's views (site-build "Hugo configuration") leaves out every link whose `url` begins with `/lab/`, and every group left without links.
- The link whose `url` is the page's own path carries `aria-current="page"`. Otherwise the link whose section the page lies in carries `aria-current="true"`. No other link of the navigation carries `aria-current`.
- On screen, at a given window width, the site title, the search form and the navigation have the same position and size on every page, the site's and the application's alike.

#### Scenario: One navigation from the menu
- **WHEN** a test builds a copy of the test collection in locale `en` with the lab application's views, reads the menu `main` of `site/hugo.toml` and the interface strings, and scans every HTML page under `public/` except those under `public/pagefind/`
- **THEN** each page's header holds one `nav` labelled `Site` that lists the menu's entries in order of weight, each group as its label and a list of its links, each entry with its interface string as text, and each link with its `url`

#### Scenario: A build without the lab
- **WHEN** a test builds a copy of the test collection without the lab application's views and scans its pages
- **THEN** each page's `nav` lists the menu's entries less the links under `/lab/` and the groups left empty, and no `href` in any page's header resolves under `/lab/`

#### Scenario: Current link
- **WHEN** a test scans every page of a theme build
- **THEN** on each page the navigation's link to the page's own path, where there is one, carries `aria-current="page"`; otherwise the link whose section the page lies in, where there is one, carries `aria-current="true"`; and no other link carries `aria-current`

#### Scenario: The shell does not move
- **WHEN** the orchestrator measures the site title, the search form, and the navigation of the home page, `/procedures/`, a procedure page, `/lab/`, `/lab/registry/` and `/lab/tasks/`, signed in and not, in a browser at 1280 and at 500 CSS pixels (manual verification, tasks.md section 3)
- **THEN** at each width each of them has the same position and size on every page
