## Sources

htmx 4.0.2 from npm (`htmx.org@4.0.2`): `dist/htmx.min.js`, `LICENSE`,
and the upgrade guide it ships, `dist/skills/htmx-upgrade-from-htmx2.md`.
The guide's tables (attribute renames, events, configuration, headers)
are the reference for the port. The shipped `upgrade-check` script was
not run; the worklist below comes from searching the templates,
`lab.js` and the views.

## Worklist (from the code)

- Templates: 41 `hx-target`, 41 `hx-swap`, 22 `hx-select-oob`, 21
  `hx-trigger`, 5 `hx-disabled-elt`, 2 `hx-ext`, 3 `hx-swap-oob`,
  across 19 templates.
- `lab.js`: listeners for `htmx:responseError` (7), `htmx:sendError`
  (6), `htmx:beforeRequest` (6), `htmx:afterRequest` (6),
  `htmx:timeout` (5), `htmx:configRequest` (5), `htmx:afterSwap` (5),
  `htmx:afterSettle` (5), `htmx:oobAfterSwap` (3), `htmx:confirm` (3),
  `htmx:beforeSwap` (2), `htmx:oobBeforeSwap` (1), `htmx:abort` (1);
  `htmx.ajax` (2), `htmx.trigger` (2), `htmx.process` (1),
  `htmx.defineExtension` (1); `Idiomorph.morph` (2).
- Server: `dialogs.is_subdialog` (`request.htmx.target`),
  `dialogs.for_dialog` and `lists.py` (`history_restore_request`), and
  the `vary_on_headers` of the list views and `form_view`.

## The `lab` extension

`htmx.registerExtension("lab", …)` in `lab.js`:

- `init(api)` keeps `api.morph` for `refreshParts` (called with a
  `DocumentFragment` holding the new element and `false` for an outer
  morph) and calls `api.initSecurity(null, refuse, refuse)`, where
  `refuse` throws, so htmx compiles no code from attributes. Scripts in
  responses are a separate path; the lab's responses carry none
  (web-app "Scripts"). `lab.js` uses none of those
  paths (no `hx-on`, `js:` values, `hx-confirm` or event filters).
- `htmx_before_morph_attr(elt, detail)` returns false for the `open`
  attribute of `details.widget`, so a widget the user opened stays open
  through any morph, the in-place refresh after a save included.

## Request lifecycle (from htmx 4.0.2's source)

htmx 4 admits a request to its `hx-sync` queue before it fires
`htmx:confirm` (only with `hx-confirm`) or `htmx:before:request`. It
applies the main swap first and the out-of-band parts after it; with
`noSwap` the main swap is `none` but OOB parts, history handling and
`htmx:after:swap` still run; `htmx:after:request` fires before the
response is swapped; the `HX-Trigger` response header fires its events
during request cleanup, after the swaps. The port follows that order:

- **Stale search guard.** The guard that drops a debounced search older
  than a newer `#main:replace` action runs in `htmx:config:request`,
  which is cancellable and comes before the sync queue; its lookup of
  `hx-sync` honours `hx-sync:inherited`. Bookkeeping that must run on
  every end of a request (replacement aborts and timeouts included)
  moves to `htmx:finally:request`.
- **Dialog state.** The dialog controller tells three outcomes apart
  and acts on each only once it has happened: a form shown again (the
  dialog body was swapped: focus the first error, the form stays
  changed), a failed answer (no swap: notice shown, the form stays
  changed), and a save answered by headers only (`lab-saved` from
  `HX-Trigger`: refresh and close). No handler clears the changed state
  on a request that swapped nothing.
- **Out-of-band parts.** Code that reads controls after a live-list
  swap (the filter snapshot, caret and focus restore) runs after the
  OOB parts are in place: per target on settle (`detail.task`) or once
  per request after all swaps, not on the main swap alone.
- **Reset and live values.** htmx 4's morph leaves the live `value` of
  an input alone when only the attribute is unchanged. Where a response
  resets a filter (the `Reset` link, a cleared search), the live value
  follows the response's `value` attribute, so the field shows what the
  address says.
- **Discard prompt on in-dialog links.** `htmx:config:request` cancels
  a GET from inside a changed dialog that would show another state of
  the form, and asks; `Änderungen verwerfen` replays it once with the
  same source, target and swap; `Weiter bearbeiten` and Escape send
  nothing.
- **History and back links.** With `history` `"reload"`, htmx reloads
  the page for its own history entries. Its first swap on a page writes
  `{htmx: true}` into the current entry's state, which would drop the
  lab's own back-link marker (web-app "Back links"). The implementer
  settles how the lab's marker survives htmx's state writes (keeping
  the lab's keys when htmx writes state, or keeping the marker where
  htmx does not write) and reports the choice.

## Errors and timeouts

`noSwap` `[204, 304, "4xx", "5xx"]` keeps error answers out of the page;
`lab.js` keeps showing `Speichern fehlgeschlagen` or `Sitzung
abgelaufen` for them, now from `htmx:response:error`. Network failures
and timeouts arrive as `htmx:error`. Dialog requests keep their 30 s
limit (per request, through the request context); `defaultTimeout`
stays at htmx 4's 60 s for the rest.

## Inherited attributes

Marked `:inherited` on their containers, and nothing else: for sort
and stock-menu links, `hx-target`, `hx-select`, `hx-select-oob`,
`hx-swap`, `hx-push-url` and `hx-sync`; for outer and nested rows,
`hx-target`, `hx-swap`, `hx-sync` and `hx-indicator` (the pane's
dimming). Both `hx-ext` uses go: the page shell's and the item list's
`Reset` link.

## New browser tests (written before the port, passing on htmx 2)

The browser suite gains tests for what the port puts at risk and the
suite does not yet reach: a link inside a changed dialog (a quarter of
the consumption form) asks first, `Weiter bearbeiten` and Escape send
no request, discarding shows the other state; a record page's back
link, after an edit dialog opened and saved there, returns to the list
with its filters; `Reset` on the item list after live typing clears
the search field; a debounced search older than a sort does not undo
the sort; Back and Forward after a live filter change show the right
list and controls; htmx runs no code from an attribute (a `js:` value
and an event filter, each beside a control element without code that
does fire its request).

## Rejected

- **`htmx-2-compat` and `implicitInheritance: true`.** Bridges the
  guide itself calls temporary; before 1.0 the old form goes.
- **Restating the live-list requirements as behaviour only.** The
  requirements name their wiring and many fast tests check it; the
  change keeps that level and states the htmx 4 wiring. Only the
  `change` trigger with two kinds of control is stated by what it fires
  on, since its htmx 4 spelling is settled in the implementation.
- **`history: true` with restore requests.** htmx 4 would fetch the
  page with `HX-History-Restore-Request` and swap the body; the lab
  reloads the whole page today, which restarts its controllers and
  pickers cleanly. `"reload"` keeps that.
- **Keeping idiomorph for `refreshParts`.** htmx 4's own morph serves
  both, and one morph keeps swaps and refreshes alike.
