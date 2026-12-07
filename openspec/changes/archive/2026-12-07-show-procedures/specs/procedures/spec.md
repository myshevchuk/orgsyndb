## MODIFIED Requirements

### Requirement: Procedure pages
`/lab/procedures/<ID>/` SHALL show the procedure's shown revision; `/lab/procedures/<ID>/draft/` its draft, answering 404 when it has none; and `/lab/procedures/<ID>/revisions/<n>/` its revision `<n>`. An unknown ID or number answers 404. Each shows, headed by `<ID> <title>`, the title the revision's:

- the procedure's state as a badge, and `Revision <n>`, followed for a checked revision by `geprüft von <name> am <date>` (`checked by <name> on <date>`), `<name>` the account's display name, and for a draft revision of a procedure whose state is not `Entwurf` by `(Entwurf)` (`(draft)`);
- `Angaben` (`Details`): reaction type; `Allgemeine Vorschrift` (`General procedure`), `ja` or `nein` (`yes`, `no`); project; journal entry; scale; working time, `<hours> h`; `Schutzgas` (`Inert atmosphere`), `ja` or `nein`; and the revision's authors' display names in their order; each `–` when it has none;
- `Anwendungsbereich` (`Scope`): the procedure's scope entries that are not withdrawn, in their order, each with its signature, for a general procedure `Eintrag <n>` (`Entry <n>`), its substrates and its products with their yields, each substance linking to its page;
- `Reagenzien` (`Reagents`): the reagents (Reagent rows);
- the sections in the order `Zusammenfassung` (`Summary`), `Durchführung` (`Procedure`), `Aufarbeitung und Reinigung` (`Workup and purification`), `Charakterisierung` (`Characterization`), `Anmerkungen` (`Notes`), `Gefahren und Entsorgung` (`Hazards and waste disposal`) and `Literatur` (`References`), each rendered (Procedure text), an empty section shown as `–` where the draft is shown and left out elsewhere;
- `Revisionen` (`Revisions`): every revision of the procedure, newest first, with its number linking to its page, `Entwurf` or `Geprüft`, and for a checked revision who checked it and when;
- the procedure's change history (web-app "Change history").

On `/lab/procedures/<ID>/`, when the shown revision is checked and the procedure has a draft, a link `Entwurf (Revision <n>)` (`Draft (revision <n>)`) leads to the draft page. For a signed-in user, where the draft is shown (on the draft page, and on `/lab/procedures/<ID>/` while the shown revision is the draft), the page offers the forms that write the draft and `Prüfen` (Procedure forms, Procedure review); `/lab/procedures/<ID>/` and the draft page offer `Einordnung bearbeiten`, `Neuer Eintrag`, `Eintrag bearbeiten` and `Eintrag zurückziehen` where Procedure forms allows them, and `Zurückziehen`; `/lab/procedures/<ID>/` offers `Neuen Entwurf beginnen` when the procedure has no draft. `/lab/procedures/<ID>/revisions/<n>/` offers no form or action. A withdrawn procedure's pages show `Zurückgezogen` and offer no form or action but `Wiederherstellen` (Procedure review).

On paper, each of these pages prints the heading, the state and revision line, `Angaben`, `Anwendungsbereich`, `Reagenzien` and the sections, on A4, and leaves out the navigation, the links to other revisions, `Revisionen`, the change history and every form, button and action. A draft revision prints marked as its page shows it.

The change history on `/lab/procedures/<ID>/` lists the changes of the procedure, of its scope entries and of their substances, each change of an entry or its substances named `Eintrag <n>` (`Entry <n>`); the draft page's history lists the changes of the draft, its authors and its reagents.

#### Scenario: Checked and draft
- **WHEN** a procedure has a checked revision 1 titled `Alt` and a draft revision 2 titled `Neu`, and a test client requests its page and its draft page
- **THEN** the page is headed `<ID> Alt`, names `Revision 1` and who checked it, and links `Entwurf (Revision 2)`; the draft page is headed `<ID> Neu` and names `Revision 2`

