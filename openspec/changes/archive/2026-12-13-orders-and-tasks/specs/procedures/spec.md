## MODIFIED Requirements

### Requirement: Procedure records
The lab application SHALL keep, in its package `collection`, these records:

- a procedure: `key`, its ID, `OSDB-` and four digits, unique; `language`, always `de`, which no form shows; `reaction_type`, a reaction type of the registry; `general`, whether it is a general procedure; `journal_entry`, the journal entry it was written from (lab-journal "Notebooks and entries"), or none, no two procedures that are not withdrawn naming one; `project`, a term of the registry's projects, or none; and `withdrawn`;
- a revision: its `procedure`; `number`, from 1, unique within the procedure; `title`; `scale`, text such as `25 mmol`, which may be empty; `working_time`, in hours, zero or more, or none; `inert_atmosphere`, whether the work is done under inert gas; the seven sections `summary`, `procedure`, `workup`, `characterization`, `notes`, `hazards` and `references`, each Markdown text (Procedure text), which may be empty; `checked_by`, an account, with `checked_at`, a time, both set or both none; and `edited_at`, the time of the last change to the revision, its authors or its reagents. A revision with `checked_by` is checked, any other a draft;
- a revision author: its `revision`; a `user`, an account; and `position`, its place among the revision's authors, from 1, each account once per revision;
- a reagent: its `revision`; `position`, its place among the revision's reagents, from 1, unique within the revision; a `substance` of the registry; `amount`, a decimal above zero, or none; `unit`, one of `mg`, `g`, `kg`, `µL`, `mL`, `L`, `mmol` and `mol`, set exactly when `amount` is; and `note`, text, which may be empty;
- a scope entry: its `procedure`; `signature`, unique within the procedure; `position`, from 1; and `withdrawn`;
- an entry substance: its `entry`; a `substance` of the registry; `role`, `substrate` or `product`; `yield_percent`, for a product only, which may be none; and `position`, its place among the entry's substances of that role, from 1, each substance once per role;
- a sequence: `key`, its ID, `SEQ-` and four digits, unique; `title`; `target`, a substance; and `withdrawn`;
- a step: its `sequence`; `position`, from 1, unique within the sequence; and `entry`, a scope entry.

A procedure has at most one draft, numbered above every checked revision of the procedure. A specific procedure has at most one scope entry that is not withdrawn. A new scope entry's position is one above the highest of the procedure's entries, withdrawn ones included, 1 for the first. A procedure's state is `Zurückgezogen` (`withdrawn`) when it is withdrawn, otherwise `Geprüft` (`checked`) when it has a checked revision, otherwise `Entwurf` (`draft`). Its shown revision is its checked revision with the highest number, or its draft when it has no checked revision; its shown title is the shown revision's title. Every revision's page shows the procedure's current classification and scope entries, which are not part of a revision.

A sequence is usable when it is not withdrawn, has at least one step, every step names an entry that is not withdrawn of a procedure that is not withdrawn, every step after the first has its intermediate (below), and the entry of its last step has the target among its products. Planning proposes and the order forms offer usable sequences only (production-planning "Starting from stock", task-tracker "Order forms").

The forms and actions of Procedure forms, Procedure review and Sequence pages and forms and the demo data command (lab-demo "Demo data command") write these records, each write holding the transaction lock. A checked revision, its authors and its reagents never change: saving a checked revision whose stored row is checked, or saving or deleting an author or reagent of a checked revision, raises an error and changes nothing. A scope entry that a stage or a sequence step names keeps its signature and substances; it can only be withdrawn. A new procedure's ID is `OSDB-` and the number one above the highest of every procedure, withdrawn ones included, `0001` for the first; a new sequence's ID is formed in the same way with `SEQ-`. Orders name a sequence and their steps name scope entries (task-tracker "Order record"). A substance, reaction type, project, scope entry, journal entry or account that a row names cannot be deleted. No view deletes a procedure, revision, scope entry or sequence, and only `demo_data --replace` deletes them, with the other lab records. The admin lists procedures, their revisions and sequences for staff, read-only, with no way to add, change or delete one.

Each step of a sequence after the first starts from a product of the step before it: the step's intermediate is the first product of the scope entry of step `k - 1`, in the entry's order, that is among the substrates of the scope entry of step `k`.

