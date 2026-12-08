"""Tests of the recipients and suppliers vocabularies (end-product-inventory:
Recipients and suppliers, Item movements, Delivery notes, Delivery list,
Inventory forms, Batches, Batch list, Lists by substance, Open
deliveries; lab-registry: Registry pages; lab-demo: Language of the demo
texts; database-diagram: Tables and columns).
"""

import json
import unittest
from datetime import date
from typing import Any
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import translation, timezone

from inventory.bookings import book_open
from inventory.models import Batch, DeliveryNote, Movement
from orgsyndb_web import schema_diagram as sd
from vocabulary.models import BaseTerm, Term

from . import (field_value, frozen, make_batch, make_recipient,
               make_substance, make_supplier, make_user, make_vessel, page,
               table)
from . import navigation_support as ns
from .demo_support import DAY, lab_records, noon, run, seed_once
from .inventory_support import (BATCHES, DELIVERIES, HISTORICAL_NOTE,
                                NEW_BATCH, NEW_OPEN, OPEN_DELIVERIES, TODAY,
                                VESSELS, FormCase, InventoryCase, batch_data,
                                batch_url, book_collected_note, collect_links,
                                delivery_line, fresh, historical_note,
                                note_data, note_url, open_data, recipient_of)
from .overview_support import OverviewCase
from .registry_support import REGISTRY, term_url
from .test_inventory_categories import CHEMICALS, row_map
from .test_inventory_dialogs import HTMX
from .widget_support import history_entries, widget_grid, widget

RECIPIENTS = "recipients"
SUPPLIERS = "suppliers"
ADMIN_RECIPIENTS = "/admin/inventory/recipient/"
ADMIN_SUPPLIERS = "/admin/inventory/supplier/"
ADMIN_BATCHES = "/admin/inventory/batch/"
ADMIN_VESSELS = "/admin/inventory/vessel/"
ADMIN_NOTES = "/admin/inventory/deliverynote/"


def _recipient_model() -> type[Any]:
    from inventory.models import Recipient
    return Recipient


def _supplier_model() -> type[Any]:
    from inventory.models import Supplier
    return Supplier


def _errors(model: type[Any], **fields: Any) -> dict[str, list[str]]:
    """Return ``full_clean`` errors for an unsaved term of MODEL with
    FIELDS over a valid label."""
    term = model(**{"label": "Term", **fields})
    try:
        term.full_clean()
    except ValidationError as error:
        return error.message_dict
    return {}


def _select_options(root: Any, name: str) -> list[tuple[str, str]]:
    """Return ``(value, text)`` pairs for every option of select NAME."""
    select = root.find("select", name=name)
    assert select is not None, f"missing select {name}"
    return [(o.get("value"), o.text()) for o in select.find_all("option")]


