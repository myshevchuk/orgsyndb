import simple_history.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orgsyndb_web", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.DeleteModel("HistoricalSetting"),
        migrations.DeleteModel("Setting"),
        migrations.CreateModel(
            name="Setting",
            fields=[
                ("id", models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False,
                    verbose_name="ID")),
                ("key", models.CharField(max_length=100)),
                ("user", models.ForeignKey(
                    settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                    blank=True, null=True, related_name="lab_settings")),
                ("value", models.TextField(blank=True)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=["key"], condition=models.Q(user__isnull=True),
                        name="orgsyndb_web_setting_global_key"),
                    models.UniqueConstraint(
                        fields=["key", "user"],
                        condition=models.Q(user__isnull=False),
                        name="orgsyndb_web_setting_user_key"),
                ],
            },
        ),
        migrations.CreateModel(
            name="HistoricalSetting",
            fields=[
                ("id", models.BigIntegerField(
                    auto_created=True, blank=True, db_index=True,
                    verbose_name="ID")),
                ("key", models.CharField(max_length=100)),
                ("value", models.TextField(blank=True)),
                ("user", models.ForeignKey(
                    settings.AUTH_USER_MODEL, on_delete=models.DO_NOTHING,
                    blank=True, null=True, related_name="+",
                    db_constraint=False)),
                ("history_id", models.AutoField(
                    primary_key=True, serialize=False)),
                ("history_date", models.DateTimeField(db_index=True)),
                ("history_change_reason", models.CharField(
                    max_length=100, null=True)),
                ("history_type", models.CharField(
                    max_length=1, choices=[
                        ("+", "Created"), ("~", "Changed"), ("-", "Deleted"),
                    ])),
                ("history_user", models.ForeignKey(
                    settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                    null=True, related_name="+")),
            ],
            options={
                "verbose_name": "historical setting",
                "verbose_name_plural": "historical settings",
                "ordering": ("-history_date", "-history_id"),
                "get_latest_by": ("history_date", "history_id"),
            },
            bases=(simple_history.models.HistoricalChanges, models.Model),
        ),
    ]
