## MODIFIED Requirements

### Requirement: Live inventory lists
All eight inventory lists—`/lab/inventory/end-products/`, `/lab/inventory/intermediates/`, `/lab/inventory/chemicals/`, `/lab/inventory/end-products/bulk/`, `/lab/inventory/end-products/articles/`, `/lab/inventory/deliveries/`, `/lab/inventory/batches/`, and `/lab/inventory/vessels/`—SHALL implement live list updates (web-app "Live lists") as main lists (web-app "Main lists"):

- Each list's filter form updates `#item-rows` in place with `outerMorph` and updates its count, `#item-head`, `#item-detail` and `#filter-selected` out of band with disjoint `:outerMorph` selectors. It uses triggers scoped exclusively to its own controls: `submit`; a single `change` clause, `change target:select` when only selects are inside `#filters`, or a `change` trigger limited to the form's select and check box controls when both selects and checkboxes are inside `#filters`; and `search from:#filter-q` / `input delay:200ms from:#filter-q` where present. It synchronizes with split-view row requests on `#main:replace`.
- Each list's column header links update `#item-rows` in place via HTMX with `hx-sync="#main:replace"`, and its count, `#item-head`, `#item-detail` and `#filters` out of band, keeping their `href` fallbacks.
- On `/lab/inventory/end-products/`, the header links (`#item-head`), the stock-status menu links (`#stock-entries`) and the `Reset` link in `#list-summary` use disjoint OOB targets that morph `#filters:outerMorph`, without separately targeting their children `#filter-selected` or `#filter-hidden`, so visible filter controls stay synchronized with the applied response and URL. They keep their `href` / `method="get"` fallbacks.
- Each list's HTMX GET response sets `HX-Push-Url` to its canonical path and cleaned query. On every list the query names `sort` and `dir=desc` as web-app "Main lists" states, and the resolved `selected` (omitted when empty):
  - `/lab/inventory/end-products/`: nonempty `q`, `category`, `stock`, `container`, `place`, and `selected` naming an item ID;
  - `/lab/inventory/intermediates/`: nonempty `q`, `location`, `class`, `flask=1`, `old=1`, `selected` naming a substance key, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/lab/inventory/chemicals/`: nonempty `q`, `location`, `group`, `supplier`, `sealed=1`, `selected` naming a substance key, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/lab/inventory/end-products/bulk/`: trimmed `q`, nonempty `location`, valid `source`, `flask=1`, and `selected` naming a vessel ID;
  - `/lab/inventory/end-products/articles/`: trimmed `q`, nonempty `category`, `unnumbered=1`, and `selected` naming a substance key;
  - `/lab/inventory/deliveries/`: trimmed `q`, numeric `item`, and `selected` naming a note ID;
  - `/lab/inventory/batches/`: trimmed `q`, and `selected` naming a batch ID;
  - `/lab/inventory/vessels/`: valid `kind`, `flask=1`, `empty=1`, and `selected` naming a vessel ID.
- The details endpoints set `HX-Replace-Url` to their list URL with the active filters and `selected` naming the requested record. They are `/lab/inventory/items/<id>/detail/`, `/lab/inventory/intermediates/<key>/`, `/lab/inventory/chemicals/<key>/`, `/lab/inventory/end-products/bulk/<id>/`, `/lab/inventory/end-products/articles/<key>/`, `/lab/inventory/deliveries/<id>/detail/`, `/lab/inventory/batches/<id>/detail/`, and `/lab/inventory/vessels/<id>/detail/`. The intermediate and commercial chemical lists' substance endpoints also name the substance's first lot, and their lot endpoints, `/lab/inventory/intermediates/<key>/lots/<id>/` and `/lab/inventory/chemicals/<key>/lots/<id>/`, name `selected` and `lot` ("Lists by substance").

