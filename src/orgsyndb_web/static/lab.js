// The lab application's script, loaded with defer on every page of the
// shell after htmx, Stimulus, and Tom Select.
//
// Exports six pure helpers on globalThis.OrgSynLab (place, paramSearch,
// narrowBatches, sortOrder, planStep, renumberRowAttr) so tests can run
// them without a DOM. In a browser document, installs the lab htmx
// extension (no code evaluation in attributes, widget open preservation,
// morph access for in-place refreshes), print-time collapsible widget
// fallback, live-list document guards, and the opening of a filter's
// select from its name, then starts Stimulus with actionAttribute
// "data-lab-action" and registers its controllers:
//   - popover-anchor: CSS Anchor Positioning with OrgSynLab.place fallback
//   - batch-narrow: substance-scoped optgroup narrowing on [data-batch-for]
//   - searchable-choice: Tom Select wrapper with substring search, Escape
//     coordination and resync on lab:options-changed
//   - delivery-rows: growing delivery rows, removal, and live stock preview
//   - booking-preview: live server-rendered booking preview on stock forms
//   - sortable-table: client-side sorting on table[data-sortable]
//   - master-detail: nestable row selection, stepping, and view switching
//   - dialog: shell modal lifecycle, the prompt before input is
//     discarded, and in-place [data-refresh] morphing
//   - subdialog, subdialog-select: nested forms and their choices
//   - suggested-number, conditional-fields, vessel-unit,
//     substance-filter, structure-values: form field helpers
//   - back-link: a record's link back to its list through history
//   - task-checks: growing checklist rows of a task form
//   - sections: hash targets, table of contents and expand-all of
//     collapsible widgets in main
//   - tabs: a tablist, with the chosen tab kept across refreshes
//   - order-outline: jump links and stage and run selection from the hash
(() => {
  "use strict";

  const GAP = 8;
  const EDGE = 16;

  // The left and top of a popup of SIZE (width, height) beside ANCHOR
  // (left, top, right, bottom), in a window of VIEW (width, height):
  // below the anchor from its left edge, or above it when the popup
  // does not fit below but does above, or else as low as the window
  // allows, over the anchor; always kept EDGE pixels inside the
  // window's edges, its top first when it is taller than the window.
  const place = (anchor, size, view) => {
    const left = Math.max(EDGE, Math.min(anchor.left,
                                         view.width - size.width - EDGE));
    const below = anchor.bottom + GAP;
    const above = anchor.top - GAP - size.height;
    const lowest = Math.max(EDGE, view.height - size.height - EDGE);
    if (below <= lowest) return { left, top: below };
    return { left, top: above >= EDGE ? above : lowest };
  };

  // The decoded name of the query pair PAIR, or its raw name when it
  // does not decode.
  const paramName = (pair) => {
    const raw = pair.split("=", 1)[0];
    try {
      return decodeURIComponent(raw.replace(/\+/g, " "));
    } catch {
      return raw;
    }
  };

  // The query string of SEARCH, as location.search holds it, with or
  // without its leading "?", whose parameter NAME is set to VALUE, a
  // number or text, or removed when VALUE is null; every other
  // parameter keeps its text and its place. It is "?" and the
  // parameters, or "" when none is left. Repeated NAME parameters become
  // one, at the place of the first.
  const paramSearch = (search, name, value) => {
    const kept = [];
    let placed = value === null || value === undefined;
    for (const pair of search.replace(/^\?/, "").split("&")) {
      if (pair === "") continue;
      if (paramName(pair) !== name) {
        kept.push(pair);
      } else if (!placed) {
        kept.push(`${name}=${encodeURIComponent(value)}`);
        placed = true;
      }
    }
    if (!placed) kept.push(`${name}=${encodeURIComponent(value)}`);
    return kept.length ? `?${kept.join("&")}` : "";
  };

  // What narrowing a batch choice to the substance KEY ("" for none)
  // does, given GROUPS, the keys of the choice's optgroups in order,
  // and CHOSEN, the key of the group of the batch chosen, or null for
  // none: the keys of the groups to hide, and whether the chosen batch
  // is to be cleared.
  const narrowBatches = (key, groups, chosen) => ({
    hidden: key === "" ? [] : groups.filter((group) => group !== key),
    clear: key !== "" && chosen !== null && chosen !== key,
  });

  const NUMBER_KEY = /^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)$/;
  const ISO_DATE_KEY = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?$/;
  const DE_DATE_KEY = /^(\d{2})\.(\d{2})\.(\d{4})(?:[T ](\d{2}):(\d{2}))?$/;

  const parseSortKey = (rawKey) => {
    const raw = String(rawKey ?? "").trim();
    if (raw === "" || raw === "–") return { group: 3, value: "" };
    if (NUMBER_KEY.test(raw)) {
      return { group: 0, value: Number(raw.replace(",", ".")) };
    }
    let m = ISO_DATE_KEY.exec(raw);
    if (m) {
      const value = m[4] ? `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}`
        : `${m[1]}-${m[2]}-${m[3]}`;
      return { group: 1, value };
    }
    m = DE_DATE_KEY.exec(raw);
    if (m) {
      const value = m[4] ? `${m[3]}-${m[2]}-${m[1]}T${m[4]}:${m[5]}`
        : `${m[3]}-${m[2]}-${m[1]}`;
      return { group: 1, value };
    }
    return { group: 2, value: raw };
  };

  const makeCollator = (locale) => {
    try {
      if (locale && Intl.Collator.supportedLocalesOf([locale]).length > 0) {
        return new Intl.Collator(locale);
      }
    } catch {
      // Unsupported or invalid locale: fall back to the runtime default.
    }
    return new Intl.Collator();
  };

  // Returns the indices of KEYS in sorted order. Numbers precede dates
  // which precede text (by LOCALE collation) when ascending; DESCENDING
  // reverses that whole order. Empty keys and "–" come last either way,
  // and equal keys keep their original order.
  const sortOrder = (keys, descending = false, locale = undefined) => {
    const collator = makeCollator(locale);
    const items = keys.map((key, index) => ({
      index,
      ...parseSortKey(key),
    }));
    const dir = descending ? -1 : 1;
    items.sort((a, b) => {
      if (a.group === 3 && b.group === 3) return a.index - b.index;
      if (a.group === 3) return 1;
      if (b.group === 3) return -1;
      let cmp = a.group - b.group;
      if (cmp === 0) {
        if (a.group === 0) {
          cmp = a.value - b.value;
        } else if (a.group === 1) {
          cmp = a.value < b.value ? -1 : (a.value > b.value ? 1 : 0);
        } else {
          cmp = collator.compare(a.value, b.value);
        }
      }
      return cmp !== 0 ? cmp * dir : a.index - b.index;
    });
    return items.map((item) => item.index);
  };

  // The index of the nearest shown row before ("ArrowUp") or after
  // ("ArrowDown") CURRENT, or the first ("Home") or last ("End") shown
  // row in SHOWN, a list of booleans in current row order; returns
  // CURRENT when none matches.
  const planStep = (shown, current, key) => {
    if (key === "ArrowDown") {
      for (let i = current + 1; i < shown.length; i += 1) {
        if (shown[i]) return i;
      }
      return current;
    }
    if (key === "ArrowUp") {
      for (let i = Math.min(current - 1, shown.length - 1); i >= 0; i -= 1) {
        if (shown[i]) return i;
      }
      return current;
    }
    if (key === "Home") {
      const first = shown.indexOf(true);
      return first >= 0 ? first : current;
    }
    if (key === "End") {
      const last = shown.lastIndexOf(true);
      return last >= 0 ? last : current;
    }
    return current;
  };

  const ROW_INDEX_ATTRS = new Set([
    "name", "id", "for", "data-batch-for", "data-row-index",
  ]);

  // Replaces PLACEHOLDER with INDEX in row attribute values whose name
  // identifies a row field or reference (name, id, for, data-batch-for,
  // data-row-index, or any aria-* attribute); other attributes stay as
  // they are.
  const renumberRowAttr = (attrName, attrValue, placeholder, index) => {
    if (!placeholder || typeof attrValue !== "string") return attrValue;
    if (!ROW_INDEX_ATTRS.has(attrName) && !attrName.startsWith("aria-")) {
      return attrValue;
    }
    // Names, ids and references keep the index; labels count from 1.
    const shown = attrName.startsWith("aria-") ? index + 1 : index;
    return attrValue.split(placeholder).join(String(shown));
  };

  globalThis.OrgSynLab = {
    place, paramSearch, narrowBatches, sortOrder, planStep, renumberRowAttr,
  };
  if (typeof document === "undefined") return;

  const plain = (event) => event.button === 0 && !event.ctrlKey
    && !event.metaKey && !event.shiftKey && !event.altKey;

  const supportsAnchor = () =>
    typeof CSS !== "undefined"
    && typeof CSS.supports === "function"
    && CSS.supports("anchor-name", "--a")
    && CSS.supports("position-anchor", "--a")
    && CSS.supports("top", "anchor(bottom)")
    && CSS.supports("position-try-fallbacks", "flip-block");

  // A morph leaves a control's live state alone where its markup did
  // not change: make every control show what the response says.
  const followMarkup = (form, typing = null) => {
    for (const control of form.elements ?? []) {
      if (control === typing || control.type === "hidden"
          || control.tagName === "BUTTON") {
        continue;
      }
      if (control.type === "checkbox" || control.type === "radio") {
        control.checked = control.hasAttribute("checked");
      } else if (control.tagName === "SELECT") {
        const options = [...(control.options ?? [])];
        const chosen = options.find((o) => o.hasAttribute("selected"))
          ?? options[0];
        if (chosen && !chosen.selected) chosen.selected = true;
      } else {
        const value = control.getAttribute("value") ?? "";
        if (control.value !== value) control.value = value;
      }
    }
  };

  let htmxMorph = null;

  // Registers the lab htmx 4 extension: keeps htmx's morph function for
  // in-place refreshes, disables code compilation from attributes, and
  // keeps a collapsible widget's open state across every morph.
  const setupLabExtension = () => {
    if (typeof htmx === "undefined"
        || typeof htmx.registerExtension !== "function") {
      return;
    }
    const refuse = function refuse() {
      throw new Error("Code evaluation in htmx attributes is disabled");
    };
    htmx.registerExtension("lab", {
      init(api) {
        htmxMorph = api.morph;
        api.initSecurity?.(null, refuse, refuse);
      },
      htmx_before_morph_attr(elt, detail) {
        if (detail?.attrName === "open" && elt.matches?.("details.widget")) {
          return false;
        }
        if (detail?.attrName === "aria-expanded"
            && elt.hasAttribute?.("popovertarget")) {
          const target = document.getElementById(
            elt.getAttribute("popovertarget"));
          if (target?.matches?.(":popover-open")) return false;
        }
      },
    });
  };

  // Fallback for browsers without ::details-content print support: open
  // closed collapsible widgets on beforeprint and close them afterwards.
  const setupPrintWidgets = () => {
    let openedForPrint = [];
    window.addEventListener("beforeprint", () => {
      openedForPrint = [];
      for (const el of document.querySelectorAll("details.widget:not([open])")) {
        el.open = true;
        openedForPrint.push(el);
      }
    });
    window.addEventListener("afterprint", () => {
      for (const el of openedForPrint) {
        if (el.isConnected) el.open = false;
      }
      openedForPrint = [];
    });
  };

  // Document-level guards for live-filtered lists cancel stale debounced
  // searches after newer #main:replace requests, preserve freshly typed
  // search text across older OOB swaps,
  // restore applied filter controls when row selection cancels a filter,
  // and keep modified/non-primary clicks native on a[href][hx-get].
  const setupLiveListGuards = () => {
    let actionSeq = 0;
    let lastInputSeq = 0;
    let filterInFlight = null;
    let pendingSearch = null;
    let resetFilters = false;
    let appliedFilters = null;

    const liveFilterForm = () =>
      document.querySelector("form.lab-filters[hx-get]");

    const snapshotFilters = () => {
      const form = liveFilterForm();
      if (!form || !form.elements) return;
      const prev = appliedFilters;
      const next = new Map();
      const keepAppliedSearch = lastInputSeq > 0 && lastInputSeq === actionSeq;
      for (const control of form.elements) {
        if (!control || !control.name) continue;
        if (control.type === "hidden" || control.type === "submit") continue;
        if (control.type === "checkbox") {
          next.set(control.name, { kind: "checkbox", value: control.checked });
        } else if (control.id === "filter-q" && keepAppliedSearch
                   && prev && prev.has(control.name)) {
          next.set(control.name, prev.get(control.name));
        } else {
          next.set(control.name, { kind: "value", value: control.value });
        }
      }
      appliedFilters = next;
    };

    const restoreFilters = () => {
      const form = liveFilterForm();
      if (!form || !form.elements || !appliedFilters) return;
      for (const control of form.elements) {
        if (!control || !control.name || !appliedFilters.has(control.name)) {
          continue;
        }
        const saved = appliedFilters.get(control.name);
        if (saved.kind === "checkbox") {
          control.checked = saved.value;
        } else {
          control.value = saved.value;
        }
      }
    };

    snapshotFilters();

    document.addEventListener("input", (event) => {
      if (event.target instanceof Element
          && event.target.matches("#filter-q")) {
        lastInputSeq = ++actionSeq;
      }
    });
    document.addEventListener("htmx:before:request", (event) => {
      const elt = event.detail?.ctx?.sourceElement;
      if (elt instanceof Element && elt.matches("form.lab-filters[hx-get]")) {
        filterInFlight = event.detail.ctx;
      }
    });
    // A replaced request ends after its replacement has started: only
    // the request in flight clears the mark.
    document.addEventListener("htmx:finally:request", (event) => {
      if (filterInFlight && event.detail?.ctx === filterInFlight) {
        filterInFlight = null;
      }
    });
    // An error answer swaps nothing (noSwap), so it must not move the
    // address either.
    document.addEventListener("htmx:before:swap", (event) => {
      const ctx = event.detail?.ctx;
      if (ctx && ctx.response?.status >= 400) {
        ctx.push = null;
        ctx.replace = null;
        if (ctx.hx) {
          ctx.hx.pushurl = null;
          ctx.hx.replaceurl = null;
        }
      }
    });
    document.addEventListener("htmx:before:swap", (event) => {
      const tasks = event.detail?.tasks;
      if (!Array.isArray(tasks)) return;
      const filtersTask = tasks.find(
        (task) => task?.target?.id === "filters" || task?.target === "#filters");
      if (!filtersTask) return;
      if (lastInputSeq > 0 && lastInputSeq === actionSeq) {
        const input = document.getElementById("filter-q");
        if (input) {
          pendingSearch = {
            value: input.value,
            start: input.selectionStart,
            end: input.selectionEnd,
          };
        }
        resetFilters = false;
      } else {
        resetFilters = true;
      }
    });
    document.addEventListener("htmx:after:settle", (event) => {
      const target = event.detail?.task?.target;
      if (!target || target.id !== "filters") return;
      const input = document.getElementById("filter-q");
      // Text typed while the request ran stays; the other controls
      // follow the response.
      if (pendingSearch || resetFilters) {
        followMarkup(target, pendingSearch ? input : null);
        resetFilters = false;
      }
      if (pendingSearch) {
        if (input) {
          input.value = pendingSearch.value;
          if (typeof input.setSelectionRange === "function"
              && typeof pendingSearch.start === "number"
              && typeof pendingSearch.end === "number"
              && document.activeElement === input) {
            input.setSelectionRange(pendingSearch.start, pendingSearch.end);
          }
        }
        pendingSearch = null;
      }
    });
    document.addEventListener("htmx:after:swap", (event) => {
      const ctx = event.detail?.ctx;
      const target = ctx?.target;
      // The list the live filters replace, named by its id.
      const list = liveFilterForm()?.getAttribute("hx-target") || "";
      if (target && list.startsWith("#") && target.id === list.slice(1)
          && !(ctx.response?.status >= 400)) {
        snapshotFilters();
      }
    });
    document.addEventListener("htmx:finally:swap", () => {
      pendingSearch = null;
      resetFilters = false;
    });
    document.addEventListener("htmx:config:request", (event) => {
      const ctx = event.detail?.ctx;
      const elt = ctx?.sourceElement;
      if (!(elt instanceof Element)) return;
      const trigType = ctx.sourceEvent?.type;
      if (elt.matches("form.lab-filters[hx-get]") && trigType === "input"
          && lastInputSeq < actionSeq) {
        event.preventDefault();
        return;
      }
      if (elt.matches("tr[data-item][hx-get]")
          && (filterInFlight
              || (lastInputSeq > 0 && lastInputSeq === actionSeq))) {
        restoreFilters();
        filterInFlight = null;
      }
      const syncValue = elt.getAttribute("hx-sync")
        ?? elt.closest?.("[hx-sync\\:inherited]")
          ?.getAttribute("hx-sync:inherited");
      if (syncValue === "#main:replace") {
        actionSeq += 1;
      }
    });

    document.addEventListener("click", (event) => {
      if (plain(event) || !(event.target instanceof Element)) return;
      if (event.target.closest("a[href][hx-get]")) {
        event.stopPropagation();
      }
    }, true);
  };

  // A filter of the menu band is one control: a click on its name opens
  // the select's picker, where the browser has one, as a click on the
  // select does; elsewhere the label still focuses the select.
  const setupFilterControls = () => {
    document.addEventListener("click", (event) => {
      if (!(event.target instanceof Element)) return;
      const control = event.target.closest("label.filter-control");
      const select = control && control.querySelector("select");
      if (!select || event.target === select || select.disabled) return;
      if (typeof select.showPicker !== "function") return;
      event.preventDefault();
      select.focus();
      try {
        select.showPicker();
      } catch {
        // A browser that refuses the picker leaves the select focused.
      }
    });
  };

  setupLabExtension();
  setupPrintWidgets();
  setupLiveListGuards();
  setupFilterControls();

  if (typeof Stimulus === "undefined") return;

  // Shared helpers used across controllers.
  const substanceOf = (control) => {
    if (control.tagName === "SELECT") {
      const option = control.selectedOptions[0];
      return (option && option.dataset.substance) || "";
    }
    return control.value.trim();
  };

  const optionHomes = new WeakMap();

  const rememberOptionHomes = (select) => {
    if (optionHomes.has(select)) return;
    const groups = [...select.querySelectorAll("optgroup")];
    if (!groups.length) return;
    optionHomes.set(
      select,
      groups.map((group) => ({ group, options: [...group.children] })));
  };

  const restoreOptionHomes = (select) => {
    const homes = optionHomes.get(select);
    if (!homes) return;
    for (const { group, options } of homes) {
      if (group.parentElement !== select) continue;
      let moved = false;
      for (const opt of options) {
        if (opt.parentElement === select) {
          moved = true;
          break;
        }
      }
      if (!moved) continue;
      const selected = new Set(options.filter((opt) => opt.selected));
      for (const opt of options) {
        if (opt.parentElement === group || opt.parentElement === select) {
          group.appendChild(opt);
        }
      }
      for (const opt of selected) opt.selected = true;
    }
  };

  const narrow = (select) => {
    rememberOptionHomes(select);
    restoreOptionHomes(select);
    const driver = select.form
      && select.form.elements.namedItem(select.dataset.batchFor);
    if (!driver) return;
    const groups = [...select.querySelectorAll("optgroup[data-substance]")];
    const option = select.selectedOptions[0];
    const group = option && option.parentElement
      && option.parentElement.matches("optgroup")
      ? option.parentElement.dataset.substance : null;
    const { hidden, clear } = narrowBatches(
      substanceOf(driver), groups.map((each) => each.dataset.substance),
      group);
    for (const each of groups) {
      each.hidden = each.disabled = hidden.includes(each.dataset.substance);
    }
    if (clear) select.value = "";
    select.dispatchEvent(new CustomEvent("lab:options-changed"));
  };

  const markCurrent = (rows, active) => {
    for (const row of rows) {
      if (row === active) {
        row.setAttribute("aria-current", "true");
      } else {
        row.removeAttribute("aria-current");
      }
    }
  };

  const replaceParam = (name, value) => {
    try {
      history.replaceState(
        history.state, "",
        `${location.pathname}${paramSearch(location.search, name,
                                           value === "" ? null : value)}`
        + location.hash);
    } catch {
      // The address cannot change: the page shows the selection regardless.
    }
  };

  const setHiddenParam = (name, value) => {
    const host = document.getElementById("filter-selected")
      || document.getElementById("filters");
    if (!host) return;
    let field = host.querySelector(`input[name=${name}]`);
    if (value === "" || value === null || value === undefined) {
      if (field) field.remove();
    } else {
      if (!field) {
        field = document.createElement("input");
        field.type = "hidden";
        field.name = name;
        host.append(field);
      }
      field.value = value;
    }
  };

  const stepIndex = (rows, shown, from, key) =>
    planStep(shown, rows.indexOf(from), key);

  const OWN_LINKS =
    ".main-table thead a, #stock-entries a, #list-summary a, #list-reset a";

  const paneItemOf = (paneId) => {
    const pane = document.getElementById(paneId);
    return pane && pane.dataset.item ? pane.dataset.item : "";
  };

  const relinkParam = (link, name, value) => {
    const href = link.getAttribute("href");
    if (!href) return;
    const at = href.indexOf("?");
    const next = (at < 0 ? href : href.slice(0, at))
      + paramSearch(at < 0 ? "" : href.slice(at), name,
                    value === "" ? null : value);
    link.setAttribute("href", next);
    if (link.hasAttribute("hx-get")) {
      link.setAttribute("hx-get", next);
    }
  };

  // Wraps each visible header of every table[data-sortable] in ROOT in
  // a button.sort-header so keyboard and pointer activate it.
  const enhanceSortable = (root) => {
    const tables = [];
    if (root instanceof Element && root.matches("table[data-sortable]")) {
      tables.push(root);
    }
    tables.push(...root.querySelectorAll("table[data-sortable]"));
    for (const table of tables) {
      const headRow = table.tHead && table.tHead.rows[0];
      if (!headRow) continue;
      for (const th of headRow.cells) {
        if (th.querySelector(":scope > button.sort-header")) continue;
        const hidden = th.querySelector(".visually-hidden");
        const visible = hidden
          ? th.textContent.replace(hidden.textContent, "").trim()
          : th.textContent.trim();
        if (!visible) continue;
        const button = document.createElement("button");
        button.type = "button";
        button.className = "sort-header";
        button.append(...th.childNodes);
        th.append(button);
      }
    }
  };

  const sortTable = (table, colIndex, descending) => {
    const tbody = table.tBodies[0];
    const headRow = table.tHead && table.tHead.rows[0];
    if (!tbody || !headRow) return;
    const headers = [...headRow.cells];
    const th = headers[colIndex];
    if (!th) return;
    const rows = [...tbody.rows];
    const keys = rows.map((row) => {
      const cell = row.cells[colIndex];
      if (!cell) return "";
      return cell.hasAttribute("data-sort")
        ? cell.getAttribute("data-sort")
        : cell.textContent;
    });
    const order = sortOrder(keys, descending,
                            document.documentElement.lang || undefined);
    for (const idx of order) tbody.append(rows[idx]);
    for (const header of headers) header.removeAttribute("aria-sort");
    th.setAttribute("aria-sort", descending ? "descending" : "ascending");
  };

  // Morphs every element of the page marked data-refresh in place
  // against the matching element of FRESH, replaces the messages, and
  // returns the morphed elements. An element FRESH lacks is removed.
  const refreshParts = (fresh) => {
    const added = [];
    for (const old of document.querySelectorAll("[data-refresh][id]")) {
      const next = fresh.getElementById(old.id);
      if (next) {
        const fragment = document.createDocumentFragment();
        fragment.append(document.adoptNode(next));
        htmxMorph(old, fragment, false);
        syncTabsIn(old);
        added.push(old);
      } else {
        old.remove();
      }
    }
    const shown = document.querySelector("ul.lab-messages");
    const message = fresh.querySelector("ul.lab-messages");
    if (message) {
      const node = document.adoptNode(message);
      if (shown) {
        shown.replaceWith(node);
      } else {
        const main = document.getElementById("main");
        const demo = main.querySelector(":scope > .lab-demo");
        if (demo) {
          demo.after(node);
        } else {
          main.prepend(node);
        }
      }
    } else if (shown) {
      shown.remove();
    }
    document.title = fresh.title;
    document.dispatchEvent(new CustomEvent("lab:refreshed"));
    return added;
  };

  // Positions .lab-popup[popover] menus (via CSS Anchor Positioning or
  // OrgSynLab.place fallback) and manages their aria-expanded state,
  // opening focus, and keyboard navigation.
  class PopoverAnchorController extends Stimulus.Controller {
    connect() {
      this._open = false;
      this._onReposition = () => this._reposition();
      // Name the button that opens the popover as its anchor before it
      // shows; without a named anchor the popover sits in the corner.
      this._onBeforeToggle = (event) => {
        if (event.newState !== "open") return;
        const button = this._button();
        if (button) this._syncAnchor(button);
      };
      this._onToggle = (event) => {
        const button = this._button();
        if (event.newState === "open") {
          if (button) button.setAttribute("aria-expanded", "true");
          if (!supportsAnchor()) {
            this._open = true;
            this.element.dataset.placed = "";
            this._reposition();
            document.addEventListener("scroll", this._onReposition, true);
            window.addEventListener("resize", this._onReposition);
          }
          const first = this._items()[0];
          if (first) first.focus();
        } else {
          if (button) button.setAttribute("aria-expanded", "false");
          this._detachPositionListeners();
        }
      };
      // A chosen entry closes the menu: a morph of the page around it
      // would otherwise keep it open with its anchor cleared.
      this._onChoose = (event) => {
        if (!(event.target instanceof Element)) return;
        const entry = event.target.closest(
          'a[href], button[type="submit"], button:not([type])');
        if (!entry || !this.element.contains(entry)) return;
        if (!this._isOpen()) return;
        this.element.hidePopover();
      };
      this._onKeydown = (event) => {
        if (!this._isOpen()) return;
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        if (event.key === "Tab") {
          const button = this._button();
          this.element.hidePopover();
          if (button) button.focus();
          return;
        }
        if (event.shiftKey) return;
        if (event.key === "Escape") {
          event.preventDefault();
          this.element.hidePopover();
          const button = this._button();
          if (button) button.focus();
          return;
        }
        if (event.key !== "ArrowDown" && event.key !== "ArrowUp"
            && event.key !== "Home" && event.key !== "End") {
          return;
        }
        const items = this._items();
        if (!items.length) return;
        event.preventDefault();
        const at = items.indexOf(document.activeElement);
        let next = 0;
        if (event.key === "ArrowDown") {
          next = at >= 0 ? (at + 1) % items.length : 0;
        } else if (event.key === "ArrowUp") {
          next = at >= 0
            ? (at - 1 + items.length) % items.length : items.length - 1;
        } else if (event.key === "End") {
          next = items.length - 1;
        }
        items[next].focus();
      };
      this._onDocKeydown = (event) => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
          return;
        }
        const button = this._button();
        if (!button || event.target !== button) return;
        if (event.key === "ArrowDown") {
          event.preventDefault();
          if (!this._isOpen()) {
            this.element.showPopover();
          } else {
            const first = this._items()[0];
            if (first) first.focus();
          }
        } else if (event.key === "Escape" && this._isOpen()) {
          event.preventDefault();
          this.element.hidePopover();
          button.focus();
        }
      };
      this._syncExpanded = () => {
        const button = this._button();
        if (!button) return;
        const open = this._isOpen();
        button.setAttribute("aria-expanded", open ? "true" : "false");
        if (open) this._syncAnchor(button);
      };
      this.element.addEventListener("beforetoggle", this._onBeforeToggle);
      this.element.addEventListener("toggle", this._onToggle);
      this.element.addEventListener("click", this._onChoose);
      this.element.addEventListener("keydown", this._onKeydown);
      document.addEventListener("keydown", this._onDocKeydown);
      document.addEventListener("htmx:after:swap", this._syncExpanded);
      document.addEventListener("htmx:after:settle", this._syncExpanded);
    }

    disconnect() {
      this.element.removeEventListener(
        "beforetoggle", this._onBeforeToggle);
      this.element.removeEventListener("toggle", this._onToggle);
      this.element.removeEventListener("click", this._onChoose);
      this.element.removeEventListener("keydown", this._onKeydown);
      document.removeEventListener("keydown", this._onDocKeydown);
      document.removeEventListener("htmx:after:swap", this._syncExpanded);
      document.removeEventListener("htmx:after:settle", this._syncExpanded);
      this._detachPositionListeners();
    }

    _isOpen() {
      try {
        return this.element.matches(":popover-open");
      } catch {
        return this._open;
      }
    }

    _syncAnchor(button) {
      if (!supportsAnchor()) return;
      const name = "--anchor-" + this.element.id;
      button.style.setProperty("anchor-name", name);
      this.element.style.setProperty("position-anchor", name);
    }

    _items() {
      return [...this.element.querySelectorAll(
        '[role="menuitem"], a[href], button')]
        .filter((el) => !el.disabled && !el.hidden
          && !el.closest("[hidden]"));
    }

    _detachPositionListeners() {
      if (!this._open) return;
      this._open = false;
      document.removeEventListener("scroll", this._onReposition, true);
      window.removeEventListener("resize", this._onReposition);
    }

    _button() {
      return [...document.querySelectorAll("[popovertarget]")]
        .find((el) => el.getAttribute("popovertarget") === this.element.id
              && !this.element.contains(el));
    }

    _reposition() {
      if (!this._open) return;
      const button = this._button();
      if (!button) return;
      const spot = place(
        button.getBoundingClientRect(),
        { width: this.element.offsetWidth, height: this.element.offsetHeight },
        { width: document.documentElement.clientWidth,
          height: window.innerHeight });
      this.element.style.left = `${spot.left}px`;
      this.element.style.top = `${spot.top}px`;
    }
  }

  // Narrows a select[data-batch-for] to the substance of its named
  // driver control in the same form.
  class BatchNarrowController extends Stimulus.Controller {
    connect() {
      this._form = this.element.form;
      this._onDriverEvent = (event) => {
        const control = event.target;
        if (control instanceof Element
            && control.name === this.element.dataset.batchFor) {
          narrow(this.element);
        }
      };
      narrow(this.element);
      if (this._form) {
        this._form.addEventListener("change", this._onDriverEvent);
        this._form.addEventListener("input", this._onDriverEvent);
      }
    }

    disconnect() {
      if (this._form && this._onDriverEvent) {
        this._form.removeEventListener("change", this._onDriverEvent);
        this._form.removeEventListener("input", this._onDriverEvent);
      }
      this._form = null;
      this._onDriverEvent = null;
    }
  }

  class SuggestedNumberController extends Stimulus.Controller {
    static targets = ["input", "button"];
    static values = { source: String, clearWhen: String };

    connect() {
      if (!this.hasInputTarget) return;
      this._locked = this.inputTarget.readOnly;
      this._suggested = this.inputTarget.value;
      if (!this.hasSourceValue || !this.hasClearWhenValue) return;
      this._form = this.element.closest("form");
      this._onSourceChange = (event) => {
        if (!this._locked || event.target.name !== this.sourceValue) return;
        const clear = event.target.value === this.clearWhenValue;
        this.inputTarget.value = clear ? "" : this._suggested;
        this.buttonTarget.hidden = clear;
      };
      this._form?.addEventListener("change", this._onSourceChange);
    }

    disconnect() {
      this._form?.removeEventListener("change", this._onSourceChange);
      this._form = null;
    }

    unlock() {
      this._locked = false;
      this.inputTarget.readOnly = false;
      this.buttonTarget.hidden = true;
      this.inputTarget.focus();
      this.inputTarget.select();
    }
  }

  // The element carrying the chosen sequence's data: the chosen option
  // of a sequence choice, or a fixed sequence's own input.

  const chosenSequence = (control) => (
    control.tagName === "SELECT" ? control.selectedOptions[0] : control);

  class ConditionalFieldsController extends Stimulus.Controller {
    connect() {
      this._branches = [...this.element.querySelectorAll(
        "[data-mode-field] [data-mode-branch]")];
      this._fields = [...this.element.querySelectorAll(
        "[data-show-when-field]")];
      this._initiallyDisabled = new WeakSet();
      this._drivers = new Set();
      for (const branch of this._branches) {
        const section = branch.closest("[data-mode-field]");
        this._drivers.add(section.dataset.modeField);
        if (branch.inert) continue;
        for (const control of this._controls(branch)) {
          if (control.disabled) this._initiallyDisabled.add(control);
        }
      }
      for (const field of this._fields) {
        this._drivers.add(field.dataset.showWhenField);
        if (field.hidden) continue;
        for (const control of this._controls(field)) {
          if (control.disabled) this._initiallyDisabled.add(control);
        }
      }
      const startSteps = this.element.querySelector("[data-order-starts]");
      this._onChange = (event) => {
        if (event.target instanceof Element
            && this._drivers.has(event.target.name)) {
          this._sync();
        }
        if (startSteps && event.target.name === "start_step") {
          this._markStockSteps(startSteps);
        }
        if (this._orderRoute && ["route", "defaults"].includes(event.target.name)) {
          this._syncOrderDefaults();
        }
      };
      this.element.addEventListener("change", this._onChange);
      // A form marked data-follow-markup shows what a morph brought.
      this._onSettle = (event) => {
        const target = event.detail?.task?.target ?? event.target;
        if (target instanceof Element && target.contains(this.element)) {
          followMarkup(this.element);
          this._sync();
        }
      };
      this._onRefreshed = () => {
        if (!this.element.isConnected) return;
        followMarkup(this.element);
        this._sync();
      };
      if (this.element.hasAttribute("data-follow-markup")) {
        document.addEventListener("htmx:after:settle", this._onSettle);
        document.addEventListener("lab:refreshed", this._onRefreshed);
      }
      this._sync();
      this._connectOrderRoute(startSteps);
    }

    disconnect() {
      this.element.removeEventListener("change", this._onChange);
      document.removeEventListener("htmx:after:settle", this._onSettle);
      document.removeEventListener("lab:refreshed", this._onRefreshed);
      this._disconnectOrderRoute();
    }

    _connectOrderRoute(steps) {
      if (!steps) return;
      const sequence = this.element.querySelector('[name="sequence"]');
      if (!sequence) return;
      const substance = this.element.querySelector('[name="substance"]');
      const plannedStart = this.element.querySelector("[data-order-planned-start]");
      this._orderRoute = {
        sequence, substance, steps, plannedStart,
        shownSequence: sequence.value,
        stepRows: JSON.parse(
          document.getElementById(steps.dataset.orderStarts).textContent),
        startHelp: JSON.parse(
          document.getElementById(plannedStart.dataset.orderPlannedStart)
            .textContent),
      };
      this._onSubstanceChange = () => {
        this._narrowSequences();
        const { startHelp } = this._orderRoute;
        plannedStart.textContent = startHelp[substance.value] || "";
        plannedStart.hidden = !plannedStart.textContent;
      };
      this._onSequenceChange = () => this._syncSequenceSelection();
      substance.addEventListener("change", this._onSubstanceChange);
      sequence.addEventListener("change", this._onSequenceChange);
      this._narrowSequences();
      this._syncOrderDefaults();
    }

    _disconnectOrderRoute() {
      if (!this._orderRoute) return;
      const { sequence, substance } = this._orderRoute;
      substance.removeEventListener("change", this._onSubstanceChange);
      sequence.removeEventListener("change", this._onSequenceChange);
      this._orderRoute = null;
    }

    _narrowSequences() {
      if (!this._orderRoute) return;
      const { sequence, substance } = this._orderRoute;
      if (sequence.tagName !== "SELECT") return;
      const sid = substance.value;
      let changed = false;
      for (const option of sequence.options) {
        if (!option.value) continue;
        const hide = Boolean(sid) && option.dataset.substance !== sid;
        option.hidden = option.disabled = hide;
      }
      const selected = sequence.selectedOptions[0];
      if (selected && selected.value && selected.disabled) {
        sequence.value = "";
        changed = true;
      }
      sequence.dispatchEvent(new CustomEvent("lab:options-changed"));
      if (changed) this._syncSequenceSelection();
    }

    _syncSequenceSelection() {
      const { sequence, substance, steps, stepRows } = this._orderRoute;
      const option = chosenSequence(sequence);
      if (!substance.value && option?.value
          && option.dataset.substance) {
        const target = option.dataset.substance;
        if (substance.tomselect) {
          substance.tomselect.setValue(target, true);
        } else {
          substance.value = target;
        }
        substance.dispatchEvent(new Event("change", { bubbles: true }));
      }
      if (this._orderRoute.shownSequence === sequence.value) return;
      this._orderRoute.shownSequence = sequence.value;
      // These rows are rendered and escaped by the same template as the
      // initial radio list.
      steps.innerHTML = stepRows[sequence.value] || "";
      steps.parentElement.hidden = !steps.children.length;
      this._sync();
    }

    _markStockSteps(steps) {
      const start = Number(steps.querySelector("input:checked")?.value);
      for (const step of steps.children) {
        step.querySelector("[data-order-from-stock]").hidden =
          !(Number(step.dataset.orderStep) < start);
      }
    }

    _syncOrderDefaults() {
      const defaults = this.element.querySelector("[data-order-defaults]");
      const summary = defaults.querySelector("[data-order-default-summary]");
      const withoutRoute = this._value("route") === "steps";
      for (const box of defaults.querySelectorAll("[data-order-stage-default]")) {
        box.disabled = withoutRoute;
      }
      const chosen = [...defaults.querySelectorAll("input:checked:enabled")]
        .map((box) => box.closest("label").textContent.trim());
      summary.firstElementChild.textContent = chosen.join(", ");
      summary.hidden = !chosen.length;
      this.element.querySelector("[data-order-default-note]").hidden = !withoutRoute;
    }

    _controls(container) {
      return container.querySelectorAll("input, select, textarea, button");
    }

    _value(name) {
      const value = this.element.elements.namedItem(name)?.value || "";
      return !value && name === "source" ? "made" : value;
    }

    _toggleControls(container, active) {
      for (const control of this._controls(container)) {
        if (this._initiallyDisabled.has(control)
            || control.hasAttribute("data-start-unavailable")) continue;
        control.disabled = !active;
        if (active) control.tomselect?.enable();
        else control.tomselect?.disable();
      }
    }

    _sync() {
      for (const branch of this._branches) {
        const driver = branch.closest("[data-mode-field]").dataset.modeField;
        const active = this._value(driver) === branch.dataset.modeBranch;
        branch.inert = !active;
        if (active) branch.removeAttribute("aria-hidden");
        else branch.setAttribute("aria-hidden", "true");
        this._toggleControls(branch, active);
      }
      for (const field of this._fields) {
        const { showWhenField, showWhenValue, showWhenAny } = field.dataset;
        const value = this._value(showWhenField);
        const visible = showWhenAny
          ? showWhenAny.split(" ").includes(value) : value === showWhenValue;
        field.hidden = !visible;
        this._toggleControls(field, visible);
      }
    }
  }

  class VesselUnitController extends Stimulus.Controller {
    static targets = ["unit"];

    connect() {
      this._onChange = (event) => {
        const name = event.target instanceof Element ? event.target.name : "";
        if (name === "source") this._sync();
      };
      this.element.addEventListener("change", this._onChange);
      this._sync();
    }

    disconnect() {
      this.element.removeEventListener("change", this._onChange);
    }

    _sync() {
      const source = this.element.elements.namedItem("source");
      const option = source?.selectedOptions?.[0];
      this.unitTarget.textContent = option?.dataset.unit || "";
    }
  }

  class SubstanceFilterController extends Stimulus.Controller {
    static targets = ["select", "toggle"];

    connect() {
      this._onChange = () => this._sync();
      this.selectTarget.addEventListener("change", this._onChange);
      this.toggleTarget.addEventListener("change", this._onChange);
      this._sync();
    }

    disconnect() {
      this.selectTarget.removeEventListener("change", this._onChange);
      this.toggleTarget.removeEventListener("change", this._onChange);
    }

    _sync() {
      const select = this.selectTarget;
      const selected = select.value;
      for (const option of select.options) {
        option.hidden = option.disabled = !this.toggleTarget.checked &&
          option.value !== "" && option.value !== selected &&
          option.dataset.labMade !== "1";
      }
      select.dispatchEvent(new CustomEvent("lab:options-changed"));
    }
  }

  // Enhances a select with Tom Select: literal case-insensitive
  // substring search in native order and groups, no free text, Escape
  // closing an open list before any enclosing dialog sees it, and
  // resyncing enabled, visible options on lab:options-changed. The list
  // stays closed on focus and opens on a click, typing or the down arrow.
  class SearchableChoiceController extends Stimulus.Controller {
    connect() {
      if (typeof TomSelect === "undefined" || this.element.tomselect) return;
      rememberOptionHomes(this.element);
      const wasFocused = document.activeElement === this.element;
      const emptyOpt = !this.element.multiple
        && [...this.element.children].find(
          (child) => child.tagName === "OPTION" && child.value === "");
      this._allowEmpty = Boolean(
        emptyOpt && emptyOpt.textContent.trim() !== "");
      this._dropdownOpen = false;
      this._onReposition = () => this._positionDropdown();
      const config = {
        create: false,
        maxOptions: null,
        sortField: [{ field: "$order" }],
        lockOptgroupOrder: true,
        score: (search) => {
          const raw = this._ts && this._ts.control_input
            && this._ts.control_input.value;
          const query = typeof raw === "string"
            && raw.trim() === String(search || "")
            ? raw : String(search || "");
          const needle = query.toLowerCase();
          return (item) => (
            String(item.text || "").toLowerCase().includes(needle) ? 1 : 0
          );
        },
        openOnFocus: false,
        onDropdownOpen: () => this._openDropdown(),
        onDropdownClose: () => this._closeDropdown(),
      };
      if (this._allowEmpty) {
        config.allowEmptyOption = true;
      }
      if (this.element.multiple) {
        config.plugins = ["remove_button"];
        if (this.element.dataset.selectedOrder) {
          config.items = this.element.dataset.selectedOrder.split(",");
        }
      }
      this._ts = new TomSelect(this.element, config);
      if (emptyOpt && emptyOpt.textContent.trim() === "–" && this._ts.wrapper) {
        this._ts.wrapper.classList.add("ts-dash-empty");
      }
      if (this._ts.control_input) {
        this._ts.inputValue = () => this._ts.control_input.value;
      }
      if (this._ts.sifter
          && typeof this._ts.sifter.prepareSearch === "function") {
        const basePrepare = this._ts.sifter.prepareSearch.bind(
          this._ts.sifter);
        this._ts.sifter.prepareSearch = (query, opts) => {
          const prepared = basePrepare(query, opts);
          prepared.query = String(query || "").toLowerCase();
          return prepared;
        };
      }
      this._wasOpenOnMousedown = false;
      this._onControlMousedown = () => {
        this._wasOpenOnMousedown = Boolean(this._ts && this._ts.isOpen);
      };
      this._onControlClick = (event) => {
        const wasOpen = this._wasOpenOnMousedown;
        this._wasOpenOnMousedown = false;
        if (wasOpen || !plain(event) || !this._ts || this._ts.isOpen) return;
        if (event.target instanceof Element
            && event.target.closest(".remove")) {
          return;
        }
        if (this.element.disabled) return;
        this._ts.open();
      };
      this._onControlInput = () => {
        if (!this._ts || this._ts.isOpen || this.element.disabled) return;
        if (this._ts.control_input && this._ts.control_input.value) {
          this._ts.open();
        }
      };
      if (this._ts.control) {
        this._ts.control.addEventListener(
          "mousedown", this._onControlMousedown, true);
        this._ts.control.addEventListener("click", this._onControlClick);
        this._ts.control_input?.addEventListener(
          "input", this._onControlInput);
      }
      this._onWrapperKeydown = (event) => {
        if (event.key === "Escape" && this._ts && this._ts.isOpen) {
          event.preventDefault();
          event.stopPropagation();
          // A search refresh still pending from typing would reopen
          // the list after it closes.
          clearTimeout(this._ts.refreshTimeout);
          this._ts.refreshTimeout = null;
          this._ts.close();
          if (this._ts.control_input) this._ts.control_input.focus();
        }
      };
      this._ts.wrapper.addEventListener(
        "keydown", this._onWrapperKeydown, true);
      this._syncValidity();
      this._onInvalid = () => this._syncValidity();
      this._onNativeChange = () => this._syncValidity();
      // Browser validation focuses the hidden native select; hand that
      // focus to the visible combobox.
      this._onNativeFocus = () => this._ts && this._ts.focus();
      this.element.addEventListener("invalid", this._onInvalid);
      this.element.addEventListener("change", this._onNativeChange);
      this.element.addEventListener("focus", this._onNativeFocus);
      this._onOptionsChanged = () => this._syncOptions();
      this.element.addEventListener(
        "lab:options-changed", this._onOptionsChanged);
      if (this.element.querySelector(
        "optgroup[data-substance], optgroup[hidden], optgroup[disabled],"
        + " option[hidden], option[disabled]"
      )) {
        this._syncOptions();
      }
      if (wasFocused) this._ts.focus();
    }

    disconnect() {
      this._closeDropdown();
      if (this._onOptionsChanged) {
        this.element.removeEventListener(
          "lab:options-changed", this._onOptionsChanged);
        this._onOptionsChanged = null;
      }
      if (this._onInvalid) {
        this.element.removeEventListener("invalid", this._onInvalid);
        this.element.removeEventListener("change", this._onNativeChange);
        this.element.removeEventListener("focus", this._onNativeFocus);
        this._onInvalid = null;
        this._onNativeChange = null;
        this._onNativeFocus = null;
      }
      if (this._ts) {
        if (this._onWrapperKeydown && this._ts.wrapper) {
          this._ts.wrapper.removeEventListener(
            "keydown", this._onWrapperKeydown, true);
        }
        if (this._onControlMousedown && this._ts.control) {
          this._ts.control.removeEventListener(
            "mousedown", this._onControlMousedown, true);
          this._ts.control.removeEventListener("click", this._onControlClick);
          this._ts.control_input?.removeEventListener(
            "input", this._onControlInput);
        }
        this._ts.destroy();
        this._ts = null;
      }
      this._onWrapperKeydown = null;
      this._onControlMousedown = null;
      this._onControlClick = null;
      this._onControlInput = null;
      this._onReposition = null;
    }

    // Carry the native field's error description and invalid state to
    // the visible combobox, which is what keyboard and screen-reader
    // users focus.
    _syncValidity() {
      const input = this._ts && this._ts.control_input;
      if (!input) return;
      for (const name of ["aria-describedby", "aria-invalid"]) {
        const value = this.element.getAttribute(name);
        if (value === null) input.removeAttribute(name);
        else input.setAttribute(name, value);
      }
      if (this.element.validity && !this.element.validity.valid) {
        input.setAttribute("aria-invalid", "true");
      } else if (this.element.getAttribute("aria-invalid") === null) {
        input.removeAttribute("aria-invalid");
      }
    }

    _openDropdown() {
      this._positionDropdown();
      if (this._dropdownOpen) return;
      this._dropdownOpen = true;
      document.addEventListener("scroll", this._onReposition, true);
      window.addEventListener("resize", this._onReposition);
    }

    _closeDropdown() {
      if (this._dropdownOpen) {
        this._dropdownOpen = false;
        document.removeEventListener("scroll", this._onReposition, true);
        window.removeEventListener("resize", this._onReposition);
      }
      if (this._ts && this._ts.dropdown) {
        this._ts.dropdown.classList.remove("ts-dropdown--up");
      }
      if (this._ts && this._ts.dropdown_content) {
        this._ts.dropdown_content.style.maxHeight = "";
      }
    }

    _positionDropdown() {
      const ts = this._ts;
      if (!ts || !ts.dropdown || !ts.control) return;
      const scroller = this.element.closest(".lab-dialog .lab-form");
      let visibleTop = 0;
      let visibleBottom = window.innerHeight;
      if (scroller) {
        const bounds = scroller.getBoundingClientRect();
        visibleTop = bounds.top;
        const foot = scroller.querySelector(".lab-dialog-foot");
        visibleBottom = foot
          ? Math.min(bounds.bottom, foot.getBoundingClientRect().top)
          : bounds.bottom;
      }
      const ctrlRect = ts.control.getBoundingClientRect();
      // A picker scrolled out of the visible room, behind the footer
      // for instance, closes its list rather than cover the buttons.
      if (ctrlRect.top < visibleTop || ctrlRect.bottom > visibleBottom) {
        ts.close();
        return;
      }
      const spaceAbove = Math.max(0, ctrlRect.top - visibleTop - GAP);
      const spaceBelow = Math.max(0, visibleBottom - ctrlRect.bottom - GAP);
      const defaultMax = 200;
      const openUp = spaceBelow < defaultMax && spaceAbove > spaceBelow;
      ts.dropdown.classList.toggle("ts-dropdown--up", openUp);
      if (ts.dropdown_content) {
        const room = Math.floor(openUp ? spaceAbove : spaceBelow);
        ts.dropdown_content.style.maxHeight = room < defaultMax
          ? `${room}px` : "";
      }
    }

    _syncOptions() {
      const ts = this._ts;
      if (!ts) return;
      restoreOptionHomes(this.element);
      const selected = this.element.multiple
        ? [...this.element.selectedOptions]
          .map((opt) => opt.value).filter(Boolean)
        : (this.element.value || "");
      ts.clear(true);
      restoreOptionHomes(this.element);
      ts.clearOptions(() => false);
      ts.clearOptionGroups();
      for (const child of this.element.children) {
        if (child.tagName === "OPTGROUP") {
          if (child.hidden || child.disabled) continue;
          const label = child.getAttribute("label") || "";
          const key = child.dataset.substance || label;
          ts.addOptionGroup(key, { label });
          for (const opt of child.children) {
            if (opt.tagName !== "OPTION" || opt.hidden || opt.disabled) {
              continue;
            }
            if (opt.value === "") continue;
            ts.addOption({
              value: opt.value,
              text: opt.textContent,
              optgroup: key,
              $option: opt,
            });
          }
        } else if (child.tagName === "OPTION") {
          if (child.hidden || child.disabled) continue;
          if (child.value === "" && !this._allowEmpty) continue;
          ts.addOption({
            value: child.value,
            text: child.textContent,
            $option: child,
          });
        }
      }
      if (this.element.multiple) {
        const kept = selected.filter((val) => Boolean(ts.options[val]));
        if (kept.length) ts.setValue(kept, true);
      } else if (selected && ts.options[selected]) {
        ts.setValue(selected, true);
      } else if (this._allowEmpty && ts.options[""]) {
        ts.setValue("", true);
      }
      ts.refreshOptions(false);
    }
  }

  const ROW_FIELD_RE = /^(?:item|batch|count)_\d+$/;
  const COUNT_FIELD_RE = /^count_\d+$/;
  const PREVIEW_DEBOUNCE_MS = 250;
  const PREVIEW_TEXT_TYPES = new Set([
    "text", "number", "search", "tel", "url", "email",
  ]);

  // Posts FORM with preview=1 via fetch() (outside htmx so DialogController's
  // save guards are not triggered), debounces scheduling, aborts stale
  // requests so the latest answer wins, and swaps returned [id] elements in
  // place inside FORM without disturbing focus, caret, or open pickers.
  // Each latest answer dispatches lab:preview-answered from FORM, its
  // detail's notice null for a preview shown, "session" for a user no
  // longer signed in, or "preview" for any other failure.
  const createPreviewFetcher = (form) => {
    let timer = null;
    let abort = null;
    let seq = 0;

    const answered = (notice) => form.dispatchEvent(new CustomEvent(
      "lab:preview-answered", { bubbles: true, detail: { notice } }));

    const fetchNow = async () => {
      if (!form.isConnected) return;
      if (abort) abort.abort();
      const controller = new AbortController();
      abort = controller;
      const mySeq = ++seq;
      const url = form.getAttribute("action") || location.href;
      const body = new FormData(form);
      body.set("preview", "1");
      try {
        const response = await fetch(url, {
          method: "POST",
          body,
          credentials: "same-origin",
          headers: { Accept: "text/html", "HX-Request": "true" },
          signal: controller.signal,
        });
        if (mySeq !== seq || !form.isConnected) return;
        if (!response.ok || response.redirected) {
          answered(response.status === 401 ? "session" : "preview");
          return;
        }
        const html = await response.text();
        if (mySeq !== seq || !form.isConnected) return;
        const parsed = new DOMParser().parseFromString(html, "text/html");
        for (const next of parsed.body.querySelectorAll("[id]")) {
          const current = form.querySelector(`#${CSS.escape(next.id)}`);
          if (!current) continue;
          next.removeAttribute("hx-swap-oob");
          current.replaceWith(document.adoptNode(next));
        }
        answered(null);
      } catch (error) {
        // A failed preview leaves the existing preview in place; an
        // aborted one has a newer request behind it.
        if (error?.name !== "AbortError" && mySeq === seq
            && form.isConnected) {
          answered("preview");
        }
      }
    };

    const schedule = (delay = 0) => {
      if (timer !== null) clearTimeout(timer);
      // An answer to earlier input loses from the edit on.
      seq += 1;
      timer = setTimeout(() => {
        timer = null;
        fetchNow();
      }, delay);
    };

    const cancel = () => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
      if (abort) {
        abort.abort();
        abort = null;
      }
    };

    return { schedule, cancel };
  };

  // Keep formula and mass inputs in step with the substance's structure.
  class StructureValuesController extends Stimulus.Controller {
    static targets = ["molfile", "remove_structure", "formula", "mw",
                      "mw_override", "overrideRow", "formulaHelp", "mwHelp"];
    static values = { kept: Boolean };

    connect() {
      this._onChange = () => this.sync();
      this.element.addEventListener("change", this._onChange);
      this.sync();
    }

    disconnect() {
      this.element.removeEventListener("change", this._onChange);
    }

    sync() {
      const removed = this.hasRemove_structureTarget && this.remove_structureTarget.checked;
      const hasStructure = !removed && (this.keptValue || this.molfileTarget.files.length > 0);
      const massDerived = hasStructure && !this.mw_overrideTarget.checked;
      this.overrideRowTarget.hidden = !hasStructure;
      this.mw_overrideTarget.disabled = !hasStructure;
      this.formulaTarget.disabled = hasStructure;
      this.formulaHelpTarget.hidden = !hasStructure;
      this.mwTarget.disabled = massDerived;
      this.mwHelpTarget.hidden = !massDerived;
    }
  }

  // Manages growing delivery rows on note and open-delivery forms: adds
  // rows from the template without a round trip, removes rows while more
  // than one remains, and fetches live stock-after previews in place.
  class DeliveryRowsController extends Stimulus.Controller {
    static targets = ["body", "template", "add", "bar"];
    static values = {
      next: Number,
      maxRows: Number,
      maxIndex: Number,
      placeholder: String,
      addLabel: String,
      batchUrl: String,
      previewDate: Boolean,
      noPreview: Boolean,
    };

    connect() {
      this._preview = this.noPreviewValue
        ? { schedule() {}, cancel() {} }
        : createPreviewFetcher(this.element);
      this._onChange = (event) => {
        const target = event.target;
        if (!(target instanceof Element)) return;
        const name = target.getAttribute("name") || "";
        if (target.matches('select[name^="item_"]')) {
          this._updateBatchLink(target);
        }
        if (ROW_FIELD_RE.test(name) || (this.previewDateValue && name === "date")) {
          this._preview.schedule(0);
        }
      };
      this._onInput = (event) => {
        const target = event.target;
        if (!(target instanceof Element)) return;
        const name = target.getAttribute("name") || "";
        if (COUNT_FIELD_RE.test(name)) {
          this._preview.schedule(PREVIEW_DEBOUNCE_MS);
        }
      };
      this._onBatchSaved = (event) => this._batchSaved(event);
      this.element.addEventListener("change", this._onChange);
      this.element.addEventListener("input", this._onInput);
      this.element.addEventListener("lab:subdialog-saved", this._onBatchSaved);
      this._syncControls();
    }

    disconnect() {
      this.element.removeEventListener("change", this._onChange);
      this.element.removeEventListener("input", this._onInput);
      this.element.removeEventListener("lab:subdialog-saved", this._onBatchSaved);
      if (this._preview) {
        this._preview.cancel();
        this._preview = null;
      }
    }

    add(event) {
      event.preventDefault();
      if (!this.hasBodyTarget || !this.hasTemplateTarget) return;
      const index = this._nextIndex();
      if (!this._canAdd(index)) return;
      const fragment = document.importNode(this.templateTarget.content, true);
      const row = fragment.querySelector("tr");
      if (!row) return;
      const placeholder = this.placeholderValue || "__n__";
      for (const el of [row, ...row.querySelectorAll("*")]) {
        for (const attr of [...el.attributes]) {
          const updated = renumberRowAttr(
            attr.name, attr.value, placeholder, index);
          if (updated !== attr.value) el.setAttribute(attr.name, updated);
        }
      }
      this.bodyTarget.appendChild(row);
      this.nextValue = index + 1;
      this._syncControls();
      const itemSelect = row.querySelector("select");
      if (itemSelect) {
        if (itemSelect.tomselect) itemSelect.tomselect.focus();
        else itemSelect.focus();
      }
      this._preview.schedule(0);
    }

    remove(event) {
      event.preventDefault();
      if (!this.hasBodyTarget) return;
      const rows = this._rows();
      if (rows.length <= 1) return;
      const row = event.currentTarget instanceof Element
        ? event.currentTarget.closest("tr") : null;
      if (!row || !this.bodyTarget.contains(row)) return;
      const pos = rows.indexOf(row);
      const remaining = rows.filter((each) => each !== row);
      const neighbour = remaining[Math.min(pos, remaining.length - 1)];
      for (const field of row.querySelectorAll("[id]")) {
        const link = this.element.querySelector(
          `.lab-error-summary a[href="#${CSS.escape(field.id)}"]`);
        if (link && link.closest("li")) link.closest("li").remove();
      }
      const summary = this.element.querySelector(".lab-error-summary");
      if (summary && !summary.querySelector("li")) summary.remove();
      row.remove();
      // The form's input changed, so closing it asks first.
      this.element.dispatchEvent(new Event("input", { bubbles: true }));
      this._syncControls();
      if (neighbour) {
        const focusTarget = remaining.length > 1
          ? neighbour.querySelector(".note-line-remove")
          : neighbour.querySelector("select");
        if (focusTarget) {
          if (focusTarget.tomselect) focusTarget.tomselect.focus();
          else focusTarget.focus();
        }
      }
      this._preview.schedule(0);
    }

    _updateBatchLink(item) {
      const link = item.closest("tr")?.querySelector(".note-line-new-batch");
      if (!link) return;
      const group = link.closest(".lab-action-new") || link;
      const substance = substanceOf(item);
      group.hidden = !substance;
      if (!substance) {
        link.removeAttribute("href");
        return;
      }
      const params = new URLSearchParams({
        substance, next: this.element.getAttribute("action"),
      });
      const path = this.batchUrlValue || "/inventory/batches/new/";
      link.href = `${path}?${params}`;
    }

    _batchSaved(event) {
      const link = event.target;
      if (!(link instanceof Element) || !link.matches(".note-line-new-batch")) {
        return;
      }
      const detail = event.detail;
      const row = link.closest("tr");
      const value = String(detail.batch);
      const selector = 'select[name^="batch_"]';
      if (this.hasTemplateTarget) {
        const select = this.templateTarget.content.querySelector(selector);
        if (select) this._addBatchOption(select, value, detail);
      }
      for (const select of this.element.querySelectorAll(selector)) {
        this._addBatchOption(select, value, detail);
        narrow(select);
      }
      const item = row.querySelector('select[name^="item_"]');
      const batch = row.querySelector(selector);
      if (item && batch && detail.substance === substanceOf(item)) {
        if (batch.tomselect) {
          batch.tomselect.setValue(value);
          batch.tomselect.focus();
        } else {
          batch.value = value;
          batch.dispatchEvent(new Event("change", { bubbles: true }));
          batch.focus();
        }
      }
      this._preview.schedule(0);
    }

    _addBatchOption(select, value, detail) {
      restoreOptionHomes(select);
      if ([...select.options].some((option) => option.value === value)) return;
      let group = [...select.querySelectorAll("optgroup")].find(
        (each) => each.dataset.substance === detail.substance);
      if (!group) {
        group = document.createElement("optgroup");
        group.label = detail.substance_label;
        group.dataset.substance = detail.substance;
        select.appendChild(group);
      }
      const option = document.createElement("option");
      option.value = value;
      option.textContent = detail.label;
      group.appendChild(option);
      const homes = optionHomes.get(select);
      if (homes) {
        const home = homes.find((each) => each.group === group);
        if (home) home.options.push(option);
        else homes.push({ group, options: [option] });
      } else {
        rememberOptionHomes(select);
      }
    }

    _rows() {
      return this.hasBodyTarget
        ? [...this.bodyTarget.querySelectorAll(":scope > tr")] : [];
    }

    _nextIndex() {
      let highest = -1;
      for (const row of this._rows()) {
        const idx = Number(row.dataset.rowIndex);
        if (Number.isInteger(idx) && idx > highest) highest = idx;
      }
      return highest + 1;
    }

    _canAdd(next = this._nextIndex()) {
      const maxRows = this.maxRowsValue || 50;
      const maxIndex = this.maxIndexValue || 999;
      return this._rows().length < maxRows && next <= maxIndex;
    }

    _syncControls() {
      const rows = this._rows();
      const canRemove = rows.length > 1;
      const tplRemove = this.hasTemplateTarget
        ? this.templateTarget.content.querySelector(".note-line-remove")
        : null;
      for (const row of rows) {
        const cell = row.querySelector(".note-line-actions");
        if (!cell) continue;
        let btn = cell.querySelector(".note-line-remove");
        if (canRemove) {
          if (!btn && tplRemove) {
            btn = document.importNode(tplRemove, true);
            cell.appendChild(btn);
          }
          if (btn) btn.hidden = false;
        } else if (btn) {
          btn.hidden = true;
        }
      }
      const canAdd = this._canAdd();
      if (this.hasAddTarget) {
        this.addTarget.hidden = !canAdd;
      } else if (canAdd && this.hasBarTarget && this.addLabelValue) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "lab-button note-lines-add";
        btn.setAttribute("data-lab-action", "delivery-rows#add");
        btn.setAttribute("data-delivery-rows-target", "add");
        btn.textContent = this.addLabelValue;
        this.barTarget.appendChild(btn);
      }
    }
  }

  // Fetches the server-rendered #booking-preview in place on any field
  // change and debounced typing in text/number inputs of a stock form.
  class BookingPreviewController extends Stimulus.Controller {
    connect() {
      this._preview = createPreviewFetcher(this.element);
      this._onChange = (event) => {
        const target = event.target;
        if (!(target instanceof Element) || !target.name
            || target.matches(".ts-control input")) {
          return;
        }
        if (target.matches("input, select, textarea")) {
          this._preview.schedule(0);
        }
      };
      this._onInput = (event) => {
        const target = event.target;
        if (!(target instanceof Element) || !target.name
            || target.matches(".ts-control input")) {
          return;
        }
        if (target.tagName === "INPUT"
            && PREVIEW_TEXT_TYPES.has(target.type)) {
          this._preview.schedule(PREVIEW_DEBOUNCE_MS);
        }
      };
      this.element.addEventListener("change", this._onChange);
      this.element.addEventListener("input", this._onInput);
    }

    disconnect() {
      this.element.removeEventListener("change", this._onChange);
      this.element.removeEventListener("input", this._onInput);
      if (this._preview) {
        this._preview.cancel();
        this._preview = null;
      }
    }
  }

  class WithdrawalTableController extends Stimulus.Controller {
    static targets = ["row", "empty", "unit"];

    filter(event) {
      const query = event.target.value.trim().toLocaleLowerCase();
      let anyMatch = false;
      for (const row of this.rowTargets) {
        const searchable = [...row.cells].slice(1, -1);
        const matches = searchable.some(cell =>
          cell.textContent.toLocaleLowerCase().includes(query));
        row.hidden = !matches;
        anyMatch ||= matches;
      }
      this.emptyTarget.hidden = anyMatch;
    }

    pick(event) {
      this.unitTarget.textContent = event.target.dataset.unit;
      this.unitTarget.hidden = false;
    }
  }

  // Enhances a table[data-sortable] with sort buttons and sorts on click.
  class SortableTableController extends Stimulus.Controller {
    connect() {
      enhanceSortable(this.element);
      this._onClick = (event) => {
        if (!plain(event) || !(event.target instanceof Element)) return;
        const button = event.target.closest("thead th > button.sort-header");
        if (!button || !this.element.contains(button)) return;
        const th = button.parentElement;
        if (th.closest("table[data-sortable]") !== this.element) return;
        const colIndex = [...th.parentElement.cells].indexOf(th);
        const descending = th.getAttribute("aria-sort") === "ascending";
        sortTable(this.element, colIndex, descending);
      };
      this.element.addEventListener("click", this._onClick);
      // A morph keeps the table but drops its script-added buttons.
      this._onSettle = () => enhanceSortable(this.element);
      document.addEventListener("htmx:after:settle", this._onSettle);
    }

    disconnect() {
      this.element.removeEventListener("click", this._onClick);
      document.removeEventListener("htmx:after:settle", this._onSettle);
    }
  }

  const STEP_PAUSE = 150;

  // Nestable master-detail controller binding one tbody's rows to one
  // details pane and one URL parameter. The outer level also owns the
  // page's view switch, stock-menu dismissal, and ticked item boxes.
  class MasterDetailController extends Stimulus.Controller {
    static values = {
      level: String,
      rows: String,
      pane: String,
      param: String,
      kind: String,
    };

    _isOuter() {
      return this.levelValue !== "inner";
    }

    _rowSelector() {
      return `#${this.rowsValue} > tr[data-item]`;
    }

    _rows() {
      return [...this.element.querySelectorAll(this._rowSelector())];
    }

    _paneItem() {
      return paneItemOf(this.paneValue);
    }

    _syncTabStop(rows) {
      const shown = rows.filter((row) => !row.hidden);
      const focused = document.activeElement instanceof Element
        && document.activeElement.matches(this._rowSelector())
        && this.element.contains(document.activeElement)
        ? document.activeElement : null;
      if (focused && !focused.hidden) {
        this._focusedItem = focused.dataset.item || "";
      }
      let stop = this._focusedItem
        ? shown.find((row) => row.dataset.item === this._focusedItem) || null
        : null;
      if (!stop) {
        this._focusedItem = "";
        stop = shown.find(
          (row) => row.getAttribute("aria-current") === "true")
          || shown[0] || null;
      }
      for (const row of rows) {
        row.tabIndex = row === stop ? 0 : -1;
      }
    }

    _syncRows(id) {
      const rows = this._rows();
      const active = id !== ""
        ? rows.find((row) => row.dataset.item === id) || null
        : null;
      markCurrent(rows, active);
      this._syncTabStop(rows);
    }

    _syncParam(name, value) {
      replaceParam(name, value);
      setHiddenParam(name, value);
      for (const link of document.querySelectorAll(OWN_LINKS)) {
        relinkParam(link, name, value);
      }
    }

    _follow(id) {
      this._syncRows(id);
      this._syncParam(this.paramValue, id);
      if (this._isOuter()) {
        const lot = paneItemOf("lot-detail");
        if (lot || document.querySelector("#filter-selected input[name=lot]")
            || new URLSearchParams(location.search).has("lot")) {
          this._syncParam("lot", lot);
        }
      }
    }

    restoreAfterRefresh(ticked) {
      if (this._isOuter()) {
        for (const box of document.querySelectorAll("input[name=item]")) {
          box.checked = ticked.has(box.value);
        }
      }
      this._follow(this._paneItem());
      this._scrollActiveIntoView();
    }

    _scrollActiveIntoView() {
      const active = this._rows().find(
        (row) => row.getAttribute("aria-current") === "true");
      const box = active && active.closest(".table-scroll");
      if (!box) return;
      const boxRect = box.getBoundingClientRect();
      const head = box.querySelector("thead");
      const headRect = head ? head.getBoundingClientRect() : null;
      const visibleTop = headRect
        ? Math.max(boxRect.top, headRect.bottom) : boxRect.top;
      const visibleBottom = box.clientHeight > 0
        ? Math.min(boxRect.bottom, boxRect.top + box.clientHeight)
        : boxRect.bottom;
      const rowRect = active.getBoundingClientRect();
      if (rowRect.height <= 0 || visibleBottom <= visibleTop) return;
      if (rowRect.top < visibleTop) {
        box.scrollTop = Math.max(
          0, box.scrollTop - (visibleTop - rowRect.top));
      } else if (rowRect.bottom > visibleBottom) {
        box.scrollTop += rowRect.bottom - visibleBottom;
      }
    }

    _shareCookie() {
      const viewCookie = this.element.dataset.cookie || "";
      if (!viewCookie) return "";
      return viewCookie.endsWith("-view")
        ? `${viewCookie.slice(0, -5)}-share`
        : `${viewCookie}-share`;
    }

    _isColumns() {
      return this.element.classList.contains("split--columns");
    }

    _defaultShare() {
      return this.element.dataset.major === "second" ? 38 : 62;
    }

    _writeShareCookie(value) {
      const name = this._shareCookie();
      if (!name) return;
      document.cookie = `${name}=${value};`
        + ` path=${location.pathname}; max-age=31536000; SameSite=Lax`;
    }

    _deleteShareCookie() {
      const name = this._shareCookie();
      if (!name) return;
      document.cookie = `${name}=; path=${location.pathname}; max-age=0;`
        + " SameSite=Lax";
    }

    _applyShare(pct, persist = false) {
      const clamped = Math.max(20, Math.min(80, Math.round(pct)));
      this._share = clamped;
      const rest = 100 - clamped;
      this.element.style.setProperty("--split-first", `${clamped}fr`);
      this.element.style.setProperty("--split-second", `${rest}fr`);
      if (this._handle) {
        this._handle.setAttribute("aria-valuenow", String(clamped));
        const ratio = this._handle.querySelector(".split__ratio");
        if (ratio) ratio.textContent = `${clamped} %`;
      }
      if (persist) this._writeShareCookie(clamped);
    }

    _resetShare() {
      const fallback = this._defaultShare();
      this._share = fallback;
      this.element.style.removeProperty("--split-first");
      this.element.style.removeProperty("--split-second");
      if (this._handle) {
        this._handle.setAttribute("aria-valuenow", String(fallback));
        const ratio = this._handle.querySelector(".split__ratio");
        if (ratio) ratio.textContent = `${fallback} %`;
      }
      this._deleteShareCookie();
    }

    connect() {
      this._focusedItem = "";
      this._syncTabStop(this._rows());
      this._radios = null;
      this._liveTicked = null;
      this._handle = null;
      this._dragging = false;
      this._moved = false;

      if (this._isOuter()) {
        this.element.dataset.scripted = "";
        this._radios = [...document.querySelectorAll("input[name=view]")];
        const checked = this._radios.find((radio) => radio.checked);
        if (checked) this.element.dataset.view = checked.value;
        this._wanted = this.element.dataset.view;

        this._handle = this.element.querySelector(":scope > .split__handle");
        if (this._handle) {
          const initial = Number(this._handle.getAttribute("aria-valuenow"));
          this._share = Number.isFinite(initial)
            ? Math.max(20, Math.min(80, Math.round(initial)))
            : this._defaultShare();

          this._onHandlePointerDown = (event) => {
            if (event.button !== 0) return;
            this._dragging = true;
            this._moved = false;
            this._handle.classList.add("is-dragging");
            if (typeof this._handle.setPointerCapture === "function") {
              try {
                this._handle.setPointerCapture(event.pointerId);
              } catch {
                // Synthetic mouse events may not have a capturable pointer.
              }
            }
            event.preventDefault();
          };
          this._onHandlePointerMove = (event) => {
            if (!this._dragging) return;
            const rect = this.element.getBoundingClientRect();
            const pct = this._isColumns()
              ? (rect.width > 0
                ? ((event.clientX - rect.left) / rect.width) * 100
                : this._share)
              : (rect.height > 0
                ? ((event.clientY - rect.top) / rect.height) * 100
                : this._share);
            this._moved = true;
            this._applyShare(pct, false);
          };
          this._onHandlePointerEnd = (event) => {
            if (!this._dragging) return;
            this._dragging = false;
            this._handle.classList.remove("is-dragging");
            if (typeof this._handle.releasePointerCapture === "function") {
              try {
                this._handle.releasePointerCapture(event.pointerId);
              } catch {
                // Pointer capture was already released.
              }
            }
            if (this._moved && event.type === "pointerup") {
              this._writeShareCookie(this._share);
            }
          };
          this._onHandleDblClick = () => {
            this._resetShare();
          };
          this._onHandleKeydown = (event) => {
            let next = null;
            if (this._isColumns()) {
              if (event.key === "ArrowLeft") next = this._share - 2;
              else if (event.key === "ArrowRight") next = this._share + 2;
            } else {
              if (event.key === "ArrowUp") next = this._share - 2;
              else if (event.key === "ArrowDown") next = this._share + 2;
            }
            if (event.key === "Home") next = 20;
            else if (event.key === "End") next = 80;
            if (next === null) return;
            event.preventDefault();
            this._applyShare(next, true);
          };
          this._handle.addEventListener(
            "pointerdown", this._onHandlePointerDown);
          this._handle.addEventListener(
            "pointermove", this._onHandlePointerMove);
          this._handle.addEventListener(
            "pointerup", this._onHandlePointerEnd);
          this._handle.addEventListener(
            "pointercancel", this._onHandlePointerEnd);
          this._handle.addEventListener("dblclick", this._onHandleDblClick);
          this._handle.addEventListener("keydown", this._onHandleKeydown);
        }

        this._onRadioChange = (event) => {
          const radio = event.currentTarget;
          if (!radio.checked) return;
          const major = radio.dataset.major || "";
          if (major) {
            const changedMajor = this.element.dataset.major !== major;
            // Written even when unchanged here: another tab may have
            // stored the other side.
            this.element.dataset.major = major;
            const split = this.element.dataset.splitCookie;
            if (split) {
              document.cookie = `${split}=${major};`
                + ` path=${location.pathname}; max-age=31536000;`
                + " SameSite=Lax";
            }
            if (changedMajor && this._handle) this._resetShare();
          }
          if (this._wanted === radio.value) return;
          this._wanted = radio.value;
          const cookie = this.element.dataset.cookie || "item-list-view";
          document.cookie = `${cookie}=${this._wanted};`
            + ` path=${location.pathname}; max-age=31536000;`
            + " SameSite=Lax";
          const show = () => {
            this.element.dataset.view = this._wanted;
          };
          if (document.startViewTransition
              && !window.matchMedia("(prefers-reduced-motion: reduce)")
                .matches) {
            document.startViewTransition(show);
          } else {
            show();
          }
        };
        for (const radio of this._radios) {
          radio.addEventListener("change", this._onRadioChange);
        }

        this._onConfigRequest = (event) => {
          const ctx = event.detail?.ctx;
          const elt = ctx?.sourceElement;
          if (elt instanceof Element && elt.matches(OWN_LINKS)) {
            const next = elt.getAttribute("hx-get");
            if (next) ctx.request.action = next;
          }
        };
        this._onBeforeSwap = (event) => {
          if (event.detail?.ctx?.target?.id === this.rowsValue) {
            this._liveTicked = new Set(
              [...document.querySelectorAll("input[name=item]:checked")]
                .map((box) => box.value));
          }
        };
        document.addEventListener("htmx:config:request", this._onConfigRequest);
        document.addEventListener("htmx:before:swap", this._onBeforeSwap);
      }

      this._onBeforeRequest = (event) => {
        const pane = document.getElementById(this.paneValue);
        const elt = event.detail?.ctx?.sourceElement;
        if (pane && elt instanceof Element
            && elt.matches(this._rowSelector())) {
          this._rowRequest = event.detail.ctx;
          pane.inert = true;
        } else {
          // A newer action, such as a sort or a filter, wins over a
          // step still waiting for the keys to pause.
          clearTimeout(this._stepTimer);
          this._stepTimer = null;
        }
      };
      // Only the row request in flight frees the pane; one it replaced
      // ends after its replacement has started.
      this._onFinallyRequest = (event) => {
        const pane = document.getElementById(this.paneValue);
        if (pane && this._rowRequest
            && event.detail?.ctx === this._rowRequest) {
          this._rowRequest = null;
          pane.inert = false;
        }
      };
      this._onClick = (event) => {
        if (!(event.target instanceof Element)) return;
        if (this._isOuter()
            && event.target.closest("#stock-menu a[hx-get]")) {
          const menu = document.getElementById("stock-menu");
          if (menu && typeof menu.hidePopover === "function") {
            try {
              menu.hidePopover();
            } catch {
              // Already closed.
            }
          }
          return;
        }
        if (typeof htmx === "undefined" || !plain(event)) return;
        const row = event.target.closest(this._rowSelector());
        if (!row || !this.element.contains(row) || event.target.closest(
          "a, button, label, input, select, textarea")) {
          return;
        }
        row.focus({ preventScroll: true });
        clearTimeout(this._stepTimer);
        this._stepTimer = null;
        htmx.trigger(row, "item-select");
      };
      this._onFocusIn = (event) => {
        if (event.target instanceof Element
            && event.target.matches(this._rowSelector())) {
          this._focusedItem = event.target.dataset.item || "";
          this._syncTabStop(this._rows());
        }
      };
      this._onKeydown = (event) => {
        if (typeof htmx === "undefined") return;
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
          return;
        }
        if (!(event.target instanceof Element)) return;
        const body = document.getElementById(this.rowsValue);
        const table = body && body.closest("table");
        if (!table || event.target.closest("table") !== table) return;
        if (event.key === "Enter") {
          const row = event.target.closest(this._rowSelector());
          if (!row || !this.element.contains(row)
              || event.target.closest(
                "a, button, label, input, select, textarea")) {
            return;
          }
          const href = row.dataset.href;
          if (!href) return;
          event.preventDefault();
          window.location.assign(href);
          return;
        }
        if (event.key !== "ArrowUp" && event.key !== "ArrowDown"
            && event.key !== "Home" && event.key !== "End") {
          return;
        }
        const rows = this._rows();
        const marked = rows.find(
          (row) => row.getAttribute("aria-current") === "true") || null;
        const from = event.target.closest(this._rowSelector()) || marked;
        if (!from) return;
        event.preventDefault();
        const shown = rows.map((row) => !row.hidden);
        const current = rows.indexOf(from);
        const next = stepIndex(rows, shown, from, event.key);
        if (next < 0 || !rows[next]) return;
        // Staying on a row is a step only while its details failed to
        // load: the key then tries again, as a click would.
        if (next === current
            && rows[next].dataset.item === this._paneItem()) return;
        this._focusedItem = rows[next].dataset.item || "";
        this._syncTabStop(rows);
        rows[next].focus();
        this._stepSelect(rows[next], event.repeat);
      };
      this._onAfterSwap = (event) => {
        const ctx = event.detail?.ctx;
        if (ctx?.target?.id === this.rowsValue) {
          if (this._isOuter() && this._liveTicked) {
            for (const box of document.querySelectorAll("input[name=item]")) {
              box.checked = this._liveTicked.has(box.value);
            }
            this._liveTicked = null;
          }
          this._syncRows(this._paneItem());
          return;
        }
        const row = ctx?.sourceElement;
        if (row instanceof Element && row.matches(this._rowSelector())) {
          // An error answer left the pane as it was: nothing to follow.
          if (!(ctx.response?.status >= 400)) this._follow(this._paneItem());
          return;
        }
        this._syncTabStop(this._rows());
      };
      this._onRefocusable = () => this._syncRows(this._paneItem());

      document.addEventListener("htmx:before:request", this._onBeforeRequest);
      document.addEventListener("htmx:finally:request", this._onFinallyRequest);
      document.addEventListener("click", this._onClick);
      document.addEventListener("keydown", this._onKeydown);
      this.element.addEventListener("focusin", this._onFocusIn);
      document.addEventListener("htmx:after:swap", this._onAfterSwap);
      document.addEventListener("htmx:after:settle", this._onRefocusable);
    }

    // Selects ROW, reached by an arrow key: at once on a key press, but
    // on the presses a held key repeats only once they pause for
    // STEP_PAUSE ms, so holding a key moves the focus row by row and
    // requests one details pane.
    _stepSelect(row, repeat) {
      clearTimeout(this._stepTimer);
      this._stepTimer = null;
      if (!repeat) {
        htmx.trigger(row, "item-select");
        return;
      }
      this._stepTimer = setTimeout(() => {
        this._stepTimer = null;
        if (row.isConnected) htmx.trigger(row, "item-select");
      }, STEP_PAUSE);
    }

    disconnect() {
      if (this._handle) {
        this._handle.removeEventListener(
          "pointerdown", this._onHandlePointerDown);
        this._handle.removeEventListener(
          "pointermove", this._onHandlePointerMove);
        this._handle.removeEventListener(
          "pointerup", this._onHandlePointerEnd);
        this._handle.removeEventListener(
          "pointercancel", this._onHandlePointerEnd);
        this._handle.removeEventListener("dblclick", this._onHandleDblClick);
        this._handle.removeEventListener("keydown", this._onHandleKeydown);
      }
      if (this._radios) {
        for (const radio of this._radios) {
          radio.removeEventListener("change", this._onRadioChange);
        }
      }
      if (this._onConfigRequest) {
        document.removeEventListener(
          "htmx:config:request", this._onConfigRequest);
      }
      if (this._onBeforeSwap) {
        document.removeEventListener("htmx:before:swap", this._onBeforeSwap);
      }
      document.removeEventListener(
        "htmx:before:request", this._onBeforeRequest);
      document.removeEventListener(
        "htmx:finally:request", this._onFinallyRequest);
      document.removeEventListener("click", this._onClick);
      document.removeEventListener("keydown", this._onKeydown);
      this.element.removeEventListener("focusin", this._onFocusIn);
      clearTimeout(this._stepTimer);
      this._stepTimer = null;
      document.removeEventListener("htmx:after:swap", this._onAfterSwap);
      document.removeEventListener("htmx:after:settle", this._onRefocusable);
    }
  }

  // The query string a GET submission of FORM sends: its named,
  // enabled controls in document order, those associated through their
  // form attribute included, a check box or radio button only when
  // checked, and no buttons or files.
  const formQuery = (form) => {
    const params = new URLSearchParams();
    for (const control of form.elements) {
      const type = control.type;
      if (!control.name || control.disabled
          || ["submit", "button", "image", "reset", "file"].includes(type)
          || ((type === "checkbox" || type === "radio")
              && !control.checked)) {
        continue;
      }
      if (type === "select-multiple") {
        for (const option of control.selectedOptions) {
          params.append(control.name, option.value);
        }
      } else {
        params.append(control.name, control.value);
      }
    }
    return params.toString();
  };

  const DIALOG_TIMEOUT_MS = 30000;

  const cookieValue = (name) => {
    for (const part of String(document.cookie || "").split(";")) {
      const eq = part.indexOf("=");
      if (eq < 0) continue;
      if (part.slice(0, eq).trim() === name) {
        try {
          return decodeURIComponent(part.slice(eq + 1).trim());
        } catch {
          return part.slice(eq + 1).trim();
        }
      }
    }
    return "";
  };

  class FormDialogController extends Stimulus.Controller {
    _resetInput() {
      this._changed = false;
      this._prompt = null;
      this._proceed = null;
      this._returnFocus = null;
    }

    _configRequest(event) {
      const ctx = event.detail?.ctx;
      if (!ctx || ctx.target !== this._body) return;
      ctx.request.timeout = DIALOG_TIMEOUT_MS;
      if (String(ctx.request?.method).toLowerCase() === "post"
          && ctx.request.body) {
        const token = cookieValue("csrftoken");
        if (token) ctx.request.body.set("csrfmiddlewaretoken", token);
      }
    }

    _clearNotice() {
      this._body?.querySelector(".lab-dialog-notice")?.remove();
    }

    showNotice(kind) {
      this._previewNotice = false;
      this._clearNotice();
      const template = document.getElementById(`lab-dialog-notice-${kind}`);
      if (!template) return;
      const notice = document.importNode(template.content, true).children[0];
      if (!notice) return;
      const head = this._body.querySelector(".lab-dialog-head");
      if (head) head.after(notice);
      else this._body.prepend(notice);
    }

    // Shows the notice a preview answer of the dialog's own form asks
    // for, or removes the one an earlier preview answer showed.
    _previewAnswered(event) {
      if (!(event.target instanceof Element)
          || event.target.closest("dialog") !== this.element) {
        return;
      }
      const notice = event.detail?.notice;
      // A save's notice, or a save under way, outranks any preview's.
      const shown = this._body?.querySelector(".lab-dialog-notice");
      if (this._posting || this._saving || (shown && !this._previewNotice)) {
        return;
      }
      if (notice) {
        this.showNotice(notice);
        this._previewNotice = true;
      } else if (this._previewNotice) {
        this._clearNotice();
        this._previewNotice = false;
      }
    }

    _noticeKind(event) {
      return event.type === "htmx:response:error"
        && event.detail?.ctx?.response?.status === 401 ? "session" : "failed";
    }

    _requestClose() {
      if (this._saving || this._posting) return;
      if (this._changed) {
        this._askBeforeDiscarding(() => this.element.close());
      } else {
        this.element.close();
      }
    }

    // Shows the prompt inside the dialog, above the form's buttons, that
    // asks whether to discard the input, and runs PROCEED when the user
    // agrees. Keeping on editing is focused.
    _askBeforeDiscarding(proceed) {
      this._proceed = proceed;
      if (!this._prompt) {
        const template = document.getElementById("lab-dialog-discard");
        if (!template) {
          proceed();
          return;
        }
        const prompt = document.importNode(template.content, true)
          .children[0];
        prompt.querySelector(".lab-discard__keep").addEventListener(
          "click", () => this._keepEditing());
        prompt.querySelector(".lab-discard__discard").addEventListener(
          "click", () => this._discard());
        const buttons = this._body.querySelector(".lab-buttons");
        const anchor = buttons
          && (buttons.closest(".lab-dialog-foot") || buttons);
        if (anchor) {
          anchor.parentNode.insertBefore(prompt, anchor);
        } else {
          this._body.appendChild(prompt);
        }
        this._prompt = prompt;
        this._returnFocus = document.activeElement;
        if (typeof prompt.scrollIntoView === "function") {
          prompt.scrollIntoView({ block: "nearest" });
        }
      }
      this._prompt.querySelector(".lab-discard__keep").focus();
    }

    _hidePrompt() {
      if (this._prompt) this._prompt.remove();
      this._prompt = null;
      this._proceed = null;
    }

    _keepEditing() {
      const back = this._returnFocus;
      this._hidePrompt();
      if (back && back.isConnected) back.focus();
    }

    _discard() {
      const proceed = this._proceed;
      this._hidePrompt();
      this._changed = false;
      if (proceed) proceed();
    }

    // Moves the focus to the field named by the id ID, or to the first
    // control of the group it names.
    _focusField(id) {
      let target;
      try {
        target = document.getElementById(decodeURIComponent(id));
      } catch {
        return;
      }
      if (!target || !this._body.contains(target)) return;
      const field = target.matches("input, select, textarea")
        ? target : target.querySelector("input, select, textarea");
      if (field) {
        if (field.tomselect) field.tomselect.focus();
        else field.focus();
      }
    }

    _guardBody() {
      this._body.inert = this._posting || this._saving;
    }

    _focusError() {
      const wrong = this._body.querySelector(
        ".lab-field--error :is(input, select, textarea)");
      if (wrong) {
        if (wrong.tomselect) wrong.tomselect.focus();
        else wrong.focus();
      }
    }

    _markChanged(event) {
      if (event.target instanceof Element
          && event.target.matches(".ts-control input")) {
        return;
      }
      if (!this._saving) this._changed = true;
    }

    _cancel(event) {
      if (this._saving || this._posting) {
        event.preventDefault();
      } else if (this._prompt) {
        event.preventDefault();
        this._keepEditing();
      } else if (this._changed) {
        event.preventDefault();
        this._askBeforeDiscarding(() => this.element.close());
      }
    }

    _pickerOpen() {
      try {
        return Boolean(this.element.querySelector("select:open"));
      } catch {
        return false;
      }
    }

    // An open native list takes Escape before the dialog handles it.
    _escape(event) {
      if (event.key !== "Escape" || this._pickerOpen()) return;
      this._cancel(event);
    }
  }

  // Manages the page shell's #lab-dialog modal: opening a form from a
  // link or a GET form, the prompt before input is discarded, and the
  // in-place page refresh on lab-saved, which selects the record the
  // form created in a main list of its kind.
  // The address of the dialog LINK opens: with data-selection, the
  // query parameter it names set to the same-named data value of the
  // selected row in the rows data-selection-rows names, when one is.
  const withSelection = (link) => {
    const param = link.dataset.selection;
    if (!param) return link.href;
    const rows = document.getElementById(link.dataset.selectionRows || "");
    const value = rows?.querySelector('[aria-current="true"]')
      ?.dataset[param];
    if (!value) return link.href;
    const address = new URL(link.href, location.href);
    address.searchParams.set(param, value);
    return address.href;
  };

  class DialogController extends FormDialogController {
    connect() {
      this._body = document.getElementById("lab-dialog-body");
      if (!this._body) return;
      this._opener = null;
      this._openerHref = "";
      this._openerInPopover = false;
      this._openerPane = "";
      this._loading = null;
      this._saving = false;
      this._posting = false;
      this._postSwapped = false;
      this._savedAgain = false;
      this._replaying = null;
      this._closingAfterSave = false;
      this._resetInput();

      this._onDocClick = (event) => {
        if (!plain(event) || !(event.target instanceof Element)) return;
        const link = event.target.closest("a[data-dialog]");
        if (link && typeof htmx !== "undefined") {
          event.preventDefault();
          this._open(link, withSelection(link));
          return;
        }
        const jump = event.target.closest(".lab-error-summary a");
        if (jump && this.element.contains(jump)
            && (jump.getAttribute("href") || "").startsWith("#")) {
          event.preventDefault();
          this._focusField(jump.getAttribute("href").slice(1));
          return;
        }
        const closer = event.target.closest(
          ".lab-dialog-close, #lab-dialog-body .lab-buttons a");
        if (closer && this.element.contains(closer)) {
          event.preventDefault();
          this._requestClose();
        }
      };

      this._onDocSubmit = (event) => {
        const form = event.target instanceof Element
          ? event.target.closest("form[data-dialog]") : null;
        if (!form || form.method !== "get" || typeof htmx === "undefined") {
          return;
        }
        event.preventDefault();
        const address = new URL(form.getAttribute("action") || location.href,
                                location.href);
        address.search = formQuery(form);
        this._open(event.submitter || form, address.href);
      };

      this._onInput = (event) => this._markChanged(event);

      this._onBodyAfterSwap = (event) => {
        const ctx = event.detail?.ctx;
        if (!ctx || ctx.target !== this._body || ctx.swap === "none") return;
        if (String(ctx.request?.method).toLowerCase() === "post") {
          if (this._body.querySelector("[data-dialog-saved]")) {
            this._closeAfterSave();
            return;
          }
          this._postSwapped = true;
          this._changed = true;
          return;
        }
        const opening = this._loading !== null;
        this._loading = null;
        this._resetInput();
        if (!this.element.open && opening) this.element.showModal();
        else if (this.element.open) this._focusFirstField();
      };

      this._onUnopened = (event) => {
        if (this._loading === null
            || event.detail?.ctx?.target !== this._body) {
          return;
        }
        const href = this._loading;
        this._loading = null;
        location.assign(href);
      };

      this._onClose = () => {
        this._savedAgain = false;
        this._postSwapped = false;
        this._replaying = null;
        this._body.replaceChildren();
        this._resetInput();
        if (!this._closingAfterSave) {
          this._focusOpenerOnClose();
          this._opener = null;
        }
      };
      this._onCancel = (event) => this._cancel(event);
      this._onDialogKeydown = (event) => this._escape(event);

      this._onConfigRequest = (event) => {
        const ctx = event.detail?.ctx;
        if (ctx && this._changed && ctx.sourceElement !== this._body
            && this._body.contains(ctx.sourceElement)
            && !ctx.sourceElement.hasAttribute("data-dialog-dependent")
            && String(ctx.request?.method).toLowerCase() === "get") {
          if (this._replaying === ctx.sourceElement) {
            this._replaying = null;
          } else {
            event.preventDefault();
            const { sourceElement, target, swap } = ctx;
            const action = ctx.request.action;
            this._askBeforeDiscarding(() => {
              this._replaying = sourceElement;
              htmx.ajax("GET", action, { source: sourceElement, target, swap });
            });
            return;
          }
        }
        this._configRequest(event);
      };

      this._onBeforeRequest = (event) => {
        const ctx = event.detail?.ctx;
        if (!ctx || ctx.target !== this._body
            || String(ctx.request?.method).toLowerCase() !== "post") {
          return;
        }
        this._clearNotice();
        this._posting = true;
        this._postSwapped = false;
        this._savedAgain = false;
        this._guardBody();
      };

      this._onSaveError = (event) => {
        const ctx = event.detail?.ctx;
        if (!this.element.open || ctx?.target !== this._body) return;
        // A GET failing while a save runs leaves the save in charge.
        if (this._posting
            && String(ctx.request?.method).toLowerCase() !== "post") {
          return;
        }
        this._posting = false;
        this._savedAgain = false;
        this._guardBody();
        this._changed = true;
        this.showNotice(this._noticeKind(event));
      };

      this._onFinallyRequest = (event) => {
        const ctx = event.detail?.ctx;
        if (!ctx || ctx.target !== this._body) return;
        const posted = String(ctx.request?.method).toLowerCase() === "post";
        // A GET ending while a save runs leaves the save in charge.
        if (!posted && this._posting) return;
        this._posting = false;
        if (this._saving) {
          this._lockDialog(true);
        } else if (this._savedAgain) {
          this._finishAgain();
        } else {
          this._guardBody();
          if (posted && this._postSwapped && this.element.open) {
            this._changed = true;
            this._focusError();
          }
        }
        this._postSwapped = false;
      };

      this._onSaved = async (event) => {
        if (!(event.target instanceof Element)
            || !this.element.contains(event.target) || this._saving) {
          return;
        }
        const again = Boolean(event.detail && event.detail.again);
        // A form with nothing left to offer answers its request for the
        // dialog as a save does, before the dialog has opened.
        this._loading = null;
        if (again) this._savedAgain = true;
        this._lockDialog(true);
        try {
          await this._refreshPage(event.detail && event.detail.select);
        } catch {
          location.reload();
          return;
        }
        this._lockDialog(false);
        if (again) {
          if (!this._posting) this._finishAgain();
          return;
        }
        this._closeAfterSave();
      };

      document.addEventListener("click", this._onDocClick);
      this._onPreviewAnswered = (event) => this._previewAnswered(event);
      this.element.addEventListener(
        "lab:preview-answered", this._onPreviewAnswered);
      document.addEventListener("submit", this._onDocSubmit);
      document.addEventListener("htmx:response:error", this._onUnopened);
      document.addEventListener("htmx:error", this._onUnopened);
      document.addEventListener(
        "htmx:finally:request", this._onFinallyRequest);
      document.addEventListener("lab-saved", this._onSaved);
      this._body.addEventListener("htmx:after:swap", this._onBodyAfterSwap);
      this._body.addEventListener("input", this._onInput);
      this._body.addEventListener("change", this._onInput);
      this.element.addEventListener("close", this._onClose);
      this.element.addEventListener("cancel", this._onCancel);
      this.element.addEventListener("keydown", this._onDialogKeydown);
      this.element.addEventListener(
        "htmx:config:request", this._onConfigRequest);
      this.element.addEventListener(
        "htmx:before:request", this._onBeforeRequest);
      this.element.addEventListener("htmx:response:error", this._onSaveError);
      this.element.addEventListener("htmx:error", this._onSaveError);
    }

    disconnect() {
      if (!this._body) return;
      document.removeEventListener("click", this._onDocClick);
      this.element.removeEventListener(
        "lab:preview-answered", this._onPreviewAnswered);
      document.removeEventListener("submit", this._onDocSubmit);
      document.removeEventListener("htmx:response:error", this._onUnopened);
      document.removeEventListener("htmx:error", this._onUnopened);
      document.removeEventListener(
        "htmx:finally:request", this._onFinallyRequest);
      document.removeEventListener("lab-saved", this._onSaved);
      this._body.removeEventListener("htmx:after:swap", this._onBodyAfterSwap);
      this._body.removeEventListener("input", this._onInput);
      this._body.removeEventListener("change", this._onInput);
      this.element.removeEventListener("close", this._onClose);
      this.element.removeEventListener("cancel", this._onCancel);
      this.element.removeEventListener("keydown", this._onDialogKeydown);
      this.element.removeEventListener(
        "htmx:config:request", this._onConfigRequest);
      this.element.removeEventListener(
        "htmx:before:request", this._onBeforeRequest);
      this.element.removeEventListener(
        "htmx:response:error", this._onSaveError);
      this.element.removeEventListener("htmx:error", this._onSaveError);
      this._body = null;
    }

    // Opens the form at HREF in the dialog for OPENER, the link or
    // button that asked for it.
    _open(opener, href) {
      if (this._loading !== null || this._posting || this._saving) return;
      if (this.element.open) {
        if (this._body.contains(opener)) {
          htmx.ajax("GET", href, {
            source: opener, target: this._body, swap: "innerHTML",
          });
        }
        return;
      }
      this._opener = opener;
      this._openerHref = opener.getAttribute("href");
      this._openerInPopover = Boolean(opener.closest("[popover]"));
      const pane = opener.closest("#lot-detail, #item-detail");
      this._openerPane = pane ? pane.id : "";
      let openPopover = opener.closest("[popover]");
      try {
        if (openPopover && !openPopover.matches(":popover-open")) {
          openPopover = null;
        }
      } catch {
        // A browser without :popover-open has no open popover.
        openPopover = null;
      }
      if (openPopover && typeof openPopover.hidePopover === "function") {
        try {
          openPopover.hidePopover();
        } catch {
          // Already closed.
        }
      }
      this._loading = href;
      htmx.ajax("GET", href, {
        source: this._body, target: this._body, swap: "innerHTML",
      });
    }

    // Disables the dialog's buttons while LOCKED; unlocking enables
    // again only those that locking disabled, so a button the form
    // itself disabled stays disabled.
    _lockDialog(locked) {
      this._saving = locked;
      if (locked) {
        this._lockedButtons ??= new Set();
        for (const button of this.element.querySelectorAll("button")) {
          if (button.disabled) continue;
          button.disabled = true;
          this._lockedButtons.add(button);
        }
      } else {
        for (const button of this._lockedButtons ?? []) {
          button.disabled = false;
        }
        this._lockedButtons = null;
      }
      this._guardBody();
    }

    _finishAgain() {
      this._savedAgain = false;
      this._resetInput();
      this._guardBody();
      if (this.element.open) this._focusFirstField();
    }

    _focusFirstField() {
      const form = this._body.querySelector("form");
      for (const field of form?.querySelectorAll("input, select, textarea") || []) {
        if (field.closest("template")) continue;
        if (field.type === "hidden" || field.disabled) continue;
        if (field.tomselect) field.tomselect.focus();
        else field.focus();
        return;
      }
      this._body.querySelector(".lab-dialog-foot a")?.focus();
    }

    _focusOpenerOnClose() {
      if (!this._opener?.isConnected) return;
      if (this._openerInPopover) {
        const popover = this._opener.closest("[popover]");
        const trigger = popover?.id
          ? [...document.querySelectorAll("[popovertarget]")].find(
            (el) => el.getAttribute("popovertarget") === popover.id
              && !popover.contains(el))
          : null;
        const target = trigger?.isConnected ? trigger : this._opener;
        target.focus({ preventScroll: true });
        return;
      }
      this._opener.focus({ preventScroll: true });
    }

    _closeAfterSave() {
      this._closingAfterSave = true;
      try {
        this.element.close();
      } finally {
        this._closingAfterSave = false;
      }
      this._focusAfterSave();
      this._opener = null;
    }

    _focusAfterSave() {
      if (!this._openerInPopover && this._opener && this._opener.isConnected
          && this._opener.getAttribute("href") === this._openerHref) {
        this._opener.focus({ preventScroll: true });
        return;
      }
      const titleId = this._openerPane === "lot-detail"
        ? "lot-detail-title" : "item-detail-title";
      const heading = document.getElementById(titleId)
        || document.getElementById("item-detail-title")
        || document.querySelector("main h1");
      if (!heading) return;
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    }

    _masterDetailControllers() {
      const found = [];
      for (const el of document.querySelectorAll("[data-controller]")) {
        const ctrl = this.application.getControllerForElementAndIdentifier(
          el, "master-detail");
        if (ctrl) found.push(ctrl);
      }
      return found;
    }

    _widgetKey(body) {
      const widget = body.closest(".widget");
      if (!widget) return "";
      if (widget.id) return widget.id;
      const pane = widget.closest("aside[id]");
      const head = widget.querySelector(".widget__head :is(h2, h3)");
      return head ? `${pane?.id || ""}:${head.textContent.trim()}` : "";
    }

    // The page as a reload would show it, parsed, with each main list
    // selecting the item CHOSEN names for its controller (a Map) and
    // otherwise the item its details pane shows now.
    async _fetchPage(chosen) {
      const ctrls = this._masterDetailControllers();
      let address = location.href;
      if (ctrls.length) {
        let search = location.search;
        for (const ctrl of ctrls) {
          const item = chosen.has(ctrl)
            ? chosen.get(ctrl) : paneItemOf(ctrl.paneValue);
          if (item) search = paramSearch(search, ctrl.paramValue, item);
        }
        address = `${location.pathname}${search}`;
      }
      const response = await fetch(address, {
        credentials: "same-origin",
        cache: "no-store",
        headers: { Accept: "text/html" },
      });
      if (!response.ok || response.redirected) {
        throw new Error(`refresh answered ${response.status}`);
      }
      return new DOMParser().parseFromString(
        await response.text(), "text/html");
    }

    // Refreshes the page's [data-refresh] parts from the page as a
    // reload shows it. SELECT, when given, is {kind, value}: the record
    // a form created. The main list of that kind selects it when the
    // fetched list shows it, else keeps the selection it had.
    async _refreshPage(select) {
      const created = select
        ? this._masterDetailControllers().find(
          (ctrl) => ctrl.kindValue === select.kind) : undefined;
      let fresh;
      if (created) {
        const value = String(select.value);
        fresh = await this._fetchPage(new Map([[created, value]]));
        const rows = fresh.getElementById(created.rowsValue);
        const shown = rows && [...rows.querySelectorAll("tr[data-item]")]
          .some((row) => row.dataset.item === value);
        if (!shown) {
          // The first page took the save's message; carry it over.
          const message = fresh.querySelector("ul.lab-messages");
          fresh = await this._fetchPage(new Map());
          if (message && !fresh.querySelector("ul.lab-messages")) {
            fresh.body.append(fresh.adoptNode(message));
          }
        }
      } else {
        fresh = await this._fetchPage(new Map());
      }
      const ticked = new Set(
        [...document.querySelectorAll("input[name=item]:checked")]
          .map((box) => box.value));
      const tableSort = new Map();
      for (const table of document.querySelectorAll(
        "table[data-sortable][id]")) {
        const sorted = table.tHead
          && table.tHead.querySelector("th[aria-sort]");
        if (sorted) {
          tableSort.set(table.id, {
            colIndex: [...sorted.parentElement.cells].indexOf(sorted),
            descending: sorted.getAttribute("aria-sort") === "descending",
          });
        }
      }
      const boxScroll = new Map();
      for (const box of document.querySelectorAll(".table-scroll")) {
        const part = box.querySelector("table[id], tbody[id]");
        const id = box.id || part?.id;
        if (id && (box.scrollTop || box.scrollLeft)) {
          boxScroll.set(id, {
            byBox: Boolean(box.id),
            top: box.scrollTop,
            left: box.scrollLeft,
          });
        }
      }
      const widgetScroll = new Map();
      for (const body of document.querySelectorAll(".widget__body")) {
        const key = this._widgetKey(body);
        if (key && (body.scrollTop || body.scrollLeft)) {
          widgetScroll.set(key, {
            top: body.scrollTop,
            left: body.scrollLeft,
          });
        }
      }
      for (const node of refreshParts(fresh)) {
        htmx.process(node);
        enhanceSortable(node);
      }
      for (const [id, state] of tableSort) {
        const table = document.getElementById(id);
        if (table && table.matches("table[data-sortable]")) {
          sortTable(table, state.colIndex, state.descending);
        }
      }
      for (const [id, pos] of boxScroll) {
        const el = document.getElementById(id);
        const box = pos.byBox ? el : el && el.closest(".table-scroll");
        if (box) {
          box.scrollTop = pos.top;
          box.scrollLeft = pos.left;
        }
      }
      for (const body of document.querySelectorAll(".widget__body")) {
        const pos = widgetScroll.get(this._widgetKey(body));
        if (pos) {
          body.scrollTop = pos.top;
          body.scrollLeft = pos.left;
        }
      }
      const afterCtrls = this._masterDetailControllers();
      if (afterCtrls.length) {
        for (const ctrl of afterCtrls) {
          ctrl.restoreAfterRefresh(ticked);
        }
      } else {
        for (const box of document.querySelectorAll("input[name=item]")) {
          box.checked = ticked.has(box.value);
        }
      }
    }
  }

  // Shows an auxiliary form above its opener and returns the saved record
  // to that opener.
  class SubdialogController extends FormDialogController {
    connect() {
      this._body = this.element.querySelector("#lab-subdialog-body");
      if (!this._body) return;
      this._opener = null;
      this._loading = null;
      this._posting = false;
      this._postSwapped = false;
      this._resetInput();
      this._listeners = [
        [document, "click", (event) => this._click(event)],
        [this.element, "close", () => this._closed()],
        [this.element, "cancel", (event) => this._cancel(event)],
        [this.element, "keydown", (event) => this._escape(event)],
        [this.element, "lab:preview-answered",
          (event) => this._previewAnswered(event)],
        [this._body, "input", (event) => this._markChanged(event)],
        [this._body, "change", (event) => this._markChanged(event)],
        [this._body, "htmx:after:swap", (event) => this._afterSwap(event)],
        [this.element, "htmx:config:request",
          (event) => this._configRequest(event)],
        [this.element, "htmx:before:request", (event) => {
          if (!this._isPost(event)) return;
          this._clearNotice();
          this._posting = true;
          this._postSwapped = false;
          this._guardBody();
        }],
        [document, "htmx:finally:request", (event) => {
          if (!this._isPost(event)) return;
          this._unlockPost();
          if (this._postSwapped && this.element.open) this._focusError();
          this._postSwapped = false;
        }],
        [this.element, "htmx:response:error", (event) => this._failed(event)],
        [this.element, "htmx:error", (event) => this._failed(event)],
        [this.element, "lab-saved", (event) => this._saved(event)],
      ];
      for (const [node, type, listener] of this._listeners) {
        node.addEventListener(type, listener);
      }
    }

    disconnect() {
      for (const [node, type, listener] of this._listeners || []) {
        node.removeEventListener(type, listener);
      }
    }

    _click(event) {
      if (!plain(event) || !(event.target instanceof Element)) return;
      const link = event.target.closest("a[data-subdialog][href]");
      if (link && typeof htmx !== "undefined") {
        event.preventDefault();
        if (this._loading || this.element.open) return;
        this._opener = link;
        const href = this._loading = link.href;
        htmx.ajax("GET", href, {
          source: this._body, target: this._body, swap: "innerHTML",
        })?.catch(() => {
          if (this._loading === href) this._fallback();
        });
        return;
      }
      if (!this.element.open || !this.element.contains(event.target)) return;
      const jump = event.target.closest(".lab-error-summary a");
      const href = jump?.getAttribute("href");
      if (href?.startsWith("#")) {
        event.preventDefault();
        this._focusField(href.slice(1));
      } else if (event.target.closest(".lab-dialog-close, .lab-buttons a")) {
        event.preventDefault();
        this._requestClose();
      }
    }

    _afterSwap(event) {
      const ctx = event.detail?.ctx;
      if (!ctx || ctx.target !== this._body || ctx.swap === "none") return;
      if (String(ctx.request?.method).toLowerCase() === "post") {
        this._postSwapped = true;
        this._changed = true;
        return;
      }
      if (!this._loading) return;
      this._loading = null;
      this._resetInput();
      this.element.showModal();
    }

    _isPost(event) {
      const ctx = event.detail?.ctx;
      return ctx?.target === this._body
        && String(ctx.request?.method).toLowerCase() === "post";
    }

    _unlockPost() {
      this._posting = false;
      this._guardBody();
      if (this.element.open) this._changed = true;
    }

    _failed(event) {
      if (event.detail?.ctx?.target !== this._body) return;
      if (this._loading && !this.element.open) {
        const kind = this._noticeKind(event);
        const host = this._opener?.closest("dialog");
        const ctrl = host && this.application
          .getControllerForElementAndIdentifier(host, "dialog");
        if (ctrl) {
          this._loading = this._opener = null;
          ctrl.showNotice(kind);
          ctrl._changed = true;
          return;
        }
        if (kind === "session") {
          this._loading = this._opener = null;
          location.assign("/accounts/login/?next="
            + encodeURIComponent(location.pathname + location.search));
          return;
        }
        this._fallback();
      } else if (this._isPost(event)) {
        this._unlockPost();
        this.showNotice(this._noticeKind(event));
      }
    }

    _fallback() {
      const href = this._loading;
      this._loading = this._opener = null;
      location.assign(href);
    }

    _closed() {
      this._body.replaceChildren();
      this._posting = false;
      this._postSwapped = false;
      this._guardBody();
      this._resetInput();
      if (this._opener?.isConnected) this._opener.focus({ preventScroll: true });
      this._opener = null;
    }

    _saved(event) {
      if (!this.element.open || !this._body.contains(event.target)) return;
      const opener = this._opener;
      this._opener = null;
      this.element.close();
      if (!opener?.isConnected) return;
      const active = document.activeElement;
      opener.dispatchEvent(new CustomEvent("lab:subdialog-saved", {
        bubbles: true, detail: event.detail,
      }));
      if (document.activeElement === active) opener.focus({ preventScroll: true });
    }
  }

  class SubdialogSelectController extends Stimulus.Controller {
    connect() {
      this._onSaved = (event) => this._selectSaved(event.detail);
      this.element.addEventListener("lab:subdialog-saved", this._onSaved);
    }

    disconnect() {
      this.element.removeEventListener("lab:subdialog-saved", this._onSaved);
    }

    _selectSaved(detail) {
      const { key, label, option_label, substance } = detail || {};
      const text = typeof option_label === "string" ? option_label : label;
      const select = this.element.querySelector("select");
      if (!select || !key || typeof text !== "string") return;
      const value = String(key);
      let option = [...select.options].find((opt) => opt.value === value);
      if (!option) {
        option = document.createElement("option");
        option.value = value;
        select.appendChild(option);
      }
      option.textContent = text;
      if (typeof substance === "string") option.dataset.substance = substance;
      const picker = select.tomselect;
      if (picker) {
        picker.addOption({ value, text, $option: option });
        picker.setValue(value, true);
      } else {
        select.value = value;
      }
      select.dispatchEvent(new Event("change", { bubbles: true }));
    }
  }

  // A back link returns through history when this page was opened from
  // a page of the list it leads to, so the list keeps its state. The
  // page marks the history entry it loaded in; from a later entry of the
  // same page, such as one a skip link added, the link is followed.
  // htmx 4 stamps {htmx: true} onto history.state on its first swap, so
  // keep backEntry across any swap that does not push a new entry.
  const markBackEntry = () => {
    try {
      history.replaceState({ ...(history.state || {}), backEntry: true }, "");
    } catch {
      // History state unavailable: the links are followed.
    }
  };
  if (document.querySelector("a[data-back]")) markBackEntry();
  let backSwapsWatched = false;
  const watchBackSwaps = () => {
    if (backSwapsWatched) return;
    backSwapsWatched = true;
    let swapHadBack = false;
    let swapPushed = false;
    document.addEventListener("htmx:before:swap", () => {
      swapHadBack = Boolean(history.state && history.state.backEntry);
      swapPushed = false;
    });
    document.addEventListener("htmx:after:history:push", () => {
      swapPushed = true;
    });
    document.addEventListener("htmx:finally:swap", () => {
      if (swapHadBack && !swapPushed
          && !(history.state && history.state.backEntry)) {
        markBackEntry();
      }
      swapHadBack = false;
      swapPushed = false;
    });
  };

  class BackLinkController extends Stimulus.Controller {
    connect() {
      watchBackSwaps();
    }

    follow(event) {
      if (!plain(event) || history.length < 2 || !document.referrer) return;
      if (!(history.state && history.state.backEntry)) return;
      let from;
      try {
        from = new URL(document.referrer);
      } catch {
        return;
      }
      if (from.origin !== location.origin
          || from.pathname !== new URL(this.element.href).pathname) return;
      event.preventDefault();
      history.back();
    }
  }

  // Appends a checklist row with the next Django formset index.
  class TaskChecksController extends Stimulus.Controller {
    static targets = ["rows", "template"];

    add() {
      const total = this.element.closest("form")
        ?.elements["checks-TOTAL_FORMS"];
      if (!total) return;
      const index = Number(total.value);
      if (index >= 1000) return;
      const row = this.templateTarget.content.cloneNode(true);
      for (const control of row.querySelectorAll("[for], [id], [name]")) {
        for (const attr of ["for", "id", "name"]) {
          if (control.hasAttribute(attr)) {
            control.setAttribute(attr, renumberRowAttr(
              attr, control.getAttribute(attr), "__prefix__", index));
          }
        }
      }
      const input = row.querySelector("textarea");
      this.rowsTarget.append(row);
      total.value = index + 1;
      input?.focus();
    }
  }

  // The page's collapsible sections: a link to an element inside a
  // closed widget opens it, from the address or a table of contents,
  // and Alle aufklappen / Alle zuklappen fold the text sections, its
  // label following their state.
  class SectionsController extends Stimulus.Controller {
    static targets = ["expandAll"];

    connect() {
      this._onToggle = (event) => {
        if (event.target instanceof HTMLElement
            && event.target.matches("details.widget")) {
          this._sync();
        }
      };
      this._onHash = () => this._open(location.hash);
      this._onRefreshed = () => this._sync();
      this.element.addEventListener("toggle", this._onToggle, true);
      window.addEventListener("hashchange", this._onHash);
      document.addEventListener("htmx:after:settle", this._onRefreshed);
      document.addEventListener("lab:refreshed", this._onRefreshed);
      this._sync();
      this._open(location.hash);
    }

    disconnect() {
      this.element.removeEventListener("toggle", this._onToggle, true);
      window.removeEventListener("hashchange", this._onHash);
      document.removeEventListener("htmx:after:settle", this._onRefreshed);
      document.removeEventListener("lab:refreshed", this._onRefreshed);
    }

    toggleAll() {
      const sections = this._sections();
      const open = sections.some((section) => !section.open);
      for (const section of sections) section.open = open;
      this._sync();
    }

    follow(event) {
      if (plain(event)) this._open(event.currentTarget.hash);
    }

    _sections() {
      return Array.from(
        this.element.querySelectorAll('details.widget[id^="sec-"]'));
    }

    _sync() {
      for (const button of this.expandAllTargets) {
        const sections = this._sections();
        const allOpen = sections.length > 0
          && sections.every((section) => section.open);
        button.textContent = allOpen
          ? (button.dataset.collapseLabel || button.textContent)
          : (button.dataset.expandLabel || button.textContent);
      }
    }

    _open(hash) {
      if (!hash || hash.length < 2) return;
      let id;
      try {
        id = decodeURIComponent(hash.slice(1));
      } catch {
        id = hash.slice(1);
      }
      const details = document.getElementById(id)?.closest("details.widget");
      if (details && this.element.contains(details)) {
        details.open = true;
        this._sync();
      }
    }
  }

  // A tablist: a click or the arrow, Home and End keys select a tab and
  // show its panel alone. With a remember value, the tab a user chose
  // stays chosen while the server's markup is swapped or morphed in
  // again; otherwise the markup's aria-selected tab is shown.
  const chosenTabs = new Map();

  const tabsOf = (tablist) => [
    ...tablist.querySelectorAll('[role="tab"][aria-controls]'),
  ];

  const selectTab = (tablist, tab, { hold = false, focus = false } = {}) => {
    const panelId = tab.getAttribute("aria-controls");
    if (!panelId) return;
    for (const item of tabsOf(tablist)) {
      const selected = item === tab;
      item.setAttribute("aria-selected", selected ? "true" : "false");
      item.tabIndex = selected ? 0 : -1;
      const panel = document.getElementById(item.getAttribute("aria-controls"));
      if (panel) panel.hidden = !selected;
    }
    const key = tablist.dataset.tabsRememberValue;
    if (hold && key) chosenTabs.set(key, panelId);
    if (focus) tab.focus();
  };

  const syncTabs = (tablist) => {
    const tabs = tabsOf(tablist);
    if (!tabs.length) return;
    tablist.dataset.tabsReady = "";
    const key = tablist.dataset.tabsRememberValue;
    const preferred = tablist.dataset.tabsPrefer;
    if (preferred) {
      delete tablist.dataset.tabsPrefer;
      const tab = tabs.find(item => item.getAttribute("aria-controls") === preferred);
      if (tab) {
        selectTab(tablist, tab, { hold: true });
        return;
      }
    }
    const held = key ? chosenTabs.get(key) : null;
    let chosen = held
      ? tabs.find((tab) => tab.getAttribute("aria-controls") === held)
      : null;
    if (!chosen) {
      if (held) chosenTabs.delete(key);
      chosen = tabs.find(
        (tab) => tab.getAttribute("aria-selected") === "true") || tabs[0];
    }
    selectTab(tablist, chosen);
  };

  const syncTabsIn = (root) => {
    if (root.matches?.('[data-controller~="tabs"]')) syncTabs(root);
    for (const tablist of root.querySelectorAll?.('[data-controller~="tabs"]')
         ?? []) {
      syncTabs(tablist);
    }
  };

  class TabsController extends Stimulus.Controller {
    connect() {
      this._onSwapped = () => syncTabs(this.element);
      document.addEventListener("htmx:after:swap", this._onSwapped);
      document.addEventListener("htmx:after:settle", this._onSwapped);
      document.addEventListener("lab:refreshed", this._onSwapped);
      syncTabs(this.element);
    }

    disconnect() {
      document.removeEventListener("htmx:after:swap", this._onSwapped);
      document.removeEventListener("htmx:after:settle", this._onSwapped);
      document.removeEventListener("lab:refreshed", this._onSwapped);
    }

    select(event) {
      const tab = event.target instanceof Element
        && event.target.closest('[role="tab"][aria-controls]');
      if (!tab || !plain(event)) return;
      event.preventDefault();
      selectTab(this.element, tab, { hold: true });
    }

    step(event) {
      const tab = event.target instanceof Element
        && event.target.closest('[role="tab"][aria-controls]');
      if (!tab) return;
      const tabs = tabsOf(this.element);
      const index = tabs.indexOf(tab);
      if (index < 0) return;
      let next = -1;
      const vertical = this.element.getAttribute("aria-orientation") === "vertical";
      if (event.key === (vertical ? "ArrowDown" : "ArrowRight")) {
        next = (index + 1) % tabs.length;
      } else if (event.key === (vertical ? "ArrowUp" : "ArrowLeft")) {
        next = (index - 1 + tabs.length) % tabs.length;
      } else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = tabs.length - 1;
      if (next < 0) return;
      event.preventDefault();
      selectTab(this.element, tabs[next], { hold: true, focus: true });
    }
  }

  // Select the stage or follow-up panel containing the target, then its run.
  const revealOrderTarget = (targetId, { scroll = false } = {}) => {
    if (!targetId) return;
    const target = document.getElementById(targetId);
    if (!target) return;
    const workspace = target.closest(".stage-workspace");
    const stageTab = workspace
      && document.getElementById(workspace.getAttribute("aria-labelledby"));
    if (stageTab) {
      selectTab(stageTab.closest('[role="tablist"]'), stageTab, { hold: true });
    }
    const panel = target.closest('.run-panel[role="tabpanel"]');
    const runTab = panel
      && document.getElementById(panel.getAttribute("aria-labelledby"));
    if (runTab) {
      selectTab(runTab.closest('[role="tablist"]'), runTab, { hold: true });
    }
    if (scroll && typeof target.scrollIntoView === "function") {
      target.scrollIntoView();
    }
  };

  let orderHashShown = false;

  class OrderOutlineController extends Stimulus.Controller {
    connect() {
      this._onHash = () => {
        if (location.hash) {
          revealOrderTarget(location.hash.slice(1), { scroll: true });
        }
      };
      window.addEventListener("hashchange", this._onHash);
      // The address is revealed once a page, not on every outline swap.
      if (!orderHashShown) {
        orderHashShown = true;
        this._onHash();
      }
    }

    disconnect() {
      window.removeEventListener("hashchange", this._onHash);
    }

    jump(event) {
      if (plain(event)) revealOrderTarget(event.currentTarget.hash.slice(1));
    }
  }

  class StageRenameController extends Stimulus.Controller {
    focus() {
      if (this.element.open) this.element.querySelector("[name=name]")?.focus();
    }

    cancel() {
      this.element.querySelector("form")?.reset();
      this.element.open = false;
      this.element.querySelector("summary")?.focus();
    }
  }

  class DeliveryPickController extends Stimulus.Controller {
    connect() {
      this.max = 50;
      this.picked = new Set();
      this.button = this.element.querySelector('button[type="submit"]');
      this.baseLabel =
        (this.button && this.button.dataset.label) ||
        (this.button ? this.button.textContent.trim() : "");
      this._onChange = (event) => {
        const box = event.target;
        if (
          !(box instanceof HTMLInputElement) ||
          box.type !== "checkbox" ||
          box.name !== "item" ||
          box.getAttribute("form") !== this.element.id
        ) {
          return;
        }
        if (box.checked) {
          if (this.picked.size < this.max) {
            this.picked.add(box.value);
          } else {
            box.checked = false;
          }
        } else {
          this.picked.delete(box.value);
        }
        this._sync();
      };
      this._syncing = false;
      this._onSwap = () => {
        this._sync();
      };
      document.addEventListener("change", this._onChange);
      document.addEventListener("htmx:after:swap", this._onSwap);
      document.addEventListener("htmx:after:settle", this._onSwap);
      document.addEventListener("htmx:finally:swap", this._onSwap);
      document.addEventListener("lab:refreshed", this._onSwap);
      const table = document.getElementById("item-rows")?.parentElement;
      if (table) {
        this._observer = new MutationObserver(() => this._sync());
        this._observer.observe(table, { childList: true, subtree: true });
      }
      this._sync();
    }

    disconnect() {
      document.removeEventListener("change", this._onChange);
      document.removeEventListener("htmx:after:swap", this._onSwap);
      document.removeEventListener("htmx:after:settle", this._onSwap);
      document.removeEventListener("htmx:finally:swap", this._onSwap);
      document.removeEventListener("lab:refreshed", this._onSwap);
      if (this._observer) {
        this._observer.disconnect();
        this._observer = null;
      }
    }

    _boxes() {
      return Array.from(
        document.querySelectorAll(
          `#item-rows input[type="checkbox"][name="item"][form="${this.element.id}"]`
        )
      );
    }

    _sync() {
      if (this._syncing) return;
      this._syncing = true;
      try {
        const visible = new Set();
        const atLimit = this.picked.size >= this.max;
        for (const box of this._boxes()) {
          visible.add(box.value);
          const checked = this.picked.has(box.value);
          box.checked = checked;
          box.disabled = atLimit && !checked;
        }
        for (const hidden of this.element.querySelectorAll(
          'input[type="hidden"][data-picked-hidden]'
        )) {
          hidden.remove();
        }
        for (const id of this.picked) {
          if (!visible.has(id)) {
            const input = document.createElement("input");
            input.type = "hidden";
            input.name = "item";
            input.value = id;
            input.dataset.pickedHidden = "";
            this.element.appendChild(input);
          }
        }
        if (this.button) {
          const count = this.picked.size;
          this.button.textContent =
            count > 0 ? `${this.baseLabel} (${count})` : this.baseLabel;
          this.button.disabled = count === 0;
          if (count === 0) {
            this.button.setAttribute("aria-disabled", "true");
          } else {
            this.button.removeAttribute("aria-disabled");
          }
        }
      } finally {
        this._syncing = false;
      }
    }
  }

  // A morph restores the server's markup: the print and copy-SMILES
  // buttons' hidden. Show them again after htmx swaps and after the
  // page's own refresh of its parts.
  const showPageButtons = () => {
    for (const button of document.querySelectorAll("[data-print][hidden]")) {
      button.hidden = false;
    }
    for (const button of document.querySelectorAll("[data-copy-smiles][hidden]")) {
      if (button.parentElement?.querySelector("[data-smiles]")) {
        button.hidden = false;
      }
    }
  };
  document.addEventListener("htmx:after:settle", showPageButtons);
  document.addEventListener("lab:refreshed", showPageButtons);

  const schema = {
    ...Stimulus.defaultSchema,
    actionAttribute: "data-lab-action",
  };
  const application = Stimulus.Application.start(
    document.documentElement, schema);
  application.register("popover-anchor", PopoverAnchorController);
  application.register("batch-narrow", BatchNarrowController);
  application.register("suggested-number", SuggestedNumberController);
  application.register("conditional-fields", ConditionalFieldsController);
  application.register("vessel-unit", VesselUnitController);
  application.register("substance-filter", SubstanceFilterController);
  application.register("searchable-choice", SearchableChoiceController);
  application.register("delivery-rows", DeliveryRowsController);
  application.register("structure-values", StructureValuesController);
  application.register("booking-preview", BookingPreviewController);
  application.register("withdrawal-table", WithdrawalTableController);
  application.register("sortable-table", SortableTableController);
  application.register("master-detail", MasterDetailController);
  application.register("dialog", DialogController);
  application.register("subdialog", SubdialogController);
  application.register("subdialog-select", SubdialogSelectController);
  application.register("back-link", BackLinkController);
  application.register("task-checks", TaskChecksController);
  application.register("sections", SectionsController);
  application.register("tabs", TabsController);
  application.register("order-outline", OrderOutlineController);
  application.register("stage-rename", StageRenameController);
  application.register("delivery-pick", DeliveryPickController);
})();
