"""Shared admin history and permission mixins."""

from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse


class NoRevertHistoryAdmin:
    """Allow inspection of past versions in a history admin."""

    def revert_disabled(self, request: HttpRequest,
                        obj: Any = None) -> bool:
        """Return whether the history form disallows reverting OBJ."""
        return True

    def history_form_view(self, request: HttpRequest, object_id: str,
                          version_id: str,
                          extra_context: dict[str, Any] | None = None
                          ) -> HttpResponse:
        """Show VERSION_ID of OBJECT_ID. Raise PermissionDenied on POST."""
        if request.method == "POST":
            raise PermissionDenied
        return super().history_form_view(request, object_id, version_id,
                                         extra_context)


class NoAddAdmin:
    """Deny permission to add a record in the admin."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False


class NoDeleteAdmin:
    """Deny permission to delete a record in the admin."""

    def has_delete_permission(self, request: HttpRequest,
                              obj: Any = None) -> bool:
        return False


class ReadOnlyAdmin(NoAddAdmin, NoDeleteAdmin):
    """Deny add, change and delete permissions in the admin."""

    def has_change_permission(self, request: HttpRequest,
                              obj: Any = None) -> bool:
        return False


class NoAddInline:
    """Deny permission to add a row in an admin inline."""

    def has_add_permission(self, request: HttpRequest,
                           obj: Any = None) -> bool:
        return False


class ReadOnlyInline(NoAddInline):
    """Show existing inline rows with editing and deletion controls off."""

    extra = 0
    can_delete = False

    def has_change_permission(self, request: HttpRequest,
                              obj: Any = None) -> bool:
        return False
