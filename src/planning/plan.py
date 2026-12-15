"""The production plan as the database gives it: which orders belong to
which articles, each article's forecast, and the priority of each order.

Planning works on the articles that have an article number, each the
items of one substance; an order belongs to the article of its substance.
``Plan`` reads the records once and keeps each article's forecast, so a
page asks one plan for every figure it shows.
"""

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import cached_property
from typing import Any, NamedTuple
from urllib.parse import urlencode

from django.utils.translation import gettext as _

from collection.models import Sequence, intermediates, usable_sequences
from inventory.figures import (Consumption, ConsumptionBatch, bulk, convert,
                               molar_mass, vessels_by_substance)
from inventory.models import BASE_UNIT, Article, Item, Level, Unit, Vessel
from planning import forecast
from planning.forecast import Model, Rhythm
from planning.models import Parameters
from tasks.models import OPEN_STATES, Priority, State, Order

# The levels of the items planning leaves out: they have no demand.
UNPLANNED = (Level.DORMANT, Level.UNDELIVERED)


class OrderPriority(NamedTuple):
    """An order's priority as the application uses it.

    PRIORITY is a value of ``tasks.models.Priority``. COMPUTED tells whether
    the forecast sets the priority. SLACK is the order's slack in days,
    or None without a forecast for the active order.
    """

    priority: str
    computed: bool
    slack: float | None

    @property
    def label(self) -> str:
        """The priority as the active language names it."""
        return str(Priority(self.priority).label)


def latest_start(today: date, slack: float) -> date | None:
    """Return TODAY plus SLACK in whole days, rounded down, or None when
    that date lies beyond the calendar's last."""
    try:
        return today + timedelta(days=math.floor(slack))
    except OverflowError:
        return None


@dataclass(frozen=True)
class ItemForecast:
    """An item of an article with its forecast.

    MODEL is its demand model, None without demand; RUNWAY_ON_HAND the
    days its quantity lasts at the certainty, None without demand; SIZE
    its container size in the article's bulk unit, None when it does not
    convert. FIGURES is its consumption, RHYTHM its delivery rhythm, and
    FILL whether filling it from bulk is due: its runway on hand is
    below the buffer and the open vessels would fill at least one of its
    containers.
    """

    item: Item
    model: Model | None
    runway_on_hand: float | None
    size: Decimal | None
    figures: Consumption
    rhythm: Rhythm
    fill: bool

    @property
    def per_year(self) -> Decimal | None:
        """The demand per year in containers, rounded half up to one
        place; None without demand."""
        if self.model is None:
            return None
        return Decimal(str(self.model.per_year)).quantize(
            Decimal("0.1"), ROUND_HALF_UP)


@dataclass(frozen=True)
class ArticleForecast:
    """The forecast of an article that has demand.

    SUBSTANCE is the article's substance and NAME its name; ITEMS are
    all its items in the item list's order. BULK_UNIT is the unit its
    bulk is counted in, USABLE_BULK what its open vessels that convert
    can fill in whole containers, and UNCONVERTIBLE whether an open
    vessel does not convert. CERTAINTY is the one each item with demand
    is planned at. RUNWAY, SLACK and LATEST_START follow from those and
    from SYNTHESIS_DAYS, the longest of the last BASIS_COUNT syntheses
    or, with BASIS_COUNT None, the default. YIELD_AMOUNT is what a new
    synthesis must yield in the bulk unit, None when no item with demand
    converts, and YIELD_MG the same
    in mg when the bulk unit is µmol; LACKING maps the ID of each item
    with demand that does not convert to the containers it lacks. ROUGH
    tells whether any figure comes from the quarterly model.
    """

    article_number: str
    substance: Any
    name: str
    items: list[ItemForecast]
    parameters: Parameters
    bulk_unit: str
    usable_bulk: Decimal
    unconvertible: bool
    certainty: float
    runway: float
    synthesis_days: int
    basis_count: int | None
    slack: float
    latest_start: date | None
    priority: str
    yield_days: int
    yield_amount: Decimal | None
    yield_mg: int | None
    lacking: dict[int, int]
    rough: bool

    @property
    def listed(self) -> bool:
        """Whether the planning list shows the article without
        ``all=1``: its priority is high or medium, an item is to be
        filled from bulk, or an open vessel does not convert."""
        return (self.priority in (Priority.HIGH, Priority.MEDIUM)
                or any(entry.fill for entry in self.items)
                or self.unconvertible)

    @property
    def priority_label(self) -> str:
        """The priority as the active language names it."""
        return str(Priority(self.priority).label)

    @property
    def bulk_unit_label(self) -> str:
        """The bulk unit as it is shown, such as ``µmol``."""
        return str(Unit(self.bulk_unit).label)

    @property
    def last_delivery(self) -> date | None:
        """The latest date of the counted deliveries of its items, or
        None."""
        return max((entry.rhythm.last for entry in self.items
                    if entry.rhythm.last), default=None)

    @property
    def lacking_items(self) -> list[tuple[Item, int]]:
        """The items of LACKING with the containers each lacks, in the
        item list's order."""
        return [(entry.item, self.lacking[entry.item.pk])
                for entry in self.items if entry.item.pk in self.lacking]

    def entry(self, item: Item) -> ItemForecast | None:
        """Return the forecast of ITEM among its items, or None."""
        return next((entry for entry in self.items
                     if entry.item.pk == item.pk), None)


