## Context

A withdrawal is a `VesselMovement` whose `run` is an `Ansatz` task; the
run names its journal entry. The chain stays entry ← run ← withdrawal;
turning it into run ← page ← withdrawal waits for journal pages
(`openspec/STATE.md`).

## Decisions

- **The filling form's vessel label.** `vessel_label` already joins
  the vessel, its kind, the flask mark, its location and its amount for
  the filling form; the menu and the withdrawal form reuse it, so a
  vessel reads the same wherever it is chosen.
- **Group by substance in the menu.** A stage takes several substrates;
  their names as group headings say which substance each vessel holds
  without repeating the name on every entry.
- **The run in the preview, not a fixed line.** The form's run stays a
  choice; the preview already follows every field, so naming the chosen
  run there shows the whole booking, and shows nothing for a run not
  yet chosen.
- **The run as the run choice offers it**, `<order number> <substance>
  · <stage> · <run>`, with the run's journal entry after it, since the
  entry is the record the lab looks the work up by.

## Alternatives rejected

- A line above the form fixing the run when `?run=` is given: it would
  disagree with the choice once the user changes it.
- Naming the substance on every menu entry: long entries for a stage
  with one substrate, and the grouping says it once.
