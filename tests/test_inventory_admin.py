"""Tests of the inventory in the admin (end-product-inventory: Inventory
in the admin)."""

from datetime import date
from decimal import Decimal

from inventory.bookings import correct, fill
from inventory.models import (Article, Batch, DeliveryNote, Item, Movement,
                              Vessel, VesselMovement)

from . import (make_article, make_batch, make_item, make_substance,
               make_task, make_user, make_vessel, page, past)
from .inventory_support import (InventoryCase, book_collected_note,
                                count_after, delivery_line, historical_line,
                                historical_note, set_shares, shares)

ADMIN = "/admin/inventory/"
ARTICLES = ADMIN + "article/"
ITEMS = ADMIN + "item/"
BATCHES = ADMIN + "batch/"
VESSELS = ADMIN + "vessel/"
NOTES = ADMIN + "deliverynote/"
MOVEMENTS = ADMIN + "movement/"


def editable(response) -> set[str]:
    """The names of the controls a page offers for editing."""
    root = page(response)
    return {e.get("name") for e in
            root.find_all(("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in (
                "submit", "hidden", "button")}


class AdminCase(InventoryCase):

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        cls.staff = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)
        cls.worker = make_user("lab-worker-xy", "XY")

    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.staff)

    def stocked(self, article: str = "CH-0012", name: str = "Zimtsäure",
                quantity: int = 9) -> Item:
        return make_item(self.worker, article, name, quantity=quantity)

    def delete(self, base: str, record) -> int:
        return self.client.post(f"{base}{record.pk}/delete/",
                                {"post": "yes"}).status_code


class AccessTests(AdminCase):

    def test_staff_enter(self) -> None:
        for path in (ARTICLES, ITEMS, BATCHES, VESSELS, NOTES, MOVEMENTS):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_anonymous_users_are_sent_to_the_admin_sign_in(self) -> None:
        self.client.logout()
        for path in (ARTICLES, ITEMS, BATCHES, VESSELS, NOTES, MOVEMENTS):
            with self.subTest(path=path):
                done = self.client.get(path)
                self.assertEqual(done.status_code, 302)
                self.assertTrue(
                    done["Location"].startswith("/admin/login/"))

    def test_users_without_staff_status_are_kept_out(self) -> None:
        self.client.force_login(self.worker)
        for path in (ARTICLES, ITEMS, BATCHES, VESSELS, NOTES, MOVEMENTS):
            with self.subTest(path=path):
                done = self.client.get(path)
                self.assertIn(done.status_code, (302, 403))
                if done.status_code == 302:
                    self.assertTrue(
                        done["Location"].startswith("/admin/login/"))


