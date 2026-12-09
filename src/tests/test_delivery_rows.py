"""Tests of delivery rows on demand, stock-after previews, and save-and-add-
another on the historical delivery note and open-delivery forms
(end-product-inventory: Delivery rows, Inventory forms, Open deliveries;
web-app: Form dialogs).
"""

import json
import re
from datetime import date
from typing import Any
from urllib.parse import parse_qs, urlsplit

from inventory.models import Batch, DeliveryNote, Item

from . import (
    Element,
    context_form,
    field_value,
    make_recipient,
    page,
    sent_messages,
)
from .inventory_support import (
    LEVELS,
    NEW_BATCH,
    HISTORICAL_NOTE,
    NEW_OPEN,
    TODAY,
    FormCase,
    fresh,
    has_number,
    set_shares,
    snapshot,
    still_open,
    stock_snapshot,
)
from .test_form_dialogs import HTMX, errors_at
from .test_inventory_forms import assert_suggested_number

ROW_FIELD = re.compile(r"^(?:item|batch|count)_(\d+)$")
FORMS = (NEW_OPEN, HISTORICAL_NOTE)


def page_form(root: Element) -> Element | None:
    """The main form of ``root``, skipping the site header's search form."""
    return (root.find("main") or root).find("form")


def row_indices(root: Element) -> list[int]:
    """The row numbers present in the form outside any ``<template>``,
    in page order."""
    scope = page_form(root) or root
    seen: list[int] = []
    for control in scope.find_all(("input", "select", "textarea")):
        if control.closest("template") is not None:
            continue
        match = ROW_FIELD.match(control.get("name", ""))
        if match:
            index = int(match.group(1))
            if index not in seen:
                seen.append(index)
    return seen


def add_row_buttons(root: Element) -> list[Element]:
    """Add row buttons outside any ``<template>``."""
    scope = page_form(root) or root
    return [
        button for button in scope.find_all("button")
        if button.closest("template") is None
        and button.text() == "Zeile hinzufügen"
    ]


def remove_row_buttons(root: Element) -> list[Element]:
    """Visible row-removal buttons outside any ``<template>``."""
    scope = page_form(root) or root
    return [
        button for button in scope.find_all("button")
        if button.closest("template") is None
        and "Zeile entfernen" in (button.text(), button.get("aria-label"))
    ]


def again_buttons(root: Element) -> list[Element]:
    """Visible ``again`` submit buttons outside any ``<template>``."""
    scope = page_form(root) or root
    return [
        button for button in scope.find_all("button")
        if button.closest("template") is None
        and button.get("name") == "again"
    ]


def stock_cell(root: Element, row: int) -> Element | None:
    """The ``Bestand danach`` cell ``#stock-<row>`` outside ``<template>``."""
    scope = root.find("main") or root
    for node in scope.find_all(id=f"stock-{row}"):
        if node.closest("template") is None:
            return node
    return None


def sum_box(root: Element) -> Element | None:
    """The row-sum element ``#row-sum``."""
    return (root.find("main") or root).find(id="row-sum")


def has_level(cell: Element, level: str) -> bool:
    """Whether ``cell`` or a descendant carries ``level-<level>``."""
    return (f"level-{level}" in cell.classes
            or cell.find(cls=f"level-{level}") is not None)


def head_data(url: str, **over: str) -> dict[str, str]:
    """Head fields for ``url`` (``HISTORICAL_NOTE`` or ``NEW_OPEN``)."""
    if url == NEW_OPEN:
        prod = make_recipient("Production", label_de="Produktion")
        data = {"date": TODAY.isoformat(), "recipient": str(prod.pk),
                "note": ""}
    else:
        data = {"number": "LS-001", "date": TODAY.isoformat(), "recipient": "",
                "note": ""}
    data.update(over)
    return data


def sparse_rows(url: str, rows: dict[int, tuple[Any, Any, Any]],
                **over: str) -> dict[str, str]:
    """Post payload for ``url`` with only the row numbers in ``rows``."""
    data = head_data(url, **over)
    for index, (item, batch, count) in rows.items():
        data[f"item_{index}"] = "" if item is None else str(
            item.pk if isinstance(item, Item) else item)
        data[f"batch_{index}"] = "" if batch is None else str(
            batch.pk if isinstance(batch, Batch) else batch)
        data[f"count_{index}"] = "" if count is None else str(count)
    return data


