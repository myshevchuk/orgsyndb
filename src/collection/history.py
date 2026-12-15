"""Change history for procedures, their draft revisions and sequences."""

from datetime import date
from typing import Any

from django.db import models
from django.utils import formats
from django.utils.translation import gettext as _

from collection.models import EntrySubstance, ScopeEntry
from orgsyndb_web.history import Change, Entry


def _shown(value: Any) -> str:
    if value is None or value == "":
        return "–"
    if isinstance(value, bool):
        return _("yes") if value else _("no")
    if isinstance(value, date):
        return formats.date_format(value)
    return str(value)


def _events(records: Any, heading: Any = lambda record: "",
            exclude: tuple[str, ...] = (),
            select_related: tuple[str, ...] = ()) -> list[Entry]:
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
            changes = [
                Change(str(field.verbose_name),
                       _shown(getattr(prior, field.name)),
                       _shown(getattr(row, field.name)))
                for field in fields
                if getattr(prior, field.attname) != getattr(row, field.attname)
            ]
        if changes or row.history_type != "~":
            events.append(Entry(row.history_date, row.history_user, label,
                                row.history_type == "+", changes))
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

    events = _events(record.history, exclude=("edited_at", "language"))
    if isinstance(record, Procedure):
        events += _events(
            ScopeEntry.history.filter(procedure_id=record.pk),
            lambda row: _position(row.position), ("procedure",))
        events += _events(
            EntrySubstance.history.filter(entry__procedure_id=record.pk),
            _entry_history, ("entry",))
    elif isinstance(record, ProcedureRevision):
        events += _events(
            RevisionAuthor.history.filter(revision_id=record.pk),
            lambda row: row.user.display_name, ("revision",))
        events += _events(
            Reagent.history.filter(revision_id=record.pk),
            lambda row: row.substance.shown_name, ("revision",))
    elif isinstance(record, Sequence):
        events += _events(
            Step.history.filter(sequence_id=record.pk),
            lambda row: _("Step %(position)s · %(key)s") % {
                "position": row.position, "key": row.entry.procedure.key},
            ("sequence",), select_related=("entry__procedure",))
    return sorted(reversed(events), key=lambda entry: entry.time, reverse=True)
