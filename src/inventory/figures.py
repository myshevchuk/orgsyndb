"""The figures the inventory computes: conversions between units, stock
levels, consumption per quarter with its means, and the containers bulk
would still fill."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation

from django.db.models import Count, QuerySet
from django.utils.formats import number_format
from django.utils.translation import gettext as _

from inventory.models import (BASE_UNIT, FACTOR, Batch, BatchStock,
                              DeliveryLine, EnteredConsumption, Item, Level,
                              Movement, Recipient, Status, StoragePlace, Unit,
                              Vessel, plain, shown)

MASS = (Unit.MG, Unit.G)
BASE_PLACES = Decimal("0.000001")

type Quarter = tuple[int, int]
type Number = Decimal | int | float


def convert(amount: Decimal, unit: str, to: str,
            molar_mass: Number | None) -> Decimal | None:
    """Return AMOUNT of UNIT in the unit TO, unrounded.

    Units of one kind, mass (``mg``, ``g``) or amount of substance
    (``umol``, ``mmol``), convert by their factors. Across the kinds,
    MOLAR_MASS in g/mol converts; return None when it is None or zero.
    """
    base = Decimal(amount) * FACTOR[unit]
    if (unit in MASS) != (to in MASS):
        if not molar_mass:
            return None
        mass = Decimal(str(molar_mass))
        base = base * 1000 / mass if unit in MASS else base * mass / 1000
    return base / FACTOR[to]


def to_base(amount: Decimal, unit: str) -> Decimal:
    """Return AMOUNT of UNIT in its base unit, mg or µmol, rounded half up
    to six places."""
    return (Decimal(amount) * FACTOR[unit]).quantize(BASE_PLACES,
                                                     ROUND_HALF_UP)


def molar_mass(item: Item) -> Decimal | None:
    """Return the molar mass in g/mol of ITEM's substance, or None when
    the substance has none."""
    return item.article.substance.mw


def proposed_amount(item: Item, count: int, vessel: Vessel
                    ) -> Decimal | None:
    """Return the amount COUNT containers of ITEM take from VESSEL, in
    the vessel's base unit, rounded half up to six places.

    Return None when the item's unit and the vessel's are of different
    kinds and the item's substance has no molar mass.
    """
    taken = convert(Decimal(count) * item.size, item.unit,
                    BASE_UNIT[vessel.unit], molar_mass(item))
    if taken is None:
        return None
    return taken.quantize(BASE_PLACES, ROUND_HALF_UP)


def level(quantity: int, mean_quarter: Number | None, *,
          status: str = Status.ACTIVE, consumed: bool = True,
          recent: bool = True) -> str:
    """Return the level of an item holding QUANTITY containers against
    its mean use per quarter MEAN_QUARTER.

    The level is ``dormant`` for an item whose STATUS sets it aside, or
    that has use above zero (CONSUMED) but none RECENT, in the current
    year or the one before; else ``undelivered`` for one with no use;
    else ``out`` at zero; else, with a mean above zero, ``critical``
    below half the mean, ``low`` below the mean and ``watch`` below
    twice the mean; else ``ok``.
    """
    if status != Status.ACTIVE or (consumed and not recent):
        return Level.DORMANT
    if not consumed:
        return Level.UNDELIVERED
    if quantity == 0:
        return Level.OUT
    if mean_quarter:
        if quantity * 2 < mean_quarter:
            return Level.CRITICAL
        if quantity < mean_quarter:
            return Level.LOW
        if quantity < mean_quarter * 2:
            return Level.WATCH
    return Level.OK


def quarter_of(day: date) -> Quarter:
    """Return the year and the quarter, 1 to 4, of DAY."""
    return day.year, (day.month - 1) // 3 + 1


@dataclass(frozen=True)
class Consumption:
    """An item's consumption as of a day.

    ENTERED and DELIVERED map each quarter, a pair of year and quarter,
    to its entered value and delivered containers for recipients.
    QUARTERS maps each quarter with either to their sum. OWN_USE maps
    quarters to containers delivered for own use.
    MEAN_YEAR is the mean over the complete years before the day's,
    from the first year with data, and MEAN_QUARTER a quarter of it;
    both are None without such a year. For an item whose consumption
    above zero all lies in the day's year they are instead PROJECTED
    from that year. THIS_YEAR is the consumption of the day's year.
    USE_MEAN_YEAR and USE_MEAN_QUARTER include own use. COVERAGE is the
    quantity divided by the quarterly mean of use and is None without a
    positive mean or for a dormant or never-delivered item. LEVEL is the
    item's level based on use.
    """

    entered: dict[Quarter, int]
    delivered: dict[Quarter, int]
    quarters: dict[Quarter, int]
    own_use: dict[Quarter, int]
    use_mean_year: Decimal | None
    use_mean_quarter: Decimal | None
    mean_year: Decimal | None
    mean_quarter: Decimal | None
    this_year: int
    coverage: Decimal | None
    level: str
    projected: bool = False

    def total(self, quarter: Quarter) -> int:
        """Return the consumption of QUARTER, zero without data."""
        return self.quarters.get(quarter, 0)


def entered_by_item(items: Iterable[Item] | None = None
                    ) -> dict[int, dict[Quarter, int]]:
    """Return entered quarterly consumption mapped by item ID, for ITEMS
    or for every item when ITEMS is None."""
    rows = EnteredConsumption.objects.all()
    if items is not None:
        ids = [item.pk for item in items]
        if not ids:
            return {}
        rows = rows.filter(item_id__in=ids)
    found: dict[int, dict[Quarter, int]] = {}
    for item_id, year, quarter, count in rows.values_list(
            "item_id", "year", "quarter", "count"):
        found.setdefault(item_id, {})[(year, quarter)] = count
    return found


def delivery_reversals(movements: QuerySet[Movement], *fields: str
                       ) -> dict[tuple[int | None, ...], str]:
    """Return reversal marks for deliveries grouped by FIELDS.

    Each mark is "reversed" for an entirely reversed group and "partly"
    for a group with both reversed and unreversed deliveries.
    """
    groups = (movements.filter(kind=Movement.Kind.DELIVERY).order_by()
              .values(*fields).annotate(total=Count("pk"),
                                        undone=Count("reversal")))
    return {tuple(group[field] for field in fields):
            "reversed" if group["undone"] == group["total"] else "partly"
            for group in groups if group["undone"]}


@dataclass(frozen=True)
class CountedDelivery:
    """A delivery movement or historical note line that counts as use.

    DAY is the movement or historical note date. NOTE_ID belongs to a
    historical note and is None for movements. RECIPIENT comes from the
    note when present, and is None for own use or an unnamed recipient.
    """

    item_id: int
    item: Item
    day: date
    count: int
    recipient: Recipient | None
    own_use: bool
    note_id: int | None


def counted_deliveries(item: Item | None = None,
                       items: Iterable[Item] | None = None
                       ) -> list[CountedDelivery]:
    """Return unreversed delivery movements and historical note lines.

    ITEM selects one item. Otherwise, ITEMS selects the items to include
    and defaults to all items.
    """
    movements = Movement.objects.filter(
        kind=Movement.Kind.DELIVERY, reversal__isnull=True)
    lines = DeliveryLine.objects.filter(
        delivery_note__historical=True, delivery_note__reversed=False)
    if item is not None:
        movements = movements.filter(item=item)
        lines = lines.filter(item=item)
    elif items is not None:
        ids = [each.pk for each in items]
        if not ids:
            return []
        movements = movements.filter(item_id__in=ids)
        lines = lines.filter(item_id__in=ids)
    note_related = ("delivery_note__recipient", "item__article__substance")
    counted = [
        CountedDelivery(movement.item_id, movement.item, movement.date,
                        movement.count, movement.delivery_recipient,
                        movement.own_use, None)
        for movement in movements.select_related("recipient", *note_related)
    ]
    counted.extend(
        CountedDelivery(line.item_id, line.item, line.delivery_note.date,
                        line.count, line.delivery_note.recipient, False,
                        line.delivery_note_id)
        for line in lines.select_related(*note_related)
    )
    return counted


@dataclass(frozen=True)
class ConsumptionBatch:
    """Preloaded entered consumption and counted deliveries by item ID."""

    entered: dict[int, dict[Quarter, int]]
    deliveries: dict[int, list[CountedDelivery]]
    all_deliveries: list[CountedDelivery]

    @classmethod
    def load(cls, items: Iterable[Item] | None = None) -> "ConsumptionBatch":
        """Load consumption data for ITEMS, or for every item if None."""
        selected = None if items is None else list(items)
        entered = entered_by_item(selected)
        all_deliveries = counted_deliveries(items=selected)
        by_item: dict[int, list[CountedDelivery]] = {}
        for delivery in all_deliveries:
            by_item.setdefault(delivery.item_id, []).append(delivery)
        return cls(entered, by_item, all_deliveries)

    def consumption(self, item: Item, today: date) -> Consumption:
        """Return the consumption of ITEM as of TODAY from preloaded data."""
        return _item_figures(item, self.entered.get(item.pk, {}),
                             self.deliveries.get(item.pk, ()), today)


def vessels_by_substance(vessels: Iterable[Vessel]
                         ) -> dict[int, list[Vessel]]:
    """Group VESSELS by their batch's substance ID, preserving order."""
    grouped: dict[int, list[Vessel]] = {}
    for vessel in vessels:
        grouped.setdefault(vessel.batch.substance_id, []).append(vessel)
    return grouped


