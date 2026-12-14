"""Tests of context and route selection in the new-order dialog."""

from math import floor

from urllib.parse import urlencode

from collection.models import Sequence
from inventory.models import Article
from tasks.models import Order

from . import (Element, context_form, demo_substance, field_value,
               make_article, make_item, make_vessel, order_form_data,
               order_stages, page)
from .collection_support import (
    add_longer_sequences, make_sequence, make_step, withdraw,
)
from .inventory_support import item_url
from .planning_support import HTMX, PlanningCase, has_date
from .registry_support import NEW_SUBSTANCE, substance_url
from .order_support import NEW, OrderCase, radio_value

SEQUENCE = "SEQ-0001"
ASA = "Acetylsalicylic acid"
CINNAMIC = "(E)-Cinnamic acid"


def route_value(root: Element) -> str | None:
    radios = root.find_all("input", name="route", type="radio")
    if radios:
        return next((radio.get("value") for radio in radios
                     if "checked" in radio.attrs), None)
    return field_value(root, "route")


def synthesis_links(root: Element) -> list[Element]:
    return [link for link in root.find_all("a")
            if link.text() == "Synthese planen"
            or link.get("href", "").startswith(NEW)]


def heading_context(root: Element) -> Element | None:
    return root.find(cls="lab-dialog-context")


