## ADDED Requirements
### Requirement: Article list
`/lab/inventory/end-products/articles/` SHALL list every article, with the columns `Artikelnr.`, `Name`, `Kategorie`, `Eingeführt` and `Erste Lieferung` (`Article no.`, `Name`, `Category`, `Introduced`, `First delivery`): the article number, empty for an article without one; the article's name, linking to the article's page (Article page); its category, `–` when it has none; the day it was introduced, `–` when it has none; and the day of its first delivery, `–` when it has none. The first delivery is the earliest of the deliveries and lines of historical notes of its items that count as consumption (Consumption): a delivery that is neither reversed nor for own use, dated the day it was made whether a delivery note names it or not, or a line of a historical note that is not reversed, dated by its note. The day it was introduced is the earliest of the `stocked_on` of its items (Items) and its first delivery. Its default order is by `Artikelnr.` ascending: by article number, articles without one last, then by name regardless of case; every column sorts (web-app "Main lists").

GET parameters select the articles listed and keep their values: `q` those in whose article number, or in whose substance's key, name or German name, the text is found regardless of case; `category` those of that category, the page offering each category in use; and `unnumbered=1` (`Ohne Artikelnr.`, `Without article no.`) those without an article number. The list shows its articles in the views `Tabelle` and `Details`, remembered in the cookie `article-list-view`, with one article selected by `selected=<key>`, the key of its substance. The details view shows, with the table, the selected article under its heading (Article page), with a link to the article's page and its parts `Artikeldaten` (`Article data`), `Gebinde`, `Prognose`, `Bulk` and `Aufgaben` as the article's page shows them, its change history left to the page. Its details endpoint is `/lab/inventory/end-products/articles/<key>/`; a key that names no article answers 404. A signed-in user sees the link `Neues Gebinde` (`New item`) to the new-item form, and, in the details of an article without an article number, `Artikelnr. eintragen` (`Enter article number`), which opens the article number form (Inventory forms) in a dialog over the list (web-app "Form dialogs"). The list needs no sign-in.

#### Scenario: Articles and their dates
- **WHEN** the article `CH-0012` of `cinnamic-acid`, German name `(E)-Zimtsäure`, of the category `Ester`, has an item A with the `stocked_on` 2021-01-10, delivered on a note of 2021-02-03, and an item B with the `stocked_on` 2026-11-04, delivered on a historical note of 2019-06-01; the article of `new-compound-9` `Neuverbindung 9` has no number, no category, one item without `stocked_on` and no delivery; and a test client requests the article list
- **THEN** it lists `CH-0012` first, with `(E)-Zimtsäure`, `Ester`, `01.06.2019` as introduced and `01.06.2019` as first delivery, and then `Neuverbindung 9` with an empty `Artikelnr.` and `–` for its category and both days, its name linking to `/lab/inventory/articles/new-compound-9/`

#### Scenario: Deliveries that do not count
- **WHEN** an article's item has a historical note of 2026-01-05 that is reversed, a delivery on a note of 2026-02-01 that is reversed, a delivery for own use of 2026-03-01, an open delivery of 2026-04-02 later collected on a note of 2026-04-10, and the `stocked_on` 2026-05-01
- **THEN** the article list shows `02.04.2026` as its first delivery and as the day it was introduced

#### Scenario: Articles without a number
- **WHEN** the database holds the articles `CH-0012` of `cinnamic-acid`, German name `(E)-Zimtsäure`, and `Neuverbindung 9`, without a number, and a test client requests the article list with `unnumbered=1`, and with `q=zimt`
- **THEN** the first lists `Neuverbindung 9` alone and the second `CH-0012` alone

#### Scenario: Details of an article
- **WHEN** a signed-in user requests the article list with `selected=new-compound-9`, the article of `Neuverbindung 9` having no number and one item of 10 mg
- **THEN** the details are headed `Neuverbindung 9`, link to `/lab/inventory/articles/new-compound-9/`, list the item of 10 mg under `Gebinde`, and offer `Artikelnr. eintragen` opening `/lab/inventory/articles/new-compound-9/number/` in a dialog; a visitor's details offer no `Artikelnr. eintragen`