#### Scenario: Live filtering on category lists
- **WHEN** a test client requests `/lab/inventory/intermediates/?location=shelf-1&sealed=1&selected=missing`, `/lab/inventory/intermediates/?location=nowhere`, and `/lab/inventory/chemicals/?sealed=1&flask=1` with `HX-Request: true`
- **THEN** each page's filter form carries `hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers, `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and `hx-select-oob` naming `#category-count:outerMorph`, `#item-head:outerMorph`, `#item-detail:outerMorph`, and `#filter-selected:outerMorph`
- **AND** the first sets `HX-Push-Url` to `/lab/inventory/intermediates/?location=shelf-1&selected=<resolved>&lot=<resolved>`, dropping `sealed`; the second to `/lab/inventory/intermediates/?location=nowhere` with no `selected`; and the third to `/lab/inventory/chemicals/?sealed=1&selected=<resolved>&lot=<resolved>`, dropping `flask`

#### Scenario: Live filtering, sorting, stock status, and reset on the item list
- **WHEN** a test client requests `/lab/inventory/end-products/?category=esters&stock=bogus&sort=stock&dir=desc&q=` with `HX-Request: true`
- **THEN** `#filters`, the `#item-head` sort links, the `#stock-entries` links, and the `#list-summary` reset link carry HTMX live attributes targeting `#item-rows` with `outerMorph` and `hx-sync="#main:replace"`, and `#filters` triggers on a change of its `container` and `place` selects
- **AND** the sort, stock, and Reset links' `hx-select-oob` morph `#filters:outerMorph` without overlapping `#filter-selected` or `#filter-hidden`, and `HX-Push-Url` equals `/lab/inventory/end-products/?category=esters&sort=stock&dir=desc&selected=<resolved>`

#### Scenario: Live filtering on bulk, article, delivery, batch, and vessel lists
- **WHEN** a test client requests `/lab/inventory/end-products/bulk/?flask=1&source=bogus&q=+CH+`, `/lab/inventory/deliveries/?q=+LS+&item=abc`, `/lab/inventory/batches/?q=+B-1+&sort=bogus`, `/lab/inventory/vessels/?kind=bogus&empty=1&sort=amount`, and `/lab/inventory/end-products/articles/?q=+zimt+&category=&unnumbered=1` with `HX-Request: true`
- **THEN** each list's filter form carries scoped HTMX live attributes targeting `#item-rows` with `outerMorph`, `hx-sync="#main:replace"`, and `:outerMorph` OOB targets for its count, `#item-head`, `#item-detail` and `#filter-selected`
- **AND** their `HX-Push-Url` headers drop invalid values, trim `q`, resolve `selected`, drop the batch list's unknown `sort`, keep the vessel list's `sort=amount`, and drop the article list's empty `category`

#### Scenario: Inventory details endpoints replace the list URL
- **WHEN** a test client requests these with `HX-Request: true`:
  - `/lab/inventory/items/<id>/detail/` with `HX-Current-URL: http://testserver/lab/inventory/end-products/?category=esters&selected=999`;
  - `/lab/inventory/intermediates/<key>/?location=shelf-1`;
  - `/lab/inventory/items/<id>/detail/` with a foreign-host `HX-Current-URL`;
  - `/lab/inventory/batches/<id>/detail/` with `HX-Current-URL: http://testserver/lab/inventory/batches/?q=KL&sort=yield`;
  - `/lab/inventory/end-products/articles/<key>/` with `HX-Current-URL: http://testserver/lab/inventory/end-products/articles/?unnumbered=1&selected=nope`
- **THEN** the first sets `HX-Replace-Url` to `/lab/inventory/end-products/?category=esters&selected=<id>`, the second to `/lab/inventory/intermediates/?location=shelf-1&selected=<key>&lot=<first>`, the third to `/lab/inventory/end-products/?selected=<id>`, the fourth to `/lab/inventory/batches/?q=KL&sort=yield&selected=<id>`, and the fifth to `/lab/inventory/end-products/articles/?unnumbered=1&selected=<key>`
- **AND** all five return only `#item-detail`
