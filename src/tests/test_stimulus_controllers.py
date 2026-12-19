"""Tests for the Stimulus-based lab.js controllers, vendored Stimulus,
CSS Anchor Positioning, and template wiring (web-app: Page shell,
Scripts; modular-lab-script).
"""

import json
import re
import shutil
import subprocess
from pathlib import Path
from unittest import skipUnless
from urllib.parse import parse_qs, urlsplit

from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase
from django.utils.translation import override

from . import (SRC, make_batch, make_item, make_order, make_substance,
               make_user, make_vessel, page, parse, shell_scripts, test_shell)
from .inventory_support import ARTICLES, NEW_ARTICLE, HISTORICAL_NOTE, NEW_ITEM
from .main_lists_support import must_outer_split
from .planning_support import PLAN, PlanningCase

NODE = shutil.which("node")
STATIC = SRC / "orgsyndb_web" / "static"
STIMULUS_DIR = STATIC / "stimulus"
STIMULUS_JS = STIMULUS_DIR / "stimulus.umd.js"
STIMULUS_LICENSE = STIMULUS_DIR / "LICENSE"
LAB_JS = STATIC / "lab.js"
LAB_CSS = STATIC / "lab.css"
TOM_SELECT_JS = STATIC / "tom-select" / "tom-select.complete.min.js"

EXPECTED_CONTROLLERS = [
    "master-detail",
    "sortable-table",
    "dialog",
    "subdialog",
    "structure-values",
    "subdialog-select",
    "popover-anchor",
    "batch-narrow",
    "searchable-choice",
    "delivery-rows",
    "delivery-pick",
    "booking-preview",
    "suggested-number",
    "conditional-fields",
    "vessel-unit",
    "substance-filter",
    "back-link",
    "task-checks",
    "sections",
    "tabs",
    "order-outline",
    "withdrawal-table",
    "stage-rename",
]

# Minimal DOM, selector, MutationObserver, DOMParser, and htmx harness
# for loading real stimulus.umd.js and lab.js inside Node vm.
DOM_HARNESS = r"""
const fs = require("fs");
const vm = require("vm");

function createHarness(options = {}) {
  const observers = new Set();
  let flushScheduled = false;

  function scheduleFlush() {
    if (flushScheduled) return;
    flushScheduled = true;
    queueMicrotask(() => {
      flushScheduled = false;
      for (const obs of observers) obs._deliver();
    });
  }

  function recordMutation(target, record) {
    for (const obs of observers) {
      if (obs._matches(target, record)) {
        obs._queue.push(record);
        scheduleFlush();
      }
    }
  }

  function toKebab(name) {
    return name.replace(/[A-Z]/g, (m) => `-${m.toLowerCase()}`);
  }

  function toCamel(name) {
    return name.replace(/-([a-z0-9])/g, (_, ch) => ch.toUpperCase());
  }

  function splitTopLevel(text, sep) {
    const parts = [];
    let depth = 0;
    let quote = null;
    let start = 0;
    for (let i = 0; i < text.length; i += 1) {
      const ch = text[i];
      if (quote) {
        if (ch === quote) quote = null;
      } else if (ch === '"' || ch === "'") {
        quote = ch;
      } else if (ch === "(" || ch === "[") {
        depth += 1;
      } else if (ch === ")" || ch === "]") {
        depth -= 1;
      } else if (depth === 0 && ch === sep) {
        parts.push(text.slice(start, i).trim());
        start = i + 1;
      }
    }
    parts.push(text.slice(start).trim());
    return parts.filter(Boolean);
  }

  function tokenizeComplex(selector) {
    const tokens = [];
    let cur = "";
    let depth = 0;
    let quote = null;
    const pushCur = () => {
      if (cur) { tokens.push(cur); cur = ""; }
    };
    for (let i = 0; i < selector.length; i += 1) {
      const ch = selector[i];
      if (quote) {
        cur += ch;
        if (ch === quote) quote = null;
        continue;
      }
      if (ch === '"' || ch === "'") {
        quote = ch;
        cur += ch;
      } else if (ch === "(" || ch === "[") {
        depth += 1;
        cur += ch;
      } else if (ch === ")" || ch === "]") {
        depth -= 1;
        cur += ch;
      } else if (depth === 0 && (ch === " " || ch === ">")) {
        pushCur();
        if (ch === ">") {
          tokens.push(">");
        } else if (tokens[tokens.length - 1] !== " "
                   && tokens[tokens.length - 1] !== ">") {
          tokens.push(" ");
        }
      } else {
        cur += ch;
      }
    }
    pushCur();
    while (tokens[tokens.length - 1] === " ") tokens.pop();
    const cleaned = [];
    for (let i = 0; i < tokens.length; i += 1) {
      if (tokens[i] === " " && (tokens[i - 1] === ">"
          || tokens[i + 1] === ">")) {
        continue;
      }
      cleaned.push(tokens[i]);
    }
    return cleaned;
  }

  function matchCompound(el, compound, scopeEl) {
    if (!el || el.nodeType !== 1) return false;
    let i = 0;
    while (i < compound.length) {
      const ch = compound[i];
      if (ch === "#") {
        const rest = compound.slice(i + 1).match(/^[A-Za-z0-9_-]+/)[0];
        if (el.id !== rest) return false;
        i += 1 + rest.length;
      } else if (ch === ".") {
        const rest = compound.slice(i + 1).match(/^[A-Za-z0-9_-]+/)[0];
        if (!el.classList.contains(rest)) return false;
        i += 1 + rest.length;
      } else if (ch === "[") {
        const end = compound.indexOf("]", i);
        const body = compound.slice(i + 1, end);
        const eq = body.indexOf("=");
        if (eq < 0) {
          if (!el.hasAttribute(body.trim())) return false;
        } else {
          const operator = body[eq - 1];
          const tokens = operator === "~";
          const prefix = operator === "^";
          const name = body.slice(0, tokens || prefix ? eq - 1 : eq).trim();
          let want = body.slice(eq + 1).trim();
          if ((want.startsWith('"') && want.endsWith('"'))
              || (want.startsWith("'") && want.endsWith("'"))) {
            want = want.slice(1, -1);
          }
          const value = el.getAttribute(name);
          if (tokens && !value?.split(/\s+/).includes(want)) return false;
          if (prefix && !value?.startsWith(want)) return false;
          if (!tokens && !prefix && value !== want) return false;
        }
        i = end + 1;
      } else if (ch === ":") {
        const rest = compound.slice(i + 1);
        if (rest.startsWith("scope")) {
          if (el !== scopeEl) return false;
          i += 6;
        } else if (rest.startsWith("checked")) {
          if (!(el.tagName === "OPTION" ? el.selected : el.checked)) {
            return false;
          }
          i += 8;
        } else if (rest.startsWith("disabled")) {
          if (!el.disabled) return false;
          i += 9;
        } else if (rest.startsWith("popover-open")) {
          if (!el.hasAttribute("popover") || !el._popoverOpen) return false;
          i += 13;
        } else if (rest.startsWith("not(") || rest.startsWith("is(")) {
          const isNot = rest.startsWith("not(");
          let depth = 0;
          let end = -1;
          for (let j = isNot ? 3 : 2; j < rest.length; j += 1) {
            if (rest[j] === "(") depth += 1;
            else if (rest[j] === ")") {
              depth -= 1;
              if (depth === 0) { end = j; break; }
            }
          }
          const inner = rest.slice(isNot ? 4 : 3, end);
          const matched = matchSelector(el, inner, scopeEl);
          if (isNot ? matched : !matched) return false;
          i += 1 + end + 1;
        } else {
          return false;
        }
      } else if (ch === "*") {
        i += 1;
      } else {
        const tag = compound.slice(i).match(/^[A-Za-z0-9_-]+/)[0];
        if (el.tagName !== tag.toUpperCase()) return false;
        i += tag.length;
      }
    }
    return true;
  }

  function matchComplex(el, tokens, idx, scopeEl) {
    if (!matchCompound(el, tokens[idx], scopeEl)) return false;
    if (idx === 0) return true;
    const comb = tokens[idx - 1];
    if (comb === ">") {
      return el.parentElement
        && matchComplex(el.parentElement, tokens, idx - 2, scopeEl);
    }
    for (let p = el.parentElement; p; p = p.parentElement) {
      if (matchComplex(p, tokens, idx - 2, scopeEl)) return true;
    }
    return false;
  }

  function matchSelector(el, selector, scopeEl = null) {
    if (!el || el.nodeType !== 1) return false;
    for (const part of splitTopLevel(selector, ",")) {
      const tokens = tokenizeComplex(part);
      if (tokens.length && matchComplex(el, tokens, tokens.length - 1,
                                        scopeEl)) {
        return true;
      }
    }
    return false;
  }

  class Event {
    constructor(type, init = {}) {
      this.type = type;
      this.bubbles = Boolean(init.bubbles);
      this.cancelable = Boolean(init.cancelable);
      this.defaultPrevented = false;
      this.target = null;
      this.currentTarget = null;
      this.eventPhase = 0;
      this._stopped = false;
      this._immediateStopped = false;
    }
    initEvent(type, bubbles, cancelable) {
      this.type = type;
      this.bubbles = bubbles;
      this.cancelable = cancelable;
    }
    preventDefault() {
      if (this.cancelable) this.defaultPrevented = true;
    }
    stopPropagation() { this._stopped = true; }
    stopImmediatePropagation() {
      this._stopped = true;
      this._immediateStopped = true;
    }
  }

  class CustomEvent extends Event {
    constructor(type, init = {}) {
      super(type, init);
      this.detail = init.detail !== undefined ? init.detail : null;
    }
  }

  class Node {
    constructor(nodeType, ownerDocument) {
      this.nodeType = nodeType;
      this.ownerDocument = ownerDocument;
      this.parentNode = null;
      this._children = [];
      this._listeners = new Map();
    }
    get parentElement() {
      return this.parentNode && this.parentNode.nodeType === 1
        ? this.parentNode : null;
    }
    get childNodes() { return [...this._children]; }
    get children() { return this._children.filter((c) => c.nodeType === 1); }
    get firstChild() { return this._children[0] || null; }
    get nextSibling() {
      if (!this.parentNode) return null;
      const list = this.parentNode._children;
      const idx = list.indexOf(this);
      return idx >= 0 && idx + 1 < list.length ? list[idx + 1] : null;
    }
    get previousElementSibling() {
      const siblings = this.parentElement?.children ?? [];
      return siblings[siblings.indexOf(this) - 1] ?? null;
    }
    get isConnected() {
      for (let n = this; n; n = n.parentNode) {
        if (n === this.ownerDocument) return true;
      }
      return false;
    }
    contains(other) {
      for (let n = other; n; n = n.parentNode) {
        if (n === this) return true;
      }
      return false;
    }
    querySelectorAll(selector) {
      const out = [];
      const walk = (node) => {
        for (const child of node.children) {
          if (matchSelector(child, selector, this)) out.push(child);
          walk(child);
        }
      };
      walk(this);
      return out;
    }
    querySelector(selector) {
      return this.querySelectorAll(selector)[0] || null;
    }
    _insertNode(node, ref = null) {
      if (node.parentNode) node.parentNode.removeChild(node);
      node.parentNode = this;
      if (ref && this._children.includes(ref)) {
        this._children.splice(this._children.indexOf(ref), 0, node);
      } else {
        this._children.push(node);
      }
      if (this.isConnected) {
        recordMutation(this, {
          type: "childList", target: this,
          addedNodes: [node], removedNodes: [],
        });
      }
      return node;
    }
    appendChild(node) { return this.insertBefore(node, null); }
    insertBefore(node, ref) {
      if (node.nodeType === 11) {
        for (const child of node.childNodes) this._insertNode(child, ref);
        return node;
      }
      return this._insertNode(node, ref);
    }
    removeChild(node) {
      const idx = this._children.indexOf(node);
      if (idx < 0) return node;
      const wasConnected = this.isConnected;
      this._children.splice(idx, 1);
      node.parentNode = null;
      if (wasConnected) {
        recordMutation(this, {
          type: "childList", target: this,
          addedNodes: [], removedNodes: [node],
        });
      }
      return node;
    }
    append(...nodes) {
      for (const n of nodes) {
        this.appendChild(typeof n === "string"
          ? new Text(n, this.ownerDocument) : n);
      }
    }
    prepend(...nodes) {
      const first = this._children[0] || null;
      for (const n of nodes) {
        this.insertBefore(typeof n === "string"
          ? new Text(n, this.ownerDocument) : n, first);
      }
    }
    remove() {
      if (this.parentNode) this.parentNode.removeChild(this);
    }
    replaceWith(...nodes) {
      const parent = this.parentNode;
      if (!parent) return;
      const ref = this.nextSibling;
      parent.removeChild(this);
      for (const n of nodes) {
        parent.insertBefore(typeof n === "string"
          ? new Text(n, this.ownerDocument) : n, ref);
      }
    }
    replaceChildren(...nodes) {
      for (const child of [...this._children]) this.removeChild(child);
      this.append(...nodes);
    }
    after(...nodes) {
      const parent = this.parentNode;
      if (!parent) return;
      const ref = this.nextSibling;
      for (const n of nodes) {
        parent.insertBefore(typeof n === "string"
          ? new Text(n, this.ownerDocument) : n, ref);
      }
    }
    addEventListener(type, fn, opts = false) {
      const capture = typeof opts === "boolean"
        ? opts : Boolean(opts && opts.capture);
      const once = typeof opts === "object" && Boolean(opts && opts.once);
      if (!this._listeners.has(type)) this._listeners.set(type, []);
      const list = this._listeners.get(type);
      if (!list.some((e) => e.fn === fn && e.capture === capture)) {
        list.push({ fn, capture, once });
      }
    }
    removeEventListener(type, fn, opts = false) {
      const capture = typeof opts === "boolean"
        ? opts : Boolean(opts && opts.capture);
      const list = this._listeners.get(type);
      if (!list) return;
      const idx = list.findIndex(
        (e) => e.fn === fn && e.capture === capture);
      if (idx >= 0) list.splice(idx, 1);
    }
    _invokeListeners(event, capturePhase) {
      const list = [...(this._listeners.get(event.type) || [])];
      for (const entry of list) {
        if (event._immediateStopped) break;
        if (entry.capture !== capturePhase) continue;
        if (entry.once) {
          this.removeEventListener(event.type, entry.fn, entry.capture);
        }
        if (typeof entry.fn === "function") {
          entry.fn.call(this, event);
        } else if (entry.fn && typeof entry.fn.handleEvent === "function") {
          entry.fn.handleEvent(event);
        }
      }
    }
    dispatchEvent(event) {
      event.target = this;
      const path = [];
      for (let n = this.parentNode; n; n = n.parentNode) path.push(n);
      if (this.ownerDocument && this.ownerDocument.defaultView) {
        path.push(this.ownerDocument.defaultView);
      }
      event.eventPhase = 1;
      for (let i = path.length - 1; i >= 0 && !event._stopped; i -= 1) {
        event.currentTarget = path[i];
        path[i]._invokeListeners(event, true);
      }
      if (!event._stopped) {
        event.eventPhase = 2;
        event.currentTarget = this;
        this._invokeListeners(event, true);
        if (!event._immediateStopped) this._invokeListeners(event, false);
      }
      if (event.bubbles && !event._stopped) {
        event.eventPhase = 3;
        for (let i = 0; i < path.length && !event._stopped; i += 1) {
          event.currentTarget = path[i];
          path[i]._invokeListeners(event, false);
        }
      }
      event.currentTarget = null;
      event.eventPhase = 0;
      return !event.defaultPrevented;
    }
    cloneNode(deep = false) {
      if (this.nodeType === 3) {
        return new Text(this.nodeValue, this.ownerDocument);
      }
      if (this.nodeType === 11) {
        const fragment = this.ownerDocument.createDocumentFragment();
        if (deep) {
          for (const ch of this.childNodes) {
            fragment.appendChild(ch.cloneNode(true));
          }
        }
        return fragment;
      }
      const copy = new HTMLElement(this.tagName, this.ownerDocument);
      for (const [k, v] of this._attrs) copy._attrs.set(k, v);
      copy._checked = this._checked;
      copy._selected = this._selected;
      copy.disabled = this.disabled;
      copy.hidden = this.hidden;
      if (deep) {
        for (const ch of this._children) copy.appendChild(ch.cloneNode(true));
      }
      return copy;
    }
  }
  Node.ELEMENT_NODE = 1;
  Node.TEXT_NODE = 3;
  Node.DOCUMENT_NODE = 9;

  class Text extends Node {
    constructor(data, ownerDocument) {
      super(3, ownerDocument);
      this.nodeValue = String(data);
    }
    get textContent() { return this.nodeValue; }
    set textContent(v) { this.nodeValue = String(v); }
  }

  class Element extends Node {
    constructor(tagName, ownerDocument) {
      super(1, ownerDocument);
      this.tagName = tagName.toUpperCase();
      this.localName = tagName.toLowerCase();
      this._attrs = new Map();
      this.style = {};
      this.tabIndex = -1;
      this._checked = false;
      this._selected = undefined;
      this._value = undefined;
      this.disabled = false;
      this._form = null;
      this.offsetWidth = 200;
      this.offsetHeight = 160;
      this._rect = { left: 20, top: 20, right: 80, bottom: 44 };
      this.scrollTop = 0;
      this.scrollLeft = 0;
      this.popoverHiddenCount = 0;
      this._popoverOpen = false;
      const el = this;
      this.classList = {
        contains(name) {
          return (el.getAttribute("class") || "").split(/\s+/)
            .filter(Boolean).includes(name);
        },
        add(...names) {
          const cur = (el.getAttribute("class") || "").split(/\s+/)
            .filter(Boolean);
          for (const n of names) {
            if (!cur.includes(n)) cur.push(n);
          }
          el.setAttribute("class", cur.join(" "));
        },
        remove(...names) {
          const cur = (el.getAttribute("class") || "").split(/\s+/)
            .filter((n) => n && !names.includes(n));
          el.setAttribute("class", cur.join(" "));
        },
        toggle(name, force) {
          const has = this.contains(name);
          const want = force === undefined ? !has : Boolean(force);
          if (want && !has) this.add(name);
          if (!want && has) this.remove(name);
          return want;
        },
      };
      this.dataset = new Proxy({}, {
        get(_, prop) {
          if (typeof prop !== "string") return undefined;
          const attr = `data-${toKebab(prop)}`;
          return el._attrs.has(attr) ? el._attrs.get(attr) : undefined;
        },
        set(_, prop, val) {
          el.setAttribute(`data-${toKebab(prop)}`, String(val));
          return true;
        },
        deleteProperty(_, prop) {
          el.removeAttribute(`data-${toKebab(prop)}`);
          return true;
        },
        has(_, prop) {
          return el._attrs.has(`data-${toKebab(prop)}`);
        },
        ownKeys() {
          return [...el._attrs.keys()]
            .filter((k) => k.startsWith("data-"))
            .map((k) => toCamel(k.slice(5)));
        },
        getOwnPropertyDescriptor(_, prop) {
          const attr = `data-${toKebab(prop)}`;
          if (!el._attrs.has(attr)) return undefined;
          return {
            enumerable: true, configurable: true,
            value: el._attrs.get(attr),
          };
        },
      });
    }
    get id() { return this.getAttribute("id") || ""; }
    set id(v) { this.setAttribute("id", String(v)); }
    get className() { return this.getAttribute("class") || ""; }
    set className(v) { this.setAttribute("class", String(v)); }
    get name() { return this.getAttribute("name") || ""; }
    set name(v) { this.setAttribute("name", String(v)); }
    get label() { return this.getAttribute("label") || ""; }
    set label(v) { this.setAttribute("label", String(v)); }
    get type() {
      if (this.hasAttribute("type")) return this.getAttribute("type");
      if (this.tagName === "SELECT") {
        return this.hasAttribute("multiple") ? "select-multiple" : "select-one";
      }
      if (this.tagName === "TEXTAREA") return "textarea";
      return "text";
    }
    set type(v) { this.setAttribute("type", String(v)); }
    get multiple() { return this.hasAttribute("multiple"); }
    set multiple(v) {
      if (v) this.setAttribute("multiple", "");
      else this.removeAttribute("multiple");
    }
    get inert() { return this.hasAttribute("inert"); }
    set inert(value) { this.toggleAttribute("inert", Boolean(value)); }
    get hidden() { return this.hasAttribute("hidden"); }
    set hidden(v) {
      if (v) this.setAttribute("hidden", "");
      else this.removeAttribute("hidden");
    }
    get readOnly() { return this.hasAttribute("readonly"); }
    set readOnly(v) {
      if (v) this.setAttribute("readonly", "");
      else this.removeAttribute("readonly");
    }
    get open() { return this.hasAttribute("open"); }
    set open(v) {
      if (v) this.setAttribute("open", "");
      else this.removeAttribute("open");
    }
    get checked() { return this._checked; }
    set checked(v) { this._checked = Boolean(v); }
    get selected() {
      return this._selected !== undefined
        ? this._selected : this.hasAttribute("selected");
    }
    set selected(v) { this._selected = Boolean(v); }
    get options() { return this.querySelectorAll("option"); }
    get selectedIndex() {
      return this.options.indexOf(this.selectedOptions[0]);
    }
    get selectedOptions() {
      if (this.tagName !== "SELECT") return [];
      const opts = this.options;
      const chosen = opts.filter((o) => o.selected);
      if (chosen.length) return chosen;
      return !this.multiple && opts[0] ? [opts[0]] : [];
    }
    get value() {
      if (this.tagName === "SELECT") {
        const chosen = this.selectedOptions[0];
        return chosen ? chosen.value : "";
      }
      if (this.tagName === "OPTION") {
        return this.hasAttribute("value")
          ? this.getAttribute("value") : this.textContent;
      }
      if (this._value !== undefined) return this._value;
      return this.getAttribute("value") || "";
    }
    set value(v) {
      const str = String(v);
      if (this.tagName === "SELECT") {
        for (const opt of this.options) {
          opt.selected = opt.value === str;
        }
        return;
      }
      if (this.tagName === "OPTION") {
        this.setAttribute("value", str);
        return;
      }
      this._value = str;
    }
    get form() {
      if (this._form) return this._form;
      if (this.hasAttribute("form")) {
        return this.ownerDocument.getElementById(this.getAttribute("form"));
      }
      return this.closest("form");
    }
    get elements() {
      if (this.tagName !== "FORM") return undefined;
      const controls = this.ownerDocument
        .querySelectorAll("input, select, textarea, button")
        .filter((control) => control.form === this);
      controls.namedItem = (name) => {
        const matches = controls.filter(
          (control) => control.name === name || control.id === name);
        if (matches.length < 2) return matches[0] || null;
        return Object.defineProperty(matches, "value", {
          get: () => matches.find((c) => c.type === "radio" && c.checked)
            ?.value || "",
        });
      };
      return controls;
    }
    get method() {
      return (this.getAttribute("method") || "get").toLowerCase();
    }
    get action() {
      return new URL(
        this.getAttribute("action") || "", this.ownerDocument._location.href
      ).href;
    }
    get href() {
      if (!this.hasAttribute("href")) return "";
      return new URL(
        this.getAttribute("href"), this.ownerDocument._location.href).href;
    }
    set href(v) { this.setAttribute("href", String(v)); }
    get tHead() {
      return this.children.find((c) => c.tagName === "THEAD") || null;
    }
    get tBodies() {
      return this.children.filter((c) => c.tagName === "TBODY");
    }
    get rows() {
      if (this.tagName === "TABLE") {
        const list = [];
        if (this.tHead) list.push(...this.tHead.rows);
        for (const tb of this.tBodies) list.push(...tb.rows);
        return list;
      }
      return this.children.filter((c) => c.tagName === "TR");
    }
    get cells() {
      return this.children.filter(
        (c) => c.tagName === "TH" || c.tagName === "TD");
    }
    get textContent() {
      return this._children.map((c) => c.textContent).join("");
    }
    set textContent(v) {
      for (const child of [...this._children]) this.removeChild(child);
      if (v !== "") this.appendChild(new Text(String(v), this.ownerDocument));
    }
    set innerHTML(html) {
      const target = this.content || this;
      target.replaceChildren();
      parseHTMLInto(html ?? "", this.ownerDocument, target);
    }
    insertAdjacentElement(position, element) {
      if (position !== "afterend") throw new Error(position);
      this.after(element);
      return element;
    }
    get attributes() {
      return [...this._attrs.entries()].map(([name, value]) => ({
        name, value,
      }));
    }
    getAttribute(name) {
      return this._attrs.has(name) ? this._attrs.get(name) : null;
    }
    hasAttribute(name) { return this._attrs.has(name); }
    toggleAttribute(name, force = !this.hasAttribute(name)) {
      if (force) this.setAttribute(name, "");
      else this.removeAttribute(name);
      return Boolean(force);
    }
    getAttributeNames() { return [...this._attrs.keys()]; }
    setAttribute(name, value) {
      const oldValue = this._attrs.has(name) ? this._attrs.get(name) : null;
      const next = String(value);
      this._attrs.set(name, next);
      if (name === "checked") this._checked = true;
      if (name === "disabled") this.disabled = true;
      if (this.isConnected && oldValue !== next) {
        recordMutation(this, {
          type: "attributes", target: this,
          attributeName: name, oldValue,
        });
      }
    }
    removeAttribute(name) {
      if (!this._attrs.has(name)) return;
      const oldValue = this._attrs.get(name);
      this._attrs.delete(name);
      if (name === "checked") this._checked = false;
      if (name === "disabled") this.disabled = false;
      if (this.isConnected) {
        recordMutation(this, {
          type: "attributes", target: this,
          attributeName: name, oldValue,
        });
      }
    }
    matches(selector) { return matchSelector(this, selector, this); }
    closest(selector) {
      for (let el = this; el; el = el.parentElement) {
        if (matchSelector(el, selector, this)) return el;
      }
      return null;
    }
    focus() { this.ownerDocument.activeElement = this; }
    showModal() { this.open = true; }
    close() {
      if (!this.open) return;
      this.open = false;
      this.dispatchEvent(new Event("close"));
    }
    showPopover() { this._popoverOpen = true; }
    hidePopover() {
      this.popoverHiddenCount += 1;
      this._popoverOpen = false;
    }
    getBoundingClientRect() { return { ...this._rect }; }
  }

  class HTMLElement extends Element {}

  class Document extends Node {
    constructor(locationObj) {
      super(9, null);
      this.ownerDocument = this;
      this._location = locationObj;
      this.defaultView = null;
      this.title = "";
      this.cookie = "";
      this.activeElement = null;
      this.documentElement = new HTMLElement("html", this);
      this.documentElement.clientWidth = 1000;
      this.documentElement.clientHeight = 800;
      this.head = new HTMLElement("head", this);
      this.body = new HTMLElement("body", this);
      this._children.push(this.documentElement);
      this.documentElement.parentNode = this;
      this.documentElement.appendChild(this.head);
      this.documentElement.appendChild(this.body);
      this.activeElement = this.body;
    }
    createElement(tag) {
      const element = new HTMLElement(tag, this);
      if (tag === "template") element.content = this.createDocumentFragment();
      return element;
    }
    createDocumentFragment() { return new Node(11, this); }
    createEvent() { return new Event(""); }
    importNode(node, deep = false) {
      return this.adoptNode(node.cloneNode(deep));
    }
    adoptNode(node) {
      if (node.parentNode) node.parentNode.removeChild(node);
      const fixDoc = (n) => {
        n.ownerDocument = this;
        for (const ch of n._children) fixDoc(ch);
      };
      fixDoc(node);
      return node;
    }
    querySelectorAll(selector) {
      return this.documentElement.querySelectorAll(selector);
    }
    querySelector(selector) {
      return this.documentElement.querySelector(selector);
    }
    getElementById(id) {
      const walk = (node) => {
        for (const child of node.children) {
          if (child.id === id) return child;
          const found = walk(child);
          if (found) return found;
        }
        return null;
      };
      return walk(this.documentElement);
    }
  }

  class MutationObserver {
    constructor(callback) {
      this._callback = callback;
      this._targets = [];
      this._queue = [];
    }
    observe(target, options = {}) {
      this._targets.push({ target, options });
      observers.add(this);
    }
    disconnect() {
      this._targets = [];
      this._queue = [];
      observers.delete(this);
    }
    takeRecords() { return this._queue.splice(0); }
    _matches(target, record) {
      return this._targets.some(({ target: root, options }) => {
        if (target !== root && !(options.subtree && root.contains(target))) {
          return false;
        }
        if (record.type === "childList") return Boolean(options.childList);
        if (record.type === "attributes") {
          if (!options.attributes) return false;
          if (options.attributeFilter
              && !options.attributeFilter.includes(record.attributeName)) {
            return false;
          }
          return true;
        }
        return false;
      });
    }
    _deliver() {
      const records = this.takeRecords();
      if (records.length) this._callback(records, this);
    }
  }

  const VOID = new Set([
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "source", "track", "wbr",
  ]);

  function decodeEntities(text) {
    return text
      .replace(/&amp;/g, "&")
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"')
      .replace(/&#39;/g, "'");
  }

  function parseHTMLInto(html, doc, container) {
    const stack = [container];
    const tokenRe = /<(\/?)([a-zA-Z0-9-]+)((?:"[^"]*"|'[^']*'|[^>"'])*)>|([^<]+)/g;
    let match;
    while ((match = tokenRe.exec(html)) !== null) {
      if (match[4] !== undefined) {
        stack[stack.length - 1].appendChild(
          new Text(decodeEntities(match[4]), doc));
        continue;
      }
      const closing = match[1] === "/";
      const tag = match[2].toLowerCase();
      const rawAttrs = match[3];
      if (closing) {
        for (let i = stack.length - 1; i > 0; i -= 1) {
          if ((stack[i].localName || stack[i].templateTag) === tag) {
            stack.length = i;
            break;
          }
        }
        continue;
      }
      const el = doc.createElement(tag);
      const attrRe =
        /([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
      let am;
      while ((am = attrRe.exec(rawAttrs)) !== null) {
        if (am[1] === "/") continue;
        const val = am[2] ?? am[3] ?? am[4] ?? "";
        el.setAttribute(am[1], decodeEntities(val));
      }
      stack[stack.length - 1].appendChild(el);
      if (!VOID.has(tag) && !rawAttrs.trim().endsWith("/")) {
        if (el.content) el.content.templateTag = tag;
        stack.push(el.content || el);
      }
    }
  }

  class DOMParser {
    parseFromString(html, _type) {
      const doc = new Document(locationObj);
      const titleMatch = /<title>([^<]*)<\/title>/i.exec(html);
      if (titleMatch) doc.title = decodeEntities(titleMatch[1]);
      const bodyMatch = /<body[^>]*>([\s\S]*)<\/body>/i.exec(html);
      parseHTMLInto(bodyMatch ? bodyMatch[1] : html, doc, doc.body);
      return doc;
    }
  }

  function morphNode(oldNode, newNode, beforeAttr) {
    for (const { name, value } of newNode.attributes) {
      if (oldNode.getAttribute(name) === value) continue;
      if (beforeAttr(oldNode, {attrName: name, newValue: value}) === false) {
        continue;
      }
      oldNode.setAttribute(name, value);
    }
    for (const { name } of oldNode.attributes) {
      if (!newNode.hasAttribute(name)) {
        if (beforeAttr(oldNode, {attrName: name, newValue: null}) === false) {
          continue;
        }
        oldNode.removeAttribute(name);
      }
    }
    const oldKids = [...oldNode.childNodes];
    const newKids = [...newNode.childNodes];
    const max = Math.max(oldKids.length, newKids.length);
    for (let i = 0; i < newKids.length; i += 1) {
      const next = newKids[i];
      const prev = oldKids[i];
      if (!prev) {
        oldNode.appendChild(oldNode.ownerDocument.adoptNode(
          next.cloneNode(true)));
      } else if (prev.nodeType === 3 && next.nodeType === 3) {
        prev.nodeValue = next.nodeValue;
      } else if (prev.nodeType === 1 && next.nodeType === 1
                 && prev.tagName === next.tagName
                 && (!prev.id || prev.id === next.id)) {
        morphNode(prev, next, beforeAttr);
      } else {
        const clone = oldNode.ownerDocument.adoptNode(next.cloneNode(true));
        prev.replaceWith(clone);
      }
    }
    for (let i = newKids.length; i < oldKids.length; i += 1) {
      oldKids[i].remove();
    }
    return oldNode;
  }

  const locationObj = {
    pathname: options.pathname || "/inventory/",
    origin: "http://testserver",
    search: options.search || "",
    hash: options.hash || "",
    reload() {},
    get href() {
      return `http://testserver${this.pathname}${this.search}${this.hash}`;
    },
  };
  const store = new Map(Object.entries(options.storage || {}));
  const localStorageObj = {
    getItem(k) { return store.has(k) ? store.get(k) : null; },
    setItem(k, v) { store.set(k, String(v)); },
    removeItem(k) { store.delete(k); },
  };
  const historyObj = {
    state: null,
    length: options.historyLength === undefined
      ? 1 : options.historyLength,
    backCalls: 0,
    back() { this.backCalls += 1; },
    replaceCalls: [],
    replaceState(state, title, url) {
      this.state = state;
      this.replaceCalls.push(url);
      if (url === undefined || url === null) return;
      const parsed = new URL(url, locationObj.href);
      locationObj.pathname = parsed.pathname;
      locationObj.search = parsed.search;
      locationObj.hash = parsed.hash;
    },
  };
  const doc = new Document(locationObj);
  doc.referrer = options.referrer || "";
  doc.documentElement.lang = options.lang || "de";
  if (options.bodyHtml) parseHTMLInto(options.bodyHtml, doc, doc.body);

  const htmxCalls = [];
  const morphCalls = [];
  const extensions = new Map();
  const htmxObj = {
    registerExtension(name, extension) {
      extensions.set(name, extension);
      extension.init?.({
        initSecurity() {},
        attributeValue(element, name) {
          const inherited = name + ":inherited";
          return element.getAttribute(name) ??
            element.closest(`[${inherited}]`)?.getAttribute(inherited);
        },
        morph(oldNode, fragment, inner) {
          if (fragment.nodeType !== 11 || inner !== false) {
            throw new Error("expected an outer morph with a fragment");
          }
          const next = fragment.children[0];
          morphCalls.push({oldId: oldNode.id, newId: next.id});
          const beforeAttr = (node, detail) => [...extensions.values()].every(
            (ext) => ext.htmx_before_morph_attr?.(node, detail) !== false);
          return morphNode(oldNode, next, beforeAttr);
        },
      });
    },
    process() {},
    trigger(el, name) { htmxCalls.push({ kind: "trigger", el, name }); },
    ajax(method, url, opts) {
      htmxCalls.push({ kind: "ajax", method, url, opts });
      return Promise.resolve();
    },
  };
  const cssObj = {
    supports: options.cssSupports || (() => false),
  };
  const win = new Node(0, doc);
  win.document = doc;
  win.Element = Element;
  win.HTMLElement = HTMLElement;
  win.Node = Node;
  win.Event = Event;
  win.CustomEvent = CustomEvent;
  win.MutationObserver = MutationObserver;
  win.DOMParser = DOMParser;
  win.htmx = htmxObj;
  win.localStorage = localStorageObj;
  win.location = locationObj;
  win.history = historyObj;
  win.innerHeight = options.innerHeight || 800;
  win.CSS = cssObj;
  win.matchMedia = () => ({ matches: Boolean(options.reducedMotion) });
  doc.defaultView = win;

  const context = {
    window: win,
    self: win,
    document: doc,
    Element,
    HTMLElement,
    Node,
    Event,
    CustomEvent,
    KeyboardEvent: class KeyboardEvent extends Event {},
    MouseEvent: class MouseEvent extends Event {},
    PointerEvent: class PointerEvent extends Event {},
    MutationObserver,
    DOMParser,
    CSS: cssObj,
    localStorage: localStorageObj,
    location: locationObj,
    history: historyObj,
    htmx: htmxObj,
    fetch: options.fetch || (() => Promise.reject(new Error("no fetch"))),
    URL,
    URLSearchParams,
    Set,
    Map,
    Intl,
    Promise,
    Error,
    console,
    setTimeout,
    clearTimeout,
    queueMicrotask,
    AbortController,
    FormData,
    requestAnimationFrame: (fn) => setTimeout(fn, 0),
    cancelAnimationFrame: (id) => clearTimeout(id),
  };
  context.globalThis = context;
  win.globalThis = context;
  vm.createContext(context);

  vm.runInContext(
    fs.readFileSync(process.argv[1], "utf8"), context,
    { filename: process.argv[1] });
  if (typeof options.beforeLabJs === "function") {
    options.beforeLabJs(context, win, doc);
  }
  const startedApps = [];
  const origStart = context.Stimulus.Application.start;
  context.Stimulus.Application.start = function (...args) {
    const app = origStart.apply(this, args);
    startedApps.push(app);
    return app;
  };
  vm.runInContext(
    fs.readFileSync(process.argv[2], "utf8"), context,
    { filename: process.argv[2] });

  function fire(target, type, init = {}) {
    const ev = new Event(type, { bubbles: true, cancelable: true, ...init });
    for (const [k, v] of Object.entries(init)) {
      if (!(k in ev)) ev[k] = v;
    }
    target.dispatchEvent(ev);
    return ev;
  }

  function fireCustom(target, type, detail = {}, init = {}) {
    const ev = new CustomEvent(type, {
      bubbles: true, cancelable: true, detail, ...init,
    });
    target.dispatchEvent(ev);
    return ev;
  }

  // Use htmx 4's context and event order while supplying the test DOM.
  function requestContext(sourceElement, target, method = "GET", action) {
    const controller = new AbortController();
    return {
      sourceElement, target, sourceEvent: {},
      status: "created",
      swap: sourceElement.getAttribute("hx-swap") ?? "innerHTML",
      request: {
        method, action: action ?? sourceElement.getAttribute(
          method === "GET" ? "hx-get" : "hx-post"),
        headers: {"HX-Request": "true"},
        body: new FormData(),
        signal: controller.signal, abort: controller.abort.bind(controller),
      },
    };
  }

  function requestEvent(type, ctx, extra = {}) {
    if (type === "htmx:before:request") ctx.status = "issuing";
    return fireCustom(ctx.sourceElement.isConnected ? ctx.sourceElement : doc,
                      type, {ctx, ...extra});
  }

  function settled(task) {
    fireCustom(task.target, "htmx:after:settle", {
      task, newContent: [...task.target.children], settleTasks: [],
    });
  }

  function swapped(ctx, target = ctx.target, apply = () => {}) {
    const task = {type: "main", target: ctx.target,
                  sourceElement: ctx.sourceElement,
                  swapSpec: {style: ctx.swap}};
    ctx.response = {status: 200};
    requestEvent("htmx:after:request", ctx);
    ctx.status = "response received";
    requestEvent("htmx:before:swap", ctx, {tasks: [task]});
    apply();
    task.target = target;
    settled(task);
    if (!ctx.sourceElement.isConnected) ctx.sourceElement = target;
    requestEvent("htmx:after:swap", ctx);
    requestEvent("htmx:finally:swap", ctx);
    ctx.status = "swapped";
    requestEvent("htmx:finally:request", ctx);
  }

  function failed(ctx, status, failure = "network") {
    if (status) {
      ctx.response = {status};
      requestEvent("htmx:after:request", ctx);
      requestEvent("htmx:response:error", ctx);
      noSwap(ctx);
    } else {
      const error = new Error(failure);
      if (failure === "timeout") {
        error.name = "AbortError";
        ctx.request.abort("timeout");
      } else {
        error.name = "TypeError";
      }
      ctx.status = "error: " + error;
      requestEvent("htmx:error", ctx, {error});
    }
    requestEvent("htmx:finally:request", ctx);
  }

  function noSwap(ctx) {
    ctx.status = "response received";
    ctx.swap = "none";
    const task = {type: "main", target: ctx.target,
                  sourceElement: ctx.sourceElement,
                  swapSpec: {style: "none"}};
    requestEvent("htmx:before:swap", ctx, {tasks: [task]});
    requestEvent("htmx:after:swap", ctx);
    requestEvent("htmx:finally:swap", ctx);
    ctx.status = "swapped";
  }

  function saved(ctx, detail = {}) {
    ctx.response = {status: 204};
    ctx.hx = {trigger: JSON.stringify({"lab-saved": detail})};
    requestEvent("htmx:after:request", ctx);
    noSwap(ctx);
    fireCustom(ctx.sourceElement, "lab-saved", detail);
    requestEvent("htmx:finally:request", ctx);
  }

  const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

  return {
    context, doc, win, startedApps, htmxCalls, morphCalls,
    historyObj, locationObj, localStorageObj, fire, fireCustom, flush,
    requestContext, requestEvent, settled, swapped, failed, saved,
  };
}
"""


