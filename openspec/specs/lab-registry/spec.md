# lab-registry Specification

## Purpose
Keep the lab's substances and vocabularies in the lab application, the registry the inventory, the tasks and planning refer to by foreign key: their models, pages, forms and admin.
## Requirements
### Requirement: Substances
The `registry` package SHALL keep substances, each with a change history:

- `key`, required, at most 100 characters, matching `^[a-z0-9]+(-[a-z0-9]+)*$`, unique, and fixed once the substance is created;
- `name`, required, at most 200 characters, the name on an English site, and `name_de`, optional, at most 200 characters, the name on a German site;
- `short_name`, optional, at most 50 characters;
- `group`, a required term of the inventory groups (Vocabularies), protected;
- its chemical classes, terms of the chemical classes, kept as rows of `registry.SubstanceClass`, one per substance and class;
- `formula`, optional, at most 100 characters;
- `mw`, the molar mass in g/mol, optional, a decimal greater than zero with up to three places;
- `mw_override`, a flag, set where the substance as kept differs from its drawn structure, such as a salt or hydrate drawn without its counter-ion or water;
- `smiles`, optional text;
- `molfile`, optional text, a molfile with LF line endings, from which the lab draws the substance's structure image (Structure images);
- `cas`, optional, matching `^\d{2,7}-\d{2}-\d$` with a check digit that verifies, unique among substances when given;
- `note`, optional text.

While a substance has a molfile, every save sets its `formula` to the molecular formula RDKit writes for the whole molfile and, unless `mw_override` is set, its `mw` to the average molar mass RDKit derives from it, rounded half up to two places, whatever was given; with `mw_override` set, `mw` is as given. Without a molfile both are as given, and `mw_override` is cleared. A molfile from which RDKit derives no molar mass above zero, such as one of wildcard atoms only, is refused unless `mw_override` is set. A substance is a compound, or a mixture or solution taken as one. Its name is `name_de` when the language (web-app "Interface language") is German and it has one, else `name`. A substance cannot be deleted while a record refers to it.

#### Scenario: Name by language
- **WHEN** a substance has `name` `(E)-Cinnamic acid` and `name_de` `(E)-Zimtsäure`, and another only `name` `Acetophenone`
- **THEN** on a German site they show as `(E)-Zimtsäure` and `Acetophenone`, and on an English site as `(E)-Cinnamic acid` and `Acetophenone`

#### Scenario: Key fixed
- **WHEN** a signed-in user posts the edit form of the substance `cinnamic-acid` with the key `zimtsaeure`
- **THEN** the substance keeps the key `cinnamic-acid`

#### Scenario: CAS number checked
- **WHEN** a signed-in user posts a new substance with the CAS number `140-10-4`, and then one with `140-10-3` while another substance has it
- **THEN** each form shows an error at the CAS number and no substance is created

#### Scenario: Formula and molar mass from the structure
- **WHEN** a substance is saved with a molfile of (E)-cinnamic acid, the formula `C9H9O2` and the molar mass `150`; then with `mw_override` set and the molar mass `150`; then with `mw_override` cleared; then with its molfile removed and the molar mass `148,2`
- **THEN** after the first save it has the formula `C9H8O2` and the molar mass 148.16, after the second the formula `C9H8O2` and the molar mass 150, after the third 148.16 again, and after the fourth the formula `C9H8O2`, the molar mass 148.2 and no `mw_override`

### Requirement: Vocabularies
The `vocabulary` package SHALL keep four vocabularies, each term with a change history: the chemical classes (`Stoffklassen`, `Chemical classes`), the inventory groups (`Bestandsgruppen`, `Inventory groups`) and the projects (`Projekte`, `Projects`), each a tree whose terms may name a `parent` of the same vocabulary, and the reaction types (`Reaktionstypen`, `Reaction types`), a flat list. A term holds `key`, required, at most 50 characters, matching `^[a-z0-9]+(-[a-z0-9]+)*$`, unique in its vocabulary and fixed once the term is created; `label`, required, at most 100 characters, the label on an English site; and `label_de`, optional, at most 100 characters, the label on a German site. A term shows as `label_de` on a German site when it has one, else `label`. A term is never its own parent nor filed under a term filed under it, which the form and the admin refuse with an error at the parent. A term that a substance, a procedure or another term refers to cannot be deleted.

