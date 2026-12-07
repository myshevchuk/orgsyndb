## MODIFIED Requirements

### Requirement: Registry pages
The registry's pages SHALL need no sign-in:

- `/lab/registry/` lists the substances under the heading `Substanzen` (`Substances`), ordered by name regardless of case, in a table with the columns `Name`, `Kurzname` (`Short name`), `Bestandsgruppe` (`Inventory group`), `Stoffklassen` (`Chemical classes`), `Summenformel` (`Formula`) and `Molmasse` (`Molar mass`), the name linking to the substance's page. The GET parameter `q`, from a search field labelled `Substanzen suchen` (`Search substances`), lists the substances in whose key, name, German name, short name or CAS number the text is found regardless of case. The GET parameters `group` and `class`, from the choices `Bestandsgruppe` (`Inventory group`) and `Stoffklasse` (`Chemical class`), each offering `Alle` (`All`) and the vocabulary's terms in the order of its page, list the substances filed under the term with that key or under a term filed below it, at any depth; a key that names no term lists none. The parameters narrow the list together, and the form keeps their values. For a signed-in user a link `Neue Substanz` (`New substance`) to the new-substance form.
- `/lab/registry/substances/<key>/` shows the substance's name as heading and its data in widgets (web-app "Widgets"):
  - `Verbindung` (`Compound`): when the substance has a structure image (Structure images), a `figure.structure` holding an `img` whose `src` is `/lab/registry/substances/<key>/structure.svg` and whose `alt` is `Strukturformel von <name>` (`Structure of <name>`), `<name>` its shown name; and its key, name, German name, short name, inventory group, linking to `/lab/registry/groups/`, chemical classes, formula, molar mass, SMILES, CAS number, note and article number, each `–` when it has none. The SMILES is followed by a copy button, shown only with scripts, that copies it and says so, or selects it where the browser refuses to copy.
  - `Gebinde` (`Containers`): its article's items, each with its article number and container size, linking to its page, and its number of containers, `<n> Gebinde` (`<n> containers`), and, when it has an article, a link `Artikelseite` (`Article page`) to the article's page (end-product-inventory "Article page"); `Chargen` (`Batches`): its batches, newest first as the batch list orders them, each linking to its page, with the amount in its open vessels by unit; and `Aufträge` (`Tasks`): its tasks, each linking to its page, with its state. Each reads `Keine` (`None`) when it has no row.
  - The following show only when they have a row:
    - `Hergestellt nach` (`Made by`): one row per specific procedure that is not withdrawn whose entry is not withdrawn and has the substance among its products, and one per such entry of a general procedure that is not withdrawn, by ID and then by entry position, each with `<ID> <title>`, the title the procedure's shown title, as text; for an entry, `Eintrag <n>` (`entry <n>`), `<n>` its position; the product's yield, `<yield> %`, when it is known; and the procedure's status badge.
    - `Verwendet in` (`Used in`): one row per procedure that is not withdrawn with the substance among the substrates of an entry that is not withdrawn, by ID, with `<ID> <title>` and the badge.
    - `Synthesewege` (`Sequences`): one row per sequence that is not withdrawn whose target is the substance, by ID, with `<ID> <title>`, the title the sequence's shown title, as text.
  - `Herstellungswege` (`Routes`), a collapsible widget, open when the page loads, shown only when the substance has a route tree: the tree (synthesis-routes "Routes in the lab"), each step written as `<ID> <title>`, then ` · Eintrag <n>` (` · entry <n>`) for an entry, then ` · <yield> %` when the yield is known, then ` · ` and the badge, followed by the substances it starts from, each linking its substance page with its shown name and followed by the steps it keeps, or, when it is cut off, by ` · weitere Stufen auf ihrer Seite` (` · more steps on its page`).

  For a signed-in user the page has a link `Bearbeiten` (`Edit`) to the substance's edit form.
  A procedure's shown title is `title_de` in German when it has one, else `title`, and so is a sequence's. No procedure or sequence is a link. A yield is written as a number in the language's form, without a fractional part when it is whole. The status badge reads `Entwurf`, `Geprüft` or `Zurückgezogen` (`draft`, `checked`, `retired`), and a procedure without a status has none. An unknown key answers 404.
- `/lab/registry/<vocabulary>/`, `<vocabulary>` one of `chemical-classes`, `groups`, `projects`, `reaction-types`, `article-categories`, `recipients`, `suppliers` and `storage-places`, lists the vocabulary's terms under its name as heading, each term after its parent and its parent's earlier children, in key order among siblings (except `storage-places`, whose siblings follow end-product-inventory "Storage places"), indented by its depth, with the columns `Schlüssel` (`Key`), `Bezeichnung` (`Label`), `Bezeichnung deutsch` (`German label`), `Oberbegriff` (`Parent`), but no parent column for the reaction types, the article categories, the recipients and the suppliers, and `Verwendet` (`In use`), the number of records that name the term: substances for the chemical classes and the inventory groups, procedures, withdrawn ones included, for the projects and the reaction types, articles for the article categories, delivery notes and deliveries that name the term themselves for the recipients, a collected delivery counting for the recipient it was booked to even after its note's recipient changes, batches for the suppliers, items and vessels for the storage places; for a signed-in user, a link `Neuer Begriff` (`New term`) and each term's key linking to its edit form. Any other vocabulary answers 404.

#### Scenario: Substance list and search
- **WHEN** the demo data set is written and a test client requests `/lab/registry/?q=zimt`
- **THEN** the list holds `(E)-Zimtsäure` linking to `/lab/registry/substances/cinnamic-acid/`, and no substance whose names, key, short name and CAS number lack `zimt`

#### Scenario: Substance page
- **WHEN** the demo data set is written and a test client requests `/lab/registry/substances/cinnamic-acid/`
- **THEN** the page is headed `(E)-Zimtsäure`, its widget `Verbindung` holds the article number `CH-0012`, its widget `Gebinde` lists the article's items, and it links no path under `/compounds/`

#### Scenario: Procedures beside a substance
- **WHEN** the demo data set is written and a test client requests the pages of `acetylsalicylic-acid`, `salicylic-acid` and `1-biphenyl-4-yl-ethanol`
- **THEN** the first's widget `Hergestellt nach` holds one row: `OSDB-0002 Aspirin (Acetylsalicylsäure)`, no link, no entry, `75 %` and the badge `Entwurf`; its widget `Synthesewege` a row with `SEQ-0001` and the sequence's title, no link; and its widget `Herstellungswege` the step `OSDB-0002`, under it `salicylic-acid` and `acetic-anhydride` linking their substance pages, and under `salicylic-acid` the step `OSDB-0001` with ` · 80 % · `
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

## REMOVED Requirements

### Requirement: Snapshot
**Reason**: The registry snapshot existed for the builder, and the old collection layout for the static collection; both are removed (owner, 2026-12-07).

**Migration**: None: `/lab/registry/snapshot.json` is gone.

### Requirement: Loading a registry
**Reason**: The registry snapshot existed for the builder, and the old collection layout for the static collection; both are removed (owner, 2026-12-07).

**Migration**: None: the demo data writes its registry itself (lab-demo "Demo data command").

### Requirement: Importing a collection's registry
**Reason**: The registry snapshot existed for the builder, and the old collection layout for the static collection; both are removed (owner, 2026-12-07).

**Migration**: None.
