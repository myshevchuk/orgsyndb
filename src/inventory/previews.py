"""The previews of bookings that their forms show before booking: the
stock a delivery note leaves each item at, and the amounts and counts a
fill, a withdrawal, a transfer or a correction leaves."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.utils.formats import number_format
from django.utils.translation import gettext as _

from inventory.figures import (BASE_PLACES, ConsumptionBatch, Number,
                               convert, figures_of, level, proposed_amount,
                               quarter_of, to_base)
from inventory.models import (BASE_UNIT, FACTOR, Batch, BatchStock, Item,
                              Level, Status, StoragePlace, Unit, Vessel,
                              plain, shown)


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
