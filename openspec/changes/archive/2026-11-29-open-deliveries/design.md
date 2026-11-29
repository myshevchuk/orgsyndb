## Context

A current delivery note books one `delivery` movement per line, after an
`assignment` where the line's batch lacks containers
(`webapp/inventory/bookings.py`, `book_note` and `_deliver`). A line is
matched to its delivery by note, item and batch (`counted_lines` in
`webapp/inventory/figures.py`), and consumption, the overview and
planning all read delivery lines dated by their note. `Movement.
delivery_note` is already nullable, since fillings, corrections and
openings name no note.

The lab's practice is to hand products out first and write one note a
week. The owner asked for that workflow and for weekly demo notes on one
weekday; the run was unattended, so every decision below was taken by
the orchestrator and is reported afterwards.

## Goals / Non-Goals

**Goals:** book a handout at once, against a batch, lowering stock; keep
it listed until a note collects it; make that note in one step from the
handouts chosen; demo notes weekly on a Friday.

**Non-Goals:** a recipient per handout; collecting open deliveries into
a note that also has typed rows; historical notes from open deliveries;
changes to planning or the overview, which keep reading lines.

## Decisions

1. **An open delivery is a `delivery` movement with no note.** It uses
   the existing booking path (`_deliver`'s assignment-then-delivery),
   locks, shares and reversal. Rejected: a separate handout record that
   books the movement only when collected, since stock would then stay
   too high all week, which is the defect being fixed.
2. **Collecting sets `delivery_note` on the deliveries, once.** This is
   the one exception to "movements are never edited". The assignment an
   open delivery booked keeps no note: nothing reads an assignment's
   note but the note page's movement list, and finding the assignment
   that belonged to a delivery would need a new link for no visible
   gain. Rejected: rebooking (reverse and deliver again) at collection,
   which would double the ledger.
3. **One line per item and batch, count the sum.** The unique
   constraint on note, item and batch stays. A line may therefore hold
   several deliveries; reversal stays per delivery, a line is reversed
   when all its deliveries are and partly reversed when some are, and
   `counted_lines` counts the containers of its deliveries not
   reversed, and leaves out a line whose deliveries are all reversed, so
   that planning's order count and rhythm see no empty order. Every
   reader that matches a line to one delivery by note, item and batch
   (`counted_lines`, the note's reversal state, `note_context`, the
   batch page) matches it to all of them instead. Rejected: one line per handout, which would need the
   constraint dropped and a line-to-movement link.
4. **Consumption counts a delivery once a note collects it, dated as the
   note.** Consumption, the overview and planning stay line-based and
   untouched. The cost: a handout counts up to a week late, and one at
   the end of a quarter may count in the next. Rejected: counting open
   deliveries by their own date, which would turn every line-based
   reader into a movement-based one for a lag the lab's paper notes have
   anyway.
5. **A separate collection form, every open delivery checked by
   default.** The new delivery note form is unchanged, so an ad-hoc note
   to an outside recipient never sweeps up the week's handouts.
   Rejected: offering open deliveries on the new note form, which mixes
   rows that book with lines that do not, and makes unticking the
   default a trap.
6. **The collected note's date** is today by default, never after today,
   and never before the newest delivery it collects.
7. **Concurrency.** Collection locks the items concerned, as bookings do,
   then claims the chosen deliveries with one conditional update
   (`delivery_note` empty, no reversal); fewer rows claimed than chosen
   refuses the whole note. Reversal locks the item too, so a reversal
   and a collection of one delivery serialize.
8. **Open deliveries need an article number and a batch**, as note lines
   do, so that the note collecting them is valid. The form reuses the
   new-note rows (offered items, batch narrowing, errors at the row).
9. **Demo: Friday.** Each Friday from `O` on, if any open delivery was
   made before it, a note collects those; a Friday's own handouts wait
   for the next note. Historical orders before `O` are grouped into
   weeks ending on a Friday: the note of a Friday records the orders of
   the Saturday before it through that Friday, so weekend orders go to
   the following Friday and no note is dated before an order it records.
   Orders after the last Friday before `O` are moved to that Friday by
   the generator. The order generator leaves some seeding days with no
   handout since the last Friday (2026-02-14 and 2026-11-07 among the
   tested days), so the data set books one extra open delivery on `D`,
   after the newest note, of an item that holds containers then; its
   containers are counted in the timeline's stock checks. The
   reversed copy of one historical note stays: it is a correction of a
   wrong entry, not a second note issued that week, and it carries the
   scenario of a reversed historical note.
10. **The demo's reversed delivery** is reversed after its note
    collected it, so the delivery list still shows a current note as
    partly reversed. The timeline names the one delivery (item, batch and
    day) and the reversal day, the first day after the collecting Friday;
    the stock simulation and the batch shares credit the return on that
    day, and the seed reverses that one movement, not every delivery of
    the item on the note.

## Risks / Trade-offs

- Weekly notes give planning fewer, larger orders; its rhythm and the
  demo's levels on every seeding day may shift. The demo tests catch a
  missing level class; the data set's order sizes are tuned if needed.
- The demo's order generator dates orders on any day; grouping them by
  week changes the note numbers and line counts the demo tests read.
- No layout is specified (owner, 2026-11-22): where the links sit is
  left to the templates.

## Migration Plan

None: no schema change, and the demo is reseeded.
