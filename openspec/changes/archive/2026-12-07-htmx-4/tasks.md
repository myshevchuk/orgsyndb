## 0. Browser tests first (pass on htmx 2)

- [x] 0.1 In-dialog link discard prompt, back link after a dialog,
      Reset after live typing, stale search vs sort, Back and Forward,
      no code from attributes

## 1. Library and page shell

- [x] 1.1 Vendor htmx 4.0.2 (`htmx.min.js`, `LICENSE`); remove
      `static/idiomorph/`
- [x] 1.2 `base.html`: htmx 4 configuration (`history` `"reload"`,
      `includeIndicatorCSS` false, `noSwap`), no idiomorph script, no
      `hx-ext`

## 2. Templates

- [x] 2.1 `outerMorph` and `:outerMorph` in every list template and
      component
- [x] 2.2 `:inherited` where sort links, rows and menu links take
      attributes from an enclosing element
- [x] 2.3 Change triggers over selects and check boxes in htmx 4 form
- [x] 2.4 `hx-disabled-elt` to `hx-disable`

## 3. lab.js

- [x] 3.1 `lab` extension: morph for `refreshParts`, widget `open`
      kept, no code compiled; `morph` extension removed
- [x] 3.2 Listeners on htmx 4 events with `detail.ctx`
- [x] 3.3 Discard prompt before in-dialog link requests in
      `htmx:config:request`, replayed once on discard
- [x] 3.4 Error answers, network failures and the 30 s dialog limit
- [x] 3.5 Stale search guard in `htmx:config:request`; cleanup in
      `htmx:finally:request`; OOB-aware snapshots; Reset live values
- [x] 3.6 Back-link marker survives htmx's history state

## 4. Server

- [x] 4.1 `is_subdialog` reads the id of `HX-Target`
- [x] 4.2 No `HX-History-Restore-Request` in views, `Vary` or `lists.py`

## 5. Tests and documents

- [x] 5.1 Tests of the wiring and the Node harness moved to htmx 4
- [x] 5.2 Browser suite passes unedited (`-m browser`)
- [x] 5.3 README and technical references naming idiomorph or htmx 2
