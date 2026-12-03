"""Application-wide settings and their change history."""

from django.db import models
from simple_history.models import HistoricalRecords


class Setting(models.Model):
    """An application-wide setting stored by key, overriding its default."""

    key = models.CharField(max_length=100, primary_key=True)
    value = models.TextField(blank=True)
    history = HistoricalRecords()