class ModelTests(TestCase):
    """Tests of ``Recipient``, ``Supplier`` and the foreign keys and
    constraints on ``DeliveryNote``, ``Movement`` and ``Batch``
    (task 1.1)."""

    def test_baseterm_subclasses_and_tables(self) -> None:
        from orgsyndb_web.lock import LockedWrites
        for model, table_name in ((_recipient_model(), "inventory_recipient"),
                                  (_supplier_model(), "inventory_supplier")):
            with self.subTest(model=model.__name__):
                self.assertTrue(issubclass(model, BaseTerm))
                self.assertFalse(issubclass(model, Term))
                self.assertFalse(issubclass(model, LockedWrites))
                self.assertEqual(model._meta.db_table, table_name)
                names = {f.name for f in model._meta.get_fields()}
                history_names = {
                    f.name for f in model.history.model._meta.get_fields()}
                self.assertNotIn("key", names)
                self.assertNotIn("key", history_names)
                self.assertNotIn("parent", names)
                self.assertEqual(model._meta.ordering, ["label", "id"])

    def test_shown_label_and_ordering(self) -> None:
        Recipient = _recipient_model()
        Supplier = _supplier_model()
        weber = Recipient.objects.create(
            label="Weber group", label_de="AK Weber")
        prod = Recipient.objects.create(label="Production")
        self.assertEqual(
            list(Recipient.objects.values_list("label", flat=True)),
            ["Production", "Weber group"])
        with translation.override("de"):
            self.assertEqual(weber.shown_label, "AK Weber")
            self.assertEqual(str(weber), "AK Weber")
            self.assertEqual(prod.shown_label, "Production")
            self.assertEqual(str(prod), "Production")
        with translation.override("en"):
            self.assertEqual(weber.shown_label, "Weber group")
            self.assertEqual(str(weber), "Weber group")
            self.assertEqual(prod.shown_label, "Production")
            self.assertEqual(str(prod), "Production")
        sigma = Supplier.objects.create(
            label="Sigma-Aldrich", label_de="Sigma (DE)")
        abcr = Supplier.objects.create(label="abcr")
        self.assertEqual(
            list(Supplier.objects.values_list("label", flat=True)),
            ["abcr", "Sigma-Aldrich"])
        with translation.override("de"):
            self.assertEqual(sigma.shown_label, "Sigma (DE)")
            self.assertEqual(str(sigma), "Sigma (DE)")
            self.assertEqual(abcr.shown_label, "abcr")
            self.assertEqual(str(abcr), "abcr")
        with translation.override("en"):
            self.assertEqual(sigma.shown_label, "Sigma-Aldrich")
            self.assertEqual(str(sigma), "Sigma-Aldrich")

    def test_label_validation_and_duplicate_siblings(self) -> None:
        for model in (_recipient_model(), _supplier_model()):
            with self.subTest(model=model.__name__):
                self.assertNotIn("label", _errors(model, label="l" * 100))
                self.assertIn("label", _errors(model, label="l" * 101))
                self.assertIn("label", _errors(model, label=""))
                self.assertEqual(_errors(model, label_de=""), {})
                self.assertNotIn(
                    "label_de", _errors(model, label_de="l" * 100))
                self.assertIn("label_de", _errors(model, label_de="l" * 101))

                taken = model.objects.create(
                    label="Taken", label_de="Vergeben")
                err = _errors(model, label="  taken ", label_de="Andere")
                self.assertIn("label", err)
                self.assertNotIn("label_de", err)
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(label=" TAKEN ", label_de="Andere")

                err_de = _errors(model, label="Other", label_de="  vergeben ")
                self.assertIn("label_de", err_de)
                self.assertNotIn("label", err_de)
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(
                        label="Other", label_de=" VERGEBEN ")

                err_fallback = _errors(
                    model, label="vergeben", label_de="   ")
                self.assertIn("label", err_fallback)
                self.assertNotIn("label_de", err_fallback)
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(label="vergeben", label_de="   ")

                taken.label = "Taken "
                taken.full_clean()
                taken.save()

    def test_history_recorded(self) -> None:
        kl = make_user("kl", "KL")
        for model in (_recipient_model(), _supplier_model()):
            with self.subTest(model=model.__name__):
                term = model(label="One", label_de="Eins")
                term._history_user = kl
                term.save()
                term.label_de = "Eins (neu)"
                term._history_user = kl
                term.save()
                records = list(term.history.order_by("history_id"))
                self.assertEqual([r.history_type for r in records], ["+", "~"])
                self.assertEqual([r.label_de for r in records],
                                 ["Eins", "Eins (neu)"])
                self.assertEqual(records[-1].history_user, kl)

    def test_foreign_keys_and_protection(self) -> None:
        Recipient = _recipient_model()
        Supplier = _supplier_model()
        specs = [
            (DeliveryNote, "recipient", Recipient, "delivery_notes"),
            (Movement, "recipient", Recipient, "deliveries"),
            (Batch, "supplier", Supplier, "batches"),
        ]
        for model, field_name, target, related in specs:
            with self.subTest(model=model.__name__, field=field_name):
                field = model._meta.get_field(field_name)
                self.assertIs(field.related_model, target)
                self.assertTrue(field.null)
                self.assertTrue(field.blank)
                self.assertEqual(field.remote_field.on_delete.__name__,
                                 "PROTECT")
                self.assertEqual(field.remote_field.related_name, related)

        kl = make_user("kl", "KL")
        from . import make_item
        item = make_item(kl, "CH-0012", quantity=10)
        tci = make_supplier("TCI")
        unused_sup = make_supplier("Unused")
        batch = make_batch(kl, "CH-0012", source="bought", supplier=tci)
        self.assertEqual(list(tci.batches.all()), [batch])
        with self.assertRaises(ProtectedError):
            tci.delete()
        self.assertTrue(Supplier.objects.filter(pk=tci.pk).exists())
        unused_sup.delete()
        self.assertFalse(Supplier.objects.filter(pk=unused_sup.pk).exists())

        note_rec = make_recipient("Note recipient")
        move_rec = make_recipient("Move recipient")
        unused_rec = make_recipient("Unused")
        note = book_collected_note(
            kl, date=TODAY, recipient=note_rec,
            lines=[delivery_line(item, 1)])
        (movement,) = book_open(
            kl, date=TODAY, recipient=move_rec,
            lines=[(item, batch, 1)])
        self.assertEqual(list(note_rec.delivery_notes.all()), [note])
        self.assertEqual(list(move_rec.deliveries.all()), [movement])
        for used in (note_rec, move_rec):
            with self.subTest(recipient=used.label):
                with self.assertRaises(ProtectedError):
                    used.delete()
                self.assertTrue(Recipient.objects.filter(pk=used.pk).exists())
        unused_rec.delete()
        self.assertFalse(Recipient.objects.filter(pk=unused_rec.pk).exists())

    def test_own_use_constraint_rejects_recipient_fk(self) -> None:
        from . import make_item
        kl = make_user("kl", "KL")
        item = make_item(kl, "CH-0012", quantity=5)
        weber = make_recipient("AK Weber")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Movement.objects.create(
                item=item, kind=Movement.Kind.DELIVERY, count=1,
                quantity_after=4, date=TODAY, booked_at=timezone.now(),
                user=kl, own_use=True, recipient=weber)
        Movement.objects.create(
            item=item, kind=Movement.Kind.DELIVERY, count=1,
            quantity_after=4, date=TODAY, booked_at=timezone.now(),
            user=kl, own_use=True, recipient=None)


class LockTests(TransactionTestCase):
    """Saving or deleting ``Recipient`` or ``Supplier`` takes no snapshot
    lock (task 1.1)."""

    def test_writes_take_no_snapshot_lock(self) -> None:
        for model in (_recipient_model(), _supplier_model()):
            with self.subTest(model=model.__name__):
                with mock.patch("orgsyndb_web.lock.hold") as hold:
                    term = model.objects.create(label="One")
                    term.label = "Changed"
                    term.save()
                    model.objects.filter(pk=term.pk).update(label="Bulk")
                    term.delete()
                    model.objects.create(label="More")
                    model.objects.filter(label="More").delete()
                hold.assert_not_called()


