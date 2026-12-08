"""Write the registry, notebooks, procedures and sequences of the demo."""

from decimal import Decimal

from django.db import models

from accounts.models import User
from collection.models import (EntrySubstance, Procedure, ProcedureRevision,
                               Reagent, RevisionAuthor, Role, ScopeEntry,
                               Sequence, Step)
from demo import procedures, registry
from demo.registry import DemoSubstance
from inventory.models import Article
from journal.entries import entry_for
from journal.models import Notebook
from registry.models import Substance, SubstanceClass
from vocabulary.models import (ChemicalClass, Group, Project, ReactionType,
                               is_tree)

TERM_MODELS = {
    "chemical-classes": ChemicalClass,
    "inventory-groups": Group,
    "projects": Project,
    "reaction-types": ReactionType,
}
SUBSTANCE_TEXTS = ("name", "name_de", "short_name", "formula", "smiles",
                   "molfile", "cas", "note")


def _save[Record: models.Model](record: Record) -> Record:
    """Validate and save RECORD, raising ValidationError for bad data."""
    record.full_clean()
    record.save()
    return record


def write_registry(users: dict[str, User], author: User
                   ) -> dict[DemoSubstance, Substance]:
    """Write the demo registry and notebooks with history by AUTHOR.

    USERS maps owners' user names to their accounts. Return the saved
    substances by their demo records. The caller provides the transaction
    and an empty registry. Raise ValidationError for invalid demo records.
    """
    terms: dict[str, dict[str, models.Model]] = {}
    for slug, model in TERM_MODELS.items():
        by_key = terms[slug] = {}
        for row in registry.VOCABULARIES[slug]:
            term = model(key=row["key"], label=row["label"],
                         label_de=row["label_de"] or "")
            if is_tree(model) and row["parent"] is not None:
                term.parent = by_key[row["parent"]]
            term._history_user = author
            by_key[term.key] = _save(term)

    substances: dict[DemoSubstance, Substance] = {}
    for row in registry.SUBSTANCES:
        substance = Substance(
            group=terms["inventory-groups"][row.group],
            mw=Decimal(str(row.mw)) if row.mw is not None else None,
            mw_override=row.mw_override,
            **{field: getattr(row, field) or "" for field in SUBSTANCE_TEXTS})
        substance._history_user = author
        substances[row] = _save(substance)
        for key in sorted(set(row.chemical_classes)):
            membership = SubstanceClass(
                substance=substance,
                chemical_class=terms["chemical-classes"][key])
            membership._history_user = author
            _save(membership)
        if row.article_number:
            article = Article(substance=substance,
                              article_number=row.article_number)
            article._history_user = author
            _save(article)

    for row in registry.NOTEBOOKS:
        notebook = Notebook(code=row["code"], user=users[row["user"]])
        notebook._history_user = author
        _save(notebook)
    return substances


def write_procedures(users: dict[str, User], author: User,
                     substances: dict[DemoSubstance, Substance]) -> None:
    """Write the demo procedures and sequences with their related rows.

    USERS maps author names to their accounts. AUTHOR records the changes.
    SUBSTANCES maps demo substances to their saved records. The caller
    provides the transaction, registry and notebooks. Raise
    ValidationError for invalid demo records.
    """
    reaction_types = ReactionType.objects.in_bulk(field_name="key")
    projects = Project.objects.in_bulk(field_name="key")
    entries: dict[tuple[str, int], ScopeEntry] = {}

    def record[Record: models.Model](row: Record) -> Record:
        row._history_user = author
        return _save(row)

    for row in procedures.PROCEDURES:
        procedure = record(Procedure(
            key=row["id"], general=row["general"],
            reaction_type=reaction_types[row["reaction_type"]],
            project=projects[row["project"]] if row["project"] else None,
            journal_entry=entry_for(row["notebook"])
            if row["notebook"] else None))
        sections = row["sections"].copy()
        sections["procedure_text"] = sections.pop("procedure")
        revision = record(ProcedureRevision(
            procedure=procedure, number=1, title=row["title"],
            scale=row.get("scale", ""), working_time=row.get("working_time"),
            inert_atmosphere=row.get("inert_atmosphere", False), **sections))
        for position, name in enumerate(row["authors"], start=1):
            record(RevisionAuthor(revision=revision, user=users[name],
                                  position=position))
        for position, reagent in enumerate(row["reagents"], start=1):
            amount = reagent["amount"]
            record(Reagent(
                revision=revision, position=position,
                substance=substances[reagent["substance"]],
                amount=Decimal(str(amount)) if amount is not None else None,
                unit=reagent["unit"],
                note=reagent["note"]))
        for position, entry in enumerate(row["entries"], start=1):
            scope = entries[procedure.key, position] = record(ScopeEntry(
                procedure=procedure, signature=entry["signature"],
                position=position))
            for place, substrate in enumerate(entry["substrates"], start=1):
                record(EntrySubstance(
                    entry=scope, substance=substances[substrate],
                    position=place, role=Role.SUBSTRATE))
            for place, product in enumerate(entry["products"], start=1):
                record(EntrySubstance(
                    entry=scope, substance=substances[product["substance"]],
                    position=place, role=Role.PRODUCT,
                    yield_percent=product["yield_percent"]))

    for row in procedures.SEQUENCES:
        sequence = record(Sequence(
            key=row["id"], title=row["title"],
            target=substances[row["target"]]))
        for position, step in enumerate(row["steps"], start=1):
            record(Step(sequence=sequence, position=position,
                       entry=entries[step["procedure"], step["entry"] or 1]))