def summary_links(root: Element) -> list[str]:
    """Target IDs linked from ``.lab-error-summary``."""
    summary = root.find(cls="lab-error-summary")
    if summary is None:
        return []
    return [a.get("href", "") for a in summary.find_all("a")]


class NewBatchLinkTests(FormCase):

    def assert_batch_link(self, row: Element, action: str) -> None:
        cell = row.find("td", cls="note-line-batch")
        self.assertIsNotNone(cell)
        link = cell.find("a", cls="note-line-new-batch")
        self.assertIsNotNone(link)
        self.assertEqual(link.text(), "Neue Charge")
        self.assertNotIn("hidden", link.attrs)
        self.assertEqual(link.get("data-subdialog"), "batch")
        address = urlsplit(link.get("href"))
        self.assertEqual(address.path, NEW_BATCH)
        self.assertEqual((address.scheme, address.netloc), ("", ""))
        self.assertEqual(parse_qs(address.query), {
            "substance": [str(self.cinnamic.pk)], "next": [action],
        })

    def assert_hidden_batch_links(self, form: Element) -> None:
        row = form.find("select", name="item_0").closest("tr")
        for scope in (row, form.find("template")):
            link = scope.find("a", cls="note-line-new-batch")
            self.assertIsNotNone(link, scope.tag)
            wrapper = link.parent
            self.assertIn("lab-action-new", wrapper.classes, scope.tag)
            self.assertIn("hidden", wrapper.attrs, scope.tag)
            label = wrapper.find("span", cls="lab-action-or")
            self.assertIsNotNone(label, scope.tag)
            self.assertEqual(label.text(), "oder", scope.tag)

    def test_selected_row_links_to_the_batch_form_with_its_return_url(
            self) -> None:
        item = self.item("CH-0012", quantity=2)
        other = self.item("CH-0012", size="20", quantity=1)
        for url in FORMS:
            with self.subTest(url=url):
                action = f"{url}?item={item.pk}&item={other.pk}"
                shown = self.client.get(action, **HTMX)
                self.assertEqual(shown.status_code, 200)
                form = page_form(page(shown))
                self.assertEqual(form.get("action"), action)
                for index in (0, 1):
                    row = form.find(
                        "select", name=f"item_{index}").closest("tr")
                    self.assert_batch_link(row, action)

    def test_empty_row_and_template_hide_the_new_batch_link(self) -> None:
        for url in FORMS:
            shown = self.client.get(url, **HTMX)
            self.assertEqual(shown.status_code, 200)
            self.assert_hidden_batch_links(page_form(page(shown)))

    def test_the_form_started_again_uses_its_query_free_action(
            self) -> None:
        item = self.item("CH-0012", quantity=3)
        batch = self.batch("CH-0012", number="KL0412")
        set_shares(item, (batch, 3))
        for url in FORMS:
            with self.subTest(url=url):
                done = self.client.post(
                    f"{url}?item={item.pk}",
                    sparse_rows(url, {0: (item, batch, 1)}, again="1"),
                    **HTMX)
                self.assertEqual(done.status_code, 200)
                self.assertIs(
                    json.loads(done["HX-Trigger"])["lab-saved"]["again"],
                    True)
                form = page_form(page(done))
                self.assertEqual(form.get("action"), url)
                self.assert_hidden_batch_links(form)

                refused = self.client.post(
                    form.get("action"),
                    sparse_rows(url, {0: (item, "", "")}), **HTMX)
                self.refused(refused, "batch_0")
                row = page_form(page(refused)).find(
                    "select", name="item_0").closest("tr")
                self.assert_batch_link(row, url)