#### Scenario: Read-only in the admin
- **WHEN** a staff user requests the admin's change page of a procedure and posts to its add and delete pages
- **THEN** the change page shows no editable field and no save button, and the add and delete pages answer 403

#### Scenario: A substance in use
- **WHEN** the demo data set is written, naming `Acetic anhydride` as a substrate, and a test deletes that substance
- **THEN** the deletion raises a protected error and the substance stays

#### Scenario: A checked revision is frozen
- **WHEN** a test changes the title of a checked revision and saves it
- **THEN** the save raises an error and the stored revision keeps its title

#### Scenario: One draft
- **WHEN** a test adds a second draft to a procedure that has one
- **THEN** the save raises an integrity error and the procedure keeps one draft

#### Scenario: Rows of a checked revision
- **WHEN** a test saves a changed amount of a reagent of a checked revision, and deletes one of its authors
- **THEN** both raise an error and the revision keeps its reagents and authors

#### Scenario: A usable sequence
- **WHEN** a sequence has no steps, then steps whose last entry does not make its target, then complete steps, and then one of its procedures is withdrawn
- **THEN** it is usable only with the complete steps and its procedures not withdrawn

#### Scenario: State and shown revision
- **WHEN** a procedure has a checked revision 1 and a draft revision 2
- **THEN** its state is `Geprüft`, its shown revision is revision 1 and its shown title is revision 1's title; withdrawn, its state is `Zurückgezogen`

### Requirement: Procedure forms
Each form of this requirement SHALL open in a dialog (web-app "Form dialogs") for a signed-in user and be refused, changing nothing, for a withdrawn procedure. The forms that write a draft are addressed by the draft's number, `/procedures/<ID>/revisions/<n>/…`, and carry the draft's `edited_at` as it was shown in a hidden field `seen`. Requested for a revision that is not a draft, a form answers 404. Posted for a revision that is no longer a draft, or whose `edited_at` differs from `seen`, it shows again with its input and the error `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.` (`The draft has been changed or checked meanwhile; please open it again.`) and saves nothing. Each save sets the draft's `edited_at`.

- `Neue Vorschrift` (`New procedure`), `/procedures/new/`: the title, the reaction type, `Allgemeine Vorschrift` (`General procedure`), the project and the journal entry, among the entries no procedure that is not withdrawn names. It creates the procedure with the next ID and its revision 1, a draft, with that title and the signed-in user as its only author, and leads to its page.
- `Abschnitt bearbeiten` (`Edit section`), `/procedures/<ID>/revisions/<n>/sections/<section>/`, `<section>` one of the seven sections' names, headed by the section's heading: one text field holding the section's Markdown. `Vorschau` (`Preview`) only fills in the form, showing the text rendered (Procedure text) in the dialog. Saving stores the text. The dialog sends the text only when one of the two buttons is pressed, so leaving the text field changes nothing in it.
- `Angaben bearbeiten` (`Edit details`), `/procedures/<ID>/revisions/<n>/details/`: the title, the scale, the working time in hours (web-app "Amount fields") and `Schutzgas` (`Inert atmosphere`).
- `Autoren bearbeiten` (`Edit authors`), `/procedures/<ID>/revisions/<n>/authors/`: the draft's authors, a multiple choice among the accounts, at least one, kept in the order chosen.
- `Reagenzien bearbeiten` (`Edit reagents`), `/procedures/<ID>/revisions/<n>/reagents/`: one row per reagent, each a substance, an amount, a unit and a note, rows added and removed as end-product-inventory "Delivery rows" adds and removes them, the fields of row `<n>` named `substance_<n>`, `amount_<n>`, `unit_<n>` and `note_<n>`; a row without a substance is ignored, and an amount without a unit, or a unit without an amount, is refused at its row. Saving replaces the draft's reagents by the rows in their order.
- `Einordnung bearbeiten` (`Edit classification`), `/procedures/<ID>/classification/`, not part of a revision: the reaction type, the project and the journal entry.
- `Neuer Eintrag` (`New entry`), `/procedures/<ID>/entries/new/`, offered for a general procedure and for a specific procedure without an entry that is not withdrawn, and `Eintrag bearbeiten` (`Edit entry`), `/procedures/<ID>/entries/<id>/`, `<id>` the entry's database id, for each entry that is not withdrawn and that no stage or sequence step names: the signature; the substrates, a multiple choice among the substances; and the products in rows, each a substance and a yield in percent, which may be empty. A substance both a substrate and a product is refused. Posted for an entry a step names, the form shows again with the error `Ein Auftrag oder Syntheseweg verwendet diesen Eintrag; ziehen Sie ihn zurück und legen Sie einen neuen an.` (`An order or sequence uses this entry; withdraw it and add a new one.`) and saves nothing. `Eintrag zurückziehen` (`Withdraw entry`), `/procedures/<ID>/entries/<id>/withdraw/`, on an entry that is not withdrawn, withdraws it after confirmation in a dialog; a sequence that names it is no longer usable (Procedure records).

