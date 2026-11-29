## Context

The shell holds one native `<dialog id="lab-dialog">` driven by the
Stimulus `DialogController` in `lab.js`. A link `a[data-dialog]` loads
its `href` with htmx into `#lab-dialog-body`; the view, seeing an htmx
request that is not a history restore (`for_dialog`), renders only the
`form` partial of `inventory/form.html` (or of the consumption form),
which posts with `hx-post` back into the dialog. A valid save answers
`204` with `HX-Trigger: lab-saved` naming the record; the controller
then fetches the page's own address, morphs every `[data-refresh]` part
of it into place, restores sorting, scroll and the master–detail
selection, closes the dialog and returns focus. Without htmx every URL
is a complete page that posts as a page and redirects with a message.

These helpers (`for_dialog`, `sign_in_next`, `item_form`,
`render_form`, `form_page`, `saved`) live in
`inventory/views/common.py`; the tasks, registry and journal views
render their own templates (`tasks/form.html`, `registry/form.html`)
without them, so their forms cannot open in a dialog today.

Mockups the owner accepted: `~/local/workspace/orgsyndb/dialog-forms`
(not in the repository), screens 01, 02, 06 and 07 for this change.

## Goals / Non-Goals

**Goals:**

- Every data-entry form opens in the dialog wherever it is offered.
- One dialog look matching the main lists and record pages: title and
  optional context line, quiet body, footer with the buttons that stays
  in view, three widths, full screen on a narrow window.
- Required marks, an error summary, a discard prompt, the new record
  selected after creating it from its list.

**Non-Goals:**

- Searchable pickers, unit suffixes, decimal input (`form-pickers`).
- Growing delivery-note rows, "save and add another"
  (`delivery-note-rows`).
