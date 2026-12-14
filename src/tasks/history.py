"""The order page's history of order work, newest first."""

from collections import defaultdict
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
from tasks.models import (ChecklistItem, Priority, Task, TaskKind, Order,
                          Stage, WorkStatus)

FIELDS = ["substance", "priority", "assignee", "planned_start", "started",
          "ended", "sequence", "start_step", "cancelled", "failed", "note"]
STAGE_FIELDS = ["position", "entry", "name", "status", "done_on"]
TASK_FIELDS = ["stage", "parent", "kind", "title", "status", "done_on",
               "assignee", "note", "batch", "reference", "item", "count",
               "journal_entry"]
CHECK_FIELDS = ["stage", "task", "text", "done_on", "done_by"]


def shown(name: str, value: Any, names: dict[str, dict[Any, str]]) -> str:
    """Return VALUE of the field NAME of an order or a stage as the history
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
    if name == "kind" and value in TaskKind.values:
        return str(TaskKind(value).label)
    if isinstance(value, bool):
        return _("yes") if value else _("no")
    if isinstance(value, date):
        return formats.date_format(value)
    return str(value)


def _names(records: list[Any], stages: list[Any],
           tasks: list[Any]) -> dict[str, dict]:
    """Return labels for references in order, stage and task history."""

    def ids(rows: list[Any], attname: str) -> set[Any]:
        return {getattr(row, attname) for row in rows} - {None}

    users = get_user_model().objects.in_bulk(ids(records, "assignee_id"))
    entries = ScopeEntry.objects.select_related("procedure").in_bulk(
        ids(stages, "entry_id"))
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
                                  ids(tasks, "journal_entry_id")).items()},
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


def _run_labels(tasks: list[Any]) -> dict[int, str]:
    """Return labels by history ID for runs at each recorded position."""
    labels = {}
    stages = {}
    positions = defaultdict(dict)
    for row in tasks:
        if row.kind != TaskKind.RUN:
            continue
        if row.id in stages:
            del positions[stages.pop(row.id)][row.id]
        siblings = positions[row.stage_id]
        number = 1 + sum(
            (position, pk) < (row.position, row.id)
            for pk, position in siblings.items())
        labels[row.history_id] = row.title or _("Run %(number)s") % {
            "number": number}
        if row.history_type != "-":
            siblings[row.id] = row.position
            stages[row.id] = row.stage_id
    return labels


def history_entries(order: Order) -> list[Entry]:
    """Return ORDER's history with stages, tasks and checks, newest first.

    A record that created the order or a stage has no changes. A later
    record of the order lists the fields whose values differ from its
    record before, and a later record of a stage likewise, under the
    heading ``Stage <n>`` in the active language; a record that changes
    no field is left out. A stage's removal is headed ``Stage <n>
    removed``. Of records made at one moment, the stages' count as the
    newer.
    """
    records = list(order.history.select_related("history_user")
                   .order_by("history_id"))
    stages = list(Stage.history.filter(order_id=order.pk)
                  .select_related("history_user").order_by("history_id"))
    tasks = list(Task.history.filter(order_id=order.pk)
                 .select_related("history_user").order_by("history_id"))
    stage_ids = {row.id for row in stages}
    task_ids = {row.id for row in tasks}
    checks = list(ChecklistItem.history.filter(
        Q(stage_id__in=stage_ids) | Q(task_id__in=task_ids))
        .select_related("history_user").order_by("history_id"))
    names = _names(records, stages, tasks)
    accounts = get_user_model().objects.in_bulk(
        {row.assignee_id for row in tasks if row.assignee_id}
        | {row.done_by_id for row in checks if row.done_by_id})
    initials = {pk: user.initials for pk, user in accounts.items()}
    names["assignee"].update(initials)
    names["done_by"] = initials
    names["batch"] = dict(Batch.objects.filter(
        pk__in={row.batch_id for row in tasks if row.batch_id}
    ).values_list("pk", "number"))
    names["item"] = {item.pk: str(item) for item in
                     Item.objects.filter(pk__in={row.item_id for row in
                                                 tasks if row.item_id})
                     .select_related("article__substance")}
    names["stage"] = {row.id: _("Stage %(position)s") % {
        "position": row.position} for row in stages}
    run_labels = _run_labels(tasks)
    names["task"] = names["parent"] = {
        row.id: run_labels.get(row.history_id)
        or row.title or str(TaskKind(row.kind).label)
        for row in tasks
    }
    fields = [Order._meta.get_field(name) for name in FIELDS]
    stage_fields = [Stage._meta.get_field(name) for name in STAGE_FIELDS]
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
    for record in stages:
        before = last.get(record.id)
        last[record.id] = record
        if record.history_type == "-":
            heading = _("Stage %(position)s removed") % {
                "position": record.position}
            changes = []
        else:
            heading = _("Stage %(position)s") % {"position": record.position}
            changes = [] if before is None else _changes(
                record, before, stage_fields, names)
            if before is not None and record.history_type == "~" \
                    and not changes:
                continue
        found.append(((record.history_date, 1, record.history_id), Entry(
            time=record.history_date, user=record.history_user,
            heading=heading, created=record.history_type == "+",
            changes=changes)))
    for rank, (rows, model, field_names) in enumerate((
            (tasks, Task, TASK_FIELDS),
            (checks, ChecklistItem, CHECK_FIELDS)), start=2):
        fields = [model._meta.get_field(name) for name in field_names]
        previous = {}
        for record in rows:
            before = previous.get(record.id)
            previous[record.id] = record
            if model is Task:
                label = (run_labels.get(record.history_id) or record.title
                         or str(TaskKind(record.kind).label))
                parent = (names["stage"].get(record.stage_id)
                          or names["parent"].get(record.parent_id))
            else:
                label = record.text
                parent = (names["stage"].get(record.stage_id)
                          or names["task"].get(record.task_id))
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
