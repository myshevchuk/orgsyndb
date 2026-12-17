"""Helpers shared by the application's tests.

Nothing here imports Django at module level: this package is imported
while the settings module is still loading. The factories import the
models when they are called.
"""

import itertools
import re
import unicodedata
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterator
from unittest import mock
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parents[1]
BERLIN = ZoneInfo("Europe/Berlin")
PASSWORD = "Tr4ck-Lab-Zebra-91"
NOT_IN_COLLECTION = {"de": "nicht in der Sammlung",
                     "en": "not in the collection"}

# ---------------------------------------------------------------------------
# Time


def berlin(year: int, month: int, day: int, hour: int = 12,
           minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=BERLIN)


def frozen(moment: datetime) -> Any:
    """A context manager that makes ``django.utils.timezone.now`` return
    ``moment``."""
    return mock.patch("django.utils.timezone.now", return_value=moment)


def ticking(start: datetime, step: timedelta = timedelta(seconds=1)) -> Any:
    """A context manager that makes ``django.utils.timezone.now`` return
    ``start``, then a moment ``step`` later on every further call, so
    that no two bookings share a booking time."""
    moments = (start + step * count for count in itertools.count())
    return mock.patch("django.utils.timezone.now",
                      side_effect=lambda: next(moments))


def past(day: int, month: int = 3) -> date:
    """A date in 2025, in the past on any day the suite runs."""
    return date(2025, month, day)


# ---------------------------------------------------------------------------
# Records


def make_user(username: str, initials: str, first_name: str = "",
              last_name: str = "", password: str | None = PASSWORD,
              **extra: Any) -> Any:
    from django.contrib.auth import get_user_model
    return get_user_model().objects.create_user(
        username=username, password=password, initials=initials,
        first_name=first_name, last_name=last_name, **extra)


# The demo's accounts by user name, with their first and last names and
# initials that no other account of the tests has, so that tests may add
# the accounts a collection's authors name next to their own.
DEMO_USERS = {
    "klehmann": ("Katrin", "Lehmann", "ZKL"),
    "tbauer": ("Tobias", "Bauer", "ZTB"),
    "aschmidt": ("Anna", "Schmidt", "ZAS"),
    "jkoch": ("Jonas", "Koch", "ZJK"),
    "mwolf": ("Miriam", "Wolf", "ZMW"),
}


def make_demo_accounts() -> list[Any]:
    """The five demo accounts, which the demo collection's procedures
    credit, each created when it does not exist; return them in the
    order of ``DEMO_USERS``."""
    from django.contrib.auth import get_user_model
    found = []
    for username, (first, last, initials) in DEMO_USERS.items():
        account = get_user_model().objects.filter(username=username).first()
        found.append(account or make_user(
            username, initials, first, last, password=None))
    return found


# The demo's notebooks and their owners (lab-demo "Demo notebooks"), by
# code.
DEMO_NOTEBOOKS = {"AE-1": "klehmann", "AE-2": "aschmidt",
                  "CE-1": "jkoch", "CE-3": "mwolf"}


def make_demo_notebooks() -> list[Any]:
    """The four demo notebooks, which the demo collection's procedures
    name, each created when it does not exist, with no note; return them
    in the order of ``DEMO_NOTEBOOKS``. The demo accounts must exist
    (``make_demo_accounts``). Does nothing, and returns none, while the
    application has no journal, so that a test of the import fails on its
    own assertions rather than here."""
    from django.apps import apps
    from django.contrib.auth import get_user_model
    try:
        model = apps.get_model("journal", "Notebook")
    except LookupError:
        return []
    return [model.objects.get_or_create(code=code, defaults={
        "user": get_user_model().objects.get(username=username)})[0]
        for code, username in DEMO_NOTEBOOKS.items()]


