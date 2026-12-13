"""Tests of the searchable choices, Tom Select static assets, chemical
class paths and amount fields (web-app: Scripts, Searchable choices,
Amount fields; end-product-inventory: Inventory forms; task-tracker: Order
forms; lab-registry: Registry forms).
"""

import re
from decimal import Decimal
from pathlib import Path

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, override_settings

from inventory.models import Batch, DeliveryNote, Item, Vessel
from registry.models import Substance
from vocabulary.models import ChemicalClass

from . import (Element, context_form, edit_data, field_value, make_article,
               make_batch, make_class, make_item, make_order, make_place,
               make_substance, make_vessel, order_form_data, order_url, page,
               run_of)
from .inventory_support import (HISTORICAL_NOTE, LIST, NEW_ARTICLE,
                                NEW_BATCH, NEW_ITEM, NEW_OPEN,
                                OPEN_DELIVERIES, TODAY, FormCase, batch_data,
                                batch_url, fresh, item_data, item_url,
                                note_data, shares, snapshot, vessel_url)
from .journal_support import NEW_NOTEBOOK, make_notebook, notebook_url
from .planning_support import NEW_ORDER
from .registry_support import (NEW_SUBSTANCE, REGISTRY, build_registry,
                               substance_url, term_url)
from .order_support import StageCase, stages_of
from .test_inventory_dialogs import CONTROLS, HTMX
from .test_registry_forms import substance_data

TOM_SELECT_JS = "/static/tom-select/tom-select.complete.min.js"
TOM_SELECT_CSS = "/static/tom-select/tom-select.css"
LAB_JS = "/static/lab.js"
LAB_CSS = "/static/lab.css"
MICRO = "µ"


def _controllers(element: Element) -> set[str]:
    return set((element.get("data-controller") or "").split())


def _visible_controls(root: Element) -> list[Element]:
    return [c for c in root.find_all(CONTROLS)
            if c.get("type") != "hidden"]


def _smallest_shared_ancestor(first: Element, second: Element) -> Element:
    node = first.parent
    while node is not None:
        if any(desc is second for desc in node.walk()):
            return node
        node = node.parent
    raise AssertionError("controls have no common ancestor")


def _field_box(root: Element, name: str) -> Element:
    control = root.find(CONTROLS, name=name)
    assert control is not None, f"missing control {name}"
    box = control
    while box.parent is not None and box.parent.tag not in ("form", "#root"):
        if _visible_controls(box.parent) != [control]:
            break
        box = box.parent
    return box


def _non_empty_options(root: Element, name: str) -> list[Element]:
    select = root.find("select", name=name)
    assert select is not None, f"missing select {name}"
    return [o for o in select.find_all("option") if o.get("value")]


class TomSelectStaticTests(SimpleTestCase):
    """Tom Select is vendored with its stylesheet and licence."""

    def test_tom_select_kept_with_its_licence(self) -> None:
        """Scenario: Tom Select kept with its licence."""
        js = finders.find(TOM_SELECT_JS.removeprefix("/static/"))
        css = finders.find(TOM_SELECT_CSS.removeprefix("/static/"))
        self.assertTrue(js, f"{TOM_SELECT_JS} is not found")
        self.assertTrue(css, f"{TOM_SELECT_CSS} is not found")
        self.assertEqual(Path(js).parent, Path(css).parent)
        self.assertTrue((Path(js).parent / "LICENSE").is_file())

    def test_picker_css_arrows_and_typing_placeholder_rules(self) -> None:
        css = Path(finders.find("lab.css")).read_text(encoding="utf-8")
        self.assertIn(".ts-wrapper .ts-control::after", css)
        self.assertIn(".ts-wrapper.dropdown-active .ts-control::after", css)
        self.assertIn(
            '.ts-wrapper.single.ts-dash-empty:is(.focus, .input-active, '
            '.dropdown-active) .ts-control > .item[data-value=""]',
            css,
        )
        self.assertIn(".lab-dialog:has(.lab-dialog--compact)", css)
        note_lines = re.findall(r"(?m)^\.note-lines\s*\{([^}]+)\}", css)
        self.assertTrue(any("table-layout: fixed;" in body
                            for body in note_lines))
        wrap = re.search(r"(?m)^\.note-lines-wrap\s*\{([^}]+)\}", css)
        self.assertIsNotNone(wrap)
        self.assertNotIn("overflow-x:", wrap.group(1))


