"""Form-dialog POST handlers require and accept the form's CSRF token."""

from typing import Any
from urllib.parse import urlsplit

from django.conf import settings
from django.test import Client, TestCase
from django.utils import timezone
from inventory.models import Article, DeliveryNote, Vessel
from journal.models import Notebook
from registry.models import Substance
from tasks.models import Task

from . import (
    make_batch,
    make_class,
    make_group,
    make_item,
    make_substance,
    make_user,
    page,
    task_form_data,
)
from .inventory_support import HISTORICAL_NOTE, NEW_ARTICLE, note_data
from .journal_support import NEW_NOTEBOOK
from .planning_support import NEW_TASK
from .registry_support import NEW_SUBSTANCE, term_url, vocabulary_model


class DialogCsrfTests(TestCase):

    def setUp(self) -> None:
        self.user = make_user("klar", "KL")
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)

    def assert_dialog_csrf(self, url: str, data: dict[str, Any],
                           records: Any) -> None:
        headers = {"HX-Request": "true", "HX-Target": "div#lab-dialog-body"}
        form = self.client.get(url, headers=headers)
        self.assertEqual(form.status_code, 200)
        rendered = page(form).find("form", method="post")
        self.assertIsNotNone(rendered)
        field = rendered.find("input", name="csrfmiddlewaretoken")
        self.assertIsNotNone(field)
        self.assertTrue(field.get("value"))
        self.assertIn(settings.CSRF_COOKIE_NAME, self.client.cookies)
        action = rendered.get("action")
        self.assertEqual(urlsplit(action).path, urlsplit(url).path)

        self.assertFalse(records.exists())
        denied = self.client.post(action, data, headers=headers)
        self.assertEqual(denied.status_code, 403)
        self.assertFalse(records.exists())

        # Send the rendered token in the dialog POST body.
        approved = self.client.post(
            action, {**data, "csrfmiddlewaretoken": field.get("value")},
            headers=headers)
        self.assertEqual(approved.status_code, 204, approved.content[:500])
        self.assertEqual(records.count(), 1)

    def test_create_task(self) -> None:
        """Form dialogs: the task POST enforces CSRF."""
        substance = make_substance("aspirin", "Aspirin")
        self.assert_dialog_csrf(NEW_TASK, task_form_data(),
                                Task.objects.filter(substance=substance))

    def test_create_substance(self) -> None:
        """Form dialogs: the registry substance POST enforces CSRF."""
        group = make_group("reagents")
        chemical_class = make_class("ketones")
        self.assert_dialog_csrf(NEW_SUBSTANCE, {
            "key": "ethyl-acetate", "name": "Ethyl acetate",
            "group": group.key, "chemical_classes": [chemical_class.key],
        }, Substance.objects.filter(key="ethyl-acetate"))

    def test_create_vocabulary_term(self) -> None:
        """Form dialogs: the vocabulary term POST enforces CSRF."""
        vocabulary = "chemical-classes"
        self.assert_dialog_csrf(term_url(vocabulary, "new"), {
            "key": "ethers", "label": "Ethers", "label_de": "Ether",
        }, vocabulary_model(vocabulary).objects.filter(key="ethers"))

    def test_create_notebook(self) -> None:
        """Form dialogs: the journal notebook POST enforces CSRF."""
        self.assert_dialog_csrf(NEW_NOTEBOOK, {
            "code": "KL-2", "user": self.user.pk, "note": "Probe",
        }, Notebook.objects.filter(code="KL-2"))

    def test_create_article(self) -> None:
        """Form dialogs: the inventory article POST enforces CSRF."""
        substance = make_substance("aceton", "Aceton")
        self.assert_dialog_csrf(NEW_ARTICLE, {
            "substance": substance.key, "article_number": "CH-0001",
        }, Article.objects.filter(
            substance=substance, article_number="CH-0001"))

    def test_create_historical_note(self) -> None:
        """Form dialogs: the delivery note POST enforces CSRF."""
        item = make_item(self.user, "CH-0012")
        batch = make_batch(self.user, number="KL0412",
                           substance=item.article.substance)
        self.assert_dialog_csrf(
            HISTORICAL_NOTE,
            note_data((item, 2, batch), date=timezone.localdate().isoformat()),
            DeliveryNote.objects.filter(number="LS-001", historical=True))

    def test_create_vessel(self) -> None:
        """Form dialogs: the vessel POST enforces CSRF."""
        batch = make_batch(self.user, number="KL0412")
        self.assert_dialog_csrf("/lab/inventory/vessels/new/", {
            "mode": "opening", "batch": str(batch.pk),
            "amount": "5", "unit": "mg",
        }, Vessel.objects.filter(batch=batch, amount=5))
