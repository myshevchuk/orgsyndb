"""Tests of the route trees the lab draws (synthesis-routes: Routes in
the lab, by the rules of "Routes in the lab")."""

from typing import Any

from django.test import SimpleTestCase, TestCase

from collection import routes
from collection.models import Procedure
from vocabulary.models import ReactionType

from . import demo_substance, make_substance
from .collection_support import (make_entry, make_entry_substance,
                                 make_procedure)
from .demo_support import SeededCase


def leaf(substance: Any, more: bool = False) -> dict[str, Any]:
    """A substance of a step that is not expanded."""
    return {"substance": getattr(substance, "pk", substance),
            "steps": [], "more": more}


def step(procedure: str, yield_percent: Any, *substrates: dict[str, Any],
         entry: int | None = None) -> dict[str, Any]:
    """A step of a route tree, as "Routes in the lab" writes it."""
    found: dict[str, Any] = {"procedure": procedure}
    if entry is not None:
        found["entry"] = entry
    return found | {"yield_percent": yield_percent,
                    "substrates": list(substrates)}


def below(substance: Any, *steps: dict[str, Any]) -> dict[str, Any]:
    """A substance of a step, expanded with STEPS."""
    return {"substance": getattr(substance, "pk", substance),
            "steps": list(steps), "more": False}


class Collection:
    """Procedure rows made directly, one at a time."""

    def __init__(self) -> None:
        ReactionType.objects.get_or_create(key="acylation",
                                           defaults={"label": "Acylation"})
        self.substances: dict[str, Any] = {}

    def add(self, key: str, *entries: tuple[list[str], list[tuple]],
            general: bool = False, **fields: Any) -> Procedure:
        """The procedure KEY with ENTRIES, each a pair of its substrates'
        names and its products, pairs of a name and a yield, in order."""
        procedure = make_procedure(key, general=general, **fields)
        for position, (substrates, products) in enumerate(entries, 1):
            entry = make_entry(procedure, f"{key} {position}", position)
            for index, substrate in enumerate(substrates, 1):
                self.substances[substrate] = make_substance(substrate)
                make_entry_substance(entry, substrate, "substrate", index)
            for index, (product, made) in enumerate(products, 1):
                self.substances[product] = make_substance(product)
                make_entry_substance(entry, product, "product", index,
                                     yield_percent=made)
        return procedure


class DemoRoutesTests(SeededCase):
    """Scenario: Routes of the demo data; Withdrawn procedures leave the
    tree."""

    def trees(self) -> dict[int, list[dict[str, Any]]]:
        from registry.models import Substance
        made = routes.steps()
        drawn = {pk: routes.route_tree(pk, made)
                 for pk in Substance.objects.values_list("pk", flat=True)}
        return {pk: tree for pk, tree in drawn.items() if tree}

    def test_the_substances_with_a_tree(self) -> None:
        from collection.models import EntrySubstance
        from registry.models import Substance
        trees = self.trees()
        expected = {
            demo_substance("1-(Biphenyl-4-yl)ethanol").pk,
            demo_substance("Acetylsalicylic acid").pk,
            demo_substance("(E)-Cinnamic acid").pk,
        }
        self.assertLessEqual(expected, set(trees))
        made = set(EntrySubstance.objects.filter(
            role="product").values_list("substance_id", flat=True))
        unmade = set(Substance.objects.values_list("pk", flat=True)) - made
        self.assertTrue(unmade)
        self.assertEqual(set(trees) & unmade, set())

    def test_the_tree_of_aspirin(self) -> None:
        aspirin = demo_substance("Acetylsalicylic acid")
        salicylic = demo_substance("Salicylic acid")
        methyl = demo_substance("Methyl salicylate")
        anhydride = demo_substance("Acetic anhydride")
        self.assertEqual(self.trees()[aspirin.pk], [
            step("OSDB-0002", 75.0,
                 below(salicylic,
                       step("OSDB-0001", 80.0, leaf(methyl))),
                 leaf(anhydride))])

    def test_two_steps_to_one_substance(self) -> None:
        abp = demo_substance("4-Acetylbiphenyl")
        bromo = demo_substance("4′-Bromoacetophenone")
        boronic = demo_substance("Phenylboronic acid")
        alcohol = demo_substance("1-(Biphenyl-4-yl)ethanol")
        inner = below(abp, step(
            "OSDB-0004", 85.0, leaf(bromo), leaf(boronic)))
        self.assertEqual(self.trees()[alcohol.pk], [
            step("OSDB-0005", 90.0, inner),
            step("OSDB-0009", 90.0, inner, entry=1)])

    def test_a_withdrawn_procedure_leaves_the_tree(self) -> None:
        cinnamic = demo_substance("(E)-Cinnamic acid")
        Procedure.objects.filter(key="OSDB-0007").update(withdrawn=True)
        self.assertNotIn(cinnamic.pk, self.trees())

    def test_a_withdrawn_entry_leaves_the_tree(self) -> None:
        from collection.models import ScopeEntry
        cinnamic = demo_substance("(E)-Cinnamic acid")
        ScopeEntry.objects.filter(procedure__key="OSDB-0007").update(
            withdrawn=True)
        self.assertNotIn(cinnamic.pk, self.trees())


