# State

Work the owner wants that no OpenSpec change covers yet. Each item
becomes a proposal under `openspec/changes/` when it is taken up, and
leaves this file then.

## Wanted features

- **One control for each kind of interaction.** The owner wants
  (2026-12-18) a settled element for each kind of interaction, used
  wherever that interaction or a similar one occurs, written down as
  one of the most important interface requirements. Today alike
  choices look different: the run's progress ribbon, the stage
  composer's mode tabs and a ribbon-like row of choices proposed for
  the task dialog's kind sit beside the new-order dialog's vertical
  radio list. Open: the kinds of interaction (one of a few, one of
  many, the steps of a process, a status), the element for each, and
  the spec that holds them.
- **Only tabs in the order page's stage list.** The vertical tab list
  of stages (2026-12-19) also holds each stage's procedure link and
  the `Auftrag` group heading, where ARIA expects only tabs. Open:
  where the procedure link goes while the order page still lists each
  stage's procedure, linking to its page.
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
    renders for the beta. Before 1.0 OverType replaces it (owner,
    2026-12-07): a small editor without dependencies that styles the
    Markdown as it is typed and stays a text field, so the stored
    source is exactly what was typed; the server's preview stays for
    the exact rendering.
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
  - Done: the static side, Forgejo and the OpenID Connect provider
    are removed (`remove-static-collection`); procedures and
    sequences are edited and reviewed in the application
    (`edit-procedures`), listed, printed and linked
    (`show-procedures`); the application is served from `/`, old
    `/lab/` addresses answering 404 (`app-at-root`); the application
    lives at the repository root (`app-at-repo-root`); substances are
    addressed by ID, duplicates warned of, and the demo data is
    Python (`substance-ids`); vocabulary terms are addressed by ID and
    duplicate sibling labels refused (`term-ids`).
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
- **Context menus, after 1.0.** Right-clicking a list row, or the
  Menu key or Shift+F10 on it, opens a menu of the actions its
  details offer, built on the popover the lab already uses, without
  a library. The browser's own menu stays on links, selected text and
  form fields, and every action stays reachable elsewhere, since
  touch screens have no right click (owner, 2026-12-07).
- **Split direction per list, after 1.0.** A user chooses whether a
  main list's details sit beside or below its table (owner,
  2026-12-16).
- **Checklist status on the order list, after 1.0.** One column shows
  whether an order's top-level checklists, such as QC, analytics and
  report, are missing or done, in place of the columns `Bericht` and
  `QC-Liste` (owner, 2026-12-16).
- **Alternative names of a substance, after 1.0.** A list of other
  names replaces the single short name shown after a substance's name
  (owner, 2026-12-16).
- **An app toolbar, after 1.0.** A dark bar across the top of the
  page for quick actions or navigation, so the lab feels like an
  application rather than a website; some actions may move there. It
  needs its own round of design (owner, 2026-12-16).
- **One PDF per synthesis sequence.** Once the application shows
  sequences, a single document joining a sequence and its steps'
  procedures, in order.
- **Lab records in the web application.** The rest of the concept in
  `ideas/inventory-app.org`, after `task-tracker` and
  `end-product-inventory`: the intermediates, QC, the catalogue's
  properties as compound fields, commercial reagents, Excel import and
  export.
- **Printing delivery notes.** Once `end-product-inventory` keeps
  delivery notes, the application should print one: its number, date,
  recipient and lines (article number, name, container size, count),
  as a printable page or a PDF through WeasyPrint, so booking a
  delivery and writing its note become one step and no delivery goes
  unrecorded. Open: the layout and letterhead of today's notes,
  whether the application assigns the note numbers, and signatures.