class OrderDialogTests(OrderCase):

    def get_form(self, **query: str | int) -> Element:
        response = self.client.get(NEW, query, **HTMX)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_only_what_a_new_order_needs(self) -> None:
        root = self.get_form()
        self.assertIn("Mit Syntheseweg", root.text())
        self.assertIn("Ohne Syntheseweg", root.text())
        self.assertEqual(route_value(root), "sequence")
        self.assertIsNotNone(root.find("input", name="planned_start"))
        for gone in ("started", "steps_total", "ended", "cancelled",
                     "failed", "steps_done", "report", "qc_list"):
            self.assertIsNone(root.find(("input", "select", "textarea"),
                                        name=gone))
        self.assertIsNone(root.find(attrs={"data-task-stock-note": True}))
        boxes = root.find_all("input", type="checkbox", name="defaults")
        self.assertEqual({b.get("value") for b in boxes},
                         {"analytics", "filling", "report", "qc"})

    def test_plain_new_order_has_no_heading_context(self) -> None:
        self.assertIsNone(heading_context(self.get_form()))

    def test_new_substance_opens_a_subdialog_for_the_substance_picker(
            self) -> None:
        root = self.get_form()
        link = root.find("a", href=NEW_SUBSTANCE)
        self.assertIsNotNone(link)
        self.assertIn("Neue Substanz", link.text())
        self.assertIn("data-subdialog", link.attrs)
        wrapper = link.parent
        while wrapper and "subdialog-select" not in wrapper.get(
                "data-controller", "").split():
            wrapper = wrapper.parent
        self.assertIsNotNone(wrapper)
        self.assertIsNotNone(wrapper.find("select", name="substance"))

    def test_route_is_required_and_must_be_known(self) -> None:
        for route in (None, "", "both"):
            with self.subTest(route=route):
                data = order_form_data()
                if route is None:
                    del data["route"]
                else:
                    data["route"] = route
                response = self.client.post(NEW, data)
                self.assertEqual(response.status_code, 200)
                self.assertIn("route", context_form(response).errors)
                self.assertFalse(Order.objects.exists())

    def test_sequence_mode_requires_a_sequence(self) -> None:
        response = self.create(route="sequence")
        self.assertEqual(response.status_code, 200)
        self.assertIn("sequence", context_form(response).errors)
        self.assertFalse(Order.objects.exists())

    def test_stages_mode_ignores_sequence_and_start_step(self) -> None:
        for key, start in ((SEQUENCE, "2"), ("SEQ-9999", "not a stage")):
            with self.subTest(sequence=key, start_step=start):
                response = self.create(
                    substance=str(demo_substance(ASA).pk), route="steps",
                    sequence=key, start_step=start)
                self.assertEqual(response.status_code, 302)
                order = Order.objects.latest("pk")
                self.assertIsNone(order.sequence_id)
                self.assertEqual(order.start_step, 1)
                self.assertEqual(order_stages(order), [])

    def test_sequence_mode_ignores_steps_total(self) -> None:
        for total in ("5", "not a total"):
            with self.subTest(steps_total=total):
                response = self.create(
                    route="sequence", sequence=SEQUENCE, steps_total=total)
                self.assertEqual(response.status_code, 302)
                order = Order.objects.latest("pk")
                self.assertEqual((order.sequence.key, order.start_step),
                                 (SEQUENCE, 1))
                self.assertEqual(order_stages(order), [
                    (("OSDB-0001", 1), None), (("OSDB-0002", 1), None)])

    def test_sequence_target_fills_an_empty_substance_on_save(self) -> None:
        response = self.create(substance="", route="sequence",
                               sequence=SEQUENCE)
        self.assertEqual(response.status_code, 302)
        order = self.only_order()
        self.assertEqual(order.substance, demo_substance(ASA))
        self.assertEqual(order.sequence.key, SEQUENCE)

    def test_mode_and_sequence_follow_the_queried_substance(self) -> None:
        for name, route, key in ((ASA, "sequence", SEQUENCE),
                                 (CINNAMIC, "steps", "")):
            with self.subTest(substance=name):
                sid = demo_substance(name).pk
                root = self.get_form(substance=sid)
                self.assertEqual(field_value(root, "substance"), str(sid))
                self.assertEqual((route_value(root),
                                  field_value(root, "sequence")),
                                 (route, key))

    def test_lowest_sequence_id_is_the_default_for_its_target(self) -> None:
        higher = Sequence.objects.get(key=SEQUENCE)
        higher.key = "SEQ-0910"
        higher.save()
        lower = make_sequence(SEQUENCE, target=higher.target)
        for step in higher.steps.all():
            make_step(lower, step.entry, position=step.position)
        root = self.get_form(substance=higher.target_id)
        self.assertEqual(field_value(root, "sequence"), lower.key)

    def test_form_prefills_the_planning_lists_choice(self) -> None:
        asa = demo_substance(ASA)
        make_vessel(self.kl, substance=demo_substance("Salicylic acid"),
                    amount="1")
        root = self.get_form(substance=asa.pk, sequence=SEQUENCE,
                             start_step="2")
        self.assertEqual(route_value(root), "sequence")
        self.assertEqual(field_value(root, "substance"), str(asa.pk))
        self.assertEqual(field_value(root, "sequence"), SEQUENCE)
        self.assertEqual(radio_value(root, "start_step"), "2")
        self.assertIsNone(root.find(attrs={"data-task-stock-note": True}))

    def test_a_valid_queried_sequence_takes_precedence_over_the_default(
            self) -> None:
        first = Sequence.objects.get(key=SEQUENCE)
        selected = make_sequence("SEQ-0910", target=first.target)
        for step in first.steps.all():
            make_step(selected, step.entry, position=step.position)
        root = self.get_form(substance=first.target_id, sequence=selected.key)
        self.assertEqual(field_value(root, "sequence"), selected.key)

    def test_a_queried_sequence_that_does_not_count_is_ignored(self) -> None:
        withdraw("SEQ-0002")
        empty = make_sequence("SEQ-0901")
        cinnamic = demo_substance(CINNAMIC)
        for query, substance, route in (
            ({"substance": cinnamic.pk, "sequence": SEQUENCE},
             str(cinnamic.pk), "steps"),
            ({"sequence": "SEQ-9999"}, "", "sequence"),
            ({"sequence": "SEQ-0002"}, "", "sequence"),
            ({"sequence": empty.key}, "", "sequence"),
        ):
            with self.subTest(query=query):
                root = self.get_form(**query)
                self.assertEqual((field_value(root, "substance"),
                                  field_value(root, "sequence"),
                                  route_value(root)), (substance, "", route))

    def test_start_from_stock_without_a_target_article(self) -> None:
        """Scenario: Start from stock."""
        asa = demo_substance(ASA)
        salicylic = demo_substance("Salicylic acid")
        Article.objects.filter(substance__in=(asa, salicylic)).delete()
        title = Sequence.objects.get(key=SEQUENCE).title
        make_vessel(self.kl, substance=salicylic, source="made",
                    unit="g", amount="6")
        expected_link = "/inventory/intermediates/?" + urlencode({
            "q": salicylic.shown_name, "selected": salicylic.pk})
        for query in ({"sequence": SEQUENCE}, {"substance": asa.pk}):
            with self.subTest(query=query):
                root = self.get_form(**query)
                self.assertEqual(field_value(root, "substance"), str(asa.pk))
                self.assertEqual(field_value(root, "sequence"), SEQUENCE)
                self.assertEqual(radio_value(root, "start_step"), "2")
                text = root.text()
                self.assertIn("Zwischenprodukt vorrätig:", text)
                self.assertIn("6 g", text)
                self.assertIn("1 Charge", text)
                self.assertNotIn("Beginn ab Stufe 2:", text)
                link = root.find("a", href=expected_link)
                self.assertIsNotNone(link)
                self.assertEqual(link.text(), salicylic.shown_name)
                self.assertEqual(link.get("target"), "_blank")
                context = heading_context(root)
                if "sequence" in query:
                    self.assertIsNotNone(context)
                    self.assertEqual(context.text(), f"{SEQUENCE} · {title}")
                else:
                    self.assertIsNone(context)

        explicit = self.get_form(sequence=SEQUENCE, start_step="1")
        self.assertEqual(radio_value(explicit, "start_step"), "1")

    def test_step_list_reflects_feasible_starts(self) -> None:
        add_longer_sequences()
        make_vessel(self.kl, substance=demo_substance("Ethyl (E)-cinnamate"),
                    flask=True, amount="1")
        benzaldehyde = demo_substance("Benzaldehyde")
        make_vessel(self.kl, substance=benzaldehyde, amount="0")

        root = self.get_form(sequence="SEQ-0993", start_step="2")
        self.assertEqual(radio_value(root, "start_step"), "3")
        radios = {r.get("value"): r
                  for r in root.find_all("input", name="start_step",
                                         type="radio")}
        self.assertNotIn("disabled", radios["1"].attrs)
        self.assertIn("disabled", radios["2"].attrs)
        self.assertNotIn("disabled", radios["3"].attrs)
        self.assertIn("Benötigt Benzaldehyd – nicht vorrätig", root.text())
        self.assertIn("(E)-Zimtsäureethylester", root.text())

        make_vessel(self.kl, substance=benzaldehyde, amount="1")
        root = self.get_form(sequence="SEQ-0993", start_step="2")
        self.assertEqual(radio_value(root, "start_step"), "2")
        radios = {r.get("value"): r
                  for r in root.find_all("input", name="start_step",
                                         type="radio")}
        self.assertNotIn("disabled", radios["2"].attrs)
        self.assertIn("Benzaldehyd", root.text())

        root = self.get_form(sequence="SEQ-0993")
        self.assertEqual(radio_value(root, "start_step"), "3")

    def test_sequence_options_expose_target(self) -> None:
        select = self.get_form().find("select", name="sequence")
        self.assertIsNotNone(select)
        options = {opt.get("value"): opt for opt in select.find_all("option")
                   if opt.get("value")}
        self.assertEqual(set(options), {"SEQ-0001", "SEQ-0002"})
        for key in ("SEQ-0001", "SEQ-0002"):
            with self.subTest(sequence=key):
                target = Sequence.objects.get(key=key).target_id
                self.assertEqual(options[key].get("data-substance"),
                                 str(target))

    def test_sequence_named_alone_is_the_context_even_with_an_article(
            self) -> None:
        root = self.get_form(sequence=SEQUENCE)
        context = heading_context(root)
        self.assertIsNotNone(context)
        title = Sequence.objects.get(key=SEQUENCE).title
        self.assertEqual(context.text(), f"{SEQUENCE} · {title}")

    def test_unnumbered_article_context_uses_its_substance_name(self) -> None:
        substance = demo_substance(CINNAMIC)
        Article.objects.filter(substance=substance).delete()
        make_article(substance)
        root = self.get_form(substance=substance.pk)
        context = heading_context(root)
        self.assertIsNotNone(context)
        self.assertEqual(context.text(), "(E)-Zimtsäure")


