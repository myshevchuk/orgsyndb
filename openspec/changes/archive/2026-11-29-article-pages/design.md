## Context

An article is one substance of the registry (its primary key is the
substance), and an item is that article in one container size. Planning
already computes per article (`planning.plan`), and the planning list's
details pane shows one article with its sizes. No page shows an article:
the item list and the planning list link the substance's registry page,
and each item page's forecast repeats the article's figures.

## Goals / Non-Goals

**Goals:** one page per article, gathering its sizes and the article's
forecast; the item page as the record of one size, leading back to its
article; every link to an article leading to that page.

**Non-Goals:** no change to the model or the planning figures; no
article list of its own (the item list stays the list of end products,
now visibly grouped by article); no forms or editing links on the
article page, whose sizes link their item pages.

## Decisions

- **Keyed by the substance key.** `/lab/inventory/articles/<key>/`. The
  article's primary key is its substance, and an article has no article
  number until it is first delivered, so the number cannot key the page.
  Rejected: the article number with a fallback for articles without one
  (two address forms for one record).
- **The item page stays.** Movements, quarterly entries, fillings,
  corrections and reversals are per size, and consumption counts
  containers of one size, which cannot be added across sizes. Rejected:
  folding every size's ledger and forms into the article page, which
  would make it a stack of item pages.
- **The forecast splits along its owner.** The item keeps what is the
  item's: model, runway on hand, delivery rhythm. Bulk, runway, synthesis
  time, slack, latest start, priority and the amount of a new synthesis
  belong to the article and move to its page; the item page's figure
  tiles for usable bulk and latest start go with them. Rejected: showing
  the article's figures on both pages (the repetition the owner found
  confusing).
- **The item's back link leads to its article.** The back link names the
  record's parent; for an item that parent is the article, whose back
  link in turn leads to the item list with the article's first size
  selected. Rejected: a second, separate link to the article beside the
  back link to the list (two ways up, one of them skipping a level).
- **The forecast is computed as the planning list computes it.** The
  page asks `planning.plan` for the article's forecast, so the page and
  the list cannot disagree.

- **German `Artikel` means the article alone.** The German interface
  called items `Artikel`, so the item list's `Artikelseite öffnen`
  opened an item page while the planning list's opens the article
  page. Items become `Gebinde`, the word the item list's tab already
  uses. Rejected: keeping `Artikel` for items and telling the two
  links apart by context.

## Risks / Trade-offs

- The item page loses its at-a-glance latest start. One click on the
  back link shows it; the planning list shows it for every article.
- An item page opened from the item list no longer leads straight back
  to the list as it was: its back link leads to the article, and the
  article's back link to the list with the article's first size
  selected, without the list's filters. The browser's back button still
  returns to the list as it was.
- The back-link rule in web-app gains an exception for items. The rule's
  purpose, one link up to where the record belongs, holds.
