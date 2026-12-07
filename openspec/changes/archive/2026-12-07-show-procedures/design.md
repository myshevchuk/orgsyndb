## Context

`edit-procedures` put procedures and sequences into the lab
application. Its `/lab/procedures/` page lists them in two plain
tables. The owner's answers for this change, 2026-12-07:

- the catalogue becomes a main list, with tabs for procedures and
  sequences, a search, filters, a details pane and the layout picker;
- the search matches IDs, titles and substances, not the sections'
  full text;
- a PDF comes from a print stylesheet and the browser's print dialog,
  not from the server;
- the filters are reaction type, project, state and general or
  specific.

## Goals / Non-Goals

**Goals:**

- Find a procedure or sequence by ID, title or substance, and narrow
  the lists by the procedure's classification and state.
- See a procedure's essentials without leaving the list.
- Print a procedure page cleanly.
- Reach a procedure or sequence from every place that names it.

**Non-Goals:**

- Full-text search of the sections.
- PDFs rendered on the server.
- Printing the sequence page or the lists beyond what main lists
  already print.
- The registry's plain IDs and moving `webapp/`, which come later in
  the order.

## Decisions

- **Two main lists behind tabs.** `/lab/procedures/` lists
  procedures and `/lab/sequences/` sequences, as `Planung` and
  `Aufgaben` share a band. The navigation's `Vorschriften` section
  already covers both paths. One page with both tables, as today, was
  rejected: a main list has one main table, and the two kinds have
  different columns and filters.
- **Reuse the main-list machinery.** The views use
  `orgsyndb_web.lists` (`Order`, `Tab`, `list_view`, `pick_selected`,
  the detail helpers) and the `c-menu-band` and `c-split` components,
  as the task list does. The details endpoints are
  `/lab/procedures/<ID>/detail/` and `/lab/sequences/<ID>/detail/`.
- **Counts ignore every filter.** The count line counts the records
  that are not withdrawn whatever the filters, so it reads the same
  while filtering. This differs from the task list, whose count
  ignores only its state filter; its counting is no model here.
- **The project filter takes the subtree.** Projects are a tree, and
  the registry's group and class filters already include the terms
  below; the project filter does the same.
- **Unknown filter values fall back to the default**, as on the task
  list.
- **Details redirects keep a withdrawn record in view.** A details
  address requested without htmx redirects to the list with
  `selected`; for a withdrawn record it adds `state=withdrawn`, since
  the default filter hides it.
- **Creating leads to the new record's page.** `Neue Vorschrift` and
  `Neuer Syntheseweg` already lead to the new record's page, where its
  text and steps are written. They keep doing so when opened from the
  new lists, and Form dialogs states the exception to selecting the
  created record in the list. Selecting it in the list was rejected:
  a new procedure has no text yet, and the next step is always its
  page.
- **A draft revision is marked as one.** The badge shows the
  procedure's state, which is `Geprüft` while a newer draft is shown on
  its draft page. That page adds `(Entwurf)` after `Revision <n>`, on
  screen and on paper.
- **History stays off paper.** Widgets prints every collapsible
  widget open; the procedure pages' change history is the stated
  exception.
- **Search over substances in SQL.** The search joins the
  scope entries' substances and the shown revision's reagents. The
  shown revision depends on the revisions' state, so the view may
  narrow by the procedure fields and substances in the query and
  apply the shown-title and reagent conditions in Python; the lists
  are small (tens of rows).
- **Print with CSS.** The procedure page marks what paper leaves out
  through the existing print rules in `lab.css` (the shell already
  hides the navigation on paper). A server PDF with WeasyPrint was
  rejected: it adds Pango and Cairo to the image and duplicates the
  browser's output.
- **One mark for withdrawn procedures.** `nicht in der Sammlung`
  dates from the static collection, where a withdrawn procedure had
  no page. Now every procedure keeps its page, so a withdrawn one
  links like the others and is marked `zurückgezogen`.

## Risks / Trade-offs

- [Eight columns on the procedure list] → widths are chosen so the
  list fits a 1650 px window with the sidebar open (`--cols` in
  `lab.css`); titles are the flexible column.
- [Products of a general procedure can be many] → the cell joins them
  and ellipsizes on screen; the details pane and page show them all.
