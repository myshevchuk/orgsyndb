## Context

`vocabulary.models.BaseTerm.key` is a unique slug fixed at creation,
inherited by the four registry vocabularies (`ChemicalClass`, `Group`,
`Project`, `ReactionType`) and the four inventory ones
(`ArticleCategory`, `Recipient`, `Supplier`, `StoragePlace`). It is
`str(term)` except for storage places, the default ordering and the
tie-breaker of `label_order`, the sibling order of `tree_order` for
every vocabulary but storage places, the `to_field_name` of
`TermChoiceField`, `TermsChoiceField` and `TermRecordField`, the
`<option>` value of the list filters (`registry/list.html`,
`inventory/category_list.html`, `item_list.html`, `article_list.html`,
`bulk_list.html`, `collection/list.html`), the lookup of `filed_under`,
`place_subtree_ids`, `offered_places`, the supplier and recipient
filters, `term_edit`'s path, `lab-saved`'s `key`, the admin's
list, search and read-only field, and `SubstanceClass`'s ordering and
`str`. `tasks/forms.py` finds the inventory group `synthesised` by key.
The demo writes the registry terms from `VOCABULARIES` in
`demo/registry.py` and links substances, procedures and sequences to
them by key (`demo/fixtures.py`, `demo/procedures.py`); `demo/data.py`
creates the inventory terms with keys. No label is unique today.

The owner's decisions: keys go for IDs (2026-12-07); terms in this
second change, duplicates refused (2026-12-08); a duplicate is the same
shown label among siblings, and the `synthesised` test goes
(2026-12-08).

## Goals / Non-Goals

**Goals:** no human-typed handle for terms in the application, its
specs, its demo data or its tests; no two siblings a user cannot tell
apart; one ordering rule for all vocabularies.

**Non-Goals:** showing a term's ID (nothing links terms by ID the way
procedures link substances); merging duplicate terms that a database
holds (none in the demo); procedure and sequence numbers (`OSDB-`,
`SEQ-`), which are IDs, not keys; the `demo/data.py` change log's own
handles for items, batches and terms.

## Decisions

1. **The primary key is the ID.** `term_edit` takes `<int:pk>`, so
   `/registry/projects/teaching/edit/` answers 404 without a view; an
   ID of no term of that vocabulary answers 404 too. A filter parses
   its value as a number; a value that is not one, or names no term,
   acts as an unknown key does today in that list: the procedure list
   cleans it to the default (`clean_choice`), the registry and
   inventory lists show none.
   *Rejected:* a separate public number: nothing outside the
   application refers to terms.
2. **The term choice fields drop `to_field_name`**, so they post the
   ID; `initial` values become the related term or its ID. `lab-saved`
   after `term_new` carries `key` as the ID's decimal string, as for
   substances; `SubdialogSelectController` uses `detail.key` as the
   option value and needs no change unless the tests show otherwise.
3. **Duplicates: the shown label among siblings, in both languages.**
   A term clashes with another of its model under the same parent (both
   at the top level counting as one parent; flat vocabularies have only
   the top) when their `label`s are equal ignoring case, or their German
   shown labels, `label_de` or else `label`, are. The rule is the
   user's view: on a German site two siblings must not read alike, even
   when one has no German label. The check lives in the model's
   validation (`BaseTerm` and `BaseTreeTerm`), which forms and admin
   both run, and raises the error at `label` for an English clash and
   at `label_de` for a German one when the term has a German label,
   else at `label`. Two functional unique constraints per model,
   `Lower(Trim(label))` and
   `Lower(Coalesce(NullIf(Trim(label_de), ''), Trim(label)))`, each
   with `parent` and `nulls_distinct=False` for trees, enforce the rule
   for every write, direct ones included. The model's check queries
   with the same expressions, so the two agree: PostgreSQL's `lower`
   decides case (`Straße` and `STRASSE` differ), and a German label of
   spaces only counts as none. Django's own validation of the
   constraints would report non-field errors, so the model's check runs
   first and names the field. *Rejected:* uniqueness across the whole
   vocabulary (storage places repeat `Fach 1` and `Box 1` under
   different parents); comparing only `label` (two recipients could
   both read `AK Weber` on a German site); a warning like the
   substances' (the owner wants refusal for now).
4. **`str(term)` is its shown label**; `StoragePlace` keeps its path.
   `… saved.` messages, the edit dialog's context line, the admin and
   the procedure history (`collection/history.py`, which formats
   `str`) name terms as people see them. `SubstanceClass.__str__` uses
   the class's shown label.
5. **One ordering.** `tree_order` orders siblings by `label_order` for
   every vocabulary, and `label_order`'s tie-breaker is the ID;
   `natural_tree_order` goes. `Meta.ordering` becomes `label`, `id`;
   `SubstanceClass` orders by the class's `label` and ID; sorts that
   tie-break on the key (`items.py`, `article_list.py`,
   `categories.py`, `summaries.py`, `SubstanceForm.save`) use the ID. Key readers besides those of
   the Context: `collection/forms.py` (initial reaction type and
   project), `collection/lists.py` (`_term_choices`, the reaction-type
   match), `inventory/templates/inventory/open_list.html` (collection
   links).
6. **Vocabulary page and admin.** The `Schlüssel` column goes and the
   label cell links to the edit form for a signed-in user. The admin
   lists `label`, `label_de` and, for trees, `parent`, searches the
   labels, orders by label, and has no read-only field.
7. **Lab-made substances** are those with an article, a product of a
   non-withdrawn entry of a non-withdrawn procedure, or a made batch.
   In the demo every substance of the groups under `synthesised` meets
   one of these, so the task form marks the same substances.
8. **Demo.** `demo/registry.py` declares each registry term as a
   module-level constant of a frozen dataclass (`label`, `label_de`,
   `parent` as another constant or `None`), listed per vocabulary;
   `DemoSubstance.group` and `chemical_classes` and the procedures'
   `reaction_type` and `project` hold those constants, and
   `demo/fixtures.py` maps each constant to its saved record.
   `demo/data.py` keeps the handles its change log uses to connect its
   own records, terms included, but `demo/seed.py` no longer stores them
   on the terms. *Rejected:* rewriting `demo/data.py`'s change log
   around constants: a large diff that changes no record written.
9. **Tests create terms by label.** The term helpers take the label
   (and German label and parent) instead of a key and return the term;
   a helper finds a demo term by its English label, which is unique
   within each vocabulary's siblings and, for the lookups the tests
   make, within the vocabulary.

## Risks / Trade-offs

- [Wide diff, about 80 test modules] → one pass per area, the area's
  tests after each; the full suite once on CI.
- [`migrate` on a database holding duplicate siblings fails at the new
  constraints] → no data migration before 1.0; the demo has none
  (checked against the local demo database), and other databases are
  reseeded.
- [IDs in bookmarked filter URLs change on reseed] → accepted before
  1.0, as for substances.
- [A German-label clash with no German label on the term reports at
  `label`, which may puzzle] → the message names the term it clashes
  with.

## Migration Plan

Generated migrations removing `key` from the eight models and adding
the label constraints; deploy as usual, then `demo_data --replace`.
No rollback beyond the previous image and a backup.

## Open Questions

None.
