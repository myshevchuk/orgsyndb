"""Orders in the admin, for corrections by staff."""

from typing import Any

from django.contrib import admin
from django.contrib.admin.utils import unquote
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q, QuerySet
from django.forms import ModelForm
from django.http import HttpRequest, HttpResponse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from simple_history.admin import SimpleHistoryAdmin

from inventory.bookings import (FlaskRestRefused, Rest, book_flask_closure,
                                check_flask_closure)
from orgsyndb_web.admin import NoAddInline, NoRevertHistoryAdmin
from tasks.closing import amounts
from tasks.models import (CLOSED_STATES, Priority, State, Order, Stage,
                          WorkStatus)
from tasks.stages import finish_stages


class OrderAdminForm(ModelForm):
    """Validate an admin closure while the order row is locked."""

    closing_rests: list[Rest] | None = None

    class Meta:
        model = Order
        fields = "__all__"

    def clean(self) -> dict[str, Any]:
        """Refuse a closure with large or unconfirmed flask rests."""
        cleaned = super().clean()
        if (self.instance.pk is not None
                and self.instance.state not in CLOSED_STATES):
            outcome = Order(ended=cleaned.get("ended"),
                            failed=cleaned.get("failed", False),
                            cancelled=cleaned.get("cancelled", False)).state
            if outcome == State.ENDED:
                self.closing_rests = check_flask_closure(
                    self.instance, outcome, None)
            elif outcome in CLOSED_STATES:
                try:
                    self.closing_rests = check_flask_closure(
                        self.instance, outcome, None)
                except FlaskRestRefused as refused:
                    raise ValidationError(
                        _("Dispose of what these flasks hold with "
                          "Entsorgen before closing the order: "
                          "%(amounts)s.")
                        % {"amounts": amounts(refused.rests)}) from None
        return cleaned


class StageInline(NoAddInline, admin.TabularInline):
    """An order's stages, by position, with the day each was done."""

    model = Stage
    fields = ("position", "entry", "name", "status", "done_on")
    readonly_fields = fields
    ordering = ("position",)
    extra = 0
    can_delete = False


class EnteredPriorityFilter(admin.SimpleListFilter):
    """Filter orders by their stored priority, including unset values."""

    title = _("Priority")
    parameter_name = "priority"

    def lookups(self, request: HttpRequest,
                model_admin: admin.ModelAdmin) -> list[tuple[str, Any]]:
        return [*Priority.choices, ("none", "–")]

    def queryset(self, request: HttpRequest,
                 queryset: QuerySet[Order]) -> QuerySet[Order]:
        value = self.value()
        if value == "none":
            return queryset.filter(priority__isnull=True)
        if value in Priority.values:
            return queryset.filter(priority=value)
        return queryset


@admin.register(Order)
class OrderAdmin(NoRevertHistoryAdmin, SimpleHistoryAdmin):
    form = OrderAdminForm
    list_display = ("number", "substance", "entered_priority", "assignee",
                    "started", "ended", "progress_shown",
                    "cancelled", "failed")
    list_filter = (EnteredPriorityFilter, "cancelled", "failed")
    list_select_related = ("substance", "assignee")
    search_fields = ("number", "substance__name",
                     "substance__name_de", "tasks__batches__number")
    ordering = ("id",)
    readonly_fields = ("number", "sequence", "start_step", "created_by",
                       "created_at")
    inlines = (StageInline,)

    @admin.display(description=_("Priority"), ordering="priority",
                   empty_value="–")
    def entered_priority(self, order: Order) -> str | None:
        """Return the entered priority label of ORDER, or None if unset."""
        return str(Priority(order.priority).label) if order.priority else None

    def get_queryset(self, request: HttpRequest) -> QuerySet[Order]:
        return super().get_queryset(request).annotate(
            _stages_total=Count("stages"),
            _stages_done=Count(
                "stages", filter=Q(stages__status=WorkStatus.DONE)),
        )

    @admin.display(description=_("Progress"))
    def progress_shown(self, order: Order) -> str:
        """Return the stages of ORDER done and its stages, as ``2/5``, or
        ``–`` without stages."""
        total = getattr(order, "_stages_total", None)
        if total is None:
            done, total = order.stage_counts
        else:
            done = order._stages_done
        return f"{done}/{total}" if total else "–"

    def changeform_view(self, request: HttpRequest,
                        object_id: str | None = None, form_url: str = "",
                        extra_context: dict[str, Any] | None = None
                        ) -> HttpResponse:
        """Show or save the change form of an order.

        A posted change form of an existing order is validated and saved
        in one transaction that holds the order's row lock, so that its
        end, failure and substance are checked against the batches
        recorded up to that moment, and a batch recorded meanwhile
        refuses the save at the field.
        """
        with transaction.atomic():
            if request.method == "POST" and object_id is not None:
                try:
                    list(Order.objects.select_for_update().filter(
                        pk=unquote(object_id)).values_list("pk", flat=True))
                except (ValueError, TypeError):
                    pass
            return super().changeform_view(request, object_id, form_url,
                                           extra_context)

    def save_model(self, request: HttpRequest, obj: Order,
                   form: OrderAdminForm, change: bool) -> None:
        """Save OBJ and book the flask rests approved by FORM."""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        if form.closing_rests is not None and obj.state == State.ENDED:
            finish_stages(obj, timezone.localdate(), request.user)
        if form.closing_rests:
            book_flask_closure(request.user, obj, obj.state,
                               form.closing_rests)
