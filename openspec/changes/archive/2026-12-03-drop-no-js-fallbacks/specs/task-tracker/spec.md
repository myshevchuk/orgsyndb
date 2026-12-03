## MODIFIED Requirements

### Requirement: Live task list
`/lab/tasks/` SHALL implement live list updates (web-app "Live lists") as a main list (web-app "Main lists"):

- Its filter form (`#filters`) updates `#item-rows` in place with `morph:outerHTML`, each row carrying the stable `id="task-row-<pk>"`. It updates `#task-counts`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#task-counts:morph,#item-head:morph,#item-detail:morph,#filter-selected:morph`. It uses `hx-get="/lab/tasks/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, and scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`). It keeps its `method="get"` and `action="/lab/tasks/"` with no fallback submit button.
- Its column header links update `#item-rows` in place with `hx-sync="#main:replace"`, and out of band `#task-counts:morph,#item-head:morph,#item-detail:morph,#filters:morph`, keeping their `href` fallbacks.
- Its view returns the complete page for plain GET requests and HTMX history restores (`HX-Request: true` with `HX-History-Restore-Request: true`), and varies on `HX-Request` and `HX-History-Restore-Request`. On non-restore HTMX GET responses it sets `HX-Push-Url` to `/lab/tasks/` with cleaned active query parameters:
  - `state`, omitted when `active` (the default) and included otherwise;
  - normalized `person`, `none` or valid uppercase account initials;
  - valid `priority`;
  - trimmed non-empty `q`;
  - `sort` and `dir=desc` as web-app "Main lists" states;
  - the resolved `selected` task number, omitted when the list is empty.
- `/lab/tasks/<number>/detail/` sets `HX-Replace-Url` on HTMX responses to the list URL with the active filters and `selected` naming the task.

#### Scenario: Live filtering and canonical URL on the task list
- **WHEN** a test client requests `/lab/tasks/?state=active&person=kl&priority=bogus&q=+Alpha+`, `/lab/tasks/?state=all&person=none`, `/lab/tasks/?state=running&sort=number`, `/lab/tasks/?state=bogus`, and `/lab/tasks/?q=no-match` with `HX-Request: true`
- **AND** it requests `/lab/tasks/?state=running` once with both `HX-Request: true` and `HX-History-Restore-Request: true`, and once without HTMX headers
- **THEN** all responses return complete page markup (`html`, `#main`, table, filter form) and vary on `HX-Request` and `HX-History-Restore-Request`
- **AND** `#filters` carries `hx-get="/lab/tasks/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`), `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="morph:outerHTML"`, and disjoint `hx-select-oob="#task-counts:morph,#item-head:morph,#item-detail:morph,#filter-selected:morph"`
- **AND** populated `#item-rows` rows carry `id="task-row-<pk>"` and `data-item` with the task's number, the state-filtered response keeps counts across all states in `#task-counts`, and the empty search renders an addressable empty `#item-rows`
- **AND** the five ordinary HTMX responses set `HX-Push-Url` to `/lab/tasks/?person=KL&q=Alpha&selected=<resolved>`, `/lab/tasks/?state=all&person=none&selected=<resolved>`, `/lab/tasks/?state=running&sort=number&selected=<resolved>`, `/lab/tasks/?selected=<resolved>`, and `/lab/tasks/?q=no-match`, while the history-restore and plain GET responses omit `HX-Push-Url`
