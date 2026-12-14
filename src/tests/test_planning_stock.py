"""Tests of starting a synthesis from stock (production-planning:
Starting from stock, Planning list)."""

from datetime import timedelta
from typing import Any

from django.test import override_settings

from planning.plan import Plan
from tasks.models import Order

from . import (demo_substance, field_value, load_demo_registry,
               make_demo_accounts, make_demo_notebooks, make_order,
               order_form_data)
from .collection_support import (add_longer_sequences, reorder_osdb_0001,
                                 seed_base_collection, withdraw, withdraw_entry)
from .inventory_support import TODAY
from .order_support import radio_value
from .planning_support import NEW_ORDER, PLAN, PlanningCase, rows_by_article

ASA = "Acetylsalicylic acid"
CINNAMIC = "(E)-Cinnamic acid"


def key_of(value: Any) -> Any:
    """The key of a sequence, the name of a substance, or None."""
    if hasattr(value, "key"):
        return value.key
    return getattr(value, "name", value)


def sid(name: str) -> str:
    """The ID (as text) of the saved demo substance named ``name``."""
    return str(demo_substance(name).pk)


class StockCase(PlanningCase):
    """The planning case with the demo registry and a collection that
    holds the demo's sequences and, for ``(E)-Cinnamic acid`` (article
    ``CH-0012``), the three-step ``SEQ-0993`` and the two-step
    ``SEQ-0994`` (``longer_collection``): the article of ``CH-0010``
    is made by ``SEQ-0001`` alone, whose intermediate is
    ``Salicylic acid``."""

    @classmethod
    def setUpTestData(cls) -> None:
        super().setUpTestData()
        load_demo_registry()
        make_demo_accounts()
        make_demo_notebooks()
        seed_base_collection()
        add_longer_sequences()

    def asa(self, quantity: int = 10) -> Any:
        """The item of the article ``CH-0010``, whose priority is high
        with ten containers."""
        return self.planned_item("CH-0010", quantity=quantity)

    def cinnamic(self, quantity: int = 10) -> Any:
        return self.planned_item("CH-0012", quantity=quantity)

    def stock(self, name: str, amount: str = "5", **extra: Any) -> Any:
        """An open vessel of the substance ``name``, of ``amount`` g."""
        return self.vessel(name, "g", amount, **extra)

    def starts(self, article: str = "CH-0010") -> list[tuple[Any, ...]]:
        """The ``starts`` of the article's row as (the sequence's key,
        step, the key of the intermediate or None)."""
        plan = Plan(TODAY)
        row = plan.row(plan.forecast(article))
        return [(key_of(sequence), step, key_of(intermediate))
                for sequence, step, intermediate in row.starts]

    def actions(self, article: str = "CH-0010", signed_in: bool = True
                ) -> Any:
        root = self.get(PLAN + "?all=1", signed_in)
        return list(rows_by_article(root)[article].values())[-1]

    def new_order_links(self, article: str = "CH-0010",
                        signed_in: bool = True) -> list[str]:
        return [a.get("href") for a in self.actions(
            article, signed_in).find_all("a")
            if a.get("href", "").startswith(NEW_ORDER)]