class ForecastContextTests(PlanningCase):

    def test_article_context_shows_the_forecasts_runway_and_latest_start(
            self) -> None:
        item = self.demo_item()
        forecast = self.forecast("CH-0012")
        self.assertIsNotNone(forecast.runway)
        self.assertIsNotNone(forecast.latest_start)
        self.client.force_login(self.kl)
        response = self.client.get(NEW, {"substance": item.article_id}, **HTMX)
        self.assertEqual(response.status_code, 200)
        context = heading_context(page(response))
        self.assertIsNotNone(context)
        text = context.text()
        self.assertIn("CH-0012 · (E)-Zimtsäure", text)
        self.assertIn(f"Reichweite {floor(forecast.runway)} Tage", text)
        self.assertIn("Spätester Start", text)
        self.assertTrue(has_date(text.split("Spätester Start", 1)[1],
                                 forecast.latest_start), text)


class SynthesisLauncherTests(OrderCase):

    def assert_launcher(self, path: str, expected: str | None) -> None:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        links = synthesis_links(page(response))
        if expected is None:
            self.assertEqual(links, [], path)
        else:
            self.assertEqual(
                [(link.text(), link.get("href")) for link in links],
                [("Synthese planen", expected)], path)
            self.assertIn("data-dialog", links[0].attrs)

    def test_article_item_and_substance_offer_a_signed_in_launcher(
            self) -> None:
        cinnamic = demo_substance(CINNAMIC)
        item = make_item(self.kl, "CH-0012", substance=cinnamic)
        paths = (f"/inventory/articles/{cinnamic.pk}/", item_url(item),
                 substance_url(cinnamic))
        for path in paths:
            with self.subTest(path=path):
                self.assert_launcher(
                    path, f"{NEW}?substance={cinnamic.pk}&fixed=1")
        self.client.logout()
        for path in paths:
            with self.subTest(visitor_path=path):
                self.assert_launcher(path, None)

    def test_only_usable_sequences_offer_a_signed_in_launcher(self) -> None:
        withdraw("SEQ-0002")
        empty = make_sequence("SEQ-0901")
        for key in ("SEQ-0002", empty.key):
            with self.subTest(sequence=key):
                self.assert_launcher(f"/sequences/{key}/", None)
        with self.subTest(sequence=SEQUENCE):
            self.assert_launcher(f"/sequences/{SEQUENCE}/",
                                 f"{NEW}?sequence={SEQUENCE}&fixed=1")
        self.client.logout()
        self.assert_launcher(f"/sequences/{SEQUENCE}/", None)