# The days of a quarter, in ten-thousandths, so that a projection
# divides whole numbers once.
QUARTER_DAYS = 913125
SCALE = 10000


def quarter_start(quarter: Quarter) -> date:
    """Return the first day of QUARTER."""
    year, number = quarter
    return date(year, 3 * (number - 1) + 1, 1)


def _quarter_mean(quarters: dict[Quarter, int], used: list[Quarter],
                  today: date) -> tuple[int, int, bool]:
    """Return the quarterly mean as a ratio and its projection flag.

    A denominator of zero denotes a mean with no observation period.
    USED is the list of quarters with positive counts.
    """
    if used and all(year == today.year for year, _ in used):
        days = (today - quarter_start(min(used))).days + 1
        total = sum(quarters[key] for key in used)
        return total * QUARTER_DAYS, max(days * SCALE, QUARTER_DAYS), True
    first_year = min((year for year, _ in quarters), default=today.year)
    years = range(first_year, today.year)
    total = sum(count for (year, _), count in quarters.items()
                if year in years)
    return total, 4 * len(years), False


def figures_of(quantity: int, entered: dict[Quarter, int],
               delivered: dict[Quarter, int], today: date,
               status: str = Status.ACTIVE,
               own_use: dict[Quarter, int] | None = None) -> Consumption:
    """Return consumption and stock figures for an item as of TODAY.

    ENTERED and DELIVERED provide quarterly consumption. OWN_USE, when
    given, adds to stock use. Coverage and level compare QUANTITY with
    the mean use, with STATUS determining whether the item is set aside.
    The mean is projected when all positive values are in TODAY's year.
    """
    quarters = {key: entered.get(key, 0) + delivered.get(key, 0)
                for key in sorted({*entered, *delivered})}
    own_use = own_use or {}
    use = {key: quarters.get(key, 0) + own_use.get(key, 0)
           for key in {*quarters, *own_use}}
    consumed = [key for key, count in quarters.items() if count > 0]
    used = [key for key, count in use.items() if count > 0]
    total, span, projected = _quarter_mean(quarters, consumed, today)
    use_total, use_span, _ = _quarter_mean(use, used, today)
    use_mean_quarter = Decimal(use_total) / use_span if use_span else None
    found = level(quantity, use_mean_quarter, status=status,
                  consumed=bool(used),
                  recent=any(year >= today.year - 1 for year, _ in used))
    # Divide whole numbers once to preserve exact coverage at rounding ties.
    coverage = None
    if use_total > 0 and found not in (Level.DORMANT, Level.UNDELIVERED):
        coverage = Decimal(quantity * use_span) / use_total
    return Consumption(
        entered=entered, delivered=delivered, quarters=quarters,
        own_use=own_use, use_mean_quarter=use_mean_quarter,
        use_mean_year=Decimal(4 * use_total) / use_span if use_span else None,
        mean_year=Decimal(4 * total) / span if span else None,
        mean_quarter=Decimal(total) / span if span else None,
        this_year=sum(count for (year, _), count in quarters.items()
                      if year == today.year),
        coverage=coverage, level=found, projected=projected)


