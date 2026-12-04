"""Shared paths, navigation, and URL helpers for inventory views."""

import re
from collections.abc import Callable, Iterable
from datetime import date
from typing import Any
from urllib.parse import urlencode

from django.utils.translation import gettext as _
from django.utils.translation import pgettext_lazy

from inventory.models import (Article, Batch, DeliveryNote, Item, Source,
                              StoragePlace, Vessel)
from orgsyndb_web.lists import Section, section
from vocabulary.models import KEY_PATTERN, descendants, tree_order

LIST = "/lab/inventory/end-products/"
INTERMEDIATES = "/lab/inventory/intermediates/"
CHEMICALS = "/lab/inventory/chemicals/"
BATCHES = "/lab/inventory/batches/"
VESSELS = "/lab/inventory/vessels/"
DELIVERIES = "/lab/inventory/deliveries/"
OPEN_DELIVERIES = f"{DELIVERIES}open/"
BULK = "/lab/inventory/end-products/bulk/"
ARTICLES = "/lab/inventory/end-products/articles/"

VIEW_COOKIE = "item-list-view"
BULK_COOKIE = "bulk-list-view"
ARTICLE_COOKIE = "article-list-view"
NOTE_COOKIE = "delivery-list-view"
INTERMEDIATE_COOKIE = "intermediate-list-view"
CHEMICAL_COOKIE = "chemical-list-view"
BATCH_COOKIE = "batch-list-view"
VESSEL_COOKIE = "vessel-list-view"

ITEM_SPLIT_COOKIE = "item-list-split"
BULK_SPLIT_COOKIE = "bulk-list-split"
ARTICLE_SPLIT_COOKIE = "article-list-split"
NOTE_SPLIT_COOKIE = "delivery-list-split"
INTERMEDIATE_SPLIT_COOKIE = "intermediate-list-split"
CHEMICAL_SPLIT_COOKIE = "chemical-list-split"
BATCH_SPLIT_COOKIE = "batch-list-split"
VESSEL_SPLIT_COOKIE = "vessel-list-split"


def batch_source_text(batch: Batch) -> str:
    """Return the visible source text of BATCH as ``batch_source.html``
    shows it."""
    text = str(batch.get_source_display())
    if batch.source == "made" and batch.task_step_id is not None:
        return f"{text} · {batch.task_step.task.number}"
    if batch.supplier:
        return f"{text} · {batch.supplier.shown_label}"
    return text


def bulk_vessels() -> Any:
    """Return the open vessels of the substances that have an article,
    with their batch, its step's task, its supplier, the substance and
    its article read."""
    return Vessel.objects.open().filter(
        batch__substance__article__isnull=False
    ).with_substance().select_related(
        "batch__task_step__task", "batch__supplier")


def end_products(current: str) -> Section:
    """Return the section of the end products for the menu band: the
    item list, the bulk list, the article list and the delivery list,
    each with the number of rows it shows without filters, marking
    CURRENT, the path of the list shown."""
    return section(_("End products"), current, (
        (LIST, pgettext_lazy("layer", "Containers"), Item.objects.count()),
        (BULK, pgettext_lazy("layer", "Bulk"), bulk_vessels().count()),
        (ARTICLES, pgettext_lazy("layer", "Articles"),
         Article.objects.count()),
        (DELIVERIES, pgettext_lazy("layer", "Deliveries"),
         DeliveryNote.objects.count())))


def _substances_in_stock(source: str) -> int:
    """Return the number of substances without an article that hold an
    open vessel of a batch from SOURCE."""
    return Vessel.objects.open().filter(
        batch__substance__article__isnull=True, batch__source=source
    ).values("batch__substance").distinct().count()


def lab_stock(current: str) -> Section:
    """Return the section of the lab stock for the menu band: the
    intermediate, commercial chemical, batch and vessel lists, each with
    the number of rows it shows without filters, marking CURRENT, the
    path of the list shown."""
    return section(_("Lab stock"), current, (
        (INTERMEDIATES, _("Intermediates"),
         _substances_in_stock(Source.MADE)),
        (CHEMICALS, _("Commercial chemicals"),
         _substances_in_stock(Source.BOUGHT)),
        (BATCHES, _("Batches"), Batch.objects.count()),
        (VESSELS, _("All vessels"), Vessel.objects.open().count())))