class ListTests(AdminCase):

    def test_items_are_listed(self) -> None:
        self.stocked("CH-0012", "Zimtsäure")
        self.stocked("CH-0013", "Benzaldehyd")
        text = self.client.get(ITEMS).content.decode("utf-8")
        self.assertIn("CH-0012", text)
        self.assertIn("CH-0013", text)

    def test_search_items_by_article_number(self) -> None:
        self.stocked("CH-0012", "Zimtsäure")
        self.stocked("CH-0013", "Benzaldehyd")
        text = self.client.get(f"{ITEMS}?q=ch-0013").content.decode()
        self.assertIn("CH-0013", text)
        self.assertNotIn("CH-0012", text)

    def test_search_items_by_name(self) -> None:
        self.stocked("CH-0012", "Zimtsäure")
        self.stocked("CH-0013", "Benzaldehyd")
        text = self.client.get(f"{ITEMS}?q=benzald").content.decode()
        self.assertIn("CH-0013", text)
        self.assertNotIn("CH-0012", text)

    def test_search_items_do_not_match_old_substance_key(self) -> None:
        wanted = self.stocked("CH-0012", "Zimtsäure")
        other = self.stocked("CH-0013", "Benzaldehyd")
        text = self.client.get(f"{ITEMS}?q=cinnamic").content.decode()
        self.assertIn(f"{ITEMS}{wanted.pk}/change/", text)
        self.assertNotIn(f"{ITEMS}{other.pk}/change/", text)
        none = self.client.get(f"{ITEMS}?q=cinnamic-acid").content.decode()
        self.assertNotIn(f"{ITEMS}{wanted.pk}/change/", none)

    def test_search_vessels_by_the_substances_names_only(self) -> None:
        wanted = self.vessel("CH-0012", number="B-ONE")
        other = self.vessel("CH-0013", number="B-TWO")
        for query in ("cinnamic", "zimts"):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{VESSELS}?q={query}").content.decode()
                self.assertIn(f"{VESSELS}{wanted.pk}/change/", text)
                self.assertNotIn(f"{VESSELS}{other.pk}/change/", text)
        none = self.client.get(f"{VESSELS}?q=cinnamic-acid").content.decode()
        self.assertNotIn(f"{VESSELS}{wanted.pk}/change/", none)

    def test_search_batches_by_the_substances_names_only(self) -> None:
        wanted = self.batch("CH-0012", number="B-ONE")
        other = self.batch("CH-0013", number="B-TWO")
        for query in ("cinnamic", "zimts"):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{BATCHES}?q={query}").content.decode()
                self.assertIn(f"{BATCHES}{wanted.pk}/change/", text)
                self.assertNotIn(f"{BATCHES}{other.pk}/change/", text)
        none = self.client.get(f"{BATCHES}?q=cinnamic-acid").content.decode()
        self.assertNotIn(f"{BATCHES}{wanted.pk}/change/", none)

    def test_search_batches_by_number_and_supplier_batch(self) -> None:
        made = self.batch("CH-0012", number="KL0412")
        bought = self.batch("CH-0012", source="bought", supplier="sigma",
                            supplier_batch="MKCK1234")
        for query, want, other in (("kl04", made, bought),
                                   ("mkck", bought, made)):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{BATCHES}?q={query}").content.decode()
                self.assertIn(f"{BATCHES}{want.pk}/change/", text)
                self.assertNotIn(f"{BATCHES}{other.pk}/change/", text)

    def test_articles_are_listed_and_searched(self) -> None:
        wanted = self.stocked("CH-0012", "Zimtsäure").article
        other = self.stocked("CH-0013", "Benzaldehyd").article
        text = self.client.get(ARTICLES).content.decode()
        self.assertIn(f"{ARTICLES}{wanted.pk}/change/", text)
        self.assertIn(f"{ARTICLES}{other.pk}/change/", text)
        for query in ("ch-0012", "cinnamic", "zimts"):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{ARTICLES}?q={query}").content.decode()
                self.assertIn(f"{ARTICLES}{wanted.pk}/change/", text)
                self.assertNotIn(f"{ARTICLES}{other.pk}/change/", text)

    def test_movements_and_notes_are_listed(self) -> None:
        item = self.stocked()
        self.deliver(item, 2, number="LS-ADMIN-1")
        self.assertIn("LS-ADMIN-1",
                      self.client.get(NOTES).content.decode())
        done = self.client.get(MOVEMENTS)
        self.assertEqual(done.status_code, 200)
        self.assertIn("CH-0012", done.content.decode())


class HistoryTests(AdminCase):

    def test_the_change_history_of_an_item(self) -> None:
        item = self.stocked()
        done = self.client.get(f"{ITEMS}{item.pk}/history/")
        self.assertEqual(done.status_code, 200)
        self.assertIn("lab-worker-xy", done.content.decode("utf-8"))

    def test_the_change_history_of_a_vessel_and_a_batch(self) -> None:
        vessel = make_vessel(self.worker, article="CH-0012")
        for base, record in ((VESSELS, vessel), (BATCHES, vessel.batch)):
            with self.subTest(base=base):
                done = self.client.get(f"{base}{record.pk}/history/")
                self.assertEqual(done.status_code, 200)
                self.assertIn("lab-worker-xy", done.content.decode("utf-8"))

    def test_the_change_history_of_a_note(self) -> None:
        item = self.stocked()
        note = book_collected_note(
            self.worker, date=date(2026, 11, 4),
            lines=[delivery_line(item, 1)])
        done = self.client.get(f"{NOTES}{note.pk}/history/")
        self.assertEqual(done.status_code, 200)
        self.assertIn("lab-worker-xy", done.content.decode("utf-8"))


