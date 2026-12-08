"""Tests of the registry's forms (lab-registry: Registry forms)."""

import json
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

from registry.models import Substance, SubstanceClass
from vocabulary.models import ChemicalClass, Group

from django.test import override_settings

from . import (context_form, demo_substance, demo_term, field_value,
               make_substance, page, sent_messages)
from .demo_support import SeededCase
from .inventory_support import NEW_ARTICLE
from .registry_support import (NEW_SUBSTANCE, REGISTRY, VOCABULARIES,
                               RegistryCase, choice_value, offered,
                               substance_url, term_url, vocabulary_model)
from .structure_support import (ACETONE, ACETONE_WITH_AN_ALIAS, ALIAS,
                                ETHANOL, ETHANOL_IN_A_COLUMN, LARGE, LATIN_1,
                                NO_ATOM, NOT_A_MOLFILE, crlf, parsed, tag,
                                upload)

TREES = ["chemical-classes", "groups", "projects"]
# The groups and classes of the registry in the order of their pages
# on the German site (by shown label).
GROUP_ORDER_DE = ["Synthesised", "Final products", "Intermediates",
                  "Purchased", "Starting materials", "Reagents"]
GROUP_ORDER_EN = ["Purchased", "Reagents", "Starting materials",
                  "Synthesised", "Final products", "Intermediates"]
CLASS_ORDER = ["Carbonyl compounds", "Carboxylic acids", "Ketones",
               "Aryl ketones"]


class FormCase(RegistryCase):
    """A test case whose client is signed in."""

    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.kl)

    def refused(self, response: Any, field: str | None = None) -> None:
        """The form is shown again with errors."""
        self.assertEqual(response.status_code, 200)
        errors = context_form(response).errors
        self.assertTrue(errors, "the form shows no error")
        if field is not None:
            self.assertIn(field, errors)

    def labels_of(self, root: Any, field: str) -> list[str]:
        """The English labels of the terms a control offers by ID, in
        its order."""
        model = ChemicalClass if field == "chemical_classes" else Group
        every = {str(term.pk): term.label for term in model.objects.all()}
        return [every[e.get("value")] for e in offered(root, field)]


