## Context

`tasks/page.html` and `tasks/outline.html` render an order: a band with
`Bearbeiten` and the order actions, a figures strip, the stages as
`details.order-stage` with their task tree, where a run is a task whose
body (`run_records.html`) holds the journal form, made and withdrawn
lines and the recording links. The mock-ups of 2026-12-13 live under the
workspace's `ui-harmonize/mockups/order/`; the owner chose
`alt-b-run-tabs-workbench` and adopted the four-step ribbon of
`alt-a-guided-stepper` inside the active run.

## Goals / Non-Goals

**Goals:** one primary action per context; runs of a stage apart and
switchable; a visible order of work in a run; the stage's closing
conditions in plain view.

**Non-Goals:** runs as summaries of their journal entries (future);
Nacharbeit as a stage (`openspec/STATE.md`); changes to the figures strip beyond
what the removal of `step` needs; any model change.

## Decisions

### Band

- The band keeps `Bearbeiten`, `Beginnen`, `Abschließen` and
  `Fehlgeschlagen` and loses `Stufe erledigt`. Its end shows the
  sequence and `<done>/<total> Stufen`.

### Stage

- A stage is a `details.order-stage` as today; its head keeps identity,
  state, done date and counts, the counts no longer floated (flex end),
  so they never drop to a second line.
- Inside, a run tab strip: one tab per run, `Ansatz <k>` with a state
  dot and the run's journal entry, a failed run's tab muted; the active
  tab is the first run neither done, failed nor skipped, else the last;
  `+ Aufgabe` at the strip's end for a signed-in user where a task
  may be added, as "Order page" names it: today's new-task form with
  `parent=stage-<id>`, opening with `Ansatz` chosen; no kind is fixed by
  the query. (The mock-up's `+ Neuer Ansatz` label would have broken
  that clause and offered a form starting on `Analytik`.) Tabs are `role="tablist"`
  driven by `lab.js`; without the script every run panel shows in
  order. The stage's own checklist and its tasks that are not runs show
  below the tabs.
- The chosen tab is view state the outline's morphs keep, as
  `orderFoldHeld` keeps a stage's fold (web-app "Form dialogs"); a
  `[data-order-jump]` to a task, or a `#task-<id>` hash, under another
  run selects that run's tab first.
- A run panel: the ribbon, then a two-column workbench: left
  `Journal & Material` (the journal form or entry with `Ändern`, the
  withdrawals with `Entnahme buchen ▾`, the batches made with
  `Charge erfassen`), right `Aufgaben & Checklisten` (the run's tasks
  with their checklists and `+ Aufgabe`); under both a run action row
  (`Ansatz abschließen`, `Fehlgeschlagen`, and the others in `⋯`).
  `Ansatz abschließen` is primary only when the run names nothing as
  `Als Nächstes`; otherwise the next step's control is the one primary
  button. The journal form stays in the DOM (inside a `details`
  opened by `Ändern` once an entry is named) so the run keeps its
  form. The columns stack below 56.25rem.
- The ribbon: four cells `1. Laborjournal`, `2. Entnahmen`,
  `3. Aufgaben`, `4. Charge erfassen`, each with a one-line status (the
  entry, `<n> gebucht`, `Analytik <a>/<b> · Sonstiges <c>/<d>`, the
  batch) and `✓` when done; the next step is accented and labelled
  `Als Nächstes` (the summary's `Next work` already reads `Nächster
  Schritt`), and its control in the workbench is the run's one
  primary button.
- The closing line under the tabs, on the current stage of a running
  order: `Stufe <n> abschließen:` then the three conditions with `✓` or
  `○`, then `Stufe abschließen` as the primary button when offered
  (signed in, all three met); otherwise no button.

### Run steps (computed in `tasks/views.py`)

- `Laborjournal` done when the run names a journal entry.
- `Entnahmen` done when a withdrawal not reversed was booked into it.
- `Aufgaben` done when every task under the run is finished, or it has
  none.
- `Charge erfassen` done when the run made a batch.
- Steps show for every run of a planned or running order; an ended,
  failed or cancelled order shows none, nor the closing line.
- The next step, for a run neither done, failed nor skipped of a
  planned or running order: `Laborjournal` while it names no entry,
  else `Charge erfassen` while it made no batch, else `Aufgaben` while
  a task under it is open, else none. `Entnahmen` is never the next
  step: a stage without substrates takes none, and it may stay not
  done. The rule puts `Charge erfassen` before `Aufgaben` although the
  ribbon numbers them the other way, as variant A shows it: analytics
  usually names the batch, so recording it comes first.
- The closing conditions read the runs that are neither failed nor
  skipped for the entry and the batch, and a done run that made a
  batch for `Ansatz erledigt`, so all three are met exactly when
  `Stage.can_finish` holds.

### Alternatives rejected

- Variant A's stacked runs and variant C's timeline: not chosen.
- Keeping `Stufe erledigt` in the band: duplicates the stage's action
  and was the band's competing primary button.
- `Entnahmen` as a required step: stages without an entry or
  substrates book none.

## Risks / Trade-offs

- Tabs hide a failed run's details behind a click; its tab shows its
  state and entry, enough to find it.
- Removing `step` breaks any bookmark or script posting to it; before
  1.0 that is accepted.
