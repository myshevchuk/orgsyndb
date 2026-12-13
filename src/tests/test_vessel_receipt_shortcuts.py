"""Tests for vessel creation, goods receipts and their related forms."""

import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from django.http import HttpResponse

from collection.models import Role
from inventory import bookings
from inventory.models import (
    Batch, StoragePlace, Supplier, Vessel, VesselMovement,
)
from tasks.models import Order
from vocabulary.models import ReactionType

from django.test import override_settings

from . import (Element, context_form, field_value, make_article, make_group,
               make_order, make_place, make_substance, order_form_data,
               order_url, page, sent_messages)
from .collection_support import (
    make_entry, make_entry_substance, make_procedure,
)
from .inventory_support import (
    LIST, NEW_BATCH, TODAY, VESSELS, FormCase, batch_data, item_url,
    vessel_url,
)
from .journal_support import entry_of, make_notebook
from .main_lists_support import must_outer_split
from .registry_support import NEW_SUBSTANCE, term_url
from .order_support import NEW as NEW_ORDER
from .test_inventory_detail import detail_url
from .test_inventory_dialogs import CONTROLS, HTMX, heading_of, vary_of

BULK = f"{LIST}bulk/"
NEW_VESSEL = f"{VESSELS}new/"
NEW_SUPPLIER = term_url("suppliers", "new")
SUBDIALOG = {**HTMX, "HTTP_HX_TARGET": "div#lab-subdialog-body"}
BOUGHT_FIELDS = ("supplier", "supplier_article_number", "supplier_batch")
MADE_FIELDS = ("number", "journal_entry")


def options(root: Element, field: str) -> dict[str, Element]:
    select = root.find("select", name=field)
    assert select is not None, f"form has no {field} select"
    return {option.attrs["value"]: option
            for option in select.find_all("option") if option.get("value")}


class ShortcutFormCase(FormCase):

    def get_form(self, url: str, **headers: str) -> Element:
        response = self.client.get(url, **headers)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        form = (root.find("main") or root).find("form", method="post")
        self.assertIsNotNone(form)
        return form

    def assert_cancel(self, form: Element, target: str) -> None:
        cancel = form.find("p", cls="lab-buttons").find("a", href=target)
        self.assertIsNotNone(cancel)
        self.assertEqual(cancel.text(), "Abbrechen")

    def assert_condition(self, form: Element, field: str, driver: str,
                         value: str, *, hidden: bool) -> Element:
        wrapper = next(
            (node for node in form.find_all(cls="lab-field")
             if node.find(CONTROLS, name=field) is not None), None)
        self.assertIsNotNone(wrapper, f"no wrapper for {field}")
        self.assertEqual(wrapper.get("data-show-when-field"), driver)
        self.assertEqual(wrapper.get("data-show-when-value"), value)
        self.assertEqual("hidden" in wrapper.attrs, hidden, field)
        return wrapper

    def assert_branch(self, form: Element, driver: str, mode: str,
                      fields: tuple[str, ...], *, active: bool) -> Element:
        section = form.find("div", cls="lab-section--mode",
                            attrs={"data-mode-field": driver})
        self.assertIsNotNone(section)
        self.assertIn("lab-section", section.classes)
        branch = section.find("div", attrs={"data-mode-branch": mode})
        self.assertIsNotNone(branch)
        self.assertEqual("inert" in branch.attrs, not active)
        self.assertEqual(branch.get("aria-hidden") == "true", not active)
        for field in fields:
            self.assertIsNotNone(branch.find(CONTROLS, name=field), field)
        return branch

    def saved_event(self, response: HttpResponse) -> dict:
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        return json.loads(response["HX-Trigger"])["lab-saved"]


