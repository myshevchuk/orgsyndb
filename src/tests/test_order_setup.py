"""Tests of new-order setup, feasible starts, planned start and priority
override (task-tracker: Order record, Order forms, Order list, Order
details, Orders in the admin; production-planning: Computed priority on
orders, Starting from stock)."""

import math
from typing import Any
from datetime import date, timedelta
from urllib.parse import urlencode

from django.db import models
from django.test import override_settings

from inventory.models import Article
from planning import plan
from tasks.models import Order

from . import (Element, context_form, demo_substance, edit_data, field_value,
               load_demo_registry, make_article, make_batch,
               make_demo_accounts, make_demo_notebooks, make_order, make_user,
               make_vessel, numbers, order_form_data, order_url, page, past,
               substance_for, table)
from .collection_support import (add_longer_sequences, make_sequence,
                                 seed_base_collection)
from .inventory_support import TODAY, has_amount
from .main_lists_support import HTMX, must_pane
from .order_support import NEW, OrderCase, history_text, radio_value
from .planning_support import PlanningCase, has_date, metadata, titles
from .registry_support import substance_url
from .test_inventory_dialogs import errors_at
from .widget_support import kv_rows

ASA = "Acetylsalicylic acid"
CINNAMIC = "(E)-Cinnamic acid"



def start_errors(root: Any) -> list[str]:
    """The errors at the start step: those under the new-order form's
    step list, or beside the edit form's number field."""
    steps = root.find("fieldset", id="id_start_step")
    if steps is None:
        return errors_at(root, "start_step")
    return [e.text() for e in steps.find_all("ul", cls="errorlist")]


def planned_start_shown(root: Element, label: str) -> str:
    """The planned start the order page shows beside LABEL."""
    for span in root.find_all("span"):
        if span.text().strip().startswith(label) and span.find("strong"):
            return span.find("strong").text().strip()
    raise AssertionError(f"the page shows no {label}")

class OrderModelSetupTests(PlanningCase):
    """Tasks 1.1 and 1.4: priority nullability, planned_start and
    history."""

    def test_order_priority_is_nullable_without_default(self) -> None:
        field = Order._meta.get_field("priority")
        self.assertTrue(field.null)
        self.assertTrue(field.blank)
        self.assertIs(field.default, models.NOT_PROVIDED)
        self.assertIsNone(Order().priority)
        order = make_order(self.kl, substance="Aspirin")
        order.refresh_from_db()
        self.assertIsNone(order.priority)

    def test_planned_start_is_optional_and_allows_past_or_future(self) -> None:
        field = Order._meta.get_field("planned_start")
        self.assertIsInstance(field, models.DateField)
        self.assertTrue(field.null)
        self.assertTrue(field.blank)
        aspirin = substance_for("Aspirin")
        for day in (None, past(1), TODAY, date(2999, 1, 1)):
            with self.subTest(planned_start=day):
                order = Order(created_by=self.kl, substance=aspirin,
                              planned_start=day)
                order.full_clean(exclude=["number"])
                self.assertEqual(order.state, "planned")

    def test_planned_start_changes_no_planning_figure(self) -> None:
        self.planned_item("NV-1", quantity=10)
        substance = substance_for("NV-1")
        without = make_order(self.kl, substance=substance)
        earlier = make_order(self.kl, substance=substance,
                             planned_start=TODAY - timedelta(days=10))
        later = make_order(self.kl, substance=substance,
                           planned_start=TODAY + timedelta(days=30))
        found = plan.Plan(TODAY)
        expected_prio = found.order_priority(without)
        for order in (earlier, later):
            with self.subTest(planned_start=order.planned_start):
                self.assertEqual(found.order_priority(order), expected_prio)
        lines = {line.order.pk: (line.end, line.late)
                 for line in found.row(found.forecast("NV-1")).orders}
        self.assertEqual(lines[earlier.pk], lines[without.pk])
        self.assertEqual(lines[later.pk], lines[without.pk])