class RowRoutesTests(TestCase):
    """The rules of "Routes in the lab" on the lab's rows."""

    def setUp(self) -> None:
        self.collection = Collection()

    def sub(self, name: str) -> int:
        return self.collection.substances[name].pk

    def test_a_protection_and_its_removal(self) -> None:
        """Scenario: A protection and its removal in the lab."""
        add = self.collection.add
        add("OSDB-0001", (["a"], [("b", 90)]))
        add("OSDB-0002", (["b"], [("a", 90)]))
        add("OSDB-0003", (["b"], [("c", 90)]))
        made = routes.steps()
        a, b, c = self.sub("a"), self.sub("b"), self.sub("c")
        self.assertEqual(routes.route_tree(a, made), [])
        self.assertEqual(routes.route_tree(b, made), [])
        self.assertEqual(routes.route_tree(c, made), [
            step("OSDB-0003", 90.0,
                 below(b, step("OSDB-0001", 90.0, leaf(a))))])

    def test_the_budget(self) -> None:
        """Scenario: The budget in the lab."""
        self.collection.add("OSDB-0001", *[
            ([f"chain-{n - 1}"], [(f"chain-{n}", 80)]) for n in range(1, 8)],
            general=True)
        tree = routes.route_tree(self.sub("chain-7"), routes.steps())
        entries = []
        while tree:
            (only,) = tree
            entries.append(only["entry"])
            (substrate,) = only["substrates"]
            last, tree = substrate, substrate["steps"]
        self.assertEqual(entries, [7, 6, 5, 4, 3, 2])
        self.assertEqual(last, leaf(self.sub("chain-1"), more=True))

    def test_order_entries_and_a_step_from_nothing(self) -> None:
        """Routes in the lab: steps by procedure ID, a general procedure's
        entries in entry order, and a step that starts from nothing."""
        add = self.collection.add
        add("OSDB-0003", (["m"], [("t", 70)]))
        add("OSDB-0001", (["m"], [("t", 60)]), (["n"], [("t", 50)]),
            general=True)
        add("OSDB-0002", ([], [("m", 40)]))
        made = routes.steps()
        m, n, t = self.sub("m"), self.sub("n"), self.sub("t")
        from_m = below(m, step("OSDB-0002", 40.0))
        self.assertEqual(routes.route_tree(t, made), [
            step("OSDB-0001", 60.0, from_m, entry=1),
            step("OSDB-0001", 50.0, leaf(n), entry=2),
            step("OSDB-0003", 70.0, from_m)])
        self.assertEqual(routes.route_tree(m, made), [])

    def test_a_withdrawn_entry_of_a_kept_procedure_is_no_step(self) -> None:
        procedure = self.collection.add("OSDB-0001", (["a"], [("b", 90)]))
        self.collection.add("OSDB-0002", (["b"], [("c", 90)]))
        procedure.entries.update(withdrawn=True)
        self.assertEqual(
            routes.route_tree(self.sub("c"), routes.steps()), [])

    def add_chain(self, length: int) -> None:
        """The specific procedures OSDB-000<n>, each making c<n> from
        c<n-1>, for n from 1 to LENGTH."""
        for n in range(1, length + 1):
            self.collection.add(f"OSDB-{n:04d}",
                                ([f"c{n - 1}"], [(f"c{n}", 90)]))

    def test_the_depth_limit(self) -> None:
        """Scenario: The depth limit in the lab."""
        self.add_chain(4)
        made = routes.steps()
        c = {k: self.sub(k) for k in ("c0", "c1", "c2", "c3", "c4")}
        drawn = {name: routes.route_tree(pk, made, depth=2)
                 for name, pk in c.items()}
        self.assertEqual(drawn["c4"], [
            step("OSDB-0004", 90.0, below(
                c["c3"], step("OSDB-0003", 90.0, leaf(c["c2"], more=True))))])
        self.assertEqual(drawn["c3"], [
            step("OSDB-0003", 90.0, below(
                c["c2"], step("OSDB-0002", 90.0, leaf(c["c1"], more=True))))])
        self.assertEqual(drawn["c2"], [
            step("OSDB-0002", 90.0, below(
                c["c1"], step("OSDB-0001", 90.0, leaf(c["c0"]))))])
        self.assertEqual(drawn["c1"], [])
        self.assertEqual(drawn["c0"], [])

    def test_the_depth_limit_one(self) -> None:
        """Scenario: The depth limit in the lab (depth limit 1)."""
        self.add_chain(4)
        made = routes.steps()
        for n in (2, 3, 4):
            with self.subTest(substance=f"c{n}"):
                self.assertEqual(
                    routes.route_tree(self.sub(f"c{n}"), made, depth=1), [
                        step(f"OSDB-{n:04d}", 90.0,
                             leaf(self.sub(f"c{n - 1}"), more=True))])
        self.assertEqual(routes.route_tree(self.sub("c1"), made, depth=1), [])

    def test_the_default_depth_limit_is_6(self) -> None:
        """Requirement: Routes in the lab (the depth limit 6)."""
        self.add_chain(8)
        tree = routes.route_tree(self.sub("c8"), routes.steps())
        procedures = []
        while tree:
            (only,) = tree
            procedures.append(only["procedure"])
            (substrate,) = only["substrates"]
            last, tree = substrate, substrate["steps"]
        self.assertEqual(procedures, [f"OSDB-{n:04d}"
                                      for n in range(8, 2, -1)])
        self.assertEqual(last, leaf(self.sub("c2"), more=True))

    def test_the_keys_of_a_tree(self) -> None:
        """Requirement: Routes in the lab (the exact keys of the step
        and substrate tables; `entry` only for an entry of a general
        procedure)."""
        add = self.collection.add
        add("OSDB-0001", (["a"], [("b", 80)]))
        add("OSDB-0002", (["b"], [("t", 70)]))
        add("OSDB-0003", (["b"], [("x", 60), ("t", 50)]), (["a"], []),
            general=True)
        tree = routes.route_tree(self.sub("t"), routes.steps())
        self.assertEqual([found["procedure"] for found in tree],
                         ["OSDB-0002", "OSDB-0003"])
        tables = []

        def collect(steps: list[dict[str, Any]]) -> None:
            for found in steps:
                tables.append(found)
                for substrate in found["substrates"]:
                    tables.append(substrate)
                    collect(substrate["steps"])

        collect(tree)
        for found in tables:
            with self.subTest(table=found):
                if "procedure" in found:
                    expected = (
                        {"procedure", "entry", "yield_percent", "substrates"}
                        if found["procedure"] == "OSDB-0003"
                        else {"procedure", "yield_percent", "substrates"})
                    self.assertEqual(set(found), expected)
                else:
                    self.assertEqual(set(found),
                                     {"substance", "steps", "more"})
                    self.assertIsInstance(found["substance"], int)
                    self.assertIsInstance(found["more"], bool)

    def test_the_yield_is_that_of_the_substance_the_step_makes(
            self) -> None:
        """Requirement: Routes in the lab (`yield_percent`, the yield of
        the substance the step makes)."""
        add = self.collection.add
        add("OSDB-0001", (["a"], [("x", 60), ("y", 70)]))
        add("OSDB-0002", (["y"], [("t", 50)]))
        (found,) = routes.route_tree(self.sub("t"), routes.steps())
        (via,) = found["substrates"]
        self.assertEqual([found["yield_percent"],
                          via["steps"][0]["yield_percent"]], [50.0, 70.0])