def run_node_test(body: str) -> dict:
    """Execute a Node vm test script with DOM_HARNESS and return JSON."""
    script = (
        f"{DOM_HARNESS}\n(async () => {{\n{body}\n}})().catch((e) => {{\n"
        "  console.error(e && e.stack ? e.stack : e);\n"
        "  process.exit(1);\n});\n"
    )
    done = subprocess.run(
        [NODE, "-e", script, str(STIMULUS_JS), str(LAB_JS),
         str(TOM_SELECT_JS)],
        capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# A category list's page in the details view: an outer split of the
# substances and the pane of the selected substance `a`, which holds an
# inner split of its lots and the details of the selected lot `2`. The
# page names both selections in its address and its filter form.
NESTED_HTML = r"""
    <p id="list-summary"><a id="reset-link"
       href="/inventory/intermediates/?selected=a&lot=2"
       hx-get="/inventory/intermediates/?selected=a&lot=2">Reset</a></p>
    <form id="filters" class="lab-filters"
          hx-get="/inventory/intermediates/">
      <span id="filter-selected">
        <input type="hidden" name="selected" value="a">
        <input type="hidden" name="lot" value="2">
      </span>
    </form>
    <div id="view-bar">
      <input type="radio" id="view-table" name="view" value="table">
      <input type="radio" id="view-details" name="view" value="details"
             data-major="first" checked>
      <input type="radio" id="view-details-wide" name="view"
             value="details" data-major="second">
      <a id="outside-link" href="/inventory/batches/new/"
         data-dialog>New batch</a>
    </div>
    <div id="outer" class="split split--outer split--rows"
         data-major="first" data-controller="master-detail"
         data-view="details" data-cookie="intermediate-list-view"
         data-split-cookie="intermediate-list-split"
         data-master-detail-level-value="outer"
         data-master-detail-rows-value="item-rows"
         data-master-detail-pane-value="item-detail"
         data-master-detail-param-value="selected">
      <div class="split__pane">
        <div class="table-scroll table-sticky">
          <table class="main-table">
            <thead id="item-head"><tr><th><a id="sort-link"
              href="/inventory/intermediates/?sort=amount&selected=a&lot=2"
              hx-get="/inventory/intermediates/?sort=amount&selected=a&lot=2"
              >Amount</a></th></tr></thead>
            <tbody id="item-rows" data-refresh>
              <tr id="o1" data-item="a" aria-current="true"
                  hx-get="/inventory/intermediates/a/"><td id="oc1">A</td>
              </tr>
              <tr id="o2" data-item="b"
                  hx-get="/inventory/intermediates/b/"><td id="oc2">B</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="split__pane">
        <aside id="item-detail" data-item="a" data-refresh>
          <header class="pane-head">
            <h2 id="item-detail-title">A</h2>
            <button type="button" popovertarget="item-actions">Actions
            </button>
            <div id="item-actions" popover><a id="item-edit"
              href="/inventory/batches/new/?substance=a"
              data-dialog>New batch</a></div>
          </header>
          <div id="inner" class="split split--columns" data-major="first"
               data-controller="master-detail"
               data-master-detail-level-value="inner"
               data-master-detail-rows-value="lot-rows"
               data-master-detail-pane-value="lot-detail"
               data-master-detail-param-value="lot">
            <div class="split__pane">
              <table id="category-lots" class="main-table">
                <thead><tr><th>Vessel</th></tr></thead>
                <tbody id="lot-rows">
                  <tr id="l1" data-item="1"
                      hx-get="/inventory/intermediates/a/lots/1/">
                    <td id="lc1">1</td></tr>
                  <tr id="l2" data-item="2" aria-current="true"
                      hx-get="/inventory/intermediates/a/lots/2/">
                    <td id="lc2">2</td></tr>
                  <tr id="l3" data-item="3"
                      hx-get="/inventory/intermediates/a/lots/3/">
                    <td id="lc3">3</td></tr>
                </tbody>
              </table>
            </div>
            <div class="split__pane">
              <aside id="lot-detail" data-item="2">
                <header class="pane-head">
                  <h2 id="lot-detail-title">#2</h2>
                  <button type="button" popovertarget="lot-actions">Actions
                  </button>
                  <div id="lot-actions" popover><a id="lot-edit"
                    href="/inventory/vessels/2/edit/"
                    data-dialog>Edit</a></div>
                </header>
              </aside>
            </div>
          </div>
        </aside>
      </div>
    </div>
    <dialog id="lab-dialog" class="lab-dialog" data-controller="dialog">
      <div id="lab-dialog-body"></div>
      <button type="button" class="lab-dialog-close">Close</button>
    </dialog>
"""

# The same page after a booking: the lot `2` is gone, the pane names the
# lot `1`, and no row is marked, so that the script has to mark them.
NESTED_AFTER_SAVE = (
    "<!DOCTYPE html><html><head><title>Updated</title></head><body>"
    '<main id="main">' + NESTED_HTML
    .replace('<tr id="o1" data-item="a" aria-current="true"',
             '<tr id="o1" data-item="a"')
    .replace('<tr id="l2" data-item="2" aria-current="true"',
             '<tr id="l2" data-item="2"')
    .replace('<aside id="lot-detail" data-item="2">',
             '<aside id="lot-detail" data-item="1">')
    + "</main></body></html>")

# Swaps in the pane of the substance `b`, whose first lot is `11`.
NEXT_ITEM_PANE = r"""
const nextItemPane = () => {
  const parsed = new h.context.DOMParser().parseFromString(`
    <aside id="item-detail" data-item="b" data-refresh>
      <div id="inner" class="split split--columns" data-major="first"
           data-controller="master-detail"
           data-master-detail-level-value="inner"
           data-master-detail-rows-value="lot-rows"
           data-master-detail-pane-value="lot-detail"
           data-master-detail-param-value="lot">
        <div class="split__pane">
          <table id="category-lots" class="main-table"><tbody id="lot-rows">
            <tr id="m11" data-item="11"
                hx-get="/inventory/intermediates/b/lots/11/">
              <td>11</td></tr>
          </tbody></table>
        </div>
        <div class="split__pane">
          <aside id="lot-detail" data-item="11"></aside>
        </div>
      </div>
    </aside>`, "text/html");
  return h.doc.adoptNode(parsed.body.children[0]);
};
"""


def nested_script(body: str, **options: str) -> str:
    """The Node script BODY on a harness holding ``NESTED_HTML``, with
    helpers: ``triggers()``, ``clicked(id)``, ``fields()``, ``flow(row,
    pane)`` and ``nextItemPane()``."""
    setup = (
        "const fetched = [];\n"
        "const h = createHarness({\n"
        '  pathname: "/inventory/intermediates/",\n'
        '  search: "?selected=a&lot=2",\n'
        "  fetch: async (url) => {\n"
        "    fetched.push(String(url));\n"
        "    return { ok: true, status: 200, redirected: false,\n"
        "             async text() { return REFRESHED; } };\n"
        "  },\n"
        "  bodyHtml: `__NESTED__`,\n"
        "});\n"
        "await h.flush();\n"
        "const REFRESHED = `__AFTER__`;\n")
    helpers = r"""
const triggers = () => h.htmxCalls.filter((c) => c.kind === "trigger");
// The ids of the rows that one click on ID makes htmx trigger.
const clicked = (id) => {
  const before = triggers().length;
  h.fire(h.doc.getElementById(id), "click", { button: 0 });
  return triggers().slice(before).map((c) => c.el.id);
};
const stepped = (id, key) => {
  const before = triggers().length;
  h.fire(h.doc.getElementById(id), "keydown", { key });
  return triggers().slice(before).map((c) => c.el.id);
};
const field = (name) => {
  const found = h.doc.querySelector(`#filter-selected input[name=${name}]`);
  return found ? found.value : null;
};
const search = () => new URLSearchParams(h.locationObj.search);
// What htmx does once the row ROW has asked for PANE: the request, the
// swap of the pane and the end of the request.
const flow = (row, pane, old) => {
  const ctx = h.requestContext(row, old);
  ctx.swap = "outerHTML";
  h.requestEvent("htmx:before:request", ctx);
  h.swapped(ctx, pane, () => old.replaceWith(pane));
};
const paneLike = (id, item) => {
  const found = h.doc.createElement("aside");
  found.id = id;
  found.setAttribute("data-item", item);
  return found;
};
"""
    after = NESTED_AFTER_SAVE.replace("`", "")
    return (setup.replace("__NESTED__", NESTED_HTML)
            .replace("__AFTER__", after)
            + helpers + NEXT_ITEM_PANE + body)


class VendoredStimulusTests(SimpleTestCase):
    """Static and CSP compliance checks for vendored Stimulus."""

    def test_vendored_stimulus_and_license_exist(self) -> None:
        self.assertTrue(STIMULUS_JS.is_file(), f"missing {STIMULUS_JS}")
        self.assertTrue(STIMULUS_LICENSE.is_file(),
                        f"missing {STIMULUS_LICENSE}")

    def test_vendored_stimulus_contains_no_eval_or_function_calls(
            self) -> None:
        source = STIMULUS_JS.read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"\beval\s*\(|\bnew\s+Function\b|\bFunction\s*\(",
                      source))

    @skipUnless(NODE, "node is not installed")
    def test_vendored_stimulus_loads_with_code_generation_disabled(
            self) -> None:
        runner = (
            'const fs = require("fs");\n'
            'const vm = require("vm");\n'
            'const ctx = { window: {}, document: {}, Element: class {} };\n'
            'ctx.window = ctx;\n'
            'ctx.self = ctx;\n'
            'ctx.globalThis = ctx;\n'
            'vm.createContext(ctx, { codeGeneration: { strings: false } });\n'
            'vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx,\n'
            '                { filename: process.argv[1] });\n'
            'const s = ctx.Stimulus;\n'
            'process.stdout.write(JSON.stringify({\n'
            '  hasApp: typeof (s && s.Application) === "function",\n'
            '  hasCtrl: typeof (s && s.Controller) === "function",\n'
            '  hasSchema: Boolean(s && s.defaultSchema),\n'
            '}));\n'
        )
        done = subprocess.run(
            [NODE, "-e", runner, str(STIMULUS_JS)],
            capture_output=True, text=True, check=True)
        self.assertEqual(
            json.loads(done.stdout),
            {"hasApp": True, "hasCtrl": True, "hasSchema": True})