class PriorityOverrideTests(PlanningCase):
    """Task 1.2: entered priority takes precedence over forecast, default
    is medium marked Standard, slack stays available."""

    def setUp(self) -> None:
        super().setUp()
        self.planned_item("NV-1", quantity=10)

    def test_order_priority_precedence_and_marks(self) -> None:
        """Scenarios: Computed priority, An entered priority takes
        precedence, Ended order without an entered priority."""
        computed = make_order(self.kl, substance="NV-1")
        entered = make_order(self.kl, substance="NV-1", priority="low")
        ended = make_order(self.kl, substance="NV-1",
                           started=date(2026, 9, 1), ended=date(2026, 9, 20))
        plain = make_order(self.kl, substance="Aspirin")

        p_comp = plan.order_priority(computed, TODAY)
        self.assertEqual((p_comp.priority, p_comp.computed), ("high", True))
        self.assertEqual(math.floor(p_comp.slack), 11)

        p_ent = plan.order_priority(entered, TODAY)
        self.assertEqual((p_ent.priority, p_ent.computed), ("low", False))
        self.assertEqual(math.floor(p_ent.slack), 11)

        p_end = plan.order_priority(ended, TODAY)
        self.assertEqual((p_end.priority, p_end.computed, p_end.slack),
                         ("medium", False, None))

        _, rows_de = table(self.get("/orders/?state=all"))
        by_num = {row["Nr."].text(): row["Priorität"] for row in rows_de}
        self.assertIn("hoch", by_num[computed.number].text())
        self.assertIn("berechnet", by_num[computed.number].text())
        self.assertIn("11 Tage", titles(by_num[computed.number]))

        self.assertIn("niedrig", by_num[entered.number].text())
        self.assertIn("manuell", by_num[entered.number].text())
        self.assertNotIn("berechnet", by_num[entered.number].text())

        for order in (ended, plain):
            with self.subTest(order=order.number, lang="de"):
                cell = by_num[order.number].text()
                self.assertIn("mittel", cell)
                self.assertIn("Standard", cell)
                self.assertNotIn("manuell", cell)
                self.assertNotIn("berechnet", cell)

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            _, rows_en = table(self.get("/orders/?state=all"))
        by_num_en = {row["No."].text(): row["Priority"].text()
                     for row in rows_en}
        self.assertIn("medium", by_num_en[ended.number])
        self.assertIn("default", by_num_en[ended.number])
        self.assertIn("entered", by_num_en[entered.number])
        self.assertIn("computed", by_num_en[computed.number])

    def test_entered_over_computed_on_order_list(self) -> None:
        """Scenario: Entered over computed."""
        first = make_order(self.kl, substance="NV-1")
        second = make_order(self.kl, substance="NV-1", priority="low")
        third = make_order(self.kl, substance="Aspirin", priority="high",
                           started=TODAY - timedelta(days=2))
        fourth = make_order(self.kl, substance="Aspirin", priority="medium")

        all_rows = self.get("/orders/")
        shown_all = numbers(all_rows)
        self.assertLess(shown_all.index(first.number),
                        shown_all.index(fourth.number))
        self.assertLess(shown_all.index(fourth.number),
                        shown_all.index(second.number))
        _, table_rows = table(all_rows)
        by_num = {row["Nr."].text(): row["Priorität"].text()
                  for row in table_rows}
        self.assertIn("hoch", by_num[first.number])
        self.assertIn("berechnet", by_num[first.number])
        self.assertIn("niedrig", by_num[second.number])
        self.assertIn("manuell", by_num[second.number])

        self.assertEqual(numbers(self.get("/orders/?priority=high")),
                         [first.number, third.number])
        self.assertEqual(numbers(self.get("/orders/?priority=low")),
                         [second.number])

    def test_entered_priority_keeps_slack_and_late_mark(self) -> None:
        self.planned_item("NV-5", quantity=5)
        in_time = make_order(self.kl, substance="NV-1", priority="low")
        no_slack = make_order(self.kl, substance="Aspirin", priority="low")
        late = make_order(self.kl, substance="NV-5", priority="low")

        self.assertEqual(numbers(self.get("/orders/")),
                         [late.number, in_time.number, no_slack.number])

        late_page = self.get(order_url(late))
        late_slack = late_page.find(cls="order-slack")
        self.assertIsNotNone(late_slack)
        self.assertTrue(late_slack.text().startswith(
            "Auftrag -25 Tage verspätet"), late_slack.text())
        late_prio = late_page.find(cls="order-summary__priority").text()
        self.assertIn("niedrig", late_prio)
        self.assertIn("manuell", late_prio)

        in_time_page = self.get(order_url(in_time))
        in_time_slack = in_time_page.find(cls="order-slack")
        self.assertIsNotNone(in_time_slack)
        self.assertTrue(in_time_slack.text().startswith(
            "Auftrag 11 Tage"), in_time_slack.text())
        in_time_prio = in_time_page.find(cls="order-summary__priority").text()
        self.assertIn("niedrig", in_time_prio)
        self.assertIn("manuell", in_time_prio)

    def test_details_pane_shows_standard_and_manual_marks(self) -> None:
        plain = make_order(self.kl, substance="Aspirin")
        manual = make_order(self.kl, substance="NV-1", priority="low")
        for order, label, mark in ((plain, "mittel", "Standard"),
                                   (manual, "niedrig", "manuell")):
            with self.subTest(order=order.number):
                response = self.client.get(
                    f"/orders/{order.number}/detail/", **HTMX)
                self.assertEqual(response.status_code, 200)
                pane = must_pane(page(response))
                prio = dict(kv_rows(pane))["Priorität"].text()
                self.assertIn(label, prio)
                self.assertIn(mark, prio)


