"""The task page's history of task work, newest first."""

from datetime import date
from typing import Any

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import formats
from django.utils.translation import gettext as _

from collection.models import ScopeEntry, Sequence
from inventory.models import Batch, Item
from journal.models import Entry as JournalEntry
from orgsyndb_web.history import Change, Entry
from registry.models import Substance
from tasks.models import (ChecklistItem, Priority, Subtask, SubtaskKind, Task,
                          TaskStep, WorkStatus)

FIELDS = ["substance", "priority", "assignee", "started", "ended",
          "sequence", "start_step",
          "cancelled", "failed", "note"]
STEP_FIELDS = ["position", "entry", "status", "done_on", "journal_entry"]
SUBTASK_FIELDS = ["step", "parent", "kind", "title", "status", "done_on",
                  "assignee", "note", "batch", "reference", "item", "count"]
CHECK_FIELDS = ["step", "subtask", "text", "done_on", "done_by"]


def shown(name: str, value: Any, names: dict[str, dict[Any, str]]) -> str:
    """Return VALUE of the field NAME of a task or a step as the history
    shows it, in the active language. NAMES maps the IDs of the
    accounts, substances, sequences, scope entries and journal
    entries the records name, under ``assignee``, ``substance``,
    ``sequence``, ``entry`` and ``journal_entry``,
    to the text that shows each."""
    if value is None or value == "":
        return "–"
    if name in names:
        return names[name].get(value, str(value))
    if name == "priority":
        return str(Priority(value).label) if value in Priority.values \
            else str(value)
    if name == "status" and value in WorkStatus.values:
        return str(WorkStatus(value).label)
    if name == "kind" and value in SubtaskKind.values:
        return str(SubtaskKind(value).label)
    if isinstance(value, bool):
        return _("yes") if value else _("no")
    if isinstance(value, date):
        return formats.date_format(value)
    return str(value)


def _names(records: list[Any], steps: list[Any]) -> dict[str, dict]:
    """Return the texts that show the records the task's RECORDS and
    its STEPS' records name, as ``shown`` takes them."""

    def ids(rows: list[Any], attname: str) -> set[Any]:
        return {getattr(row, attname) for row in rows} - {None}

    users = get_user_model().objects.in_bulk(ids(records, "assignee_id"))
    entries = ScopeEntry.objects.select_related("procedure").in_bulk(
        ids(steps, "entry_id"))
    substances = Substance.objects.only("name", "name_de").in_bulk(
        ids(records, "substance_id"))
    return {
        "assignee": {pk: user.initials for pk, user in users.items()},
        "substance": {pk: str(found) for pk, found in substances.items()},
        "sequence": dict(Sequence.objects.filter(
            pk__in=ids(records, "sequence_id")).values_list("pk", "key")),
        "entry": {pk: str(entry) for pk, entry in entries.items()},
        "journal_entry": {pk: str(found) for pk, found in
                          JournalEntry.objects.select_related(
                              "notebook").in_bulk(
                                  ids(steps, "journal_entry_id")).items()},
    }


def _changes(record: Any, before: Any, fields: list[Any],
             names: dict[str, dict]) -> list[Change]:
    """Return the changes of the history RECORD from the record BEFORE
    it in the FIELDS given."""
    return [Change(label=str(field.verbose_name),
                   old=shown(field.name, getattr(before, field.attname),
                             names),
                   new=shown(field.name, getattr(record, field.attname),
                             names))
            for field in fields
            if getattr(before, field.attname)
            != getattr(record, field.attname)]


