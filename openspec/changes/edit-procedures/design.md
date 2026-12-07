## Context

Procedures and sequences are rows of the package `collection`, and
only `demo_data` writes them. The owner's decisions:

- Recorded in `openspec/STATE.md` on 2026-12-07: Markdown sections,
  structured reagent rows, a plain text field with a server preview,
  German only, and review by someone who is not an author. A checked
  revision stays shown while a new draft is edited, and
  `Zurückgezogen` withdraws a procedure.
- Answers given on 2026-12-07 for this change:
  - revisions are rows;
  - scale, working time and inert atmosphere are kept, while tags,
    the AI model, hazards and references as lists, `checked_by` and
    the scheme image are not;
  - sequences are edited in this change too;
  - each text section is edited on its own.

## Goals / Non-Goals

**Goals:**

- Create and edit procedures and sequences in the application.
- Review procedures.
- Read the shown revision, the draft and older revisions on their own
  pages.

**Non-Goals:**

- These come in the next change, "show":
  - the catalogue's filters and search;
  - printing and PDFs;
  - links to procedures from the substance page, routes and tasks.
- An external Markdown editor (before 1.0).
- Completion of links and references (after 1.0).
- Git export and Markdown import (maybe after 1.0).
- Plain ids for the registry's substances and vocabularies, a change
  of its own.
- Discarding a draft.

## Decisions

**What a revision holds.**

- `ProcedureRevision` holds what the review vouches for and what a
  printout shows:
  - `number`, from 1;
  - `title`;
  - `scale`, text such as `25 mmol`;
  - `working_time`, hours, optional;
  - `inert_atmosphere`;
  - the seven sections `summary`, `procedure`, `workup`,
    `characterization`, `notes`, `hazards` and `references`, as
    Markdown;
  - `checked_by` and `checked_at`, set when the revision is checked.
- Its authors (`RevisionAuthor`) and its reagents (`Reagent`) are rows
  of the revision.
- The procedure keeps its identity and classification: `key`,
  `language`, `reaction_type`, `general`, `journal_entry`, `project`
  and `withdrawn`. These change without review and are recorded in the
  change history.
- **Scope entries stay on the procedure, not on the revision.** I
  offered the owner revision rows "holding … scope and authors". Scope
  is the exception: tasks' steps and sequences' steps name scope
  entries by row (task-tracker "Task record"). Entries copied into
  each revision would either break those references or need a mapping
  between revisions. An entry that no task step or sequence step names is edited in
  place. One that a step names keeps its signature and substances, so
  a running task's choices and a completed step's chemistry never
  change under it. It can only be withdrawn and replaced by a new
  entry, as task-tracker's "A withdrawn entry" scenario already
  describes. New entries take the next position, so a position is
  never reused. Forms address entries by database id.
- Rejected: a JSON snapshot taken when a revision is checked. Older
  revisions could not be queried, and the page would need two
  renderers.

**State.** A procedure's state follows from its rows, and no field
stores it:

| State | When |
|---|---|
| `Zurückgezogen` | the procedure is withdrawn |
| `Geprüft` | it is not withdrawn and has a checked revision |
| `Entwurf` | it has none |

The shown revision is the newest checked revision, or the draft when
there is none. A procedure has at most one draft, its newest
revision. This is a constraint: one draft per procedure, and its
number is above every checked revision's number. `status` with
`retired` goes, since withdrawal already covers it.

**Checked revisions don't change.** Every form and action that
writes a revision or its rows refuses a checked one. The model's
`save` raises on a checked revision whose stored row is checked, so
no write path changes one by mistake. Each write holds the
transaction lock (`lock.hold()`), as the other forms do.

**The draft gets its own address.** `/lab/procedures/<ID>/` shows the
shown revision. Edit buttons appear only where the draft is shown:
on `/lab/procedures/<ID>/draft/`, and on the procedure's page while
it has never been checked. A reader of a checked text never sees an
edit button. Starting a draft is an
explicit button, `Neuen Entwurf beginnen`, and never a side effect of
the first edit. Rejected: implicit draft creation, which makes a
dialog's cancel ambiguous.

**Stale posts.** The draft's forms and `Prüfen` name the revision
number in the URL and carry the draft's `edited_at` in a hidden field
`seen`. Every write to the draft, its authors or its reagents sets
`edited_at`. A post for a revision that is no longer a draft, or whose
`edited_at` changed, is refused with the same message. A checker
therefore vouches only for the text they saw, and an editor never
overwrites another's save. The model guard covers the revision's
authors and reagents as well as the revision itself.

**Usable sequences.** A sequence is offered to planning and to new
tasks only when all of these hold:

- it is not withdrawn;
- it has steps;
- every step names a live entry of a live procedure;
- the chain is unbroken;
- its last step makes the target.

Steps that break the chain or miss the target are refused when saved.
Withdrawing an entry or a procedure that a sequence names is allowed
and makes the sequence unusable, which its page states. Rejected:
refusing such withdrawals. That would block retiring a bad procedure
because of a sequence nobody uses.

**IDs.** The next number is one above the highest number in use,
withdrawn records included, allocated under the transaction lock. A
number is never reused.

**Markdown.** The renderer is `markdown-it-py`:

- the CommonMark preset with raw HTML off and the table rule enabled;
- the `image` rule disabled;
- `mdit-py-plugins`' `subscript` (`~2~`) and `superscript` (`^2^`).

A token pass rewrites the targets `procedure:<id>` and
`substance:<id>` to the record's page:

| Target | Empty link text becomes |
|---|---|
| `procedure:<id>` | the procedure's ID |
| `substance:<id>` | the substance's shown name |

Other targets keep markdown-it's own link validation, which already
refuses `javascript:`. A section that names a missing record is
refused when saved, with an error naming the link. The preview shows
such a link as its plain text with a warning. Raw HTML is escaped
before any template sees it.

markdown-it-py is CommonMark-exact, maintained, and has the plugins.
Python-Markdown would need `pymdownx` for sub- and superscript and a
sanitizer such as `nh3` for raw HTML. `mistune` has no maintained
sub/sup.

**Reagent amounts.** A reagent row holds an optional amount with a
unit and a note:

- units: `mg`, `g`, `kg`, `µL`, `mL`, `L`, `mmol`, `mol`;
- the note is free text for what the old tables wrote as amounts,
  such as `2 × 30 mL und etwas zum Umkristallisieren`, `nach Bedarf`
  or `1 M, etwa 10 mL`.

mmol follows from a mass and the registry's molar mass, or from an
amount of substance. A volume gives none, because the registry has no
density. Equivalents are the row's mmol divided by the mmol of the
first row that has one. This is the old tables' convention, where the
limiting reagent comes first. There is no reference flag, so there is
no second place to keep consistent.

**One dialog for each part.** Following the owner's answer, each of
these is its own dialog form on the draft page:

- each text section (`Abschnitt bearbeiten`), with a `Vorschau`
  button that renders the text in the dialog;
- the details (`Angaben`);
- the classification (`Einordnung`);
- the authors;
- the reagents, as a row form like delivery rows (end-product-inventory
  "Delivery rows");
- each scope entry.

The forms follow web-app "Form dialogs". A full-page editor was
offered and not chosen.

**Review.**

- `Prüfen` is a button that acts at once, like a task's `Beginnen`. It
  is shown on the draft page to a signed-in user who is not an author.
  An author sees a note instead.
- `Neuen Entwurf beginnen` copies the shown checked revision, its
  authors and reagents included, into revision `n + 1`.
- `Zurückziehen` and `Wiederherstellen` are buttons with a
  confirmation, as the inventory's reversals have.
- A withdrawn procedure shows no edit buttons. It isn't offered for a
  new sequence step, and the tasks that name it keep it.

**Sequences.** Sequences are not revised and not reviewed.
`Neuer Syntheseweg` takes a title and a target. `Schritte bearbeiten`
is a row form whose rows are scope entries, offered from procedures
and entries that are not withdrawn. Each step must start from a
product of the step before it, as procedures "Procedure records"
already states for the data. Changing a sequence's steps changes no
task: a task's steps are its own rows (task-tracker "Task record").

**Language.** `Procedure.language` exists so that a later change can
offer the choice. It is always `de` and no form shows it. Sequence and
procedure titles are a single field, so `title_de` goes, and with it
`shown_title`'s language switch: a procedure's shown title is its
shown revision's title.

**Demo data.**

- `webapp/demo/procedures.json` gains, for each procedure, the German
  sections of its `.de.md` or `.de.org` file at the tag
  `static-collection`. The Org files are converted to Markdown, with
  sub/sup as `~ ~` and `^ ^`.
- It also gains reagent rows from that file's German reagent table,
  matched to registry keys by CAS number. A single number and a unit
  become an amount; anything else becomes the note.
- The conversion follows these rules:
  - When the amount cell begins with a number and one of the units,
    such as `1,99 g`, that becomes the amount, and the rest, with any
    enclosing parentheses removed, becomes the note. `7,61 g
    (6,48 mL)` gives `7.61 g` with the note `6,48 mL`.
  - Any other cell becomes the note whole, for example `10–15 mL und
    2 × 3 mL` or `1 M, etwa 10 mL`.
  - When the label in the table qualifies the substance, as in
    `Salzsäure, 37 % (12,1 M)` or `Kaliumcarbonat, wasserfrei, fein
    gemahlen`, the qualifier goes at the start of the note.
  - Scale, working time and inert atmosphere come from the file's
    front matter or Org keywords (`scale`, `working_time`,
    `inert_atmosphere`). Where one is missing, the revision has
    none, which for inert atmosphere means no.
  - The tables' `kat.` becomes computed figures.
  - Volume reagents with a stated mmol, such as hydrochloric acid in
    `OSDB-0001`, lose that mmol (see Risks).
- The English `amount` strings go. Every demo procedure is revision 1,
  a draft, as `procedures.json` already gives every status as `draft`.

**Rollout.** Following the owner's rule, there is no data migration
before 1.0. The schema migration drops the old columns. The only
deployments are demo databases, and they are reseeded after the
upgrade with `demo_data --replace`. Startup's
`demo_data --if-empty` skips a populated database, so the reseed is
part of the redeployment steps given to the owner. A procedure row
without revisions can exist only in a database that was not reseeded.
Its pages answer 404 until then, and no requirement covers it.

## Risks / Trade-offs

- Classification and scope change without review → they are
  recorded in the change history, and the page shows each change with
  its time and user. Bringing them under review would mean revising
  rows that tasks reference.
- A volume reagent has no mmol → the note and the text carry it. A
  density field in the registry would fix it later.
- Many small dialogs → each is the form pattern the lab already uses,
  and each section's preview stays in its own dialog.
- Large data conversion for the demo → it is a one-off, done once into
  `procedures.json`. Tests check that every demo procedure has its
  summary and procedure sections and its reagent rows. The tag is not
  read at run time, because CI clones without tags.