def slug(text: str) -> str:
    """``text`` as a registry key: lower case ASCII letters and digits
    joined by single hyphens, as ``Neuverbindung 9`` gives
    ``neuverbindung-9``."""
    ascii_text = unicodedata.normalize("NFKD", text).encode(
        "ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


_UNSET = object()


def _get_or_create_term(model: Any, label: str, parent: Any = _UNSET,
                        **fields: Any) -> Any:
    """Find a term of ``model`` by its English ``label`` (and ``parent``
    when given), or create it with ``fields``."""
    qs = model.objects.filter(label__iexact=label.strip())
    if parent is not _UNSET:
        qs = qs.filter(parent=parent)
        fields = {"parent": parent, **fields}
    found = qs.first()
    if found is not None:
        return found
    return model.objects.create(label=label, **fields)


def make_group(label: str = "Purchased", parent: Any = None,
               **fields: Any) -> Any:
    """The group ``label`` under ``parent``, created when there is none;
    ``fields``, such as ``label_de``, are for a group that has to be
    created."""
    from vocabulary.models import Group
    return _get_or_create_term(Group, label, parent, **fields)


def make_class(label: str = "Alcohols", parent: Any = None,
               **fields: Any) -> Any:
    """The chemical class ``label`` under ``parent``, created when there
    is none."""
    from vocabulary.models import ChemicalClass
    return _get_or_create_term(ChemicalClass, label, parent, **fields)


def make_category(label: str = "Esters", **fields: Any) -> Any:
    """The article category ``label``, created when there is none;
    ``fields``, such as ``label_de``, are for a category that has to be
    created."""
    from inventory.models import ArticleCategory
    return _get_or_create_term(ArticleCategory, label, **fields)


def make_recipient(label: str = "Production", **fields: Any) -> Any:
    """The recipient ``label``, created when there is none; ``fields``,
    such as ``label_de``, are for a recipient that has to be created."""
    from inventory.models import Recipient
    return _get_or_create_term(Recipient, label, **fields)


def make_supplier(label: str = "Sigma", **fields: Any) -> Any:
    """The supplier ``label``, created when there is none; ``fields``,
    such as ``label_de``, are for a supplier that has to be created."""
    from inventory.models import Supplier
    return _get_or_create_term(Supplier, label, **fields)


def make_place(label: str = "Shelf 1", parent: Any = None,
               **fields: Any) -> Any:
    """The storage place ``label`` under ``parent`` (a ``StoragePlace``
    or a label path joined by `` › ``), created when there is none;
    ``fields``, such as ``label_de``, are for a place that has to be
    created."""
    from inventory.models import StoragePlace
    if isinstance(parent, str):
        node = None
        for part in parent.split(" \u203a "):
            node = make_place(part, parent=node)
        parent = node
    return _get_or_create_term(StoragePlace, label, parent, **fields)


def make_substance(name: str, group: Any = None, classes: Any = (),
                   **fields: Any) -> Any:
    """The substance ``name``, created when there is none, in ``group``
    (a ``Group``, its English label, or ``Purchased`` by default) and
    the chemical classes ``classes``, which are labels or terms. A field
    given for an existing substance replaces its value. ``mw`` may be a
    string or a number."""
    from decimal import Decimal
    from registry.models import Substance, SubstanceClass
    if fields.get("mw") is not None:
        fields["mw"] = Decimal(str(fields["mw"]))
    if isinstance(group, str):
        group = make_group(group)
    found = Substance.objects.filter(name=name).first()
    if found is None:
        found = Substance.objects.create(
            name=name, group=group or make_group(), **fields)
    else:
        changed = dict(fields)
        if group is not None:
            changed["group"] = group
        for field, value in changed.items():
            setattr(found, field, value)
        if changed:
            found.save()
    for term in classes:
        term = make_class(term) if isinstance(term, str) else term
        SubstanceClass.objects.get_or_create(substance=found,
                                             chemical_class=term)
    return found


def demo_substance(name: str) -> Any:
    """The saved substance whose English name is ``name`` (matching
    case-insensitively when exact case finds none)."""
    from registry.models import Substance
    found = Substance.objects.filter(name=name).first()
    if found is not None:
        return found
    return Substance.objects.get(name__iexact=name)


def demo_term(model: Any, label: str, parent: Any = _UNSET) -> Any:
    """The saved term of ``model`` (a model class or vocabulary URL name)
    whose English label is ``label`` (matching case-insensitively when
    exact case finds none)."""
    if isinstance(model, str):
        from .registry_support import vocabulary_model
        model = vocabulary_model(model)
    qs = model.objects.all()
    if parent is not _UNSET:
        if isinstance(parent, str):
            parent = demo_term(model, parent)
        qs = qs.filter(parent=parent)
    found = qs.filter(label=label).first()
    if found is not None:
        return found
    return qs.get(label__iexact=label)


# The substances of the demo collection that have an item number, by
# that number: English name, German name and molar mass. Test records
# that name one of these article numbers get the substance, so that
# ``CH-0012`` is ``(E)-Cinnamic acid`` with its molar mass 148.16.
DEMO_ARTICLES = {
    "CH-0001": ("1-(4-Bromophenyl)ethanol", "1-(4-Bromphenyl)ethanol",
                "201.06"),
    "CH-0002": ("1-(Biphenyl-4-yl)ethanol", "1-(Biphenyl-4-yl)ethanol",
                "198.26"),
    "CH-0010": ("Acetylsalicylic acid", "Acetylsalicylsäure", "180.16"),
    "CH-0012": ("(E)-Cinnamic acid", "(E)-Zimtsäure", "148.16"),
    "CH-0013": ("Dibenzylideneacetone", "Dibenzylidenaceton", "234.3"),
    "CH-0016": ("Isopentyl acetate", "Isopentylacetat", "130.19"),
}


def demo_article(text: str) -> tuple[str, str, str] | None:
    """The entry of ``DEMO_ARTICLES`` for an article number or English
    name."""
    if text in DEMO_ARTICLES:
        return DEMO_ARTICLES[text]
    folded = text.casefold()
    return next((known for known in DEMO_ARTICLES.values()
                 if known[0].casefold() == folded), None)


def substance_for(text: str, name: str | None = None,
                  **fields: Any) -> Any:
    """The substance a test names by ``text``, created when there is
    none: the substance of the article numbered ``text``, else the
    substance named ``text``, else the demo substance of an article
    number or English name in ``DEMO_ARTICLES``, else a new substance
    named ``name`` or ``text``. How a test names a substance by an
    article number or a plain name; ``name`` names a new substance
    without making it the one ``text`` finds."""
    from inventory.models import Article
    from registry.models import Substance
    article = Article.objects.filter(article_number=text).first()
    found = (article.substance if article is not None
             else Substance.objects.filter(name=text).first())
    if found is not None:
        return _with_fields(found, **fields)
    known = demo_article(text)
    if known is None:
        return _new_substance(name or text, **fields)
    found = Substance.objects.filter(name=known[0]).first()
    if found is not None:
        return _with_fields(found, **fields)
    return _new_substance(name or known[0], **{
        "name_de": "" if name else known[1], "mw": known[2], **fields})


def _with_fields(substance: Any, **fields: Any) -> Any:
    """``substance`` with ``fields`` set and saved when any are given;
    ``mw`` may be a string or a number."""
    from decimal import Decimal
    if fields.get("mw") is not None:
        fields["mw"] = Decimal(str(fields["mw"]))
    for field, value in fields.items():
        setattr(substance, field, value)
    if fields:
        substance.save()
    return substance


def _new_substance(name: str, **fields: Any) -> Any:
    """A new substance named ``name``, even when one of that name
    exists, as ``make_substance`` makes it."""
    from decimal import Decimal
    from registry.models import Substance
    if fields.get("mw") is not None:
        fields["mw"] = Decimal(str(fields["mw"]))
    return Substance.objects.create(name=name, group=make_group(),
                                    **fields)


def make_article(substance: Any, number: str | None = None,
                 category: Any = None, user: Any = None) -> Any:
    """The article of ``substance``, created when there is none. A
    number or a category (an ``ArticleCategory`` or its label) given for
    an existing article is set when the article lacks it (number) or
    when given (category). ``user``, when given, is the history's user
    of what this call saves."""
    from inventory.models import Article
    if isinstance(category, str):
        category = make_category(category) if category else None
    article = Article.objects.filter(substance=substance).first()
    if article is None:
        article = Article(substance=substance,
                          article_number=number or None, category=category)
    else:
        if number and not article.article_number:
            article.article_number = number
        if category is not None:
            article.category = category
    if user is not None:
        article._history_user = user
    article.save()
    return article


def make_order(created_by: Any, substance: Any = "Aspirin",
               stages: int = 0, done: int = 0, done_on: date | None = None,
               **fields: Any) -> Any:
    """An order of ``substance``, a substance or a text that
    ``substance_for`` turns into one, with ``stages`` plain stages, the
    first ``done`` of them done on ``done_on`` (2 March 2025 by
    default)."""
    from tasks.models import Order
    if isinstance(substance, str):
        substance = substance_for(substance)
    order = Order.objects.create(created_by=created_by, substance=substance,
                                 **fields)
    add_stages(order, stages, done, done_on)
    return order


def add_stages(order: Any, count: int, done: int = 0,
               done_on: date | None = None) -> None:
    """Add ``count`` plain steps, with no entry and no import, after the
    steps ``order`` has, the first ``done`` of them done on ``done_on``
    (2 March 2025 by default)."""
    if not count:
        return
    from tasks.models import Stage
    first = order.stages.count()
    for number in range(1, count + 1):
        is_done = number <= done
        Stage.objects.create(
            order=order, position=first + number,
            status="done" if is_done else "open",
            done_on=(done_on or past(2)) if is_done else None)


def add_task(order: Any, kind: str = "other", *, stage: Any = None,
             parent: Any = None, title: str = "", status: str = "open",
             done_on: date | None = None, assignee: Any = None,
             note: str = "", batch: Any = None, reference: str = "",
             item: Any = None, count: int | None = None,
             position: int | None = None, journal_entry: Any = None) -> Any:
    """Create and return a ``Task`` of ``order``. ``journal_entry`` is a
    journal entry, or its text such as ``AE-1/9``, for a run."""
    from tasks.models import Task
    if isinstance(journal_entry, str):
        from journal.entries import entry_for
        journal_entry = entry_for(journal_entry)
    if position is None:
        siblings = Task.objects.filter(order=order, stage=stage,
                                       parent=parent)
        last = siblings.order_by("-position").values_list(
            "position", flat=True).first()
        position = (last or 0) + 1
    if status == "done" and done_on is None:
        done_on = past(2)
    return Task.objects.create(
        order=order, stage=stage, parent=parent, kind=kind, title=title,
        status=status, done_on=done_on, assignee=assignee, note=note,
        position=position, batch=batch, reference=reference, item=item,
        count=count, journal_entry=journal_entry)


def add_run(stage: Any, *, title: str = "", status: str = "open",
            done_on: date | None = None, journal_entry: Any = None,
            assignee: Any = None, note: str = "") -> Any:
    """Add a run to ``stage``, after its runs, and return it. A run that
    is ``in_progress``, ``done`` or ``failed`` needs a ``journal_entry``,
    an entry or its text."""
    return add_task(stage.order, "run", stage=stage, title=title,
                    status=status, done_on=done_on, assignee=assignee,
                    note=note, journal_entry=journal_entry)


def run_of(stage: Any, *, journal_entry: Any = None,
           status: str | None = None,
           done_on: date | None = None) -> Any:
    """The first run of ``stage``, added empty and ``open`` when the
    stage holds none, as a stage the order forms add does. Given a
    ``journal_entry`` (an entry or its text), a ``status`` or a
    ``done_on`` (2 March 2025 for a ``done`` run by default), the run
    holds them afterwards, written as they stand."""
    from tasks.models import Task
    run = Task.objects.filter(stage=stage, kind="run").order_by(
        "position", "id").first() or add_run(stage)
    changes: dict[str, Any] = {}
    if journal_entry is not None:
        if isinstance(journal_entry, str):
            from journal.entries import entry_for
            journal_entry = entry_for(journal_entry)
        changes["journal_entry"] = journal_entry
    if status is not None:
        changes["status"] = status
        changes["done_on"] = (done_on or past(2)) if status == "done" \
            else None
    if changes:
        Task.objects.filter(pk=run.pk).update(**changes)
        run.refresh_from_db()
    return run


def fresh_entry(user: Any) -> Any:
    """A journal entry no run, batch or procedure names, the next of the
    notebook ``ZR-1``, which is created, owned by ``user``, when it does
    not exist."""
    from django.db.models import Max
    from journal.models import Entry, Notebook
    notebook = Notebook.objects.get_or_create(
        code="ZR-1", defaults={"user": user})[0]
    last = Entry.objects.filter(notebook=notebook).aggregate(
        last=Max("number"))["last"]
    return Entry.objects.create(notebook=notebook, number=(last or 0) + 1)


def done_run(stage: Any, user: Any = None, substance: Any = None) -> Any:
    """The first run of ``stage``, done and naming an entry of its own,
    that made a batch of ``substance`` (the stage's first product by
    default), so that the stage may be marked done. The batch holds no
    vessel; ``user`` is the order's creator by default."""
    user = user or stage.order.created_by
    run = run_of(stage, journal_entry=fresh_entry(user), status="done")
    make_batch(user, substance=substance or stage.products()[0], run=run,
               journal_entry=run.journal_entry)
    return run


def runs_of(order: Any) -> list[Any]:
    """The runs of ``order``, by stage and position, a run added to each
    stage that holds none."""
    return [run_of(stage) for stage in order.stages.order_by("position")]


def mark_stages_done(order: Any, count: int,
                     done_on: date | None = None) -> None:
    """Mark the first ``count`` steps of ``order`` done on ``done_on``
    (2 March 2025 by default)."""
    day = done_on or past(2)
    for step in order.stages.order_by("position")[:count]:
        step.status = "done"
        step.done_on = day
        step.save()


def order_stages(order: Any) -> list[tuple[Any, Any]]:
    """The entry and the day done of each step of ``order``, in order;
    the entry is the pair of its procedure's key and its position, or
    None for a step without one."""
    return [(None if step.entry is None else
             (step.entry.procedure.key, step.entry.position),
             step.done_on)
            for step in order.stages.select_related(
                "entry__procedure").order_by("position")]


def done_days(order: Any) -> list[Any]:
    """The ``done_on`` of each step of ``order``, in order."""
    return [step.done_on for step in order.stages.order_by("position")]


# The day test items entered stock unless a test says otherwise: long
# enough ago that no item is marked new.
STOCKED_LONG_AGO = date(2019, 1, 2)


def make_item(user: Any, article: str | None = "CH-0001",
              name: str | None = None, size: str = "10", unit: str = "umol",
              quantity: int = 5, category: Any = None, note: str = "",
              day: date | None = None,
              stocked_on: date | None = STOCKED_LONG_AGO,
              substance: Any = None, mw: Any = None, name_de: str = "",
              place: Any = None, status: str | None = None) -> Any:
    """An item of the inventory ``end-products``, booked by ``user``,
    that entered stock on ``stocked_on``, with ``quantity`` containers
    of unknown batch.

    The item is a size of the article of ``substance``; without one, of
    the substance ``substance_for(article)``, named ``name`` (``Probe``
    for an article number that is not a demo article's) when it has to
    be created, or ``substance_for(name)`` for an item without an
    article number. The article is created with the number ``article``
    when it has none.
    """
    from decimal import Decimal
    from django.utils import timezone
    from inventory.models import BatchStock, Item, Movement
    fields = {**({"name_de": name_de} if name_de else {}),
              **({"mw": mw} if mw is not None else {})}
    if substance is None:
        text = article or name or "Probe"
        substance = substance_for(
            text, name or (None if demo_article(text) else "Probe"),
            **fields)
    elif mw is not None:
        substance.mw = Decimal(str(mw))
        substance.save()
    owned = make_article(substance, article or None, category, user)
    if isinstance(place, str):
        place = make_place(place) if place else None
    moved = day or timezone.localdate()
    item = Item(article=owned, size=Decimal(size), unit=unit,
                quantity=quantity, note=note, place=place,
                stocked_on=stocked_on or (
                    moved if quantity > 0 else None),
                **({"status": status} if status else {}))
    item._history_user = user
    item.save()
    BatchStock.objects.update_or_create(
        item=item, batch=None, defaults={"quantity": quantity})
    Movement.objects.create(
        item=item, kind=Movement.Kind.OPENING, count=quantity,
        quantity_after=quantity, date=moved, booked_at=timezone.now(),
        user=user)
    return item


BASE_FACTOR = {"mg": 1, "g": 1000, "umol": 1, "mmol": 1000}


def _made_number() -> str:
    """A made-batch number no batch has yet, for a test that does not
    care about it."""
    from inventory.models import Batch
    count = Batch.objects.count()
    while True:
        count += 1
        if not Batch.objects.filter(number_key=f"auto-{count}").exists():
            return f"AUTO-{count}"


def make_batch(user: Any, article: str = "CH-0001", number: str = "",
               source: str = "made", substance: Any = None, mw: Any = None,
               run: Any = None, journal_entry: Any = None,
               date: date | None = None, supplier: Any = None,
               supplier_article_number: str = "", supplier_batch: str = "",
               note: str = "", yield_amount: str | None = None,
               yield_unit: str = "") -> Any:
    """A batch, created and saved as the models hold it, with no vessel.

    It is of ``substance``, or of the substance
    ``substance_for(article)``, which ``make_item`` gives to the item of
    that article number. A made batch with no ``number`` gets a number
    of its own; a bought batch has none. ``supplier`` is a ``Supplier``,
    a supplier's label, or None. ``yield_amount`` is given in
    ``yield_unit`` and kept in its base unit; ``run`` is the run that
    made the batch."""
    from decimal import Decimal
    from inventory.models import Batch
    if isinstance(supplier, str):
        supplier = make_supplier(supplier) if supplier else None
    if substance is None:
        substance = substance_for(
            article, **({"mw": mw} if mw is not None else {}))
    elif mw is not None:
        substance.mw = Decimal(str(mw))
        substance.save()
    if source == "made" and not number:
        number = _made_number()
    made = source == "made"
    batch = Batch(
        substance=substance, source=source,
        number=number if made else "", date=date, note=note,
        journal_entry=journal_entry if made else None,
        run=run if made else None,
        supplier=supplier, supplier_article_number=supplier_article_number,
        supplier_batch=supplier_batch,
        yield_amount=(None if yield_amount is None else
                      Decimal(yield_amount) * BASE_FACTOR[yield_unit]),
        yield_unit=yield_unit)
    batch._history_user = user
    batch.save()
    return batch


def make_vessel(user: Any, batch: Any = None, unit: str = "mg",
                amount: str = "50", location: Any = None, flask: bool = False,
                note: str = "", **batch_fields: Any) -> Any:
    """A vessel of ``batch`` holding ``amount`` of ``unit``, kept in the
    base unit, with its opening movement. Without a ``batch`` one is
    made by ``make_batch`` from ``batch_fields``, such as ``article``,
    ``substance``, ``number``, ``source`` or ``run``."""
    from decimal import Decimal
    from django.utils import timezone
    from inventory.models import Vessel, VesselMovement
    if batch is None:
        batch = make_batch(user, **batch_fields)
    if isinstance(location, str):
        location = make_place(location) if location else None
    base = Decimal(amount) * BASE_FACTOR[unit]
    vessel = Vessel(batch=batch, unit=unit, amount=base, flask=flask,
                    location=location, note=note)
    vessel._history_user = user
    vessel.save()
    VesselMovement.objects.create(
        vessel=vessel, kind=VesselMovement.Kind.OPENING, amount=base,
        amount_after=base, date=timezone.localdate(),
        booked_at=timezone.now(), user=user)
    return vessel


def make_withdrawal(user: Any, vessel: Any, run: Any, amount: str,
                    day: date | None = None) -> Any:
    """A withdrawal of ``amount`` in the vessel's unit from ``vessel``
    into the run ``run``, booked as the booking would: the vessel's
    amount falls and the movement names the run."""
    from decimal import Decimal
    from django.utils import timezone
    from inventory.models import Vessel, VesselMovement
    base = Decimal(amount) * BASE_FACTOR[vessel.unit]
    left = vessel.amount - base
    Vessel.objects.filter(pk=vessel.pk).update(amount=left)
    vessel.amount = left
    return VesselMovement.objects.create(
        vessel=vessel, kind=VesselMovement.Kind.WITHDRAWAL, amount=base,
        amount_after=left, date=day or timezone.localdate(),
        booked_at=timezone.now(), user=user, run=run)


def load_demo_registry() -> None:
    """Load the demo registry terms, substances and articles directly."""
    from decimal import Decimal
    from demo import registry as demo_registry_module
    from inventory.models import Article
    from registry.models import Substance, SubstanceClass
    from vocabulary.models import (ChemicalClass, Group, Project,
                                   ReactionType, is_tree)

    vocabularies = {
        "chemical-classes": ChemicalClass,
        "inventory-groups": Group,
        "projects": Project,
        "reaction-types": ReactionType,
    }
    created: dict[str, dict[Any, Any]] = {}
    for vocab_name, model in vocabularies.items():
        created[vocab_name] = {}
        for entry in demo_registry_module.VOCABULARIES[vocab_name]:
            parent = (created[vocab_name][entry.parent]
                      if is_tree(model) and entry.parent is not None
                      else None)
            term = model.objects.create(
                label=entry.label, label_de=entry.label_de or "",
                **({"parent": parent} if is_tree(model) else {}))
            created[vocab_name][entry] = term
    text_fields = ("name", "name_de", "short_name", "formula", "smiles",
                   "molfile", "cas", "note")
    for entry in demo_registry_module.SUBSTANCES:
        substance = Substance.objects.create(
            group=created["inventory-groups"][entry.group],
            mw=None if entry.mw is None else Decimal(repr(entry.mw)),
            mw_override=bool(entry.mw_override),
            **{f: getattr(entry, f) or "" for f in text_fields})
        for class_term in dict.fromkeys(entry.chemical_classes):
            SubstanceClass.objects.create(
                substance=substance,
                chemical_class=created["chemical-classes"][class_term])
        if entry.article_number:
            Article.objects.create(
                substance=substance, article_number=entry.article_number)


def order_url(order: Any, action: str = "") -> str:
    return f"/orders/{order.number}/" + (f"{action}/" if action else "")


def sequence_target(sequence: str, default: str) -> str:
    """The ID (as text) of the target of the sequence ``sequence``, a
    sequence's key, which is the substance an order of that sequence makes
    (task-tracker "Order record"); ``default`` when there is no such
    sequence."""
    from collection.models import Sequence
    target_id = Sequence.objects.filter(key=sequence).values_list(
        "target_id", flat=True).first()
    return str(target_id) if target_id is not None else default


def order_form_data(**over: Any) -> dict[str, str]:
    """New-order fields, with the given overrides. Default to sequence
    mode and its target when a sequence key is supplied, otherwise to
    steps mode and Aspirin."""
    data = {"substance": "", "priority": "medium", "assignee": "",
            "started": "", "sequence": "", "start_step": "",
            "note": "",
            "route": "sequence" if over.get("sequence") else "steps"}
    data.update(over)
    if "substance" not in over:
        if over.get("sequence"):
            data["substance"] = sequence_target(over["sequence"], "")
        else:
            from registry.models import Substance
            pk = Substance.objects.filter(name="Aspirin").values_list(
                "pk", flat=True).first()
            data["substance"] = str(
                pk if pk is not None else substance_for("Aspirin").pk)
    return data


def edit_data(order: Any, **over: Any) -> dict[str, Any]:
    """The edit form's fields as the order stands, with ``over``
    applied."""
    data: dict[str, Any] = {
        "priority": order.priority or "",
        "assignee": str(order.assignee_id or ""),
        "note": order.note or "",
    }
    if order.state == "planned":
        planned = getattr(order, "planned_start", None)
        data["planned_start"] = planned.isoformat() if planned else ""
    else:
        data["started"] = order.started.isoformat() if order.started else ""
    if order.state == "planned" and order.sequence_id:
        data["start_step"] = str(getattr(order, "start_step", 1))
    if (order.sequence_id is None
            and not (order.pk and order.batches().exists())
            and not (order.pk and order.tasks.filter(
                kind="filling", item__isnull=False).exists())):
        data["substance"] = str(order.substance_id)
    data.update(over)
    return data


def sent_messages(response: Any) -> list[Any]:
    """The messages the request behind ``response`` queued."""
    from django.contrib.messages import get_messages
    return list(get_messages(response.wsgi_request))


def forget_messages(client: Any) -> None:
    """Drop the messages ``client`` still holds unread, so that the next
    response's ``sent_messages`` are those of its own request alone."""
    client.cookies.pop("messages", None)
    session = client.session
    if session.pop("_messages", None) is not None:
        session.save()


def context_form(response: Any) -> Any:
    """The first form in the context of ``response``."""
    from django.forms import BaseForm
    contexts = response.context
    if not isinstance(contexts, list):
        contexts = [contexts]
    for context in contexts:
        for value in context.flatten().values():
            if isinstance(value, BaseForm):
                return value
    raise AssertionError("the response holds no form")


# ---------------------------------------------------------------------------
# HTML

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "source", "track", "wbr"}
AUTOCLOSE = {"li": {"li"}, "option": {"option"}, "td": {"td", "th"},
             "th": {"td", "th"}, "tr": {"tr", "td", "th"}}