def oldest_vessel_order(vessel: Vessel) -> tuple[Any, ...]:
    """Order vessels by their batch's date, oldest first and undated
    vessels last, then by ID."""
    return (vessel.batch.date is None, vessel.batch.date or date.min,
            vessel.pk)


def open_vessels(item: Item | None = None) -> list[Vessel]:
    """Return the open vessels, those holding an amount above zero, of
    ITEM's substance, or of every substance when ITEM is None, by their
    batch's date, oldest first and undated ones last, then by ID, each
    with its batch, substance and the substance's article read."""
    return substance_vessels(None if item is None else item.article_id)


def substance_vessels(substance_id: int | None = None) -> list[Vessel]:
    """Return the open vessels of the substance with the ID
    SUBSTANCE_ID, or of every substance when it is None, in the order
    ``open_vessels`` gives."""
    vessels = Vessel.objects.open().with_substance()
    if substance_id is not None:
        vessels = vessels.filter(batch__substance_id=substance_id)
    return sorted(vessels, key=oldest_vessel_order)


def item_url(item: Item, action: str = "") -> str:
    """Return the path of ITEM's page, or of its form ACTION."""
    return f"/lab/inventory/items/{item.pk}/" + (f"{action}/" if action
                                                 else "")


def article_url(article: Article) -> str:
    """Return the path of ARTICLE's page."""
    return f"/lab/inventory/articles/{article.substance.key}/"


def consumption_url(item: Item, year: int, quarter: int) -> str:
    """Return the path of ITEM's consumption form for the QUARTER of
    YEAR."""
    query = urlencode({"year": year, "quarter": quarter})
    return f"{item_url(item, 'consumption')}?{query}"


def batch_url(batch: Batch, action: str = "") -> str:
    """Return the path of BATCH's page, or of its form ACTION."""
    return f"/lab/inventory/batches/{batch.pk}/" + (
        f"{action}/" if action else "")


def vessel_url(vessel: Vessel, action: str = "") -> str:
    """Return the path of VESSEL's page, or of its form ACTION."""
    return f"/lab/inventory/vessels/{vessel.pk}/" + (
        f"{action}/" if action else "")


def note_url(note: DeliveryNote, action: str = "") -> str:
    """Return the path of NOTE's page, or of its form ACTION."""
    return f"/lab/inventory/deliveries/{note.pk}/" + (
        f"{action}/" if action else "")


def place_subtree_ids(key: str, *, root_only: bool = False) -> set[int]:
    """Return the IDs of the place keyed KEY and its descendants.

    Return an empty set for an invalid or unknown key, and for a key
    below the top level when ROOT_ONLY is true.
    """
    if not re.fullmatch(KEY_PATTERN, key):
        return set()
    places = StoragePlace.objects.filter(key=key)
    if root_only:
        places = places.filter(parent__isnull=True)
    place = places.first()
    return set() if place is None else {
        place.pk, *(below.pk for below in descendants(place))}


def offered_places(places: Iterable[StoragePlace], active: str = "", *,
                   include: Callable[[StoragePlace], bool] | None = None,
                   label: Callable[[StoragePlace], str] | None = None,
                   ) -> list[tuple[str, str]]:
    """Return ``(key, label)`` pairs for PLACES and their ancestors.

    Offer them in tree order, including a known ACTIVE key at its tree
    position. Append ``(ACTIVE, ACTIVE)`` for an unknown or invalid key.
    INCLUDE, when given, limits the choices other than ACTIVE. LABEL,
    when given, supplies each place's label in place of its full path.
    """
    tree_nodes: dict[int, StoragePlace] = {}
    for place in places:
        current: StoragePlace | None = place
        while current is not None and current.pk not in tree_nodes:
            tree_nodes[current.pk] = current
            current = current.parent
    included = {pk for pk, term in tree_nodes.items()
                if include is None or include(term)}
    unknown = ""
    if active and all(tree_nodes[pk].key != active for pk in included):
        found = (StoragePlace.objects.select_related("parent__parent")
                 .filter(key=active).first()
                 if re.fullmatch(KEY_PATTERN, active) else None)
        if found is not None:
            included.add(found.pk)
            current = found
            while current is not None and current.pk not in tree_nodes:
                tree_nodes[current.pk] = current
                current = current.parent
        else:
            unknown = active
    options = [(term.key, term.path if label is None else label(term))
               for term, _depth in tree_order(tree_nodes.values())
               if term.pk in included]
    if unknown:
        options.append((unknown, unknown))
    return options
