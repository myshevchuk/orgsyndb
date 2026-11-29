## Why

The lab's record pages grew one by one: the item and substance pages
show their data in widgets, while the batch, vessel, delivery note, task
and notebook pages still stack plain tables under a large heading with a
row of underlined links. Moving from a main list to a record makes the
page jump: the heading is far larger than the list's tabs and the data
starts lower than the list's table. The item page's consumption widget
takes most of a screen. The owner chose a redesign from mockups on
2026-11-29.

## What Changes

- Every record page (article, item, batch, vessel, delivery note, task,
  substance, notebook) opens with the main lists' menu band: the same
  two rows, of the same height, spanning the page, fixed while the
  record below scrolls. The top row holds the heading, set as the
  current tab is, with its badges, and the back link as a button at the
  row's end; it stays first in the markup. The second row holds the
  record's actions as buttons, the main one filled, and keeps its height
  when there are none.
- Below the band, a main column holds the related-record tables and the
  change history, last and closed; a narrow side column holds the
  record's own data. The batch, vessel, delivery note, task and notebook
  pages take the widgets of the item and substance pages.
- The item page's consumption widget becomes compact: a short chart
  beside the quarter table, newest quarter first.
- One link style across the record pages, without underlines, and a
  clearer route tree on the substance page.
- The task page's heading becomes plain text; the substance moves to its
  data.

## Why No Spec Changes

Every page keeps the content, links, widgets and back link its
requirements name, and the back link its place before the heading; the
specs fix no layout, which is all this change alters, and name no order
of widgets. The tables of records that now sit in widgets on the batch,
vessel, delivery note, task and notebook pages sort as web-app
"Widgets" asks of every such table. The quarter table's order and the
widgets' placement are left to the templates by the requirements.

## Impact

- Templates of the eight record pages and their shared components;
  `webapp/orgsyndb_web/static/lab.css`.
- Tests that pin markup the redesign moves, if any, are judged one by
  one: structure the scripts rely on stays; purely visual pins go.
- Risk: the fixed frame on record pages must leave dialogs, refreshes
  after a save and printing working.