class Element:
    """A node of a parsed page. An attribute given without a value has
    the value ``""``."""

    def __init__(self, tag: str, attrs: dict[str, str],
                 parent: "Element | None" = None) -> None:
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children: list[Element | str] = []

    def get(self, name: str, default: str | None = None) -> str | None:
        return self.attrs.get(name, default)

    @property
    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def walk(self) -> Iterator["Element"]:
        for child in self.children:
            if isinstance(child, Element):
                yield child
                yield from child.walk()

    def matches(self, tag: Any, cls: str | None,
                attrs: dict[str, Any]) -> bool:
        if tag is not None and self.tag not in (
                (tag,) if isinstance(tag, str) else tag):
            return False
        if cls is not None and cls not in self.classes:
            return False
        for name, want in attrs.items():
            if name not in self.attrs:
                return False
            if want is not True and self.attrs[name] != want:
                return False
        return True

    def find_all(self, tag: Any = None, cls: str | None = None,
                 attrs: dict[str, Any] | None = None,
                 **kw: Any) -> list["Element"]:
        """Descendants with the tag (a name or a tuple of names), the
        class and the attributes; an attribute given as True need only
        be present. Attributes with a hyphen go in ``attrs``."""
        want = {**(attrs or {}), **kw}
        return [e for e in self.walk() if e.matches(tag, cls, want)]

    def find(self, tag: Any = None, cls: str | None = None,
             attrs: dict[str, Any] | None = None,
             **kw: Any) -> "Element | None":
        found = self.find_all(tag, cls, attrs, **kw)
        return found[0] if found else None

    def closest(self, tag: str) -> "Element | None":
        node = self.parent
        while node is not None and node.tag != tag:
            node = node.parent
        return node

    def text(self, skip: Any = None) -> str:
        """The text inside, with runs of white space made one space,
        leaving out the descendants for which SKIP, a predicate on
        elements, holds."""
        parts: list[str] = []

        def collect(node: "Element") -> None:
            for child in node.children:
                if isinstance(child, str):
                    parts.append(child)
                elif skip is None or not skip(child):
                    collect(child)

        collect(self)
        return " ".join("".join(parts).split())


