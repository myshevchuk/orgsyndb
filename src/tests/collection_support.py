"""Fixtures and helpers shared by the tests that populate or read the
collection's procedures, scope entries, sequences and steps directly.

Nothing here imports the ``collection`` package at module level, so a
test that uses these helpers fails on its own assertions while a symbol
is missing.
"""

from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from . import (demo_substance, load_demo_registry, make_demo_accounts,
               make_demo_notebooks)

PROCEDURES = 30
SEQUENCES = 6
SCOPE_ENTRIES = 32
STEPS = 18

# The user names the nine oldest procedures of the demo credit, in the
# order of their files (sample-procedures "Sample marking").
DEMO_CREDITS = {
    "OSDB-0001": ["klehmann", "tbauer"],
    "OSDB-0002": ["klehmann", "aschmidt"],
    "OSDB-0003": ["tbauer", "jkoch"],
    "OSDB-0004": ["aschmidt", "mwolf"],
    "OSDB-0005": ["mwolf"],
    "OSDB-0006": ["jkoch", "klehmann"],
    "OSDB-0007": ["aschmidt"],
    "OSDB-0008": ["aschmidt", "tbauer"],
    "OSDB-0009": ["mwolf"],
}

# The notebook and the project the nine oldest procedures of the demo
# name (sample-procedures "Demo collection").
DEMO_JOURNAL = {
    "OSDB-0001": ("AE-1/1", "First-year practical"),
    "OSDB-0002": ("AE-1/2", "First-year practical"),
    "OSDB-0003": ("AE-1/3", "First-year practical"),
    "OSDB-0004": ("AE-2/7", "Biaryls"),
    "OSDB-0005": ("AE-2/8", "Biaryls"),
    "OSDB-0006": ("CE-1/4", "First-year practical"),
    "OSDB-0007": ("AE-2/11", "Cinnamates"),
    "OSDB-0008": ("AE-2/12", "Cinnamates"),
    "OSDB-0009": ("CE-3/1", "Advanced practical"),
}

_BASE_PROCEDURES = [
    {
        "key": "OSDB-0001",
        "title": "Salicylsäure",
        "reaction_type": "Hydrolysis",
        "general": False,
        "notebook": "AE-1/1",
        "project": "First-year practical",
        "entries": [
            (["Methyl salicylate"], [("Salicylic acid", 80.0)]),
        ],
    },
    {
        "key": "OSDB-0002",
        "title": "Aspirin (Acetylsalicylsäure)",
        "reaction_type": "Acylation",
        "general": False,
        "notebook": "AE-1/2",
        "project": "First-year practical",
        "entries": [
            (["Salicylic acid", "Acetic anhydride"],
             [("Acetylsalicylic acid", 75.0)]),
        ],
    },
    {
        "key": "OSDB-0003",
        "title": "Isopentylacetat",
        "reaction_type": "Esterification",
        "general": False,
        "notebook": "AE-1/3",
        "project": "First-year practical",
        "entries": [
            (["Isopentyl alcohol", "Acetic acid"],
             [("Isopentyl acetate", 70.0)]),
        ],
    },
    {
        "key": "OSDB-0004",
        "title": "4-Acetylbiphenyl",
        "reaction_type": "Cross-coupling",
        "general": False,
        "notebook": "AE-2/7",
        "project": "Biaryls",
        "entries": [
            (["4′-Bromoacetophenone", "Phenylboronic acid"],
             [("4-Acetylbiphenyl", 85.0)]),
        ],
    },
    {
        "key": "OSDB-0005",
        "title": "1-(Biphenyl-4-yl)ethanol",
        "reaction_type": "Reduction",
        "general": False,
        "notebook": "AE-2/8",
        "project": "Biaryls",
        "entries": [
            (["4-Acetylbiphenyl"], [("1-(Biphenyl-4-yl)ethanol", 90.0)]),
        ],
    },
    {
        "key": "OSDB-0006",
        "title": "Dibenzylidenaceton",
        "reaction_type": "Aldol condensation",
        "general": False,
        "notebook": "CE-1/4",
        "project": "First-year practical",
        "entries": [
            (["Benzaldehyde", "Acetone"], [("Dibenzylideneacetone", 85.0)]),
        ],
    },
    {
        "key": "OSDB-0007",
        "title": "Zimtsäureethylester",
        "reaction_type": "Olefination",
        "general": False,
        "notebook": "AE-2/11",
        "project": "Cinnamates",
        "entries": [
            (["Benzaldehyde", "Ethyl (triphenylphosphoranylidene)acetate"],
             [("Ethyl (E)-cinnamate", 80.0)]),
        ],
    },
    {
        "key": "OSDB-0008",
        "title": "Zimtsäure",
        "reaction_type": "Hydrolysis",
        "general": False,
        "notebook": "AE-2/12",
        "project": "Cinnamates",
        "entries": [
            (["Ethyl (E)-cinnamate"], [("(E)-Cinnamic acid", 90.0)]),
        ],
    },
    {
        "key": "OSDB-0009",
        "title": ("Sekundäre Benzylalkohole durch Reduktion mit "
                  "Natriumborhydrid"),
        "reaction_type": "Reduction",
        "general": True,
        "notebook": "CE-3/1",
        "project": "Advanced practical",
        "entries": [
            (["4-Acetylbiphenyl"], [("1-(Biphenyl-4-yl)ethanol", 90.0)]),
            (["Acetophenone"], [("1-Phenylethanol", 85.0)]),
            (["4′-Bromoacetophenone"], [("1-(4-Bromophenyl)ethanol", 88.0)]),
        ],
    },
]