def _item_figures(item: Item, entered: dict[Quarter, int],
                  deliveries: Iterable[CountedDelivery],
                  today: date) -> Consumption:
    """Return ITEM's figures from its quarterly entries and deliveries."""
    delivered: dict[Quarter, int] = {}
    own_use: dict[Quarter, int] = {}
    for delivery in deliveries:
        totals = own_use if delivery.own_use else delivered
        key = quarter_of(delivery.day)
        totals[key] = totals.get(key, 0) + delivery.count
    return figures_of(item.quantity, entered, delivered, today,
                      item.status, own_use)


def consumption(item: Item, today: date) -> Consumption:
    """Return the consumption of ITEM as of TODAY at its current stock."""
    return ConsumptionBatch.load([item]).consumption(item, today)


@dataclass(frozen=True)
class Bulk:
    """The open vessels an item can be filled from.

    AMOUNTS pairs each unit the vessels are kept in with their summed
    amount in it, rounded half up to three places. CONTAINERS is the
    number of the item's containers the vessels that convert would
    still fill, counted vessel by vessel; UNCONVERTIBLE counts the
    vessels that do not convert into the item's unit. VESSELS are the
    vessels.
    """

    vessels: list[Vessel] = field(default_factory=list)
    amounts: list[tuple[Decimal, str]] = field(default_factory=list)
    containers: int = 0
    unconvertible: int = 0


