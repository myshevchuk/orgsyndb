"""Tests of the registry in the admin (lab-registry: Registry in the
admin)."""

from typing import Any

from registry.models import Substance
from vocabulary.models import ChemicalClass, Group

from . import make_user, page
from .registry_support import RegistryCase, vocabulary_model

ADMIN = "/admin/"
SUBSTANCES = ADMIN + "registry/substance/"
MODELS = {"chemical-classes": "chemicalclass", "groups": "group",
          "projects": "project", "reaction-types": "reactiontype"}
TREES = ["chemical-classes", "groups", "projects"]


def terms(vocabulary: str) -> str:
    return f"{ADMIN}vocabulary/{MODELS[vocabulary]}/"


def editable(response: Any) -> set[str]:
    """The names of the controls a page offers for editing."""
    root = page(response)
    return {e.get("name") for e in
            root.find_all(("input", "select", "textarea"))
            if e.get("name") and e.get("type") not in (
                "submit", "hidden", "button")}


class AdminCase(RegistryCase):

    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.staff)

    def change(self, base: str, record: Any) -> str:
        return f"{base}{record.pk}/change/"


class AccessTests(AdminCase):

    def paths(self) -> list[str]:
        return [SUBSTANCES, *(terms(v) for v in MODELS)]

    def test_staff_enter(self) -> None:
        for path in self.paths():
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_anonymous_users_are_sent_to_the_admin_sign_in(self) -> None:
        self.client.logout()
        for path in self.paths():
            with self.subTest(path=path):
                done = self.client.get(path)
                self.assertEqual(done.status_code, 302)
                self.assertTrue(
                    done["Location"].startswith("/admin/login/"))

    def test_users_without_staff_status_are_kept_out(self) -> None:
        self.client.force_login(self.kl)
        for path in self.paths():
            with self.subTest(path=path):
                done = self.client.get(path)
                self.assertIn(done.status_code, (302, 403))
                if done.status_code == 302:
                    self.assertTrue(
                        done["Location"].startswith("/admin/login/"))


class SearchTests(AdminCase):

    def listed(self, query: str) -> str:
        return self.client.get(f"{SUBSTANCES}?q={query}").content.decode()

    def test_substances_are_listed(self) -> None:
        text = self.client.get(SUBSTANCES).content.decode()
        for name in ("(E)-Cinnamic acid", "Acetophenone", "New compound 7"):
            with self.subTest(name=name):
                self.assertIn(name, text)

    def test_search_does_not_match_a_removed_key(self) -> None:
        text = self.listed("cinnamic-acid")
        self.assertNotIn("(E)-Cinnamic acid", text)

    def test_search_by_name(self) -> None:
        text = self.listed("compound")
        self.assertIn("New compound 7", text)
        self.assertNotIn("(E)-Cinnamic acid", text)

    def test_search_by_german_name(self) -> None:
        """Scenario: Substance search."""
        text = self.listed("zimts")
        self.assertIn("(E)-Cinnamic acid", text)
        self.assertNotIn("Acetophenone", text)

    def test_search_a_term_by_labels(self) -> None:
        base = terms("groups")
        for query, found, other in (("starting", "Starting materials",
                                     "Synthesised"),
                                    ("Reagents", "Reagents", "Synthesised"),
                                    ("zwischen", "Intermediates",
                                     "Reagents")):
            with self.subTest(query=query):
                text = self.client.get(f"{base}?q={query}").content.decode()
                self.assertIn(found, text)
                self.assertNotIn(f">{other}<", text)

    def test_the_terms_of_each_vocabulary_are_listed(self) -> None:
        for vocabulary in MODELS:
            vocabulary_model(vocabulary).objects.get_or_create(
                label="Listed")
            with self.subTest(vocabulary=vocabulary):
                self.assertIn("Listed", self.client.get(
                    terms(vocabulary)).content.decode())


