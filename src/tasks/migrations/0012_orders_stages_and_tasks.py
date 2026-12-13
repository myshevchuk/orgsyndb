"""Rename the order, stage and task records and their history tables."""

from django.conf import settings
from django.db import migrations, models
from django.db.models import Q


RENAME_LEFTOVERS = r"""
DO $$
DECLARE
    item record;
BEGIN
    FOR item IN
        SELECT c.conrelid::regclass::text AS tab, c.conname AS name
        FROM pg_constraint c
        WHERE c.conrelid IN ('tasks_<table>'::regclass,
                             'tasks_historical<table>'::regclass)
          AND c.conname ~ '^tasks_(historical)?<old>_'
    LOOP
        EXECUTE format('ALTER TABLE %I RENAME CONSTRAINT %I TO %I',
                       item.tab, item.name,
                       regexp_replace(item.name,
                                      '^tasks_(historical)?<old>_',
                                      'tasks_\1<new>_'));
    END LOOP;
    FOR item IN
        SELECT i.indexrelid::regclass::text AS name
        FROM pg_index i
        WHERE i.indrelid IN ('tasks_<table>'::regclass,
                             'tasks_historical<table>'::regclass)
          AND i.indexrelid::regclass::text ~ '^tasks_(historical)?<old>_'
    LOOP
        EXECUTE format('ALTER INDEX %I RENAME TO %I', item.name,
                       regexp_replace(item.name,
                                      '^tasks_(historical)?<old>_',
                                      'tasks_\1<new>_'));
    END LOOP;
END $$;
"""


def leftovers(table: str, old: str, new: str) -> str:
    """SQL renaming the constraint and index names of ``tasks_<table>``
    and ``tasks_historical<table>`` that begin with ``tasks_<old>_`` or
    ``tasks_historical<old>_`` to begin with ``tasks_<new>_`` or
    ``tasks_historical<new>_``."""
    return (RENAME_LEFTOVERS.replace("<table>", table)
            .replace("<old>", old).replace("<new>", new))