class AnchorPositioningCSSTests(SimpleTestCase):
    """CSS Anchor Positioning rules in lab.css."""

    def test_anchor_positioning_rules_present(self) -> None:
        css = LAB_CSS.read_text(encoding="utf-8")
        supports = re.search(
            r"@supports\s*\(anchor-name:\s*--a\)\s+and\s+"
            r"\(position-anchor:\s*--a\)\s+and\s+"
            r"\(top:\s*anchor\(bottom\)\)\s+and\s+"
            r"\(position-try-fallbacks:\s*flip-block\)",
            css)
        self.assertIsNotNone(supports, "missing @supports anchor check")
        self.assertRegex(
            css,
            r"@position-try\s+--popover-below-inset\s*\{[^}]*left:\s*16px")
        self.assertRegex(
            css,
            r"@position-try\s+--popover-above-inset\s*\{[^}]*left:\s*16px")
        self.assertRegex(
            css,
            r"@position-try\s+--popover-fit\s*\{[^}]*"
            r"bottom:\s*16px[^}]*left:\s*16px")
        self.assertRegex(
            css,
            r"position-try-fallbacks:[^;]*flip-block[^;]*"
            r"--popover-below-inset[^;]*--popover-above-inset[^;]*"
            r"--popover-fit")
        for removed_id in ("#stock-menu", "#item-actions", "#lot-actions",
                           "#procedure-actions", "#details-edit-menu"):
            with self.subTest(removed=removed_id):
                self.assertNotRegex(
                    css,
                    rf"{re.escape(removed_id)}[^{{]*\{{[^}}]*"
                    r"position-anchor:")
        self.assertFalse("more-filters" in css,
                         "lab.css still names the popover more-filters")


@skipUnless(NODE, "node is not installed")
class StimulusControllerTests(SimpleTestCase):
    """Unit and lifecycle checks for Stimulus controllers in lab.js."""

    def test_custom_schema_and_all_controllers_registered(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <div id="probe-lab" data-controller="probe"
         data-lab-action="click->probe#hit"></div>
    <div id="probe-std" data-controller="probe"
         data-action="click->probe#hit"></div>
  `,
});
await h.flush();
const app = h.startedApps[0];
const registered = [...app.router.modulesByIdentifier.keys()].sort();
const hits = [];
app.register("probe", class extends h.context.Stimulus.Controller {
  hit() { hits.push(this.element.id); }
});
await h.flush();
h.fire(h.doc.getElementById("probe-std"), "click", { button: 0 });
h.fire(h.doc.getElementById("probe-lab"), "click", { button: 0 });
process.stdout.write(JSON.stringify({
  started: h.startedApps.length,
  actionAttribute: app.schema.actionAttribute,
  registered,
  hits,
}));
""")
        self.assertEqual(result["started"], 1)
        self.assertEqual(result["actionAttribute"], "data-lab-action")
        self.assertEqual(result["registered"], sorted(EXPECTED_CONTROLLERS))
        self.assertEqual(result["hits"], ["probe-lab"])

    def test_suggested_number_unlock_and_source_switches(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <form>
      <input type="radio" name="source" value="made" checked>
      <input type="radio" name="source" value="bought">
      <div data-controller="suggested-number"
           data-suggested-number-source-value="source"
           data-suggested-number-clear-when-value="bought">
        <input name="number" value="KL0001" readonly
               data-suggested-number-target="input">
        <button type="button" data-lab-action="suggested-number#unlock"
                data-suggested-number-target="button">Ändern</button>
      </div>
    </form>
  `,
});
await h.flush();
const sources = h.doc.querySelectorAll('input[name="source"]');
const number = h.doc.querySelector('input[name="number"]');
const button = h.doc.querySelector('[data-suggested-number-target="button"]');
const state = () => ({
  value: number.value, locked: number.readOnly, hidden: button.hidden,
});
const changeSource = (value) => {
  for (const radio of sources) radio.checked = radio.value === value;
  h.fire(sources.find((radio) => radio.checked), "change");
  return state();
};

const initial = state();
const bought = changeSource("bought");
const restored = changeSource("made");

let selections = 0;
number.select = () => { selections += 1; };
button.focus();
h.fire(button, "click", {button: 0});
const unlocked = {
  ...state(), focused: h.doc.activeElement === number, selections,
};
number.value = "Eigene Nummer";
h.fire(number, "input");
const editedBought = changeSource("bought");
const editedMade = changeSource("made");
process.stdout.write(JSON.stringify({
  initial, bought, restored, unlocked, editedBought, editedMade,
}));
""")
        suggested = {"value": "KL0001", "locked": True, "hidden": False}
        edited = {"value": "Eigene Nummer", "locked": False, "hidden": True}
        self.assertEqual(result, {
            "initial": suggested,
            "bought": {"value": "", "locked": True, "hidden": True},
            "restored": suggested,
            "unlocked": {"value": "KL0001", "locked": False, "hidden": True,
                         "focused": True, "selections": 1},
            "editedBought": edited,
            "editedMade": edited,
        })

    def test_removing_the_last_index_restores_a_plain_add_row_button(
            self) -> None:
        result = run_node_test(r"""
const h = createHarness({bodyHtml: `
  <form data-controller="delivery-rows"
        data-delivery-rows-add-label-value="Add row">
    <div data-delivery-rows-target="bar"></div>
    <table><tbody data-delivery-rows-target="body">
      <tr data-row-index="0"><td><select name="item_0"></select></td></tr>
      <tr data-row-index="999"><td class="note-line-actions">
        <button type="button" class="note-line-remove"
                data-lab-action="delivery-rows#remove">Remove row</button>
      </td></tr>
    </tbody></table>
  </form>
`});
await h.flush();
const form = h.doc.querySelector("form");
const hadAdd = Boolean(form.querySelector(".note-lines-add"));
h.fire(form.querySelector(".note-line-remove"), "click", { button: 0 });
const button = form.querySelector(".note-lines-add");
const remaining = form.querySelectorAll("tbody tr").length;
// Disconnect before the scheduled preview runs.
form.remove();
process.stdout.write(JSON.stringify({
  hadAdd,
  remaining,
  button: button && {
    type: button.type,
    name: button.getAttribute("name"),
    value: button.value,
    formnovalidate: button.hasAttribute("formnovalidate"),
    action: button.getAttribute("data-lab-action"),
  },
}));
""")
        self.assertFalse(result["hadAdd"])
        self.assertEqual(result["remaining"], 1)
        self.assertEqual(result["button"], {
            "type": "button", "name": None, "value": "",
            "formnovalidate": False, "action": "delivery-rows#add",
        })

    def test_popover_anchor_native_vs_fallback(self) -> None:
        body_html = r"""
<button type="button" id="btn" popovertarget="stock-menu">Stock</button>
<div id="stock-menu" class="lab-popup" popover
     data-controller="popover-anchor"></div>
"""
        native = run_node_test(
            f"const h = createHarness({{\n"
            f"  bodyHtml: `{body_html}`,\n"
            f"  cssSupports: () => true,\n"
            f"}});\n"
            r"""
await h.flush();
const pop = h.doc.getElementById("stock-menu");
h.fire(pop, "toggle", { newState: "open", bubbles: false });
process.stdout.write(JSON.stringify({
  placed: pop.hasAttribute("data-placed"),
  left: pop.style.left || null,
  top: pop.style.top || null,
}));
""")
        self.assertEqual(
            native, {"placed": False, "left": None, "top": None})

        for mode in ("all-false", "partial-true"):
            with self.subTest(mode=mode):
                supports_fn = (
                    "() => false" if mode == "all-false"
                    else '(p, v) => !(p === "position-try-fallbacks" '
                         '&& v === "flip-block")'
                )
                fallback = run_node_test(
                    f"const h = createHarness({{\n"
                    f"  bodyHtml: `{body_html}`,\n"
                    f"  innerHeight: 300,\n"
                    f"  cssSupports: {supports_fn},\n"
                    f"}});\n"
                    r"""
await h.flush();
const btn = h.doc.getElementById("btn");
btn._rect = { left: 100, top: 150, right: 160, bottom: 174 };
const pop = h.doc.getElementById("stock-menu");
pop.offsetWidth = 200;
pop.offsetHeight = 200;
h.fire(pop, "toggle", { newState: "open", bubbles: false });
const openPos = {
  placed: pop.getAttribute("data-placed"),
  left: pop.style.left,
  top: pop.style.top,
};
btn._rect = { left: 120, top: 20, right: 180, bottom: 44 };
h.fire(h.win, "resize");
const resizedTop = pop.style.top;
h.fire(pop, "toggle", { newState: "closed", bubbles: false });
btn._rect = { left: 120, top: 80, right: 180, bottom: 104 };
h.fire(h.win, "resize");
process.stdout.write(JSON.stringify({
  openPos, resizedTop, afterCloseTop: pop.style.top,
}));
""")
                self.assertEqual(
                    fallback["openPos"],
                    {"placed": "", "left": "100px", "top": "84px"})
                self.assertEqual(fallback["resizedTop"], "52px")
                self.assertEqual(fallback["afterCloseTop"], "52px")

    def test_master_detail_htmx_timing_abort_swap_and_reconnect(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  pathname: "/inventory/end-products/",
  search: "?selected=1",
  bodyHtml: `
    <p id="list-summary"><a id="reset-link"
       href="/inventory/end-products/?selected=1"
       hx-get="/inventory/end-products/?selected=1">Reset</a></p>
    <div id="stock-entries"><a id="stock-link"
       href="/inventory/end-products/?stock=low&selected=1"
       hx-get="/inventory/end-products/?stock=low&selected=1">Low</a></div>
    <form id="filters" class="lab-filters"
          hx-get="/inventory/end-products/">
      <span id="filter-selected">
        <input type="hidden" name="selected" value="1">
      </span>
    </form>
    <div id="view-bar">
      <input type="radio" id="view-table" name="view" value="table" checked>
      <input type="radio" id="view-details" name="view" value="details">
      <button type="button" id="stray-btn"
              popovertarget="columns-menu">Columns</button>
    </div>
    <div id="layout" class="split split--outer split--rows"
         data-major="first" data-controller="master-detail"
         data-view="table" data-cookie="item-list-view"
         data-split-cookie="item-list-split"
         data-master-detail-level-value="outer"
         data-master-detail-rows-value="item-rows"
         data-master-detail-pane-value="item-detail"
         data-master-detail-param-value="selected">
      <div class="split__pane">
      <div class="table-scroll">
        <table class="main-table">
          <thead><tr><th><a id="sort-link"
            href="/inventory/end-products/?sort=name&selected=1"
            hx-get="/inventory/end-products/?sort=name&selected=1">Name</a>
          </th></tr></thead>
          <tbody id="item-rows">
            <tr id="row-1" data-item="1" aria-current="true"
                hx-get="/inventory/items/1/detail/"><td>Item 1</td></tr>
            <tr id="row-2" data-item="2"
                hx-get="/inventory/items/2/detail/"><td>Item 2</td></tr>
          </tbody>
        </table>
      </div>
      </div>
      <div class="split__pane">
      <aside id="item-detail" data-item="1">Detail 1</aside>
      </div>
    </div>
  `,
});
await h.flush();
const layout = h.doc.getElementById("layout");
const row1 = h.doc.getElementById("row-1");
const row2 = h.doc.getElementById("row-2");
const detail = h.doc.getElementById("item-detail");
const selInput = () => h.doc.querySelector(
  "#filter-selected input[name=selected]");
let pick = h.requestContext(row2, detail);
pick.swap = "outerHTML";

// 1. Click row 2 -> triggers item-select; before:request makes pane inert
// without mutating mark, URL, hidden input, or OWN_LINKS while pending.
h.fire(row2, "click", { button: 0 });
h.requestEvent("htmx:before:request", pick);
const whilePending = {
  triggers: h.htmxCalls.filter((c) => c.kind === "trigger").length,
  inert: detail.inert,
  row1Current: row1.getAttribute("aria-current"),
  row2Current: row2.getAttribute("aria-current"),
  search: h.locationObj.search,
  hiddenVal: selInput().value,
  sortHref: h.doc.getElementById("sort-link").getAttribute("href"),
};

// 2. A replacement abort goes straight to finally:request.
pick.request.abort();
h.requestEvent("htmx:finally:request", pick);
const afterAbort = {
  inert: detail.inert,
  row1Current: row1.getAttribute("aria-current"),
  row2Current: row2.getAttribute("aria-current"),
  search: h.locationObj.search,
  hiddenVal: selInput().value,
  sortHref: h.doc.getElementById("sort-link").getAttribute("href"),
};

// 2b. A replaced row request ends after its replacement started: the
// pane stays inert until the replacement ends.
const first = h.requestContext(row1, detail);
const second = h.requestContext(row2, detail);
h.requestEvent("htmx:before:request", first);
h.requestEvent("htmx:before:request", second);
h.requestEvent("htmx:finally:request", first);
const afterReplaced = detail.inert;
h.requestEvent("htmx:finally:request", second);
const afterReplacement = detail.inert;

// 3. Successful swap with updated #item-detail[data-item="2"].
pick = h.requestContext(row2, detail);
pick.swap = "outerHTML";
h.fire(row2, "click", { button: 0 });
h.requestEvent("htmx:before:request", pick);
const nextDetail = h.doc.createElement("aside");
nextDetail.id = "item-detail";
nextDetail.setAttribute("data-item", "2");
h.swapped(pick, nextDetail, () => detail.replaceWith(nextDetail));
const afterSuccess = {
  inert: nextDetail.inert,
  row1Current: row1.getAttribute("aria-current"),
  row2Current: row2.getAttribute("aria-current"),
  search: h.locationObj.search,
  hiddenVal: selInput().value,
  sortHref: h.doc.getElementById("sort-link").getAttribute("href"),
  sortHxGet: h.doc.getElementById("sort-link").getAttribute("hx-get"),
  stockHref: h.doc.getElementById("stock-link").getAttribute("href"),
  resetHxGet: h.doc.getElementById("reset-link").getAttribute("hx-get"),
};

// 4. Disconnect and reconnect: outside radio change + click handled once.
const detailsRadio = h.doc.getElementById("view-details");
const tableRadio = h.doc.getElementById("view-table");
layout.remove();
await h.flush();
tableRadio.checked = false;
detailsRadio.checked = true;
h.fire(detailsRadio, "change");
const viewWhileDisconnected = layout.getAttribute("data-view");
h.fire(row1, "click", { button: 0 });
const triggersWhileDisconnected = h.htmxCalls.length;

h.doc.body.appendChild(layout);
await h.flush();
let viewTransitions = 0;
const origSetAttr = layout.setAttribute.bind(layout);
layout.setAttribute = function (k, v) {
  if (k === "data-view") viewTransitions += 1;
  return origSetAttr(k, v);
};
detailsRadio.checked = false;
tableRadio.checked = true;
h.fire(tableRadio, "change");
const beforeReconnectClick = h.htmxCalls.length;
h.fire(row1, "click", { button: 0 });
const reconnected = {
  viewAfterReconnect: layout.getAttribute("data-view"),
  viewTransitions,
  triggersAddedOnReconnectClick: h.htmxCalls.length - beforeReconnectClick,
};

// 5. A button of a menu that is no longer here stays as it is.
const strayButton = h.doc.getElementById("stray-btn");
tableRadio.checked = false;
detailsRadio.checked = true;
h.fire(detailsRadio, "change");
const strayDisabledInDetails = strayButton.disabled;

process.stdout.write(JSON.stringify({
  whilePending, afterAbort, afterSuccess, afterReplaced, afterReplacement,
  viewWhileDisconnected, triggersWhileDisconnected,
  ...reconnected, strayDisabledInDetails,
}));
""")
        self.assertEqual(result["whilePending"], {
            "triggers": 1,
            "inert": True,
            "row1Current": "true",
            "row2Current": None,
            "search": "?selected=1",
            "hiddenVal": "1",
            "sortHref": "/inventory/end-products/?sort=name&selected=1",
        })
        # A replaced request does not free the pane its replacement holds.
        self.assertTrue(result["afterReplaced"])
        self.assertFalse(result["afterReplacement"])
        self.assertEqual(result["afterAbort"], {
            "inert": False,
            "row1Current": "true",
            "row2Current": None,
            "search": "?selected=1",
            "hiddenVal": "1",
            "sortHref": "/inventory/end-products/?sort=name&selected=1",
        })
        self.assertEqual(result["afterSuccess"], {
            "inert": False,
            "row1Current": None,
            "row2Current": "true",
            "search": "?selected=2",
            "hiddenVal": "2",
            "sortHref": "/inventory/end-products/?sort=name&selected=2",
            "sortHxGet": "/inventory/end-products/?sort=name&selected=2",
            "stockHref": "/inventory/end-products/?stock=low&selected=2",
            "resetHxGet": "/inventory/end-products/?selected=2",
        })
        self.assertEqual(result["viewWhileDisconnected"], "table")
        self.assertEqual(result["triggersWhileDisconnected"], 2)
        self.assertEqual(result["viewAfterReconnect"], "table")
        self.assertEqual(result["viewTransitions"], 1)
        self.assertEqual(result["triggersAddedOnReconnectClick"], 1)
        self.assertIs(result["strayDisabledInDetails"], False)

    def test_master_detail_selects_the_rows_of_its_own_tbody(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  pathname: "/orders/",
  bodyHtml: `
    <div id="layout" class="split split--outer split--rows"
         data-major="first" data-controller="master-detail"
         data-view="details" data-cookie="order-list-view"
         data-split-cookie="order-list-split"
         data-master-detail-level-value="outer"
         data-master-detail-rows-value="item-rows"
         data-master-detail-pane-value="item-detail"
         data-master-detail-param-value="selected">
      <div class="split__pane">
      <div class="table-scroll">
        <table class="main-table" id="main">
          <thead><tr><th><a id="sort-link"
            href="/orders/?sort=number&selected=P-1"
            hx-get="/orders/?sort=number&selected=P-1">No.</a>
          </th></tr></thead>
          <tbody id="item-rows">
            <tr id="r1" data-item="P-1" aria-current="true"
                hx-get="/orders/P-1/detail/">
              <td id="c1">One</td></tr>
            <tr id="r2" data-item="P-2" hx-get="/orders/P-2/detail/">
              <td id="c2">Two</td>
              <td><a id="l2" href="/orders/P-2/">link</a></td>
              <td><button id="b2" type="button">button</button></td>
              <td><label id="lab2">label</label></td>
              <td><input id="i2" type="checkbox"></td>
              <td><select id="s2"></select></td>
              <td><textarea id="t2"></textarea></td></tr>
            <tr id="r3" data-item="P-3" hx-get="/orders/P-3/detail/">
              <td id="c3">Three</td></tr>
          </tbody>
        </table>
        <table class="item-table">
          <tbody>
            <tr id="old" data-item="X-1" hx-get="/inventory/x/">
              <td id="oldc">Old</td></tr>
          </tbody>
        </table>
      </div>
      </div>
      <div class="split__pane">
      <aside id="item-detail" data-item="P-1">Detail 1</aside>
      </div>
    </div>
  `,
});
await h.flush();
const triggers = () => h.htmxCalls.filter((c) => c.kind === "trigger");
const clicked = (id) => {
  const before = triggers().length;
  h.fire(h.doc.getElementById(id), "click", { button: 0 });
  const found = triggers();
  return found.length - before === 1
    ? found[found.length - 1].el.id : null;
};
const clicks = {};
for (const id of ["c2", "l2", "b2", "lab2", "i2", "s2", "t2", "oldc"]) {
  clicks[id] = clicked(id);
}
const before = triggers().length;
h.fire(h.doc.getElementById("r1"), "keydown", { key: "ArrowDown" });
const afterDown = triggers().slice(before).map((c) => [c.el.id, c.name]);
h.fire(h.doc.getElementById("old"), "keydown", { key: "ArrowDown" });
const afterOld = triggers().length - before - afterDown.length;
process.stdout.write(JSON.stringify({
  clicks, afterDown, afterOld,
  focused: h.doc.activeElement && h.doc.activeElement.id,
}));
""")
        self.assertEqual(result["clicks"], {
            "c2": "r2", "l2": None, "b2": None, "lab2": None, "i2": None,
            "s2": None, "t2": None, "oldc": None})
        self.assertEqual(result["afterDown"], [["r2", "item-select"]])
        self.assertEqual(result["afterOld"], 0)
        self.assertEqual(result["focused"], "r2")

    def test_dialog_and_sortable_table_morph_and_reconnect(self) -> None:
        """Form dialogs: refresh in place and preserve open widgets."""
        result = run_node_test(r"""
const refreshedHtml = `<!DOCTYPE html><html><head><title>Updated</title>
</head><body><main id="main">
  <div id="item-refresh" data-refresh>
    <h1 id="page-h1">Umbenannt</h1>
    <p id="record-state">Aufgebraucht</p>
    <a id="edit-link" href="/inventory/items/1/changed/"
       data-dialog>Bestand korrigieren</a>
    <details id="stock-widget" class="widget">
      <summary>Stock</summary><p>New stock</p>
    </details>
    <div class="table-scroll">
      <table id="movements" data-sortable data-controller="sortable-table">
        <thead><tr>
          <th scope="col">Date</th>
          <th scope="col">Count</th>
          <th scope="col"><span class="visually-hidden">Actions</span></th>
        </tr></thead>
        <tbody>
          <tr id="m-1"><td data-sort="2026-01-02">02.01</td>
              <td data-sort="20">20</td><td></td></tr>
          <tr id="m-2"><td data-sort="2026-01-01">01.01</td>
              <td data-sort="3">3</td><td></td></tr>
          <tr id="m-3"><td data-sort="2026-01-03">03.01</td>
              <td data-sort="12">12</td><td></td></tr>
        </tbody>
      </table>
    </div>
  </div>
</main></body></html>`;

let releaseFetch;
const fetchGate = new Promise((resolve) => { releaseFetch = resolve; });
const h = createHarness({
  pathname: "/inventory/items/1/",
  fetch: async () => {
    await fetchGate;
    return {
      ok: true,
      status: 200,
      redirected: false,
      async text() { return refreshedHtml; },
    };
  },
  bodyHtml: `
    <main id="main">
      <div id="item-refresh" data-refresh>
        <h1 id="page-h1">Item 1</h1>
        <p id="record-state">Verfügbar</p>
        <a id="edit-link" href="/inventory/items/1/edit/"
           data-dialog>Edit</a>
        <details id="stock-widget" class="widget" open>
          <summary>Stock</summary><p>Old stock</p>
        </details>
        <div class="table-scroll">
          <table id="movements" data-sortable
                 data-controller="sortable-table">
            <thead><tr>
              <th scope="col">Date</th>
              <th scope="col">Count</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr></thead>
            <tbody>
              <tr id="m-1"><td data-sort="2026-01-02">02.01</td>
                  <td data-sort="10">10</td><td></td></tr>
              <tr id="m-2"><td data-sort="2026-01-01">01.01</td>
                  <td data-sort="2">2</td><td></td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </main>
    <dialog id="lab-dialog" class="lab-dialog" data-controller="dialog">
      <div id="lab-dialog-body"></div>
      <button type="button" class="lab-dialog-close">Close</button>
    </dialog>
  `,
});
await h.flush();

const movements = h.doc.getElementById("movements");
const dialog = h.doc.getElementById("lab-dialog");
const dialogBody = h.doc.getElementById("lab-dialog-body");
const editLink = h.doc.getElementById("edit-link");

const countBtn = () => movements.tHead.rows[0].cells[1].querySelector(
  "button.sort-header");
const initialButtons = movements.querySelectorAll("button.sort-header").length;
h.fire(countBtn(), "click", { button: 0 });
const initialSortedIds = [...movements.tBodies[0].rows].map((r) => r.id);
const initialAriaSort = movements.tHead.rows[0].cells[1].getAttribute(
  "aria-sort");

// Open dialog from sibling <main>
const openEv = h.fire(editLink, "click", { button: 0 });
const ajaxCall = h.htmxCalls.find((c) => c.kind === "ajax");
const form = h.doc.createElement("form");
const saveBtn = h.doc.createElement("button");
saveBtn.type = "submit";
form.appendChild(saveBtn);
dialogBody.appendChild(form);
h.swapped(h.requestContext(dialogBody, dialogBody));
const openAfterSwap = dialog.open;

// Posting makes body inert and blocks cancel
const post = h.requestContext(form, dialogBody, "POST");
h.requestEvent("htmx:before:request", post);
const inertWhilePosting = dialogBody.inert;
const cancelWhilePosting = h.fire(dialog, "cancel", { cancelable: true });

// A GET into the same body failing or ending while the save runs
// leaves the save locked.
const get = h.requestContext(dialogBody, dialogBody);
get.response = { status: 500 };
h.requestEvent("htmx:response:error", get);
h.requestEvent("htmx:finally:request", get);
const inertAfterFailedGet = dialogBody.inert;

// Saving locks dialog and guards inert/cancel while refresh is pending
h.saved(post);
await h.flush();
const cancelWhileSaving = h.fire(dialog, "cancel", { cancelable: true });
const closeBtn = dialog.querySelector(".lab-dialog-close");
const whileSaving = {
  dialogOpen: dialog.open,
  inert: dialogBody.inert,
  cancelPrevented: cancelWhileSaving.defaultPrevented,
  closeDisabled: Boolean(closeBtn && closeBtn.disabled),
};
releaseFetch();
await new Promise((r) => setTimeout(r, 20));
await h.flush();

