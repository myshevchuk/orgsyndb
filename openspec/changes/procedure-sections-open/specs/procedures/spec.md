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
