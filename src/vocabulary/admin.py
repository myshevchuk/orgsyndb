"""The vocabularies in the admin, for corrections by staff.

An invalid parent is refused by the term's validation. A referenced
term cannot be deleted.
"""

from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from orgsyndb_web.admin import NoRevertHistoryAdmin
from vocabulary.models import ChemicalClass, Group, Project, ReactionType


class TermAdmin(NoRevertHistoryAdmin, SimpleHistoryAdmin):
    list_display = ("label", "label_de")
    search_fields = ("label", "label_de")
    ordering = ("label", "id")


class TreeTermAdmin(TermAdmin):
    list_display = ("label", "label_de", "parent")


admin.site.register(ChemicalClass, TreeTermAdmin)
admin.site.register(Group, TreeTermAdmin)
admin.site.register(Project, TreeTermAdmin)
admin.site.register(ReactionType, TermAdmin)
