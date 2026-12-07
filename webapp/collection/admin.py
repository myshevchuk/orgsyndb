"""Read-only administration of procedures and sequences."""

from django.contrib import admin

from collection.models import (Procedure, ProcedureAuthor, ScopeEntry,
                               Sequence, Step)
from orgsyndb_web.admin import ReadOnlyAdmin, ReadOnlyInline


class AuthorInline(ReadOnlyInline, admin.TabularInline):
    model = ProcedureAuthor
    fields = ("position", "user")


class EntryInline(ReadOnlyInline, admin.TabularInline):
    model = ScopeEntry
    fields = ("position", "signature", "withdrawn")


@admin.register(Procedure)
class ProcedureAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "title", "reaction_type", "withdrawn")
    list_filter = ("withdrawn",)
    search_fields = ("key", "title", "title_de")
    inlines = [AuthorInline, EntryInline]


class StepInline(ReadOnlyInline, admin.TabularInline):
    model = Step
    fields = ("position", "entry")


@admin.register(Sequence)
class SequenceAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "title", "target", "withdrawn")
    list_filter = ("withdrawn",)
    search_fields = ("key", "title", "title_de")
    inlines = [StepInline]
