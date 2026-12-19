"""Choosing a stage or Nacharbeit on the order page."""

import re

import pytest
from playwright.sync_api import Locator, expect
from tasks.models import Task

from . import (add_run, add_task, make_order, order_url, past, run_of)
from .browser_support import BrowserCase
from .journal_support import make_notebook
from .order_support import stage_add_url


@pytest.mark.browser
class StageChoiceBrowserTests(BrowserCase):

    def stage_choice(self, number: int) -> Locator:
        return self.page.locator("a, button, [role=tab]").filter(
            has_text=re.compile(rf"\bStufe {number} · ")).first

    def work(self, task: Task) -> Locator:
        return self.page.locator(f"#task-{task.pk}").get_by_text(
            task.title, exact=True)

    def test_stage_list_defaults_to_current_stage_and_switches_panels(
            self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=3,
                           done=1)
        tasks = []
        for stage, name, task_title in zip(
                order.stages.all(),
                ("Vorbereitung", "Reaktion", "Aufarbeitung"),
                ("Gefäße prüfen", "Ansatz abwiegen", "Rückstand prüfen"),
                strict=True):
            stage.name = name
            stage.save()
            tasks.append(add_task(order, stage=stage, title=task_title))
        finished, current, waiting = tasks
        report = add_task(order, "report", title="Bericht ergänzen")
        self.page.goto(order_url(order))
        self.mark_document()

        expect(self.work(current)).to_be_visible()
        expect(self.work(finished)).to_be_hidden()
        expect(self.work(waiting)).to_be_hidden()
        expect(self.work(report)).to_be_hidden()

        self.stage_choice(3).click()
        expect(self.work(waiting)).to_be_visible()
        expect(self.work(current)).to_be_hidden()
        self.page.locator("a, button, [role=tab]").filter(
            has_text=re.compile(r"^Nacharbeit\b")).first.click()
        expect(self.work(report)).to_be_visible()
        expect(self.work(waiting)).to_be_hidden()
        self.assert_same_document()

    def test_appending_a_stage_in_its_dialog_chooses_it(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        stage = order.stages.get()
        task = add_task(order, stage=stage, title="Reaktion protokollieren")
        self.page.goto(order_url(order))
        expect(self.work(task)).to_be_visible()
        self.mark_document()

        self.page.locator(f'a[href="{stage_add_url(order)}"]').click()
        dialog = self.page.get_by_role("dialog", name="Stufe hinzufügen")
        expect(dialog).to_be_visible()
        dialog.get_by_text("Freie Stufe", exact=True).click()
        dialog.get_by_label(re.compile(r"^Bezeichnung\b")).fill("Aufarbeitung")
        dialog.locator('button[type="submit"]').click()
        expect(dialog).to_be_hidden()
        expect(self.stage_choice(2)).to_be_visible()
        expect(self.work(task)).to_be_hidden()
        expect(self.page.get_by_role("tab", name="Ansatz 1")).to_be_visible()
        self.assert_same_document()

    def test_without_current_stage_follow_up_wins_while_it_has_open_work(
            self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=2,
                           done=2)
        first, last = order.stages.all()
        first_task = add_task(order, stage=first,
                              title="Erste Stufe protokolliert",
                              status="done")
        last_task = add_task(order, stage=last,
                             title="Letzte Stufe protokolliert",
                             status="done")
        report = add_task(order, "report", title="Abschlussbericht ablegen")
        self.page.goto(order_url(order))
        expect(self.work(report)).to_be_visible()
        expect(self.work(last_task)).to_be_hidden()

        report.status, report.done_on = "done", past(2)
        report.save()
        self.page.reload()
        expect(self.work(last_task)).to_be_visible()
        expect(self.work(first_task)).to_be_hidden()
        expect(self.work(report)).to_be_hidden()

    def test_next_work_chooses_its_stage_and_run(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=2)
        current, waiting = order.stages.all()
        for stage, name in ((current, "Reaktion"), (waiting, "Aufarbeitung")):
            stage.name = name
            stage.save()
        make_notebook("KL-1", user=self.user)
        first = run_of(current, journal_entry="KL-1/9", status="failed")
        second = add_run(current)
        first_task = add_task(order, parent=first,
                              title="Erstes Spektrum prüfen")
        second_task = add_task(order, parent=second,
                               title="Zweites Spektrum prüfen")
        waiting_task = add_task(order, stage=waiting, title="Rückstand prüfen")
        url = order_url(order)

        self.page.goto(url + f"#stage-{waiting.pk}")
        expect(self.work(waiting_task)).to_be_visible()
        self.mark_document()
        self.page.locator(f'a[href="#task-{second.pk}"]').click()
        expect(self.work(second_task)).to_be_visible()
        expect(self.work(first_task)).to_be_hidden()
        expect(self.work(waiting_task)).to_be_hidden()
        self.assert_same_document()

    def test_task_fragment_chooses_its_stage_and_run(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=2)
        current, waiting = order.stages.all()
        current_task = add_task(order, stage=current,
                                title="Reaktion notieren")
        first = add_task(order, parent=run_of(waiting),
                         title="Ersten Rückstand wägen")
        second = add_task(order, parent=add_run(waiting),
                          title="Zweiten Rückstand wägen")
        self.page.goto(order_url(order) + f"#task-{second.pk}")
        expect(self.work(second)).to_be_visible()
        expect(self.work(first)).to_be_hidden()
        expect(self.work(current_task)).to_be_hidden()