class ReadOnlyTests(AdminCase):

    def test_the_change_history_of_an_article(self) -> None:
        article = self.stocked().article
        done = self.client.get(f"{ARTICLES}{article.pk}/history/")
        self.assertEqual(done.status_code, 200)
        self.assertIn("lab-worker-xy", done.content.decode("utf-8"))

    def test_the_substance_of_an_article_is_read_only(self) -> None:
        article = self.stocked().article
        names = editable(self.client.get(
            f"{ARTICLES}{article.pk}/change/"))
        self.assertNotIn("substance", names)
        self.assertIn("category", names)

    def test_the_fixed_fields_of_an_item_are_read_only(self) -> None:
        item = self.stocked()
        names = editable(self.client.get(f"{ITEMS}{item.pk}/change/"))
        self.assertIn("note", names)
        for fixed in ("article", "size", "unit", "quantity"):
            with self.subTest(field=fixed):
                self.assertNotIn(fixed, names)

    def test_the_item_page_shows_its_fixed_fields(self) -> None:
        item = self.stocked("CH-0012")
        text = self.client.get(
            f"{ITEMS}{item.pk}/change/").content.decode("utf-8")
        self.assertIn("CH-0012", text)

    def test_the_fixed_fields_of_a_vessel_are_read_only(self) -> None:
        vessel = self.vessel("CH-0012", number="B-1")
        names = editable(self.client.get(f"{VESSELS}{vessel.pk}/change/"))
        self.assertLessEqual({"location", "note"}, names)
        for fixed in ("batch", "unit", "flask", "amount"):
            with self.subTest(field=fixed):
                self.assertNotIn(fixed, names)

    def test_the_fixed_fields_of_a_batch_are_read_only(self) -> None:
        task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        batch = self.batch("CH-0012", number="B-1",
                           task_step=task.steps.get())
        names = editable(self.client.get(f"{BATCHES}{batch.pk}/change/"))
        self.assertIn("number", names)
        for fixed in ("substance", "source", "task_step", "number_key"):
            with self.subTest(field=fixed):
                self.assertNotIn(fixed, names)

    def test_the_vessel_page_shows_its_fixed_fields(self) -> None:
        vessel = self.vessel("CH-0012", number="B-1", location="shelf")
        text = self.client.get(
            f"{VESSELS}{vessel.pk}/change/").content.decode("utf-8")
        self.assertIn("B-1", text)

    def test_a_note_keeps_its_date_kind_and_lines(self) -> None:
        item = self.stocked()
        note = self.deliver(item, 1, number="LS-1")
        done = self.client.get(f"{NOTES}{note.pk}/change/")
        self.assertEqual(done.status_code, 200)
        names = editable(done)
        self.assertIn("number", names)
        self.assertIn("recipient", names)
        self.assertNotIn("date", names)
        self.assertNotIn("historical", names)
        self.assertFalse([n for n in names if n.startswith("lines")], names)
        self.assertIn("CH-0012", done.content.decode("utf-8"))

    def test_a_movement_is_shown_and_not_editable(self) -> None:
        item = self.stocked()
        movement = item.movements.get()
        done = self.client.get(f"{MOVEMENTS}{movement.pk}/change/")
        self.assertEqual(done.status_code, 200)
        self.assertEqual(editable(done), set())

    def test_a_posted_change_of_a_movement_is_ignored(self) -> None:
        item = self.stocked()
        correct(self.worker, item, count=4, note="gezählt")
        movement = item.movements.get(kind="correction")
        self.client.post(f"{MOVEMENTS}{movement.pk}/change/", {
            "note": "geändert", "count": "99", "quantity_after": "99"})
        movement = Movement.objects.get(pk=movement.pk)
        self.assertEqual((movement.note, movement.count), ("gezählt", 4))
        self.assertEqual(Item.objects.get(pk=item.pk).quantity, 4)

    def test_a_posted_change_of_the_fixed_fields_is_ignored(self) -> None:
        item = self.stocked()
        other = self.stocked("CH-0013", "Benzaldehyd")
        self.client.post(f"{ITEMS}{item.pk}/change/", {
            "note": "Neu", "article": str(other.article.pk), "size": "99",
            "unit": "g", "quantity": "77"})
        item = Item.objects.get(pk=item.pk)
        self.assertEqual(
            (item.article.article_number, item.unit, item.quantity),
            ("CH-0012", "umol", 9))
        self.assertEqual(str(item.size), "10.000")