def chain(length: int) -> dict[int, list[routes.Step]]:
    """The steps of a chain: OSDB-000<n> makes ``n`` from ``n - 1``."""
    return {n: [routes.Step(f"OSDB-{n:04d}", None, 90.0, (n - 1,))]
            for n in range(1, length + 1)}


class LimitTests(SimpleTestCase):
    """Routes in the lab: the depth limit and the step budget."""

    def test_the_depth_limit(self) -> None:
        made = chain(4)
        self.assertEqual(routes.route_tree(4, made, depth=2), [
            step("OSDB-0004", 90.0, below(
                3, step("OSDB-0003", 90.0, leaf(2, more=True))))])
        self.assertEqual(routes.route_tree(2, made, depth=2), [
            step("OSDB-0002", 90.0, below(
                1, step("OSDB-0001", 90.0, leaf(0))))])
        for target in (2, 3, 4):
            with self.subTest(substance=target):
                (only,) = routes.route_tree(target, made, depth=1)
                self.assertEqual(only["substrates"],
                                 [leaf(target - 1, more=True)])
        self.assertEqual(routes.route_tree(1, made, depth=1), [])

    def test_the_step_budget(self) -> None:
        r, a, b, x, y, z = 1, 2, 3, 4, 5, 6
        made = {r: [routes.Step("OSDB-0001", None, 90.0, (a, b))],
                a: [routes.Step("OSDB-0002", None, 90.0, (x,))],
                b: [routes.Step("OSDB-0003", None, 90.0, (y,))],
                x: [routes.Step("OSDB-0004", None, 90.0, (z,))]}
        x_full = below(x, step("OSDB-0004", 90.0, leaf(z)))
        self.assertEqual(routes.route_tree(r, made, budget=4), [
            step("OSDB-0001", 90.0,
                 below(a, step("OSDB-0002", 90.0, x_full)),
                 below(b, step("OSDB-0003", 90.0, leaf(y))))])
        self.assertEqual(routes.route_tree(r, made, budget=3), [
            step("OSDB-0001", 90.0,
                 below(a, step("OSDB-0002", 90.0, leaf(x, more=True))),
                 below(b, step("OSDB-0003", 90.0, leaf(y))))])
        self.assertEqual(routes.route_tree(r, made, budget=0), [
            step("OSDB-0001", 90.0, leaf(a, more=True),
                 leaf(b, more=True))])