class RowMarkupAndStartTests(FormCase):
    """Starting rows, script markup, posted row selection, and bounds."""

    def test_one_row_to_start_and_script_markup(self) -> None:
        """Scenario: One row to start, plus template and action buttons."""
        first = self.item("CH-0001", quantity=5)
        second = self.item("CH-0002", quantity=5)
        for url in FORMS:
            for headers in ({}, HTMX):
                with self.subTest(url=url, dialog=bool(headers)):
                    root = page(self.client.get(url, **headers))
                    self.assertEqual(row_indices(root), [0])
                    self.assertEqual(field_value(root, "item_0"), "")
                    self.assertEqual(field_value(root, "batch_0"), "")
                    self.assertEqual(field_value(root, "count_0"), "")
                    self.assertIsNotNone(stock_cell(root, 0))
                    self.assertIsNotNone(sum_box(root))
                    form = page_form(root)
                    self.assertIsNotNone(form)
                    templates = form.find_all("template")
                    self.assertTrue(
                        any(len(t.find_all("select")) == 2
                            and len(t.find_all("input")) == 1
                            for t in templates),
                        "form has no row <template> for cloning")
                    adds = add_row_buttons(root)
                    self.assertEqual(len(adds), 1)
                    add = adds[0]
                    self.assertEqual(add.get("type"), "button")
                    self.assertEqual(add.get("data-lab-action"),
                                     "delivery-rows#add")
                    self.assertEqual(add.get("data-delivery-rows-target"),
                                     "add")
                    self.assertFalse(
                        {"name", "value", "formnovalidate"} & add.attrs.keys(),
                        add.attrs)
                    self.assertEqual(remove_row_buttons(root), [])
                    agains = again_buttons(root)
                    self.assertEqual(len(agains), 1)
                    self.assertEqual(agains[0].text(), "Speichern und weitere")
                    self.assertEqual(agains[0].get("type", "submit"),
                                     "submit")

            with self.subTest(url=url, prefilled=2):
                root = page(self.client.get(
                    f"{url}?item={first.pk}&item={second.pk}"))
                self.assertEqual(row_indices(root), [0, 1])
                self.assertEqual(field_value(root, "item_0"), str(first.pk))
                self.assertEqual(field_value(root, "item_1"), str(second.pk))
                self.assertEqual(len(remove_row_buttons(root)), 2)

        many = [self.item(f"A-{n:02d}", quantity=5) for n in range(55)]
        query = "&".join(f"item={item.pk}" for item in many)
        for url in FORMS:
            with self.subTest(url=url, prefilled=55):
                root = page(self.client.get(f"{url}?{query}"))
                self.assertEqual(row_indices(root), list(range(50)))
                self.assertEqual(add_row_buttons(root), [])
                self.assertEqual(len(remove_row_buttons(root)), 50)

    def test_a_removed_row_is_ignored(self) -> None:
        """Scenario: A removed row is ignored (and sparse refusal)."""
        first = self.item("CH-0001", quantity=5)
        second = self.item("CH-0002", quantity=3)
        batch1 = self.batch("CH-0001", number="B1")
        batch2 = self.batch("CH-0002", number="B2")
        set_shares(first, (batch1, 5))
        set_shares(second, (batch2, 3))
        for url in FORMS:
            with self.subTest(url=url, case="booked"):
                before_notes = DeliveryNote.objects.count()
                before_open = len(still_open())
                done = self.client.post(url, sparse_rows(url, {
                    0: (first, batch1, 1),
                    2: (second, batch2, 2),
                }))
                self.assertEqual(done.status_code, 302)
                if url == HISTORICAL_NOTE:
                    self.assertEqual(DeliveryNote.objects.count(),
                                     before_notes + 1)
                    note = DeliveryNote.objects.order_by("-pk").first()
                    self.assertEqual(note.lines.count(), 2)
                else:
                    self.assertEqual(len(still_open()), before_open + 2)

            set_shares(first, (batch1, 5))
            set_shares(second, (batch2, 3))
            with self.subTest(url=url, case="refused"):
                before = snapshot()
                held = stock_snapshot()
                count = -1 if url == HISTORICAL_NOTE else 4
                head = {"number": "LS-002"} if url == HISTORICAL_NOTE else {}
                done = self.client.post(url, sparse_rows(url, {
                    0: (first, batch1, 1),
                    2: (second, batch2, count),
                }, **head))
                self.refused(done, "count_2")
                root = page(done)
                self.assertEqual(row_indices(root), [0, 2])
                self.assertIsNone(root.find("select", name="item_1"))
                self.assertTrue(errors_at(root, "count_2"))
                count2 = (page_form(root) or root).find(
                    "input", name="count_2")
                self.assertIn(f"#{count2.get('id')}", summary_links(root))
                self.assertEqual(snapshot(), before)
                self.assertEqual(stock_snapshot(), held)

    def test_rows_named_by_posted_fields_gaps_and_limits(self) -> None:
        """Posted rows keep gaps in order of ``n``, ignore ``n >= 1000``,
        and omit Add row at ``n = 999``."""
        first = self.item("CH-0001", quantity=5)
        batch1 = self.batch("CH-0001", number="B1")
        set_shares(first, (batch1, 5))
        for url in FORMS:
            with self.subTest(url=url, case="gaps-and-order"):
                done = self.client.post(url, sparse_rows(url, {
                    5: (first, batch1, 9),
                    2: (first, batch1, 1),
                }))
                self.assertEqual(done.status_code, 200)
                root = page(done)
                self.assertEqual(row_indices(root), [2, 5])

            with self.subTest(url=url, case="out-of-range-n"):
                data = head_data(url)
                data.update({
                    "item_1000": str(first.pk),
                    "batch_1000": str(batch1.pk),
                    "count_1000": "1",
                    "item_-1": str(first.pk),
                    "item_abc": str(first.pk),
                })
                done = self.client.post(url, data)
                self.assertEqual(done.status_code, 200)
                self.assertEqual(row_indices(page(done)), [0])

            with self.subTest(url=url, case="n-999"):
                done = self.client.post(url, sparse_rows(url, {
                    999: ("", "", ""),
                }, date=""))
                self.assertEqual(done.status_code, 200)
                root = page(done)
                self.assertEqual(row_indices(root), [999])
                self.assertIsNone(root.find("select", name="item_1000"))
                self.assertEqual(add_row_buttons(root), [])

    def test_add_row_parameter_does_not_append_or_skip_validation(
            self) -> None:
        item = self.item("CH-0001", quantity=5)
        batch = self.batch("CH-0001", number="B1")
        set_shares(item, (batch, 5))
        for url in FORMS:
            for headers in ({}, HTMX):
                with self.subTest(url=url, dialog=bool(headers)):
                    before = snapshot()
                    data = sparse_rows(url, {
                        2: (item, batch, 2),
                    }, add_row="1", date="")
                    done = self.client.post(url, data, **headers)
                    self.assertEqual(done.status_code, 200)
                    root = page(done)
                    self.assertEqual(row_indices(root), [2])
                    self.assertTrue(errors_at(root, "date"))
                    self.assertEqual(field_value(root, "item_2"),
                                     str(item.pk))
                    self.assertEqual(field_value(root, "batch_2"),
                                     str(batch.pk))
                    self.assertEqual(field_value(root, "count_2"), "2")
                    self.assertEqual(snapshot(), before)

    def test_row_count_bounds(self) -> None:
        """Scenario: Row count bounds."""
        for url in FORMS:
            with self.subTest(url=url, case="80-rows"):
                before = snapshot()
                rows = {n: ("", "", "") for n in range(80)}
                done = self.client.post(
                    url, sparse_rows(url, rows, date=""))
                self.refused(done, "date")
                root = page(done)
                self.assertEqual(row_indices(root), list(range(50)))
                self.assertEqual(add_row_buttons(root), [])
                self.assertEqual(snapshot(), before)

            with self.subTest(url=url, case="none-named"):
                before = snapshot()
                done = self.client.post(url, head_data(url, date=""))
                self.refused(done, "date")
                root = page(done)
                self.assertEqual(row_indices(root), [0])
                self.assertEqual(len(add_row_buttons(root)), 1)
                self.assertEqual(snapshot(), before)


