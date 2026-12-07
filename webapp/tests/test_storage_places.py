"""Tests of storage places (end-product-inventory: Storage places, Items,
Item list, Delivery list, Item page, Inventory forms, Vessels, Bulk list,
Lists by substance, Live inventory lists; lab-registry: Registry pages,
Registry forms; web-app: Change history as a collapsible widget, Main lists;
lab-demo: Categories in both languages; database-diagram: Tables and
columns).
"""

import json
import re
import unittest
from datetime import UTC, datetime
from typing import Any
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.core.management.base import CommandError
from django.db import transaction
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import translation

from inventory.models import Batch, Item, Vessel
from orgsyndb_web import schema_diagram as sd
from vocabulary.models import ChemicalClass, Group, Project, Term

from . import (
    field_value,
    frozen,
    make_article,
    make_place,
    make_recipient,
    make_substance,
    make_task,
    make_user,
    page,
    table,
)
from . import navigation_support as ns
from .demo_support import DAY, lab_records, noon, run, seed_once
from .inventory_support import (
    HISTORICAL_NOTE,
    LIST,
    NEW_BATCH,
    NEW_ITEM,
    NEW_OPEN,
    TODAY,
    FormCase,
    InventoryCase,
    batch_data,
    batch_url,
    book_collected_note,
    delivery_line,
    fresh,
    item_data,
    item_url,
    note_url,
    vessel_url,
)
from .main_lists_support import filter_name
from .registry_support import term_url
from .test_inventory_categories import CHEMICALS, INTERMEDIATES
from .test_inventory_dialogs import HTMX
from .test_inventory_live_lists import LiveListAssertions, oob_entries
from .widget_support import history_entries, kv

VOCABULARY = "storage-places"
ADMIN_PLACES = "/lab/admin/inventory/storageplace/"
BULK = "/lab/inventory/end-products/bulk/"


def _place_model() -> type[Any]:
    from inventory.models import StoragePlace
    return StoragePlace


def _errors(**fields: Any) -> dict[str, list[str]]:
    """Return ``full_clean`` errors for an unsaved ``StoragePlace`` with
    FIELDS over a valid key and label."""
    place = _place_model()(**{"key": "place", "label": "Place", **fields})
    try:
        place.full_clean()
    except ValidationError as error:
        return error.message_dict
    return {}


def _select_options(root: Any, name: str) -> list[tuple[str, str]]:
    """Return ``(value, text)`` pairs for every option of select NAME."""
    select = root.find("select", name=name)
    assert select is not None, f"missing select {name}"
    return [(o.get("value"), o.text()) for o in select.find_all("option")]


class ModelTests(TestCase):
    """Tests of ``BaseTreeTerm``, ``TreeTerm``, ``StoragePlace``,
    ``Item.place`` and ``Vessel.location`` (task 1.1)."""

    def test_base_tree_term_and_tree_term_split(self) -> None:
        from orgsyndb_web.lock import LockedWrites
        from vocabulary.models import BaseTerm, BaseTreeTerm, TreeTerm, is_tree
        StoragePlace = _place_model()
        self.assertTrue(BaseTreeTerm._meta.abstract)
        self.assertTrue(issubclass(BaseTreeTerm, BaseTerm))
        self.assertFalse(issubclass(BaseTreeTerm, LockedWrites))
        self.assertTrue(issubclass(TreeTerm, Term))
        self.assertTrue(issubclass(TreeTerm, BaseTreeTerm))
        self.assertTrue(issubclass(TreeTerm, LockedWrites))
        for model in (ChemicalClass, Group, Project):
            with self.subTest(model=model.__name__):
                self.assertTrue(issubclass(model, TreeTerm))
                self.assertTrue(issubclass(model, Term))
                self.assertTrue(is_tree(model))
        self.assertTrue(issubclass(StoragePlace, BaseTreeTerm))
        self.assertFalse(issubclass(StoragePlace, Term))
        self.assertFalse(issubclass(StoragePlace, LockedWrites))
        self.assertTrue(is_tree(StoragePlace))
        self.assertEqual(StoragePlace._meta.db_table,
                         "inventory_storageplace")
        self.assertEqual(StoragePlace.MAX_DEPTH, 3)

    def test_path_in_both_languages_and_tree_order(self) -> None:
        from vocabulary.models import tree_order
        StoragePlace = _place_model()
        room = make_place("room-b", "Room B", label_de="Raum B")
        shelf = make_place("shelf-1", "Shelf 1", room, label_de="Regal 1")
        box = make_place("box-a", "Box A", shelf)
        other = make_place("room-a", "Room A", label_de="Raum A")
        self.assertEqual(
            [p.key for p, _ in tree_order(StoragePlace.objects.all())],
            ["room-a", "room-b", "shelf-1", "box-a"])
        with translation.override("de"):
            self.assertEqual(room.path, "Raum B")
            self.assertEqual(shelf.path, "Raum B \u203a Regal 1")
            self.assertEqual(box.path, "Raum B \u203a Regal 1 \u203a Box A")
            self.assertEqual(other.path, "Raum A")
        with translation.override("en"):
            self.assertEqual(room.path, "Room B")
            self.assertEqual(shelf.path, "Room B \u203a Shelf 1")
            self.assertEqual(box.path, "Room B \u203a Shelf 1 \u203a Box A")

    def test_depth_cycle_and_subtree_move_validation(self) -> None:
        StoragePlace = _place_model()
        level1 = make_place("cupboard", "Cupboard", label_de="Schrank")
        level2 = make_place("shelf", "Shelf", level1, label_de="Fach")
        level3 = make_place("box", "Box", level2, label_de="Box")
        self.assertEqual(_errors(parent=None), {})
        self.assertEqual(_errors(parent=level1), {})
        self.assertEqual(_errors(parent=level2), {})
        self.assertIn("parent", _errors(parent=level3))

        # Self, child and grandchild parents are refused.
        for candidate in (level1, level2, level3):
            with self.subTest(parent=candidate.key):
                level1.parent = candidate
                with self.assertRaises(ValidationError) as caught:
                    level1.full_clean()
                self.assertIn("parent", caught.exception.message_dict)
        level1.refresh_from_db()

        # Moving a subtree of height 2 under level 2 would reach depth 4.
        other_room = make_place("freezer", "Freezer",
                                label_de="Gefrierschrank")
        make_place("rack", "Rack", other_room, label_de="Gestell")
        other_room.parent = level2
        with self.assertRaises(ValidationError) as caught:
            other_room.full_clean()
        self.assertIn("parent", caught.exception.message_dict)

        # Moving a subtree of height 2 under level 1 stops at depth 3.
        other_room.parent = level1
        other_room.full_clean()
        other_room.save()
        rack = StoragePlace.objects.get(key="rack")
        with translation.override("de"):
            self.assertEqual(
                rack.path, "Schrank \u203a Gefrierschrank \u203a Gestell")

    def test_fks_protection_and_history(self) -> None:
        StoragePlace = _place_model()
        item_fields = {f.name for f in Item._meta.get_fields()}
        self.assertIn("place", item_fields)
        self.assertNotIn("compartment", item_fields)
        self.assertNotIn("box", item_fields)
        from django.db import models
        place_field = Item._meta.get_field("place")
        location_field = Vessel._meta.get_field("location")
        parent_field = StoragePlace._meta.get_field("parent")
        for field, target, rel in (
                (place_field, StoragePlace, "items"),
                (location_field, StoragePlace, "vessels"),
                (parent_field, StoragePlace, "children")):
            with self.subTest(field=field.name):
                self.assertIs(field.related_model, target)
                self.assertTrue(field.null)
                self.assertTrue(field.blank)
                self.assertIs(field.remote_field.on_delete, models.PROTECT)
                self.assertEqual(field.remote_field.related_name, rel)

        kl = make_user("kl", "KL")
        parent = make_place("cupboard", "Cupboard", label_de="Schrank")
        child = make_place("shelf", "Shelf", parent, label_de="Fach")
        item_place = make_place("tray", "Tray", parent)
        vessel_place = make_place("rack", "Rack", parent)
        sub = make_substance("cinnamic-acid", "Cinnamic acid")
        from . import make_item, make_vessel
        make_item(kl, "CH-0012", place=item_place)
        make_vessel(kl, substance=sub, location=vessel_place)

        for protected in (parent, item_place, vessel_place):
            with self.subTest(protected=protected.key):
                with self.assertRaises(ProtectedError), transaction.atomic():
                    protected.delete()
        child.delete()
        self.assertFalse(StoragePlace.objects.filter(key="shelf").exists())

        logged = StoragePlace(key="drawer", label="Drawer")
        logged._history_user = kl
        logged.save()
        logged.label_de = "Schublade"
        logged._history_user = kl
        logged.save()
        records = list(logged.history.order_by("history_id"))
        self.assertEqual([r.history_type for r in records], ["+", "~"])
        self.assertEqual(records[-1].label_de, "Schublade")
        self.assertEqual(records[-1].history_user, kl)


