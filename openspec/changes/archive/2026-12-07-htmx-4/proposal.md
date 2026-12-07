## Why

The 1.0-beta goal "The front end runs on htmx 4" moves the lab's pages
from htmx 2 to htmx 4 before the first production release. htmx 4.0.0
came out on 28 August 2026; 4.0.2 is current. The stack audit
(December 2026) found its five high findings and two medium ones in
this move: morph swaps (M1), attribute inheritance (M2), event names
and data (M3), error responses swapping into the page (M4), the
submit-button setting (M5), filter trigger syntax (M6), the nested
dialog's target header (M8), and three page settings that htmx 4
drops (M7). The browser tests of `browser-tests` are the safety net:
they pass on htmx 2 and must pass unchanged on htmx 4.

## What Changes

- **Library.** `orgsyndb_web/static/htmx/htmx.min.js` becomes htmx
  4.0.2 with its licence; `orgsyndb_web/static/idiomorph/` goes, since
  htmx 4 morphs by itself (`innerMorph`, `outerMorph`). The page shell
  stops loading idiomorph and drops `hx-ext="morph"`.
- **Configuration** (`meta` `htmx-config` in `base.html`): `history`
  `"reload"` (Back and Forward reload the full page, as
  `historyCacheSize: 0` with `refreshOnHistoryMiss` did);
  `includeIndicatorCSS` false; `noSwap` `[204, 304, "4xx", "5xx"]`
  (error answers do not swap into the page, as in htmx 2; `lab.js`
  shows its notices for them, M4). The removed settings `allowEval`,
  `historyCacheSize`, `refreshOnHistoryMiss` and
  `includeIndicatorStyles` go.
- **No code from the page.** htmx 4 has no `allowEval`. A `lab`
  extension of `lab.js` hands htmx, through the extension API's
  `initSecurity`, functions that refuse to compile code, so a `js:`
  value or an event filter runs nothing (web-app "Scripts").
- **Morph.** Every `hx-swap="morph:outerHTML"` becomes `outerMorph`,
  every `hx-select-oob` entry `:morph` becomes `:outerMorph`, in the
  templates. `lab.js`'s
  `refreshParts`, which morphs the parts of the page a save changed,
  uses the morph htmx 4 hands the `lab` extension, and the extension
  keeps a collapsible widget's `open` state through every morph, as
  `REFRESH_MORPH` did. The `morph` extension of `lab.js` goes.
- **Inheritance (M2).** Attributes that sort links, rows and menu
  links take from an enclosing element (`#item-head`, `#item-rows`,
  `#stock-entries`, `#lot-rows` and the like) are marked
  `:inherited`; nothing else is.
- **Triggers (M6).** A `change target:(select, input[type=checkbox])`
  clause becomes the htmx 4 form that fires on a change of either kind
  of control.
- **Submit lock (M5).** `hx-disabled-elt` becomes `hx-disable`.
- **Events (M3).** `lab.js`'s htmx listeners move to the htmx 4 names
  and read their data from `detail.ctx`: request configuration (the
  CSRF token of a dialog post), before and after request, swap and
  settle, error answers (`htmx:response:error`), failed and timed-out
  requests (`htmx:error`), and the out-of-band swaps. The prompt before
  discarding a dialog's input on a link inside the dialog no longer has
  `htmx:confirm` (htmx 4 fires it only with `hx-confirm`); it moves to
  a hook that htmx 4 does fire before such a request. The 30-second
  limit of dialog requests stays.
- **Server.** htmx 4 sends `HX-Target` as `tag#id`: `is_subdialog`
  reads the id after `#` (M8). History restores no longer reach the
  server (`history` `"reload"`), so the views stop varying on and
  reading `HX-History-Restore-Request`; `HX-Push-Url` goes on every
  HTMX list response. `HX-Request`, `HX-Current-URL`, `HX-Push-Url`,
  `HX-Replace-Url`, `HX-Redirect` and the `HX-Trigger` response header
  are unchanged in htmx 4.
- **Tests.** Tests that assert htmx 2 wiring (attribute values, the
  history settings, the restore header, the vendored idiomorph, the
  htmx 2 events in the Node harness of `lab.js`) move to the htmx 4
  form the deltas state. The browser suite is not edited.

## Capabilities

### Modified Capabilities

- `web-app`: Page shell (no idiomorph), Scripts (htmx 4, no
  `allowEval`, code not evaluated), Live lists (`outerMorph`,
  `history` `"reload"`, no restore header).
- `task-tracker`: Live task list (`outerMorph`, no restore header).
- `lab-registry`: Live substance list (same).
- `production-planning`: Planning list (`outerMorph`, the change
  trigger stated by what it fires on).
- `end-product-inventory`: Live inventory lists (same).

## Impact

- `webapp/orgsyndb_web/static/htmx/`, `…/static/idiomorph/` (removed),
  `…/static/lab.js`, `…/templates/orgsyndb_web/base.html`, the list
  and form templates with `hx-*` attributes,
  `orgsyndb_web/dialogs.py`, `orgsyndb_web/lists.py`, the list views'
  `vary_on_headers`.
- Tests under `webapp/tests/` that assert htmx wiring or run `lab.js`
  in Node; the browser suite unchanged.
- `README.md` if it names idiomorph or htmx 2.
