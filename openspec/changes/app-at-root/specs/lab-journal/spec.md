## MODIFIED Requirements

### Requirement: Journal pages
The journal's pages SHALL need no sign-in:

- `/journal/` lists the notebooks under the heading `Laborjournale` (`Lab notebooks`), ordered by code, in a table with the columns `Journal` (`Notebook`), its code linking to its page; `Inhaber` (`Owner`), the account's initials and display name; `Einträge` (`Entries`), the number of its entries; and `Notiz` (`Note`). For a signed-in user it links `Neues Laborjournal` (`New lab notebook`) to `/journal/new/`.
- `/journal/<code>/` shows the code as heading, the owner and the note, and a table of its entries in order of number with the columns `Eintrag` (`Entry`), written `<code>/<number>`; `Vorschrift` (`Procedure`), the ID of each procedure that names it, linking to the procedure's page (procedures "Procedure pages"), a withdrawn one with the mark `zurückgezogen` (`withdrawn`); `Aufgabenschritte` (`Task steps`), each task step that names it as its task's number and `Stufe <n>` (`Step <n>`), linking to the task's page; and `Chargen` (`Batches`), each batch that names it, linking to the batch's page, followed by its substance's name. A notebook without entries shows `Keine Einträge.` (`No entries.`). For a signed-in user it links `Bearbeiten` (`Edit`) to `/journal/<code>/edit/`. An unknown code answers 404.

#### Scenario: Notebook list
- **WHEN** the demo data set is written and a test client that is not signed in requests `/journal/`
- **THEN** the table lists `AE-1`, `AE-2`, `CE-1` and `CE-3` in that order, `AE-1` with the owner `KL Katrin Lehmann`, and the page has no link to `/journal/new/`

#### Scenario: Batches of an entry
- **WHEN** two batches, `AE1009FA` and `AE1009FB`, name the entry `AE-1/9`, and a test client requests `/journal/AE-1/`
- **THEN** the row of `AE-1/9` lists both, each linking to its batch's page

#### Scenario: Entries of a notebook
- **WHEN** the demo data set is written and a test client requests `/journal/AE-1/`
- **THEN** the entries are `AE-1/1`, `AE-1/2` and `AE-1/3`, naming `OSDB-0001`, `OSDB-0002` and `OSDB-0003`, each linking to its procedure's page

### Requirement: Journal forms
A signed-in user SHALL register and edit notebooks through these forms, each saved with its change history:

- `/journal/new/`: the code; the owner, a choice of every account shown as initials and display name, the signed-in user's selected; and the note;
- `/journal/<code>/edit/`: the owner and the note, the code shown and not editable.

A code that breaks its pattern or is taken shows an error at its field and saves nothing. A saved form leads to the notebook's page with the message `Laborjournal <code> gespeichert.` (`Lab notebook <code> saved.`).

#### Scenario: Registering a notebook
- **WHEN** user `klehmann` posts the new-notebook form with the code `KL-1` and no owner change
- **THEN** the notebook `KL-1` exists with the owner `klehmann`, its history records its creation, and `/journal/KL-1/` opens

#### Scenario: A bad code
- **WHEN** a signed-in user posts the new-notebook form with the code `KL/1`, and then with the code `AE-1`
- **THEN** each shows an error at the code and no notebook is created
