## MODIFIED Requirements

### Requirement: Procedure pages
`/procedures/<ID>/` SHALL show the procedure's shown revision; `/procedures/<ID>/draft/` its draft, answering 404 when it has none; and `/procedures/<ID>/revisions/<n>/` its revision `<n>`. An unknown ID or number answers 404. Each shows, headed by `<ID> <title>`, the title the revision's:

- the procedure's state as a badge, and `Revision <n>`, followed for a checked revision by `geprüft von <name> am <date>` (`checked by <name> on <date>`), `<name>` the account's display name, and for a draft revision of a procedure whose state is not `Entwurf` by `(Entwurf)` (`(draft)`);
- `Angaben` (`Details`): reaction type; `Allgemeine Vorschrift` (`General procedure`), `ja` or `nein` (`yes`, `no`); project; journal entry; scale; working time, `<hours> h`; `Schutzgas` (`Inert atmosphere`), `ja` or `nein`; and the revision's authors' display names in their order; each `–` when it has none;
- `Anwendungsbereich` (`Scope`): the procedure's scope entries that are not withdrawn, in their order, each with its signature, for a general procedure `Eintrag <n>` (`Entry <n>`), its substrates and its products with their yields, each substance linking to its page;
- `Reagenzien` (`Reagents`): the reagents (Reagent rows);
- the sections `Zusammenfassung` (`Summary`), `Durchführung` (`Procedure`), `Aufarbeitung und Reinigung` (`Workup and purification`), `Charakterisierung` (`Characterization`), `Anmerkungen` (`Notes`), `Gefahren und Entsorgung` (`Hazards and waste disposal`) and `Literatur` (`References`), each rendered (Procedure text), an empty section shown as `–` where the draft is shown and left out elsewhere;
- `Inhalt` (`Contents`): a link to each of `Zusammenfassung` when the page shows it, `Anwendungsbereich`, `Reagenzien`, and the other sections the page shows in their order above, each leading to its part of the page;
- `Im Labor` (`In the lab`), on `/procedures/<ID>/` and the draft page, the lab work connected to the procedure through its connected stages, the stages of orders that carry out one of the procedure's scope entries, withdrawn entries included, whether or not they have runs, and their runs (task-tracker "Tasks of an order"), whichever revision was shown when the work was done, in three lists, each with its number of rows, reading `Keine` (`None`) when empty:
  - `Laborjournale` (`Lab notebooks`): the procedure's journal entry and the journal entry of each run of a connected stage, each once, written `<code>/<number>` and linking to its notebook's page, ordered by code and number;
  - `Aufgaben` (`Tasks`): the connected stages, each as its order's number and its label with its state as a badge, linking to its order's page, the newest order first and, within an order, by the stages' order;
  - `Chargen` (`Batches`): the batches the runs of connected stages made, each with its number and its substance's shown name, linking to the batch's page, the batch recorded last first;
- `Revisionen` (`Revisions`): every revision of the procedure, newest first, with its number linking to its page, `Entwurf` or `Geprüft`, and for a checked revision who checked it and when;
- the procedure's change history (web-app "Change history").

On `/procedures/<ID>/`, when the shown revision is checked and the procedure has a draft, a link `Entwurf (Revision <n>)` (`Draft (revision <n>)`) leads to the draft page. For a signed-in user, where the draft is shown (on the draft page, and on `/procedures/<ID>/` while the shown revision is the draft), the page offers the forms that write the draft and `Prüfen` (Procedure forms, Procedure review); `/procedures/<ID>/` and the draft page offer `Einordnung bearbeiten`, `Neuer Eintrag`, `Eintrag bearbeiten` and `Eintrag zurückziehen` where Procedure forms allows them, and `Zurückziehen`; `/procedures/<ID>/` offers `Neuen Entwurf beginnen` when the procedure has no draft. `/procedures/<ID>/revisions/<n>/` offers no form or action but printing and opening its sections. A withdrawn procedure's pages show `Zurückgezogen` and offer no form or action but `Wiederherstellen` (Procedure review).

On paper, each of these pages prints the heading, the state and revision line, `Angaben`, `Zusammenfassung`, `Anwendungsbereich`, `Reagenzien` and the other sections in that order, every section in full, on A4, and leaves out the navigation, the links to other revisions, `Inhalt`, `Im Labor`, `Revisionen`, the change history and every form, button and action. A draft revision prints marked as its page shows it.

