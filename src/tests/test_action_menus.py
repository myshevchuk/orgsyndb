"""Server-rendered accessibility semantics of lab action menus."""

from django.test import TestCase

from . import (Element, make_item, make_order, make_substance, make_user,
               make_vessel, order_url, page, past, run_of)
from .inventory_support import LIST


class ActionMenuTests(TestCase):

    def setUp(self) -> None:
        self.user = make_user("kl", "KL")
        self.client.force_login(self.user)

    def assert_menu(self, root: Element, menu_id: str,
                    button_label: str) -> Element:
        menu = root.find(id=menu_id)
        self.assertIsNotNone(menu, menu_id)
        button = root.find("button", popovertarget=menu_id)
        self.assertIsNotNone(button, menu_id)
        self.assertIn("popover", menu.attrs)
        items = menu.find_all(("a", "button"))
        self.assertTrue(items, menu_id)
        label_ids = (button.get("aria-labelledby") or "").split()
        if label_ids:
            label = " ".join(root.find(id=id_).text() for id_ in label_ids)
        else:
            label = button.get("aria-label") or button.text()
        self.assertTrue(label.startswith(button_label), label)

        with self.subTest(menu=menu_id):
            self.assertEqual(
                {
                    "role": menu.get("role"),
                    "labelled by its button": bool(button.get("id"))
                    and menu.get("aria-labelledby") == button.get("id"),
                    "aria-haspopup": button.get("aria-haspopup"),
                    "aria-expanded": button.get("aria-expanded"),
                    "item roles": {item.get("role") for item in items},
                },
                {
                    "role": "menu",
                    "labelled by its button": True,
                    "aria-haspopup": "menu",
                    "aria-expanded": "false",
                    "item roles": {"menuitem"},
                })
        return menu

    def test_item_list_stock_filter_is_a_named_menu(self) -> None:
        make_item(self.user)
        response = self.client.get(LIST)
        self.assertEqual(response.status_code, 200)
        menu = self.assert_menu(page(response), "stock-menu",
                                "Bestandsstatus")
        self.assertIsNotNone(menu.find("a", attrs={"aria-current": "true"}))

    def test_running_order_details_have_a_named_actions_menu(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        response = self.client.get(order_url(order, "detail"),
                                   HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 200)
        self.assert_menu(page(response), "item-actions", "Aktionen")

    def test_running_order_stage_and_withdrawal_menus(self) -> None:
        order = make_order(self.user, "Aspirin", started=past(1), stages=1)
        stage = order.stages.get()
        run = run_of(stage)
        substances = (order.substance, make_substance("Aceton"))
        for substance in substances:
            make_vessel(self.user, substance=substance)
        response = self.client.get(order_url(order))
        self.assertEqual(response.status_code, 200)
        root = page(response)
        self.assert_menu(root, f"stage-{stage.pk}-actions", "Aktionen")
        menu = self.assert_menu(root, f"run-{run.pk}-withdraw",
                                "Entnahme buchen")
        groups = menu.find_all(role="group")
        self.assertCountEqual([group.get("aria-label") for group in groups],
                              [s.shown_name for s in substances])
        for group in groups:
            self.assertTrue(any(
                f"/withdraw/?run={run.pk}" in (link.get("href") or "")
                for link in group.find_all("a")), group.text())
