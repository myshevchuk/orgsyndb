"""Fixtures and helpers shared by the tests of the demo data (lab-demo).

Nothing here imports the ``demo`` package at module level, so that the
tests fail on their assertions while the package is missing.
"""

import io
import re
from datetime import date, datetime, timedelta
from typing import Any

from django.core.management import call_command
from django.test import TestCase, override_settings

from . import BERLIN, REPO, frozen, parse

# The days the data set is seeded as of in the tests that check its
# outcomes: the start, middle and end of quarters, a day whose order
# window holds six quarters, and a leap day.
SEEDING_DAYS = [date(2026, 1, 1), date(2026, 2, 14), date(2026, 3, 31),
                date(2026, 11, 7), date(2028, 2, 29)]
DAY = date(2026, 11, 7)
OPENING_DAYS = 400
DEMO_PASSWORD = "demo"
ACCOUNTS = {
    "klehmann": ("Katrin Lehmann", "KL"),
    "tbauer": ("Tobias Bauer", "TB"),
    "aschmidt": ("Anna Schmidt", "AS"),
    "jkoch": ("Jonas Koch", "JK"),
    "mwolf": ("Miriam Wolf", "MW"),
}
SIGNING_IN = ["klehmann", "tbauer", "aschmidt", "jkoch"]
ARTICLES = ["CH-0001", "CH-0002", "CH-0010", "CH-0012", "CH-0013",
            "CH-0016", "NV-0007"]
# The demo's position without an article number, named as its compound.
NUMBERLESS = ("1-Phenylethanol", "1-phenylethanol")
LEVELS = ["out", "critical", "low", "watch", "ok", "undelivered",
          "dormant"]
NOTE_NUMBER = re.compile(r"^LS-(\d{4})-(\d{3})$")
PLAN = "/lab/planning/"
ITEMS = "/lab/inventory/end-products/"
DELIVERIES = "/lab/inventory/deliveries/"
TASKS = "/lab/tasks/"
LOGIN = "/lab/accounts/login/"


SAMPLES = REPO / "examples" / "demo"
SEPARATOR = re.compile(r"\|[-+|:\s]+\|?")
VOLUME = re.compile(r"\d\s*m?L\b")


def reagent_rows() -> list[list[str]]:
    """The cells of every row of the Reagents tables of the demo's
    sample procedures, read from the English source files, Org and
    Markdown, without the header and the separator lines."""
    rows = []
    for path in sorted([*(SAMPLES / "org" / "procedures").glob("OSDB-*.org"),
                        *(SAMPLES / "md" / "procedures").glob("OSDB-*.md")]):
        if ".de." in path.name:
            continue
        inside = False
        for line in path.read_text(encoding="utf-8").splitlines():
            heading = re.match(r"^(?:##|\*) (.+?)\s*$", line)
            if heading:
                inside = heading.group(1) == "Reagents"
            elif inside and line.startswith("|") \
                    and not SEPARATOR.fullmatch(line.strip()):
                cells = [cell.strip()
                         for cell in line.strip("| \n").split("|")]
                if cells[0] != "Reagent":
                    rows.append(cells)
    return rows


def sample_chemicals() -> dict[str, set[str]]:
    """The substances of the demo registry that the demo's samples use,
    as sets of keys: ``started`` (the substrates of every procedure and
    scope entry), ``made`` (their products), ``listed`` (the chemicals
    of the Reagents tables, by CAS number) and ``by_volume`` (those the
    tables list by `–` in `mmol` and `Equiv` and give a volume in
    `Amount`)."""
    from .collection_support import demo_collection
    from .registry_support import demo_registry
    by_cas = {entry["cas"]: entry["key"]
              for entry in demo_registry()["substances"]
              if entry.get("cas")}
    entries = [entry for procedure in demo_collection()["procedures"]
               for entry in procedure["entries"]]
    rows = reagent_rows()
    return {
        "started": {key for entry in entries for key in entry["substrates"]},
        "made": {product["compound"] for entry in entries
                 for product in entry["products"]},
        "listed": {by_cas[row[1]] for row in rows if row[1] in by_cas},
        "by_volume": {by_cas[row[1]] for row in rows
                      if row[1] in by_cas and row[4:] == ["–", "–"]
                      and VOLUME.search(row[3])},
    }


def opening(day: date) -> date:
    """The opening day of the inventory seeded as of DAY."""
    return day - timedelta(days=OPENING_DAYS)


def noon(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, 12, tzinfo=BERLIN)


def run(*args: str, demo: bool = True) -> tuple[str, str]:
    """Run ``demo_data`` with ARGS, with ``ORGSYNDB_DEMO`` set to DEMO;
    return its output and its errors. CommandError and every other
    exception propagate."""
    out, err = io.StringIO(), io.StringIO()
    with override_settings(ORGSYNDB_DEMO=demo):
        call_command("demo_data", *args, stdout=out, stderr=err)
    return out.getvalue(), err.getvalue()