const fresh = new h.context.DOMParser().parseFromString(
  refreshedHtml, "text/html");
const recordBand = (document) => {
  const link = document.getElementById("edit-link");
  return {
    heading: document.getElementById("page-h1").textContent,
    state: document.getElementById("record-state").textContent,
    label: link.textContent,
    link: link.getAttribute("href"),
  };
};
const afterSave = {
  morphCount: h.morphCalls.length,
  widgetOpen: h.doc.getElementById("stock-widget").hasAttribute("open"),
  widgetText: h.doc.getElementById("stock-widget").querySelector("p")
    .textContent,
  sameTableNode: h.doc.getElementById("movements") === movements,
  headerButtonCounts: [...movements.tHead.rows[0].cells].map(
    (th) => th.querySelectorAll("button.sort-header").length),
  ariaSort: movements.tHead.rows[0].cells[1].getAttribute("aria-sort"),
  rowIds: [...movements.tBodies[0].rows].map((r) => r.id),
  dialogOpen: dialog.open,
  bodyEmpty: dialogBody.childNodes.length === 0,
  focusedId: h.doc.activeElement ? h.doc.activeElement.id : null,
};

// Click sort header after morph -> toggles once to descending
h.fire(countBtn(), "click", { button: 0 });
const afterPostMorphClick = {
  ariaSort: movements.tHead.rows[0].cells[1].getAttribute("aria-sort"),
  rowIds: [...movements.tBodies[0].rows].map((r) => r.id),
};

// Disconnect and reconnect both dialog and sortable-table
const tableParent = movements.parentNode;
const dialogParent = dialog.parentNode;
movements.remove();
dialog.remove();
await h.flush();

const ajaxBeforeDisc = h.htmxCalls.length;
h.fire(h.doc.getElementById("edit-link"), "click", { button: 0 });
h.fire(countBtn(), "click", { button: 0 });
const whileDisconnected = {
  ajaxAdded: h.htmxCalls.length - ajaxBeforeDisc,
  ariaSort: movements.tHead.rows[0].cells[1].getAttribute("aria-sort"),
};

tableParent.appendChild(movements);
dialogParent.appendChild(dialog);
await h.flush();

const ajaxBeforeReconn = h.htmxCalls.length;
h.fire(h.doc.getElementById("edit-link"), "click", { button: 0 });
h.fire(countBtn(), "click", { button: 0 });
const afterReconnect = {
  ajaxAdded: h.htmxCalls.length - ajaxBeforeReconn,
  ariaSort: movements.tHead.rows[0].cells[1].getAttribute("aria-sort"),
};

process.stdout.write(JSON.stringify({
  initialButtons,
  initialSortedIds,
  initialAriaSort,
  openPrevented: openEv.defaultPrevented,
  ajaxMethod: ajaxCall ? ajaxCall.method : null,
  ajaxTargetId: ajaxCall && ajaxCall.opts ? ajaxCall.opts.target.id : null,
  openAfterSwap,
  recordBand: recordBand(h.doc),
  freshRecordBand: recordBand(fresh),
  inertWhilePosting,
  inertAfterFailedGet,
  cancelPreventedWhilePosting: cancelWhilePosting.defaultPrevented,
  whileSaving,
  afterSave,
  afterPostMorphClick,
  whileDisconnected,
  afterReconnect,
}));
""")
        self.assertEqual(result["initialButtons"], 2)
        self.assertEqual(result["initialSortedIds"], ["m-2", "m-1"])
        self.assertEqual(result["initialAriaSort"], "ascending")
        self.assertTrue(result["openPrevented"])
        self.assertEqual(result["ajaxMethod"], "GET")
        self.assertEqual(result["ajaxTargetId"], "lab-dialog-body")
        self.assertTrue(result["openAfterSwap"])
        self.assertEqual(result["recordBand"], result["freshRecordBand"])
        self.assertTrue(result["inertWhilePosting"])
        self.assertTrue(result["inertAfterFailedGet"])
        self.assertTrue(result["cancelPreventedWhilePosting"])
        self.assertEqual(result["whileSaving"], {
            "dialogOpen": True,
            "inert": True,
            "cancelPrevented": True,
            "closeDisabled": True,
        })
        self.assertEqual(result["afterSave"], {
            "morphCount": 1,
            "widgetOpen": True,
            "widgetText": "New stock",
            "sameTableNode": True,
            "headerButtonCounts": [1, 1, 0],
            "ariaSort": "ascending",
            "rowIds": ["m-2", "m-3", "m-1"],
            "dialogOpen": False,
            "bodyEmpty": True,
            "focusedId": "page-h1",
        })
        self.assertEqual(result["afterPostMorphClick"], {
            "ariaSort": "descending",
            "rowIds": ["m-1", "m-3", "m-2"],
        })
        self.assertEqual(result["whileDisconnected"], {
            "ajaxAdded": 0,
            "ariaSort": "descending",
        })
        self.assertEqual(result["afterReconnect"], {
            "ajaxAdded": 1,
            "ariaSort": "ascending",
        })

    def test_batch_narrow_both_drivers(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <form id="new-item-form">
      <select id="article-in" name="article">
        <option value="cinnamic-acid" data-substance="cinnamic-acid"
                selected>CA</option>
        <option value="acetophenone" data-substance="acetophenone">AP</option>
      </select>
      <select id="batch-new" name="batch" data-controller="batch-narrow"
              data-batch-for="article">
        <option value="">unknown</option>
        <optgroup label="Acetophenone" data-substance="acetophenone">
          <option value="b-ap">AP1</option>
        </optgroup>
        <optgroup label="Cinnamic" data-substance="cinnamic-acid">
          <option value="b-ca" selected>CA1</option>
        </optgroup>
      </select>
    </form>
    <form id="note-form">
      <select id="item-0" name="item_0">
        <option value="">--</option>
        <option value="i-ca" data-substance="cinnamic-acid"
                selected>CA</option>
        <option value="i-ap" data-substance="acetophenone">AP</option>
      </select>
      <select id="batch-0" name="batch_0" data-controller="batch-narrow"
              data-batch-for="item_0">
        <option value="">--</option>
        <optgroup label="Acetophenone" data-substance="acetophenone">
          <option value="b0-ap">AP1</option>
        </optgroup>
        <optgroup label="Cinnamic" data-substance="cinnamic-acid">
          <option value="b0-ca" selected>CA1</option>
        </optgroup>
      </select>
      <select id="item-1" name="item_1">
        <option value="">--</option>
        <option value="i1-ca" data-substance="cinnamic-acid">CA</option>
        <option value="i1-ap" data-substance="acetophenone"
                selected>AP</option>
      </select>
      <select id="batch-1" name="batch_1" data-controller="batch-narrow"
              data-batch-for="item_1">
        <option value="">--</option>
        <optgroup label="Acetophenone" data-substance="acetophenone">
          <option value="b1-ap" selected>AP1</option>
        </optgroup>
        <optgroup label="Cinnamic" data-substance="cinnamic-acid">
          <option value="b1-ca">CA1</option>
        </optgroup>
      </select>
    </form>
  `,
});
await h.flush();

const groupsState = (sel) => sel.querySelectorAll("optgroup").map((g) => ({
  key: g.dataset.substance, hidden: g.hidden, disabled: g.disabled,
}));

const batchNew = h.doc.getElementById("batch-new");
const articleIn = h.doc.getElementById("article-in");
const initialNew = {
  value: batchNew.value,
  groups: groupsState(batchNew),
};
articleIn.value = "acetophenone";
h.fire(articleIn, "change");
const afterArticleChange = {
  value: batchNew.value,
  groups: groupsState(batchNew),
};

const item0 = h.doc.getElementById("item-0");
const batch0 = h.doc.getElementById("batch-0");
const batch1 = h.doc.getElementById("batch-1");
const initialNote = {
  batch0: batch0.value,
  batch1: batch1.value,
  groups0: groupsState(batch0),
  groups1: groupsState(batch1),
};
item0.value = "i-ap";
h.fire(item0, "change");
const afterRow0Change = {
  batch0: batch0.value,
  batch1: batch1.value,
  groups0: groupsState(batch0),
  groups1: groupsState(batch1),
};

process.stdout.write(JSON.stringify({
  initialNew, afterArticleChange, initialNote, afterRow0Change,
}));
""")
        self.assertEqual(result["initialNew"], {
            "value": "b-ca",
            "groups": [
                {"key": "acetophenone", "hidden": True, "disabled": True},
                {"key": "cinnamic-acid", "hidden": False, "disabled": False},
            ],
        })
        self.assertEqual(result["afterArticleChange"], {
            "value": "",
            "groups": [
                {"key": "acetophenone", "hidden": False, "disabled": False},
                {"key": "cinnamic-acid", "hidden": True, "disabled": True},
            ],
        })
        self.assertEqual(result["initialNote"], {
            "batch0": "b0-ca",
            "batch1": "b1-ap",
            "groups0": [
                {"key": "acetophenone", "hidden": True, "disabled": True},
                {"key": "cinnamic-acid", "hidden": False, "disabled": False},
            ],
            "groups1": [
                {"key": "acetophenone", "hidden": False, "disabled": False},
                {"key": "cinnamic-acid", "hidden": True, "disabled": True},
            ],
        })
        self.assertEqual(result["afterRow0Change"], {
            "batch0": "",
            "batch1": "b1-ap",
            "groups0": [
                {"key": "acetophenone", "hidden": False, "disabled": False},
                {"key": "cinnamic-acid", "hidden": True, "disabled": True},
            ],
            "groups1": [
                {"key": "acetophenone", "hidden": False, "disabled": False},
                {"key": "cinnamic-acid", "hidden": True, "disabled": True},
            ],
        })


