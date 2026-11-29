## Why

An item is an article in one container size, and the lab thinks in
articles: one synthesis refills the bulk every size is filled from,
planning works per article, and the planning list's details already
show an article with its sizes. Yet the application has no article
page. The item list links an item's name to the substance's registry
page, the planning list links its articles there too, and each size's
page repeats the whole article's forecast. The owner wants the sizes
gathered under their article: one page per article that lists its
current and earlier sizes and carries the article's figures, while
each item page stays the record of one size.

## What Changes

- New: the article page `/lab/inventory/articles/<key>/`, keyed by the
  substance, since an article without an article number has none. It
  shows the article's sizes, active ones first, with stock, level,
  consumption and runway on hand; the article's forecast; its open
  bulk; its matching tasks; and its change history.
- The article's figures (bulk, runway, synthesis time, slack, latest
  start, priority, the amount of a new synthesis, the last delivery)
  move from the item page's forecast to the article page. The item
  page keeps the item's own: its model, runway on hand and delivery
  rhythm.
- The item page's back link leads to its article's page; the article
  page's back link leads to the item list.
- German names an item `Gebinde`, not `Artikel`, which now means the
  article alone: `Neues Gebinde`, `Gebindeseite öffnen`, `<n> von <m>
  Gebinden`, and the item strings of forms and messages alike.
- Links to articles go to the article page: the name in the item list,
  for items without an article number too; the article in the planning
  list and the link of its details, now `Artikelseite öffnen`
  (`Open article page`); the articles of the overview's lists; and a
  new link from the substance page's `Gebinde` widget.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: the article page; the item list's name
  link; the item page's forecast.
- `production-planning`: the item forecast split into the item's and
  the article's; the planning list's links.
- `web-app`: back links for articles and items.
- `lab-overview`: article links lead to the article page.
- `lab-registry`: the substance page links its article.
- `lab-demo`: the item list scenario's links.

## Impact

- `webapp/inventory/`: a view, URL and template for the article page;
  the item list and item page templates.
- `webapp/planning/`: the item forecast template split; the list's
  links and pane head.
- `webapp/overview/`, `webapp/registry/` templates: links.
- German translations; README's inventory and planning sections.
- No model change and no migration.
