"""Rename the stage links on batches and vessel withdrawals."""

from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0019_alter_articlecategory_options_and_more"),
        ("tasks", "0012_orders_stages_and_tasks"),
    ]

    operations = [
        migrations.RenameField("batch", "task_step", "stage"),
        migrations.RenameField("historicalbatch", "task_step", "stage"),
        migrations.RenameField("vesselmovement", "task_step", "stage"),
        migrations.AlterField(
            "batch",
            "stage",
            models.ForeignKey(
                "tasks.Stage",
                on_delete=models.PROTECT,
                related_name="batches",
                null=True,
                blank=True,
                verbose_name="Made by stage",
            ),
        ),
        migrations.AlterField(
            "historicalbatch",
            "stage",
            models.ForeignKey(
                "tasks.Stage",
                on_delete=models.DO_NOTHING,
                related_name="+",
                db_constraint=False,
                null=True,
                blank=True,
                verbose_name="Made by stage",
            ),
        ),
        migrations.AlterField(
            "vesselmovement",
            "stage",
            models.ForeignKey(
                "tasks.Stage",
                on_delete=models.PROTECT,
                related_name="vessel_movements",
                null=True,
                blank=True,
                verbose_name="stage",
            ),
        ),
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    "ALTER TABLE inventory_vesselmovement RENAME CONSTRAINT "
                    "inventory_vesselmovement_withdrawal_step TO "
                    "inventory_vesselmovement_withdrawal_stage",
                    "ALTER TABLE inventory_vesselmovement RENAME CONSTRAINT "
                    "inventory_vesselmovement_withdrawal_stage TO "
                    "inventory_vesselmovement_withdrawal_step",
                ),
            ],
            state_operations=[
                migrations.RemoveConstraint(
                    "vesselmovement",
                    "inventory_vesselmovement_withdrawal_step",
                ),
                migrations.AddConstraint(
                    "vesselmovement",
                    models.CheckConstraint(
                        condition=Q(kind="withdrawal", stage__isnull=False)
                        | (~Q(kind="withdrawal") & Q(stage__isnull=True)),
                        name="inventory_vesselmovement_withdrawal_stage",
                    ),
                ),
            ],
        ),
    ]