class RegistryPageAndFormTests(FormCase):
    """Tests of ``/registry/recipients/``,
    ``/registry/suppliers/``, their term forms and Stammdaten menu
    entries (task 1.2)."""

    def test_the_recipients_page(self) -> None:
        """Scenario: The recipients' page."""
        weber = make_recipient("Weber group", label_de="AK Weber")
        other = make_recipient("Alpha lab", label_de="Labor Alpha")
        item = self.item("CH-0012", quantity=10)
        self.deliver(item, 1, recipient=weber, number="LS-1")
        collected = self.open_delivery(item, 1, recipient=weber)

        self.client.logout()
        root = page(self.client.get(term_url(RECIPIENTS)))
        self.assertEqual(root.find("h1").text(), "Empfänger")
        header, rows = table(root)
        self.assertEqual(
            header, ["Bezeichnung", "Bezeichnung deutsch", "Verwendet"])
        self.assertNotIn("Schlüssel", header)
        self.assertNotIn("Oberbegriff", header)
        self.assertEqual(
            [(r["Bezeichnung"].text(), r["Bezeichnung deutsch"].text(),
              r["Verwendet"].text()) for r in rows],
            [("Weber group", "AK Weber", "3"),
             ("Alpha lab", "Labor Alpha", "0")])
        self.assertFalse([a for a in root.find_all("a")
                          if a.text() == "Neuer Begriff"])
        self.assertNotIn(REGISTRY, [a.get("href") for a in
                                    root.find("main").find_all("a")])

        # Collecting a delivery and changing the note's recipient keeps the
        # collected delivery counted for the recipient it was booked to.
        note = self.collect([collected], TODAY, recipient=weber)
        self.client.force_login(self.kl)
        self.client.post(note_url(note, "edit"), {
            "number": "LS-001", "recipient": str(other.pk), "note": ""})
        _, updated_rows = table(page(self.client.get(term_url(RECIPIENTS))))
        self.assertEqual(
            {r["Bezeichnung"].text(): r["Verwendet"].text()
             for r in updated_rows},
            {"Alpha lab": "1", "Weber group": "3"})

        signed = page(self.client.get(term_url(RECIPIENTS)))
        new_links = [a for a in signed.find_all("a")
                     if a.text() == "Neuer Begriff"]
        self.assertEqual([a.get("href") for a in new_links],
                         [term_url(RECIPIENTS, "new")])
        _, signed_rows = table(signed)
        self.assertEqual(
            [a.get("href") for r in signed_rows
             for a in r["Bezeichnung"].find_all("a")],
            [term_url(RECIPIENTS, weber, "edit"),
             term_url(RECIPIENTS, other, "edit")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(term_url(RECIPIENTS)))
        self.assertEqual(en_root.find("h1").text(), "Recipients")
        en_header, en_rows = table(en_root)
        self.assertEqual(en_header, ["Label", "German label", "In use"])
        self.assertEqual(
            [r["Label"].text() for r in en_rows],
            ["Alpha lab", "Weber group"])
        self.assertTrue([a for a in en_root.find_all("a")
                         if a.text() == "New term"])

    def test_the_suppliers_page(self) -> None:
        tci = make_supplier("TCI")
        abcr = make_supplier("abcr", label_de="abcr GmbH")
        make_batch(self.kl, "CH-0012", source="bought", supplier=tci)
        make_batch(self.kl, "CH-0013", source="bought", supplier=tci)

        self.client.logout()
        root = page(self.client.get(term_url(SUPPLIERS)))
        self.assertEqual(root.find("h1").text(), "Lieferanten")
        header, rows = table(root)
        self.assertEqual(
            header, ["Bezeichnung", "Bezeichnung deutsch", "Verwendet"])
        self.assertNotIn("Schlüssel", header)
        self.assertNotIn("Oberbegriff", header)
        self.assertEqual(
            [(r["Bezeichnung"].text(), r["Bezeichnung deutsch"].text(),
              r["Verwendet"].text()) for r in rows],
            [("abcr", "abcr GmbH", "0"), ("TCI", "", "2")])

        self.client.force_login(self.kl)
        _, signed_rows = table(page(self.client.get(term_url(SUPPLIERS))))
        self.assertEqual(
            [a.get("href") for r in signed_rows
             for a in r["Bezeichnung"].find_all("a")],
            [term_url(SUPPLIERS, abcr, "edit"),
             term_url(SUPPLIERS, tci, "edit")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(term_url(SUPPLIERS)))
        self.assertEqual(en_root.find("h1").text(), "Suppliers")
        self.assertEqual(
            table(en_root)[0], ["Label", "German label", "In use"])

    def test_term_forms_create_and_edit(self) -> None:
        for vocab, model, label, label_de in (
                (RECIPIENTS, _recipient_model(), "Weber group", "AK Weber"),
                (SUPPLIERS, _supplier_model(), "TCI", "TCI DE")):
            with self.subTest(vocab=vocab):
                new_url = term_url(vocab, "new")
                self.client.logout()
                self.assertEqual(self.client.get(new_url).status_code, 302)
                self.assertEqual(
                    self.client.post(new_url, {"label": "X"}).status_code,
                    302)
                self.assertFalse(model.objects.exists())

                self.client.force_login(self.kl)
                new_root = page(self.client.get(new_url))
                form = new_root.find("input", name="label").closest("form")
                controls = {c.get("name") for c in form.find_all(
                    ("input", "select", "textarea")) if c.get("name")
                    and c.get("name") != "csrfmiddlewaretoken"}
                self.assertEqual(controls, {"label", "label_de"})

                self.refused(self.client.post(new_url, {"label": ""}), "label")
                self.assertFalse(model.objects.exists())

                done = self.client.post(new_url, {
                    "label": label, "label_de": ""})
                self.assertRedirects(done, term_url(vocab),
                                     fetch_redirect_response=False)
                created = model.objects.get(label=label)
                self.assertEqual(created.history.get().history_type, "+")
                self.assertEqual(created.history.get().history_user, self.kl)

                self.refused(self.client.post(new_url, {
                    "label": f" {label.upper()} ", "label_de": ""}), "label")

                self.assertEqual(
                    self.client.get(
                        term_url(vocab, "by-key", "edit")).status_code,
                    404)
                self.assertEqual(
                    self.client.get(
                        term_url(vocab, 999999, "edit")).status_code,
                    404)

                edit_url = term_url(vocab, created, "edit")
                edit_root = page(self.client.get(edit_url))
                self.assertIsNone(edit_root.find("input", name="key"))
                self.assertIsNone(edit_root.find("select", name="parent"))
                done = self.client.post(edit_url, {
                    "label": label, "label_de": label_de})
                self.assertRedirects(done, term_url(vocab),
                                     fetch_redirect_response=False)
                created.refresh_from_db()
                self.assertEqual((created.label, created.label_de),
                                 (label, label_de))
                self.assertEqual(
                    created.history.order_by("-history_id").first()
                    .history_type, "~")

                other = model.objects.create(
                    label="Other", label_de="Andere")
                self.refused(self.client.post(
                    term_url(vocab, other, "edit"),
                    {"label": "Other", "label_de": label_de.lower()}),
                    "label_de")

    def test_term_dialog_save(self) -> None:
        for vocab, model, saved_key in (
                (RECIPIENTS, _recipient_model(), "recipient"),
                (SUPPLIERS, _supplier_model(), "supplier")):
            with self.subTest(vocab=vocab):
                done = self.client.post(
                    term_url(vocab, "new"),
                    {"label": "T1", "label_de": "T1 DE"},
                    **HTMX)
                self.assertEqual(done.status_code, 204)
                saved = json.loads(done["HX-Trigger"])["lab-saved"]
                created = model.objects.get(label="T1")
                self.assertEqual(saved["key"], str(created.pk))
                self.assertEqual(saved["label"], "T1 DE")
                self.assertEqual(saved[saved_key], created.pk)

    def test_stammdaten_menu_entries(self) -> None:
        weber = make_recipient("AK Weber")
        tci = make_supplier("TCI")
        for vocab in (RECIPIENTS, SUPPLIERS):
            for language, group_name in (("de", "Stammdaten"),
                                         ("en", "Master data")):
                self.enterContext(
                    override_settings(ORGSYNDB_LANGUAGE=language))
                root = page(self.client.get(term_url(vocab)))
                groups = dict(ns.shown(root))
                entries = [href for href, _ in groups[group_name]]
                self.assertIn(term_url(vocab), entries)
                self.assertGreater(
                    entries.index(term_url(vocab)),
                    entries.index("/registry/reaction-types/"))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        for vocab, term in ((RECIPIENTS, weber), (SUPPLIERS, tci)):
            self.assertEqual(
                ns.marks(self.client.get(term_url(vocab))),
                {term_url(vocab): "page"})
            for sub in (term_url(vocab, "new"),
                        term_url(vocab, term, "edit")):
                with self.subTest(path=sub):
                    self.assertEqual(
                        ns.marks(self.client.get(sub)),
                        {term_url(vocab): "true"})


class AdminTests(InventoryCase):
    """Tests of ``Recipient`` and ``Supplier`` in the admin and of the
    batch, vessel and delivery-note admins' searches (task 1.2)."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True, is_superuser=True)
        self.client.force_login(self.staff)

    def test_recipient_named_by_note(self) -> None:
        """Scenario: A recipient named by a note."""
        Recipient = _recipient_model()
        weber = make_recipient("Weber group", label_de="AK Weber")
        unused = make_recipient("Unused")
        item = self.item("CH-0012", quantity=5)
        note = self.deliver(item, 1, number="LS-2026-117", recipient=weber)
        self.assertIn(
            "AK Weber",
            page(self.client.get(note_url(note))).text())
        done = self.client.post(f"{ADMIN_RECIPIENTS}{weber.pk}/delete/",
                                {"post": "yes"})
        self.assertEqual(done.status_code, 200)
        text = done.content.decode("utf-8")
        self.assertIn("LS-2026-117", text)
        self.assertTrue(Recipient.objects.filter(pk=weber.pk).exists())
        deleted = self.client.post(f"{ADMIN_RECIPIENTS}{unused.pk}/delete/",
                                   {"post": "yes"})
        self.assertEqual(deleted.status_code, 302)
        self.assertFalse(Recipient.objects.filter(pk=unused.pk).exists())

    def test_term_admins_list_search_edit_history_add_and_protect(
            self) -> None:
        Supplier = _supplier_model()
        tci = make_supplier("TCI Europe", label_de="TCI Deutschland")
        make_supplier("abcr", label_de="abcr GmbH")
        make_batch(self.kl, "CH-0012", source="bought", supplier=tci,
                   supplier_batch="T-1")
        refused = self.client.post(f"{ADMIN_SUPPLIERS}{tci.pk}/delete/",
                                   {"post": "yes"})
        self.assertEqual(refused.status_code, 200)
        self.assertTrue(Supplier.objects.filter(pk=tci.pk).exists())

        weber = make_recipient("Weber group", label_de="AK Weber")
        make_recipient("Alpha", label_de="Alpha DE")
        for base, record, queries, other_label in (
                (ADMIN_RECIPIENTS, weber, ("Weber group", "AK Weber"),
                 "Alpha"),
                (ADMIN_SUPPLIERS, tci, ("TCI Europe", "TCI Deutschland"),
                 "abcr")):
            for query in queries:
                with self.subTest(base=base, query=query):
                    text = self.client.get(
                        f"{base}?q={query}").content.decode("utf-8")
                    self.assertIn(record.label, text)
                    self.assertNotIn(other_label, text)
            change_resp = self.client.get(f"{base}{record.pk}/change/")
            change = page(change_resp)
            editable = {e.get("name") for e in change.find_all(
                ("input", "select", "textarea"))
                if e.get("name") and e.get("type") not in (
                    "submit", "hidden", "button")}
            self.assertIn("label", editable)
            self.assertNotIn("key", editable)
            self.assertNotIn("Key:", change_resp.content.decode("utf-8"))
            self.assertEqual(
                self.client.get(f"{base}{record.pk}/history/").status_code,
                200)
            self.assertEqual(
                self.client.post(f"{base}add/", {
                    "label": "Added", "label_de": "Hinzugefügt",
                }).status_code, 302)
            self.assertTrue(
                type(record).objects.filter(label="Added").exists())
            dup = self.client.post(f"{base}add/", {
                "label": "ADDED", "label_de": "Andere",
            })
            self.assertEqual(dup.status_code, 200)
            self.assertIn(
                "errors", page(dup).find(cls="field-label").classes)
            dup_de = self.client.post(f"{base}add/", {
                "label": "Andere", "label_de": "hinzugefügt",
            })
            self.assertEqual(dup_de.status_code, 200)
            self.assertIn(
                "errors", page(dup_de).find(cls="field-label_de").classes)

    def test_batch_vessel_and_note_admins_search_by_labels(self) -> None:
        tci = make_supplier("TCI Europe", label_de="TCI Deutschland")
        abcr = make_supplier("abcr", label_de="abcr GmbH")
        b1 = make_batch(self.kl, "CH-0012", source="bought", supplier=tci,
                        supplier_batch="B-1")
        b2 = make_batch(self.kl, "CH-0012", source="bought", supplier=abcr,
                        supplier_batch="B-2")
        v1 = make_vessel(self.kl, b1)
        v2 = make_vessel(self.kl, b2)

        for admin_url, want, other in ((ADMIN_BATCHES, b1, b2),
                                       (ADMIN_VESSELS, v1, v2)):
            for query in ("TCI Europe", "TCI Deutschland"):
                with self.subTest(admin=admin_url, query=query):
                    text = self.client.get(
                        f"{admin_url}?q={query}").content.decode("utf-8")
                    self.assertIn(f"{admin_url}{want.pk}/change/", text)
                    self.assertNotIn(f"{admin_url}{other.pk}/change/", text)

        weber = make_recipient("Weber group", label_de="AK Weber")
        prod = make_recipient("Production", label_de="Produktion")
        item = self.item("CH-0012", quantity=10)
        n1 = self.deliver(item, 1, number="LS-1", recipient=weber)
        n2 = self.deliver(item, 1, number="LS-2", recipient=prod)
        for query in ("Weber group", "AK Weber"):
            with self.subTest(admin=ADMIN_NOTES, query=query):
                text = self.client.get(
                    f"{ADMIN_NOTES}?q={query}").content.decode("utf-8")
                self.assertIn(f"{ADMIN_NOTES}{n1.pk}/change/", text)
                self.assertNotIn(f"{ADMIN_NOTES}{n2.pk}/change/", text)


class FormChoiceTests(FormCase):
    """Tests of searchable recipient and supplier choices on inventory
    forms (task 2.1)."""

    def test_recipient_choice_on_new_note_and_note_edit(self) -> None:
        prod = make_recipient("Production", label_de="Produktion")
        weber = make_recipient("Weber group", label_de="AK Weber")
        item = self.item("CH-0012", quantity=5)
        note = self.deliver(item, 1, number="LS-1", recipient=weber)

        for url, chosen in ((HISTORICAL_NOTE, ""),
                            (note_url(note, "edit"), str(weber.pk))):
            with self.subTest(url=url):
                self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                select = root.find("select", name="recipient")
                self.assertIsNotNone(select)
                self.assertIn("searchable-choice",
                              (select.get("data-controller") or "").split())
                self.assertEqual(
                    _select_options(root, "recipient"),
                    [("", "–"), (str(weber.pk), "AK Weber"),
                     (str(prod.pk), "Produktion")])
                self.assertEqual(field_value(root, "recipient"), chosen)

                self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
                en_root = page(self.client.get(url))
                self.assertEqual(
                    _select_options(en_root, "recipient"),
                    [("", "–"), (str(prod.pk), "Production"),
                     (str(weber.pk), "Weber group")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        for bad_val in ("no-such-recipient", "999999"):
            self.refused(self.client.post(
                HISTORICAL_NOTE,
                note_data((item, 1), recipient=bad_val)),
                "recipient")
            self.refused(self.client.post(note_url(note, "edit"), {
                "number": "LS-1", "recipient": bad_val,
                "note": ""}), "recipient")
        self.assertEqual(DeliveryNote.objects.count(), 1)
        self.assertEqual(fresh(note).recipient, weber)

    def test_recipients_offered_on_open_delivery_form(self) -> None:
        """Scenario: Recipients offered."""
        prod = make_recipient("Production", label_de="Produktion")
        weber = make_recipient("Weber group", label_de="AK Weber")
        item = self.item("CH-0012", quantity=5)

        root = page(self.client.get(NEW_OPEN))
        select = root.find("select", name="recipient")
        self.assertIsNotNone(select)
        self.assertIn("searchable-choice",
                      (select.get("data-controller") or "").split())
        self.assertEqual(
            _select_options(root, "recipient"),
            [("", "–"), (str(weber.pk), "AK Weber"),
             (str(prod.pk), "Produktion")])

        for bad_val in ("no-such-recipient", "999999"):
            done = self.client.post(
                NEW_OPEN, open_data((item, 1), recipient=bad_val))
            self.refused(done, "recipient")
        self.assertEqual(fresh(item).quantity, 5)
        self.assertFalse(Movement.objects.filter(kind="delivery").exists())

    def test_supplier_choice_on_new_and_edit_batch_forms(self) -> None:
        tci = make_supplier("TCI", label_de="TCI DE")
        sigma = make_supplier("Sigma-Aldrich", label_de="Aldrich")
        bought = make_batch(self.kl, "CH-0012", source="bought", supplier=tci)

        for url, chosen in ((f"{NEW_BATCH}?source=bought", ""),
                            (batch_url(bought, "edit"), str(tci.pk))):
            with self.subTest(url=url):
                self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
                root = page(self.client.get(url))
                select = root.find("select", name="supplier")
                self.assertIsNotNone(select)
                self.assertIn("searchable-choice",
                              (select.get("data-controller") or "").split())
                self.assertEqual(
                    _select_options(root, "supplier"),
                    [("", "–"), (str(sigma.pk), "Aldrich"),
                     (str(tci.pk), "TCI DE")])
                self.assertEqual(field_value(root, "supplier"), chosen)

                self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
                en_root = page(self.client.get(url))
                self.assertEqual(
                    _select_options(en_root, "supplier"),
                    [("", "–"), (str(sigma.pk), "Sigma-Aldrich"),
                     (str(tci.pk), "TCI")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        for bad_val in ("no-such-supplier", "999999"):
            self.refused(self.client.post(
                NEW_BATCH, batch_data(source="bought", number="",
                                      supplier=bad_val)), "supplier")
            self.refused(self.client.post(batch_url(bought, "edit"), {
                "supplier": bad_val, "supplier_article_number": "",
                "supplier_batch": "", "date": "", "note": ""}), "supplier")
        self.assertEqual(Batch.objects.count(), 1)
        self.assertEqual(fresh(bought).supplier, tci)
        self.client.post(batch_url(bought, "edit"), {
            "supplier": "", "supplier_article_number": "",
            "supplier_batch": "", "date": "", "note": ""})
        self.assertIsNone(fresh(bought).supplier)


class OpenDeliveryAndCollectionTests(FormCase):
    """Tests of open deliveries grouped by recipient record and collected
    by ID (task 2.2)."""

    def test_two_recipients_collected_by_id(self) -> None:
        weber_1 = make_recipient("AK Weber 1")
        weber_2 = make_recipient("AK Weber 2")
        item = self.item("CH-0012", quantity=10)
        d1 = self.open_delivery(item, 1, TODAY, recipient=weber_1)
        d2 = self.open_delivery(item, 2, TODAY, recipient=weber_2)

        listed = page(self.client.get(OPEN_DELIVERIES))
        links = collect_links(listed)
        self.assertEqual([a.text() for a in links],
                         ["Lieferschein erstellen", "Lieferschein erstellen"])
        self.assertEqual([recipient_of(a) for a in links],
                         [str(weber_1.pk), str(weber_2.pk)])

        href = links[0].get("href")
        form_root = page(self.client.get(href))
        checked = [box.get("value") for box in
                   form_root.find_all("input", name="delivery")
                   if "checked" in box.attrs]
        self.assertEqual(checked, [str(d1.pk)])
        done = self.client.post(href, {
            "number": field_value(form_root, "number") or "",
            "date": field_value(form_root, "date") or TODAY.isoformat(),
            "note": field_value(form_root, "note") or "",
            "delivery": checked})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(fresh(d1).delivery_note.recipient, weber_1)
        self.assertIsNone(fresh(d2).delivery_note)
        self.assertEqual(
            [recipient_of(a) for a in
             collect_links(page(self.client.get(OPEN_DELIVERIES)))],
            [str(weber_2.pk)])

    def test_collected_by_id(self) -> None:
        """Scenario: Collected by ID."""
        weber = make_recipient("AK Weber & Co + #2")
        item = self.item("CH-0012", quantity=5)
        d1 = self.open_delivery(item, 1, TODAY, recipient=weber)
        listed = page(self.client.get(OPEN_DELIVERIES))
        (link,) = collect_links(listed)
        self.assertEqual(recipient_of(link), str(weber.pk))
        href = link.get("href")
        self.assertIn(f"?recipient={weber.pk}", href)
        form_root = page(self.client.get(href))
        self.assertIn("AK Weber & Co + #2", form_root.find("main").text())
        checked = [box.get("value") for box in
                   form_root.find_all("input", name="delivery")
                   if "checked" in box.attrs]
        done = self.client.post(href, {
            "number": field_value(form_root, "number") or "",
            "date": field_value(form_root, "date") or TODAY.isoformat(),
            "note": field_value(form_root, "note") or "",
            "delivery": checked})
        self.assertEqual(done.status_code, 302)
        self.assertEqual(fresh(d1).delivery_note.recipient, weber)
        self.assertEqual(
            collect_links(page(self.client.get(OPEN_DELIVERIES))), [])

    def test_open_delivery_groups_ordered_by_shown_label(self) -> None:
        first = make_recipient("Zeta", label_de="Alpha")
        second = make_recipient("Alpha", label_de="Zeta")
        item = self.item("CH-0012", quantity=5)
        self.open_delivery(item, 1, TODAY, recipient=first)
        self.open_delivery(item, 1, TODAY, recipient=second)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        self.assertEqual(
            [recipient_of(a) for a in
             collect_links(page(self.client.get(OPEN_DELIVERIES)))],
            [str(first.pk), str(second.pk)])
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        self.assertEqual(
            [recipient_of(a) for a in
             collect_links(page(self.client.get(OPEN_DELIVERIES)))],
            [str(second.pk), str(first.pk)])

    def test_a_dash_label_and_digits_order_recipients(self) -> None:
        dash = make_recipient("\u2013")
        ten = make_recipient("Labor 10")
        two = make_recipient("Labor 2")
        item = self.item("CH-0012", quantity=5)
        for recipient in (ten, dash, two):
            self.open_delivery(item, 1, TODAY, recipient=recipient)
        self.assertEqual(
            [recipient_of(a) for a in
             collect_links(page(self.client.get(OPEN_DELIVERIES)))],
            [str(dash.pk), str(two.pk), str(ten.pk)])
        historical = self.client.get(HISTORICAL_NOTE)
        self.assertEqual(historical.status_code, 200)
        self.assertEqual(
            [value for value, _ in
             _select_options(page(historical), "recipient")],
            ["", str(dash.pk), str(two.pk), str(ten.pk)])


class ListAndHistoryDisplayTests(FormCase):
    """Tests of shown labels, search in both labels, commercial list
    supplier filter and summary by record, and change history (task 2.3)."""

    def test_supplier_named_by_batch(self) -> None:
        """Scenario: A supplier named by a batch."""
        unreadable = self.client.get(f"{CHEMICALS}?supplier=a%00b")
        self.assertEqual(unreadable.status_code, 200)
        tci = make_supplier("TCI")
        abcr = make_supplier("abcr")
        sub_a = make_substance("Alpha")
        sub_b = make_substance("Beta")
        batch_a = make_batch(self.kl, substance=sub_a, source="bought",
                             supplier=tci, supplier_batch="T-1")
        batch_b = make_batch(self.kl, substance=sub_b, source="bought",
                             supplier=abcr, supplier_batch="A-1")
        make_vessel(self.kl, batch_a, unit="g", amount="10")
        make_vessel(self.kl, batch_b, unit="g", amount="10")

        self.assertIn("TCI", page(self.client.get(batch_url(batch_a))).text())
        rows = row_map(page(self.client.get(f"{CHEMICALS}?supplier={tci.pk}")))
        self.assertEqual(list(rows), [str(sub_a.pk)])
        for bad_val in ("tci", "999999"):
            with self.subTest(supplier=bad_val):
                self.assertEqual(
                    row_map(page(self.client.get(
                        f"{CHEMICALS}?supplier={bad_val}"))),
                    {})

    def test_delivery_list_search_both_labels_and_shown_label(self) -> None:
        weber = make_recipient("Weber group", label_de="AK Weber")
        prod = make_recipient("Production", label_de="Produktion")
        item = self.item("CH-0012", quantity=10)
        n1 = self.deliver(item, 1, number="LS-1", recipient=weber)
        self.deliver(item, 1, number="LS-2", recipient=prod)

        for query in ("weber group", "ak weber"):
            with self.subTest(q=query):
                _, rows = table(page(self.client.get(
                    f"{DELIVERIES}?q={query}")))
                self.assertEqual([r["Nummer"].text() for r in rows], ["LS-1"])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        _, de_rows = table(page(self.client.get(DELIVERIES)))
        self.assertEqual(
            {r["Nummer"].text(): r["Empfänger"].text() for r in de_rows},
            {"LS-1": "AK Weber", "LS-2": "Produktion"})
        self.assertIn("AK Weber", page(self.client.get(note_url(n1))).text())

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        _, en_rows = table(page(self.client.get(DELIVERIES)))
        self.assertEqual(
            {r["Number"].text(): r["Recipient"].text() for r in en_rows},
            {"LS-1": "Weber group", "LS-2": "Production"})
        self.assertIn(
            "Weber group", page(self.client.get(note_url(n1))).text())

    def test_batch_list_search_both_labels_and_shown_label(self) -> None:
        sup = make_supplier("English Supplier",
                            label_de="Deutscher Lieferant")
        other = make_supplier("Other", label_de="Andere")
        b1 = make_batch(self.kl, "CH-0012", source="bought", supplier=sup,
                        supplier_batch="B-1")
        make_batch(self.kl, "CH-0012", source="bought", supplier=other,
                   supplier_batch="B-2")

        for query in ("english supplier", "deutscher lieferant"):
            with self.subTest(q=query):
                _, rows = table(page(self.client.get(
                    f"{BATCHES}?q={query}")))
                self.assertEqual([r["Charge"].text() for r in rows], ["B-1"])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        _, de_rows = table(page(self.client.get(BATCHES)))
        by_batch = {r["Charge"].text(): r for r in de_rows}
        self.assertEqual(by_batch["B-1"]["Herkunft"].text(),
                         "gekauft · Deutscher Lieferant")
        self.assertIn("Deutscher Lieferant",
                      page(self.client.get(batch_url(b1))).text())

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        _, en_rows = table(page(self.client.get(BATCHES)))
        by_batch_en = {r["Batch"].text(): r for r in en_rows}
        self.assertEqual(by_batch_en["B-1"]["Source"].text(),
                         "bought · English Supplier")
        self.assertIn("English Supplier",
                      page(self.client.get(batch_url(b1))).text())

    def test_commercial_list_search_both_labels_and_summary_by_record(
            self) -> None:
        sup1 = make_supplier("Lab A", label_de="Labor A")
        sup2 = make_supplier("Lab B", label_de="Labor B")
        sub = make_substance("Benzaldehyde")
        sid = str(sub.pk)
        v1 = make_vessel(self.kl, substance=sub, source="bought",
                         supplier=sup1, amount="10")
        make_vessel(self.kl, substance=sub, source="bought",
                    supplier=sup2, amount="20")

        for query in ("lab a", "labor a"):
            with self.subTest(q=query):
                rows = row_map(page(self.client.get(f"{CHEMICALS}?q={query}")))
                self.assertEqual(list(rows), [sid])

        rows = row_map(page(self.client.get(CHEMICALS)))
        self.assertEqual(rows[sid]["Lieferanten"].text(), "Labor A +1")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_rows = row_map(page(self.client.get(CHEMICALS)))
        self.assertEqual(en_rows[sid]["Suppliers"].text(), "Lab A +1")

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        filtered = row_map(page(self.client.get(
            f"{CHEMICALS}?supplier={sup1.pk}")))
        self.assertIn("10", filtered[sid]["Menge"].text())
        self.assertEqual(filtered[sid]["Lieferanten"].text(), "Labor A")
        self.assertEqual(v1.batch.supplier, sup1)

    def test_vessel_list_shows_shown_label(self) -> None:
        sup = make_supplier("English Sup", label_de="Deutscher Lief")
        b = make_batch(self.kl, "Acetophenone", source="bought", supplier=sup,
                       supplier_batch="V-1")
        make_vessel(self.kl, b)
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        _, de_rows = table(page(self.client.get(VESSELS)))
        self.assertEqual(de_rows[0]["Herkunft"].text(), "Deutscher Lief")
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        _, en_rows = table(page(self.client.get(VESSELS)))
        self.assertEqual(en_rows[0]["Source"].text(), "English Sup")

    def test_change_histories_show_current_label_and_dash_when_deleted(
            self) -> None:
        weber = make_recipient("Weber group", label_de="AK Weber")
        prod = make_recipient("Production", label_de="Produktion")
        item = self.item("CH-0012", quantity=5)
        note = self.deliver(item, 1, recipient=prod, number="LS-001")
        first_edit = self.client.post(note_url(note, "edit"), {
            "number": "LS-001", "recipient": str(weber.pk), "note": ""})
        self.assertEqual(first_edit.status_code, 302)
        self.client.post(note_url(note, "edit"), {
            "number": "LS-001", "recipient": str(prod.pk), "note": ""})
        weber.label_de = "AK Weber (alt)"
        weber.save()

        first = history_entries(page(self.client.get(note_url(note))))
        self.assertIn("AK Weber (alt)", first[0].changes[0])
        self.assertIn("Produktion", first[0].changes[0])
        self.assertLess(first[0].changes[0].index("AK Weber (alt)"),
                        first[0].changes[0].index("Produktion"))

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_first = history_entries(page(self.client.get(note_url(note))))
        self.assertIn("Weber group", en_first[0].changes[0])
        self.assertIn("Production", en_first[0].changes[0])

        weber.delete()
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        second = history_entries(page(self.client.get(note_url(note))))
        self.assertIn("–", second[0].changes[0])
        self.assertIn("Produktion", second[0].changes[0])
        self.assertLess(second[0].changes[0].index("–"),
                        second[0].changes[0].index("Produktion"))

        tci = make_supplier("TCI", label_de="TCI DE")
        sigma = make_supplier("Sigma", label_de="Sigma DE")
        batch = make_batch(self.kl, "CH-0012", source="bought", supplier=tci)
        self.client.post(batch_url(batch, "edit"), {
            "supplier": str(sigma.pk), "supplier_article_number": "",
            "supplier_batch": "", "date": "", "note": ""})
        tci.label_de = "TCI (alt)"
        tci.save()
        b_hist = history_entries(page(self.client.get(batch_url(batch))))
        self.assertIn("TCI (alt)", b_hist[0].changes[0])
        self.assertIn("Sigma DE", b_hist[0].changes[0])
        tci.delete()
        b_hist2 = history_entries(page(self.client.get(batch_url(batch))))
        self.assertIn("–", b_hist2[0].changes[0])
        self.assertIn("Sigma DE", b_hist2[0].changes[0])


class OverviewAndPlanningTests(OverviewCase):
    """Tests of overview recipient ranking by record and planning order
    keys by kind and record (task 2.4)."""

    def test_overview_recipients_by_record_and_shown_label(self) -> None:
        item = self.item("CH-0012", quantity=20)
        w1 = make_recipient("Weber 1", label_de="AK Weber 1")
        w2 = make_recipient("Weber 2", label_de="AK Weber 2")
        self.deliver(item, 3, date(2026, 5, 1), recipient=w1)
        self.deliver(item, 2, date(2026, 5, 2), recipient=w2)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="de"))
        _, de_rows = widget_grid(widget(self.get(), "Empfänger 2026"))
        self.assertEqual(
            [(r["Empfänger"].text(), r["Gebinde"].text()) for r in de_rows],
            [("AK Weber 1", "3"), ("AK Weber 2", "2")])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        _, en_rows = widget_grid(widget(self.get(), "Recipients in 2026"))
        self.assertEqual(
            [(r["Recipient"].text(), r["Containers"].text()) for r in en_rows],
            [("Weber 1", "3"), ("Weber 2", "2")])

    def test_two_recipient_records_with_distinct_labels_are_two_orders(
            self) -> None:
        item = self.item("NV-1", "NV-1", "1", "mg", 50)
        batch = self.batch("NV-1", number="B1")
        w1 = make_recipient("AK Weber 1")
        w2 = make_recipient("AK Weber 2")
        self.open_delivery(item, 1, date(2026, 8, 1), batch=batch,
                           recipient=w1)
        self.open_delivery(item, 1, date(2026, 8, 1), batch=batch,
                           recipient=w2)
        self.assertEqual(self.forecast("NV-1").entry(item).rhythm.past_year,
                         2)

    def test_historical_note_and_recipient_with_same_id_never_merge(
            self) -> None:
        item = self.item("NV-1", "NV-1", "1", "mg", 50)
        batch = self.batch("NV-1", number="B1")
        Recipient = _recipient_model()
        note = historical_note(
            self.kl, date=date(2026, 8, 2), lines=[(item, batch, 1)])
        twin_recipient = Recipient.objects.create(
            pk=note.pk, label="Same ID")
        self.open_delivery(item, 1, date(2026, 8, 2), batch=batch,
                           recipient=twin_recipient)
        self.assertEqual(self.forecast("NV-1").entry(item).rhythm.past_year,
                         2)


@pytest.mark.demo_data
class DemoDataTests(TestCase):
    """Tests of recipients and suppliers in ``demo_data`` (task 3.1)."""

    def test_recipients_and_suppliers_in_demo_and_replace(self) -> None:
        Recipient = _recipient_model()
        Supplier = _supplier_model()
        seed_once(DAY)
        de_recipients = list(Recipient.objects.order_by("label", "id")
                             .values_list("label", "label_de"))
        de_suppliers = list(Supplier.objects.order_by("label", "id")
                            .values_list("label", "label_de"))
        self.assertTrue(de_recipients)
        self.assertTrue(de_suppliers)
        for label, label_de in de_recipients:
            with self.subTest(recipient=label):
                self.assertTrue(label)
                self.assertTrue(label_de)
        for term in (*Recipient.objects.all(), *Supplier.objects.all()):
            history = term.history.get()
            self.assertEqual(history.history_type, "+")
            self.assertIsNotNone(history.history_user)
            self.assertLessEqual(history.history_date.date(), DAY)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        make_recipient("Obsolete", label_de="Veraltet")
        make_supplier("Obsolete")
        with frozen(noon(DAY)):
            run("--replace")
        self.assertFalse(Recipient.objects.filter(label="Obsolete").exists())
        self.assertFalse(Supplier.objects.filter(label="Obsolete").exists())
        self.assertEqual(
            list(Recipient.objects.order_by("label", "id").values_list(
                "label", "label_de")),
            de_recipients)
        self.assertEqual(
            list(Supplier.objects.order_by("label", "id").values_list(
                "label", "label_de")),
            de_suppliers)

    def test_recipient_or_supplier_alone_counts_as_lab_data(self) -> None:
        for maker, model in ((make_recipient, _recipient_model()),
                             (make_supplier, _supplier_model())):
            with self.subTest(model=model.__name__):
                term = maker("Existing")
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
                term.delete()
                model.history.all().delete()


class DiagramTests(unittest.TestCase):
    """Tests of ``inventory_recipient``, ``inventory_supplier`` and the
    three foreign keys in the database diagram (task 3.2)."""

    def test_recipient_and_supplier_tables_and_fks_in_diagram(self) -> None:
        schema = sd.collect()
        tables = {t.name: t for t in schema.tables}
        for name, hist in (
                ("inventory_recipient", "inventory_historicalrecipient"),
                ("inventory_supplier", "inventory_historicalsupplier")):
            with self.subTest(table=name):
                self.assertIn(name, tables)
                self.assertEqual([c.name for c in tables[name].columns],
                                 ["id", "label", "label_de"])
                self.assertEqual(tables[name].history, hist)

        for tbl_name, col_name, target in (
                ("inventory_deliverynote", "recipient_id",
                 "inventory_recipient"),
                ("inventory_movement", "recipient_id",
                 "inventory_recipient"),
                ("inventory_batch", "supplier_id", "inventory_supplier")):
            with self.subTest(column=f"{tbl_name}.{col_name}"):
                cols = {c.name: c for c in tables[tbl_name].columns}
                fk = cols[col_name]
                self.assertEqual(
                    (fk.key, fk.type, fk.nullable, fk.ref, fk.on_delete),
                    ("FK", "bigint", True, target, "PROTECT"))