class DeletionTests(AdminCase):

    def test_an_article_with_items_stays(self) -> None:
        item = self.stocked()
        self.delete(ARTICLES, item.article)
        self.assertTrue(Article.objects.filter(
            pk=item.article.pk).exists())

    def test_an_article_without_items_is_deleted(self) -> None:
        article = make_article(make_substance("spare"), "SP-1")
        self.assertEqual(self.delete(ARTICLES, article), 302)
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())

    def test_the_bulk_action_does_not_delete_an_article_with_items(
            self) -> None:
        item = self.stocked()
        self.client.post(ARTICLES, {"action": "delete_selected",
                                    "_selected_action": [item.article.pk],
                                    "post": "yes"})
        self.assertTrue(Article.objects.filter(
            pk=item.article.pk).exists())

    def test_deleting_a_booked_item(self) -> None:
        """Scenario: Deleting a booked item."""
        item = self.stocked()
        self.deliver(item, 1)
        self.delete(ITEMS, item)
        self.assertTrue(Item.objects.filter(pk=item.pk).exists())
        self.assertEqual(item.movements.count(), 2)

    def test_an_item_with_a_correction_or_filling_stays(self) -> None:
        for number, action in enumerate((
                lambda item: correct(self.worker, item, count=3, note="x"),
                lambda item: fill(self.worker, item, count=1,
                                  amount=Decimal("1"),
                                  vessel=self.vessel(
                                      item.article_number, "mg",
                                      "50")))):
            with self.subTest(action=number):
                item = self.stocked(f"CH-1{number}")
                action(item)
                self.delete(ITEMS, item)
                self.assertTrue(Item.objects.filter(pk=item.pk).exists())

    def test_an_item_with_a_line_of_a_historical_note_stays(self) -> None:
        item = self.stocked()
        historical_note(
            self.worker, date=date(2025, 3, 12),
            lines=[historical_line(item, 1)])
        self.delete(ITEMS, item)
        self.assertTrue(Item.objects.filter(pk=item.pk).exists())

    def test_an_item_with_only_its_opening_count_is_deleted(self) -> None:
        item = self.stocked()
        other = self.stocked("CH-0013")
        self.assertEqual(self.delete(ITEMS, item), 302)
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())
        self.assertFalse(Movement.objects.filter(item_id=item.pk).exists())
        self.assertTrue(Item.objects.filter(pk=other.pk).exists())
        self.assertEqual(other.movements.count(), 1)

    def test_the_bulk_action_does_not_delete_a_booked_item(self) -> None:
        item = self.stocked()
        self.deliver(item, 1)
        self.client.post(ITEMS, {"action": "delete_selected",
                                 "_selected_action": [item.pk],
                                 "post": "yes"})
        self.assertTrue(Item.objects.filter(pk=item.pk).exists())

    def test_a_vessel_with_only_its_opening_is_deleted(self) -> None:
        vessel = self.vessel("CH-0012")
        self.assertEqual(self.delete(VESSELS, vessel), 302)
        self.assertFalse(Vessel.objects.filter(pk=vessel.pk).exists())
        self.assertFalse(
            VesselMovement.objects.filter(vessel_id=vessel.pk).exists())
        self.assertTrue(Batch.objects.filter(pk=vessel.batch_id).exists())

    def test_a_vessel_with_a_filling_stays(self) -> None:
        item = self.stocked()
        vessel = self.vessel("CH-0012", "mg", "50")
        fill(self.worker, item, count=1, vessel=vessel)
        self.delete(VESSELS, vessel)
        self.assertTrue(Vessel.objects.filter(pk=vessel.pk).exists())
        self.assertEqual(vessel.movements.count(), 2)

    def test_the_bulk_action_does_not_delete_a_used_vessel(self) -> None:
        item = self.stocked()
        vessel = self.vessel("CH-0012", "mg", "50")
        fill(self.worker, item, count=1, vessel=vessel)
        self.client.post(VESSELS, {"action": "delete_selected",
                                   "_selected_action": [vessel.pk],
                                   "post": "yes"})
        self.assertTrue(Vessel.objects.filter(pk=vessel.pk).exists())

    def test_a_batch_without_vessels_is_deleted(self) -> None:
        batch = self.batch("CH-0012")
        self.assertEqual(self.delete(BATCHES, batch), 302)
        self.assertFalse(Batch.objects.filter(pk=batch.pk).exists())

    def test_a_batch_with_a_vessel_stays(self) -> None:
        vessel = self.vessel("CH-0012")
        self.delete(BATCHES, vessel.batch)
        self.assertTrue(Batch.objects.filter(pk=vessel.batch_id).exists())

    def test_a_batch_a_step_made_stays(self) -> None:
        task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        batch = self.batch("CH-0012", task_step=task.steps.get())
        self.delete(BATCHES, batch)
        self.assertTrue(Batch.objects.filter(pk=batch.pk).exists())

    def test_the_bulk_action_does_not_delete_such_batches(self) -> None:
        task = make_task(self.kl, "CH-0012", steps=1, started=past(1))
        made = self.batch("CH-0012", task_step=task.steps.get())
        stored = self.vessel("CH-0012").batch
        self.client.post(BATCHES, {
            "action": "delete_selected",
            "_selected_action": [made.pk, stored.pk], "post": "yes"})
        self.assertEqual(Batch.objects.count(), 2)

    def test_a_delivery_note_is_never_deleted(self) -> None:
        item = self.stocked()
        note = self.deliver(item, 1)
        historical = historical_note(
            self.worker, date=date(2025, 3, 12),
            lines=[historical_line(item, 1)])
        for each in (note, historical):
            with self.subTest(historical=each.historical):
                self.assertNotEqual(self.delete(NOTES, each), 302)
                self.client.post(NOTES, {"action": "delete_selected",
                                         "_selected_action": [each.pk],
                                         "post": "yes"})
                self.assertTrue(
                    DeliveryNote.objects.filter(pk=each.pk).exists())

    def test_a_movement_is_never_deleted(self) -> None:
        item = self.stocked()
        self.deliver(item, 1)
        for movement in item.movements.all():
            with self.subTest(kind=movement.kind):
                self.assertIn(self.delete(MOVEMENTS, movement), (403, 404))
                self.client.post(MOVEMENTS, {
                    "action": "delete_selected",
                    "_selected_action": [movement.pk], "post": "yes"})
                self.assertTrue(
                    Movement.objects.filter(pk=movement.pk).exists())

    def test_a_vessel_movement_is_never_deleted(self) -> None:
        vessel = self.vessel("CH-0012")
        movement = vessel.movements.get()
        done = self.client.post(
            f"{ADMIN}vesselmovement/{movement.pk}/delete/", {"post": "yes"})
        self.assertIn(done.status_code, (403, 404))
        self.assertTrue(
            VesselMovement.objects.filter(pk=movement.pk).exists())