_BASE_SEQUENCES = [
    {
        "key": "SEQ-0001",
        "title": "Aspirin aus Wintergrünöl",
        "target": "Acetylsalicylic acid",
        "steps": [("OSDB-0001", 1), ("OSDB-0002", 1)],
    },
    {
        "key": "SEQ-0002",
        "title": "1-(Biphenyl-4-yl)ethanol aus 4′-Bromacetophenon",
        "target": "1-(Biphenyl-4-yl)ethanol",
        "steps": [("OSDB-0004", 1), ("OSDB-0009", 1)],
    },
]


def refuses(case: TestCase, make: Any) -> None:
    """Assert that the record ``make()`` returns is refused: by its
    validation, or by the database."""
    record = make()
    try:
        record.full_clean()
    except ValidationError:
        return
    try:
        with transaction.atomic():
            record.save()
    except IntegrityError:
        return
    case.fail(f"{type(record).__name__} {record!r} was not refused")


def accepts(case: TestCase, make: Any) -> Any:
    """Assert that the record ``make()`` returns is valid and saves;
    return it."""
    record = make()
    record.full_clean()
    record.save()
    return record


def signature_of(substrates: list[str],
                 products: list[tuple[str, float | None]]) -> str:
    """The signature of a scope entry from its substrates and products."""
    left = " + ".join(substrates)
    right = " + ".join(product for product, _ in products)
    return f"{left} >> {right}".strip()


def _journal_entry(name: str | None) -> Any:
    """Return or create the ``journal.Entry`` named ``CODE/NUMBER``."""
    if not name:
        return None
    from journal.models import Entry, Notebook
    code, number = name.split("/", 1)
    notebook = Notebook.objects.get(code=code)
    return Entry.objects.get_or_create(
        notebook=notebook, number=int(number))[0]


def make_procedure(key: str = "OSDB-0002", *, title: str = "Aspirin",
                   revision: bool = True, **fields: Any) -> Any:
    """Create a ``Procedure`` and, by default, its draft revision 1."""
    from collection.models import Procedure
    from vocabulary.models import ReactionType
    values = {"key": key, "general": False}
    if "reaction_type" not in fields:
        values["reaction_type"] = ReactionType.objects.get(label="Acylation")
    procedure = Procedure.objects.create(**{**values, **fields})
    if revision:
        make_revision(procedure, number=1, title=title)
    return procedure


def make_revision(procedure: Any, number: int = 1, title: str = "Aspirin",
                  **fields: Any) -> Any:
    """Create a ``ProcedureRevision`` of ``procedure``."""
    from collection.models import ProcedureRevision
    return ProcedureRevision.objects.create(
        procedure=procedure, number=number, title=title, **fields)


def make_reagent(revision: Any, substance: Any, position: int = 1,
                 **fields: Any) -> Any:
    """Create a ``Reagent`` of ``revision``."""
    from collection.models import Reagent
    if isinstance(substance, str):
        substance = demo_substance(substance)
    return Reagent.objects.create(
        revision=revision, substance=substance, position=position, **fields)


