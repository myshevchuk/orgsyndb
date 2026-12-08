## MODIFIED Requirements

### Requirement: Vocabularies
The `vocabulary` package SHALL keep four vocabularies, each term with a change history: the chemical classes (`Stoffklassen`, `Chemical classes`), the inventory groups (`Bestandsgruppen`, `Inventory groups`) and the projects (`Projekte`, `Projects`), each a tree whose terms may name a `parent` of the same vocabulary, and the reaction types (`Reaktionstypen`, `Reaction types`), a flat list. A term is known by its ID, the number the database gives it, and holds `label`, required, at most 100 characters, the label on an English site; and `label_de`, optional, at most 100 characters, the label on a German site. A term shows as `label_de` on a German site when it has one, else `label`. Two terms of one vocabulary filed under the same parent, or both under none, never show the same label on an English site nor on a German one, regardless of case, letters compared in lower case, and of surrounding spaces, a German label of spaces only counting as none; the database refuses such a pair however it is written, and the form and the admin refuse a term that would, with an error at the label when the English labels collide, and when the German ones collide at the German label, or at the label when the term has no German label. Wherever a page, list, form or message names a term, it shows its shown label, or its path where this specification says so, never its ID. A form's choice of a term posts the term's ID, and a query parameter that filters by a term names it by its ID. A term is never its own parent nor filed under a term filed under it, which the form and the admin refuse with an error at the parent. A term that a substance, a procedure or another term refers to cannot be deleted.

#### Scenario: No loop
- **WHEN** the group `Starting materials` is filed under `Purchased`, and a signed-in user posts the edit form of `Purchased` with the parent `Starting materials`
- **THEN** the form shows an error at the parent and `Purchased` keeps no parent

#### Scenario: Duplicate among siblings
- **WHEN** the storage locations `Schrank 1` and `Kühlschrank` exist, `Schrank 1` holding the compartment `Fach 1`, and a signed-in user posts a new storage place labelled ` fach 1 ` under `Schrank 1`, then one labelled `Fach 1` under `Kühlschrank`
- **THEN** the first form shows an error at the label and creates nothing, and the second creates the place

#### Scenario: Duplicate German label
- **WHEN** the recipient labelled `Weber group` with the German label `AK Weber` exists, and a signed-in user posts a new recipient labelled `AK Weber` without a German label, then one labelled `Weber lab` with the German label `ak weber`
- **THEN** the first form shows an error at the label, the second an error at the German label, and neither creates a recipient

#### Scenario: Duplicate on edit
- **WHEN** the reaction types `Oxidation` and `Reduction` exist, and a signed-in user posts the edit form of `Reduction` with the label `OXIDATION`, then the edit form of `Oxidation` with the label `Oxidation ` and a new German label
- **THEN** the first form shows an error at the label and `Reduction` keeps its label, and the second saves

#### Scenario: Term in use
- **WHEN** a staff user deletes in the admin the chemical class of a substance
- **THEN** the admin refuses, naming the substance, and the term remains

### Requirement: Registry pages
The registry's pages SHALL need no sign-in:

- `/registry/` lists the substances under the heading `Substanzen` (`Substances`), ordered by name regardless of case and then by ID, in a table with the columns `Name`, `Kurzname` (`Short name`), `Bestandsgruppe` (`Inventory group`), `Stoffklassen` (`Chemical classes`), `Summenformel` (`Formula`) and `Molmasse` (`Molar mass`), the name linking to the substance's page. The GET parameter `q`, from a search field labelled `Substanzen suchen` (`Search substances`), lists the substances in whose name, German name, short name or CAS number the text is found regardless of case. The GET parameters `group` and `class`, from the choices `Bestandsgruppe` (`Inventory group`) and `Stoffklasse` (`Chemical class`), each offering `Alle` (`All`) and the vocabulary's terms in the order of its page, list the substances filed under the term with that ID or under a term filed below it, at any depth; a value that names no term, a number or not, lists none. The parameters narrow the list together, and the form keeps their values. For a signed-in user a link `Neue Substanz` (`New substance`) to the new-substance form.
- `/registry/substances/<id>/`, `<id>` a substance's ID, shows the substance's name as heading and its data in widgets (web-app "Widgets"):
  - `Verbindung` (`Compound`): when the substance has a structure image (Structure images), a `figure.structure` holding an `img` whose `src` is `/registry/substances/<id>/structure.svg` and whose `alt` is `Strukturformel von <name>` (`Structure of <name>`), `<name>` its shown name; and its ID, name, German name, short name, inventory group, linking to `/registry/groups/`, chemical classes, formula, molar mass, SMILES, CAS number, note and article number, each `–` when it has none. The SMILES is followed by a copy button, shown only with scripts, that copies it and says so, or selects it where the browser refuses to copy.
  - `Gebinde` (`Containers`): its article's items, each with its article number and container size, linking to its page, and its number of containers, `<n> Gebinde` (`<n> containers`), and, when it has an article, a link `Artikelseite` (`Article page`) to the article's page (end-product-inventory "Article page"); `Chargen` (`Batches`): its batches, newest first as the batch list orders them, each linking to its page, with the amount in its open vessels by unit; and `Aufträge` (`Tasks`): its tasks, each linking to its page, with its state. Each reads `Keine` (`None`) when it has no row.
  - The following show only when they have a row:
    - `Hergestellt nach` (`Made by`): one row per specific procedure that is not withdrawn whose entry is not withdrawn and has the substance among its products, and one per such entry of a general procedure that is not withdrawn, by ID and then by entry position, each with `<ID> <title>`, the title the procedure's shown title; for an entry, `Eintrag <n>` (`entry <n>`), `<n>` its position; the product's yield, `<yield> %`, when it is known; and the procedure's status badge.
    - `Verwendet in` (`Used in`): one row per procedure that is not withdrawn with the substance among the substrates of an entry that is not withdrawn, by ID, with `<ID> <title>` and the badge.
    - `Synthesewege` (`Sequences`): one row per sequence that is not withdrawn whose target is the substance, by ID, with `<ID> <title>`, the title the sequence's shown title.
  - `Herstellungswege` (`Routes`), a collapsible widget, open when the page loads, shown only when the substance has a route tree: the tree (synthesis-routes "Routes in the lab"), each step written as `<ID> <title>`, then ` · Eintrag <n>` (` · entry <n>`) for an entry, then ` · <yield> %` when the yield is known, then ` · ` and the badge, followed by the substances it starts from, each linking its substance page with its shown name and followed by the steps it keeps, or, when it is cut off, by ` · weitere Stufen auf ihrer Seite` (` · more steps on its page`).

  For a signed-in user the page has a link `Bearbeiten` (`Edit`) to the substance's edit form.
  A procedure's shown title is its shown revision's title (procedures "Procedure records"), and a sequence's its title. Each `<ID>` of a procedure or sequence, in these widgets and in the route tree, links to the procedure's page (procedures "Procedure pages") or the sequence's page (procedures "Sequence pages and forms"). A yield is written as a number in the language's form, without a fractional part when it is whole. The status badge shows the procedure's state, `Entwurf` or `Geprüft` (`draft`, `checked`) (procedures "Procedure records"). A path whose `<id>` names no substance answers 404.
- `/registry/<vocabulary>/`, `<vocabulary>` one of `chemical-classes`, `groups`, `projects`, `reaction-types`, `article-categories`, `recipients`, `suppliers` and `storage-places`, lists the vocabulary's terms under its name as heading, each term after its parent and its parent's earlier children, siblings ordered by their shown label as web-app "Main lists" orders text and then by ID, indented by its depth, with the columns `Bezeichnung` (`Label`), `Bezeichnung deutsch` (`German label`), `Oberbegriff` (`Parent`), but no parent column for the reaction types, the article categories, the recipients and the suppliers, and `Verwendet` (`In use`), the number of records that name the term: substances for the chemical classes and the inventory groups, procedures, withdrawn ones included, for the projects and the reaction types, articles for the article categories, delivery notes and deliveries that name the term themselves for the recipients, a collected delivery counting for the recipient it was booked to even after its note's recipient changes, batches for the suppliers, items and vessels for the storage places; for a signed-in user, a link `Neuer Begriff` (`New term`) and each term's label linking to its edit form. Any other vocabulary answers 404.

#### Scenario: Substance list and search
- **WHEN** the demo data set is written and a test client requests `/registry/?q=zimt`
- **THEN** the list holds `(E)-Zimtsäure` linking to `/registry/substances/<id>/`, `<id>` its ID, and no substance whose names, short name and CAS number lack `zimt`

