"""Constant-query-count regression tests for read paths (batch-consumption-
queries and fix-list-detail-n-plus-one)."""

from datetime import date
from decimal import Decimal

from django.db import connection
from django.test.utils import CaptureQueriesContext

from inventory.bookings import enter_consumption, transfer, withdraw
from tasks.models import Stage

from . import (make_batch, make_order, make_place, make_recipient, make_user,
               make_vessel, order_url, run_of)
from .inventory_support import (DELIVERIES, LIST, InventoryCase,
                                book_collected_note, delivery_line, item_url,
                                vessel_url)

ARTICLES = ("CH-0101", "CH-0102", "CH-0103", "CH-0104")


class ReadPathQueryCountTests(InventoryCase):

    def _add_article(self, number: str, day: date) -> object:
        item = self.item(number, quantity=4, place=f"place-{number.lower()}")
        enter_consumption(self.kl, item, year=2025, quarter=1, count=4)
        book_collected_note(
            self.kl, number=f"LS-{number}", date=day,
            recipient=make_recipient("Meyer group", label_de="AK Meyer"),
            lines=[delivery_line(item, 2)])
        make_vessel(self.kl, article=number)
        make_order(self.kl, substance=number)
        return item

    def _query_count(self, path: str) -> int:
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return len(queries)

    def test_constant_query_counts_between_one_and_four_articles(
            self) -> None:
        first = self._add_article(ARTICLES[0], date(2026, 2, 10))
        paths = [
            LIST,
            "/planning/",
            "/",
            item_url(first),
        ]
        one_article = {path: self._query_count(path) for path in paths}

        for index, number in enumerate(ARTICLES[1:], start=1):
            self._add_article(number, date(2026, 2, 10 + index))

        four_articles = {path: self._query_count(path) for path in paths}
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(
                    four_articles[path], one_article[path],
                    f"{path}: {one_article[path]} queries for 1 article vs "
                    f"{four_articles[path]} for 4 articles")

    def test_note_list_constant_query_count(self) -> None:
        items = [self.item(number, quantity=10) for number in ARTICLES]
        book_collected_note(
            self.kl, number="LS-1", date=date(2026, 2, 1),
            recipient=make_recipient("AK A"),
            lines=[delivery_line(items[0], 1)])
        one = self._query_count(DELIVERIES)

        for index, item in enumerate(items[1:], start=2):
            book_collected_note(
                self.kl, number=f"LS-{index}", date=date(2026, 2, index),
                recipient=make_recipient(f"AK {index}"),
                lines=[delivery_line(item, 1)])
        four = self._query_count(DELIVERIES)
        self.assertEqual(four, one)

    def test_vessel_page_constant_query_count(self) -> None:
        source = make_vessel(self.kl, article="CH-0101", amount="100")
        transfer(self.kl, source, amount=Decimal("5"),
                 location=make_place("Shelf 1"))
        one = self._query_count(vessel_url(source))

        for index in range(2, 5):
            transfer(self.kl, source, amount=Decimal("5"),
                     location=make_place(f"Shelf {index}"))
        four = self._query_count(vessel_url(source))
        self.assertEqual(four, one)

    def test_order_page_constant_query_count(self) -> None:
        order = make_order(self.kl, substance="CH-0101")
        stock = make_vessel(self.kl, article="CH-0102", amount="100")
        self.client.force_login(self.kl)

        def add_step(position: int) -> None:
            step = Stage.objects.create(order=order, position=position)
            batch = make_batch(self.kl, article="CH-0101",
                               number=f"KL-{position}", run=run_of(step))
            make_vessel(self.kl, batch=batch, amount="10")
            withdraw(self.kl, stock, run=run_of(step), amount=Decimal("1"))

        add_step(1)
        one = self._query_count(order_url(order))

        for position in range(2, 5):
            add_step(position)
        four = self._query_count(order_url(order))
        self.assertEqual(four, one)

    def test_order_admin_changelist_constant_query_count(self) -> None:
        staff = make_user("admin", "AD", "Admin", "User")
        staff.is_staff = True
        staff.is_superuser = True
        staff.save(update_fields=["is_staff", "is_superuser"])
        self.client.force_login(staff)

        def add_order(number: str) -> None:
            order = make_order(self.kl, substance=number)
            Stage.objects.create(order=order, position=1, status="done",
                                 done_on=date(2026, 2, 1))
            Stage.objects.create(order=order, position=2)

        add_order(ARTICLES[0])
        one = self._query_count("/admin/tasks/order/")

        for number in ARTICLES[1:]:
            add_order(number)
        four = self._query_count("/admin/tasks/order/")
        self.assertEqual(four, one)

    def test_constant_query_counts_with_tasks_on_lists_and_overview(
            self) -> None:
        from tasks.models import ChecklistItem, Task

        def add_orders_with_work(number: str) -> None:
            item = self.item(number, quantity=4, place=f"place-{number.lower()}")
            enter_consumption(self.kl, item, year=2025, quarter=1, count=4)
            order = make_order(self.kl, substance=number, started=date(2026, 2, 1),
                               stages=2, done=1)
            step1, step2 = order.stages.order_by("position")
            batch = make_batch(self.kl, article=number, run=run_of(step1))
            report = Task.objects.create(
                order=order, kind="report", status="done",
                done_on=date(2026, 2, 2), position=1)
            Task.objects.create(
                order=order, kind="qc", status="open", position=2)
            Task.objects.create(
                order=order, parent=report, kind="other",
                title="Follow-up note", position=1)
            analytics = Task.objects.create(
                order=order, stage=step2, kind="analytics", batch=batch,
                position=1)
            Task.objects.create(
                order=order, stage=step2, kind="filling", item=item, count=2,
                position=2)
            ChecklistItem.objects.create(
                task=analytics, text="1H-NMR", position=1,
                done_on=date(2026, 2, 2), done_by=self.kl)
            ChecklistItem.objects.create(
                stage=step2, text="Check temp", position=1)
            ended = make_order(
                self.kl, substance=number, started=date(2026, 2, 1),
                ended=date(2026, 2, 2), stages=1, done=1,
                done_on=date(2026, 2, 2))
            make_batch(self.kl, substance=ended.substance,
                       run=run_of(ended.stages.get()), date=ended.ended)
            Task.objects.create(order=ended, kind="report")

        add_orders_with_work(ARTICLES[0])
        paths = ["/orders/", "/planning/", "/"]
        one = {path: self._query_count(path) for path in paths}

        for number in ARTICLES[1:]:
            add_orders_with_work(number)
        four = {path: self._query_count(path) for path in paths}
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(
                    four[path], one[path],
                    f"{path}: {one[path]} queries for 2 orders vs "
                    f"{four[path]} for 8 orders")

    def test_order_page_constant_query_count_with_filling_tasks(self) -> None:
        from tasks.models import Task

        order = make_order(self.kl, substance="CH-0101", stages=1)
        stage = order.stages.get()
        items = [self.item(number, quantity=10) for number in ARTICLES]
        self.client.force_login(self.kl)

        Task.objects.create(
            order=order, stage=stage, kind="filling", item=items[0],
            count=2, position=1)
        one = self._query_count(order_url(order))

        for pos, item in enumerate(items[1:], start=2):
            Task.objects.create(
                order=order, stage=stage, kind="filling", item=item,
                count=2, position=pos)
        four = self._query_count(order_url(order))
        self.assertEqual(four, one)

    def test_planning_detail_constant_query_count(self) -> None:
        self._add_article(ARTICLES[0], date(2026, 2, 10))
        headers = {"HTTP_HX_REQUEST": "true"}

        def detail_queries() -> int:
            with CaptureQueriesContext(connection) as queries:
                response = self.client.get(f"/planning/{ARTICLES[0]}/detail/",
                                           **headers)
            self.assertEqual(response.status_code, 200)
            return len(queries)

        one = detail_queries()
        for index, number in enumerate(ARTICLES[1:], start=1):
            self._add_article(number, date(2026, 2, 10 + index))
        four = detail_queries()
        self.assertEqual(four, one)