def containers_from(vessel: Vessel, item: Item, mass: Number | None
                    ) -> int | None:
    """Return the number of ITEM's containers VESSEL would still fill,
    with MASS the molar mass of the item's substance; None when the
    vessel does not convert into the item's unit."""
    converted = convert(vessel.amount, BASE_UNIT[vessel.unit], item.unit,
                        mass)
    if converted is None:
        return None
    return int((converted / item.size).to_integral_value(ROUND_FLOOR))


def bulk(item: Item, vessels: Iterable[Vessel]) -> Bulk:
    """Return the bulk of ITEM among VESSELS: the open vessels of its
    substance, flasks among them. Each vessel's batch is read."""
    mine = [vessel for vessel in vessels
            if vessel.amount > 0
            and vessel.batch.substance_id == item.article_id]
    if not mine:
        return Bulk()
    mass = molar_mass(item)
    totals: dict[str, Decimal] = {}
    containers = unconvertible = 0
    for vessel in mine:
        totals[vessel.unit] = totals.get(vessel.unit, Decimal(0)) \
            + vessel.amount
        filled = containers_from(vessel, item, mass)
        if filled is None:
            unconvertible += 1
        else:
            containers += filled
    return Bulk(vessels=mine,
                amounts=[(shown(amount, unit), str(Unit(unit).label))
                         for unit, amount in totals.items()],
                containers=containers, unconvertible=unconvertible)


def stock_of(vessels: Iterable[Vessel]) -> list[tuple[Decimal, str]]:
    """Return the amount in the open VESSELS, those holding an amount
    above zero, each unit they are kept in with the summed amount in it,
    rounded half up to three places, and the unit as it is shown."""
    totals: dict[str, Decimal] = {}
    for vessel in vessels:
        if vessel.amount > 0:
            totals[vessel.unit] = totals.get(vessel.unit, Decimal(0)) \
                + vessel.amount
    return [(shown(amount, unit), str(Unit(unit).label))
            for unit, amount in totals.items()]


def newest_first(batches: Iterable[Batch]) -> list[Batch]:
    """Return BATCHES ordered by date, newest first and undated ones
    last, then by ID, newest first."""
    return sorted(batches, key=lambda batch: (
        batch.date is None,
        -(batch.date.toordinal() if batch.date else 0), -batch.pk))


