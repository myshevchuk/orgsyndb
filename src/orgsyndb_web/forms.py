"""Form bases shared by the lab's apps."""

from collections.abc import Iterable, Mapping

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
