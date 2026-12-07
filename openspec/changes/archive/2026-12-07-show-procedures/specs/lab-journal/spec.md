## MODIFIED Requirements

### Requirement: Journal pages
The journal's pages SHALL need no sign-in:

- `/lab/journal/` lists the notebooks under the heading `Laborjournale` (`Lab notebooks`), ordered by code, in a table with the columns `Journal` (`Notebook`), its code linking to its page; `Inhaber` (`Owner`), the account's initials and display name; `Einträge` (`Entries`), the number of its entries; and `Notiz` (`Note`). For a signed-in user it links `Neues Laborjournal` (`New lab notebook`) to `/lab/journal/new/`.
- `/lab/journal/<code>/` shows the code as heading, the owner and the note, and a table of its entries in order of number with the columns `Eintrag` (`Entry`), written `<code>/<number>`; `Vorschrift` (`Procedure`), the ID of each procedure that names it, linking to the procedure's page (procedures "Procedure pages"), a withdrawn one with the mark `zurückgezogen` (`withdrawn`); `Aufgabenschritte` (`Task steps`), each task step that names it as its task's number and `Stufe <n>` (`Step <n>`), linking to the task's page; and `Chargen` (`Batches`), each batch that names it, linking to the batch's page, followed by its substance's name. A notebook without entries shows `Keine Einträge.` (`No entries.`). For a signed-in user it links `Bearbeiten` (`Edit`) to `/lab/journal/<code>/edit/`. An unknown code answers 404.

#### Scenario: Notebook list
- **WHEN** the demo data set is written and a test client that is not signed in requests `/lab/journal/`
- **THEN** the table lists `AE-1`, `AE-2`, `CE-1` and `CE-3` in that order, `AE-1` with the owner `KL Katrin Lehmann`, and the page has no link to `/lab/journal/new/`

#### Scenario: Batches of an entry
- **WHEN** two batches, `AE1009FA` and `AE1009FB`, name the entry `AE-1/9`, and a test client requests `/lab/journal/AE-1/`
- **THEN** the row of `AE-1/9` lists both, each linking to its batch's page

#### Scenario: Entries of a notebook
- **WHEN** the demo data set is written and a test client requests `/lab/journal/AE-1/`
- **THEN** the entries are `AE-1/1`, `AE-1/2` and `AE-1/3`, naming `OSDB-0001`, `OSDB-0002` and `OSDB-0003`, each linking to its procedure's page
