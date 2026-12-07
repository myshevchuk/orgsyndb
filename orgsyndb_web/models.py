"""Lab settings and their change history."""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class Setting(models.Model):
    """A lab-wide or personal override of a setting's default."""

    key = models.CharField(max_length=100)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.CASCADE, related_name="lab_settings")
    value = models.TextField(blank=True)
    history = HistoricalRecords()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["key"], condition=models.Q(user__isnull=True),
                name="orgsyndb_web_setting_global_key"),
            models.UniqueConstraint(
                fields=["key", "user"],
                condition=models.Q(user__isnull=False),
                name="orgsyndb_web_setting_user_key"),
        ]