class AdminPriorityTests(PlanningCase):
    """Task 1.3: Admin priority column and filter show entered priority,
    `–` for none."""

    def setUp(self) -> None:
        super().setUp()
        self.staff = make_user("boss", "BO", is_staff=True,
                               is_superuser=True)
        self.planned_item("NV-1", quantity=10)
        self.none_order = make_order(self.kl, substance="NV-1")
        self.low_order = make_order(self.kl, substance="NV-1", priority="low")
        self.high_order = make_order(self.kl, substance="Aspirin",
                                     priority="high")
        self.client.force_login(self.staff)

    def _priority_cell(self, root, order: Order) -> str:
        table_el = root.find("table", id="result_list")
        self.assertIsNotNone(table_el)
        col = next(i for i, th in enumerate(
            table_el.find("thead").find_all("th"))
                   if "Priorität" in th.text())
        for row in table_el.find("tbody").find_all("tr"):
            if order.number in row.text():
                cells = [c for c in row.children
                         if hasattr(c, "tag") and c.tag in ("th", "td")]
                return cells[col].text().strip()
        self.fail(f"missing row for {order.number}")

    def test_admin_priority_column_and_filter(self) -> None:
        root = self.get("/admin/tasks/order/")
        self.assertEqual(self._priority_cell(root, self.none_order), "–")
        self.assertEqual(self._priority_cell(root, self.low_order), "niedrig")
        self.assertEqual(self._priority_cell(root, self.high_order), "hoch")

        sidebar = root.find(id="changelist-filter")
        self.assertIsNotNone(sidebar)
        links = {a.text().strip(): a.get("href")
                 for a in sidebar.find_all("a")}
        self.assertIn("–", links)
        self.assertIn("hoch", links)

        none_page = self.get("/admin/tasks/order/" + links["–"])
        none_text = none_page.find("table", id="result_list").text()
        self.assertIn(self.none_order.number, none_text)
        self.assertNotIn(self.low_order.number, none_text)
        self.assertNotIn(self.high_order.number, none_text)

        high_page = self.get("/admin/tasks/order/" + links["hoch"])
        high_text = high_page.find("table", id="result_list").text()
        self.assertIn(self.high_order.number, high_text)
        self.assertNotIn(self.none_order.number, high_text)
        self.assertNotIn(self.low_order.number, high_text)


