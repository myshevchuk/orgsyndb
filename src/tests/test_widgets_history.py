"""Tests of the change history as a collapsible widget on the item,
batch, vessel, delivery note and order pages (web-app: Widgets, Change
history)."""

from datetime import date
import re
from typing import Any

from django.test import override_settings

from . import (Element, berlin, done_run, frozen, make_order, make_place,
               page)
from .inventory_support import (FormCase, batch_url, item_url, note_url,
                                vessel_url)
from .order_support import (OrderCase, add_free_stages, stage_remove_url,
                            stages_of)
from .widget_support import (count_of, history_entries, history_rows,
                             history_widget, title_of, widgets)

CREATED = "Angelegt"
TITLE = "Änderungen"


def has_token(text: str, token: str) -> bool:
    """Whether ``token`` stands in ``text`` as a word of its own."""
    return re.search(rf"(?<![\w.,]){re.escape(token)}(?![\w.,])",
                     text) is not None


class HistoryAssertions:
    """The checks every page's history widget passes."""

    def assertClosedWidget(self, root: Element) -> Element:
        """The page holds one collapsible widget, closed, titled
        ``Änderungen`` and called ``history``; return it."""
        collapsible = [w for w in widgets(root) if w.tag == "details"]
        self.assertEqual(len(collapsible), 1,
                         [w.tag for w in widgets(root)])
        found = history_widget(root)
        self.assertIs(found, collapsible[0])
        self.assertEqual(found.tag, "details")
        self.assertNotIn("open", found.attrs)
        self.assertEqual(found.get("id"), "history")
        head = found.find(cls="widget__head")
        self.assertIsNotNone(head)
        self.assertEqual(head.tag, "summary")
        self.assertIs(head.parent, found)
        self.assertEqual(title_of(found), TITLE)
        titled = [w for w in widgets(root) if title_of(w) == TITLE]
        self.assertEqual(len(titled), 1)
        grid = found.find("table")
        self.assertIsNotNone(grid)
        self.assertIn("aux-table", grid.classes)
        self.assertNotIn("main-table", grid.classes)
        for name in ("data-sortable", "data-controller"):
            self.assertNotIn(name, grid.attrs, "the history is not sortable")
        return found

    def assertCountIsEntries(self, root: Element) -> int:
        """The title bar's count is the number of the history's
        entries; return it."""
        found = history_widget(root)
        entries = history_entries(root)
        self.assertEqual(count_of(found), len(entries), entries)
        return len(entries)

    def assertCreationOnly(self, root: Element) -> None:
        """The history is the creation of the record and nothing
        else."""
        rows = history_rows(root)
        self.assertEqual(len(rows), 1, rows)
        self.assertEqual(rows[0].change, CREATED)
        self.assertEqual(rows[0].subject, "")
        self.assertEqual(count_of(history_widget(root)), 1)


