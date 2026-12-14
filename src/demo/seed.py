"""Write and replace the demo data set inside a transaction."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from unittest import mock

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.color import no_style
from django.core.exceptions import ValidationError
from django.db import connection
from django.utils import timezone

from accounts.models import User
from collection.models import (EntrySubstance, Procedure, ScopeEntry,
                               Sequence, Step)
from demo import data, fixtures
from demo.models import DemoMark
from demo.registry import DemoSubstance, DemoTerm
from inventory import bookings
from inventory.models import (Article, ArticleCategory, Batch, BatchStock,
                              DeliveryLine, DeliveryNote, EnteredConsumption,
                              Item, Movement, Recipient, StoragePlace,
                              Supplier, Vessel, VesselMovement)
from journal.entries import entry_for
from journal.models import Entry, Notebook
from orgsyndb_web import lock
from planning.models import Parameters
from registry.models import Substance, SubstanceClass
from tasks.models import (CLOSED_STATES, Counter, State, Task, TaskKind,
                          Order, Stage, WorkStatus)
from tasks.stages import StageChange, append_stage, finish_stages
from tasks.task_kinds import ANALYTICS_CHECKS, add_analytics_checks
from vocabulary.models import (BaseTerm, BaseTreeTerm, ChemicalClass, Group,
                               Project, ReactionType)

TERMS = (ChemicalClass, Group, Project, ReactionType)


@dataclass(frozen=True)
class Summary:
    """What a seed wrote: the number of each kind of record."""

    accounts: int
    substances: int
    items: int
    notes: int
    orders: int


def histories() -> list[type]:
    """Return the historical models of every record that keeps a change
    history."""
    return [model for model in apps.get_models()
            if model.__name__.startswith("Historical")]


def holds_records() -> bool:
    """Return whether the database contains any lab records."""
    return any(model.objects.exists() for model in (
        get_user_model(), Notebook, Entry, Substance, *TERMS,
        ArticleCategory, Recipient, Supplier, StoragePlace, Article, Order,
        Item, DeliveryNote, Batch,
        EnteredConsumption, Parameters, Procedure, Sequence, DemoMark,
        *histories()))


def is_demo() -> bool:
    """Whether the database holds the demo mark."""
    return DemoMark.objects.exists()


def _delete_tree(model: type[BaseTreeTerm]) -> None:
    """Delete the terms of MODEL, with children before their parents.

    Raise ProtectedError if a reference prevents deletion.
    """
    while model.objects.filter(children__isnull=True).delete()[0]:
        pass
    model.objects.all().delete()


def clear() -> None:
    """Delete every lab record, with its movements, lines and change
    history, and set the order counter to zero. The caller provides the
    transaction, in which the lock (``orgsyndb_web.lock``) is taken
    first.

    Delete dependent records before the records they protect.
    """
    lock.hold()
    Movement.objects.exclude(reverses=None).delete()
    Movement.objects.all().delete()
    DeliveryLine.objects.all().delete()
    BatchStock.objects.all().delete()
    DeliveryNote.objects.all().delete()
    VesselMovement.objects.exclude(transfer=None).delete()
    VesselMovement.objects.exclude(reverses=None).delete()
    VesselMovement.objects.all().delete()
    Vessel.objects.all().delete()
    # Analytics can name a batch that points back to its parent run.
    Task.objects.filter(batch__isnull=False).update(batch=None)
    Batch.objects.all().delete()
    Task.objects.all().delete()
    Stage.objects.all().delete()
    Order.objects.all().delete()
    Step.objects.all().delete()
    Sequence.objects.all().delete()
    EntrySubstance.objects.all().delete()
    ScopeEntry.objects.all().delete()
    Procedure.objects.all().delete()
    Entry.objects.all().delete()
    Notebook.objects.all().delete()
    EnteredConsumption.objects.all().delete()
    Item.objects.all().delete()
    Article.objects.all().delete()
    ArticleCategory.objects.all().delete()
    Recipient.objects.all().delete()
    Supplier.objects.all().delete()
    _delete_tree(StoragePlace)
    SubstanceClass.objects.all().delete()
    Substance.objects.all().delete()
    for model in (ChemicalClass, Group, Project):
        _delete_tree(model)
    ReactionType.objects.all().delete()
    Parameters.objects.all().delete()
    DemoMark.objects.all().delete()
    for model in histories():
        model.objects.all().delete()
    get_user_model().objects.all().delete()
    Counter.objects.filter(name="order").update(value=0)


@contextmanager
def clock(moment: datetime) -> Iterator[None]:
    """Make ``django.utils.timezone.now`` return MOMENT for the length of
    the block."""
    with mock.patch("django.utils.timezone.now", return_value=moment):
        yield


def write(today: date, language: str) -> Summary:
    """Seed an empty lab database as of TODAY, with texts in LANGUAGE.

    Mark the database as seeded on TODAY and return the record counts.

    The caller provides the transaction. Raise ``bookings.Refused`` or
    ValidationError when a change is refused.
    """
    writer = _Writer()
    for change in data.changes(today, language):
        with clock(change.moment):
            writer.make(change)
    DemoMark.objects.create(seeded_on=today)
    _reset_account_keys()
    return Summary(accounts=len(writer.users),
                   substances=Substance.objects.count(),
                   items=len(writer.items), notes=len(writer.notes),
                   orders=len(writer.orders))


def _reset_account_keys() -> None:
    """Move the account table's key sequence past the highest key, so
    that an account created after the demo accounts, whose keys were
    given, takes a key above them."""
    with connection.cursor() as cursor:
        for statement in connection.ops.sequence_reset_sql(
                no_style(), [get_user_model()]):
            cursor.execute(statement)


class _Writer:
    """The records the changes made so far, by their keys."""

    def __init__(self) -> None:
        self.users: dict[str, User] = {}
        self.terms: dict[DemoTerm, BaseTerm] = {}
        self.substances: dict[DemoSubstance, Substance] = {}
        self.categories: dict[str, ArticleCategory] = {}
        self.recipients: dict[str, Recipient] = {}
        self.suppliers: dict[str, Supplier] = {}
        self.places: dict[str, StoragePlace] = {}
        self.items: dict[str, Item] = {}
        self.batches: dict[str, Batch] = {}
        self.vessels: dict[str, Vessel] = {}
        self.notes: dict[str, DeliveryNote] = {}
        self.orders: dict[str, Order] = {}
        self.parameters: Parameters | None = None

    def make(self, change: data.Change) -> None:
        """Make CHANGE through the write path of its kind."""
        user = self.users.get(change.user)
        day = change.moment.date()
        match change:
            case data.CreateAccount(account=account):
                self.users[account.username] = self.account(change)
            case data.LoadRegistry():
                self.terms, self.substances = fixtures.write_registry(
                    self.users, self.users[change.user])
            case data.CreateCategory():
                category = ArticleCategory(
                    label=change.label,
                    label_de=change.label_de)
                category.full_clean()
                category._history_user = user
                category.save()
                self.categories[change.key] = category
            case data.CreateRecipient():
                recipient = Recipient(
                    label=change.label,
                    label_de=change.label_de)
                recipient.full_clean()
                recipient._history_user = user
                recipient.save()
                self.recipients[change.key] = recipient
            case data.CreateSupplier():
                supplier = Supplier(
                    label=change.label,
                    label_de=change.label_de)
                supplier.full_clean()
                supplier._history_user = user
                supplier.save()
                self.suppliers[change.key] = supplier
            case data.CreatePlace():
                place = StoragePlace(
                    label=change.label,
                    label_de=change.label_de,
                    parent=(self.places[change.parent]
                            if change.parent else None))
                place.full_clean()
                place._history_user = user
                place.save()
                self.places[change.key] = place
            case data.NameRunEntry():
                stage = self.stage(change.order, change.position)
                runs = stage.tasks.filter(kind=TaskKind.RUN)
                if runs.count() < change.number:
                    self.add_task(user, stage.order, TaskKind.RUN, stage)
                run = self.run(change.order, change.position, change.number)
                run.journal_entry = entry_for(change.entry)
                run._history_user = user
                run.save(update_fields=["journal_entry"])
            case data.FinishRun():
                run = self.run(change.order, change.position, change.number)
                run.change_status(WorkStatus.FAILED if change.failed
                                  else WorkStatus.DONE, day, user)
            case data.WriteProcedures():
                fixtures.write_procedures(
                    self.users, user, self.terms, self.substances)
            case data.SaveParameters(fields=fields):
                self.save_parameters(user, fields)
            case data.OpenItem():
                substance = self.substances[change.substance]
                category = (self.categories[change.category]
                            if change.category else None)
                article = Article.objects.filter(substance=substance).first()
                if article is None:
                    article = bookings.create_article(
                        user, substance=substance,
                        article_number=change.article_number,
                        category=category)
                elif category is not None:
                    article = bookings.set_category(user, article, category)
                self.items[change.key] = bookings.create_item(
                    user, article=article,
                    size=change.size, unit=change.unit,
                    quantity=change.quantity,
                    place=(self.places[change.place]
                           if change.place else None),
                    date=day)
            case data.EnterConsumption():
                bookings.enter_consumption(
                    user, self.items[change.item], year=change.year,
                    quarter=change.quarter, count=change.count)
            case data.BookNote():
                self.notes[change.number] = bookings.book_historical_note(
                    user, date=change.day,
                    lines=[(self.items[key], self.batches[batch], count)
                           for key, batch, count in change.lines],
                    number=change.number,
                    recipient=(self.recipients[change.recipient]
                               if change.recipient else None))
            case data.BookDelivery():
                bookings.book_open(
                    user, date=day,
                    recipient=(self.recipients[change.recipient]
                               if change.recipient else None),
                    own_use=change.own_use, lines=[
                        (self.items[change.item], self.batches[change.batch],
                         change.count)])
            case data.CollectNote():
                recipient = self.recipients[change.recipient]
                self.notes[change.number] = bookings.collect_note(
                    user, date=day, number=change.number,
                    recipient=recipient,
                    deliveries=list(bookings.open_deliveries().filter(
                        date__lt=day, recipient=recipient)))
            case data.ReverseNote():
                self.notes[change.number] = bookings.reverse_historical(
                    user, self.notes[change.number], note=change.note)
            case data.ReverseDelivery():
                movement = Movement.objects.exclude(delivery_note=None).get(
                    item=self.items[change.item],
                    batch=self.batches[change.batch], date=change.day,
                    kind=Movement.Kind.DELIVERY)
                bookings.reverse(user, movement, note=change.note)
            case data.RecordBatch():
                batch = bookings.record_batch(
                    user, substance=self.substances[change.substance],
                    source=change.source, number=change.number,
                    run=self.run(*change.run) if change.run else None,
                    date=change.date,
                    supplier=(self.suppliers[change.supplier]
                              if change.supplier else None),
                    supplier_article_number=change.supplier_article_number,
                    supplier_batch=change.supplier_batch,
                    amount=change.amount, unit=change.unit,
                    location=(self.places[change.location]
                              if change.location else None))
                self.batches[change.key] = batch
                if change.amount is not None:
                    self.vessels[change.key] = batch.vessels.get()
            case data.Withdraw():
                bookings.withdraw(user, self.vessels[change.vessel],
                                  run=self.run(change.order, change.position),
                                  amount=change.amount, date=day)
            case data.Fill():
                bookings.fill(user, self.items[change.item],
                              count=change.count, date=day,
                              vessel=self.vessels[change.vessel],
                              amount=change.amount)
            case data.Transfer():
                bookings.transfer(
                    user, self.vessels[change.vessel],
                    amount=change.amount,
                    location=(self.places[change.location]
                              if change.location else None),
                    date=day)
            case data.Dispose():
                bookings.dispose(user, self.vessels[change.vessel],
                                 change.amount, day, change.note)
            case data.SetStatus():
                item = Item.objects.get(pk=self.items[change.item].pk)
                item.status = change.status
                item._history_user = user
                item.save(update_fields=["status"])
            case data.Correct():
                bookings.correct(
                    user, self.items[change.item], count=change.count,
                    note=change.note, date=day,
                    batch=self.batches[change.batch] if change.batch
                    else None)
            case data.OpenVessel():
                vessel = self.vessels[change.vessel]
                vessel.refresh_from_db(fields=["opened_on"])
                if vessel.opened_on is None:
                    vessel.opened_on = day
                    vessel.full_clean()
                    vessel._history_user = user
                    vessel.save(update_fields=["opened_on"])
            case data.CorrectVessel():
                bookings.correct_vessel(
                    user, self.vessels[change.vessel],
                    amount=change.amount, note=change.note, date=day)
            case data.SaveOrder():
                self.save_order(user, change.key, change.fields,
                                change.free_stages)
            case data.FinishOrderStages():
                order = self.orders[change.key]
                for stage in order.stages.all()[:change.count]:
                    if not stage.finished:
                        stage.change_status(WorkStatus.DONE, day, user)
            case data.OrderFollowUp():
                order = self.orders[change.key]
                if change.complete:
                    order.tasks.get(kind=change.task_kind).change_status(
                        WorkStatus.DONE, day, user)
                else:
                    self.add_task(user, order, change.task_kind)
            case data.RunningOrderWork():
                order = self.orders[change.key]
                stage = order.stages.order_by("position").last()
                analytics = self.add_task(
                    user, order, TaskKind.ANALYTICS,
                    parent=stage.tasks.get(kind=TaskKind.RUN))
                add_analytics_checks(analytics, ANALYTICS_CHECKS, user)
                for check in analytics.checklist.all()[:2]:
                    check.toggle(day, user)
                self.add_task(user, order, TaskKind.FILLING, stage)
            case _:
                raise TypeError(f"unknown change: {change!r}")

    def stage(self, order: str, position: int) -> Stage:
        """Return the stage at POSITION of the order ORDER."""
        return self.orders[order].stages.get(position=position)

    def run(self, order: str, position: int, number: int = 1) -> Task:
        """Return run NUMBER of stage POSITION of ORDER."""
        return self.stage(order, position).tasks.filter(
            kind=TaskKind.RUN)[number - 1]

    def account(self, change: data.CreateAccount) -> Any:
        """Create the account of CHANGE, with the password
        ``data.PASSWORD`` or none usable and its email address, joined
        at the change's moment, and the primary key of its position in
        ``data.ACCOUNTS``, from 1."""
        account = change.account
        return get_user_model().objects.create_user(
            id=data.ACCOUNTS.index(account) + 1,
            username=account.username,
            password=data.PASSWORD if account.signs_in else None,
            first_name=account.first_name, last_name=account.last_name,
            email=account.email, initials=account.initials,
            is_staff=account.superuser, is_superuser=account.superuser,
            date_joined=change.moment)

    def save_parameters(self, user: Any, fields: dict[str, Any]) -> None:
        """Store the planning parameters with FIELDS, or change the
        stored ones, as USER, after their own validation."""
        record = self.parameters or Parameters()
        for name, value in fields.items():
            setattr(record, name, value)
        record.full_clean()
        record._history_user = user
        record.save()
        self.parameters = record

    def add_task(self, user: Any, order: Order, kind: str,
                 stage: Stage | None = None, *,
                 parent: Task | None = None) -> Task:
        """Create a validated task with a history entry by USER."""
        task = Task(order=order, kind=kind, stage=stage, parent=parent)
        task.full_clean()
        task._history_user = user
        task.save()
        return task

    def save_order(self, user: Any, key: str, fields: dict[str, Any],
                   free_stages: int = 0) -> None:
        """Create the order KEY, made by USER, or change it, after the
        validation the order form applies, and give it its stages: those
        of its sequence, or FREE_STAGES free stages appended to a new
        order without one; its number is assigned on creation. Raise
        ValidationError when the order, its stages or its closure is
        refused."""
        stored = self.orders.get(key)
        order = (Order.objects.select_for_update().get(pk=stored.pk)
                 if stored is not None else Order(created_by=user))
        was_open = order.state not in CLOSED_STATES
        creating = stored is None
        sequence = order.sequence
        for name, value in fields.items():
            if name == "assignee":
                setattr(order, name, self.users[value] if value else None)
            elif name == "substance":
                order.substance = self.substances[value]
            elif name == "sequence":
                sequence = Sequence.objects.get(key=value) if value \
                    else None
            else:
                setattr(order, name, value)
        stages = StageChange(order, sequence, start=order.start_step,
                             substance=order.substance)
        errors = stages.errors()
        if errors:
            raise ValidationError(errors)
        order.sequence = sequence
        order.start_step = stages.start
        order.full_clean(exclude=["number", "sequence"])
        order._history_user = user
        if stored is not None and was_open and order.state in CLOSED_STATES:
            bookings.close_flasks(user, order, order.state, None)
        order.save()
        stages.apply(user)
        if creating and sequence is None:
            for _ in range(free_stages):
                append_stage(order, user)
        if stored is not None and was_open and order.state == State.ENDED:
            finish_stages(order, timezone.localdate(), user)
        self.orders[key] = order
