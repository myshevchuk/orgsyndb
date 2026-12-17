"""Tests of the records the demo data set holds (lab-demo: Demo accounts,
Demo inventory, Demo orders and parameters, Recorded past, Language of
the demo texts)."""

import re
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest
from django.conf import settings
from django.db import transaction
from django.test import TestCase, override_settings

from . import (BERLIN, DEMO_NOTEBOOKS, demo_substance, frozen, make_category,
               page, stage_items, table)
from .demo_support import (ACCOUNTS, ARTICLES, DAY, DELIVERIES,
                           DEMO_PASSWORD, ITEMS, LOGIN, NOTE_NUMBER,
                           NUMBERLESS, ORDERS, SeededCase, demo_procedures,
                           noon, opening, run, sample_chemicals, seed_once)
from .inventory_support import (OPEN_DELIVERIES, collect_links, has_number,
                                recipient_of)
from .main_lists_support import band_nav, projected_marks
from .planning_support import detail_pane, details
from .registry_support import demo_registry
from .widget_support import widget

O = opening(DAY)
DEFAULT_PARAMETERS = {"certainty": 0.95, "buffer_days": 28,
                      "default_synthesis_days": 21, "history_quarters": 12,
                      "min_events": 6, "high_days": 14, "medium_days": 56,
                      "target_days": 365}


def local(moment: datetime) -> datetime:
    return moment.astimezone(BERLIN)


def quarter_of(day) -> tuple[int, int]:
    return day.year, (day.month - 1) // 3 + 1


def quarters_before(quarter: tuple[int, int], count: int
                    ) -> tuple[int, int]:
    year, number = quarter
    index = year * 4 + number - 1 - count
    return index // 4, index % 4 + 1


def history_models() -> list:
    """The historical models of every record that keeps a history."""
    from django.apps import apps
    return [model for model in apps.get_models()
            if model.__name__.startswith("Historical")]


def shown_recipient(movement):
    """The recipient of a delivery as it shows: its note's when a note
    names it, else the one entered; None for own use."""
    note = movement.delivery_note
    return movement.recipient if note is None else note.recipient


def compound_names() -> dict[str, str]:
    """The German name of each demo substance by its article number."""
    return {entry.article_number: entry.name_de or entry.name
            for entry in demo_registry().SUBSTANCES
            if entry.article_number}


def compound_ids() -> dict[str, int]:
    return {entry.article_number: demo_substance(entry.name).pk
            for entry in demo_registry().SUBSTANCES
            if entry.article_number}


class AccountTests(SeededCase):

    def test_accounts(self) -> None:
        from django.contrib.auth import get_user_model
        users = get_user_model().objects
        self.assertEqual(sorted(users.values_list("username", flat=True)),
                         sorted(ACCOUNTS))
        for username, (name, initials) in ACCOUNTS.items():
            with self.subTest(username=username):
                account = users.get(username=username)
                self.assertEqual(account.display_name, name)
                self.assertEqual(account.initials, initials)
        kl = users.get(username="klehmann")
        self.assertTrue(kl.is_superuser and kl.is_staff)
        self.assertEqual(users.filter(is_superuser=True).count(), 1)
        self.assertFalse(users.get(username="mwolf").has_usable_password())

    def test_signing_in(self) -> None:
        """Scenario: Signing in."""
        for username in ("tbauer", "klehmann"):
            with self.subTest(username=username):
                self.assertTrue(self.client.login(
                    username=username, password=DEMO_PASSWORD))
                if username == "klehmann":
                    response = self.client.get("/admin/")
                    self.assertEqual(response.status_code, 200)
                self.client.logout()
        self.assertFalse(self.client.login(username="mwolf",
                                           password=DEMO_PASSWORD))
        response = self.client.post(LOGIN, {"username": "mwolf",
                                            "password": DEMO_PASSWORD})
        self.assertEqual(response.status_code, 200)

    def test_email_addresses(self) -> None:
        """Scenario: Email addresses."""
        self.assertEqual(self.account("tbauer").email, "tbauer@example.org")
        self.assertEqual(self.account("mwolf").email, "")

    def test_every_account_but_mwolf_has_its_address(self) -> None:
        """Requirement: Demo accounts (the address `<user name>@example.org`
        of every account but `mwolf`)."""
        for username in ACCOUNTS:
            with self.subTest(username=username):
                self.assertEqual(
                    self.account(username).email,
                    "" if username == "mwolf" else f"{username}@example.org")

    def test_the_demo_addresses_are_unique(self) -> None:
        from django.contrib.auth import get_user_model
        given = [address.lower() for address in
                 get_user_model().objects.exclude(email="")
                 .values_list("email", flat=True)]
        self.assertEqual(len(given), len(set(given)))
        self.assertEqual(len(given), len(ACCOUNTS) - 1)

    def test_every_account_but_mwolf_has_the_password(self) -> None:
        for username in ACCOUNTS:
            with self.subTest(username=username):
                self.assertEqual(
                    self.account(username).check_password(DEMO_PASSWORD),
                    username != "mwolf")

    def test_mwolf_only_on_records_older_than_a_year(self) -> None:
        from inventory.models import (DeliveryNote, EnteredConsumption,
                                      Movement, VesselMovement)
        from tasks.models import Order
        mwolf = self.account("mwolf")
        year_ago = noon(DAY) - timedelta(days=365)
        times = [
            *Movement.objects.filter(user=mwolf).values_list(
                "booked_at", flat=True),
            *VesselMovement.objects.filter(user=mwolf).values_list(
                "booked_at", flat=True),
            *DeliveryNote.objects.filter(created_by=mwolf).values_list(
                "created_at", flat=True),
            *EnteredConsumption.objects.filter(entered_by=mwolf)
            .values_list("entered_at", flat=True),
            *Order.objects.filter(created_by=mwolf).values_list(
                "created_at", flat=True),
        ]
        for model in history_models():
            if any(f.name == "history_user" for f in model._meta.fields):
                times += model.objects.filter(history_user=mwolf) \
                    .values_list("history_date", flat=True)
        self.assertTrue(times, "no record names mwolf")
        self.assertLess(max(times), year_ago)
        for order in Order.objects.filter(assignee=mwolf):
            with self.subTest(order=order.number):
                self.assertIsNotNone(order.ended)
                self.assertLess(order.ended, year_ago.date())


class RegistryTests(SeededCase):
    """The demo registry, loaded before the lab records (lab-demo: Demo
    data command)."""

    def test_the_registry_holds_the_demo_vocabularies(self) -> None:
        from vocabulary.models import (ChemicalClass, Group, Project,
                                       ReactionType, is_tree)
        expected = demo_registry().VOCABULARIES
        self.assertEqual(
            set(expected),
            {"chemical-classes", "inventory-groups", "projects",
             "reaction-types"})

        def orm_chain(row) -> tuple[str, ...]:
            chain = []
            parent = getattr(row, "parent", None)
            while parent is not None:
                chain.append(parent.label)
                parent = parent.parent
            return tuple(reversed(chain))

        def demo_chain(term) -> tuple[str, ...]:
            chain = []
            parent = term.parent
            while parent is not None:
                chain.append(parent.label)
                parent = parent.parent
            return tuple(reversed(chain))

        for vocab_name, model in (("chemical-classes", ChemicalClass),
                                  ("inventory-groups", Group),
                                  ("projects", Project),
                                  ("reaction-types", ReactionType)):
            with self.subTest(vocabulary=vocab_name):
                rows = list(model.objects.all())
                actual = {
                    (row.label, row.label_de,
                     orm_chain(row) if is_tree(model) else ())
                    for row in rows
                }
                wanted = {
                    (term.label, term.label_de or "",
                     demo_chain(term) if is_tree(model) else ())
                    for term in expected[vocab_name]
                }
                self.assertEqual(actual, wanted)

    def test_no_seeded_vocabulary_has_duplicate_siblings(self) -> None:
        from inventory.models import (ArticleCategory, Recipient,
                                      StoragePlace, Supplier)
        from vocabulary.models import (ChemicalClass, Group, Project,
                                       ReactionType)
        for model in (ChemicalClass, Group, Project, ReactionType,
                      ArticleCategory, Recipient, Supplier, StoragePlace):
            with self.subTest(model=model.__name__):
                seen_en: set[tuple[int | None, str]] = set()
                seen_de: set[tuple[int | None, str]] = set()
                for row in model.objects.all():
                    parent_id = getattr(row, "parent_id", None)
                    en = (parent_id, row.label.strip().lower())
                    de_raw = row.label_de.strip() or row.label
                    de = (parent_id, de_raw.strip().lower())
                    self.assertNotIn(en, seen_en)
                    self.assertNotIn(de, seen_de)
                    seen_en.add(en)
                    seen_de.add(de)

    def test_the_registry_file_lists_the_demo_accounts(self) -> None:
        """Requirement: Demo accounts (the registry file lists the five
        accounts, as the snapshot does)."""
        self.assertEqual(
            demo_registry().ACCOUNTS,
            [{"username": user, "name": ACCOUNTS[user][0]}
             for user in sorted(ACCOUNTS)])

    def test_the_registry_module_lists_the_demo_notebooks(self) -> None:
        """Requirement: Demo notebooks (`demo.registry` lists them as the
        snapshot does)."""
        self.assertEqual(
            demo_registry().NOTEBOOKS,
            [{"code": code, "user": user}
             for code, user in sorted(DEMO_NOTEBOOKS.items())])

    def test_the_registry_holds_the_substances_of_the_collection(
            self) -> None:
        from inventory.models import Article
        from registry.models import Substance
        expected = demo_registry().SUBSTANCES
        names = set(Substance.objects.values_list("name", flat=True))
        self.assertLessEqual(
            {"(E)-Cinnamic acid", "New compound 7", NUMBERLESS}, names)
        self.assertEqual(names, {entry.name for entry in expected})
        articles = dict(Article.objects.exclude(
            article_number__isnull=True).values_list(
                "substance__name", "article_number"))
        for entry in expected:
            with self.subTest(substance=entry.name):
                row = Substance.objects.select_related("group").get(
                    name=entry.name)
                self.assertEqual(row.group.label, entry.group.label)
                self.assertEqual(
                    sorted(row.chemical_classes.values_list(
                        "label", flat=True)),
                    sorted(t.label for t in entry.chemical_classes))
                expected_mw = (Decimal(str(entry.mw))
                               if entry.mw is not None else None)
                self.assertEqual(row.mw, expected_mw)
                self.assertEqual(row.mw_override, entry.mw_override)
                for field in ("name", "name_de", "short_name", "formula",
                              "smiles", "molfile", "cas", "note"):
                    self.assertEqual(
                        getattr(row, field), getattr(entry, field) or "")
                if entry.molfile:
                    self.assertIn("<svg", row.structure_svg)
                else:
                    self.assertEqual(row.structure_svg, "")
                self.assertEqual(
                    articles.get(entry.name), entry.article_number)

    def test_the_registry_is_klehmanns_first_change_on_the_opening_day(
            self) -> None:
        from inventory.models import Article, Item
        from registry.models import Substance
        from vocabulary.models import (ChemicalClass, Group, Project,
                                       ReactionType)
        klehmann = self.account("klehmann")
        created = []
        records = [
            *Substance.objects.all(),
            *Article.objects.exclude(article_number__isnull=True),
            *(term for model in (ChemicalClass, Group, Project,
                                 ReactionType)
              for term in model.objects.all())]
        for record in records:
            first = record.history.order_by("history_id").first()
            with self.subTest(record=str(record)):
                self.assertEqual(first.history_type, "+")
                self.assertEqual(first.history_user, klehmann)
                self.assertEqual(local(first.history_date).date(), O)
            created.append(first.history_date)
        self.assertTrue(created)
        opened = [first.history_date for first in (
            record.history.order_by("history_id").first()
            for record in Item.objects.all())]
        self.assertLess(max(created), min(opened))

    def test_the_articles_with_numbers_come_with_the_registry(self) -> None:
        from inventory.models import Article
        for article in Article.objects.exclude(article_number__isnull=True):
            first = article.history.order_by("history_id").first()
            with self.subTest(article=article.article_number):
                self.assertEqual(first.article_number,
                                 article.article_number)