#### Scenario: Substance page
- **WHEN** the demo data set is written and a test client requests the page of `(E)-Cinnamic acid`, and `/registry/substances/0/` and `/registry/substances/zimt/`
- **THEN** the page is headed `(E)-Zimtsäure`, its widget `Verbindung` holds the substance's ID and the article number `CH-0012`, its widget `Gebinde` lists the article's items, and it links no path under `/compounds/`; the other two answer 404

#### Scenario: Procedures beside a substance
- **WHEN** the demo data set is written and a test client requests the pages of `Acetylsalicylic acid`, `Salicylic acid` and `1-(Biphenyl-4-yl)ethanol`
- **THEN** the first's widget `Hergestellt nach` holds one row: `OSDB-0002 Aspirin (Acetylsalicylsäure)`, `OSDB-0002` linking to `/procedures/OSDB-0002/`, no entry, `75 %` and the badge `Entwurf`; its widget `Synthesewege` a row with `SEQ-0001`, linking to `/sequences/SEQ-0001/`, and the sequence's title; and its widget `Herstellungswege` the step `OSDB-0002`, linking to its page, under it `Salicylic acid` and `Acetic anhydride` linking their substance pages, and under `Salicylic acid` the step `OSDB-0001` with ` · 80 % · `
- **AND** the second's widget `Hergestellt nach` holds `OSDB-0001` and its widget `Verwendet in` `OSDB-0002`, and it has no widget `Herstellungswege`
- **AND** the third's widget `Hergestellt nach` holds `OSDB-0005` with `90 %`, then `OSDB-0009` with `Eintrag 1` and `90 %`

#### Scenario: Filters of the list
- **WHEN** the inventory group `Final products` is filed under `Synthesised`, the substance `a` is filed under `Final products`, `b` under `Synthesised` and `c` under `Purchased`, and a test client requests `/registry/?group=<s>`, then `?group=<f>`, then `?group=nope`, then `?group=<n>`, `<s>` and `<f>` the IDs of `Synthesised` and `Final products` and `<n>` a number that is no group's ID
- **THEN** the first lists `a` and `b`, the second `a` alone, and the third and fourth none

#### Scenario: Uses of a reaction type
- **WHEN** the reaction type `esterification` is named by two procedures, one of them withdrawn, and by no other record, and a test client requests `/registry/reaction-types/`
- **THEN** the row of `esterification` reads `2` under `Verwendet`

#### Scenario: Structure on the page
- **WHEN** the demo data set is written and a test client requests the pages of `Isopentyl acetate` and `New compound 7`
- **THEN** the first's widget `Verbindung` holds one `figure.structure` whose `img` has the `src` `/registry/substances/<id>/structure.svg`, `<id>` its ID, and the `alt` `Strukturformel von Isopentylacetat`, and the second has no `figure.structure`

#### Scenario: Empty widgets of a substance
- **WHEN** a test client requests the page of a substance without article, batch, task, procedure, sequence or route
- **THEN** its widgets `Gebinde`, `Chargen` and `Aufträge` each read `Keine`, and it has no widget `Hergestellt nach`, `Verwendet in`, `Synthesewege` or `Herstellungswege`

#### Scenario: The article categories' page
- **WHEN** the article categories labelled `Esters` and `Acids` exist without German labels, two articles name `Esters`, and a test client requests `/registry/article-categories/`
- **THEN** the page lists `Acids` before `Esters` with their labels and German labels, no ID and no parent column, `Esters` reading `2` under `Verwendet`, and a signed-in user sees `Neuer Begriff` and `Esters` linking to `/registry/article-categories/<id>/edit/`, `<id>` its ID

#### Scenario: The recipients' page
- **WHEN** the recipient `AK Weber` is named by a delivery note and by an open delivery, and a test client requests `/registry/recipients/`
- **THEN** the page lists `AK Weber` with its labels, no parent column, and `2` under `Verwendet`

### Requirement: Registry forms
A signed-in user SHALL create and edit substances and terms through these forms, each saved with its change history:

- `/registry/substances/new/` and `/registry/substances/<id>/edit/`: the name and German name; the short name; the inventory group, a choice of the inventory groups in the order of their page; the chemical classes, a multiple choice of the classes in that order (web-app "Searchable choices"), each offered as its label preceded by the labels of its parents, outermost first, joined by ` › `, at least one chosen; the formula, shown read-only with the note `aus der Strukturformel` (`from the structure`) and ignored on input while the substance keeps or is given a molfile, editable otherwise; the molar mass, likewise read-only from the structure unless the check box `Molmasse abweichend von der Strukturformel` (`Molar mass differs from the structure`), shown while the substance keeps or is given a molfile, is checked, which sets `mw_override` and makes the molar mass editable and kept as given; the SMILES; the CAS number; the note; and the structure, a file field `Strukturformel (Molfile)` (`Structure (molfile)`), with, on the edit form of a substance that has a molfile, a check box `Strukturformel entfernen` (`Remove structure`). A chosen file becomes the substance's molfile, its line endings made LF; the checked box removes the molfile; with neither, the molfile stays. After saving as a page, the substance's page opens, or a valid local `next` path on `/registry/substances/new/` when given (external and protocol-relative values ignored); when saved in a sub-dialog, the answer carries the substance's ID as `key` and the formatted `label` (`<shown_name> · ID <id>`).
- `/registry/<vocabulary>/new/` and `/registry/<vocabulary>/<id>/edit/`, `<id>` a term's ID: the label and German label; and, for the trees, the parent, a choice of the vocabulary's terms without the term itself and the terms filed under it, or none; for the storage places, a box is no parent (end-product-inventory "Storage places"). After saving as a page, the vocabulary's page opens, or a valid local `next` path on `/registry/<vocabulary>/new/` when given (external and protocol-relative values ignored); when `/registry/<vocabulary>/new/` is opened in `#lab-subdialog`, it uses distinct sub-dialog field IDs, varies on `HX-Target`, and on save answers `204 No Content` with `lab-saved` carrying the term's ID as `key` and its `label` (its full path for tree vocabularies such as storage places, and its shown label for flat vocabularies such as suppliers) and queues no session message. A path whose `<id>` names no term of the vocabulary answers 404.

A term that would show the same label as a sibling (Vocabularies), a molar mass that is not a number above zero, a CAS number of the wrong form or with a wrong check digit, and a structure file that is larger than 1 MB, is not UTF-8 text, holds a NUL character, or from which RDKit reads no molecule with at least one atom or, without the box `Molmasse abweichend von der Strukturformel` checked, derives no molar mass above zero, or that is chosen while the box is checked, show an error at their field and save nothing. A number may be entered with a decimal comma.

A substance form whose fields are otherwise valid warns of possible duplicates: other substances one of whose `name` and `name_de` equals one of the substance's, regardless of case and of surrounding spaces, or whose CAS number or formula equals the substance's, its formula being the one the save would keep (Substances); empty values match nothing. On the edit form a value counts only when it differs from the substance's stored value, compared the same way: a name only when it differs regardless of case and of surrounding spaces, the formula only when the one the save would keep differs from the stored formula, however the molfile changes; a substance that shares only values that do not count is not listed, and a listed substance is followed only by the values that count. While there is such a substance, the form saves nothing and shows again with the warning `Mögliche Dublette` (`Possible duplicate`), listing each such substance as `<shown_name> · ID <id>`, linking to its page, followed by what it shares, among `Name`, `CAS-Nummer` (`CAS number`) and `Summenformel` (`Formula`), and with a check box `Trotzdem speichern` (`Save anyway`); posted with that box checked, the form saves without the warning. The form shown with the warning keeps the post's input, a chosen structure file included: posted again with the box checked and no new file, it saves the structure of the file chosen before. In a sub-dialog the form shows again in the sub-dialog.

#### Scenario: New substance
- **WHEN** a signed-in user posts the new-substance form with the name `Ethyl acetate`, the group `<reagents>`, the chemical class `<esters>` and the molar mass `88,11`, a term's name in angle brackets in a post, such as `<reagents>`, standing for that term's ID
- **THEN** the substance exists with the molar mass 88.11, its history records its creation, and `/registry/substances/<id>/` opens, `<id>` its ID

