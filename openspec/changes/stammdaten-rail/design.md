## Context

`/registry/<vocabulary>/` renders `registry/vocabulary.html`: the
`c-menu-band` with the master data's section as tabs
(`vocabulary_section`), and an `aux-table.vocabulary-table` in tree
order. The owner chose variant C of the 2026-12-13 mock-ups, a grouped
vertical rail of vocabularies beside a full-height table, and answered
three questions: filters show matches with their ancestors; the table
takes the main table's look in tree order, without sorting; the label
in the site's language comes first, with an explicit edit column.

## Goals / Non-Goals

**Goals:** every vocabulary reachable in one click at any width; the
lab frame and main-table look of the other lists; a search and two
filters; a count of terms.

**Non-Goals:** sorting the terms, selecting a term, a details pane,
which records use a term (variant B), any model change.

## Decisions

### Layout

- The page sets `{% block body_class %} class="lab-frame"{% endblock %}`
  like the main lists, so the band is full-bleed and the table frame
  fills the viewport.
- The band's top row holds the heading `Stammdaten · <vocabulary>`
  (`Master data · <vocabulary>`) as the visible `h1`, the summary
  count and `Neuer Begriff`; its tools row holds the filter form.
- Below the band, a two-column body: the rail, about 13.75rem wide, and
  the table. The rail is a `nav` labelled `Stammdaten`
  (`Master data`) holding the vocabularies in three groups, each a
  small uppercase label and a list of links with the count at the end:
  - `Bibliothek` (`Library`): Stoffklassen, Reaktionstypen,
    Bestandsgruppen, Projekte;
  - `Bestand` (`Stock`): Lagerorte, Artikelkategorien;
  - `Partner` (`Partners`): Lieferanten, Empfänger.
  The current link carries `aria-current="page"` and the accent bar of
  the sidebar's current link.
- Below 56.25rem the rail becomes a disclosure above the table: a
  `details` whose summary reads `Vokabular: <label> (<count>)`
  (`Vocabulary: …`) in the look of the mock-up's select, opening onto
  the same grouped links. It stays plain links, so it works without the
  script and keeps every link with its count and `aria-current`. The
  rail and the disclosure are two renderings of one list, each a `nav`
  labelled `Stammdaten` (`Master data`), shown one at a time by CSS;
  the groups are defined once in `registry/views.py` beside
  `VOCABULARIES`. A native `<select>` was rejected: it is not a link,
  needs the script to navigate, and breaks the spec's links.
- The tab band (`c-menu-band`'s `section` tabs) is not used on these
  pages. `c-menu-band` keeps its tabs for every other list; the
  vocabulary page passes no section and puts its own heading in.

### The table

- `table.main-table` with a `colgroup`, a sticky head and the main
  table's row height. Header cells hold no sort links and carry no
  `aria-sort`; the order is the tree order of today.
- Columns: the shown label (strong, indented by depth with a `└`
  connector drawn in CSS for depth ≥ 1); the other language's label;
  `Oberbegriff` for a tree; `Verwendet`, right-aligned, a `0` drawn as
  a muted badge; and for a signed-in user `Aktion` (`Action`) holding
  `Bearbeiten`, which opens the edit form in a dialog as the label
  link did.
- The first column's header is `Bezeichnung (DE)` on a German site and
  `Label (EN)` on an English one, the second's the other. The first
  column shows the shown label (lab-registry "Vocabularies"), the
  second the other language's own label: `label` on a German site,
  `label_de` on an English site, empty when it has none.

### Filters

- A GET form in the band's tools row: a search field `q` labelled
  `Begriffe suchen` (`Search terms`) with the placeholder
  `<vocabulary> durchsuchen`, a checkbox chip `Nur ungenutzte (<n>)`
  (`Unused only (<n>)`) for `unused=1`, and for a tree a chip
  `Nur Oberbegriffe` (`Top-level only`) for `top=1`.
- A term matches when it meets every filter in force: `q` found in
  `label` or `label_de` regardless of case and surrounding spaces;
  `unused`, no record names it; `top`, it has no parent. The list holds
  the matches and, in a tree, every ancestor of a match, in tree order.
  An ancestor listed only for context carries the class `term-context`
  and is drawn muted.
- The form is `form.lab-filters` with the search field `#filter-q`,
  so the shared stale-search guard in `lab.js` applies.
- Live updates follow web-app "Live lists": the form is wired with HTMX
  and the view answers an HTMX request with the page, pushing the
  canonical URL with the cleaned filters (`q` trimmed, absent when
  empty; `unused` and `top` only as `1`, `top` dropped for a flat
  vocabulary). The swapped part is one container that always exists and
  holds the table body and the empty note, so the list can turn empty
  and full again; the summary does not depend on the filters.
- The page keeps one refresh region (`data-refresh`, web-app "Form
  dialogs") holding the section links' counts, the summary, the unused
  count and the rows, so a term saved in a dialog updates them with the
  filters in force.
- The summary reads `<n> Begriffe · <u> verwendet · <z> ungenutzt`
  (`<n> terms · <u> in use · <z> unused`) for the whole vocabulary.

### Alternatives rejected

- Making the vocabularies main lists (sorting, selection, views): the
  owner preferred tree order; sorting breaks the indentation.
- Keeping `aux-table`: the owner wanted the main table's look.
- Filtering without ancestors: a matching child loses its place in the
  tree.
- An overflow menu for the tabs (variant A) and a master–detail split
  (variant B): not chosen.

## Risks / Trade-offs

- A second navigation column beside the sidebar narrows the table; the
  vocabularies have at most five columns, so it fits at 1280px.
- The links are rendered twice (rail and disclosure); tests that count
  links per vocabulary must allow for both navs.
