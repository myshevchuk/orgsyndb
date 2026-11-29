## Why

An article number belongs to the article, which now has a page of its
own, yet it is entered from an item: the item page's `Artikelnr.
eintragen` opens the item's edit form, the same form as its
`Bearbeiten`, where the number is one field among the item's. The
owner wants the number entered on the article's page, in a form of its
own, with the next number suggested.

## What Changes

- The article page offers `Artikelnr. eintragen` for an article without
  a number. It opens a new article number form in a dialog, filled in
  with a suggestion the user may change: the highest article number in
  use made of letters, a hyphen and digits, with its number increased
  by one, such as `CH-0031` after `CH-0030`.
- The item page and the item list's details no longer offer
  `Artikelnr. eintragen`, and the item edit form no longer holds the
  article number. The new-item form keeps it.
- Article numbers stay unique among articles, which the spec already
  requires, and fixed once given; no format is required.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `end-product-inventory`: the article page's button, the article
  number form, the item page and edit form, and the scenarios that
  entered the number through the item.

## Impact

- `webapp/inventory/`: a view, URL and form for the number, the
  suggestion, the article page's band, the item actions and edit form;
  translations; tests; the README's passage on article numbers.