def control_names(form: Any) -> set[str]:
    """The names of the controls of ``form`` that submit a value."""
    return {e.get("name") for e in
            form.find_all(("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in ("submit", "button")
            and e.get("name") != "csrfmiddlewaretoken"}


def substance_data(root: Any, **over: Any) -> dict[str, Any]:
    """The new-substance form's fields for ``Ethyl acetate`` in the
    group ``Reagents`` and the class ``Ketones``, as the page ``root``
    offers them, with ``over`` applied."""
    data = {
        "name": "Ethyl acetate", "name_de": "",
        "short_name": "", "group": choice_value(
            root, "group", Group.objects.get(label="Reagents")),
        "chemical_classes": [choice_value(
            root, "chemical_classes",
            ChemicalClass.objects.get(label="Ketones"))],
        "formula": "", "mw": "", "smiles": "", "cas": "", "note": ""}
    data.update(over)
    return data


class NewSubstanceTests(FormCase):

    def data(self, **over: Any) -> dict[str, Any]:
        return substance_data(self.get(NEW_SUBSTANCE), **over)

    def test_new_substance(self) -> None:
        """Scenario: New substance."""
        done = self.client.post(NEW_SUBSTANCE, self.data(mw="88,11"))
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual(found.mw, Decimal("88.11"))
        self.assertEqual(found.name, "Ethyl acetate")
        self.assertEqual(found.group.label, "Reagents")
        self.assertEqual({t.label for t in found.chemical_classes.all()},
                         {"Ketones"})
        self.assertEqual(found.history.get().history_type, "+")
        self.assertEqual(found.history.get().history_user, self.kl)
        self.assertRedirects(done, substance_url(found),
                             fetch_redirect_response=False)
        self.assertEqual(
            self.client.get(substance_url(found)).status_code, 200)

    def test_next_controls_cancel_and_redirect_only_for_local_paths(
            self) -> None:
        for index, next_path in enumerate(
                (NEW_ARTICLE, "https://example.com/", "//testserver/path")):
            with self.subTest(next_path=next_path):
                name = f"Substance {index}"
                url = NEW_SUBSTANCE + "?" + urlencode({"next": next_path})
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                cancel = page(response).find(cls="lab-buttons").find("a")
                local = next_path == NEW_ARTICLE
                self.assertEqual(cancel.get("href"),
                                 NEW_ARTICLE if local else REGISTRY)
                done = self.client.post(url, self.data(name=name))
                found = Substance.objects.get(name=name)
                self.assertRedirects(
                    done, NEW_ARTICLE if local else substance_url(found),
                    fetch_redirect_response=False)

    def test_subdialog_ids_and_saved_choice(self) -> None:
        for target, field_id in (("div#lab-dialog-body", "id_name"),
                                 ("div#lab-subdialog-body", "id_sub_name")):
            with self.subTest(target=target):
                response = self.client.get(NEW_SUBSTANCE,
                                           HTTP_HX_REQUEST="true",
                                           HTTP_HX_TARGET=target)
                self.assertEqual(response.status_code, 200)
                self.assertIn("hx-target", {
                    name.strip().lower()
                    for name in response["Vary"].split(",")})
                root = page(response)
                self.assertEqual(root.find("input", name="name").get("id"),
                                 field_id)
                self.assertEqual(root.find("form").get("hx-target"),
                                 "#" + target.partition("#")[2])

        done = self.client.post(
            NEW_SUBSTANCE, self.data(name_de="Ethylacetat"),
            HTTP_HX_REQUEST="true", HTTP_HX_TARGET="div#lab-subdialog-body")
        self.assertEqual(done.status_code, 204)
        found = Substance.objects.get(name="Ethyl acetate")
        detail = json.loads(done["HX-Trigger"])["lab-saved"]
        self.assertEqual((detail["key"], detail["label"]),
                         (str(found.pk), f"Ethylacetat · ID {found.pk}"))
        self.assertEqual(sent_messages(done), [])

    def test_every_field_is_saved(self) -> None:
        self.client.post(NEW_SUBSTANCE, self.data(
            name_de="Ethylacetat", short_name="EtOAc", formula="C4H8O2",
            mw="88.11", smiles="CCOC(C)=O", cas="141-78-6", note="Lösung"))
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual(
            (found.name_de, found.short_name, found.formula, found.smiles,
             found.cas, found.note),
            ("Ethylacetat", "EtOAc", "C4H8O2", "CCOC(C)=O", "141-78-6",
             "Lösung"))

    def test_several_classes(self) -> None:
        root = self.get(NEW_SUBSTANCE)
        self.client.post(NEW_SUBSTANCE, substance_data(
            root, chemical_classes=[
                choice_value(root, "chemical_classes",
                             ChemicalClass.objects.get(label=label))
                for label in ("Ketones", "Carboxylic acids")]))
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual({t.label for t in found.chemical_classes.all()},
                         {"Ketones", "Carboxylic acids"})
        self.assertEqual(SubstanceClass.objects.filter(
            substance=found).count(), 2)

    def test_only_the_optional_fields_may_be_empty(self) -> None:
        self.client.post(NEW_SUBSTANCE, self.data())
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertIsNone(found.mw)
        self.assertFalse(found.cas)

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        root = self.get(NEW_SUBSTANCE)
        form = root.find("input", name="name").closest("form")
        names = control_names(form)
        self.assertNotIn("key", names)
        self.assertEqual(names, {
            "name", "name_de", "short_name", "group",
            "chemical_classes", "formula", "mw", "smiles", "molfile",
            "mw_override", "cas", "note"})

    def test_the_groups_come_in_the_order_of_their_page(self) -> None:
        root = self.get(NEW_SUBSTANCE)
        self.assertEqual(self.labels_of(root, "group"), GROUP_ORDER_DE)
        with override_settings(ORGSYNDB_LANGUAGE="en"):
            en_root = self.get(NEW_SUBSTANCE)
            self.assertEqual(self.labels_of(en_root, "group"),
                             GROUP_ORDER_EN)

    def test_the_classes_are_a_multiple_choice_in_the_order_of_their_page(
            self) -> None:
        root = self.get(NEW_SUBSTANCE)
        self.assertEqual(root.find_all("input", name="chemical_classes"), [])
        select = root.find("select", name="chemical_classes")
        self.assertIsNotNone(select)
        self.assertIn("multiple", select.attrs)
        self.assertEqual(self.labels_of(root, "chemical_classes"),
                         CLASS_ORDER)

    def test_the_form_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        root = self.get(NEW_SUBSTANCE)
        self.assertIn("Chemical classes", root.text())

    def test_no_chemical_class(self) -> None:
        """Scenario: No chemical class."""
        before = Substance.objects.count()
        self.refused(self.client.post(
            NEW_SUBSTANCE, self.data(chemical_classes=[])),
            "chemical_classes")
        self.assertEqual(Substance.objects.count(), before)
        self.assertFalse(Substance.objects.filter(
            name="Ethyl acetate").exists())

    def test_the_form_has_no_key_field(self) -> None:
        root = self.get(NEW_SUBSTANCE)
        self.assertIsNone(root.find("input", name="key"))
        self.assertIsNone(root.find("select", name="key"))

    def test_the_name_is_required(self) -> None:
        self.refused(self.client.post(NEW_SUBSTANCE, self.data(name="")),
                     "name")

    def test_the_group_is_required(self) -> None:
        self.refused(self.client.post(NEW_SUBSTANCE, self.data(group="")),
                     "group")

    def test_an_unknown_group_is_refused(self) -> None:
        self.refused(self.client.post(NEW_SUBSTANCE,
                                      self.data(group="no-such-group")),
                     "group")

    def test_a_molar_mass_must_be_a_number_above_zero(self) -> None:
        for mw in ("abc", "0", "-1", "0,0", "1,2345"):
            with self.subTest(mw=mw):
                self.refused(self.client.post(NEW_SUBSTANCE,
                                              self.data(mw=mw)), "mw")
        self.assertFalse(Substance.objects.filter(
            name="Ethyl acetate").exists())

    def test_a_molar_mass_with_a_decimal_comma(self) -> None:
        self.client.post(NEW_SUBSTANCE, self.data(mw="0,001"))
        self.assertEqual(Substance.objects.get(name="Ethyl acetate").mw,
                         Decimal("0.001"))

    def test_cas_number_checked(self) -> None:
        """Scenario: CAS number checked."""
        self.refused(self.client.post(NEW_SUBSTANCE,
                                      self.data(cas="140-10-4")), "cas")
        self.assertFalse(Substance.objects.filter(
            name="Ethyl acetate").exists())

    def test_a_cas_number_of_the_wrong_form(self) -> None:
        for cas in ("1-10-3", "140-1-3", "1401 03", "140-10-33", "x"):
            with self.subTest(cas=cas):
                self.refused(self.client.post(NEW_SUBSTANCE,
                                              self.data(cas=cas)), "cas")

    def test_a_cas_number_that_verifies_is_saved(self) -> None:
        self.client.post(NEW_SUBSTANCE, self.data(cas="141-78-6"))
        self.assertEqual(Substance.objects.get(name="Ethyl acetate").cas,
                         "141-78-6")

    def test_the_names_are_bounded(self) -> None:
        self.refused(self.client.post(NEW_SUBSTANCE,
                                      self.data(name="n" * 201)), "name")
        self.refused(self.client.post(NEW_SUBSTANCE,
                                      self.data(name_de="n" * 201)),
                     "name_de")
        self.refused(self.client.post(NEW_SUBSTANCE,
                                      self.data(short_name="s" * 51)),
                     "short_name")
        self.refused(self.client.post(NEW_SUBSTANCE,
                                      self.data(formula="f" * 101)),
                     "formula")

    def test_a_refused_form_shows_what_was_entered(self) -> None:
        response = self.client.post(NEW_SUBSTANCE, self.data(
            name="Entered", mw="abc"))
        root = page(response)
        self.assertEqual(field_value(root, "name"), "Entered")
        self.assertEqual(field_value(root, "mw"), "abc")


class EditSubstanceTests(FormCase):

    def setUp(self) -> None:
        super().setUp()
        self.before_classes = list(SubstanceClass.history.values_list(
            "history_id", flat=True))

    def url(self, substance: Any = None) -> str:
        return substance_url(
            self.records["cinnamic"] if substance is None else substance,
            "edit")

    def data(self, **over: Any) -> dict[str, Any]:
        root = self.get(self.url())
        data = {
            "name": "(E)-Cinnamic acid",
            "name_de": "(E)-Zimtsäure", "short_name": "ZS",
            "group": choice_value(root, "group",
                                  Group.objects.get(label="Final products")),
            "chemical_classes": [choice_value(
                root, "chemical_classes",
                ChemicalClass.objects.get(label="Carboxylic acids"))],
            "formula": "C9H8O2", "mw": "148,16",
            "smiles": "OC(=O)/C=C/c1ccccc1", "cas": "140-10-3",
            "note": "Notiz"}
        data.update(over)
        return data

    def test_the_form_shows_the_substance(self) -> None:
        root = self.get(self.url())
        self.assertEqual(field_value(root, "name"), "(E)-Cinnamic acid")
        self.assertEqual(field_value(root, "name_de"), "(E)-Zimtsäure")
        self.assertEqual(field_value(root, "short_name"), "ZS")
        self.assertEqual(field_value(root, "formula"), "C9H8O2")
        self.assertEqual(field_value(root, "cas"), "140-10-3")
        self.assertRegex(field_value(root, "mw"), r"^148[,.]16$")
        select = root.find("select", name="chemical_classes")
        self.assertIsNotNone(select)
        chosen = [o.get("value") for o in select.find_all("option")
                  if "selected" in o.attrs]
        self.assertEqual(
            chosen, [str(ChemicalClass.objects.get(
                label="Carboxylic acids").pk)])

    def test_the_form_has_no_key(self) -> None:
        root = self.get(self.url())
        self.assertIsNone(root.find("input", name="key"))
        self.assertIsNone(root.find("select", name="key"))

    def test_id_fixed(self) -> None:
        cinnamic = self.records["cinnamic"]
        other = self.records["acetophenone"]
        done = self.client.post(self.url(), self.data(
            id=str(other.pk), note="Edited here"))
        cinnamic.refresh_from_db()
        other.refresh_from_db()
        self.assertRedirects(done, substance_url(cinnamic),
                             fetch_redirect_response=False)
        self.assertEqual(cinnamic.note, "Edited here")
        self.assertNotEqual(other.note, "Edited here")

    def test_a_change_is_saved_with_its_history(self) -> None:
        cinnamic = self.records["cinnamic"]
        done = self.client.post(self.url(), self.data(
            note="Geändert", mw="148,2"))
        found = Substance.objects.get(pk=cinnamic.pk)
        self.assertEqual((found.note, found.mw),
                         ("Geändert", Decimal("148.2")))
        newest = found.history.order_by("-history_id").first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(newest.note, "Geändert")
        self.assertRedirects(done, substance_url(found),
                             fetch_redirect_response=False)

    def test_the_classes_are_replaced(self) -> None:
        cinnamic = self.records["cinnamic"]
        root = self.get(self.url())
        self.client.post(self.url(), self.data(chemical_classes=[
            choice_value(root, "chemical_classes",
                         ChemicalClass.objects.get(label=label))
            for label in ("Ketones", "Aryl ketones")]))
        found = Substance.objects.get(pk=cinnamic.pk)
        self.assertEqual({t.label for t in found.chemical_classes.all()},
                         {"Ketones", "Aryl ketones"})

    def test_a_change_of_classes_is_in_the_history(self) -> None:
        cinnamic = self.records["cinnamic"]
        root = self.get(self.url())
        self.client.post(self.url(), self.data(chemical_classes=[
            choice_value(root, "chemical_classes",
                         ChemicalClass.objects.get(label="Ketones"))]))
        records = SubstanceClass.history.filter(substance=cinnamic)
        changes = {(r.history_type, r.chemical_class.label, r.history_user)
                   for r in records.exclude(
                       history_id__in=self.before_classes)}
        self.assertEqual(changes, {("+", "Ketones", self.kl),
                                   ("-", "Carboxylic acids", self.kl)})

    def test_a_substance_keeps_its_classes_without_a_change(self) -> None:
        cinnamic = self.records["cinnamic"]
        self.client.post(self.url(), self.data())
        found = Substance.objects.get(pk=cinnamic.pk)
        self.assertEqual({t.label for t in found.chemical_classes.all()},
                         {"Carboxylic acids"})
        self.assertEqual(SubstanceClass.objects.filter(
            substance=found).count(), 1)

    def test_no_chemical_class(self) -> None:
        cinnamic = self.records["cinnamic"]
        self.refused(self.client.post(
            self.url(), self.data(chemical_classes=[])),
            "chemical_classes")
        self.assertEqual(Substance.objects.get(
            pk=cinnamic.pk).chemical_classes.count(), 1)

    def test_its_own_cas_number_is_no_conflict(self) -> None:
        done = self.client.post(self.url(), self.data(cas="140-10-3"))
        self.assertEqual(done.status_code, 302)

    def test_the_cas_number_may_be_removed(self) -> None:
        cinnamic = self.records["cinnamic"]
        self.client.post(self.url(), self.data(cas=""))
        self.assertFalse(Substance.objects.get(pk=cinnamic.pk).cas)

    def test_a_molar_mass_of_zero_is_refused(self) -> None:
        cinnamic = self.records["cinnamic"]
        self.refused(self.client.post(self.url(), self.data(mw="0")), "mw")
        self.assertEqual(Substance.objects.get(pk=cinnamic.pk).mw,
                         Decimal("148.16"))

    def test_the_name_is_required(self) -> None:
        self.refused(self.client.post(self.url(), self.data(name="")),
                     "name")

    def test_an_unknown_or_non_numeric_substance_answers_404(self) -> None:
        for bad in (0, 999999, "nope"):
            with self.subTest(bad=bad):
                self.assertEqual(
                    self.client.get(self.url(bad)).status_code, 404)
                self.assertEqual(
                    self.client.post(self.url(bad), {}).status_code, 404)


def confirm_box(root: Any, *labels: str) -> tuple[str, str]:
    """The ``(name, value)`` pair of the confirmation checkbox whose label
    names one of ``labels``."""
    for box in (root.find("main") or root).find_all("input"):
        if box.get("type") != "checkbox":
            continue
        box_id = box.get("id")
        label = (root.find("label", attrs={"for": box_id})
                 if box_id else None) or box.closest("label")
        if label is not None and any(text in label.text() for text in labels):
            return box.get("name"), box.get("value") or "on"
    raise AssertionError(f"no checkbox labelled {labels!r}")


def has_confirm_box(root: Any, *labels: str) -> bool:
    """Whether a confirmation checkbox labelled with ``labels`` exists."""
    try:
        confirm_box(root, *labels)
    except AssertionError:
        return False
    return True


class DuplicateWarningTests(FormCase):
    """Requirement: Registry forms (the duplicate-warning step)."""

    def data(self, **over: Any) -> dict[str, Any]:
        return substance_data(self.get(NEW_SUBSTANCE), **over)

    def edit_data(self, substance: Substance, **over: Any) -> dict[str, Any]:
        url = substance_url(substance, "edit")
        return {**filled(self.get(url)), **over}

    def test_no_confirmation_box_before_a_warning(self) -> None:
        root = self.get(NEW_SUBSTANCE)
        self.assertFalse(has_confirm_box(
            root, "Trotzdem speichern", "Save anyway"))
        self.assertNotIn("Mögliche Dublette", root.text())

    def test_new_substance_warns_on_matching_name_until_confirmed(
            self) -> None:
        cinnamic = self.records["cinnamic"]
        acetophenone = self.records["acetophenone"]
        for label, payload, match, shown in (
                ("name", {"name": "acetopheNONE "},
                 acetophenone, f"Acetophenone · ID {acetophenone.pk}"),
                ("name_de",
                 {"name": "Other", "name_de": " (e)-zimtsäure "},
                 cinnamic, f"(E)-Zimtsäure · ID {cinnamic.pk}")):
            with self.subTest(field=label):
                before = Substance.objects.count()
                warn = self.client.post(
                    NEW_SUBSTANCE, self.data(**payload))
                self.assertEqual(warn.status_code, 200)
                self.assertEqual(Substance.objects.count(), before)
                root = page(warn)
                text = root.text()
                self.assertIn("Mögliche Dublette", text)
                link = next(
                    (a for a in root.find("main").find_all("a")
                     if a.get("href") == substance_url(match)), None)
                self.assertIsNotNone(link)
                self.assertEqual(link.text(), shown)
                self.assertEqual(link.closest("li").text(),
                                 f"{shown} (Name)")
                box_name, box_value = confirm_box(root, "Trotzdem speichern")
                done = self.client.post(
                    NEW_SUBSTANCE,
                    self.data(**payload, **{box_name: box_value}))
                self.assertEqual(done.status_code, 302)
                self.assertEqual(Substance.objects.count(), before + 1)

    def test_new_substance_warns_on_shared_cas_and_saves_both(self) -> None:
        cinnamic = self.records["cinnamic"]
        before = Substance.objects.count()
        warn = self.client.post(NEW_SUBSTANCE, self.data(cas="140-10-3"))
        self.assertEqual(warn.status_code, 200)
        self.assertEqual(Substance.objects.count(), before)
        root = page(warn)
        text = root.text()
        self.assertIn("Mögliche Dublette", text)
        self.assertIn("CAS-Nummer", text)
        self.assertIn(f"(E)-Zimtsäure · ID {cinnamic.pk}", text)
        box_name, box_value = confirm_box(root, "Trotzdem speichern")
        done = self.client.post(
            NEW_SUBSTANCE,
            self.data(cas="140-10-3", **{box_name: box_value}))
        saved = Substance.objects.get(name="Ethyl acetate")
        self.assertRedirects(done, substance_url(saved),
                             fetch_redirect_response=False)
        self.assertEqual(saved.cas, "140-10-3")
        self.assertEqual(Substance.objects.filter(cas="140-10-3").count(), 2)

    def test_new_substance_warns_on_typed_and_derived_formula(self) -> None:
        cinnamic = self.records["cinnamic"]
        warn = self.client.post(NEW_SUBSTANCE, self.data(formula="C9H8O2"))
        self.assertEqual(warn.status_code, 200)
        root = page(warn)
        self.assertIn("Mögliche Dublette", root.text())
        self.assertIn("Summenformel", root.text())
        self.assertIn(f"(E)-Zimtsäure · ID {cinnamic.pk}", root.text())

        other = make_substance("Ethanol match", formula="C2H6O")
        warn_file = self.client.post(
            NEW_SUBSTANCE, self.data(molfile=upload(ETHANOL)))
        self.assertEqual(warn_file.status_code, 200)
        file_root = page(warn_file)
        self.assertIn("Summenformel", file_root.text())
        self.assertIn(f"Ethanol match · ID {other.pk}", file_root.text())
        box_name, box_value = confirm_box(file_root, "Trotzdem speichern")
        done = self.client.post(
            NEW_SUBSTANCE,
            self.data(molfile=upload(ETHANOL), **{box_name: box_value}))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            Substance.objects.get(name="Ethyl acetate").formula, "C2H6O")

    def test_structure_kept_through_the_warning(self) -> None:
        """Scenario: Structure kept through the warning."""
        make_substance("Ethanol match", formula="C2H6O")
        warn = self.client.post(
            NEW_SUBSTANCE, self.data(molfile=upload(ETHANOL)))
        self.assertEqual(warn.status_code, 200)
        self.assertFalse(Substance.objects.filter(
            name="Ethyl acetate").exists())
        root = page(warn)
        box_name, box_value = confirm_box(root, "Trotzdem speichern")
        hidden = {box.get("name"): box.get("value") or ""
                  for box in root.find_all("input")
                  if box.get("type") == "hidden" and box.get("name")
                  and box.get("name") != "csrfmiddlewaretoken"}
        retry = {**filled(root), **hidden}
        done = self.client.post(NEW_SUBSTANCE,
                                {**retry, box_name: box_value})
        self.assertEqual(done.status_code, 302)
        saved = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual(saved.formula, "C2H6O")
        self.assertEqual(saved.molfile, ETHANOL.replace("\r\n", "\n"))

    def test_empty_cas_and_empty_formula_match_nothing(self) -> None:
        done = self.client.post(
            NEW_SUBSTANCE, self.data(name="Diethyl ether", cas="", formula=""))
        self.assertEqual(done.status_code, 302)
        self.assertTrue(
            Substance.objects.filter(name="Diethyl ether").exists())

    def test_edit_with_existing_duplicate_saves_without_warning(self) -> None:
        ketones = demo_term(ChemicalClass, "Ketones")
        first = make_substance("First dup", classes=[ketones], cas="64-17-5")
        make_substance("Second dup", cas="64-17-5")
        url = substance_url(first, "edit")
        done = self.client.post(url, self.edit_data(first, note="Updated"))
        self.assertRedirects(done, substance_url(first),
                             fetch_redirect_response=False)
        first.refresh_from_db()
        self.assertEqual(first.note, "Updated")

    def test_edit_warns_only_for_newly_matched_fields(self) -> None:
        ketones = demo_term(ChemicalClass, "Ketones")
        first = make_substance("First dup", classes=[ketones], cas="64-17-5")
        second = make_substance("Second dup", cas="64-17-5")
        ethanol = make_substance("Ethanol", classes=[ketones])
        url = substance_url(first, "edit")
        warn = self.client.post(url, self.edit_data(first, name="ethanol"))
        self.assertEqual(warn.status_code, 200)
        text = page(warn).text()
        self.assertIn("Mögliche Dublette", text)
        self.assertIn(f"Ethanol · ID {ethanol.pk}", text)
        self.assertIn("Name", text)
        self.assertNotIn(f"Second dup · ID {second.pk}", text)
        self.assertNotIn("(CAS-Nummer)", text)
        first.refresh_from_db()
        self.assertEqual(first.name, "First dup")

        own_done = self.client.post(
            substance_url(ethanol, "edit"),
            self.edit_data(ethanol, name="ETHANOL"))
        self.assertRedirects(own_done, substance_url(ethanol),
                             fetch_redirect_response=False)

    def test_edit_structure_warns_only_when_formula_changes(self) -> None:
        ketones = demo_term(ChemicalClass, "Ketones")
        target = make_substance(
            "Drawn ethanol", classes=[ketones], molfile=ETHANOL,
            formula="C2H6O")
        make_substance("Other C2H6O", formula="C2H6O")
        other_c3 = make_substance("Other C3H6O", formula="C3H6O")
        url = substance_url(target, "edit")
        same = self.client.post(
            url, self.edit_data(target, molfile=upload(ETHANOL_IN_A_COLUMN)))
        self.assertRedirects(same, substance_url(target),
                             fetch_redirect_response=False)

        changed = self.client.post(
            url, self.edit_data(target, molfile=upload(ACETONE)))
        self.assertEqual(changed.status_code, 200)
        text = page(changed).text()
        self.assertIn("Mögliche Dublette", text)
        self.assertIn("Summenformel", text)
        self.assertIn(f"Other C3H6O · ID {other_c3.pk}", text)
        target.refresh_from_db()
        self.assertEqual(target.formula, "C2H6O")

    def test_duplicate_warning_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        cinnamic = self.records["cinnamic"]
        warn = self.client.post(
            NEW_SUBSTANCE, self.data(cas="140-10-3", formula="C9H8O2"))
        self.assertEqual(warn.status_code, 200)
        root = page(warn)
        text = root.text()
        self.assertIn("Possible duplicate", text)
        self.assertIn("CAS number", text)
        self.assertIn("Formula", text)
        self.assertIn(f"(E)-Cinnamic acid · ID {cinnamic.pk}", text)
        confirm_box(root, "Save anyway")

    def test_subdialog_duplicate_warning_renders_and_confirms(self) -> None:
        cinnamic = self.records["cinnamic"]
        headers = {"HTTP_HX_REQUEST": "true",
                   "HTTP_HX_TARGET": "div#lab-subdialog-body"}
        warn = self.client.post(
            NEW_SUBSTANCE, self.data(cas="140-10-3"), **headers)
        self.assertEqual(warn.status_code, 200)
        root = page(warn)
        self.assertEqual(root.find("form").get("hx-target"),
                         "#lab-subdialog-body")
        self.assertIn("Mögliche Dublette", root.text())
        self.assertIn(f"(E)-Zimtsäure · ID {cinnamic.pk}", root.text())
        box_name, box_value = confirm_box(root, "Trotzdem speichern")
        box = root.find("input", name=box_name)
        self.assertTrue(box.get("id", "").startswith("id_sub_"))

        done = self.client.post(
            NEW_SUBSTANCE,
            self.data(cas="140-10-3", **{box_name: box_value}),
            **headers)
        self.assertEqual(done.status_code, 204)
        found = Substance.objects.get(name="Ethyl acetate")
        detail = json.loads(done["HX-Trigger"])["lab-saved"]
        self.assertEqual((detail["key"], detail["label"]),
                         (str(found.pk), f"Ethyl acetate · ID {found.pk}"))


class DemoDuplicateWarningTests(SeededCase):
    """Scenario: Duplicate warning on the demo data set."""

    def test_duplicate_warning_and_confirmation_on_demo_cas(self) -> None:
        self.client.force_login(self.account("klehmann"))
        cinnamic = demo_substance("(E)-Cinnamic acid")
        before = Substance.objects.count()
        root = self.get(NEW_SUBSTANCE)
        payload = substance_data(
            root, name="Cinnamic duplicate", cas="140-10-3")
        warn = self.client.post(NEW_SUBSTANCE, payload)
        self.assertEqual(warn.status_code, 200)
        self.assertEqual(Substance.objects.count(), before)
        warn_root = page(warn)
        self.assertIn("Mögliche Dublette", warn_root.text())
        self.assertIn(f"(E)-Zimtsäure · ID {cinnamic.pk}", warn_root.text())
        box_name, box_value = confirm_box(warn_root, "Trotzdem speichern")
        done = self.client.post(
            NEW_SUBSTANCE, {**payload, box_name: box_value})
        saved = Substance.objects.get(name="Cinnamic duplicate")
        self.assertRedirects(done, substance_url(saved),
                             fetch_redirect_response=False)



class TermFormTests(FormCase):

    def new(self, vocabulary: str) -> str:
        return term_url(vocabulary, "new")

    def edit(self, vocabulary: str, term: Any) -> str:
        return term_url(vocabulary, term, "edit")

    def data(self, vocabulary: str, **over: Any) -> dict[str, Any]:
        data = {"label": "Fresh", "label_de": "Frisch"}
        if vocabulary in TREES:
            data["parent"] = ""
        data.update(over)
        return data

    def test_a_new_term(self) -> None:
        for vocabulary in VOCABULARIES:
            with self.subTest(vocabulary=vocabulary):
                done = self.client.post(self.new(vocabulary),
                                        self.data(vocabulary))
                found = vocabulary_model(vocabulary).objects.get(
                    label="Fresh")
                self.assertEqual((found.label, found.label_de),
                                 ("Fresh", "Frisch"))
                self.assertEqual(found.history.get().history_type, "+")
                self.assertEqual(found.history.get().history_user,
                                 self.kl)
                self.assertRedirects(done, term_url(vocabulary),
                                     fetch_redirect_response=False)

    def test_a_new_term_under_a_parent(self) -> None:
        root = self.get(self.new("groups"))
        parent = Group.objects.get(label="Reagents")
        self.client.post(self.new("groups"), self.data(
            "groups", parent=choice_value(root, "parent", parent)))
        self.assertEqual(Group.objects.get(label="Fresh").parent, parent)

    def test_the_form_holds_the_fields_of_the_spec(self) -> None:
        for vocabulary in VOCABULARIES:
            with self.subTest(vocabulary=vocabulary):
                root = self.get(self.new(vocabulary))
                form = root.find("input", name="label").closest("form")
                names = control_names(form)
                self.assertNotIn("key", names)
                self.assertEqual(
                    names, {"label", "label_de"}
                    | ({"parent"} if vocabulary in TREES else set()))

    def test_a_term_is_filed_under_a_term_of_its_vocabulary(self) -> None:
        root = self.get(self.new("groups"))
        self.assertEqual(self.labels_of(root, "parent"), GROUP_ORDER_DE)

    def test_subdialog_ids_and_lab_saved_carry_the_id(self) -> None:
        from inventory.models import StoragePlace, Supplier
        parent = StoragePlace.objects.create(
            label="Cabinet", label_de="Schrank")
        sub_page = self.client.get(
            self.new("storage-places"),
            HTTP_HX_REQUEST="true", HTTP_HX_TARGET="div#lab-subdialog-body")
        self.assertEqual(sub_page.status_code, 200)
        self.assertIn("hx-target", sub_page.get("Vary", "").lower())
        self.assertIsNotNone(page(sub_page).find("input", id="id_sub_label"))
        tree_done = self.client.post(
            self.new("storage-places"),
            {"label": "Shelf 1", "label_de": "Fach 1",
             "parent": str(parent.pk)},
            HTTP_HX_REQUEST="true", HTTP_HX_TARGET="div#lab-subdialog-body")
        self.assertEqual(tree_done.status_code, 204)
        self.assertEqual(sent_messages(tree_done), [])
        shelf = StoragePlace.objects.get(label="Shelf 1", parent=parent)
        saved = json.loads(tree_done["HX-Trigger"])["lab-saved"]
        self.assertEqual(
            (saved["key"], saved["label"]),
            (str(shelf.pk), "Schrank \u203a Fach 1"))

        flat_done = self.client.post(
            self.new("suppliers"),
            {"label": "Sigma-Aldrich", "label_de": "Sigma-Aldrich DE"},
            HTTP_HX_REQUEST="true", HTTP_HX_TARGET="div#lab-subdialog-body")
        self.assertEqual(flat_done.status_code, 204)
        self.assertEqual(sent_messages(flat_done), [])
        supplier = Supplier.objects.get(label="Sigma-Aldrich")
        saved = json.loads(flat_done["HX-Trigger"])["lab-saved"]
        self.assertEqual((saved["key"], saved["label"]),
                         (str(supplier.pk), "Sigma-Aldrich DE"))

    def test_duplicate_among_siblings_is_refused_on_new_form(self) -> None:
        """Scenario: Duplicate among siblings."""
        from inventory.models import StoragePlace
        cabinet = StoragePlace.objects.create(label="Schrank 1")
        fridge = StoragePlace.objects.create(label="Kühlschrank")
        StoragePlace.objects.create(label="Fach 1", parent=cabinet)
        self.refused(self.client.post(self.new("storage-places"), {
            "label": " fach 1 ", "label_de": "",
            "parent": str(cabinet.pk)}), "label")
        self.assertEqual(
            StoragePlace.objects.filter(parent=cabinet).count(), 1)
        ok = self.client.post(self.new("storage-places"), {
            "label": "Fach 1", "label_de": "", "parent": str(fridge.pk)})
        self.assertEqual(ok.status_code, 302)
        self.assertEqual(
            StoragePlace.objects.filter(parent=fridge).count(), 1)

    def test_duplicate_german_label_is_refused_on_new_form(self) -> None:
        """Scenario: Duplicate German label."""
        from inventory.models import Recipient
        Recipient.objects.create(label="Weber group", label_de="AK Weber")
        for blank_de in ("", "   "):
            self.refused(self.client.post(self.new("recipients"), {
                "label": "AK Weber", "label_de": blank_de}), "label")
        self.refused(self.client.post(self.new("recipients"), {
            "label": "Weber lab", "label_de": " ak weber "}), "label_de")
        self.assertEqual(Recipient.objects.count(), 1)

    def test_duplicate_is_refused_on_edit(self) -> None:
        """Scenario: Duplicate on edit."""
        from vocabulary.models import ReactionType
        oxidation = ReactionType.objects.create(label="Oxidation")
        reduction = ReactionType.objects.create(label="Reduction")
        self.refused(self.client.post(
            self.edit("reaction-types", reduction),
            {"label": "OXIDATION", "label_de": ""}), "label")
        reduction.refresh_from_db()
        self.assertEqual(reduction.label, "Reduction")
        ok = self.client.post(
            self.edit("reaction-types", oxidation),
            {"label": "Oxidation ", "label_de": "Oxidationen"})
        self.assertEqual(ok.status_code, 302)
        oxidation.refresh_from_db()
        self.assertEqual(oxidation.label_de, "Oxidationen")

    def test_the_label_is_required(self) -> None:
        for vocabulary in VOCABULARIES:
            with self.subTest(vocabulary=vocabulary):
                self.refused(self.client.post(
                    self.new(vocabulary), self.data(vocabulary, label="")),
                    "label")

    def test_the_labels_are_bounded(self) -> None:
        self.refused(self.client.post(self.new("groups"), self.data(
            "groups", label="l" * 101)), "label")
        self.refused(self.client.post(self.new("groups"), self.data(
            "groups", label_de="l" * 101)), "label_de")

    def test_the_german_label_may_be_empty(self) -> None:
        self.client.post(self.new("groups"), self.data("groups",
                                                       label_de=""))
        self.assertTrue(Group.objects.filter(label="Fresh").exists())

    def test_edit_updates_term_and_history_without_key(self) -> None:
        for vocabulary in VOCABULARIES:
            model = vocabulary_model(vocabulary)
            term = model.objects.create(label="Old")
            with self.subTest(vocabulary=vocabulary):
                root = self.get(self.edit(vocabulary, term))
                self.assertIsNone(root.find("input", name="key"))
                done = self.client.post(
                    self.edit(vocabulary, term),
                    self.data(vocabulary, label="New"))
                found = model.objects.get(pk=term.pk)
                self.assertEqual(found.label, "New")
                self.assertEqual(
                    found.history.order_by("-history_id").first()
                    .history_type, "~")
                self.assertRedirects(done, term_url(vocabulary),
                                     fetch_redirect_response=False)

    def test_the_edit_form_shows_the_term(self) -> None:
        reagents = Group.objects.get(label="Reagents")
        root = self.get(self.edit("groups", reagents))
        self.assertEqual(field_value(root, "label"), "Reagents")
        self.assertEqual(field_value(root, "label_de"), "Reagenzien")

    def test_the_parent_choice_leaves_out_the_term_and_its_descendants(
            self) -> None:
        purchased = Group.objects.get(label="Purchased")
        reagents = Group.objects.get(label="Reagents")
        root = self.get(self.edit("groups", purchased))
        self.assertEqual(self.labels_of(root, "parent"),
                         ["Synthesised", "Final products", "Intermediates"])
        root = self.get(self.edit("groups", reagents))
        self.assertEqual(
            self.labels_of(root, "parent"),
            ["Synthesised", "Final products", "Intermediates",
             "Purchased", "Starting materials"])

    def test_the_parent_may_be_none(self) -> None:
        reagents = Group.objects.get(label="Reagents")
        self.client.post(self.edit("groups", reagents), self.data(
            "groups", label="Reagents", parent=""))
        self.assertIsNone(Group.objects.get(pk=reagents.pk).parent)

    def test_no_loop(self) -> None:
        """Scenario: No loop."""
        purchased = Group.objects.get(label="Purchased")
        child = Group.objects.get(label="Starting materials")
        self.assertEqual(child.parent, purchased)
        self.refused(self.client.post(
            self.edit("groups", purchased),
            self.data("groups", label="Purchased", parent=str(child.pk))),
            "parent")
        self.assertIsNone(Group.objects.get(pk=purchased.pk).parent)

    def test_a_term_is_not_its_own_parent(self) -> None:
        own = Group.objects.get(label="Reagents")
        self.refused(self.client.post(
            self.edit("groups", own),
            self.data("groups", label="Reagents", parent=str(own.pk))),
            "parent")
        self.assertEqual(Group.objects.get(pk=own.pk).parent.label,
                         "Purchased")

    def test_no_loop_through_a_grandchild(self) -> None:
        purchased = Group.objects.get(label="Purchased")
        reagents = Group.objects.get(label="Reagents")
        deep = Group.objects.create(label="Deep", parent=reagents)
        self.refused(self.client.post(
            self.edit("groups", purchased),
            self.data("groups", label="Purchased", parent=str(deep.pk))),
            "parent")
        self.assertIsNone(Group.objects.get(pk=purchased.pk).parent)

    def test_unknown_terms_and_vocabularies_answer_404(self) -> None:
        from vocabulary.models import Project
        from vocabulary.models import Group
        absent = max(Group.objects.values_list("pk", flat=True),
                     default=0) + 1000
        project = Project.objects.create(pk=absent, label="Teaching")
        for path in (self.edit("groups", "nope"),
                     self.edit("projects", "teaching"),
                     self.edit("groups", "999999"),
                     self.edit("groups", project.pk),
                     self.new("nope"),
                     self.edit("nope", "1")):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)
                self.assertEqual(self.client.post(path, {}).status_code,
                                 404)