#### Scenario: New substance with next path and in a sub-dialog
- **WHEN** a signed-in user requests `/registry/substances/new/?next=%2Finventory%2Fend-products%2Fnew-article%2F` as a page and saves a valid substance, and requests `/registry/substances/new/` targeting `#lab-subdialog-body` and saves another valid substance
- **THEN** the first redirects to `/inventory/end-products/new-article/` (while `next=https://example.com/` is ignored), and the second uses distinct sub-dialog field IDs, answers `204 No Content` with `lab-saved` naming the substance's ID as `key` and its `label`, and queues no session message

#### Scenario: New term with next path and in a sub-dialog
- **WHEN** a signed-in user requests `/registry/suppliers/new/?next=%2Finventory%2Fbatches%2Fnew%2F%3Fsource%3Dbought` as a page and saves a valid supplier, requests `/registry/suppliers/new/` targeting `#lab-subdialog-body` and saves another supplier, and requests `/registry/storage-places/new/` targeting `#lab-subdialog-body` and saves a nested storage place under an existing parent
- **THEN** the first redirects to `/inventory/batches/new/?source=bought` (while `next=https://example.com/` is ignored), the second uses distinct sub-dialog field IDs, answers `204 No Content` with `lab-saved` naming the supplier's ID as `key` and its shown `label`, and queues no session message, and the third answers `204 No Content` with `lab-saved` naming the place's ID as `key` and its full path as `label`

#### Scenario: No chemical class
- **WHEN** a signed-in user posts the new-substance form with no chemical class checked
- **THEN** the form shows an error at the chemical classes and no substance is created

#### Scenario: Term by ID
- **WHEN** the project `Teaching` exists, and a signed-in user requests `/registry/projects/<id>/edit/`, `<id>` its ID, then `/registry/projects/teaching/edit/`, then `/registry/groups/<id>/edit/` when no inventory group has that ID
- **THEN** the first shows the form with the label `Teaching` and no key field, and the second and third answer 404

#### Scenario: Possible duplicate
- **WHEN** the demo data set is written and a signed-in user posts the new-substance form with the name `aceTONE ` and otherwise the values of "New substance", then the same with `Trotzdem speichern` checked
- **THEN** the first answer shows `Mögliche Dublette` with `Aceton · ID <id>`, `<id>` the ID of `Acetone`, linking to its page and followed by `Name`, and creates no substance; the second creates it

#### Scenario: Duplicate already there
- **WHEN** two substances share the CAS number `64-17-5`, and a signed-in user posts the edit form of one of them changing only its note
- **THEN** the form saves without a warning

#### Scenario: Edit adds a name match
- **WHEN** the substances `A` and `B` share the CAS number `64-17-5`, a substance `Ethanol` exists, and a signed-in user posts the edit form of `A` changing its name to `ethanol`, then the edit form of `Ethanol` changing its name to `ETHANOL`
- **THEN** the first answer shows `Mögliche Dublette` listing `Ethanol` followed by `Name` alone and not listing `B`, and saves nothing; the second saves without a warning

#### Scenario: Edit changes the structure
- **WHEN** a substance with a molfile of formula `C2H6O` and another substance with the formula `C3H8O` exist, and a signed-in user posts the edit form of the first with a new molfile of formula `C2H6O`, then with a molfile of formula `C3H8O`
- **THEN** the first post saves without a warning, and the second shows `Mögliche Dublette` naming the other substance followed by `Summenformel` and saves nothing

#### Scenario: Structure kept through the warning
- **WHEN** a signed-in user posts the new-substance form with a structure file of formula `C9H8O2` while `(E)-Cinnamic acid` has that formula, and then posts the form shown with `Trotzdem speichern` checked and no file chosen
- **THEN** the first answer saves nothing, and the second creates the substance with the molfile of that file and the formula `C9H8O2`

#### Scenario: Shared formula
- **WHEN** the demo data set is written and a signed-in user posts the new-substance form with the name `Isomer`, the formula `C9H8O2` and otherwise the values of "New substance"
- **THEN** the form shows `Mögliche Dublette` naming `(E)-Zimtsäure · ID <id>` followed by `Summenformel`, and creates no substance

#### Scenario: Structure from a file
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `Acetone` with a molfile of acetone whose lines end in CR LF
- **THEN** `Acetone` has that molfile with LF line endings, and `/registry/substances/<id>/structure.svg`, `<id>` its ID, answers 200

