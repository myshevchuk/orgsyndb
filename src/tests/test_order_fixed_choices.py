"""Tests of the new-order form with its substance or sequence fixed
(task-tracker: Fixed choices on the new-order form; web-app: Choices set
by the opener)."""

from tasks.models import Order

from . import (Element, context_form, demo_substance, field_value,
               make_substance, make_vessel, page)
from .planning_support import HTMX
from .registry_support import NEW_SUBSTANCE
from .order_support import NEW, OrderCase, radio_value

ASA = "Acetylsalicylic acid"
CINNAMIC = "(E)-Cinnamic acid"
SEQUENCE = "SEQ-0001"


def control(root: Element, tag: str, name: str) -> Element | None:
    return root.find(tag, attrs={"name": name})


def posted(**over: str) -> dict[str, str]:
    """What a browser posts from a form whose fixed fields are disabled,
    with the given additions."""
    data = {"priority": "", "assignee": "", "planned_start": "",
            "start_step": "", "note": ""}
    data.update(over)
    return data


class FixedOrderChoiceTests(OrderCase):

    def get_form(self, query: str) -> Element:
        response = self.client.get(f"{NEW}?{query}", **HTMX)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_fixed_substance_hides_its_choice_and_narrows_sequences(
            self) -> None:
        """Scenario: Planned from a substance's page."""
        asa = demo_substance(ASA)
        root = self.get_form(f"substance={asa.pk}&fixed=1")
        self.assertIsNone(control(root, "select", "substance"))
        self.assertIsNone(control(root, "input", "show_all"))
        hidden = control(root, "input", "substance")
        self.assertEqual(
            (hidden.get("type"), hidden.get("value")),
            ("hidden", str(asa.pk)))
        self.assertIsNone(root.find("a", href=NEW_SUBSTANCE))
        options = [option for option in control(
            root, "select", "sequence").find_all("option")
            if option.get("value")]
        self.assertIn(SEQUENCE, [option.get("value") for option in options])
        self.assertEqual({option.get("data-substance") for option in options},
                         {str(asa.pk)})
        radios = root.find_all("input", attrs={"name": "route"})
        self.assertEqual({radio.get("value") for radio in radios},
                         {"sequence", "steps"})
        self.assertEqual(field_value(root, "sequence"), SEQUENCE)
        self.assertIn("Acetylsalicyls", root.find(
            cls="lab-dialog-context").text())

    def test_fixed_substance_without_article_is_named(self) -> None:
        """A fixed substance with no article still names itself under
        the heading."""
        bare = make_substance("Acetophenone")
        root = self.get_form(f"substance={bare.pk}&fixed=1")
        self.assertEqual(root.find(cls="lab-dialog-context").text().strip(),
                         bare.shown_name)

    def test_fixed_substance_saves_whatever_is_posted(self) -> None:
        """Scenario: A substance fixed from its page."""
        cinnamic = demo_substance(CINNAMIC)
        other = demo_substance(ASA)
        response = self.client.post(
            f"{NEW}?substance={cinnamic.pk}&fixed=1",
            posted(substance=str(other.pk), route="steps"))
        self.assertEqual(response.status_code, 302,
                         response.status_code == 200
                         and context_form(response).errors)
        order = Order.objects.get()
        self.assertEqual(order.substance_id, cinnamic.pk)
        self.assertEqual(order.stages.count(), 0)

    def test_fixed_sequence_fixes_target_and_route(self) -> None:
        """Scenario: Planned from a sequence."""
        make_vessel(self.kl, substance=demo_substance("Salicylic acid"),
                    amount="1")
        root = self.get_form(f"sequence={SEQUENCE}&fixed=1")
        for name in ("substance", "sequence"):
            self.assertIsNone(control(root, "select", name), name)
        self.assertEqual(root.find_all("input", attrs={
            "name": "route", "type": "radio"}), [])
        self.assertIsNone(control(root, "input", "steps_total"))
        self.assertIsNotNone(control(root, "input", "start_step"))
        self.assertIsNone(root.find("a", href=NEW_SUBSTANCE))
        response = self.client.post(f"{NEW}?sequence={SEQUENCE}&fixed=1",
                                    posted(start_step="2"))
        self.assertEqual(response.status_code, 302,
                         response.status_code == 200
                         and context_form(response).errors)
        order = Order.objects.get()
        self.assertEqual(
            (order.sequence.key, order.start_step, order.substance_id),
            (SEQUENCE, 2, demo_substance(ASA).pk))

    def test_fixed_sequence_ignores_a_posted_route(self) -> None:
        make_vessel(self.kl, substance=demo_substance("Salicylic acid"),
                    amount="1")
        response = self.client.post(
            f"{NEW}?sequence={SEQUENCE}&fixed=1",
            posted(route="steps", steps_total="9", start_step="2"))
        self.assertEqual(response.status_code, 302,
                         response.status_code == 200
                         and context_form(response).errors)
        order = Order.objects.get()
        self.assertEqual((order.sequence.key, order.start_step),
                         (SEQUENCE, 2))

    def test_a_padded_sequence_key_is_fixed(self) -> None:
        root = self.get_form(f"sequence=%20{SEQUENCE}%20&fixed=1")
        self.assertIsNone(control(root, "select", "sequence"))
        self.assertEqual(field_value(root, "sequence"), SEQUENCE)

    def test_planning_link_fixes_substance_and_sequence(self) -> None:
        """Scenario: Planned from the planning list."""
        asa = demo_substance(ASA)
        make_vessel(self.kl, substance=demo_substance("Salicylic acid"),
                    amount="1")
        root = self.get_form(
            f"substance={asa.pk}&sequence={SEQUENCE}&start_step=2&fixed=1")
        for name in ("substance", "sequence"):
            self.assertIsNone(control(root, "select", name), name)
        self.assertEqual(field_value(root, "sequence"), SEQUENCE)
        self.assertEqual(radio_value(root, "start_step"), "2")

    def test_unknown_records_fix_nothing(self) -> None:
        for query in ("substance=0&fixed=1", "sequence=SEQ-9999&fixed=1"):
            with self.subTest(query=query):
                root = self.get_form(query)
                self.assertIsNotNone(control(root, "select", "substance"))
                self.assertIsNotNone(root.find("a", href=NEW_SUBSTANCE))

    def test_without_fixed_the_query_fills_in(self) -> None:
        asa = demo_substance(ASA)
        root = self.get_form(f"substance={asa.pk}")
        self.assertEqual(field_value(root, "substance"), str(asa.pk))
        self.assertIsNotNone(control(root, "select", "substance"))
        self.assertIsNotNone(root.find("a", href=NEW_SUBSTANCE))