#### Scenario: A new procedure
- **WHEN** a signed-in user saves `Neue Vorschrift` with the title `Benzoesäure`, a reaction type and no other field, the highest ID in use being `OSDB-0030`
- **THEN** the procedure `OSDB-0031` exists with revision 1, a draft titled `Benzoesäure` whose only author is the user, and the response leads to `/procedures/OSDB-0031/`

#### Scenario: A section and its preview
- **WHEN** a signed-in user posts the summary section's form of a draft with `Vorschau` and the text `H~2~O`, then saves it
- **THEN** the first answer shows `H<sub>2</sub>O` in the dialog and changes nothing, and after the save the draft's summary is `H~2~O`

#### Scenario: Reagent rows saved
- **WHEN** a signed-in user saves `Reagenzien bearbeiten` with rows 0 and 2 holding substances, row 1 empty, and row 2 with the amount `1,5` and no unit
- **THEN** the form is refused with an error at row 2; saved again with the unit `g`, the draft holds two reagents in the rows' order

#### Scenario: A specific procedure's entry replaced
- **WHEN** a signed-in user withdraws the only entry of a specific procedure, which a stage names, and saves `Neuer Eintrag` with other substances
- **THEN** the procedure has the withdrawn entry and a new entry that is not withdrawn, at the next position, and the stage still names the withdrawn entry

#### Scenario: No form on a checked revision
- **WHEN** a signed-in user requests the details form of a procedure's checked revision 1, and posts the details form of revision 2 after another user checked revision 2
- **THEN** the request answers 404, the post shows the form again with the error `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.`, and neither revision changes

#### Scenario: A stale edit
- **WHEN** two signed-in users open the summary form of the same draft, the first saves it, and the second then saves it
- **THEN** the second save is refused with that error and the draft keeps the first user's summary

#### Scenario: An entry in use
- **WHEN** a signed-in user requests the page of a procedure whose entry 1 a stage names, and posts that entry's form with another product
- **THEN** the page offers `Eintrag zurückziehen` but not `Eintrag bearbeiten` for entry 1, the post shows the form again with the error `Ein Auftrag oder Syntheseweg verwendet diesen Eintrag; ziehen Sie ihn zurück und legen Sie einen neuen an.`, and the entry is unchanged

### Requirement: Sequence pages and forms
`/sequences/<ID>/` SHALL show a sequence, headed by `<ID> <title>`: its target linking to the substance's page; `Zurückgezogen` when withdrawn; `Nicht verwendbar` (`Not usable`) with the reason when it is not withdrawn and not usable (Procedure records); its steps in order, each with its position, its procedure's ID linking to the procedure's page and the procedure's shown title, `Eintrag <n>` for an entry of a general procedure, and the entry's substrates and products; and its change history, which lists the changes of the sequence and of its steps. An unknown ID answers 404. For a signed-in user, in dialogs (web-app "Form dialogs"):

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

### Requirement: Procedure list
`/procedures/` SHALL be a main list (web-app "Main lists") of the procedures, under the heading `Vorschriften` (`Procedures`), with the tabs `Vorschriften` and `Synthesewege` (`Procedures`, `Sequences`) leading to `/procedures/` and `/sequences/`. Its table has the columns `ID`, `Titel`, `Reaktionstyp`, `Projekt`, `Produkte`, `Revision`, `Stand` and `Status` (`ID`, `Title`, `Reaction type`, `Project`, `Products`, `Revision`, `As of`, `State`):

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