def open_amounts(batches: Iterable[Batch]
                 ) -> dict[int, list[tuple[Decimal, str]]]:
    """Return, for each batch of BATCHES by its ID, the amount in its
    open vessels by unit as ``stock_of`` gives it; a batch without an
    open vessel maps to an empty list."""
    held: dict[int, list[Vessel]] = {batch.pk: [] for batch in batches}
    for vessel in Vessel.objects.open().filter(batch_id__in=held
                                               ).order_by("id"):
        held[vessel.batch_id].append(vessel)
    return {pk: stock_of(vessels) for pk, vessels in held.items()}


@dataclass(frozen=True)
class DeliveryRowInput:
    """One delivery form row for stock-after preview.

    INDEX is the row number. ITEM_ID, BATCH_ID and COUNT are None when
    absent or unparseable. BATCH_MATCHES is true when BATCH_ID belongs to
    the substance of ITEM_ID.
    """

    index: int
    item_id: int | None
    batch_id: int | None
    batch_matches: bool
    count: int | None


@dataclass(frozen=True)
class ItemStockState:
    """Current stock, shares and level parameters of one item.

    QUANTITY is the item's container count and SHARES maps batch ID
    (None for unknown batch) to its container count. MEAN_QUARTER,
    STATUS, CONSUMED and RECENT are the arguments passed to ``level``.
    """

    quantity: int
    shares: Mapping[int | None, int]
    mean_quarter: Number | None
    status: str = Status.ACTIVE
    consumed: bool = True
    recent: bool = True


@dataclass(frozen=True)
class RowStockPreview:
    """Computed stock-after cell for one delivery row.

    INDEX is the row number. BEFORE is None when the row has no item.
    AFTER is set when the row is counted; LEVEL is the level of AFTER
    when counted or of BEFORE otherwise, and None when TOO_FEW is true
    or BEFORE is None. UNKNOWN_SHARE is the count of unknown-batch
    containers in the quantity shown.
    """

    index: int
    before: int | None = None
    after: int | None = None
    level: str | None = None
    too_few: bool = False
    unknown_share: int = 0


@dataclass(frozen=True)
class DeliveryPreview:
    """Computed stock-after cells and row sum for a delivery form."""

    rows: list[RowStockPreview]
    row_count: int
    container_sum: int


def delivery_preview(rows: Sequence[DeliveryRowInput],
                     stocks: Mapping[int, ItemStockState],
                     *, date: date, today: date,
                     historical: bool = False) -> DeliveryPreview:
    """Compute chained stock-after previews and row sums for ROWS.

    STOCKS maps each item ID to its current ``ItemStockState`` as of
    TODAY. A row with an item, a matching batch and a count above zero
    is counted when its count fits the remaining share of its batch plus
    the remaining unknown share, taking from the batch share first and
    then unknown; counted rows carry their reduced quantity and shares
    forward to later rows of the same item. For an undelivered item, a
    counted row projects the level using all its counted rows so far as
    deliveries on DATE. A short row is marked ``too_few`` and is not
    carried forward. When HISTORICAL is true,
    every row with an item shows its current quantity, level and unknown
    share.
    The sum counts every row holding an item in STOCKS with a count
    above zero.
    """
    remaining_qty = {pk: state.quantity for pk, state in stocks.items()}
    remaining_shares = {pk: dict(state.shares)
                        for pk, state in stocks.items()}
    cells: list[RowStockPreview] = []
    row_count = 0
    container_sum = 0
    for row in rows:
        if row.item_id is None or row.item_id not in stocks:
            cells.append(RowStockPreview(index=row.index))
            continue
        state = stocks[row.item_id]
        if row.count is not None and row.count > 0:
            row_count += 1
            container_sum += row.count
        before = remaining_qty[row.item_id]
        shares = remaining_shares[row.item_id]
        unknown_held = shares.get(None, 0)
        lvl = level(before, state.mean_quarter, status=state.status,
                    consumed=state.consumed, recent=state.recent)
        if (not historical and row.batch_id is not None
                and row.batch_matches and row.count is not None
                and row.count > 0):
            batch_held = shares.get(row.batch_id, 0)
            if row.count > batch_held + unknown_held:
                cells.append(RowStockPreview(
                    index=row.index, before=before, too_few=True,
                    unknown_share=unknown_held))
                continue
            from_batch = min(batch_held, row.count)
            shares[row.batch_id] = batch_held - from_batch
            if from_unknown := row.count - from_batch:
                shares[None] = unknown_held - from_unknown
            after = before - row.count
            remaining_qty[row.item_id] = after
            if lvl == Level.UNDELIVERED:
                lvl = figures_of(
                    after, {}, {quarter_of(date): state.quantity - after},
                    today, status=state.status).level
            else:
                lvl = level(after, state.mean_quarter, status=state.status,
                            consumed=state.consumed, recent=state.recent)
            cells.append(RowStockPreview(
                index=row.index, before=before, after=after, level=lvl,
                unknown_share=shares.get(None, 0)))
            continue
        cells.append(RowStockPreview(
            index=row.index, before=before, level=lvl,
            unknown_share=unknown_held))
    return DeliveryPreview(rows=cells, row_count=row_count,
                           container_sum=container_sum)