def make_entry(procedure: Any, signature: str = "a >> b",
               position: int = 1, **fields: Any) -> Any:
    """Create a ``ScopeEntry`` of ``procedure``."""
    from collection.models import ScopeEntry
    return ScopeEntry.objects.create(
        procedure=procedure, signature=signature, position=position,
        **fields)


def make_entry_substance(entry: Any, substance: Any, role: str,
                         position: int = 1, **fields: Any) -> Any:
    """Create an ``EntrySubstance`` of ``entry``."""
    from collection.models import EntrySubstance
    if isinstance(substance, str):
        substance = demo_substance(substance)
    return EntrySubstance.objects.create(
        entry=entry, substance=substance, role=role,
        position=position, **fields)


def make_sequence(key: str = "SEQ-0001",
                  target: Any = "Acetylsalicylic acid",
                  **fields: Any) -> Any:
    """Create a ``Sequence`` directly without an import."""
    from collection.models import Sequence
    if isinstance(target, str):
        target = demo_substance(target)
    values = {"key": key, "title": "Aspirin from wintergreen",
              "target": target}
    return Sequence.objects.create(**{**values, **fields})


def make_step(sequence: Any, entry: Any, position: int = 1) -> Any:
    """Create a ``Step`` of ``sequence``."""
    from collection.models import Step
    return Step.objects.create(
        sequence=sequence, entry=entry, position=position)


def add_collection_procedure(spec: dict[str, Any]) -> Any:
    """Write a procedure, its revision 1, authors, scope entries and
    entry substances from ``spec``."""
    from vocabulary.models import Project, ReactionType
    project_label = spec.get("project")
    procedure = make_procedure(
        spec["key"],
        title=spec["title"],
        reaction_type=ReactionType.objects.get(label=spec["reaction_type"]),
        general=spec["general"],
        journal_entry=_journal_entry(spec.get("notebook")),
        project=(Project.objects.get(label=project_label)
                 if project_label else None),
    )
    revision = procedure.revisions.get(number=1)
    for pos, username in enumerate(DEMO_CREDITS.get(spec["key"], ()), 1):
        make_author(revision, username, position=pos)
    for pos, (substrates, products) in enumerate(spec["entries"], 1):
        entry = make_entry(
            procedure, signature_of(substrates, products), position=pos)
        for index, key in enumerate(substrates, 1):
            make_entry_substance(entry, key, "substrate", position=index)
        for index, (key, yield_percent) in enumerate(products, 1):
            make_entry_substance(
                entry, key, "product", position=index,
                yield_percent=yield_percent)
    return procedure


def add_collection_sequence(spec: dict[str, Any]) -> Any:
    """Write a sequence and its steps from ``spec``."""
    from collection.models import ScopeEntry
    sequence = make_sequence(
        spec["key"],
        title=spec["title"],
        target=spec["target"],
    )
    for pos, (proc_key, entry_pos) in enumerate(spec["steps"], 1):
        entry = ScopeEntry.objects.get(
            procedure__key=proc_key, position=entry_pos, withdrawn=False)
        make_step(sequence, entry, position=pos)
    return sequence


def seed_base_collection() -> None:
    """Populate the base procedures ``OSDB-0001`` to ``OSDB-0009`` and
    sequences ``SEQ-0001`` and ``SEQ-0002``."""
    for spec in _BASE_PROCEDURES:
        add_collection_procedure(spec)
    for spec in _BASE_SEQUENCES:
        add_collection_sequence(spec)


def add_longer_sequences() -> None:
    """Add ``OSDB-0990`` (makes ``Benzaldehyde`` from ``Acetone``),
    ``SEQ-0993`` (three steps) and ``SEQ-0994`` (two steps)."""
    from collection.models import Procedure
    title = "Zimtsäure in Stufen"
    if not Procedure.objects.filter(key="OSDB-0990").exists():
        add_collection_procedure({
            "key": "OSDB-0990",
            "title": "Zimtsäureethylester",
            "reaction_type": "Olefination",
            "general": False,
            "entries": [(["Acetone"], [("Benzaldehyde", 90.0)])],
        })
    add_collection_sequence({
        "key": "SEQ-0993",
        "title": title,
        "target": "(E)-Cinnamic acid",
        "steps": [("OSDB-0990", 1), ("OSDB-0007", 1), ("OSDB-0008", 1)],
    })
    add_collection_sequence({
        "key": "SEQ-0994",
        "title": title,
        "target": "(E)-Cinnamic acid",
        "steps": [("OSDB-0007", 1), ("OSDB-0008", 1)],
    })