#### Scenario: No loop
- **WHEN** the group `starting-materials` is filed under `purchased`, and a signed-in user posts the edit form of `purchased` with the parent `starting-materials`
- **THEN** the form shows an error at the parent and `purchased` keeps no parent

#### Scenario: Term in use
- **WHEN** a staff user deletes in the admin the chemical class of a substance
- **THEN** the admin refuses, naming the substance, and the term remains

### Requirement: Registry pages
The registry's pages SHALL need no sign-in:

- `/lab/registry/` lists the substances under the heading `Substanzen` (`Substances`), ordered by name regardless of case, in a table with the columns `Name`, `Kurzname` (`Short name`), `Bestandsgruppe` (`Inventory group`), `Stoffklassen` (`Chemical classes`), `Summenformel` (`Formula`) and `Molmasse` (`Molar mass`), the name linking to the substance's page. The GET parameter `q`, from a search field labelled `Substanzen suchen` (`Search substances`), lists the substances in whose key, name, German name, short name or CAS number the text is found regardless of case. The GET parameters `group` and `class`, from the choices `Bestandsgruppe` (`Inventory group`) and `Stoffklasse` (`Chemical class`), each offering `Alle` (`All`) and the vocabulary's terms in the order of its page, list the substances filed under the term with that key or under a term filed below it, at any depth; a key that names no term lists none. The parameters narrow the list together, and the form keeps their values. For a signed-in user a link `Neue Substanz` (`New substance`) to the new-substance form.
- `/lab/registry/substances/<key>/` shows the substance's name as heading and its data in widgets (web-app "Widgets"):
  - `Verbindung` (`Compound`): when the substance has a structure image (Structure images), a `figure.structure` holding an `img` whose `src` is `/lab/registry/substances/<key>/structure.svg` and whose `alt` is `Strukturformel von <name>` (`Structure of <name>`), `<name>` its shown name; and its key, name, German name, short name, inventory group, linking to `/lab/registry/groups/`, chemical classes, formula, molar mass, SMILES, CAS number, note and article number, each `–` when it has none. The SMILES is followed by a copy button, shown only with scripts, that copies it and says so, or selects it where the browser refuses to copy.
  - `Gebinde` (`Containers`): its article's items, each with its article number and container size, linking to its page, and its number of containers, `<n> Gebinde` (`<n> containers`), and, when it has an article, a link `Artikelseite` (`Article page`) to the article's page (end-product-inventory "Article page"); `Chargen` (`Batches`): its batches, newest first as the batch list orders them, each linking to its page, with the amount in its open vessels by unit; and `Aufträge` (`Tasks`): its tasks, each linking to its page, with its state. Each reads `Keine` (`None`) when it has no row.
  - The following show only when they have a row:
    - `Hergestellt nach` (`Made by`): one row per specific procedure that is not withdrawn whose entry is not withdrawn and has the substance among its products, and one per such entry of a general procedure that is not withdrawn, by ID and then by entry position, each with `<ID> <title>`, the title the procedure's shown title; for an entry, `Eintrag <n>` (`entry <n>`), `<n>` its position; the product's yield, `<yield> %`, when it is known; and the procedure's status badge.
    - `Verwendet in` (`Used in`): one row per procedure that is not withdrawn with the substance among the substrates of an entry that is not withdrawn, by ID, with `<ID> <title>` and the badge.
    - `Synthesewege` (`Sequences`): one row per sequence that is not withdrawn whose target is the substance, by ID, with `<ID> <title>`, the title the sequence's shown title.
  - `Herstellungswege` (`Routes`), a collapsible widget, open when the page loads, shown only when the substance has a route tree: the tree (synthesis-routes "Routes in the lab"), each step written as `<ID> <title>`, then ` · Eintrag <n>` (` · entry <n>`) for an entry, then ` · <yield> %` when the yield is known, then ` · ` and the badge, followed by the substances it starts from, each linking its substance page with its shown name and followed by the steps it keeps, or, when it is cut off, by ` · weitere Stufen auf ihrer Seite` (` · more steps on its page`).

  For a signed-in user the page has a link `Bearbeiten` (`Edit`) to the substance's edit form.
  A procedure's shown title is its shown revision's title (procedures "Procedure records"), and a sequence's its title. Each `<ID>` of a procedure or sequence, in these widgets and in the route tree, links to the procedure's page (procedures "Procedure pages") or the sequence's page (procedures "Sequence pages and forms"). A yield is written as a number in the language's form, without a fractional part when it is whole. The status badge shows the procedure's state, `Entwurf` or `Geprüft` (`draft`, `checked`) (procedures "Procedure records"). An unknown key answers 404.