def item_stock_states(items: Iterable[Item], today: date
                      ) -> dict[int, ItemStockState]:
    """Load current stock, batch shares and level parameters for ITEMS
    as of TODAY."""
    selected = list(items)
    if not selected:
        return {}
    shares_by_item: dict[int, dict[int | None, int]] = {}
    for item_id, batch_id, qty in BatchStock.objects.filter(
            item_id__in=[item.pk for item in selected]).values_list(
                "item_id", "batch_id", "quantity"):
        shares_by_item.setdefault(item_id, {})[batch_id] = qty
    batch = ConsumptionBatch.load(selected)
    states: dict[int, ItemStockState] = {}
    for item in selected:
        cons = batch.consumption(item, today)
        used = [key for key in {*cons.quarters, *cons.own_use}
                if cons.quarters.get(key, 0) + cons.own_use.get(key, 0) > 0]
        states[item.pk] = ItemStockState(
            quantity=sum(shares_by_item.get(item.pk, {}).values()),
            shares=shares_by_item.get(item.pk, {}),
            mean_quarter=cons.use_mean_quarter,
            status=item.status,
            consumed=bool(used),
            recent=any(year >= today.year - 1 for year, _ in used),
        )
    return states


@dataclass(frozen=True)
class PreviewLine:
    """One line of a booking preview.

    LABEL names the record or value. BEFORE is the current value (or the
    single value for an amount taken or a new vessel). AFTER is the value
    after booking, shown after an arrow when set. LEVEL is the item's
    stock level code for a container-count line. MARK is an inline tag
    such as ``Proposal`` or ``too few``. MESSAGE is a refusal explanation
    shown in place of a value after. TOO_FEW flags a shortage.
    """

    label: str
    before: str = ""
    after: str = ""
    level: str | None = None
    mark: str = ""
    message: str = ""
    too_few: bool = False


def _positive_base(amount: Decimal | None, unit: str) -> Decimal | None:
    """Return AMOUNT of UNIT in its base unit when it is above zero and
    does not round to zero in six places of UNIT or its base unit; else
    None."""
    if amount is None:
        return None
    try:
        if amount.quantize(BASE_PLACES, ROUND_HALF_UP) <= 0:
            return None
        base = to_base(amount, unit)
    except InvalidOperation:
        return None
    return base if base > 0 else None


def _vessel_amount_text(base_amount: Decimal, unit: str) -> str:
    """Return BASE_AMOUNT formatted in UNIT as a vessel page shows it."""
    return f"{number_format(shown(base_amount, unit))} {Unit(unit).label}"


def _entered_amount_text(amount: Decimal, unit: str) -> str:
    """Return AMOUNT formatted in UNIT as entered, without trailing zeros."""
    return f"{number_format(plain(amount))} {Unit(unit).label}"


def _level_for(quantity: int, stock: ItemStockState) -> str:
    """Return the stock level for QUANTITY using STOCK's parameters."""
    return level(quantity, stock.mean_quarter, status=stock.status,
                 consumed=stock.consumed, recent=stock.recent)