## MODIFIED Requirements
### Requirement: End product layers
The item list, the bulk list, the article list and the delivery list SHALL be the four layers of the end products, `Gebinde` (`Containers`), `Bulk` (`Bulk`), `Artikel` (`Articles`) and `Lieferungen` (`Deliveries`), in this order: each has the heading `Endprodukte` (`End products`) and offers the four layers as links, to `/lab/inventory/end-products/`, `/lab/inventory/end-products/bulk/`, `/lab/inventory/end-products/articles/` and `/lab/inventory/deliveries/`, each with its count, the number of all items, of the vessels the bulk list lists without filters, of all articles and of all delivery notes, and marks its own as current.

#### Scenario: Four layers
- **WHEN** the database holds 2 items of one article, one open vessel of their substance and 3 delivery notes, and a test client requests the bulk list and the article list
- **THEN** each is headed `Endprodukte` and offers `Gebinde` with 2, `Bulk` with 1, `Artikel` with 1 and `Lieferungen` with 3, in this order, the first marking `Bulk` and the second `Artikel` as current

### Requirement: Live inventory lists
All eight inventory lists—`/lab/inventory/end-products/`, `/lab/inventory/intermediates/`, `/lab/inventory/chemicals/`, `/lab/inventory/end-products/bulk/`, `/lab/inventory/end-products/articles/`, `/lab/inventory/deliveries/`, `/lab/inventory/batches/`, and `/lab/inventory/vessels/`—SHALL implement live list updates (web-app "Live lists") as main lists (web-app "Main lists"):

- Each list's filter form updates `#item-rows` in place with `morph:outerHTML` and updates its count, `#item-head`, `#item-detail` and `#filter-selected` out of band with disjoint `:morph` selectors. It uses triggers scoped exclusively to its own controls: `submit`; a single `change` clause, `change target:select` when only selects are inside `#filters`, or `change target:(select, input[type=checkbox])` when both selects and checkboxes are inside `#filters`; and `search from:#filter-q` / `input delay:200ms from:#filter-q` where present. It synchronizes with split-view row requests on `#main:replace`.
- Each list's column header links update `#item-rows` in place via HTMX with `hx-sync="#main:replace"`, and its count, `#item-head`, `#item-detail` and `#filters` out of band, keeping their `href` fallbacks.
- On `/lab/inventory/end-products/`, the header links (`#item-head`), the stock-status menu links (`#stock-entries`) and the `Reset` link in `#list-summary` use disjoint OOB targets that morph `#filters:morph`, without separately targeting their children `#filter-selected` or `#filter-hidden`, so visible filter controls stay synchronized with the applied response and URL. They keep their `href` / `method="get"` fallbacks.
- Each list's non-restore HTMX GET response sets `HX-Push-Url` to its canonical path and cleaned query. On every list the query names `sort` and `dir=desc` as web-app "Main lists" states, and the resolved `selected` (omitted when empty):
  - `/lab/inventory/end-products/`: nonempty `q`, `category`, `stock`, `container`, `compartment`, and `selected` naming an item ID;
  - `/lab/inventory/intermediates/`: nonempty `q`, `location`, `class`, `flask=1`, `old=1`, `selected` naming a substance key, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/lab/inventory/chemicals/`: nonempty `q`, `location`, `group`, `supplier`, `sealed=1`, `selected` naming a substance key, and `lot` naming the resolved lot ("Lists by substance"), each omitted when there is none;
  - `/lab/inventory/end-products/bulk/`: trimmed `q`, trimmed `location`, valid `source`, `flask=1`, and `selected` naming a vessel ID;
  - `/lab/inventory/end-products/articles/`: trimmed `q`, nonempty `category`, `unnumbered=1`, and `selected` naming a substance key;
  - `/lab/inventory/deliveries/`: trimmed `q`, numeric `item`, and `selected` naming a note ID;
  - `/lab/inventory/batches/`: trimmed `q`, and `selected` naming a batch ID;
  - `/lab/inventory/vessels/`: valid `kind`, `empty=1`, and `selected` naming a vessel ID.
- The details endpoints set `HX-Replace-Url` to their list URL with the active filters and `selected` naming the requested record. They are `/lab/inventory/items/<id>/detail/`, `/lab/inventory/intermediates/<key>/`, `/lab/inventory/chemicals/<key>/`, `/lab/inventory/end-products/bulk/<id>/`, `/lab/inventory/end-products/articles/<key>/`, `/lab/inventory/deliveries/<id>/detail/`, `/lab/inventory/batches/<id>/detail/`, and `/lab/inventory/vessels/<id>/detail/`. The intermediate and commercial chemical lists' substance endpoints also name the substance's first lot, and their lot endpoints, `/lab/inventory/intermediates/<key>/lots/<id>/` and `/lab/inventory/chemicals/<key>/lots/<id>/`, name `selected` and `lot` ("Lists by substance").

#### Scenario: Live filtering on category lists
- **WHEN** a test client requests `/lab/inventory/intermediates/?location=Regal+1&sealed=1&selected=missing`, `/lab/inventory/intermediates/?location=nowhere`, and `/lab/inventory/chemicals/?sealed=1&flask=1` with `HX-Request: true`
- **THEN** each page's filter form carries `hx-get`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers, `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="morph:outerHTML"`, and `hx-select-oob` naming `#category-count:morph`, `#item-head:morph`, `#item-detail:morph`, and `#filter-selected:morph`
- **AND** the first sets `HX-Push-Url` to `/lab/inventory/intermediates/?location=Regal+1&selected=<resolved>&lot=<resolved>`, dropping `sealed`; the second to `/lab/inventory/intermediates/?location=nowhere` with no `selected`; and the third to `/lab/inventory/chemicals/?sealed=1&selected=<resolved>&lot=<resolved>`, dropping `flask`