class SignInTests(RegistryCase):

    def paths(self) -> dict[str, dict[str, Any]]:
        cinnamic = self.records["cinnamic"]
        reagents = Group.objects.get(label="Reagents")
        paths: dict[str, dict[str, Any]] = {
            NEW_SUBSTANCE: {"name": "Ethyl"},
            substance_url(cinnamic, "edit"): {"name": "X"}}
        for vocabulary in VOCABULARIES:
            paths[term_url(vocabulary, "new")] = {"label": "Fresh"}
        paths[term_url("groups", reagents, "edit")] = {"label": "X"}
        return paths

    def test_form_without_sign_in(self) -> None:
        cinnamic = self.records["cinnamic"]
        reagents = Group.objects.get(label="Reagents")
        before = (Substance.objects.count(), Group.objects.count())
        for path, data in self.paths().items():
            login = f"/accounts/login/?next={path}"
            with self.subTest(path=path, method="GET"):
                done = self.client.get(path)
                self.assertEqual(done.status_code, 302)
                self.assertEqual(done["Location"], login)
            with self.subTest(path=path, method="POST"):
                done = self.client.post(path, data)
                self.assertEqual(done.status_code, 302)
                self.assertEqual(done["Location"], login)
        self.assertEqual(before, (Substance.objects.count(),
                                  Group.objects.count()))
        self.assertEqual(Group.objects.get(pk=reagents.pk).label,
                         "Reagents")
        cinnamic.refresh_from_db()
        self.assertEqual(cinnamic.name, "(E)-Cinnamic acid")

    def test_the_pages_need_no_sign_in(self) -> None:
        for path in (REGISTRY, substance_url(self.records["cinnamic"]),
                     *(term_url(v) for v in VOCABULARIES)):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)


