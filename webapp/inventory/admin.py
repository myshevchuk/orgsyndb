"""The inventory in the admin, for corrections by staff.

Counts and amounts change only by bookings, so the admin shows
movements, the fixed fields and the quantities read-only, saves only
the fields it shows editable, restores no earlier version, adds no
record, and deletes no movement or delivery note. It deletes an article
only while it has no items, an item or a vessel only while its one
movement is the opening, and an item only while no delivery note has a
line of it. It deletes a batch only while no vessel, share, delivery
line or movement names it and no task step made it. An item's shares
show on its change page, read-only.
"""

from typing import Any

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Model, QuerySet
from django.forms import ModelForm
from django.http import HttpRequest, HttpResponse
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext_lazy as _
from simple_history.admin import SimpleHistoryAdmin

from inventory import bookings
from inventory.forms import number_holder
from inventory.models import (Article, ArticleCategory, Batch, DeliveryLine,
                              DeliveryNote, Item, Movement, Recipient,
                              StoragePlace, Supplier, Vessel, VesselMovement)


def deletable(record: Item | Vessel | Batch) -> bool:
    """Whether RECORD can be deleted: for an item or a vessel, that it
    has no movement but its opening and, for an item, no line of a
    delivery note; for a batch, that no vessel, share, delivery line or
    movement names it and no task step made it."""
    if isinstance(record, Batch):
        return record.task_step_id is None and not (
            record.vessels.exists() or record.stocks.exists()
            or record.delivery_lines.exists()
            or record.item_movements.exists())
    if record.movements.exclude(kind=Movement.Kind.OPENING).exists():
        return False
    return not (isinstance(record, Item) and record.delivery_lines.exists())


class RecordAdmin(SimpleHistoryAdmin):
    """The admin of a record whose counts, amounts and states change
    only by bookings: it shows the record's history but restores no
    version of it, and saves only the fields its form shows."""

    def revert_disabled(self, request: HttpRequest,
                        obj: Any = None) -> bool:
        return True

    def history_form_view(self, request: HttpRequest, object_id: str,
                          version_id: str,
                          extra_context: dict[str, Any] | None = None
                          ) -> HttpResponse:
        """Show an earlier version of the record; refuse a POST, which
        would restore it."""
        if request.method == "POST":
            raise PermissionDenied
        return super().history_form_view(request, object_id, version_id,
                                         extra_context)

    def save_model(self, request: HttpRequest, obj: Any, form: ModelForm,
                   change: bool) -> None:
        """Save the fields of FORM of OBJ, by the signed-in user."""
        obj._history_user = request.user
        obj.save(update_fields=list(form.fields))