#### Scenario: Not a molfile
- **WHEN** the demo data set is written and a signed-in user posts the edit form of `New compound 7`, which has no molfile, with a file holding `not a molfile`
- **THEN** the form shows an error at the structure and `New compound 7` has no molfile

### Requirement: Registry in the admin
The admin SHALL list the substances and the terms of each vocabulary for staff, with search by names or labels, and the change history of each record. A term's parent and a term that would show the same label as a sibling are refused as in the forms (Vocabularies). The admin saves a substance without the warning of possible duplicates (Registry forms).

#### Scenario: Duplicate in the admin
- **WHEN** the chemical class `Esters` exists without a parent, and a staff user adds in the admin a chemical class labelled `ESTERS` without a parent
- **THEN** the admin shows an error at the label and adds no class

#### Scenario: Substance search
- **WHEN** a staff user searches the admin's substances for `zimt`
- **THEN** the list holds `(E)-Cinnamic acid`

### Requirement: Live substance list
`/registry/` SHALL implement live list updates (web-app "Live lists") as a main list (web-app "Main lists"):

- Its filter form (`#filters`) updates `#item-rows` in place with `outerMorph`, each row carrying the stable `id="substance-row-<pk>"`. It updates `#substance-count`, `#item-head`, `#item-detail` and `#filter-selected` out of band with `#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph`. It uses `hx-get="/registry/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, and scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`). It keeps its `method="get"` and `action="/registry/"` with no fallback submit button.
- Its column header links update `#item-rows` in place with `hx-sync="#main:replace"`, and out of band `#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filters:outerMorph`, keeping their `href` fallbacks.
- When `group` or `class` holds a non-empty value that names no vocabulary term, the corresponding `<select>` SHALL keep that value as a selected `<option>`, so later live edits to `q` keep the unknown filter until the user explicitly selects `All`.
- Its view returns the complete page for plain GET requests, and varies on `HX-Request`. On HTMX GET responses it sets `HX-Push-Url` to `/registry/` with:
  - trimmed non-empty `q`, `group`, and `class` parameters;
  - `sort` and `dir=desc` as web-app "Main lists" states;
  - the resolved `selected` substance ID, omitted when the list is empty.
- `/registry/substances/<id>/detail/` sets `HX-Replace-Url` on HTMX responses to the list URL with the active filters and `selected` naming the substance.

#### Scenario: Live filtering and canonical URL on the substance list
- **WHEN** a test client requests `/registry/?q=+zimt+&group=+<f>+&class=`, `<f>` the ID of the inventory group `Final products`, `/registry/?group=nope`, `/registry/?group=nope&q=zimt`, `/registry/?group=&q=zimt&sort=formula&dir=desc`, and `/registry/?q=+` with `HX-Request: true`
- **AND** it requests `/registry/?q=zimt` once without HTMX headers
- **THEN** all responses return complete page markup (`html`, `#main`, table, filter form) and vary on `HX-Request`
- **AND** `#filters` carries `hx-get="/registry/"`, `hx-push-url="true"`, `hx-sync="#main:replace"`, scoped triggers (`submit`, `search from:#filter-q`, `input delay:200ms from:#filter-q`, `change target:select`), `hx-target="#item-rows"`, `hx-select="#item-rows"`, `hx-swap="outerMorph"`, and disjoint `hx-select-oob="#substance-count:outerMorph,#item-head:outerMorph,#item-detail:outerMorph,#filter-selected:outerMorph"`
- **AND** populated `#item-rows` rows carry `id="substance-row-<pk>"` and `data-item` with the substance's ID
- **AND** `/registry/?group=nope` and `/registry/?group=nope&q=zimt` render an empty `#item-rows` and a `#substance-count` of `0`, and keep `nope` as the selected `<option>` in `select[name="group"]`, whereas `/registry/?group=&q=zimt&sort=formula&dir=desc` lists matching substances
- **AND** the five ordinary HTMX responses set `HX-Push-Url` to `/registry/?q=zimt&group=<f>&selected=<resolved>`, `/registry/?group=nope`, `/registry/?q=zimt&group=nope`, `/registry/?q=zimt&sort=formula&dir=desc&selected=<resolved>`, and `/registry/?selected=<resolved>`, while the plain GET response omits `HX-Push-Url`

