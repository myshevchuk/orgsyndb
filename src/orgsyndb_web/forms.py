"""Form bases shared by the lab's apps."""

import re
from collections.abc import Iterable, Mapping

from django import forms
from django.forms import BaseForm


class PostedData(BaseForm):
    """A form that adjusts its bound data before cleaning, such as one
    that drops the fields of a mode not chosen.

    Each change works on a copy, so the request's data stays as posted.
    """

    def drop_posted(self, names: Iterable[str]) -> None:
        """Remove the values posted for the fields NAMES."""
        self.data = self.data.copy()
        for name in names:
            self.data.pop(self.add_prefix(name), None)

    def set_posted(self, values: Mapping[str, str]) -> None:
        """Set the posted values of the fields VALUES names to its
        values."""
        self.data = self.data.copy()
        for name, value in values.items():
            self.data[self.add_prefix(name)] = value


class DynamicRowForm(forms.Form):
    """A form whose rows are added and removed on the page, each a
    numbered copy of the fields ``row_names`` lists: ``<name>_<n>`` for
    row ``n``, with ``0 <= n <= max_row_index`` written without leading
    zeros.

    A subclass names the row fields in ``row_names``, in column order,
    builds the fields of one row in ``make_row_fields`` and calls
    ``add_rows`` from its constructor. The page adds rows from
    ``template_row``, numbered from ``next_row_index`` and holding at
    most ``max_rows`` rows.
    """

    max_rows = 50
    max_row_index = 999
    row_placeholder = "__n__"
    row_names: tuple[str, ...]

    def make_row_fields(self, index: int | str) -> dict[str, forms.Field]:
        """Return the fields of the row INDEX, the row placeholder for the
        template row, by their names in ``row_names``."""
        raise NotImplementedError

    @staticmethod
    def row_label(index: int | str) -> int | str:
        """Return the number by which row INDEX is labelled: its position
        counted from 1, or the placeholder itself."""
        return index + 1 if isinstance(index, int) else index

    def posted_row_indices(self) -> list[int]:
        """Return the sorted indices of the rows the bound data names a
        field of, or ``[0]`` when it names none."""
        pattern = re.compile(
            rf"(?:{'|'.join(map(re.escape, self.row_names))})"
            r"_(0|[1-9][0-9]{0,2})")
        return sorted({int(match[1]) for name in self.data
                       if (match := pattern.fullmatch(name))}) or [0]

    def add_rows(self, indices: list[int]) -> None:
        """Add the fields of the rows INDICES, in order, as the form's
        rows."""
        self.row_indices = indices
        for index in indices:
            for name, field in self.make_row_fields(index).items():
                self.fields[f"{name}_{index}"] = field

    @property
    def can_add_row(self) -> bool:
        """Whether another row fits within ``max_rows`` and
        ``max_row_index``."""
        return (len(self.row_indices) < self.max_rows
                and self.row_indices[-1] < self.max_row_index)

    @property
    def can_remove_row(self) -> bool:
        """Whether the form holds more than one row."""
        return len(self.row_indices) > 1

    @property
    def next_row_index(self) -> int:
        """The index of the next row added."""
        return self.row_indices[-1] + 1

    @property
    def rows(self) -> list[tuple[int, list[forms.BoundField]]]:
        """Return each row's index and its bound fields in column
        order."""
        return [(index, [self[f"{name}_{index}"] for name in self.row_names])
                for index in self.row_indices]

    @property
    def template_row(self) -> tuple[str, list[forms.BoundField]]:
        """Return the row placeholder and unbound fields of a row
        numbered by it, for the page to copy into new rows."""
        index = self.row_placeholder
        return index, [forms.BoundField(self, field, f"{name}_{index}")
                       for name, field in self.make_row_fields(index).items()]
