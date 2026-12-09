"""Form fields for choosing lab accounts."""

from typing import Any

from django import forms

from accounts.models import User
from vocabulary.forms import searchable


class AssigneeField(forms.ModelChoiceField):
    """A searchable account choice labeled by initials and display name."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        searchable(self.widget)

    def label_from_instance(self, obj: User) -> str:
        """Return the label for account OBJ."""
        return f"{obj.initials} – {obj.display_name}"