class LockTests(TransactionTestCase):
    """``StoragePlace`` writes take no snapshot lock; ``TreeTerm`` keeps
    both instance and bulk locks (task 1.1)."""

    def test_storage_place_unlocked_while_tree_term_keeps_both_locks(
            self) -> None:
        StoragePlace = _place_model()
        with mock.patch("orgsyndb_web.lock.hold") as hold:
            root = StoragePlace.objects.create(
                key="cupboard", label="Cupboard")
            child = StoragePlace.objects.create(
                key="shelf", label="Shelf", parent=root)
            child.label = "Updated"
            child.save()
            StoragePlace.objects.filter(pk=child.pk).update(label="Bulk")
            StoragePlace.objects.bulk_create([
                StoragePlace(key="drawer", label="Drawer")])
            drawer = StoragePlace.objects.get(key="drawer")
            drawer.label = "Updated drawer"
            StoragePlace.objects.bulk_update([drawer], ["label"])
            child.delete()
            StoragePlace.objects.filter(pk=drawer.pk).delete()
            root.delete()
        hold.assert_not_called()

        with self.subTest(write="create"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            group = Group.objects.create(key="acids", label="Acids")
            hold.assert_called()
        with self.subTest(write="save"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            group.label = "Carboxylic acids"
            group.save()
            hold.assert_called()
        with self.subTest(write="queryset.update"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            Group.objects.filter(pk=group.pk).update(label="Bulk")
            hold.assert_called()
        with self.subTest(write="bulk_create"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            Group.objects.bulk_create([Group(key="bases", label="Bases")])
            hold.assert_called()
        bases = Group.objects.get(key="bases")
        with self.subTest(write="bulk_update"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            bases.label = "Strong bases"
            Group.objects.bulk_update([bases], ["label"])
            hold.assert_called()
        with self.subTest(write="instance.delete"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            bases.delete()
            hold.assert_called()
        with self.subTest(write="queryset.delete"), \
                mock.patch("orgsyndb_web.lock.hold") as hold:
            Group.objects.filter(pk=group.pk).delete()
            hold.assert_called()


class RegistryPageAndFormTests(FormCase):
    """Tests of ``/lab/registry/storage-places/``, its term forms and its
    menu entry (tasks 1.2)."""

    def test_the_storage_places_page(self) -> None:
        """Scenario: The storage places' page."""
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf_b = make_place("shelf-b", "Shelf B", cupboard, label_de="Fach B")
        make_place("box-1", "Box 1", shelf_b, label_de="Box 1")
        shelf_a = make_place("shelf-a", "Shelf A", cupboard, label_de="Fach A")
        self.item("CH-0012", place=shelf_a)
        self.vessel("CH-0012", location=shelf_a)

        self.client.logout()
        root = page(self.client.get(term_url(VOCABULARY)))
        self.assertEqual(root.find("h1").text(), "Lagerorte")
        header, rows = table(root)
        self.assertEqual(header, [
            "Schl\u00fcssel", "Bezeichnung", "Bezeichnung deutsch",
            "Oberbegriff", "Verwendet"])
        self.assertEqual([r["Schl\u00fcssel"].text() for r in rows],
                         ["cupboard", "shelf-a", "shelf-b", "box-1"])
        self.assertEqual(
            [(r["Oberbegriff"].text(), r["Verwendet"].text()) for r in rows],
            [("", "0"), ("Schrank", "2"), ("Schrank", "0"), ("Fach B", "0")])
        self.assertFalse([a for a in root.find_all("a")
                          if a.text() == "Neuer Begriff"])

        self.client.force_login(self.kl)
        signed = page(self.client.get(term_url(VOCABULARY)))
        new_links = [a for a in signed.find_all("a")
                     if a.text() == "Neuer Begriff"]
        self.assertEqual([a.get("href") for a in new_links],
                         [term_url(VOCABULARY, "new")])
        _, signed_rows = table(signed)
        for row in signed_rows:
            key = row["Schl\u00fcssel"].text()
            self.assertEqual(
                [a.get("href") for a in row["Schl\u00fcssel"].find_all("a")],
                [term_url(VOCABULARY, key, "edit")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(term_url(VOCABULARY)))
        self.assertEqual(en_root.find("h1").text(), "Storage places")
        en_header, en_rows = table(en_root)
        self.assertEqual(en_header, [
            "Key", "Label", "German label", "Parent", "In use"])
        self.assertEqual([r["Parent"].text() for r in en_rows],
                         ["", "Cupboard", "Cupboard", "Shelf B"])
        self.assertTrue([a for a in en_root.find_all("a")
                         if a.text() == "New term"])

    def test_term_forms_enforce_depth_and_subtree_moves(self) -> None:
        StoragePlace = _place_model()
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf = make_place("shelf", "Shelf", cupboard, label_de="Fach")
        box = make_place("box", "Box", shelf, label_de="Box")
        rack = make_place("rack", "Rack", label_de="Regal")
        make_place("tier", "Tier", rack, label_de="Ebene")

        new_root = page(self.client.get(term_url(VOCABULARY, "new")))
        offered_parents = {v for v, _ in _select_options(new_root, "parent")}
        self.assertIn(shelf.key, offered_parents)
        self.assertNotIn(box.key, offered_parents)
        parent_texts = [t for _, t in _select_options(new_root, "parent")]
        self.assertIn("Schrank", parent_texts)
        self.assertIn("Schrank \u203a Fach", parent_texts)
        self.assertNotIn("Schrank \u203a Fach \u203a Box", parent_texts)

        bad_depth = self.client.post(term_url(VOCABULARY, "new"), {
            "key": "too-deep", "label": "Too deep", "label_de": "",
            "parent": box.key})
        self.assertEqual(bad_depth.status_code, 200)
        self.assertFalse(StoragePlace.objects.filter(key="too-deep").exists())

        done = self.client.post(term_url(VOCABULARY, "new"), {
            "key": "box-2", "label": "Box 2", "label_de": "Box 2",
            "parent": shelf.key})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(StoragePlace.objects.get(key="box-2").parent, shelf)

        # Moving a 2-level subtree (rack -> tier) under a level-2 shelf
        # would push tier to depth 4 and must be refused at parent.
        too_deep_move = self.client.post(
            term_url(VOCABULARY, "rack", "edit"),
            {"label": "Rack", "label_de": "Regal", "parent": shelf.key})
        self.assertEqual(too_deep_move.status_code, 200)
        self.assertIsNone(fresh(rack).parent)

        # Moving it under a level-1 cupboard keeps tier at depth 3.
        ok_move = self.client.post(
            term_url(VOCABULARY, "rack", "edit"),
            {"label": "Rack", "label_de": "Regal",
             "parent": cupboard.key})
        self.assertEqual(ok_move.status_code, 302)
        self.assertEqual(fresh(rack).parent, cupboard)

    def test_term_dialog_save_and_stammdaten_menu(self) -> None:
        StoragePlace = _place_model()
        done = self.client.post(
            term_url(VOCABULARY, "new"),
            {"key": "freezer", "label": "Freezer",
             "label_de": "Gefrierschrank", "parent": ""},
            **HTMX)
        self.assertEqual(done.status_code, 204)
        saved = json.loads(done["HX-Trigger"])["lab-saved"]
        self.assertEqual(saved["storageplace"],
                         StoragePlace.objects.get(key="freezer").pk)

        for language, group_name in (("de", "Stammdaten"),
                                     ("en", "Master data")):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            root = page(self.client.get(term_url(VOCABULARY)))
            groups = dict(ns.shown(root))
            entries = [href for href, _ in groups[group_name]]
            self.assertIn(term_url(VOCABULARY), entries)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        self.assertEqual(
            ns.marks(self.client.get(term_url(VOCABULARY))),
            {term_url(VOCABULARY): "page"})
        for sub in (term_url(VOCABULARY, "new"),
                    term_url(VOCABULARY, "freezer", "edit")):
            with self.subTest(path=sub):
                self.assertEqual(
                    ns.marks(self.client.get(sub)),
                    {term_url(VOCABULARY): "true"})


class AdminTests(InventoryCase):
    """Tests of ``StoragePlace`` in the admin (tasks 1.1, 1.2)."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        self.client.force_login(self.staff)

    def test_admin_search_readonly_key_history_and_protection(self) -> None:
        StoragePlace = _place_model()
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf = make_place("shelf", "Upper shelf", cupboard,
                           label_de="Oberes Fach")
        unused = make_place("unused", "Unused")
        self.item("CH-0012", place=shelf)

        for query in ("upper", "oberes", "cupboard"):
            with self.subTest(query=query):
                text = self.client.get(
                    f"{ADMIN_PLACES}?q={query}").content.decode("utf-8")
                self.assertIn("cupboard" if query == "cupboard" else "shelf",
                              text)
                self.assertNotIn("unused", text)

        change = page(self.client.get(f"{ADMIN_PLACES}{shelf.pk}/change/"))
        editable = {e.get("name") for e in change.find_all(
            ("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in (
                "submit", "hidden", "button")}
        self.assertIn("label", editable)
        self.assertIn("parent", editable)
        self.assertNotIn("key", editable)
        self.assertEqual(
            self.client.get(
                f"{ADMIN_PLACES}{shelf.pk}/history/").status_code, 200)

        for protected in (cupboard, shelf):
            with self.subTest(protected=protected.key):
                done = self.client.post(
                    f"{ADMIN_PLACES}{protected.pk}/delete/", {"post": "yes"})
                self.assertEqual(done.status_code, 200)
                self.assertTrue(
                    StoragePlace.objects.filter(pk=protected.pk).exists())

        deleted = self.client.post(f"{ADMIN_PLACES}{unused.pk}/delete/",
                                   {"post": "yes"})
        self.assertEqual(deleted.status_code, 302)
        self.assertFalse(StoragePlace.objects.filter(key="unused").exists())

    def test_vessel_changelist_and_change_forms_show_places_by_path(
            self) -> None:
        room = make_place("room-a", "Room A", label_de="Raum A")
        shelf = make_place("shelf-1", "Shelf 1", room, label_de="Fach 1")
        item = self.item("CH-0012", place=shelf)
        vessel = self.vessel("CH-0012", location=shelf, number="KL01")

        with self.subTest(view="vessel_changelist"):
            changelist = page(self.client.get("/lab/admin/inventory/vessel/"))
            results = changelist.find(id="result_list")
            self.assertIsNotNone(results)
            _, rows = table(results.parent)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["Ort"].text(), "Raum A \u203a Fach 1")
            self.assertNotIn("shelf-1", rows[0]["Ort"].text())

        expected = {
            str(room.pk): "Raum A",
            str(shelf.pk): "Raum A \u203a Fach 1",
        }
        with self.subTest(view="item_change_form"):
            item_form = page(self.client.get(
                f"/lab/admin/inventory/item/{item.pk}/change/"))
            self.assertEqual(
                {v: t for v, t in _select_options(item_form, "place") if v},
                expected)
        with self.subTest(view="vessel_change_form"):
            vessel_form = page(self.client.get(
                f"/lab/admin/inventory/vessel/{vessel.pk}/change/"))
            self.assertEqual(
                {v: t for v, t in _select_options(vessel_form, "location")
                 if v},
                expected)


class FormPickerTests(FormCase):
    """Tests of path-labelled storage pickers across inventory forms and
    delivery pages (tasks 1.3, 2.2)."""

    def make_tree(self) -> tuple[Any, Any, Any]:
        room = make_place("room-a", "Room A", label_de="Raum A")
        shelf = make_place("shelf-1", "Shelf 1", room, label_de="Fach 1")
        box = make_place("box-a", "Box A", shelf)
        return room, shelf, box

    def assert_place_picker(self, url: str, field: str,
                            expected_value: str = "") -> None:
        root = page(self.client.get(url))
        select = root.find("select", name=field)
        self.assertIsNotNone(select, f"missing select {field} on {url}")
        self.assertIn("searchable-choice",
                      (select.get("data-controller") or "").split())
        self.assertIsNone(root.find("datalist", id="compartments"))
        self.assertIsNone(root.find("datalist", id="boxes"))
        self.assertIsNone(root.find("datalist", id="vessel-locations"))
        self.assertEqual(field_value(root, field), expected_value)
        with translation.override("de"):
            want_de = [
                ("", "\u2013"),
                ("room-a", "Raum A"),
                ("shelf-1", "Raum A \u203a Fach 1"),
                ("box-a", "Raum A \u203a Fach 1 \u203a Box A"),
            ]
        self.assertEqual(_select_options(root, field), want_de)

    def test_item_new_and_edit_forms_offer_and_save_place_keys(self) -> None:
        make_article(self.cinnamic, "CH-0012")
        _room, shelf, box = self.make_tree()
        self.assert_place_picker(NEW_ITEM, "place")
        bad = self.client.post(NEW_ITEM, item_data(place="no-such-place"))
        self.refused(bad, "place")
        self.assertFalse(Item.objects.exists())

        done = self.client.post(NEW_ITEM, item_data(place="shelf-1"))
        self.assertEqual(done.status_code, 302)
        item = Item.objects.get()
        self.assertEqual(item.place, shelf)

        self.assert_place_picker(item_url(item, "edit"), "place", "shelf-1")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(item_url(item, "edit")))
        self.assertEqual(_select_options(en_root, "place"), [
            ("", "\u2013"),
            ("room-a", "Room A"),
            ("shelf-1", "Room A \u203a Shelf 1"),
            ("box-a", "Room A \u203a Shelf 1 \u203a Box A"),
        ])

        bad_edit = self.client.post(item_url(item, "edit"), {
            "place": "unknown", "status": "active", "note": ""})
        self.refused(bad_edit, "place")
        self.assertEqual(fresh(item).place, shelf)

        ok_edit = self.client.post(item_url(item, "edit"), {
            "place": "box-a", "status": "active", "note": ""})
        self.assertEqual(ok_edit.status_code, 302)
        self.assertEqual(fresh(item).place, box)

        clear = self.client.post(item_url(item, "edit"), {
            "place": "", "status": "active", "note": ""})
        self.assertEqual(clear.status_code, 302)
        self.assertIsNone(fresh(item).place)

    def test_batch_and_vessel_forms_offer_and_save_location_keys(self) -> None:
        _room, shelf, box = self.make_tree()
        task = make_task(self.kl, self.cinnamic, steps=1, started=TODAY)
        step = task.steps.get()
        for url in (NEW_BATCH, f"{NEW_BATCH}?step={step.pk}"):
            with self.subTest(url=url):
                self.assert_place_picker(url, "location")

        bad_batch = self.client.post(NEW_BATCH, batch_data(location="bogus"))
        self.refused(bad_batch, "location")
        self.assertFalse(Batch.objects.exists())

        self.client.post(NEW_BATCH, batch_data(
            number="KL01", amount="5", location="shelf-1"))
        vessel = Vessel.objects.get()
        self.assertEqual(vessel.location, shelf)

        self.assert_place_picker(
            batch_url(vessel.batch, "vessels/new"), "location")
        self.assert_place_picker(
            vessel_url(vessel, "edit"), "location", "shelf-1")
        self.assert_place_picker(vessel_url(vessel, "transfer"), "location")

        bad_edit = self.client.post(vessel_url(vessel, "edit"), {
            "number": vessel.batch.number, "location": "bogus", "note": ""})
        self.refused(bad_edit, "location")
        self.assertEqual(fresh(vessel).location, shelf)

        self.client.post(vessel_url(vessel, "edit"), {
            "number": vessel.batch.number, "location": "box-a", "note": ""})
        self.assertEqual(fresh(vessel).location, box)

        self.client.post(vessel_url(vessel, "transfer"), {
            "amount": "1", "target": "", "location": "room-a",
            "date": TODAY.isoformat(), "note": ""})
        dest = Vessel.objects.order_by("pk").last()
        self.assertEqual(dest.location.key, "room-a")

    def test_delivery_forms_show_the_path_in_an_item_choice(self) -> None:
        _room, shelf, _box = self.make_tree()
        item = self.item("CH-0012", place=shelf, quantity=10)
        for url in (NEW_OPEN, HISTORICAL_NOTE):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                labels = [o.text() for o in
                          root.find("select", name="item_0").find_all("option")
                          if o.get("value") == str(item.pk)]
                self.assertEqual(len(labels), 1)
                self.assertIn("Raum A \u203a Fach 1", labels[0])

    def test_a_collected_note_shows_an_items_path(self) -> None:
        _room, shelf, _box = self.make_tree()
        production = make_recipient("production", "Production",
                                    label_de="Produktion")
        item = self.item("CH-0012", place=shelf, quantity=10)
        note = book_collected_note(
            self.kl, date=TODAY, recipient=production, number="LS-1",
            lines=[delivery_line(item, 2)])
        note_root = page(self.client.get(note_url(note)))
        header, rows = table(note_root)
        self.assertIn("Lagerort", header)
        self.assertEqual(rows[0]["Lagerort"].text(), "Raum A \u203a Fach 1")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_note = page(self.client.get(note_url(note)))
        en_header, en_rows = table(en_note)
        self.assertIn("Storage place", en_header)
        self.assertEqual(en_rows[0]["Storage place"].text(),
                         "Room A \u203a Shelf 1")


class ItemListAndDetailsTests(InventoryCase):
    """Storage columns and filters on the item list and paths in details."""

    def test_multiple_locations_split_the_columns_and_link_the_filters(
            self) -> None:
        c2 = make_place("c2", "Schrank 10")
        c2_shelf = make_place("c2-1", "Fach 1", c2)
        c1 = make_place("c1", "Schrank 2")
        c1_shelf = make_place("c1-2", "Fach 2", c1)
        box = make_place("c1-2-7", "Box 7", c1_shelf)
        self.item("A-1", place=box)
        self.item("A-2", place=c1)
        self.item("A-3", place=c2_shelf)
        self.item("A-4")

        root = page(self.client.get(LIST))
        header, rows = table(root)
        self.assertEqual(header[8:10], ["Lagerort", "Fach / Box"])
        for name, label in (("location", "Lagerort"), ("place", "Fach / Box")):
            self.assertEqual(filter_name(root.find("select", name=name)),
                             label)
        for row, (location, subpath, full_path) in zip(rows, (
                ("Schrank 2", "Fach 2 › Box 7", "Schrank 2 › Fach 2 › Box 7"),
                ("Schrank 2", "", "Schrank 2"),
                ("Schrank 10", "Fach 1", "Schrank 10 › Fach 1"),
                ("", "", None)), strict=True):
            with self.subTest(article=row["Artikelnr."].text()):
                self.assertEqual(row["Lagerort"].text(), location)
                self.assertEqual(row["Fach / Box"].text(), subpath)
                if full_path:
                    self.assertEqual(row["Fach / Box"].get("title"), full_path)
                if location:
                    self.assertEqual(row["Lagerort"].get("title"), location)
        locations = [("", "Alle"), ("c1", "Schrank 2"), ("c2", "Schrank 10")]
        self.assertEqual(_select_options(root, "location"), locations)
        self.assertEqual(_select_options(root, "place"), [
            ("", "Alle"), ("c1-2", "Schrank 2 › Fach 2"),
            ("c1-2-7", "Schrank 2 › Fach 2 › Box 7"),
            ("c2-1", "Schrank 10 › Fach 1"),
        ])
        place_only = page(self.client.get(LIST, {"place": c1_shelf.key}))
        self.assertEqual(table(place_only)[0], header)

        for place, expected in (("", ["A-1", "A-2"]),
                                ("c1", ["A-1", "A-2"]),
                                ("c1-2", ["A-1"]), ("c1-2-7", ["A-1"])):
            with self.subTest(place=place):
                filtered = page(self.client.get(
                    LIST, {"location": "c1", "place": place}))
                filtered_header, filtered_rows = table(filtered)
                self.assertEqual(filtered_header, header)
                self.assertEqual(
                    [r["Artikelnr."].text() for r in filtered_rows], expected)
                self.assertEqual(field_value(filtered, "location"), "c1")
                self.assertEqual(field_value(filtered, "place"), place)
                self.assertEqual(_select_options(filtered, "location"),
                                 locations)
                places = _select_options(filtered, "place")
                self.assertEqual([option for option in places
                                  if option[0] != "c1"],
                                 [("", "Alle"), ("c1-2", "Fach 2"),
                                  ("c1-2-7", "Fach 2 › Box 7")])
                self.assertEqual(any(key == "c1" for key, _ in places),
                                 place == "c1")

    def test_a_non_root_or_unknown_location_lists_nothing(self) -> None:
        cupboard = make_place("c1", "Schrank 1")
        shelf = make_place("c1-2", "Fach 2", cupboard)
        box = make_place("c1-2-7", "Box 7", shelf)
        self.item("A-1", place=box)
        for location, label in ((box.key, "Schrank 1 › Fach 2 › Box 7"),
                                ("no-such-location", "no-such-location")):
            with self.subTest(location=location):
                root = page(self.client.get(
                    LIST, {"location": location, "place": box.key}))
                header, rows = table(root)
                self.assertEqual(header[8:10], ["Lagerort", "Fach / Box"])
                self.assertEqual(rows, [])
                self.assertEqual(field_value(root, "location"), location)
                self.assertEqual(field_value(root, "place"), box.key)
                self.assertIn((location, label),
                              _select_options(root, "location"))

    def test_offered_places_unknown_and_in_force(self) -> None:
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf = make_place("shelf", "Shelf", cupboard, label_de="Fach")
        box = make_place("box", "Box", shelf, label_de="Box")
        unused = make_place("unused", "Unused", label_de="Ungenutzt")
        other = make_place("freezer", "Freezer", label_de="Gefrierschrank")
        self.item("A-1", category="acids", place=box)
        self.item("A-2", category="esters", place=other)

        root = page(self.client.get(LIST))
        self.assertEqual(_select_options(root, "location"), [
            ("", "Alle"), ("freezer", "Gefrierschrank"),
            ("cupboard", "Schrank"),
        ])
        self.assertEqual(_select_options(root, "place"), [
            ("", "Alle"),
            ("shelf", "Schrank \u203a Fach"),
            ("box", "Schrank \u203a Fach \u203a Box"),
        ])

        # Restrict the choices to the acid item's location and sub-places,
        # while keeping the active filter value available.
        filtered = page(self.client.get(
            f"{LIST}?category=acids&place={unused.key}"))
        self.assertEqual(_select_options(filtered, "location"), [
            ("", "Alle"), ("cupboard", "Schrank"),
        ])
        self.assertCountEqual(_select_options(filtered, "place"), [
            ("", "Alle"),
            ("shelf", "Schrank \u203a Fach"),
            ("box", "Schrank \u203a Fach \u203a Box"),
            ("unused", "Ungenutzt"),
        ])
        active = page(self.client.get(
            LIST, {"category": "acids", "location": "freezer"}))
        self.assertCountEqual(_select_options(active, "location"), [
            ("", "Alle"), ("cupboard", "Schrank"),
            ("freezer", "Gefrierschrank"),
        ])
        self.assertEqual(field_value(active, "location"), "freezer")
        self.assertEqual(table(active)[1], [])

        unknown = page(self.client.get(f"{LIST}?place=no-such-place"))
        _, empty_rows = table(unknown)
        self.assertEqual(empty_rows, [])
        self.assertIn(("no-such-place", "no-such-place"),
                      _select_options(unknown, "place"))

    def test_natural_order_of_storage_places(self) -> None:
        """Scenario: Natural order of storage places."""
        cupboard = make_place("cupboard-1", "Cupboard 1", label_de="Schrank 1")
        shelf = make_place("shelf-1", "Shelf 1", cupboard, label_de="Fach 1")
        box1 = make_place("box-1", "Box 1", shelf, label_de="Box 1")
        box16 = make_place("box-16", "Box 16", shelf, label_de="Box 16")
        box2 = make_place("box-2", "Box 2", shelf, label_de="Box 2")
        self.item("CH-0001", place=box1)
        self.item("CH-0002", place=box16)
        self.item("CH-0003", place=box2)

        _, vocab_rows = table(page(self.client.get(
            "/lab/registry/storage-places/")))
        self.assertEqual(
            [row["Schlüssel"].text() for row in vocab_rows],
            ["cupboard-1", "shelf-1", "box-1", "box-2", "box-16"],
        )

        filter_opts = _select_options(page(self.client.get(LIST)), "place")
        self.assertEqual(
            [key for key, _ in filter_opts],
            ["", "shelf-1", "box-1", "box-2", "box-16"],
        )

        self.client.force_login(self.kl)
        form_opts = _select_options(page(self.client.get(NEW_ITEM)), "place")
        self.assertEqual(
            [key for key, _ in form_opts],
            ["", "cupboard-1", "shelf-1", "box-1", "box-2", "box-16"],
        )

    def test_nul_place_or_location_answers_empty_list_and_offers_value(
            self) -> None:
        place = make_place("shelf-1", "Shelf 1", label_de="Fach 1")
        self.item("CH-0012", place=place)
        self.vessel("CH-0012", location=place, number="B-1")
        self.vessel("acetophenone", location=place, number="I-1")
        self.vessel("benzaldehyde", source="bought", supplier="sigma",
                    location=place)
        for url, param in ((LIST, "place"), (LIST, "location"),
                           (BULK, "location"),
                           (INTERMEDIATES, "location"),
                           (CHEMICALS, "location")):
            with self.subTest(url=url, param=param):
                res = self.client.get(f"{url}?{param}=a%00b")
                self.assertEqual(res.status_code, 200)
                root = page(res)
                _, rows = table(root)
                self.assertEqual(rows, [])
                self.assertIn(("a\x00b", "a\x00b"),
                              _select_options(root, param))

    def test_filters_keep_an_active_child_without_matching_records(
            self) -> None:
        a = make_place("a", "A")
        make_place("z", "Z", a)
        b = make_place("b", "B")
        self.item("CH-0012", place=b)
        self.vessel("CH-0012", location=b, number="B-1")
        self.vessel("acetophenone", location=b, number="I-1")
        self.vessel("benzaldehyde", source="bought", supplier="sigma",
                    location=b)
        item_list = page(self.client.get(f"{LIST}?place=z"))
        self.assertEqual(table(item_list)[1], [])
        self.assertEqual(field_value(item_list, "place"), "z")
        for url in (BULK, INTERMEDIATES, CHEMICALS):
            with self.subTest(url=url):
                root = page(self.client.get(f"{url}?location=z"))
                self.assertEqual(_select_options(root, "location"), [
                    ("", "Alle"),
                    ("z", "A \u203a Z"),
                    ("b", "B"),
                ])

    def test_item_page_and_details_show_path_or_missing(self) -> None:
        room = make_place("room-a", "Room A", label_de="Raum A")
        shelf = make_place("shelf-1", "Shelf 1", room, label_de="Fach 1")
        placed = self.item("CH-0012", place=shelf)
        unplaced = self.item("CH-0013", place=None)

        p_root = page(self.client.get(item_url(placed)))
        self.assertEqual(kv(p_root)["Lagerort"].text(),
                         "Raum A \u203a Fach 1")
        u_root = page(self.client.get(item_url(unplaced)))
        self.assertEqual(kv(u_root)["Lagerort"].text(), "\u2013")

        pane = page(self.client.get(f"{LIST}?selected={placed.pk}")).find(
            id="item-detail")
        self.assertIn("Raum A \u203a Fach 1", pane.text())
        u_pane = page(self.client.get(f"{LIST}?selected={unplaced.pk}")).find(
            id="item-detail")
        self.assertIn("nicht hinterlegt", u_pane.text())

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_page = page(self.client.get(item_url(unplaced)))
        self.assertEqual(kv(en_page)["Storage place"].text(), "\u2013")
        en_pane = page(self.client.get(f"{LIST}?selected={unplaced.pk}")).find(
            id="item-detail")
        self.assertIn("not recorded", en_pane.text())


class VesselListsAndDetailsTests(InventoryCase):
    """Tests of `location` descendant filters, offered places per list and
    `LocationSummary` across bulk and substance lists (task 2.4)."""

    def test_bulk_list_descendants_offered_unknown_and_distinct_places(
            self) -> None:
        room = make_place("room-a", "Room A", label_de="Raum A")
        shelf = make_place("shelf-1", "Shelf 1", room, label_de="Fach 1")
        dup_a = make_place("dup-1", "Dup", room)
        dup_b = make_place("dup-2", "Dup", room)
        unused = make_place("unused", "Unused", label_de="Ungenutzt")
        make_place("elsewhere", "Elsewhere", label_de="Anderswo")
        self.item("CH-0012")
        self.vessel("CH-0012", "mg", "40", location=shelf, number="B-1")
        self.vessel("CH-0012", "mg", "10", location=dup_a, number="B-2")
        self.vessel("CH-0012", "mg", "20", location=dup_b, number="B-3")

        _, rows = table(page(self.client.get(f"{BULK}?location=room-a")))
        self.assertEqual(len(rows), 3)
        _, rows = table(page(self.client.get(f"{BULK}?location=shelf-1")))
        self.assertEqual(len(rows), 1)

        root = page(self.client.get(BULK))
        self.assertEqual(_select_options(root, "location"), [
            ("", "Alle"),
            ("room-a", "Raum A"),
            ("dup-1", "Raum A \u203a Dup"),
            ("dup-2", "Raum A \u203a Dup"),
            ("shelf-1", "Raum A \u203a Fach 1"),
        ])

        in_force = page(self.client.get(f"{BULK}?location={unused.key}"))
        self.assertIn((unused.key, "Ungenutzt"),
                      _select_options(in_force, "location"))

        unknown = page(self.client.get(f"{BULK}?location=ghost"))
        _, empty_rows = table(unknown)
        self.assertEqual(empty_rows, [])
        self.assertIn(("ghost", "ghost"), _select_options(unknown, "location"))


    def test_substance_lists_offer_only_that_lists_places_and_filter_tree(
            self) -> None:
        freezer = make_place("freezer", "Freezer", label_de="Gefrierschrank")
        rack = make_place("rack", "Rack", freezer, label_de="Gestell")
        box = make_place("box", "Box", rack)
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        self.vessel("acetophenone", "mg", "50", location=box, number="B-I")
        self.vessel("CH-0012", "mg", "50", location=cupboard,
                    source="bought")

        int_root = page(self.client.get(INTERMEDIATES))
        self.assertEqual(_select_options(int_root, "location"), [
            ("", "Alle"),
            ("freezer", "Gefrierschrank"),
            ("rack", "Gefrierschrank \u203a Gestell"),
            ("box", "Gefrierschrank \u203a Gestell \u203a Box"),
        ])

        chem_root = page(self.client.get(CHEMICALS))
        self.assertEqual(_select_options(chem_root, "location"), [
            ("", "Alle"),
            ("cupboard", "Schrank"),
        ])

        _, filtered = table(page(self.client.get(
            f"{INTERMEDIATES}?location=freezer")))
        self.assertEqual(len(filtered), 1)
        self.assertIn("Gefrierschrank \u203a Gestell \u203a Box",
                      filtered[0]["Ort"].text())

        unknown = page(self.client.get(f"{CHEMICALS}?location=missing"))
        _, empty_rows = table(unknown)
        self.assertEqual(empty_rows, [])
        self.assertIn(("missing", "missing"),
                      _select_options(unknown, "location"))

        # Vessel and batch pages show current path.
        vessel = Vessel.objects.get(batch__number="B-I")
        v_page = page(self.client.get(vessel_url(vessel)))
        self.assertEqual(kv(v_page)["Ort"].text(),
                         "Gefrierschrank \u203a Gestell \u203a Box")

    def test_substance_lists_narrow_location_choices_by_other_filters(
            self) -> None:
        room_a = make_place("room-a", "Room A", label_de="Raum A")
        place_a = make_place("place-a", "Place A", room_a, label_de="Ort A")
        place_b = make_place("place-b", "Place B", label_de="Ort B")
        self.vessel("acetophenone", "mg", "50", location=place_a,
                    number="INT-A")
        self.vessel("benzaldehyde", "mg", "50", location=place_b,
                    number="INT-B")
        self.vessel("acetone", "mg", "50", source="bought", supplier="sigma",
                    location=place_a, supplier_batch="SUP-A")
        self.vessel("toluene", "mg", "50", source="bought", supplier="tci",
                    location=place_b, supplier_batch="SUP-B")

        expected = [
            ("", "Alle"),
            ("room-a", "Raum A"),
            ("place-a", "Raum A \u203a Ort A"),
        ]
        for url in (f"{INTERMEDIATES}?q=INT-A",
                    f"{CHEMICALS}?supplier=sigma",
                    f"{CHEMICALS}?q=SUP-A"):
            with self.subTest(url=url):
                root = page(self.client.get(url))
                self.assertEqual(_select_options(root, "location"), expected)

    def test_location_summary_uses_main_list_text_order_for_digits(
            self) -> None:
        rack_10 = make_place("rack-10", "Rack 10")
        rack_2 = make_place("rack-2", "Rack \u0662")
        self.vessel("acetophenone", "mg", "10", location=rack_10,
                    number="I-1")
        self.vessel("acetophenone", "mg", "10", location=rack_2,
                    number="I-2")
        self.vessel("benzaldehyde", "mg", "10", source="bought",
                    supplier="sigma", location=rack_10)
        self.vessel("benzaldehyde", "mg", "10", source="bought",
                    supplier="tci", location=rack_2)
        for url in (INTERMEDIATES, CHEMICALS):
            with self.subTest(url=url):
                _, rows = table(page(self.client.get(url)))
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["Ort"].text(), "Rack \u0662 +1")


class LivePlaceFilterTests(LiveListAssertions, InventoryCase):
    """Tests of HTMX out-of-band updates for the item list's ``place``
    and the bulk list's ``location`` choices."""

    def test_item_list_htmx_updates_place_choices_out_of_band(self) -> None:
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf = make_place("shelf", "Shelf", cupboard, label_de="Fach")
        box = make_place("box", "Box", shelf, label_de="Box")
        freezer = make_place("freezer", "Freezer", label_de="Gefrierschrank")
        unused = make_place("unused", "Unused", label_de="Ungenutzt")
        self.item("CH-0012", category="acids", place=box)
        self.item("CH-0016", category="esters", place=freezer)

        narrowed = [
            ("", "Alle"),
            ("shelf", "Schrank \u203a Fach"),
            ("box", "Schrank \u203a Fach \u203a Box"),
        ]
        for query, expected in (
                ("category=acids", narrowed),
                (f"q=Zimt&place={unused.key}",
                 [*narrowed, ("unused", "Ungenutzt")])):
            with self.subTest(query=query):
                root = page(self.client.get(f"{LIST}?{query}", **HTMX))
                form = root.find("form", id="filters")
                self.assertIsNotNone(form)
                select = form.find("select", name="place")
                self.assertIsNotNone(select)
                self.assertEqual(select.get("id"), "filter-place")
                oob = form.get("hx-select-oob")
                self.assert_disjoint_oob(root, oob, "#item-rows")
                self.assertIn("#filter-place:outerMorph", oob_entries(oob))
                self.assertCountEqual(_select_options(root, "place"), expected)

    def test_bulk_list_htmx_updates_location_choices_out_of_band(
            self) -> None:
        room = make_place("room-a", "Room A", label_de="Raum A")
        shelf = make_place("shelf-1", "Shelf 1", room, label_de="Fach 1")
        freezer = make_place("freezer", "Freezer", label_de="Gefrierschrank")
        unused = make_place("unused", "Unused", label_de="Ungenutzt")
        self.item("CH-0012")
        self.item("CH-0016")
        self.vessel("CH-0012", source="made", location=shelf, number="B-1")
        self.vessel("CH-0016", source="bought", supplier="sigma",
                    location=freezer)
        self.vessel("CH-0012", source="made", flask=True, number="B-F")

        cases = (
            (f"q=Zimt&location={unused.key}", [
                ("", "Alle"),
                ("room-a", "Raum A"),
                ("shelf-1", "Raum A \u203a Fach 1"),
                ("unused", "Ungenutzt"),
            ]),
            ("source=bought", [
                ("", "Alle"),
                ("freezer", "Gefrierschrank"),
            ]),
            ("flask=1", [("", "Alle")]),
        )
        for query, expected in cases:
            with self.subTest(query=query):
                root = page(self.client.get(f"{BULK}?{query}", **HTMX))
                form = root.find("form", id="filters")
                self.assertIsNotNone(form)
                select = form.find("select", name="location")
                self.assertIsNotNone(select)
                loc_id = select.get("id")
                self.assertTrue(loc_id, "missing id on bulk location select")
                oob = form.get("hx-select-oob")
                self.assert_disjoint_oob(root, oob, "#item-rows")
                self.assertIn(f"#{loc_id}:outerMorph", oob_entries(oob))
                self.assertEqual(_select_options(root, "location"), expected)


class HistoryWidgetTests(FormCase):
    """Tests of item and vessel history widgets showing the current path
    or ``–`` after deletion (task 2.5)."""

    def test_item_history_shows_current_path_rename_and_deleted_dash(
            self) -> None:
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf1 = make_place("shelf-1", "Shelf 1", cupboard, label_de="Fach 1")
        make_place("shelf-2", "Shelf 2", cupboard, label_de="Fach 2")
        make_article(self.cinnamic, "CH-0012")
        with frozen(datetime(2026, 10, 1, 10, tzinfo=UTC)):
            self.client.post(NEW_ITEM, item_data(place="shelf-1"))
        item = Item.objects.get()
        with frozen(datetime(2026, 10, 2, 10, tzinfo=UTC)):
            self.client.post(item_url(item, "edit"), {
                "place": "shelf-2", "status": "active", "note": ""})

        shelf1.label_de = "Regal 1"
        shelf1.save()
        entries = history_entries(page(self.client.get(item_url(item))))
        place_rows = [change for entry in entries
                      for change in entry.changes if "Lagerort" in change]
        self.assertEqual(len(place_rows), 1, place_rows)
        self.assertIn("Schrank \u203a Regal 1 \u2192 Schrank \u203a Fach 2",
                      place_rows[0])

        shelf1.delete()
        entries = history_entries(page(self.client.get(item_url(item))))
        place_rows = [change for entry in entries
                      for change in entry.changes if "Lagerort" in change]
        self.assertEqual(len(place_rows), 1, place_rows)
        self.assertIn("\u2013 \u2192 Schrank \u203a Fach 2", place_rows[0])

    def test_vessel_history_shows_current_path_and_deleted_dash(self) -> None:
        cupboard = make_place("cupboard", "Cupboard", label_de="Schrank")
        shelf1 = make_place("shelf-1", "Shelf 1", cupboard, label_de="Fach 1")
        make_place("shelf-2", "Shelf 2", cupboard, label_de="Fach 2")
        with frozen(datetime(2026, 10, 1, 10, tzinfo=UTC)):
            self.client.post(NEW_BATCH, batch_data(
                number="KL01", amount="5", location="shelf-1"))
        vessel = Vessel.objects.get()
        with frozen(datetime(2026, 10, 2, 10, tzinfo=UTC)):
            self.client.post(vessel_url(vessel, "edit"), {
                "number": "KL01", "location": "shelf-2", "note": ""})
        shelf1.delete()
        entries = history_entries(page(self.client.get(vessel_url(vessel))))
        loc_rows = [change for entry in entries
                    for change in entry.changes if "Ort" in change]
        self.assertEqual(len(loc_rows), 1, loc_rows)
        self.assertIn("\u2013 \u2192 Schrank \u203a Fach 2", loc_rows[0])


@pytest.mark.demo_data
class DemoDataTests(TestCase):
    """Tests of storage places in ``demo_data`` (task 3.1)."""

    def test_storage_places_in_demo_and_replace(self) -> None:
        StoragePlace = _place_model()
        seed_once(DAY)
        de_places = list(StoragePlace.objects.order_by("key").values_list(
            "key", "label", "label_de", "parent__key"))
        self.assertTrue(de_places)
        self.assertTrue(any(parent_key is not None
                            for _, _, _, parent_key in de_places))
        for key, label, label_de, _ in de_places:
            with self.subTest(place=key):
                self.assertTrue(label)
                self.assertTrue(label_de)
        for place in StoragePlace.objects.all():
            history = place.history.get()
            self.assertEqual(history.history_type, "+")
            self.assertIsNotNone(history.history_user)
            self.assertLessEqual(history.history_date.date(), DAY)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        make_place("obsolete", "Obsolete", label_de="Veraltet")
        with frozen(noon(DAY)):
            run("--replace")
        self.assertFalse(StoragePlace.objects.filter(key="obsolete").exists())
        self.assertEqual(
            list(StoragePlace.objects.order_by("key").values_list(
                "key", "label", "label_de", "parent__key")),
            de_places)

    def test_storage_place_alone_counts_as_lab_data(self) -> None:
        StoragePlace = _place_model()
        place = make_place("existing", "Existing")
        before = lab_records()
        self.assertEqual(before["terms"], 1)
        for args in ((), ("--replace",)):
            with self.subTest(args=args), frozen(noon(DAY)), \
                    self.assertRaises(CommandError) as caught:
                run(*args)
            if not args:
                self.assertIn("--replace", str(caught.exception))
            self.assertEqual(lab_records(), before)
        with frozen(noon(DAY)):
            run("--if-empty")
        self.assertEqual(lab_records(), before)
        place.delete()
        StoragePlace.history.all().delete()


class DiagramTests(unittest.TestCase):
    """Tests of ``inventory_storageplace`` and the item/vessel FKs in the
    database diagram (task 3.2)."""

    def test_storage_place_table_self_link_and_fks_in_diagram(self) -> None:
        schema = sd.collect()
        tables = {t.name: t for t in schema.tables}
        self.assertIn("inventory_storageplace", tables)
        place_table = tables["inventory_storageplace"]
        self.assertEqual([c.name for c in place_table.columns],
                         ["id", "key", "label", "label_de", "parent_id"])
        self.assertEqual(place_table.history,
                         "inventory_historicalstorageplace")
        parent_col = next(c for c in place_table.columns
                          if c.name == "parent_id")
        self.assertEqual(
            (parent_col.key, parent_col.type, parent_col.nullable,
             parent_col.ref, parent_col.on_delete),
            ("FK", "bigint", True, "inventory_storageplace", "PROTECT"))
        svg = sd.generate()
        edges = [
            dict(re.findall(r'data-([a-z-]+)="([^"]*)"', m))
            for m in re.findall(r'<g class="edge[^"]*"([^>]*)>', svg)]
        self.assertIn(
            {"from": "inventory_storageplace", "column": "parent_id",
             "to": "inventory_storageplace", "target-column": "id"},
            [{k: e.get(k) for k in ("from", "column", "to", "target-column")}
             for e in edges])

        for tbl_name, col_name in (("inventory_item", "place_id"),
                                   ("inventory_vessel", "location_id")):
            with self.subTest(column=f"{tbl_name}.{col_name}"):
                cols = {c.name: c for c in tables[tbl_name].columns}
                fk = cols[col_name]
                self.assertEqual(
                    (fk.key, fk.type, fk.nullable, fk.ref, fk.on_delete),
                    ("FK", "bigint", True, "inventory_storageplace",
                     "PROTECT"))
        item_cols = {c.name for c in tables["inventory_item"].columns}
        self.assertFalse({"compartment", "box"} & item_cols)