- `/lab/registry/<vocabulary>/`, `<vocabulary>` one of `chemical-classes`, `groups`, `projects`, `reaction-types`, `article-categories`, `recipients`, `suppliers` and `storage-places`, lists the vocabulary's terms under its name as heading, each term after its parent and its parent's earlier children, in key order among siblings (except `storage-places`, whose siblings follow end-product-inventory "Storage places"), indented by its depth, with the columns `Schlüssel` (`Key`), `Bezeichnung` (`Label`), `Bezeichnung deutsch` (`German label`), `Oberbegriff` (`Parent`), but no parent column for the reaction types, the article categories, the recipients and the suppliers, and `Verwendet` (`In use`), the number of records that name the term: substances for the chemical classes and the inventory groups, procedures, withdrawn ones included, for the projects and the reaction types, articles for the article categories, delivery notes and deliveries that name the term themselves for the recipients, a collected delivery counting for the recipient it was booked to even after its note's recipient changes, batches for the suppliers, items and vessels for the storage places; for a signed-in user, a link `Neuer Begriff` (`New term`) and each term's key linking to its edit form. Any other vocabulary answers 404.

#### Scenario: Substance list and search
- **WHEN** the demo data set is written and a test client requests `/lab/registry/?q=zimt`
- **THEN** the list holds `(E)-Zimtsäure` linking to `/lab/registry/substances/cinnamic-acid/`, and no substance whose names, key, short name and CAS number lack `zimt`

#### Scenario: Substance page
- **WHEN** the demo data set is written and a test client requests `/lab/registry/substances/cinnamic-acid/`
- **THEN** the page is headed `(E)-Zimtsäure`, its widget `Verbindung` holds the article number `CH-0012`, its widget `Gebinde` lists the article's items, and it links no path under `/compounds/`

#### Scenario: Procedures beside a substance
- **WHEN** the demo data set is written and a test client requests the pages of `acetylsalicylic-acid`, `salicylic-acid` and `1-biphenyl-4-yl-ethanol`
- **THEN** the first's widget `Hergestellt nach` holds one row: `OSDB-0002 Aspirin (Acetylsalicylsäure)`, `OSDB-0002` linking to `/lab/procedures/OSDB-0002/`, no entry, `75 %` and the badge `Entwurf`; its widget `Synthesewege` a row with `SEQ-0001`, linking to `/lab/sequences/SEQ-0001/`, and the sequence's title; and its widget `Herstellungswege` the step `OSDB-0002`, linking to its page, under it `salicylic-acid` and `acetic-anhydride` linking their substance pages, and under `salicylic-acid` the step `OSDB-0001` with ` · 80 % · `
- **AND** the second's widget `Hergestellt nach` holds `OSDB-0001` and its widget `Verwendet in` `OSDB-0002`, and it has no widget `Herstellungswege`
- **AND** the third's widget `Hergestellt nach` holds `OSDB-0005` with `90 %`, then `OSDB-0009` with `Eintrag 1` and `90 %`

#### Scenario: Filters of the list
- **WHEN** the inventory group `final-products` is filed under `synthesised`, the substance `a` is filed under `final-products`, `b` under `synthesised` and `c` under `purchased`, and a test client requests `/lab/registry/?group=synthesised`, then `?group=final-products`, then `?group=nope`
- **THEN** the first lists `a` and `b`, the second `a` alone and the third none

#### Scenario: Uses of a reaction type
- **WHEN** the reaction type `esterification` is named by two procedures, one of them withdrawn, and by no other record, and a test client requests `/lab/registry/reaction-types/`
- **THEN** the row of `esterification` reads `2` under `Verwendet`

#### Scenario: Structure on the page
- **WHEN** the demo data set is written and a test client requests the pages of `isopentyl-acetate` and `new-compound-7`
- **THEN** the first's widget `Verbindung` holds one `figure.structure` whose `img` has the `src` `/lab/registry/substances/isopentyl-acetate/structure.svg` and the `alt` `Strukturformel von Isopentylacetat`, and the second has no `figure.structure`

#### Scenario: Empty widgets of a substance
- **WHEN** a test client requests the page of a substance without article, batch, task, procedure, sequence or route
- **THEN** its widgets `Gebinde`, `Chargen` and `Aufträge` each read `Keine`, and it has no widget `Hergestellt nach`, `Verwendet in`, `Synthesewege` or `Herstellungswege`