class SearchableChoiceMarkupTests(FormCase):
    """Pages load Tom Select and mark only the searchable choices."""

    def setUp(self) -> None:
        super().setUp()
        build_registry()
        self.stocked_item = self.item("CH-0012", size="10")
        self.made = self.batch("CH-0012", number="KL0412")
        self.order = make_order(self.kl, self.cinnamic, stages=1,
                                started=TODAY)
        self.notebook = make_notebook("KL-1", self.kl)
        self.source_vessel = self.vessel("CH-0012", "g", "2")

    def test_pages_with_searchable_choice_forms_load_tom_select(self) -> None:
        """Scenario: Tom Select kept with its licence (pages with forms)."""
        urls = [
            NEW_ARTICLE,
            NEW_ITEM,
            NEW_BATCH,
            NEW_ORDER,
            order_url(self.order, "edit"),
            NEW_SUBSTANCE,
            substance_url(self.cinnamic.pk, "edit"),
            HISTORICAL_NOTE,
            NEW_OPEN,
        ]
        for url in urls:
            with self.subTest(url=url):
                root = page(self.client.get(url))
                scripts = root.find_all("script")
                sources = [s.get("src") for s in scripts]
                self.assertIn(TOM_SELECT_JS, sources)
                self.assertIn(LAB_JS, sources)
                ts_script = scripts[sources.index(TOM_SELECT_JS)]
                self.assertIn("defer", ts_script.attrs)
                self.assertLess(sources.index(TOM_SELECT_JS),
                                sources.index(LAB_JS))
                hrefs = [link.get("href") for link in root.find_all("link")
                         if link.get("rel") == "stylesheet"]
                self.assertIn(TOM_SELECT_CSS, hrefs)
                self.assertIn(LAB_CSS, hrefs)
                self.assertLess(hrefs.index(TOM_SELECT_CSS),
                                hrefs.index(LAB_CSS))

    def test_lab_list_pages_load_tom_select_script(self) -> None:
        """Requirement: Searchable choices (scripts loaded on every lab
        page)."""
        for url in ("/orders/", LIST, OPEN_DELIVERIES, REGISTRY):
            with self.subTest(url=url):
                root = page(self.client.get(url))
                scripts = root.find_all("script")
                sources = [s.get("src") for s in scripts]
                self.assertIn(TOM_SELECT_JS, sources)
                self.assertIn("defer",
                              scripts[sources.index(TOM_SELECT_JS)].attrs)
                self.assertLess(sources.index(TOM_SELECT_JS),
                                sources.index(LAB_JS))

    def assert_marked(self, root: Element, name: str,
                      expected: bool = True) -> None:
        control = root.find(CONTROLS, name=name)
        self.assertIsNotNone(control, f"missing control {name}")
        has_marker = "searchable-choice" in _controllers(control)
        self.assertEqual(has_marker, expected, f"{name} searchable-choice")

    def test_searchable_choices_marked_and_fixed_choices_native(self) -> None:
        """Scenario: Searchable choices marked."""
        cases = (
            (NEW_ARTICLE, ("substance", "category"), ()),
            (NEW_ITEM, ("article",), ("unit",)),
            (NEW_BATCH, ("substance",), ("source", "unit")),
            (NEW_ORDER, ("substance",), ("priority",)),
            (order_url(self.order, "edit"), ("substance",), ("priority",)),
            (NEW_SUBSTANCE, ("chemical_classes", "group"), ()),
            (substance_url(self.cinnamic.pk, "edit"),
             ("chemical_classes", "group"), ()),
            (item_url(self.stocked_item, "edit"), (), ("status",)),
            (batch_url(self.made, "edit"), (), ("yield_unit",)),
            (batch_url(self.made, "vessels/new"), (), ("unit",)),
        )
        for url, searchable, native in cases:
            for headers in ({}, HTMX):
                with self.subTest(url=url, dialog=bool(headers)):
                    root = page(self.client.get(url, **headers))
                    for name in searchable:
                        self.assert_marked(root, name, True)
                    for name in native:
                        self.assert_marked(root, name, False)
        for url in (HISTORICAL_NOTE, NEW_OPEN):
            for headers in ({}, HTMX):
                with self.subTest(url=url, dialog=bool(headers)):
                    root = page(self.client.get(url, **headers))
                    for row in range(1):
                        self.assert_marked(root, f"item_{row}", True)
                        self.assert_marked(root, f"batch_{row}", True)
                        batch = root.find("select", name=f"batch_{row}")
                        self.assertIn("batch-narrow", _controllers(batch))

    def test_underlying_select_submits_item_ids(self) -> None:
        """Scenario: Underlying select submits item ids."""
        shelf = make_place("Shelf 2", label_de="Fach 2")
        box = make_place("Box 7", shelf)
        item = self.item("CH-0012", size="100", unit="mg", quantity=5,
                         place=box)
        root = page(self.client.get(HISTORICAL_NOTE))
        for row in range(1):
            select = root.find("select", name=f"item_{row}")
            self.assertIsNotNone(select)
            options = {o.get("value"): o.text()
                       for o in select.find_all("option") if o.get("value")}
            self.assertEqual(
                options.get(str(item.pk)),
                "CH-0012 \u00b7 100 mg \u00b7 (E)-Zimts\u00e4ure \u00b7 Fach 2 \u203a Box 7")
        done = self.client.post(
            HISTORICAL_NOTE, note_data((item, 2), number="LS-9"))
        self.assertEqual(done.status_code, 302)
        note = DeliveryNote.objects.get(number="LS-9")
        self.assertRedirects(done, f"/inventory/deliveries/{note.pk}/",
                             fetch_redirect_response=False)
        self.assertEqual(note.lines.get().item_id, item.pk)

    def assert_empty_option(self, root: Element, name: str,
                            label: str) -> None:
        """Assert that select NAME exists and starts with value '' and
        LABEL."""
        select = root.find("select", name=name)
        self.assertIsNotNone(select, f"missing select {name}")
        options = select.find_all("option")
        self.assertTrue(options, f"{name} has no options")
        self.assertEqual(options[0].get("value"), "", f"{name} first value")
        self.assertEqual(options[0].text(), label, f"{name} empty label")

    def test_every_choice_among_records_searchable(self) -> None:
        """Scenario: Every choice among records searchable."""
        cases = (
            (NEW_ORDER, ("substance", "assignee", "sequence"), ("priority",)),
            (order_url(self.order, "edit"),
             ("substance", "assignee", "sequence"), ("priority",)),
            (NEW_NOTEBOOK, ("user",), ()),
            (notebook_url(self.notebook.code, "edit"), ("user",), ()),
            (NEW_SUBSTANCE, ("chemical_classes", "group"), ()),
            (substance_url(self.cinnamic.pk, "edit"),
             ("chemical_classes", "group"), ()),
            (term_url("chemical-classes", "new"), ("parent",), ()),
            (term_url("chemical-classes",
                      ChemicalClass.objects.get(label="Carboxylic acids"),
                      "edit"),
             ("parent",), ()),
            (term_url("groups", "new"), ("parent",), ()),
            (term_url("projects", "new"), ("parent",), ()),
            (NEW_BATCH, ("substance",), ("source", "unit")),
            (item_url(self.stocked_item, "fill"), ("vessel",), ()),
            (item_url(self.stocked_item, "correct"), ("batch",), ()),
            (item_url(self.stocked_item, "edit"), (), ("status",)),
            (item_url(self.stocked_item, "consumption"), (), ("quarter",)),
            (vessel_url(self.source_vessel, "withdraw"), ("run",), ()),
            (vessel_url(self.source_vessel, "transfer"), ("target",), ()),
        )
        for url, searchable, native in cases:
            for headers in ({}, HTMX):
                with self.subTest(url=url, dialog=bool(headers)):
                    root = page(self.client.get(url, **headers))
                    for name in searchable:
                        self.assert_marked(root, name, True)
                    for name in native:
                        self.assert_marked(root, name, False)

    def test_labelled_empty_options_on_record_choices(self) -> None:
        """Requirement: Searchable choices (labelled empty options stay
        first with value '')."""
        cases = (
            (NEW_ORDER, "assignee", "–"),
            (NEW_ORDER, "sequence", "–"),
            (order_url(self.order, "edit"), "assignee", "–"),
            (order_url(self.order, "edit"), "sequence", "–"),
            (NEW_NOTEBOOK, "user", "–"),
            (notebook_url(self.notebook.code, "edit"), "user", "–"),
            (NEW_SUBSTANCE, "group", "–"),
            (substance_url(self.cinnamic.pk, "edit"), "group", "–"),
            (term_url("chemical-classes", "new"), "parent", "–"),
            (term_url("chemical-classes",
                      ChemicalClass.objects.get(label="Carboxylic acids"),
                      "edit"),
             "parent", "–"),
            (item_url(self.stocked_item, "fill"), "vessel", "–"),
            (item_url(self.stocked_item, "correct"), "batch", "unbekannt · 5"),
            (vessel_url(self.source_vessel, "withdraw"), "run", "–"),
            (vessel_url(self.source_vessel, "transfer"), "target", "–"),
        )
        for url, name, label in cases:
            with self.subTest(url=url, field=name):
                root = page(self.client.get(url))
                self.assert_empty_option(root, name, label)

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        with self.subTest(language="en", field="batch"):
            root = page(self.client.get(
                item_url(self.stocked_item, "correct")))
            self.assert_empty_option(root, "batch", "unknown · 5")

    def test_procedure_and_sequence_choices_searchable(self) -> None:
        """Requirement: Searchable choices (procedure and sequence forms:
        reaction types, projects, journal entries, accounts, substances,
        scope entries; reagent units stay native)."""
        from vocabulary.models import ReactionType
        from .collection_support import make_entry, make_procedure, make_sequence
        ReactionType.objects.get_or_create(label="Acylation")
        procedure = make_procedure("OSDB-0001", general=True)
        make_entry(procedure, "a >> b", position=1)
        sequence = make_sequence("SEQ-0001", target="(E)-Cinnamic acid")
        cases = (
            ("/procedures/new/",
             ("reaction_type", "project", "journal_entry"), ()),
            (f"/procedures/{procedure.key}/classification/",
             ("reaction_type", "project", "journal_entry"), ()),
            (f"/procedures/{procedure.key}/revisions/1/authors/",
             ("authors",), ()),
            (f"/procedures/{procedure.key}/revisions/1/reagents/",
             ("substance_0",), ("unit_0",)),
            (f"/procedures/{procedure.key}/entries/new/",
             ("substrates", "product_0"), ()),
            ("/sequences/new/", ("target",), ()),
            (f"/sequences/{sequence.key}/edit/", ("target",), ()),
            (f"/sequences/{sequence.key}/steps/", ("entry_0",), ()),
        )
        for url, searchable, native in cases:
            for headers in ({}, HTMX):
                with self.subTest(url=url, dialog=bool(headers)):
                    response = self.client.get(url, **headers)
                    self.assertEqual(response.status_code, 200, url)
                    root = page(response)
                    for name in searchable:
                        self.assert_marked(root, name, True)
                    for name in native:
                        self.assert_marked(root, name, False)
        for url in ("/procedures/new/",
                    f"/procedures/{procedure.key}/classification/"):
            root = page(self.client.get(url))
            for field_name in ("project", "journal_entry"):
                with self.subTest(url=url, empty_option=field_name):
                    self.assert_empty_option(root, field_name, "–")

    def test_article_number_form_uses_compact_width(self) -> None:
        from inventory.models import Article
        unnumbered = make_substance("Compact test")
        Article.objects.create(substance=unnumbered)
        url = f"/inventory/articles/{unnumbered.pk}/number/"
        for headers in ({}, HTMX):
            with self.subTest(dialog=bool(headers)):
                response = self.client.get(url, **headers)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                self.assertIsNotNone(
                    root.find("div", cls="lab-dialog--compact"))