class _Builder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Element("#root", {})
        self.stack = [self.root]

    def handle_starttag(self, tag: str,
                        attrs: list[tuple[str, str | None]]) -> None:
        while self.stack[-1].tag in AUTOCLOSE.get(tag, ()):
            self.stack.pop()
        element = Element(
            tag, {k: ("" if v is None else v) for k, v in attrs},
            self.stack[-1])
        self.stack[-1].children.append(element)
        if tag not in VOID:
            self.stack.append(element)

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data: str) -> None:
        self.stack[-1].children.append(data)


def parse(html: str) -> Element:
    builder = _Builder()
    builder.feed(html)
    builder.close()
    return builder.root


def stage_items(root) -> list[Element]:
    """The items of the order page's list of stages, in order."""
    return [item for item in root.find("ol").children
            if isinstance(item, Element) and item.tag == "li"]


def page(response: Any) -> Element:
    """The parsed body of ``response``."""
    return parse(response.content.decode("utf-8"))


def page_text(response: Any) -> str:
    return page(response).text()


# The page shell's scripts: the site's, run before the page is parsed,
# then htmx, Stimulus, and the application's, deferred.
SHELL_SCRIPT = "/static/site/site.js"
HTMX = "/static/htmx/htmx.min.js"
STIMULUS = "/static/stimulus/stimulus.umd.js"
LAB_SCRIPT = "/static/lab.js"


