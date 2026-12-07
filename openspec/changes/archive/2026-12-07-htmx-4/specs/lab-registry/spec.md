## MODIFIED Requirements

### Requirement: Live substance list
`/lab/registry/` SHALL implement live list updates (web-app "Live lists") as a main list (web-app "Main lists"):

- Its filter form (`#filters`) updates `#item-rows` in place with `outerMorph`, each row carrying the stable `id="substance-row-<pk>"`. It updates `#substance-count`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph`. It uses `hx-get="/lab/registry/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, and scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`). It keeps its `method="get"` and `action="/lab/registry/"` with no fallback submit button.
- Its column header links update `#item-rows` in place with `hx-sync="#main:replace"`, and out of band `#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filters:outerMorph`, keeping their `href` fallbacks.
- When `group` or `class` holds a non-empty key that names no vocabulary term, the corresponding `<select>` SHALL keep that key as a selected `<option>`, so later live edits to `q` keep the unknown filter until the user explicitly selects `All`.
- Its view returns the complete page for plain GET requests, and varies on `HX-Request`. On HTMX GET responses it sets `HX-Push-Url` to `/lab/registry/` with:
  - trimmed non-empty `q`, `group`, and `class` parameters;
  - `sort` and `dir=desc` as web-app "Main lists" states;
  - the resolved `selected` substance key, omitted when the list is empty.
- `/lab/registry/substances/<key>/detail/` sets `HX-Replace-Url` on HTMX responses to the list URL with the active filters and `selected` naming the substance.

#### Scenario: Live filtering and canonical URL on the substance list
- **WHEN** a test client requests `/lab/registry/?q=+zimt+&group=+final-products+&class=`, `/lab/registry/?group=nope`, `/lab/registry/?group=nope&q=zimt`, `/lab/registry/?group=&q=zimt&sort=formula&dir=desc`, and `/lab/registry/?q=+` with `HX-Request: true`
- **AND** it requests `/lab/registry/?q=zimt` once without HTMX headers
- **THEN** all responses return complete page markup (`html`, `#main`, table, filter form) and vary on `HX-Request`
- **AND** `#filters` carries `hx-get="/lab/registry/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`), `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and disjoint `hx-select-oob="#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph"`
- **AND** populated `#item-rows` rows carry `id="substance-row-<pk>"` and `data-item` with the substance's key
- **AND** `/lab/registry/?group=nope` and `/lab/registry/?group=nope&q=zimt` render an empty `#item-rows` and a `#substance-count` of `0`, and keep `nope` as the selected `<option>` in `select[name="group"]`, whereas `/lab/registry/?group=&q=zimt&sort=formula&dir=desc` lists matching substances
- **AND** the five ordinary HTMX responses set `HX-Push-Url` to `/lab/registry/?q=zimt&group=final-products&selected=<resolved>`, `/lab/registry/?group=nope`, `/lab/registry/?q=zimt&group=nope`, `/lab/registry/?q=zimt&sort=formula&dir=desc&selected=<resolved>`, and `/lab/registry/?selected=<resolved>`, while the plain GET response omits `HX-Push-Url`