@dataclass(frozen=True)
class OrderLine:
    """A planned or running order of an article with its expected end date.

    The order is LATE when its slack is below zero.
    """

    order: Order
    end: date
    late: bool


class Start(NamedTuple):
    """Where a synthesis by SEQUENCE can start: at its STEP, from 1,
    taking the INTERMEDIATE of the step before it, a substance with an
    open vessel, from stock; INTERMEDIATE is None for step 1."""

    sequence: Sequence
    step: int
    intermediate: Any

    @property
    def label(self) -> str:
        """The planning list's synthesis action for the start, in the
        active language."""
        if self.intermediate is None:
            return _("Plan synthesis via %(sequence)s") % {
                "sequence": self.sequence.key}
        return _("Plan synthesis via %(sequence)s from step %(step)s, "
                 "%(name)s in stock") % {
                     "sequence": self.sequence.key, "step": self.step,
                     "name": self.intermediate.shown_name}

    @property
    def link(self) -> str:
        """The path of the new-order form with the sequence's target and
        the sequence's ID fixed, and the step filled in."""
        return "/orders/new/?" + urlencode({
            "substance": self.sequence.target_id,
            "sequence": self.sequence.key, "start_step": self.step,
            "fixed": 1})


@dataclass(frozen=True)
class Row:
    """An article of the planning list with its ORDERS and the actions
    due: the items to FILL, whether to CHECK_BULK, and whether to
    PLAN_SYNTHESIS. STARTS are the starts of the sequences that make
    the article's substance, in order of ID. LISTED tells whether the
    list shows it without ``all=1``."""

    forecast: ArticleForecast
    orders: list[OrderLine]
    fill: list[Item]
    check_bulk: bool
    plan_synthesis: bool
    starts: list[Start]

    @property
    def listed(self) -> bool:
        """Whether its priority is high or medium or an action is due."""
        return self.forecast.listed


@dataclass(frozen=True)
class ArticleLine:
    """An article an order matches, with its forecast, None without
    demand."""

    article_number: str
    forecast: ArticleForecast | None


def stocked_substance_ids() -> set[int]:
    """Return the IDs of all substances that hold an open vessel."""
    return set(
        Vessel.objects.filter(amount__gt=0)
        .order_by()
        .values_list("batch__substance_id", flat=True)
        .distinct()
    )


def stocked_intermediates(
    sequence: Sequence,
    step_intermediates: list[Any] | None = None,
    stocked: set[int] | None = None,
) -> dict[int, Any]:
    """Return stocked preceding intermediates of SEQUENCE by step number.

    Map each step number after 1 whose preceding step's intermediate has
    an open vessel to that intermediate substance. STEP_INTERMEDIATES,
    when given, are the intermediates between consecutive steps of
    SEQUENCE; STOCKED, when given, is the set of substance IDs holding
    an open vessel, defaulting to every open vessel in the database.
    """
    if step_intermediates is None:
        step_intermediates = intermediates(
            [step.entry for step in sequence.steps.all()])
    if stocked is None:
        stocked = stocked_substance_ids()
    return {
        step: intermediate
        for step, intermediate in enumerate(step_intermediates, start=2)
        if intermediate is not None and intermediate.pk in stocked
    }


def sequence_start(
    sequence: Sequence,
    step_intermediates: list[Any] | None = None,
    stocked: set[int] | None = None,
) -> Start:
    """Return where a synthesis by SEQUENCE can start from stock.

    Return the last step after 1 whose preceding step's intermediate has
    an open vessel, of any kind or source, or step 1 when none has.
    STEP_INTERMEDIATES and STOCKED avoid re-querying when the caller
    already holds them.
    """
    by_step = stocked_intermediates(sequence, step_intermediates, stocked)
    if not by_step:
        return Start(sequence, 1, None)
    step = max(by_step)
    return Start(sequence, step, by_step[step])


