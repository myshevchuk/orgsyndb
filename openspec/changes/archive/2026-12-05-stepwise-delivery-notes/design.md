# Design: Stepwise delivery notes

## Context

Stock leaves through `bookings.book_open` (open deliveries and own use)
and, until now, through `bookings.book_note` with `historical` off. A
current note made by `book_note` books its deliveries itself, naming the
note on each delivery and assignment; one made by `collect_note` books
nothing and sets `delivery_note` on the open deliveries it collects.
Both paths read the same afterwards: the note's page, its reversal
marks and the consumption figures follow the delivery movements that
name the note. The operator settled two questions before this proposal:
historical notes get a dedicated route in a maintenance section, and an
item offers one delivery action leading to the open-delivery form.

## Decisions

### The new delivery note form becomes the collection flow

`/lab/inventory/deliveries/new/` keeps its name, `Neuer Lieferschein`,
and its place as the delivery list's primary action, but makes notes
from open deliveries only. It takes `?recipient=<key>`; the collection
form moves there and `/lab/inventory/deliveries/collect/` is removed,
with every link, test and spec brought to the one path.

Without a usable recipient the view decides the first state from the
open deliveries: none, an empty state with `Abgabe buchen`; one
recipient, that recipient's collection form, as if named; several, a
list of those recipients with their counts, ordered as the open-delivery
list orders them, each a link to `?recipient=<key>` shown in the same
dialog (web-app "Form dialogs": a link to another state of the same
form). A `recipient` naming no recipient, or one without open
deliveries, is treated as absent, so a stale link lands on the current
choice rather than on a refusal.

The first states are for GET alone. A post naming a recipient keeps the
collection's refusals, also when none of that recipient's open
deliveries is left by then: a delivery collected meanwhile or by
another recipient is an error on the form, not a fall back to a first
state. A post without a recipient answers as a GET without one would.

The delivery list shows the number of open deliveries beside its link
to the open-delivery list. Booking from the empty state raises it and
collecting lowers it, so it joins the parts a dialog save refreshes
(web-app "Form dialogs"), as the note count does.

Rejected: a recipient select with a submit button on the first state.
It adds a field the dialog would mark as changed and ask about on
cancel, for a choice of usually two or three recipients; links say the
counts too. Rejected: keeping `/collect/` beside `/new/`; before 1.0 no
alias is kept.

### Historical notes in their own form, under `Wartung`

`/lab/inventory/deliveries/historical/` serves `Historischer
Lieferschein`: the fields and rows of the old new-note form, always
historical, without the check box. The URL stays under the deliveries
so that the page belongs to the end products' section in the navigation
and the saved note's page follows naturally; the form is offered only
from `/lab/maintenance/`, where it opens in a dialog.

`/lab/maintenance/` is a plain page listing catch-up actions, each with
one sentence saying what it is for; the form links show for a signed-in
user, as every form link does. The view lives in `inventory` for now
because its one action is an inventory form; the URL is mounted at the
root URL configuration so later actions of other apps can join it. The
navigation gets a link `Wartung` in the lab's group through
`site/hugo.toml` and the interface strings in `site/i18n/`, which the
site-theme "Navigation" requirement makes the only source of entries;
the specs name the page, not its menu position.

`Verbrauch nachtragen` stays on the item page and in its details. It is
an action on one item and quarter; moving it would need an item choice
on the maintenance page and duplicate the item page's quarter table.
STATE.md keeps it and the other catch-up ideas.

Rejected: a mode switch on `Neuer Lieferschein` (operator's decision).

### One delivery action per item

`Abgabe buchen` on the item page and in the item list's details leads
to `/lab/inventory/deliveries/open/new/?item=<id>`. The open-delivery
form's title and the open-delivery list's link become `Abgabe buchen`
too, so one name means one form. The form books for a recipient or for
own use, as before.

### `Neuer Empfänger` inline

The open-delivery form's recipient choice gets a sub-dialog link, as
the new-batch form's supplier has: `term_new` already serves
`#lab-subdialog` and answers `lab-saved` with the term's `key` and
shown `label`, and the `subdialog-select` controller adds and selects
the option. The link is left out when the form is itself in the
sub-dialog. Nothing else changes in the open-delivery form.

### No current note without collection

`bookings.book_note` becomes `bookings.book_historical_note(user, *,
date, lines, number, recipient, note)`, which always records a
historical note: lines checked as before, the quarter check, no
movement. A current note is made only by `collect_note`. The form class
becomes `HistoricalNoteForm`, without `historical`; the row preview
treats it as historical from its class rather than from a posted field.

Tests that set up current notes through `book_note` instead book open
deliveries to a recipient and collect them; a support helper does both.
This changes what those fixtures store in two ways: each delivery also
names the recipient, and an assignment names no delivery note. No
requirement depends on either for a collected note.

No model changes. Existing current notes whose deliveries a note booked
directly keep showing as before, because every view reads the
deliveries that name the note; no migration is written (before 1.0 the
demo is reseeded).

Rejected: keeping a one-step `book_note` in the package for fixtures
and the demo. Nothing in the application would call it, and the
requirement it served goes.

## Risks

- The fixture move touches many test files. They are rewritten
  mechanically by the test writer; the suite's figures (consumption,
  levels, forecasts) must stay identical, which checks the move.
- The first state in a dialog must keep the dialog's behavior: an empty
  state has no field, so cancel closes without asking.