class HistoryTests(AdminCase):

    def test_the_change_history_of_a_substance(self) -> None:
        worker = make_user("lab-worker-xy", "XY")
        found = self.records["cinnamic"]
        found._history_user = worker
        found.note = "geändert"
        found.save()
        done = self.client.get(f"{SUBSTANCES}{found.pk}/history/")
        self.assertEqual(done.status_code, 200)
        self.assertIn("lab-worker-xy", done.content.decode())

    def test_the_change_history_of_each_vocabulary(self) -> None:
        for vocabulary in MODELS:
            model = vocabulary_model(vocabulary)
            term = model.objects.create(label="History")
            with self.subTest(vocabulary=vocabulary):
                done = self.client.get(
                    f"{terms(vocabulary)}{term.pk}/history/")
                self.assertEqual(done.status_code, 200)


class TermAdminFormTests(AdminCase):

    def test_substance_has_no_key_field(self) -> None:
        found = self.records["cinnamic"]
        done = self.client.get(self.change(SUBSTANCES, found))
        self.assertEqual(done.status_code, 200)
        names = editable(done)
        self.assertIn("name", names)
        self.assertNotIn("key", names)
        self.assertNotIn("key", editable(self.client.get(
            SUBSTANCES + "add/")))

    def test_a_term_has_no_key_field(self) -> None:
        for vocabulary in MODELS:
            model = vocabulary_model(vocabulary)
            term = model.objects.create(label="Fixed")
            with self.subTest(vocabulary=vocabulary):
                done = self.client.get(self.change(terms(vocabulary), term))
                names = editable(done)
                self.assertIn("label", names)
                self.assertNotIn("key", names)
                self.assertNotIn("key", editable(self.client.get(
                    terms(vocabulary) + "add/")))
                self.assertNotIn("Key:", done.content.decode())

    def test_admin_saves_duplicate_substance_without_warning(self) -> None:
        """Requirement: Registry in the admin (saves a substance without
        the warning of possible duplicates)."""
        data = {
            "name": "Acetophenone", "name_de": "", "short_name": "",
            "group": str(Group.objects.get(label="Reagents").pk),
            "formula": "", "mw": "", "smiles": "", "molfile": "",
            "cas": "", "note": "",
            "classes-TOTAL_FORMS": "1", "classes-INITIAL_FORMS": "0",
            "classes-MIN_NUM_FORMS": "0", "classes-MAX_NUM_FORMS": "1000",
            "classes-0-id": "", "classes-0-substance": "",
            "classes-0-chemical_class": str(ChemicalClass.objects.get(
                label="Ketones").pk)}
        done = self.client.post(SUBSTANCES + "add/", data)
        self.assertEqual(done.status_code, 302)
        self.assertEqual(
            Substance.objects.filter(name="Acetophenone").count(), 2)

    def test_a_term_is_added(self) -> None:
        for vocabulary in MODELS:
            data = {"label": "Added", "label_de": ""}
            if vocabulary in TREES:
                data["parent"] = ""
            with self.subTest(vocabulary=vocabulary):
                done = self.client.post(terms(vocabulary) + "add/", data)
                self.assertEqual(done.status_code, 302)
                self.assertTrue(vocabulary_model(vocabulary).objects.filter(
                    label="Added").exists())

    def test_duplicate_siblings_are_refused_in_the_admin(self) -> None:
        ChemicalClass.objects.create(label="Esters", label_de="Ester")
        english_clash = self.client.post(terms("chemical-classes") + "add/", {
            "label": "ESTERS", "label_de": "Anderer", "parent": ""})
        self.assertEqual(english_clash.status_code, 200)
        self.assertIn("errors",
                      page(english_clash).find(cls="field-label").classes)
        german_clash = self.client.post(terms("chemical-classes") + "add/", {
            "label": "Carboxylic esters", "label_de": " ester ",
            "parent": ""})
        self.assertEqual(german_clash.status_code, 200)
        self.assertIn("errors",
                      page(german_clash).find(cls="field-label_de").classes)