#### Scenario: Live filtering, sorting, stock status, and reset on the item list
- **WHEN** a test client requests `/lab/inventory/end-products/?category=Ester&stock=bogus&sort=stock&dir=desc&q=` with `HX-Request: true`
- **THEN** `#filters`, the `#item-head` sort links, the `#stock-entries` links, and the `#list-summary` reset link carry HTMX live attributes targeting `#item-rows` with `morph:outerHTML` and `hx-sync="#main:replace"`, and `#filters` triggers on a change of its `container` and `compartment` selects
- **AND** the sort, stock, and Reset links' `hx-select-oob` morph `#filters:morph` without overlapping `#filter-selected` or `#filter-hidden`, and `HX-Push-Url` equals `/lab/inventory/end-products/?category=Ester&sort=stock&dir=desc&selected=<resolved>`

#### Scenario: Live filtering on bulk, article, delivery, batch, and vessel lists
- **WHEN** a test client requests `/lab/inventory/end-products/bulk/?flask=1&source=bogus&q=+CH+`, `/lab/inventory/deliveries/?q=+LS+&item=abc`, `/lab/inventory/batches/?q=+B-1+&sort=bogus`, `/lab/inventory/vessels/?kind=bogus&empty=1&sort=amount`, and `/lab/inventory/end-products/articles/?q=+zimt+&category=&unnumbered=1` with `HX-Request: true`
- **THEN** each list's filter form carries scoped HTMX live attributes targeting `#item-rows` with `morph:outerHTML`, `hx-sync="#main:replace"`, and `:morph` OOB targets for its count, `#item-head`, `#item-detail` and `#filter-selected`
- **AND** their `HX-Push-Url` headers drop invalid values, trim `q`, resolve `selected`, drop the batch list's unknown `sort`, keep the vessel list's `sort=amount`, and drop the article list's empty `category`

#### Scenario: Inventory details endpoints replace the list URL
- **WHEN** a test client requests these with `HX-Request: true`:
  - `/lab/inventory/items/<id>/detail/` with `HX-Current-URL: http://testserver/lab/inventory/end-products/?category=Ester&selected=999`;
  - `/lab/inventory/intermediates/<key>/?location=Regal+1`;
  - `/lab/inventory/items/<id>/detail/` with a foreign-host `HX-Current-URL`;
  - `/lab/inventory/batches/<id>/detail/` with `HX-Current-URL: http://testserver/lab/inventory/batches/?q=KL&sort=yield`;
  - `/lab/inventory/end-products/articles/<key>/` with `HX-Current-URL: http://testserver/lab/inventory/end-products/articles/?unnumbered=1&selected=nope`