#### Scenario: An old revision
- **WHEN** a test client requests `/lab/procedures/<ID>/revisions/1/` of a procedure with three revisions, and `/lab/procedures/<ID>/revisions/9/`
- **THEN** the first shows revision 1's title, sections and reagents, and the second answers 404

#### Scenario: History of a scope change
- **WHEN** a signed-in user adds a product to a procedure's entry 2 and a test client requests the procedure's page
- **THEN** its history lists, newest first, a change named `Eintrag 2` with the user's initials

#### Scenario: A procedure on paper
- **WHEN** a procedure has a checked revision 1 and a draft revision 2 with a summary and a reagent, and a signed-in user opens its page and its draft page in a browser emulating print media, and prints the draft page to PDF with the page's own page size
- **THEN** the draft page shows the heading, `Revision 2` with `(Entwurf)`, `Angaben`, `Anwendungsbereich`, `Reagenzien` and the summary's text, and the navigation, `Revisionen`, the change history and every button, form and link to a form are not visible; the procedure's page does not show its link `Entwurf (Revision 2)`; and the PDF's pages are A4

## ADDED Requirements

### Requirement: Procedure list
`/lab/procedures/` SHALL be a main list (web-app "Main lists") of the procedures, under the heading `Vorschriften` (`Procedures`), with the tabs `Vorschriften` and `Synthesewege` (`Procedures`, `Sequences`) leading to `/lab/procedures/` and `/lab/sequences/`. Its table has the columns `ID`, `Titel`, `Reaktionstyp`, `Projekt`, `Produkte`, `Revision`, `Stand` and `Status` (`ID`, `Title`, `Reaction type`, `Project`, `Products`, `Revision`, `As of`, `State`):

- the procedure's ID, linking to its page;
- its shown title (Procedure records);
- its reaction type's label;
- its project's label, or `–`;
- the products of its scope entries that are not withdrawn, in the order of the entries and then of their products, each substance once by its shown name, joined by `, `, or `–`;
- the number of its shown revision;
- the date its shown revision was checked, for a checked one, or else last changed (`edited_at`);
- its state as a badge, `Entwurf`, `Geprüft` or `Zurückgezogen`.

Rows are ordered by ID. Above the table a line `#procedure-counts` counts the procedures that are not withdrawn, whatever the filters: `<c> geprüft · <d> Entwürfe` (`<c> checked · <d> drafts`), `Entwurf` (`draft`) for one. There is no paging. A signed-in user sees a link `Neue Vorschrift` (`New procedure`), which opens its form in a dialog and, after the save, leads to the new procedure's page (Procedure forms).

The list filters with GET parameters in a form above it, and each filter keeps its value in the form:

- `q`, a search field labelled `Vorschriften suchen` (`Search procedures`): text found, regardless of case, in the ID, the shown title, or the key, name, German name, short name or CAS number of a substance of one of the procedure's scope entries that are not withdrawn or of a reagent of its shown revision;
- `type`, a choice `Reaktionstyp` (`Reaction type`) offering `Alle` (`All`) and the reaction types: the procedures of that reaction type;
- `project`, a choice `Projekt` (`Project`) offering `Alle` and the projects in the order of their page: the procedures filed under that project or a project below it, at any depth;
- `state`, a choice `Status` (`State`): `active`, `Aktiv` (`Active`), the procedures that are not withdrawn, the default; `draft`, `checked` and `withdrawn`, the procedures in that state; and `all`, `Alle`;
- `kind`, a choice `Art` (`Kind`) offering `Alle`, `general`, `Allgemein` (`General`), and `specific`, `Spezifisch` (`Specific`).

The filters narrow the list together. An unknown value of a filter is ignored, with the default in its place.

The list implements live list updates (web-app "Live lists") as the task list does (task-tracker "Live task list"), with `/lab/procedures/` in its place, rows carrying `id="procedure-row-<pk>"` and `data-item` with the procedure's ID, and `#procedure-counts` in place of `#task-counts`. On HTMX GET responses it sets `HX-Push-Url` to `/lab/procedures/` with the cleaned active query: `state` unless `active`; `type` and `project` naming a term; `kind`; trimmed non-empty `q`; `sort` and `dir` (web-app "Main lists"); and the resolved `selected`, omitted when the list is empty. The details endpoint answers as web-app "Live lists" states; a request without HTMX redirects to the list with `selected` naming the procedure and, for a withdrawn one, `state=withdrawn`, so that the list shows it.

