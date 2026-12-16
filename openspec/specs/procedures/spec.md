# procedures Specification

## Purpose
Keep the lab's procedures and synthesis sequences in the lab application and let the lab write and review them: procedures with their revisions, Markdown sections, reagents, authors and scope entries, review by someone who is not an author, sequences with their steps, and the pages and forms that show and change them.
## Requirements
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

The forms and actions of Procedure forms, Procedure review and Sequence pages and forms and the demo data command (lab-demo "Demo data command") write these records. A write to a procedure, its revisions, scope entries and their rows, or to a sequence and its steps, waits for any other write to the same procedure or sequence to finish, so that each sees the other's result; a write that names a scope entry, such as a sequence's steps or an order's stage, waits in the same way for writes to the entry's procedure. A checked revision, its authors and its reagents never change: saving or deleting a checked revision whose stored row is checked, or saving or deleting an author or reagent of a checked revision, raises an error and changes nothing. A scope entry that a stage or a sequence step names keeps its signature and substances; it can only be withdrawn. A new procedure's ID is `OSDB-` and the number one above the highest of every procedure, withdrawn ones included, `0001` for the first; a new sequence's ID is formed in the same way with `SEQ-`. Two procedures or sequences created at the same time never receive the same ID. Orders name a sequence and their steps name scope entries (task-tracker "Order record"). A substance, reaction type, project, scope entry, journal entry or account that a row names cannot be deleted. No view deletes a procedure, revision, scope entry or sequence, and only `demo_data --replace` deletes them, with the other lab records. The admin lists procedures, their revisions and sequences for staff, read-only, with no way to add, change or delete one.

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

#### Scenario: IDs continue after the highest
- **WHEN** a test creates a procedure through its form while `OSDB-0041`, withdrawn, is the highest procedure ID, then stores `OSDB-0050` directly and creates another through the form, and creates a sequence while `SEQ-0007` is the highest sequence ID; and then runs `demo_data --replace` and creates a procedure
- **THEN** the procedures receive `OSDB-0042` and `OSDB-0051` and the sequence `SEQ-0008`, and the procedure after the replacement receives the ID one above the highest procedure ID of the demo data

#### Scenario: Two procedures created at once
- **WHEN** a test, on two database connections, creates a procedure on each while the other's creation is still open, on a database with no procedure yet created through the form
- **THEN** both succeed, one receiving the ID one above the highest and the other the next

#### Scenario: Writes lock in one order
- **WHEN** a test records the row locks taken by a POST of each procedure and sequence form and of `check`, `draft_new` and `restore`, of a sequence's steps, of a new order with a sequence, posted and fixed by the query, of an order edit changing its start step, and of adding a stage with a scope entry
- **THEN** each takes, before validating, the lock of the order, then the sequence, then the procedures by ascending ID, as far as the write names them

#### Scenario: A checked revision is not deleted
- **WHEN** a test calls `delete()` on a checked revision
- **THEN** the deletion raises an error and the revision, its authors and its reagents remain

### Requirement: Procedure text
A revision's sections SHALL be rendered as CommonMark with tables, `~text~` as subscript and `^text^` as superscript. Raw HTML in the text is shown as text, and an image `![<text>](<target>)` is shown as `<text>`, with neither an image nor a link. A link whose target is `procedure:<id>` or `substance:<id>`, `<id>` the record's database id, links to the procedure's page (Procedure pages) or the substance's page (lab-registry "Registry pages"); an empty link text becomes the procedure's ID or the substance's shown name, and a given link text is kept. A link whose target begins with `http://`, `https://` or `mailto:` is a link; any other link is shown as its text, without a link.

A section form whose text links to a procedure or substance that does not exist is refused, with an error naming the link. The preview (Procedure forms) shows such a link as its text with the class `link-missing`.

#### Scenario: Formula and table
- **WHEN** a section reads `H~2~O, x^2^` followed by a table of two columns
- **THEN** it renders `H<sub>2</sub>O, x<sup>2</sup>` and a `table` with a header row