class StartStepTests(StockCase):
    """The step each proposed sequence starts at."""

    def test_a_stocked_intermediate_skips_a_step(self) -> None:
        """Requirement: Starting from stock (the last step whose
        preceding step's intermediate has an open vessel)."""
        self.asa()
        self.stock("Salicylic acid")
        self.assertEqual(self.starts(), [("SEQ-0001", 2, "Salicylic acid")])

    def test_nothing_in_stock_starts_at_the_first_step(self) -> None:
        """Scenario: Nothing in stock (step 1 when no step has one; the
        intermediate is none)."""
        self.asa()
        self.assertEqual(self.starts(), [("SEQ-0001", 1, None)])

    def test_a_used_up_vessel_does_not_count(self) -> None:
        """Requirement: Starting from stock (a vessel whose amount is above
        zero)."""
        self.asa()
        self.stock("Salicylic acid", "0")
        self.assertEqual(self.starts(), [("SEQ-0001", 1, None)])

    def test_a_bought_vessel_counts(self) -> None:
        """Requirement: Starting from stock (whatever its source)."""
        self.asa()
        self.stock("Salicylic acid", source="bought", supplier="chempur")
        self.assertEqual(self.starts(), [("SEQ-0001", 2, "Salicylic acid")])

    def test_any_one_open_vessel_is_enough(self) -> None:
        """Requirement: Starting from stock (has an open vessel)."""
        self.asa()
        self.stock("Salicylic acid", "0")
        self.stock("Salicylic acid", "0.001")
        self.assertEqual(self.starts(), [("SEQ-0001", 2, "Salicylic acid")])

    def test_a_vessel_of_another_substance_does_not_count(self) -> None:
        """Requirement: Starting from stock (the intermediate of step
        `k - 1`, not any substance the sequence mentions)."""
        self.asa()
        self.stock("Methyl salicylate")
        self.stock("Acetic anhydride")
        self.assertEqual(self.starts(), [("SEQ-0001", 1, None)])

    def test_the_intermediate_is_the_first_product_the_next_step_takes(
            self) -> None:
        """Requirement: Starting from stock (the intermediate as
        Sequence continuity defines it: the first of the step's
        products that the next step takes)."""
        reorder_osdb_0001()
        self.asa()
        self.stock("Salicylic acid")
        self.assertEqual(self.starts(), [("SEQ-0001", 1, None)])
        self.stock("Acetic anhydride")
        self.assertEqual(self.starts(),
                         [("SEQ-0001", 2, "Acetic anhydride")])

    def test_a_sequence_of_another_target_is_not_proposed(self) -> None:
        """Requirement: Starting from stock (each sequence whose target
        is the article's substance)."""
        self.asa()
        self.stock("4-Acetylbiphenyl")
        self.stock("Ethyl (E)-cinnamate")
        self.assertEqual(self.starts(), [("SEQ-0001", 1, None)])

    def test_an_unusable_sequence_is_not_proposed(self) -> None:
        """Requirement: Starting from stock (proposes usable sequences
        only); Procedure records (usable sequence)."""
        from collection.models import ScopeEntry
        from .collection_support import make_sequence, make_step
        make_sequence("SEQ-0901", target=ASA, title="Empty")
        broken = make_sequence("SEQ-0902", target=ASA, title="Broken")
        make_step(broken, ScopeEntry.objects.get(
            procedure__key="OSDB-0004", position=1), position=1)
        make_step(broken, ScopeEntry.objects.get(
            procedure__key="OSDB-0002", position=1), position=2)
        wrong_target = make_sequence("SEQ-0903", target=ASA, title="Wrong")
        make_step(wrong_target, ScopeEntry.objects.get(
            procedure__key="OSDB-0001", position=1), position=1)
        withdraw("OSDB-0007")
        self.asa()
        self.cinnamic()
        self.assertEqual(self.starts("CH-0010"), [("SEQ-0001", 1, None)])
        self.assertEqual(self.starts("CH-0012"), [])

    def test_a_sequence_using_a_withdrawn_entry_is_not_proposed(self) -> None:
        self.asa()
        self.assertEqual(self.starts(), [("SEQ-0001", 1, None)])
        withdraw_entry("OSDB-0001")
        self.assertEqual(self.starts(), [])

    def test_a_withdrawn_sequence_is_not_proposed(self) -> None:
        """Requirement: Starting from stock (each sequence that is not
        withdrawn); Requirement: Planning list (when it proposes none,
        the plain action)."""
        withdraw("SEQ-0001")
        self.asa()
        self.stock("Salicylic acid")
        self.assertEqual(self.starts(), [])
        self.assertEqual(self.new_order_links(),
                         [NEW_ORDER + f"?substance={sid(ASA)}&fixed=1"])

    def test_an_article_no_sequence_makes_has_no_start(self) -> None:
        """Requirement: Planning list (no sequence targets the
        substance)."""
        self.planned_item("NV-1", quantity=10)
        self.assertEqual(self.starts("NV-1"), [])

    def test_the_proposals_come_in_the_order_of_the_ids(self) -> None:
        """Requirement: Starting from stock (each sequence, in order of
        ID)."""
        self.cinnamic()
        self.assertEqual(self.starts("CH-0012"),
                         [("SEQ-0993", 1, None), ("SEQ-0994", 1, None)])

    def test_the_latest_step_with_a_vessel_is_proposed(self) -> None:
        """Requirement: Starting from stock (the last step `k`)."""
        self.cinnamic()
        self.stock("Benzaldehyde")
        self.assertEqual(self.starts("CH-0012"), [
            ("SEQ-0993", 2, "Benzaldehyde"), ("SEQ-0994", 1, None)])
        self.stock("Ethyl (E)-cinnamate")
        self.assertEqual(self.starts("CH-0012"), [
            ("SEQ-0993", 3, "Ethyl (E)-cinnamate"),
            ("SEQ-0994", 2, "Ethyl (E)-cinnamate")])

    def test_a_later_intermediate_alone_skips_the_earlier_steps(
            self) -> None:
        """Requirement: Starting from stock (the last step `k` such that
        the intermediate of step `k - 1` has an open vessel, whether or
        not an earlier one has)."""
        self.cinnamic()
        self.stock("Ethyl (E)-cinnamate")
        self.assertEqual(self.starts("CH-0012"), [
            ("SEQ-0993", 3, "Ethyl (E)-cinnamate"),
            ("SEQ-0994", 2, "Ethyl (E)-cinnamate")])

    def test_the_target_itself_is_not_an_intermediate(self) -> None:
        """Requirement: Starting from stock (the intermediate of a step
        before the last, not the target)."""
        self.cinnamic()
        self.stock(CINNAMIC)
        self.assertEqual(self.starts("CH-0012"), [
            ("SEQ-0993", 1, None), ("SEQ-0994", 1, None)])

    def test_plan_synthesis_stays_a_flag(self) -> None:
        """Requirement: Planning list (the synthesis action is offered
        when the priority is high or medium, no order is planned or
        running and every open vessel converts)."""
        self.asa()
        self.stock("Salicylic acid")
        plan = Plan(TODAY)
        row = plan.row(plan.forecast("CH-0010"))
        self.assertIs(row.plan_synthesis, True)
        self.assertEqual(len(row.starts), 1)
        make_order(self.kl, substance=ASA)
        plan = Plan(TODAY)
        self.assertIs(plan.row(plan.forecast("CH-0010")).plan_synthesis,
                      False)


