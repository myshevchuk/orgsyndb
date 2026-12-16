"""Change history for procedures, their draft revisions and sequences."""

from typing import Any

from django.db import models
from django.utils.translation import gettext as _

from collection.models import EntrySubstance, ScopeEntry
from orgsyndb_web.history import Entry, field_changes, newest_first, shown


def _shown_field(row: Any, field: models.Field) -> str:
    """Return FIELD of the history record ROW as the history shows it, a
    relation by its record's text."""
    return shown(getattr(row, field.name))


def _events(records: Any, rank: int, heading: Any = lambda record: "",
            exclude: tuple[str, ...] = (),
            select_related: tuple[str, ...] = ()
            ) -> list[tuple[tuple[Any, ...], Entry]]:
    fields = [field for field in records.model.instance_type._meta.fields
              if not field.primary_key and field.name not in exclude]
    relations = [field.name for field in fields if field.is_relation]
    before = {}
    events = []
    for row in records.select_related(
            "history_user", *relations, *select_related).order_by(
            "history_id"):
        label = heading(row)
        changes = []
        prior = before.get(row.id)
        if row.history_type == "-":
            label = _("%(subject)s removed") % {"subject": label}
        elif prior:
            changes = field_changes(prior, row, fields, _shown_field)
        if changes or row.history_type != "~":
            events.append(((row.history_date, rank, row.history_id), Entry(
                row.history_date, row.history_user, label,
                row.history_type == "+", changes)))
        before[row.id] = row
    return events


def _position(position: int) -> str:
    return _("Entry %(position)s") % {"position": position}


def _entry_history(row: Any) -> str:
    return _position(row.entry.position)


def history_for(record: models.Model) -> list[Entry]:
    """Return RECORD's history and its subordinate rows' history, newest
    first."""
    from collection.models import (
        Procedure, ProcedureRevision, Reagent, RevisionAuthor, Sequence, Step,
    )

    events = _events(record.history, 0, exclude=("edited_at", "language"))
    if isinstance(record, Procedure):
        events += _events(
            ScopeEntry.history.filter(procedure_id=record.pk), 1,
            lambda row: _position(row.position), ("procedure",))
        events += _events(
            EntrySubstance.history.filter(entry__procedure_id=record.pk), 2,
            _entry_history, ("entry",))
    elif isinstance(record, ProcedureRevision):
        events += _events(
            RevisionAuthor.history.filter(revision_id=record.pk), 1,
            lambda row: row.user.display_name, ("revision",))
        events += _events(
            Reagent.history.filter(revision_id=record.pk), 2,
            lambda row: row.substance.shown_name, ("revision",))
    elif isinstance(record, Sequence):
        events += _events(
            Step.history.filter(sequence_id=record.pk), 1,
            lambda row: _("Step %(position)s · %(key)s") % {
                "position": row.position, "key": row.entry.procedure.key},
            ("sequence",), select_related=("entry__procedure",))
    return newest_first(events)