class Migration(migrations.Migration):
    dependencies = [
        ("tasks", "0011_checklistitem_historicalchecklistitem_and_more"),
    ]

    operations = [
        migrations.RenameModel("Task", "Order"),
        migrations.RenameModel("HistoricalTask", "HistoricalOrder"),
        migrations.RenameModel("Subtask", "Task"),
        migrations.RenameModel("HistoricalSubtask", "HistoricalTask"),
        migrations.RenameModel("TaskStep", "Stage"),
        migrations.RenameModel("HistoricalTaskStep", "HistoricalStage"),
        migrations.RenameField("stage", "task", "order"),
        migrations.RenameField("historicalstage", "task", "order"),
        migrations.RenameField("task", "task", "order"),
        migrations.RenameField("historicaltask", "task", "order"),
        migrations.RenameField("task", "step", "stage"),
        migrations.RenameField("historicaltask", "step", "stage"),
        migrations.RenameField("checklistitem", "step", "stage"),
        migrations.RenameField("historicalchecklistitem", "step", "stage"),
        migrations.RenameField("checklistitem", "subtask", "task"),
        migrations.RenameField("historicalchecklistitem", "subtask", "task"),
        migrations.AlterModelOptions(
            "order",
            {
                "ordering": ["id"],
                "verbose_name": "order",
                "verbose_name_plural": "orders",
            },
        ),
        migrations.AlterModelOptions(
            "stage",
            {
                "ordering": ["order", "position"],
                "verbose_name": "stage",
                "verbose_name_plural": "stages",
            },
        ),
        migrations.AlterModelOptions(
            "task",
            {
                "ordering": ["position", "id"],
                "verbose_name": "task",
                "verbose_name_plural": "tasks",
            },
        ),
        migrations.AlterModelOptions(
            "historicalorder",
            {
                "verbose_name": "historical order",
                "verbose_name_plural": "historical orders",
                "ordering": ("-history_id",),
                "get_latest_by": "history_id",
            },
        ),
        migrations.AlterModelOptions(
            "historicalstage",
            {
                "verbose_name": "historical stage",
                "verbose_name_plural": "historical stages",
                "ordering": ("-history_id",),
                "get_latest_by": "history_id",
            },
        ),
        migrations.AlterModelOptions(
            "historicaltask",
            {
                "verbose_name": "historical task",
                "verbose_name_plural": "historical tasks",
                "ordering": ("-history_id",),
                "get_latest_by": "history_id",
            },
        ),
        migrations.AlterField(
            "order",
            "substance",
            models.ForeignKey(
                "registry.Substance",
                on_delete=models.PROTECT,
                related_name="orders",
                verbose_name="Substance",
            ),
        ),
        migrations.AlterField(
            "order",
            "sequence",
            models.ForeignKey(
                "collection.Sequence",
                on_delete=models.PROTECT,
                related_name="orders",
                null=True,
                blank=True,
                verbose_name="Sequence",
            ),
        ),
        migrations.AlterField(
            "order",
            "assignee",
            models.ForeignKey(
                settings.AUTH_USER_MODEL,
                on_delete=models.PROTECT,
                related_name="assigned_orders",
                null=True,
                blank=True,
                verbose_name="Assignee",
            ),
        ),
        migrations.AlterField(
            "order",
            "created_by",
            models.ForeignKey(
                settings.AUTH_USER_MODEL,
                on_delete=models.PROTECT,
                related_name="created_orders",
                verbose_name="Created by",
            ),
        ),
        migrations.AlterField(
            "stage",
            "order",
            models.ForeignKey(
                "tasks.Order",
                on_delete=models.CASCADE,
                related_name="stages",
                verbose_name="order",
            ),
        ),
        migrations.AlterField(
            "historicalstage",
            "order",
            models.ForeignKey(
                "tasks.Order",
                on_delete=models.DO_NOTHING,
                related_name="+",
                db_constraint=False,
                blank=True,
                null=True,
                verbose_name="order",
            ),
        ),
        migrations.AlterField(
            "stage",
            "journal_entry",
            models.ForeignKey(
                "journal.Entry",
                on_delete=models.PROTECT,
                related_name="stages",
                blank=True,
                null=True,
                verbose_name="Lab notebook",
            ),
        ),
        migrations.AlterField(
            "task",
            "order",
            models.ForeignKey(
                "tasks.Order", on_delete=models.CASCADE, related_name="tasks"
            ),
        ),
        migrations.AlterField(
            "task",
            "stage",
            models.ForeignKey(
                "tasks.Stage",
                on_delete=models.CASCADE,
                related_name="tasks",
                blank=True,
                null=True,
            ),
        ),
        migrations.AlterField(
            "task",
            "assignee",
            models.ForeignKey(
                settings.AUTH_USER_MODEL,
                on_delete=models.PROTECT,
                related_name="assigned_tasks",
                null=True,
                blank=True,
                verbose_name="Assignee",
            ),
        ),
        migrations.AlterField(
            "task",
            "kind",
            models.CharField(
                max_length=9,
                verbose_name="Task kind",
                choices=[
                    ("analytics", "Analytics"),
                    ("filling", "Filling"),
                    ("report", "Report"),
                    ("qc", "QC list"),
                    ("other", "Other"),
                ],
            ),
        ),
        migrations.AlterField(
            "historicaltask",
            "kind",
            models.CharField(
                max_length=9,
                verbose_name="Task kind",
                choices=[
                    ("analytics", "Analytics"),
                    ("filling", "Filling"),
                    ("report", "Report"),
                    ("qc", "QC list"),
                    ("other", "Other"),
                ],
            ),
        ),
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    "ALTER TABLE tasks_stage RENAME CONSTRAINT "
                    "tasks_taskstep_done_date TO tasks_stage_done_date",
                    "ALTER TABLE tasks_stage RENAME CONSTRAINT "
                    "tasks_stage_done_date TO tasks_taskstep_done_date",
                ),
                migrations.RunSQL(
                    "ALTER TABLE tasks_stage RENAME CONSTRAINT "
                    "tasks_taskstep_once TO tasks_stage_once",
                    "ALTER TABLE tasks_stage RENAME CONSTRAINT "
                    "tasks_stage_once TO tasks_taskstep_once",
                ),
                migrations.RunSQL(
                    "ALTER TABLE tasks_stage RENAME CONSTRAINT "
                    "tasks_taskstep_position TO tasks_stage_position",
                    "ALTER TABLE tasks_stage RENAME CONSTRAINT "
                    "tasks_stage_position TO tasks_taskstep_position",
                ),
                migrations.RunSQL(
                    "ALTER TABLE tasks_task RENAME CONSTRAINT "
                    "tasks_subtask_done_date TO tasks_task_done_date",
                    "ALTER TABLE tasks_task RENAME CONSTRAINT "
                    "tasks_task_done_date TO tasks_subtask_done_date",
                ),
                migrations.RunSQL(
                    "ALTER TABLE tasks_task RENAME CONSTRAINT "
                    "tasks_subtask_one_parent TO tasks_task_one_parent",
                    "ALTER TABLE tasks_task RENAME CONSTRAINT "
                    "tasks_task_one_parent TO tasks_subtask_one_parent",
                ),
                migrations.RunSQL(
                    "ALTER INDEX tasks_subtask_one_task_kind "
                    "RENAME TO tasks_task_one_order_kind",
                    "ALTER INDEX tasks_task_one_order_kind "
                    "RENAME TO tasks_subtask_one_task_kind",
                ),
            ],
            state_operations=[
                migrations.RemoveConstraint("stage", "tasks_taskstep_once"),
                migrations.RemoveConstraint(
                    "stage", "tasks_taskstep_position"
                ),
                migrations.RemoveConstraint(
                    "stage", "tasks_taskstep_done_date"
                ),
                migrations.RemoveConstraint(
                    "task", "tasks_subtask_one_parent"
                ),
                migrations.RemoveConstraint(
                    "task", "tasks_subtask_one_task_kind"
                ),
                migrations.RemoveConstraint("task", "tasks_subtask_done_date"),
                migrations.RemoveConstraint(
                    "checklistitem", "tasks_checklistitem_one_parent"
                ),
                migrations.AddConstraint(
                    "stage",
                    models.CheckConstraint(
                        condition=Q(status="done", done_on__isnull=False)
                        | (~Q(status="done") & Q(done_on__isnull=True)),
                        name="tasks_stage_done_date",
                    ),
                ),
                migrations.AddConstraint(
                    "stage",
                    models.UniqueConstraint(
                        fields=["order", "position"], name="tasks_stage_once"
                    ),
                ),
                migrations.AddConstraint(
                    "stage",
                    models.CheckConstraint(
                        condition=Q(position__gte=1),
                        name="tasks_stage_position",
                    ),
                ),
                migrations.AddConstraint(
                    "task",
                    models.CheckConstraint(
                        condition=Q(status="done", done_on__isnull=False)
                        | (~Q(status="done") & Q(done_on__isnull=True)),
                        name="tasks_task_done_date",
                    ),
                ),
                migrations.AddConstraint(
                    "task",
                    models.CheckConstraint(
                        condition=Q(stage__isnull=True)
                        | Q(parent__isnull=True),
                        name="tasks_task_one_parent",
                    ),
                ),
                migrations.AddConstraint(
                    "task",
                    models.UniqueConstraint(
                        fields=["order", "kind"],
                        condition=Q(
                            stage__isnull=True,
                            parent__isnull=True,
                            kind__in=("report", "qc"),
                        ),
                        name="tasks_task_one_order_kind",
                    ),
                ),
                migrations.AddConstraint(
                    "checklistitem",
                    models.CheckConstraint(
                        condition=Q(stage__isnull=False, task__isnull=True)
                        | Q(stage__isnull=True, task__isnull=False),
                        name="tasks_checklistitem_one_parent",
                    ),
                ),
            ],
        ),
        migrations.RunSQL(leftovers("order", "task", "order"),
                          leftovers("order", "order", "task")),
    ]