#### Scenario: The article categories' page
- **WHEN** the article categories `esters` and `acids` exist, two articles name `esters`, and a test client requests `/lab/registry/article-categories/`
- **THEN** the page lists `acids` and `esters` in key order with their labels and German labels, no parent column, `esters` reading `2` under `Verwendet`, and a signed-in user sees `Neuer Begriff`

#### Scenario: The recipients' page
- **WHEN** the recipient `weber` is named by a delivery note and by an open delivery, and a test client requests `/lab/registry/recipients/`
- **THEN** the page lists `weber` with its labels, no parent column, and `2` under `Verwendet`

### Requirement: Registry forms
A signed-in user SHALL create and edit substances and terms through these forms, each saved with its change history:

- `/lab/registry/substances/new/` and `/lab/registry/substances/<key>/edit/`: the key, on the new form only; the name and German name; the short name; the inventory group, a choice of the inventory groups in the order of their page; the chemical classes, a multiple choice of the classes in that order (web-app "Searchable choices"), each offered as its label preceded by the labels of its parents, outermost first, joined by ` › `, at least one chosen; the formula, shown read-only with the note `aus der Strukturformel` (`from the structure`) and ignored on input while the substance keeps or is given a molfile, editable otherwise; the molar mass, likewise read-only from the structure unless the check box `Molmasse abweichend von der Strukturformel` (`Molar mass differs from the structure`), shown while the substance keeps or is given a molfile, is checked, which sets `mw_override` and makes the molar mass editable and kept as given; the SMILES; the CAS number; the note; and the structure, a file field `Strukturformel (Molfile)` (`Structure (molfile)`), with, on the edit form of a substance that has a molfile, a check box `Strukturformel entfernen` (`Remove structure`). A chosen file becomes the substance's molfile, its line endings made LF; the checked box removes the molfile; with neither, the molfile stays. After saving as a page, the substance's page opens, or a valid local `next` path on `/lab/registry/substances/new/` when given (external and protocol-relative values ignored); when saved in a sub-dialog, the answer carries the substance's `key` and formatted `label` (`<shown_name> · <key>`).
- `/lab/registry/<vocabulary>/new/` and `/lab/registry/<vocabulary>/<key>/edit/`: the key, on the new form only; the label and German label; and, for the trees, the parent, a choice of the vocabulary's terms without the term itself and the terms filed under it, or none; for the storage places, a box is no parent (end-product-inventory "Storage places"). After saving as a page, the vocabulary's page opens, or a valid local `next` path on `/lab/registry/<vocabulary>/new/` when given (external and protocol-relative values ignored); when `/lab/registry/<vocabulary>/new/` is opened in `#lab-subdialog`, it uses distinct sub-dialog field IDs, varies on `HX-Target`, and on save answers `204 No Content` with `lab-saved` carrying the term's `key` and `label` (its full path for tree vocabularies such as storage places, and its shown label for flat vocabularies such as suppliers) and queues no session message.

A key that breaks its pattern or is taken, a molar mass that is not a number above zero, a CAS number of the wrong form, with a wrong check digit or taken, and a structure file that is larger than 1 MB, is not UTF-8 text, holds a NUL character, or from which RDKit reads no molecule with at least one atom or, without the box `Molmasse abweichend von der Strukturformel` checked, derives no molar mass above zero, or that is chosen while the box is checked, show an error at their field and save nothing. A number may be entered with a decimal comma.

#### Scenario: New substance
- **WHEN** a signed-in user posts the new-substance form with the key `ethyl-acetate`, the name `Ethyl acetate`, the group `reagents`, the chemical class `esters` and the molar mass `88,11`
- **THEN** the substance exists with the molar mass 88.11, its history records its creation, and `/lab/registry/substances/ethyl-acetate/` opens

#### Scenario: New substance with next path and in a sub-dialog
- **WHEN** a signed-in user requests `/lab/registry/substances/new/?next=%2Flab%2Finventory%2Fend-products%2Fnew-article%2F` as a page and saves a valid substance, and requests `/lab/registry/substances/new/` targeting `#lab-subdialog-body` and saves another valid substance
- **THEN** the first redirects to `/lab/inventory/end-products/new-article/` (while `next=https://example.com/` is ignored), and the second uses distinct sub-dialog field IDs, answers `204 No Content` with `lab-saved` naming the substance's `key` and `label`, and queues no session message