class ShareAdminTests(AdminCase):
    """Requirement: Inventory in the admin (an item's shares, and the
    deletion of a batch that a share, a line or a movement names)."""

    def setUp(self) -> None:
        super().setUp()
        from inventory.models import BatchStock
        self.stocks = BatchStock
        self.a = make_batch(self.worker, "CH-0012", number="KL0412")

    def with_opening_in(self, batch: Batch) -> Item:
        """An item whose one movement is an opening count of 2 in
        BATCH."""
        from inventory.bookings import create_item
        return create_item(
            self.worker, article=make_article(batch.substance), quantity=2,
            size=Decimal("77"), unit="mg", batch=batch)

    def test_the_shares_of_an_item_are_shown(self) -> None:
        item = self.stocked()
        set_shares(item, (self.a, 3), (None, 2))
        text = page(self.client.get(f"{ITEMS}{item.pk}/change/")).text()
        self.assertIn("KL0412", text)
        self.assertIn("unbekannt", text)
        self.assertEqual(count_after(text, "KL0412", ["unbekannt"]), 3)
        self.assertEqual(count_after(text, "unbekannt", ["KL0412"]), 2)

    def test_the_shares_of_an_item_are_read_only(self) -> None:
        item = self.stocked()
        set_shares(item, (self.a, 3), (None, 2))
        names = editable(self.client.get(f"{ITEMS}{item.pk}/change/"))
        self.assertEqual({n for n in names if n == "quantity"
                          or n.startswith(("stocks", "batch"))}, set())
        self.client.post(f"{ITEMS}{item.pk}/change/", {
            "note": "Neu", "stocks-TOTAL_FORMS": "1",
            "stocks-INITIAL_FORMS": "1", "stocks-0-quantity": "99",
            "stocks-0-id": str(self.stocks.objects.get(
                item=item, batch=self.a).pk)})
        self.assertEqual(shares(item), {self.a.pk: 3, None: 2})

    def test_a_batch_with_a_share_stays(self) -> None:
        item = self.stocked()
        self.stocks.objects.create(item=item, batch=self.a, quantity=0)
        self.delete(BATCHES, self.a)
        self.assertTrue(Batch.objects.filter(pk=self.a.pk).exists())

    def test_a_batch_a_line_names_stays(self) -> None:
        item = self.stocked()
        historical_note(
            self.worker, date=date(2025, 3, 12), lines=[(item, self.a, 1)])
        self.assertFalse(self.stocks.objects.filter(batch=self.a).exists())
        self.delete(BATCHES, self.a)
        self.assertTrue(Batch.objects.filter(pk=self.a.pk).exists())

    def test_a_batch_a_movement_names_stays(self) -> None:
        self.with_opening_in(self.a)
        self.stocks.objects.filter(batch=self.a).delete()
        self.delete(BATCHES, self.a)
        self.assertTrue(Batch.objects.filter(pk=self.a.pk).exists())

    def test_the_bulk_action_does_not_delete_a_batch_with_a_share(
            self) -> None:
        item = self.stocked()
        self.stocks.objects.create(item=item, batch=self.a, quantity=0)
        spare = make_batch(self.worker, "CH-0012", number="KL0413")
        self.client.post(BATCHES, {
            "action": "delete_selected",
            "_selected_action": [self.a.pk, spare.pk], "post": "yes"})
        self.assertTrue(Batch.objects.filter(pk=self.a.pk).exists())

    def test_a_batch_given_a_share_after_the_check_is_not_deleted(
            self) -> None:
        from django.contrib import admin
        from django.core.exceptions import PermissionDenied
        from django.test import RequestFactory
        request = RequestFactory().post("/")
        request.user = self.staff
        item = self.stocked()
        self.stocks.objects.create(item=item, batch=self.a, quantity=0)
        with self.assertRaises(PermissionDenied):
            admin.site._registry[Batch].delete_model(request, self.a)
        self.assertTrue(Batch.objects.filter(pk=self.a.pk).exists())

    def test_an_item_with_only_its_opening_is_deleted_with_its_shares(
            self) -> None:
        item = self.with_opening_in(self.a)
        self.assertTrue(self.stocks.objects.filter(item=item).exists())
        self.assertEqual(self.delete(ITEMS, item), 302)
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())
        self.assertFalse(self.stocks.objects.filter(item_id=item.pk).exists())
        self.assertTrue(Batch.objects.filter(pk=self.a.pk).exists())

    def test_a_batch_without_anything_is_still_deleted(self) -> None:
        self.assertEqual(self.delete(BATCHES, self.a), 302)
        self.assertFalse(Batch.objects.filter(pk=self.a.pk).exists())