def image_path(substance: Any) -> str:
    """The address of the image of ``substance``."""
    return substance_url(substance) + "structure.svg"


def label_of(root: Any, name: str) -> str:
    """The text of the label of the control ``name``, without its
    colon."""
    control = root.find("main").find("input", name=name)
    assert control is not None, f"the page has no control {name}"
    label = (root.find("label", attrs={"for": control.get("id")})
             if control.get("id") else None) or control.closest("label")
    assert label is not None, f"the control {name} has no label"
    return label.text().rstrip(": ")


def filled(root: Any) -> dict[str, Any]:
    """The values the edit form ``root`` shows, to post back."""
    data = {name: field_value(root, name) for name in (
        "name", "name_de", "short_name", "group", "formula", "mw",
        "smiles", "cas", "note")}
    select = root.find("select", name="chemical_classes")
    data["chemical_classes"] = [
        o.get("value") for o in select.find_all("option")
        if "selected" in o.attrs] if select is not None else []
    return data


class StructureFieldTests(FormCase):
    """Requirement: Registry forms (the structure's file field and the
    box that removes it)."""

    def test_the_new_form_takes_a_file(self) -> None:
        root = self.get(NEW_SUBSTANCE)
        control = root.find("main").find("input", name="molfile")
        self.assertEqual(control.get("type"), "file")
        self.assertEqual(control.closest("form").get("enctype"),
                         "multipart/form-data")
        self.assertEqual(label_of(root, "molfile"),
                         "Strukturformel (Molfile)")

    def test_the_labels_in_english(self) -> None:
        self.enterContext(override_settings(ORGSYNDB_LANGUAGE="en"))
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ACETONE)
        root = self.get(substance_url(cinnamic, "edit"))
        self.assertEqual(label_of(root, "molfile"),
                         "Structure (molfile)")
        self.assertEqual(label_of(root, "remove_structure"),
                         "Remove structure")

    def test_the_box_of_a_substance_with_a_molfile(self) -> None:
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ACETONE)
        root = self.get(substance_url(cinnamic, "edit"))
        box = root.find("main").find("input", name="remove_structure")
        self.assertEqual(box.get("type"), "checkbox")
        self.assertNotIn("checked", box.attrs)
        self.assertEqual(label_of(root, "remove_structure"),
                         "Strukturformel entfernen")
        self.assertEqual(
            root.find("main").find("input", name="molfile").get("type"),
            "file")

    def test_no_box_without_a_molfile(self) -> None:
        cinnamic = self.records["cinnamic"]
        for path in (NEW_SUBSTANCE, substance_url(cinnamic, "edit")):
            with self.subTest(path=path):
                root = self.get(path)
                self.assertIsNone(root.find("main").find(
                    "input", name="remove_structure"))
                self.assertIsNotNone(root.find("main").find(
                    "input", name="molfile"))

    def test_the_drawing_is_no_field(self) -> None:
        cinnamic = make_substance("(E)-Cinnamic acid", molfile=ACETONE)
        root = self.get(substance_url(cinnamic, "edit"))
        self.assertIsNotNone(root.find("main").find(
            "input", name="molfile"))
        self.assertIsNone(root.find("main").find(
            ("input", "textarea"), name="structure_svg"))