class SubstanceChoiceTests(FormCase):
    """Options, ordering, prefills and validation of SubstanceChoiceField."""

    def setUp(self) -> None:
        super().setUp()
        self.alpha = make_substance("beta", name_de="gamma")
        self.beta = make_substance("Gamma", name_de="Alpha")
        self.gamma = make_substance("alpha", name_de="beta")

    def test_substances_ordered_by_shown_name_regardless_of_case(self) -> None:
        ours = {str(self.alpha.pk), str(self.beta.pk), str(self.gamma.pk)}
        for language, expected in (
                ("de", [str(self.beta.pk), str(self.gamma.pk),
                        str(self.alpha.pk)]),
                ("en", [str(self.gamma.pk), str(self.alpha.pk),
                        str(self.beta.pk)])):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            for url in (NEW_ARTICLE, NEW_BATCH, NEW_ORDER):
                with self.subTest(language=language, url=url):
                    root = page(self.client.get(url))
                    keys = [o.get("value")
                            for o in _non_empty_options(root, "substance")
                            if o.get("value") in ours]
                    self.assertEqual(keys, expected)

    def test_options_carry_data_substance_and_start_blank(self) -> None:
        for url in (NEW_ARTICLE, NEW_BATCH, NEW_ORDER):
            with self.subTest(url=url):
                root = page(self.client.get(url))
                self.assertIsNone(root.find("datalist", id="substances"))
                select = root.find("select", name="substance")
                self.assertIsNotNone(select)
                options = select.find_all("option")
                self.assertEqual(options[0].get("value"), "")
                self.assertEqual(field_value(root, "substance"), "")
                for option in options[1:]:
                    self.assertEqual(option.get("data-substance"),
                                     option.get("value"))

        for url, payload in (
                (NEW_ARTICLE, {"substance": ""}),
                (NEW_BATCH, batch_data(substance="")),
                (NEW_ORDER, order_form_data(substance=""))):
            with self.subTest(blank_post=url):
                response = self.client.post(url, payload)
                self.assertEqual(response.status_code, 200)
                self.assertIn("substance", context_form(response).errors)

    def test_prefills_and_unknown_query_parameter(self) -> None:
        order = make_order(self.kl, substance=self.beta, stages=1)
        for url, wanted in (
                (f"{NEW_BATCH}?substance={self.alpha.pk}",
                 str(self.alpha.pk)),
                (f"{NEW_BATCH}?substance=no-such-substance", ""),
                (f"{NEW_ORDER}?substance={self.gamma.pk}",
                 str(self.gamma.pk)),
                (f"{NEW_ORDER}?substance=no-such-substance", ""),
                (order_url(order, "edit"), str(self.beta.pk))):
            with self.subTest(url=url):
                root = page(self.client.get(url))
                self.assertEqual(field_value(root, "substance"), wanted)

    def test_forged_unknown_substance_refused_everywhere(self) -> None:
        order = make_order(self.kl, substance=self.beta, stages=1)
        before = snapshot()
        for url, payload in (
                (NEW_ARTICLE, {"substance": "no-such-substance"}),
                (NEW_BATCH, batch_data(substance="no-such-substance")),
                (NEW_ORDER, order_form_data(substance="no-such-substance")),
                (order_url(order, "edit"), {
                    "substance": "no-such-substance", "priority": "medium"})):
            with self.subTest(url=url):
                response = self.client.post(url, payload)
                self.assertEqual(response.status_code, 200)
                self.assertIn("substance", context_form(response).errors)
        self.assertEqual(snapshot(), before)
        order.refresh_from_db()
        self.assertEqual(order.substance_id, self.beta.pk)