class HistoryRestoreTests(AdminCase):
    """Old versions are shown, never restored."""

    def test_an_old_version_of_a_note_is_not_restored(self) -> None:
        from inventory.bookings import reverse_historical
        item = self.stocked()
        note = historical_note(
            self.worker, date=date(2025, 3, 12),
            lines=[historical_line(item, 4)])
        reverse_historical(self.worker, note, note="falsch")
        first = note.history.order_by("history_id").first()
        url = f"{NOTES}{note.pk}/history/{first.history_id}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        done = self.client.post(url, {"number": "", "recipient": "",
                                      "note": ""})
        self.assertEqual(done.status_code, 403)
        self.assertTrue(DeliveryNote.objects.get(pk=note.pk).reversed)

    def test_a_deleted_item_is_not_restored(self) -> None:
        item = self.stocked()
        record = item.history.order_by("history_id").first()
        self.assertIn(self.delete(ITEMS, item), (200, 302))
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())
        done = self.client.post(
            f"{ITEMS}{item.pk}/history/{record.history_id}/",
            {"note": ""})
        self.assertEqual(done.status_code, 403)
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())


class DeletionCheckTests(AdminCase):
    """The deletion itself checks that nothing but the opening was
    booked, whatever the page showed before."""

    def request(self):
        from django.test import RequestFactory
        request = RequestFactory().post("/")
        request.user = self.staff
        return request

    def test_an_item_booked_after_the_check_is_not_deleted(self) -> None:
        from django.contrib import admin
        from django.core.exceptions import PermissionDenied
        item = self.stocked()
        correct(self.worker, item, count=3, note="gezählt")
        with self.assertRaises(PermissionDenied):
            admin.site._registry[Item].delete_model(self.request(), item)
        self.assertTrue(Item.objects.filter(pk=item.pk).exists())
        self.assertEqual(Movement.objects.filter(item=item).count(), 2)

    def test_a_vessel_booked_after_the_check_is_not_deleted(self) -> None:
        from django.contrib import admin
        from django.core.exceptions import PermissionDenied
        from inventory.bookings import correct_vessel
        vessel = make_vessel(self.worker, article="CH-0012", unit="mg",
                             amount="50")
        spare = make_vessel(self.worker, article="CH-0012", unit="mg",
                            amount="5")
        correct_vessel(self.worker, vessel, amount=Decimal("40"),
                       note="gewogen")
        with self.assertRaises(PermissionDenied):
            admin.site._registry[Vessel].delete_queryset(
                self.request(), Vessel.objects.filter(pk__in=[vessel.pk,
                                                              spare.pk]))
        self.assertEqual(Vessel.objects.count(), 2)
        self.assertEqual(VesselMovement.objects.count(), 3)

    def test_a_batch_given_a_vessel_after_the_check_is_not_deleted(
            self) -> None:
        from django.contrib import admin
        from django.core.exceptions import PermissionDenied
        batch = make_batch(self.worker, "CH-0012")
        make_vessel(self.worker, batch, unit="mg", amount="5")
        with self.assertRaises(PermissionDenied):
            admin.site._registry[Batch].delete_model(self.request(), batch)
        self.assertTrue(Batch.objects.filter(pk=batch.pk).exists())