class NewStructureTests(FormCase):
    """Requirement: Registry forms (a chosen file becomes the
    substance's molfile, its line endings made LF)."""

    def data(self, **over: Any) -> dict[str, Any]:
        return substance_data(self.get(NEW_SUBSTANCE), **over)

    def test_a_new_substance_with_a_file(self) -> None:
        done = self.client.post(NEW_SUBSTANCE, self.data(
            molfile=upload(ACETONE)))
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual(found.molfile, ACETONE)
        self.assertRedirects(done, substance_url(found),
                             fetch_redirect_response=False)
        self.assertEqual(
            self.client.get(image_path(found)).status_code, 200)

    def test_line_endings_are_made_lf(self) -> None:
        self.client.post(NEW_SUBSTANCE, self.data(
            molfile=upload(crlf(ACETONE))))
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual(found.molfile, ACETONE)
        self.assertNotIn("\r", found.molfile)

    def test_a_new_substance_without_a_file_has_no_molfile(self) -> None:
        self.client.post(NEW_SUBSTANCE, self.data())
        found = Substance.objects.get(name="Ethyl acetate")
        self.assertEqual((found.molfile, found.structure_svg), ("", ""))
        self.assertEqual(
            self.client.get(image_path(found)).status_code, 404)

    def test_a_file_that_is_refused_saves_nothing(self) -> None:
        for name, content in REFUSED.items():
            with self.subTest(file=name):
                before = Substance.objects.count()
                self.refused(self.client.post(NEW_SUBSTANCE, self.data(
                    molfile=upload(content))), "molfile")
                self.assertEqual(Substance.objects.count(), before)
                self.assertFalse(Substance.objects.filter(
                    name="Ethyl acetate").exists())

    def test_a_molfile_with_a_nul_character_is_refused(self) -> None:
        """A NUL character, which a PostgreSQL text column cannot hold,
        is refused at the structure like the other refused files."""
        self.refused(self.client.post(NEW_SUBSTANCE, self.data(
            molfile=upload(ACETONE.replace("\n", "\x00\n", 1)))),
            "molfile")
        self.assertFalse(
            Substance.objects.filter(name="Ethyl acetate").exists())

    def test_markup_in_an_atom_alias(self) -> None:
        """Scenario: Markup in an atom alias."""
        self.client.post(NEW_SUBSTANCE, self.data(
            molfile=upload(ACETONE_WITH_AN_ALIAS)))
        found = Substance.objects.get(name="Ethyl acetate")
        response = self.client.get(image_path(found))
        self.assertEqual(response.status_code, 200)
        root = parsed(response.content)
        self.assertEqual([e for e in root.iter() if tag(e) == "script"], [])
        self.assertNotIn(ALIAS, response.content.decode("utf-8"))


