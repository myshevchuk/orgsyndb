"""The new-order dialog and the order page in the browser."""

import re
from datetime import timedelta

import pytest
from collection.models import ScopeEntry
from django.utils import timezone
from playwright.sync_api import Locator, expect
from tasks.models import ChecklistItem, Order

from . import (
    add_run,
    add_task,
    demo_substance,
    load_demo_registry,
    make_demo_accounts,
    make_demo_notebooks,
    make_order,
    make_vessel,
    order_url,
    past,
    run_of,
)
from .browser_support import BrowserCase, choice, choose, picker_options, save
from .collection_support import (
    add_longer_sequences,
    make_sequence,
    make_step,
    seed_base_collection,
)
from .order_support import NEW

CINNAMIC_SEQUENCES = ("SEQ-0993", "SEQ-0994", "SEQ-0995")
STOCKED_INTERMEDIATE = "(E)-Zimtsäureethylester"


@pytest.mark.browser
class OrderWorkbenchBrowserTests(BrowserCase):

    def test_run_tabs_switch_and_keep_the_selection_after_a_toggle(
            self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        stage = order.stages.get()
        first = run_of(stage)
        second = add_run(stage)
        add_task(order, parent=first, title="Erstes Spektrum auswerten")
        task = add_task(order, parent=second, title="Zweites Spektrum prüfen")
        check = ChecklistItem.objects.create(
            task=task, text="Messwerte geprüft", position=1)
        self.page.goto(order_url(order))
        self.mark_document()

        tabs = self.page.get_by_role("tablist")
        expect(tabs).to_be_visible()
        first_tab = tabs.get_by_text(re.compile(r"^Ansatz 1\b"))
        second_tab = tabs.get_by_text(re.compile(r"^Ansatz 2\b"))
        first_task = self.page.get_by_text("Erstes Spektrum auswerten",
                                           exact=True)
        second_task = self.page.get_by_text("Zweites Spektrum prüfen",
                                            exact=True)
        expect(first_task).to_be_visible()
        expect(second_task).to_be_hidden()

        second_tab.click()
        expect(second_task).to_be_visible()
        expect(first_task).to_be_hidden()
        first_tab.click()
        expect(first_task).to_be_visible()
        expect(second_task).to_be_hidden()
        second_tab.click()

        count = self.page.get_by_text("[1/1]", exact=True)
        expect(count).to_have_count(0)
        toggle = self.page.get_by_role("button", name=check.text, exact=True)
        path = order_url(order, f"checks/{check.pk}/toggle")
        with self.page.expect_response(f"**{path}") as refreshed:
            toggle.click()
        self.assertEqual(refreshed.value.status, 200)
        expect(count.first).to_be_visible()
        expect(second_task).to_be_visible()
        expect(first_task).to_be_hidden()
        self.assert_same_document()

    def test_a_stage_menu_opens_beside_its_button(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        self.page.goto(order_url(order))
        stage = order.stages.get()
        button = self.page.locator(
            f'[popovertarget="stage-{stage.pk}-actions"]')
        menu = self.page.locator(f"#stage-{stage.pk}-actions")
        button.click()
        expect(menu).to_be_visible()
        at = button.bounding_box()
        box = menu.bounding_box()
        assert at is not None and box is not None
        near = (abs(box["y"] - (at["y"] + at["height"])) < 40
                or abs(box["y"] + box["height"] - at["y"]) < 40)
        self.assertTrue(near, (at, box))

    def test_a_stage_menu_closes_after_its_action(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        self.page.goto(order_url(order))
        stage = order.stages.get()
        self.page.locator(
            f'[popovertarget="stage-{stage.pk}-actions"]').click()
        menu = self.page.locator(f"#stage-{stage.pk}-actions")
        menu.get_by_role("button", name="Beginnen").click()
        expect(self.page.locator(f"#stage-{stage.pk} summary")
               ).to_contain_text("In Arbeit")
        expect(self.page.locator("[popover]:popover-open")).to_have_count(0)

    def test_a_link_to_a_task_selects_its_runs_tab(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        stage = order.stages.get()
        add_task(order, parent=run_of(stage), title="Erstes Spektrum")
        second = add_run(stage)
        task = add_task(order, parent=second, title="Zweites Spektrum")
        self.page.goto(order_url(order) + f"#task-{task.pk}")
        expect(self.page.get_by_text("Zweites Spektrum", exact=True)
               ).to_be_visible()
        expect(self.page.get_by_text("Erstes Spektrum", exact=True)
               ).to_be_hidden()


@pytest.mark.browser
class OrderDialogBrowserTests(BrowserCase):

    def setUp(self) -> None:
        super().setUp()
        load_demo_registry()
        make_demo_accounts()
        make_demo_notebooks()
        seed_base_collection()
        add_longer_sequences()
        self.cinnamic = demo_substance("(E)-Cinnamic acid")
        # A one-step route to the same target has no intermediate.
        direct = make_sequence("SEQ-0995", target=self.cinnamic,
                               title="Zimtsäure in einer Stufe")
        make_step(direct, ScopeEntry.objects.get(procedure__key="OSDB-0008"))
        make_sequence("SEQ-0996", target=self.cinnamic)
        # Stock gives SEQ-0993 a start at 3 and SEQ-0994 a start at 2.
        make_vessel(self.user, substance=demo_substance("Ethyl (E)-cinnamate"),
                    amount="1")

    def open_order(self) -> Locator:
        self.page.goto("/orders/")
        return self.open_form("Neuer Auftrag")

    def open_order_with_sequence(self, key: str) -> Locator:
        """The new-order form filled in, not fixed, with the sequence KEY."""
        self.page.goto(f"{NEW}?sequence={key}")
        return self.page.locator("form").filter(
            has=self.page.locator("#id_start_step"))

    def choose_sequence(self, form: Locator, key: str) -> None:
        choose(choice(form, "id_sequence"), re.compile(rf"^{key}\b"))
        expect(form.locator("#id_sequence")).to_have_value(key)

    def assert_sequence_choices(self, form: Locator,
                                keys: tuple[str, ...]) -> None:
        picker = choice(form, "id_sequence")
        picker.press("ArrowDown")
        options = picker_options(picker).get_by_role(
            "option", name=re.compile(r"^SEQ-"))
        labels = [re.compile(rf"^{key}\b") for key in keys]
        expect(options).to_have_text(labels)

    def assert_start(self, form: Locator, stage: str,
                     intermediate: str | None = None) -> None:
        expect(form.locator("#id_start_step")).to_have_value(stage)
        note = form.locator("[data-task-stock-note]")
        if intermediate is None:
            expect(note).to_be_hidden()
        else:
            expect(note).to_be_visible()
            expect(note).to_have_text(
                f"Beginn ab Stufe {stage}: {intermediate} vorrätig")

    def test_substance_filters_sequences_until_cleared(self) -> None:
        form = self.open_order()
        substance = choice(form, "id_substance")
        choose(substance, re.compile(r"^\(E\)-Zimtsäure ·"))
        expect(form.locator("#id_substance")).to_have_value(
            str(self.cinnamic.pk))
        self.assert_sequence_choices(form, CINNAMIC_SEQUENCES)

        substance.press("Backspace")
        expect(form.locator("#id_substance")).to_have_value("")
        self.assert_sequence_choices(
            form, ("SEQ-0001", "SEQ-0002", *CINNAMIC_SEQUENCES))

    def test_sequence_fills_an_empty_substance(self) -> None:
        form = self.open_order()
        substance = form.locator("#id_substance")
        expect(substance).to_have_value("")
        self.choose_sequence(form, "SEQ-0993")
        expect(substance).to_have_value(str(self.cinnamic.pk))

    def test_sequence_changes_update_the_suggested_start(self) -> None:
        form = self.open_order_with_sequence("SEQ-0993")
        self.assert_start(form, "3", STOCKED_INTERMEDIATE)
        self.choose_sequence(form, "SEQ-0995")
        self.assert_start(form, "1")
        self.choose_sequence(form, "SEQ-0994")
        self.assert_start(form, "2", STOCKED_INTERMEDIATE)

    def test_unprefilled_order_uses_the_chosen_sequences_start(self) -> None:
        form = self.open_order()
        self.choose_sequence(form, "SEQ-0995")
        self.assert_start(form, "1")
        self.choose_sequence(form, "SEQ-0994")
        self.assert_start(form, "2", STOCKED_INTERMEDIATE)

    def test_sequence_changes_keep_the_typed_stage_and_update_its_note(
            self) -> None:
        make_vessel(self.user, substance=demo_substance("Benzaldehyde"),
                    amount="1")
        form = self.open_order_with_sequence("SEQ-0993")
        self.assert_start(form, "3", STOCKED_INTERMEDIATE)
        form.locator("#id_start_step").fill("2")
        self.assert_start(form, "2", "Benzaldehyd")
        self.choose_sequence(form, "SEQ-0994")
        self.assert_start(form, "2", STOCKED_INTERMEDIATE)
        self.choose_sequence(form, "SEQ-0995")
        self.assert_start(form, "2")
        self.choose_sequence(form, "SEQ-0993")
        self.assert_start(form, "2", "Benzaldehyd")

    def test_sequence_changes_keep_the_start_after_a_validation_error(
            self) -> None:
        form = self.open_order_with_sequence("SEQ-0994")
        self.assert_start(form, "2", STOCKED_INTERMEDIATE)
        form.locator("#id_start_step").fill("1")
        tomorrow = timezone.localdate() + timedelta(days=1)
        form.locator("#id_started").fill(tomorrow.isoformat())
        save(form).click()
        summary = form.get_by_role("alert")
        expect(summary).to_contain_text(
            "Der Beginn darf nicht in der Zukunft liegen.")
        expect(summary.locator('a[href="#id_started"]')).to_be_visible()
        self.assertFalse(Order.objects.exists())
        expect(form.locator("#id_sequence")).to_have_value("SEQ-0994")
        self.assert_start(form, "1")
        picker = choice(form, "id_sequence")
        picker.press("ArrowDown")
        picker.fill("SEQ-0993")
        options = picker_options(picker).get_by_role("option")
        expect(options).to_have_text([re.compile(r"^SEQ-0993\b")])
        picker.press("Enter")
        expect(form.locator("#id_sequence")).to_have_value("SEQ-0993")
        self.assert_start(form, "1")

    def test_a_fixed_sequence_keeps_its_stock_note(self) -> None:
        """Scenario: Planned from a sequence."""
        make_vessel(self.user, substance=demo_substance("Benzaldehyde"),
                    amount="1")
        self.page.goto("/sequences/SEQ-0993/")
        self.page.get_by_role(
            "link", name="Synthese planen", exact=True).click()
        form = self.page.get_by_role("dialog", name="Neuer Auftrag")
        expect(form).to_be_visible()
        for gone in ("#id_substance-ts-control", "#id_sequence-ts-control",
                     "#id_steps_total"):
            expect(form.locator(gone)).to_have_count(0)
        expect(form.get_by_text("Ohne Syntheseweg")).to_have_count(0)
        expect(form.locator("#id_start_step")).to_be_focused()
        self.assert_start(form, "3", STOCKED_INTERMEDIATE)
        form.locator("#id_start_step").fill("2")
        self.assert_start(form, "2", "Benzaldehyd")
        save(form).click()
        expect(form).to_be_hidden()
        order = Order.objects.get()
        self.assertEqual((order.sequence.key, order.start_step,
                          order.substance_id),
                         ("SEQ-0993", 2, self.cinnamic.pk))

    def test_an_empty_picker_starts_closed(self) -> None:
        """Scenario: An empty picker starts closed."""
        form = self.open_order()
        picker = choice(form, "id_substance")
        expect(picker).to_be_focused()
        expect(picker).to_have_attribute("aria-expanded", "false")
        expect(picker).to_have_value("")
        picker.press("ArrowDown")
        expect(picker).to_have_attribute("aria-expanded", "true")

    def test_sequence_changes_keep_the_start_from_the_query(self) -> None:
        self.page.goto(f"{NEW}?sequence=SEQ-0994&start_step=1")
        form = self.page.locator("form").filter(
            has=self.page.locator("#id_start_step"))
        expect(form.locator("#id_sequence")).to_have_value("SEQ-0994")
        self.assert_start(form, "1")
        self.choose_sequence(form, "SEQ-0993")
        self.assert_start(form, "1")