class AuthorTests(SeededCase):
    """The procedures of the demo import credit the demo accounts
    (sample-procedures: Sample marking)."""

    def test_each_procedure_credits_its_demo_accounts(self) -> None:
        from .collection_support import DEMO_CREDITS, authors_of
        for key, users in DEMO_CREDITS.items():
            with self.subTest(procedure=key):
                self.assertEqual(authors_of(key), users)

    def test_the_authors_are_the_demo_accounts(self) -> None:
        from .collection_support import author_rows
        rows = author_rows()
        self.assertTrue(rows)
        self.assertEqual({user for _, user, _ in rows}, set(ACCOUNTS))


class NotebookTests(SeededCase):
    """The demo's notebooks (lab-demo: Demo notebooks)."""

    def test_notebooks_of_the_demo(self) -> None:
        """Scenario: Notebooks of the demo."""
        from journal.models import Entry, Notebook
        listed = [{"code": code, "user": user}
                  for code, user in Notebook.objects.order_by("code")
                  .values_list("code", "user__username")]
        self.assertEqual(listed, demo_registry().NOTEBOOKS)
        self.assertEqual(
            {n["code"]: n["user"] for n in listed}, DEMO_NOTEBOOKS)
        numbers = {code: sorted(Entry.objects.filter(
            notebook__code=code).values_list("number", flat=True))
            for code in DEMO_NOTEBOOKS}
        self.assertLessEqual({1, 2}, set(numbers["CE-3"]))
        entry = Entry.objects.get(notebook__code="CE-3", number=1)
        self.assertEqual([p.key for p in entry.procedures.all()],
                         ["OSDB-0009"])
        run = Entry.objects.get(notebook__code="CE-3", number=2).run
        self.assertEqual((run.order.number, run.stage.position),
                         (self.running().number, 1))

    def running(self):
        from tasks.models import Order
        return Order.objects.get(sequence__key="SEQ-0002",
                                 started__isnull=False,
                                 ended__isnull=True)

    def three_steps(self):
        """The running order following a sequence of at least three
        steps."""
        from tasks.models import Order, State
        (order,) = [order for order in Order.objects.exclude(sequence=None)
                    if order.state == State.RUNNING
                    and order.sequence.steps.count() >= 3]
        return order

    def test_the_notebooks_have_no_note(self) -> None:
        """Requirement: Demo notebooks (with no note)."""
        from journal.models import Notebook
        self.assertEqual(Notebook.objects.count(), 4)
        for notebook in Notebook.objects.all():
            with self.subTest(code=notebook.code):
                self.assertEqual(notebook.note, "")

    def test_the_notebooks_are_made_by_klehmann_on_the_opening_day(
            self) -> None:
        """Requirement: Demo notebooks (on `O` and made by
        `klehmann`)."""
        from journal.models import Notebook
        klehmann = self.account("klehmann")
        for notebook in Notebook.objects.all():
            first = notebook.history.order_by("history_id").first()
            with self.subTest(code=notebook.code):
                self.assertEqual(first.history_type, "+")
                self.assertEqual(first.history_user, klehmann)
                self.assertEqual(local(first.history_date).date(), O)

    def test_every_procedure_names_its_entry_and_its_project(self) -> None:
        """Requirement: Demo notebooks (the data set's import gives the
        procedures the entries their `notebook` names)."""
        from .collection_support import DEMO_JOURNAL, journal_of
        self.assertEqual({key: journal_of(key) for key in DEMO_JOURNAL},
                         DEMO_JOURNAL)

    def test_every_procedure_names_the_entry_of_procedures_json(
            self) -> None:
        """Requirement: Demo notebooks (`demo/procedures.json`
        gives every procedure the entry its `notebook` names, and its
        project)."""
        from .collection_support import journal_of
        for procedure in demo_procedures()["procedures"]:
            with self.subTest(procedure=procedure["id"]):
                project = procedure["project"]
                self.assertEqual(journal_of(procedure["id"]),
                                 (procedure["notebook"],
                                  None if project is None else project.label))

    def test_only_the_named_entries_exist(self) -> None:
        """Requirement: Notebooks and entries: those the procedures name
        and those the order runs name."""
        from journal.models import Entry
        from tasks.models import Task
        named = {procedure["notebook"]
                 for procedure in demo_procedures()["procedures"]
                 if procedure["notebook"]}
        named |= {str(run.journal_entry) for run in
                  Task.objects.exclude(journal_entry=None)}
        self.assertEqual({str(entry) for entry in Entry.objects.all()},
                         named)

    def test_the_done_run_names_the_entry(self) -> None:
        """Requirement: Demo notebooks (the done run of the first stage
        of the running order of `SEQ-0002` names the entry `CE-3/2`)."""
        from tasks.models import Stage
        step = Stage.objects.get(order=self.running(), position=1)
        self.assertIsNotNone(step.done_on)
        (done,) = step.tasks.filter(kind="run", status="done")
        self.assertEqual(str(done.journal_entry), "CE-3/2")

    def test_every_run_naming_an_entry_has_worked(self) -> None:
        from tasks.models import Task
        for run in Task.objects.filter(kind="run",
                                       journal_entry__isnull=False):
            with self.subTest(run=str(run)):
                self.assertIn(run.status,
                              ("in_progress", "done", "failed"))

    def test_a_failed_run_precedes_the_done_run(self) -> None:
        """Requirement: Demo orders and parameters (the first stage of
        the running order following a sequence of at least three steps
        holds a `failed` run, with its own journal entry and a batch too
        small to go on with, before a `done` run)."""
        from tasks.models import Stage
        step = Stage.objects.get(order=self.three_steps(), position=1)
        runs = list(step.tasks.filter(kind="run").order_by("position"))
        self.assertEqual([run.status for run in runs][:2],
                         ["failed", "done"])
        failed, done = runs[:2]
        self.assertIsNotNone(failed.journal_entry)
        self.assertNotEqual(failed.journal_entry, done.journal_entry)
        self.assertTrue(failed.batches.exists())
        self.assertTrue(done.batches.exists())
        self.assertLess(
            sum(batch.yield_amount or 0 for batch in failed.batches.all()),
            sum(batch.yield_amount or 0 for batch in done.batches.all()))
        for run in (failed, done):
            for batch in run.batches.all():
                self.assertEqual(batch.journal_entry, run.journal_entry)

    def test_the_failed_run_is_no_product_batch(self) -> None:
        from tasks.models import Stage
        step = Stage.objects.get(order=self.three_steps(), position=1)
        failed = step.tasks.get(kind="run", status="failed")
        self.assertTrue(failed.batches.exists())
        self.assertIn(step.order.number, self.get(
            f"/inventory/batches/{failed.batches.first().pk}/").text())