# The files a form refuses: not a molfile, a molfile of no atom, one
# larger than 1 MB and one that is not UTF-8 text.
REFUSED = {"text": NOT_A_MOLFILE, "no atom": NO_ATOM, "too large": LARGE,
           "not UTF-8": LATIN_1}


class EditStructureTests(FormCase):
    """Requirement: Registry forms (the edit form's file and box)."""

    def setUp(self) -> None:
        super().setUp()
        self.cinnamic = make_substance("(E)-Cinnamic acid", molfile=ACETONE)
        self.url = substance_url(self.cinnamic, "edit")

    def data(self, **over: Any) -> dict[str, Any]:
        return {**filled(self.get(self.url)), **over}

    def found(self) -> Any:
        self.cinnamic.refresh_from_db()
        return self.cinnamic

    def test_a_file_replaces_the_molfile_and_is_drawn(self) -> None:
        before = self.found().structure_svg
        done = self.client.post(self.url, self.data(
            molfile=upload(crlf(ETHANOL))))
        self.assertRedirects(done, substance_url(self.cinnamic),
                             fetch_redirect_response=False)
        self.assertEqual(self.found().molfile, ETHANOL)
        self.assertNotEqual(self.found().structure_svg, before)
        self.assertEqual(
            self.client.get(image_path(self.cinnamic)).status_code, 200)

    def test_with_neither_the_molfile_stays(self) -> None:
        before = self.found().structure_svg
        done = self.client.post(self.url, self.data(note="Geändert"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.found().note, "Geändert")
        self.assertEqual(self.found().molfile, ACETONE)
        self.assertEqual(self.found().structure_svg, before)

    def test_the_box_removes_the_molfile(self) -> None:
        done = self.client.post(self.url, self.data(remove_structure="on"))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(self.found().molfile, "")
        self.assertEqual(
            self.client.get(image_path(self.cinnamic)).status_code, 404)

    def test_a_file_and_the_box_together(self) -> None:
        self.refused(self.client.post(self.url, self.data(
            molfile=upload(ETHANOL), remove_structure="on")), "molfile")
        self.assertEqual(self.found().molfile, ACETONE)

    def test_a_file_that_is_refused_changes_nothing(self) -> None:
        before = self.found().structure_svg
        for name, content in REFUSED.items():
            with self.subTest(file=name):
                self.refused(self.client.post(self.url, self.data(
                    molfile=upload(content), note="Geändert")), "molfile")
                self.assertEqual(self.found().molfile, ACETONE)
                self.assertEqual(self.found().structure_svg, before)
                self.assertNotEqual(self.found().note, "Geändert")

    def test_the_molfile_is_in_the_history_and_the_drawing_is_not(
            self) -> None:
        """Scenario: Not in the history."""
        self.client.post(self.url, self.data(molfile=upload(ETHANOL)))
        newest = self.found().history.order_by("-history_id").first()
        self.assertEqual(newest.history_type, "~")
        self.assertEqual(newest.history_user, self.kl)
        self.assertEqual(newest.molfile, ETHANOL)
        self.assertFalse(hasattr(newest, "structure_svg"))


class DemoStructureFormTests(SeededCase):
    """Scenarios of Registry forms about the structure, on the demo data
    set."""

    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.account("klehmann"))

    def post(self, substance: Any, **over: Any) -> Any:
        root = self.get(substance_url(substance, "edit"))
        return self.client.post(substance_url(substance, "edit"),
                                {**filled(root), **over})

    def test_structure_from_a_file(self) -> None:
        """Scenario: Structure from a file."""
        acetone = demo_substance("Acetone")
        sent = ACETONE.replace("acetone\n", "Aceton\n", 1)
        done = self.post(acetone, molfile=upload(crlf(sent)))
        self.assertRedirects(done, substance_url(acetone),
                             fetch_redirect_response=False)
        acetone.refresh_from_db()
        self.assertEqual(acetone.molfile, sent)
        self.assertEqual(
            self.client.get(image_path(acetone)).status_code, 200)

    def test_not_a_molfile(self) -> None:
        """Scenario: Not a molfile."""
        new = demo_substance("New compound 7")
        self.assertEqual(new.molfile, "")
        done = self.post(new, molfile=upload(NOT_A_MOLFILE))
        self.assertEqual(done.status_code, 200)
        self.assertIn("molfile", context_form(done).errors)
        new.refresh_from_db()
        self.assertEqual(new.molfile, "")
        self.assertEqual(
            self.client.get(image_path(new)).status_code, 404)

    def test_structure_removed(self) -> None:
        """Scenario: Structure removed."""
        iso = demo_substance("Isopentyl acetate")
        self.assertEqual(
            self.client.get(image_path(iso)).status_code, 200)
        done = self.post(iso, remove_structure="on")
        self.assertRedirects(done, substance_url(iso),
                             fetch_redirect_response=False)
        iso.refresh_from_db()
        self.assertEqual(iso.molfile, "")
        self.assertEqual(
            self.client.get(image_path(iso)).status_code, 404)

    def test_a_file_and_the_box_together(self) -> None:
        """Scenario: A file and the box together."""
        iso = demo_substance("Isopentyl acetate")
        before = iso.molfile
        self.assertTrue(before)
        done = self.post(iso, molfile=upload(ACETONE), remove_structure="on")
        self.assertEqual(done.status_code, 200)
        self.assertIn("molfile", context_form(done).errors)
        iso.refresh_from_db()
        self.assertEqual(iso.molfile, before)
        self.assertEqual(
            self.client.get(image_path(iso)).status_code, 200)
