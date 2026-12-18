## Context

The owner picked the page from four rounds of mock-ups on 2026-12-18.
They are outside the repository, in the workspace
`audit-mockups-3-1*`. The page is built to the last round's variant
B (`audit-mockups-3-1-page/neon/`), with the controls from the
earlier rounds:

- **Stage shell:** full width. On the left, the stage list: numbered
  steps (`✓` when done), each step's name, procedure ID, run count
  and done date, and `+ Stufe` in its head. Below it, the group
  `Auftrag` holds `Nacharbeit` with its count. On the right, the
  chosen stage, or `Nacharbeit`. There is no separate `Nacharbeit`
  widget.
- **Stage workspace:**
  - The head holds the stage's name and procedure link, and a `⋯`
    with `Nach oben`, `Nach unten` and `Stufe entfernen` where they
    apply. A free stage has an inline pencil to rename it.
  - Run tabs, with `+ Ansatz` as the last tab.
  - The run toolbar under the tabs: state and assignee on the left;
    the hint or `Ansatz abschließen`, and a `⋯` with
    `Fehlgeschlagen`, on the right.
  - The ribbon, then two columns: journal and material, and the run's
    tasks and checklists.
  - Below: the stage's tasks, then the closing strip at the stage's
    foot.
- **Status cards:**
  - `Fortschritt` gains `Beginn` and `Ende`.
  - `Nächster Schritt` gains `Bearbeitung`, the assignee, at its foot.
    The owner put the assignee there because the people at work on an
    order follow its stages and tasks.
  - `Planung` gains the priority badge with its mark and `Geplanter
    Beginn`.
  - `Angelegt` goes to the right of the `Änderungen` bar.
  - The `Auftragsdaten` column goes. The cards and the shell span the
    page.
- **Order `⋯`** beside `Bearbeiten`: `Verwerfen` and
  `Fehlgeschlagen`, each where it applies, opening its confirmation.
- **Dialogs:** Neon's style from round 1. `Stufe hinzufügen`; the
  withdrawal pick table with a search field; `Neuer Ansatz`; the task
  form, aware of where it was opened.
- **Flask rows:** a `⋯` with `Umfüllen` and `Entsorgen`.

## Decisions

- **Specs keep out of layout.** The owner's standing rule: a
  requirement names what the page shows and offers, never where.
  - The rail, the cards and the toolbars live here and in the
    mock-ups.
  - "Stage headers" existed only to fix the fold toggle's controls.
    It goes with the fold.
- **One stage at a time.** "Order page" already showed the current
  stage in full and the rest on request. It now says that the list
  shows every stage with its state and counts, and one stage shows in
  full. The list, the chosen stage and the chosen run survive the
  htmx refreshes, as the outline's run tabs already do.
- **The end date is a field of `end`, not a new action.** The bare
  POST takes an optional `ended` and keeps today as its default, so
  existing callers keep working.
  - The dialog is the UI's path.
  - Stages done by the end and the small rests written off take the
    end date. Their history then tells the same day as the order.
- **Moving the end date earlier moves later stage dates with it.** A
  stage done after its order ended would contradict the record. The
  small rests written off keep their booking date: the ledger is not
  rewritten.
- **The bare `cancel` and `fail` POSTs stay.** The audit brief asked
  to restrict `order_action` to `start` and `end`. The bare POSTs are
  already refused while a flask holds anything, so they bypass no
  disposal, and tests and the demo use them. Only the UI moves.
- **Withdrawal into a run is its own form.** The per-vessel form
  stays for the lists and the vessel page. The run form chooses the
  vessel among exactly those the popover listed, and books through
  the same booking.
  - The search runs in the browser: the list is at most a few hundred
    rows, already sent.
  - The server checks the vessel against the same set.
- **`Abfüllen` opens the real filling form.** It is preset with the
  count still to fill and the stage's newest open flask. Filling
  records the number of containers, which the owner named as the
  point of the task. The form stays the item's own, with its preview
  and proposal.
- **`kind=run` fixes the kind.** `+ Ansatz` asks for a run and gets
  one. The stage's task form then no longer offers `Ansatz`, so the
  two buttons cannot do the same thing.
- **Renaming is separate from composing.** Composition stops once
  work starts, but a name is a label. It may change in any state
  except on a failed or cancelled order, whose page offers no
  actions.

## Risks

- **The htmx answer of `start` and `end` replaces more than the
  outline:** the band, the cards and the outline. The answer is the
  page's refreshed content in one swap, `#record-refresh` or its
  equivalent. Tests check that it is not a redirect.
- **Browser tests of folding stages go**, together with the removed
  requirement. Tests of choosing a stage in the list replace them.