class VesselShortcutTests(ShortcutFormCase):

    def setUp(self) -> None:
        super().setUp()
        make_article(self.cinnamic, "CH-0012")
        self.batch_record = self.batch("CH-0012", number="KL0412")

    def assert_mode(self, form: Element, mode: str) -> None:
        switch = form.find(cls="lab-mode-switch")
        self.assertIsNotNone(switch)
        radios = switch.find_all("input", name="mode", type="radio")
        self.assertEqual(len(radios), 2)
        self.assertEqual(form.find_all(attrs={"name": "mode"}), radios)
        self.assertEqual([r.get("value") for r in radios
                          if "checked" in r.attrs], [mode])
        self.assertIn("conditional-fields",
                      form.attrs["data-controller"].split())
        for value, fields in (("transfer", ("source", "date")),
                              ("opening", ("batch",))):
            branch = self.assert_branch(form, "mode", value, fields,
                                        active=mode == value)
            self.assertIsNone(branch.find(CONTROLS, name="unit"))
        self.assert_condition(form, "unit", "mode", "opening",
                              hidden=mode != "opening")
        for field in ("amount", "location", "note"):
            self.assertIsNotNone(form.find(CONTROLS, name=field))

    def test_bulk_scope_limits_sources_and_batches(self) -> None:
        flask = self.vessel(batch=self.batch_record, unit="g", amount="4",
                            flask=True)
        empty = self.vessel(batch=self.batch_record, amount="0")
        other = self.vessel(substance=make_substance("Acetophenone"))
        form = self.get_form(f"{NEW_VESSEL}?scope=bulk")
        self.assert_mode(form, "transfer")
        radios = form.find_all("input", name="mode", type="radio")
        modes = {radio.get("value"): radio.closest("label")
                 for radio in radios}
        self.assertEqual(set(modes), {"transfer", "opening"})
        self.assertEqual(modes["transfer"].text(),
                         "Aus Gefäß / Kolben umfüllen")
        self.assertEqual(modes["opening"].text(),
                         "Neuer Bestand zu bestehender Charge")
        self.assertEqual(field_value(form, "date"), TODAY.isoformat())
        self.assert_cancel(form, BULK)
        sources = options(form, "source")
        self.assertEqual(set(sources), {str(flask.pk)})
        label = sources[str(flask.pk)].text()
        for text in ("(E)-Zimtsäure", f"#{flask.pk}", "Kolben", "4 g"):
            self.assertIn(text, label)
        self.assertEqual(set(options(form, "batch")),
                         {str(self.batch_record.pk)})
        form = self.get_form(NEW_VESSEL)
        self.assert_cancel(form, VESSELS)
        self.assert_mode(form, "transfer")
        self.assertEqual(set(options(form, "source")),
                         {str(flask.pk), str(other.pk)})
        self.assertNotIn(str(empty.pk), options(form, "source"))
        self.assertIn(str(other.batch_id), options(form, "batch"))

    def test_no_open_source_in_scope_defaults_to_opening(self) -> None:
        self.vessel(batch=self.batch_record, amount="0")
        self.assert_mode(self.get_form(NEW_VESSEL), "opening")
        self.vessel(substance=make_substance("Acetophenone"))
        url = f"{NEW_VESSEL}?scope=bulk"
        self.assert_mode(self.get_form(url), "opening")
        self.assert_mode(self.get_form(f"{url}&mode=transfer"), "transfer")

    def test_opening_override_offers_a_scoped_batch_subdialog(self) -> None:
        self.vessel(batch=self.batch_record)
        url = f"{NEW_VESSEL}?scope=bulk&mode=opening"
        form = self.get_form(url, **HTMX)
        self.assert_mode(form, "opening")
        badge = form.find(attrs={"data-vessel-unit-target": "unit"})
        self.assertIsNotNone(badge)
        self.assertIn("hidden", badge.attrs)
        link = form.find("a", attrs={"data-subdialog": True})
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Neue Charge")
        target = urlsplit(link.attrs["href"])
        self.assertEqual(target.path, NEW_BATCH)
        self.assertEqual(parse_qs(target.query), {
            "scope": ["bulk"], "no_vessel": ["1"], "next": [url],
        })
        child = self.get_form(link.attrs["href"], **SUBDIALOG)
        self.assertEqual(set(options(child, "substance")),
                         {str(self.cinnamic.pk)})
        self.assertIsNone(self.get_form(url, **SUBDIALOG).find(
            "a", attrs={"data-subdialog": True}))

    def test_transfer_conserves_mass_and_ignores_opening_inputs(self) -> None:
        flask = self.vessel(batch=self.batch_record, unit="g", amount="4",
                            flask=True)
        fridge = make_place("Fridge 1", label_de="Kühlschrank 1")
        response = self.client.post(f"{NEW_VESSEL}?scope=bulk", {
            "mode": "transfer", "source": flask.pk, "amount": "1,5",
            "batch": "not-a-batch", "unit": "not-a-unit",
            "location": str(fridge.pk), "date": TODAY.isoformat(),
            "note": "Reserve",
        })
        target = Vessel.objects.get(batch=self.batch_record, flask=False)
        self.assertRedirects(response, vessel_url(target),
                             fetch_redirect_response=False)
        flask.refresh_from_db()
        self.assertEqual((flask.shown_amount, target.shown_amount),
                         (Decimal("2.5"), Decimal("1.5")))
        self.assertEqual(flask.amount + target.amount, Decimal("4000"))
        self.assertEqual(target.unit, "g")
        self.assertEqual(target.location, fridge)
        out = flask.movements.get(kind=VesselMovement.Kind.TRANSFER_OUT)
        into = target.movements.get()
        self.assertEqual(into.kind, VesselMovement.Kind.TRANSFER_IN)
        self.assertEqual(into.transfer, out)
        self.assertEqual((out.date, into.date, into.note),
                         (TODAY, TODAY, "Reserve"))

    def test_transfer_unit_comes_from_the_selected_source(self) -> None:
        grams = self.vessel(batch=self.batch_record, unit="g")
        moles = self.vessel(batch=self.batch_record, unit="umol")
        response = self.client.post(NEW_VESSEL, {
            "mode": "transfer", "source": moles.pk, "amount": "invalid",
            "date": TODAY.isoformat(),
        })
        self.refused(response, "amount")
        root = page(response)
        form = root.find("main").find("form", method="post")
        self.assertIn("vessel-unit", form.attrs["data-controller"].split())
        sources = options(form, "source")
        self.assertEqual(sources[str(grams.pk)].get("data-unit"), "g")
        self.assertEqual(sources[str(moles.pk)].get("data-unit"), "µmol")
        amount = form.find("div", cls="lab-input-unit")
        self.assertIsNotNone(amount)
        self.assertIsNotNone(amount.find("input", name="amount"))
        badge = amount.find("span", attrs={"data-vessel-unit-target": "unit"})
        self.assertIsNotNone(badge)
        self.assertNotIn("hidden", badge.attrs)
        self.assertEqual(badge.text(), "µmol")

    def test_source_depleted_after_validation_is_refused_at_source(
            self) -> None:
        source = self.vessel(batch=self.batch_record, amount="4")
        transfer = bookings.transfer

        def deplete_then_transfer(user, vessel, **data):
            bookings.correct_vessel(self.ae, source, amount=Decimal("0"),
                                    note="Used up before transfer")
            return transfer(user, vessel, **data)

        vessels = Vessel.objects.count()
        movements = set(VesselMovement.objects.values_list("pk", flat=True))
        with patch.object(bookings, "transfer",
                          side_effect=deplete_then_transfer) as attempt:
            response = self.client.post(NEW_VESSEL, {
                "mode": "transfer", "source": source.pk, "amount": "1",
                "date": TODAY.isoformat(),
            })
        attempt.assert_called_once()
        self.refused(response, "source")
        self.assertNotIn("vessel", context_form(response).errors)
        self.assertEqual(Vessel.objects.count(), vessels)
        correction = VesselMovement.objects.exclude(pk__in=movements).get()
        self.assertEqual((correction.vessel, correction.kind),
                         (source, VesselMovement.Kind.CORRECTION))
        source.refresh_from_db()
        self.assertEqual(source.amount, 0)

    def test_opening_ignores_transfer_inputs_and_selects_the_new_vessel(
            self) -> None:
        response = self.client.post(NEW_VESSEL, {
            "mode": "opening", "batch": self.batch_record.pk,
            "amount": "500", "unit": "mg", "source": "not-a-vessel",
            "date": "not-a-date",
        }, **HTMX)
        event = self.saved_event(response)
        target = self.batch_record.vessels.get()
        self.assertFalse(target.flask)
        self.assertEqual((target.amount, target.unit), (Decimal("500"), "mg"))
        self.assertEqual(target.movements.get().kind,
                         VesselMovement.Kind.OPENING)
        self.assertEqual(event["select"],
                         {"kind": "vessel", "value": target.pk})

    def test_next_sets_cancel_and_the_page_save_redirect(self) -> None:
        target = f"{BULK}?q=Zimt&flask=1"
        url = f"{NEW_VESSEL}?" + urlencode({"next": target})
        self.assert_cancel(self.get_form(url), target)
        response = self.client.post(url, {
            "mode": "opening", "batch": self.batch_record.pk,
            "amount": "0", "unit": "mg",
        })
        self.assertRedirects(response, target, fetch_redirect_response=False)
        self.assertEqual(self.batch_record.vessels.get().amount, 0)

    def test_invalid_mode_fields_and_out_of_scope_records_are_refused(
            self) -> None:
        other = self.vessel(substance=make_substance("Acetophenone"))
        source = self.vessel(batch=self.batch_record)
        empty = self.vessel(batch=self.batch_record, amount="0")
        url = f"{NEW_VESSEL}?scope=bulk"
        cases = (
            ({"mode": "transfer", "amount": "1"}, {"source", "date"}),
            ({"mode": "transfer", "amount": "1", "source": other.pk,
              "date": TODAY.isoformat()}, {"source"}),
            ({"mode": "transfer", "amount": "1", "source": empty.pk,
              "date": TODAY.isoformat()}, {"source"}),
            ({"mode": "transfer", "amount": "1", "source": source.pk,
              "date": (TODAY + timedelta(days=1)).isoformat()}, {"date"}),
            ({"mode": "opening", "amount": "1"}, {"batch", "unit"}),
            ({"mode": "opening", "amount": "1", "batch": other.batch_id,
              "unit": "mg"}, {"batch"}),
            ({"mode": "opening", "amount": "-1",
              "batch": self.batch_record.pk, "unit": "mg"}, {"amount"}),
        )
        for data, errors in cases:
            with self.subTest(data=data):
                response = self.client.post(url, data)
                self.refused(response)
                self.assertEqual(set(context_form(response).errors), errors)
        self.assertEqual(Vessel.objects.count(), 3)
        self.assertEqual(VesselMovement.objects.count(), 3)

    def test_vessel_lists_offer_a_primary_action_and_listen_for_vessels(
            self) -> None:
        self.vessel(batch=self.batch_record)
        for url, href in ((BULK, f"{NEW_VESSEL}?scope=bulk"),
                          (VESSELS, NEW_VESSEL)):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                primary = root.find("a", cls="lab-button--primary", href=href)
                self.assertIsNotNone(primary)
                self.assertEqual(primary.text(), "Neues Gefäß")
                self.assertIn("data-dialog", primary.attrs)
                self.assertEqual(must_outer_split(root).get(
                    "data-master-detail-kind-value"), "vessel")