def shorten_seq_0993() -> None:
    """Drop the first step of ``SEQ-0993`` and renumber the remaining
    steps."""
    from collection.models import Sequence
    sequence = Sequence.objects.get(key="SEQ-0993")
    steps = list(sequence.steps.order_by("position"))
    steps[0].delete()
    for pos, step in enumerate(steps[1:], 1):
        step.position = pos
        step.save(update_fields=["position"])


def retarget_seq_0993() -> None:
    """Make ``OSDB-0008`` list ``Ethyl (E)-cinnamate`` as a product too
    and retarget ``SEQ-0993`` to ``Ethyl (E)-cinnamate``."""
    from collection.models import ScopeEntry, Sequence
    entry = ScopeEntry.objects.get(
        procedure__key="OSDB-0008", position=1, withdrawn=False)
    make_entry_substance(
        entry, "Ethyl (E)-cinnamate", "product", position=2,
        yield_percent=50.0)
    Sequence.objects.filter(key="SEQ-0993").update(
        target=demo_substance("Ethyl (E)-cinnamate"))


def reorder_osdb_0001() -> None:
    """Put ``Acetic anhydride`` before ``Salicylic acid`` among the
    products of ``OSDB-0001``."""
    from collection.models import EntrySubstance, ScopeEntry
    entry = ScopeEntry.objects.get(
        procedure__key="OSDB-0001", position=1, withdrawn=False)
    products = list(EntrySubstance.objects.filter(
        entry=entry, role="product").order_by("-position"))
    for row in products:
        row.position += 1
        row.save(update_fields=["position"])
    make_entry_substance(
        entry, "Acetic anhydride", "product", position=1, yield_percent=50.0)


def withdraw(*idents: str) -> None:
    """Mark the named procedures and sequences as withdrawn."""
    from collection.models import Procedure, Sequence
    Procedure.objects.filter(key__in=idents).update(withdrawn=True)
    Sequence.objects.filter(key__in=idents).update(withdrawn=True)


def withdraw_entry(ident: str, position: int = 1) -> None:
    """Mark one scope entry as withdrawn and leave its procedure active."""
    from collection.models import ScopeEntry
    entry = ScopeEntry.objects.get(procedure__key=ident, position=position)
    entry.withdrawn = True
    entry.save(update_fields=["withdrawn"])


def change_entry(ident: str, entry_position: int = 1,
                 substrates: list[str] | None = None) -> Any:
    """Withdraw the active scope entry ``entry_position`` of ``ident``
    and replace it with one taking ``substrates`` (``Benzaldehyde`` by
    default), pointing sequence steps that used it to the new entry."""
    from django.db.models import Max

    from collection.models import Procedure, Step
    procedure = Procedure.objects.get(key=ident)
    old = procedure.entries.get(position=entry_position, withdrawn=False)
    products = [(row.substance, row.yield_percent)
                for row in old.substances.filter(role="product").order_by(
                    "position")]
    new_subs = substrates or ["Benzaldehyde"]
    max_pos = procedure.entries.aggregate(Max("position"))["position__max"]
    new_entry = make_entry(
        procedure, signature_of(
            new_subs, [(substance.name, share) for substance, share
                       in products]),
        position=(max_pos or 0) + 1)
    for pos, name in enumerate(new_subs, 1):
        make_entry_substance(new_entry, name, "substrate", position=pos)
    for pos, (substance, yield_percent) in enumerate(products, 1):
        make_entry_substance(
            new_entry, substance, "product", position=pos,
            yield_percent=yield_percent)
    old.withdrawn = True
    old.save(update_fields=["withdrawn"])
    Step.objects.filter(entry=old).update(entry=new_entry)
    return new_entry


# --- rows read back ---------------------------------------------------------


def rows(model: str) -> list[dict[str, Any]]:
    """Every row of the model ``model`` of the app ``collection``, by
    primary key, as a table of its columns."""
    from django.apps import apps
    return list(apps.get_model("collection", model).objects.order_by(
        "pk").values())


def author_rows() -> list[tuple[str, str, int]]:
    """The procedure, the user name and the position of every row of
    the revision authors, by procedure, revision and position."""
    from collection.models import RevisionAuthor
    return [(row.revision.procedure.key, row.user.username, row.position)
            for row in RevisionAuthor.objects.select_related(
                "revision__procedure", "user").order_by(
                    "revision__procedure__key", "revision__number",
                    "position")]


