# lab-journal Specification

## Purpose
Keep the lab's paper notebooks in the lab application, number the entries that procedures and task steps name, and show which procedures and steps each entry holds.
## Requirements
### Requirement: Notebooks and entries
The lab application SHALL keep, in its package `journal`, the lab's paper notebooks and the entries that procedures, runs and batches name; the entries themselves stay on paper:

- a notebook: `code`, as written on its cover, at most 20 characters matching `^[A-Z0-9]+(-[A-Z0-9]+)*$`, such as `AE-2`, unique and fixed once set; `user`, the account whose notebook it is; and `note`, which may be empty. Notebooks keep a change history.
- an entry: its `notebook` and its `number`, from 1 to 9999, unique within the notebook, written `<code>/<number>`, such as `AE-2/8`. An entry is created when a procedure (procedures "Procedure records"), a run (task-tracker "Tasks of an order") or a batch (end-product-inventory "Batches") first names it, and reused whenever one names it again, though no two runs name one entry; two procedures or batches that name a new entry at once make one entry and both name it, while of two runs that do, one names it and the other is refused. Nothing else creates one.

A notebook that an entry belongs to, an entry that a procedure, run or batch names, and an account that a notebook belongs to cannot be deleted. Only `demo_data --replace` deletes entries (lab-demo "Demo data command").

#### Scenario: An entry named twice is one entry
- **WHEN** the demo data set is written and a run and then a batch are given the journal entry `AE-1/9` one after the other
- **THEN** one entry `AE-1/9` exists, and both name it

#### Scenario: One run per entry
- **WHEN** a run names the journal entry `AE-1/9` and a test gives it to the run of another order
- **THEN** the save raises a validation error and the second run names no entry

#### Scenario: A code fixed once set
- **WHEN** a test changes the code of the notebook `AE-1` and saves it
- **THEN** the save raises a validation error and the notebook keeps its code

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

### Requirement: Journal in the admin
The admin SHALL list the notebooks for staff, with search by code, the change history of each, and the code read-only once a notebook exists; and list the entries read-only, with no way to add or change one. A notebook with entries cannot be deleted.

#### Scenario: Entries read-only
- **WHEN** a staff user posts to the admin's add page of a journal entry
- **THEN** the answer is 403 and no entry is created