class ReceiptFormTests(ShortcutFormCase):

    def test_new_batch_hides_bought_fields_and_offers_inline_creation(
            self) -> None:
        url = f"{NEW_BATCH}?substance={self.cinnamic.pk}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        main = page(response).find("main")
        self.assertEqual(heading_of(main), "Neue Charge")
        form = main.find("form", method="post")
        self.assertIn("conditional-fields",
                      form.attrs["data-controller"].split())
        self.assert_branch(form, "source", "bought", BOUGHT_FIELDS,
                           active=False)
        self.assert_branch(form, "source", "made", MADE_FIELDS, active=True)
        links = form.find_all("a", attrs={"data-subdialog": True})
        self.assertEqual({link.text(): urlsplit(link.attrs["href"]).path
                          for link in links}, {
            "Neue Substanz": NEW_SUBSTANCE, "Neuer Lieferant": NEW_SUPPLIER,
        })
        for link in links:
            self.assertEqual(parse_qs(urlsplit(link.attrs["href"]).query),
                             {"next": [url]})

    def test_goods_receipt_prefills_the_substance_and_hides_made_fields(
            self) -> None:
        commercial = make_substance("Benzaldehyde")
        url = f"{NEW_BATCH}?substance={commercial.pk}&source=bought"
        for language, title in (("de", "Wareneingang"),
                                ("en", "Goods receipt")):
            with self.subTest(language=language):
                self.enterContext(
                    override_settings(ORGSYNDB_LANGUAGE=language))
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                main = page(response).find("main")
                self.assertEqual(heading_of(main), title)
                self.assertEqual(field_value(main, "substance"),
                                 str(commercial.pk))
                self.assertIsNone(main.find(attrs={"name": "source"}))
                for field in MADE_FIELDS:
                    self.assertIsNone(main.find(attrs={"name": field}))
                for field in BOUGHT_FIELDS:
                    self.assertIsNotNone(main.find(attrs={"name": field}))

    def test_retry_shows_only_errors_in_the_chosen_source(self) -> None:
        response = self.client.post(NEW_BATCH, batch_data(
            source="bought", supplier="999999", number="x" * 31,
            journal_entry="no-such-entry"))
        self.refused(response, "supplier")
        self.assertEqual(set(context_form(response).errors), {"supplier"})
        main = page(response).find("main")
        self.assertEqual(heading_of(main), "Neue Charge")
        made = self.assert_branch(main, "source", "made", MADE_FIELDS,
                                  active=False)
        self.assertIsNone(made.find(cls="lab-field--error"))
        self.assertFalse(Batch.objects.exists())

    def test_bulk_batch_subdialog_saves_only_a_batch_and_sends_its_key(
            self) -> None:
        make_article(self.cinnamic, "CH-0012")
        commercial = make_substance("Benzaldehyde")
        url = f"{NEW_BATCH}?scope=bulk&no_vessel=1"
        standalone = self.get_form(url)
        self.assertEqual(set(options(standalone, "substance")),
                         {str(self.cinnamic.pk)})
        self.assertEqual(
            [a.text() for a in standalone.find_all(
                "a", attrs={"data-subdialog": True})],
            ["Neuer Lieferant"])
        form = self.get_form(url, **SUBDIALOG)
        self.assertEqual(set(options(form, "substance")),
                         {str(self.cinnamic.pk)})
        for field in ("amount", "unit", "location"):
            self.assertIsNone(form.find(CONTROLS, name=field))
        self.assertFalse(form.find_all("a", attrs={"data-subdialog": True}))
        data = batch_data(amount="500", unit="mg")
        refused = self.client.post(
            url, {**data, "substance": str(commercial.pk)}, **SUBDIALOG)
        self.refused(refused, "substance")
        self.assertFalse(Batch.objects.exists())
        event = self.saved_event(self.client.post(url, data, **SUBDIALOG))
        batch = Batch.objects.get(number=data["number"])
        self.assertFalse(batch.vessels.exists())
        expected = {"batch": batch.pk, "key": str(batch.pk),
                    "label": str(batch),
                    "option_label": f"{batch} · (E)-Zimtsäure",
                    "substance": str(self.cinnamic.pk),
                    "substance_label": "(E)-Zimtsäure"}
        self.assertEqual({key: event[key] for key in expected}, expected)

    def test_step_keeps_its_journal_disabled_and_requires_yield(self) -> None:
        order = make_order(self.kl, self.cinnamic, stages=1, started=TODAY)
        step = order.stages.get()
        make_notebook(user=self.ae)
        step.journal_entry = entry_of("AE-1/9")
        step.save()
        url = f"{NEW_BATCH}?stage={step.pk}&no_vessel=1"
        form = self.get_form(url)
        source = form.find("input", name="source", type="hidden")
        self.assertIsNotNone(source)
        self.assertEqual(source.get("value"), "made")
        self.assertEqual(form.find_all(attrs={"name": "source"}), [source])
        journal = form.find(CONTROLS, name="journal_entry")
        self.assertIsNotNone(journal)
        self.assertIn("disabled", journal.attrs)
        self.assertEqual(field_value(form, "journal_entry"), "AE-1/9")
        for field in BOUGHT_FIELDS:
            self.assertIsNone(form.find(CONTROLS, name=field))
        self.assertFalse(form.find_all("a", attrs={"data-subdialog": True}))
        self.assertIsNotNone(form.find("input", name="amount"))
        self.refused(self.client.post(url, batch_data()), "amount")
        refused = self.client.post(url, batch_data(
            amount="10", source="bought", number=""))
        self.refused(refused, "source")
        self.assertFalse(Batch.objects.exists())