#### Scenario: New term with next path and in a sub-dialog
- **WHEN** a signed-in user requests `/lab/registry/suppliers/new/?next=%2Flab%2Finventory%2Fbatches%2Fnew%2F%3Fsource%3Dbought` as a page and saves a valid supplier, requests `/lab/registry/suppliers/new/` targeting `#lab-subdialog-body` and saves another supplier, and requests `/lab/registry/storage-places/new/` targeting `#lab-subdialog-body` and saves a nested storage place under an existing parent
- **THEN** the first redirects to `/lab/inventory/batches/new/?source=bought` (while `next=https://example.com/` is ignored), the second uses distinct sub-dialog field IDs, answers `204 No Content` with `lab-saved` naming the supplier's `key` and shown `label`, and queues no session message, and the third answers `204 No Content` with `lab-saved` naming the place's `key` and full path as `label`

#### Scenario: No chemical class
- **WHEN** a signed-in user posts the new-substance form with no chemical class checked
- **THEN** the form shows an error at the chemical classes and no substance is created

#### Scenario: Bad key
- **WHEN** a signed-in user posts a new term of the projects with the key `Teaching 2`
- **THEN** the form shows an error at the key and no term is created

#### Scenario: The key group
- **WHEN** a signed-in user posts the new-substance form with the key `group` and otherwise the values of "New substance"
- **THEN** the substance `group` exists

#### Scenario: Structure from a file
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `acetone` with a molfile of acetone whose lines end in CR LF
- **THEN** `acetone` has that molfile with LF line endings, and `/lab/registry/substances/acetone/structure.svg` answers 200

#### Scenario: Not a molfile
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `new-compound-7`, which has no molfile, with a file holding `not a molfile`
- **THEN** the form shows an error at the structure and `new-compound-7` has no molfile

### Requirement: Registry in the admin
The admin SHALL list the substances and the terms of each vocabulary for staff, with search by key and names or labels and the change history of each record. Keys are read-only once a record exists, and a term's parent is refused as in the forms.

#### Scenario: Key read-only
- **WHEN** a staff user opens the admin's change page of a substance
- **THEN** its key shows read-only

### Requirement: Structure images
The lab SHALL draw a substance's structure image from its molfile with RDKit whenever the substance is saved with a molfile, through a form, the admin or the demo data, and keep the drawing with the substance until its molfile changes or is removed; the drawing is not part of the substance's change history. The drawing is an SVG document whose root element has a `viewBox`, in black on a white background, with the molfile's atom coordinates, or with coordinates RDKit computes when every atom lies at the origin. Text from the molfile, such as an atom alias, shows as text and adds no element. A substance has a structure image exactly when it has a molfile.

`GET /lab/registry/substances/<key>/structure.svg` answers the kept drawing as `image/svg+xml`, with no sign-in, the headers `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'` and `X-Content-Type-Options: nosniff`, and without drawing it again. A substance without a molfile, and an unknown key, answer 404.

#### Scenario: The demo's structure
- **WHEN** the demo data set is written and a test client that is not signed in requests `/lab/registry/substances/isopentyl-acetate/structure.svg`, then the same path of `new-compound-7` and of `no-such-substance`
- **THEN** the first answers 200 as `image/svg+xml` with both headers, its body parses as XML whose root is an SVG `svg` element with a `viewBox`, and every colour it names is black or white; the other two answer 404
- **AND** every demo substance with a SMILES has a molfile, which RDKit reads as a molecule of the substance's `formula`, and `new-compound-7`, which has no SMILES, has none

#### Scenario: Drawn when saved
- **WHEN** a test saves a substance with a molfile, requests its image twice, saves it with another molfile and requests its image again
- **THEN** RDKit drew twice, once at each save, and the third answer differs from the first two, which are equal

#### Scenario: Not in the history
- **WHEN** a signed-in user gives a substance a molfile through its edit form
- **THEN** the substance's newest history record holds the molfile and no drawing

#### Scenario: Markup in an atom alias
- **WHEN** a signed-in user saves a substance with a molfile whose first atom has the alias `<script>alert(1)</script>`
- **THEN** its image parses as XML and has no `script` element

### Requirement: Live substance list
`/lab/registry/` SHALL implement live list updates (web-app "Live lists") as a main list (web-app "Main lists"):

