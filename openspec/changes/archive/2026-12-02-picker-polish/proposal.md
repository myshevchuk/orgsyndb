## Why

After `form-pickers` the owner found that the searchable pickers look
unlike the other fields (lower, smaller type), and that many choices
among records are still plain selects: the assignee, the sequence, a
notebook's owner, the inventory group, a term's parent, a filling's
vessel, a correction's batch, a withdrawal's step and a transfer's
target. First of four changes the owner approved on 2026-12-02; the
others turn the free-text category, recipient, supplier and storage
fields into vocabularies.

## What Changes

- Every choice among records in a lab form becomes a searchable picker;
  choices among a few fixed values (unit, source, status, priority,
  quarter) stay native selects. Filters and check-box lists are out of
  scope.
- Pickers and native selects take the height, padding, font, border
  and focus ring of the text inputs, in light and dark mode.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-app`: Searchable choices (every choice among records).

## Impact

- Form fields' widgets in `tasks/forms.py`, `journal/forms.py`,
  `vocabulary/forms.py`, `registry/forms.py`, `inventory/forms.py`
  (`data-controller="searchable-choice"`); `lab.css`. No model, URL or
  data changes. Tests under `webapp/tests/`.