@skipUnless(NODE, "node is not installed")
class NestedSplitTests(SimpleTestCase):
    """Two levels of ``master-detail`` on one page, and the ``split``
    controller (web-app: Main lists, Views, Live lists; end-product-
    inventory: Lists by substance)."""

    def test_each_level_ignores_the_rows_of_the_other(self) -> None:
        result = run_node_test(nested_script(r"""
const outerClick = clicked("oc2");
const lotClick = clicked("lc3");
const outerKey = stepped("o1", "ArrowDown");
const lotDown = stepped("l2", "ArrowDown");
const lotUp = stepped("l2", "ArrowUp");
// At the end of a list a key steps nowhere once the pane shows the row's
// record, and asks for it again while the pane does not.
const lotRetry = stepped("l3", "ArrowDown");
const showing = (paneId, rowId) => h.doc.getElementById(paneId)
  .setAttribute("data-item", h.doc.getElementById(rowId).dataset.item);
showing("lot-detail", "l3");
const lotLast = stepped("l3", "ArrowDown");
showing("lot-detail", "l1");
const lotFirst = stepped("l1", "ArrowUp");
showing("item-detail", "o2");
const outerLast = stepped("o2", "ArrowDown");
const withLink = clicked("lot-edit");
process.stdout.write(JSON.stringify({
  outerClick, lotClick, outerKey, lotDown, lotUp, lotRetry, lotLast,
  lotFirst, outerLast, withLink,
}));
"""))
        self.assertEqual(result, {
            "outerClick": ["o2"], "lotClick": ["l3"],
            "outerKey": ["o2"], "lotDown": ["l3"], "lotUp": ["l1"],
            "lotRetry": ["l3"], "lotLast": [], "lotFirst": [],
            "outerLast": [], "withLink": []})

    def test_the_arrow_keys_focus_the_row_they_move_to(self) -> None:
        result = run_node_test(nested_script(r"""
stepped("l2", "ArrowDown");
const lotFocus = h.doc.activeElement && h.doc.activeElement.id;
stepped("o1", "ArrowDown");
const outerFocus = h.doc.activeElement && h.doc.activeElement.id;
process.stdout.write(JSON.stringify({ lotFocus, outerFocus }));
"""))
        self.assertEqual(result, {"lotFocus": "l3", "outerFocus": "o2"})

    def test_a_lot_click_writes_the_lot_and_keeps_the_selection(
            self) -> None:
        result = run_node_test(nested_script(r"""
const row = h.doc.getElementById("l3");
const lotPane = h.doc.getElementById("lot-detail");
const outerPane = h.doc.getElementById("item-detail");
h.fire(h.doc.getElementById("lc3"), "click", { button: 0 });
const pick = h.requestContext(row, h.doc.getElementById("lot-detail"));
h.requestEvent("htmx:before:request", pick);
const pending = {
  current: ["o1", "l1", "l2", "l3"].map(
    (id) => h.doc.getElementById(id).getAttribute("aria-current")),
  search: h.locationObj.search,
  lot: field("lot"),
};
pick.request.abort();
h.requestEvent("htmx:finally:request", pick);
const aborted = { search: h.locationObj.search, lot: field("lot") };
h.fire(h.doc.getElementById("lc3"), "click", { button: 0 });
flow(row, paneLike("lot-detail", "3"), lotPane);
const after = {
  current: ["o1", "o2", "l1", "l2", "l3"].map(
    (id) => h.doc.getElementById(id).getAttribute("aria-current")),
  search: h.locationObj.search,
  selected: field("selected"),
  lot: field("lot"),
  sort: h.doc.getElementById("sort-link").getAttribute("href"),
  sortHx: h.doc.getElementById("sort-link").getAttribute("hx-get"),
  reset: h.doc.getElementById("reset-link").getAttribute("href"),
  outerPane: h.doc.getElementById("item-detail") === outerPane,
};
process.stdout.write(JSON.stringify({ pending, aborted, after }));
"""))
        self.assertEqual(result["pending"], {
            "current": ["true", None, "true", None],
            "search": "?selected=a&lot=2", "lot": "2"})
        self.assertEqual(result["aborted"],
                         {"search": "?selected=a&lot=2", "lot": "2"})
        base = "/inventory/intermediates/"
        self.assertEqual(result["after"], {
            "current": ["true", None, None, None, "true"],
            "search": "?selected=a&lot=3", "selected": "a", "lot": "3",
            "sort": f"{base}?sort=amount&selected=a&lot=3",
            "sortHx": f"{base}?sort=amount&selected=a&lot=3",
            "reset": f"{base}?selected=a&lot=3",
            "outerPane": True})

    def test_an_outer_selection_drops_the_lot(self) -> None:
        result = run_node_test(nested_script(r"""
const row = h.doc.getElementById("o2");
h.fire(h.doc.getElementById("oc2"), "click", { button: 0 });
flow(row, nextItemPane(), h.doc.getElementById("item-detail"));
await h.flush();
const lotField = field("lot");
process.stdout.write(JSON.stringify({
  current: ["o1", "o2"].map(
    (id) => h.doc.getElementById(id).getAttribute("aria-current")),
  selected: search().get("selected"),
  lot: search().get("lot"),
  selectedField: field("selected"),
  lotField,
  sort: h.doc.getElementById("sort-link").getAttribute("href"),
}));
"""))
        self.assertEqual(result["current"], [None, "true"])
        self.assertEqual(result["selected"], "b")
        self.assertEqual(result["selectedField"], "b")
        # Neither the address, nor the field, nor a link names the lot of
        # the substance `a`; the new pane may bring its own.
        self.assertIn(result["lot"], (None, "11"))
        self.assertIn(result["lotField"], (None, "", "11"))
        self.assertNotIn("lot=2", result["sort"])
        self.assertIn("selected=b", result["sort"])

    def test_the_lot_level_marks_its_rows_from_the_pane_after_a_swap(
            self) -> None:
        result = run_node_test(nested_script(r"""
const lotPane = h.doc.getElementById("lot-detail");
const next = paneLike("lot-detail", "1");
const ctx = h.requestContext(h.doc.getElementById("l1"), lotPane);
ctx.swap = "outerHTML";
h.swapped(ctx, next, () => lotPane.replaceWith(next));
process.stdout.write(JSON.stringify({
  current: ["l1", "l2", "l3"].map(
    (id) => h.doc.getElementById(id).getAttribute("aria-current")),
  lot: search().get("lot"), selected: search().get("selected"),
}));
"""))
        self.assertEqual(result, {"current": ["true", None, None],
                                  "lot": "1", "selected": "a"})

    def test_lot_rows_are_focusable_again_after_their_body_is_morphed(
            self) -> None:
        result = run_node_test(nested_script(r"""
const body = h.doc.getElementById("lot-rows");
for (const row of [...body.children]) row.remove();
const fresh = [];
for (const id of ["n1", "n2"]) {
  const row = h.doc.createElement("tr");
  row.id = id;
  row.setAttribute("data-item", id);
  row.setAttribute("hx-get", `/inventory/intermediates/a/lots/${id}/`);
  row.tabIndex = 99;
  body.appendChild(row);
  fresh.push(row);
}
await h.flush();
const pane = h.doc.getElementById("item-detail");
const ctx = h.requestContext(pane, pane);
const oob = {type: "oob", target: body, sourceElement: pane,
             swapSpec: {style: "outerMorph"}};
h.settled(oob);
h.requestEvent("htmx:after:swap", ctx);
await h.flush();
const lotClick = clicked("n2");
process.stdout.write(JSON.stringify({
  tabIndex: fresh.map((row) => row.tabIndex), lotClick,
}));
"""))
        # The first lot row is the level's one tab stop.
        self.assertEqual(result["tabIndex"], [0, -1])
        self.assertEqual(result["lotClick"], ["n2"])

    def test_only_the_outer_level_handles_the_view_switch(self) -> None:
        result = run_node_test(nested_script(r"""
const writes = [];
let jar = "";
Object.defineProperty(h.doc, "cookie", {
  get: () => jar, set: (value) => { writes.push(value); jar = value; },
});
const outer = h.doc.getElementById("outer");
const inner = h.doc.getElementById("inner");
const before = outer.getAttribute("data-view");
h.doc.getElementById("view-details").checked = false;
h.doc.getElementById("view-table").checked = true;
h.fire(h.doc.getElementById("view-table"), "change");
await h.flush();
process.stdout.write(JSON.stringify({
  before, after: outer.getAttribute("data-view"), writes,
  outerScripted: outer.hasAttribute("data-scripted"),
  innerScripted: inner.hasAttribute("data-scripted"),
  innerView: inner.hasAttribute("data-view"),
}));
"""))
        self.assertEqual(result["before"], "details")
        self.assertEqual(result["after"], "table")
        self.assertEqual(len(result["writes"]), 1, result["writes"])
        self.assertTrue(
            result["writes"][0].startswith("intermediate-list-view=table"))
        self.assertTrue(result["outerScripted"])
        self.assertFalse(result["innerScripted"])
        self.assertFalse(result["innerView"])

    def test_a_details_button_sets_the_larger_side_and_remembers_it(
            self) -> None:
        result = run_node_test(nested_script(r"""
const writes = [];
let jar = "";
Object.defineProperty(h.doc, "cookie", {
  get: () => jar, set: (value) => { writes.push(value); jar = value; },
});
const outer = h.doc.getElementById("outer");
const inner = h.doc.getElementById("inner");
const choose = (id) => {
  for (const radio of h.doc.querySelectorAll('input[name="view"]')) {
    radio.checked = radio.id === id;
  }
  h.fire(h.doc.getElementById(id), "change");
};
const majors = [outer.getAttribute("data-major")];
const views = [outer.getAttribute("data-view")];
const mark = () => {
  majors.push(outer.getAttribute("data-major"));
  views.push(outer.getAttribute("data-view"));
};
choose("view-details-wide");
mark();
const afterWide = writes.length;
choose("view-details-wide");
mark();
const afterRepeat = writes.length;
choose("view-details");
mark();
process.stdout.write(JSON.stringify({
  majors, views, writes, afterWide, afterRepeat,
  inner: inner.getAttribute("data-major"),
  triggers: triggers().length,
}));
"""))
        self.assertEqual(result["majors"],
                         ["first", "second", "second", "first"])
        self.assertEqual(result["views"], ["details"] * 4)
        self.assertEqual(result["inner"], "first")
        self.assertEqual(result["triggers"], 0)
        # Each choice writes the side, even one this page shows already:
        # another tab may have stored the other.
        self.assertEqual(result["afterWide"], 1)
        self.assertEqual(result["afterRepeat"], 2)
        self.assertEqual(len(result["writes"]), 3, result["writes"])
        for write, side in zip(result["writes"],
                               ("second", "second", "first")):
            parts = [part.strip() for part in write.split(";")]
            self.assertEqual(parts[0], f"intermediate-list-split={side}")
            self.assertIn("path=/inventory/intermediates/", parts)
            self.assertIn("SameSite=Lax", parts)
            self.assertIn("max-age=31536000", [p.lower() for p in parts])

    def test_the_table_button_sets_the_view_and_leaves_the_side(
            self) -> None:
        result = run_node_test(nested_script(r"""
const writes = [];
let jar = "";
Object.defineProperty(h.doc, "cookie", {
  get: () => jar, set: (value) => { writes.push(value); jar = value; },
});
const outer = h.doc.getElementById("outer");
const choose = (id) => {
  for (const radio of h.doc.querySelectorAll('input[name="view"]')) {
    radio.checked = radio.id === id;
  }
  h.fire(h.doc.getElementById(id), "change");
};
choose("view-details-wide");
choose("view-table");
const afterTable = {
  major: outer.getAttribute("data-major"),
  view: outer.getAttribute("data-view"),
};
choose("view-details");
process.stdout.write(JSON.stringify({
  writes, afterTable, major: outer.getAttribute("data-major"),
  view: outer.getAttribute("data-view"),
}));
"""))
        self.assertEqual(result["afterTable"],
                         {"major": "second", "view": "table"})
        cookies = [write.split(";")[0] for write in result["writes"]]
        self.assertEqual(cookies, [
            "intermediate-list-split=second",
            "intermediate-list-view=table",
            "intermediate-list-split=first",
            "intermediate-list-view=details"])
        self.assertEqual(result["major"], "first")
        self.assertEqual(result["view"], "details")

    def test_a_dialog_hides_the_popover_that_holds_its_link(self) -> None:
        result = run_node_test(nested_script(r"""
const order = [];
const realAjax = h.context.htmx.ajax;
h.context.htmx.ajax = (...args) => {
  order.push("ajax");
  realAjax(...args);
};
const popovers = {};
for (const id of ["item-actions", "lot-actions"]) {
  const popover = h.doc.getElementById(id);
  popover._popoverOpen = true;
  const hide = popover.hidePopover.bind(popover);
  popover.hidePopover = () => { order.push(`hide ${id}`); hide(); };
  popovers[id] = popover;
}
h.fire(h.doc.getElementById("lot-edit"), "click", { button: 0 });
const afterLot = [...order];
const lotLeft = popovers["item-actions"]._popoverOpen;
const dialog = h.doc.getElementById("lab-dialog");
// Close the dialog again and open another from the outer pane.
const body = h.doc.getElementById("lab-dialog-body");
h.swapped(h.requestContext(body, body));
dialog.close();
order.length = 0;
popovers["item-actions"]._popoverOpen = true;
h.fire(h.doc.getElementById("item-edit"), "click", { button: 0 });
const afterItem = [...order];
h.swapped(h.requestContext(body, body));
dialog.close();
order.length = 0;
h.fire(h.doc.getElementById("outside-link"), "click", { button: 0 });
process.stdout.write(JSON.stringify({
  afterLot, lotLeft, afterItem, afterOutside: [...order],
}));
"""))
        self.assertEqual(result["afterLot"], ["hide lot-actions", "ajax"])
        self.assertTrue(result["lotLeft"])
        self.assertEqual(result["afterItem"], ["hide item-actions", "ajax"])
        self.assertEqual(result["afterOutside"], ["ajax"])

    def refresh_flow(self, opener: str) -> dict:
        """Open the dialog from the link OPENER, save, and read the page
        after its refresh."""
        return run_node_test(nested_script(r"""
const body = h.doc.getElementById("lab-dialog-body");
const dialog = h.doc.getElementById("lab-dialog");
const rowsOf = (ids) => ids.map((id) => h.doc.getElementById(id));
// What a morph leaves: rows the script has not made focusable yet.
for (const row of rowsOf(["o1", "o2", "l1", "l2", "l3"])) {
  row.tabIndex = 99;
}
h.fire(h.doc.getElementById("__OPENER__"), "click", { button: 0 });
const form = h.doc.createElement("form");
body.appendChild(form);
h.swapped(h.requestContext(body, body));
h.fireCustom(form, "lab-saved");
await new Promise((resolve) => setTimeout(resolve, 20));
await h.flush();
process.stdout.write(JSON.stringify({
  fetched,
  open: dialog.open,
  current: ["o1", "o2", "l1", "l2", "l3"].map(
    (id) => h.doc.getElementById(id).getAttribute("aria-current")),
  tabIndex: rowsOf(["o1", "o2", "l1", "l2", "l3"]).map(
    (row) => row.tabIndex),
  search: h.locationObj.search,
  selected: field("selected"),
  lot: field("lot"),
  focused: h.doc.activeElement && h.doc.activeElement.id,
}));
""".replace("__OPENER__", opener)))

    def test_a_save_restores_both_levels(self) -> None:
        result = self.refresh_flow("lot-edit")
        self.assertFalse(result["open"])
        self.assertEqual(len(result["fetched"]), 1)
        asked = urlsplit(result["fetched"][0])
        self.assertEqual(asked.path, "/inventory/intermediates/")
        self.assertEqual(parse_qs(asked.query),
                         {"selected": ["a"], "lot": ["2"]})
        # The pane now names the lot 1: both levels mark their rows from
        # their panes, and the lot is in the field and the address.
        self.assertEqual(result["current"], ["true", None, "true", None,
                                             None])
        # Each level's selected row is its one tab stop.
        self.assertEqual(result["tabIndex"], [0, -1, 0, -1, -1])
        self.assertEqual(result["selected"], "a")
        self.assertEqual(result["lot"], "1")
        self.assertEqual(parse_qs(result["search"][1:]),
                         {"selected": ["a"], "lot": ["1"]})

    def test_a_save_focuses_the_title_of_the_pane_of_the_opener(
            self) -> None:
        for opener, title in (("lot-edit", "lot-detail-title"),
                              ("item-edit", "item-detail-title")):
            with self.subTest(opener=opener):
                self.assertEqual(self.refresh_flow(opener)["focused"],
                                 title)

    def test_a_save_focuses_an_opener_that_is_in_no_popover(self) -> None:
        self.assertEqual(self.refresh_flow("outside-link")["focused"],
                         "outside-link")

    def test_closing_dialog_without_saving_restores_focus(self) -> None:
        result = run_node_test(nested_script(r"""
const dialog = h.doc.getElementById("lab-dialog");
const body = h.doc.getElementById("lab-dialog-body");
const outside = h.doc.getElementById("outside-link");
h.fire(outside, "click", { button: 0 });
h.swapped(h.requestContext(body, body));
dialog.close();
const afterOutsideClose = h.doc.activeElement?.id;

const popBtn = h.doc.querySelector('[popovertarget="item-actions"]');
h.fire(h.doc.getElementById("item-edit"), "click", { button: 0 });
h.swapped(h.requestContext(body, body));
dialog.close();
const afterPopoverClose = h.doc.activeElement === popBtn;

h.fire(outside, "click", { button: 0 });
h.swapped(h.requestContext(body, body));
outside.remove();
h.doc.body.focus();
dialog.close();
const afterDisconnectedClose = h.doc.activeElement === h.doc.body;

process.stdout.write(JSON.stringify({
  afterOutsideClose,
  afterPopoverClose,
  afterDisconnectedClose,
}));
"""))
        self.assertEqual(result, {
            "afterOutsideClose": "outside-link",
            "afterPopoverClose": True,
            "afterDisconnectedClose": True,
        })

    def test_resetup_unhides_copy_smiles_and_print_buttons(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <div id="refresh-box" data-refresh>
      <button id="print-btn" type="button" data-print hidden>Print</button>
      <div class="smiles-row">
        <code data-smiles>CCO</code>
        <button id="copy-btn" type="button" data-copy-smiles hidden>Copy</button>
      </div>
      <div>
        <button id="orphan-copy" type="button" data-copy-smiles hidden>Copy</button>
      </div>
    </div>
  `,
});
await h.flush();
h.fire(h.doc, "lab:refreshed");
process.stdout.write(JSON.stringify({
  printHidden: h.doc.getElementById("print-btn").hasAttribute("hidden"),
  copyHidden: h.doc.getElementById("copy-btn").hasAttribute("hidden"),
  orphanHidden: h.doc.getElementById("orphan-copy").hasAttribute("hidden"),
}));
""")
        self.assertEqual(result, {
            "printHidden": False,
            "copyHidden": False,
            "orphanHidden": True,
        })


class BackLinkScriptTests(SimpleTestCase):
    """Requirement: Back links (the link returns through history when
    the page was opened from a page of its list)."""

    def clicks(self, referrer: str, length: int = 3,
               href: str = "/registry/?selected=acetophenone",
               later: bool = False, **init: object) -> dict:
        """What a click on the back link does on a page whose referrer is
        REFERRER, after LENGTH history entries; LATER clicks from a later
        entry of the same page, such as one a skip link added."""
        return run_node_test(f"""
const h = createHarness({{
  pathname: "/registry/substances/acetophenone/",
  referrer: {json.dumps(referrer)},
  historyLength: {length},
  bodyHtml: `
    <p class="lab-back"><a id="back" href="{href}" data-back
      data-controller="back-link" data-lab-action="back-link#follow">Back</a></p>
    <a id="plain" href="/registry/?selected=acetophenone">Plain</a>
    <a id="inner" href="{href}" data-back data-controller="back-link"
      data-lab-action="back-link#follow"><span id="arrow">x</span></a>
  `,
}});
await h.flush();
if ({json.dumps(later)}) h.historyObj.state = null;
const click = (id, init) => {{
  const ev = h.fire(h.doc.getElementById(id), "click",
                    Object.assign({{ button: 0 }}, init));
  return ev.defaultPrevented;
}};
const init = {json.dumps(init)};
const prevented = click("back", init);
process.stdout.write(JSON.stringify({{
  prevented, backs: h.historyObj.backCalls,
  inner: click("inner", init), after: h.historyObj.backCalls,
  plain: click("plain", init), final: h.historyObj.backCalls,
}}));
""")

    def test_a_later_entry_of_the_page_follows_the_link(self) -> None:
        """A skip link adds an entry of the same page; going back from
        it would stay on the page, so the link is followed."""
        result = self.clicks(
            "http://testserver/registry/?q=aceto&selected=acetophenone",
            later=True)
        self.assertFalse(result["prevented"])
        self.assertEqual(result["backs"], 0)

    def test_a_click_from_the_list_goes_back_in_history(self) -> None:
        """Scenario: Back to the list as it was."""
        result = self.clicks(
            "http://testserver/registry/?q=aceto&selected="
            "acetophenone")
        self.assertTrue(result["prevented"])
        self.assertEqual(result["backs"], 1)

    def test_a_click_inside_the_link_goes_back_too(self) -> None:
        result = self.clicks("http://testserver/registry/?q=aceto")
        self.assertTrue(result["inner"])
        self.assertEqual(result["after"], 2)

    def test_only_links_marked_data_back_are_taken(self) -> None:
        result = self.clicks("http://testserver/registry/")
        self.assertFalse(result["plain"])
        self.assertEqual(result["final"], result["after"])

    def test_a_page_opened_directly_follows_the_link(self) -> None:
        for referrer, length in (("", 1), ("", 3)):
            with self.subTest(referrer=referrer, length=length):
                result = self.clicks(referrer, length)
                self.assertFalse(result["prevented"])
                self.assertEqual(result["backs"], 0)

    def test_a_single_history_entry_follows_the_link(self) -> None:
        result = self.clicks("http://testserver/registry/", length=1)
        self.assertFalse(result["prevented"])
        self.assertEqual(result["backs"], 0)

    def test_a_referrer_of_another_page_follows_the_link(self) -> None:
        for referrer in ("http://testserver/orders/",
                         "http://testserver/registry/substances/",
                         "http://testserver/",
                         "http://testserver/registry",
                         "not a url"):
            with self.subTest(referrer=referrer):
                result = self.clicks(referrer)
                self.assertFalse(result["prevented"])
                self.assertEqual(result["backs"], 0)

    def test_a_referrer_of_another_origin_follows_the_link(self) -> None:
        for referrer in ("https://example.org/registry/",
                         "http://testserver:8000/registry/",
                         "https://testserver/registry/"):
            with self.subTest(referrer=referrer):
                result = self.clicks(referrer)
                self.assertFalse(result["prevented"])
                self.assertEqual(result["backs"], 0)

    def test_the_selection_in_the_address_does_not_matter(self) -> None:
        result = self.clicks("http://testserver/registry/",
                             href="/registry/")
        self.assertTrue(result["prevented"])
        self.assertEqual(result["backs"], 1)

    def test_a_click_with_a_modifier_or_button_follows_the_link(
            self) -> None:
        referrer = "http://testserver/registry/"
        for init in ({"ctrlKey": True}, {"metaKey": True},
                     {"shiftKey": True}, {"altKey": True},
                     {"button": 1}, {"button": 2}):
            with self.subTest(init=init):
                result = self.clicks(referrer, **init)
                self.assertFalse(result["prevented"])
                self.assertEqual(result["backs"], 0)


class TemplateWiringTests(PlanningCase):
    """Rendered pages attach the Stimulus data-controller attributes."""

    def controllers(self, element) -> set[str]:
        return set((element.get("data-controller") or "").split())

    def check_page(self, path: str, signed_in: bool = False):
        if signed_in:
            self.client.force_login(self.kl)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        test_shell.ShellTests.assert_scripts(self, response)
        root = page(response)
        shell_scripts(root)
        return root

    def test_end_products_list_wiring(self) -> None:
        make_item(self.kl, "CH-0012", quantity=5)
        root = self.check_page("/inventory/end-products/")
        self.assertIn("dialog",
                      self.controllers(root.find("dialog", id="lab-dialog")))
        layout = must_outer_split(root)
        self.assertEqual(self.controllers(layout), {"master-detail"})
        self.assertIn("popover-anchor",
                      self.controllers(root.find("div", id="stock-menu")))
        self.assertIsNone(root.find(id="more-filters"))
        self.assertEqual(root.find_all(attrs={"popovertarget":
                                              "more-filters"}), [])
        self.assertIsNone(root.find("details", cls="lab-view-menu"))
        self.assertEqual(root.find_all(attrs={"data-remember": True}), [])
        used = set().union(*(self.controllers(node)
                             for node in root.walk()))
        self.assertFalse(used & {"view-menu", "remember"}, used)

    def test_item_page_movements_wiring(self) -> None:
        item = make_item(self.kl, "CH-0012", quantity=5)
        root = self.check_page(f"/inventory/items/{item.pk}/")
        self.assertIn(
            "sortable-table",
            self.controllers(root.find("table", id="movements")))

    def test_planning_page_wiring(self) -> None:
        self.planned_item("NV-10", quantity=10)
        root = self.check_page(PLAN)
        layout = must_outer_split(root)
        self.assertEqual(self.controllers(layout), {"master-detail"})
        self.assertIn("planning-list-view", layout.attrs.values())
        grid = root.find("table", cls="main-table")
        self.assertIsNotNone(grid)
        self.assertNotIn("sortable-table", self.controllers(grid))
        self.assertEqual(root.find_all("div", cls="planning-grid"), [])
        rows = root.find_all("tr", attrs={"data-item": True})
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(row.get("hx-get"))
            self.assertEqual(row.get("hx-trigger"), "item-select")
        self.assertEqual(root.find_all("tr", attrs={"data-article": True}),
                         [])

    def test_every_main_list_wires_master_detail_and_split(self) -> None:
        self.planned_item("NV-10", quantity=10)
        make_order(self.kl, "NV-10")
        make_vessel(self.kl, article="NV-10", unit="mg", amount="5")
        kinds = {"/inventory/end-products/": "item",
                 ARTICLES: "article",
                 "/inventory/end-products/bulk/": "vessel",
                 "/inventory/deliveries/": "note",
                 "/inventory/batches/": "batch",
                 "/inventory/vessels/": "vessel",
                 "/orders/": "order", "/registry/": "substance"}
        for path in ("/inventory/end-products/", ARTICLES,
                     "/inventory/end-products/bulk/",
                     "/inventory/deliveries/",
                     "/inventory/intermediates/",
                     "/inventory/chemicals/",
                     "/inventory/batches/",
                     "/inventory/vessels/",
                     "/orders/", "/registry/", PLAN):
            with self.subTest(path=path):
                root = self.check_page(path)
                layout = must_outer_split(root)
                self.assertEqual(self.controllers(layout),
                                 {"master-detail"})
                expected = {"data-master-detail-level-value": "outer",
                            "data-master-detail-rows-value": "item-rows",
                            "data-master-detail-pane-value": "item-detail",
                            "data-master-detail-param-value": "selected"}
                if path in kinds:
                    expected["data-master-detail-kind-value"] = kinds[path]
                self.assertEqual(
                    {name: value for name, value in layout.attrs.items()
                     if name.startswith("data-master-detail-")}, expected)
                self.assertRegex(layout.get("data-split-cookie"),
                                 r"^[a-z]+-list-split$")
                self.assertIsNone(layout.get("data-split-cookie-value"))
                self.assertTrue([value for value in layout.attrs.values()
                                 if value.endswith("-list-view")])
                self.assertIsNotNone(root.find("table", cls="main-table"))
                self.assertEqual(
                    [node.tag for node in root.walk()
                     if "split-list" in self.controllers(node)], [])

    def test_batch_narrow_wiring_on_item_and_delivery_forms(self) -> None:
        make_substance("(E)-Cinnamic acid")
        make_batch(self.kl, "CH-0012", number="KL0412")
        for path in (HISTORICAL_NOTE, NEW_ITEM):
            with self.subTest(path=path):
                root = self.check_page(path, signed_in=True)
                selects = root.find_all(
                    "select", attrs={"data-batch-for": True})
                self.assertTrue(selects)
                for select in selects:
                    self.assertIn("batch-narrow", self.controllers(select))


DIALOG_SCRIPT = r"""
const h = createHarness({pathname: "/inventory/items/1/", bodyHtml: shell});
await h.flush();
const dialog = h.doc.getElementById("lab-dialog");
const body = h.doc.getElementById("lab-dialog-body");
const opener = h.doc.createElement("a");
opener.setAttribute("href", "/inventory/items/1/consumption/");
opener.setAttribute("data-dialog", "");
h.doc.body.appendChild(opener);
h.fire(opener, "click", {button: 0});
const form = h.doc.createElement("form");
const input = h.doc.createElement("input");
input.name = "count";
form.appendChild(input);
const buttons = h.doc.createElement("div");
buttons.className = "lab-buttons";
const cancel = h.doc.createElement("a");
cancel.setAttribute("href", "/inventory/items/1/");
cancel.textContent = "Abbrechen";
buttons.appendChild(cancel);
form.appendChild(buttons);
body.appendChild(form);
h.swapped(h.requestContext(body, body));
const button = (label) => [...dialog.querySelectorAll("button")]
  .find((element) => element.textContent.trim() === label
    && !element.closest("[hidden]"));
const keep = () => button("Weiter bearbeiten");
const discard = () => button("Änderungen verwerfen");
const click = (element) => {
  if (element && element.isConnected) h.fire(element, "click", {button: 0});
};
const escape = () => {
  const event = h.fire(dialog, "cancel", {bubbles: false, cancelable: true});
  if (!event.defaultPrevented) dialog.close();
};
const state = () => ({
  open: dialog.open,
  prompt: Boolean(keep() && discard()),
  keepFocused: Boolean(keep() && h.doc.activeElement === keep()),
  count: input.isConnected ? input.value : null,
});
"""


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class SelectionOpenerTests(SimpleTestCase):
    """A list's create button carries the selected row's value (web-app:
    Choices set by the opener)."""

    def test_the_selected_row_fills_in_the_form_address(self) -> None:
        """Scenario: The selection fills in a list's button."""
        result = run_node_test(r"""
const h = createHarness({
  pathname: "/inventory/end-products/",
  bodyHtml: `
    <a id="plain" data-dialog href="/inventory/end-products/new-article/">
      Neuer Artikel</a>
    <a id="opener" data-dialog href="/inventory/batches/new/?source=bought"
       data-selection="substance" data-selection-rows="item-rows">
      Wareneingang</a>
    <table><tbody id="item-rows">
      <tr data-substance="7"><td>7</td></tr>
      <tr data-substance="9" aria-current="true"><td>9</td></tr>
    </tbody></table>
    <dialog id="lab-dialog" data-controller="dialog">
      <div id="lab-dialog-body"></div>
    </dialog>
  `,
});
await h.flush();
const requested = [];
h.context.htmx.ajax = (method, url) => {
  requested.push(url);
  return new Promise(() => {});
};
const dialog = h.doc.getElementById("lab-dialog");
const open = async (id) => {
  h.fire(h.doc.getElementById(id), "click", {button: 0});
  await h.flush();
  // The request never answers; let the next click open again.
  h.startedApps[0].getControllerForElementAndIdentifier(
    dialog, "dialog")._loading = null;
};
await open("opener");
h.doc.querySelector('[aria-current="true"]').removeAttribute(
  "aria-current");
await open("opener");
h.doc.querySelector("tr").setAttribute("aria-current", "true");
await open("plain");
const opener = h.doc.getElementById("opener");
process.stdout.write(JSON.stringify({
  requested: requested.map((url) => {
    const address = new URL(url, "http://testserver");
    return address.pathname + address.search;
  }),
  unchanged: opener.getAttribute("href"),
}));
""")
        self.assertEqual(result, {
            "requested": [
                "/inventory/batches/new/?source=bought&substance=9",
                "/inventory/batches/new/?source=bought",
                "/inventory/end-products/new-article/",
            ],
            "unchanged": "/inventory/batches/new/?source=bought",
        })


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class DialogFormControllerTests(SimpleTestCase):

    def dialog_flow(self, script: str) -> dict:
        with override("de"):
            shell = render_to_string("orgsyndb_web/base.html")
        return run_node_test(
            f"const shell = {json.dumps(shell)};\n" + DIALOG_SCRIPT + script)

    def test_a_changed_form_asks_before_every_way_of_closing(self) -> None:
        result = self.dialog_flow(r"""
input.value = "5";
h.fire(input, "input");
click(cancel);
const afterCancel = state();
click(keep());
const afterKeep = state();
escape();
const afterEscape = state();
escape();
const afterSecondEscape = state();
click(dialog.querySelector(".lab-dialog-close"));
const afterCloseButton = state();
click(discard());
process.stdout.write(JSON.stringify({
  afterCancel, afterKeep, afterEscape, afterSecondEscape, afterCloseButton,
  afterDiscard: state(),
  posted: h.htmxCalls.some((call) => call.method === "POST"),
}));
""")
        asking = {"open": True, "prompt": True, "keepFocused": True,
                  "count": "5"}
        editing = {"open": True, "prompt": False, "keepFocused": False,
                   "count": "5"}
        self.assertEqual(result, {
            "afterCancel": asking, "afterKeep": editing,
            "afterEscape": asking, "afterSecondEscape": editing,
            "afterCloseButton": asking,
            "afterDiscard": {"open": False, "prompt": False,
                             "keepFocused": False, "count": None},
            "posted": False,
        })

    def test_an_unchanged_form_closes_on_escape_without_a_prompt(self) -> None:
        result = self.dialog_flow(r"""
const opened = dialog.open;
escape();
process.stdout.write(JSON.stringify({opened, ...state()}));
""")
        self.assertEqual(result, {
            "opened": True, "open": False, "prompt": False,
            "keepFocused": False, "count": None,
        })

    def test_a_form_returned_by_a_post_asks_before_closing(self) -> None:
        result = self.dialog_flow(r"""
const post = h.requestContext(form, body, "POST");
h.requestEvent("htmx:before:request", post);
const reply = form.cloneNode(true);
reply.querySelector("input").value = "7";
h.swapped(post, body, () => body.replaceChildren(reply));
click(reply.querySelector("a"));
process.stdout.write(JSON.stringify({
  open: dialog.open,
  prompt: Boolean(keep() && discard()),
  keepFocused: Boolean(keep() && h.doc.activeElement === keep()),
  value: reply.isConnected ? reply.querySelector("input").value : null,
}));
""")
        self.assertEqual(result, {
            "open": True, "prompt": True, "keepFocused": True, "value": "7",
        })

    def test_the_open_delivery_get_uses_checked_items_in_document_order(
            self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  pathname: "/inventory/end-products/",
  search: "?selected=10",
  bodyHtml: `
    <form id="pick" data-dialog method="get"
          action="/inventory/deliveries/open/new/">
      <button type="submit">Auswahl abgeben</button>
    </form>
    <input form="pick" type="checkbox" name="item" value="20" checked>
    <input form="pick" type="checkbox" name="item" value="50">
    <input form="pick" type="checkbox" name="item" value="10" checked>
    <dialog id="lab-dialog" data-controller="dialog">
      <div id="lab-dialog-body"></div>
    </dialog>
  `,
});
await h.flush();
const form = h.doc.getElementById("pick");
const body = h.doc.getElementById("lab-dialog-body");
const event = h.fire(form, "submit", {submitter: form.querySelector("button")});
const request = h.htmxCalls.find((call) => call.kind === "ajax");
const url = request && new URL(request.url, h.locationObj.href);
const target = request?.opts?.target;
if (request) h.swapped(h.requestContext(body, body));
process.stdout.write(JSON.stringify({
  prevented: event.defaultPrevented,
  method: request?.method ?? null,
  target: typeof target === "string" ? h.doc.querySelector(target)?.id
    : target?.id ?? null,
  path: url?.pathname ?? null,
  items: url?.searchParams.getAll("item") ?? [],
  open: h.doc.getElementById("lab-dialog").open,
  address: h.locationObj.search,
}));
""")
        self.assertEqual(result, {
            "prevented": True, "method": "GET", "target": "lab-dialog-body",
            "path": "/inventory/deliveries/open/new/",
            "items": ["20", "10"], "open": True, "address": "?selected=10",
        })

    def test_changing_quarter_waits_for_discard(self) -> None:
        """Form dialogs: cancel the quarter GET and replay it on discard."""
        result = self.dialog_flow(r"""
const quarter = h.doc.createElement("a");
const url = "/inventory/items/1/consumption/?year=2026&quarter=2";
quarter.setAttribute("href", url);
quarter.setAttribute("hx-get", url);
quarter.setAttribute("hx-target", "#lab-dialog-body");
quarter.setAttribute("hx-swap", "innerHTML");
quarter.textContent = "Ändern";
body.appendChild(quarter);
let loads = 0;
const swapQuarter = (ctx) => {
  loads += 1;
  const title = h.doc.createElement("h2");
  title.textContent = "Q2 2026";
  h.swapped(ctx, body, () => body.replaceChildren(title));
};
const configured = (ctx) => h.requestEvent("htmx:config:request", ctx);
const ajax = h.context.htmx.ajax;
h.context.htmx.ajax = (method, path, opts) => {
  ajax(method, path, opts);
  const target = typeof opts.target === "string"
    ? h.doc.querySelector(opts.target) : opts.target;
  const source = typeof opts.source === "string"
    ? h.doc.querySelector(opts.source) : opts.source;
  if (method.toUpperCase() !== "GET" ||
      new URL(path, h.locationObj.href).href !==
        new URL(url, h.locationObj.href).href ||
      source !== quarter || target !== body ||
      (opts.swap ?? source.getAttribute("hx-swap")) !== "innerHTML") {
    return Promise.resolve();
  }
  const ctx = h.requestContext(source, target, "GET", path);
  if (!configured(ctx).defaultPrevented) swapQuarter(ctx);
  return Promise.resolve();
};
quarter.addEventListener("click", (event) => {
  event.preventDefault();
  const ctx = h.requestContext(quarter, body, "GET", url);
  ctx.sourceEvent = event;
  if (!configured(ctx).defaultPrevented) swapQuarter(ctx);
});
input.value = "6";
h.fire(input, "change");
click(quarter);
const beforeDiscard = {loads, ...state()};
click(discard());
await h.flush();
const replays = h.htmxCalls.filter(
  (call) => call.kind === "ajax" && call.url.includes("quarter=2")).length;
process.stdout.write(JSON.stringify({
  beforeDiscard, loads, replays, open: dialog.open,
  title: body.textContent.trim(),
  address: h.locationObj.search,
}));
""")
        self.assertEqual(result, {
            "beforeDiscard": {"loads": 0, "open": True, "prompt": True,
                              "keepFocused": True, "count": "6"},
            "loads": 1, "replays": 1, "open": True, "title": "Q2 2026",
            "address": "",
        })


SELECTION_SCRIPT = r"""
const select = `data-master-detail-level-value="outer"
                data-master-detail-rows-value="item-rows"
                data-master-detail-pane-value="item-detail"
                data-master-detail-param-value="selected"
                data-master-detail-kind-value="${listKind}"`;
const rows = (numbers) => `<table><tbody id="item-rows" data-refresh>
  ${numbers.map((number) => `<tr data-item="${number}">
      <td>${number}</td></tr>`).join("")}
</tbody></table>`;
const pane = (number) => `<aside id="item-detail" data-refresh
  ${number ? `data-item="${number}"` : ""}>${number || ""}</aside>`;
const calls = [];
let reloaded = false;
const searchParams = new URLSearchParams({ selected: initial });
if (filter) searchParams.set(filterName, filter);
const h = createHarness({
  pathname,
  search: `?${searchParams}`,
  bodyHtml: `
    <main id="main">
      <a id="opener" data-dialog href="${formPath}">Create</a>
      <div data-controller="master-detail" ${select}>
        ${rows([initial])}${pane(initial)}
      </div>
    </main>
    <dialog id="lab-dialog" data-controller="dialog">
      <div id="lab-dialog-body"></div>
    </dialog>
  `,
  fetch: async (address) => {
    const url = new URL(address, "http://testserver");
    const selected = url.searchParams.get("selected");
    calls.push([url.pathname, url.searchParams.get(filterName), selected]);
    const shown = visible.includes(selected) ? selected : visible[0];
    return {
      ok: true, redirected: false,
      async text() { return rows(visible) + pane(shown); },
    };
  },
});
h.locationObj.reload = () => { reloaded = true; };
await h.flush();
const body = h.doc.getElementById("lab-dialog-body");
h.fire(h.doc.getElementById("opener"), "click", {button: 0});
const form = h.doc.createElement("form");
body.appendChild(form);
h.swapped(h.requestContext(body, body));
h.fireCustom(form, "lab-saved", {select: {kind, value: created}});
await h.flush();
const search = new URLSearchParams(h.locationObj.search);
process.stdout.write(JSON.stringify({
  calls, reloaded, selected: search.get("selected"),
  filter: search.get(filterName),
  marked: [...h.doc.querySelectorAll("#item-rows tr[aria-current=true]")]
    .map((row) => row.dataset.item),
  pane: h.doc.getElementById("item-detail").dataset.item ?? null,
  open: h.doc.getElementById("lab-dialog").open,
}));
"""


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class CreatedRecordSelectionTests(SimpleTestCase):

    def refresh(self, visible: list[str], *, filter_running: bool = False,
                kind: str = "task", **scenario: str) -> dict:
        options = {
            "visible": visible, "kind": kind, "listKind": "task",
            "pathname": "/orders/", "formPath": "/orders/new/",
            "filterName": "state", "filter": "running" if filter_running else "",
            "initial": "P-002" if filter_running else "P-001",
            "created": "P-003", **scenario,
        }
        return run_node_test(
            "const {visible, kind, listKind, pathname, formPath, filterName, "
            f"filter, initial, created}} = {json.dumps(options)};\n"
            + SELECTION_SCRIPT)

    def assert_selection(self, result: dict, selected: str | None,
                         filter_value: str | None, requested: list[str],
                         *, pathname: str = "/orders/") -> None:
        self.assertEqual(result, {
            "calls": [[pathname, filter_value, item] for item in requested],
            "reloaded": False, "selected": selected, "filter": filter_value,
            "marked": [selected] if selected else [], "pane": selected,
            "open": False,
        })

    def test_article_creation_selects_it_only_when_visible(self) -> None:
        for visible, filter_value, selected, requested in (
                (["cinnamic-acid", "fresh"], None, "fresh", ["fresh"]),
                (["another", "cinnamic-acid"], "1", "cinnamic-acid",
                 ["fresh", "cinnamic-acid"])):
            with self.subTest(filter=filter_value):
                result = self.refresh(
                    visible, kind="article", listKind="article",
                    pathname=ARTICLES, formPath=NEW_ARTICLE,
                    filterName="unnumbered", filter=filter_value or "",
                    initial="cinnamic-acid", created="fresh")
                self.assert_selection(result, selected, filter_value,
                                      requested, pathname=ARTICLES)

    def test_vessel_creation_selects_it_only_when_visible(self) -> None:
        vessels = "/inventory/vessels/"
        bulk = "/inventory/end-products/bulk/"
        for path in (vessels, bulk):
            for visible, flasks, selected, requested in (
                    (["1", "2"], None, "2", ["2"]),
                    (["1"], "1", "1", ["2", "1"])):
                with self.subTest(path=path, flasks=flasks):
                    result = self.refresh(
                        visible, kind="vessel", listKind="vessel",
                        pathname=path, formPath=f"{vessels}new/",
                        filterName="flask", filter=flasks or "",
                        initial="1", created="2")
                    self.assert_selection(result, selected, flasks,
                                          requested, pathname=path)

    def test_a_visible_new_order_is_selected_and_named_in_the_address(
            self) -> None:
        result = self.refresh(["P-001", "P-003"])
        self.assert_selection(result, "P-003", None, ["P-003"])

    def test_a_filtered_out_order_keeps_the_prior_running_order(self) -> None:
        result = self.refresh(["P-005", "P-002"], filter_running=True)
        self.assert_selection(result, "P-002", "running", ["P-003", "P-002"])

    def test_the_server_default_is_used_when_both_orders_are_absent(
            self) -> None:
        result = self.refresh(["P-005"], filter_running=True)
        self.assert_selection(result, "P-005", "running", ["P-003", "P-002"])

    def test_an_empty_list_clears_the_selection_but_keeps_filters(self) -> None:
        result = self.refresh([], filter_running=True)
        self.assert_selection(result, None, "running", ["P-003", "P-002"])

    def test_a_record_of_another_kind_keeps_the_prior_selection(self) -> None:
        result = self.refresh(["P-001", "P-003"], kind="item")
        self.assert_selection(result, "P-001", None, ["P-001"])


TOM_SELECT_STUB_SCRIPT = r"""
const installTomSelectStub = (context, win, doc) => {
  const created = [];
  class StubTomSelect {
    constructor(element, settings = {}) {
      this.element = element;
      this.input = element;
      this.settings = settings;
      this.options = {};
      this.optgroups = {};
      this.items = [];
      this.isOpen = false;
      this.destroyed = false;
      this.openCalls = 0;
      this.closeCalls = 0;
      this.destroyCalls = 0;
      this.clearCalls = 0;
      this.syncCalls = 0;
      this.wrapper = doc.createElement("div");
      this.wrapper.className = "ts-wrapper";
      this.control = doc.createElement("div");
      this.control.className = "ts-control";
      this.control_input = doc.createElement("input");
      this.control_input.type = "text";
      this.control.appendChild(this.control_input);
      this.wrapper.appendChild(this.control);
      if (element.parentNode) element.after(this.wrapper);
      this._loadFromSelect();
      this.control.addEventListener("click", () => this.focus());
      this.control_input.addEventListener("input", () => {
        if (this.control_input.value) this.open();
      });
      this.control.addEventListener("keydown", (event) => {
        if (event.keyCode === 40 && Object.keys(this.options).length) {
          this.open();
        }
      });
      element.tomselect = this;
      created.push({ element, settings, instance: this });
    }
    _loadFromSelect() {
      this.options = {};
      this.optgroups = {};
      for (const child of this.element.children) {
        if (child.tagName === "OPTGROUP") {
          const label = child.getAttribute("label") || "";
          this.optgroups[label] = { label };
          for (const opt of child.children) {
            if (opt.tagName === "OPTION" && opt.value !== "") {
              this.options[opt.value] = {
                value: opt.value,
                text: opt.textContent,
                optgroup: label,
                $option: opt,
              };
            }
          }
        } else if (child.tagName === "OPTION" && child.value !== "") {
          this.options[child.value] = {
            value: child.value,
            text: child.textContent,
            $option: child,
          };
        }
      }
      this.items = [...this.element.selectedOptions]
        .map((opt) => opt.value)
        .filter((val) => val !== ""
          && Object.prototype.hasOwnProperty.call(this.options, val));
    }
    open() {
      if (this.isOpen) return;
      this.openCalls += 1;
      this.isOpen = true;
    }
    close() {
      this.closeCalls += 1;
      this.isOpen = false;
    }
    focus() {
      if (doc.activeElement === this.control_input) return;
      this.control_input.focus();
      if (this.settings.openOnFocus !== false) this.open();
    }
    sync() {
      this.syncCalls += 1;
      this._loadFromSelect();
    }
    clear(silent = false) {
      this.clearCalls += 1;
      this.items = [];
      for (const opt of this.element.options) opt.selected = false;
      if (!silent) {
        this.element.dispatchEvent(new win.Event("change", { bubbles: true }));
      }
    }
    clearOptions(keep) {
      if (typeof keep === "function") {
        for (const [val, opt] of Object.entries(this.options)) {
          if (!keep(opt)) delete this.options[val];
        }
      } else {
        this.options = {};
      }
    }
    clearOptionGroups() { this.optgroups = {}; }
    addOptionGroup(id, data) { this.optgroups[id] = data; }
    addOption(data) { this.options[data.value] = data; }
    setValue(value, silent = false) {
      const wanted = (Array.isArray(value) ? value : [value])
        .map((v) => String(v))
        .filter((v) => v !== ""
          && Object.prototype.hasOwnProperty.call(this.options, v));
      this.items = this.element.multiple ? wanted : wanted.slice(0, 1);
      for (const opt of this.element.options) {
        opt.selected = this.items.includes(opt.value);
      }
      if (!silent) {
        this.element.dispatchEvent(new win.Event("change", { bubbles: true }));
      }
    }
    getValue() {
      return this.element.multiple ? [...this.items] : (this.items[0] || "");
    }
    refreshOptions() {}
    destroy() {
      this.destroyCalls += 1;
      this.destroyed = true;
      this.wrapper.remove();
      delete this.element.tomselect;
    }
  }
  StubTomSelect.created = created;
  win.TomSelect = StubTomSelect;
  context.TomSelect = StubTomSelect;
};
"""

NOTICE_TEMPLATES = """
<template id="lab-dialog-notice-failed">
  <div class="lab-dialog-notice" role="alert">
    <strong>Speichern fehlgeschlagen</strong><p>Die Eingaben bleiben.</p>
  </div>
</template>
<template id="lab-dialog-notice-session">
  <div class="lab-dialog-notice" role="alert">
    <strong>Sitzung abgelaufen</strong><p>Die Eingaben bleiben.</p>
    <a href="/accounts/login/?next=/" target="_blank">
      In neuem Tab anmelden</a>
  </div>
</template>
"""

SUBDIALOG_SCRIPT = TOM_SELECT_STUB_SCRIPT + (
    "const noticeTemplates = " + json.dumps(NOTICE_TEMPLATES) + ";\n"
) + r"""
const requests = [];
const navigation = [];
const h = createHarness({
  pathname: "/inventory/deliveries/",
  beforeLabJs: installTomSelectStub,
  fetch: async (url) => {
    requests.push(url);
    return {ok: true, text: async () => "<main></main>"};
  },
  bodyHtml: `
    <dialog id="lab-dialog" data-controller="dialog" open>
      <div id="lab-dialog-body">
        <div class="lab-dialog-head"><h2 id="lab-dialog-title">Batch</h2></div>
        <form method="post">
          <input id="id_date" name="date" value="2026-11-04">
          <div data-controller="suggested-number">
            <input id="id_number" name="number" value="LS-001" readonly
                   data-suggested-number-target="input">
            <button type="button" data-lab-action="suggested-number#unlock"
                    data-suggested-number-target="button">Ändern</button>
          </div>
          <input id="count" name="count_0" value="1">
          <a id="batch-link" data-subdialog="batch"
             href="/inventory/batches/new/?substance=cinnamic-acid">
             Neue Charge</a>
          <p class="lab-buttons"><button type="submit">Speichern</button></p>
        </form>
      </div>
    </dialog>
    <dialog id="lab-subdialog" class="lab-dialog"
            data-controller="subdialog" aria-labelledby="lab-subdialog-title">
      <div id="lab-subdialog-body"></div>
      <button class="lab-dialog-close" type="button">Schließen</button>
    </dialog>
    ${noticeTemplates}
    <template id="lab-dialog-discard">
      <div class="lab-discard" role="alert">
        <button class="lab-discard__keep">Weiter bearbeiten</button>
        <button class="lab-discard__discard">Änderungen verwerfen</button>
      </div>
    </template>
  `,
});
h.locationObj.assign = (url) => navigation.push(url);
h.locationObj.reload = () => navigation.push("reload");
await h.flush();
const parent = h.doc.getElementById("lab-dialog");
const parentBody = h.doc.getElementById("lab-dialog-body");
const draft = h.doc.getElementById("count");
const opener = h.doc.getElementById("batch-link");
const dialog = h.doc.getElementById("lab-subdialog");
const body = h.doc.getElementById("lab-subdialog-body");
draft.value = "7";
h.fire(draft, "input");

const parentIntact = () => parent.open && !parentBody.inert
  && parentBody.contains(draft) && draft.value === "7"
  && !parent.querySelector(".lab-discard");
const click = (node) => h.fire(node, "click", {button: 0});
const openBatch = async (beforeFields = "") => {
  click(opener);
  const parsed = new h.context.DOMParser().parseFromString(`
    <div class="lab-dialog-head"><h2 id="lab-subdialog-title">Batch</h2></div>
    <form method="post" action="${opener.href}"
          hx-post="${opener.href}" hx-target="#lab-subdialog-body"
          hx-disable="#lab-subdialog button">
      ${beforeFields}
      <input id="id_sub_date" name="date">
      <select id="id_sub_substance" name="substance"
              data-controller="searchable-choice">
        <option value="cinnamic-acid">Zimtsäure</option>
      </select>
      <p class="lab-buttons">
        <button type="submit">Speichern</button>
        <a href="/inventory/batches/">Abbrechen</a>
      </p>
    </form>
  `, "text/html");
  body.replaceChildren(...[...parsed.body.childNodes].map(
    (node) => h.doc.adoptNode(node)));
  h.swapped(h.requestContext(body, body));
  await h.flush();
  return body.querySelector("form");
};
const prompt = () => dialog.querySelector(".lab-discard");
const escape = (target) => {
  const key = h.fire(target, "keydown", {key: "Escape"});
  if (!key.defaultPrevented && dialog.open) {
    const cancel = h.fire(dialog, "cancel", {bubbles: false});
    if (!cancel.defaultPrevented) dialog.close();
  }
};
"""


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class SubdialogControllerTests(SimpleTestCase):

    def test_the_shell_places_the_dialogs_side_by_side(self) -> None:
        root = parse(render_to_string("orgsyndb_web/base.html"))
        parent = root.find("dialog", id="lab-dialog")
        child = root.find("dialog", id="lab-subdialog")
        self.assertIsNotNone(parent)
        self.assertIsNotNone(child)
        self.assertIs(child.parent, parent.parent)
        self.assertEqual(child.get("data-controller"), "subdialog")
        self.assertEqual(child.get("aria-labelledby"), "lab-subdialog-title")
        self.assertIsNotNone(child.find(id="lab-subdialog-body"))

    def test_the_dirty_parent_does_not_confirm_the_subdialog_get(
            self) -> None:
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
let parentConfig = 0;
parent.addEventListener("htmx:config:request", () => { parentConfig += 1; });
const ajax = h.context.htmx.ajax;
h.context.htmx.ajax = (method, url, opts) => {
  ajax(method, url, opts);
  const source = opts.source || opener;
  h.requestEvent("htmx:config:request",
                 h.requestContext(source, opts.target, method, url));
  return Promise.resolve();
};
const clickEvent = click(opener);
const calls = h.htmxCalls.filter((call) => call.kind === "ajax");
const request = calls[0];
process.stdout.write(JSON.stringify({
  clickPrevented: clickEvent.defaultPrevented,
  calls: calls.length,
  method: request?.method,
  urlMatches: request?.url === opener.href,
  sourceMatches: request?.opts.source === body,
  targetMatches: request?.opts.target === body,
  parentConfig,
  parentIntact: parentIntact(),
}));
""")
        self.assertEqual(result, {
            "clickPrevented": True, "calls": 1, "method": "GET",
            "urlMatches": True, "sourceMatches": True, "targetMatches": True,
            "parentConfig": 0, "parentIntact": True,
        })

    def test_escape_closes_an_unchanged_subdialog(self) -> None:
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
await openBatch();
const opened = dialog.open;
escape(body.querySelector("input"));
process.stdout.write(JSON.stringify({
  opened, stillOpen: dialog.open, prompt: Boolean(prompt()),
  parentIntact: parentIntact(),
}));
""")
        self.assertEqual(result, {
            "opened": True, "stillOpen": False, "prompt": False,
            "parentIntact": True,
        })

    def test_escape_asks_before_discarding_a_changed_batch(self) -> None:
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
await openBatch();
const field = body.querySelector("input");
field.value = "2026-11-03";
h.fire(field, "change");
escape(field);
const keep = prompt()?.querySelector(".lab-discard__keep");
const discard = prompt()?.querySelector(".lab-discard__discard");
const asked = dialog.open && Boolean(keep && discard);
const keepFocused = Boolean(keep) && h.doc.activeElement === keep;
if (discard) click(discard);
process.stdout.write(JSON.stringify({
  asked, keepFocused, closed: !dialog.open, parentIntact: parentIntact(),
}));
""")
        self.assertEqual(result, {
            "asked": True, "keepFocused": True, "closed": True,
            "parentIntact": True,
        })

    def test_escape_closes_tom_select_before_the_subdialog(self) -> None:
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
await openBatch();
const ts = body.querySelector("select").tomselect;
ts.open();
ts.focus();
escape(ts.control_input);
const afterPicker = {
  pickerOpen: ts.isOpen, dialogOpen: dialog.open, prompt: Boolean(prompt()),
};
escape(ts.control_input);
process.stdout.write(JSON.stringify({
  afterPicker, closed: !dialog.open, parentIntact: parentIntact(),
}));
""")
        self.assertEqual(result, {
            "afterPicker": {
                "pickerOpen": False, "dialogOpen": True, "prompt": False,
            },
            "closed": True, "parentIntact": True,
        })

    def test_an_error_summary_jump_focuses_the_subdialog_field(self) -> None:
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
await openBatch(`
  <div class="lab-error-summary">
    <a href="#id_sub_date">Datum</a>
  </div>
`);
const jump = body.querySelector(".lab-error-summary a");
jump.focus();
const event = click(jump);
process.stdout.write(JSON.stringify({
  prevented: event.defaultPrevented,
  focused: h.doc.activeElement.id,
  parentIntact: parentIntact(),
}));
""")
        self.assertEqual(result, {
            "prevented": True, "focused": "id_sub_date", "parentIntact": True,
        })

    def test_a_failed_load_preserves_the_parent_draft(self) -> None:
        for status in (500, 0):
            with self.subTest(status=status):
                result = run_node_test(
                    f"const status = {status};\n"
                    + SUBDIALOG_SCRIPT + r"""
click(opener);
h.failed(h.requestContext(body, body, "GET", opener.href), status);
await h.flush();
process.stdout.write(JSON.stringify({
  closed: !dialog.open, parentIntact: parentIntact(),
  navigation,
  notice: parentBody.querySelector(".lab-dialog-notice strong")
    ?.textContent ?? null,
}));
""")
                self.assertEqual(result, {
                    "closed": True, "parentIntact": True, "navigation": [],
                    "notice": "Speichern fehlgeschlagen",
                })

    def test_a_failed_post_leaves_the_parent_and_allows_cancelling(
            self) -> None:
        for status in (500, 0):
            with self.subTest(status=status):
                result = run_node_test(
                    f"const status = {status};\n"
                    + SUBDIALOG_SCRIPT + r"""
const form = await openBatch();
const opened = dialog.open;
const post = h.requestContext(form, body, "POST");
h.requestEvent("htmx:before:request", post);
h.failed(post, status);
await h.flush();
const unlocked = !dialog.inert && !body.inert
  && !form.querySelector("button").disabled;
if (dialog.open) {
  click(form.querySelector(".lab-buttons a"));
  const discard = prompt()?.querySelector(".lab-discard__discard");
  if (discard) click(discard);
}
process.stdout.write(JSON.stringify({
  opened, unlocked, closed: !dialog.open, parentIntact: parentIntact(),
  navigation,
}));
""")
                self.assertEqual(result, {
                    "opened": True, "unlocked": True, "closed": True,
                    "parentIntact": True, "navigation": [],
                })

    def test_saving_notifies_the_opener_and_leaves_the_page_in_place(
            self) -> None:
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
const number = parentBody.querySelector('input[name="number"]');
const changeButton = parentBody.querySelector(
  '[data-suggested-number-target="button"]');
const form = await openBatch();
const opened = dialog.open;
const detail = {
  batch: 21, label: "KL9901", substance: "cinnamic-acid",
  substance_label: "Zimtsäure",
};
const saved = [];
parent.addEventListener("lab:subdialog-saved", (event) => {
  saved.push({onOpener: event.target === opener, detail: event.detail});
});
form.querySelector("input").focus();
h.fireCustom(form, "lab-saved", detail);
await h.flush();
process.stdout.write(JSON.stringify({
  opened, closed: !dialog.open, parentIntact: parentIntact(), saved,
  parentNumber: {
    present: parentBody.contains(number) && parentBody.contains(changeButton),
    value: number.value, locked: number.readOnly, hidden: changeButton.hidden,
  },
  focusOnOpener: h.doc.activeElement === opener,
  requests, navigation,
}));
""")
        self.assertEqual(result, {
            "opened": True, "closed": True, "parentIntact": True,
            "parentNumber": {
                "present": True, "value": "LS-001", "locked": True,
                "hidden": False,
            },
            "saved": [{
                "onOpener": True,
                "detail": {
                    "batch": 21, "label": "KL9901",
                    "substance": "cinnamic-acid",
                    "substance_label": "Zimtsäure",
                },
            }],
            "focusOnOpener": True, "requests": [], "navigation": [],
        })



@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class SubdialogSelectControllerTests(SimpleTestCase):

    def test_saving_an_article_updates_the_picker_and_its_batches(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  pathname: "/inventory/end-products/",
  beforeLabJs: (context, win) => {
    win.getComputedStyle = () => ({ getPropertyValue: () => "ltr" });
    vm.runInContext(fs.readFileSync(process.argv[3], "utf8"), context,
                    { filename: process.argv[3] });
  },
  bodyHtml: `
    <dialog id="lab-dialog" data-controller="dialog" open>
      <div id="lab-dialog-body">
        <form id="item-form">
          <div class="lab-input-action" data-controller="subdialog-select">
            <select id="article" name="article"
                    data-controller="searchable-choice">
              <option value=""></option>
              <option value="cinnamic-acid" data-substance="cinnamic-acid"
                      selected>CH-0012 · Zimtsäure</option>
            </select>
            <a id="article-link" data-subdialog
               href="/inventory/end-products/new-article/">Neuer Artikel</a>
          </div>
          <select id="batch" name="batch" data-controller="batch-narrow"
                  data-batch-for="article">
            <option value="">unbekannt</option>
            <optgroup label="Cinnamic acid" data-substance="cinnamic-acid">
              <option value="old" selected>KL0001</option>
            </optgroup>
            <optgroup label="Acetophenone" data-substance="acetophenone">
              <option value="new">KL0002</option>
            </optgroup>
          </select>
          <input name="size" value="10">
          <p class="lab-buttons"><a href="/">Abbrechen</a></p>
        </form>
      </div>
    </dialog>
    <dialog id="lab-subdialog" data-controller="subdialog">
      <div id="lab-subdialog-body"></div>
    </dialog>
    <template id="lab-dialog-discard">
      <div class="lab-discard">
        <button class="lab-discard__keep">Weiter bearbeiten</button>
        <button class="lab-discard__discard">Änderungen verwerfen</button>
      </div>
    </template>
  `,
});
await h.flush();
const form = h.doc.getElementById("item-form");
const article = h.doc.getElementById("article");
const picker = article.tomselect;
const batch = h.doc.getElementById("batch");
const subdialog = h.doc.getElementById("lab-subdialog");
const body = h.doc.getElementById("lab-subdialog-body");
const offered = () => [...batch.querySelectorAll("optgroup")]
  .filter((group) => !group.hidden && !group.disabled)
  .flatMap((group) => [...group.querySelectorAll("option")])
  .map((option) => option.value);
const before = {
  value: picker.getValue(), batch: batch.value, offered: offered(),
};

let registeredNativeOption = false;
const addOption = picker.addOption.bind(picker);
picker.addOption = (data, ...args) => {
  if (data.value === "acetophenone") {
    registeredNativeOption = Boolean(data.$option)
      && article.contains(data.$option)
      && data.$option.dataset.substance === "acetophenone";
  }
  return addOption(data, ...args);
};
const changes = [];
form.addEventListener("change", (event) => {
  if (event.target === article) changes.push(article.value);
});
h.fire(h.doc.getElementById("article-link"), "click", {button: 0});
const child = h.doc.createElement("form");
body.appendChild(child);
h.swapped(h.requestContext(body, body));
const opened = subdialog.open;
h.fireCustom(child, "lab-saved", {
  key: "acetophenone", label: "CH-0002 · Acetophenon", substance: "acetophenone",
});
await h.flush();

const options = [...article.options].filter((o) => o.value === "acetophenone");
const option = options[0];
h.fire(form.querySelector(".lab-buttons a"), "click", {button: 0});
process.stdout.write(JSON.stringify({
  before, opened, closed: !subdialog.open, changes,
  address: h.locationObj.pathname,
  count: options.length, label: option?.textContent ?? null,
  substance: option?.dataset.substance ?? null, registeredNativeOption,
  sameNativeOption: Boolean(option)
    && picker.options.acetophenone?.$option === option,
  nativeValue: article.value, pickerValue: picker.getValue(),
  batchValue: batch.value, offered: offered(),
  size: form.querySelector('input[name="size"]').value,
  dirty: Boolean(form.querySelector(".lab-discard")),
}));
""")
        self.assertEqual(result, {
            "before": {"value": "cinnamic-acid", "batch": "old",
                       "offered": ["old"]},
            "opened": True, "closed": True, "changes": ["acetophenone"],
            "address": "/inventory/end-products/",
            "count": 1, "label": "CH-0002 · Acetophenon",
            "substance": "acetophenone", "registeredNativeOption": True,
            "sameNativeOption": True,
            "nativeValue": "acetophenone", "pickerValue": "acetophenone",
            "batchValue": "", "offered": ["new"], "size": "10", "dirty": True,
        })

    def test_a_native_substance_choice_accepts_a_saved_substance(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <form id="form">
      <div data-controller="subdialog-select">
        <select name="substance"><option value=""></option></select>
        <a data-subdialog href="/registry/substances/new/">Neue Substanz</a>
      </div>
    </form>
  `,
});
await h.flush();
const form = h.doc.getElementById("form");
const select = form.querySelector("select");
const changes = [];
form.addEventListener("change", (event) => {
  if (event.target === select) changes.push(select.value);
});
h.fireCustom(form.querySelector("a"), "lab:subdialog-saved", {
  key: "ethyl-acetate", label: "Ethylacetat · ethyl-acetate",
});
const option = select.selectedOptions[0];
process.stdout.write(JSON.stringify({
  value: option.value, label: option.textContent,
  substance: option.dataset.substance ?? null, changes,
}));
""")
        self.assertEqual(result, {
            "value": "ethyl-acetate", "label": "Ethylacetat · ethyl-acetate",
            "substance": None, "changes": ["ethyl-acetate"],
        })


DELIVERY_BATCH_SCRIPT = TOM_SELECT_STUB_SCRIPT + r"""
const picker = withTomSelect ? " searchable-choice" : "";
const row = (index, item, batch) => `
  <tr data-row-index="${index}">
    <td><select name="item_${index}">
      <option value="">–</option>
      <option value="1" data-substance="cinnamic-acid"
              ${item === "1" ? "selected" : ""}>Zimtsäure</option>
      <option value="2" data-substance="acetophenone"
              ${item === "2" ? "selected" : ""}>Acetophenon</option>
    </select></td>
    <td class="note-line-batch">
      <select name="batch_${index}" data-batch-for="item_${index}"
              data-controller="batch-narrow${picker}">
        <option value="">–</option>
        <optgroup label="Acetophenon" data-substance="acetophenone">
          <option value="11" ${batch ? "selected" : ""}>AP1</option>
        </optgroup>
      </select>
      <span class="lab-action-new" ${item ? "" : "hidden"}>
        <span class="lab-action-or">oder</span>
        <a class="note-line-new-batch lab-button--new" data-subdialog="batch"
           ${item ? 'href="/inventory/batches/new/"' : ""}>Neue Charge</a>
      </span>
    </td>
  </tr>
`;
const action = "/inventory/deliveries/open/new/?item=1&item=2";
const previews = [];
const h = createHarness({
  pathname: "/inventory/deliveries/",
  search: "?selected=42",
  beforeLabJs(context, win, doc) {
    if (withTomSelect) installTomSelectStub(context, win, doc);
    context.AbortController = AbortController;
    context.FormData = class extends URLSearchParams {
      constructor(form) {
        super(form.elements.filter((field) => field.name)
          .map((field) => [field.name, field.value]));
      }
    };
  },
  fetch: async (url, opts) => {
    previews.push({url, fields: Object.fromEntries(opts.body)});
    return {ok: true, text: async () => ""};
  },
  bodyHtml: `
    <form action="${action.replace("&", "&amp;")}"
          data-controller="delivery-rows">
      <div data-delivery-rows-target="bar">
        <button type="button" class="note-lines-add"
                data-delivery-rows-target="add"
                data-lab-action="delivery-rows#add">Zeile hinzufügen</button>
      </div>
      <table><tbody data-delivery-rows-target="body">
        ${row(0, "1", false)}
        ${row(1, "2", true)}
      </tbody></table>
      <template data-delivery-rows-target="template">
        ${row("__n__", "", false)}
      </template>
    </form>
  `,
});
await h.flush();
const form = h.doc.querySelector("form");
const field = (name) => form.elements.namedItem(name);
const item0 = field("item_0");
const batch0 = field("batch_0");
const batch1 = field("batch_1");
const link = item0.closest("tr").querySelector(".note-line-new-batch");
const template = form.querySelector("template").content;
const choose = (item, value) => {
  item.value = value;
  h.fire(item, "change");
};
const save = () => h.fireCustom(link, "lab:subdialog-saved", {
  batch: 21, label: "KL9901", substance: "cinnamic-acid",
  substance_label: "Zimtsäure",
});
const groupOf = (select) =>
  select.querySelector('optgroup[data-substance="cinnamic-acid"]');
