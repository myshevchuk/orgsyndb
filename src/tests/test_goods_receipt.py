"""Goods receipt and the source of a new inventory batch."""

from django.http import HttpResponse

from inventory.models import Batch

from . import (context_form, field_value, make_order, make_supplier, page,
               run_of)
from .inventory_support import NEW_BATCH, FormCase, batch_data, batch_url

RECEIPT = f"{NEW_BATCH}?source=bought"
SUPPLIER_FIELDS = ("supplier", "supplier_article_number", "supplier_batch")


class GoodsReceiptTests(FormCase):

    def assert_receipt(self, response: HttpResponse) -> None:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertEqual(root.find("h1").text(), "Wareneingang")
        self.assertIsNone(root.find(cls="lab-mode-switch"))
        for name in ("source", "number", "journal_entry"):
            with self.subTest(field=name):
                self.assertIsNone(root.find(
                    ("input", "select", "textarea"), name=name))
        for name in SUPPLIER_FIELDS:
            with self.subTest(field=name):
                control = root.find(("input", "select"), name=name)
                self.assertIsNotNone(control)
                node = control
                while node is not None and node.tag != "form":
                    self.assertNotIn("data-show-when-field", node.attrs)
                    self.assertNotIn("data-show-when-value", node.attrs)
                    node = node.parent

    def test_receipt_hides_source_even_though_step_takes_precedence(
            self) -> None:
        run = run_of(make_order(self.kl, self.cinnamic, stages=1
                                ).stages.get())
        step_form = self.client.get(f"{RECEIPT}&run={run.pk}")
        self.assertEqual(step_form.status_code, 200)
        root = page(step_form)
        self.assertIn("Neue Charge", root.find("h1").text())
        source = root.find("input", name="source", type="hidden")
        self.assertIsNotNone(source)
        self.assertEqual(source.get("value"), "made")
        self.assertEqual(root.find_all(attrs={"name": "source"}), [source])
        self.assertIsNone(root.find(cls="lab-mode-switch"))
        for name in SUPPLIER_FIELDS:
            self.assertIsNone(root.find(attrs={"name": name}))
        self.assertEqual(field_value(root, "run"), str(run.pk))

        self.assert_receipt(self.client.get(RECEIPT))

    def test_receipt_ignores_a_posted_made_source_and_number(self) -> None:
        supplier = make_supplier("Sigma")
        response = self.client.post(RECEIPT, batch_data(
            source="made", number="KL0412", supplier=str(supplier.pk),
            supplier_article_number="C80857", supplier_batch="MKCK1234"))
        self.assertEqual(response.status_code, 302)
        batch = Batch.objects.get()
        self.assertRedirects(response, batch_url(batch),
                             fetch_redirect_response=False)
        self.assertEqual(
            (batch.source, batch.number, batch.supplier,
             batch.supplier_article_number, batch.supplier_batch),
            ("bought", "", supplier, "C80857", "MKCK1234"))

    def test_receipt_validation_retry_keeps_receipt_fields(self) -> None:
        response = self.client.post(RECEIPT, batch_data(
            source="made", date="invalid", supplier_batch="MKCK1234"))
        self.refused(response, "date")
        self.assertFalse(Batch.objects.exists())
        root = page(response)
        self.assertEqual(field_value(root, "supplier_batch"), "MKCK1234")
        self.assert_receipt(response)

    def test_plain_batch_retry_keeps_its_bought_choice(self) -> None:
        response = self.client.post(NEW_BATCH, batch_data(
            source="bought", number="KL0412", substance=""))
        self.refused(response, "substance")
        self.assertFalse(Batch.objects.exists())
        root = page(response)
        chosen = root.find("input", name="source", type="radio",
                           checked=True)
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen.get("value"), "bought")
        self.assertEqual(root.find("h1").text(), "Neue Charge")
        saved = self.client.post(NEW_BATCH, batch_data())
        self.assertEqual(saved.status_code, 302)
        self.assertEqual(Batch.objects.get().source, "made")
