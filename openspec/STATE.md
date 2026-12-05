# State

Work the owner wants that no OpenSpec change covers yet. Each item
becomes a proposal under `openspec/changes/` when it is taken up, and
leaves this file then.

## Wanted features

- **Procedures in the database, before 1.0.** The owner decided on
  2026-12-02 to give up the static collection: procedures and
  synthesis sequences move from Org and Markdown files in Git into
  the lab application, which allocates their numbers and owns their
  metadata. The Hugo site, the Org export, the Emacs package, the
  collection's validation and the collection import go; rendering,
  the catalogue, search, printing and PDFs move into the application.
  Plain text and Git stay as an export: every save writes the
  procedure as Markdown with front matter into a Git repository and
  commits it. The file format is laid out for a later import back
  into the application (each file carries the procedure's number and
  the revision it was exported from; references in the body name
  records by id, the link text filled in on export), though only the
  export is wanted for now. Once no file refers to them, the keys of
  the registry's vocabularies and substances lose their last outside
  reader, so the question of human-typed keys (suggested from the
  label, or plain ids) is settled with this change. Open: the body
  format (Markdown with which extensions), the editor in the browser,
  the review workflow behind `Entwurf`, `Geprüft` and
  `Zurückgezogen`, the export repository and its credentials, a
  one-time import of the current collection, and the order of the
  changes. It overtakes, and when taken up rewords or drops, the
  items below on sequences in Org, cross-references in procedure
  bodies, the reagents-table helper in Emacs, preview in either
  language, procedure history from Git, compounds back into a static
  collection, the GitHub Pages demo, one PDF per sequence, and the
  layout-fixing site-theme and site-catalogue requirements. The owner
  decided on 2026-12-05 that Forgejo goes with the static site before
  1.0; the lab's OpenID Connect provider exists only for Forgejo's
  sign-in, so `django-oauth-toolkit` goes with it.
- **One PDF per synthesis sequence.** The sequence page prints on its
  own; a single document joining the sequence page and its steps'
  procedures, in order, would need WeasyPrint to render and merge
  several pages.
- **Synthesis sequences written in Org.** Sequences are Markdown only;
  an Org source would need the export to handle `org/sequences/`.
- **Cross-references in procedure bodies.** Body text names procedures
  and compounds as plain text, such as "the product of OSDB-0004".
  Markdown links `[](compound:<key>)` and `[](procedure:OSDB-NNNN)`, and
  Org link types `[[compound:<key>]]` and `[[procedure:OSDB-NNNN]]`
  exported to the same Markdown, would let a Hugo render hook link the
  target and fill an empty link text with its name, and let the
  validator report unknown targets. Still open: whether a mention also
  relates the two pages, such as a "Mentioned in" list. Editor
  completion of these links waits on them.
- **Reagents-table helper in Emacs.** Insert a Reagents row for a
  registry compound, with its name in the procedure's language, CAS and
  MW, and compute mmol and equivalents from a typed amount. Open: the
  density a volume needs, significant figures, decimal commas, the
  reference row, and whether Org tables use spreadsheet formulas.
- **Preview in either language.** The site has one language, `locale`
  in the application's `site/hugo.toml`, so a preview shows the
  variant that suits it. A `serve --locale` option would preview the
  other language's variants without editing that file.
- **Lab records in the web application.** The rest of the concept in
  `ideas/inventory-app.org`, after `task-tracker` and
  `end-product-inventory`: the intermediates, QC, the catalogue's
  properties as compound fields, commercial reagents, Excel import and
  export, and links from the site's navigation to the application.
- **Printing delivery notes.** Once `end-product-inventory` keeps
  delivery notes, the application should print one: its number, date,
  recipient and lines (article number, name, container size, count),
  as a printable page or a PDF through WeasyPrint, so booking a
  delivery and writing its note become one step and no delivery goes
  unrecorded. Open: the layout and letterhead of today's notes,
  whether the application assigns the note numbers, and signatures.
- **Stock-taking (Inventur).** Once an item's containers are kept per
  batch, the yearly count should give each batch, and the share of
  unknown batch, its counted number, and assign the batches printed
  on old containers to that share. The owner deferred it on
  2026-11-22. Open: a form per item, rows per batch and one note,
  against a stock-taking record of the lab's own, filled over days;
  whether it replaces the per-batch correction.
- **Only the batches an item holds on a delivery row.** A row's batch
  choice offers every batch of the item's substance, which is needed
  to deliver containers of unknown batch, but otherwise lengthens the
  list and invites a wrong choice. The owner wants a switch on the
  form, decided on 2026-11-22: show every batch, or only those the
  item holds containers of. Deferred to the coming rework of the
  inventory's interface.
