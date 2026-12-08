"""Fixtures and helpers shared by the registry tests.

Nothing here imports the ``registry`` or ``vocabulary`` packages at
module level, so a test that uses these helpers fails on its own
assertions while the packages are missing.
"""

from typing import Any

from django.test import TestCase

from . import (make_article, make_class, make_group, make_substance,
               make_user, parse)

REGISTRY = "/registry/"
NEW_SUBSTANCE = REGISTRY + "substances/new/"
VOCABULARIES = {
    "chemical-classes": ("Stoffklassen", "Chemical classes"),
    "groups": ("Bestandsgruppen", "Inventory groups"),
    "projects": ("Projekte", "Projects"),
    "reaction-types": ("Reaktionstypen", "Reaction types"),
}


def substance_url(substance: Any, action: str = "") -> str:
    """The page of ``substance`` (a ``Substance``, its ID, or a literal
    path segment such as ``new``), or its ``action``."""
    ident = getattr(substance, "pk", substance)
    return f"{REGISTRY}substances/{ident}/" + (f"{action}/" if action else "")


def term_url(vocabulary: str, key: str | None = None,
             action: str = "") -> str:
    """The page of a vocabulary, or of its term ``key`` with ``action``
    (``edit``), or ``new`` for the new-term form when ``key`` is
    ``new``."""
    path = f"{REGISTRY}{vocabulary}/"
    if key is not None:
        path += f"{key}/"
    if action:
        path += f"{action}/"
    return path


def vocabulary_model(vocabulary: str) -> Any:
    """The model of the vocabulary whose URL name is ``vocabulary``."""
    from vocabulary.models import (ChemicalClass, Group, Project,
                                   ReactionType)
    return {"chemical-classes": ChemicalClass, "groups": Group,
            "projects": Project, "reaction-types": ReactionType
            }[vocabulary]


def choice_value(root: Any, field: str, term: Any) -> str:
    """The value that the control ``field`` of a page, a select or a
    group of check boxes, submits for ``term``, which it offers by
    primary key or by key."""
    wanted = {str(term.pk), term.key}
    select = root.find("select", name=field)
    candidates = (select.find_all("option") if select is not None
                  else root.find_all("input", name=field))
    for candidate in candidates:
        if candidate.get("value") in wanted:
            return candidate.get("value")
    raise AssertionError(f"the page offers {term.key} at no {field}")


def offered(root: Any, field: str) -> list[Any]:
    """The elements, options or check boxes, that offer a choice at
    ``field``, without an empty one."""
    select = root.find("select", name=field)
    found = (select.find_all("option") if select is not None
             else root.find_all("input", name=field))
    return [e for e in found if e.get("value")]


def build_registry() -> dict[str, Any]:
    """A small registry: two trees of groups and classes, and three
    substances, one of them with an article."""
    make_group("purchased", "Purchased", label_de="Zugekauft")
    make_group("reagents", "Reagents", make_group("purchased"),
               label_de="Reagenzien")
    make_group("starting-materials", "Starting materials",
               make_group("purchased"), label_de="Ausgangsstoffe")
    make_group("synthesised", "Synthesised", label_de="Selbst hergestellt")
    make_group("intermediates", "Intermediates", make_group("synthesised"),
               label_de="Zwischenprodukte")
    make_group("final-products", "Final products",
               make_group("synthesised"), label_de="Endprodukte")
    make_class("carbonyl-compounds", "Carbonyl compounds",
               label_de="Carbonylverbindungen")
    make_class("carboxylic-acids", "Carboxylic acids",
               make_class("carbonyl-compounds"), label_de="Carbonsäuren")
    make_class("ketones", "Ketones", make_class("carbonyl-compounds"),
               label_de="Ketone")
    make_class("aryl-ketones", "Aryl ketones", make_class("ketones"),
               label_de="Arylketone")
    cinnamic = make_substance(
        "(E)-Cinnamic acid", name_de="(E)-Zimtsäure", short_name="ZS",
        group=make_group("final-products"), classes=["carboxylic-acids"],
        formula="C9H8O2", mw="148.16", smiles="OC(=O)/C=C/c1ccccc1",
        cas="140-10-3", note="Notiz")
    make_article(cinnamic, "CH-0012")
    acetophenone = make_substance(
        "Acetophenone", group=make_group("intermediates"),
        classes=["aryl-ketones"])
    bare = make_substance("New compound 7",
                          group=make_group("intermediates"))
    return {"cinnamic": cinnamic, "acetophenone": acetophenone,
            "bare": bare}


class RegistryCase(TestCase):
    """A test case with two accounts and ``build_registry``'s records
    in its database; the index is none unless a test sets one."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.kl = make_user("kl", "KL", "Klara", "Lehmann")
        cls.staff = make_user("boss", "BO", is_staff=True,
                              is_superuser=True)
        cls.records = build_registry()

    def get(self, path: str, signed_in: bool = False) -> Any:
        """The parsed page ``path``, which answers 200."""
        if signed_in:
            self.client.force_login(self.kl)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return parse(response.content.decode("utf-8"))


def demo_registry() -> dict[str, Any]:
    """The demo registry module ``demo.registry`` as data."""
    from demo import registry
    return {
        "vocabularies": registry.VOCABULARIES,
        "substances": registry.SUBSTANCES,
        "accounts": registry.ACCOUNTS,
        "notebooks": registry.NOTEBOOKS,
    }
