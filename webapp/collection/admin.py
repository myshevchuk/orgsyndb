"""The imports, procedures with their authors, sequences and issued IDs
in the admin, for staff to read.

Only an accepted import, the ID path and ``adopt_ids`` write these
rows, so the admin shows them read-only: it adds, changes and deletes
none.
"""

from django.contrib import admin

from collection.models import (Import, IssuedId, Procedure,
                               ProcedureAuthor, ScopeEntry, Sequence, Step)
from orgsyndb_web.admin import ReadOnlyAdmin, ReadOnlyInline


@admin.register(Import)
class ImportAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("received_at", "short_commit", "trigger", "pushed_by",
                    "outcome", "release")
    list_filter = ("outcome", "trigger")
    list_select_related = ("pushed_by",)

    @admin.display(description="Commit")
    def short_commit(self, record: Import) -> str:
        """The first ten digits of RECORD's commit."""
        return record.commit[:10]


class AuthorInline(ReadOnlyInline, admin.TabularInline):
    model = ProcedureAuthor
    fields = ("position", "user")


class EntryInline(ReadOnlyInline, admin.TabularInline):
    model = ScopeEntry
    fields = ("position", "signature", "withdrawn")


@admin.register(Procedure)
class ProcedureAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "title", "source", "reaction_type", "withdrawn",
                    "last_import")
    list_filter = ("withdrawn", "source")
    search_fields = ("key", "title", "title_de")
    inlines = [AuthorInline, EntryInline]


class StepInline(ReadOnlyInline, admin.TabularInline):
    model = Step
    fields = ("position", "entry")


@admin.register(Sequence)
class SequenceAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "title", "target", "withdrawn", "last_import")
    list_filter = ("withdrawn",)
    search_fields = ("key", "title", "title_de")
    inlines = [StepInline]


@admin.register(IssuedId)
class IssuedIdAdmin(ReadOnlyAdmin, admin.ModelAdmin):
    list_display = ("key", "user", "issued_at")
    list_select_related = ("user",)
    search_fields = ("key", "user__username")