- **Numbers of the database's own.** Article numbers are the
  company's, on delivery notes, and only end products get one, at
  their first delivery; until then an item has none and links to no
  compound or bulk lot. A numbering of the lab's own for every
  synthesized compound would let such items, their lots and tasks link
  before the first delivery. Open: the scheme, whether the registry
  keeps it as a compound field, and how it relates to the article
  number.
- **The mean in an item's second year.** The mean per year divides the
  complete years from the first with data, so an item that entered use
  in, say, October counts that partial year as a whole one, and its
  mean in the next year is far too low. Wanted as a fix for every item:
  count the first year in proportion, from the quarter of its first
  consumption.
- **Handling discontinued items.** An item set to `auslaufend` is
  dormant and left out of planning, but nothing else changes: tasks,
  fillings and syntheses for it are booked as for any other. Open:
  which of these to refuse or warn about, and whether an item may be
  closed once its stock is gone.
- **Assigning categories to existing items.** Since the article
  categories became records (2026-12-02), an existing item's article
  gets its category only through the item's edit dialog
  (`Bearbeiten`), one article at a time and easy to miss; the owner
  found no way to assign them. Wanted: a visible way to give existing
  articles a category. Open: where (the article page, the item and
  article lists, the category's page), and whether several articles
  at once.
- **A tutorial for the application.** The help section (`Hilfe`) is
  an empty page, and nothing shows a new user how the lab's work is
  done in the application. Wanted by the owner (2026-12-02), once the
  interface and the architecture have stabilized: first written
  walkthroughs of the common tasks, such as booking a delivery,
  recording a batch and filling items, with screenshots generated
  from the demo data so they can be retaken; then, if still wanted, a
  guided tour in the application over the two or three most common
  tasks. Open: who it is for (new lab members or occasional users),
  which tasks it covers, whether it needs German, and how a tour is
  kept working as the pages change.
- **Heat by category and size.** The item list colours `Ø Jahr` and
  `lfd. Jahr` by the fifth of all consuming items a value falls in, so
  a 5 g size and a 100 mg one, or a reagent and an end product, share
  one scale. Wanted: compare a value within its category or container
  size, or by the amount of substance it stands for. Open: which
  grouping the lab reads, and how small a group may be.
- **The item list's colours on paper.** Browsers print no background
  colours, so the `Bestand`, `Ø Jahr` and `lfd. Jahr` cells keep only
  their text colour. Values in the two darkest heat steps and at level
  `ruhend`, white on screen, print near-white and are hard to read;
  the other values print as dark text whose hue alone hints at their
  level or heat, and nothing on paper names a level. Wanted: values
  that print legibly, with their level and heat. Open: whether paper
  keeps the colours, through `print-color-adjust: exact`, or marks
  level and heat another way, such as a letter beside the value.
- **Planning actions of one's own.** The planning list's `Maßnahmen`
  are computed from stock, bulk and tasks each time it loads, and
  nothing else can be added: no "order from the supplier" or "ask the
  recipient about their demand". Wanted, the owner agreed on
  2026-11-29: keep the computed actions and add a free-text planning
  note per article. Open: whether the note shows in the list or only
  in the article's details, and whether it counts as an action for the
  filter `Mit Maßnahme`.
- **Setting a planning action aside.** A computed action stays until
  its cause is gone, also when the lab has decided not to act on it,
  for instance not to fill a size that will be discontinued. Wanted:
  a way to dismiss an action, or snooze it until a date. Open: whether
  a dismissal lapses by itself when the figures change, and whether
  it is recorded in the article's history.
- **A setting for the article number format.** Article numbers need
  only be unique; the article number form suggests the next one by
  counting up the highest number made of letters, a hyphen and digits,
  assuming the lab's `LL-DDD`. The owner wants, later (2026-11-29), a
  setting for the format, which the suggestion and possibly a check of
  entered numbers would follow. Open: where the setting lives (planning
  parameters, a settings page, the environment) and whether a number
  outside the format is refused or only warned about.
- **The computed priority in the task dialog.** The owner decided
  (2026-12-02) that a task's priority stays editable by hand on the new
  and the edit form; showing the computed priority beside it, as the
  `dialog-forms` mockup did, is deferred, low priority.
- **Planning a new item's first quarter.** The demand models read only
  complete quarters, so an item first delivered in the current quarter
  has no forecast until the quarter ends, though the item list projects
  its means from the current year.
- **Specs that fix layout.** Specs should keep general design rules,
  not positions, breakpoints or element-by-element page structure.
  Requirements that fix layout today:
  - site-theme "Measure and tables": the 96rem shell, the 55rem
    breakpoint, `grid-template-columns` and `display` of named
    classes, and the "Desktop workspace" scenario's left and right
    columns;
  - site-theme "Home page": every element and class in order, and its
    layout from 70rem up;
  - site-theme "Procedure page structure" and "Metadata panel": the
    title block's left and right halves and the element tree;
  - site-theme "Procedure section tabs": one row above the `h1`;
  - site-catalogue "Catalogue controls": the facets hidden below
    55rem.

  Wanted: cut each to its rule, such as "wide tables scroll in their
  own box" or "a narrow window keeps the reading order", and leave
  measurements to the stylesheets. The diagram's band layout
  (database-diagram) and A4 printing (print-layout) are what those
  specs are about, and stay.
- **Sorting and filtering the item list in place.** Sorting and
  filtering reload the whole list. Wanted: htmx partial swaps of the
  table and its counts. The owner decided on 2026-11-21 to swap them
  with the htmx extension Idiomorph, which morphs the old markup into
  the new instead of replacing it, so that focus, scroll position,
  the selected row and the column widths survive the swap. Open:
  whether the dialogs' refresh after a save moves to Idiomorph too.
- **Say when an item's details fail to load.** While the details of a
  chosen row load, the pane is greyed out and takes no input; when the
  request fails, the previous item's details come back with nothing
  said, and a request that gets no answer leaves the pane grey until
  the browser gives up or another row is chosen. Wanted: a short
  message in the pane when the request fails, such as that the
  details could not be loaded and to try again. No timeout cuts a slow
  request short: a pane that stays grey, which choosing a row again
  ends, is signal enough of a stalled connection.

- **Historical notes at the edge of entered quarters.** The entered
  quarterly consumption reaches further back than the historical
  delivery notes at hand, so the oldest notes may not line up with the
  quarters entered: a quarter that holds a historical note refuses an
  entered value, and the other way round. Possibly no change to the
  application is needed, and those few notes are best left out. To be
  settled when the old data is entered; no change for now.
- **More catch-up actions under `Wartung`.** The maintenance page
  (`/lab/maintenance/`) holds `Historischer Lieferschein` alone; the
  owner decided on 2026-12-05 that similar catch-up actions gather
  there and are organized once there are several. Entering past
  consumption (`Verbrauch nachtragen`) stays among an item's actions,
  since it acts on one item and quarter. The owner decided on
  2026-12-05 that the page also gathers the import of the lab's
  existing data, after the beta and before 1.0: the inventory, mostly
  from Excel, and procedures from PDF and Word, through import tooling
  written for them. Before 1.0 the page moves into settings only an
  administrator's account reaches (owner, 2026-12-05). Open: the
  formats of the existing files.
- **Correcting numbers under `Wartung`.** Article numbers and
  delivery-note numbers are assigned by the application; a correction
  is needed only for a typo or a source error made when the lab's
  existing data was entered or imported. The owner decided on
  2026-12-05 that correcting either belongs on the maintenance page,
  not on `Artikel bearbeiten` or the delivery note's edit form, which
  then no longer offers the number. Correcting an article number lists
  the delivery notes that show it and, once the user confirms,
  corrects the number on them too, each note's history keeping the old
  and the new number. Today a delivery note's rows refer to the item
  and show the article's current number, keeping none of their own.
  The owner decided on 2026-12-05 that notes keep the article number
  they were written with, since they will be printed; a correction
  then changes a printed note, which has to be retracted and printed
  again. Open: how a retracted print is recorded, and when.
- **A new item's level in the delivery preview.** While an item's
  level is `never delivered`, the delivery dialog's preview of a
  delivery from it does not show the level the delivery leads to.
  The owner wants it shown there like the other levels (green, yellow
  and red), before the beta (2026-12-05).
- **Scroll to the record a dialog selects.** After a dialog save, a
  main list selects the new record, such as the vessel `Neues Gefäß`
  opens, but does not scroll it into view when it lies outside the
  visible rows. Cosmetic; the owner deferred it on 2026-12-05.
- **Flasks at the end of a task.** Ending, failing or cancelling a
  task writes off what its flasks hold (`Restausbuchung`), and a closed
  task's flask takes no booking: its fillings cannot be cancelled nor
  its amount corrected. The owner decided on 2026-12-05 that
  corrections after the end are allowed and that the write-off goes:
  ending a task does not empty a real flask. Envisioned instead: a
  flask that still holds a notable amount blocks finishing the task,
  and a small remainder (about 5 %) may be written off on finishing.
  To be discussed before a proposal. Open: where the flask's compound
  goes before finishing, what the cut-off is a share of, whether
  failing and cancelling block too, and which corrections a closed
  task allows.
- **Goods receipt is bought only.** `Wareneingang` opens the batch
  form with `gekauft` chosen but still offers `hergestellt`. The owner
  wants it without `hergestellt` (2026-12-05); `Neue Charge` keeps the
  choice.
- **Visual anchors in dialogs.** Switching fields on and off in a
  dialog, such as `gekauft` and `hergestellt` on the batch form,
  changes the dialog's size, and nothing shows which fields stay and
  which change. The owner wants one change for every modal dialog
  (2026-12-05), after `stepwise-delivery-notes`. Open: whether the
  dialog keeps its size, and how the switched fields are set apart.
- **Formula and molar mass from the structure.** Formula, molar mass
  and SMILES are typed by hand and never checked against the molfile,
  yet the molar mass converts between mass and amount of substance in
  bookings and figures, so a wrong value books wrong amounts silently
  (stack audit F8-1, 2026-12-05). The owner decided on 2026-12-05 that
  a substance with a structure has its formula and molar mass derived
  from it and not typed; without a structure they stay typed. Before
  the beta, with the behaviour fixes. Open: SMILES and an InChIKey
  derived too, and a duplicate warning (audit F8-2).
- **Volumes.** Amounts are in mg, g, µmol and mmol only. The owner
  wants l, ml and µl too (2026-12-05). Open: which records take a
  volume (vessels, batches, items, consumption), the density or
  concentration that converts a volume to mass and amount of
  substance, and when.
- **Container labels.** Vessels are known by their database id; a
  bought batch's supplier batch may repeat, and nothing short is
  printed on a container. The owner decided on 2026-12-05 that every
  vessel gets a label, made or bought alike, and an item's packages
  (`Gebinde`) none; by 1.0, not necessarily before the beta. The
  lab's containers carry no labels today, so none are taken over.
  Flasks carry none (owner, 2026-12-05). Barcodes later build on it.
  The owner agreed on 2026-12-05: for 1.0 a vessel stores a label
  number, unique and never reused, typed or scanned from a roll of
  pre-printed labels; printing labels from the application comes later
  with barcodes.
- **HTTPS behind a reverse proxy.** The application serves the
  intranet; a reverse proxy on another server, set up outside the
  application, will hold the certificate and domain name (owner,
  2026-12-05; not settled yet). The application keeps secure cookies,
  trusted CSRF origins and the forwarded protocol configurable for
  that (stack audit DEPLOY-1). Before the first production release.
- **Who else is editing a record.** Two people saving the same record
  at once is rare, and the last save wins. The owner keeps that order
  (2026-12-05); a notice that someone else has the record open for
  editing may come later.

- **Faster tests.** `docs/DEVELOPMENT.md` records what was done.
  Still slow:
  - The tests that write the demo data set (marker `demo_data`) run
    on demand and in the informational `Demo data` workflow; each
    writes it for real, about 14 s per write alone.
  - Building a worker's test database from the migrations takes
    about 16 s; one regenerated migration per app would save about
    5 s of it, `--nomigrations` about 16 s (measured 2026-11-29).
    Not worth it for speed alone.
  - The root suite was measured on 2026-11-29 (`docs/DEVELOPMENT.md`,
    "The root suite, measured"); about 4 min on CI, not worth more
    work while the lab suite takes longer.

- **Procedure history from Git.** The collection's history is in Git,
  so the lab could show how a procedure changed between versions.
- **Compounds back into a static collection.** Once the lab's
  substance pages replace the site's compound pages, an export of the
  compounds into a static collection may be wanted. Open: what for,
  and in which form.
- **Retire the GitHub Pages demo.** The site need not work without the
  lab application, the owner decided on 2026-11-15. Once the change
  that regroups the menu and merges the substance views is done, take
  the demo down: unpublish GitHub Pages in the repository's settings;
  delete `.github/workflows/demo-site.yml` and
  `tests/test_demo_site.py`; and drop the demo site from `README.md`
  (the live-demo link, the path-prefix note, the deployment section)
  and from `AGENTS.md` (pushes to `main` deploy it). Open, following
  from the decision: whether the build without the lab goes too
  (`ORGSYNDB_LAB`, the build without the lab in site-theme
  "Navigation", site-build and build-script), and what an author's
  local preview (`orgsyndb serve`) does with links to the lab.
