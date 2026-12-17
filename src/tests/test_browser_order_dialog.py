"""The new-order dialog and the order page in the browser."""

import re

import pytest
from collection.models import ScopeEntry
from inventory.bookings import enter_consumption
from inventory.models import Vessel
from planning import plan
from playwright.sync_api import Locator, expect
from tasks.models import ChecklistItem, Order

from . import (
    add_run,
    add_task,
    demo_substance,
    load_demo_registry,
    make_demo_accounts,
    make_demo_notebooks,
    make_item,
    make_order,
    make_vessel,
    order_form_data,
    order_url,
    past,
    run_of,
    ticking,
)
from .browser_support import BrowserCase, choice, choose, picker_options, save
from .collection_support import (
    add_longer_sequences,
    make_sequence,
    make_step,
    seed_base_collection,
)
from .inventory_support import TODAY
from .order_support import NEW, NOW
from .planning_support import WINDOW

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
        menu.get_by_role("menuitem", name="Beginnen", exact=True).press(
            "Enter")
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

    def choose_start(self, form: Locator, stage: str) -> None:
        form.locator(f'input[name="start_step"][value="{stage}"]').check()

    def assert_start(self, form: Locator, stage: str,
                     intermediate: str | None = None) -> None:
        """The step STAGE is chosen, the steps before it are marked
        `aus Bestand`, and the chosen step names INTERMEDIATE as in
        stock when given."""
        expect(form.locator('input[name="start_step"]:checked')
               ).to_have_value(stage)
        steps = form.locator("[data-order-step]:visible")
        chosen = steps.filter(
            has=self.page.locator(f'input[value="{stage}"]'))
        if intermediate is not None:
            expect(chosen).to_contain_text("Zwischenprodukt vorrätig:")
            expect(chosen).to_contain_text(intermediate)
        for step in range(1, int(stage)):
            before = steps.filter(
                has=self.page.locator(f'input[value="{step}"]'))
            expect(before.get_by_text("aus Bestand")).to_be_visible()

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

    def test_substance_selection_updates_planned_start_forecast(self) -> None:
        self.enterContext(ticking(NOW))
        item = make_item(self.user, "CH-0012", quantity=10)
        for year, quarter in WINDOW:
            enter_consumption(self.user, item, year=year, quarter=quarter,
                              count=9)
        forecast = plan.article("CH-0012", TODAY)
        self.assertIsNotNone(forecast)
        self.assertIsNotNone(forecast.latest_start)

        form = self.open_order()
        substance = choice(form, "id_substance")
        selected = form.locator("#id_substance")
        help_text = form.locator("#id_planned_start_helptext")
        expect(selected).to_have_value("")
        expect(help_text).to_be_hidden()

        choose(substance, re.compile(r"^\(E\)-Zimtsäure ·"))
        expect(selected).to_have_value(str(self.cinnamic.pk))
        expect(help_text).to_be_visible()
        expect(help_text).to_have_text(
            f"Spätester Start laut Prognose: {forecast.latest_start:%d.%m.%Y}")

        choose(substance, re.compile(r"^Acetylsalicylsäure\b"))
        expect(selected).to_have_value(
            str(demo_substance("Acetylsalicylic acid").pk))
        expect(help_text).to_be_hidden()

    def test_stage_defaults_follow_route_changes_in_the_dialog(self) -> None:
        form = self.open_order()
        self.choose_sequence(form, "SEQ-0993")
        form.locator("[data-order-defaults] summary").click()
        analytics = form.get_by_role("checkbox", name="Analytik", exact=True)
        filling = form.get_by_role("checkbox", name="Abfüllen", exact=True)
        note = form.get_by_text(
            "Analytik und Abfüllen gehören zu einer Stufe und können erst "
            "angelegt werden, wenn der Auftrag Stufen hat.", exact=True)
        expect(analytics).to_be_enabled()
        expect(filling).to_be_enabled()
        expect(note).to_be_hidden()

        form.get_by_text("Ohne Syntheseweg", exact=True).click()
        expect(form.get_by_role("radio", name="Ohne Syntheseweg")
               ).to_be_checked()
        expect(analytics).to_be_disabled()
        expect(filling).to_be_disabled()
        expect(note).to_be_visible()

        form.get_by_text("Mit Syntheseweg", exact=True).click()
        expect(form.get_by_role("radio", name="Mit Syntheseweg")
               ).to_be_checked()
        expect(analytics).to_be_enabled()
        expect(filling).to_be_enabled()
        expect(note).to_be_hidden()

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

    def test_sequence_changes_start_at_the_new_sequences_stock(
            self) -> None:
        make_vessel(self.user, substance=demo_substance("Benzaldehyde"),
                    amount="1")
        form = self.open_order_with_sequence("SEQ-0993")
        self.assert_start(form, "3", STOCKED_INTERMEDIATE)
        self.choose_start(form, "2")
        self.assert_start(form, "2", "Benzaldehyd")
        for step in (2, 3):
            row = form.locator(f'[data-order-step="{step}"]')
            expect(row).to_be_visible()
            expect(row.get_by_text("aus Bestand", exact=True)).to_be_hidden()
        self.choose_sequence(form, "SEQ-0994")
        self.assert_start(form, "2", STOCKED_INTERMEDIATE)
        self.choose_sequence(form, "SEQ-0995")
        self.assert_start(form, "1")
        self.choose_sequence(form, "SEQ-0993")
        self.assert_start(form, "3", STOCKED_INTERMEDIATE)

    def test_sequence_changes_keep_the_start_after_a_validation_error(
            self) -> None:
        form = self.open_order_with_sequence("SEQ-0994")
        self.assert_start(form, "2", STOCKED_INTERMEDIATE)
        Vessel.objects.update(amount=0)
        save(form).click()
        summary = form.get_by_role("alert")
        expect(summary).to_contain_text(
            "Stufe 2 ist nicht wählbar: "
            f"{STOCKED_INTERMEDIATE} ist nicht vorrätig.")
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
        self.choose_start(form, "2")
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

    def test_a_queried_start_holds_until_the_sequence_changes(
            self) -> None:
        self.page.goto(f"{NEW}?sequence=SEQ-0994&start_step=1")
        form = self.page.locator("form").filter(
            has=self.page.locator("#id_start_step"))
        expect(form.locator("#id_sequence")).to_have_value("SEQ-0994")
        self.assert_start(form, "1")
        self.choose_sequence(form, "SEQ-0993")
        self.assert_start(form, "3", STOCKED_INTERMEDIATE)

    def assert_order_closure(self, link: str, question: str, button: str,
                             state: str) -> None:
        order = make_order(self.user, self.cinnamic, started=past(1), stages=1)
        self.page.goto(order_url(order))
        self.mark_document()
        dialog = self.open_form("Bearbeiten")
        dialog.get_by_role("link", name=link, exact=True).click()
        expect(dialog.get_by_role("heading", name=question.format(
            number=order.number), exact=True)).to_be_visible()
        self.assert_same_document()
        order.refresh_from_db()
        self.assertEqual(order.state, "running")

        dialog.get_by_role("button", name=button, exact=True).click()
        expect(dialog).to_be_hidden()
        order.refresh_from_db()
        self.assertEqual(order.state, state)

    def test_edit_dialog_confirms_cancellation(self) -> None:
        self.assert_order_closure("Verwerfen", "Auftrag {number} verwerfen?",
                                  "Verwerfen", "cancelled")

    def test_edit_dialog_confirms_failure(self) -> None:
        self.assert_order_closure(
            "Fehlgeschlagen", "Auftrag {number} als fehlgeschlagen markieren?",
            "Als fehlgeschlagen markieren", "failed")

    def test_closure_links_ask_before_discarding_an_edit(self) -> None:
        order = make_order(self.user, self.cinnamic, started=past(1), stages=1)
        for label, question in (
            ("Verwerfen", f"Auftrag {order.number} verwerfen?"),
            ("Fehlgeschlagen",
             f"Auftrag {order.number} als fehlgeschlagen markieren?"),
        ):
            with self.subTest(link=label):
                self.page.goto(order_url(order))
                dialog = self.open_form("Bearbeiten")
                note = dialog.locator("#id_note")
                note.fill("Eine ungespeicherte Notiz")
                link = dialog.get_by_role("link", name=label, exact=True)
                keep = dialog.get_by_role("button", name="Weiter bearbeiten")
                discard = dialog.get_by_role("button",
                                             name="Änderungen verwerfen")
                heading = dialog.get_by_role("heading", name=question,
                                             exact=True)

                link.click()
                expect(keep).to_be_focused()
                expect(discard).to_be_visible()
                expect(heading).to_be_hidden()
                keep.click()
                expect(note).to_have_value("Eine ungespeicherte Notiz")
                expect(heading).to_be_hidden()

                link.click()
                expect(discard).to_be_visible()
                discard.click()
                expect(heading).to_be_visible()
                expect(note).to_have_count(0)
                order.refresh_from_db()
                self.assertEqual((order.state, order.note), ("running", ""))

    def test_edit_dialog_uses_saved_start_and_updates_stock_marks(self) -> None:
        make_vessel(self.user, substance=demo_substance("Benzaldehyde"),
                    amount="1")
        self.client.force_login(self.user)
        made = self.client.post(NEW, order_form_data(
            sequence="SEQ-0993", start_step="1"))
        self.assertEqual(made.status_code, 302)
        order = Order.objects.get()
        self.page.goto(order_url(order))
        dialog = self.open_form("Bearbeiten")
        marks = dialog.get_by_text("aus Bestand", exact=True)
        self.assert_start(dialog, "1")
        expect(dialog.get_by_role("radio")).to_have_count(3)
        expect(marks.filter(visible=True)).to_have_count(0)

        self.choose_start(dialog, "2")
        self.assert_start(dialog, "2", "Benzaldehyd")
        expect(marks.filter(visible=True)).to_have_count(1)

        self.choose_start(dialog, "3")
        self.assert_start(dialog, "3", STOCKED_INTERMEDIATE)
        expect(marks.filter(visible=True)).to_have_count(2)

        self.choose_start(dialog, "1")
        self.assert_start(dialog, "1")
        expect(marks.filter(visible=True)).to_have_count(0)