class SubstanceStepPrefillTests(StageCase):
    """Substance prefill from an order step on the new-batch form."""

    def test_step_prefill_on_new_batch_form(self) -> None:
        seq_order = self.follow()
        first = stages_of(seq_order)[0]
        root = page(self.client.get(f"{NEW_BATCH}?run={run_of(first).pk}"))
        self.assertEqual(field_value(root, "substance"),
                         str(first.products()[0].pk))


class ChemicalClassPickerTests(FormCase):
    """Chemical classes as a multiple choice with parent paths."""

    def setUp(self) -> None:
        super().setUp()
        build_registry()
        self.carbonyl = ChemicalClass.objects.get(label="Carbonyl compounds")
        self.derivatives = make_class(
            "Carboxylic acid derivatives", self.carbonyl,
            label_de="Carbonsäurederivate")
        self.esters = make_class("Esters", self.derivatives, label_de="Ester")
        self.acids = ChemicalClass.objects.get(label="Carboxylic acids")
        self.ketones = ChemicalClass.objects.get(label="Ketones")
        self.aryl_ketones = ChemicalClass.objects.get(label="Aryl ketones")
        self.existing = make_substance(
            "Ethyl formate", classes=[self.esters, self.carbonyl])

    def test_classes_show_parent_paths_in_tree_order(self) -> None:
        """Scenario: Chemical classes with their parents."""
        root = page(self.client.get(NEW_SUBSTANCE))
        self.assertEqual(root.find_all("input", name="chemical_classes"), [])
        select = root.find("select", name="chemical_classes")
        self.assertIsNotNone(select)
        self.assertIn("multiple", select.attrs)
        options = [(o.get("value"), o.text()) for o in select.find_all("option")
                   if o.get("value")]
        self.assertEqual(options, [
            (str(self.carbonyl.pk), "Carbonylverbindungen"),
            (str(self.derivatives.pk),
             "Carbonylverbindungen › Carbonsäurederivate"),
            (str(self.esters.pk),
             "Carbonylverbindungen › Carbonsäurederivate › Ester"),
            (str(self.acids.pk), "Carbonylverbindungen › Carbonsäuren"),
            (str(self.ketones.pk), "Carbonylverbindungen › Ketone"),
            (str(self.aryl_ketones.pk),
             "Carbonylverbindungen › Ketone › Arylketone"),
        ])
        self.assertEqual([o for o in select.find_all("option")
                          if "selected" in o.attrs], [])

        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        en_root = page(self.client.get(NEW_SUBSTANCE))
        en_options = {o.get("value"): o.text()
                      for o in _non_empty_options(en_root, "chemical_classes")}
        self.assertEqual(
            en_options[str(self.esters.pk)],
            "Carbonyl compounds › Carboxylic acid derivatives › Esters")

    def test_empty_or_forged_classes_refused(self) -> None:
        before = Substance.objects.count()
        root = page(self.client.get(NEW_SUBSTANCE))
        for classes in ([], ["999999"]):
            with self.subTest(classes=classes):
                response = self.client.post(
                    NEW_SUBSTANCE,
                    substance_data(root, chemical_classes=classes))
                self.assertEqual(response.status_code, 200)
                self.assertIn("chemical_classes",
                              context_form(response).errors)
        self.assertEqual(Substance.objects.count(), before)

    def test_edit_form_preselects_substances_classes(self) -> None:
        root = page(self.client.get(
            substance_url(self.existing.pk, "edit")))
        select = root.find("select", name="chemical_classes")
        self.assertIsNotNone(select)
        chosen = {o.get("value") for o in select.find_all("option")
                  if "selected" in o.attrs}
        self.assertEqual(chosen, {str(self.carbonyl.pk), str(self.esters.pk)})