class ItemHistoryTests(HistoryAssertions, FormCase):

    EDIT = {"note": "", "status": "active",
            "stocked_on": "2019-01-02", "place": ""}

    def show(self, item: Any) -> Element:
        response = self.client.get(item_url(item))
        self.assertEqual(response.status_code, 200)
        return page(response)

    def edit(self, item: Any, **over: str) -> None:
        done = self.client.post(item_url(item, "edit"),
                                {**self.EDIT, **over})
        self.assertEqual(done.status_code, 302)

    def moved_item(self) -> Any:
        """An item created at ``Schrank › Fach 1`` with note ``alt``, which
        ``KL`` changed to ``Schrank › Fach 2`` and ``neu`` in one save."""
        cupboard = make_place("Cupboard", label_de="Schrank")
        shelf1 = make_place("Shelf 1", cupboard, label_de="Fach 1")
        shelf2 = make_place("Shelf 2", cupboard, label_de="Fach 2")
        item = self.item("CH-0012", place=shelf1, note="alt")
        self.edit(item, place=str(shelf2.pk), note="neu")
        return item

    def test_change_history_as_a_collapsible_widget(self) -> None:
        """Scenario: Change history as a collapsible widget."""
        root = self.show(self.moved_item())
        found = self.assertClosedWidget(root)
        self.assertEqual(count_of(found), 2)
        rows = history_rows(root)
        self.assertEqual(len(rows), 3, rows)
        self.assertEqual(rows[2].change, CREATED)
        place = [r for r in rows[:2] if "Lagerort" in r.change]
        note = [r for r in rows[:2] if "Bemerkung" in r.change]
        self.assertEqual(len(place), 1, rows)
        self.assertEqual(len(note), 1, rows)
        for row in rows[:2]:
            self.assertIn("KL", row.user)
            self.assertEqual(row.subject, "")
        self.assertEqual(rows[0].time, rows[1].time)
        self.assertIn("Schrank \u203a Fach 1", place[0].change)
        self.assertIn("Schrank \u203a Fach 2", place[0].change)
        self.assertTrue(has_token(note[0].change, "alt"), note)
        self.assertTrue(has_token(note[0].change, "neu"), note)

    def test_the_cells_of_a_save_span_its_rows(self) -> None:
        """One row per changed field, its time, user and subject cells
        spanning them."""
        found = history_widget(self.show(self.moved_item()))
        rows = [tr for tr in found.find("table").find_all("tr")
                if tr.find("td")]
        self.assertEqual(len(rows), 3)
        first = [c for c in rows[0].children
                 if isinstance(c, Element) and c.tag in ("td", "th")]
        second = [c for c in rows[1].children
                  if isinstance(c, Element) and c.tag in ("td", "th")]
        self.assertEqual(len(first), 4)
        for cell in first[:3]:
            self.assertEqual(cell.get("rowspan"), "2", cell.text())
        self.assertEqual(len(second), 1)

    def test_the_history_table_has_four_columns(self) -> None:
        found = history_widget(self.show(self.moved_item()))
        head = found.find("thead")
        self.assertIsNotNone(head)
        self.assertEqual(len(head.find_all("th")), 4)

    def test_a_save_is_one_entry_however_many_fields_it_changes(
            self) -> None:
        entries = history_entries(self.show(self.moved_item()))
        self.assertEqual(len(entries), 2)
        self.assertEqual(len(entries[0].changes), 2)
        self.assertEqual(entries[1].changes, [CREATED])

    def test_a_new_item_has_its_creation(self) -> None:
        root = self.show(self.item("CH-0012"))
        self.assertClosedWidget(root)
        self.assertCreationOnly(root)
        self.assertIn("KL", history_rows(root)[0].user)

    def test_the_entries_run_from_the_newest(self) -> None:
        item = self.item("CH-0012")
        self.edit(item, note="eins")
        self.edit(item, note="zwei")
        rows = history_rows(self.show(item))
        self.assertEqual(len(rows), 3, rows)
        self.assertIn("zwei", rows[0].change)
        self.assertIn("eins", rows[1].change)
        self.assertEqual(rows[2].change, CREATED)

    def test_the_count_is_the_number_of_entries(self) -> None:
        shelf1 = make_place("Shelf 1", label_de="Fach 1")
        shelf2 = make_place("Shelf 2", label_de="Fach 2")
        shelf3 = make_place("Shelf 3", label_de="Fach 3")
        item = self.item("CH-0012", place=shelf1)
        self.edit(item, place=str(shelf2.pk), stocked_on="2020-01-01")
        self.edit(item, place=str(shelf3.pk), stocked_on="2021-01-01",
                  note="neu")
        root = self.show(item)
        self.assertEqual(self.assertCountIsEntries(root), 3)
        self.assertEqual(len(history_rows(root)), 6)

    def test_a_save_that_changes_nothing(self) -> None:
        item = self.item("CH-0012")
        self.edit(item)
        entries = history_entries(self.show(item))
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].changes, [CREATED])

    def test_an_entered_value_is_headed_with_its_quarter(self) -> None:
        item = self.item("CH-0012")
        self.enter(item, 2026, 3, 400)
        rows = history_rows(self.show(item))
        self.assertEqual(len(rows), 2, rows)
        self.assertEqual(rows[0].subject, "Verbrauch Q3 2026")
        self.assertNotIn("Verbrauch", rows[0].change)
        self.assertRegex(rows[0].change, r"– → 400(?!\d)")
        self.assertEqual(rows[1].subject, "")

    def test_the_history_is_public(self) -> None:
        item = self.item("CH-0012")
        self.client.logout()
        root = self.show(item)
        self.assertClosedWidget(root)
        self.assertCreationOnly(root)

    def test_the_rows_are_in_the_page_whether_it_is_open_or_not(
            self) -> None:
        root = self.show(self.moved_item())
        found = history_widget(root)
        self.assertNotIn("open", found.attrs)
        self.assertEqual(len(found.find_all("tr")), 4)

    def test_an_english_page_names_the_creation(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.show(self.item("CH-0012"))
        self.assertEqual(history_rows(root)[0].change, "Created")
        self.assertEqual(count_of(history_widget(root)), 1)


class RecordHistoryTests(HistoryAssertions, FormCase):
    """The batch, vessel and delivery note pages share the template."""

    def show(self, path: str) -> Element:
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_the_batch_page(self) -> None:
        root = self.show(batch_url(self.batch("CH-0012")))
        self.assertClosedWidget(root)
        self.assertCreationOnly(root)
        self.assertIn("KL", history_rows(root)[0].user)

    def test_the_vessel_page(self) -> None:
        root = self.show(vessel_url(self.vessel("CH-0012")))
        self.assertClosedWidget(root)
        self.assertCreationOnly(root)
        self.assertIn("KL", history_rows(root)[0].user)

    def test_the_delivery_note_page(self) -> None:
        note = self.deliver(self.item("CH-0012", quantity=5), 1)
        root = self.show(note_url(note))
        self.assertClosedWidget(root)
        self.assertCreationOnly(root)
        self.assertIn("KL", history_rows(root)[0].user)

    def test_a_changed_batch_lists_its_change(self) -> None:
        batch = self.batch("CH-0012", note="alt")
        batch.note = "neu"
        batch._history_user = self.ae
        batch.save()
        root = self.show(batch_url(batch))
        self.assertClosedWidget(root)
        self.assertEqual(self.assertCountIsEntries(root), 2)
        rows = history_rows(root)
        self.assertIn("AE", rows[0].user)
        self.assertTrue(has_token(rows[0].change, "neu"), rows[0])
        self.assertTrue(has_token(rows[0].change, "alt"), rows[0])
        self.assertEqual(rows[1].change, CREATED)

    def test_a_changed_vessel_lists_its_change(self) -> None:
        vessel = self.vessel("CH-0012", location=make_place("A1"))
        vessel.location = make_place("B2")
        vessel._history_user = self.ae
        vessel.save()
        root = self.show(vessel_url(vessel))
        self.assertClosedWidget(root)
        self.assertEqual(self.assertCountIsEntries(root), 2)
        rows = history_rows(root)
        self.assertIn("AE", rows[0].user)
        self.assertTrue(has_token(rows[0].change, "B2"), rows[0])
        self.assertTrue(has_token(rows[0].change, "A1"), rows[0])


class OrderHistoryTests(HistoryAssertions, OrderCase):
    """The order page includes the same widget in place of its own
    list."""

    def make(self, steps: str = "3") -> Any:
        with frozen(berlin(2026, 11, 1)):
            order = make_order(self.kl, started=date(2026, 11, 1))
            add_free_stages(self.client, order, int(steps))
        return self.only_order()

    def show(self, order: Any) -> Element:
        self.client.logout()
        response = self.client.get(f"/orders/{order.number}/")
        self.assertEqual(response.status_code, 200)
        return page(response)

    def test_the_order_page_holds_the_widget(self) -> None:
        root = self.show(make_order(self.kl))
        self.assertClosedWidget(root)
        self.assertCountIsEntries(root)
        self.assertCreationOnly(root)

    def test_the_order_page_has_one_history(self) -> None:
        root = self.show(self.make())
        self.assertEqual(
            len([h for h in root.find_all("h2") if h.text() in (
                TITLE, "History")]), 1)
        self.assertEqual(len(history_widget(root).find_all("table")), 1)

    def test_a_removed_step(self) -> None:
        """Scenario: Removed step in an order's history."""
        order = self.make("3")
        self.client.force_login(self.kl)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(stage_remove_url(stages_of(order)[2]))
        root = self.show(order)
        rows = history_rows(root)
        removed = [r for r in rows if r.subject == "Stufe 3 entfernt"]
        self.assertEqual(len(removed), 1, [r.subject for r in rows])
        self.assertEqual(removed[0].change, "")
        self.assertIn("02.11.2026", removed[0].time)
        for row in rows[:rows.index(removed[0])]:
            self.assertIn("02.11.2026", row.time)
        self.assertEqual([r.subject for r in rows].count(
            "Stufe 2 entfernt"), 0)

    def test_a_removed_step_in_english(self) -> None:
        order = self.make("3")
        self.client.force_login(self.kl)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(stage_remove_url(stages_of(order)[2]))
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        rows = history_rows(self.show(order))
        removed = [r for r in rows if r.subject == "Stage 3 removed"]
        self.assertEqual(len(removed), 1, [r.subject for r in rows])
        self.assertEqual(removed[0].change, "")

    def test_a_step_s_change_is_headed_with_its_position(self) -> None:
        order = self.make("2")
        self.client.force_login(self.kl)
        first = order.stages.get(position=1)
        done_run(first)
        with frozen(berlin(2026, 11, 2)):
            self.client.post(f"/orders/{order.number}/stages/{first.pk}/done/")
        rows = history_rows(self.show(order))
        newest = [r for r in rows if "02.11.2026" in r.time]
        self.assertTrue(newest, rows)
        self.assertEqual(newest[0].subject, "Stufe 1")
        self.assertNotIn(newest[0].change, ("", CREATED))

    def test_the_creation_of_the_order_and_its_steps(self) -> None:
        entries = history_entries(self.show(self.make("2")))
        created = {e.subject for e in entries if e.changes == [CREATED]}
        self.assertLessEqual({"", "Stufe 1", "Stufe 2"}, created)
        self.assertEqual(count_of(history_widget(self.show(
            self.only_order()))), len(entries))

    def test_the_entries_run_from_the_newest(self) -> None:
        order = self.make("2")
        self.client.force_login(self.kl)
        with frozen(berlin(2026, 11, 3)):
            self.change(self.only_order(), priority="high")
        first = order.stages.get(position=1)
        done_run(first)
        with frozen(berlin(2026, 11, 4)):
            self.client.post(f"/orders/{order.number}/stages/{first.pk}/done/")
        rows = history_rows(self.show(order))
        days = [next(d for d in ("04.11.2026", "03.11.2026", "01.11.2026")
                     if d in r.time) for r in rows]
        self.assertEqual(days, sorted(days, key=(
            "04.11.2026", "03.11.2026", "01.11.2026").index))
        self.assertEqual(days[0], "04.11.2026")
        self.assertEqual(days[-1], "01.11.2026")
