"""Shared paths, navigation, and URL helpers for inventory views."""

from collections.abc import Callable, Iterable
from datetime import date
from typing import Any
from urllib.parse import urlencode

from django.utils.translation import gettext as _
from django.utils.translation import pgettext_lazy

from inventory import bookings
from inventory.models import (BASE_UNIT, Article, Batch, DeliveryNote, Item,
                              Source, StoragePlace, Vessel)
from orgsyndb_web.lists import Section, amount_sort_key, section
from vocabulary.models import descendant_ids, term_id, tree_order

LIST = "/inventory/end-products/"
INTERMEDIATES = "/inventory/intermediates/"
CHEMICALS = "/inventory/chemicals/"
BATCHES = "/inventory/batches/"
VESSELS = "/inventory/vessels/"
DELIVERIES = "/inventory/deliveries/"
OPEN_DELIVERIES = f"{DELIVERIES}open/"
BULK = "/inventory/end-products/bulk/"
ARTICLES = "/inventory/end-products/articles/"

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
    if batch.source == "made" and batch.run_id is not None:
        return f"{text} · {batch.run.order.number}"
    if batch.supplier:
        return f"{text} · {batch.supplier.shown_label}"
    return text


def bulk_vessels() -> Any:
    """Return the open vessels of the substances that have an article,
    with their batch, its run's order, its supplier, the substance and
    its article read."""
    return Vessel.objects.open().filter(
        batch__substance__article__isnull=False
    ).with_substance().select_related(
        "batch__run__order", "batch__supplier")


def end_products(current: str) -> Section:
    """Return the section of the end products for the menu band: the
    item list, the bulk list and the article list, each with the number
    of rows it shows without filters, marking CURRENT, the path of the
    list shown."""
    return section(_("End products"), current, (
        (LIST, pgettext_lazy("layer", "Containers"), Item.objects.count()),
        (BULK, pgettext_lazy("layer", "Bulk"), bulk_vessels().count()),
        (ARTICLES, pgettext_lazy("layer", "Articles"),
         Article.objects.count())))


def deliveries_section(current: str) -> Section:
    """Return the section of the deliveries for the menu band: the
    open-delivery list and the delivery list, each with the number of
    rows it shows without filters, marking CURRENT, the path of the list
    shown."""
    return section(_("Deliveries"), current, (
        (OPEN_DELIVERIES, _("Open deliveries"),
         bookings.open_deliveries().count()),
        (DELIVERIES, _("Delivery notes"), DeliveryNote.objects.count())))


def _substances_in_stock(source: str) -> int:
    """Return the number of substances without an article that hold an
    open vessel of a batch from SOURCE."""
    return Vessel.objects.open().filter(
        batch__substance__article__isnull=True, batch__source=source
    ).values("batch__substance").distinct().count()


def lab_stock(current: str) -> Section:
    """Return the section of the lab stock for the menu band: the
    intermediate and commercial chemical lists, each with the number of
    rows it shows without filters, marking CURRENT, the path of the list
    shown."""
    return section(_("Lab stock"), current, (
        (INTERMEDIATES, _("Intermediates"),
         _substances_in_stock(Source.MADE)),
        (CHEMICALS, _("Commercial chemicals"),
         _substances_in_stock(Source.BOUGHT))))


def batch_section(current: str) -> Section:
    """Return the section of the batches for the menu band: the batch
    and vessel lists, each with the number of rows it shows without
    filters, marking CURRENT, the path of the list shown."""
    return section(_("Batches"), current, (
        (BATCHES, _("Batches"), Batch.objects.count()),
        (VESSELS, _("Vessels"), Vessel.objects.open().count())))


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
    return f"/inventory/items/{item.pk}/" + (f"{action}/" if action
                                             else "")


def article_url(article: Article) -> str:
    """Return the path of ARTICLE's page."""
    return f"/inventory/articles/{article.pk}/"


def consumption_url(item: Item, year: int, quarter: int) -> str:
    """Return the path of ITEM's consumption form for the QUARTER of
    YEAR."""
    query = urlencode({"year": year, "quarter": quarter})
    return f"{item_url(item, 'consumption')}?{query}"


def batch_url(batch: Batch, action: str = "") -> str:
    """Return the path of BATCH's page, or of its form ACTION."""
    return f"/inventory/batches/{batch.pk}/" + (
        f"{action}/" if action else "")


def vessel_url(vessel: Vessel, action: str = "") -> str:
    """Return the path of VESSEL's page, or of its form ACTION."""
    return f"/inventory/vessels/{vessel.pk}/" + (
        f"{action}/" if action else "")


def note_url(note: DeliveryNote, action: str = "") -> str:
    """Return the path of NOTE's page, or of its form ACTION."""
    return f"/inventory/deliveries/{note.pk}/" + (
        f"{action}/" if action else "")


def place_subtree_ids(value: str, *, root_only: bool = False) -> set[int]:
    """Return the IDs of the place named by VALUE and its descendants.

    Return an empty set if VALUE names no place, or if ROOT_ONLY is true
    and the place is below the top level.
    """
    pk = term_id(value)
    if pk is None:
        return set()
    places = StoragePlace.objects.filter(pk=pk)
    if root_only:
        places = places.filter(parent__isnull=True)
    place = places.first()
    return set() if place is None else {place.pk, *descendant_ids(place)}


def offered_places(places: Iterable[StoragePlace], active: str = "", *,
                   include: Callable[[StoragePlace], bool] | None = None,
                   label: Callable[[StoragePlace], str] | None = None,
                   ) -> list[tuple[str, str]]:
    """Return ``(ID, label)`` pairs for PLACES and their ancestors.

    Offer them in tree order, keeping the ACTIVE value selected at its
    tree position. Append ``(ACTIVE, ACTIVE)`` if it names no place.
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
    active_id = term_id(active)
    unknown = ""
    if active and active_id not in included:
        found = (StoragePlace.objects.select_related("parent__parent")
                 .filter(pk=active_id).first()
                 if active_id is not None else None)
        if found is not None:
            included.add(found.pk)
            current = found
            while current is not None and current.pk not in tree_nodes:
                tree_nodes[current.pk] = current
                current = current.parent
        else:
            unknown = active
    options = [(active if term.pk == active_id else str(term.pk),
                term.path if label is None else label(term))
               for term, _depth in tree_order(tree_nodes.values())
               if term.pk in included]
    if unknown:
        options.append((unknown, unknown))
    return options


def vessel_amount_sort(vessel: Vessel) -> Any:
    """Return the sort key for VESSEL's amount in its base unit."""
    return amount_sort_key(vessel.amount, BASE_UNIT[vessel.unit])