def fill_preview(
    item: Item,
    stock: ItemStockState,
    *,
    count: int | None,
    vessel: Vessel | None,
    amount: Decimal | None,
    amount_error: bool = False,
) -> list[PreviewLine]:
    """Return the booking preview lines for filling ITEM from VESSEL.

    COUNT is the cleaned positive container count or None. AMOUNT is the
    cleaned entered amount in VESSEL's unit or None; when AMOUNT is None
    and AMOUNT_ERROR is false, the proposed amount is computed for a
    valid COUNT and VESSEL.
    """
    lines: list[PreviewLine] = []
    if count is not None and count > 0:
        after_qty = stock.quantity + count
        lines.append(PreviewLine(
            label=_("Stock"),
            before=str(stock.quantity),
            after=str(after_qty),
            level=_level_for(after_qty, stock),
        ))
    else:
        lines.append(PreviewLine(
            label=_("Stock"),
            before=str(stock.quantity),
            level=_level_for(stock.quantity, stock),
        ))
    if vessel is None:
        return lines

    vessel_before = _vessel_amount_text(vessel.amount, vessel.unit)
    base: Decimal | None = None
    if amount is not None:
        base = _positive_base(amount, vessel.unit)
        if base is not None:
            lines.append(PreviewLine(
                label=_("Amount taken"),
                before=_entered_amount_text(amount, vessel.unit),
            ))
    elif not amount_error and count is not None and count > 0:
        proposed = proposed_amount(item, count, vessel)
        if proposed is None:
            lines.append(PreviewLine(
                label=_("Amount taken"),
                message=_(
                    "Without a molar mass of the substance, enter the "
                    "amount taken."),
            ))
        elif proposed > 0:
            base = proposed
            lines.append(PreviewLine(
                label=_("Amount taken"),
                before=_entered_amount_text(
                    proposed / FACTOR[vessel.unit], vessel.unit),
                mark=_("Proposal"),
            ))

    if base is not None and base > vessel.amount:
        lines.append(PreviewLine(
            label=str(vessel),
            before=vessel_before,
            mark=_("too few"),
            too_few=True,
        ))
    elif base is not None:
        lines.append(PreviewLine(
            label=str(vessel),
            before=vessel_before,
            after=_vessel_amount_text(vessel.amount - base, vessel.unit),
        ))
    else:
        lines.append(PreviewLine(label=str(vessel), before=vessel_before))
    return lines


def item_correction_preview(
    stock: ItemStockState,
    *,
    batch: Batch | None,
    batch_valid: bool,
    count: int | None,
) -> list[PreviewLine]:
    """Return the booking preview lines for correcting an item's share.

    BATCH is the chosen batch or None for the share of unknown batch;
    when BATCH_VALID is false the share line and quantity after are left
    out. COUNT is the cleaned non-negative count or None.
    """
    lines: list[PreviewLine] = []
    if not batch_valid:
        lines.append(PreviewLine(
            label=_("Stock"),
            before=str(stock.quantity),
            level=_level_for(stock.quantity, stock),
        ))
        return lines

    batch_id = batch.pk if batch is not None else None
    share_before = stock.shares.get(batch_id, 0)
    share_label = str(batch) if batch is not None else _("unknown")
    if count is not None and count >= 0:
        qty_after = stock.quantity + (count - share_before)
        lines.append(PreviewLine(
            label=share_label,
            before=str(share_before),
            after=str(count),
        ))
        lines.append(PreviewLine(
            label=_("Stock"),
            before=str(stock.quantity),
            after=str(qty_after),
            level=_level_for(qty_after, stock),
        ))
    else:
        lines.append(PreviewLine(
            label=share_label,
            before=str(share_before),
        ))
        lines.append(PreviewLine(
            label=_("Stock"),
            before=str(stock.quantity),
            level=_level_for(stock.quantity, stock),
        ))
    return lines