class TermShortcutTests(ShortcutFormCase):

    def test_page_cancel_and_save_use_only_a_local_next(self) -> None:
        receipt = f"{NEW_BATCH}?source=bought"
        for label, next_path, expected in (
                ("Sigma", receipt, receipt),
                ("Merck", "https://example.com/", term_url("suppliers")),
                ("Fisher", "//example.com/", term_url("suppliers"))):
            with self.subTest(next_path=next_path):
                url = NEW_SUPPLIER + "?" + urlencode({"next": next_path})
                self.assert_cancel(self.get_form(url), expected)
                response = self.client.post(url, {"label": label})
                self.assertRedirects(response, expected,
                                     fetch_redirect_response=False)
                self.assertTrue(Supplier.objects.filter(label=label).exists())

    def test_supplier_subdialog_uses_distinct_ids_and_sends_shown_label(
            self) -> None:
        response = self.client.get(NEW_SUPPLIER, **SUBDIALOG)
        self.assertEqual(response.status_code, 200)
        self.assertIn("hx-target", vary_of(response))
        form = page(response).find("form", method="post")
        self.assertEqual(form.get("hx-target"), "#lab-subdialog-body")
        plain = self.get_form(NEW_SUPPLIER, **HTMX)
        for field in ("label", "label_de"):
            self.assertEqual(form.find("input", name=field).get("id"),
                             f"id_sub_{field}")
            self.assertEqual(plain.find("input", name=field).get("id"),
                             f"id_{field}")
        saved = self.client.post(NEW_SUPPLIER, {
            "label": "Sigma Supplies", "label_de": "Sigma DE",
        }, **SUBDIALOG)
        event = self.saved_event(saved)
        supplier = Supplier.objects.get(label="Sigma Supplies")
        self.assertEqual((event["key"], event["label"]),
                         (str(supplier.pk), "Sigma DE"))
        self.assertIn("hx-target", vary_of(saved))
        self.assertEqual(sent_messages(saved), [])
        self.assertIsNone(page(self.client.get(term_url("suppliers"))).find(
            "ul", cls="lab-messages"))

    def test_storage_place_subdialog_sends_its_full_path(self) -> None:
        cabinet = make_place("Cabinet", label_de="Schrank")
        shelf = make_place("Shelf", parent=cabinet, label_de="Fach")
        url = term_url("storage-places", "new")
        form = self.get_form(url, **SUBDIALOG)
        self.assertEqual(form.find("select", name="parent").get("id"),
                         "id_sub_parent")
        saved = self.client.post(url, {
            "label": "Box", "parent": str(shelf.pk),
        }, **SUBDIALOG)
        event = self.saved_event(saved)
        box = StoragePlace.objects.get(label="Box", parent=shelf)
        self.assertEqual((event["key"], event["label"]),
                         (str(box.pk), "Schrank › Fach › Box"))
        self.assertEqual(box.parent, shelf)
        self.assertEqual(sent_messages(saved), [])