The change history on `/procedures/<ID>/` lists the changes of the procedure, of its scope entries and of their substances, each change of an entry or its substances named `Eintrag <n>` (`Entry <n>`); the draft page's history lists the changes of the draft, its authors and its reagents.

#### Scenario: Checked and draft
- **WHEN** a procedure has a checked revision 1 titled `Alt` and a draft revision 2 titled `Neu`, and a test client requests its page and its draft page
- **THEN** the page is headed `<ID> Alt`, names `Revision 1` and who checked it, and links `Entwurf (Revision 2)`; the draft page is headed `<ID> Neu` and names `Revision 2`

#### Scenario: An old revision
- **WHEN** a test client requests `/procedures/<ID>/revisions/1/` of a procedure with three revisions, and `/procedures/<ID>/revisions/9/`
- **THEN** the first shows revision 1's title, sections and reagents, and the second answers 404

#### Scenario: History of a scope change
- **WHEN** a signed-in user adds a product to a procedure's entry 2 and a test client requests the procedure's page
- **THEN** its history lists, newest first, a change named `Eintrag 2` with the user's initials

#### Scenario: A procedure on paper
- **WHEN** a procedure has a checked revision 1 and a draft revision 2 with a summary, a reagent and notes, and a signed-in user opens its page and its draft page in a browser emulating print media, and prints the draft page to PDF with the page's own page size
- **THEN** the draft page shows the heading, `Revision 2` with `(Entwurf)`, `Angaben`, the summary's text, `Anwendungsbereich`, `Reagenzien` and the text of `Anmerkungen`, which the screen shows closed, in that order from top to bottom, and the navigation, `Inhalt`, `Im Labor`, `Revisionen`, the change history and every button, form and link to a form are not visible; the procedure's page does not show its link `Entwurf (Revision 2)`; and the PDF's pages are A4

#### Scenario: Lab work of a procedure
- **WHEN** the scope entry of a specific procedure with the journal entry `AE-2/7` is carried out by stage 1 of order `P-001` and stage 2 of the newer order `P-002`, stage 1's run names `KL-1/3` and made the batch `KL0412`, stage 2's two runs name `KL-1/5` and `KL-1/6` and made no batch, a stage of order `P-003` carries out another procedure's entry, and a test client requests the procedure's page and its revision 1's page
- **THEN** the page's `Im Labor` lists under `Laborjournale` `AE-2/7`, `KL-1/3`, `KL-1/5` and `KL-1/6`, under `Aufgaben` `P-002`'s stage 2 before `P-001`'s stage 1, each linking to its order's page, and under `Chargen` `KL0412` linking to the batch's page; it names no stage of `P-003`
- **AND** the revision's page has no `Im Labor`

#### Scenario: Withdrawn entry, stage without runs, shared notebook entry
- **WHEN** a general procedure with the journal entry `AE-2/7` has entry 1, withdrawn, carried out by a stage of `P-001` whose run names `AE-2/7`, and entry 2 carried out by a stage of `P-002` that has no run, and a test client requests the procedure's page
- **THEN** `Laborjournale` lists `AE-2/7` once, `Aufgaben` lists the stages of `P-002` and `P-001`, and `Chargen` reads `Keine`

#### Scenario: A procedure without lab work
- **WHEN** a test client requests the page of a procedure without journal entry whose entries no stage carries out
- **THEN** its `Im Labor` reads `Keine` under each of `Laborjournale`, `Aufgaben` and `Chargen`

#### Scenario: Contents
- **WHEN** a test client requests the page of a procedure whose shown revision is checked and has a summary and a `Durchführung` but no other section
- **THEN** `Inhalt` links, in this order, `Zusammenfassung`, `Anwendungsbereich`, `Reagenzien` and `Durchführung`, each to the element on the page holding it

### Requirement: Procedure details
The procedure list's details of a procedure, `/procedures/<ID>/detail/`, SHALL show, for its shown revision:

- `<ID> <title>` as heading, linking to the procedure's page;
- its state as a badge and `Revision <n>`, followed for a checked revision by `geprüft von <name> am <date>`, as the procedure's page shows them;
- `Angaben`, `Anwendungsbereich` and `Reagenzien` as the procedure's page shows them (Procedure pages);
- `Zusammenfassung`, the summary rendered (Procedure text), or `–`;
- for a signed-in user, the review actions `/procedures/<ID>/` offers (Procedure pages, Procedure review): `Prüfen`, `Neuen Entwurf beginnen`, `Zurückziehen` and `Wiederherstellen` where it offers them, each posting as it does there and leading where it leads there; refused, an action posted from the details answers with the procedure list as it was shown, its filters kept and the procedure selected, and the refusal as an error message (Procedure review);
- a link `Vorschrift öffnen` (`Open procedure`) to the procedure's page.

The details endpoint answers only GET, other methods with 405.

#### Scenario: Details of a procedure
- **WHEN** the demo data set is written and a test client requests the procedure list with `selected=OSDB-0002`
- **THEN** `#item-detail` is headed `OSDB-0002 Aspirin (Acetylsalicylsäure)`, linking to `/procedures/OSDB-0002/`, shows the badge `Entwurf`, `Revision 1`, its reagents and its summary, and links `Vorschrift öffnen`

#### Scenario: Details requested with and without htmx
- **WHEN** a test client requests the details of a procedure with `HX-Request: true` and `HX-Current-URL` naming `/procedures/?kind=general`, and without HTMX headers the details of a withdrawn procedure
- **THEN** the first answers 200 with `#item-detail` alone, varies on `HX-Request` and `HX-Current-URL`, and sets `HX-Replace-Url` to `/procedures/?kind=general&selected=<ID>`; the second redirects to `/procedures/?state=withdrawn&selected=<its ID>`

#### Scenario: Procedure details are not an action
- **WHEN** a signed-in user posts to `/procedures/OSDB-0002/detail/`, and a test client requests `/procedures/OSDB-9999/detail/`
- **THEN** the first answers 405 and changes nothing, and the second answers 404

#### Scenario: Review from the details
- **WHEN** a draft procedure has the author `klehmann`, and `aeckert`, who is not an author, requests its details signed in, then `klehmann` does
- **THEN** `aeckert`'s details offer `Prüfen` and `Zurückziehen`, and posting `Prüfen` from them checks the draft and leads to the procedure's page; `klehmann`'s offer `Zurückziehen` and not `Prüfen`
- **AND** without sign-in the details offer none of them

#### Scenario: A stale check from the list
- **WHEN** a non-author opens the list `/procedures/?kind=general` with a general draft procedure selected, an author then saves the draft's summary, and the non-author posts `Prüfen` from the details
- **THEN** the draft stays unchecked and the answer is the list with `kind=general`, the procedure selected, and the error `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.`

### Requirement: Procedure list
`/procedures/` SHALL be a main list (web-app "Main lists") of the procedures, under the heading `Vorschriften` (`Procedures`), linking `Vorschriften` and `Synthesewege` (`Procedures`, `Sequences`), `/procedures/` and `/sequences/`, as its section navigation (web-app "Navigation"). Its table has the columns `ID`, `Titel`, `Reaktionstyp`, `Projekt`, `Produkte`, `Rev.`, `Stand` and `Status` (`ID`, `Title`, `Reaction type`, `Project`, `Products`, `Rev.`, `As of`, `State`):

- the procedure's ID, linking to its page;
- its shown title (Procedure records);
- its reaction type's label;
- its project's label, or `–`;
- the products of its scope entries that are not withdrawn, in the order of the entries and then of their products, each substance once by its shown name, joined by `, `, or `–`;
- the number of its shown revision;
- the date its shown revision was checked, for a checked one, or else last changed (`edited_at`);
- its state as a badge, `Entwurf`, `Geprüft` or `Zurückgezogen`.

Rows are ordered by ID. A line `#procedure-counts` counts the procedures that are not withdrawn, whatever the filters: `<c> geprüft · <d> Entwürfe` (`<c> checked · <d> drafts`), `Entwurf` (`draft`) for one. There is no paging. A signed-in user sees a link `Neue Vorschrift` (`New procedure`), which opens its form in a dialog and, after the save, leads to the new procedure's page (Procedure forms).

The list filters with GET parameters in a form, and each filter keeps its value in the form:

- `q`, a search field labelled `Vorschriften suchen` (`Search procedures`): text found, regardless of case, in the ID, the shown title, or the name, German name, short name or CAS number of a substance of one of the procedure's scope entries that are not withdrawn or of a reagent of its shown revision;
- `type`, a choice `Reaktionstyp` (`Reaction type`) offering `Alle` (`All`) and the reaction types in the order of their page: the procedures of the reaction type with that ID;
- `project`, a choice `Projekt` (`Project`) offering `Alle` and the projects in the order of their page: the procedures filed under the project with that ID or a project below it, at any depth;
- `state`, a choice `Status` (`State`): `active`, `Aktiv` (`Active`), the procedures that are not withdrawn, the default; `draft`, `checked` and `withdrawn`, the procedures in that state; and `all`, `Alle`;
- `kind`, a choice `Art` (`Kind`) offering `Alle`, `general`, `Allgemein` (`General`), and `specific`, `Spezifisch` (`Specific`).

The filters narrow the list together. An unknown value of a filter is ignored, with the default in its place.

The list implements live list updates (web-app "Live lists") as the order list does (task-tracker "Live order list"), with `/procedures/` in its place, rows carrying `id="procedure-row-<pk>"` and `data-item` with the procedure's ID, and `#procedure-counts` in place of `#order-counts`. On HTMX GET responses it sets `HX-Push-Url` to `/procedures/` with the cleaned active query: `state` unless `active`; `type` and `project` naming a term; `kind`; trimmed non-empty `q`; `sort` and `dir` (web-app "Main lists"); and the resolved `selected`, omitted when the list is empty. The details endpoint answers as web-app "Live lists" states; a request without HTMX redirects to the list with `selected` naming the procedure and, for a withdrawn one, `state=withdrawn`, so that the list shows it.

#### Scenario: Default list
- **WHEN** the database holds a checked procedure, a draft procedure and a withdrawn procedure, and a test client requests `/procedures/`
- **THEN** the table lists the checked and the draft procedure by ID, each ID linking to its page, with the badges `Geprüft` and `Entwurf`, not the withdrawn one, the count reads `1 geprüft · 1 Entwurf`, and without sign-in there is no `Neue Vorschrift`

#### Scenario: Searching by substance
- **WHEN** the demo data set is written and a test client requests `/procedures/?q=essigsäureanhydrid`
- **THEN** the table lists `OSDB-0002` and `OSDB-0025` and no other procedure, though neither title holds the text

#### Scenario: Filters together
- **WHEN** the database holds a checked general procedure of the reaction type `reduction` filed under a project below `biaryls`, a draft of the same kind, and a checked specific procedure of the reaction type `reduction`, and a test client requests `/procedures/?type=<r>&project=<b>&state=checked&kind=general`, `<r>` and `<b>` the IDs of `reduction` and `biaryls`
- **THEN** the table lists the first procedure alone, and the form shows `reduction`, `biaryls`, `checked` and `general`

#### Scenario: Withdrawn and unknown values
- **WHEN** the database holds a withdrawn procedure and a test client requests `/procedures/?state=withdrawn` and `/procedures/?state=bogus&kind=bogus`
- **THEN** the first lists the withdrawn procedure with the badge `Zurückgezogen`, and the second lists the procedures that are not withdrawn, the form showing `Aktiv` and `Alle`

#### Scenario: Live procedure list
- **WHEN** a test client requests `/procedures/?state=draft&q=+Zimt+&type=bogus` with `HX-Request: true`, and once without HTMX headers
- **THEN** both answer 200 with the complete page and vary on `HX-Request`, the filter form carries `hx-get="/procedures/"` and `hx-select-oob` naming `#procedure-counts`, and only the first sets `HX-Push-Url` to `/procedures/?state=draft&q=Zimt&selected=<resolved>`