class AmountFieldsTests(FormCase):
    """Input modes, decimal separators, amount+unit groups and fixed units."""

    def setUp(self) -> None:
        super().setUp()
        build_registry()
        self.stocked_item = self.item("CH-0012", size="10")
        self.made = self.batch("CH-0012", number="KL0412")
        self.source_vessel = self.vessel("CH-0012", "g", "2")
        self.order = make_order(self.kl, self.cinnamic, stages=1,
                                started=TODAY)

    def test_input_modes_on_decimal_and_count_fields(self) -> None:
        """Scenario: Input modes."""
        decimal_forms = (
            (NEW_ITEM, ("size",)),
            (item_url(self.stocked_item, "fill"), ("amount",)),
            (NEW_BATCH, ("amount",)),
            (batch_url(self.made, "edit"), ("yield_amount",)),
            (batch_url(self.made, "vessels/new"), ("amount",)),
            (vessel_url(self.source_vessel, "withdraw"), ("amount",)),
            (vessel_url(self.source_vessel, "transfer"), ("amount",)),
            (vessel_url(self.source_vessel, "correct"), ("amount",)),
            (NEW_SUBSTANCE, ("mw",)),
            (substance_url(self.cinnamic.pk, "edit"), ("mw",)),
        )
        for url, fields in decimal_forms:
            root = page(self.client.get(url))
            for name in fields:
                with self.subTest(url=url, field=name, mode="decimal"):
                    control = root.find("input", name=name)
                    self.assertIsNotNone(control)
                    self.assertEqual(control.get("inputmode"), "decimal")

        numeric_forms = (
            (NEW_ITEM, ("quantity",)),
            (item_url(self.stocked_item, "fill"), ("count",)),
            (item_url(self.stocked_item, "correct"), ("count",)),
            (item_url(self.stocked_item, "consumption"), ("count",)),
            (HISTORICAL_NOTE, ("count_0",)),
            (NEW_OPEN, ("count_0",)),
        )
        for url, fields in numeric_forms:
            root = page(self.client.get(url))
            for name in fields:
                with self.subTest(url=url, field=name, mode="numeric"):
                    control = root.find("input", name=name)
                    self.assertIsNotNone(control)
                    self.assertEqual(control.get("inputmode"), "numeric")

    def test_procedure_decimal_fields_use_decimal_input_mode(self) -> None:
        """Requirement: Procedure forms (working time and reagent amounts
        follow Amount fields)."""
        from vocabulary.models import ReactionType
        from .collection_support import make_procedure
        ReactionType.objects.get_or_create(label="Acylation")
        procedure = make_procedure("OSDB-0001")
        for url, field_name in (
                (f"/procedures/{procedure.key}/revisions/1/details/",
                 "working_time"),
                (f"/procedures/{procedure.key}/revisions/1/reagents/",
                 "amount_0")):
            with self.subTest(url=url, field=field_name):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200, url)
                control = page(response).find("input", name=field_name)
                self.assertIsNotNone(control)
                self.assertEqual(control.get("inputmode"), "decimal")

    def test_decimal_separator_follows_interface_language(self) -> None:
        for language, size, expected in (
                ("de", "2,5", Decimal("2.5")),
                ("de", "3.5", Decimal("3.5")),
                ("en", "4.5", Decimal("4.5"))):
            self.enterContext(override_settings(ORGSYNDB_LANGUAGE=language))
            with self.subTest(language=language, size=size):
                done = self.client.post(NEW_ITEM, item_data(size=size))
                self.assertEqual(done.status_code, 302)
                created = Item.objects.order_by("-pk").first()
                self.assertEqual(created.size, expected)

    def assert_unit_group(self, url: str, amount_name: str,
                          unit_name: str) -> None:
        root = page(self.client.get(url))
        form = root.find("main").find("form")
        amounts = form.find_all(CONTROLS, name=amount_name)
        units = form.find_all(CONTROLS, name=unit_name)
        self.assertEqual(len(amounts), 1)
        self.assertEqual(len(units), 1)
        amount_ctrl, unit_ctrl = amounts[0], units[0]
        group = _smallest_shared_ancestor(amount_ctrl, unit_ctrl)
        self.assertIsNot(group, form, "amount and unit are not in one group")
        self.assertEqual(_visible_controls(group), [amount_ctrl, unit_ctrl])
        nodes = list(group.walk())
        self.assertLess(nodes.index(amount_ctrl), nodes.index(unit_ctrl))
        self.assertIsNotNone(
            group.find("label", attrs={"for": amount_ctrl.get("id")}))
        self.assertIsNotNone(
            group.find("label", attrs={"for": unit_ctrl.get("id")}))

    def test_amount_and_unit_show_as_one_group(self) -> None:
        """Scenario: Unit beside the amount (amount+unit pairs)."""
        pairs = (
            (NEW_ITEM, "size", "unit"),
            (NEW_BATCH, "amount", "unit"),
            (batch_url(self.made, "vessels/new"), "amount", "unit"),
            (batch_url(self.made, "edit"), "yield_amount", "yield_unit"),
        )
        for url, amount_name, unit_name in pairs:
            with self.subTest(url=url):
                self.assert_unit_group(url, amount_name, unit_name)

    def test_unit_group_shows_field_errors_inside_the_group(self) -> None:
        for payload, bad in (
                (batch_data(amount="5", unit=""), "unit"),
                (batch_data(amount="-1", unit="mg"), "amount")):
            with self.subTest(bad=bad):
                response = self.client.post(NEW_BATCH, payload)
                self.assertEqual(response.status_code, 200)
                root = page(response)
                form = root.find("main").find("form")
                amount_ctrl = form.find(CONTROLS, name="amount")
                unit_ctrl = form.find(CONTROLS, name="unit")
                group = _smallest_shared_ancestor(amount_ctrl, unit_ctrl)
                self.assertIsNot(group, form)
                errors = group.find_all("ul", cls="errorlist")
                self.assertTrue(errors)
                target = form.find(CONTROLS, name=bad)
                summary = form.find("div", cls="lab-error-summary")
                self.assertIsNotNone(
                    summary.find("a", href="#" + target.get("id")))

    def test_fixed_unit_shown_beside_amount_field(self) -> None:
        """Scenario: Unit beside the amount (fixed units)."""
        for unit, label in (("g", "g"), ("umol", f"{MICRO}mol")):
            vessel = self.source_vessel if unit == "g" else make_vessel(
                self.kl, substance=self.cinnamic, unit=unit, amount="5")
            for action in ("withdraw", "transfer", "correct"):
                with self.subTest(unit=unit, action=action):
                    root = page(self.client.get(vessel_url(vessel, action)))
                    box = _field_box(root, "amount")
                    amount_ctrl = box.find("input", name="amount")
                    nodes = list(box.walk())
                    after = nodes[nodes.index(amount_ctrl) + 1:]
                    texts = [n.text() for n in after]
                    self.assertIn(label, texts)


