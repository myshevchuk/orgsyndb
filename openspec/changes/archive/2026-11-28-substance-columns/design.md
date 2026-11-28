# Design: Substance columns

The two columns and their `SortColumn`s go from the registry list view
and template; a request with `sort=key` or `sort=article` falls back to
the default order as any unknown key does. The key stays in the details
pane's compound widget, on the substance page and in the search.
Replacing the slug with an internal number or a barcode is a possible
later change, not this one.
