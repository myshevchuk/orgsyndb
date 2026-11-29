## Context

The bulk list (`inventory/views/bulk.py`, `bulk_list.html`) is the
nearest main list: a section of the end products, a filter bar, a split
with a details pane, a details endpoint under its own path. The article
page (`inventory/views/articles.py`) already gathers an article's sizes,
forecast, bulk and tasks.

## Decisions

- **Path** `/lab/inventory/end-products/articles/`, details at
  `/lab/inventory/end-products/articles/<key>/`, beside `bulk/`; the
  record page stays at `/lab/inventory/articles/<key>/`.
- **Key** the substance's key: an article's primary key is its
  substance, and articles without a number have nothing else unique.
- **First delivery** is the earliest delivery or historical-note line
  that counts as consumption (`inventory/figures.py`
  `counted_deliveries`): unreversed `delivery` movements dated the day
  they were made, own use excluded, whether or not a note names them,
  and lines of unreversed historical notes. A collected open delivery
  keeps its handout day. Rejected: note dates, which reversal marks only
  on historical notes and which move when paperwork is made.
- **Introduced** is the earlier of the items' earliest `stocked_on` and
  the first delivery. `stocked_on` alone is set by the first movement,
  usually the opening count on the day the item is entered, so
  articles with historical deliveries would show an introduction after
  their first delivery. Rejected: the article record's creation date,
  which reflects data entry.
- **Details** reuse the article page's widgets, `Artikeldaten` among
  them, not its history, as the
  other lists' panes show a record's current state; the page keeps the
  rest. One shared template partial or include serves both, so they
  cannot drift; the partial takes the widgets' heading level, `h3` in
  the pane as on the other panes.
- **Back link** of the article page moves to the new list, which is the
  list the record belongs to; the item list stays one click away in the
  section.
- **Filters**: search, category, and `unnumbered=1`, the one property
  the owner currently works through (entering numbers). No status
  filter: an article has no status of its own.

## Risks

- Both days need every counted delivery. The list reads them with
  `counted_deliveries`, the function the item list's consumption figures
  already read in full, rather than with aggregates of its own, so that
  one definition of a delivery serves both; it costs one pass over the
  deliveries per request, as the item list does.