const newOption = (select) => select.querySelector('option[value="21"]');
const values = (select) => ({
  native: select.value, picker: select.tomselect?.getValue() ?? null,
});
"""


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class DeliveryRowBatchControllerTests(SimpleTestCase):

    def batch_flow(self, script: str, *, with_tom_select: bool = True
                   ) -> dict:
        return run_node_test(
            f"const withTomSelect = {json.dumps(with_tom_select)};\n"
            + DELIVERY_BATCH_SCRIPT + script)

    def test_selecting_an_item_updates_the_link_to_the_forms_action(
            self) -> None:
        result = self.batch_flow(r"""
const actionGroup = link.closest(".lab-action-new");
const linkState = () => ({
  hidden: actionGroup.hidden,
  path: link.href ? new URL(link.href).pathname : null,
  params: link.href ? Object.fromEntries(new URL(link.href).searchParams)
    : null,
});
choose(item0, "");
const empty = actionGroup.hidden;
choose(item0, "1");
const first = linkState();
choose(item0, "2");
const second = linkState();
choose(item0, "");
const cleared = actionGroup.hidden;
await h.flush();
process.stdout.write(JSON.stringify({empty, first, second, cleared}));
""", with_tom_select=False)
        action = "/inventory/deliveries/open/new/?item=1&item=2"
        self.assertEqual(result, {
            "empty": True,
            "first": {
                "hidden": False, "path": "/inventory/batches/new/",
                "params": {"substance": "cinnamic-acid", "next": action},
            },
            "second": {
                "hidden": False, "path": "/inventory/batches/new/",
                "params": {"substance": "acetophenone", "next": action},
            },
            "cleared": True,
        })

    def test_the_first_batch_is_selected_and_offered_in_later_rows(
            self) -> None:
        for with_picker in (False, True):
            with self.subTest(tom_select=with_picker):
                result = self.batch_flow(r"""
