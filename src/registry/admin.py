"""The substances in the admin, for corrections by staff.

Staff edit chemical classes as inline rows and the molfile as text.
A substance that a record refers to cannot be deleted.
"""

from typing import Any

from django import forms
from django.contrib import admin
from django.db import models
from django.http import HttpRequest
from simple_history.admin import SimpleHistoryAdmin

from orgsyndb_web.admin import NoRevertHistoryAdmin
from registry.models import Substance, SubstanceClass


class SubstanceClassInline(admin.TabularInline):
    model = SubstanceClass
    extra = 0


@admin.register(Substance)
class SubstanceAdmin(NoRevertHistoryAdmin, SimpleHistoryAdmin):
    list_display = ("id", "name", "name_de", "short_name", "group")
    list_filter = ("group",)
    search_fields = ("name", "name_de", "short_name", "cas")
    inlines = [SubstanceClassInline]

    def formfield_for_dbfield(self, db_field: models.Field,
                              request: HttpRequest,
                              **kwargs: Any) -> forms.Field | None:
        """Return the form field of DB_FIELD; the molfile's keeps the
        blank lines and spaces at its ends, which a molfile's layout
        needs."""
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "molfile" and field is not None:
            field.strip = False
        return field
