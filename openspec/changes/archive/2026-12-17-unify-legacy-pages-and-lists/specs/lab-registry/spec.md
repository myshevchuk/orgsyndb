## MODIFIED Requirements

### Requirement: Registry pages
The registry's pages SHALL need no sign-in:

- `/registry/` lists the substances under the heading `Substanzen` (`Substances`), ordered by name regardless of case and then by ID, in a table with the columns `Name`, `Bestandsgruppe` (`Inventory group`), `Stoffklassen` (`Chemical classes`), `Summenformel` (`Formula`) and `Molmasse` (`Molar mass`), the name linking to the substance's page, followed, for a substance with a short name, by ` · <short name>`. The GET parameter `q`, from a search field labelled `Substanzen suchen` (`Search substances`), lists the substances in whose name, German name, short name or CAS number the text is found regardless of case. The GET parameters `group` and `class`, from the choices `Bestandsgruppe` (`Inventory group`) and `Stoffklasse` (`Chemical class`), each offering `Alle` (`All`) and the vocabulary's terms in the order of its page, list the substances filed under the term with that ID or under a term filed below it, at any depth; a value that names no term, a number or not, lists none. The parameters narrow the list together, and the form keeps their values. For a signed-in user a link `Neue Substanz` (`New substance`) to the new-substance form.
- `/registry/substances/<id>/`, `<id>` a substance's ID, shows the substance's name as heading and its data in widgets (web-app "Widgets"):
  - `Verbindung` (`Compound`): when the substance has a structure image (Structure images), a `figure.structure` holding an `img` whose `src` is `/registry/substances/<id>/structure.svg` and whose `alt` is `Strukturformel von <name>` (`Structure of <name>`), `<name>` its shown name; and its ID, name, German name, short name, inventory group, linking to the substance list filtered by it, `/registry/?group=<id>`, `<id>` the group's ID, chemical classes, formula, molar mass, SMILES, CAS number, note and article number, each `–` when it has none. The SMILES is followed by a copy button, shown only with scripts, that copies it and says so, or selects it where the browser refuses to copy.
  - `Gebinde` (`Containers`): its article's items, each with its article number and container size, linking to its page, and its number of containers, `<n> Gebinde` (`<n> containers`), and, when it has an article, a link `Artikelseite` (`Article page`) to the article's page (end-product-inventory "Article page"); `Chargen` (`Batches`): its batches, newest first as the batch list orders them, each linking to its page, with the amount in its open vessels by unit; and `Aufträge` (`Orders`): its orders, each linking to its page, with its state. Each reads `Keine` (`None`) when it has no row.
  - The following show only when they have a row:
    - `Hergestellt nach` (`Made by`): one row per specific procedure that is not withdrawn whose entry is not withdrawn and has the substance among its products, and one per such entry of a general procedure that is not withdrawn, by ID and then by entry position, each with `<ID> <title>`, the title the procedure's shown title; for an entry, `Eintrag <n>` (`entry <n>`), `<n>` its position; the product's yield, `<yield> %`, when it is known; and the procedure's status badge.
    - `Verwendet in` (`Used in`): one row per procedure that is not withdrawn with the substance among the substrates of an entry that is not withdrawn, by ID, with `<ID> <title>` and the badge.
    - `Synthesewege` (`Sequences`): one row per sequence that is not withdrawn whose target is the substance, by ID, with `<ID> <title>`, the title the sequence's shown title.
  - `Herstellungswege` (`Routes`), a collapsible widget, open when the page loads, shown only when the substance has a route tree: the tree (synthesis-routes "Routes in the lab"), each step written as `<ID> <title>`, then ` · Eintrag <n>` (` · entry <n>`) for an entry, then ` · <yield> %` when the yield is known, then ` · ` and the badge, followed by the substances it starts from, each linking its substance page with its shown name and followed by the steps it keeps, or, when it is cut off, by ` · weitere Stufen auf ihrer Seite` (` · more steps on its page`).

  For a signed-in user the page has a link `Bearbeiten` (`Edit`) to the substance's edit form.

Wherever these pages and the substance details (Substance details) show a formula, each run of digits in it that follows a letter or a closing bracket is written as a subscript, `sub`, so that `C9H8O2` shows as C<sub>9</sub>H<sub>8</sub>O<sub>2</sub>; the list's `Summenformel` column sorts by the formula's plain text.
  A procedure's shown title is its shown revision's title (procedures "Procedure records"), and a sequence's its title. Each `<ID>` of a procedure or sequence, in these widgets and in the route tree, links to the procedure's page (procedures "Procedure pages") or the sequence's page (procedures "Sequence pages and forms"). A yield is written as a number in the language's form, without a fractional part when it is whole. The status badge shows the procedure's state, `Entwurf` or `Geprüft` (`draft`, `checked`) (procedures "Procedure records"). A path whose `<id>` names no substance answers 404.

#### Scenario: Substance list and search
- **WHEN** the demo data set is written and a test client requests `/registry/?q=zimt`
- **THEN** the list holds `(E)-Zimtsäure` linking to `/registry/substances/<id>/`, `<id>` its ID, and no substance whose names, short name and CAS number lack `zimt`

#### Scenario: Short name and formula in the list
- **WHEN** the database holds the substance `Essigsäure` with the short name `AcOH` and the formula `C2H4O2`, and a substance without a short name, and a test client requests `/registry/`, then `/registry/?q=acoh` and `/registry/?sort=formula`
- **THEN** the first list's row of `Essigsäure` shows `Essigsäure · AcOH`, `Essigsäure` linking to its page, and its formula as `C`, `sub` `2`, `H`, `sub` `4`, `O`, `sub` `2`, the other row shows its name alone, and the table has no column `Kurzname`
- **AND** the second lists `Essigsäure`, and the third orders the rows by their formulas' plain text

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

#### Scenario: Structure on the page
- **WHEN** the demo data set is written and a test client requests the pages of `Isopentyl acetate` and `New compound 7`
- **THEN** the first's widget `Verbindung` holds one `figure.structure` whose `img` has the `src` `/registry/substances/<id>/structure.svg`, `<id>` its ID, and the `alt` `Strukturformel von Isopentylacetat`, and the second has no `figure.structure`

#### Scenario: Empty widgets of a substance
- **WHEN** a test client requests the page of a substance without article, batch, order, procedure, sequence or route
- **THEN** its widgets `Gebinde`, `Chargen` and `Aufträge` each read `Keine`, and it has no widget `Hergestellt nach`, `Verwendet in`, `Synthesewege` or `Herstellungswege`