class RenameTests(AdminCase):
    """Design (Batch numbers regardless of case): the key follows the
    number whatever path changes it."""

    def post(self, batch: Batch, **over: str):
        data = {"number": batch.number, "journal_entry": "", "date": "",
                "note": "", "supplier": "", "supplier_article_number": "",
                "supplier_batch": "", "yield_amount": "",
                "yield_unit": ""}
        data.update(over)
        return self.client.post(f"{BATCHES}{batch.pk}/change/", data)

    def test_a_rename_frees_the_old_number_and_claims_the_new_key(
            self) -> None:
        batch = make_batch(self.worker, "CH-0012", number="KL1")
        done = self.post(batch, number="KL2")
        self.assertEqual(done.status_code, 302)
        batch = Batch.objects.get(pk=batch.pk)
        self.assertEqual((batch.number, batch.number_key), ("KL2", "kl2"))
        make_batch(self.worker, "CH-0012", number="kl1")
        other = make_batch(self.worker, "CH-0012", number="KL3")
        refused = self.post(other, number="kl2")
        self.assertEqual(refused.status_code, 200)
        self.assertEqual(Batch.objects.get(pk=other.pk).number, "KL3")

    def test_a_number_another_batch_has_is_an_error_at_the_number(
            self) -> None:
        make_batch(self.worker, "CH-0012", number="Straße")
        other = make_batch(self.worker, "CH-0012", number="KL3")
        done = self.post(other, number="STRASSE")
        self.assertEqual(done.status_code, 200)
        self.assertIn("number", done.context["adminform"].form.errors)
        self.assertEqual(Batch.objects.get(pk=other.pk).number, "KL3")
