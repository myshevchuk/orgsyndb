"""The accounts of the lab application."""

from typing import Any

from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

from orgsyndb_web import lock
from orgsyndb_web.lock import LockedQuerySet


USER_NAME = r"\A[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)*\Z"

USERNAME_TAKEN = "username_taken"
NAME_FIELDS = {"username", "first_name", "last_name"}


class AccountManager(UserManager.from_queryset(LockedQuerySet)):
    """Django's manager of users, whose bulk writes take the transaction
    lock as ``LockedQuerySet`` states."""


class User(AbstractUser):
    """A person who signs in or is named on records.

    The user name is unique regardless of case and is read-only in the
    admin once the account exists. Initials are stored in upper case.
    An account without a usable password can still be named on records.
    """

    username = models.CharField(
        _("username"), max_length=40, unique=True,
        validators=[RegexValidator(
            USER_NAME,
            _("Enter at most 40 letters or digits, with single dots, "
              "hyphens or underscores between them."))],
        help_text=_("At most 40 letters or digits, with single dots, "
                    "hyphens or underscores between them. It cannot be "
                    "changed later."),
        error_messages={
            "unique": _("A user with that username already exists.")})
    initials = models.CharField(
        _("initials"), max_length=5, unique=True,
        validators=[RegexValidator(
            r"^[A-Za-z0-9]{1,5}$",
            _("Enter one to five letters or digits."))],
        help_text=_("One to five letters or digits, shown in lists."),
        error_messages={"unique": _("Another account has these initials.")})

    REQUIRED_FIELDS = ["email", "initials"]

    objects = AccountManager()

    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"
        constraints = [
            models.UniqueConstraint(
                Lower("username"), name="accounts_user_username_unique",
                violation_error_code=USERNAME_TAKEN,
                violation_error_message=_(
                    "A user with that username already exists.")),
        ]

    @property
    def display_name(self) -> str:
        """The full name, or the user name when the full name is
        empty."""
        return self.get_full_name() or self.get_username()

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the account under the lock with upper-case initials.

        A partial save that leaves the names alone proceeds without
        the lock.
        """
        self.initials = (self.initials or "").upper()
        fields = kwargs.get("update_fields")
        if fields is not None and NAME_FIELDS.isdisjoint(fields):
            super().save(*args, **kwargs)
            return
        with transaction.atomic():
            lock.hold()
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> Any:
        """Delete the account under the transaction lock."""
        with transaction.atomic():
            lock.hold()
            return super().delete(*args, **kwargs)

    def clean(self) -> None:
        """Normalize the account as ``AbstractUser.clean`` does, and
        put the initials in upper case."""
        super().clean()
        self.initials = (self.initials or "").upper()

    def validate_constraints(self, exclude: Any = None) -> None:
        """Validate the constraints as ``Model.validate_constraints``
        does, reporting duplicate user names on the username field."""
        try:
            super().validate_constraints(exclude)
        except ValidationError as exc:
            errors = exc.update_error_dict({})
            for error in errors.pop(NON_FIELD_ERRORS, []):
                field = ("username" if error.code == USERNAME_TAKEN
                         else NON_FIELD_ERRORS)
                errors.setdefault(field, []).append(error)
            raise ValidationError(errors) from None