#### Scenario: Raw HTML and images
- **WHEN** a section holds `<script>alert(1)</script>` and `![Bild](structure.png)`
- **THEN** the rendered text holds no `script`, `img` or `a` element, and shows `<script>alert(1)</script>` and `Bild` as text

#### Scenario: Unsafe targets
- **WHEN** a section holds `[a](javascript:alert(1))`, `[b](data:text/html,x)` and `[c](https://example.org/)`
- **THEN** `a` and `b` are text without a link and `c` links to `https://example.org/`

#### Scenario: Links by id
- **WHEN** a section holds `[](procedure:<id>)`, `[](substance:<id>)` and `[das Keton](substance:<id>)` for an existing procedure and substance
- **THEN** the first link reads the procedure's ID and leads to its page, the second reads the substance's shown name and leads to its page, and the third reads `das Keton`

#### Scenario: A link to nothing
- **WHEN** a signed-in user saves a section holding `[](substance:999999)`, which names no substance
- **THEN** the form is refused with an error naming `substance:999999` and the revision keeps its text

### Requirement: Reagent rows
A revision's reagents SHALL be shown in their order as a table with the columns `Reagenz` (`Reagent`), the substance's shown name linking to its page; `CAS`, its CAS number; `M (g/mol)`, its molar mass; `Menge` (`Amount`), the amount with its unit, then the note, separated by `, ` when both are given; `mmol`; and `Äquiv.` (`Equiv.`). A reagent's mmol is its amount divided by the substance's molar mass for a mass, converted to mg first, and its amount converted to mmol for an amount of substance; a volume, a missing amount or a missing molar mass gives none. Its equivalents are its mmol divided by the mmol of the first reagent that has one. mmol is written to three significant digits, and equivalents to two decimal places with trailing zeros dropped after the first, both in the language's form; a value missing is `–`.

#### Scenario: Mass and equivalents
- **WHEN** a revision's reagents are 4-acetylbiphenyl (196.25 g/mol), `1.963 g`, then sodium borohydride (37.83 g/mol), `0.227 g`
- **THEN** the rows show mmol `10,0` and `6,00` and equivalents `1,0` and `0,6`

#### Scenario: Volume and note
- **WHEN** a reagent is ethanol, `40 mL`, and another is sodium sulfate with no amount and the note `nach Bedarf`
- **THEN** the first shows `40 mL` with mmol and equivalents `–`, and the second shows `nach Bedarf` with mmol and equivalents `–`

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
- **THEN** the draft page shows the heading, `Revision 2` with `(Entwurf)`, `Angaben`, the summary's text, `Anwendungsbereich`, `Reagenzien` and the text of `Anmerkungen`, in that order from top to bottom, and the navigation, `Inhalt`, `Im Labor`, `Revisionen`, the change history and every button, form and link to a form are not visible; the procedure's page does not show its link `Entwurf (Revision 2)`; and the PDF's pages are A4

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

### Requirement: Procedure review
A signed-in user SHALL review a procedure with actions, each posting to its URL and answering with the page it leads to and a message; refused, it changes nothing and answers with the page it was posted from and the refusal as an error message:

- `Prüfen` (`Check`), `/procedures/<ID>/revisions/<n>/check/`, on the procedure's page and the draft page where the draft is shown, to a signed-in user who is not among the draft's authors, opens a confirmation in a dialog: headed `Revision prüfen` (`Check revision`), it names `<ID> <title>` and asks `Revision <n> prüfen? Eine geprüfte Revision kann nicht mehr bearbeitet werden; Änderungen brauchen einen neuen Entwurf.` (`Check revision <n>? A checked revision can no longer be edited; changes need a new draft.`). Its button `Prüfen` posts the hidden field `seen` (Procedure forms) of the page the dialog was opened from. Confirmed, the check sets the draft's `checked_by` to the user and `checked_at` to now, says `<ID> Revision <n> geprüft.` (`<ID> revision <n> checked.`) and leads to `/procedures/<ID>/`. A check of a revision that is no longer a draft or whose `edited_at` differs from `seen` is refused with `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.`, so that a user checks only the text they saw. Confirmed or refused in the dialog, the check behaves as a form saved or refused there (web-app "Form dialogs"): a check confirmed on the page that shows the draft leaves that page in place, showing the procedure checked, one confirmed on the draft page leads to `/procedures/<ID>/`, and a refusal shows the confirmation again with the refusal. `Abbrechen` on the confirmation shown as a page returns to the page it was opened from. An author is shown `Prüfen kann nur, wer nicht Autor ist.` (`Only someone who is not an author can check.`) instead of the button, and a posted check by an author changes nothing and says so.
- `Neuen Entwurf beginnen` (`Start a new draft`), `/procedures/<ID>/draft/new/`, a button that acts at once, on `/procedures/<ID>/` when the procedure has no draft: it creates the draft revision `<n> + 1`, `<n>` the shown revision's number, as a copy of the shown revision's title, scale, working time, inert atmosphere, sections, authors and reagents, and leads to the draft page; posted when the procedure has a draft, it is refused with `<ID> hat schon einen Entwurf.` (`<ID> already has a draft.`).
- `Zurückziehen` (`Withdraw`), `/procedures/<ID>/withdraw/`, after confirmation in a dialog, withdraws the procedure, and `Wiederherstellen` (`Restore`), `/procedures/<ID>/restore/`, on a withdrawn procedure undoes it, refused with `Eine andere Vorschrift nennt diesen Eintrag im Laborjournal.` when another procedure that is not withdrawn names its journal entry; both lead to `/procedures/<ID>/`.

None of them acts on a withdrawn procedure but `Wiederherstellen`.

#### Scenario: Checked by someone else
- **WHEN** a signed-in user who is not an author of `OSDB-0031`'s draft opens `Prüfen` on the draft page and confirms it
- **THEN** the dialog names `OSDB-0031` and asks `Revision 1 prüfen?`; opened, it leaves revision 1 a draft; confirmed, revision 1 is checked by that user, the procedure's state is `Geprüft`, and the message says `OSDB-0031 Revision 1 geprüft.`

#### Scenario: An author cannot check
- **WHEN** an author of the draft requests the draft page and posts `Prüfen`
- **THEN** the page shows `Prüfen kann nur, wer nicht Autor ist.` and no `Prüfen` button, and the post leaves the revision a draft

#### Scenario: Checking a changed draft
- **WHEN** a user opens a draft page, another user then changes the draft's summary, and the first user opens `Prüfen` from the page they opened and confirms it
- **THEN** the check is refused with `Der Entwurf wurde inzwischen geändert oder geprüft; bitte neu öffnen.` and the revision stays a draft

#### Scenario: A new draft keeps the checked text
- **WHEN** a signed-in user starts a new draft of a procedure whose revision 1 is checked, and changes its summary
- **THEN** revision 2 is a draft with revision 1's reagents and authors and the new summary, and `/procedures/<ID>/` still shows revision 1's summary

#### Scenario: Withdrawn and restored
- **WHEN** a signed-in user withdraws a procedure and then restores it
- **THEN** withdrawn its state is `Zurückgezogen` and its pages offer only `Wiederherstellen`; restored its state is what it was before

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

### Requirement: Procedure details
The procedure list's details of a procedure, `/procedures/<ID>/detail/`, SHALL show, for its shown revision:

- `<ID> <title>` as heading, linking to the procedure's page;
- its state as a badge and `Revision <n>`, followed for a checked revision by `geprüft von <name> am <date>`, as the procedure's page shows them;
- `Angaben`, `Anwendungsbereich` and `Reagenzien` as the procedure's page shows them (Procedure pages);
- `Zusammenfassung`, the summary rendered (Procedure text), or `–`;
- for a signed-in user, the review actions `/procedures/<ID>/` offers (Procedure pages, Procedure review) but `Prüfen`: `Neuen Entwurf beginnen`, `Zurückziehen` and `Wiederherstellen` where it offers them, each posting as it does there and leading where it leads there; refused, an action posted from the details answers with the procedure list as it was shown, its filters kept and the procedure selected, and the refusal as an error message (Procedure review);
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
- **THEN** both offer `Zurückziehen` and neither offers `Prüfen`
- **AND** without sign-in the details offer none of them

