## Context

`registry.Substance.key` is a unique slug fixed at creation. It names
the substance in about a dozen URL patterns, in the `substance`,
`article` and `selected` query parameters, as the value of every
substance and article choice, in `data-item` and `data-substance` for
the scripts, in the `lab-saved` event of sub-dialogs, in searches, as
the tie-breaker of orderings, in the route tree, and in the demo data,
where `demo/registry.json`, `demo/procedures.json` and `demo/data.py`
cross-reference substances by it. Procedure text already links
substances by primary key (`collection/markdown.py`).

The owner's decisions (2026-12-08): substances in this change, terms in
the next; no uniqueness on substances but a warning on a shared name,
CAS number or formula, saved on a second post with `Trotzdem speichern`,
an edit warning only of what it changes; the ID shown; the demo data as
Python with rows referring to each other by variable.

## Goals / Non-Goals

**Goals:** no human-typed handle for substances anywhere in the
application, its specs, its demo data or its tests; a writer can find a
substance's ID to link it; likely duplicates are caught at the form.

**Non-Goals:** vocabulary terms (the next change; their keys stay,
including `synthesised` in the task form and term keys in the demo
modules); an ID search; procedure numbers (`OSDB-`) and article numbers.

## Decisions

1. **The primary key is the ID.** No new column: `Substance.id`, the
   auto field, is what paths, parameters and choices carry. Paths use
   Django's `int` converter, so `/registry/substances/zimt/` answers
   404 without a view. A query parameter that is not a number names no
   substance and is treated as an unknown value is today.
   *Rejected:* a separate public number with its own sequence, like
   `OSDB-`: one more thing to allocate, and procedure links already use
   the primary key.
2. **Shown as `ID <id>`.** The substance page's `Verbindung` and the
   details show `ID` with the number; choices end in `· ID <id>`; the
   `lab-saved` label is `<shown name> · ID <id>`. A bare number beside
   an article number such as `CH-0012` reads as a count.
3. **Duplicate warning in the form, not the model.** The form computes,
   after its own validation, the substances sharing a name (either
   language, case and surrounding spaces ignored), the CAS number, or
   the formula the save would keep: the formula RDKit derives when a
   molfile is given or kept, else the one entered. On the edit form a
   field counts only when the post changes it, so a substance saved
   anyway does not warn at every later edit. While a match exists and
   `Trotzdem speichern` is unchecked, the form is invalid with a
   non-field warning listing the matches with links and what they
   share; the check box appears only with the warning. The admin and the
   demo data save without it. *Rejected:* a database constraint (the
   owner wants duplicates possible); a script-only warning (the form
   must work without scripts); a separate confirmation page (the
   sub-dialog flow already re-renders forms in place).
4. **CAS uniqueness goes** with its constraint; the check-digit
   validation stays.
5. **Ordering.** `Substance.Meta.ordering` becomes `name`, `id`; every
   ordering or tie-break on `key` (`SubstanceClass`, `Article`, `Item`,
   `Vessel`, batch choices, `offered_vessels`) takes `substance__name`
   and the ID. Lists that already sort by shown name keep doing so,
   with the ID as the tie-breaker.
6. **`str(substance)` is its shown name**, so history, admin and
   messages such as `… saved.` and the step-product error name the
   substance as people see it.
7. **Route tree.** Substrate tables carry `substance`, the ID, in place
   of `compound`; `registry/views.py` resolves them by `id__in`.
8. **Scripts.** `data-item`, `data-substance` and `lab-saved`'s `key`
   and `substance` carry the ID as text; `lab.js` compares strings as
   it does now, so it needs no change beyond what the tests show.
9. **Demo data as Python.** `demo/registry.py` holds the vocabularies
   (still by key), the substances and the notebooks;
   `demo/procedures.py` the procedures and sequences. A substance is a
   module-level constant (a frozen dataclass) such as `CINNAMIC_ACID`;
   procedures, sequences and `demo/data.py` refer to these constants,
   and the seeder maps each constant to its saved record. Molfiles and
   procedure sections are string literals. `demo/fixtures.py` keeps the
   writing and drops the JSON reading. The tests that read the JSON
   (`tests/__init__.py`, `tests/demo_support.py`) read the modules.
   Scope-entry signatures in the demo stay the text they are; they are
   a procedure's own words, not references. *Rejected:* keeping the
   JSON with file-local handles: the handles would be keys under
   another name.
10. **Tests find substances by name.** A test helper returns the demo
    or test substance with a given English name; demo names are
    distinct, which a test of the demo modules asserts.
11. **`demo/substances/`**, an SVG no code reads, is deleted.

## Risks / Trade-offs

- [Wide diff, about 90 test modules] → one mechanical pass per area,
  the area's tests run after each; the full suite once on CI.
- [IDs differ between databases and reseeds, so a bookmarked or printed
  path breaks after `demo_data --replace`] → accepted before 1.0;
  procedure links already depend on IDs.
- [Formula warnings are frequent for isomers] → the warning names what
  is shared, and `Trotzdem speichern` is one click.
- [Migration drops a column holding data] → no data migration before
  1.0; the demo is reseeded and the VPS database reseeded with it.

## Migration Plan

Generated migration removing `key` and the CAS constraint; deploy as
usual, then `demo_data --replace`. No rollback beyond the previous
image and a backup.

## Open Questions

None.
