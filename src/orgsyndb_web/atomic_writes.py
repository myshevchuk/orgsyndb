"""Atomic model writes and their row locks."""

from collections.abc import Iterable
from typing import Any

from django.db import models, router, transaction
from django.db.models.deletion import Collector


class AtomicWrites:
    """Keep each record and its history in one transaction."""

    def _locked_row(self, using: str) -> Any:
        if self.pk is None:
            return None
        return (type(self)._base_manager.using(using).select_for_update()
                .filter(pk=self.pk).order_by().first())

    def save(self, *, force_insert: bool | tuple[type, ...] = False,
             force_update: bool = False, using: str | None = None,
             update_fields: Iterable[str] | None = None) -> None:
        """Save the record and its history under its existing row's lock."""
        using = using or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=using):
            self._save_locked(
                self._locked_row(using), using=using,
                force_insert=force_insert, force_update=force_update,
                update_fields=update_fields)

    def _save_locked(self, stored: Any, **kwargs: Any) -> None:
        """Save inside the write transaction with the locked STORED row."""
        super().save(**kwargs)

    def delete(self, using: str | None = None, keep_parents: bool = False
               ) -> tuple[int, dict[str, int]]:
        """Delete the record and record its history under its row lock;
        delete nothing and return ``(0, {})`` when its row is gone."""
        using = using or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=using):
            if self.pk is not None and self._locked_row(using) is None:
                return 0, {}
            return super().delete(using=using, keep_parents=keep_parents)


class AtomicQuerySet(models.QuerySet):
    """Lock matching records in primary key order before deleting
    those that still match."""

    def delete(self) -> tuple[int, dict[str, int]]:
        """Delete the matching rows and return Django's deletion counts."""
        if (self.query.combinator or self.query.is_sliced
                or self.query.distinct_fields or self._fields is not None):
            return super().delete()
        selection = self._chain()
        selection._for_write = True
        selection.query.select_for_update = False
        using = selection.db
        with transaction.atomic(using=using):
            ids = list(selection.order_by().values_list("pk", flat=True))
            rows = self.model._base_manager.using(using)
            locked = [row.pk for row in rows.filter(pk__in=ids).order_by("pk")
                      .select_for_update().only("pk")]
            collector = Collector(using=using, origin=self)
            collector.collect(selection.filter(pk__in=locked).order_by())
            result = collector.delete()
        self._result_cache = None
        return result

    delete.alters_data = True
    delete.queryset_only = True
