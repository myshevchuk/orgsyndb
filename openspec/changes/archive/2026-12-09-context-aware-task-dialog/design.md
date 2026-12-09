## Context

`tasks/forms.py` `TaskForm` serves both `/tasks/new/` and
`/tasks/<number>/edit/`; the new form shows every field, including the
end date, steps done and the report and QC-list flags, which describe
work already done. The planning list links to
`/tasks/new/?substance=<id>&sequence=<key>&start_step=<n>` from
`planning.plan.Start.link`, computing the start from stock in
`Plan.starts`. Mockups the owner chose on 2026-12-09 live in the
owner's workspace (`tasks-design/mockups/`, dialogs as shown).

## Goals / Non-Goals

**Goals:** a new-task dialog that starts from where it is opened, shows
only what a new task needs, and matches the inventory dialogs.

**Non-Goals:** subtasks, default subtasks and the task page (the second
change, `task-subtasks`); the edit form, which keeps its fields; an
`Abfüllen` prefilled from the item page (needs subtasks).

## Decisions

1. **A posted mode, `route`, with `sequence` or `steps`.** The inactive
   mode's fields are dropped before validation, as `BatchForm` and the
   vessel form do. *Rejected:* inferring the mode from which fields are
   filled: a stale hidden value would decide it.
2. **Default mode:** `sequence` when a sequence is given, when the given
   substance is the target of a usable sequence, or when no substance is
   given; `steps` otherwise. With a substance and no sequence given, the
   first usable sequence by ID that makes it is chosen, as the planning
   list orders its starts.
3. **The start from stock is `Plan.starts`'s rule**, so the dialog and
   the planning list agree, computed for the sequence alone from the
   vessels of every substance, since `Plan.starts` needs an article's
   forecast and an article-scoped plan sees only that article's vessels;
   a helper beside `Plan.starts` serves both. Each sequence option carries its start step and
   stocked intermediate as data attributes; the script updates the start
   step when the user picks another sequence, unless the user has edited
   the start step, and keeps the note in step with the start step shown.
   The server fills the initial values. A queried sequence that does
   not fit the queried substance, or is unknown or not usable, is
   ignored, so the first render never selects a sequence the picker
   would hide.
4. **The substance follows the sequence.** In `sequence` mode an empty
   substance takes the sequence's target; a different substance stays an
   error at the sequence, as today.
5. **Context line from the record, not from a `from` parameter.** A
   substance with an article gives `<article number> · <name>` (the name
   alone for an article without a number), followed
   by `Reichweite <n> Tage · Spätester Start <date>` when its forecast
   has them; a given sequence alone gives `<ID> · <title>`. The same
   form opened from any page reads the same, which keeps the links
   plain.
6. **Launchers are plain links** with `data-dialog`, `Synthese planen`,
   for a signed-in user: article and item pages and the substance page
   pass `substance`; a usable sequence's page passes `sequence`.
   *Rejected:* a launcher on the task list's details pane: the list's
   `Neue Aufgabe` is one click away.

## Risks / Trade-offs

- [The script and the server disagree on the start step] → the server
  validates the posted start step as today; the script only suggests.
- [Dropping the end date from the new form stops recording a finished
  synthesis in one go] → the edit form still sets it; finished work is
  recorded by `Abschließen` on the task page.

## Migration Plan

None: no schema change.

## Open Questions

None.
