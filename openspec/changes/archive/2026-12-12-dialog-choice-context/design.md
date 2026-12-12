## Context

Forms open in a dialog whose first field gets the focus. Tom Select's
`openOnFocus` default opens an empty choice's list on that focus; only
a choice with a value starts closed today. Creation forms already read
their key from the query (`?article=`, `?substance=`, `?sequence=`),
and step batches already hide a choice that their opener settles (the
source of a step's batch).

## Goals / Non-Goals

**Goals:** quiet first focus for every searchable choice; one
mechanism for fixing a choice, shared by every creation form; list
buttons that carry the selection.

**Non-Goals:** fixing rows of multi-row forms (`Abgabe buchen`), fixing
sub-dialog links inside forms, choices on edit forms.

## Decisions

- **`fixed=1` in the query, not a new path.** The links keep their
  addresses, a reload or a new tab keeps the fix, and the form posts to
  its own address, so the fix holds on post and after `Speichern und
  weitere`. A path per opener (`/articles/<id>/items/new/`) would
  duplicate views for no gain.
- **A fixed field is a disabled hidden input.** A shared helper in
  `orgsyndb_web` swaps the field's widget for `HiddenInput`, marks it
  `disabled` and sets its initial value, when the value is among the
  field's choices. Django then cleans the initial value and ignores the
  posted one, the layout puts the field among the hidden fields, and no
  sub-dialog link renders. Scripts that read the driver by name
  (`substanceOf`) still find its value.
- **The task form narrows on the server.** With a fixed substance the
  sequence choices are those making it; a fixed sequence fixes `route`
  and drops `steps_total`, so the layout shows no mode switch. The form
  keeps the `conditional-fields` controller for the stock note.
- **The selection is read at click time.** A list button names the
  query parameter and the rows' element; `lab.js` adds the
  `aria-current` row's value when the dialog opens. The button's
  address stays unchanged, so the focus-after-save check still matches.
- **Every searchable choice uses `openOnFocus: false`** and the click,
  input and down-arrow handling that chosen choices already use.

## Risks / Trade-offs

- A disabled hidden field shows its error nowhere visible; the helper
  fixes only a value the field offers, so the error cannot arise from
  the query.