#### Scenario: Default list
- **WHEN** the database holds a checked procedure, a draft procedure and a withdrawn procedure, and a test client requests `/lab/procedures/`
- **THEN** the table lists the checked and the draft procedure by ID, each ID linking to its page, with the badges `Geprüft` and `Entwurf`, not the withdrawn one, the count reads `1 geprüft · 1 Entwurf`, and without sign-in there is no `Neue Vorschrift`

#### Scenario: Searching by substance
- **WHEN** the demo data set is written and a test client requests `/lab/procedures/?q=acetic-anhydride`
- **THEN** the table lists `OSDB-0002` and `OSDB-0025` and no other procedure, though neither title holds the text

#### Scenario: Filters together
- **WHEN** the database holds a checked general procedure of the reaction type `reduction` filed under a project below `biaryls`, a draft of the same kind, and a checked specific procedure of the reaction type `reduction`, and a test client requests `/lab/procedures/?type=reduction&project=biaryls&state=checked&kind=general`
- **THEN** the table lists the first procedure alone, and the form shows `reduction`, `biaryls`, `checked` and `general`

#### Scenario: Withdrawn and unknown values
- **WHEN** the database holds a withdrawn procedure and a test client requests `/lab/procedures/?state=withdrawn` and `/lab/procedures/?state=bogus&kind=bogus`
- **THEN** the first lists the withdrawn procedure with the badge `Zurückgezogen`, and the second lists the procedures that are not withdrawn, the form showing `Aktiv` and `Alle`

#### Scenario: Live procedure list
- **WHEN** a test client requests `/lab/procedures/?state=draft&q=+Zimt+&type=bogus` with `HX-Request: true`, and once without HTMX headers
- **THEN** both answer 200 with the complete page and vary on `HX-Request`, the filter form carries `hx-get="/lab/procedures/"` and `hx-select-oob` naming `#procedure-counts`, and only the first sets `HX-Push-Url` to `/lab/procedures/?state=draft&q=Zimt&selected=<resolved>`

### Requirement: Procedure details
The procedure list's details of a procedure, `/lab/procedures/<ID>/detail/`, SHALL show, for its shown revision:

- `<ID> <title>` as heading, linking to the procedure's page;
- its state as a badge and `Revision <n>`, followed for a checked revision by `geprüft von <name> am <date>`, as the procedure's page shows them;
- `Angaben`, `Anwendungsbereich` and `Reagenzien` as the procedure's page shows them (Procedure pages);
- `Zusammenfassung`, the summary rendered (Procedure text), or `–`;
- a link `Vorschrift öffnen` (`Open procedure`) to the procedure's page.

The details endpoint answers only GET, other methods with 405.

#### Scenario: Details of a procedure
- **WHEN** the demo data set is written and a test client requests the procedure list with `selected=OSDB-0002`
- **THEN** `#item-detail` is headed `OSDB-0002 Aspirin (Acetylsalicylsäure)`, linking to `/lab/procedures/OSDB-0002/`, shows the badge `Entwurf`, `Revision 1`, its reagents and its summary, and links `Vorschrift öffnen`

#### Scenario: Details requested with and without htmx
- **WHEN** a test client requests the details of a procedure with `HX-Request: true` and `HX-Current-URL` naming `/lab/procedures/?kind=general`, and without HTMX headers the details of a withdrawn procedure
- **THEN** the first answers 200 with `#item-detail` alone, varies on `HX-Request` and `HX-Current-URL`, and sets `HX-Replace-Url` to `/lab/procedures/?kind=general&selected=<ID>`; the second redirects to `/lab/procedures/?state=withdrawn&selected=<its ID>`

#### Scenario: Procedure details are not an action
- **WHEN** a signed-in user posts to `/lab/procedures/OSDB-0002/detail/`, and a test client requests `/lab/procedures/OSDB-9999/detail/`
- **THEN** the first answers 405 and changes nothing, and the second answers 404