def seed(day: date) -> tuple[str, str]:
    """Write the data set as of DAY, with the clock at noon of DAY."""
    with frozen(noon(day)):
        return run()


# One write of the data set per test process and day: the first class
# that needs it writes it and records every table it changed; later
# classes put those tables' rows back in their own transaction, which
# takes a fraction of the time the write does.
_written: dict[date, tuple[tuple[str, str], dict[str, list[tuple]]]] = {}


def _tables() -> dict[str, list[tuple]]:
    """Every row of every table of the test database, by table."""
    from django.db import connection
    found = {}
    with connection.cursor() as cursor:
        for table in connection.introspection.table_names(cursor):
            name = connection.ops.quote_name(table)
            cursor.execute(f"SELECT * FROM {name}")
            found[table] = cursor.fetchall()
    return found


def _restore(changed: dict[str, list[tuple]]) -> None:
    """Make each table of CHANGED hold exactly its rows, and move the
    id sequences past them."""
    from django.apps import apps
    from django.core.management.color import no_style
    from django.db import connection
    with connection.cursor() as cursor:
        for table, rows in changed.items():
            name = connection.ops.quote_name(table)
            cursor.execute(f"DELETE FROM {name}")
            if rows:
                marks = ", ".join(["%s"] * len(rows[0]))
                cursor.executemany(
                    f"INSERT INTO {name} VALUES ({marks})", rows)
        models = [model for model in apps.get_models(
            include_auto_created=True) if model._meta.db_table in changed]
        for statement in connection.ops.sequence_reset_sql(no_style(),
                                                           models):
            cursor.execute(statement)


def seed_once(day: date) -> tuple[str, str]:
    """Write the data set as of DAY, with the clock at noon of DAY, as
    ``seed`` does, and return the output and errors of its first write.

    The first call for a day in a test process writes the data set; a
    later one puts back the rows that write left, so the database holds
    the same records either way. It must run in a transaction that is
    rolled back afterwards, as ``setUpTestData`` does, on a database
    that holds only what the migrations wrote."""
    if day in _written:
        output, changed = _written[day]
        _restore(changed)
        return output
    before = _tables()
    output = seed(day)
    after = _tables()
    _written[day] = output, {table: rows for table, rows in after.items()
                             if rows != before.get(table)}
    return output


def lab_records() -> dict[str, int]:
    """The number of each kind of lab record the database holds."""
    from django.contrib.auth import get_user_model
    from inventory.models import (Article, ArticleCategory, Batch, BatchStock,
                                  DeliveryNote, EnteredConsumption, Item,
                                  Movement, Recipient, StoragePlace, Supplier,
                                  Vessel)
    from planning.models import Parameters
    from registry.models import Substance
    from tasks.models import Task
    from vocabulary.models import (ChemicalClass, Group, Project,
                                   ReactionType)
    return {
        "accounts": get_user_model().objects.count(),
        "substances": Substance.objects.count(),
        "terms": sum(model.objects.count() for model in (
            ChemicalClass, Group, Project, ReactionType, ArticleCategory,
            Recipient, StoragePlace, Supplier)),
        "articles": Article.objects.count(),
        "tasks": Task.objects.count(),
        "items": Item.objects.count(),
        "stocks": BatchStock.objects.count(),
        "movements": Movement.objects.count(),
        "notes": DeliveryNote.objects.count(),
        "batches": Batch.objects.count(),
        "vessels": Vessel.objects.count(),
        "consumption": EnteredConsumption.objects.count(),
        "parameters": Parameters.objects.count(),
    }


def task_counter() -> int:
    from tasks.models import Counter
    found = Counter.objects.filter(name="task").values_list("value",
                                                           flat=True)
    return found.first() or 0


class SeededCase(TestCase):
    """A test case whose database holds the data set written as of DAY,
    with the clock at the afternoon of DAY in every test."""

    DAY = DAY

    @classmethod
    def setUpTestData(cls) -> None:
        cls.output = seed_once(cls.DAY)

    def setUp(self) -> None:
        self.enterContext(frozen(datetime(
            self.DAY.year, self.DAY.month, self.DAY.day, 19,
            tzinfo=BERLIN)))

    def get(self, path: str) -> Any:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return parse(response.content.decode("utf-8"))

    def account(self, username: str) -> Any:
        from django.contrib.auth import get_user_model
        return get_user_model().objects.get(username=username)

    def items(self, article: str | None) -> list[Any]:
        from inventory.models import Item
        if article is None:
            return list(Item.objects.filter(
                article__article_number__isnull=True))
        return list(Item.objects.filter(
            article__article_number=article))
