## Context

`article-categories` adds `vocabulary.BaseTerm` (unlocked) and the
inventory's flat vocabularies follow it; `recipients-suppliers` adds
two more. The registry's trees (`TreeTerm`, a `Term` with `parent`)
take the snapshot lock and use `tree_order`, `descendants`,
`PathTreeIterator` and the term form's parent choice. Items keep
`compartment` and `box` (`CharField(30)`, `Item.place` formats
`Fach <c> / Box <b>`); vessels `location` (`CharField(100)`), with
`summaries.LocationSummary`, the `location` filters of the bulk list
and the lists by substance, and `common.locations()` / `in_use()`
feeding datalists.

## Goals / Non-Goals

**Goals:** one storage tree for items and vessels; pickers; filters
that include what is under a place; paths everywhere a place shows.

**Non-Goals:** permissions; inline creation; moving many items at
once; a fixed kind per level beyond depth (a level's name follows
from its depth).

## Decisions

**Tree base without the lock.** Split `TreeTerm` like `Term`: an
abstract `BaseTreeTerm(BaseTerm)` with `parent` and the tree helpers,
and `TreeTerm(Term, BaseTreeTerm)` for the registry's trees, so they
keep both the locked instance writes and the `LockedQuerySet` manager
for bulk writes, and stay subclasses of `Term`; `is_tree()` tests
`BaseTreeTerm`. `inventory.StoragePlace(
BaseTreeTerm)` with history and `MAX_DEPTH = 3`, checked in `clean`
and in the term form: the parent's depth plus the height of the
place's own subtree must stay within three, so moving a subtree cannot
push a box below the third level.
Rejected: three models `Lagerort`, `Fach`, `Box` — three pages, three
pickers and an item needing to say which one it names; one tree keeps
one picker and one filter.

**References.** `Item.place` replaces `compartment` and `box`;
`Vessel.location` becomes a key to `StoragePlace`; both nullable,
`PROTECT`. The migration removes the text columns on the models and
their history tables and adds the keys, without casting text.
A vessel's flask rule is unchanged: a step batch recorded without a
location goes into a flask.

**Paths and order.** `StoragePlace.path` joins the shown labels from
the top with ` › `; lists sort the path through `sort_value`; filters
use the place's key and its `descendants()` keys (`descendants`
excludes the place itself); offered places are those in use plus their
ancestors, in `tree_order`.

**Forms.** The existing `TermChoiceField` over `StoragePlace`
(searchable, `PathTreeIterator` labels, posting the key, empty `–`) on the new-item, item edit, new
batch, new vessel, transfer and vessel edit forms; the transfer
form's either-target-or-location rule is unchanged. Bookings take
the place record (`_field_checked` no longer cleans a text), and the
delivery-row and filling labels join the place's path.

**Lists.** Item list column `place` replaces `compartment` and `box`;
parameter `place` replaces `compartment`. The bulk list and lists by
substance keep the parameter `location`, now a key; `LocationSummary`
groups by place.

**Demo.** A small tree (storage locations with compartments and
boxes, both labels), items in boxes, vessels in storage locations or
compartments; created first with dated histories; `clear()` deletes
items and vessels before places, children before parents.

## Risks / Trade-offs

- [Tests and demo texts that name locations by text] → keys such as
  `shelf-1`; tests adapted by the test writer.
- [Paths can get long in a row label] → paths are short in practice
  (three labels); no truncation rule.

## Migration Plan

Migration as above; demo reseeded with `demo_data --replace`.