class StockPreviewTests(FormCase):
    """``Bestand danach``, the row sum, ``Noch nicht gebucht``, and
    ``preview`` answers on both forms."""

    def setUp(self) -> None:
        super().setUp()
        self.kl0412 = self.batch("CH-0012", number="KL0412")
        self.kl0413 = self.batch("CH-0012", number="KL0413")
        self.stocked = self.item("CH-0012", quantity=7)
        self.with_mean_quarter(self.stocked, 4)
        self.deliver(self.stocked, 1, date(2026, 2, 1), batch=self.kl0412)
        set_shares(self.stocked, (self.kl0412, 4), (None, 2))

    def four_rows(self) -> dict[int, tuple[Any, Any, Any]]:
        return {
            0: (self.stocked, self.kl0412, 2),
            1: (self.stocked, self.kl0413, 3),
            2: (self.stocked, self.kl0413, 1),
            3: (self.stocked, "", ""),
        }

    def assert_four_row_cells(self, root: Element) -> None:
        cell0 = stock_cell(root, 0)
        cell1 = stock_cell(root, 1)
        cell2 = stock_cell(root, 2)
        cell3 = stock_cell(root, 3)
        for cell in (cell0, cell1, cell2, cell3):
            self.assertIsNotNone(cell)
        self.assertIn("6 → 4", cell0.text())
        self.assertTrue(has_level(cell0, "watch"))
        self.assertIn(LEVELS["watch"], cell0.text())

        self.assertTrue(has_number(cell1.text(), "4"))
        self.assertIn("zu wenig", cell1.text())
        self.assertNotIn("→", cell1.text())

        self.assertIn("4 → 3", cell2.text())
        self.assertTrue(has_level(cell2, "low"))
        self.assertIn(LEVELS["low"], cell2.text())

        self.assertTrue(has_number(cell3.text(), "3"))
        self.assertNotIn("→", cell3.text())
        self.assertTrue(has_level(cell3, "low"))
        self.assertIn(LEVELS["low"], cell3.text())

        total = sum_box(root)
        self.assertIsNotNone(total)
        self.assertIn("3 Zeilen · 6 Gebinde", total.text())
        self.assertIn("Noch nicht gebucht", root.text())

    def test_stock_after_each_row_preview(self) -> None:
        """Scenario: Stock after each row."""
        before = snapshot()
        held = stock_snapshot()
        done = self.client.post(NEW_OPEN, sparse_rows(
            NEW_OPEN, self.four_rows(), preview="1", date=""))
        self.assertEqual(done.status_code, 200)
        root = page(done)
        self.assertIsNone(root.find("form"))
        self.assertEqual(
            root.find_all(("input", "select", "textarea")), [])
        self.assertIsNone(root.find(cls="lab-error-summary"))
        self.assertEqual(root.find_all("ul", cls="errorlist"), [])
        self.assert_four_row_cells(root)
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_historical_note_leaves_the_stock(self) -> None:
        """Scenario: A historical note leaves the stock."""
        set_shares(self.stocked, (self.kl0412, 6))
        before = snapshot()
        held = stock_snapshot()
        done = self.client.post(HISTORICAL_NOTE, sparse_rows(
            HISTORICAL_NOTE, {0: (self.stocked, self.kl0412, 2)},
            preview="1"))
        self.assertEqual(done.status_code, 200)
        root = page(done)
        self.assertIsNone(root.find("form"))
        cell0 = stock_cell(root, 0)
        self.assertIsNotNone(cell0)
        self.assertTrue(has_number(cell0.text(), "6"))
        self.assertNotIn("→", cell0.text())
        self.assertTrue(has_level(cell0, "watch"))
        self.assertIn(LEVELS["watch"], cell0.text())
        self.assertEqual(snapshot(), before)
        self.assertEqual(stock_snapshot(), held)

    def test_preview_shows_the_unknown_share_of_the_displayed_stock(
            self) -> None:
        rows = {
            0: (self.stocked, "", ""),
            1: (self.stocked, self.kl0412, 5),
            2: (self.stocked, "", ""),
            3: (self.stocked, self.kl0412, 2),
            4: (self.stocked, self.kl0412, 1),
        }
        cases = (
            (0, None, "davon 2 unbekannt"),
            (1, "6 → 1", "davon 1 unbekannt"),
            (2, None, "davon 1 unbekannt"),
            (3, "zu wenig", "davon 1 unbekannt"),
            (4, "1 → 0", None),
        )
        done = self.client.post(
            NEW_OPEN, sparse_rows(NEW_OPEN, rows, preview="1"))
        self.assertEqual(done.status_code, 200)
        root = page(done)
        for index, stock, expected in cases:
            with self.subTest(row=index):
                cell = stock_cell(root, index)
                self.assertIsNotNone(cell)
                if stock is None:
                    self.assertNotIn("→", cell.text())
                else:
                    self.assertIn(stock, cell.text())
                hint = cell.find(cls="note-line-unknown")
                if expected is None:
                    self.assertIsNone(hint)
                    self.assertNotIn("unbekannt", cell.text())
                else:
                    self.assertIsNotNone(hint)
                    self.assertEqual(hint.text(), expected)

    def test_historical_preview_shows_the_current_unknown_share(self) -> None:
        done = self.client.post(HISTORICAL_NOTE, sparse_rows(
            HISTORICAL_NOTE, {0: (self.stocked, self.kl0412, 6)},
            preview="1"))
        self.assertEqual(done.status_code, 200)
        cell = stock_cell(page(done), 0)
        self.assertIsNotNone(cell)
        self.assertNotIn("→", cell.text())
        hint = cell.find(cls="note-line-unknown")
        self.assertIsNotNone(hint)
        self.assertEqual(hint.text(), "davon 2 unbekannt")

    def test_preview_clears_cell_when_item_is_empty(self) -> None:
        """A row whose item was cleared still returns an empty cell for
        out-of-band replacement."""
        for url in FORMS:
            with self.subTest(url=url):
                done = self.client.post(url, sparse_rows(url, {
                    0: (self.stocked, self.kl0412, 2),
                    1: ("", self.kl0412, 2),
                }, preview="1"))
                self.assertEqual(done.status_code, 200)
                root = page(done)
                cell0 = stock_cell(root, 0)
                cell1 = stock_cell(root, 1)
                self.assertIsNotNone(cell0)
                expected = "6 → 4" if url == NEW_OPEN else "6"
                self.assertTrue(cell0.text().startswith(expected))
                self.assertEqual("→" in cell0.text(), url == NEW_OPEN)
                self.assertIsNotNone(cell1)
                self.assertEqual(cell1.text(), "")
                self.assertEqual(
                    [c for c in cell1.classes if c.startswith("level-")],
                    [])

    def test_full_form_shows_stock_sum_and_unbooked_notice(self) -> None:
        """A refused booking still shows the stock preview and row sum."""
        done = self.client.post(NEW_OPEN, sparse_rows(
            NEW_OPEN, self.four_rows(), date="2099-01-01"))
        self.refused(done, "date")
        self.assert_four_row_cells(page(done))