const missingGroup = !groupOf(batch0);
save();
await h.flush();
const selected = values(batch0);
const otherSelection = values(batch1);
const templateBatch = template.querySelector('select[name^="batch_"]');
const applied = {
  group: groupOf(batch0)?.label ?? null,
  option: groupOf(batch0)?.querySelector("option")?.textContent ?? null,
  inOtherRow: !!groupOf(batch1)?.querySelector('option[value="21"]'),
  inTemplate: !!groupOf(templateBatch)?.querySelector('option[value="21"]'),
};
const preview = previews.at(-1);
const posted = preview?.url === action
  && preview.fields.preview === "1"
  && preview.fields.batch_0 === "21" && preview.fields.batch_1 === "11";

h.fire(form.querySelector(".note-lines-add"), "click", {button: 0});
await h.flush();
const batch2 = field("batch_2");
choose(field("item_2"), "1");
const group = groupOf(batch2);
const offered = Boolean(group && !group.hidden && !group.disabled
  && group.contains(newOption(batch2))
  && (!batch2.tomselect || batch2.tomselect.options["21"]));
await h.flush();
process.stdout.write(JSON.stringify({
  missingGroup, selected, otherSelection, applied,
  posted: Boolean(posted), offered, addedRow: values(batch2),
}));
""", with_tom_select=with_picker)
                self.assertEqual(result, {
                    "missingGroup": True,
                    "selected": {
                        "native": "21",
                        "picker": "21" if with_picker else None,
                    },
                    "otherSelection": {
                        "native": "11",
                        "picker": "11" if with_picker else None,
                    },
                    "applied": {
                        "group": "Zimtsäure", "option": "KL9901",
                        "inOtherRow": True, "inTemplate": True,
                    },
                    "posted": True, "offered": True,
                    "addedRow": {
                        "native": "", "picker": "" if with_picker else None,
                    },
                })

    def test_switching_substances_restores_the_new_batch_to_its_group(
            self) -> None:
        result = self.batch_flow(r"""
save();
const option = newOption(batch0);
// Tom Select can move the selected native option to the select root.
if (option) batch0.appendChild(option);
choose(item0, "2");
const away = {
  value: values(batch0),
  offered: Boolean(batch0.tomselect.options["21"]),
  inGroup: Boolean(groupOf(batch0)?.contains(option)),
};
choose(item0, "1");
const back = {
  offered: Boolean(batch0.tomselect.options["21"]),
  inGroup: Boolean(groupOf(batch0)?.contains(option)),
};
batch0.tomselect.setValue("21");
await h.flush();
process.stdout.write(JSON.stringify({
  away, back, selected: values(batch0), other: values(batch1),
}));
""")
        self.assertEqual(result, {
            "away": {
                "value": {"native": "", "picker": ""},
                "offered": False, "inGroup": True,
            },
            "back": {"offered": True, "inGroup": True},
            "selected": {"native": "21", "picker": "21"},
            "other": {"native": "11", "picker": "11"},
        })

    def test_saving_a_batch_of_another_substance_keeps_the_selection(
            self) -> None:
        result = self.batch_flow(r"""
choose(item0, "2");
batch0.tomselect.setValue("11");
save();
await h.flush();
const group = groupOf(batch0);
process.stdout.write(JSON.stringify({
  selected: values(batch0),
  inOtherGroup: Boolean(group?.contains(newOption(batch0))),
  offered: Boolean(batch0.tomselect.options["21"]),
}));
""")
        self.assertEqual(result, {
            "selected": {"native": "11", "picker": "11"},
            "inOtherGroup": True, "offered": False,
        })


PICKER_DIALOG_SCRIPT = TOM_SELECT_STUB_SCRIPT + r"""
const h = createHarness({
  pathname: "/inventory/items/1/",
  bodyHtml: shell,
  beforeLabJs: installTomSelectStub,
});
await h.flush();
const dialog = h.doc.getElementById("lab-dialog");
const body = h.doc.getElementById("lab-dialog-body");
const opener = h.doc.createElement("a");
opener.setAttribute("href", "/inventory/end-products/new/");
opener.setAttribute("data-dialog", "");
h.doc.body.appendChild(opener);
h.fire(opener, "click", {button: 0});
const openForm = async (formHtml) => {
  const parsed = new h.context.DOMParser().parseFromString(
    formHtml, "text/html");
  body.replaceChildren(
    ...[...parsed.body.childNodes].map((node) => h.doc.adoptNode(node)));
  h.swapped(h.requestContext(body, body));
  await h.flush();
};
const button = (label) => [...dialog.querySelectorAll("button")]
  .find((element) => element.textContent.trim() === label
    && !element.closest("[hidden]"));
const promptOpen = () => Boolean(
  button("Weiter bearbeiten") && button("Änderungen verwerfen"));
const escapeFrom = (target) => {
  let seenByDialog = false;
  const watch = (event) => {
    if (event.key === "Escape") seenByDialog = true;
  };
  dialog.addEventListener("keydown", watch);
  const ev = h.fire(target, "keydown", {key: "Escape"});
  dialog.removeEventListener("keydown", watch);
  if (seenByDialog && !ev.defaultPrevented && dialog.open) {
    const cancel = h.fire(dialog, "cancel", {bubbles: false, cancelable: true});
    if (!cancel.defaultPrevented) dialog.close();
  }
  return { seenByDialog, prevented: ev.defaultPrevented };
};
"""


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class SearchableChoiceControllerTests(SimpleTestCase):
    """Lifecycle, settings, score, native events, Escape and batch-narrow
    resync for the ``searchable-choice`` Stimulus controller (web-app:
    Searchable choices)."""

    def picker_flow(self, script: str) -> dict:
        with override("de"):
            shell = render_to_string("orgsyndb_web/base.html")
        return run_node_test(
            f"const shell = {json.dumps(shell)};\n"
            + PICKER_DIALOG_SCRIPT + script)

    def test_every_picker_starts_closed(self) -> None:
        """Scenarios: A chosen picker starts closed; An empty picker
        starts closed."""
        result = self.picker_flow(r"""
const article = `
  <form><select name="article" data-controller="searchable-choice">
    <option value=""></option>
    <option value="cinnamic-acid" selected>CH-0012 · Zimtsäure</option>
    <option value="aspirin">Aspirin</option>
  </select></form>`;
const states = {};
for (const action of ["click", "type", "down"]) {
  await openForm(article);
  const select = body.querySelector("select");
  const ts = select.tomselect;
  const initial = ts.openCalls;
  // The dialog puts its first focus on the select.
  select.focus();
  h.fire(select, "focus", {bubbles: false});
  const focused = ts.openCalls;
  if (action === "click") {
    h.fire(ts.control, "mousedown", {button: 0});
    h.fire(ts.control, "mouseup", {button: 0});
    h.fire(ts.control, "click", {button: 0});
  }
  if (action === "type") {
    ts.control_input.value = "aspirin";
    h.fire(ts.control_input, "input");
  }
  if (action === "down") {
    h.fire(ts.control_input, "keydown", {key: "ArrowDown", keyCode: 40});
  }
  states[action] = [ts.settings.openOnFocus ?? null, ts.getValue(),
                    initial, focused, ts.openCalls, ts.isOpen];
}
const empty = {};
for (const action of ["click", "type", "down"]) {
  await openForm(article.replace(" selected", ""));
  const select = body.querySelector("select");
  const ts = select.tomselect;
  select.focus();
  h.fire(select, "focus", {bubbles: false});
  const focused = [ts.openCalls, ts.isOpen, ts.control_input.value];
  if (action === "click") {
    h.fire(ts.control, "mousedown", {button: 0});
    h.fire(ts.control, "mouseup", {button: 0});
    h.fire(ts.control, "click", {button: 0});
  }
  if (action === "type") {
    ts.control_input.value = "aspirin";
    h.fire(ts.control_input, "input");
  }
  if (action === "down") {
    h.fire(ts.control_input, "keydown", {key: "ArrowDown", keyCode: 40});
  }
  empty[action] = [ts.settings.openOnFocus ?? null, ts.getValue(),
                   ...focused, ts.isOpen];
}
process.stdout.write(JSON.stringify({states, empty}));
""")
        interaction = [False, "cinnamic-acid", 0, 0, 1, True]
        self.assertEqual(result, {
            "states": dict.fromkeys(("click", "type", "down"), interaction),
            "empty": dict.fromkeys(
                ("click", "type", "down"), [False, "", 0, False, "", True]),
        })

    def test_lifecycle_connect_disconnect_and_multiple_removable_items(
            self) -> None:
        result = run_node_test(TOM_SELECT_STUB_SCRIPT + r"""
const h = createHarness({
  beforeLabJs: installTomSelectStub,
  bodyHtml: `
    <form id="sub-form">
      <select id="single" name="substance" data-controller="searchable-choice">
        <option value=""></option>
        <option value="cinnamic-acid">Zimtsäure</option>
      </select>
      <select id="multi" name="chemical_classes" multiple
              data-controller="searchable-choice">
        <option value="carbonyl">Carbonylverbindungen</option>
        <option value="ketones" selected>Carbonylverbindungen › Ketone</option>
      </select>
    </form>
  `,
});
await h.flush();
const form = h.doc.getElementById("sub-form");
const single = h.doc.getElementById("single");
const multi = h.doc.getElementById("multi");
const createdIds = h.win.TomSelect.created.map((call) => call.element.id);
const settingsOf = (inst) => ({
  create: inst.settings.create,
  maxOptions: inst.settings.maxOptions,
  sortField: inst.settings.sortField,
  lockOptgroupOrder: inst.settings.lockOptgroupOrder,
  plugins: inst.settings.plugins || null,
});
const singleInst = single.tomselect;
const multiInst = multi.tomselect;
const singleSettings = settingsOf(singleInst);
const multiSettings = settingsOf(multiInst);
single.remove();
await h.flush();
const afterSingleDisconnect = {
  singleDestroyed: singleInst.destroyCalls === 1 && singleInst.destroyed,
  singleCleared: !single.tomselect
    && !singleInst.wrapper.isConnected
    && form.querySelectorAll(".ts-wrapper").length === 1,
  multiStillAlive: Boolean(multi.tomselect) && multiInst.destroyCalls === 0,
};
multi.remove();
await h.flush();
process.stdout.write(JSON.stringify({
  createdIds,
  singleSettings,
  multiSettings,
  afterSingleDisconnect,
  multiDestroyed: multiInst.destroyCalls === 1 && !multi.tomselect,
}));
""")
        self.assertEqual(result, {
            "createdIds": ["single", "multi"],
            "singleSettings": {
                "create": False,
                "maxOptions": None,
                "sortField": [{"field": "$order"}],
                "lockOptgroupOrder": True,
                "plugins": None,
            },
            "multiSettings": {
                "create": False,
                "maxOptions": None,
                "sortField": [{"field": "$order"}],
                "lockOptgroupOrder": True,
                "plugins": ["remove_button"],
            },
            "afterSingleDisconnect": {
                "singleDestroyed": True,
                "singleCleared": True,
                "multiStillAlive": True,
            },
            "multiDestroyed": True,
        })

    def test_native_events_no_free_text_and_dialog_dirty_state(self) -> None:
        result = self.picker_flow(r"""
await openForm(`
  <form>
    <select id="sub" name="substance" data-controller="searchable-choice">
      <option value=""></option>
      <option value="cinnamic-acid">(E)-Zimtsäure · CH-0012 · cinnamic-acid</option>
      <option value="acetophenone">Acetophenone · acetophenone</option>
    </select>
    <div class="lab-buttons"><a href="/">Abbrechen</a></div>
  </form>
`);
const sub = h.doc.getElementById("sub");
const ts = sub.tomselect;
let changes = 0;
sub.addEventListener("change", () => { changes += 1; });
ts.control_input.value = "no-such-substance";
h.fire(ts.control_input, "input");
const afterSearchInput = {
  create: ts.settings.create,
  value: sub.value,
  changes,
};
h.fire(dialog.querySelector(".lab-buttons a"), "click", {button: 0});
const promptAfterSearch = promptOpen();
const openAfterSearchCancel = dialog.open;
h.fire(opener, "click", {button: 0});
await openForm(`
  <form>
    <select id="sub" name="substance" data-controller="searchable-choice">
      <option value=""></option>
      <option value="cinnamic-acid">(E)-Zimtsäure · CH-0012 · cinnamic-acid</option>
      <option value="acetophenone">Acetophenone · acetophenone</option>
    </select>
    <div class="lab-buttons"><a href="/">Abbrechen</a></div>
  </form>
`);
const sub2 = h.doc.getElementById("sub");
sub2.value = "cinnamic-acid";
h.fire(sub2, "change");
h.fire(dialog.querySelector(".lab-buttons a"), "click", {button: 0});
process.stdout.write(JSON.stringify({
  afterSearchInput,
  promptAfterSearch,
  openAfterSearchCancel,
  promptAfterNativeChange: promptOpen(),
  openAfterNativeChangeCancel: dialog.open,
}));
""")
        self.assertEqual(result, {
            "afterSearchInput": {
                "create": False,
                "value": "",
                "changes": 0,
            },
            "promptAfterSearch": False,
            "openAfterSearchCancel": False,
            "promptAfterNativeChange": True,
            "openAfterNativeChangeCancel": True,
        })

    def test_search_preserves_native_order_groups_and_literal_substring(
            self) -> None:
        result = run_node_test(TOM_SELECT_STUB_SCRIPT + r"""
const h = createHarness({
  beforeLabJs: installTomSelectStub,
  bodyHtml: `
    <form>
      <select id="item-0" name="item_0" data-controller="searchable-choice">
        <option value=""></option>
        <option value="10">CH-0020 · 100 mg · (E)-Zimtsäure</option>
        <option value="20">CH-0012 · 100 mg Zimt</option>
        <option value="30">CH-0001 · Acetophenon · Zimt</option>
      </select>
    </form>
  `,
});
await h.flush();
const ts = h.doc.getElementById("item-0").tomselect;
const options = [
  { value: "10", text: "CH-0020 · 100 mg · (E)-Zimtsäure" },
  { value: "20", text: "CH-0012 · 100 mg Zimt" },
  { value: "30", text: "CH-0001 · Acetophenon · Zimt" },
  { value: "40", text: "CH-0002 · Acetophenon" },
];
const matched = (query) => {
  const scorer = ts.settings.score(query);
  return options.filter((opt) => scorer(opt) > 0).map((opt) => opt.value);
};
process.stdout.write(JSON.stringify({
  sortField: ts.settings.sortField,
  lockOptgroupOrder: ts.settings.lockOptgroupOrder,
  maxOptions: ts.settings.maxOptions,
  empty: matched(""),
  zimt: matched("zimt"),
  upper: matched("ZIMTSÄURE"),
  phraseWithSpaces: matched("100 mg zimt"),
  spacedMiss: matched("mg zimt aceto"),
}));
""")
        self.assertEqual(result, {
            "sortField": [{"field": "$order"}],
            "lockOptgroupOrder": True,
            "maxOptions": None,
            "empty": ["10", "20", "30", "40"],
            "zimt": ["10", "20", "30"],
            "upper": ["10"],
            "phraseWithSpaces": ["20"],
            "spacedMiss": [],
        })

    def test_escape_in_a_changed_dialog(self) -> None:
        """Scenario: Escape in a changed dialog."""
        result = self.picker_flow(r"""
await openForm(`
  <form>
    <input id="note" name="note" type="text">
    <select id="sub" name="substance" data-controller="searchable-choice">
      <option value=""></option>
      <option value="cinnamic-acid">Zimtsäure</option>
    </select>
    <div class="lab-buttons"><a href="/">Abbrechen</a></div>
  </form>
`);
const note = h.doc.getElementById("note");
note.value = "changed";
h.fire(note, "input");
const sub = h.doc.getElementById("sub");
const ts = sub.tomselect;
ts.open();
ts.control_input.focus();
const first = escapeFrom(ts.control_input);
const afterFirst = {
  ...first,
  dropdownOpen: ts.isOpen,
  closeCalls: ts.closeCalls,
  dialogOpen: dialog.open,
  prompt: promptOpen(),
  focusInChoice: ts.wrapper.contains(h.doc.activeElement),
};
const second = escapeFrom(ts.control_input);
const afterSecond = {
  ...second,
  dialogOpen: dialog.open,
  prompt: promptOpen(),
};
process.stdout.write(JSON.stringify({ afterFirst, afterSecond }));
""")
        self.assertEqual(result, {
            "afterFirst": {
                "seenByDialog": False,
                "prevented": True,
                "dropdownOpen": False,
                "closeCalls": 1,
                "dialogOpen": True,
                "prompt": False,
                "focusInChoice": True,
            },
            "afterSecond": {
                "seenByDialog": True,
                "prevented": True,
                "dialogOpen": True,
                "prompt": True,
            },
        })

    def test_escape_in_an_unchanged_dialog(self) -> None:
        """Scenario: Escape in an unchanged dialog."""
        result = self.picker_flow(r"""
await openForm(`
  <form>
    <select id="sub" name="substance" data-controller="searchable-choice">
      <option value=""></option>
      <option value="cinnamic-acid">Zimtsäure</option>
    </select>
    <div class="lab-buttons"><a href="/">Abbrechen</a></div>
  </form>
`);
const sub = h.doc.getElementById("sub");
const ts = sub.tomselect;
ts.open();
ts.control_input.focus();
ts.control_input.value = "zimt";
h.fire(ts.control_input, "input");
const first = escapeFrom(ts.control_input);
const afterFirst = {
  ...first,
  dropdownOpen: ts.isOpen,
  closeCalls: ts.closeCalls,
  dialogOpen: dialog.open,
  prompt: promptOpen(),
};
const second = escapeFrom(ts.control_input);
const afterSecond = {
  ...second,
  dialogOpen: dialog.open,
  prompt: promptOpen(),
};
process.stdout.write(JSON.stringify({ afterFirst, afterSecond }));
""")
        self.assertEqual(result, {
            "afterFirst": {
                "seenByDialog": False,
                "prevented": True,
                "dropdownOpen": False,
                "closeCalls": 1,
                "dialogOpen": True,
                "prompt": False,
            },
            "afterSecond": {
                "seenByDialog": True,
                "prevented": False,
                "dialogOpen": False,
                "prompt": False,
            },
        })

    def test_resync_after_batch_narrow_on_delivery_rows(self) -> None:
        """Scenario: Batches narrowed to the item & Typing narrows a choice."""
        result = run_node_test(TOM_SELECT_STUB_SCRIPT + r"""
const h = createHarness({
  beforeLabJs: installTomSelectStub,
  bodyHtml: `
    <form id="note-form">
      <select id="item-0" name="item_0" data-controller="searchable-choice">
        <option value=""></option>
        <option value="i-ca" data-substance="cinnamic-acid" selected>CA</option>
        <option value="i-ap" data-substance="acetophenone">AP</option>
      </select>
      <select id="batch-0" name="batch_0"
              data-controller="batch-narrow searchable-choice"
              data-batch-for="item_0">
        <option value=""></option>
        <optgroup label="Acetophenone" data-substance="acetophenone">
          <option value="b0-ap">AP1</option>
          <option value="b0-ap-dis" disabled>AP-disabled</option>
        </optgroup>
        <optgroup label="Cinnamic" data-substance="cinnamic-acid">
          <option value="b0-ca" selected>CA1</option>
        </optgroup>
      </select>
      <select id="item-1" name="item_1" data-controller="searchable-choice">
        <option value=""></option>
        <option value="i1-ca" data-substance="cinnamic-acid">CA</option>
        <option value="i1-ap" data-substance="acetophenone" selected>AP</option>
      </select>
      <select id="batch-1" name="batch_1"
              data-controller="batch-narrow searchable-choice"
              data-batch-for="item_1">
        <option value=""></option>
        <optgroup label="Acetophenone" data-substance="acetophenone">
          <option value="b1-ap" selected>AP1</option>
        </optgroup>
        <optgroup label="Cinnamic" data-substance="cinnamic-acid">
          <option value="b1-ca">CA1</option>
        </optgroup>
      </select>
    </form>
  `,
});
await h.flush();
const item0 = h.doc.getElementById("item-0");
const batch0 = h.doc.getElementById("batch-0");
const batch1 = h.doc.getElementById("batch-1");
const ts0 = batch0.tomselect;
const ts1 = batch1.tomselect;
const offered = (inst) => Object.keys(inst.options).filter(Boolean).sort();
const before = {
  native0: batch0.value,
  ts0: ts0.getValue(),
  offered0: offered(ts0),
  native1: batch1.value,
  ts1: ts1.getValue(),
};
item0.tomselect.setValue("i-ap");
const after = {
  native0: batch0.value,
  ts0: ts0.getValue(),
  offered0: offered(ts0),
  native1: batch1.value,
  ts1: ts1.getValue(),
};
ts0.setValue("b0-ap");
const apOpt = batch0.querySelector('option[value="b0-ap"]');
apOpt.hidden = true;
h.fireCustom(batch0, "lab:options-changed");
const afterHidden = {
  native0: batch0.value,
  ts0: ts0.getValue(),
  offered0: offered(ts0),
};
process.stdout.write(JSON.stringify({ before, after, afterHidden }));
""")
        self.assertEqual(result, {
            "before": {
                "native0": "b0-ca",
                "ts0": "b0-ca",
                "offered0": ["b0-ca"],
                "native1": "b1-ap",
                "ts1": "b1-ap",
            },
            "after": {
                "native0": "",
                "ts0": "",
                "offered0": ["b0-ap"],
                "native1": "b1-ap",
                "ts1": "b1-ap",
            },
            "afterHidden": {
                "native0": "",
                "ts0": "",
                "offered0": [],
            },
        })

    def test_resync_after_batch_narrow_on_new_item_form(self) -> None:
        result = run_node_test(TOM_SELECT_STUB_SCRIPT + r"""