def withdrawal_preview(
    vessel: Vessel,
    *,
    amount: Decimal | None,
) -> list[PreviewLine]:
    """Return the booking preview lines for withdrawing AMOUNT from VESSEL."""
    before = _vessel_amount_text(vessel.amount, vessel.unit)
    base = _positive_base(amount, vessel.unit)
    if base is None:
        return [PreviewLine(label=str(vessel), before=before)]
    if base > vessel.amount:
        return [PreviewLine(
            label=str(vessel), before=before, mark=_("too few"), too_few=True)]
    return [PreviewLine(
        label=str(vessel),
        before=before,
        after=_vessel_amount_text(vessel.amount - base, vessel.unit),
    )]


def transfer_preview(
    source: Vessel,
    *,
    amount: Decimal | None,
    target: Vessel | None,
    location: StoragePlace | None,
    destination_missing: bool = False,
) -> list[PreviewLine]:
    """Return the booking preview lines for transferring AMOUNT from SOURCE
    to TARGET or a new vessel at LOCATION.

    When both are absent and DESTINATION_MISSING is true, the new vessel's
    line says a location is missing.
    """
    source_before = _vessel_amount_text(source.amount, source.unit)
    base = _positive_base(amount, source.unit)
    too_few = base is not None and base > source.amount
    if too_few:
        lines = [PreviewLine(
            label=str(source), before=source_before,
            mark=_("too few"), too_few=True)]
    elif base is not None:
        lines = [PreviewLine(
            label=str(source),
            before=source_before,
            after=_vessel_amount_text(source.amount - base, source.unit),
        )]
    else:
        lines = [PreviewLine(label=str(source), before=source_before)]

    if target is not None and location is None:
        target_before = _vessel_amount_text(target.amount, target.unit)
        if base is None or too_few:
            lines.append(PreviewLine(label=str(target), before=target_before))
        else:
            converted = convert(
                base, BASE_UNIT[source.unit], BASE_UNIT[target.unit],
                source.batch.substance.mw)
            if converted is None:
                lines.append(PreviewLine(
                    label=str(target),
                    before=target_before,
                    message=_(
                        "The substance has no molar mass to convert the "
                        "amount into the unit of the target."),
                ))
            else:
                converted = converted.quantize(BASE_PLACES, ROUND_HALF_UP)
                if converted <= 0:
                    lines.append(PreviewLine(
                        label=str(target),
                        before=target_before,
                        message=_(
                            "The amount rounds to zero in the target's unit."),
                    ))
                else:
                    lines.append(PreviewLine(
                        label=str(target),
                        before=target_before,
                        after=_vessel_amount_text(
                            target.amount + converted, target.unit),
                    ))
    elif location is not None and target is None:
        if base is not None and not too_few and amount is not None:
            entered = _entered_amount_text(amount, source.unit)
            lines.append(PreviewLine(
                label=_("New vessel"),
                before=f"{location.path} · {entered}",
            ))
        else:
            lines.append(PreviewLine(
                label=_("New vessel"),
                before=location.path,
            ))
    elif destination_missing and target is None and location is None:
        lines.append(PreviewLine(
            label=_("New vessel"), mark=_("Location missing")))
    return lines


def vessel_correction_preview(
    vessel: Vessel,
    *,
    amount: Decimal | None,
    closed_ok: bool = True,
) -> list[PreviewLine]:
    """Return the booking preview lines for correcting VESSEL to AMOUNT,
    with the difference as entered and signed; the amount before alone
    when AMOUNT is None, negative or unrepresentable, or when CLOSED_OK
    is false because VESSEL takes no booking."""
    before = PreviewLine(label=str(vessel),
                         before=_vessel_amount_text(vessel.amount,
                                                    vessel.unit))
    if amount is None or amount < 0 or not closed_ok:
        return [before]
    unit_label = str(Unit(vessel.unit).label)
    try:
        diff = amount - vessel.amount / FACTOR[vessel.unit]
        if diff == 0:
            delta = f"(0 {unit_label})"
        else:
            sign = "\u2212" if diff < 0 else "+"
            delta = (f"({sign}{number_format(plain(abs(diff)))} "
                     f"{unit_label})")
        after = f"{_entered_amount_text(amount, vessel.unit)} {delta}"
    except InvalidOperation:
        return [before]
    return [replace(before, after=after)]