class SaveAndAddAnotherTests(FormCase):
    """``Speichern und weitere`` (``again``) as a page, in a dialog,
    and when refused."""

    def setUp(self) -> None:
        super().setUp()
        self.batch_a = self.batch("CH-0012", number="KL0412")
        self.stocked = self.item("CH-0012", quantity=10)
        set_shares(self.stocked, (self.batch_a, 10))
        self.other = self.item("CH-0013", quantity=5)

    def test_save_and_add_another_as_a_page(self) -> None:
        """Scenario: Save and add another as a page (both forms)."""
        note_post = self.client.post(
            f"{HISTORICAL_NOTE}?item={self.other.pk}",
            sparse_rows(HISTORICAL_NOTE, {0: (self.stocked, self.batch_a, 2)},
                        number="LS-001", again="1"))
        self.assertRedirects(note_post, HISTORICAL_NOTE,
                             fetch_redirect_response=False)
        note = DeliveryNote.objects.get(number="LS-001")
        self.assertTrue(note.historical)
        self.assertEqual(fresh(self.stocked).quantity, 10)
        self.assertMessageNames(note_post, "LS-001")
        note_again = page(self.client.get(HISTORICAL_NOTE))
        self.assertEqual(row_indices(note_again), [0])
        self.assertEqual(field_value(note_again, "item_0"), "")
        self.assertEqual(field_value(note_again, "date"), TODAY.isoformat())
        assert_suggested_number(self, note_again, "LS-002")
        self.assertEqual(note.lines.count(), 1)

        open_post = self.client.post(
            f"{NEW_OPEN}?item={self.other.pk}",
            sparse_rows(NEW_OPEN, {0: (self.stocked, self.batch_a, 3)},
                        again="1"))
        self.assertRedirects(open_post, NEW_OPEN,
                             fetch_redirect_response=False)
        self.assertEqual(fresh(self.stocked).quantity, 7)
        self.assertEqual(len(still_open()), 1)
        self.assertEqual(fresh(self.stocked).quantity, 7)
        self.assertMessageNames(open_post, "1")
        open_again = page(self.client.get(NEW_OPEN))
        self.assertEqual(row_indices(open_again), [0])
        self.assertEqual(field_value(open_again, "item_0"), "")
        self.assertEqual(field_value(open_again, "date"), TODAY.isoformat())
        self.assertEqual(field_value(open_again, "own_use"), "")

    def test_save_and_add_another_in_a_dialog(self) -> None:
        """Scenario: Save and add another in a dialog & Scenario: Saved
        and started again in a dialog (server contract)."""
        note_post = self.client.post(
            f"{HISTORICAL_NOTE}?item={self.other.pk}",
            sparse_rows(HISTORICAL_NOTE, {0: (self.stocked, self.batch_a, 2)},
                        number="LS-001", date="2025-03-12", note="Eilig",
                        again="1"),
            **HTMX)
        self.assertEqual(note_post.status_code, 200)
        note = DeliveryNote.objects.get(number="LS-001")
        self.assertTrue(note.historical)
        self.assertEqual(note.date, date(2025, 3, 12))
        self.assertEqual(fresh(self.stocked).quantity, 10)
        self.assertMessageNames(note_post, "LS-001")
        self.assertIn("HX-Trigger", note_post)
        note_detail = json.loads(note_post["HX-Trigger"]).get("lab-saved")
        self.assertIsInstance(note_detail, dict)
        self.assertIs(note_detail.get("again"), True)
        selection = note_detail.get("select")
        self.assertIsInstance(selection, dict)
        self.assertEqual(selection.get("kind"), "note")
        self.assertEqual(str(selection.get("value")), str(note.pk))

        note_root = page(note_post)
        self.assertIsNone(note_root.find("html"))
        self.assertIsNone(note_root.find("header", cls="site-header"))
        self.assertEqual(row_indices(note_root), [0])
        self.assertEqual(field_value(note_root, "item_0"), "")
        self.assertEqual(field_value(note_root, "batch_0"), "")
        self.assertEqual(field_value(note_root, "count_0"), "")
        assert_suggested_number(self, note_root, "LS-002")
        self.assertEqual(field_value(note_root, "recipient"), "")
        self.assertEqual(field_value(note_root, "note"), "")
        self.assertEqual(field_value(note_root, "date"), TODAY.isoformat())
        self.assertIsNone(note_root.find(cls="lab-error-summary"))

        open_post = self.client.post(
            f"{NEW_OPEN}?item={self.other.pk}",
            sparse_rows(NEW_OPEN, {0: (self.stocked, self.batch_a, 3)},
                        note="Offen", again="1"),
            **HTMX)
        self.assertEqual(open_post.status_code, 200)
        self.assertEqual(len(still_open()), 1)
        self.assertEqual(fresh(self.stocked).quantity, 7)
        self.assertMessageNames(open_post, "1")
        self.assertIn("HX-Trigger", open_post)
        open_detail = json.loads(open_post["HX-Trigger"]).get("lab-saved")
        self.assertIsInstance(open_detail, dict)
        self.assertIs(open_detail.get("again"), True)

        open_root = page(open_post)
        self.assertIsNone(open_root.find("html"))
        self.assertEqual(row_indices(open_root), [0])
        self.assertEqual(field_value(open_root, "item_0"), "")
        self.assertEqual(field_value(open_root, "batch_0"), "")
        self.assertEqual(field_value(open_root, "count_0"), "")
        self.assertEqual(field_value(open_root, "recipient"), "")
        self.assertEqual(field_value(open_root, "own_use"), "")
        self.assertEqual(field_value(open_root, "note"), "")
        self.assertEqual(field_value(open_root, "date"), TODAY.isoformat())
        self.assertIsNone(open_root.find(cls="lab-error-summary"))

    def test_save_and_add_another_refused(self) -> None:
        """Scenario: Save and add another refused (both forms)."""
        self.enter(self.stocked, TODAY.year, 4, 6)
        for url in FORMS:
            with self.subTest(url=url):
                before = snapshot()
                held = stock_snapshot()
                done = self.client.post(url, sparse_rows(
                    url, {0: (self.stocked, self.batch_a, 99)},
                    note="Zu viel", again="1"), **HTMX)
                self.assertEqual(done.status_code, 200)
                self.assertNotIn("HX-Trigger", done)
                self.assertEqual(sent_messages(done), [])
                root = page(done)
                self.assertEqual(row_indices(root), [0])
                self.assertEqual(field_value(root, "count_0"), "99")
                self.assertEqual(field_value(root, "note"), "Zu viel")
                self.assertTrue(again_buttons(root))
                self.assertTrue(errors_at(root, "count_0"))
                count0 = (page_form(root) or root).find(
                    "input", name="count_0")
                self.assertIn(f"#{count0.get('id')}", summary_links(root))
                self.assertEqual(snapshot(), before)
                self.assertEqual(stock_snapshot(), held)
