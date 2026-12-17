"""Form responses, actions and refresh regions for lab dialogs."""

import json
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

from django.urls import Resolver404, resolve

from inventory.models import Article, Batch, DeliveryNote, Item
from registry.models import Substance
from tasks.models import Order

from . import (Element, edit_data, field_value, make_group, make_order,
               make_place, make_substance, order_form_data, order_url, page,
               run_of)
from .inventory_support import (
    ARTICLES, BATCHES, DELIVERIES, HISTORICAL_NOTE, LIST, MAINTENANCE,
    NEW_ARTICLE, NEW_BATCH, NEW_ITEM, NEW_NOTE, NEW_OPEN, OPEN_DELIVERIES,
    TODAY, VESSELS,
    FormCase, batch_data,
    batch_url, collect_data, collect_url, fill_data, fresh, item_data,
    item_url, note_data, note_url, open_data, still_open, vessel_url,
)
from .journal_support import (
    JOURNAL, NEW_NOTEBOOK, make_notebook, notebook_url, run_journal_url,
)
from .main_lists_support import CHEMICALS, INTERMEDIATES, MAIN_LISTS, ORDERS
from .planning_support import NEW_ORDER
from .registry_support import (
    NEW_SUBSTANCE, REGISTRY, VOCABULARIES, build_registry, substance_url,
    term_url, vocabulary_model,
)
from .test_inventory_dialogs import (
    CONTROLS, HTMX, correction, errors_at, has_ancestor, heading_of, region,
)
from .test_planning_stock import StockCase
from .test_registry_forms import TREES, substance_data


class FormDialogTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        build_registry()
        self.first = self.item("CH-0012", size="10")
        self.second = self.item("CH-0013")
        self.batch_record = self.batch("CH-0012", number="KL0420")
        self.source = self.vessel("CH-0012", "mg", "50")
        self.order = make_order(self.kl, self.cinnamic, stages=1,
                                started=TODAY)
        self.step = self.order.stages.get()
        self.run = run_of(self.step)
        self.notebook = make_notebook(user=self.kl)
        self.note = DeliveryNote.objects.create(
            number="LS-1", date=TODAY, historical=True, created_by=self.kl)
        self.open_movement = self.open_delivery(self.first, 1)
        self.terms = {}
        for vocabulary in VOCABULARIES:
            self.terms[vocabulary] = vocabulary_model(
                vocabulary).objects.get_or_create(label="Dialog term")[0]

    def get_page(self, url: str) -> Element:
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return page(response)

    def assert_dialog_form(self, response: Any, url: str) -> Element:
        self.assertEqual(response.status_code, 200)
        root = page(response)
        for tag in ("html", "head", "body", "main", "nav", "dialog"):
            self.assertIsNone(root.find(tag), f"dialog answer has <{tag}>")
        forms = root.find_all("form")
        self.assertEqual(len(forms), 1)
        form = forms[0]
        self.assertEqual(form.get("method"), "post")
        post = form.get("hx-post")
        self.assertTrue(post, "form has no hx-post")
        self.assertEqual(form.get("hx-target"), "#lab-dialog-body")
        self.assertEqual(urlsplit(post).path, urlsplit(url).path)
        if urlsplit(url).path == NEW_NOTE:
            self.assertEqual(urlsplit(post).query, urlsplit(url).query)
        return form

    def assert_page_form(self, root: Element, url: str) -> Element:
        self.assertIsNotNone(root.find("header", cls="site-header"))
        main = root.find("main")
        self.assertIsNotNone(main)
        form = main.find("form")
        self.assertIsNotNone(form)
        self.assertEqual(form.get("method"), "post")
        self.assertNotIn("hx-post", form.attrs)
        self.assertEqual(
            urlsplit(form.get("action") or url).path, urlsplit(url).path)
        return main

    def selected_items_url(self) -> str:
        return NEW_OPEN + "?" + urlencode(
            {"item": [self.second.pk, self.first.pk]}, doseq=True)

    def test_every_form_answers_for_a_dialog(self) -> None:
        urls = [
            NEW_ORDER, order_url(self.order, "edit"), NEW_SUBSTANCE,
            substance_url(self.cinnamic.pk, "edit"),
            NEW_NOTEBOOK, notebook_url(self.notebook.code, "edit"),
            NEW_ARTICLE,
            f"/inventory/articles/{self.first.article.substance_id}/edit/",
            NEW_ITEM, NEW_BATCH,
            f"{NEW_BATCH}?run={self.run.pk}",
            batch_url(self.batch_record, "edit"),
            batch_url(self.batch_record, "vessels/new"),
            HISTORICAL_NOTE, self.selected_items_url(), collect_url(),
            note_url(self.note, "edit"), note_url(self.note, "reverse"),
        ]
        for vocabulary, term in self.terms.items():
            urls.extend([term_url(vocabulary, "new"),
                         term_url(vocabulary, term.pk, "edit")])
        for url in urls:
            with self.subTest(url=url):
                main = self.assert_page_form(self.get_page(url), url)
                response = self.client.get(url, **HTMX)
                form = self.assert_dialog_form(response, url)
                title = heading_of(main)
                self.assertTrue(title)
                self.assertEqual(heading_of(page(response)), title)
                if urlsplit(url).path.startswith(REGISTRY + "substances/"):
                    self.assertEqual(form.get("enctype"),
                                     "multipart/form-data")

    def test_the_open_delivery_form_prefills_the_selection_in_order(
            self) -> None:
        url = self.selected_items_url()
        for headers in ({}, HTMX):
            with self.subTest(dialog=bool(headers)):
                response = self.client.get(url, **headers)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                self.assertEqual(
                    [field_value(root, f"item_{index}") for index in range(3)],
                    [str(self.second.pk), str(self.first.pk), None])
                if headers:
                    self.assert_dialog_form(response, url)
                else:
                    self.assert_page_form(root, url)

    def assert_error_summary(self, root: Element, field: str) -> None:
        self.assertTrue(errors_at(root, field), f"no error beside {field}")
        control = root.find(CONTROLS, name=field)
        self.assertTrue(control.get("id"))
        summary = root.find("div", cls="lab-error-summary", role="alert")
        self.assertIsNotNone(summary, "the dialog has no error summary")
        link = summary.find("a", href="#" + control.get("id"))
        self.assertIsNotNone(link, f"the summary does not link to {field}")
        label = root.find("label", attrs={"for": control.get("id")})
        self.assertIsNotNone(label)
        label_text = label.text(
            skip=lambda node: node.get("aria-hidden") == "true")
        self.assertIn(label_text.rstrip(": "), link.text())
        visible = [node for node in root.find_all(CONTROLS)
                   if node.get("type") != "hidden"]
        self.assertLess(list(root.walk()).index(summary),
                        list(root.walk()).index(visible[0]))

    def test_correction_errors_link_to_the_count(self) -> None:
        url = item_url(self.first, "correct")
        count = fresh(self.first).quantity
        movements = self.first.movements.count()
        response = self.client.post(url, correction(count="x"), **HTMX)
        self.assertEqual(fresh(self.first).quantity, count)
        self.assertEqual(self.first.movements.count(), movements)
        self.assert_dialog_form(response, url)
        self.assert_error_summary(page(response), "count")

    def test_order_errors_link_to_the_substance(self) -> None:
        before = Order.objects.count()
        response = self.client.post(
            NEW_ORDER, order_form_data(substance="no-such-substance"), **HTMX)
        self.assertEqual(Order.objects.count(), before)
        self.assert_dialog_form(response, NEW_ORDER)
        self.assert_error_summary(page(response), "substance")

    def assert_field_mark(self, root: Element, name: str,
                          marked: bool = True) -> None:
        control = root.find(CONTROLS, name=name)
        self.assertIsNotNone(control, f"no control named {name}")
        label = root.find("label", attrs={"for": control.get("id")})
        self.assertIsNotNone(label, f"no label for {name}")
        self.assertEqual("*" in label.text(), marked, name)
        if marked:
            self.assertTrue(any(part.text() == "*" for part in label.find_all(
                attrs={"aria-hidden": "true"})), name)

    def test_required_marks_on_the_filling_labels(self) -> None:
        url = item_url(self.first, "fill")
        response = self.client.get(url, **HTMX)
        form = self.assert_dialog_form(response, url)
        for name in ("count", "date", "vessel", "note"):
            with self.subTest(field=name):
                self.assert_field_mark(form, name, marked=name != "note")
        self.assertIn("* Pflichtfeld", page(response).text())

    def test_required_marks_on_the_substance_labels(self) -> None:
        response = self.client.get(NEW_SUBSTANCE, **HTMX)
        form = self.assert_dialog_form(response, NEW_SUBSTANCE)
        self.assertEqual(form.find_all("input", name="chemical_classes"), [])
        classes = form.find("select", name="chemical_classes")
        self.assertIsNotNone(classes)
        self.assertIn("multiple", classes.attrs)
        for name in ("name", "group", "chemical_classes"):
            with self.subTest(field=name):
                self.assert_field_mark(form, name)
        self.assertIn("* Pflichtfeld", page(response).text())

    def test_open_delivery_recipient_and_rows_have_no_required_mark(
            self) -> None:
        form = self.assert_dialog_form(
            self.client.get(NEW_OPEN, **HTMX), NEW_OPEN)
        self.assert_field_mark(form, "recipient", marked=False)
        for column in ("item", "batch", "count"):
            for index in range(1):
                with self.subTest(column=column, row=index):
                    control = form.find(CONTROLS, name=f"{column}_{index}")
                    self.assertIsNotNone(control)
                    self.assertNotIn("required", control.attrs)
                    label = form.find(
                        "label", attrs={"for": control.get("id")})
                    if label is not None:
                        self.assertNotIn("*", label.text())
        table = form.find("table")
        self.assertIsNotNone(table)
        self.assertNotIn("*", table.text())

    def saved_event(self, response: Any) -> Any:
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.assertIn("HX-Trigger", response)
        trigger = response["HX-Trigger"]
        if trigger.strip() == "lab-saved":
            return None
        events = json.loads(trigger)
        self.assertIn("lab-saved", events)
        return events["lab-saved"]

    def test_an_order_edit_saves_and_shows_its_message(self) -> None:
        response = self.client.post(
            order_url(self.order, "edit"),
            edit_data(self.order, note="Neue Notiz"), **HTMX)
        self.assertEqual(fresh(self.order).note, "Neue Notiz")
        self.saved_event(response)
        self.assertEqual(self.messages_on(ORDERS),
                         [f"Auftrag {self.order.number} gespeichert."])

    def test_open_deliveries_save_without_a_record_in_the_event(self) -> None:
        count = fresh(self.second).quantity
        response = self.client.post(
            NEW_OPEN, open_data((self.second, 2)), **HTMX)
        self.assertEqual(fresh(self.second).quantity, count - 2)
        self.assertTrue(any(m.item_id == self.second.pk and m.count == 2
                            for m in still_open()))
        self.saved_event(response)

    def messages_on(self, url: str) -> list[str]:
        messages = self.get_page(url).find("ul", cls="lab-messages")
        if messages is None:
            return []
        return [li.text() for li in messages.find_all("li")]

    def test_a_stale_recipient_link_opens_the_current_form(self) -> None:
        url = collect_url("unknown-recipient")
        response = self.client.get(url, **HTMX)
        form = self.assert_dialog_form(response, collect_url())
        (delivery,) = form.find_all("input", name="delivery")
        self.assertEqual(delivery.get("value"), str(self.open_movement.pk))
        self.assertIn("checked", delivery.attrs)
        self.assertNotIn("HX-Trigger", response)

    def test_created_records_name_their_main_list_selection(self) -> None:
        substance = make_substance("fresh-article")
        cases = (
            ("article", NEW_ARTICLE, {"substance": str(substance.pk)},
             Article.objects.filter(substance=substance), "substance_id"),
            ("order", NEW_ORDER,
             order_form_data(substance=str(self.cinnamic.pk)),
             Order.objects.filter(substance=self.cinnamic), "number"),
            ("substance", NEW_SUBSTANCE,
             substance_data(self.get_page(NEW_SUBSTANCE)),
             Substance.objects.filter(name="Ethyl acetate"), "pk"),
            ("batch", NEW_BATCH, batch_data(),
             Batch.objects.filter(number="KL0412"), "pk"),
            ("item", NEW_ITEM, item_data(size="50"),
             Item.objects.filter(article=self.first.article, size=50), "pk"),
            ("note", HISTORICAL_NOTE, note_data((self.first, 1)),
             DeliveryNote.objects.filter(historical=True), "pk"),
        )
        for kind, url, data, records, attr in cases:
            with self.subTest(kind=kind):
                before = set(records.values_list("pk", flat=True))
                response = self.client.post(url, data, **HTMX)
                created = list(records.exclude(pk__in=before))
                self.assertEqual(len(created), 1, f"no new {kind}")
                detail = self.saved_event(response)
                self.assertIsInstance(detail, dict)
                selection = detail.get("select")
                self.assertIsInstance(selection, dict, "no selection sent")
                self.assertEqual(selection.get("kind"), kind)
                self.assertEqual(str(selection.get("value")),
                                 str(getattr(created[0], attr)))

    def test_article_edit_does_not_send_a_created_selection(self) -> None:
        url = f"/inventory/articles/{self.first.article.substance_id}/edit/"
        event = self.saved_event(self.client.post(
            url, {"category": ""}, **HTMX))
        self.assertEqual(event["article"], self.first.article_id)
        self.assertNotIn("select", event)

    def test_form_pages_post_without_htmx_to_their_record_pages(self) -> None:
        filling = item_url(self.first, "fill")
        for url in (filling, NEW_ORDER, NEW_NOTEBOOK):
            with self.subTest(url=url):
                self.assert_page_form(self.get_page(url), url)
        filled = self.client.post(filling, fill_data(
            count="1", amount="1", vessel=str(self.source.pk)))
        self.assertRedirects(filled, item_url(self.first),
                             fetch_redirect_response=False)
        order = self.client.post(NEW_ORDER, order_form_data(
            substance=str(self.cinnamic.pk), note="Als Seite"))
        created = Order.objects.filter(note="Als Seite").first()
        self.assertIsNotNone(created)
        self.assertRedirects(order, order_url(created),
                             fetch_redirect_response=False)
        notebook = self.client.post(NEW_NOTEBOOK, {
            "code": "KL-2", "user": self.kl.pk, "note": ""})
        self.assertRedirects(notebook, notebook_url("KL-2"),
                             fetch_redirect_response=False)

    def test_main_lists_name_only_their_own_created_record_kind(self) -> None:
        kinds = {"item": "item", "article": "article", "batch": "batch",
                 "delivery": "note", "bulk": "vessel", "vessel": "vessel",
                 "order": "order", "substance": "substance",
                 "historical-note": "note", "notebook": "notebook"}
        attribute = "data-master-detail-kind-value"
        for name, spec in MAIN_LISTS.items():
            with self.subTest(list=name):
                main = self.get_page(spec.path).find("main")
                controllers = [
                    node for node in main.find_all(
                        attrs={"data-controller": True})
                    if "master-detail" in node.get("data-controller").split()
                ]
                self.assertTrue(controllers)
                expected = [kinds[name]] if name in kinds else []
                self.assertEqual([node.get(attribute) for node in controllers
                                  if attribute in node.attrs], expected)

    def test_vessel_page_actions_open_their_forms_in_dialogs(self) -> None:
        main = self.get_page(vessel_url(self.source)).find("main")
        for label, action in (("Entnahme", "withdraw"),
                              ("Umfüllen", "transfer"),
                              ("Korrigieren", "correct"),
                              ("Bearbeiten", "edit")):
            with self.subTest(action=label):
                link = main.find("a", href=vessel_url(self.source, action))
                self.assertIsNotNone(link, label)
                self.assertEqual(link.text(), label)
                self.assertIn("data-dialog", link.attrs)

    def test_selection_button_requests_the_open_delivery_dialog(self) -> None:
        root = self.get_page(LIST)
        pick = root.find("form", id="pick")
        self.assertIsNotNone(pick)
        self.assertEqual(pick.get("method"), "get")
        self.assertEqual(pick.get("action"), NEW_OPEN)
        button = pick.find("button", type="submit")
        self.assertIsNotNone(button)
        self.assertEqual(button.text(), "Auswahl abgeben")
        boxes = root.find_all("input", type="checkbox", form="pick",
                              name="item")
        self.assertLessEqual({str(self.first.pk), str(self.second.pk)},
                             {box.get("value") for box in boxes})
        self.assertIn("data-dialog", pick.attrs)

    def test_form_links_open_dialogs_where_they_are_offered(self) -> None:
        bare = self.item(None, "Ohne Nummer")
        aceto = Substance.objects.get(name="Acetophenone")
        intermediate = self.vessel(substance=aceto)
        purchased = make_substance("Benzaldehyde",
                                   group=make_group("Reagents"))
        chemical = self.vessel(substance=purchased, source="bought")
        order_edit = order_url(self.order, "edit")
        substance_edit = substance_url(self.cinnamic.pk, "edit")
        book = f"{NEW_OPEN}?item={self.first.pk}"
        batch_edit = batch_url(self.batch_record, "edit")
        new_vessel = batch_url(self.batch_record, "vessels/new")
        vessel_create = f"{VESSELS}new/"
        record = f"{NEW_BATCH}?run={self.run.pk}"
        withdraw = (f"{vessel_url(self.source, 'withdraw')}"
                    f"?run={self.run.pk}")
        note_edit = note_url(self.note, "edit")
        note_reverse = note_url(self.note, "reverse")
        notebook_edit = notebook_url(self.notebook.code, "edit")
        sid = str(bare.article.substance_id)
        article_page = f"/inventory/articles/{sid}/"
        article_actions = (article_page + "number/",
                           f"{NEW_ITEM}?article={sid}&fixed=1",
                           article_page + "edit/")
        pages = {
            f"{ORDERS}?selected={self.order.number}": (NEW_ORDER, order_edit),
            order_url(self.order): (order_edit, record, withdraw),
            f"{REGISTRY}?selected={self.cinnamic.pk}":
                (NEW_SUBSTANCE, substance_edit),
            substance_url(self.cinnamic.pk): (substance_edit,),
            JOURNAL: (NEW_NOTEBOOK,),
            notebook_url(self.notebook.code): (notebook_edit,),
            f"{LIST}?selected={self.first.pk}": (NEW_ITEM, book),
            item_url(self.first): (book, item_url(self.first, "fill")),
            f"{ARTICLES}?selected={sid}": (NEW_ARTICLE, *article_actions),
            article_page: article_actions,
            f"{BATCHES}?selected={self.batch_record.pk}":
                (NEW_BATCH, new_vessel, batch_edit),
            batch_url(self.batch_record): (new_vessel, batch_edit),
            f'{MAIN_LISTS["bulk"].path}?selected={self.source.pk}':
                (f"{vessel_create}?scope=bulk",
                 f"{item_url(self.first, 'fill')}?vessel={self.source.pk}"),
            f"{VESSELS}?selected={self.source.pk}":
                (vessel_create, vessel_url(self.source, "edit")),
            f"{INTERMEDIATES}?selected={aceto.pk}":
                (NEW_BATCH, f"{NEW_BATCH}?substance={aceto.pk}&fixed=1"),
            f"{CHEMICALS}?selected={purchased.pk}":
                (NEW_BATCH + "?source=bought",
                 f"{NEW_BATCH}?substance={purchased.pk}"
                 "&source=bought&fixed=1"),
            f"{DELIVERIES}?selected={self.note.pk}": (NEW_NOTE,),
            note_url(self.note): (note_edit, note_reverse),
            OPEN_DELIVERIES: (NEW_OPEN, collect_url()),
            MAINTENANCE: (HISTORICAL_NOTE,),
            "/procedures/": ("/procedures/new/",),
            "/sequences/": ("/sequences/new/",),
        }
        for vocabulary, term in self.terms.items():
            pages[term_url(vocabulary)] = (
                term_url(vocabulary, "new"),
                term_url(vocabulary, term.pk, "edit"))
        labels = {record: "Charge erfassen", book: "Abgabe buchen",
                  NEW_OPEN: "Abgabe buchen",
                  HISTORICAL_NOTE: "Historischer Lieferschein",
                  collect_url(): "Lieferschein erstellen"}
        form_routes = {
            "order_new", "order_edit", "substance_new", "substance_edit",
            "term_new", "term_edit", "notebook_new", "notebook_edit",
            "item_new", "item_edit", "item_fill", "item_correct",
            "item_consumption", "movement_reverse", "article_number",
            "batch_new", "batch_edit", "vessel_new", "vessel_edit",
            "vessel_create",
            "vessel_withdraw", "vessel_transfer", "vessel_correct",
            "note_new", "open_new", "note_historical", "note_edit",
            "note_reverse", "procedure_new", "sequence_new",
        }
        for url, expected in pages.items():
            with self.subTest(page=url):
                root = self.get_page(url)
                links = root.find("main").find_all("a", href=True)
                self.assertLessEqual(set(expected),
                                     {link.get("href") for link in links})
                missing = []
                for link in links:
                    href = link.get("href")
                    path = urlsplit(href).path
                    if href in labels:
                        self.assertEqual(link.text(), labels[href])
                    if not path.startswith("/"):
                        continue
                    try:
                        name = resolve(path).url_name
                    except Resolver404:
                        continue
                    if name in form_routes and "data-dialog" not in link.attrs:
                        missing.append(href)
                account_dialogs = [
                    link.get("href") for link in root.find_all(
                        "a", attrs={"data-dialog": True})
                    if link.get("href", "").startswith("/accounts/")
                ]
                self.assertEqual(account_dialogs, [])
                self.assertEqual(missing, [], "form links missing data-dialog")

    def test_an_order_action_and_run_journal_stay_on_the_page(self) -> None:
        planned = make_order(self.kl, self.cinnamic, stages=1)
        root = self.get_page(order_url(planned))
        start = root.find("form", action=order_url(planned, "start"))
        self.assertIsNotNone(start)
        self.assertEqual(start.get("method"), "post")
        self.assertNotIn("data-dialog", start.attrs)
        self.assertIsNotNone(start.find("button", type="submit"))

        root = self.get_page(order_url(self.order))
        journal = root.find(
            "form", action=run_journal_url(self.run))
        self.assertIsNotNone(journal)
        self.assertEqual(journal.get("method"), "post")
        self.assertNotIn("data-dialog", journal.attrs)
        self.assertIsNotNone(journal.find("input", name="journal_entry"))

    def assert_record_refresh_region(self, root: Element) -> str:
        main = root.find("main")
        title = main.find("h1")
        self.assertIsNotNone(title)
        wrapper = region(title)
        self.assertIsNotNone(wrapper, "no refresh region around the heading")
        identifier = wrapper.get("id")
        self.assertTrue(identifier)
        self.assertEqual(len(root.find_all(id=identifier)), 1)
        self.assertTrue(has_ancestor(wrapper, main))
        content = main.find_all(("h2", "h3", "table", "form", "a"))
        for cls in ("badge", "record-body", "lab-empty"):
            content.extend(main.find_all(cls=cls))
        for node in content:
            self.assertTrue(has_ancestor(node, wrapper),
                            f"unrefreshed <{node.tag}> {node.text()}")
        return identifier

    def test_record_and_plain_list_refresh_regions_include_band_and_body(
            self) -> None:
        paths = [
            order_url(self.order), substance_url(self.cinnamic.pk),
            batch_url(self.batch_record), vessel_url(self.source),
            note_url(self.note), notebook_url(self.notebook.code),
            *(term_url(vocabulary) for vocabulary in VOCABULARIES),
        ]
        for url in paths:
            with self.subTest(page=url):
                self.assert_record_refresh_region(self.get_page(url))

    def test_empty_plain_lists_keep_their_refresh_regions(self) -> None:
        for url, record in ((term_url("projects"), self.terms["projects"]),):
            with self.subTest(page=url):
                populated = self.get_page(url)
                record.delete()
                empty = self.get_page(url)
                self.assertEqual(self.assert_record_refresh_region(populated),
                                 self.assert_record_refresh_region(empty))

    def test_article_category_choices_are_in_a_refresh_region(self) -> None:
        root = self.get_page(ARTICLES)
        category = root.find("select", name="category")
        self.assertIsNotNone(category)
        wrapper = region(category)
        self.assertIsNotNone(wrapper, "category filter is not refreshed")
        self.assertTrue(wrapper.get("id"))
        self.assertEqual(len(root.find_all(id=wrapper.get("id"))), 1)

    def test_delivery_note_edits_reversals_and_collections_answer_204(
            self) -> None:
        edits = (
            (note_url(self.note, "edit"),
             {"number": self.note.number, "recipient": "", "note": "Neu"}),
            (note_url(self.note, "reverse"), {"note": "Doppelt erfasst"}),
            (collect_url(), collect_data([self.open_movement], number="LS-2")),
        )
        for url, data in edits:
            with self.subTest(url=url):
                self.saved_event(self.client.post(url, data, **HTMX))
        note = fresh(self.note)
        self.assertEqual(note.note, "Neu")
        self.assertTrue(note.reversed)
        collected = fresh(self.open_movement).delivery_note
        self.assertIsNotNone(collected, "the open delivery was not collected")
        self.assertEqual(collected.number, "LS-2")

    def test_batch_from_a_run_batch_edit_and_new_vessel_answer_204(
            self) -> None:
        shelf = make_place("Shelf 3", label_de="Regal 3")
        posts = (
            (f"{NEW_BATCH}?run={self.run.pk}",
             batch_data(amount="5")),
            (batch_url(self.batch_record, "edit"),
             {"number": self.batch_record.number, "note": "Geändert"}),
            (batch_url(self.batch_record, "vessels/new"),
             {"amount": "5", "unit": "g", "location": str(shelf.pk),
              "note": "Reserve"}),
        )
        for url, data in posts:
            with self.subTest(url=url):
                self.saved_event(self.client.post(url, data, **HTMX))
        self.assertTrue(Batch.objects.filter(
            run=self.run, number="KL0412").exists())
        self.assertEqual(fresh(self.batch_record).note, "Geändert")
        self.assertTrue(self.batch_record.vessels.filter(
            location=shelf).exists())

    def test_substance_edit_answers_204(self) -> None:
        url = substance_url(self.cinnamic.pk, "edit")
        data = substance_data(self.get_page(url), note="Geändert")
        response = self.client.post(url, data, **HTMX)
        self.assertEqual(fresh(self.cinnamic).note, "Geändert")
        self.saved_event(response)

    def test_notebook_creation_and_edit_answer_204(self) -> None:
        new = {"code": "KL-2", "user": self.kl.pk, "note": "Angelegt"}
        edit = {"user": self.kl.pk, "note": "Geändert"}
        for url, data in ((NEW_NOTEBOOK, new),
                          (notebook_url(self.notebook.code, "edit"), edit)):
            with self.subTest(url=url):
                self.saved_event(self.client.post(url, data, **HTMX))
        self.assertEqual(fresh(self.notebook).note, "Geändert")
        self.assertIn("Angelegt", self.get_page(notebook_url("KL-2")).text())

    def test_vocabulary_terms_save_in_the_dialog(self) -> None:
        for vocabulary, term in self.terms.items():
            new_data = {"label": "Fresh", "label_de": "Neu"}
            edit_data = {"label": "Dialog term", "label_de": "Bearbeitet"}
            if vocabulary in TREES:
                new_data["parent"] = ""
                edit_data["parent"] = ""
            posts = (
                (term_url(vocabulary, "new"), new_data),
                (term_url(vocabulary, term.pk, "edit"), edit_data),
            )
            for url, data in posts:
                with self.subTest(url=url):
                    self.saved_event(self.client.post(url, data, **HTMX))
            self.assertTrue(vocabulary_model(vocabulary).objects.filter(
                label="Fresh", label_de="Neu").exists())
            self.assertEqual(fresh(term).label_de, "Bearbeitet")

    def test_sheet_width_for_delivery_and_consumption_forms(self) -> None:
        for url in (NEW_OPEN, item_url(self.first, "consumption")):
            with self.subTest(url=url):
                response = self.client.get(url, **HTMX)
                self.assert_dialog_form(response, url)
                root = page(response)
                self.assertIsNotNone(root.find(cls="lab-dialog--sheet"))

    def test_filling_dialog_names_its_item_in_the_header(self) -> None:
        url = item_url(self.first, "fill")
        response = self.client.get(url, **HTMX)
        self.assert_dialog_form(response, url)
        root = page(response)
        title = root.find(("h1", "h2", "h3"))
        field = root.find(CONTROLS, name="count")
        self.assertIsNotNone(title)
        self.assertIsNotNone(field)
        nodes = list(root.walk())
        context = nodes[nodes.index(title) + 1:nodes.index(field)]
        self.assertTrue(
            any(str(self.first) in node.text() for node in context
                if not has_ancestor(title, node)
                and not has_ancestor(field, node)),
            "the dialog has no context line naming the item")


class PlanningFormLinkTests(StockCase):

    def test_filling_and_both_synthesis_actions_open_dialogs(self) -> None:
        fill = self.planned_item("NV-1", quantity=1)
        self.vessel("NV-1", "mg", "50")
        planned = self.planned_item("NV-2", quantity=10)
        asa = self.asa()
        self.stock("Salicylic acid")
        cases = (
            ("NV-1", "Abfüllen 1 mg", item_url(fill, "fill")),
            ("NV-2", "Synthese planen",
             f"{NEW_ORDER}?substance={planned.article.substance_id}&fixed=1"),
            ("CH-0010", "Synthese planen über SEQ-0001 ab Stufe 2, "
             "Salicylsäure vorrätig",
             f"{NEW_ORDER}?substance={asa.article.substance_id}"
             "&sequence=SEQ-0001&start_step=2&fixed=1"),
        )
        for article, label, url in cases:
            with self.subTest(action=label):
                actions = self.actions(article)
                links = [link for link in actions.find_all("a")
                         if link.text() == label]
                self.assertEqual([link.get("href") for link in links], [url])
                self.assertIn("data-dialog", links[0].attrs)