- Its filter form (`#filters`) updates `#item-rows` in place with `outerMorph`, each row carrying the stable `id="substance-row-<pk>"`. It updates `#substance-count`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph`. It uses `hx-get="/lab/registry/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, and scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`). It keeps its `method="get"` and `action="/lab/registry/"` with no fallback submit button.
- Its column header links update `#item-rows` in place with `hx-sync="#main:replace"`, and out of band `#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filters:outerMorph`, keeping their `href` fallbacks.
- When `group` or `class` holds a non-empty key that names no vocabulary term, the corresponding `<select>` SHALL keep that key as a selected `<option>`, so later live edits to `q` keep the unknown filter until the user explicitly selects `All`.
- Its view returns the complete page for plain GET requests, and varies on `HX-Request`. On HTMX GET responses it sets `HX-Push-Url` to `/lab/registry/` with:
  - trimmed non-empty `q`, `group`, and `class` parameters;
  - `sort` and `dir=desc` as web-app "Main lists" states;
  - the resolved `selected` substance key, omitted when the list is empty.
- `/lab/registry/substances/<key>/detail/` sets `HX-Replace-Url` on HTMX responses to the list URL with the active filters and `selected` naming the substance.

#### Scenario: Live filtering and canonical URL on the substance list
- **WHEN** a test client requests `/lab/registry/?q=+zimt+&group=+final-products+&class=`, `/lab/registry/?group=nope`, `/lab/registry/?group=nope&q=zimt`, `/lab/registry/?group=&q=zimt&sort=formula&dir=desc`, and `/lab/registry/?q=+` with `HX-Request: true`
- **AND** it requests `/lab/registry/?q=zimt` once without HTMX headers
- **THEN** all responses return complete page markup (`html`, `#main`, table, filter form) and vary on `HX-Request`
- **AND** `#filters` carries `hx-get="/lab/registry/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`), `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and disjoint `hx-select-oob="#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph"`
- **AND** populated `#item-rows` rows carry `id="substance-row-<pk>"` and `data-item` with the substance's key
- **AND** `/lab/registry/?group=nope` and `/lab/registry/?group=nope&q=zimt` render an empty `#item-rows` and a `#substance-count` of `0`, and keep `nope` as the selected `<option>` in `select[name="group"]`, whereas `/lab/registry/?group=&q=zimt&sort=formula&dir=desc` lists matching substances
- **AND** the five ordinary HTMX responses set `HX-Push-Url` to `/lab/registry/?q=zimt&group=final-products&selected=<resolved>`, `/lab/registry/?group=nope`, `/lab/registry/?q=zimt&group=nope`, `/lab/registry/?q=zimt&sort=formula&dir=desc&selected=<resolved>`, and `/lab/registry/?selected=<resolved>`, while the plain GET response omits `HX-Push-Url`

### Requirement: Substance details
The substance list SHALL be a main list (web-app "Main lists") whose details of a substance, `/lab/registry/substances/<key>/detail/`, need no sign-in and show:

- its name as heading, linking to its page;
- when it has a structure image (Structure images), the `figure.structure` of its page;
- its key, short name, inventory group, chemical classes, formula, molar mass, CAS number and article number, each `–` when it has none;
- its article's items in a table with the columns `Gebinde` and `Bestand` (`Container`, `Stock`), each with its article number and container size, linking to its page, and its number of containers;
- its batches, newest first as the batch list orders them, in a table with the columns `Charge`, `Datum` and `Bestand` (`Batch`, `Date`, `Stock`), each linking to its page, with its date and the amount in its open vessels by unit;
- its tasks in a table with the columns `Nr.` and `Status` (`No.`, `State`), each linking to its page, with its state;
- for each of the three tables that would have no row, `Keine` (`None`) in its place;
- a link `Substanzseite öffnen` (`Open substance page`) to the substance's page.

For a signed-in user the details also link `Bearbeiten` (`Edit`) to the substance's edit form.

#### Scenario: Details of a substance
- **WHEN** the demo data set is written and a test client requests `/lab/registry/?selected=cinnamic-acid`
- **THEN** `#item-detail` is headed `(E)-Zimtsäure` linking to `/lab/registry/substances/cinnamic-acid/`, shows the article number `CH-0012`, lists the article's items and the substance's batches, each linking to its page, and links `Substanzseite öffnen`

#### Scenario: Details of a bare substance
- **WHEN** a test client requests the substance list with `selected` naming a substance without article, batch or task
- **THEN** its details read `Keine` in place of each of the three tables