class OpeningOnlyAdmin(RecordAdmin):
    """The admin of a record that may be deleted only while it passes
    ``deletable``: with its opening movement as its one movement, for an
    item or a vessel."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest,
                              obj: Any = None) -> bool:
        """Refuse to delete OBJ once it has a booking beyond its
        opening."""
        if obj is not None and not deletable(obj):
            return False
        return super().has_delete_permission(request, obj)

    def get_deleted_objects(self, objs: Any, request: HttpRequest
                            ) -> tuple[Any, ...]:
        """Return what deleting OBJS deletes, as the admin does, with the
        opening movements deleted alongside, and every record of OBJS
        that has a booking beyond its opening named as protected."""
        deleted, counts, needed, protected = super().get_deleted_objects(
            objs, request)
        movement = self.model._meta.get_field("movements").related_model
        needed = {name for name in needed
                  if str(name) != str(movement._meta.verbose_name)}
        blocked = [str(record) for record in objs if not deletable(record)]
        return deleted, counts, needed, [*protected, *blocked]

    def delete_model(self, request: HttpRequest, obj: Any) -> None:
        """Delete OBJ; refuse when it has a booking beyond its opening.

        The record is locked and checked in the transaction that deletes
        it, so a booking made after the page was shown stops the
        deletion."""
        self.delete_queryset(request, self.model.objects.filter(pk=obj.pk))

    def delete_queryset(self, request: HttpRequest,
                        queryset: QuerySet) -> None:
        """Delete the records of QUERYSET; refuse, deleting none, when
        one has a booking beyond its opening."""
        with transaction.atomic():
            records = list(queryset.select_for_update().order_by("pk"))
            if not all(deletable(record) for record in records):
                raise PermissionDenied
            super().delete_queryset(
                request, self.model.objects.filter(
                    pk__in=[record.pk for record in records]))


@admin.register(ArticleCategory, Recipient, Supplier)
class FlatTermAdmin(SimpleHistoryAdmin):
    """Flat inventory vocabularies, whose key is read-only once the term
    exists. A term named by a record cannot be deleted."""

    list_display = ("key", "label", "label_de")
    search_fields = ("key", "label", "label_de")
    ordering = ("key",)

    def get_readonly_fields(self, request: HttpRequest,
                            obj: Any = None) -> tuple[str, ...]:
        """Show the key read-only on the change page of OBJ."""
        fixed = tuple(super().get_readonly_fields(request, obj))
        return fixed if obj is None else ("key", *fixed)

    def get_deleted_objects(self, objs: Any, request: HttpRequest
                            ) -> tuple[Any, ...]:
        """Return what deleting OBJS deletes, showing protected records
        even when their own admins forbid deletion."""
        deleted, counts, needed, protected = super().get_deleted_objects(
            objs, request)
        if protected:
            needed = needed & {self.model._meta.verbose_name}
        return deleted, counts, needed, protected


@admin.register(StoragePlace)
class StoragePlaceAdmin(FlatTermAdmin):
    """Storage places, whose key is read-only once the place exists. A
    place named by an item, a vessel or a child place cannot be
    deleted."""

    list_display = ("key", "label", "label_de", "parent")
    list_select_related = ("parent__parent",)

    def formfield_for_foreignkey(self, db_field: Any, request: HttpRequest,
                                 **kwargs: Any) -> Any:
        if db_field.name == "parent":
            kwargs["queryset"] = StoragePlace.objects.select_related(
                "parent__parent")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Article)
class ArticleAdmin(RecordAdmin):
    """The articles, whose article number is editable only while an
    article has none and is then given by
    ``bookings.assign_article_number``, never by the form's own save. An
    article is deleted only while it has no items."""

    list_display = ("__str__", "article_number", "substance", "category")
    list_filter = ("category",)
    list_select_related = ("substance", "category")
    search_fields = ("article_number", "substance__key", "substance__name",
                     "substance__name_de")
    readonly_fields = ("substance",)

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def get_form(self, request: HttpRequest, obj: Any = None,
                 change: bool = False, **kwargs: Any) -> type[ModelForm]:
        """Return the change form, which refuses an article number
        another article has, as ``bookings.assign_article_number``
        does."""
        base = super().get_form(request, obj, change, **kwargs)

        class ArticleForm(base):  # type: ignore[valid-type, misc]
            def clean_article_number(self) -> str | None:
                number = (self.cleaned_data.get("article_number")
                          or "").strip() or None
                if number and bookings.number_taken(self.instance, number):
                    raise ValidationError(str(bookings.NUMBER_TAKEN))
                return number

        return ArticleForm

    def get_readonly_fields(self, request: HttpRequest,
                            obj: Any = None) -> tuple[str, ...]:
        fixed = tuple(super().get_readonly_fields(request, obj))
        if obj is None or obj.article_number is not None:
            return (*fixed, "article_number")
        return fixed

    def save_model(self, request: HttpRequest, obj: Any, form: ModelForm,
                   change: bool) -> None:
        """Save the fields of FORM of OBJ but the article number, by the
        signed-in user, and give OBJ the article number entered through
        the booking, which refuses it once the article has one."""
        number = form.cleaned_data.get("article_number") \
            if "article_number" in form.fields else None
        with transaction.atomic():
            if number:
                try:
                    bookings.assign_article_number(request.user, obj,
                                                   number)
                except bookings.Refused as refused:
                    # Given by another user since the form was checked:
                    # nothing of this submission is saved.
                    self.message_user(request, " ".join(refused.messages),
                                      messages.ERROR)
                    return
            obj.article_number = Article.objects.filter(pk=obj.pk) \
                .values_list("article_number", flat=True).get()
            obj._history_user = request.user
            obj.save(update_fields=[name for name in form.fields
                                    if name != "article_number"])


@admin.register(Item)
class ItemAdmin(OpeningOnlyAdmin):
    """The items, whose article, size and unit are fixed."""

    list_display = ("__str__", "size", "unit", "quantity", "status")
    list_filter = ("status",)
    list_select_related = ("article__substance", "place__parent__parent")
    search_fields = ("article__article_number", "article__substance__key",
                     "article__substance__name",
                     "article__substance__name_de")
    readonly_fields = ("article", "size", "unit", "quantity", "shares")

    @admin.display(description=_("Containers by batch"))
    def shares(self, item: Item) -> str:
        """Return the shares of ITEM as a list, each a batch and its
        containers, the batches first and then ``unknown``."""
        return format_html_join(
            "", "<div>{}: {}</div>",
            [(stock.batch or _("unknown"), stock.quantity)
             for stock in item.stocks.select_related("batch")]) \
            or format_html("{}", "–")

    def formfield_for_foreignkey(self, db_field: Any, request: HttpRequest,
                                 **kwargs: Any) -> Any:
        if db_field.name == "place":
            kwargs["queryset"] = StoragePlace.objects.select_related(
                "parent__parent")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class BatchAdminForm(ModelForm):
    """The change form of a batch, which refuses a number another made
    batch has regardless of case."""

    def clean_number(self) -> str:
        """Return the number; refuse one another made batch has
        regardless of case, naming that batch."""
        number = self.cleaned_data["number"].strip()
        holder = number_holder(number, self.instance.pk)
        if holder is not None:
            raise ValidationError(
                _("Batch %(batch)s has this number."),
                params={"batch": holder})
        return number


@admin.register(Batch)
class BatchAdmin(OpeningOnlyAdmin):
    """The batches, whose substance, source and task step are fixed and
    whose yield changes in the batch's form. A batch is deleted only
    while no vessel, share, delivery line or movement names it and no
    task step made it."""

    form = BatchAdminForm
    list_display = ("__str__", "substance", "source", "number", "supplier",
                    "supplier_batch", "date")
    list_filter = ("source",)
    list_select_related = ("substance", "supplier")
    search_fields = ("number", "supplier__label", "supplier__label_de",
                     "supplier_batch", "substance__key", "substance__name",
                     "substance__name_de",
                     "substance__article__article_number")
    readonly_fields = ("substance", "source", "task_step", "yield_amount",
                       "yield_unit")

    def get_deleted_objects(self, objs: Any, request: HttpRequest
                            ) -> tuple[Any, ...]:
        """Return what deleting OBJS deletes, as the admin does, with
        every batch of OBJS that a task step made named as protected."""
        deleted, counts, needed, protected = admin.ModelAdmin \
            .get_deleted_objects(self, objs, request)
        blocked = [str(record) for record in objs if not deletable(record)]
        return deleted, counts, needed, [*protected, *blocked]


@admin.register(Vessel)
class VesselAdmin(OpeningOnlyAdmin):
    list_display = ("__str__", "batch", "unit", "amount", "flask",
                    "location")
    list_select_related = ("batch__substance", "batch__supplier",
                           "location__parent__parent")
    search_fields = ("batch__number", "batch__supplier_batch",
                     "batch__supplier__label", "batch__supplier__label_de",
                     "batch__substance__key", "batch__substance__name",
                     "batch__substance__name_de",
                     "batch__substance__article__article_number")
    readonly_fields = ("batch", "unit", "amount", "flask")

    def formfield_for_foreignkey(self, db_field: Any, request: HttpRequest,
                                 **kwargs: Any) -> Any:
        if db_field.name == "location":
            kwargs["queryset"] = StoragePlace.objects.select_related(
                "parent__parent")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class DeliveryLineInline(admin.TabularInline):
    model = DeliveryLine
    fields = ("item", "batch", "count")
    readonly_fields = ("item", "batch", "count")
    extra = 0
    can_delete = False

    def has_add_permission(self, request: HttpRequest,
                           obj: Any = None) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest,
                              obj: Any = None) -> bool:
        return False


@admin.register(DeliveryNote)
class DeliveryNoteAdmin(RecordAdmin):
    list_display = ("__str__", "date", "recipient", "historical",
                    "reversed", "created_by")
    list_filter = ("historical", "reversed")
    list_select_related = ("recipient", "created_by")
    search_fields = ("number", "recipient__label", "recipient__label_de",
                     "lines__item__article__article_number",
                     "lines__item__article__substance__name")
    readonly_fields = ("date", "historical", "reversed", "reversal_note",
                       "created_by", "created_at")
    inlines = [DeliveryLineInline]

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest,
                              obj: Any = None) -> bool:
        return False


class ReadOnlyAdmin(admin.ModelAdmin):
    """The admin of records that are shown and never changed."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest,
                              obj: Model | None = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest,
                              obj: Model | None = None) -> bool:
        return False


@admin.register(Movement)
class MovementAdmin(ReadOnlyAdmin):
    list_display = ("item", "kind", "batch", "count", "quantity_after",
                    "date", "booked_at", "user", "delivery_note")
    list_filter = ("kind",)
    list_select_related = ("item__article__substance", "user",
                           "delivery_note", "batch")
    search_fields = ("item__article__article_number",
                     "item__article__substance__key",
                     "item__article__substance__name")


@admin.register(VesselMovement)
class VesselMovementAdmin(ReadOnlyAdmin):
    list_display = ("vessel", "kind", "amount", "amount_after", "date",
                    "booked_at", "user", "task_step")
    list_filter = ("kind",)
    list_select_related = ("vessel__batch__substance", "user")
    search_fields = ("vessel__batch__substance__key",
                     "vessel__batch__substance__name",
                     "vessel__batch__number")
