## MODIFIED Requirements

### Requirement: Journal pages
The journal's pages SHALL need no sign-in:

- `/journal/` lists the notebooks under the heading `Laborjournale` (`Lab notebooks`), a main list (web-app "Main lists"), by default ordered by code, with the columns `Journal` (`Notebook`), its code linking to its page; `Inhaber` (`Owner`), the account's initials and display name; `Einträge` (`Entries`), the number of its entries; and `Notiz` (`Note`). GET parameters filter it and keep their values: `q`, text found regardless of case in the code, the owner's initials or display name, or the note; and `owner`, the initials of an account, offered among the notebooks' owners. The details of the selected notebook show its owner and note and its entries as its page shows them, with a link to its page; `/journal/<code>/detail/` answers 404 for an unknown code. For a signed-in user it offers `Neues Laborjournal` (`New lab notebook`) as its primary button, linking to `/journal/new/`, which opens in a dialog over the list; a notebook saved there is selected by its code (web-app "Form dialogs").
- `/journal/<code>/` shows the code as heading, the owner and the note, and a table of its entries in order of number with the columns `Eintrag` (`Entry`), written `<code>/<number>`; `Vorschrift` (`Procedure`), the ID of each procedure that names it, linking to the procedure's page (procedures "Procedure pages"), a withdrawn one with the mark `zurückgezogen` (`withdrawn`); the run that names it, as its order's number, its stage and its label (task-tracker "Tasks of an order"), linking to the order's page; and `Chargen` (`Batches`), each batch that names it, linking to the batch's page, followed by its substance's name. A notebook without entries shows `Keine Einträge.` (`No entries.`). For a signed-in user it links `Bearbeiten` (`Edit`) to `/journal/<code>/edit/`. An unknown code answers 404.

#### Scenario: Notebook list
- **WHEN** the demo data set is written and a test client that is not signed in requests `/journal/`
- **THEN** the table lists `AE-1`, `AE-2`, `CE-1` and `CE-3` in that order, `AE-1` with the owner `KL Katrin Lehmann`, and the page has no link to `/journal/new/`

#### Scenario: Batches of an entry
- **WHEN** two batches, `AE1009FA` and `AE1009FB`, name the entry `AE-1/9`, and a test client requests `/journal/AE-1/`
- **THEN** the row of `AE-1/9` lists both, each linking to its batch's page

#### Scenario: Entries of a notebook
- **WHEN** the demo data set is written and a test client requests `/journal/AE-1/`
- **THEN** the entries are `AE-1/1`, `AE-1/2` and `AE-1/3`, naming `OSDB-0001`, `OSDB-0002` and `OSDB-0003`, each linking to its procedure's page

#### Scenario: Notebooks filtered
- **WHEN** the demo data set is written and a test client requests `/journal/?owner=MW` and `/journal/?q=lehmann`
- **THEN** the first lists `CE-3` alone and the second `AE-1` alone

#### Scenario: A new notebook is selected
- **WHEN** a signed-in user on `/journal/?selected=AE-1` saves a new notebook `CE-4` from `Neues Laborjournal`
- **THEN** the list shows `CE-4`, its row is selected, the details show it and the address names `selected=CE-4`

#### Scenario: A notebook in the details
- **WHEN** the demo data set is written and a test client with the cookie `notebook-list-view` set to `details` requests `/journal/?selected=AE-1`
- **THEN** the details show `AE-1` with the owner `Katrin Lehmann`, the entries `AE-1/1` to `AE-1/3` naming `OSDB-0001` to `OSDB-0003`, and a link to `/journal/AE-1/`