def shell_scripts(root: Element) -> None:
    """Assert that the page ROOT loads the page shell's scripts:
    SHELL_SCRIPT once, from the head, without ``defer`` and before every
    other script, then HTMX, STIMULUS, and LAB_SCRIPT in that
    order, each once and with ``defer``."""
    scripts = root.find_all("script")
    sources = [s.get("src") for s in scripts]
    assert not any("/idiomorph/" in (src or "") for src in sources), \
        "page loads an idiomorph script"
    shell = [s for s in scripts if s.get("src") == SHELL_SCRIPT]
    assert len(shell) == 1, f"{len(shell)} scripts load {SHELL_SCRIPT}"
    assert shell[0].parent.tag == "head", "the shell's script is not in head"
    assert "defer" not in shell[0].attrs, "the shell's script is deferred"
    assert scripts[0] is shell[0], "a script precedes the shell's"
    for source in (HTMX, STIMULUS, LAB_SCRIPT):
        assert sources.count(source) == 1, \
            f"{sources.count(source)} scripts load {source}"
        assert "defer" in scripts[sources.index(source)].attrs, \
            f"{source} is not deferred"
    for earlier, later in ((HTMX, STIMULUS), (STIMULUS, LAB_SCRIPT)):
        assert sources.index(earlier) < sources.index(later), \
            f"{later} comes before {earlier}"