class ParentTests(AdminCase):

    def post(self, vocabulary: str, term: Any, **over: str) -> Any:
        data = {"label": term.label, "label_de": term.label_de or "",
                "parent": ""}
        data.update(over)
        return self.client.post(self.change(terms(vocabulary), term), data)

    def test_a_loop_is_refused(self) -> None:
        top = Group.objects.get(label="Purchased")
        child = Group.objects.get(label="Starting materials")
        done = self.post("groups", top, parent=str(child.pk))
        self.assertEqual(done.status_code, 200)
        self.assertIn("errors", page(done).find(cls="field-parent").classes)
        self.assertIsNone(Group.objects.get(label="Purchased").parent)

    def test_a_term_is_not_its_own_parent(self) -> None:
        own = ChemicalClass.objects.get(label="Ketones")
        done = self.post("chemical-classes", own, parent=str(own.pk))
        self.assertEqual(done.status_code, 200)
        self.assertEqual(ChemicalClass.objects.get(label="Ketones")
                         .parent.label, "Carbonyl compounds")

    def test_a_loop_through_a_grandchild_is_refused(self) -> None:
        top = ChemicalClass.objects.get(label="Carbonyl compounds")
        deep = ChemicalClass.objects.get(label="Aryl ketones")
        done = self.post("chemical-classes", top, parent=str(deep.pk))
        self.assertEqual(done.status_code, 200)
        self.assertIsNone(ChemicalClass.objects.get(
            label="Carbonyl compounds").parent)

    def test_a_valid_parent_is_saved(self) -> None:
        top = Group.objects.get(label="Synthesised")
        child = Group.objects.get(label="Reagents")
        done = self.post("groups", child, parent=str(top.pk))
        self.assertEqual(done.status_code, 302)
        self.assertEqual(Group.objects.get(label="Reagents").parent, top)


class DeletionTests(AdminCase):

    def delete(self, base: str, record: Any) -> Any:
        return self.client.post(f"{base}{record.pk}/delete/",
                                {"post": "yes"})

    def test_term_in_use(self) -> None:
        """Scenario: Term in use."""
        term = ChemicalClass.objects.get(label="Carboxylic acids")
        done = self.delete(terms("chemical-classes"), term)
        self.assertEqual(done.status_code, 200)
        text = done.content.decode()
        self.assertIn("(E)-Zimtsäure", text)
        self.assertTrue(ChemicalClass.objects.filter(pk=term.pk).exists())

    def test_a_group_in_use_is_refused(self) -> None:
        term = Group.objects.get(label="Final products")
        done = self.delete(terms("groups"), term)
        self.assertEqual(done.status_code, 200)
        self.assertTrue(Group.objects.filter(pk=term.pk).exists())
        text = done.content.decode()
        self.assertIn("(E)-Zimtsäure", text)

    def test_a_term_with_children_is_refused(self) -> None:
        term = Group.objects.get(label="Purchased")
        done = self.delete(terms("groups"), term)
        self.assertEqual(done.status_code, 200)
        self.assertTrue(Group.objects.filter(pk=term.pk).exists())

    def test_a_term_in_no_use_is_deleted(self) -> None:
        for vocabulary in MODELS:
            term = vocabulary_model(vocabulary).objects.create(label="Spare")
            with self.subTest(vocabulary=vocabulary):
                self.assertEqual(
                    self.delete(terms(vocabulary), term).status_code, 302)
                self.assertFalse(vocabulary_model(vocabulary).objects
                                 .filter(pk=term.pk).exists())

    def test_a_substance_nothing_refers_to_is_deleted(self) -> None:
        found = self.records["bare"]
        self.assertEqual(self.delete(SUBSTANCES, found).status_code, 302)
        self.assertFalse(Substance.objects.filter(pk=found.pk).exists())

    def test_a_substance_with_an_article_is_refused(self) -> None:
        found = self.records["cinnamic"]
        done = self.delete(SUBSTANCES, found)
        self.assertEqual(done.status_code, 200)
        self.assertTrue(Substance.objects.filter(pk=found.pk).exists())