### Requirement: Sequence pages and forms
`/sequences/<ID>/` SHALL show a sequence, headed by `<ID> <title>`: its target linking to the substance's page; `Zurückgezogen` when withdrawn; `Nicht verwendbar` (`Not usable`) with the reason when it is not withdrawn and not usable (Procedure records); its steps in order, each with its position, its procedure's ID linking to the procedure's page and the procedure's shown title, `Eintrag <n>` for an entry of a general procedure, the entry's substrates and products, the step's yield, and its procedure's state as a badge; its number of steps; its overall yield; `Aufträge` (`Orders`), the orders whose sequence it is, newest first, each with its number linking to its page and its state as a badge, or `Keine` (`None`); and its change history, which lists the changes of the sequence and of its steps. A step's yield is the yield its entry's product row gives the next step's intermediate (Procedure records), or for the last step the target, `–` when that row has no yield or the entry has no such product; `0` is a yield. The overall yield, written `<y> %`, multiplies the steps' yields as fractions and rounds the result once to a whole percent, followed by the factors, `(<y1> % × <y2> % …)`; it is `–` when the sequence has no step or a step's yield is `–`. The page offers `Synthese planen` as task-tracker "Planning an order from a record" states. An unknown ID answers 404. For a signed-in user, in dialogs (web-app "Form dialogs"):

- `Neuer Syntheseweg` (`New sequence`), `/sequences/new/`: the title and the target, a substance. It creates the sequence with the next ID and no steps, and leads to its page.
- `Angaben bearbeiten` (`Edit details`), `/sequences/<ID>/edit/`: the title and the target.
- `Schritte bearbeiten` (`Edit steps`), `/sequences/<ID>/steps/`: one row per step, each a scope entry, rows added and removed as end-product-inventory "Delivery rows" adds and removes them, the field of row `<n>` named `entry_<n>`. A row's choice offers the entries that are not withdrawn of the procedures that are not withdrawn, and the entry the step names, each labelled `<ID> <title>`, followed by ` · Eintrag <n>` for a general procedure's entry. A row without an entry is ignored; a step without its intermediate (Procedure records) is refused at its row, and a last step whose entry does not make the target is refused at its row with `Der letzte Schritt stellt das Ziel nicht her.` (`The last step does not make the target.`). Saving replaces the sequence's steps by the rows in their order and changes no order.
- `Zurückziehen` (`Withdraw`), `/sequences/<ID>/withdraw/`, after confirmation in a dialog, and `Wiederherstellen` (`Restore`), `/sequences/<ID>/restore/`, both leading to the sequence's page. A withdrawn sequence offers no other form. Changing the target refuses a target the last step does not make, with the same error at the target.

#### Scenario: A new sequence with steps
- **WHEN** a signed-in user creates a sequence targeting `Acetylsalicylic acid` and saves its steps as the entries of `OSDB-0001` and `OSDB-0002`
- **THEN** the sequence has the next `SEQ-` ID and those two steps, and its page lists them in order

#### Scenario: A broken chain
- **WHEN** a signed-in user saves steps whose second entry has no substrate among the first entry's products
- **THEN** the form is refused with an error at the second row and the steps are unchanged

#### Scenario: Orders keep their steps
- **WHEN** an order was created from a sequence and a signed-in user then saves the sequence with another step
- **THEN** the order's steps are unchanged

#### Scenario: A new sequence is not usable yet
- **WHEN** a signed-in user creates a sequence for an article's substance and requests `/planning/` and the new-order form
- **THEN** neither proposes nor offers the sequence until its steps are saved

#### Scenario: Yields and orders of a sequence
- **WHEN** a sequence has two steps whose entries give the intermediate `80` % and the target `75` %, two orders were made from it, the newer `P-025`, and a signed-in user requests its page
- **THEN** the steps read `80 %` and `75 %`, the overall yield reads `60 %` with `(80 % × 75 %)`, `Aufträge` lists `P-025` before the older order with their state badges, and the page links `Synthese planen` to `/orders/new/?sequence=<ID>&fixed=1`

#### Scenario: A step with two products
- **WHEN** a sequence's first step's entry has the products `A` without yield and `B` at `90` %, the second step takes `B`, its entry gives the target `50` %, and a test client requests the sequence's page
- **THEN** the steps read `90 %` and `50 %` and the overall yield reads `45 %` with `(90 % × 50 %)`

#### Scenario: A step without yield
- **WHEN** a usable sequence's first step's entry gives its product no yield, and a test client requests its page
- **THEN** the first step's yield and the overall yield read `–`, `Aufträge` reads `Keine`, and without sign-in the page has no `Synthese planen`
