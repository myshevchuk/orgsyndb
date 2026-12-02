## Context

`form-pickers` (merged 4dccfde) added the `searchable-choice` Stimulus
controller over Tom Select 2.7.0, marked on a control with
`data-controller="searchable-choice"`. Marked today: substance
choices, delivery and open-delivery rows' items and batches, the new
item's batch, the chemical classes. The owner's screenshot of `Neues
Gebinde` shows the Tom Select controls lower and in a smaller font
than the inputs.

## Goals / Non-Goals

**Goals:** mark every remaining choice among records; one field look
for inputs, native selects and pickers.

**Non-Goals:** the free-text fields with datalists (category, compartment,
box, location, recipient), which later changes turn into vocabularies;
the accounts' and admin's forms.

## Decisions

**Marking.** A shared helper (e.g. `searchable(widget)` or a
`SearchableSelect` widget) adds the controller to a field's widget;
fields: `AssigneeField` (task assignee, notebook owner), `SequenceField`,
`TermChoiceField` (inventory group, a term's parent), `FillForm.vessel`,
`CorrectionForm.batch`, `StepField`, `TransferForm.target`. Fields whose
widget already carries a controller (`batch-narrow`) keep it, the new
one appended.

**Look.** In `lab.css`, `.ts-wrapper .ts-control` takes the input's
`min-height`, `padding`, `font-size`, `line-height`, border and radius
so that it matches `.lab-field` inputs (which set padding, font, border
and radius but no `min-height`; the vendored `.ts-control` sets 13px type
and 18px line height, the app's `min-height: 2rem` adds to it); the open state and focus use
the inputs' focus ring; chips in a multiple choice fit inside that
height. Native `select` in lab forms is styled to the same box. Checked
side by side in Chrome on the new-item, new-task and substance forms,
light and dark.

## Risks / Trade-offs

- [An empty option with a label such as `–` on optional choices] → kept
  as the picker's empty option (`allowEmptyOption` for a labelled empty
  option, as `form-pickers` does for `unbekannt`).

## Migration Plan

None.
