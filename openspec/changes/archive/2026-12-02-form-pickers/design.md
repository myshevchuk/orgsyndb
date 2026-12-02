## Context

`form-dialogs` (merged 6421353) renders every lab form through
`orgsyndb_web/form.html` and `form_parts.html` and opens it in the
shell's dialog. Choices today: `SubstanceKeyField` (a `TextInput` with
`list="substances"`, cleaned by key), `ItemChoiceField` and
`BatchField` (native selects; `BatchField` groups by substance and the
`batch-narrow` Stimulus controller narrows a row's batches to its
item's substance), `TermsChoiceField` with `CheckboxSelectMultiple` for
chemical classes (`TreeIterator` indents by depth). Amounts use
`registry.forms.decimal_field` (`localize=True`, so a comma parses).
The lab browser is Chrome. Mockups: screens 03–05 of the owner's
`dialog-forms` set.

## Goals / Non-Goals

**Goals:** searchable single and multiple choices with Tom Select for
the named fields; substance shown by name, article number and key;
classes with parent paths; amount fields with decimal input mode and
units beside them; no change to what forms post or accept.

**Non-Goals:** remote (server-search) loading — the lists are small
enough to ship whole (about 110 substances, 50 items in the demo; the
lab's real lists are of the same order); growing delivery rows
(`delivery-note-rows`); booking previews (`booking-previews`); the
task priority (stays editable, owner 2026-12-02).

## Decisions

**Tom Select, vendored.** `tom-select.complete.min.js` and
`tom-select.css` of one pinned release (2.4.x or later, the newest
release at implementation, recorded in the commit) under
`webapp/orgsyndb_web/static/tom-select/` with its licence (Apache
2.0). It needs no other library. Its CSS is overridden in `lab.css`
with the app's tokens, dark mode included. Alternatives rejected: a
home-grown combobox (accessibility work Tom Select already does);
`appearance: base-select` (no search).

**A Stimulus controller `searchable-choice`.** Marked on the control
(`data-controller="searchable-choice"`), it creates the Tom Select
instance on connect and destroys it on disconnect, so dialogs and
morphs (Idiomorph) set it up and tear it down. Options keep their
`optgroup`s. `create: false`; `maxOptions: null`; results in native
order (`sortField: [{field: "$order"}]`, `lockOptgroupOrder: true`)
and a custom `score` that matches the whole typed text as a
case-insensitive substring, so space-separated words are not matched
apart. Tom Select is loaded by the shell on every lab page, so a
dialog opened over a list page finds it. Escape inside an open list is
handled on keydown in the capture phase on the control's wrapper:
the list closes and the event's propagation stops, so the dialog's
keydown handler (which does not check `defaultPrevented`) never sees
it; the dialog acts only on an Escape with the list closed. Typing in
Tom Select's search input does not mark the dialog changed: the
dialog's input listener ignores events from `.ts-control input`;
choosing or removing an option fires `change` on the native control,
which does. Changes from
the instance fire `input`/`change` on the native control, so the
dialog's changed state works.

**`batch-narrow` stays the owner of the batch options.** It edits the
native select's options as now (hiding and disabling whole
optgroups) and then asks the row's `searchable-choice` to resync
from the enabled, visible options only, clearing a chosen option no
longer offered in both controls, (`sync()` / clear and re-add options from
the select), through a Stimulus outlet or a custom event on the select
(`lab:options-changed`). Without the script nothing changes.

**Substance as a choice.** `SubstanceKeyField` keeps its contract
(cleaned value the substance, error for an unknown key) but renders a
`Select` whose options are every substance, value the key, text
`<shown name> · <article number> · <key>` (article number left out
when there is none), ordered by shown name regardless of case, with an
empty first option for every substance field, required or not, so
an untouched choice submits nothing. Each option carries
`data-substance="<key>"`, which `batch-narrow`'s `substanceOf()`
reads for a select, so the new-item form's batches still narrow. A
`?substance=` key that names no substance selects nothing. The `substance_datalist` tag and
`DATALIST` go. A posted key not among the options still reaches
`clean` and errors as today.

**Classes with parents.** `TermsChoiceField` for chemical classes uses
`SelectMultiple`; the label of each option is the path of shown labels
from the root, joined by ` › ` (a `TreeIterator` variant or
`label_from_instance` reading the parents; parents are few, so a dict
of terms by id built once per form avoids a query per option).

**Amounts.** Parsing stays as it is: `decimal_field` localizes, so the
interface language's separator is accepted (German takes both comma
and point, English the point). `decimal_field` already sets
`inputmode="decimal"`; count fields
`inputmode="numeric"`. A field whose unit is fixed by the record gets
the unit as a suffix (`lab-input-unit`); amount+unit pairs (`amount`
/`unit`, `yield_amount`/`yield_unit`) render as one group in the
shared field partial, by a form attribute naming the pairs
(`unit_pairs = {"amount": "unit"}`).

## Risks / Trade-offs

- [Tom Select inside a dialog's top layer] → its dropdown renders
  inside the control's wrapper (`dropdownParent` unset), so it stays in
  the dialog's top layer; checked in the browser.
- [A substance choice of hundreds of options] → fine for Tom Select;
  the native fallback is a long select, acceptable since the lab runs
  Chrome with scripts.
- [Existing tests reading the datalist] → they change with the
  contract; listed in tasks.

## Migration Plan

None: no data or URL changes.