class OptionalRecordChoicePostTests(StageCase):
    """Posting forms with an empty value for an optional record choice
    still saves as before."""

    def test_new_order_with_empty_optional_choices_saves(self) -> None:
        cinnamic = Substance.objects.get(name="(E)-Cinnamic acid")
        done = self.create(substance=str(cinnamic.pk), assignee="",
                           sequence="")
        order = self.only_order()
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        self.assertIsNone(order.assignee)
        self.assertIsNone(order.sequence)

    def test_edit_order_with_empty_optional_choices_clears_them(self) -> None:
        order = self.follow(assignee=str(self.ae.pk))
        self.assertEqual(order.assignee, self.ae)
        self.assertIsNotNone(order.sequence)
        done = self.change(order, assignee="", sequence="")
        self.assertRedirects(done, order_url(order),
                             fetch_redirect_response=False)
        saved = fresh(order)
        self.assertIsNone(saved.assignee)
        self.assertIsNone(saved.sequence)

    def test_new_term_with_empty_parent_saves(self) -> None:
        done = self.client.post(term_url("chemical-classes", "new"), {
            "label": "Fresh", "label_de": "Frisch", "parent": "",
        })
        self.assertRedirects(done, term_url("chemical-classes"),
                             fetch_redirect_response=False)
        self.assertIsNone(ChemicalClass.objects.get(label="Fresh").parent)

    def test_edit_term_with_empty_parent_clears_parent(self) -> None:
        acids = ChemicalClass.objects.get(label="Carboxylic acids")
        self.assertIsNotNone(acids.parent)
        done = self.client.post(
            term_url("chemical-classes", acids, "edit"), {
                "label": "Carboxylic acids", "label_de": "Carbonsäuren",
                "parent": "",
            })
        self.assertRedirects(done, term_url("chemical-classes"),
                             fetch_redirect_response=False)
        self.assertIsNone(ChemicalClass.objects.get(pk=acids.pk).parent)

    def test_new_item_with_empty_batch_saves_unknown_share(self) -> None:
        make_article(Substance.objects.get(name="(E)-Cinnamic acid"),
                     "CH-0012")
        done = self.client.post(NEW_ITEM, item_data(size="25", batch=""))
        item = Item.objects.order_by("-pk").first()
        self.assertRedirects(done, item_url(item),
                             fetch_redirect_response=False)
        self.assertEqual(shares(item), {None: 12})

    def test_item_correction_with_empty_batch_corrects_unknown_share(
            self) -> None:
        item = make_item(self.kl, "CH-0012", size="10", quantity=5)
        done = self.client.post(item_url(item, "correct"), {
            "count": "2", "batch": "", "date": TODAY.isoformat(),
            "note": "gezählt",
        })
        self.assertRedirects(done, item_url(item),
                             fetch_redirect_response=False)
        self.assertEqual(shares(item), {None: 2})

    def test_vessel_transfer_with_empty_target_creates_new_vessel(
            self) -> None:
        shelf = make_place("Shelf 2", label_de="Regal 2")
        vessel = make_vessel(self.kl, article="CH-0012", unit="g",
                             amount="2", flask=True)
        done = self.client.post(vessel_url(vessel, "transfer"), {
            "amount": "0.5", "target": "", "location": str(shelf.pk),
            "date": TODAY.isoformat(), "note": "",
        })
        self.assertRedirects(done, vessel_url(vessel),
                             fetch_redirect_response=False)
        self.assertEqual(fresh(vessel).amount, Decimal("1500"))
        created = vessel.batch.vessels.get(flask=False)
        self.assertEqual((created.location, created.amount),
                         (shelf, Decimal("500")))