class OrderHistorySetupTests(OrderCase):
    """Task 1.4: History lists planned_start changes and priority None."""

    def test_history_lists_planned_start_and_automatic_priority(self) -> None:
        self.client.post(NEW, order_form_data(priority=""))
        order = self.only_order()
        self.change(order, planned_start="2026-11-10", priority="high")
        order.refresh_from_db()
        self.change(order, planned_start="2026-11-15", priority="")
        order.refresh_from_db()
        self.change(order, planned_start="")

        text = history_text(page(self.client.get(order_url(order))))
        self.assertIn("Geplanter Beginn", text)
        self.assertIn("– → 10.11.2026", text)
        self.assertIn("10.11.2026 → 15.11.2026", text)
        self.assertIn("15.11.2026 → –", text)
        self.assertIn("– → hoch", text)
        self.assertIn("hoch → –", text)

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_text = history_text(page(self.client.get(order_url(order))))
        self.assertIn("Planned start", en_text)
        self.assertIn("– → 2026-11-10", en_text)


class FeasibleStartTests(OrderCase):
    """Tasks 2.1 and 2.2: Feasible starts enforced in StageChange and shown
    as a step radio list in the new-order form."""

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        add_longer_sequences()

    def _post_edit(self, order: Order, **over: str):
        data = edit_data(order, **over)
        if data.get("priority") is None:
            data["priority"] = ""
        return self.client.post(order_url(order, "edit"), data)

    def test_new_order_refuses_infeasible_start_step(self) -> None:
        """Scenario: A start step without its intermediate."""
        get_root = page(self.client.get(
            f"{NEW}?sequence=SEQ-0001&start_step=2"))
        self.assertEqual(radio_value(get_root, "start_step"), "1")
        radios = {r.get("value"): r for r in get_root.find_all(
            "input", name="start_step", type="radio")}
        self.assertNotIn("disabled", radios["1"].attrs)
        self.assertIn("disabled", radios["2"].attrs)
        self.assertIn("Benötigt Salicylsäure – nicht vorrätig",
                      get_root.text())

        done = self.create(sequence="SEQ-0001", start_step="2")
        self.assertEqual(done.status_code, 200)
        self.assertEqual(
            start_errors(page(done)),
            ["Stufe 2 ist nicht wählbar: Salicylsäure ist nicht vorrätig."])
        self.assertFalse(Order.objects.exists())

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_done = self.create(sequence="SEQ-0001", start_step="2")
        self.assertEqual(
            start_errors(page(en_done)),
            ["Stage 2 cannot be chosen: Salicylic acid is not in stock."])

    def test_edit_form_refuses_infeasible_start_on_replan(self) -> None:
        """Scenario: Stock used up after planning."""
        self.create(sequence="SEQ-0001", start_step="1")
        order = self.only_order()
        self.assertEqual(self._post_edit(order, note="Bleibt").status_code,
                         302)
        order.refresh_from_db()
        self.assertEqual(order.note, "Bleibt")

        refused = self._post_edit(order, start_step="2")
        self.assertEqual(refused.status_code, 200)
        self.assertEqual(
            start_errors(page(refused)),
            ["Stufe 2 ist nicht wählbar: Salicylsäure ist nicht vorrätig."])
        order.refresh_from_db()
        self.assertEqual((order.start_step, order.stages.count()), (1, 2))

    def test_feasible_starts_are_a_set_not_a_maximum(self) -> None:
        make_vessel(self.kl, substance=demo_substance("Ethyl (E)-cinnamate"),
                    amount="1")
        refused = self.create(sequence="SEQ-0993", start_step="2")
        self.assertEqual(refused.status_code, 200)
        self.assertEqual(
            start_errors(page(refused)),
            ["Stufe 2 ist nicht wählbar: Benzaldehyd ist nicht vorrätig."])
        self.assertFalse(Order.objects.exists())

        self.assertEqual(
            self.create(sequence="SEQ-0993", start_step="3").status_code,
            302)
        self.assertEqual(self.only_order().start_step, 3)

    def test_stock_is_read_again_on_save(self) -> None:
        vessel = make_vessel(
            self.kl, substance=demo_substance("Salicylic acid"), amount="2")
        root = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        self.assertEqual(radio_value(root, "start_step"), "2")
        vessel.amount = 0
        vessel.save(update_fields=["amount"])
        done = self.create(sequence="SEQ-0001", start_step="2")
        self.assertEqual(done.status_code, 200)
        self.assertIn("start_step", context_form(done).errors)
        self.assertFalse(Order.objects.exists())

    def test_note_edit_keeps_planned_stages_after_stock_is_drained(
            self) -> None:
        vessel = make_vessel(
            self.kl, substance=demo_substance("Benzaldehyde"), amount="2")
        created = self.create(sequence="SEQ-0993", start_step="2")
        self.assertEqual(created.status_code, 302)
        order = self.only_order()
        self.assertEqual((order.start_step, order.stages.count()), (2, 2))
        stages = order.stages.order_by("position").values_list(
            "pk", "position", "entry_id")
        original_stages = list(stages)

        vessel.amount = 0
        vessel.save(update_fields=["amount"])

        edited = self._post_edit(order, note="Bestand aufgebraucht")
        self.assertEqual(edited.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.note, "Bestand aufgebraucht")
        self.assertEqual(order.start_step, 2)
        self.assertEqual(list(stages.all()), original_stages)

    def test_stored_start_step_stays_choosable_when_stock_ran_out(
            self) -> None:
        """Scenario: The stored start step stays."""
        vessel = make_vessel(
            self.kl, substance=demo_substance("Salicylic acid"), amount="2")
        created = self.create(sequence="SEQ-0001", start_step="2")
        self.assertEqual(created.status_code, 302)
        order = self.only_order()
        original_stages = list(order.stages.order_by("position").values_list(
            "pk", "position", "entry_id"))

        vessel.amount = 0
        vessel.save(update_fields=["amount"])

        root = page(self.client.get(order_url(order, "edit")))
        self.assertEqual(radio_value(root, "start_step"), "2")
        radios = {r.get("value"): r for r in root.find_all(
            "input", name="start_step", type="radio")}
        self.assertEqual(set(radios), {"1", "2"})
        self.assertNotIn("disabled", radios["2"].attrs)

        edited = self._post_edit(order, note="Nur Notiz")
        self.assertEqual(edited.status_code, 302)
        order.refresh_from_db()
        self.assertEqual((order.start_step, order.note), (2, "Nur Notiz"))
        self.assertEqual(list(order.stages.order_by("position").values_list(
            "pk", "position", "entry_id")), original_stages)

    def test_usability_and_bounds_checked_before_feasible_start(self) -> None:
        empty = make_sequence("SEQ-0901", target=ASA, title="Leer")
        bad_empty = self.create(sequence=empty.key, start_step="2")
        self.assertEqual(bad_empty.status_code, 200)
        self.assertIn("sequence", context_form(bad_empty).errors)
        self.assertNotIn("start_step", context_form(bad_empty).errors)

        bad_target = self.create(
            substance=str(demo_substance(CINNAMIC).pk),
            sequence="SEQ-0001", start_step="2")
        self.assertEqual(bad_target.status_code, 200)
        self.assertIn("sequence", context_form(bad_target).errors)
        self.assertNotIn("start_step", context_form(bad_target).errors)

        over_bounds = self.create(sequence="SEQ-0001", start_step="3")
        self.assertEqual(over_bounds.status_code, 200)
        errors = start_errors(page(over_bounds))
        self.assertTrue(errors)
        self.assertNotIn("nicht vorrätig", errors[0])

    def test_clearing_sequence_and_resizing_plain_stages_ignored(
            self) -> None:
        vessel = make_vessel(
            self.kl, substance=demo_substance("Salicylic acid"), amount="1")
        self.create(sequence="SEQ-0001", start_step="2")
        order = self.only_order()
        vessel.amount = 0
        vessel.save(update_fields=["amount"])

        kept = self._post_edit(order, sequence="", steps_total="2",
                               start_step="2", note="Bleibt")
        self.assertEqual(kept.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.sequence.key, "SEQ-0001")
        self.assertEqual(order.start_step, 2)
        self.assertEqual(order.stages.count(), 1)

        plain = make_order(self.kl, substance=demo_substance(ASA))
        plain_edit = self._post_edit(plain, steps_total="3", start_step="2",
                                     sequence="SEQ-0001", note="Ohne")
        self.assertEqual(plain_edit.status_code, 302)
        plain.refresh_from_db()
        self.assertIsNone(plain.sequence_id)
        self.assertEqual(plain.start_step, 1)
        self.assertEqual(plain.stages.count(), 0)

    def test_step_list_labels_and_procedure_titles(self) -> None:
        root = page(self.client.get(f"{NEW}?sequence=SEQ-0993"))
        radios = root.find_all("input", name="start_step", type="radio")
        self.assertEqual([r.get("value") for r in radios], ["1", "2", "3"])
        text = root.text()
        for expected in ("Stufe 1 · OSDB-0990", "Stufe 2 · OSDB-0007",
                         "Stufe 3 · OSDB-0008", "Zimtsäureethylester",
                         "Zimtsäure"):
            self.assertIn(expected, text)

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_text = page(self.client.get(f"{NEW}?sequence=SEQ-0993")).text()
        for expected in ("Stage 1 · OSDB-0990", "Stage 2 · OSDB-0007",
                         "Stage 3 · OSDB-0008",
                         "Needs Benzaldehyde – not in stock"):
            self.assertIn(expected, en_text)

    def test_step_list_link_target_and_aggregated_amounts_and_batches(
            self) -> None:
        salicylic = demo_substance("Salicylic acid")
        Article.objects.filter(substance=salicylic).delete()
        b1 = make_batch(self.kl, substance=salicylic, source="made")
        b2 = make_batch(self.kl, substance=salicylic, source="made")
        b3 = make_batch(self.kl, substance=salicylic, source="bought",
                        supplier="Sigma")
        b_empty = make_batch(self.kl, substance=salicylic, source="made")
        make_vessel(self.kl, b1, unit="mg", amount="500", flask=True)
        make_vessel(self.kl, b2, unit="g", amount="1.5")
        make_vessel(self.kl, b3, unit="mg", amount="250")
        make_vessel(self.kl, b_empty, unit="g", amount="0")

        root = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        text = root.text()
        self.assertIn("Zwischenprodukt vorrätig:", text)
        self.assertTrue(has_amount(text, "750", "mg"), text)
        self.assertTrue(has_amount(text, "1,5", "g"), text)
        self.assertIn("3 Chargen", text)
        intermediates_href = "/inventory/intermediates/?" + urlencode({
            "q": salicylic.shown_name, "selected": salicylic.pk})
        link = root.find("a", href=intermediates_href)
        self.assertIsNotNone(link)
        self.assertEqual(link.get("target"), "_blank")

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        en_text = en_root.text()
        self.assertIn("Intermediate in stock:", en_text)
        self.assertIn("3 batches", en_text)

        # Bought-only vessels do not appear in /inventory/intermediates/, so
        # the link falls back to the substance's page.
        b1.vessels.update(amount=0)
        b2.vessels.update(amount=0)
        bought_only = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        self.assertIsNone(bought_only.find("a", href=intermediates_href))
        sub_link = bought_only.find("a", href=substance_url(salicylic))
        self.assertIsNotNone(sub_link)
        self.assertEqual(sub_link.get("target"), "_blank")
        self.assertIn("1 Charge", bought_only.text())

        # A substance with an article also links to its substance page.
        make_vessel(self.kl, b1, unit="g", amount="2")
        make_article(salicylic, "CH-0999")
        with_article = page(self.client.get(f"{NEW}?sequence=SEQ-0001"))
        self.assertIsNone(with_article.find("a", href=intermediates_href))
        self.assertIsNotNone(
            with_article.find("a", href=substance_url(salicylic)))

    def test_queried_infeasible_start_falls_back_to_stock_start(self) -> None:
        make_vessel(self.kl, substance=demo_substance("Ethyl (E)-cinnamate"),
                    amount="1")
        root = page(self.client.get(f"{NEW}?sequence=SEQ-0993&start_step=2"))
        self.assertEqual(radio_value(root, "start_step"), "3")

        none_root = page(self.client.get(
            f"{NEW}?sequence=SEQ-0001&start_step=99"))
        self.assertEqual(radio_value(none_root, "start_step"), "1")


