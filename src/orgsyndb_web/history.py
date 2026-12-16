"""The change history the application's records keep."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from django.db import models
from django.utils import formats
from django.utils.translation import gettext as _
from simple_history.models import HistoricalRecords


@dataclass(frozen=True)
class Change:
    """A changed field's label and its old and new values as text."""

    label: str
    old: str
    new: str


@dataclass(frozen=True)
class Entry:
    """A history record with a time, optional author and heading.

    CREATED marks a creation. CHANGES lists the field changes.
    """

    time: datetime
    user: Any
    heading: str
    created: bool
    changes: list[Change]


class RecordedHistory(HistoricalRecords):
    """A change history whose records are ordered as they were recorded,
    newest first, whatever their times say."""

    def get_meta_options(self, model: type[models.Model]) -> dict[str, Any]:
        """Return the options of the historical model's Meta, ordered by
        the record's ID."""
        options = super().get_meta_options(model)
        options["ordering"] = ("-history_id",)
        options["get_latest_by"] = "history_id"
        return options


def shown(value: Any) -> str:
    """Return VALUE as a history shows it, in the active language: none
    or an empty text as ``–``, a truth value as yes or no, a date in the
    language's format, anything else as its text."""
    if value is None or value == "":
        return "–"
    if isinstance(value, bool):
        return _("yes") if value else _("no")
    if isinstance(value, date):
        return formats.date_format(value)
    return str(value)


def stored(row: Any, field: models.Field) -> Any:
    """Return the value of FIELD as the history record ROW stores it, a
    relation by the ID of its record."""
    return getattr(row, field.attname)


def field_changes(before: Any, row: Any, fields: Iterable[models.Field],
                  text: Callable[[Any, models.Field], str],
                  value: Callable[[Any, models.Field], Any] = stored
                  ) -> list[Change]:
    """Return the changes from the history record BEFORE to ROW: one for
    each of FIELDS, in order, whose VALUE differs between them, labelled
    by the field's name and showing each record's value as TEXT gives
    it."""
    return [Change(label=str(field.verbose_name), old=text(before, field),
                   new=text(row, field))
            for field in fields if value(before, field) != value(row, field)]


def ids_of(rows: Iterable[Any], attname: str) -> set[Any]:
    """Return the IDs that the records ROWS hold in ATTNAME, without
    none."""
    return {getattr(row, attname) for row in rows} - {None}


def newest_first(found: Iterable[tuple[tuple[Any, ...], Entry]]
                 ) -> list[Entry]:
    """Return the entries of FOUND, pairs of a sort key and an entry,
    from the greatest key to the least."""
    return [entry for _key, entry in sorted(found, key=lambda pair: pair[0],
                                            reverse=True)]