class DefaultTasksTests(OrderCase):
    """Scenario: Default tasks (task-tracker: Order forms)."""

    def default_boxes(self, **query: str | int) -> dict[str, bool]:
        root = page(self.client.get(NEW, query, **HTMX))
        boxes = root.find_all("input", type="checkbox", name="defaults")
        return {b.get("value"): ("checked" in b.attrs) for b in boxes}

    def test_default_tasks_with_and_without_article(self) -> None:
        """Scenario: Default tasks."""
        from tasks.models import ChecklistItem, Task
        cinnamic = demo_substance(CINNAMIC)
        make_article(cinnamic, "CH-0012")
        self.assertEqual(
            self.default_boxes(substance=cinnamic.pk),
            {"analytics": True, "filling": True, "report": True, "qc": True})

        done = self.client.post(NEW, {
            **order_form_data(substance=str(cinnamic.pk), route="steps"),
            "defaults": ["analytics", "filling", "report", "qc"],
        })
        self.assertEqual(done.status_code, 302)
        first = Order.objects.latest("pk")
        self.assertEqual(first.stages.count(), 0)
        self.assertEqual(
            set(Task.objects.filter(order=first).values_list(
                "kind", flat=True)),
            {"report", "qc"})
        self.assertTrue(Task.objects.filter(
            order=first, stage=None, parent=None, kind="report").exists())
        self.assertTrue(Task.objects.filter(
            order=first, stage=None, parent=None, kind="qc").exists())

        asa = demo_substance(ASA)
        Article.objects.filter(substance=asa).delete()
        boxes = self.default_boxes(substance=asa.pk)
        self.assertEqual(
            boxes,
            {"analytics": True, "filling": False, "report": True, "qc": False})
        ticked = [k for k, v in boxes.items() if v]
        done2 = self.client.post(NEW, {
            **order_form_data(substance=str(asa.pk), route="sequence",
                              sequence=SEQUENCE, start_step="1"),
            "defaults": ticked,
        })
        self.assertEqual(done2.status_code, 302)
        second = Order.objects.latest("pk")
        stage1, stage2 = second.stages.order_by("position")
        self.assertEqual(
            list(Task.objects.filter(order=second, stage=stage1)
                 .values_list("kind", flat=True)), ["run"])
        run2 = Task.objects.get(order=second, stage=stage2, kind="run")
        analytics = Task.objects.get(order=second, parent=run2,
                                     kind="analytics")
        self.assertEqual(
            list(ChecklistItem.objects.filter(task=analytics)
                 .order_by("position").values_list("text", flat=True)),
            ["1H-NMR", "13C-NMR", "LC-MS / HPLC", "Reinheit bestätigt"])
        self.assertEqual(
            set(Task.objects.filter(order=second).values_list(
                "kind", flat=True)),
            {"run", "analytics", "report"})

    def test_the_analytics_goes_under_the_run_of_the_last_stage(
            self) -> None:
        """Requirement: Order forms (`Analytik` under the run of the last
        stage)."""
        from tasks.models import Task
        done = self.client.post(NEW, {
            **order_form_data(sequence="SEQ-0002", route="sequence"),
            "defaults": ["analytics"],
        })
        self.assertEqual(done.status_code, 302)
        order = Order.objects.latest("pk")
        first, last = order.stages.order_by("position")
        analytics = Task.objects.get(order=order, kind="analytics")
        self.assertEqual(analytics.parent, last.tasks.get(kind="run"))
        self.assertEqual(
            Task.objects.filter(parent__stage=first).count(), 0)

    def test_routed_order_with_article_gets_both_stage_defaults(self) -> None:
        from tasks.models import Task
        asa = demo_substance(ASA)
        make_article(asa)
        done = self.client.post(NEW, {
            **order_form_data(substance=str(asa.pk), route="sequence",
                              sequence=SEQUENCE, start_step="1"),
            "defaults": ["analytics", "filling", "report", "qc"],
        })
        self.assertEqual(done.status_code, 302)
        order = self.only_order()
        _, last = order.stages.order_by("position")
        filling = Task.objects.get(order=order, kind="filling")
        self.assertEqual(filling.stage, last)
        self.assertIsNone(filling.parent_id)
        self.assertIsNone(filling.item_id)

        analytics = Task.objects.get(order=order, kind="analytics")
        self.assertEqual(analytics.parent, last.tasks.get(kind="run"))

    def test_order_without_stages_gets_no_stage_defaults(self) -> None:
        from tasks.models import Task
        cinnamic = demo_substance(CINNAMIC)
        make_article(cinnamic, "CH-0012")
        done = self.client.post(NEW, {
            **order_form_data(substance=str(cinnamic.pk), route="steps"),
            "defaults": ["analytics", "filling", "report", "qc"],
        })
        self.assertEqual(done.status_code, 302)
        order = Order.objects.latest("pk")
        self.assertEqual(
            set(Task.objects.filter(order=order).values_list(
                "kind", flat=True)),
            {"report", "qc"})
