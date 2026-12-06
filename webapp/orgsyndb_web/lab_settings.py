"""The lab's registered settings, defaults and validators."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from typing import Any, Literal
from unicodedata import category

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from orgsyndb_web.models import Setting

COUNTER = re.compile(r"\{n(?::0([1-9]|10)d)?\}")
INITIALS = "{initials}"


@dataclass(frozen=True)
class SettingSpec:
    """A setting's key, default, validator, description and scope."""

    key: str
    default: str
    validator: Callable[[str], None] | None = None
    description: str = ""
    scope: Literal["global", "user"] = "global"


def parse_number_format(template: str, *, allow_initials: bool = False,
                        max_length: int = 30) -> tuple[str, int, str]:
    """Return TEMPLATE's prefix, minimum counter width and suffix.

    Leave the optional initials placeholder intact when ALLOW_INITIALS is
    true. Raise ValidationError for an invalid template or when the
    minimum length exceeds MAX_LENGTH.
    """
    if (not template or template != template.strip()
            or any(category(char) == "Cc" for char in template)):
        raise ValidationError(
            "Enter a format without surrounding whitespace or control "
            "characters.")
    counter = COUNTER.search(template)
    if counter is None:
        raise ValidationError("Enter a counter as {n} or {n:0<width>d}.")
    prefix, suffix = template[:counter.start()], template[counter.end():]
    literals = prefix.replace(INITIALS, "") + suffix.replace(INITIALS, "")
    initials_count = prefix.count(INITIALS) + suffix.count(INITIALS)
    if ("{" in literals or "}" in literals or initials_count > 1
            or (initials_count and not allow_initials)):
        raise ValidationError("The format contains an invalid placeholder.")
    width = int(counter[1] or 1)
    if len(literals) + width > max_length:
        raise ValidationError("The format exceeds the number's length limit.")
    return prefix, width, suffix


def validate_number_format(template: str, *, allow_initials: bool = False,
                           max_length: int = 30) -> None:
    """Raise ValidationError for an invalid numbering format TEMPLATE.

    ALLOW_INITIALS permits one initials placeholder. MAX_LENGTH limits
    the minimum generated length.
    """
    parse_number_format(template, allow_initials=allow_initials,
                        max_length=max_length)


def validate_flask_remainder_percent(value: str) -> None:
    """Raise ValidationError unless VALUE is a percentage from 0 to 100.

    The value may have up to two decimal places.
    """
    if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]{1,2})?|\.[0-9]{1,2})",
                        value) or Decimal(value) > 100:
        raise ValidationError(
            "Enter a percentage from 0 to 100 with up to two decimal "
            "places.")


SETTINGS: dict[str, SettingSpec] = {
    "article_number_format": SettingSpec(
        "article_number_format", "CH-{n:04d}", validate_number_format,
        "The format for article numbers."),
    "delivery_note_number_format": SettingSpec(
        "delivery_note_number_format", "LS-{n:03d}", validate_number_format,
        "The format for delivery note numbers."),
    "batch_number_format": SettingSpec(
        "batch_number_format", "{initials}{n:04d}",
        partial(validate_number_format, allow_initials=True),
        "The format for lab-made batch numbers.", scope="user"),
    "flask_remainder_percent": SettingSpec(
        "flask_remainder_percent", "5", validate_flask_remainder_percent,
        "The percentage of a flask's opening amount that can be written off."),
}


def get_setting(key: str, *, user: Any = None) -> str:
    """Return KEY's first nonempty value for USER, or its default.

    A personal override for a saved USER takes precedence for settings
    with user scope. The lab-wide override applies to either scope.
    Raise KeyError for an unknown KEY.
    """
    spec = SETTINGS[key]
    values = Setting.objects.filter(key=key).values_list("value", flat=True)
    if spec.scope == "user" and getattr(user, "pk", None) is not None:
        personal = values.filter(user=user).first()
        if personal:
            return personal
    return values.filter(user__isnull=True).first() or spec.default


def set_setting(key: str, value: str, *, user: Any = None,
                target_user: Any = None) -> Setting:
    """Store VALUE for KEY and return the lab-wide or personal setting.

    Attribute the change to USER when provided. TARGET_USER selects a
    personal override. Raise KeyError for an unknown KEY, ValueError for
    a personal override of a global setting, or ValidationError for an
    invalid VALUE.
    """
    spec = SETTINGS[key]
    if target_user is not None and spec.scope != "user":
        raise ValueError(f"{key} is a global setting.")
    if spec.validator is not None:
        spec.validator(value)

    with transaction.atomic():
        settings = Setting.objects.select_for_update().filter(
            key=key, user=target_user)
        setting = settings.first()
        if setting is None:
            setting = Setting(key=key, user=target_user, value=value)
            if user is not None:
                setting._history_user = user
            try:
                with transaction.atomic():
                    setting.save(force_insert=True)
            except IntegrityError:
                # Another writer may have inserted the setting first.
                setting = settings.first()
                if setting is None:
                    raise
            else:
                return setting

        setting.value = value
        if user is not None:
            setting._history_user = user
        setting.save(update_fields=["value"])
        return setting