class ActionTests(StockCase):
    """The synthesis action of the planning list."""

    def test_a_stocked_intermediate_names_the_step(self) -> None:
        """Scenario: A stocked intermediate skips a step."""
        self.asa()
        self.stock("Salicylic acid")
        cell = self.actions()
        self.assertIn(
            "Synthese planen über SEQ-0001 ab Stufe 2, Salicylsäure "
            "vorrätig", cell.text())
        self.assertEqual(self.new_order_links(), [
            NEW_ORDER + f"?substance={sid(ASA)}&sequence=SEQ-0001"
            "&start_step=2&fixed=1"])

    def test_nothing_in_stock_names_the_sequence_alone(self) -> None:
        """Scenario: Nothing in stock."""
        self.asa()
        self.stock("Salicylic acid", "0")
        text = self.actions().text()
        self.assertIn("Synthese planen über SEQ-0001", text)
        self.assertNotIn("ab Stufe", text)
        self.assertNotIn("vorrätig", text)
        self.assertEqual(self.new_order_links(), [
            NEW_ORDER + f"?substance={sid(ASA)}&sequence=SEQ-0001"
            "&start_step=1&fixed=1"])

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_english_text(self) -> None:
        """Requirement: Planning list (`Plan synthesis via <ID> from
        step <k>, <name> in stock`)."""
        self.asa()
        self.stock("Salicylic acid")
        self.assertIn(
            "Plan synthesis via SEQ-0001 from step 2, Salicylic acid in "
            "stock", self.actions().text())

    @override_settings(ORGSYNDB_LANGUAGE="en")
    def test_the_english_text_without_stock(self) -> None:
        """Requirement: Planning list (`Plan synthesis via <ID>`)."""
        self.asa()
        text = self.actions().text()
        self.assertIn("Plan synthesis via SEQ-0001", text)
        self.assertNotIn("from step", text)

    def test_each_sequence_has_its_own_action_in_the_order_of_the_ids(
            self) -> None:
        """Requirement: Planning list (for each sequence that Starting
        from stock proposes)."""
        self.cinnamic()
        self.stock("Ethyl (E)-cinnamate")
        text = self.actions("CH-0012").text()
        name = "(E)-Zimtsäureethylester vorrätig"
        first = f"Synthese planen über SEQ-0993 ab Stufe 3, {name}"
        second = f"Synthese planen über SEQ-0994 ab Stufe 2, {name}"
        self.assertIn(first, text)
        self.assertIn(second, text)
        self.assertLess(text.index(first), text.index(second))
        cinnamic_id = sid(CINNAMIC)
        self.assertEqual(self.new_order_links("CH-0012"), [
            NEW_ORDER + f"?substance={cinnamic_id}&sequence=SEQ-0993"
            "&start_step=3&fixed=1",
            NEW_ORDER + f"?substance={cinnamic_id}&sequence=SEQ-0994"
            "&start_step=2&fixed=1"])

    def test_the_action_is_not_a_link_for_a_visitor(self) -> None:
        """Requirement: Planning list (linking for a signed-in user)."""
        self.asa()
        self.stock("Salicylic acid")
        cell = self.actions(signed_in=False)
        self.assertIn("Synthese planen über SEQ-0001 ab Stufe 2",
                      cell.text())
        self.assertEqual(self.new_order_links(signed_in=False), [])

    def test_an_order_under_way_stops_the_offer(self) -> None:
        """Requirement: Planning list (no matching order is planned or
        running)."""
        self.asa()
        self.stock("Salicylic acid")
        self.assertIn("ab Stufe 2", self.actions().text())
        make_order(self.kl, substance=ASA)
        self.assertNotIn("Synthese planen", self.actions().text())

    def test_a_low_priority_stops_the_offer(self) -> None:
        """Requirement: Planning list (the priority is high or
        medium)."""
        self.asa()
        self.stock("Salicylic acid")
        self.assertIn("ab Stufe 2", self.actions().text())
        self.parameters(high_days=5, medium_days=10)
        self.assertNotIn("Synthese planen", self.actions().text())


class FormFromListTests(StockCase):
    """The new-order form the action leads to."""

    def test_the_form_is_filled_in_and_saves_an_order_of_the_article(
            self) -> None:
        """Scenario: Created order matches its article (with the
        sequence and the step the action names)."""
        self.asa()
        self.stock("Salicylic acid")
        (link,) = self.new_order_links()
        form = self.get(link, signed_in=True)
        data = {
            "substance": field_value(form, "substance"),
            "sequence": field_value(form, "sequence"),
            "start_step": radio_value(form, "start_step"),
        }
        self.assertEqual(data, {"substance": sid(ASA),
                                "sequence": "SEQ-0001", "start_step": "2"})
        done = self.client.post(NEW_ORDER, order_form_data(**data))
        self.assertEqual(done.status_code, 302)
        order = Order.objects.get()
        self.assertEqual((order.sequence.key, order.start_step), (
            "SEQ-0001", 2))
        row = rows_by_article(self.get(PLAN + "?all=1", True))["CH-0010"]
        self.assertIn(order.number, row["Aufträge"].text())
        self.assertNotIn("Synthese planen", row["Maßnahmen"].text())