class NewAndEditFormSetupTests(PlanningCase):
    """Tasks 3.1-3.4 and 4.1: Ohne Syntheseweg, priority automatic,
    default tasks disabled/disclosure, edit form planned_start/started,
    and order data aside / details."""

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        load_demo_registry()
        make_demo_accounts()
        make_demo_notebooks()
        seed_base_collection()

    def test_ohne_syntheseweg_ignores_steps_total_and_started(self) -> None:
        self.client.force_login(self.kl)
        done = self.client.post(NEW, order_form_data(
            route="steps", steps_total="3", started="2025-03-01"))
        self.assertEqual(done.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.stages.count(), 0)
        self.assertIsNone(order.started)
        self.assertEqual(order.state, "planned")

    def test_planned_start_shows_latest_start_help_from_forecast(self) -> None:
        item = self.demo_item("CH-0012")
        forecast = self.forecast("CH-0012")
        self.assertIsNotNone(forecast.latest_start)
        self.client.force_login(self.kl)
        root = page(self.client.get(
            f"{NEW}?substance={item.article_id}", **HTMX))
        help_el = root.find(id="id_planned_start_helptext")
        self.assertIsNotNone(help_el)
        self.assertIn("Spätester Start laut Prognose:", help_el.text())
        self.assertTrue(has_date(help_el.text(), forecast.latest_start))

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get(
                f"{NEW}?substance={item.article_id}", **HTMX))
        en_help = en_root.find(id="id_planned_start_helptext")
        self.assertIsNotNone(en_help)
        self.assertIn("Latest start by the forecast:", en_help.text())
        self.assertTrue(has_date(en_help.text(), forecast.latest_start))

    def test_automatic_priority_and_clearing_on_edit(self) -> None:
        """Scenario: Automatic priority."""
        self.client.force_login(self.kl)
        cinnamic = demo_substance(CINNAMIC)
        done = self.client.post(NEW, order_form_data(
            substance=str(cinnamic.pk), route="steps", priority=""))
        self.assertEqual(done.status_code, 302)
        order = Order.objects.get()
        self.assertIsNone(order.priority)

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = page(self.client.get(NEW))
        en_opts = {o.get("value"): o.text() for o in en_root.find(
            "select", name="priority").find_all("option")}
        self.assertEqual(en_opts[""], "automatic")
        self.assertEqual(
            en_root.find(id="id_priority_helptext").text(),
            "Automatic follows the forecast; a choice takes precedence.")

        data = edit_data(order, priority="high", planned_start="")
        self.assertEqual(
            self.client.post(order_url(order, "edit"), data).status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.priority, "high")

        cleared = self.client.post(
            order_url(order, "edit"),
            edit_data(order, priority="", planned_start=""))
        self.assertEqual(cleared.status_code, 302)
        order.refresh_from_db()
        self.assertIsNone(order.priority)

    def test_ohne_syntheseweg_disables_stage_defaults_and_disclosure(
            self) -> None:
        self.client.force_login(self.kl)
        cinnamic = demo_substance(CINNAMIC)
        root = page(self.client.get(f"{NEW}?substance={cinnamic.pk}", **HTMX))
        boxes = {b.get("value"): b
                 for b in root.find_all("input", type="checkbox",
                                        name="defaults")}
        self.assertIn("disabled", boxes["analytics"].attrs)
        self.assertIn("disabled", boxes["filling"].attrs)
        self.assertNotIn("disabled", boxes["report"].attrs)
        self.assertNotIn("disabled", boxes["qc"].attrs)
        self.assertIn(
            "Analytik und Abfüllen gehören zu einer Stufe und können erst "
            "angelegt werden, wenn der Auftrag Stufen hat.", root.text())

        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_text = page(self.client.get(
                f"{NEW}?substance={cinnamic.pk}", **HTMX)).text()
        self.assertIn(
            "Analytik and Abfüllen belong to a stage and can only be added "
            "once the order has stages.", en_text)

        details = boxes["report"].closest("details")
        self.assertIsNotNone(details)
        summary = details.find("summary")
        self.assertIsNotNone(summary)
        self.assertIn("Bericht", summary.text())
        self.assertIn("QC-Liste", summary.text())

        asa = demo_substance(ASA)
        Article.objects.filter(substance=asa).delete()
        asa_root = page(self.client.get(f"{NEW}?substance={asa.pk}", **HTMX))
        asa_boxes = {b.get("value"): b
                     for b in asa_root.find_all("input", type="checkbox",
                                                name="defaults")}
        self.assertNotIn("disabled", asa_boxes["analytics"].attrs)
        self.assertNotIn("disabled", asa_boxes["filling"].attrs)
        asa_summary = asa_boxes["report"].closest("details").find("summary")
        self.assertIn("Analytik", asa_summary.text())
        self.assertIn("Bericht", asa_summary.text())
        self.assertNotIn("Abfüllen", asa_summary.text())
        self.assertNotIn("QC-Liste", asa_summary.text())

    def test_edit_form_planned_start_while_planned_and_started_otherwise(
            self) -> None:
        self.client.force_login(self.kl)
        planned = make_order(self.kl, planned_start=date(2026, 11, 10))
        root_planned = page(self.client.get(order_url(planned, "edit")))
        self.assertEqual(field_value(root_planned, "planned_start"),
                         "2026-11-10")
        self.assertIsNone(root_planned.find("input", name="started"))

        for new_day in ("2026-11-12", "2999-01-01", "2025-03-01"):
            with self.subTest(planned_start=new_day):
                data = edit_data(planned, planned_start=new_day)
                data["priority"] = ""
                done = self.client.post(order_url(planned, "edit"), data)
                self.assertEqual(done.status_code, 302)
                planned.refresh_from_db()
                self.assertEqual(planned.planned_start,
                                 date.fromisoformat(new_day))

        running = make_order(self.kl, started=past(2),
                             planned_start=date(2026, 11, 10))
        root_running = page(self.client.get(order_url(running, "edit")))
        self.assertIsNone(root_running.find("input", name="planned_start"))
        self.assertEqual(field_value(root_running, "started"),
                         past(2).isoformat())

        cancelled = make_order(self.kl, cancelled=True)
        root_cancelled = page(self.client.get(order_url(cancelled, "edit")))
        self.assertIsNone(root_cancelled.find("input", name="planned_start"))
        self.assertIsNotNone(root_cancelled.find("input", name="started"))

    def test_order_page_and_details_show_planned_start(self) -> None:
        with_plan = make_order(self.kl, planned_start=date(2026, 11, 10))
        without_plan = make_order(self.kl)

        for order, expected_de, expected_en in (
                (with_plan, "10.11.2026", "2026-11-10"),
                (without_plan, "–", "–")):
            with self.subTest(order=order.number):
                root = page(self.client.get(order_url(order)))
                self.assertEqual(planned_start_shown(root, "Geplanter Beginn"),
                                 expected_de)
                detail = must_pane(page(self.client.get(
                    f"/orders/{order.number}/detail/", **HTMX)))
                self.assertEqual(
                    dict(kv_rows(detail))["Geplanter Beginn"].text().strip(),
                    expected_de)

                with override_settings(ORGSYNDB_LANGUAGE="en"):
                    en_root = page(self.client.get(order_url(order)))
                    self.assertEqual(
                        planned_start_shown(en_root, "Planned start"),
                        expected_en)
                    en_detail = must_pane(page(self.client.get(
                        f"/orders/{order.number}/detail/", **HTMX)))
                    self.assertEqual(
                        dict(kv_rows(en_detail))["Planned start"].text()
                        .strip(),
                        expected_en)