def field_value(root: Element, name: str) -> str | None:
    """The value a form control named ``name`` shows: an input's value,
    a select's selected option (its first without a selection), a
    textarea's text, or whether a checkbox is checked. On a whole page
    only the controls in ``main`` count, not the shell's search."""
    scope = root.find("main") or root
    controls = scope.find_all(("input", "select", "textarea"), name=name)
    if not controls:
        return None
    control = controls[0]
    if control.tag == "select":
        options = control.find_all("option")
        chosen = [o for o in options if "selected" in o.attrs] or options[:1]
        return chosen[0].get("value", chosen[0].text()) if chosen else None
    if control.tag == "textarea":
        return control.text()
    if control.get("type") in ("checkbox", "radio"):
        return "on" if "checked" in control.attrs else ""
    return control.get("value", "")


def table(root: Element) -> tuple[list[str], list[dict[str, Element]]]:
    """The header texts of the first table, from its first row and
    without the notes in ``small`` beneath them, and its rows outside
    ``thead`` as mappings from header text to cell; the rows of tables
    inside its cells, and a main table's empty row, the row of
    ``#item-rows`` without ``data-item``, are left out."""
    grid = root.find("table")
    if grid is None:
        raise AssertionError("the page holds no table")

    def empty_row(tr: Element) -> bool:
        body = tr.closest("tbody")
        return (body is not None and body.get("id") == "item-rows"
                and tr.get("data-item") is None)

    rows = [tr for tr in grid.find_all("tr")
            if tr.closest("table") is grid and not empty_row(tr)]

    def cells(tr: Element) -> list[Element]:
        return [c for c in tr.children
                if isinstance(c, Element) and c.tag in ("th", "td")]

    header = [cell.text(lambda node: node.tag == "small")
              for cell in cells(rows[0])]
    return header, [dict(zip(header, cells(tr))) for tr in rows[1:]
                    if tr.closest("thead") is None]


def datalist(root: Element, field: str) -> dict[str, str]:
    """The options of the ``datalist`` that the control named ``field``
    names in its ``list`` attribute, each value with its label."""
    control = root.find(("input", "select", "textarea"), name=field)
    assert control is not None, f"the page has no control {field}"
    listed = control.get("list")
    assert listed, f"the control {field} names no datalist"
    found = root.find("datalist", id=listed)
    assert found is not None, f"the page has no datalist {listed}"
    return {o.get("value"): o.get("label") or o.text()
            for o in found.find_all("option")}


def numbers(root: Element) -> list[str]:
    """The order numbers in the first column of the list's table."""
    header, rows = table(root)
    return [row[header[0]].text() for row in rows]
