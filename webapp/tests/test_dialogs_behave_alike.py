"""Server contracts for dialog sessions, mode forms and inline actions."""

from django.template.loader import render_to_string
from django.test import Client, SimpleTestCase
from django.utils.translation import override

from inventory.models import Batch, Movement, Vessel, VesselMovement

from . import PASSWORD, make_article, make_supplier, page, parse
from .inventory_support import (
    HISTORICAL_NOTE, LIST, NEW_ARTICLE, NEW_BATCH, NEW_ITEM, NEW_OPEN, TODAY,
    FormCase, batch_data, snapshot,
)
from .registry_support import NEW_SUBSTANCE
from .test_inventory_dialogs import LOGIN, DialogCase, current
from .test_vessel_receipt_shortcuts import NEW_VESSEL, SUBDIALOG


class DialogNoticeTemplateTests(SimpleTestCase):

    def test_notice_copy_and_login_link_are_translated_in_the_shell(
            self) -> None:
        for language, failed, session, sign_in in (
                ("de", "Speichern fehlgeschlagen", "Sitzung abgelaufen",
                 "In neuem Tab anmelden"),
                ("en", "Saving failed", "Session expired",
                 "Sign in in a new tab")):
            with override(language):
                shell = parse(render_to_string("orgsyndb_web/base.html"))
                for kind, title in (("failed", failed), ("session", session)):
                    template = shell.find("template",
                                          id=f"lab-dialog-notice-{kind}")
                    self.assertIsNotNone(template)
                    self.assertIn(title, template.text())
                    if kind == "session":
                        link = template.find(
                            "a", href="/lab/accounts/login/?next=/lab/",
                            target="_blank")
                        self.assertIsNotNone(link)
                        self.assertEqual(link.text(), sign_in)


class DialogSessionTests(DialogCase):

    def test_retry_after_signing_in_books_once_with_the_rotated_token(
            self) -> None:
        """Scenario: Signed out before saving."""
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.kl)
        headers = current(LIST)
        url = self.urls()["fill"]
        loaded = client.get(LIST)
        self.assertEqual(loaded.status_code, 200)
        form = client.get(url, **headers)
        self.assertEqual(form.status_code, 200)
        token = page(form).find("input", name="csrfmiddlewaretoken")
        self.assertIsNotNone(token)
        old_token = token.attrs["value"]
        old_cookie = client.cookies["csrftoken"].value
        data = self.valid_posts()["fill"]
        before = snapshot()

        session = client.session
        session.flush()
        expired = client.post(url, {
            **data, "csrfmiddlewaretoken": old_token,
        }, **headers)
        self.assertEqual(snapshot(), before)

        self.assertEqual(client.get(LOGIN).status_code, 200)
        signed_in = client.post(LOGIN, {
            "username": "kl", "password": PASSWORD,
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            "next": "/lab/",
        })
        self.assertRedirects(signed_in, "/lab/", fetch_redirect_response=False)
        cookie = client.cookies["csrftoken"].value
        self.assertNotEqual(cookie, old_cookie)
        self.assertEqual(client.post(url, {
            **data, "csrfmiddlewaretoken": old_token,
        }, **headers).status_code, 403)
        self.assertEqual(snapshot(), before)

        saved = client.post(url, {
            **data, "csrfmiddlewaretoken": cookie,
        }, **headers)
        self.assertEqual(saved.status_code, 204)
        self.assertIn("lab-saved", saved["HX-Trigger"])
        self.assertEqual(self.target.movements.filter(
            kind=Movement.Kind.FILLING).count(), 1)
        self.target.refresh_from_db()
        self.assertEqual(self.target.quantity, 4)
        self.assertEqual(expired.status_code, 401)
        self.assertEqual(expired.content, b"")
        self.assertNotIn("HX-Redirect", expired.headers)

    def test_signed_out_subdialog_get_returns_empty_401(self) -> None:
        """Scenario: Signed out before opening a sub-dialog."""
        before = snapshot()
        self.client.logout()
        response = self.client.get(NEW_SUBSTANCE, **SUBDIALOG)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.content, b"")
        self.assertNotIn("HX-Redirect", response.headers)
        self.assertEqual(snapshot(), before)


