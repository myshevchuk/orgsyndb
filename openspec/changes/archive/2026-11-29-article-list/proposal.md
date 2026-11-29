## Why

Articles have pages of their own, but no list: the end products are
listed per size (`Gebinde`), per bulk vessel (`Bulk`) and per delivery
note (`Lieferungen`), and an article is reached only through one of its
items. The owner wants a main list of the articles themselves, with
when each was introduced and first delivered, between `Bulk` and
`Lieferungen`.

## What Changes

- A new main list `/lab/inventory/end-products/articles/`, the layer
  `Artikel` of the end products, between `Bulk` and `Lieferungen`, with
  the columns `Artikelnr.`, `Name`, `Kategorie`, `Eingeführt` (earliest
  `stocked_on` of its items) and `Erste Lieferung` (earliest delivery
  that is not reversed, historical notes and open deliveries counted).
- Controls as on the other main lists: search, a category filter, a
  `Ohne Artikelnr.` check, sorting by every column, the views
  `Tabelle` and `Details`, selection by the substance's key; a
  signed-in user sees `Neues Gebinde`.
- Its details show the article as its page does: `Gebinde`,
  `Prognose`, `Bulk` and `Aufgaben`, with a link to the page, and
  `Artikelnr. eintragen` for an article without a number.
- The article page's back link leads to the article list with the
  article selected, no longer to the item list.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: the new Article list; four End product
  layers; Live inventory lists; the Article page's back link.
- `web-app`: Main lists gains the article list; Back links.

## Impact

- `webapp/inventory/`: a view module, URLs, a list template sharing the
  article page's parts, the layer section, translations, tests.
- README: the end products' layers.
