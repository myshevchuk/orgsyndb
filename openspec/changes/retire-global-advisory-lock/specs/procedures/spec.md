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
