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
  The tag `static-collection` marks the last commit with the static
  side. The owner settled the design on 2026-12-07:
  - Each section of the procedure template is a Markdown field of
    its own; reagents are structured rows (substance, amount, unit,
    with CAS, molar mass, mmol and equivalents from the registry),
    never a Markdown table.
  - Markdown with tables, sub- and superscript, and links by id
    (`[](procedure:42)`, `[](substance:17)`) whose text the
    application fills in; no images for the beta.
  - The editor is a plain text field with a preview the server
    renders for the beta; a current external Markdown editor
    replaces it before 1.0.
  - No language choice: the language field is hidden and defaults to
    German, and the demo procedures are German only.
  - Review: a draft is edited freely; someone who is not an author
    checks it (`Geprüft`), which freezes that revision and raises the
    revision number; editing a checked procedure starts a new draft
    while the checked revision stays shown and printed;
    `Zurückgezogen` withdraws it.
  - The registry's substances and vocabularies drop their
    human-typed keys for plain ids and the displayed name.
  - No Git export and no import of the current collection before the
    beta; `demo_data` creates the demo procedures directly.
  - Order: remove Forgejo and the lab's OpenID Connect provider
    (`django-oauth-toolkit`, which exists only for Forgejo's
    sign-in); edit procedures in the application; show them (pages,
    catalogue, search, PDF); remove the static side; move `webapp/`
    to the repository root.
- **Git export of procedures, maybe after 1.0.** Every save writes
  the procedure as Markdown with front matter into a Git repository
  and commits it. The file format is laid out for a later import
  back into the application: each file carries the procedure's
  number and the revision it was exported from, and references in
  the body name records by id, the link text filled in on export.
- **Import of procedures from Markdown, maybe after 1.0.** Reads the
  export format back into the application.
- **Link and reference completion in procedures, after 1.0.** While
  typing a procedure, the editor completes links to procedures and
  substances by id and literature references.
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
- **A task system, after 1.0.** Which task states may make a flask,
  how starting materials are reclaimed from a cancelled task, and
  which corrections and bookings a closed task's flasks take (owner,
  2026-12-06).
- **Mass conservation, before 1.0.** Records leak material: on
  `Laborlager` / `Chargen`, a batch selected and `Neues Gefäß` in the
  mode `Neuer Bestand zu bestehender Charge` creates a vessel with
  material from nowhere, assigned to the batch, and the amount of the
  closed task that made the batch grows by it (owner, 2026-12-06).
  Every booking should conserve mass: material enters only through a
  receipt or a task's yield and leaves only through a booking that
  says where it went.
  Proposed approach (owner, 2026-12-06): double-entry bookkeeping. Each
  booking is an entry of legs that sum to zero, per substance in one
  base unit (moles and mass converted by molar mass). Accounts are the
  vessels and the places outside the shelves: supplier (receipts), a
  task's yield (made material, up to the recorded yield), a task's
  consumption (starting materials), recipients (deliveries), disposal
  (`Entsorgt`, `Restausbuchung`), correction (counting differences)
  and an opening balance (the import). Balances are derived from the
  legs, never stored; `Storno` is a reversing entry and the history is
  append-only. A task converts one substance into another, like a
  currency exchange, and filling bulk into counted items converts mass
  into a count. Weighing differences need an account of their own.
  Open: which bookings may still create material, such as a
  correction or the import, who may post them, and how they are
  marked.
- **SMILES and duplicates from the structure.** Formula and molar mass
  follow a substance's molfile; its SMILES is still typed, and nothing
  warns of two substances with one structure (stack audit F8-2). Open:
  deriving a canonical SMILES and an InChIKey, and a duplicate warning.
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