class InventoryTests(SeededCase):

    def test_item_list(self) -> None:
        """Scenario: Item list."""
        from inventory.models import Item
        header, rows = table(self.get(ITEMS))
        numbered = [row for row in rows if row[header[0]].text()]
        ids = compound_ids()
        self.assertLessEqual(set(ARTICLES), set(ids))
        self.assertEqual({row[header[0]].text() for row in numbered}, set(ids))
        bare = [index for index, row in enumerate(rows)
                if not row[header[0]].text()]
        self.assertEqual(len(bare), 1)
        last = rows[bare[0]]
        category = [index for index, row in enumerate(rows)
                    if row["Kategorie"].text() == last["Kategorie"].text()]
        self.assertEqual(bare[0], category[-1])
        self.assertGreater(len(category), 1)
        self.assertEqual(last[header[1]].text().removesuffix("neu"),
                         NUMBERLESS)
        item = Item.objects.get(article__article_number__isnull=True)
        self.assertEqual(
            [a.get("href") for a in last[header[1]].find_all("a")],
            [f"/inventory/articles/{item.article.substance_id}/"])
        for row in numbered:
            article = row[header[0]].text()
            name = row[header[1]]
            with self.subTest(article=article):
                link = name.find("a")
                self.assertIsNotNone(link)
                self.assertEqual(link.get("href"),
                                 f"/inventory/articles/{ids[article]}/")
                if article == "NV-0007":
                    self.assertEqual(name.text(), "Neuverbindung 7")

    def test_new_positions(self) -> None:
        """Scenario: New positions."""
        from inventory.models import Item
        root = self.get(ITEMS)
        header, rows = table(root)
        marked = {(row[header[1]].text().removesuffix("neu"),
                   row[header[3]].text())
                  for row in rows if row[header[1]].find("sup", "mark-new")}
        self.assertEqual(marked, {(NUMBERLESS, "100 mg"),
                                  ("Dibenzylidenaceton", "1 g")})
        size = next(row for row in rows
                    if row[header[0]].text() == "CH-0013"
                    and row[header[3]].text() == "1 g")
        self.assertNotIn("projected", size["Ø Jahr"].classes)
        self.assertEqual(projected_marks(root), [])
        self.assertTrue(Item.objects.filter(status="discontinued").exists())

    def test_sizes_set_aside(self) -> None:
        from inventory.models import Item
        aside = {(item.article.article_number, str(item.container),
                  item.status)
                 for item in Item.objects.exclude(status="active")}
        self.assertEqual(aside, {("CH-0012", "1 g", "discontinued"),
                                 ("CH-0010", "25 g", "not_needed")})
        for item in Item.objects.exclude(status="active"):
            with self.subTest(item=str(item)):
                self.assertFalse(item.delivery_lines.exists())
                changes = [record.diff_against(record.prev_record)
                           .changed_fields for record in item.history.all()
                           if record.prev_record is not None]
                self.assertIn(["status"], changes)

    def test_locations(self) -> None:
        from inventory.models import Item
        places: dict = defaultdict(set)
        for item in Item.objects.select_related(
                "place__parent__parent").all():
            with self.subTest(item=str(item)):
                self.assertIsNotNone(item.place)
                self.assertIsNotNone(item.place.parent)
                self.assertIsNotNone(item.place.parent.parent)
            places[item.article_id].add(item.place.parent_id)
        self.assertTrue(Item.objects.filter(
            article__article_number__isnull=True,
            place__isnull=False).exists())
        for article, compartments in places.items():
            with self.subTest(article=article):
                self.assertEqual(len(compartments), 1)

    def test_items_are_named_as_their_substances(self) -> None:
        from inventory.models import Item
        names = compound_names()
        for item in Item.objects.exclude(
                article__article_number="NV-0007").exclude(
                    article__article_number__isnull=True):
            substance = item.article.substance
            with self.subTest(item=str(item)):
                self.assertEqual(substance.name_de,
                                 names[item.article.article_number])
        self.assertEqual(
            [item.article.substance.name for item in Item.objects.filter(
                article__article_number__isnull=True)], [NUMBERLESS])
        for item in Item.objects.filter(article__article_number="NV-0007"):
            self.assertEqual(item.article.substance.name, "New compound 7")
            self.assertEqual(item.article.substance.name_de,
                             "Neuverbindung 7")

    def test_every_article_is_one_substance_of_the_registry(self) -> None:
        from inventory.models import Article
        from registry.models import Substance
        numbered = Article.objects.exclude(article_number__isnull=True)
        ids = compound_ids()
        self.assertLessEqual(set(ARTICLES), set(ids))
        self.assertEqual(
            {article.article_number for article in numbered}, set(ids))
        self.assertEqual(
            Article.objects.filter(article_number__isnull=True).count(), 1)
        for article in Article.objects.all():
            self.assertTrue(Substance.objects.filter(
                pk=article.pk).exists())

    def test_every_article_number_of_the_registry_has_an_item(self) -> None:
        """Requirement: Demo inventory (items of the articles of the
        substances that have an article number in the demo registry)."""
        from inventory.models import Item
        for number, sub_id in compound_ids().items():
            with self.subTest(article=number):
                items = Item.objects.filter(article__article_number=number)
                self.assertTrue(items.exists())
                self.assertEqual(
                    {item.article.substance_id for item in items}, {sub_id})

    def test_sizes_and_units(self) -> None:
        from inventory.models import Item
        sizes = defaultdict(int)
        for item in Item.objects.all():
            sizes[item.article_id] += 1
        self.assertGreaterEqual(max(sizes.values()), 3)
        self.assertLessEqual({"mg", "g", "umol"},
                             set(Item.objects.values_list("unit",
                                                          flat=True)))

    def test_opening_counts(self) -> None:
        from inventory.models import Item, Movement
        opened_on_o = 0
        for item in Item.objects.all():
            first = item.movements.order_by("id").first()
            with self.subTest(item=str(item)):
                self.assertEqual(first.kind, Movement.Kind.OPENING)
                self.assertGreaterEqual(first.date, O)
                self.assertIsNone(first.batch)
            opened_on_o += first.date == O
        self.assertGreater(opened_on_o, 0)

    def test_entered_consumption(self) -> None:
        from inventory.models import EnteredConsumption
        wanted = {quarters_before(quarter_of(O), count)
                  for count in range(2, 9)}
        by_item = defaultdict(set)
        for row in EnteredConsumption.objects.all():
            by_item[row.item_id].add((row.year, row.quarter))
            with self.subTest(row=str(row)):
                self.assertGreaterEqual(local(row.entered_at).date(), O)
                self.assertLessEqual(local(row.entered_at).date(),
                                     O + timedelta(days=30))
        self.assertTrue(by_item)
        from inventory.models import Item
        early = {quarters_before(quarter_of(O), count)
                 for count in range(5, 9)}
        dormant = Item.objects.get(article__article_number="CH-0001",
                                   size=250)
        for item, quarters in by_item.items():
            with self.subTest(item=item):
                self.assertEqual(quarters, early if item == dormant.pk
                                 else wanted)

    def test_historical_notes(self) -> None:
        from inventory.models import DeliveryNote
        year, quarter = quarters_before(quarter_of(O), 1)
        first = date(year, 3 * quarter - 2, 1)
        notes = DeliveryNote.objects.filter(historical=True)
        self.assertTrue(notes.exists())
        opening_quarter = date(O.year, (O.month - 1) // 3 * 3 + 1, 1)
        self.assertTrue(notes.filter(date__lt=opening_quarter).exists())
        for note in notes:
            with self.subTest(note=str(note)):
                self.assertGreaterEqual(note.date, first)
                self.assertLess(note.date, O)
                made = local(note.created_at).date()
                self.assertGreaterEqual(made, O)
                self.assertLessEqual(made, O + timedelta(days=30))
        reversed_notes = notes.filter(reversed=True)
        self.assertEqual(reversed_notes.count(), 1)
        self.assertTrue(reversed_notes.get().reversal_note.strip())

    def test_current_notes(self) -> None:
        from inventory.models import DeliveryNote
        notes = DeliveryNote.objects.filter(historical=False).select_related(
            "recipient")
        self.assertTrue(notes.exists())
        self.assertTrue(any(note.lines.count() > 1 for note in notes))
        for note in notes:
            with self.subTest(note=str(note)):
                self.assertGreaterEqual(note.date, O)
                self.assertLessEqual(note.date, DAY)
                self.assertIsNotNone(note.recipient)

    def test_note_numbers(self) -> None:
        from inventory.models import DeliveryNote
        by_year = defaultdict(list)
        for note in DeliveryNote.objects.select_related("recipient"):
            match = NOTE_NUMBER.match(note.number or "")
            with self.subTest(note=note.pk):
                self.assertIsNotNone(match, note.number)
                self.assertEqual(int(match.group(1)), note.date.year)
            by_year[note.date.year].append(
                (int(match.group(2)), note.date,
                 note.recipient.shown_label.casefold()))
        for year, numbered in by_year.items():
            numbered.sort()
            with self.subTest(year=year):
                self.assertEqual([n for n, _, _ in numbered],
                                 list(range(1, len(numbered) + 1)))
                keys = [(day, recipient) for _, day, recipient in numbered]
                self.assertEqual(keys, sorted(keys))

    def test_reversal_and_correction(self) -> None:
        from inventory.models import Movement
        reversals = Movement.objects.filter(
            kind=Movement.Kind.REVERSAL,
            reverses__kind=Movement.Kind.DELIVERY)
        self.assertEqual(reversals.count(), 1)
        self.assertTrue(reversals.get().note.strip())
        corrections = Movement.objects.filter(kind=Movement.Kind.CORRECTION)
        self.assertEqual(corrections.count(), 1)
        self.assertTrue(corrections.get().note.strip())

    def test_one_delivery_is_reversed_after_its_note_collected_it(
            self) -> None:
        """Requirement: Demo inventory (one delivery reversed with a note
        after a note collected it)."""
        from inventory.models import Movement
        reversal = Movement.objects.get(
            kind=Movement.Kind.REVERSAL,
            reverses__kind=Movement.Kind.DELIVERY)
        delivery = reversal.reverses
        note = delivery.delivery_note
        self.assertIsNotNone(note)
        self.assertFalse(note.historical)
        self.assertGreater(reversal.date, note.date)
        self.assertEqual((reversal.item_id, reversal.batch_id,
                          reversal.count),
                         (delivery.item_id, delivery.batch_id,
                          delivery.count))
        before = reversal.item.movements.filter(
            pk__lt=reversal.pk).order_by("-pk").first()
        self.assertEqual(reversal.quantity_after,
                         before.quantity_after + delivery.count)
        on_note = Movement.objects.filter(
            kind=Movement.Kind.DELIVERY, delivery_note=note)
        self.assertGreater(on_note.count(), 1)
        self.assertEqual(
            on_note.filter(reversal__isnull=False).get(), delivery)

    def test_every_filling_names_a_vessel(self) -> None:
        """Requirement: Demo inventory (fillings, each from a vessel and
        naming its movement)."""
        from inventory.models import Movement
        fillings = Movement.objects.filter(kind=Movement.Kind.FILLING)
        self.assertTrue(fillings.exists())
        for filling in fillings:
            with self.subTest(filling=filling.pk):
                self.assertIsNotNone(filling.vessel_movement)
                self.assertEqual(filling.vessel_movement.kind, "filling")
                self.assertEqual(filling.vessel_movement.vessel.substance,
                                 filling.item.article.substance)
        self.assertTrue(fillings.filter(
            item__article__article_number__isnull=True).exists())

    def test_the_vessels(self) -> None:
        """Requirement: Demo inventory (one vessel used up, one corrected
        with a note, and one transfer from a flask into a stored
        vessel)."""
        from inventory.models import Vessel, VesselMovement
        self.assertTrue(Vessel.objects.exists())
        self.assertGreaterEqual(Vessel.objects.filter(amount=0).count(), 1)
        corrected = VesselMovement.objects.filter(
            kind=VesselMovement.Kind.CORRECTION)
        self.assertEqual(corrected.count(), 1)
        self.assertTrue(corrected.get().note.strip())
        sent = VesselMovement.objects.filter(
            kind=VesselMovement.Kind.TRANSFER_OUT)
        self.assertEqual(sent.count(), 1)
        out = sent.get()
        self.assertTrue(out.vessel.flask)
        received = out.transferred
        self.assertEqual(received.kind, "transfer_in")
        self.assertFalse(received.vessel.flask)
        self.assertEqual(received.vessel.batch, out.vessel.batch)
        self.assertTrue(received.vessel.location)

    def test_a_vessel_of_every_unit_the_demo_uses(self) -> None:
        from inventory.models import Vessel
        self.assertTrue(Vessel.objects.filter(
            batch__substance=demo_substance("New compound 7"),
            unit="umol").exists())

    def test_batches_made_without_a_run(self) -> None:
        """Requirement: Demo inventory (made batches recorded without a
        run, some each with its number, the date it was made and a
        stored vessel with a location)."""
        from inventory.models import Batch
        loose = Batch.objects.filter(source="made", run=None,
                                     vessels__isnull=False).distinct()
        self.assertTrue(loose.exists())
        for batch in loose:
            with self.subTest(batch=str(batch)):
                self.assertTrue(batch.number)
                self.assertIsNotNone(batch.date)
                self.assertTrue(batch.vessels.filter(
                    flask=False).exclude(location=None).exists())
                self.assertFalse(batch.vessels.filter(flask=True).exists())

    def test_batches_recorded_by_number_alone(self) -> None:
        """Requirement: Demo inventory (made batches recorded without a
        run, others with their number alone and no vessel, among them
        one of every substance with delivered items that no order
        makes)."""
        from inventory.models import Batch, DeliveryLine
        from tasks.models import Order
        bare = Batch.objects.filter(source="made", run=None,
                                    vessels=None)
        self.assertTrue(bare.exists())
        for batch in bare:
            with self.subTest(batch=str(batch)):
                self.assertTrue(batch.number)
                self.assertIsNone(batch.date)
                self.assertFalse(batch.vessels.exists())
        delivered = {line.item.article.substance for line in
                     DeliveryLine.objects.select_related(
                         "item__article__substance")}
        unmade = [substance for substance in delivered
                  if not Order.objects.filter(substance=substance).exists()
                  and not Batch.objects.filter(
                      substance=substance, run__isnull=False
                  ).exists()]
        for substance in unmade:
            with self.subTest(substance=substance.name):
                self.assertTrue(bare.filter(substance=substance).exists())

    def test_every_delivery_line_names_a_batch_of_its_substance(
            self) -> None:
        """Requirement: Demo inventory (every delivery line naming a
        batch of its item's substance)."""
        from inventory.models import DeliveryLine
        lines = DeliveryLine.objects.select_related(
            "item__article", "batch", "delivery_note")
        self.assertTrue(lines.exists())
        self.assertTrue(lines.filter(delivery_note__historical=True
                                     ).exists())
        for line in lines:
            with self.subTest(line=line.pk):
                self.assertIsNotNone(line.batch)
                self.assertEqual(line.batch.substance_id,
                                 line.item.article_id)

    def test_every_delivery_names_the_batch_of_its_line(self) -> None:
        """Requirement: Demo inventory (every delivery a note collected
        in the line of its item and batch, the line counting the sum of
        its deliveries; every other delivery open)."""
        from django.db.models import Sum

        from inventory.models import DeliveryLine, Movement
        deliveries = Movement.objects.filter(kind=Movement.Kind.DELIVERY)
        self.assertTrue(deliveries.exists())
        collected = deliveries.exclude(delivery_note=None)
        self.assertTrue(collected.exists())
        self.assertTrue(deliveries.filter(delivery_note=None).exists())
        for movement in deliveries:
            with self.subTest(movement=movement.pk):
                self.assertIsNotNone(movement.batch)
                if movement.delivery_note is not None:
                    self.assertTrue(DeliveryLine.objects.filter(
                        delivery_note=movement.delivery_note,
                        item=movement.item, batch=movement.batch).exists())
        for line in DeliveryLine.objects.filter(
                delivery_note__historical=False):
            with self.subTest(line=line.pk):
                total = collected.filter(
                    delivery_note=line.delivery_note, item=line.item,
                    batch=line.batch).aggregate(total=Sum("count"))["total"]
                self.assertEqual(line.count, total)

    def test_the_quantity_of_every_item_is_the_sum_of_its_shares(
            self) -> None:
        """Requirement: Demo inventory (containers by batch)."""
        from inventory.models import Item
        for item in Item.objects.all():
            with self.subTest(item=str(item)):
                held = list(item.stocks.all())
                self.assertEqual(sum(s.quantity for s in held),
                                 item.quantity)
                self.assertEqual(
                    sum(s.batch_id is None for s in held), 1)
                for stock in held:
                    if stock.batch_id is not None:
                        self.assertEqual(stock.batch.substance_id,
                                         item.article_id)

    def test_the_demo_holds_assignments(self) -> None:
        """Requirement: Demo inventory (open deliveries delivering
        containers of unknown batch, so that the data set holds
        assignments, which name no note)."""
        from inventory.models import Movement
        assignments = Movement.objects.filter(
            kind=Movement.Kind.ASSIGNMENT)
        self.assertTrue(assignments.exists())
        for assignment in assignments:
            with self.subTest(assignment=assignment.pk):
                self.assertIsNotNone(assignment.batch)
                self.assertGreater(assignment.count, 0)
                self.assertIsNone(assignment.delivery_note)
                before = assignment.item.movements.filter(
                    pk__lt=assignment.pk).order_by("-pk").first()
                self.assertEqual(assignment.quantity_after,
                                 before.quantity_after)
                after = assignment.item.movements.filter(
                    pk__gt=assignment.pk).order_by("pk").first()
                self.assertEqual(
                    (after.kind, after.batch_id, after.date),
                    (Movement.Kind.DELIVERY, assignment.batch_id,
                     assignment.date))

    def test_containers_by_batch(self) -> None:
        """Scenario: Containers by batch."""
        from inventory.models import Item, Movement
        two, unknown = [], []
        for item in Item.objects.all():
            held = list(item.stocks.filter(quantity__gt=0))
            if len([s for s in held if s.batch_id is not None]) >= 2:
                two.append(item)
            if any(s.batch_id is None for s in held):
                unknown.append(item)
        self.assertTrue(two, "no item holds containers of two batches")
        self.assertTrue(unknown, "no item holds containers of unknown "
                        "batch")
        item = two[0]
        shares = widget(self.get(f"/inventory/items/{item.pk}/"),
                        "Gebinde nach Charge")
        hrefs = [a.get("href") for a in shares.find_all("a")]
        for stock in item.stocks.filter(quantity__gt=0,
                                        batch__isnull=False):
            with self.subTest(batch=stock.batch_id):
                self.assertIn(f"/inventory/batches/{stock.batch_id}/",
                              hrefs)
        shares = widget(self.get(f"/inventory/items/{unknown[0].pk}/"),
                        "Gebinde nach Charge")
        self.assertIn("unbekannt", shares.text())
        assigned = Movement.objects.filter(
            kind=Movement.Kind.ASSIGNMENT).first()
        self.assertIsNotNone(assigned)
        rows = self.get(f"/inventory/items/{assigned.item_id}/"
                        ).find_all("tr")
        self.assertTrue(any("Zuordnung" in row.text() for row in rows))

    def test_batches_made_by_a_run_name_its_entry(self) -> None:
        """Requirement: Demo inventory (made batches recorded from order
        runs, each naming its run's journal entry where the run names
        one, two of them naming one entry)."""
        from django.db.models import Count

        from inventory.models import Batch
        made = Batch.objects.exclude(run=None)
        self.assertTrue(made.exists())
        for batch in made.select_related("run"):
            with self.subTest(batch=str(batch)):
                self.assertEqual(batch.source, "made")
                if batch.run.journal_entry_id is not None:
                    self.assertEqual(batch.journal_entry_id,
                                     batch.run.journal_entry_id)
        shared = Batch.objects.exclude(journal_entry=None).values(
            "journal_entry").annotate(n=Count("pk")).filter(n__gte=2)
        self.assertTrue(shared)

    def test_a_bought_batch_with_its_supplier_fields(self) -> None:
        """Requirement: Demo inventory (a batch bought from a supplier,
        with the supplier's article number and batch)."""
        from inventory.models import Batch
        bought = Batch.objects.filter(source="bought")
        self.assertTrue(bought.exists())
        for batch in bought:
            with self.subTest(batch=str(batch)):
                self.assertIsNotNone(batch.supplier)
                self.assertEqual(batch.number, "")
                self.assertIsNone(batch.run)
        self.assertTrue(bought.exclude(supplier_article_number="")
                        .exclude(supplier_batch="").exists())

    def test_an_open_vessel_of_an_intermediate_without_an_article(
            self) -> None:
        """Requirement: Demo inventory (an open vessel of a made batch of
        a substance that has no article)."""
        from inventory.models import Article, Vessel
        found = [vessel for vessel in Vessel.objects.filter(
            batch__source="made", amount__gt=0)
            if not Article.objects.filter(
                pk=vessel.batch.substance_id).exists()]
        self.assertTrue(found)
        for vessel in found:
            with self.subTest(vessel=vessel.pk, flask=vessel.flask):
                self.assertEqual(vessel.kind, "intermediate")

    def test_every_kind_of_vessel_appears(self) -> None:
        from inventory.models import Vessel
        kinds = {vessel.kind for vessel in Vessel.objects.all()}
        self.assertEqual(kinds, {"end-product", "intermediate", "commercial"})

    def test_notes(self) -> None:
        """Scenario: Notes."""
        root = self.get(DELIVERIES)
        header, rows = table(root)
        numbers = [row[header[0]] for row in rows]
        self.assertTrue(numbers)
        texts = [cell.text() for cell in numbers]
        self.assertTrue(all(NOTE_NUMBER.match(text.split()[0])
                            for text in texts), texts)
        historical = [text for text in texts if "nachgetragen" in text]
        self.assertTrue(historical)
        self.assertEqual(sum("storniert" in text and "teilweise" not in text
                             for text in historical), 1)
        current = [text for text in texts if "nachgetragen" not in text]
        self.assertEqual(
            sum("teilweise storniert" in text for text in current), 1)


    def test_weekly_notes(self) -> None:
        """Scenario: Weekly notes."""
        from inventory.models import DeliveryNote, Movement
        notes = DeliveryNote.objects.filter(reversed=False)
        weeks = set()
        for note in notes:
            with self.subTest(note=str(note)):
                self.assertEqual(note.date.weekday(), 4, note.date)
                week = (note.recipient_id, *note.date.isocalendar()[:2])
                self.assertIsNotNone(note.recipient)
                self.assertNotIn(week, weeks)
                weeks.add(week)
        copy = DeliveryNote.objects.get(reversed=True)
        self.assertTrue(copy.historical)
        current = DeliveryNote.objects.filter(historical=False)
        self.assertTrue(current.exists())
        for note in current:
            self.assertGreaterEqual(note.date, O)
        recipients = defaultdict(set)
        for note in notes:
            recipients[note.date].add(note.recipient_id)
        self.assertTrue(any(len(found) >= 2 for found in recipients.values()),
                        recipients)
        friday = defaultdict(set)
        for note in current:
            friday[note.date].add(note.recipient_id)
        self.assertTrue(any(len(found) >= 2 for found in friday.values()),
                        friday)
        for movement in Movement.objects.filter(
                kind=Movement.Kind.DELIVERY).exclude(
                    delivery_note=None).select_related("delivery_note"):
            with self.subTest(delivery=movement.pk):
                note = movement.delivery_note
                self.assertLess(movement.date, note.date)
                self.assertFalse(movement.own_use)
                self.assertFalse(current.filter(
                    recipient=note.recipient, date__gt=movement.date,
                    date__lt=note.date).exists())

    def test_a_note_collects_every_open_delivery_of_its_recipient(
            self) -> None:
        """Scenario: Weekly notes (each Friday's note of a recipient
        takes every open delivery of that recipient made before it)."""
        from inventory.models import DeliveryNote, Movement
        deliveries = [
            (movement, shown_recipient(movement))
            for movement in Movement.objects.filter(
                kind=Movement.Kind.DELIVERY, own_use=False, reversal=None
            ).select_related("delivery_note", "recipient",
                             "delivery_note__recipient")]
        self.assertTrue(deliveries)
        for note in DeliveryNote.objects.filter(historical=False).select_related(
                "recipient"):
            with self.subTest(note=str(note)):
                for movement, recipient in deliveries:
                    if recipient != note.recipient \
                            or movement.date >= note.date:
                        continue
                    self.assertIsNotNone(movement.delivery_note,
                                         movement.pk)
                    self.assertLessEqual(movement.delivery_note.date,
                                         note.date)

    def test_every_delivery_has_a_recipient_or_is_for_own_use(self) -> None:
        """Requirement: Demo inventory (every delivery from the opening
        day on booked as an open delivery to a recipient, or for own
        use)."""
        from inventory.models import Movement
        deliveries = Movement.objects.filter(
            kind=Movement.Kind.DELIVERY).select_related(
                "delivery_note", "recipient", "delivery_note__recipient")
        self.assertTrue(deliveries.filter(own_use=False).exists())
        for movement in deliveries:
            with self.subTest(delivery=movement.pk):
                if movement.own_use:
                    self.assertIsNone(movement.recipient)
                    self.assertIsNone(movement.delivery_note)
                else:
                    self.assertIsNotNone(shown_recipient(movement))

    def test_deliveries_for_own_use(self) -> None:
        """Scenario: Weekly notes (deliveries for own use of two items,
        none named by a note)."""
        from inventory.models import Movement
        own = Movement.objects.filter(kind=Movement.Kind.DELIVERY,
                                      own_use=True)
        self.assertGreaterEqual(len({m.item_id for m in own}), 2)
        for movement in own:
            with self.subTest(delivery=movement.pk):
                self.assertIsNone(movement.delivery_note)
                self.assertGreaterEqual(movement.date, O)
        self.assertFalse(Movement.objects.exclude(
            kind=Movement.Kind.DELIVERY).filter(own_use=True).exists())

    def test_the_open_deliveries_since_the_last_note(self) -> None:
        """Scenario: Weekly notes (the open deliveries)."""
        from inventory.models import DeliveryNote, Movement
        current = DeliveryNote.objects.filter(historical=False)
        newest = max(current, key=lambda note: note.created_at)
        opened = Movement.objects.filter(
            kind=Movement.Kind.DELIVERY, delivery_note=None,
            own_use=False, reversal=None).select_related("recipient")
        self.assertTrue(opened.exists())
        for movement in opened:
            with self.subTest(delivery=movement.pk):
                self.assertGreater(movement.booked_at, newest.created_at)
                self.assertGreaterEqual(movement.date, newest.date)
                self.assertIsNotNone(movement.recipient)
        self.client.force_login(self.account("klehmann"))
        root = self.get(OPEN_DELIVERIES)
        hrefs = {a.get("href") for a in root.find_all("a")}
        for movement in opened:
            with self.subTest(listed=movement.pk):
                self.assertIn(f"/inventory/items/{movement.item_id}/",
                              hrefs)
                self.assertIn(
                    f"/inventory/batches/{movement.batch_id}/", hrefs)
        self.assertEqual({recipient_of(a) for a in collect_links(root)},
                         {str(movement.recipient_id) for movement in opened})
        link = band_nav(self.get(DELIVERIES)).find("a", href=OPEN_DELIVERIES)
        self.assertIsNotNone(link)
        self.assertTrue(has_number(link.text(), str(opened.count())),
                        link.text())


class SampleVesselTests(SeededCase):
    """The vessels behind the samples' chemicals (lab-demo: Demo
    inventory, with sample-procedures "Reagents in the registry")."""

    def open_vessels(self, name: str):
        from inventory.models import Vessel
        return Vessel.objects.filter(batch__substance__name=name,
                                     amount__gt=0)

    def commercial(self) -> list[str]:
        """The names of the commercial chemicals of the demo registry
        that no sample names."""
        used = sample_chemicals()
        return sorted(
            entry.name for entry in demo_registry().SUBSTANCES
            if entry.group.label in ("Starting materials", "Reagents")
            and entry.name not in used["started"] | used["made"])

    def test_every_substance_a_sample_uses_has_an_open_vessel(self) -> None:
        """Requirement: Demo inventory (on `D`, an open vessel of every
        substance that a sample procedure starts from or lists in its
        Reagents table, of a made or a bought batch for one that a sample
        makes)."""
        used = sample_chemicals()
        wanted = used["started"] | used["listed"]
        self.assertTrue(used["listed"], "no Reagents row names a substance")
        for name in sorted(wanted):
            with self.subTest(substance=name):
                self.assertTrue(self.open_vessels(name).exists())

    def test_a_substance_no_sample_makes_has_a_bought_vessel(self) -> None:
        """Requirement: Demo inventory (of a bought batch, with its
        supplier, the supplier's article number and the supplier's batch,
        for a substance that no sample makes)."""
        used = sample_chemicals()
        for name in sorted((used["started"] | used["listed"])
                           - used["made"]):
            bought = [v for v in self.open_vessels(name).filter(
                batch__source="bought").select_related("batch")
                if v.batch.supplier is not None
                and v.batch.supplier_article_number.strip()
                and v.batch.supplier_batch.strip()]
            with self.subTest(substance=name):
                self.assertTrue(bought)

    def test_every_commercial_chemical_no_sample_names_is_bought(
            self) -> None:
        """Requirement: Demo inventory (on `D`, an open vessel of a
        bought batch of every commercial chemical of the demo registry
        that no sample names)."""
        found = self.commercial()
        self.assertTrue(found, "no commercial chemical that no sample "
                        "names")
        for name in found:
            with self.subTest(substance=name):
                self.assertTrue(self.open_vessels(name).filter(
                    batch__source="bought").exists())

    def test_some_commercial_chemicals_have_vessels_in_two_places(
            self) -> None:
        """Requirement: Demo inventory (some substances with two or more
        vessels in different locations)."""
        found = [name for name in self.commercial()
                 if len({vessel.location for vessel in
                         self.open_vessels(name)} - {None}) >= 2]
        self.assertGreaterEqual(len(found), 2)

    def test_several_substances_without_an_article_have_made_vessels(
            self) -> None:
        """Requirement: Demo inventory (on `D`, open vessels of made
        batches of several substances that have no article)."""
        from inventory.models import Article, Vessel
        found = {vessel.batch.substance_id for vessel in
                 Vessel.objects.filter(batch__source="made", amount__gt=0)
                 .select_related("batch")
                 if not Article.objects.filter(
                     pk=vessel.batch.substance_id).exists()}
        self.assertGreaterEqual(len(found), 2)

    def test_liquids_and_solvents_are_weighed(self) -> None:
        """Requirement: Demo inventory (vessels of liquids and solvents
        entered by mass, in `g`): a chemical that a Reagents row lists
        with a volume as its amount or in its note."""
        from inventory.models import Vessel
        liquids = sample_chemicals()["by_volume"]
        self.assertLessEqual({"Acetone", "Benzaldehyde"}, liquids)
        vessels = Vessel.objects.filter(batch__substance__name__in=liquids)
        self.assertLessEqual(
            {"Acetone", "Benzaldehyde"},
            set(vessels.values_list("batch__substance__name", flat=True)))
        for vessel in vessels.select_related("batch"):
            with self.subTest(substance=vessel.batch.substance_id,
                              vessel=vessel.pk):
                self.assertEqual(vessel.unit, "g")

    def test_opened_and_sealed_bottles(self) -> None:
        """Scenario: Opened and sealed bottles."""
        from inventory.models import Vessel
        bought = list(Vessel.objects.filter(
            batch__source="bought", amount__gt=0))
        opened = [v for v in bought if v.opened_on is not None]
        sealed = [v for v in bought if v.opened_on is None]
        self.assertTrue(opened)
        self.assertTrue(sealed)
        for vessel in opened:
            with self.subTest(vessel=vessel.pk):
                self.assertLessEqual(vessel.opened_on, self.DAY)
        by_substance = defaultdict(set)
        for vessel in bought:
            by_substance[vessel.batch.substance_id].add(
                vessel.opened_on is not None)
        self.assertTrue(any(states == {True, False}
                            for states in by_substance.values()))
        for vessel in Vessel.objects.filter(batch__source="made"):
            with self.subTest(vessel=vessel.pk):
                self.assertIsNone(vessel.opened_on)


class OrderTests(SeededCase):

    def counts(self) -> tuple[int, int, int]:
        line = self.get(ORDERS).find("p", cls="count").text()
        found = re.fullmatch(
            r"(\d+) geplant · (\d+) in Arbeit · (\d+) Nacharbeit", line)
        self.assertIsNotNone(found, line)
        return tuple(int(group) for group in found.groups())

    def test_order_list(self) -> None:
        """Scenario: Order list."""
        planned, running, followup = self.counts()
        self.assertGreaterEqual(planned, 2)
        self.assertGreaterEqual(running, 3)
        self.assertGreaterEqual(followup, 2)
        text = self.get(ORDERS + "?state=all").text()
        for state in ("Geplant", "In Arbeit", "Abgeschlossen", "Verworfen"):
            with self.subTest(state=state):
                self.assertIn(state, text)

    def test_states(self) -> None:
        from tasks.models import Order, State, Task
        orders = list(Order.objects.all())
        states = {order.state for order in orders}
        self.assertEqual(states, set(State.values))
        self.assertTrue(any(
            order.state == State.ENDED and not order.needs_follow_up
            and Task.objects.filter(
                order=order, kind="report", stage=None, parent=None,
                status="done").exists()
            and Task.objects.filter(
                order=order, kind="qc", stage=None, parent=None,
                status="done").exists()
            for order in orders))
        self.assertTrue(any(
            order.state == State.ENDED and order.needs_follow_up
            and Task.objects.filter(
                order=order, kind__in=("report",
                                       "qc"), stage=None, parent=None,
                status="open").exists()
            for order in orders))

    def test_running_order_with_half_ticked_analytics_and_filling(
            self) -> None:
        """Requirement: Demo orders and parameters (a running order with
        an `Analytik` whose checklist is half ticked and an `Abfüllen`
        under its last stage)."""
        from tasks.models import ChecklistItem, Order, State, Task
        found = False
        for order in Order.objects.all():
            if order.state != State.RUNNING:
                continue
            last_step = order.stages.order_by("position").last()
            if last_step is None:
                continue
            has_filling = Task.objects.filter(
                order=order, kind="filling", stage=last_step).exists()
            analytics = Task.objects.filter(order=order, kind="analytics")
            half_ticked = any(
                ChecklistItem.objects.filter(task=sub).count() == 4
                and ChecklistItem.objects.filter(
                    task=sub, done_on__isnull=False).count() == 2
                for sub in analytics)
            if has_filling and half_ticked:
                found = True
                break
        self.assertTrue(found)

    def test_every_order_is_valid(self) -> None:
        from tasks.models import Order
        for order in Order.objects.all():
            with self.subTest(order=order.number):
                order.full_clean()

    def test_synthesis_time_of_ch_0012(self) -> None:
        from tasks.models import Order, State
        cinnamic = demo_substance("(E)-Cinnamic acid")
        ended = [order for order in Order.objects.all()
                 if order.state == State.ENDED and order.substance == cinnamic]
        self.assertGreaterEqual(len(ended), 3)
        found = detail_pane(self.client, "CH-0012", "")
        self.assertIn("längste der letzten 3 Synthesen",
                      details(found)["Synthesedauer"].text())

    def test_sequences(self) -> None:
        """Requirement: Demo orders and parameters (orders of `SEQ-0001`
        and `SEQ-0002`, each with one step per step of its sequence from
        the one it starts at)."""
        from collection.models import Sequence
        from tasks.models import Order, State
        products = {"SEQ-0001": "Acetylsalicylic acid",
                    "SEQ-0002": "1-(Biphenyl-4-yl)ethanol"}
        for key, product in products.items():
            sequence = Sequence.objects.get(key=key)
            wanted = [step.entry for step in sequence.steps.order_by(
                "position")]
            self.assertEqual(len(wanted), 2)
            orders = Order.objects.filter(sequence=sequence)
            with self.subTest(sequence=key):
                self.assertTrue(orders.exists())
                for order in orders:
                    self.assertEqual(order.substance.name, product)
                    entries = wanted[order.start_step - 1:]
                    steps = list(order.stages.order_by("position"))
                    self.assertEqual([s.position for s in steps],
                                     list(range(1, len(entries) + 1)))
                    self.assertEqual([s.entry for s in steps], entries)
        self.assertTrue(any(
            order.state == State.RUNNING and [
                step.done_on is not None
                for step in order.stages.order_by("position")]
            == [True, False]
            for order in Order.objects.exclude(sequence=None)))

    def test_a_running_order_follows_a_sequence_of_three_steps(self) -> None:
        """Requirement: Demo orders and parameters (a running order
        following a sequence of at least three steps, with its first two
        steps done, each naming a journal entry and having made a batch
        of its intermediate stored in a vessel)."""
        from inventory.models import Batch
        from tasks.models import Order, State
        found = [order for order in Order.objects.exclude(sequence=None)
                 if order.state == State.RUNNING
                 and order.sequence.steps.count() >= 3]
        self.assertTrue(found)
        for order in found:
            steps = list(order.stages.order_by("position"))
            with self.subTest(order=order.number):
                self.assertEqual(order.start_step, 1)
                self.assertEqual(len(steps), order.sequence.steps.count())
                for step in steps[:2]:
                    self.assertIsNotNone(step.done_on)
                    done = step.tasks.filter(kind="run", status="done")
                    self.assertTrue(done.exists())
                    self.assertIsNotNone(done.first().journal_entry)
                    batches = Batch.objects.filter(run__stage=step,
                                                   source="made")
                    self.assertTrue(batches.exists())
                    for batch in batches:
                        self.assertTrue(step.entry.substances.filter(
                            role="product",
                            substance=batch.substance).exists())
                        self.assertTrue(batch.vessels.exists())

    def test_the_steps_of_a_sequence_order_name_the_demo_entries(
            self) -> None:
        """Requirement: Demo orders and parameters (entry 1 of
        `OSDB-0009` for the second step of `SEQ-0002`)."""
        from tasks.models import Order
        order = Order.objects.filter(sequence__key="SEQ-0002").first()
        self.assertEqual(
            [(step.entry.procedure.key, step.entry.position)
             for step in order.stages.order_by("position")],
            [("OSDB-0004", 1), ("OSDB-0009", 1)])

    def test_every_order_names_a_substance_of_the_registry(self) -> None:
        from registry.models import Substance
        from tasks.models import Order
        for order in Order.objects.all():
            with self.subTest(order=order.number):
                self.assertTrue(Substance.objects.filter(
                    pk=order.substance_id).exists())

    def test_a_substance_order_and_no_assignee(self) -> None:
        from tasks.models import Order
        self.assertTrue(Order.objects.filter(
            substance=demo_substance("(E)-Cinnamic acid")).exists())
        self.assertTrue(Order.objects.filter(assignee=None).exists())

    def test_the_position_without_a_number_has_its_order(self) -> None:
        """Requirement: Demo orders and parameters (an ended order of
        `1-phenylethanol`, whose article has no article number, with its
        product batch)."""
        from inventory.models import Batch
        from tasks.models import Order, State
        orders = list(Order.objects.filter(
            substance=demo_substance(NUMBERLESS)))
        self.assertTrue(orders)
        ended = [order for order in orders if order.state == State.ENDED]
        self.assertTrue(ended)
        for order in ended:
            with self.subTest(order=order.number):
                self.assertTrue(Batch.objects.filter(
                    run__order=order, substance=order.substance,
                    source="made").exists())

    def test_the_position_without_a_number_is_filled_from_the_flask(
            self) -> None:
        """Requirement: Demo inventory (one item of `1-phenylethanol`
        filled 89 days before `D` from the flask of the product batch of
        its order, which ends after that filling, and never delivered)."""
        from inventory.models import Movement
        (item,) = self.items(None)
        self.assertEqual(item.article.substance.name, NUMBERLESS)
        self.assertFalse(item.movements.filter(
            kind=Movement.Kind.DELIVERY).exists())
        filling = item.movements.get(kind=Movement.Kind.FILLING,
                                     date=DAY - timedelta(days=89))
        self.assertGreater(filling.date, O)
        vessel = filling.vessel_movement.vessel
        self.assertTrue(vessel.flask)
        order = vessel.batch.run.order
        self.assertEqual(order.substance.name, NUMBERLESS)
        self.assertEqual(vessel.batch.substance, order.substance)
        self.assertGreater(order.ended, filling.date)
        self.assertEqual(vessel.amount, 0)

    def test_batches_link_their_orders(self) -> None:
        """Requirement: Demo orders and parameters (each such order lists
        its batches and each batch its order)."""
        from inventory.models import Batch
        for batch in Batch.objects.exclude(run=None).select_related(
                "run__order"):
            order = batch.run.order
            with self.subTest(batch=str(batch)):
                self.assertIn(f"/inventory/batches/{batch.pk}/", [
                    a.get("href") for a in
                    self.get(f"/orders/{order.number}/").find_all("a")])
                self.assertIn(f"/orders/{order.number}/", [
                    a.get("href") for a in self.get(
                        f"/inventory/batches/{batch.pk}/").find_all("a")])

    def test_ended_orders_have_their_batches(self) -> None:
        """Scenario: Ended orders have their batches (every ended order
        that has not failed has a product batch)."""
        from inventory.models import Batch
        from tasks.models import Order, State
        ended = [order for order in Order.objects.all()
                 if order.state == State.ENDED]
        self.assertTrue(ended)
        for order in ended:
            with self.subTest(order=order.number):
                self.assertFalse(order.failed)
                self.assertTrue(Batch.objects.filter(
                    run__order=order, substance=order.substance,
                    source="made").exists())

    def test_every_other_ended_order_recorded_from_its_last_step(
            self) -> None:
        """Requirement: Demo orders and parameters (every other ended
        order that has not failed with a product batch recorded from its
        last step)."""
        from inventory.models import Batch
        from tasks.models import Order, State
        for order in Order.objects.exclude(
                substance=demo_substance(NUMBERLESS)):
            if order.state != State.ENDED:
                continue
            last = order.stages.order_by("position").last()
            with self.subTest(order=order.number):
                self.assertTrue(Batch.objects.filter(
                    run__stage=last, substance=order.substance,
                    source="made").exists())

    def test_one_order_failed(self) -> None:
        """Scenario: Ended orders have their batches (one order is failed
        and has no product batch)."""
        from inventory.models import Batch
        from tasks.models import Order, State
        failed = Order.objects.filter(failed=True)
        self.assertEqual(failed.count(), 1)
        order = failed.get()
        self.assertEqual(order.state, State.FAILED)
        self.assertFalse(Batch.objects.filter(
            run__order=order, substance=order.substance).exists())
        self.assertIsNotNone(order.ended)
        self.assertFalse(order.needs_follow_up)
        self.assertIn("Fehlgeschlagen",
                      self.get(f"/orders/{order.number}/").text())

    def test_no_flask_of_a_closed_order_holds_an_amount(self) -> None:
        """Scenario: Ended orders have their batches (no flask of an order
        that is ended, failed or cancelled holds an amount)."""
        from inventory.models import Vessel
        from tasks.models import State
        flasks = Vessel.objects.filter(flask=True)
        self.assertTrue(flasks.exists())
        for flask in flasks.select_related("batch__run__order"):
            order = flask.batch.run.order
            if order.state in (State.ENDED, State.FAILED, State.CANCELLED):
                with self.subTest(vessel=flask.pk, order=order.number):
                    self.assertEqual(flask.amount, 0)

    def test_a_step_made_a_batch_withdrawn_in_part_into_the_next(
            self) -> None:
        """Scenario: Ended orders have their batches (one batch was made by
        an order step and its flask has a withdrawal into another step of
        the same order); Requirement: Demo orders and parameters (a running
        order of a sequence with the first step done, which made a batch
        of its intermediate whose flask was withdrawn in part into the
        second)."""
        from inventory.models import Batch, VesselMovement
        from tasks.models import State
        found = []
        for batch in Batch.objects.exclude(run=None):
            flask = batch.vessels.filter(flask=True).first()
            if flask is None:
                continue
            taken = flask.movements.filter(
                kind=VesselMovement.Kind.WITHDRAWAL,
                run__order=batch.run.order).exclude(
                    run__stage=batch.run.stage)
            if not taken.exists():
                continue
            order = batch.run.order
            first, second = list(order.stages.order_by("position"))[:2]
            if (order.state == State.RUNNING and order.sequence is not None
                    and batch.run.stage == first and first.done_on
                    and second.done_on is None):
                found.append((batch, flask, order, first, second))
        self.assertTrue(found)
        for batch, flask, order, first, second in found:
            with self.subTest(batch=str(batch)):
                self.assertEqual(batch.source, "made")
                self.assertTrue(first.entry.substances.filter(
                    role="product", substance=batch.substance).exists())
                taken = flask.movements.get(
                    kind=VesselMovement.Kind.WITHDRAWAL)
                self.assertEqual(taken.run.stage, second)
                self.assertGreater(flask.amount, 0)
                self.assertLess(
                    flask.amount,
                    flask.movements.get(
                        kind=VesselMovement.Kind.OPENING).amount)
                self.assertEqual(flask.amount, taken.amount_after)
                text = self.get(f"/inventory/batches/{batch.pk}/").text()
                self.assertIn(order.number, text)

    def test_numbers_follow_creation(self) -> None:
        from tasks.models import Order
        orders = sorted(Order.objects.all(), key=lambda order: order.serial)
        self.assertEqual(orders[0].number, "P-001")
        self.assertEqual([order.serial for order in orders],
                         list(range(1, len(orders) + 1)))
        created = [order.created_at for order in orders]
        self.assertEqual(created, sorted(created))

    def test_parameters_with_a_history(self) -> None:
        """Scenario: Parameters with a history."""
        from planning.models import Parameters
        stored = Parameters.objects.get()
        for name, value in DEFAULT_PARAMETERS.items():
            with self.subTest(name=name):
                self.assertEqual(getattr(stored, name), value)
        records = list(stored.history.order_by("history_id"))
        self.assertEqual([record.target_days for record in records][:1],
                         [180])
        self.assertEqual(records[-1].target_days, 365)
        self.assertLess(local(records[0].history_date).date(),
                        DAY - timedelta(days=365))


class StockedStepTests(SeededCase):
    """The demo's order from stock (lab-demo: Demo orders and
    parameters)."""

    def planned(self):
        from tasks.models import Order, State
        (order,) = [order for order in Order.objects.filter(
            sequence__key="SEQ-0001") if order.state == State.PLANNED]
        return order

    def test_the_planned_order_starts_at_the_second_step(self) -> None:
        """Scenario: A demo order from stock (one step, of
        `OSDB-0002`)."""
        order = self.planned()
        self.assertEqual(order.start_step, 2)
        self.assertEqual(order.substance.name, "Acetylsalicylic acid")
        (step,) = order.stages.all()
        self.assertEqual(
            (step.position, step.entry.procedure.key, step.done_on),
            (1, "OSDB-0002", None))

    def test_every_other_order_of_a_sequence_starts_at_the_first_step(
            self) -> None:
        """Requirement: Demo orders and parameters (each with one step per
        step of its sequence from the one it starts at)."""
        from tasks.models import Order
        planned = self.planned()
        others = Order.objects.exclude(sequence=None).exclude(
            pk=planned.pk)
        self.assertTrue(others.exists())
        for order in others:
            with self.subTest(order=order.number):
                self.assertEqual(order.start_step, 1)
                self.assertEqual(order.stages.count(),
                                 order.sequence.steps.count())

    def test_the_order_page_names_the_step(self) -> None:
        """Scenario: A demo order from stock (it shows `SEQ-0001 ab Stufe
        2` and one step, of `OSDB-0002`)."""
        root = self.get(f"/orders/{self.planned().number}/")
        self.assertIn("SEQ-0001 ab Stufe 2", root.text())
        items = stage_items(root)
        self.assertEqual(
            [[a.get("href") for a in item.find_all("a")] for item in items],
            [["/procedures/OSDB-0002/"]])
        self.assertIn("OSDB-0002", items[0].text())

    def test_an_earlier_order_made_the_batch_it_starts_from(self) -> None:
        """Scenario: A demo order from stock (an open vessel of
        `salicylic-acid` belongs to a batch whose page names the first
        step of an ended order of `SEQ-0001` as the step that made
        it)."""
        from inventory.models import Vessel
        from tasks.models import State
        found = []
        for vessel in Vessel.objects.filter(
                batch__substance=demo_substance("Salicylic acid"),
                amount__gt=0, batch__source="made"):
            run = vessel.batch.run
            step = None if run is None else run.stage
            if (step is not None and step.position == 1
                    and step.order.sequence is not None
                    and step.order.sequence.key == "SEQ-0001"
                    and step.order.state == State.ENDED):
                found.append((vessel, step))
        self.assertTrue(found)
        for vessel, step in found:
            with self.subTest(vessel=str(vessel)):
                self.assertEqual(step.entry.procedure.key, "OSDB-0001")
                self.assertIsNotNone(step.done_on)
                self.assertFalse(vessel.flask)
                self.assertLess(vessel.batch.date,
                                self.planned().created_at.date())
                text = self.get(
                    f"/inventory/batches/{vessel.batch_id}/").text()
                self.assertIn(step.order.number, text)


class RecordedPastTests(SeededCase):

    def test_item_history(self) -> None:
        """Scenario: Item history."""
        from inventory.models import Item, Movement
        item = next(item for item in Item.objects.all()
                    if item.movements.order_by("id").first().date == O)
        movements = list(item.movements.order_by("-id"))
        self.assertEqual(movements[-1].kind, Movement.Kind.OPENING)
        self.assertEqual(movements[-1].date, O)
        dates = [movement.date for movement in movements]
        self.assertEqual(dates, sorted(dates, reverse=True))
        created = item.history.order_by("history_id").first()
        self.assertEqual(created.history_type, "+")
        self.assertEqual(local(created.history_date).date(), O)

    def test_item_page_shows_the_opening_first(self) -> None:
        from inventory.models import Item
        item = next(item for item in Item.objects.all()
                    if item.movements.order_by("id").first().date == O)
        text = self.get(f"/inventory/items/{item.pk}/").text()
        self.assertIn(O.strftime("%d.%m.%Y"), text)

    def test_order_history(self) -> None:
        """Scenario: Order history."""
        from tasks.models import Order, State
        cinnamic = demo_substance("(E)-Cinnamic acid")
        order = next(order for order in Order.objects.all()
                     if order.state == State.RUNNING
                     and order.substance == cinnamic)
        records = list(order.history.order_by("history_id"))
        self.assertEqual(records[0].history_type, "+")
        self.assertIsNone(records[0].started)
        start = next(record for record in records if record.started)
        self.assertLess(records[0].history_date, start.history_date)
        self.assertEqual(local(start.history_date).date(), order.started)

    def test_times_within_the_inventory_life(self) -> None:
        """Scenario: Times within the inventory's life."""
        from inventory.models import (DeliveryNote, EnteredConsumption,
                                      Movement, VesselMovement)
        from tasks.models import Order
        first = datetime.combine(O, time(8), BERLIN)
        last = datetime.combine(DAY, time(18), BERLIN)
        stamps = [
            *Movement.objects.values_list("booked_at", flat=True),
            *VesselMovement.objects.values_list("booked_at", flat=True),
            *DeliveryNote.objects.values_list("created_at", flat=True),
            *Order.objects.values_list("created_at", flat=True),
            *EnteredConsumption.objects.values_list("entered_at",
                                                    flat=True),
        ]
        for model in history_models():
            stamps += model.objects.values_list("history_date", flat=True)
        self.assertTrue(stamps)
        for stamp in stamps:
            moment = local(stamp)
            with self.subTest(moment=moment.isoformat()):
                self.assertGreaterEqual(moment, first)
                self.assertLessEqual(moment, last)
                self.assertGreaterEqual(moment.time(), time(8))
                self.assertLessEqual(moment.time(), time(18))
        for movement in Movement.objects.all():
            self.assertLessEqual(movement.date, DAY)
            self.assertEqual(movement.date, local(movement.booked_at).date())
        for order in Order.objects.all():
            for day in (order.started, order.ended):
                if day is not None:
                    self.assertLessEqual(day, DAY)

    def test_movements_were_booked_in_order(self) -> None:
        from inventory.models import Movement, VesselMovement
        for model in (Movement, VesselMovement):
            with self.subTest(model=model.__name__):
                booked = list(model.objects.order_by("id").values_list(
                    "booked_at", flat=True))
                self.assertEqual(booked, sorted(booked))

    def test_history_names_its_user(self) -> None:
        for model in history_models():
            if not any(f.name == "history_user" for f in model._meta.fields):
                continue
            with self.subTest(model=model.__name__):
                self.assertFalse(model.objects.filter(
                    history_user=None).exists())


# Each replaces the data set: on demand only.
@pytest.mark.demo_data
class LanguageTests(TestCase):

    def names(self) -> dict[str, str]:
        header, rows = table(page(self.client.get(ITEMS)))
        return {row[header[0]].text(): row[header[1]].text()
                for row in rows if row[header[0]].text()}

    def test_an_empty_database_is_written_in_german(self) -> None:
        """Requirement: Language of the demo texts (German when it
        holds no import)."""
        seed_once(DAY)
        self.assertEqual(self.names()["NV-0007"], "Neuverbindung 7")

    def test_language_follows_orgsyndb_language(self) -> None:
        """Requirement: Language of the demo texts (`ORGSYNDB_LANGUAGE`).
        Scenarios: English texts; Same records whatever the language."""
        seed_once(DAY)
        german = snapshot()
        for language, expected in (
                ("de", {"NV-0007": "Neuverbindung 7",
                        "CH-0012": "(E)-Zimtsäure"}),
                ("en", {"NV-0007": "New compound 7",
                        "CH-0012": "(E)-Cinnamic acid"})):
            with self.subTest(language=language):
                with override_settings(ORGSYNDB_LANGUAGE=language), \
                        frozen(noon(DAY)):
                    run("--replace")
                    names = self.names()
                self.assertEqual({key: names[key] for key in expected},
                                 expected)
                self.assertEqual(snapshot(), german)

    def test_same_records_from_fresh_seeds_and_notes_follow_language(
            self) -> None:
        """Scenarios: Same records whatever the language; Language of the
        demo texts (persisted free texts and notes)."""
        self.assertEqual(settings.ORGSYNDB_LANGUAGE, "de")
        with transaction.atomic():
            with frozen(noon(DAY)):
                run()
            default_snap = snapshot()
            default_notes = persisted_notes()
            transaction.set_rollback(True)

        with transaction.atomic():
            with override_settings(ORGSYNDB_LANGUAGE="en"), \
                    frozen(noon(DAY)):
                run()
            english_snap = snapshot()
            english_notes = persisted_notes()
            transaction.set_rollback(True)

        self.assertEqual(english_snap, default_snap)
        self.assertEqual(default_notes["correction"],
                         ["Inventur: ein Gebinde fehlt."])
        self.assertEqual(english_notes["correction"],
                         ["Stocktaking: one container missing."])
        self.assertEqual(default_notes["reversal"],
                         ["Falscher Empfänger, Gebinde zurückgenommen."])
        self.assertEqual(english_notes["reversal"],
                         ["Wrong recipient; container taken back."])
        self.assertEqual(default_notes["vessel_correction"], ["Nachgewogen."])
        self.assertEqual(english_notes["vessel_correction"],
                         ["Weighed again."])
        self.assertTrue(
            any(n.startswith("Doppelt erfasst")
                for n in default_notes["note_reversal"]))
        self.assertTrue(
            any(n.startswith("Entered twice")
                for n in english_notes["note_reversal"]))
        self.assertTrue(default_notes["orders"])
        self.assertNotEqual(english_notes["orders"], default_notes["orders"])

    def test_the_substances_have_names_in_both_languages(self) -> None:
        seed_once(DAY)
        for english, german in (
                ("New compound 7", "Neuverbindung 7"),
                ("(E)-Cinnamic acid", "(E)-Zimtsäure")):
            with self.subTest(substance=english):
                found = demo_substance(english)
                self.assertEqual((found.name, found.name_de),
                                 (english, german))

    def test_categories_in_both_languages(self) -> None:
        """Scenario: Categories in both languages."""
        from inventory.models import Article, ArticleCategory
        seed_once(DAY)
        de_categories = list(ArticleCategory.objects.order_by("label", "id")
                             .values_list("label", "label_de"))
        self.assertTrue(de_categories)
        for label, label_de in de_categories:
            with self.subTest(label=label):
                self.assertTrue(label)
                self.assertTrue(label_de)
        self.assertTrue(Article.objects.filter(
            category__isnull=False).exists())
        make_category("Obsolete", label_de="Veraltet")
        with override_settings(ORGSYNDB_LANGUAGE="en"), frozen(noon(DAY)):
            run("--replace")
        self.assertFalse(
            ArticleCategory.objects.filter(label="Obsolete").exists())
        en_categories = list(ArticleCategory.objects.order_by("label", "id")
                             .values_list("label", "label_de"))
        self.assertEqual(en_categories, de_categories)


def persisted_notes() -> dict[str, list]:
    """The persisted free-text notes written by the demo seed."""
    from inventory.models import DeliveryNote, Movement, VesselMovement
    from tasks.models import Order
    return {
        "correction": list(Movement.objects.filter(
            kind=Movement.Kind.CORRECTION).values_list("note", flat=True)),
        "reversal": list(Movement.objects.filter(
            kind=Movement.Kind.REVERSAL).values_list("note", flat=True)),
        "vessel_correction": list(VesselMovement.objects.filter(
            kind=VesselMovement.Kind.CORRECTION).values_list(
                "note", flat=True)),
        "note_reversal": list(DeliveryNote.objects.exclude(
            reversal_note="").values_list("reversal_note", flat=True)),
        "orders": list(Order.objects.exclude(note="").order_by("number")
                       .values_list("number", "note")),
    }


def snapshot() -> dict:
    """The records that must not depend on the language, without their
    IDs."""
    from inventory.models import (ArticleCategory, Batch, Item, Movement,
                                  Recipient, Supplier, Vessel)
    from registry.models import Substance
    from tasks.models import Order
    return {
        "categories": sorted(ArticleCategory.objects.values_list(
            "label", "label_de")),
        "recipients": sorted(Recipient.objects.values_list(
            "label", "label_de")),
        "suppliers": sorted(Supplier.objects.values_list(
            "label", "label_de")),
        "substances": sorted(Substance.objects.values_list("name", "name_de")),
        "items": sorted(Item.objects.values_list(
            "article__article_number", "size", "unit", "quantity"),
            key=repr),
        "movements": sorted(Movement.objects.values_list(
            "item__article__article_number", "item__size", "item__unit",
            "kind", "count", "date"), key=repr),
        "batches": sorted(Batch.objects.values_list(
            "number", "source", "supplier_batch", "date"), key=repr),
        "vessels": sorted(Vessel.objects.values_list(
            "batch__number", "batch__supplier_batch", "unit", "amount",
            "flask"), key=repr),
        "orders": sorted(Order.objects.values_list(
            "number", "substance__name", "started", "ended")),
    }


class DemoRegistryNamesTests(TestCase):

    def test_the_demo_registry_names_the_substances(self) -> None:
        names = compound_names()
        for article in ARTICLES:
            with self.subTest(article=article):
                self.assertIn(article, names)
        self.assertEqual(names["NV-0007"], "Neuverbindung 7")