- **Journal pages as the anchor of a run's records.** Today a run
  (an `Ansatz` task) names at most one journal entry, and the
  withdrawals booked for it and the batches it made point to the run:
  entry ← run ← withdrawal. The owner expects journal pages with a
  run's functions some day (2026-12-13): a page may exist without a
  task, but an `Ansatz` keeps exactly one page, and the run becomes a
  view of its page. When pages are built, the chain turns around to
  task ← page ← withdrawal or batch: withdrawals and batches name the
  page, and the run reaches them through it.
  Fix along with it: a withdrawal opened from a run's `Entnahme buchen`
  fills in that run, but the form still lets the user choose any run
  of any planned or running order, unrelated ones included (owner,
  2026-12-13). The target then follows from the page the withdrawal
  is booked from.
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
  (`/maintenance/`) holds `Historischer Lieferschein` alone; the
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
- **`Nacharbeit` as a stage, before the beta** (owner, 2026-12-13).
  The owner's model makes `Nacharbeit` a special stage of an order.
  Today the order-level tasks form the follow-up group, shown last
  under `Nacharbeit`, and no stage row stands for it. A special
  stage would have to be left out of every stage rule: the current
  stage, progress, replanning and `done`.
- **A task system, after 1.0.** Which task states may make a flask,
  how starting materials are reclaimed from a cancelled task, and
  which corrections and bookings a closed task's flasks take (owner,
  2026-12-06).
- **Task kinds as a vocabulary, after 1.0.** The kinds of tasks
  (`Ansatz`, `Analytik`, `Abfüllen`, `Bericht`, `QC-Liste` and the
  rest) are fixed choices in the code, and so are the default tasks
  a new order offers. The owner wants them moved into a vocabulary
  (owner, 2026-12-13).
- **Independent, parallel stages, after 1.0.** An order's stages
  follow one another. Once stages can be independent of each other,
  a stage put together by hand may move before a stage already
  started only when it does not depend on it (owner, 2026-12-13).
  Until then nothing moves before a started stage.
- **Synthetic routes at the centre of the library.** Synthesis routes
  should become prominent: central to `Bibliothek` / `Vorschriften`,
  with the user interface and workflows built around them, and the
  procedures as the building blocks routes are assembled from (owner,
  2026-12-13).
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
- **Hilfe, the in-app documents.** A view `Hilfe` at `/help/`, in the
  menu, for every document the lab's users read, and later for
  tutorials. Wanted for the beta (owner, 2026-12-09); the static site
  had such a section until the static collection went (0829dee5).
  Owner decisions of 2026-12-09:
  - `GLOSSARY.de.md`, `STYLE.de.md`, `PLANNING.md` and
    `PLANNING.de.md` move from `docs/` into `src/` and are rendered
    from Markdown in the application; `DEVELOPMENT.md` and the table
    diagram stay in `docs/`. Only documents the application serves
    or links live in `src/`.
  - Each document is listed once, in the interface language where it
    exists and otherwise in the language it has, with a link to its
    other version; the glossary and the style guide are German only.
  - Pages link into Hilfe where a document explains them: editing a
    procedure links the style guide and the glossary, the planning
    list links the planning guide.
  - Links between the documents, with their anchors, lead to the
    Hilfe pages. The procedures' Markdown renderer (markdown-it with
    mdit-py-plugins) covers tables and heading anchors.
- **Free editing of vocabularies, after the beta.** Every vocabulary
  (chemical classes, inventory groups, projects, reaction types,
  article categories, recipients, suppliers, storage places) can be
  edited freely and its terms deleted in the application, not only by
  staff in the admin (owner, 2026-12-09). Today the views offer no
  deletion (web-app "Permissions"), and a term that a substance, a
  procedure or another term refers to cannot be deleted (lab-registry
  "Vocabularies"). Owner, 2026-12-09: deleting a term in use warns,
  asks for confirmation and clears the term where it is used; only a
  restricted group may delete (see user and group permissions).
  Details later, among them what clearing does where a term is
  required, such as a substance's inventory group.
- **User and group permissions, after the beta** (owner, 2026-12-09).
  Today every signed-in user may change all lab data through the
  views, and staff use the admin (web-app "Permissions"). Wanted:
  permissions by user and group, such as the group that may delete
  vocabulary terms. Details later.

- **Faster tests.** `docs/DEVELOPMENT.md` records what was done.
  Still slow:
  - The tests that write the demo data set (marker `demo_data`) run
    on demand and in the informational `Demo data` workflow; each
    writes it for real, about 14 s per write alone.
  - Building a worker's test database from the migrations takes
    about 16 s; one regenerated migration per app would save about
    5 s of it, `--nomigrations` about 16 s (measured 2026-11-29).
    Not worth it for speed alone.