### Requirement: Sequence list
`/lab/sequences/` SHALL be a main list (web-app "Main lists") of the sequences, under the heading `Synthesewege` (`Sequences`), with the tabs of the procedure list (Procedure list). Its table has the columns `ID`, `Titel`, `Ziel`, `Stufen` and `Status` (`ID`, `Title`, `Target`, `Steps`, `State`):

- the sequence's ID, linking to its page;
- its title;
- its target's shown name, linking to the substance's page;
- its number of steps;
- its state as a badge: `Zurückgezogen` when withdrawn, otherwise `Verwendbar` (`Usable`) when it is usable (Procedure records), otherwise `Nicht verwendbar` (`Not usable`).

Rows are ordered by ID. Above the table a line `#sequence-counts` counts the sequences that are not withdrawn, whatever the filters: `<u> verwendbar · <n> nicht verwendbar` (`<u> usable · <n> not usable`). There is no paging. A signed-in user sees a link `Neuer Syntheseweg` (`New sequence`), which opens its form in a dialog and, after the save, leads to the new sequence's page (Sequence pages and forms).

The list filters with GET parameters in a form above it, and each filter keeps its value in the form:

- `q`, a search field labelled `Synthesewege suchen` (`Search sequences`): text found, regardless of case, in the ID, the title, the key, name, German name, short name or CAS number of the target, or the ID of a step's procedure;
- `state`, a choice `Status` (`State`): `active`, `Aktiv` (`Active`), the sequences that are not withdrawn, the default; `usable`, `Verwendbar`; `unusable`, `Nicht verwendbar`, those not withdrawn and not usable; `withdrawn`, `Zurückgezogen`; and `all`, `Alle`.

An unknown value of a filter is ignored, with the default in its place. The list implements live list updates as the procedure list does, with `/lab/sequences/` in its place, rows carrying `id="sequence-row-<pk>"` and `data-item` with the sequence's ID, `#sequence-counts` in place of `#procedure-counts`, and the cleaned query `state` unless `active`, trimmed non-empty `q`, `sort`, `dir` and the resolved `selected`.

The details of a sequence, `/lab/sequences/<ID>/detail/`, show `<ID> <title>` as heading, linking to the sequence's page; its target, linking to the substance's page; its state as the list shows it, `Nicht verwendbar` with the reason the sequence's page gives; its steps, when it has any, in a table with the columns `Stufe`, `Vorschrift` and `Produkte` (`Step`, `Procedure`, `Products`): the step's position, its procedure's ID linking to the procedure's page with the procedure's shown title and, for a general procedure's entry, `Eintrag <n>`, and the entry's products; and a link `Syntheseweg öffnen` (`Open sequence`) to the sequence's page. The endpoint answers only GET, other methods with 405, and as web-app "Live lists" states; a request without HTMX redirects to the list with `selected` naming the sequence and, for a withdrawn one, `state=withdrawn`.

#### Scenario: Sequences and their states
- **WHEN** the database holds a usable sequence, a sequence without steps and a withdrawn sequence, and a test client requests `/lab/sequences/`, `/lab/sequences/?state=unusable` and `/lab/sequences/?state=all`
- **THEN** the first lists the first two, with the badges `Verwendbar` and `Nicht verwendbar`, and the count reads `1 verwendbar · 1 nicht verwendbar`; the second lists the sequence without steps alone; and the third lists all three, the last with `Zurückgezogen`

#### Scenario: Searching by procedure
- **WHEN** the demo data set is written and a test client requests `/lab/sequences/?q=OSDB-0009`
- **THEN** the table lists `SEQ-0002` and no sequence without a step of `OSDB-0009`

#### Scenario: Details of a sequence
- **WHEN** the demo data set is written and a test client requests the sequence list with `selected=SEQ-0002`
- **THEN** `#item-detail` is headed by `SEQ-0002` and its title, linking to `/lab/sequences/SEQ-0002/`, lists `OSDB-0004` and `OSDB-0009` with `Eintrag 1`, each linking to its procedure's page, and links `Syntheseweg öffnen`