- Live booking previews (`booking-previews`).
- The accounts' forms (sign-in, access tokens) and the admin.
- One-click POST actions without fields (a task's `Beginnen`, `Stufe
  erledigt`, the reversal of a withdrawal): they stay buttons.

## Decisions

**Shared helpers in `orgsyndb_web`.** Move `for_dialog`,
`sign_in_next`, the decorator `item_form` (renamed `form_view`, since
it guards every form), `render_form`, `form_page` and `saved` into a
module of `orgsyndb_web` (e.g. `orgsyndb_web/dialogs.py`), and use them
from the inventory, tasks, registry and journal views. The inventory's
callers import from there; no alias stays in `common.py`.
Alternative rejected: a copy per app, which would let the four drift.

**One shared form template.** `orgsyndb_web/form.html` with the partial
`form` replaces `inventory/form.html`, `registry/form.html` and
`tasks/form.html`: it renders hidden fields, required marks, the error
summary, fields (check boxes, multiple check boxes in a `fieldset`),
help texts, the inventory's `datalist`s and the substance `datalist`,
`multipart` encoding when the form has a file field, and the buttons.
The delivery note, open delivery, collection and consumption forms keep
their templates and render the same header, summary and footer through
included partials. The view passes the title, an optional context line,
the dialog width (`narrow` default, `wide`, `sheet`) and the cancel
address.

**Every dialog save answers `204`.** `saved(request, text, target,
record=None, created=False)` answers a dialog request with `204` and
`lab-saved` whether or not a record is given (open deliveries name
none today); with a record it names it under its kind's key as now.
A form that has nothing left to offer when requested for a dialog (the
collection of a recipient without open deliveries, which redirects as a
page) answers through the same path, with the page answer's message,
instead of a redirect htmx would follow into the dialog.

**Selecting the created record.** With `created=True`, `lab-saved`
adds `select`: the record's kind (`item`, `batch`, `note`, `task`,
`substance`) and the value its main list's `selected` parameter takes
(the pk, the task number, the substance key). Each main list's
master–detail element declares the kind it lists (a Stimulus value,
e.g. `data-master-detail-kind-value`); the article, planning, bulk,
vessel and category lists declare none of these. `_onSaved` passes the
event's `select` to `_refreshPage`, which today builds the fetch
address from each pane's current item. For a controller of that kind
it fetches with `selected` set to the new value; when the fetched list
has no row for it (filtered out, or the list is empty), it fetches
again with the prior selection, so the order is: the new record when
shown, the prior one while shown, the server's default. Records made
as a side effect (the article of a new item) carry no `select`.
Alternative rejected: the server redirecting the page to the list with
`selected`, which loses the filters and view the user set and breaks
"the address does not change".

**Refresh parts on every page that offers a form.** Pages that
open a dialog today mark their changing parts `data-refresh`.
`refreshParts` morphs only existing `[data-refresh][id]` elements, so
record pages that will (task, substance, batch, vessel, delivery note,
lab notebook) and the plain lists (lab notebooks, vocabularies) get one
stable wrapper with an `id`, as the article page's `#article-refresh`,
around the record band (heading, state badges, back link, actions) and
everything below it, rendered also when the page lists nothing. Lists
whose filter choices a save can change (the article list's categories
after a new item) mark those filters too. Marking parts is not enough
evidence: the controller tests compare the morphed page with a fresh
render for a heading, state and action change.

**GET forms open a dialog too.** The item list's `Auswahl abgeben` is
`form#pick` (GET, `/lab/inventory/deliveries/open/new/`) whose check
boxes sit in the rows and join it through `form="pick"`. The
controller handles a submit of `form[data-dialog]` with method GET as
it handles a link: it builds the URL from the form's elements
(`form.elements`, so the associated check boxes count, in document
order) and opens it in the dialog. Without the script the form submits
as a page, as today.

**Scope of "every form".** Links and form-requesting buttons to the
forms listed in the specs. Not: the accounts' and admin's forms;
one-click POST actions (task actions, the withdrawal reversal); forms
embedded in a page (the step journal editor on the task page); links
inside an open dialog to another state of the same form (consumption
quarters), which load into the same dialog as today, after the discard
prompt when changed.

**Discard prompt in the dialog, not `confirm()`.** The controller marks
the dialog changed on the first `input` or `change` event inside the
form, and after any POST answer that shows the form again (errors,
`Menge vorschlagen`), since the user's input is in it. A link inside
the dialog that loads another state of the form asks first too.
Closing while changed (`Abbrechen`, the close button, Escape through
the `cancel` event) shows a prompt region inside the dialog, above the
footer, with `Weiter bearbeiten` (focused) and `Änderungen verwerfen`;
Escape while the prompt shows keeps editing. Its text comes from a
`<template>` in the shell, translated server-side. A save, or closing
an unchanged form, closes at once. Alternative rejected: the browser's
`confirm()`, which cannot be styled and is blocked in some embeddings.

**Error summary server-side.** The shared form template renders, when
the form has errors, a `div.lab-error-summary` with `role="alert"`
heading the errors and listing each field error as a link to its
field (`#<auto_id>`) labelled with the field's label, and each
non-field error as text. Focus stays on the first field in error, as
today; the `alert` role announces the summary.

**Required marks.** The template marks a field whose form field is
`required`: its label carries a `*` with `aria-hidden="true"`; for a
multiple check box field rendered as a `fieldset` the mark goes on the
legend, and no `required` attribute is added to the boxes (Django
omits it there, rightly, since `required` on each box would demand all).
Fields required only conditionally are `required=False` in their forms
today (delivery rows, the open delivery's recipient, a step batch's
yield) and so stay unmarked; nothing in validation changes. The footer
notes `* Pflichtfeld` (`* Required field`) when a field is marked.

**Look.** CSS in `lab.css` only, on existing tokens: header (title,
context line), scrolling body, footer pinned to the dialog's bottom
holding the note and the buttons, primary button filled; widths by a
modifier on the dialog body's root (`lab-dialog--narrow`, `--wide`,
`--sheet`) selected with `:has()`; below the narrow breakpoint the
dialog fills the viewport. The page fallback keeps today's page layout
with the same form markup.

## Risks / Trade-offs

- [Every form view changes its signature] → the helpers move in one
  task with the inventory's callers, the suite green before the other
  apps follow.
- [Pages that never refreshed in place] → each gets one wrapper
  around band and body; server tests assert the parts, and the Node
  controller harness (`test_stimulus_controllers.py`) checks a morph
  against a fresh render.
- [Script behaviour untested by the server suite] → the discard
  prompt, GET-form opening and created-record selection are tested in
  the Node harness that already drives `DialogController`.
- [File upload in a dialog] → htmx sends `multipart/form-data` when the
  form's `enctype` says so; the substance form keeps `enctype`.
- [Script-driven forms inside the dialog] (batch narrowing on delivery
  rows) → Stimulus controllers connect on insertion; no change needed,
  checked in the browser.
- [The discard prompt is script-only] → without the script the form is a
  page and the browser's own navigation applies.

## Migration Plan

None: no data or URL changes. The page fallbacks keep their URLs.