def authors_of(key: str, number: int = 1) -> list[str]:
    """The user names of the authors of revision ``number`` of the
    procedure ``key``, by position."""
    from collection.models import RevisionAuthor
    return [row.user.username for row in RevisionAuthor.objects.filter(
        revision__procedure__key=key, revision__number=number)
        .select_related("user").order_by("position")]


def make_author(revision: Any, username: str, position: int = 1,
                **fields: Any) -> Any:
    """The account ``username`` as an author of ``revision``."""
    from django.contrib.auth import get_user_model

    from collection.models import RevisionAuthor
    return RevisionAuthor.objects.create(
        revision=revision,
        user=get_user_model().objects.get(username=username),
        position=position, **fields)


def counts() -> dict[str, int]:
    """The number of rows of each model of the app ``collection``."""
    from django.apps import apps
    return {name: apps.get_model("collection", name).objects.count()
            for name in ("Procedure", "ProcedureRevision", "RevisionAuthor",
                         "Reagent", "ScopeEntry", "EntrySubstance",
                         "Sequence", "Step")}


def dump() -> dict[str, list[dict[str, Any]]]:
    """Every row of every model of the app ``collection``."""
    return {name: rows(name) for name in counts()}


def journal_of(key: str) -> tuple[str | None, str | None]:
    """The journal entry, written ``<code>/<number>``, and the project's
    English label that the procedure ``key`` names, each None for none."""
    from collection.models import Procedure
    found = Procedure.objects.select_related(
        "journal_entry__notebook", "project").get(key=key)
    return (None if found.journal_entry is None
            else str(found.journal_entry),
            None if found.project is None else found.project.label)


def entries_of(key: str) -> list[Any]:
    """The scope entries of the procedure ``key`` by position, the
    withdrawn ones too."""
    from collection.models import ScopeEntry
    return list(ScopeEntry.objects.filter(procedure__key=key)
                .order_by("position", "pk"))


def substances_of(entry: Any, role: str) -> list[tuple[str, Any]]:
    """The English name and yield of each substance of ``entry`` in
    ``role``, in their order."""
    from collection.models import EntrySubstance
    return [(row.substance.name, row.yield_percent)
            for row in EntrySubstance.objects.filter(
                entry=entry, role=role).order_by("position")]


def steps_of(key: str) -> list[tuple[str, int]]:
    """The procedure and the position of the entry each step of the
    sequence ``key`` names, in order."""
    from collection.models import Step
    return [(step.entry.procedure.key, step.entry.position)
            for step in Step.objects.filter(sequence__key=key)
            .order_by("position")]


def option_value(root: Any, field_name: str, *candidates: Any,
                 label: str | None = None) -> str:
    """The ``value`` of an ``<option>`` in ``<select name=field_name>``
    matching one of ``candidates`` or ``label``, or the first candidate
    as a string when ``root`` has no such select."""
    select = root.find("select", name=field_name) if root is not None else None
    if select is not None:
        options = select.find_all("option")
        cand_strs = [str(c) for c in candidates if c is not None]
        for cand in cand_strs:
            for opt in options:
                if opt.get("value") == cand:
                    return cand
        if label is not None:
            for opt in options:
                if opt.get("value") and label in opt.text():
                    return opt.get("value", "")
    return str(candidates[0]) if candidates else ""


def seen_value(root: Any) -> str:
    """Read the revision token from a form that is expected to expose it."""
    assert root is not None, "the page did not return the form"
    control = root.find("input", name="seen", type="hidden")
    assert control is not None and control.get("value"), "missing seen token"
    return control.get("value")


def entry_row_fields(root: Any) -> tuple[str, str]:
    """The product-substance select name and yield input name for row 0
    in an entry form, falling back to ``product_0`` and ``yield_0``."""
    if root is not None:
        selects = [s for s in root.find_all("select")
                   if (s.get("name") or "").endswith("_0")]
        inputs = [i for i in root.find_all("input")
                  if (i.get("name") or "").endswith("_0")]
        if selects and inputs:
            return selects[0].get("name"), inputs[0].get("name")
    return "product_0", "yield_0"


# --- test cases -------------------------------------------------------------


class CollectionCase(TestCase):
    """A test case whose database holds the demo registry and the demo
    accounts and notebooks."""

    @classmethod
    def setUpTestData(cls) -> None:
        load_demo_registry()
        make_demo_accounts()
        make_demo_notebooks()
