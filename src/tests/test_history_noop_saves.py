"""Change history for a vessel opening and unchanged edit forms."""

import json
from datetime import date
from decimal import Decimal
from typing import Any

from django.contrib.messages import SUCCESS
from django.test import Client
from django.urls import reverse

from inventory.bookings import withdraw

from . import (edit_data, make_category, make_order, make_place,
               make_recipient, make_supplier, order_url, run_of, sent_messages)
from .inventory_support import (FormCase, batch_url, delivery_line,
                                historical_note, item_url, note_url,
                                vessel_url)
from .journal_support import make_notebook, notebook_url
from .registry_support import (REGISTRY, VOCABULARIES, build_registry,
                               substance_url, term_url, vocabulary_model)
from .test_inventory_dialogs import HTMX

SUBDIALOG = {**HTMX, "HTTP_HX_TARGET": "div#lab-subdialog-body"}


class VesselOpeningHistoryTests(FormCase):

    def test_first_withdrawal_records_who_opened_the_bought_vessel(
            self) -> None:
        vessel = self.vessel(source="bought", supplier="sigma")
        step = make_order(self.kl, self.cinnamic, stages=1).stages.get()
        day = date(2026, 11, 2)
        self.assertIsNone(vessel.opened_on)
        before = vessel.history.count()

        withdraw(self.ae, vessel, run=run_of(step), amount=Decimal("5"),
                 date=day)

        vessel.refresh_from_db()
        self.assertEqual(vessel.opened_on, day)
        self.assertEqual(vessel.history.count(), before + 1)
        opening = vessel.history.latest()
        self.assertEqual((opening.history_type, opening.history_user,
                          opening.opened_on), ("~", self.ae, day))

        withdraw(self.kl, vessel, run=run_of(step), amount=Decimal("5"),
                 date=date(2026, 11, 3))
        self.assertEqual(vessel.history.count(), before + 1)

        from inventory.history import history_entries
        entries = history_entries(vessel)
        opened_changes = [
            change for entry in entries for change in entry.changes
            if "02.11.2026" in change.new
        ]
        self.assertTrue(opened_changes)


class UnchangedEditHistoryTests(FormCase):

    def assert_unchanged_save(self, record: Any, url: str, target: str,
                              data: dict) -> None:
        name = record._meta.model_name
        detail = {name: str(record.pk) if name == "substance" else record.pk}
        for mode, headers in (("page", {}), ("dialog", HTMX),
                              ("sub-dialog", SUBDIALOG)):
            with self.subTest(url=url, mode=mode):
                client = Client()
                client.force_login(self.kl)
                before = record.history.count()
                response = client.post(url, data, **headers)
                if mode == "page":
                    self.assertRedirects(response, target,
                                         fetch_redirect_response=False)
                else:
                    self.assertEqual(response.status_code, 204)
                    self.assertEqual(response.content, b"")
                    trigger = json.loads(response.headers["HX-Trigger"])
                    self.assertDictEqual(trigger, {"lab-saved": detail})

                messages = sent_messages(response)
                if mode == "sub-dialog":
                    self.assertEqual(messages, [])
                else:
                    self.assertEqual([msg.level for msg in messages],
                                     [SUCCESS])
                    self.assertTrue(messages[0].message.endswith(
                        " gespeichert."))
                self.assertEqual(record.history.count(), before)

    def test_batch_edit_keeps_its_history(self) -> None:
        made = self.batch(number="KL0412", note="Kept")
        bought = self.batch(source="bought", supplier="Sigma", note="Kept",
                            supplier_article_number="C80857")
        for batch, fields in (
            (made, {"number": made.number, "journal_entry": "",
                    "yield_amount": "", "yield_unit": "g"}),
            (bought, {"supplier": str(bought.supplier_id),
                      "supplier_batch": "",
                      "supplier_article_number":
                      bought.supplier_article_number}),
        ):
            self.assert_unchanged_save(
                batch, batch_url(batch, "edit"), batch_url(batch),
                {**fields, "date": "", "note": batch.note})

    def test_vessel_edit_keeps_its_history(self) -> None:
        made = self.vessel(note="Kept")
        sealed = self.vessel(source="bought", supplier="sigma", note="Kept")
        for vessel, fields in ((made, {}), (sealed, {"opened_on": ""})):
            self.assert_unchanged_save(
                vessel, vessel_url(vessel, "edit"), vessel_url(vessel),
                {**fields, "location": "", "note": vessel.note})

    def test_delivery_note_edit_keeps_its_history(self) -> None:
        item = self.item()
        note = historical_note(
            self.kl, number="LS-001", date=date(2026, 11, 2),
            lines=[delivery_line(item, 1, self.batch())], note="Kept")
        self.assert_unchanged_save(
            note, note_url(note, "edit"), note_url(note),
            {"number": note.number, "recipient": "", "note": note.note})

    def test_notebook_edit_keeps_its_history(self) -> None:
        notebook = make_notebook(user=self.kl, note="Kept")
        self.assert_unchanged_save(
            notebook, notebook_url(notebook.code, "edit"),
            notebook_url(notebook.code),
            {"user": str(self.kl.pk), "note": notebook.note})

    def test_order_edit_keeps_its_history(self) -> None:
        order = make_order(self.kl, self.cinnamic, stages=1, note="Kept")
        self.assert_unchanged_save(
            order, order_url(order,
                             "edit"), order_url(order), edit_data(order))

    def test_substance_edit_keeps_its_history(self) -> None:
        substance = build_registry()["acetophenone"]
        data = {
            "name": substance.name, "name_de": substance.name_de,
            "short_name": substance.short_name,
            "group": str(substance.group_id),
            "chemical_classes": [str(pk) for pk in
                                 substance.chemical_classes.values_list(
                                     "pk", flat=True)],
            "formula": substance.formula, "mw": "", "smiles": substance.smiles,
            "cas": substance.cas, "note": substance.note,
        }
        self.assert_unchanged_save(
            substance, substance_url(substance, "edit"),
            substance_url(substance), data)

    def test_term_edit_keeps_its_history(self) -> None:
        build_registry()
        terms = [
            (vocabulary, vocabulary_model(vocabulary).objects.first()
             or vocabulary_model(vocabulary).objects.create(label="First"))
            for vocabulary in VOCABULARIES
        ]
        terms.extend((
            ("article-categories", make_category("First")),
            ("recipients", make_recipient()),
            ("suppliers", make_supplier()),
            ("storage-places", make_place("First")),
        ))
        for vocabulary, term in terms:
            data = {"label": term.label, "label_de": term.label_de}
            if hasattr(term, "parent_id"):
                data["parent"] = str(term.parent_id) if term.parent_id else ""
            self.assert_unchanged_save(
                term, term_url(vocabulary, term, "edit"),
                f"{REGISTRY}{vocabulary}/", data)

    def test_article_edit_keeps_its_history_alongside_item_edit(self) -> None:
        item = self.item(note="Kept")
        article = item.article
        url = f"/inventory/articles/{article.substance_id}/"
        self.assert_unchanged_save(
            article, f"{url}edit/", url, {"category": ""})
        self.assert_unchanged_save(
            item, item_url(item, "edit"), item_url(item),
            {"status": item.status, "stocked_on": item.stocked_on.isoformat(),
             "place": "", "note": item.note})
