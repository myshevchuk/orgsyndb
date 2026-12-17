## Context

The owner compared two mock-up sets on 2026-12-17 and chose: a
section `Lieferungen` with the tabs `Offene Abgaben` before
`Lieferscheine`; one widget per recipient on the open-delivery list;
split lists with details panes for the notebooks and the historical
delivery notes, the latter as the first tab of `Wartung`; an empty row
with a hint and a reset link; and a selection on the item list that
survives filtering until the page loads again.

The main lists share one mechanism (web-app "Main lists", "Live
lists"): a filter form updating `#item-rows` in place, sortable
headers, a selected record, a details endpoint and a view cookie. The
two new lists join it rather than building their own.

## Goals / Non-Goals

**Goals:**

- The three legacy pages use the lab frame, menu band and buttons
  every other list uses.
- Open deliveries are one click from the navigation.
- Every main list says when nothing matches and how to get back.
- `Auswahl abgeben` can gather items across several filters.

**Non-Goals:**

- Reversal of delivery notes and the vessel lists (wave 3.2).
- Settings on the maintenance page (wave 4.1).
- Layout below 1650 px.
- A date of the latest entry on the notebook list: entries carry no
  date of their own.

## Decisions

**The navigation link of `Lieferungen` opens `Offene Abgaben`.** A
section's link opens its first tab, as `Endprodukte` opens `Gebinde`;
the owner put `Offene Abgaben` first. The section claims the prefix
`/inventory/deliveries/`, so note pages, the open-delivery form and the
note forms lie in it; `Endprodukte` gives that prefix up. Rejected:
opening `Lieferscheine` while `Offene Abgaben` stays first, which
would make the first tab the one never landed on.

**The paths stay.** `/inventory/deliveries/` and
`/inventory/deliveries/open/` keep their addresses; only their section
and labels change. Moving them would touch every form redirect and
test for no gain.

**`Wartung` is a section with one tab.** The owner wants later
maintenance areas as further tabs, so the tab bar is there from the
start. The historical note list lives at `/maintenance/` itself, its
details at `/maintenance/<id>/detail/`, which answers 404 for a note
that is not historical. The delivery list keeps listing historical
notes, marked `nachgetragen`, as before. Rejected: reusing the
delivery list's details endpoint, whose redirect without HTMX leads to
the delivery list, not to `Wartung`.

**A historical note opened from `Wartung` returns there by
`?from=maintenance`.** The note page cannot tell otherwise which list
the reader came from when the page was opened in a new tab. With the
parameter, its back link leads to `/maintenance/?selected=<id>` and
reads `Historische Lieferscheine`; without it, to the delivery list.
The maintenance list's links carry the parameter. Rejected: always
leading historical notes to `Wartung`, which sends a reader who came
from `Lieferscheine` to the wrong list.

**Back links name the tab.** In the lab frame a list's `h1` is
visually hidden and the visible label is the section tab, so a back
link reading `Endprodukte` names something the reader does not see.
The rule becomes: the label of the list's tab, or its heading where the
list has no tabs. Batches, vessels, orders and substances already read
that way; the article and the delivery note change.

**The notebook list filters by owner initials.** `owner=<initials>`,
as the order list's `person` does, keeps the address readable. The
search covers the code, the owner's initials and display name, and the
note.

**The empty row is one rule with one exception.** While a filter is in
force the row says `Keine Treffer für diesen Filter` and links
`Filter zurücksetzen` to the reset address; otherwise a list may keep
an empty text of its own, as the planning list's `Kein Artikel braucht
eine Synthese …` does, else `Keine Einträge`. A filter is in force when
any filter parameter differs from its default, so the order list's
default state filter is not one. The reset address keeps the order and
the selection, as the item list's `Zurücksetzen` already does.

**The selection lives in the page, not the address.** The item list's
script keeps the ticked item ids while the page lives; the rows it
swaps in after filtering come back ticked where their id is kept, and
ticked items no longer shown are sent as hidden fields of the
`Auswahl abgeben` form. The boxes carry `autocomplete="off"` so a
reload does not restore them. Rejected: keeping the selection in the
address or a cookie, which the owner ruled out by asking that a reload
clear it.

**The selection stops at 50.** The open-delivery form holds at most
50 rows (Delivery rows), so the item list disables the other boxes
once 50 are ticked rather than letting the count promise rows the form
drops. Rejected: raising the form's limit, which belongs to wave 3.2's
work on deliveries if anywhere.

**An order's article without a forecast links to the article page.**
The planning list lists only articles with a forecast, even with
`all=1`, so there is nothing to select there.

## Risks / Trade-offs

- [Two lists of historical notes] The delivery list and `Wartung` both
  list them → the back link names the list the reader came from, and
  the two lists differ in purpose: all notes against catch-up entries.
- [Hidden ticks surprise] A reader may forget items ticked under
  another filter → the button's count includes them, so `Auswahl
  abgeben (3)` with one visible tick shows that two are hidden.
- [A section with one tab] `Wartung` shows a tab bar of one tab until
  4.1 adds settings → accepted at the owner's request.