class DialogFormMarkupTests(FormCase):

    def test_each_inline_subdialog_link_has_its_own_or_label(self) -> None:
        item = self.item("CH-0012")
        for url, labels in (
                (NEW_BATCH, {"Neue Substanz", "Neuer Lieferant"}),
                (NEW_ARTICLE, {"Neue Substanz"}),
                (NEW_ITEM, {"Neuer Artikel"}),
                (NEW_VESSEL, {"Neue Charge"}),
                (f"{NEW_OPEN}?item={item.pk}",
                 {"Neuer Empfänger", "Neue Charge"}),
                (f"{HISTORICAL_NOTE}?item={item.pk}", {"Neue Charge"})):
            root = page(self.client.get(url))
            links = root.find_all("a", attrs={"data-subdialog": True})
            self.assertEqual({link.text() for link in links}, labels)
            for link in links:
                self.assertIn("lab-button--new", link.classes, url)
                wrapper = link.parent
                self.assertIn("lab-action-new", wrapper.classes, url)
                label = wrapper.find("span", cls="lab-action-or")
                self.assertIsNotNone(label, url)
                self.assertEqual(label.text(), "oder", url)
                self.assertEqual(wrapper.find_all("a"), [link], url)
            if url.startswith((NEW_OPEN, HISTORICAL_NOTE)):
                template = root.find(
                    "template", attrs={"data-delivery-rows-target":
                                       "template"})
                self.assertIsNotNone(template)
                self.assertIsNotNone(template.find(
                    "a", cls="lab-button--new",
                    attrs={"data-subdialog": "batch"}))

    def test_declared_sections_render_their_headings(self) -> None:
        make_article(self.cinnamic, "CH-0012")
        for url, expected in (
                (NEW_BATCH, ["Herkunft", "Erstes Gefäß & Notizen"]),
                (NEW_VESSEL, ["Modus", "Zielgefäß"]),
                (NEW_ITEM, ["Größe & Anfangsbestand",
                            "Zuordnung & Lagerung"])):
            form = page(self.client.get(url)).find("main").find(
                "form", method="post")
            self.assertIsNotNone(form)
            sections = form.find_all(cls="lab-section")
            self.assertEqual(len(sections), len(expected))
            for section, label in zip(sections, expected):
                scope = (form if "lab-section--mode" in section.classes
                         else section)
                self.assertIn(label, [node.text() for node in scope.walk()
                                      if node.tag not in (
                                          "input", "select", "option")])


class ModeSubmissionTests(FormCase):

    def test_each_batch_source_saves_without_inactive_fields(self) -> None:
        supplier = make_supplier("sigma", "Sigma-Aldrich")
        defaults = batch_data()
        common = {name: defaults[name] for name in (
            "substance", "date", "note", "amount", "unit", "location",
        )}
        for source, active in (
                ("made", {"number": "KL0501"}),
                ("bought", {"supplier": supplier.key})):
            done = self.client.post(NEW_BATCH, {
                **common, **active, "source": source,
            })
            self.assertEqual(done.status_code, 302)
            batch = Batch.objects.get(source=source)
            self.assertEqual(batch.number, active.get("number", ""))
            self.assertEqual(batch.supplier,
                             supplier if source == "bought" else None)

    def test_each_vessel_mode_saves_without_inactive_fields(self) -> None:
        batch = self.batch("CH-0012", number="KL0412")
        source = self.vessel(batch=batch, amount="50")
        for mode, active, movement in (
                ("transfer", {"source": source.pk, "date": TODAY.isoformat()},
                 VesselMovement.Kind.TRANSFER_IN),
                ("opening", {"batch": batch.pk, "unit": "mg"},
                 VesselMovement.Kind.OPENING)):
            existing = list(Vessel.objects.values_list("pk", flat=True))
            done = self.client.post(NEW_VESSEL, {
                **active, "mode": mode, "amount": "5",
            })
            self.assertEqual(done.status_code, 302)
            vessel = Vessel.objects.exclude(pk__in=existing).get()
            self.assertEqual(vessel.batch, batch)
            self.assertEqual(vessel.amount, 5)
            self.assertEqual(vessel.movements.get().kind, movement)
        source.refresh_from_db()
        self.assertEqual(source.amount, 45)
