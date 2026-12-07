# procedures Specification

## Purpose
Keep the lab's procedures and synthesis sequences as records of the lab application: their IDs, authors, scope entries and substances, and the steps of each sequence, which the tasks, routes and planning read.
## Requirements
### Requirement: Procedure records
The lab application SHALL keep, in its package `collection`, these records:

- a procedure: `key`, its ID, `OSDB-` and four digits, unique; `title`; `title_de`, which may be empty; `status`, `draft`, `checked` or `retired`, or empty; `reaction_type`, a reaction type of the registry; `general`, whether it is a general procedure; `journal_entry`, the journal entry it was written from (lab-journal "Notebooks and entries"), or none, no two procedures that are not withdrawn naming one; `project`, a term of the registry's projects, or none; and `withdrawn`;
- a procedure author: its `procedure`; a `user`, an account; and `position`, its place among the procedure's authors, from 1, each account once per procedure;
- a scope entry: its `procedure`; `signature`, unique within the procedure; `position`, from 1; and `withdrawn`;
- an entry substance: its `entry`; a `substance` of the registry; `role`, `substrate` or `product`; `yield_percent`, for a product only, which may be none; and `position`, its place among the entry's substances of that role, from 1, each substance once per role;
- a sequence: `key`, its ID, `SEQ-` and four digits, unique; `title`; `title_de`, which may be empty; `target`, a substance; and `withdrawn`;
- a step: its `sequence`; `position`, from 1, unique within the sequence; and `entry`, a scope entry.

Only the demo data command writes them (lab-demo "Demo data command"). Tasks name a sequence and their steps name scope entries (task-tracker "Task record"). A substance, reaction type, project, scope entry, journal entry or account that a row names cannot be deleted, and only `demo_data --replace` deletes these records, with the other lab records. The admin lists procedures and sequences for staff, read-only, with no way to add, change or delete one.

Each step of a sequence after the first starts from a product of the step before it: the step's intermediate is the first product of the scope entry of step `k - 1`, in the entry's order, that is among the substrates of the scope entry of step `k`.

#### Scenario: Read-only in the admin
- **WHEN** a staff user requests the admin's change page of a procedure and posts to its add and delete pages
- **THEN** the change page shows no editable field and no save button, and the add and delete pages answer 403

#### Scenario: A substance in use
- **WHEN** the demo data set is written, naming `acetic-anhydride` as a substrate, and a test deletes that substance
- **THEN** the deletion raises a protected error and the substance stays

