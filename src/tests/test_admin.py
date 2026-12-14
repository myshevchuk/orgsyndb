"""Tests of the admin (web-app: Permissions; task-tracker: Orders in the
admin)."""

from django.test import TestCase

from tasks.models import Order

from . import (add_stages, make_batch, make_order, make_substance, make_user,
               page, run_of)

ADMIN = "/admin/"
ORDERS = "/admin/tasks/order/"


class AdminCase(TestCase):

    @classmethod
    def setUpTestData(cls) -> None:
        cls.staff = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)
        cls.worker = make_user("lab-worker-kl", "KL")
        cls.first = make_order(cls.worker, substance="Aspirin")
        cls.second = make_order(cls.worker, substance="Zimtsäure", stages=2)
        cls.batch = make_batch(
            cls.worker, substance=cls.second.substance, number="B-77",
            run=run_of(cls.second.stages.get(position=2)))
        cls.third = make_order(cls.worker, substance="Ferrocen")

    def setUp(self) -> None:
        self.client.force_login(self.staff)


class AccessTests(AdminCase):

    def test_staff_enter(self) -> None:
        self.assertEqual(self.client.get(ADMIN).status_code, 200)

    def test_anonymous_users_are_sent_to_the_admin_sign_in(self) -> None:
        self.client.logout()
        for path in (ADMIN, ORDERS):
            with self.subTest(path=path):
                done = self.client.get(path)
                self.assertEqual(done.status_code, 302)
                self.assertTrue(
                    done["Location"].startswith("/admin/login/"))

    def test_users_without_staff_status_are_kept_out(self) -> None:
        self.client.force_login(self.worker)
        for path in (ADMIN, ORDERS):
            with self.subTest(path=path):
                done = self.client.get(path)
                self.assertIn(done.status_code, (302, 403))
                if done.status_code == 302:
                    self.assertTrue(
                        done["Location"].startswith("/admin/login/"))


class OrderListTests(AdminCase):

    def test_admin_list(self) -> None:
        """Scenario: Admin list."""
        done = self.client.get(ORDERS)
        self.assertEqual(done.status_code, 200)
        text = done.content.decode("utf-8")
        positions = [text.find(t.number)
                     for t in (self.first, self.second, self.third)]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(positions))

    def test_search_by_number(self) -> None:
        text = self.client.get(f"{ORDERS}?q={self.second.number}"
                               ).content.decode("utf-8")
        self.assertIn(self.second.number, text)
        self.assertNotIn(self.first.number, text)
        self.assertNotIn(self.third.number, text)

    def test_search_by_the_substance(self) -> None:
        """By its substance names."""
        fourth = make_order(self.worker, substance="CH-0012")
        for query in ("ferrocen", "cinnamic", "zimts"):
            wanted = self.third if query == "ferrocen" else fourth
            with self.subTest(query=query):
                text = self.client.get(
                    f"{ORDERS}?q={query}").content.decode()
                self.assertIn(f"{ORDERS}{wanted.pk}/change/", text)
                self.assertNotIn(f"{ORDERS}{self.first.pk}/change/", text)
        none = self.client.get(f"{ORDERS}?q=cinnamic-acid").content.decode()
        self.assertNotIn(f"{ORDERS}{fourth.pk}/change/", none)

    def test_search_by_the_number_of_a_batch(self) -> None:
        """Requirement: Orders in the admin (search by the numbers of its
        batches)."""
        text = self.client.get(f"{ORDERS}?q=b-77").content.decode()
        self.assertIn(self.second.number, text)
        self.assertNotIn(self.first.number, text)
        self.assertNotIn(self.third.number, text)

    def test_search_by_the_number_of_a_batch_of_another_substance(
            self) -> None:
        add_stages(self.first, 1)
        make_batch(self.worker, substance=make_substance("Acetophenone"),
                   number="ZW-1", run=run_of(self.first.stages.get()))
        text = self.client.get(f"{ORDERS}?q=zw-1").content.decode()
        self.assertIn(self.first.number, text)
        self.assertNotIn(self.second.number, text)


class HistoryTests(AdminCase):

    def test_the_change_history_of_an_order(self) -> None:
        self.first._history_user = self.worker
        self.first.priority = "high"
        self.first.save()
        done = self.client.get(f"{ORDERS}{self.first.pk}/history/")
        self.assertEqual(done.status_code, 200)
        self.assertIn("lab-worker-kl", done.content.decode("utf-8"))

    def test_stage_inline_shows_name_read_only(self) -> None:
        """Requirement: Order forms / task 1.4 (stage inline shows `name`,
        read-only)."""
        from tasks.models import Stage
        Stage.objects.create(order=self.first, position=1,
                             name="Umkristallisation")
        html = self.client.get(
            f"{ORDERS}{self.first.pk}/change/").content.decode("utf-8")
        self.assertIn("Umkristallisation", html)
        self.assertNotIn('name="stages-0-name"', html)

    def test_deleting_an_order_does_not_free_its_number(self) -> None:
        done = self.client.post(f"{ORDERS}{self.third.pk}/delete/",
                                {"post": "yes"})
        self.assertEqual(done.status_code, 302)
        self.assertFalse(Order.objects.filter(pk=self.third.pk).exists())
        fresh = make_order(self.worker)
        self.assertNotEqual(fresh.number, self.third.number)
        self.assertEqual(fresh.number, "P-004")


class AccountTests(AdminCase):

    def test_accounts_are_listed(self) -> None:
        done = self.client.get("/admin/accounts/user/")
        self.assertEqual(done.status_code, 200)
        self.assertIn("lab-worker-kl", done.content.decode("utf-8"))

    def test_an_account_has_initials(self) -> None:
        done = self.client.get(
            f"/admin/accounts/user/{self.worker.pk}/change/")
        self.assertEqual(done.status_code, 200)
        self.assertIsNotNone(page(done).find("input", name="initials"))

    def test_the_add_page_is_there(self) -> None:
        self.assertEqual(
            self.client.get("/admin/accounts/user/add/").status_code,
            200)


class AccountDeletionTests(AdminCase):

    def test_accounts_cannot_be_deleted(self) -> None:
        """An account's name stays on the history it wrote."""
        from django.contrib.auth import get_user_model
        url = f"/admin/accounts/user/{self.worker.pk}/delete/"
        self.assertEqual(self.client.post(url, {"post": "yes"}).status_code,
                         403)
        self.assertTrue(
            get_user_model().objects.filter(pk=self.worker.pk).exists())
