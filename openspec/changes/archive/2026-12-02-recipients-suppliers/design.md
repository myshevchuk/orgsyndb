## Context

`article-categories` (stacked below this change) adds
`vocabulary.BaseTerm`, an unlocked abstract term, and
`inventory.ArticleCategory(BaseTerm)` with history, its registry page
through `registry.views.VOCABULARIES`, a searchable `ModelChoiceField`
posting keys, list filters by key and history rendering by current
label. Recipients live on `DeliveryNote.recipient` and
`Movement.recipient` (`CharField(100)`; `Movement` has no history; the
check constraint `inventory_movement_own_use_delivery` requires an
empty recipient for own use), `Movement.delivery_recipient` picks the
note's or its own. Suppliers live on `Batch.supplier`
(`CharField(100)`, refused on a made batch in `Batch.clean`).

## Goals / Non-Goals

**Goals:** recipients and suppliers as records with pages; pickers on
every form that sets them; grouping, collecting, ranking and planning
by record.

**Non-Goals:** permissions; inline creation from a picker; storage
locations (next change); merging records.

## Decisions

**Models.** `inventory.Recipient(BaseTerm)` and
`inventory.Supplier(BaseTerm)`, each with `history =
RecordedHistory()`, `verbose_name` `Empfänger`/`Lieferant`.
Rejected: one "party" vocabulary with a kind field: the two never
mix, and separate pages read more plainly.

**References.** `DeliveryNote.recipient`, `Movement.recipient` and
`Batch.supplier` become `ForeignKey(null=True, blank=True,
on_delete=PROTECT, related_name=...)` (`delivery_notes`,
`deliveries`, `batches`). The own-use constraint compares
`recipient__isnull=True`, keeping its other two conditions (delivery
kind, no note); the migration drops it before removing
`Movement.recipient` and recreates it after adding the key. Five text
fields are replaced: the three live ones and
`HistoricalDeliveryNote.recipient` and `HistoricalBatch.supplier`
(`Movement` has no history). `Batch.clean` refuses a supplier on a made
batch as before. As in `article-categories`, the migration removes the
text columns (on the models and their history tables) and adds the
keys, two operations each, so no text is cast.

**Grouping and collecting.** Open deliveries group by `recipient_id`,
ordered by the shown label through `sort_value`; the collection form
takes `?recipient=<key>` and filters `recipient__key`. Planning's
`order_key` keeps the kind of order in the key: `("delivery",
recipient_id)` for deliveries made on one day, `("note", note_id)` for
a historical note's lines, so a note id never meets a recipient id;
deliveries of one day without a recipient stay one order, as
production-planning "Demand models" counts them (one record = one
recipient; two records stay two recipients, as two spellings were).

**Forms.** A shared field class, generalised from `article-categories`'
`CategoryField` to any `BaseTerm` model (`TermRecordField(model)`),
searchable, `to_field_name="key"`, empty label `–`; the open-delivery
form keeps the own-use check box and its either-or rule.

**Lists.** The `q` of the delivery list, the batch list and both
lists by substance searches both labels; the vessel list (no `q`) and
the bulk list (its `q` covers the supplier's batch, not the supplier)
only show the shown label. The commercial list's `supplier` filter
takes a key, offering suppliers in use by shown label.
`SupplierSummary` gathers supplier records, so two suppliers of one
label count as two. `select_related` on the new
keys where rows are built.

**Overview.** `recipients()` groups by recipient record, ranks by
containers delivered as before, ties by shown label; deliveries
without a recipient left out as before.

**Use counts.** `Verwendet` counts the records naming the term
directly (notes and movements, batches), the references PROTECT
guards, so a count of zero means the term can be deleted.

**Admin.** The existing batch, vessel and delivery-note admins search
`supplier__label`, `supplier__label_de`, `batch__supplier__label` and
`recipient__label`/`recipient__label_de` instead of the text fields;
the new models are registered like `ArticleCategory`.

**Demo.** Terms are created first, dated and attributed as the other
seeded records (lab-demo "Recorded past"); `clear()` deletes them
after the notes, movements and batches that reference them, without
the `parent` update the registry terms get; a recipient or supplier
alone counts as lab data; note numbering keeps its within-day order by
recipient label.

## Risks / Trade-offs

- [Wide blast radius across inventory, overview and planning tests] →
  tests are adapted by the test writer against the deltas; fixtures
  get a helper creating terms by key.
- [Labels identical in both languages for suppliers] → suppliers get
  `label` only; `label_de` empty falls back to `label`.

## Migration Plan

Migration as above; demo reseeded with `demo_data --replace`.