const h = createHarness({
  beforeLabJs: installTomSelectStub,
  bodyHtml: `
    <form id="new-item-form">
      <select id="sub" name="article" data-controller="searchable-choice">
        <option value=""></option>
        <option value="cinnamic-acid" data-substance="cinnamic-acid"
                selected>Zimtsäure</option>
        <option value="acetophenone" data-substance="acetophenone">AP</option>
      </select>
      <select id="batch-new" name="batch"
              data-controller="batch-narrow searchable-choice"
              data-batch-for="article">
        <option value="">unbekannt</option>
        <optgroup label="Acetophenone" data-substance="acetophenone">
          <option value="b-ap">AP1</option>
        </optgroup>
        <optgroup label="Cinnamic" data-substance="cinnamic-acid">
          <option value="b-ca" selected>CA1</option>
        </optgroup>
      </select>
    </form>
  `,
});
await h.flush();
const sub = h.doc.getElementById("sub");
const batch = h.doc.getElementById("batch-new");
const tsSub = sub.tomselect;
const tsBatch = batch.tomselect;
const offered = (inst) => Object.keys(inst.options).filter(Boolean).sort();
const initial = {
  native: batch.value,
  ts: tsBatch.getValue(),
  offered: offered(tsBatch),
};
tsSub.setValue("acetophenone");
const afterSwitch = {
  native: batch.value,
  ts: tsBatch.getValue(),
  offered: offered(tsBatch),
};
tsBatch.setValue("b-ap");
tsSub.setValue("");
const afterClear = {
  native: batch.value,
  ts: tsBatch.getValue(),
  offered: offered(tsBatch),
};
process.stdout.write(JSON.stringify({ initial, afterSwitch, afterClear }));
""")
        self.assertEqual(result, {
            "initial": {
                "native": "b-ca",
                "ts": "b-ca",
                "offered": ["b-ca"],
            },
            "afterSwitch": {
                "native": "",
                "ts": "",
                "offered": ["b-ap"],
            },
            "afterClear": {
                "native": "b-ap",
                "ts": "b-ap",
                "offered": ["b-ap", "b-ca"],
            },
        })


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class ShortcutControllerTests(SimpleTestCase):

    def test_radio_branches_exclude_inactive_fields_from_submission(
            self) -> None:
        actual = {}
        expected = {}
        for driver, first, second, first_name, second_name in (
                ("source", "made", "bought", "number", "supplier_batch"),
                ("mode", "transfer", "opening", "source", "batch")):
            config = json.dumps(
                [driver, first, second, first_name, second_name])
            result = run_node_test(
                f"const [driver, first, second, firstName, secondName] "
                f"= {config};\n" + r"""
const h = createHarness({
  bodyHtml: `
    <form data-controller="conditional-fields">
      <div class="lab-mode-switch">
        <input type="radio" name="${driver}" value="${first}" checked>
        <input type="radio" name="${driver}" value="${second}">
      </div>
      <div class="lab-section lab-section--mode" data-mode-field="${driver}">
        <div id="first" data-mode-branch="${first}">
          <input name="${firstName}" value="first">
          <input name="journal_entry" value="AE-1/9" disabled>
        </div>
        <div id="second" data-mode-branch="${second}" inert aria-hidden="true">
          <input name="${secondName}" value="second" disabled>
        </div>
      </div>
    </form>
  `,
});
await h.flush();
const form = h.doc.querySelector("form");
const radios = form.elements.namedItem(driver);
const branches = ["first", "second"].map(
  (id) => h.doc.getElementById(id));
const journal = form.elements.namedItem("journal_entry");
const state = () => ({
  fields: Object.fromEntries([...form.elements].filter((field) =>
    field.name && !field.disabled && (field.type !== "radio" || field.checked)
  ).map((field) => [field.name, field.value])),
  journalDisabled: journal.disabled,
  inert: branches.map((branch) => branch.inert),
  ariaHidden: branches.map(
    (branch) => branch.getAttribute("aria-hidden") === "true"),
});
const change = (value) => {
  for (const radio of radios) radio.checked = radio.value === value;
  h.fire(radios.find((radio) => radio.checked), "change");
  return state();
};
const initial = state();
const switched = change(second);
const restored = change(first);
process.stdout.write(JSON.stringify({initial, switched, restored}));
""")
            initial = {
                "fields": {driver: first, first_name: "first"},
                "journalDisabled": True,
                "inert": [False, True],
                "ariaHidden": [False, True],
            }
            actual[driver] = result
            expected[driver] = {
                "initial": initial,
                "switched": {
                    "fields": {driver: second, second_name: "second"},
                    "journalDisabled": True,
                    "inert": [True, False],
                    "ariaHidden": [True, False],
                },
                "restored": initial,
            }
        self.assertEqual(actual, expected)

    def test_conditional_fields_and_suggested_number_share_source_changes(
            self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <form data-controller="conditional-fields">
      <input type="radio" name="source" value="made" checked>
      <input type="radio" name="source" value="bought">
      <div class="lab-section lab-section--mode" data-mode-field="source">
        <div id="number-field" data-mode-branch="made">
          <div data-controller="suggested-number"
               data-suggested-number-source-value="source"
               data-suggested-number-clear-when-value="bought">
            <input name="number" value="KL0412" readonly
                   data-suggested-number-target="input">
            <button type="button" data-lab-action="suggested-number#unlock"
                    data-suggested-number-target="button">Change</button>
          </div>
        </div>
        <div data-mode-branch="bought" inert aria-hidden="true"></div>
      </div>
    </form>
  `,
});
await h.flush();
const sources = h.doc.querySelectorAll('input[name="source"]');
const field = h.doc.getElementById("number-field");
const number = field.querySelector("input");
const button = field.querySelector("button");
const change = (value) => {
  for (const radio of sources) radio.checked = radio.value === value;
  h.fire(sources.find((radio) => radio.checked), "change");
  return {value: number.value, locked: number.readOnly,
          hidden: field.inert, disabled: number.disabled};
};
const lockedBought = change("bought");
const lockedMade = change("made");
number.select = () => {};
h.fire(button, "click", {button: 0});
number.value = "CUSTOM-1";
h.fire(number, "input");
const unlockedBought = change("bought");
const unlockedMade = change("made");
process.stdout.write(JSON.stringify({
  lockedBought, lockedMade, unlockedBought, unlockedMade,
}));
""")
        self.assertEqual(result, {
            "lockedBought": {"value": "", "locked": True,
                             "hidden": True, "disabled": True},
            "lockedMade": {"value": "KL0412", "locked": True,
                           "hidden": False, "disabled": False},
            "unlockedBought": {"value": "CUSTOM-1", "locked": False,
                               "hidden": True, "disabled": True},
            "unlockedMade": {"value": "CUSTOM-1", "locked": False,
                             "hidden": False, "disabled": False},
        })

    def test_vessel_unit_updates_when_the_source_changes(self) -> None:
        result = run_node_test(r"""
const h = createHarness({
  bodyHtml: `
    <form data-controller="vessel-unit">
      <select name="source">
        <option value="">Choose a vessel</option>
        <option value="1" data-unit="g" selected>Flask</option>
        <option value="2" data-unit="µmol">Vessel</option>
      </select>
      <span data-vessel-unit-target="unit">g</span>
    </form>
  `,
});
await h.flush();
const source = h.doc.querySelector('select[name="source"]');
const unit = h.doc.querySelector('[data-vessel-unit-target="unit"]');
const change = (value) => {
  source.value = value;
  h.fire(source, "change");
  return unit.textContent;
};
process.stdout.write(JSON.stringify({
  initial: unit.textContent, switched: change("2"), cleared: change(""),
}));
""")
        self.assertEqual(result, {"initial": "g", "switched": "µmol",
                                  "cleared": ""})

    def test_substance_filter_keeps_the_selected_commercial_option(
            self) -> None:
        result = run_node_test(TOM_SELECT_STUB_SCRIPT + r"""
const h = createHarness({
  beforeLabJs: installTomSelectStub,
  bodyHtml: `
    <form data-controller="substance-filter">
      <select name="substance" data-controller="searchable-choice"
              data-substance-filter-target="select">
        <option value="">–</option>
        <option value="cinnamic" data-lab-made="1">Cinnamic acid</option>
        <option value="benzaldehyde">Benzaldehyde</option>
        <option value="acetophenone">Acetophenone</option>
      </select>
      <input type="checkbox" name="show_all"
             data-substance-filter-target="toggle">
    </form>
  `,
});
await h.flush();
const select = h.doc.querySelector('select[name="substance"]');
const toggle = h.doc.querySelector('input[name="show_all"]');
const picker = select.tomselect;
const state = () => ({
  selected: select.value,
  visible: select.options.filter((opt) => !opt.hidden).map((opt) => opt.value),
  enabled: select.options.filter((opt) => !opt.disabled)
    .map((opt) => opt.value),
  offered: Object.keys(picker.options).filter(Boolean).sort(),
});
const showAll = (checked) => {
  toggle.checked = checked;
  h.fire(toggle, "change");
  return state();
};
const initial = state();
const all = showAll(true);
picker.setValue("benzaldehyde");
const kept = showAll(false);
picker.setValue("cinnamic");
const changed = state();
const revealed = showAll(true);
process.stdout.write(JSON.stringify({initial, all, kept, changed, revealed}));
""")
        narrow = ["", "cinnamic"]
        kept = [*narrow, "benzaldehyde"]
        all_choices = [*kept, "acetophenone"]
        self.assertEqual(result, {
            "initial": {"selected": "", "visible": narrow, "enabled": narrow,
                        "offered": ["cinnamic"]},
            "all": {"selected": "", "visible": all_choices,
                    "enabled": all_choices,
                    "offered": ["acetophenone", "benzaldehyde", "cinnamic"]},
            "kept": {"selected": "benzaldehyde", "visible": kept,
                     "enabled": kept, "offered": ["benzaldehyde", "cinnamic"]},
            "changed": {"selected": "cinnamic", "visible": narrow,
                        "enabled": narrow, "offered": ["cinnamic"]},
            "revealed": {
                "selected": "cinnamic", "visible": all_choices,
                "enabled": all_choices,
                "offered": ["acetophenone", "benzaldehyde", "cinnamic"],
            },
        })


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class VesselModeControllerTests(SimpleTestCase):

    def test_vessel_unit_badge_and_choice_follow_the_mode_radios(self) -> None:
        actual = {}
        expected = {}
        for initial in ("transfer", "opening"):
            result = run_node_test(
                f"const initial = {json.dumps(initial)};\n" + r"""
const checked = (mode) => mode === initial ? "checked" : "";
const h = createHarness({
  bodyHtml: `
    <form data-controller="vessel-unit conditional-fields">
      <input type="radio" name="mode" value="transfer" ${checked("transfer")}>
      <input type="radio" name="mode" value="opening" ${checked("opening")}>
      <div class="lab-section lab-section--mode" data-mode-field="mode">
        <div data-mode-branch="transfer">
          <select name="source">
        <option value="1" data-unit="g" selected>Flask</option>
        <option value="2" data-unit="µmol">Vessel</option>
          </select>
        </div>
        <div data-mode-branch="opening"><select name="batch"></select></div>
      </div>
      <section>
        <input name="amount">
        <span data-vessel-unit-target="unit" data-show-when-field="mode"
          data-show-when-value="transfer">stale unit</span>
        <div data-show-when-field="mode" data-show-when-value="opening">
          <select name="unit"><option value="mg">mg</option></select>
        </div>
      </section>
    </form>
  `,
});
const errors = [];
h.startedApps[0].handleError = (error) => errors.push(error.message);
await h.flush();
const form = h.doc.querySelector("form");
const radios = form.elements.namedItem("mode");
const badge = form.querySelector('[data-vessel-unit-target="unit"]');
const choice = form.elements.namedItem("unit");
const state = () => ({
  badgeHidden: badge.hidden,
  unit: badge.hidden ? null : badge.textContent,
  choiceHidden: Boolean(choice.closest("[hidden]")),
  choiceDisabled: choice.disabled,
});
const first = state();
const change = (mode) => {
  for (const radio of radios) radio.checked = radio.value === mode;
  h.fire(radios.find((radio) => radio.checked), "change");
  return state();
};
const opening = change("opening");
const transfer = change("transfer");
form.elements.namedItem("source").value = "2";
h.fire(form.elements.namedItem("source"), "change");
process.stdout.write(JSON.stringify({first, opening, transfer,
                                 updated: state(), errors}));
""")
            transfer = {"badgeHidden": False, "unit": "g",
                        "choiceHidden": True, "choiceDisabled": True}
            opening = {"badgeHidden": True, "unit": None,
                       "choiceHidden": False, "choiceDisabled": False}
            actual[initial] = result
            expected[initial] = {
                "first": transfer if initial == "transfer" else opening,
                "opening": opening, "transfer": transfer,
                "updated": {**transfer, "unit": "µmol"}, "errors": [],
            }
        self.assertEqual(actual, expected)


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class DialogSaveNoticeTests(SimpleTestCase):

    def test_failed_saves_keep_the_draft_and_allow_a_retry(self) -> None:
        """Scenarios: A save that fails and Signed out before saving."""
        actual = {}
        expected = {}
        for child in (False, True):
            for status, failure in (
                    (401, "HTTP"), (403, "HTTP"), (500, "HTTP"),
                    (0, "network"), (0, "timeout")):
                args = json.dumps([child, status, failure])
                result = run_node_test(
                    f"const [child, status, failure] = {args};\n"
                    + SUBDIALOG_SCRIPT + r"""
if (child) await openBatch();
const active = child ? dialog : parent;
const activeBody = child ? body : parentBody;
const form = activeBody.querySelector("form");
const field = child ? form.querySelector("#id_sub_date") : draft;
const button = form.querySelector('button[type="submit"]');
field.value = "typed value";
h.fire(field, "input");
const post = h.requestContext(form, activeBody, "POST");
h.requestEvent("htmx:before:request", post);
const wasLocked = activeBody.inert;
h.failed(post, status, failure);
const notice = activeBody.querySelector(".lab-dialog-notice");
const title = activeBody.querySelector("h2");
const sequence = activeBody.querySelectorAll("h2, .lab-dialog-notice, input");
const link = notice?.querySelector("a");
const afterError = {
  wasLocked, open: active.open,
  originalForm: activeBody.querySelector("form") === form,
  input: field.value, unlocked: !activeBody.inert && !button.disabled,
  alert: notice?.getAttribute("role") ?? null,
  text: notice?.querySelector("strong")?.textContent ?? null,
  retained: notice?.querySelector("p")?.textContent ?? null,
  beforeFields: Boolean(notice)
    && sequence.indexOf(title) < sequence.indexOf(notice)
    && sequence.indexOf(notice) < sequence.indexOf(
      activeBody.querySelector("input")),
  login: link ? [link.textContent.trim(), link.getAttribute("href"),
             link.getAttribute("target")] : null,
};
const cancel = h.fire(active, "cancel", {bubbles: false});
const asks = cancel.defaultPrevented
  && Boolean(activeBody.querySelector(".lab-discard"));
const keep = activeBody.querySelector(".lab-discard__keep");
if (keep) click(keep);
const retry = h.requestContext(form, activeBody, "POST");
h.requestEvent("htmx:before:request", retry);
const clearedOnRetry = !activeBody.querySelector(".lab-dialog-notice");
h.saved(retry);
await h.flush();
process.stdout.write(JSON.stringify({
  afterError, asks, clearedOnRetry, closed: !active.open, navigation,
  parentIntact: !child || parentIntact(),
}));
""")
                actual[(child, status, failure)] = result
                expected[(child, status, failure)] = {
                    "afterError": {
                        "wasLocked": True, "open": True,
                        "originalForm": True, "input": "typed value",
                        "unlocked": True, "alert": "alert",
                        "text": ("Sitzung abgelaufen" if status == 401
                                 else "Speichern fehlgeschlagen"),
                        "retained": "Die Eingaben bleiben.",
                        "beforeFields": True,
                        "login": (["In neuem Tab anmelden",
                                   "/accounts/login/?next=/",
                                   "_blank"] if status == 401 else None),
                    },
                    "asks": True, "clearedOnRetry": True, "closed": True,
                    "navigation": [], "parentIntact": True,
                }
        self.assertEqual(actual, expected)

    def test_expired_subdialog_get_keeps_the_parent_form(self) -> None:
        """Scenario: Signed out before opening a sub-dialog."""
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
h.context.htmx.ajax = () => Promise.resolve();
const form = parentBody.querySelector("form");
const category = h.doc.createElement("select");
category.name = "category";
category.innerHTML = '<option value="reference">Reference</option>';
form.appendChild(category);
h.fire(category, "change");
click(opener);
h.failed(h.requestContext(body, body, "GET", opener.href), 401);
await h.flush();
const notice = parentBody.querySelector(".lab-dialog-notice");
process.stdout.write(JSON.stringify({
  open: dialog.open, parentIntact: parentIntact(), navigation,
  category: parentBody.contains(category) ? category.value : null,
  text: notice?.querySelector("strong")?.textContent ?? null,
  childNotice: Boolean(body.querySelector(".lab-dialog-notice")),
}));
""")
        self.assertEqual(result, {
            "open": False, "parentIntact": True, "navigation": [],
            "category": "reference", "text": "Sitzung abgelaufen",
            "childNotice": False,
        })

    def test_a_failed_subdialog_get_keeps_the_parent_form(self) -> None:
        """A sub-dialog that fails to open leaves its parent with a notice."""
        actual = {}
        for case, status in (("500", 500), ("timeout", 0),
                             ("untouched 401", 401)):
            args = json.dumps([case, status])
            script = (f"const [scenario, status] = {args};\n"
                      + SUBDIALOG_SCRIPT + r"""
h.context.htmx.ajax = () => new Promise(() => {});
const untouched = scenario === "untouched 401";
if (untouched) {
  draft.value = draft.defaultValue = "1";
  h.startedApps[0].getControllerForElementAndIdentifier(
    parent, "dialog")._changed = false;
}
click(opener);
h.failed(h.requestContext(body, body, "GET", opener.href), status, "timeout");
await h.flush();
const notice = parentBody.querySelector(".lab-dialog-notice");
process.stdout.write(JSON.stringify({
  open: dialog.open, navigation,
  text: notice?.querySelector("strong")?.textContent ?? null,
  changed: h.startedApps[0].getControllerForElementAndIdentifier(
    parent, "dialog")._changed,
}));
""")
            actual[case] = run_node_test(script)
        self.assertEqual(actual, {
            "500": {"open": False, "navigation": [],
                    "text": "Speichern fehlgeschlagen", "changed": True},
            "timeout": {"open": False, "navigation": [],
                        "text": "Speichern fehlgeschlagen", "changed": True},
            "untouched 401": {"open": False, "navigation": [],
                              "text": "Sitzung abgelaufen", "changed": True},
        })

    def test_an_expired_subdialog_get_from_a_page_signs_in_for_the_page(
            self) -> None:
        """A page's sub-dialog link leads to sign-in with the page's next."""
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
h.context.htmx.ajax = () => new Promise(() => {});
h.doc.body.appendChild(opener);
parent.close?.();
click(opener);
h.failed(h.requestContext(body, body, "GET", opener.href), 401);
await h.flush();
process.stdout.write(JSON.stringify({open: dialog.open, navigation}));
""")
        self.assertEqual(result, {
            "open": False,
            "navigation": ["/accounts/login/?next=%2Finventory"
                           "%2Fdeliveries%2F"],
        })

    def test_dialog_requests_have_a_timeout_and_posts_use_the_cookie(
            self) -> None:
        """Form dialogs: limit requests and configure CSRF on dialog POSTs."""
        result = run_node_test(SUBDIALOG_SCRIPT + r"""
await openBatch();
const getConfig = (source, target, method) => {
  const ctx = h.requestContext(source, target, method);
  ctx.request.body.set("csrfmiddlewaretoken", "stale");
  ctx.request.body.set("note", "typed value");
  h.requestEvent("htmx:config:request", ctx);
  return [ctx.request.timeout ?? null,
          ctx.request.body.get("csrfmiddlewaretoken"),
          ctx.request.body.get("note")];
};
const mainForm = parentBody.querySelector("form");
const subForm = body.querySelector("form");
h.doc.cookie = "other=unrelated; csrftoken=rotated; trailing=other";
process.stdout.write(JSON.stringify({
  dialogPost: getConfig(mainForm, parentBody, "POST"),
  subdialogPost: getConfig(subForm, body, "POST"),
  dialogGet: getConfig(parentBody, parentBody, "GET"),
  subdialogGet: getConfig(body, body, "GET"),
  pagePost: getConfig(h.doc.body, h.doc.body, "POST"),
}));
""")
        self.assertEqual(result, {
            "dialogPost": [30000, "rotated", "typed value"],
            "subdialogPost": [30000, "rotated", "typed value"],
            "dialogGet": [30000, "stale", "typed value"],
            "subdialogGet": [30000, "stale", "typed value"],
            "pagePost": [None, "stale", "typed value"],
        })


@skipUnless(NODE, "Node is required for the Stimulus controller harness")
class SavedRecordScrollTests(SimpleTestCase):

    def test_a_save_brings_the_selected_batch_below_the_sticky_header(
            self) -> None:
        """Scenario: The selected record brought into view."""
        actual = {}
        expected = {}
        for position, initial_top in (("below", 250), ("visible", 180),
                                      ("under header", 105)):
            result = run_node_test(
                f"const initialTop = {initial_top};\n" + r"""
const rows = (items) => `<tbody id="item-rows" data-refresh>
  ${items.map((item) => `<tr data-item="${item}"><td>${item}</td></tr>`)
    .join("")}
</tbody>`;
const pane = (item) =>
  `<aside id="item-detail" data-refresh data-item="${item}"></aside>`;
const h = createHarness({
  pathname: "/inventory/batches/",
  search: "?selected=1",
  bodyHtml: `
    <a id="opener" data-dialog href="/inventory/batches/new/">
      Neue Charge</a>
    <div data-controller="master-detail"
         data-master-detail-level-value="outer"
         data-master-detail-kind-value="batch"
         data-master-detail-rows-value="item-rows"
         data-master-detail-pane-value="item-detail"
         data-master-detail-param-value="selected">
      <div class="table-scroll" id="scroller">
        <table><thead><tr><th>Charge</th></tr></thead>${rows(["1"])}</table>
      </div>
      ${pane("1")}
    </div>
    <dialog id="lab-dialog" data-controller="dialog">
      <div id="lab-dialog-body"></div>
    </dialog>
  `,
  async fetch() {
    return {ok: true, text: async () => rows(["1", "2"]) + pane("2")};
  },
});
await h.flush();
const box = h.doc.getElementById("scroller");
const header = box.querySelector("thead");
const savedTop = 90;
box.scrollTop = savedTop;
box.scrollLeft = 15;
box.clientHeight = 120;
box._rect = {top: 100, bottom: 220, height: 120};
header._rect = {top: 100, bottom: 125, height: 25};
header.querySelector("th")._rect = header._rect;
h.win.scrollY = 480;
let reloaded = false;
h.locationObj.reload = () => { reloaded = true; };
const geometry = function () {
  const top = initialTop + savedTop - box.scrollTop;
  return {top, bottom: top + 20, height: 20};
};
const proto = h.context.Element.prototype;
const defaultRect = proto.getBoundingClientRect;
proto.getBoundingClientRect = function () {
  return this.dataset.item === "2" && this.tagName === "TR"
    ? geometry() : defaultRect.call(this);
};
proto.scrollIntoView = () => { h.win.scrollY = 900; };
h.fire(h.doc.getElementById("opener"), "click", {button: 0});
const body = h.doc.getElementById("lab-dialog-body");
const form = h.doc.createElement("form");
body.appendChild(form);
h.swapped(h.requestContext(body, body));
h.fireCustom(form, "lab-saved", {select: {kind: "batch", value: "2"}});
await h.flush();
const row = box.querySelector('tr[data-item="2"]');
const rect = row?.getBoundingClientRect();
process.stdout.write(JSON.stringify({
  selected: row?.getAttribute("aria-current") === "true",
  address: new URLSearchParams(h.locationObj.search).get("selected"),
  visible: Boolean(rect && rect.top >= header._rect.bottom
    && rect.bottom <= box._rect.bottom),
  scrollChanged: box.scrollTop !== savedTop,
  left: box.scrollLeft, page: h.win.scrollY, reloaded,
}));
""")
            actual[position] = result
            expected[position] = {
                "selected": True, "address": "2", "visible": True,
                "scrollChanged": position != "visible",
                "left": 15, "page": 480, "reloaded": False,
            }
        self.assertEqual(actual, expected)
