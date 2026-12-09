"""Tests of the inventory forms and their permissions (end-product-
inventory: Inventory forms; web-app: Permissions)."""

import json
from datetime import date
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

from django.db import transaction
from django.test import override_settings

from inventory.models import (
    Article, Batch, DeliveryNote, EnteredConsumption, Item, Movement,
)
from orgsyndb_web.lab_settings import set_setting

from . import (Element, context_form, field_value, make_article, make_category,
               make_place, make_recipient, make_substance, make_user, page,
               sent_messages)
from .inventory_support import (BATCHES, HISTORICAL_NOTE, LIST, MICRO,
                                NEW_ARTICLE, NEW_BATCH, NEW_ITEM, NEW_OPEN,
                                TODAY, VESSELS, FormCase, InventoryCase,
                                batch_data, batch_for, batch_url, fill_data,
                                fresh, historical_line, historical_note,
                                item_data, item_url, movement_url,
                                newest_movement, note_data, note_url,
                                open_data, snapshot, vessel_url)
from .registry_support import NEW_SUBSTANCE


def form_names(root, anchor: str) -> set[str]:
    """The names of the controls of the form that holds ``anchor``."""
    form = root.find(("input", "select", "textarea"), name=anchor
                     ).closest("form")
    return {e.get("name") for e in
            form.find_all(("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in ("submit", "button")
            and e.get("name") != "csrfmiddlewaretoken"
            and e.closest("template") is None}


def assert_suggested_number(case: FormCase, root: Element, value: str,
                            name: str = "number") -> Element:
    wrapper = root.find("div", cls="lab-suggested-number")
    case.assertIsNotNone(wrapper)
    case.assertEqual(wrapper.get("data-controller"), "suggested-number")
    control = wrapper.find("input", name=name)
    case.assertIsNotNone(control)
    case.assertEqual(control.get("value"), value)
    case.assertIn("readonly", control.attrs)
    case.assertNotIn("disabled", control.attrs)
    case.assertEqual(control.get("data-suggested-number-target"), "input")
    button = wrapper.find("button", type="button",
                          attrs={"data-suggested-number-target": "button"})
    case.assertIsNotNone(button)
    case.assertEqual(button.get("data-lab-action"), "suggested-number#unlock")
    case.assertEqual(button.text(), "Ändern")
    case.assertNotIn("hidden", button.attrs)
    return wrapper


def assert_editable_number(case: FormCase, root: Element, value: str,
                           name: str = "number") -> None:
    scope = root.find("main") or root
    control = scope.find("input", name=name)
    case.assertIsNotNone(control)
    case.assertEqual(control.get("value", ""), value)
    case.assertNotIn("readonly", control.attrs)
    case.assertNotIn("disabled", control.attrs)
    form = control.closest("form")
    case.assertIsNotNone(form)
    case.assertNotIn("Ändern", [button.text()
                               for button in form.find_all("button")])


class PermissionTests(InventoryCase):

    def paths(self) -> dict[str, dict[str, str]]:
        item = self.item("CH-0012", quantity=9)
        movement = self.deliver_movement(item, 1)
        historical = historical_note(
            self.kl, date=date(2025, 3, 12), lines=[historical_line(item, 1)])
        vessel = self.vessel("CH-0012")
        today = TODAY.isoformat()
        return {
            NEW_ARTICLE: {"substance": "0"},
            f"/inventory/articles/{item.article.substance_id}/edit/": {
                "category": ""},
            NEW_ITEM: item_data(size="50"),
            item_url(item, "edit"): {"status": "active", "note": ""},
            HISTORICAL_NOTE: note_data((item, 1)),
            note_url(historical, "reverse"): {"note": "x"},
            note_url(movement.delivery_note, "edit"): {
                "number": "LS-1", "recipient": "", "note": ""},
            item_url(item, "fill"): fill_data(),
            item_url(item, "correct"): {"count": "1", "date": today,
                                        "note": "x"},
            movement_url(movement): {"note": "x"},
            item_url(item, "consumption"): {"year": "2026", "quarter": "1",
                                            "count": "3"},
            NEW_BATCH: batch_data(),
            batch_url(vessel.batch, "edit"): {
                "number": "KL1", "journal_entry": "", "date": "", "note": ""},
            batch_url(vessel.batch, "vessels/new"): {
                "amount": "1", "unit": "mg", "location": "", "note": ""},
            vessel_url(vessel, "edit"): {"location": "", "note": ""},
            vessel_url(vessel, "correct"): {"amount": "1", "date": today,
                                            "note": "x"},
            vessel_url(vessel, "transfer"): {
                "amount": "1", "target": "", "location": "",
                "date": today, "note": ""},
        }

    def test_form_without_sign_in(self) -> None:
        """Scenario: Form without sign-in (every inventory form)."""
        paths = self.paths()
        before = snapshot()
        for path, data in paths.items():
            login = f"/accounts/login/?next={path}"
            with self.subTest(path=path, method="GET"):
                done = self.client.get(path)
                self.assertEqual(done.status_code, 302)
                self.assertEqual(done["Location"], login)
            with self.subTest(path=path, method="POST"):
                done = self.client.post(path, data)
                self.assertEqual(done.status_code, 302)
                self.assertEqual(done["Location"], login)
        self.assertEqual(snapshot(), before)

    def test_the_pages_that_show_data_need_no_sign_in(self) -> None:
        item = self.item("CH-0012", quantity=9)
        note = self.deliver(item, 1)
        vessel = self.vessel("CH-0012")
        for path in (LIST, BATCHES, VESSELS, "/inventory/deliveries/",
                     item_url(item), batch_url(vessel.batch),
                     vessel_url(vessel), note_url(note)):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_unknown_records_answer_404_to_a_signed_in_user(self) -> None:
        item = self.item("CH-0012", quantity=9)
        movement = self.deliver_movement(item, 1)
        self.client.force_login(self.kl)
        missing = [
            "/inventory/items/9999/edit/",
            "/inventory/items/9999/fill/",
            "/inventory/items/9999/correct/",
            "/inventory/items/9999/consumption/",
            f"/inventory/items/9999/movements/{movement.pk}/reverse/",
            f"/inventory/items/{item.pk}/movements/9999/reverse/",
            "/inventory/deliveries/9999/edit/",
            "/inventory/deliveries/9999/reverse/",
            "/inventory/batches/9999/edit/",
            "/inventory/batches/9999/vessels/new/",
            "/inventory/vessels/9999/edit/",
            "/inventory/vessels/9999/correct/",
            "/inventory/vessels/9999/transfer/",
            "/inventory/vessels/9999/withdraw/"]
        before = snapshot()
        for path in missing:
            with self.subTest(path=path, method="GET"):
                self.assertEqual(self.client.get(path).status_code, 404)
            with self.subTest(path=path, method="POST"):
                self.assertEqual(self.client.post(path, {"note": "x"}
                                                  ).status_code, 404)
        self.assertEqual(snapshot(), before)


class NewItemTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.article = make_article(self.cinnamic, "CH-0012")

    def test_new_item(self) -> None:
        """Scenario: New item."""
        done = self.client.post(NEW_ITEM, item_data())
        item = Item.objects.get()
        self.assertEqual(
            (item.article, item.article.article_number,
             item.article.substance, item.unit, item.quantity),
            (self.article, "CH-0012", self.cinnamic, "umol", 12))
        self.assertEqual(item.size, Decimal("10"))
        movement = item.movements.get()
        self.assertEqual((movement.kind, movement.count, movement.user),
                         ("opening", 12, self.kl))
        self.assertRedirects(done, item_url(item),
                             fetch_redirect_response=False)

    def test_the_message_names_the_record(self) -> None:
        done = self.client.post(NEW_ITEM, item_data())
        self.assertMessageNames(done, "CH-0012", "Zimtsäure")
        text = sent_messages(done)[0].message
        shown = self.client.get(item_url(Item.objects.get()))
        self.assertIn(text, page(shown).text())

    def test_all_fields_are_saved(self) -> None:
        shelf = make_place("Shelf 2", label_de="Fach 2")
        self.client.post(NEW_ITEM, item_data(
            size="2,5", unit="mg", quantity="0",
            note="Zeile eins\nZeile zwei", place=str(shelf.pk),
            stocked_on="2021-06-01"))
        item = Item.objects.get()
        self.assertEqual((item.unit, item.quantity), ("mg", 0))
        self.assertEqual(item.size, Decimal("2.5"))
        self.assertIn("Zeile zwei", item.note)
        self.assertEqual(item.place, shelf)
        self.assertEqual(item.stocked_on, date(2021, 6, 1))

    def test_a_decimal_point_is_accepted_too(self) -> None:
        self.client.post(NEW_ITEM, item_data(size="2.5"))
        self.assertEqual(Item.objects.get().size, Decimal("2.5"))

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        names = form_names(page(self.client.get(NEW_ITEM)), "article")
        self.assertEqual(names, {"article", "size", "unit", "quantity",
                                 "batch", "stocked_on", "place", "note"})

    def test_the_unit_choices(self) -> None:
        root = page(self.client.get(NEW_ITEM))
        options = root.find("select", name="unit").find_all("option")
        self.assertEqual(
            {o.get("value"): o.text() for o in options if o.get("value")},
            {"mg": "mg", "umol": f"{MICRO}mol", "g": "g", "mmol": "mmol"})

    def test_the_article_choices_use_number_then_shown_name(self) -> None:
        make_substance("No article")
        zebra = make_substance("Zebra")
        make_article(zebra, "CH-2")
        elm = make_substance("Elm")
        make_article(elm, "CH-10")
        alpha = make_substance("alpha")
        make_article(alpha)
        beta = make_substance("Beta")
        make_article(beta)
        root = page(self.client.get(NEW_ITEM))
        select = root.find("select", name="article")
        self.assertIsNotNone(select)
        self.assertEqual(
            [(o.get("value"), o.text(), o.get("data-substance"))
             for o in select.find_all("option") if o.get("value")],
            [(str(zebra.pk), "CH-2 · Zebra", str(zebra.pk)),
             (str(elm.pk), "CH-10 · Elm", str(elm.pk)),
             (str(self.cinnamic.pk), "CH-0012 · (E)-Zimtsäure",
              str(self.cinnamic.pk)),
             (str(alpha.pk), "alpha", str(alpha.pk)),
             (str(beta.pk), "Beta", str(beta.pk))])

    def test_preselection_and_inline_article_creation(self) -> None:
        no_article = make_substance("No article")
        cinnamic_id = str(self.cinnamic.pk)
        for query, selected in ((cinnamic_id, cinnamic_id),
                                ("unknown", ""),
                                (str(no_article.pk), "")):
            with self.subTest(query=query):
                response = self.client.get(f"{NEW_ITEM}?article={query}")
                self.assertEqual(response.status_code, 200)
                root = page(response)
                self.assertEqual(field_value(root, "article"), selected)
        root = page(self.client.get(NEW_ITEM))
        select = root.find("select", name="article")
        self.assertIn("searchable-choice",
                      select.get("data-controller").split())
        wrapper = select.parent
        self.assertIn("subdialog-select",
                      (wrapper.get("data-controller") or "").split())
        link = wrapper.find("a", attrs={"data-subdialog": True})
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Neuer Artikel")
        target = urlsplit(link.get("href"))
        self.assertEqual(target.path, NEW_ARTICLE)
        self.assertEqual(parse_qs(target.query), {"next": [NEW_ITEM]})

    def test_subdialog_uses_distinct_ids_and_omits_inline_creation(
            self) -> None:
        response = self.client.get(NEW_ITEM, HTTP_HX_REQUEST="true",
                                   HTTP_HX_TARGET="div#lab-subdialog-body")
        self.assertEqual(response.status_code, 200)
        self.assertIn("hx-target", {
            name.strip().lower() for name in response["Vary"].split(",")})
        root = page(response)
        self.assertEqual(root.find("select", name="article").get("id"),
                         "id_sub_article")
        self.assertEqual(root.find("form").get("hx-target"),
                         "#lab-subdialog-body")
        self.assertIsNone(root.find("a", attrs={"data-subdialog": True}))

    def test_one_article_in_two_sizes(self) -> None:
        """Scenario: One article in two sizes (the form)."""
        self.client.post(NEW_ITEM, item_data(size="10"))
        self.client.post(NEW_ITEM, item_data(size="50"))
        self.assertEqual(Item.objects.count(), 2)
        self.refused(self.client.post(NEW_ITEM, item_data(size="10")),
                     "size")
        self.assertEqual(Item.objects.count(), 2)
        self.assertEqual(Movement.objects.count(), 2)

    def test_the_same_size_in_another_unit_is_allowed(self) -> None:
        self.client.post(NEW_ITEM, item_data(size="10", unit="umol"))
        self.client.post(NEW_ITEM, item_data(size="10", unit="mg"))
        self.assertEqual(Item.objects.count(), 2)

    def test_the_limits_are_accepted(self) -> None:
        self.client.post(NEW_ITEM, item_data(size="0,001", quantity="0"))
        self.assertEqual(Item.objects.count(), 1)

    def test_refused_fields(self) -> None:
        cases = {
            "article": [""],
            "size": ["", "0", "-1", "abc", "1,2345"],
            "unit": ["", "kg"],
            "quantity": ["", "-1", "x", "1,5"]}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    data = item_data()
                    data[field] = value
                    self.refused(self.client.post(NEW_ITEM, data), field)
        self.assertEqual(Item.objects.count(), 0)
        self.assertEqual(Movement.objects.count(), 0)

    def test_unknown_article(self) -> None:
        """Scenario: Unknown article."""
        no_article = make_substance("No article")
        before = snapshot()
        for value in ("no-such-substance", str(no_article.pk), "CH-0012",
                      "cinnamic-acid"):
            with self.subTest(value=value):
                self.refused(self.client.post(NEW_ITEM, item_data(
                    article=value)), "article")
                self.assertEqual(snapshot(), before)

    def test_the_form_keeps_what_was_typed(self) -> None:
        done = self.client.post(NEW_ITEM, item_data(size="0",
                                                    note="Notiz"))
        root = page(done)
        self.assertEqual(field_value(root, "article"), str(self.cinnamic.pk))
        self.assertEqual(field_value(root, "size"), "0")
        self.assertEqual(field_value(root, "note"), "Notiz")

    def test_a_refused_form_sends_no_message(self) -> None:
        done = self.client.post(NEW_ITEM, item_data(size="0"))
        self.assertEqual(sent_messages(done), [])

    def test_the_creator_is_the_signed_in_user(self) -> None:
        self.client.force_login(self.ae)
        self.client.post(NEW_ITEM, item_data())
        self.assertEqual(Item.objects.get().movements.get().user, self.ae)
        self.assertEqual(Item.objects.get().history.get().history_user,
                         self.ae)


class NewArticleTests(FormCase):

    def test_only_substances_without_articles_are_offered(self) -> None:
        make_article(self.cinnamic, "CH-0012")
        beta = make_substance("Beta")
        alpha = make_substance("alpha")
        root = page(self.client.get(NEW_ARTICLE))
        self.assertEqual(form_names(root, "substance"),
                         {"substance", "article_number", "category"})
        select = root.find("select", name="substance")
        self.assertIn("searchable-choice",
                      select.get("data-controller").split())
        self.assertEqual(field_value(root, "substance"), "")
        self.assertEqual(
            [(o.get("value"), o.text()) for o in select.find_all("option")
             if o.get("value")],
            [(str(alpha.pk), f"alpha · ID {alpha.pk}"),
             (str(beta.pk), f"Beta · ID {beta.pk}")])
        wrapper = select.parent
        self.assertIn("subdialog-select",
                      (wrapper.get("data-controller") or "").split())
        link = wrapper.find("a", attrs={"data-subdialog": True})
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Neue Substanz")
        target = urlsplit(link.get("href"))
        self.assertEqual(target.path, NEW_SUBSTANCE)
        self.assertEqual(parse_qs(target.query), {"next": [NEW_ARTICLE]})

    def test_an_article_without_a_number_can_be_created_with_category(
            self) -> None:
        acids = make_category("Acids", label_de="Säuren")
        done = self.client.post(NEW_ARTICLE, {
            "substance": str(self.cinnamic.pk), "article_number": "",
            "category": str(acids.pk)})
        self.assertRedirects(
            done, f"/inventory/articles/{self.cinnamic.pk}/",
            fetch_redirect_response=False)
        article = Article.objects.get(substance=self.cinnamic)
        self.assertIsNone(article.article_number)
        self.assertEqual(article.category, acids)
        self.assertEqual(article.history.get().history_user, self.kl)
        self.assertEqual(article.history.get().history_type, "+")
        self.assertFalse(Item.objects.exists())

    def test_assigned_and_unknown_substances_are_refused(self) -> None:
        make_article(self.cinnamic, "CH-0012")
        before = snapshot()
        for value in (str(self.cinnamic.pk), "no-such-substance"):
            with self.subTest(value=value):
                response = self.client.post(NEW_ARTICLE, {"substance": value})
                self.refused(response, "substance")
                if value == str(self.cinnamic.pk):
                    self.assertIn("Diese Substanz hat bereits einen Artikel.",
                                  context_form(response).errors["substance"])
                self.assertEqual(snapshot(), before)

    def test_the_number_uses_the_configured_format_and_is_unique(self) -> None:
        set_setting("article_number_format", "ART-{n:03d}-X")
        make_article(make_substance("other"), "ART-009-X")
        before = snapshot()
        for number in ("CH-0001", "art-001-X", "ART-１２-X", "ART-001",
                       "ART-" + "1" * 25 + "-X", "ART-009-X"):
            with self.subTest(number=number):
                self.refused(self.client.post(NEW_ARTICLE, {
                    "substance": str(self.cinnamic.pk),
                    "article_number": number}), "article_number")
                self.assertEqual(snapshot(), before)
        done = self.client.post(NEW_ARTICLE, {
            "substance": str(self.cinnamic.pk), "article_number": "ART-1-X"})
        self.assertRedirects(
            done, f"/inventory/articles/{self.cinnamic.pk}/",
            fetch_redirect_response=False)
        article = Article.objects.get(substance=self.cinnamic)
        self.assertEqual(article.article_number, "ART-1-X")
        self.assertIsNone(article.category)

    def test_next_controls_cancel_and_redirect_only_for_local_paths(
            self) -> None:
        root = page(self.client.get(NEW_ARTICLE))
        fallback = root.find(cls="lab-buttons").find("a").get("href")
        local = f"{NEW_ITEM}?article={self.cinnamic.pk}"
        for index, next_path in enumerate(
                (local, "https://example.com/", "//testserver/path",
                 "/\\example.com/", "/path\nmore")):
            with self.subTest(next_path=next_path):
                sub_id = str(make_substance(f"next-{index}").pk)
                url = NEW_ARTICLE + "?" + urlencode({"next": next_path})
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                cancel = page(response).find(cls="lab-buttons").find("a")
                self.assertEqual(cancel.text(), "Abbrechen")
                self.assertEqual(cancel.get("href"),
                                 local if next_path == local else fallback)
                done = self.client.post(url, {"substance": sub_id})
                expected = (local if next_path == local else
                            f"/inventory/articles/{sub_id}/")
                self.assertRedirects(done, expected,
                                     fetch_redirect_response=False)

    def test_subdialog_form_has_distinct_ids_and_no_nested_opener(self) -> None:
        dialog = {"HTTP_HX_REQUEST": "true"}
        subdialog = {**dialog, "HTTP_HX_TARGET": "div#lab-subdialog-body"}
        top = self.client.get(NEW_ARTICLE, **dialog)
        self.assertEqual(top.status_code, 200)
        root = page(top)
        self.assertEqual(root.find("select", name="substance").get("id"),
                         "id_substance")
        self.assertIsNotNone(root.find("a", attrs={"data-subdialog": True}))

        invalid = self.client.post(NEW_ARTICLE, {
            "substance": "", "article_number": "CH-0001"}, **subdialog)
        self.refused(invalid, "substance")
        nested = self.client.get(NEW_ARTICLE, **subdialog)
        for response in (top, nested, invalid):
            self.assertEqual(response.status_code, 200)
            self.assertIn("hx-target", {
                name.strip().lower() for name in response["Vary"].split(",")})
        for response in (nested, invalid):
            root = page(response)
            self.assertEqual(root.find("select", name="substance").get("id"),
                             "id_sub_substance")
            self.assertEqual(root.find("form").get("hx-target"),
                             "#lab-subdialog-body")
            self.assertIsNone(root.find("a", attrs={"data-subdialog": True}))
        self.assertIsNotNone(page(invalid).find(
            "a", href="#id_sub_substance"))

    def test_subdialog_save_sends_the_article_choice_without_a_message(
            self) -> None:
        done = self.client.post(NEW_ARTICLE, {
            "substance": str(self.cinnamic.pk), "article_number": "CH-0012"},
            HTTP_HX_REQUEST="true", HTTP_HX_TARGET="div#lab-subdialog-body")
        self.assertEqual(done.status_code, 204)
        self.assertTrue(
            Article.objects.filter(substance=self.cinnamic).exists())
        detail = json.loads(done["HX-Trigger"])["lab-saved"]
        self.assertEqual((detail["key"], detail["label"], detail["substance"]),
                         (str(self.cinnamic.pk), "CH-0012 · (E)-Zimtsäure",
                          str(self.cinnamic.pk)))
        self.assertEqual(sent_messages(done), [])

    def test_article_paths_take_ids(self) -> None:
        """Scenario: Article paths take IDs."""
        article = make_article(make_substance("Neuer Stoff"), "CH-0099")
        response = self.client.get(f"/inventory/articles/{article.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(page(response).find("h1").text(),
                         "CH-0099 · Neuer Stoff")
        self.assertEqual(
            self.client.get("/inventory/articles/new/").status_code, 404)
        response = self.client.get(NEW_ARTICLE)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(page(response).find("h1").text(), "Neuer Artikel")


class ArticleEditTests(FormCase):

    def test_unknown_substance_and_substance_without_article_answer_404(
            self) -> None:
        for ident in ("missing", "0", str(self.cinnamic.pk)):
            with self.subTest(ident=ident):
                url = f"/inventory/articles/{ident}/edit/"
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(
                    url, {"category": ""}).status_code, 404)


class ItemEditTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.cat_k = make_category("K")
        self.target = self.item("CH-0012", size="10", unit="umol",
                                quantity=7, category=self.cat_k, note="alt")

    def test_the_form_shows_the_item(self) -> None:
        root = page(self.client.get(item_url(self.target, "edit")))
        self.assertEqual(field_value(root, "note"), "alt")

    def test_the_form_holds_the_fields_that_may_change(self) -> None:
        root = page(self.client.get(item_url(self.target, "edit")))
        self.assertEqual(form_names(root, "note"),
                         {"status", "stocked_on", "place", "note"})

    def test_changing_an_item(self) -> None:
        self.client.force_login(self.ae)
        done = self.client.post(item_url(self.target, "edit"), {
            "note": "neu", "status": "active",
            "stocked_on": "2019-01-02"})
        self.assertRedirects(done, item_url(self.target),
                             fetch_redirect_response=False)
        item = fresh(self.target)
        self.assertEqual((item.article.category, item.note),
                         (self.cat_k, "neu"))
        self.assertEqual(item.history.count(), 2)
        self.assertEqual(item.history.first().history_user, self.ae)
        self.assertMessageNames(done, "CH-0012", "Zimtsäure")

    def test_fixed_identity(self) -> None:
        """Scenario: Fixed identity."""
        self.client.post(item_url(self.target, "edit"), {
            "note": "", "status": "active",
            "article_number": "CH-9999", "article": "999",
            "substance": "no-such-substance", "size": "99", "unit": "g",
            "quantity": "77"})
        item = fresh(self.target)
        self.assertEqual(
            (item.article.article_number, item.article.substance,
             item.size, item.unit, item.quantity),
            ("CH-0012", self.cinnamic, Decimal("10"), "umol", 7))
        self.assertEqual(item.movements.count(), 1)

    def test_a_refused_edit_changes_nothing(self) -> None:
        before = snapshot()
        done = self.client.post(item_url(self.target, "edit"), {
            "note": "x", "status": "no-such-status"})
        self.refused(done, "status")
        self.assertEqual(snapshot(), before)


class HistoricalNoteFormTests(FormCase):

    def test_the_first_note_number_is_suggested(self) -> None:
        assert_suggested_number(self, page(self.client.get(HISTORICAL_NOTE)),
                                "LS-001")

    def test_the_next_note_number_is_suggested_beside_an_unnumbered_note(
            self) -> None:
        for number in (None, "LS-014"):
            DeliveryNote.objects.create(number=number, date=TODAY,
                                        created_by=self.kl)
        assert_suggested_number(self, page(self.client.get(HISTORICAL_NOTE)),
                                "LS-015")

    def test_the_configured_note_format_is_used(self) -> None:
        set_setting("delivery_note_number_format", "DN-{n:04d}")
        assert_suggested_number(self, page(self.client.get(HISTORICAL_NOTE)),
                                "DN-0001")
        data = note_data((self.item(), 1))
        refused = self.client.post(HISTORICAL_NOTE, data)
        self.refused(refused, "number")
        self.assertIn("DN-0001", page(refused).text())
        self.assertFalse(DeliveryNote.objects.exists())

        done = self.client.post(HISTORICAL_NOTE, {**data, "number": "DN-1"})
        self.assertEqual(done.status_code, 302)
        note = DeliveryNote.objects.get(number="DN-1")
        self.assertRedirects(done, note_url(note),
                             fetch_redirect_response=False)

    def test_the_historical_form_title_and_fields(self) -> None:
        response = self.client.get(HISTORICAL_NOTE)
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assertEqual(root.find("main").find("h1").text(),
                         "Historischer Lieferschein")
        names = form_names(root, "number")
        expected = {"number", "date", "recipient", "note"}
        for index in range(1):
            expected |= {f"item_{index}", f"batch_{index}",
                         f"count_{index}"}
        self.assertEqual(names, expected)

    def test_an_item_in_the_url_fills_the_first_row(self) -> None:
        item = self.item()
        root = page(self.client.get(f"{HISTORICAL_NOTE}?item={item.pk}"))
        self.assertEqual(field_value(root, "item_0"), str(item.pk))
        self.assertIn(field_value(root, "item_1"), (None, ""))

    def test_booking_a_note(self) -> None:
        first = self.item("CH-0001", quantity=5)
        second = self.item("CH-0002", quantity=3)
        prod = make_recipient("Production", label_de="Produktion")
        done = self.client.post(HISTORICAL_NOTE, note_data(
            (first, 2), (second, 3), number="LS-117",
            recipient=str(prod.pk), note="Eilig"))
        self.assertEqual(done.status_code, 302)
        note = DeliveryNote.objects.get()
        self.assertRedirects(done, note_url(note),
                             fetch_redirect_response=False)
        self.assertEqual(
            (note.number, note.date, note.recipient, note.note,
             note.created_by, note.historical),
            ("LS-117", TODAY, prod, "Eilig", self.kl, True))
        self.assertEqual((fresh(first).quantity, fresh(second).quantity),
                         (5, 3))
        self.assertEqual(note.lines.count(), 2)
        self.assertMessageNames(done, "LS-117")

    def test_rows_left_empty_are_ignored(self) -> None:
        first = self.item("CH-0001", quantity=5)
        second = self.item("CH-0002", quantity=5)
        data = note_data()
        data.update({"item_3": str(first.pk), "count_3": "1",
                     "batch_3": str(batch_for(first).pk),
                     "item_7": str(second.pk), "count_7": "2",
                     "batch_7": str(batch_for(second).pk)})
        done = self.client.post(HISTORICAL_NOTE, data)
        self.assertEqual(done.status_code, 302)
        self.assertEqual(DeliveryNote.objects.get().lines.count(), 2)
        self.assertEqual((fresh(first).quantity, fresh(second).quantity),
                         (5, 5))

    def test_all_ten_rows_can_be_used(self) -> None:
        items = [self.item(f"CH-{n:04d}", quantity=5) for n in range(10)]
        done = self.client.post(
            HISTORICAL_NOTE, note_data(*[(i, 1) for i in items]))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(DeliveryNote.objects.get().lines.count(), 10)

    def test_the_note_number_is_required_and_must_match_the_format(
            self) -> None:
        item = self.item()
        data = note_data((item, 1))
        before = snapshot()
        for number in ("", "ls-001"):
            with self.subTest(number=number), transaction.atomic():
                response = self.client.post(
                    HISTORICAL_NOTE, {**data, "number": number})
                self.refused(response, "number")
                if number:
                    self.assertIn("LS-001", page(response).text())
                self.assertEqual(snapshot(), before)

        done = self.client.post(HISTORICAL_NOTE, {**data, "number": "LS-1"})
        self.assertEqual(done.status_code, 302)
        note = DeliveryNote.objects.get()
        self.assertRedirects(done, note_url(note),
                             fetch_redirect_response=False)
        self.assertEqual(note.number, "LS-1")

    def test_the_note_page_shows_the_message(self) -> None:
        item = self.item()
        done = self.client.post(
            HISTORICAL_NOTE, note_data((item, 1), number="LS-1"), follow=True)
        self.assertEqual(done.status_code, 200)
        shown = [str(m) for m in done.context["messages"]]
        self.assertEqual(len(shown), 1)
        self.assertIn("LS-1", shown[0])
        self.assertIn(shown[0], page(done).text())

    def test_one_line_too_many_refuses_the_open_booking(self) -> None:
        first = self.item("CH-0001", quantity=5)
        second = self.item("CH-0002", quantity=3)
        data = open_data((first, 2), (second, 4))
        before = snapshot()
        done = self.client.post(NEW_OPEN, data)
        self.refused(done, "count_1")
        self.assertNotIn("count_0", context_form(done).errors)
        self.assertEqual(snapshot(), before)
        self.assertEqual(DeliveryNote.objects.count(), 0)

    def test_a_historical_note_changes_no_quantity(self) -> None:
        item = self.item(quantity=5)
        done = self.client.post(HISTORICAL_NOTE, note_data(
            (item, 4), date="2025-03-12"))
        self.assertEqual(done.status_code, 302)
        note = DeliveryNote.objects.get()
        self.assertTrue(note.historical)
        self.assertRedirects(done, note_url(note),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(item).quantity, 5)
        self.assertEqual(item.movements.count(), 1)
        self.assertEqual(self.consumption(item).quarters[(2025, 1)], 4)

    def test_a_historical_note_may_exceed_the_quantity(self) -> None:
        item = self.item(quantity=1)
        done = self.client.post(HISTORICAL_NOTE, note_data(
            (item, 4), date="2025-03-12"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(DeliveryNote.objects.count(), 1)

    def test_historical_note_in_a_quarter_with_an_entered_value(self) -> None:
        """Scenario: Historical note in a quarter with an entered value."""
        item = self.item(quantity=5)
        self.enter(item, 2025, 1, 6)
        data = note_data((item, 4), date="2025-03-12")
        before = snapshot()
        done = self.client.post(HISTORICAL_NOTE, data)
        self.refused(done, "count_0")
        self.assertEqual(snapshot(), before)

    def test_the_conflicting_line_is_the_one_marked(self) -> None:
        first = self.item("CH-0001")
        second = self.item("CH-0002")
        self.enter(second, 2025, 1, 6)
        done = self.client.post(HISTORICAL_NOTE, note_data(
            (first, 1), (second, 1), date="2025-03-12"))
        self.refused(done, "count_1")
        self.assertNotIn("count_0", context_form(done).errors)

    def test_refused_fields(self) -> None:
        item = self.item("CH-0001", quantity=5)
        other = self.item("CH-0002", quantity=5)
        self.deliver(other, 1, number="LS-999")
        cases = [
            ("a note without a line", note_data(), None),
            ("a count of zero", note_data((item, 0)), "count_0"),
            ("a negative count", note_data((item, -1)), "count_0"),
            ("a count that is no number", note_data((item, "x")), "count_0"),
            ("a count without an item", note_data(count_0="1"), None),
            ("an item without a count", note_data(item_0=str(item.pk)),
             None),
            ("an unknown item", note_data(item_0="9999", count_0="1"),
             "item_0"),
            ("an item twice", note_data((item, 1), (item, 1)), None),
            ("a date after today", note_data((item, 1),
                                             date="2026-11-05"), "date"),
            ("no date", note_data((item, 1), date=""), "date"),
            ("a long number", note_data((item, 1), number="n" * 31),
             "number"),
            ("a taken number", note_data((item, 1), number="LS-999"),
             "number"),
            ("an unknown recipient", note_data((item, 1),
                                               recipient="999999"),
             "recipient")]
        before = snapshot()
        for name, data, field in cases:
            with self.subTest(name):
                self.refused(self.client.post(HISTORICAL_NOTE, data), field)
        self.assertEqual(snapshot(), before)

    def test_the_limits_are_accepted(self) -> None:
        item = self.item(quantity=5)
        number = "LS-" + "1" * 27
        done = self.client.post(
            HISTORICAL_NOTE, note_data((item, 1), number=number))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(DeliveryNote.objects.get().number, number)

    def test_the_form_keeps_what_was_typed(self) -> None:
        prod = make_recipient("Production", label_de="Produktion")
        item = self.item(quantity=1)
        self.enter(item, TODAY.year, 4, 6)
        done = self.client.post(HISTORICAL_NOTE, note_data(
            (item, 4), recipient=str(prod.pk), number="LS-1",
            note="Eilig"))
        self.refused(done)
        root = page(done)
        self.assertEqual(field_value(root, "recipient"), str(prod.pk))
        assert_editable_number(self, root, "LS-1")
        self.assertEqual(field_value(root, "note"), "Eilig")
        self.assertEqual(field_value(root, "item_0"), str(item.pk))
        self.assertEqual(field_value(root, "count_0"), "4")
        self.assertEqual(sent_messages(done), [])


class NoteEditTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.stocked = self.item(quantity=9)
        self.alt = make_recipient("Alt")
        self.neu = make_recipient("Neu")
        self.target = self.deliver(self.stocked, 2, number="LS-1",
                                   recipient=self.alt, note="alt")

    def test_the_form_shows_the_note(self) -> None:
        root = page(self.client.get(note_url(self.target, "edit")))
        self.assertEqual(field_value(root, "number"), "LS-1")
        self.assertEqual(field_value(root, "recipient"), str(self.alt.pk))
        self.assertEqual(field_value(root, "note"), "alt")
        self.assertEqual(form_names(root, "number"),
                         {"number", "recipient", "note"})

    def test_changing_a_note(self) -> None:
        self.client.force_login(self.ae)
        done = self.client.post(note_url(self.target, "edit"), {
            "number": "LS-3", "recipient": str(self.neu.pk), "note": "neu"})
        self.assertRedirects(done, note_url(self.target),
                             fetch_redirect_response=False)
        note = fresh(self.target)
        self.assertEqual((note.number, note.recipient, note.note),
                         ("LS-3", self.neu, "neu"))
        self.assertEqual(note.history.count(), 2)
        self.assertEqual(note.history.first().history_user, self.ae)
        self.assertMessageNames(done, "LS-3")

    def test_date_kind_and_lines_are_fixed(self) -> None:
        other = self.item("CH-0002", quantity=9)
        self.client.post(note_url(self.target, "edit"), {
            "number": "LS-1", "recipient": str(self.alt.pk), "note": "alt",
            "date": "2026-01-01", "historical": "on",
            "item_0": str(other.pk), "count_0": "5"})
        note = fresh(self.target)
        self.assertEqual((note.date, note.historical), (TODAY, False))
        line = note.lines.get()
        self.assertEqual((line.item, line.count), (self.stocked, 2))
        self.assertEqual(fresh(other).quantity, 9)

    def test_its_own_number_is_not_taken(self) -> None:
        done = self.client.post(note_url(self.target, "edit"), {
            "number": "LS-1", "recipient": str(self.neu.pk), "note": ""})
        self.assertEqual(done.status_code, 302)

    def test_a_taken_number_is_refused(self) -> None:
        self.deliver(self.stocked, 1, number="LS-999")
        before = snapshot()
        self.refused(self.client.post(note_url(self.target, "edit"), {
            "number": "LS-999", "recipient": "", "note": ""}), "number")
        self.assertEqual(snapshot(), before)

    def test_limits(self) -> None:
        for field, value in (("number", "n" * 31),
                             ("recipient", "999999")):
            with self.subTest(field=field):
                data = {"number": "LS-1", "recipient": "", "note": ""}
                data[field] = value
                self.refused(self.client.post(
                    note_url(self.target, "edit"), data), field)

    def test_the_edited_number_is_required_and_must_match_the_format(
            self) -> None:
        before = snapshot()
        for number in ("", "ls-001"):
            with self.subTest(number=number), transaction.atomic():
                response = self.client.post(note_url(self.target, "edit"), {
                    "number": number, "recipient": str(self.neu.pk),
                    "note": "neu"})
                self.refused(response, "number")
                if number:
                    self.assertIn("LS-001", page(response).text())
                self.assertEqual(snapshot(), before)


class HistoricalReversalFormTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.stocked = self.item(quantity=5)
        self.target = historical_note(
            self.kl, date=date(2025, 3, 12), number="ALT-1",
            lines=[historical_line(self.stocked, 4)])

    def test_the_form_asks_for_a_note(self) -> None:
        root = page(self.client.get(note_url(self.target, "reverse")))
        self.assertEqual(form_names(root, "note"), {"note"})

    def test_marking_a_historical_note_reversed(self) -> None:
        done = self.client.post(note_url(self.target, "reverse"),
                                {"note": "doppelt erfasst"})
        self.assertRedirects(done, note_url(self.target),
                             fetch_redirect_response=False)
        note = fresh(self.target)
        self.assertTrue(note.reversed)
        self.assertEqual(note.reversal_note, "doppelt erfasst")
        self.assertMessageNames(done, "ALT-1")
        self.assertEqual(
            self.consumption(self.stocked).quarters.get((2025, 1), 0), 0)

    def test_a_note_is_required(self) -> None:
        before = snapshot()
        self.refused(self.client.post(note_url(self.target, "reverse"),
                                      {"note": ""}), "note")
        self.assertEqual(snapshot(), before)

    def test_a_current_note_is_not_reversed_whole(self) -> None:
        current = self.deliver(self.stocked, 1, number="LS-1")
        before = snapshot()
        self.client.post(note_url(current, "reverse"), {"note": "x"})
        self.assertEqual(snapshot(), before)

    def test_a_reversed_note_is_not_reversed_again(self) -> None:
        self.client.post(note_url(self.target, "reverse"), {"note": "x"})
        before = snapshot()
        self.client.post(note_url(self.target, "reverse"), {"note": "y"})
        self.assertEqual(snapshot(), before)


class NewBatchNumberTests(FormCase):

    def test_the_first_batch_number_is_suggested(self) -> None:
        root = page(self.client.get(NEW_BATCH))
        wrapper = assert_suggested_number(self, root, "KL0001")
        chosen = root.find("input", name="source", type="radio",
                           checked=True)
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen.get("value"), "made")
        self.assertEqual(wrapper.get("data-suggested-number-source-value"),
                         "source")
        self.assertEqual(
            wrapper.get("data-suggested-number-clear-when-value"), "bought")

    def test_the_next_batch_number_is_suggested(self) -> None:
        self.batch(number="KL0412")
        assert_suggested_number(self, page(self.client.get(NEW_BATCH)),
                                "KL0413")

    def test_the_goods_receipt_shows_no_number(self) -> None:
        root = page(self.client.get(f"{NEW_BATCH}?source=bought"))
        self.assertIsNone(root.find(attrs={"name": "source"}))
        self.assertIsNone(root.find(attrs={"name": "number"}))

    def test_a_user_without_initials_has_no_default_suggestion(self) -> None:
        self.client.force_login(make_user("no-initials", ""))
        assert_editable_number(self, page(self.client.get(NEW_BATCH)), "")

    def test_a_made_batch_saves_immediately_without_a_format_example(
            self) -> None:
        self.client.force_login(make_user("no-initials", ""))
        done = self.client.post(NEW_BATCH, batch_data(number="CUSTOM-1"))
        self.assertIsNone(page(done).find(cls="lab-warning"))
        batch = Batch.objects.get(number="CUSTOM-1", source="made")
        self.assertRedirects(done, batch_url(batch),
                             fetch_redirect_response=False)

    def test_a_format_without_initials_suggests_for_a_user_without_initials(
            self) -> None:
        self.client.force_login(make_user("no-initials", ""))
        set_setting("batch_number_format", "B-{n:03d}")
        assert_suggested_number(self, page(self.client.get(NEW_BATCH)),
                                "B-001")

    def test_a_refused_batch_number_stays_editable(self) -> None:
        response = self.client.post(
            NEW_BATCH, batch_data(number="KL0001", date="ungültig"))
        self.refused(response, "date")
        assert_editable_number(self, page(response), "KL0001")


class NewBatchReturnTests(FormCase):

    def batch_form_url(self, target: str) -> str:
        query = urlencode({"substance": str(self.cinnamic.pk), "next": target})
        return f"{NEW_BATCH}?{query}"

    def assert_cancel_target(self, response: Any, target: str) -> None:
        self.assertEqual(response.status_code, 200)
        form = page(response).find("main").find("form", cls="lab-form")
        self.assertIsNotNone(form)
        self.assertEqual([
            link.get("href") for link in form.find_all("a")
            if link.text() == "Abbrechen"
        ], [target])

    def test_local_next_survives_validation_and_receives_the_save(
            self) -> None:
        target = f"{NEW_OPEN}?item=1&item=2"
        url = self.batch_form_url(target)
        shown = self.client.get(url)
        with self.subTest(stage="get"):
            self.assert_cancel_target(shown, target)

        invalid = self.client.post(url, batch_data(date="ungültig"))
        self.refused(invalid, "date")
        with self.subTest(stage="validation"):
            self.assert_cancel_target(invalid, target)

        form = page(invalid).find("main").find("form", cls="lab-form")
        done = self.client.post(form.get("action") or url, batch_data())
        self.assertRedirects(done, target, fetch_redirect_response=False)

    def test_external_next_is_ignored(self) -> None:
        for index, target in enumerate(
                ("https://example.com/", "//example.com/"), start=1):
            with self.subTest(target=target):
                url = self.batch_form_url(target)
                self.assert_cancel_target(self.client.get(url), BATCHES)
                number = f"KL990{index}"
                done = self.client.post(url, batch_data(number=number))
                self.assertEqual(done.status_code, 302)
                batch = Batch.objects.get(number=number)
                self.assertRedirects(
                    done, batch_url(batch), fetch_redirect_response=False)


class FillFormTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.target = self.item("CH-0012", size="10", unit="umol",
                                quantity=2)

    def url(self, action: str = "fill") -> str:
        return item_url(self.target, action)

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        root = page(self.client.get(self.url()))
        self.assertEqual(form_names(root, "count"),
                         {"count", "date", "vessel", "amount", "note"})
        buttons = root.find_all(("button", "input"), name="propose")
        self.assertEqual(len(buttons), 1)
        shown = buttons[0].text() or buttons[0].get("value")
        self.assertEqual(shown, "Menge vorschlagen")

    def test_the_english_button(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = page(self.client.get(self.url()))
        button = root.find(("button", "input"), name="propose")
        self.assertEqual(button.text() or button.get("value"),
                         "Propose amount")

    def test_propose_button_sits_beside_amount_field(self) -> None:
        root = page(self.client.get(self.url()))
        action_box = root.find("div", cls="lab-input-action")
        self.assertIsNotNone(action_box)
        self.assertIsNotNone(action_box.find("input", name="amount"))
        self.assertIsNotNone(action_box.find("button", name="propose"))
        foot = root.find("div", cls="lab-dialog-foot")
        self.assertIsNotNone(foot)
        self.assertIsNone(foot.find("button", name="propose"))

    def test_oversized_decimal_is_refused_at_the_amount_field(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "50")
        done = self.client.post(self.url(), fill_data(
            count="1", vessel=str(vessel.pk), amount="1e100"))
        self.refused(done, "amount")

    def test_no_filling_without_a_vessel(self) -> None:
        """Scenario: No filling without a vessel."""
        self.vessel("CH-0012", "mg", "50")
        before = snapshot()
        self.refused(self.client.post(self.url(), fill_data(
            count="3", vessel="")), "vessel")
        self.assertEqual(snapshot(), before)
        self.assertEqual(fresh(self.target).quantity, 2)

    def test_the_vessels_offered_are_the_open_ones_of_the_article(
            self) -> None:
        open_vessel = self.vessel("CH-0012", "mg", "50")
        used = self.vessel("CH-0012", "mg", "0")
        other = self.vessel("CH-0013", "mg", "50")
        root = page(self.client.get(self.url()))
        values = [o.get("value") for o in
                  root.find("select", name="vessel").find_all("option")]
        self.assertIn(str(open_vessel.pk), values)
        self.assertNotIn(str(used.pk), values)
        self.assertNotIn(str(other.pk), values)

    def test_vessels_offered_for_a_filling(self) -> None:
        """Scenario: Vessels offered for a filling."""
        batch = self.batch("CH-0012", number="KL0412")
        flask = self.vessel("CH-0012", "g", "2", batch=batch, flask=True)
        self.vessel("CH-0012", "mg", "0")
        root = page(self.client.get(self.url()))
        offered = {o.get("value"): o.text() for o in
                   root.find("select", name="vessel").find_all("option")
                   if o.get("value")}
        self.assertEqual(
            offered,
            {str(flask.pk): f"KL0412 #{flask.pk} · Endprodukt · Kolben · 2 g"},
        )

    def test_a_stored_vessel_is_offered_with_its_kind_and_location(
            self) -> None:
        batch = self.batch("CH-0012", number="KL0412")
        stored = self.vessel(
            "CH-0012", "mg", "50", batch=batch,
            location=make_place("Shelf 3", label_de="Regal 3"))
        root = page(self.client.get(self.url()))
        offered = {o.get("value"): o.text() for o in
                   root.find("select", name="vessel").find_all("option")
                   if o.get("value")}
        self.assertEqual(
            offered,
            {str(stored.pk):
             f"KL0412 #{stored.pk} · Endprodukt · Regal 3 · 50 mg"})

    def test_propose_amount(self) -> None:
        """Scenario: Filling with conversion (the button)."""
        vessel = self.vessel("CH-0012", "mg", "50")
        before = snapshot()
        done = self.client.post(self.url(), fill_data(
            count="5", vessel=str(vessel.pk), propose="1"))
        self.assertEqual(done.status_code, 200)
        root = page(done)
        self.assertEqual(field_value(root, "amount"), "7,408")
        self.assertEqual(field_value(root, "count"), "5")
        self.assertEqual(field_value(root, "vessel"), str(vessel.pk))
        self.assertFalse(context_form(done).errors)
        self.assertEqual(snapshot(), before)
        self.assertEqual(sent_messages(done), [])

    def test_booking_the_proposal(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "50")
        done = self.client.post(self.url(), fill_data(
            count="5", vessel=str(vessel.pk), amount="7,408",
            note="Charge 7", date="2026-11-01"))
        self.assertRedirects(done, item_url(self.target),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(self.target).quantity, 7)
        self.assertEqual(fresh(vessel).amount, Decimal("42.592"))
        movement = newest_movement(self.target)
        self.assertEqual(movement.vessel_movement,
                         vessel.movements.order_by("-pk").first())
        self.assertEqual(movement.vessel_movement.kind, "filling")
        self.assertEqual((movement.kind, movement.count, movement.note,
                          movement.date, movement.user),
                         ("filling", 5, "Charge 7", date(2026, 11, 1),
                          self.kl))
        self.assertMessageNames(done, "CH-0012", "Probe")

    def test_an_empty_amount_books_the_proposal(self) -> None:
        vessel = self.vessel("CH-0012", "g", "1")
        self.client.post(self.url(), fill_data(count="1",
                                               vessel=str(vessel.pk)))
        self.assertEqual(fresh(vessel).amount, Decimal("998.5184"))

    def test_the_amount_is_in_the_unit_of_the_vessel_with_a_comma(
            self) -> None:
        vessel = self.vessel("CH-0012", "mg", "50")
        self.client.post(self.url(), fill_data(
            count="5", vessel=str(vessel.pk), amount="7,4"))
        self.assertEqual(fresh(vessel).amount, Decimal("42.6"))

    def test_the_button_replaces_the_amount_typed(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "50")
        done = self.client.post(self.url(), fill_data(
            count="5", vessel=str(vessel.pk), amount="1", propose="1"))
        self.assertEqual(field_value(page(done), "amount"), "7,408")

    def test_the_proposal_follows_the_count(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "50")
        done = self.client.post(self.url(), fill_data(
            count="10", vessel=str(vessel.pk), propose="1"))
        self.assertEqual(field_value(page(done), "amount"), "14,816")

    def test_the_proposal_is_shown_in_the_unit_of_the_vessel(self) -> None:
        stock = self.item("X-1", size="10", unit="mg", quantity=0)
        vessel = self.vessel("X-1", "g", "1")
        done = self.client.post(item_url(stock, "fill"), fill_data(
            count="5", vessel=str(vessel.pk), propose="1"))
        self.assertEqual(field_value(page(done), "amount"), "0,05")

    def test_without_a_molar_mass_the_proposal_is_refused(self) -> None:
        stock = self.item("X-1", size="10", unit="umol", quantity=0)
        vessel = self.vessel("X-1", "mg", "50")
        before = snapshot()
        done = self.client.post(item_url(stock, "fill"), fill_data(
            count="5", vessel=str(vessel.pk), propose="1"))
        self.refused(done, "amount")
        self.assertEqual(snapshot(), before)

    def test_without_a_molar_mass_the_amount_is_required(self) -> None:
        stock = self.item("X-1", size="10", unit="umol", quantity=0)
        vessel = self.vessel("X-1", "mg", "50")
        before = snapshot()
        self.refused(self.client.post(item_url(stock, "fill"), fill_data(
            count="5", vessel=str(vessel.pk))), "amount")
        self.assertEqual(snapshot(), before)
        self.client.post(item_url(stock, "fill"), fill_data(
            count="5", vessel=str(vessel.pk), amount="3"))
        self.assertEqual(fresh(vessel).amount, Decimal("47"))

    def test_an_amount_above_the_vessel_refuses_both(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "5")
        before = snapshot()
        self.refused(self.client.post(self.url(), fill_data(
            count="5", vessel=str(vessel.pk))), "amount")
        self.refused(self.client.post(self.url(), fill_data(
            count="1", vessel=str(vessel.pk), amount="5,1")), "amount")
        self.assertEqual(snapshot(), before)

    def test_an_amount_of_zero_is_refused(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "5")
        before = snapshot()
        self.refused(self.client.post(self.url(), fill_data(
            count="1", vessel=str(vessel.pk), amount="0")), "amount")
        self.assertEqual(snapshot(), before)

    def test_a_vessel_that_is_not_open_or_not_of_the_article(self) -> None:
        used = self.vessel("CH-0012", "mg", "0")
        other = self.vessel("CH-0013", "mg", "50")
        before = snapshot()
        for vessel in (used, other):
            with self.subTest(vessel=vessel.pk):
                self.refused(self.client.post(self.url(), fill_data(
                    count="1", vessel=str(vessel.pk), amount="1")),
                    "vessel")
        self.refused(self.client.post(self.url(), fill_data(
            count="1", vessel="9999", amount="1")), "vessel")
        self.assertEqual(snapshot(), before)

    def test_a_flask_is_filled_from_like_any_vessel(self) -> None:
        flask = self.vessel("CH-0012", "g", "2", flask=True)
        self.client.post(self.url(), fill_data(count="5",
                                               vessel=str(flask.pk)))
        self.assertEqual(fresh(flask).amount, Decimal("1992.592"))

    def test_refused_fields(self) -> None:
        vessel = self.vessel("CH-0012", "mg", "50")
        before = snapshot()
        for field, value in (("count", "0"), ("count", "-1"),
                             ("count", "x"), ("count", ""),
                             ("date", "2026-11-05")):
            with self.subTest(field=field, value=value):
                self.refused(self.client.post(
                    self.url(), fill_data(**{"vessel": str(vessel.pk),
                                             field: value})), field)
        self.assertEqual(snapshot(), before)

    def test_vessel_in_the_url_is_chosen(self) -> None:
        """Requirement: Inventory forms ("`/inventory/items/<id>/fill/`:
        its vessel chosen among the open vessels of the item's substance, or
        given as `?vessel=<id>`, which chooses that vessel when the form
        offers it")."""
        self.vessel("CH-0012", "mg", "50")
        second = self.vessel("CH-0012", "g", "1")
        root = page(self.client.get(f"{self.url()}?vessel={second.pk}"))
        self.assertEqual(field_value(root, "vessel"), str(second.pk))

    def test_an_unoffered_vessel_in_the_url_is_ignored(self) -> None:
        """Requirement: Inventory forms ("`?vessel=<id>`, which chooses that
        vessel when the form offers it")."""
        self.vessel("CH-0012", "mg", "50")
        used = self.vessel("CH-0012", "mg", "0")
        other = self.vessel("CH-0013", "mg", "50")
        for value in (str(used.pk), str(other.pk), "9999", "abc", ""):
            with self.subTest(vessel=value):
                root = page(self.client.get(f"{self.url()}?vessel={value}"))
                self.assertEqual(field_value(root, "vessel"), "")


class CorrectFormTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.target = self.item(quantity=5)

    def data(self, **over: str) -> dict[str, str]:
        data = {"count": "4", "date": TODAY.isoformat(), "note": "gezählt"}
        data.update(over)
        return data

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        root = page(self.client.get(item_url(self.target, "correct")))
        self.assertEqual(form_names(root, "count"),
                         {"count", "batch", "date", "note"})

    def test_correcting_the_count(self) -> None:
        done = self.client.post(item_url(self.target, "correct"),
                                self.data())
        self.assertRedirects(done, item_url(self.target),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(self.target).quantity, 4)
        movement = newest_movement(self.target)
        self.assertEqual((movement.kind, movement.count, movement.note,
                          movement.user),
                         ("correction", 4, "gezählt", self.kl))
        self.assertMessageNames(done, "CH-0001", "Probe")

    def test_correction_needs_a_note(self) -> None:
        """Scenario: Correction needs a note."""
        before = snapshot()
        done = self.client.post(item_url(self.target, "correct"),
                                self.data(note=""))
        self.refused(done, "note")
        self.assertEqual(snapshot(), before)

    def test_refused_fields(self) -> None:
        before = snapshot()
        for field, value in (("count", "-1"), ("count", "x"),
                             ("count", ""), ("date", "2026-11-05"),
                             ("note", "   ")):
            with self.subTest(field=field, value=value):
                self.refused(self.client.post(
                    item_url(self.target, "correct"),
                    self.data(**{field: value})), field)
        self.assertEqual(snapshot(), before)

    def test_zero_is_a_count(self) -> None:
        self.client.post(item_url(self.target, "correct"),
                         self.data(count="0"))
        self.assertEqual(fresh(self.target).quantity, 0)


class MovementReversalFormTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.target = self.item(quantity=5)
        self.delivery = self.deliver_movement(self.target, 2)

    def test_the_form_asks_for_a_note(self) -> None:
        root = page(self.client.get(movement_url(self.delivery)))
        self.assertEqual(form_names(root, "note"), {"note"})

    def test_reversing_a_delivery(self) -> None:
        done = self.client.post(movement_url(self.delivery),
                                {"note": "falsch gebucht"})
        self.assertRedirects(done, item_url(self.target),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(self.target).quantity, 5)
        reversal = newest_movement(self.target)
        self.assertEqual((reversal.kind, reversal.reverses, reversal.note,
                          reversal.user),
                         ("reversal", self.delivery, "falsch gebucht",
                          self.kl))
        self.assertMessageNames(done, "CH-0001", "Probe")

    def test_reversing_a_filling(self) -> None:
        filling = self.filling(self.target, 3)
        self.client.post(movement_url(filling), {"note": "doppelt"})
        self.assertEqual(fresh(self.target).quantity, 3)

    def test_a_note_is_required(self) -> None:
        before = snapshot()
        self.refused(self.client.post(movement_url(self.delivery),
                                      {"note": ""}), "note")
        self.assertEqual(snapshot(), before)

    def test_a_second_reversal_changes_nothing(self) -> None:
        self.client.post(movement_url(self.delivery), {"note": "x"})
        before = snapshot()
        self.client.post(movement_url(self.delivery), {"note": "y"})
        self.assertEqual(snapshot(), before)
        self.assertEqual(self.target.movements.filter(
            kind="reversal").count(), 1)

    def test_a_filling_whose_containers_are_gone_changes_nothing(
            self) -> None:
        filling = self.filling(self.target, 3)
        self.deliver(self.target, 5, batch=filling.batch)
        before = snapshot()
        self.client.post(movement_url(filling), {"note": "x"})
        self.assertEqual(snapshot(), before)

    def test_the_opening_cannot_be_reversed(self) -> None:
        opening = self.target.movements.get(kind="opening")
        before = snapshot()
        self.client.post(movement_url(opening), {"note": "x"})
        self.assertEqual(snapshot(), before)


class ConsumptionFormTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.target = self.item()

    def url(self) -> str:
        return item_url(self.target, "consumption")

    def data(self, **over: str) -> dict[str, str]:
        data = {"year": "2026", "quarter": "2", "count": "4"}
        data.update(over)
        return data

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        root = page(self.client.get(self.url()))
        self.assertEqual(form_names(root, "year"),
                         {"year", "quarter", "count"})

    def test_entered_consumption_replaced(self) -> None:
        """Scenario: Entered consumption replaced."""
        done = self.client.post(self.url(), self.data(count="4"))
        self.assertRedirects(done, item_url(self.target),
                             fetch_redirect_response=False)
        self.client.post(self.url(), self.data(count="5"))
        entered = EnteredConsumption.objects.get(item=self.target)
        self.assertEqual((entered.year, entered.quarter, entered.count),
                         (2026, 2, 5))
        self.assertMessageNames(done, "CH-0001", "Probe")

    def test_an_empty_count_removes_the_value(self) -> None:
        self.client.post(self.url(), self.data(count="4"))
        self.client.post(self.url(), self.data(count="4", quarter="3"))
        done = self.client.post(self.url(), self.data(count=""))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            list(EnteredConsumption.objects.values_list("quarter", "count")),
            [(3, 4)])

    def test_zero_is_a_value(self) -> None:
        self.client.post(self.url(), self.data(count="0"))
        self.assertEqual(EnteredConsumption.objects.get().count, 0)

    def test_refused_fields(self) -> None:
        before = snapshot()
        for field, value in (("count", "-1"), ("count", "x"),
                             ("quarter", "0"), ("quarter", "5"),
                             ("quarter", ""), ("year", ""),
                             ("year", "x")):
            with self.subTest(field=field, value=value):
                self.refused(self.client.post(
                    self.url(), self.data(**{field: value})), field)
        self.assertEqual(snapshot(), before)

    def test_a_quarter_with_historical_notes_is_refused(self) -> None:
        historical_note(
            self.kl, date=date(2025, 3, 12),
            lines=[historical_line(self.target, 4)])
        before = snapshot()
        self.refused(self.client.post(self.url(), self.data(
            year="2025", quarter="1")))
        self.assertEqual(snapshot(), before)
        self.client.post(self.url(), self.data(year="2025", quarter="2"))
        self.assertEqual(EnteredConsumption.objects.count(), 1)

    def test_it_changes_no_quantity(self) -> None:
        self.client.post(self.url(), self.data())
        self.assertEqual(fresh(self.target).quantity, 5)
        self.assertEqual(self.target.movements.count(), 1)


class StaleEditTests(FormCase):
    """An edit of a record's metadata keeps the count, amount or state
    a booking changed after the record was loaded."""

    def test_an_item_edit_keeps_a_delivery_booked_meanwhile(self) -> None:
        from inventory.forms import ItemEditForm
        item = self.item(quantity=5)
        form = ItemEditForm({"note": "Neu",
                             "status": "active"}, instance=fresh(item))
        self.assertTrue(form.is_valid())
        self.deliver(item, 2)
        form.save()
        self.assertEqual(fresh(item).quantity, 3)
        self.assertEqual(fresh(item).note, "Neu")

    def test_a_note_edit_keeps_a_reversal_booked_meanwhile(self) -> None:
        from inventory.bookings import reverse_historical
        from inventory.forms import NoteEditForm
        item = self.item()
        note = historical_note(
            self.kl, date=date(2025, 3, 12), lines=[historical_line(item, 4)])
        prod = make_recipient("Production", label_de="Produktion")
        form = NoteEditForm({"number": "LS-001", "recipient": str(prod.pk),
                             "note": ""}, instance=fresh(note))
        self.assertTrue(form.is_valid())
        reverse_historical(self.kl, note, note="falsch")
        form.save()
        self.assertTrue(fresh(note).reversed)
        self.assertEqual(fresh(note).recipient, prod)