def history_entries(task: Task) -> list[Entry]:
    """Return TASK's history with stages, subtasks and checks, newest first.

    A record that created the task or a step has no changes. A later
    record of the task lists the fields whose values differ from its
    record before, and a later record of a step likewise, under the
    heading ``Step <n>`` in the active language; a record that changes
    no field is left out. A step's removal is headed ``Step <n>
    removed``. Of records made at one moment, the steps' count as the
    newer.
    """
    records = list(task.history.select_related("history_user")
                   .order_by("history_id"))
    steps = list(TaskStep.history.filter(task_id=task.pk)
                 .select_related("history_user").order_by("history_id"))
    subtasks = list(Subtask.history.filter(task_id=task.pk)
                    .select_related("history_user").order_by("history_id"))
    step_ids = {row.id for row in steps}
    subtask_ids = {row.id for row in subtasks}
    checks = list(ChecklistItem.history.filter(
        Q(step_id__in=step_ids) | Q(subtask_id__in=subtask_ids))
        .select_related("history_user").order_by("history_id"))
    names = _names(records, steps)
    accounts = get_user_model().objects.in_bulk(
        {row.assignee_id for row in subtasks if row.assignee_id}
        | {row.done_by_id for row in checks if row.done_by_id})
    initials = {pk: user.initials for pk, user in accounts.items()}
    names["assignee"].update(initials)
    names["done_by"] = initials
    names["batch"] = dict(Batch.objects.filter(
        pk__in={row.batch_id for row in subtasks if row.batch_id}
    ).values_list("pk", "number"))
    names["item"] = {item.pk: str(item) for item in
                     Item.objects.filter(pk__in={row.item_id for row in
                                                  subtasks if row.item_id})
                     .select_related("article__substance")}
    names["step"] = {row.id: _("Step %(position)s") % {
        "position": row.position} for row in steps}
    names["subtask"] = names["parent"] = {
        row.id: row.title or str(SubtaskKind(row.kind).label)
        for row in subtasks
    }
    fields = [Task._meta.get_field(name) for name in FIELDS]
    step_fields = [TaskStep._meta.get_field(name) for name in STEP_FIELDS]
    found: list[tuple[tuple[Any, ...], Entry]] = []
    for number, record in enumerate(records):
        changes = [] if not number else _changes(
            record, records[number - 1], fields, names)
        if number and not changes:
            continue
        found.append(((record.history_date, 0, record.history_id), Entry(
            time=record.history_date, user=record.history_user,
            heading="", created=record.history_type == "+",
            changes=changes)))
    last: dict[Any, Any] = {}
    for record in steps:
        before = last.get(record.id)
        last[record.id] = record
        if record.history_type == "-":
            heading = _("Step %(position)s removed") % {
                "position": record.position}
            changes = []
        else:
            heading = _("Step %(position)s") % {"position": record.position}
            changes = [] if before is None else _changes(
                record, before, step_fields, names)
            if before is not None and record.history_type == "~" \
                    and not changes:
                continue
        found.append(((record.history_date, 1, record.history_id), Entry(
            time=record.history_date, user=record.history_user,
            heading=heading, created=record.history_type == "+",
            changes=changes)))
    for rank, (rows, model, field_names) in enumerate((
            (subtasks, Subtask, SUBTASK_FIELDS),
            (checks, ChecklistItem, CHECK_FIELDS)), start=2):
        fields = [model._meta.get_field(name) for name in field_names]
        previous = {}
        for record in rows:
            before = previous.get(record.id)
            previous[record.id] = record
            if model is Subtask:
                label = record.title or str(SubtaskKind(record.kind).label)
                parent = (names["step"].get(record.step_id)
                          or names["parent"].get(record.parent_id))
            else:
                label = record.text
                parent = (names["step"].get(record.step_id)
                          or names["subtask"].get(record.subtask_id))
            heading = f"{parent} · {label}" if parent else label
            if record.history_type == "-":
                heading = _("%(label)s removed") % {"label": heading}
            changes = [] if before is None else _changes(
                record, before, fields, names)
            if record.history_type == "~" and not changes:
                continue
            order = (record.history_date, rank, record.history_id)
            found.append((order, Entry(
                time=record.history_date, user=record.history_user,
                heading=heading, created=record.history_type == "+",
                changes=changes)))
    return [entry for _key, entry in sorted(found, key=lambda pair: pair[0],
                                            reverse=True)]