- **THEN** the first sets `HX-Replace-Url` to `/lab/inventory/end-products/?category=Ester&selected=<id>`, the second to `/lab/inventory/intermediates/?location=Regal+1&selected=<key>&lot=<first>`, the third to `/lab/inventory/end-products/?selected=<id>`, the fourth to `/lab/inventory/batches/?q=KL&sort=yield&selected=<id>`, and the fifth to `/lab/inventory/end-products/articles/?unnumbered=1&selected=<key>`
- **AND** all five return only `#item-detail`

### Requirement: Article page
`/lab/inventory/articles/<key>/`, `<key>` the key of the article's substance, SHALL show an article and its sizes. Its heading is the article number and the article's name, the shown name of its substance, as `<number> · <name>`, or the name alone for an article without an article number. It shows the substance, linking to its page (lab-registry "Registry pages"), and the category, `–` when it has none, and its data in widgets (web-app "Widgets"), titled:

- `Gebinde` (`Containers`): every item of the article, those whose `status` is `active` first and then the others, each group in the order of containers (Items). Each row holds the item's container, linking to the item's page; its `status` when it is not `active`; its quantity with its level (Stock levels); its mean per year and its current year's consumption (Consumption), `–` for a mean there is not; and its runway on hand (production-planning "Runway"), or `–` for an item without demand. It reads `Keine` (`None`) for an article without items.
- `Prognose` (`Forecast`): the article's forecast, as `production-planning` states under Article forecast.
- `Bulk`: each open vessel of the article's substance, with its location, or `Kolben` for a flask without one, or `nicht hinterlegt`, its batch and its amount, linking to the vessel's page; or `Keine` (`None`).
- `Aufgaben` (`Tasks`): the tasks that match the article (production-planning "Matching tasks and articles"), running ones first, then planned ones, each of these by number, then the others by end date, newest first, those without one last, then by number, each with its number linking to its page and its state, a planned or running one marked `verspätet` (`late`) when its slack is below zero; or `Keine` (`None`).
- `Änderungen` (`History`): the article's change history (web-app "Change history").

The page's back link (web-app "Back links") leads to the article list with the article selected (Article list). A signed-in user sees, for an article without an article number, the button `Artikelnr. eintragen` (`Enter article number`), which opens the article number form (Inventory forms) in a dialog over the page (web-app "Form dialogs"). A key that names no substance, and the key of a substance without an article, answer 404. The page needs no sign-in.

#### Scenario: Sizes of an article
- **WHEN** the article `CH-0012` `(E)-Zimtsäure` has items of 1 g with the `status` `discontinued`, of 500 mg and of 100 mg, and a test client requests `/lab/inventory/articles/cinnamic-acid/`
- **THEN** the page is headed `CH-0012 · (E)-Zimtsäure`, and its part `Gebinde` lists 100 mg, 500 mg and 1 g in this order, each linking to its item's page, the last with `auslaufend`

#### Scenario: An article without an article number
- **WHEN** the article of the substance `new-compound-9`, named `Neuverbindung 9`, has no article number and one item of 10 mg, and a test client requests its page
- **THEN** the page is headed `Neuverbindung 9`, lists the item, and its part `Prognose` says `Kein Verbrauch, keine Prognose.`

#### Scenario: No article, no page
- **WHEN** a test client requests `/lab/inventory/articles/nope/` and the page of a substance that has no article
- **THEN** both answer 404

#### Scenario: Entering the article number
- **WHEN** the articles `CH-0029` and `CH-0030` exist and a signed-in user opens, from the page of an article without an article number, `Artikelnr. eintragen`, and posts the number suggested
- **THEN** the form suggests `CH-0031`, and after the post the article has `CH-0031` and its page shows it in the heading and no longer offers `Artikelnr. eintragen`
