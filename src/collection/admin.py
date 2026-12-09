"""Read-only administration of procedures, revisions and sequences."""

from django.contrib import admin

from collection.models import (
    Procedure, ProcedureRevision, Reagent, RevisionAuthor, ScopeEntry,
    Sequence, Step,
)
from orgsyndb_web.admin import ReadOnlyAdmin, ReadOnlyInline


class AuthorInline(ReadOnlyInline, admin.TabularInline):
    model = RevisionAuthor
    fields = ("position", "user")


class ReagentInline(ReadOnlyInline, admin.TabularInline):
    model = Reagent
    fields = ("position", "substance", "amount", "unit", "note")


class EntryInline(ReadOnlyInline, admin.TabularInline):
    model = ScopeEntry
    fields = ("position", "signature", "withdrawn")


@admin.register(Procedure)
class ProcedureAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "shown_title", "reaction_type", "withdrawn")
    list_filter = ("withdrawn",)
    search_fields = ("key", "revisions__title")
    inlines = [EntryInline]


@admin.register(ProcedureRevision)
class RevisionAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("procedure", "number", "title", "checked_by", "checked_at")
    search_fields = ("procedure__key", "title")
    inlines = [AuthorInline, ReagentInline]


class StepInline(ReadOnlyInline, admin.TabularInline):
    model = Step
    fields = ("position", "entry")


@admin.register(Sequence)
class SequenceAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "title", "target", "withdrawn")
    list_filter = ("withdrawn",)
    search_fields = ("key", "title")
    inlines = [StepInline]
