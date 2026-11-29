## Context

After `open-deliveries`, a handout is a `delivery` movement with no
`delivery_note`; a weekly note collects it by setting that field. Every
reader that computes consumption, demand or delivered totals goes
through `counted_lines`
(`webapp/inventory/figures.py`), which returns `DeliveryLine`s dated by
their note: `ConsumptionBatch` and `consumption` for the item figures,
`overview/figures.py` (`delivered`) for the overview, and
`planning/plan.py` (`_item`: orders and rhythm from lines and note
dates). The recipient lives only on `DeliveryNote`.

The owner decided (2026-11-29, interactively):

- count each delivery on its handout date;
- the recipient is entered at the handout as free text with
  suggestions; notes group by the exact text;
- one note per recipient, made from the open-delivery list's group;
- a fixed recipient `Eigener Bedarf`, never open, never on a note;
- own use is left out of the consumption figures only; coverage, the
  level, the demand model and the rhythm count it.
- Codex implements (stage 4), with database access.

## Goals / Non-Goals

**Goals:** quarter-exact consumption; recipients at the handout; notes
per recipient; own use counted for planning and stock, not consumption.

**Non-Goals:** a managed recipient list; editing an open delivery's
recipient (a wrong one is reversed and booked again); recipient
suggestions on the new delivery note form; showing own use in the chart
or the overview; own use on current or historical notes.

## Decisions

1. **One reader of counted deliveries.** For consumption, demand and
   delivered totals, `counted_lines` gives way to one function returning
   counted deliveries, each with item, day, count, recipient, own use
   and, for a historical line, its note, so that one historical note's
   lines of an item make one order: every unreversed delivery movement (with or
   without a note), dated by the movement, and every line of an
   unreversed historical note, dated by the note. Consumption filters
   out own use; planning takes all; the overview filters out own use.
   Rejected: keeping lines and adding open deliveries beside them,
   which counts a collected delivery twice or needs the same per-line
   matching `counted_lines` does today.
2. **`Movement.recipient` (text, blank) and `Movement.own_use`
   (boolean).** The recipient entered is stored on an open delivery; a
   delivery naming a note shows and counts the note's recipient, so a
   note's recipient edit, already allowed, corrects its deliveries too
   and no movement is edited. Own use is a flag rather than a reserved
   text, so it survives translation and cannot be typed by accident. A
   check constraint keeps `own_use` to deliveries without a note, and
   an own-use delivery has an empty `recipient`. Rejected: copying the
   note's recipient onto its deliveries, which a note edit would then
   leave stale.
3. **Grouping by exact text, trimmed.** The same rule the overview's
   recipient list applies already. Suggestions (`datalist`) of every
   note's and open delivery's recipient keep spellings consistent.
   Rejected: case-insensitive grouping, which would have to choose
   which spelling the note takes.
4. **Collection per recipient.** `?recipient=` selects the group; the
   form shows the recipient fixed and refuses any checked delivery that
   is not an open delivery of that recipient, in the same conditional
   claim (`delivery_note` empty, no reversal, `own_use` off, recipient
   equal). The list's global collection link goes; each group links its
   own. A GET with no open delivery for the recipient redirects to the
   list, so a reload after collecting does not show an empty form; a
   stale POST shows its error on the form. The recipient travels
   URL-encoded in `?recipient=` and in the form.
5. **Use, a second set of means.** `figures_of` keeps the consumption
   means for display and the heat, and computes the same means from
   use (consumption plus own use) for coverage and the level. The
   `Consumption` value gains `own_use` per quarter and the use means.
   An item used only in-house therefore has a level and a forecast, and
   its coverage shows next to consumption means of none. Rejected:
   one set of means from use, which would put own use in the
   consumption figures the owner wants it out of.
6. **An order is one item, one day, one recipient**, its containers
   summed over batches and deliveries; a historical note's lines of one
   item are one order. Before, a line was an order, so two batches on
   one note were two orders; a handout of two batches is one request.
   The rhythm counts order dates, one per order, as it counted notes.
7. **The quarter table shows own use** in a column of its own, outside
   the total, so the coverage beside it can be explained. The chart
   stays consumption only.
8. **Demo.** Each open delivery's recipient comes from the order
   generator's recipients (`RECIPIENTS`); a share of handouts of two or
   more items is own use. Each Friday makes one note per recipient with
   open deliveries made before that Friday, numbered in date order,
   then by recipient. Historical orders are grouped by recipient and
   week ending on a Friday, as before. The level and planning
   scenarios on every seeding day must still hold; order sizes are
   tuned if own use moves an article's priority.

## Risks / Trade-offs

- Planning now sees a handout split over two batches as one order, and
  own use as orders: the demo's priorities on the seeding days may move.
  The demo tests catch it.
- Coverage with own use beside consumption means without it can look
  inconsistent; the own-use column in the quarter table explains it.
- A typo in a recipient makes a second group and a second note. Reverse
  and rebook is the remedy; suggestions make it rare.

## Migration Plan

A generated schema migration adds the two fields, with no data
migration. Open deliveries booked before it have no recipient and
cannot be collected; the product has no users, and every database,
the demo's and the test server's, is reseeded.