class OrderSubstanceShortcutTests(ShortcutFormCase):

    def test_lab_made_options_and_toggle_defaults(self) -> None:
        commercial = make_substance("Benzaldehyde",
                                    group=make_group("Reagents"))
        make_article(self.cinnamic, "CH-0012")
        order = make_order(self.kl, commercial)
        cid = str(commercial.pk)
        for url, selected in ((NEW_ORDER, ""),
                              (f"{NEW_ORDER}?substance={cid}", cid),
                              (order_url(order, "edit"), cid)):
            with self.subTest(url=url):
                form = self.get_form(url)
                self.assertIn("substance-filter",
                              form.attrs["data-controller"].split())
                self.assertEqual(form.find("select", name="substance").get(
                    "data-substance-filter-target"), "select")
                choices = options(form, "substance")
                self.assertEqual(
                    choices[str(self.cinnamic.pk)].get("data-lab-made"), "1")
                self.assertNotIn("data-lab-made", choices[cid].attrs)
                toggle = form.find("input", type="checkbox", name="show_all")
                self.assertIsNotNone(toggle)
                self.assertEqual(toggle.get("data-substance-filter-target"),
                                 "toggle")
                self.assertEqual("checked" in toggle.attrs, bool(selected))
                self.assertEqual(form.find("label", attrs={
                    "for": toggle.get("id"),
                }).text(), "Alle Substanzen anzeigen")
                self.assertEqual(field_value(form, "substance"), selected)

    def test_lab_made_includes_batches_and_live_products(self) -> None:
        root = make_group("Synthesised")
        child = make_group("In-house", parent=root)
        leaf = make_group("In-house intermediates", parent=child)
        subs = {
            "group-root": make_substance("group-root", group=root),
            "group-leaf": make_substance("group-leaf", group=leaf),
            "made-by-batch": make_substance("made-by-batch"),
            "bought-by-batch": make_substance("bought-by-batch"),
        }
        self.batch(substance=subs["made-by-batch"])
        self.batch(substance=subs["bought-by-batch"], source="bought")
        ReactionType.objects.get_or_create(label="Acylation")
        current = make_procedure()
        withdrawn = make_procedure("OSDB-0003", withdrawn=True)
        live_entry = make_entry(current)
        removed_entry = make_entry(current, "c >> d", 2, withdrawn=True)
        for name, entry, role in (
                ("live-product", live_entry, Role.PRODUCT),
                ("live-substrate", live_entry, Role.SUBSTRATE),
                ("removed-product", removed_entry, Role.PRODUCT),
                ("withdrawn-product", make_entry(withdrawn), Role.PRODUCT)):
            subs[name] = make_substance(name)
            make_entry_substance(entry, subs[name], role)
        actual = options(self.get_form(NEW_ORDER), "substance")
        self.assertLessEqual(
            {str(subs[k].pk) for k in ("group-root", "group-leaf",
                                       "live-substrate", "removed-product",
                                       "withdrawn-product",
                                       "bought-by-batch")},
            actual.keys())
        self.assertEqual(
            {key for key, option in actual.items()
             if option.get("data-lab-made") == "1"},
            {str(subs[k].pk) for k in ("made-by-batch", "live-product")})

    def test_commercial_substance_can_be_posted_with_show_all_unchecked(
            self) -> None:
        make_article(self.cinnamic, "CH-0012")
        commercial = make_substance("Benzaldehyde")
        response = self.client.post(NEW_ORDER, order_form_data(
            substance=str(commercial.pk)))
        order = Order.objects.get()
        self.assertEqual(order.substance, commercial)
        self.assertRedirects(response, order_url(order),
                             fetch_redirect_response=False)

    def test_substance_toggle_stays_checked_on_invalid_posts(self) -> None:
        make_article(self.cinnamic, "CH-0012")
        commercial = make_substance("Benzaldehyde")
        for data in ({"substance": str(commercial.pk)},
                     {"substance": str(self.cinnamic.pk), "show_all": "on"}):
            with self.subTest(data=data):
                response = self.client.post(NEW_ORDER, order_form_data(
                    priority="invalid", **data))
                self.refused(response, "priority")
                form = page(response).find("main")
                self.assertEqual(field_value(form, "substance"),
                                 data["substance"])
                self.assertEqual(field_value(form, "show_all"), "on")

    def test_toggle_is_omitted_when_no_substance_is_lab_made(self) -> None:
        form = self.get_form(NEW_ORDER)
        self.assertIsNone(form.find("input", name="show_all"))
        self.assertNotIn("substance-filter",
                         (form.get("data-controller") or "").split())
        self.assertIn(str(self.cinnamic.pk), options(form, "substance"))


class ItemFillShortcutTests(FormCase):

    def test_fill_requires_an_open_vessel_of_the_items_substance(self) -> None:
        item = self.item("CH-0012")
        self.vessel("CH-0012", amount="0")
        self.vessel("CH-0001", amount="50")
        fill = item_url(item, "fill")
        views = ((item_url(item), {}), (detail_url(item), HTMX))
        for has_open_vessel in (False, True):
            if has_open_vessel:
                self.vessel("CH-0012", amount="50")
            for url, headers in views:
                with self.subTest(url=url, has_open_vessel=has_open_vessel):
                    response = self.client.get(url, **headers)
                    self.assertEqual(response.status_code, 200)
                    link = page(response).find("a", href=fill)
                    if has_open_vessel:
                        self.assertIsNotNone(link)
                        self.assertEqual(link.text(), "Abfüllen")
                        self.assertIn("data-dialog", link.attrs)
                    else:
                        self.assertIsNone(link)
