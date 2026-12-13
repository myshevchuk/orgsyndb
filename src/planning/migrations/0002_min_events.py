"""Rename the demand-event threshold and its history column."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


def threshold_field() -> models.IntegerField:
    """Return the demand-event threshold field in this migration."""
    return models.IntegerField(
        "Minimum demand events",
        default=6,
        validators=[MinValueValidator(3), MaxValueValidator(100)],
        help_text=(
            "The demand-event model requires this many events. With fewer, "
            "the quarterly totals give a rough forecast."
        ),
    )


class Migration(migrations.Migration):
    dependencies = [("planning", "0001_initial")]

    operations = [
        migrations.RenameField("parameters", "min_orders", "min_events"),
        migrations.RenameField(
            "historicalparameters", "min_orders", "min_events"
        ),
        migrations.AlterField("parameters", "min_events", threshold_field()),
        migrations.AlterField(
            "historicalparameters", "min_events", threshold_field()
        ),
    ]