class Plan:
    """The forecasts as of TODAY under PARAMETERS, the current ones by
    default.

    The records are read when first needed and kept, as is each
    article's forecast; a plan reflects the database as it was then.
    """

    def __init__(self, today: date,
                 parameters: Parameters | None = None, *,
                 batch: ConsumptionBatch | None = None,
                 article_number: str | None = None) -> None:
        self.today = today
        self.parameters = parameters or Parameters.current()
        self._batch = batch
        self._article_number = article_number
        self._forecasts: dict[str, ArticleForecast | None] = {}

    @cached_property
    def items(self) -> dict[str, list[Item]]:
        """The items whose article has an article number, by article
        number, each in the item list's order."""
        queryset = Item.objects.select_related("article__substance")
        if self._article_number is not None:
            queryset = queryset.filter(
                article__article_number=self._article_number)
        else:
            queryset = queryset.filter(article__article_number__isnull=False)
        found: dict[str, list[Item]] = {}
        for item in sorted(queryset, key=Item.sort_key):
            found.setdefault(item.article_number, []).append(item)
        return found

    @cached_property
    def consumption_batch(self) -> ConsumptionBatch:
        """The preloaded entered consumption and counted deliveries
        for this plan's scope."""
        if self._batch is not None:
            return self._batch
        if self._article_number is not None:
            scoped = [item for group in self.items.values() for item in group]
            return ConsumptionBatch.load(scoped)
        return ConsumptionBatch.load()

    @cached_property
    def numbers(self) -> dict[int, str]:
        """The article numbers of the numbered articles, with items or
        without, by the ID of their substance."""
        queryset = Article.objects.filter(
            article_number=self._article_number
        ) if self._article_number is not None else Article.objects.filter(
            article_number__isnull=False)
        return dict(queryset.values_list("pk", "article_number"))

    @cached_property
    def vessels(self) -> list[Vessel]:
        """The open vessels, flasks among them, each with its batch."""
        queryset = Vessel.objects.filter(amount__gt=0).select_related(
            "batch")
        if self._article_number is not None:
            substances = {item.article_id for group in self.items.values()
                          for item in group}
            if not substances:
                return []
            queryset = queryset.filter(batch__substance_id__in=substances)
        return list(queryset)

    @cached_property
    def vessels_by_substance(self) -> dict[int, list[Vessel]]:
        """The open vessels grouped by their batch's substance ID."""
        return vessels_by_substance(self.vessels)

    @cached_property
    def stocked_substances(self) -> set[int]:
        """The IDs of the substances that hold an open vessel."""
        if self._article_number is None:
            return set(self.vessels_by_substance)
        return set(Vessel.objects.filter(amount__gt=0).values_list(
            "batch__substance_id", flat=True).distinct())

    @cached_property
    def sequences(self) -> dict[int, list[tuple[Sequence, list[Any]]]]:
        """The usable sequences by target ID, with each step transition."""
        found: dict[int, list[tuple[Sequence, list[Any]]]] = {}
        for sequence in usable_sequences():
            entries = [step.entry for step in sequence.steps.all()]
            found.setdefault(sequence.target_id, []).append(
                (sequence, intermediates(entries)))
        return found

    def starts(self, found: ArticleForecast) -> list[Start]:
        """Return where a synthesis of the substance of FOUND can start,
        one start for each sequence of ``sequences`` that makes it, in
        order of ID: the last step whose preceding step's intermediate
        has an open vessel, of any kind or source, or step 1 when none
        has."""
        stocked = self.stocked_substances
        return [
            sequence_start(sequence, step_intermediates, stocked)
            for sequence, step_intermediates in self.sequences.get(
                found.substance.pk, [])
        ]

    @cached_property
    def orders(self) -> list[Order]:
        """Every order in this plan's scope."""
        queryset = Order.objects.select_related("substance").prefetch_related(
            "tasks")
        if self._article_number is not None:
            substances = {item.article_id for group in self.items.values()
                          for item in group}
            if not substances:
                return []
            queryset = queryset.filter(substance_id__in=substances)
        return list(queryset)

    @cached_property
    def orders_by_substance(self) -> dict[int, list[Order]]:
        """The orders grouped by their substance ID."""
        grouped: dict[int, list[Order]] = {}
        for order in self.orders:
            grouped.setdefault(order.substance_id, []).append(order)
        return grouped

    def matches(self, order: Order, article_number: str) -> bool:
        """Whether ORDER names the substance of the article
        ARTICLE_NUMBER."""
        return self.numbers.get(order.substance_id) == article_number

    def matching(self, order: Order) -> list[str]:
        """Return the article numbers ORDER matches: that of its
        substance's article, when it has a number, or none."""
        number = self.numbers.get(order.substance_id)
        return [] if number is None else [number]

    def forecasts(self) -> list[ArticleForecast]:
        """Return the forecast of every article that has one, by article
        number."""
        return [found for found in map(self.forecast, sorted(self.items))
                if found is not None]

    def forecast(self, article_number: str) -> ArticleForecast | None:
        """Return the forecast of ARTICLE_NUMBER, None when none of its
        items has demand or it has none."""
        if article_number not in self._forecasts:
            self._forecasts[article_number] = self._forecast(article_number)
        return self._forecasts[article_number]

    def _forecast(self, article_number: str) -> ArticleForecast | None:
        """Return the forecast of ARTICLE_NUMBER, read afresh."""
        items = self.items.get(article_number, [])
        if not items:
            return None
        settings = self.parameters
        batch = self.consumption_batch
        item_figures = [(item, batch.consumption(item, self.today))
                        for item in items]
        planned = [item for item, figures in item_figures
                   if figures.level not in UNPLANNED]
        if not planned:
            return None
        mass = molar_mass(items[0])
        unit = Unit.UMOL if mass else BASE_UNIT[planned[0].unit]
        vessels = self.vessels_by_substance.get(items[0].article_id, [])
        entries = [self._item(item, unit, mass, figures, vessels)
                   for item, figures in item_figures]
        held = [entry for entry in entries if entry.model is not None]
        if not held:
            return None
        largest = max((entry.size for entry in held
                       if entry.size is not None), default=Decimal(0))
        converted = [convert(vessel.amount, BASE_UNIT[vessel.unit], unit,
                             mass) for vessel in vessels]
        usable = forecast.usable_bulk(
            [amount for amount in converted if amount is not None],
            largest)
        holdings = [(entry.model, entry.item.quantity, entry.size)
                    for entry in entries]
        runway = forecast.article_runway(holdings, usable,
                                         settings.certainty)
        days, basis = forecast.synthesis_time(
            self._durations(article_number),
            settings.default_synthesis_days)
        slack = runway - settings.buffer_days - days
        each = forecast.joint_certainty(settings.certainty, len(held))
        horizon = days + settings.buffer_days + settings.target_days
        produced, mg = self._yield(held, horizon, each, usable, unit, mass)
        return ArticleForecast(
            article_number=article_number,
            substance=items[0].article.substance, name=items[0].name,
            items=entries,
            parameters=settings, bulk_unit=unit, usable_bulk=usable,
            unconvertible=any(amount is None for amount in converted),
            certainty=each, runway=runway, synthesis_days=days,
            basis_count=basis, slack=slack,
            latest_start=latest_start(self.today, slack),
            priority=forecast.priority(slack, settings.high_days,
                                       settings.medium_days),
            yield_days=horizon, yield_amount=produced, yield_mg=mg,
            lacking={entry.item.pk: forecast.lacking(
                entry.model, entry.item.quantity, horizon, each)
                for entry in held if entry.size is None},
            rough=any(entry.model.rough for entry in held))

    @staticmethod
    def _yield(held: list[ItemForecast], horizon: int, each: float,
               usable: Decimal, unit: str, mass: Decimal | None
               ) -> tuple[Decimal | None, int | None]:
        """Return what a new synthesis must yield for the items HELD, all
        with demand, to last HORIZON days at the certainty EACH, beyond
        their containers and the USABLE bulk: in UNIT, rounded up to a
        whole number, and in mg, rounded up, when UNIT is µmol and MASS,
        the molar mass, converts. Either is None when it cannot be
        given, the first when no item of HELD converts."""
        filled = [entry for entry in held if entry.size is not None]
        if not filled:
            return None, None
        exact = max(Decimal(0), sum(
            (forecast.lacking(entry.model, entry.item.quantity, horizon,
                              each) * entry.size for entry in filled),
            Decimal(0)) - usable)
        mg = None
        if unit == Unit.UMOL and mass:
            mg = int(forecast.whole(convert(exact, Unit.UMOL, Unit.MG,
                                            mass)))
        return forecast.whole(exact), mg

    def _item(self, item: Item, unit: str, mass: Decimal | None,
              figures: Consumption, vessels: list[Vessel]) -> ItemForecast:
        """Return the forecast of ITEM with its size in UNIT, MASS being
        the molar mass of its substance; a dormant or never-delivered
        item has no demand model."""
        entered = self.consumption_batch.entered.get(item.pk, {})
        totals: dict[tuple[date, tuple[str, int | None]], int] = defaultdict(
            int)
        for delivery in self.consumption_batch.deliveries.get(item.pk, ()):
            if delivery.note_id is not None:
                event_key: tuple[str, int | None] = ("note", delivery.note_id)
            elif delivery.own_use:
                event_key = ("own_use", None)
            else:
                event_key = ("delivery",
                             delivery.recipient.pk
                             if delivery.recipient is not None else None)
            totals[delivery.day, event_key] += delivery.count
        events = [(day, count) for (day, _), count in totals.items()]
        model = None if figures.level in UNPLANNED else forecast.demand(
            entered, events, self.today, self.parameters)
        on_hand = None if model is None else model.runway(
            item.quantity, self.parameters.certainty)
        return ItemForecast(
            item=item, model=model, runway_on_hand=on_hand,
            size=convert(item.size, item.unit, unit, mass),
            figures=figures,
            rhythm=forecast.rhythm((day for day, _ in events), self.today),
            fill=(on_hand is not None
                  and on_hand < self.parameters.buffer_days
                  and bulk(item, vessels).containers > 0))

    def _durations(self, article_number: str) -> list[int]:
        """Return the durations in days of the ended orders that match
        ARTICLE_NUMBER and are neither cancelled nor failed, each at
        least 1, ordered by end date, then start date, then number."""
        items = self.items.get(article_number, [])
        if not items:
            return []
        ended = sorted(
            (order for order in self.orders_by_substance.get(
                items[0].article_id, ())
             if order.state == State.ENDED and order.started),
            key=lambda order: (order.ended, order.started, order.serial))
        return [max(1, (order.ended - order.started).days)
                for order in ended]

    def remaining(self, order: Order, found: ArticleForecast) -> int:
        """Return the days ORDER still needs of the synthesis time of
        FOUND: all of it while planned, less the days since its start
        while running, at least zero."""
        if order.started is None:
            return found.synthesis_days
        return max(0, found.synthesis_days
                   - (self.today - order.started).days)

    def order_slack(self, order: Order) -> float | None:
        """Return the slack of ORDER in days, None unless it is planned or
        running and matches an article with a forecast: the smallest,
        over those articles, of the runway less the buffer less its
        remaining time."""
        if order.state not in OPEN_STATES:
            return None
        slacks = [found.runway - self.parameters.buffer_days
                  - self.remaining(order, found)
                  for found in map(self.forecast, self.matching(order))
                  if found is not None]
        return min(slacks, default=None)

    def order_priority(self, order: Order) -> OrderPriority:
        """Return ORDER's entered, computed or default priority and slack."""
        slack = self.order_slack(order)
        if order.priority:
            return OrderPriority(order.priority, False, slack)
        if slack is None:
            return OrderPriority(Priority.MEDIUM, False, None)
        return OrderPriority(
            forecast.priority(slack, self.parameters.high_days,
                              self.parameters.medium_days), True, slack)

    def order_lines(self, found: ArticleForecast) -> list[OrderLine]:
        """Return the planned and running orders that match the article of
        FOUND, running first, then by number."""
        active = sorted(
            (order for order in self.orders_by_substance.get(
                found.substance.pk, ()) if order.state in OPEN_STATES),
            key=lambda order: (order.state != State.RUNNING, order.serial))
        lines = []
        for order in active:
            remaining = self.remaining(order, found)
            slack = self.order_slack(order)
            lines.append(OrderLine(
                order=order,
                end=self.today + timedelta(days=remaining),
                late=slack is not None and slack < 0))
        return lines

    def row(self, found: ArticleForecast) -> Row:
        """Return the planning list's row of FOUND."""
        orders = self.order_lines(found)
        return Row(
            forecast=found, orders=orders,
            fill=[entry.item for entry in found.items if entry.fill],
            check_bulk=found.unconvertible,
            plan_synthesis=(found.priority in (Priority.HIGH,
                                               Priority.MEDIUM)
                            and not orders and not found.unconvertible),
            starts=self.starts(found))

    def articles_of(self, order: Order) -> list[ArticleLine]:
        """Return the articles ORDER matches, each with its forecast."""
        return [ArticleLine(number, self.forecast(number))
                for number in self.matching(order)]


def article(article_number: str, today: date) -> ArticleForecast | None:
    """Return the forecast of ARTICLE_NUMBER as of TODAY under the
    current parameters, None when none of its items has demand or it has
    no item."""
    return Plan(today, article_number=article_number).forecast(
        article_number)


def order_priority(order: Order, today: date) -> OrderPriority:
    """Return the priority of ORDER as of TODAY under the current
    parameters: computed from its slack when it is planned or running
    and matches an article with a forecast, else the one entered."""
    return Plan(today).order_priority(order)