### Requirement: Sequence list
`/sequences/` SHALL be a main list (web-app "Main lists") of the sequences, under the heading `Synthesewege` (`Sequences`), with the tabs of the procedure list (Procedure list). Its table has the columns `ID`, `Titel`, `Ziel`, `Stufen` and `Status` (`ID`, `Title`, `Target`, `Steps`, `State`):

- the sequence's ID, linking to its page;
- its title;
- its target's shown name, linking to the substance's page;
- its number of steps;
- its state as a badge: `Zurückgezogen` when withdrawn, otherwise `Verwendbar` (`Usable`) when it is usable (Procedure records), otherwise `Nicht verwendbar` (`Not usable`).

Rows are ordered by ID. Above the table a line `#sequence-counts` counts the sequences that are not withdrawn, whatever the filters: `<u> verwendbar · <n> nicht verwendbar` (`<u> usable · <n> not usable`). There is no paging. A signed-in user sees a link `Neuer Syntheseweg` (`New sequence`), which opens its form in a dialog and, after the save, leads to the new sequence's page (Sequence pages and forms).

The list filters with GET parameters in a form above it, and each filter keeps its value in the form:

- `q`, a search field labelled `Synthesewege suchen` (`Search sequences`): text found, regardless of case, in the ID, the title, the name, German name, short name or CAS number of the target, or the ID of a step's procedure;
- `state`, a choice `Status` (`State`): `active`, `Aktiv` (`Active`), the sequences that are not withdrawn, the default; `usable`, `Verwendbar`; `unusable`, `Nicht verwendbar`, those not withdrawn and not usable; `withdrawn`, `Zurückgezogen`; and `all`, `Alle`.

An unknown value of a filter is ignored, with the default in its place. The list implements live list updates as the procedure list does, with `/sequences/` in its place, rows carrying `id="sequence-row-<pk>"` and `data-item` with the sequence's ID, `#sequence-counts` in place of `#procedure-counts`, and the cleaned query `state` unless `active`, trimmed non-empty `q`, `sort`, `dir` and the resolved `selected`.

The details of a sequence, `/sequences/<ID>/detail/`, show `<ID> <title>` as heading, linking to the sequence's page; its target, linking to the substance's page; its state as the list shows it, `Nicht verwendbar` with the reason the sequence's page gives; its steps, when it has any, in a table with the columns `Stufe`, `Vorschrift` and `Produkte` (`Step`, `Procedure`, `Products`): the step's position, its procedure's ID linking to the procedure's page with the procedure's shown title and, for a general procedure's entry, `Eintrag <n>`, and the entry's products; and a link `Syntheseweg öffnen` (`Open sequence`) to the sequence's page. The endpoint answers only GET, other methods with 405, and as web-app "Live lists" states; a request without HTMX redirects to the list with `selected` naming the sequence and, for a withdrawn one, `state=withdrawn`.

#### Scenario: Sequences and their states
- **WHEN** the database holds a usable sequence, a sequence without steps and a withdrawn sequence, and a test client requests `/sequences/`, `/sequences/?state=unusable` and `/sequences/?state=all`
- **THEN** the first lists the first two, with the badges `Verwendbar` and `Nicht verwendbar`, and the count reads `1 verwendbar · 1 nicht verwendbar`; the second lists the sequence without steps alone; and the third lists all three, the last with `Zurückgezogen`

#### Scenario: Searching by procedure
- **WHEN** the demo data set is written and a test client requests `/sequences/?q=OSDB-0009`
- **THEN** the table lists `SEQ-0002` and no sequence without a step of `OSDB-0009`

#### Scenario: Details of a sequence
- **WHEN** the demo data set is written and a test client requests the sequence list with `selected=SEQ-0002`
- **THEN** `#item-detail` is headed by `SEQ-0002` and its title, linking to `/sequences/SEQ-0002/`, lists `OSDB-0004` and `OSDB-0009` with `Eintrag 1`, each linking to its procedure's page, and links `Syntheseweg öffnen`

